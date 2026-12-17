"""Analyses in PostgreSQL: the job queue, its workers, and the stored results.

M1 steps 1 and 3 of docs/roadmap.md. This is the only module that imports the
database driver, psycopg 3 (pinned in api/requirements.txt), so the standard
library test suite never needs it. What happens between the statements is
`api/durable.py`, tested without a database; the statements themselves are
`api/jobs.py`; the tables are api/schema/002_jobs.sql and 005_results.sql.

How it runs. `POST /analyses` writes an analysis_run row and a queued job in one
transaction. Worker threads in the web process claim jobs with jobs.CLAIM_SQL
(FOR UPDATE SKIP LOCKED), run them through `durable.process`, checkpoint every
unit as it returns, and write the result and the analysis records in the same
transaction that completes the job. A keeper thread refreshes the locks this
process holds and hands back jobs whose worker stopped reporting.

Why the workers are in the web process. The live screen's event log is kept in
memory and never written anywhere (docs/spec-live-analysis.md section 2). A
worker in the same process emits into the same in-memory run the viewer is
watching. A worker in another process would need its events relayed to the web
process, through PostgreSQL LISTEN and NOTIFY or something like it, without
storing them; that is later work, and nothing here prevents it.

  LRT_STORE=postgres var/venv/bin/python -m uvicorn web:app --app-dir api --port 8787

The connection comes from LRT_DATABASE_URL, or else from infra/.env, which
infra/setup-local.sh writes. The password is never printed.
"""
import json
import logging
import os
import socket
import threading
import time
import uuid

import psycopg
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb

import durable
import freshness
import pipeline
import intake
import jobs
import library
import live

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

log = logging.getLogger('lrt.store')

# How often an idle worker looks for a job when nothing woke it. A run started
# in this process wakes the workers at once; this is for a job retried after
# its backoff, or one queued by another process.
POLL_SECONDS = 2.0
DEFAULT_WORKERS = 2

# The reaper runs this often. It takes jobs whose lock is older than
# jobs.LOCK_TIMEOUT_SECONDS, so running it more often than that only matters
# for how soon after the timeout a job comes back.
REAP_EVERY_SECONDS = 60


def env_file():
    return os.environ.get('LRT_ENV_FILE') or os.path.join(ROOT, 'infra', '.env')


def read_env_file(path):
    values = {}
    if not os.path.exists(path):
        return values
    with open(path, encoding='utf-8') as handle:
        for line in handle:
            line = line.strip()
            if not line or line.startswith('#') or '=' not in line:
                continue
            key, value = line.split('=', 1)
            values[key.strip()] = value.strip().strip('"').strip("'")
    return values


def database_url(database=None):
    """The connection string. Never print it: it holds the password.

    LRT_DATABASE_URL wins when set. Otherwise it is built from infra/.env (or
    the file LRT_ENV_FILE names) for the local container on 127.0.0.1, and
    `database` or LRT_DB_NAME picks the database, `lrt` by default.
    """
    url = os.environ.get('LRT_DATABASE_URL')
    if url and not database:
        return url
    values = read_env_file(env_file())
    password = values.get('LRT_DB_PASSWORD')
    if not password:
        raise RuntimeError('no database configured: set LRT_DATABASE_URL, or run '
                           'infra/setup-local.sh so that %s exists' % env_file())
    port = values.get('LRT_DB_PORT') or '5433'
    name = database or os.environ.get('LRT_DB_NAME') or 'lrt'
    return psycopg.conninfo.make_conninfo(host='127.0.0.1', port=port, user='lrt',
                                          password=password, dbname=name)


def _json(value):
    # A result holds tuples and, possibly, values json cannot name; both are
    # written in the form json.dumps gives them rather than refused.
    return Jsonb(value, dumps=lambda v: json.dumps(v, ensure_ascii=False, default=str))


def _model_ids():
    try:
        import anthropic_model
        return dict(anthropic_model.MODEL_IDS)
    except Exception:                       # the record is a note, never a reason to fail
        return {}


class PostgresStore(object):
    """The store `api/web.py` uses when LRT_STORE=postgres.

    The same methods as `live.MemoryStore`: `start`, `read` and `live`, and
    for the library (D105) `consent`, `library_list` and `library_read`.
    """

    def __init__(self, url, registry, make_model, analyse_fn=None,
                 workers=DEFAULT_WORKERS, poll_seconds=POLL_SECONDS):
        self.url = url
        self.registry = registry
        self.make_model = make_model
        self.analyse_fn = analyse_fn
        self.workers = workers
        self.poll_seconds = poll_seconds
        self.boot = uuid.uuid4().hex[:8]
        self.held = set()                  # the jobs this process holds now
        self.held_lock = threading.Lock()
        self.names = []
        self._stop = threading.Event()
        self._wake = threading.Event()
        self._threads = []

    def connect(self):
        return psycopg.connect(self.url, row_factory=dict_row)

    # ------------------------------------------------------- the three methods

    def start(self, text, register, budget_cents=None, index_version=None,
              consent=False, source=None, public=None, research=None, owner=None, title=None,
              **ignored):
        """Queue an analysis, or find the one that already exists.

        The same text, index version and pipeline version is the same analysis,
        so a second request for it gets the existing run, running or done, and
        pays nothing, when that run is or will be in the register asked for: a
        run started in that register, or one whose second register has been
        written in it (D105). Before the second register exists, a request in
        the other register is a run of its own, which is why the register stays
        in the unique index of api/schema/005_results.sql. A failed run is the
        exception: it is marked superseded, and a new one replaces it.

        "The same text" is the intake's `subject_hash`, the hash of the
        normalized text, however the text arrived. The subject_ref a run
        records is only its label: the text version identifier (119-s-5653-is)
        for a measure fetched from a link or a bill number, `text:<hash>` for a
        pasted one. So a fetched text and the same text pasted are one
        analysis; whichever came second finds the first.

        `consent` is the uploader's leave for the library; `source` and
        `public` say where the text came from (`library.origin_of`). Consent
        sent with a request that finds an existing run is given to that run,
        because whoever sends the same text holds the same text.

        `research` is quick or deep (D139). A quick and a deep analysis of the
        same text are different analyses, so it is part of what makes a run the
        same run, like the register (api/schema/012_research_depth.sql).
        """
        research = research or pipeline.DEFAULT_RESEARCH
        origin = library.origin_of(source, public)
        # Only the fetcher's record is provenance the run keeps; a bare name or
        # link says where the text came from and nothing more.
        record = source if isinstance(source, dict) else None
        try:
            return self._start(text, register, budget_cents, index_version, record,
                               origin, consent, research, owner, title)
        except psycopg.errors.UniqueViolation:
            # Two requests for the same text at the same moment. The other one
            # won; this one now finds its run.
            return self._start(text, register, budget_cents, index_version, record,
                               origin, consent, research, owner, title)

    def existing(self, text, register, index_version=None, research=None, owner=None):
        """The reply `start` would give for a run that already exists, or None.

        Starts nothing and changes nothing: checkout asks it first, so a reader
        never pays for an analysis that exists (roadmap M2, "Done when": "A second request for the
        same text redirects to the existing analysis."). The same match
        as `_start`, a failed run counting as absent."""
        research = research or pipeline.DEFAULT_RESEARCH
        subject_hash = intake.intake(text)['subject_hash']
        with self.connect() as conn:
            found = conn.execute(
                """select r.run_id, r.status
                     from analysis_run r
                    where r.subject_hash = %(subject)s and r.index_version = %(index)s
                      and r.pipeline_version = %(pipeline)s and r.kind = %(kind)s
                      and r.research = %(research)s
                      and r.owner_account is not distinct from %(owner)s
                      and r.status not in ('superseded', 'failed')
                      and (coalesce(r.register, '') = %(register)s
                           or exists (select 1 from analysis_register g
                                       where g.run_id = r.run_id
                                         and g.register = %(register)s
                                         and g.status = 'written'))
                    order by (coalesce(r.register, '') = %(register)s) desc, r.created_at
                    limit 1""",
                {'subject': subject_hash, 'index': index_version or durable.index_version(),
                 'pipeline': durable.pipeline_version(), 'kind': durable.RUN_KIND,
                 'register': register, 'research': research, 'owner': owner}).fetchone()
        if not found:
            return None
        return durable.reply_for(found['run_id'], found['status'], register, existing=True)

    def _start(self, text, register, budget_cents, index_version, source, origin, consent,
               research=None, owner=None, title=None):
        research = research or pipeline.DEFAULT_RESEARCH
        subject_hash = intake.intake(text)['subject_hash']
        # What was analyzed: the text version's identifier for an official text
        # (119-s-5653-is), or the hash of a pasted one.
        subject_ref = (source or {}).get('text_version_id') or 'text:' + subject_hash
        index_version = index_version or durable.index_version()
        pipeline_version = durable.pipeline_version()
        new_id = str(uuid.uuid4())
        with self.connect() as conn:
            found = conn.execute(
                """select r.run_id, r.status, r.register,
                          coalesce(r.register, '') = %(register)s as own
                     from analysis_run r
                    where r.subject_hash = %(subject)s and r.index_version = %(index)s
                      and r.pipeline_version = %(pipeline)s and r.kind = %(kind)s
                      and r.research = %(research)s
                      and r.owner_account is not distinct from %(owner)s
                      and r.status <> 'superseded'
                      and (coalesce(r.register, '') = %(register)s
                           or exists (select 1 from analysis_register g
                                       where g.run_id = r.run_id
                                         and g.register = %(register)s
                                         and g.status = 'written'))
                    order by own desc, r.created_at
                    limit 1
                    for update of r""",
                {'subject': subject_hash, 'index': index_version,
                 'pipeline': pipeline_version, 'kind': durable.RUN_KIND,
                 'register': register, 'research': research, 'owner': owner}).fetchone()
            if found and found['status'] != 'failed':
                if consent is True or origin == library.OFFICIAL:
                    self._learn(conn, found['run_id'], origin, consent, source)
                return durable.reply_for(found['run_id'], found['status'],
                                         register, existing=True)
            if found:
                conn.execute("update analysis_run set status = 'superseded' where run_id = %s",
                             (found['run_id'],))
            conn.execute(
                """insert into analysis_run (run_id, kind, subject_ref, subject_hash,
                       index_version, pipeline_version, models, register, status,
                       source, library_consent, research, owner_account, title)
                   values (%s, %s, %s, %s, %s, %s, %s, %s, 'queued', %s, %s, %s, %s, %s)""",
                (new_id, durable.RUN_KIND, subject_ref, subject_hash,
                 index_version, pipeline_version, Jsonb(_model_ids()), register,
                 origin, consent is True, research, owner, title))
            if found:
                conn.execute('update analysis_run set superseded_by_run_id = %s where run_id = %s',
                             (new_id, found['run_id']))
            conn.execute(jobs.ENQUEUE_SQL, {
                'job_id': str(uuid.uuid4()), 'kind': durable.KIND,
                'payload': Jsonb(durable.payload(new_id, text, register, index_version,
                                                 budget_cents, source, research)),
                'priority': 10, 'max_attempts': 5})
            # The in-memory run exists before the job can be claimed, so the
            # first event of the first attempt has somewhere to go.
            run = self.registry.create(register, len(text), run_id=new_id)
            run.owner, run.title = owner, title
            live.announce_source(run, source)
        self._wake.set()
        return durable.reply_for(new_id, 'queued', register)

    def read(self, run_id):
        """What `GET /analyses/{id}` returns, from memory while it runs here, else stored."""
        run = self.registry.get(run_id)
        if run is not None and run.state == live.RUNNING:
            return dict(run.summary(), owner=run.owner)
        try:
            uuid.UUID(run_id)
        except ValueError:
            return None
        with self.connect() as conn:
            row = conn.execute(
                """select r.run_id, r.status, r.register, r.superseded_by_run_id,
                          r.source, r.library_consent, res.result, r.owner_account,
                          r.index_version, r.created_at, r.finished_at,
                          (select g.status from analysis_register g
                            where g.run_id = r.run_id and g.register <> r.register
                            limit 1) as second,
                          (select e.entry_id from library_entry e
                            where e.run_id = r.run_id) as entry,
                          (select e.entry_id from library_entry e
                            where e.subject_hash = r.subject_hash
                              and e.index_version = r.index_version
                              and e.pipeline_version = r.pipeline_version) as same_text,
                          (select length(j.payload ->> 'text') from job j
                            where j.payload ->> 'run_id' = r.run_id::text
                            order by j.created_at desc limit 1) as characters,
                          (select j.last_error from job j
                            where j.payload ->> 'run_id' = r.run_id::text
                            order by j.created_at desc limit 1) as error
                     from analysis_run r
                     left join analysis_result res on res.run_id = r.run_id
                    where r.run_id = %s""", (run_id,)).fetchone()
        if row is None:
            return None
        state = durable.summary_state(row['status'])
        out = {'id': str(row['run_id']), 'state': state, 'register': row['register'],
               'characters': row['characters'],
               'owner': str(row['owner_account']) if row['owner_account'] else None}
        if state == live.RUNNING:
            out['events'] = '/analyses/%s/events' % row['run_id']
        elif state == live.DONE:
            out['result'] = row['result']
            out['register_states'] = library.register_states(
                row['result'], SECOND_STATE.get(row['second']))
        else:
            out['error'] = row['error'] or 'the analysis did not finish'
            if row['superseded_by_run_id']:
                out['superseded_by'] = '/analyses/%s' % row['superseded_by_run_id']
        out['freshness'] = freshness.describe(row['index_version'], row['created_at'],
                                              row['finished_at'])
        out['library'] = library.describe(row['source'], row['library_consent'],
                                          SECOND_STATE.get(row['second']),
                                          library.entry_for(row['source'],
                                                            row['library_consent'],
                                                            row['entry'], row['same_text']))
        return out

    def drafts(self, account_id):
        """The account's own analyses, newest first, for "My drafts" (D169)."""
        with self.connect() as conn:
            rows = conn.execute(
                """select r.run_id, r.title, r.status, r.source, r.library_consent,
                          extract(epoch from r.created_at) as started,
                          extract(epoch from r.finished_at) as finished,
                          (select g.status from analysis_register g
                            where g.run_id = r.run_id and g.register <> r.register
                            limit 1) as second,
                          (select e.entry_id from library_entry e
                            where e.run_id = r.run_id) as entry
                     from analysis_run r
                    where r.owner_account = %s and r.status <> 'superseded'
                    order by r.created_at desc""", (account_id,)).fetchall()
        return [{'id': str(r['run_id']), 'title': r['title'] or 'Untitled draft',
                 'state': durable.summary_state(r['status']), 'started': float(r['started']),
                 'finished': float(r['finished']) if r['finished'] is not None else None,
                 'library': library.describe(r['source'], r['library_consent'],
                                             SECOND_STATE.get(r['second']),
                                             library.entry_for(r['source'], r['library_consent'],
                                                               r['entry'], None))}
                for r in rows]

    # ---------------------------------------------------------------- library

    def _learn(self, conn, run_id, origin, consent, source=None):
        """A later request for the same run brings consent, or shows the text is official.

        When the later request fetched the text (a link or a bill number) and
        the run was started from the same text pasted, the run takes the
        fetched text's identifier as its subject and its `source` (citation
        and file link), so the library entry shows them. The source goes into
        the stored result if there is one and it is not yet in the library
        (an entry's result is permanent), and into the queued analysis job's
        payload otherwise, which is where a finished result reads it from.
        """
        if origin == library.OFFICIAL:
            conn.execute("update analysis_run set source = 'official' where run_id = %s",
                         (run_id,))
        if isinstance(source, dict) and source.get('text_version_id'):
            conn.execute(
                """update analysis_run set subject_ref = %s
                    where run_id = %s and subject_ref like 'text:%%'""",
                (source['text_version_id'], run_id))
            conn.execute(
                """update analysis_result
                      set result = result || jsonb_build_object('source', %s::jsonb)
                    where run_id = %s and not (result ? 'source')
                      and not exists (select 1 from library_entry e where e.run_id = %s)""",
                (Jsonb(source), run_id, run_id))
            conn.execute(
                """update job set payload = payload || jsonb_build_object('source', %s::jsonb)
                    where kind = %s and payload->>'run_id' = %s
                      and not (payload ? 'source')""",
                (Jsonb(source), durable.KIND, str(run_id)))
        if consent is True:
            conn.execute('update analysis_run set library_consent = true where run_id = %s',
                         (run_id,))
        enter_if_due(conn, run_id)

    def consent(self, run_id, consent):
        """Give or take back leave for the library. (summary, refusal) or None.

        Consent may be given at any time, and taken back until the analysis has
        entered the library; after that, entries are permanent (D105).
        """
        try:
            uuid.UUID(run_id)
        except ValueError:
            return None
        with self.connect() as conn:
            row = conn.execute(
                """select r.run_id,
                          exists (select 1 from library_entry e where e.run_id = r.run_id)
                            as entered
                     from analysis_run r where r.run_id = %s for update""",
                (run_id,)).fetchone()
            if row is None:
                return None
            if row['entered'] and not consent:
                refusal = 'an analysis in the library stays there: entries are permanent'
            else:
                refusal = None
                conn.execute('update analysis_run set library_consent = %s where run_id = %s',
                             (bool(consent), run_id))
                enter_if_due(conn, run_id)
        return self.read(run_id), refusal

    def library_list(self):
        """Every library entry, newest first, as `GET /library` lists them."""
        with self.connect() as conn:
            rows = conn.execute(
                """select e.entry_id, e.title, e.reason, e.entered_at, res.result
                     from library_entry e
                     join analysis_result res on res.run_id = e.run_id
                    order by e.entered_at desc, e.entry_id""").fetchall()
        return [library.entry_summary(r['entry_id'], r['title'], r['reason'],
                                      r['entered_at'].isoformat(), r['result']) for r in rows]

    def library_read(self, entry_id):
        """One entry and its output, or None."""
        try:
            uuid.UUID(entry_id)
        except ValueError:
            return None
        with self.connect() as conn:
            row = conn.execute(
                """select e.entry_id, e.title, e.reason, e.entered_at, res.result
                     from library_entry e
                     join analysis_result res on res.run_id = e.run_id
                    where e.entry_id = %s""", (entry_id,)).fetchone()
        if row is None:
            return None
        return library.entry_view(row['entry_id'], row['title'], row['reason'],
                                  row['entered_at'].isoformat(), row['result'])

    def live(self, run_id):
        """The in-memory run, which can be watched while it runs in this process."""
        return self.registry.get(run_id)

    # ---------------------------------------------------------------- workers

    def start_workers(self):
        """Start the worker threads and the keeper. Safe to call once."""
        if self._threads:
            return
        host = socket.gethostname()
        for n in range(self.workers):
            name = '%s/%d/%s/w%d' % (host, os.getpid(), self.boot, n)
            self.names.append(name)
            thread = threading.Thread(target=self._work, args=(name,), daemon=True,
                                      name='lrt-worker-%d' % n)
            thread.start()
            self._threads.append(thread)
        keeper = threading.Thread(target=self._keep, daemon=True, name='lrt-keeper')
        keeper.start()
        self._threads.append(keeper)

    def stop(self, timeout=5.0):
        """Ask the threads to stop after their current job, and wait a little."""
        self._stop.set()
        self._wake.set()
        for thread in self._threads:
            thread.join(timeout)
        self._threads = []

    def _work(self, name):
        while not self._stop.is_set():
            try:
                did = self.work_once(name)
            except Exception:
                log.exception('worker %s', name)
                did = False
            if not did:
                self._wake.wait(self.poll_seconds)
                self._wake.clear()

    def _keep(self):
        last_reap = 0.0
        while not self._stop.wait(min(jobs.HEARTBEAT_SECONDS, self.poll_seconds * 5)):
            try:
                self.heartbeat()
                if time.time() - last_reap >= REAP_EVERY_SECONDS:
                    self.reap()
                    last_reap = time.time()
            except Exception:
                log.exception('keeper')

    def claim(self, worker, kind=durable.KIND):
        """Take the best due job of one kind, an analysis unless told otherwise, or None."""
        with self.connect() as conn:
            return conn.execute(jobs.CLAIM_SQL, {'worker': worker,
                                                 'kind': kind}).fetchone()

    def work_once(self, worker):
        """Claim one job and run this attempt of it. True if there was one.

        An analysis first, because someone may be watching it; a second register
        only when no analysis is waiting (D105: nobody waits on it).
        """
        job = self.claim(worker) or self.claim(worker, durable.SECOND_KIND)
        if job is None:
            return False
        job_id = str(job['job_id'])
        job = dict(job, job_id=job_id)
        with self.held_lock:
            self.held.add(worker)
        try:
            if job['kind'] == durable.SECOND_KIND:
                durable.process_second(job, SecondOps(self, worker), self.make_model)
            else:
                durable.process(job, Ops(self, worker), self.registry, self.make_model,
                                self.analyse_fn)
        finally:
            with self.held_lock:
                self.held.discard(worker)
        return True

    def heartbeat(self):
        with self.held_lock:
            holders = sorted(self.held)
        if not holders:
            return []
        with self.connect() as conn:
            return [r['job_id'] for r in
                    conn.execute(jobs.HEARTBEAT_SQL, {'workers': holders}).fetchall()]

    def reap(self, timeout=None):
        """Hand back every job whose worker stopped reporting. Returns what it did."""
        timeout = jobs.LOCK_TIMEOUT_SECONDS if timeout is None else timeout
        with self.connect() as conn:
            rows = conn.execute(jobs.REAP_SQL, {'timeout': timeout}).fetchall()
            for row in rows:
                if row['status'] == 'failed':
                    run_id = conn.execute("select kind, payload ->> 'run_id' as run_id, "
                                          "payload ->> 'register' as register from job "
                                          "where job_id = %s", (row['job_id'],)).fetchone()
                    if run_id and run_id['kind'] == durable.SECOND_KIND:
                        conn.execute("update analysis_register set status = 'failed' "
                                     "where run_id = %s and register = %s "
                                     "and status = 'pending'",
                                     (run_id['run_id'], run_id['register']))
                        continue
                    run = self.registry.get(run_id['run_id']) if run_id else None
                    if run is not None and run.state == live.RUNNING:
                        run.fail('the worker running this analysis stopped reporting')
                    conn.execute(
                        """update analysis_run set status = 'failed', finished_at = now()
                            where run_id = (select (payload ->> 'run_id')::uuid from job
                                             where job_id = %s)
                              and status in ('queued', 'running')""", (row['job_id'],))
        return rows


class LostJob(Exception):
    """This worker no longer holds the job it was finishing."""


class Ops(object):
    """What `durable.process` asks of the database, for one worker."""

    def __init__(self, store, worker):
        self.store = store
        self.worker = worker

    def checkpoints(self, job_id):
        with self.store.connect() as conn:
            return [(r['step'], r['unit'], r['result']) for r in
                    conn.execute(jobs.CARRIED_SQL, {'job_id': job_id}).fetchall()]

    def checkpoint(self, job_id, step, unit, value):
        # Its own short transaction, committed at once: a unit is saved the
        # moment it is paid for, not when the step or the run ends.
        with self.store.connect() as conn:
            conn.execute(jobs.CHECKPOINT_SQL, {'job_id': job_id, 'step': step,
                                               'unit': unit, 'result': _json(value)})

    def running(self, run_id):
        with self.store.connect() as conn:
            conn.execute("update analysis_run set status = 'running' "
                         "where run_id = %s and status = 'queued'", (run_id,))

    def stage(self, run_id, step, status, cost):
        with self.store.connect() as conn:
            conn.execute(
                """insert into analysis_run_stage (run_id, stage_id, status, started_at,
                       finished_at, cost_usd)
                   values (%(run)s, %(step)s, %(status)s::stage_status, now(),
                           case when %(status)s::stage_status = 'running' then null
                                else now() end, %(cost)s)
                   on conflict (run_id, stage_id) do update set
                     status = excluded.status,
                     started_at = case when excluded.status = 'running'
                                       then now() else analysis_run_stage.started_at end,
                     finished_at = excluded.finished_at,
                     cost_usd = coalesce(excluded.cost_usd, analysis_run_stage.cost_usd)""",
                {'run': run_id, 'step': step, 'status': status, 'cost': cost})

    def retry(self, job_id, reason, delay):
        with self.store.connect() as conn:
            conn.execute(jobs.RELEASE_SQL, {'job_id': job_id, 'status': 'queued',
                                            'error': reason, 'delay': delay,
                                            'worker': self.worker})

    def fail(self, job_id, run_id, reason):
        with self.store.connect() as conn:
            released = conn.execute(jobs.RELEASE_SQL, {
                'job_id': job_id, 'status': 'failed', 'error': reason, 'delay': 0,
                'worker': self.worker}).fetchone()
            if released is None:
                conn.rollback()
                raise LostJob(job_id)
            conn.execute("update analysis_run set status = 'failed', finished_at = now() "
                         "where run_id = %s and status in ('queued', 'running')", (run_id,))

    def finish(self, job_id, run_id, outcome, result, rows):
        """The result, the records and the job's completion, in one transaction."""
        with self.store.connect() as conn:
            done = conn.execute(jobs.COMPLETE_SQL, {'job_id': job_id,
                                                    'worker': self.worker}).fetchone()
            if done is None:
                conn.rollback()
                raise LostJob(job_id)
            conn.execute(
                """insert into analysis_result (run_id, register, result) values (%s, %s, %s)
                   on conflict (run_id) do update set register = excluded.register,
                     result = excluded.result, written_at = now()""",
                (run_id, result.get('register'), _json(result)))
            conn.execute('delete from finding where run_id = %s', (run_id,))
            with conn.cursor() as cur:
                cur.executemany(
                    """insert into finding (finding_id, run_id, claim_id, family, kind, title,
                           plain_summary, professional_detail, severity, confidence,
                           claims_absence, shown)
                       values (%(finding_id)s, %(run_id)s, %(claim_id)s, %(family)s, %(kind)s,
                               %(title)s, %(plain_summary)s, %(professional_detail)s,
                               %(severity)s, %(confidence)s, %(claims_absence)s, %(shown)s)""",
                    rows['findings'])
                cur.executemany(
                    """insert into provision_link (finding_id, section_id, char_start, char_end,
                           quoted_text, role)
                       values (%(finding_id)s, %(section_id)s, %(char_start)s, %(char_end)s,
                               %(quoted_text)s, %(role)s)""", rows['links'])
                cur.executemany(
                    """insert into knowledge_record_ref (finding_id, rec_id, source_id, locator,
                           index_version)
                       values (%(finding_id)s, %(rec_id)s, %(source_id)s, %(locator)s,
                               %(index_version)s)""", rows['refs'])
            conn.execute("update analysis_run set status = %s, finished_at = now() "
                         "where run_id = %s", (durable.run_status(outcome), run_id))
            # The second register, in the background (D105). Queued in this same
            # transaction, so a stored result always has its second register
            # either written or on its way.
            register = result.get('register')
            if register in library.REGISTERS:
                other = library.other_register(register)
                conn.execute(
                    """insert into analysis_register (run_id, register, status)
                       values (%s, %s, 'pending')
                       on conflict (run_id, register) do nothing""", (run_id, other))
                conn.execute(jobs.ENQUEUE_SQL, {
                    'job_id': str(uuid.uuid4()), 'kind': durable.SECOND_KIND,
                    'payload': Jsonb(durable.second_payload(run_id, other)),
                    'priority': durable.SECOND_PRIORITY, 'max_attempts': 5})


# analysis_register.status into what a read says (library.READY, COMING, FAILED).
SECOND_STATE = {'pending': library.COMING, 'written': library.READY,
                'failed': library.FAILED}


def enter_if_due(conn, run_id):
    """Enter a run into the library when it may enter and both registers exist.

    Called in the transaction that writes the second register or records
    consent, so an analysis is never in the library without both. One entry per
    text, index and pipeline: the same text analysed twice is one example, and
    the second is left out. Returns the entry id, or None.
    """
    row = conn.execute(
        """select r.source, r.library_consent, r.subject_hash, r.index_version,
                  r.pipeline_version, res.result,
                  (select e.entry_id from library_entry e where e.run_id = r.run_id)
                    as entry
             from analysis_run r join analysis_result res on res.run_id = r.run_id
            where r.run_id = %s""", (run_id,)).fetchone()
    if row is None:
        return None
    if row['entry']:
        return row['entry']
    reason = library.library_reason(row['source'], row['library_consent'])
    if reason is None or not library.has_both(row['result']):
        return None
    entered = conn.execute(
        """insert into library_entry (entry_id, run_id, subject_hash, index_version,
               pipeline_version, reason, title)
           values (%s, %s, %s, %s, %s, %s, %s)
           on conflict do nothing
           returning entry_id""",
        (str(uuid.uuid4()), run_id, row['subject_hash'], row['index_version'],
         row['pipeline_version'], reason, library.title_of(row['result']))).fetchone()
    if entered is None:
        return None
    conn.execute("update analysis_run set visibility = 'library' where run_id = %s",
                 (run_id,))
    return entered['entry_id']


class SecondOps(object):
    """What `durable.process_second` asks of the database, for one worker."""

    def __init__(self, store, worker):
        self.store = store
        self.worker = worker

    def stored_result(self, run_id):
        with self.store.connect() as conn:
            row = conn.execute('select result from analysis_result where run_id = %s',
                               (run_id,)).fetchone()
        return row['result'] if row else None

    def retry(self, job_id, reason, delay):
        with self.store.connect() as conn:
            conn.execute(jobs.RELEASE_SQL, {'job_id': job_id, 'status': 'queued',
                                            'error': reason, 'delay': delay,
                                            'worker': self.worker})

    def fail_second(self, job_id, run_id, register, reason):
        with self.store.connect() as conn:
            released = conn.execute(jobs.RELEASE_SQL, {
                'job_id': job_id, 'status': 'failed', 'error': reason, 'delay': 0,
                'worker': self.worker}).fetchone()
            if released is None:
                conn.rollback()
                raise LostJob(job_id)
            conn.execute("update analysis_register set status = 'failed' "
                         "where run_id = %s and register = %s and status = 'pending'",
                         (run_id, register))

    def finish_second(self, job_id, run_id, register, combined, second):
        """Both registers stored, the finding rows filled, and the library, in one transaction."""
        with self.store.connect() as conn:
            done = conn.execute(jobs.COMPLETE_SQL, {'job_id': job_id,
                                                    'worker': self.worker}).fetchone()
            if done is None:
                conn.rollback()
                raise LostJob(job_id)
            column = 'plain_summary' if register == 'plain' else 'professional_detail'
            if second is not None:
                conn.execute('update analysis_result set result = %s, written_at = now() '
                             'where run_id = %s', (_json(combined), run_id))
                with conn.cursor() as cur:
                    cur.executemany(
                        'update finding set ' + column + ' = %(text)s '
                        'where run_id = %(run)s and claim_id = %(claim)s',
                        [{'text': text, 'run': run_id, 'claim': cid}
                         for cid, text in sorted(second['written'].items())])
                    # A finding held in this register is shown in the analyst's
                    # words, not hidden (D137); `analysis_register.held` keeps
                    # which ones, below.
            conn.execute(
                """insert into analysis_register (run_id, register, status, held, cost_usd,
                       written_at)
                   values (%(run)s, %(register)s, 'written', %(held)s, %(cost)s, now())
                   on conflict (run_id, register) do update set status = 'written',
                     held = excluded.held, cost_usd = excluded.cost_usd,
                     written_at = excluded.written_at""",
                {'run': run_id, 'register': register,
                 'held': _json(sorted((second or {}).get('held') or {})),
                 'cost': (second or {}).get('cost_usd') or 0})
            enter_if_due(conn, run_id)
