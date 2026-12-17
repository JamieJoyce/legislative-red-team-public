"""An analysis as a durable job: checkpoints, resuming, retries and records.

M1 steps 1 and 3 of docs/roadmap.md. `api/jobs.py` holds the queue's SQL and
its small decisions; `api/store.py` holds the connection to PostgreSQL. This
module is everything in between that can be written and tested without a
database: what one attempt at a job does, what it saves after each unit, how a
later attempt picks up from there, what happens to a job when an attempt ends,
and which rows of the analysis records a finished result becomes.

Standard library only. The database is reached through an `ops` object with
seven methods (`checkpoints`, `checkpoint`, `running`, `stage`, `finish`,
`retry`, `fail`), which `store.PostgresStore` implements with SQL and the tests
implement with a dictionary.

What a checkpoint is, here
--------------------------
Every unit of every pipeline step writes one row of `job_checkpoint` the moment
it returns: `(job, step, unit)` and what the unit returned. A step that is one
piece of work has the unit ''. A step's own finish is recorded in
`analysis_run_stage`, with its status and its cost. A later attempt reads every
checkpoint back and hands them to `pipeline.run` as `done`, which carries each
stored result forward instead of calling the model again, unless something
upstream of it ran again (see `pipeline.run`).

Two kinds of unit are not saved, because asking again may give a different
answer: one the model did not answer (`no_reply`) and one whose answer could not
be read (`unparsed_reply`). Everything else is saved, including a unit that had
nothing to work on, because with the same material it would have nothing again.

What is never saved
-------------------
The live event log. It is held in memory in `api/live.py` and thrown away when
the run ends (docs/spec-live-analysis.md section 2, the play-once rule). This
module hands events to the in-memory run when there is one and to nothing else.
A run resumed after a restart has no in-memory run, so it has no log and no
live view: it finishes, and whoever looks at it then sees the result.
"""
import hashlib
import json
import logging
import os
import threading
import uuid

import analysis_schema as schema
import jobs
import live
import model as model_mod
import pipeline

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
IDX = os.path.join(ROOT, 'knowledge-index')

# The job kind an analysis is queued as. CLAIM_SQL takes a kind, so a worker for
# analyses never takes some other kind of job added later.
KIND = 'analysis'

# The job kind the second register is queued as (D105, api/library.py). It is
# queued in the same transaction that stores the first result, at a lower
# priority than any analysis, because nobody is waiting on it.
SECOND_KIND = 'second_register'
SECOND_PRIORITY = 0

# Unit statuses that may come out differently if asked again. A unit that ends
# in one of these is not checkpointed, and a run that has one is retried while
# the job has attempts left.
RETRYABLE = ('no_reply', 'unparsed_reply')

# What the run of an analysis is, in analysis_run.kind. The plain single-prompt
# review of M1 step 5 is the other kind and is not queued by this module.
RUN_KIND = 'pipeline'


# ------------------------------------------------------------------ versions

_cache = {}
_cache_lock = threading.Lock()


def index_version():
    """The knowledge index every analysis records: records_sha256 in the manifest.

    knowledge-index/tools/rebuild.py names it. Gate 2 refuses a finding whose cited records do not say
    which index version they came from, so a run that is not given this has
    every finding withheld.
    """
    with _cache_lock:
        if 'index' not in _cache:
            with open(os.path.join(IDX, 'manifest.json'), encoding='utf-8') as handle:
                _cache['index'] = json.load(handle).get('records_sha256') or ''
        return _cache['index']


# The files whose contents decide what an analysis says, given the text and the
# index records. Two runs with the same text, index version and pipeline version
# are the same analysis, which is what the dedup key in analysis_run rests on.
PIPELINE_FILES = ('analyse.py', 'pipeline.py', 'gates.py', 'intake.py', 'style.py',
                  'style_rules.json', 'amend.py', 'analysis_schema.py')
PIPELINE_INDEX_FILES = ('pattern-library.json', 'pattern-cues.json', 'routing.json')


def pipeline_version():
    """A SHA-256 over the code, prompts and routed patterns an analysis runs on.

    Not a hand-kept number, because a hand-kept number is one somebody forgets
    to change. A prompt edited by one word is a different pipeline.
    """
    with _cache_lock:
        if 'pipeline' in _cache:
            return _cache['pipeline']
        digest = hashlib.sha256()
        paths = [os.path.join(HERE, f) for f in PIPELINE_FILES]
        paths += [os.path.join(IDX, f) for f in PIPELINE_INDEX_FILES]
        prompts = os.path.join(HERE, 'prompts')
        paths += [os.path.join(prompts, f) for f in sorted(os.listdir(prompts))]
        for path in paths:
            if not os.path.isfile(path):
                continue
            digest.update(os.path.relpath(path, ROOT).encode('utf-8') + b'\x00')
            with open(path, 'rb') as handle:
                digest.update(handle.read())
            digest.update(b'\x00')
        _cache['pipeline'] = digest.hexdigest()
        return _cache['pipeline']


def payload(run_id, text, register, index_version_, budget_cents=None, source=None,
            research=None):
    """What a queued analysis job carries: everything an attempt needs.

    The text itself is in the payload because nothing else stores a pasted
    text yet. When M2 stores text versions, this becomes a reference to one.
    `source` is the official text's provenance when the measure was fetched
    from a link or a bill number (`api/fetch_text.py`); the result carries it.
    """
    value = {'run_id': str(run_id), 'text': text, 'register': register,
             'index_version': index_version_, 'budget_cents': budget_cents,
             # Quick or deep research (D139). A job queued before D139 has none,
             # and runs as the default.
             'research': research or pipeline.DEFAULT_RESEARCH}
    if source:
        value['source'] = source
    return value


def second_payload(run_id, register):
    """What a queued second register job carries: the run and the register to write."""
    return {'run_id': str(run_id), 'register': register}


# --------------------------------------------------------------- checkpoints

def keeps(result):
    """True when a unit's result is checkpointed, so it is never paid for again."""
    return result.get('status') not in RETRYABLE


def stored_value(result, cost_usd):
    """The JSON a checkpoint holds for one unit."""
    value = {'status': result.get('status')}
    if 'output' in result:
        value['output'] = result['output']
    # What a research step looked up and read (M1 substep 6.8). Without it a
    # resumed run would carry the answers forward without the pages they rest
    # on, and the gates would withhold every one of them as unsourced.
    if 'research' in result:
        value['research'] = result['research']
    if result.get('problem'):
        value['problem'] = result['problem']
    value['cost_usd'] = cost_usd or 0
    return value


def carried_from(rows):
    """Checkpoint rows into what `pipeline.run` takes as `done`, and their cost.

    `rows` is (step, unit, value) as the database returns them. The cost is
    taken off each value and summed per step, so the run's cost covers what
    earlier attempts paid for the units it carries.
    """
    done, costs = {}, {}
    for step, unit, value in rows:
        value = dict(value or {})
        cost = value.pop('cost_usd', 0) or 0
        done[(step, unit or '')] = value
        costs[(step, unit or '')] = cost
    return done, costs


class ResumedModel(model_mod.Model):
    """The model for one attempt, which also counts what earlier attempts paid.

    `analyse` settles a run against `the_model.spent()`. Without this, a run
    resumed after a crash would report only the cost of its last attempt.
    """

    def __init__(self, inner, earlier_cost):
        self.inner = inner
        self.earlier_cost = earlier_cost
        self.name = getattr(inner, 'name', 'model')

    def complete(self, request):
        return self.inner.complete(request)

    @property
    def calls(self):
        return getattr(self.inner, 'calls', [])

    def spent(self):
        inner = getattr(self.inner, 'spent', None)
        return round(self.earlier_cost + (inner() if inner else 0), 6)


def unit_cost(the_model, step, unit):
    """What this attempt paid for one unit, from the model's own record of its calls."""
    return round(sum(call.get('cost_usd') or 0 for call in
                     list(getattr(the_model, 'calls', None) or [])
                     if call.get('step') == step and (call.get('unit') or '') == unit), 6)


# ---------------------------------------------------------- after an attempt

def decide(result, error, attempts, max_attempts):
    """Where a job goes when an attempt ends. Returns (outcome, reason).

    outcome is one of:
      complete   every unit answered; the result is written
      partial    some units never answered and the attempts are used up; the
                 result is written with them listed as unfinished, which is
                 what the in-memory server has always shown
      retry      back to the queue, to resume from the checkpoints
      failed     no result

    An attempt that raised is retried while attempts remain. A unit the model
    did not answer, or answered in a form that could not be read, is retried
    the same way. A run refused before it started, for its price, is not
    retried: the same text gets the same quote.
    """
    if error is not None:
        if jobs.should_retry(attempts, max_attempts):
            return 'retry', error
        return 'failed', error
    state = (result or {}).get('state', 'done')
    if state != 'done':
        return 'failed', 'the analysis ended as %s' % state
    unfinished = result.get('unfinished') or []
    retryable = [u for u in unfinished if len(u) > 2 and u[2] in RETRYABLE]
    if retryable:
        if jobs.should_retry(attempts, max_attempts):
            return 'retry', '%d unit(s) not answered, first %s %r: %s' % (
                len(retryable), retryable[0][0], retryable[0][1], retryable[0][2])
        return 'partial', 'attempts used up with %d unit(s) unanswered' % len(retryable)
    if unfinished:
        return 'partial', '%d unit(s) could not run' % len(unfinished)
    return 'complete', ''


def stage_status(statuses, units):
    """A step's status in analysis_run_stage from the statuses of its units."""
    if not statuses:
        return 'skipped' if units == 0 else 'complete'
    if any(s in RETRYABLE or s == 'no_prompt' for s in statuses):
        return 'failed'
    if all(s == 'no_context' for s in statuses):
        return 'skipped'
    return 'complete'


class Attempt(object):
    """One attempt at one job: the two callbacks `analyse` is given.

    `on_unit` saves each unit as it returns. `on_event` passes each event to the
    in-memory run, when this process has one, and records each step's start and
    finish in analysis_run_stage. Events go nowhere else.
    """

    def __init__(self, job_id, run_id, ops, the_model, run=None, done=None, costs=None):
        self.job_id = job_id
        self.run_id = run_id
        self.ops = ops
        self.model = the_model
        self.run = run
        self.lock = threading.Lock()
        self.statuses = dict((key, value.get('status')) for key, value in (done or {}).items())
        self.costs = dict(costs or {})
        self.units = {}
        self.stage_errors = []

    def on_unit(self, step, unit, result):
        cost = unit_cost(self.model, step, unit)
        with self.lock:
            self.statuses[(step, unit)] = result.get('status')
            self.costs[(step, unit)] = cost
        if keeps(result):
            self.ops.checkpoint(self.job_id, step, unit, stored_value(result, cost))

    def on_event(self, kind, data):
        if self.run is not None:
            self.run.emit(kind, data)
        step = data.get('step')
        if kind == 'step_started' and step:
            with self.lock:
                self.units[step] = data.get('units', 0)
            self._stage(step, 'running', None)
        elif kind == 'step_finished' and step:
            with self.lock:
                statuses = [s for (st, _), s in self.statuses.items() if st == step]
                cost = round(sum(c for (st, _), c in self.costs.items() if st == step), 6)
                units = self.units.get(step, len(statuses))
            self._stage(step, stage_status(statuses, units), cost)

    def _stage(self, step, status, cost):
        # A stage row is a record of progress, not the work itself: the unit
        # checkpoints are what a resumed run reads. So a failure to write one
        # is kept and reported, and does not stop the run.
        try:
            self.ops.stage(self.run_id, step, status, cost)
        except Exception as problem:
            self.stage_errors.append('%s: %s' % (step, problem))
            logging.getLogger('lrt.durable').warning(
                'run %s: the stage row for %s was not written: %s', self.run_id, step, problem)


def process(job, ops, registry, make_model, analyse_fn=None):
    """Run one claimed job to the end of this attempt. Returns the outcome.

    `job` is the row CLAIM_SQL returned: job_id, payload, attempts and
    max_attempts. `registry` is the in-memory `live.Registry`: if this process
    started the run, its `Run` is there and hears the events; if not, as after
    a restart, nobody is watching and the events are dropped.
    """
    if analyse_fn is None:
        import analyse
        analyse_fn = analyse.analyse
    body = job['payload']
    job_id, run_id = job['job_id'], body['run_id']
    run = registry.get(run_id)
    if run is not None and run.state != live.RUNNING:
        run = None

    done, costs = carried_from(ops.checkpoints(job_id))
    ops.running(run_id)
    result, error = None, None
    try:
        the_model = ResumedModel(make_model(), sum(costs.values()))
        attempt = Attempt(job_id, run_id, ops, the_model, run, done, costs)
        result = analyse_fn(body['text'], the_model, register=body['register'],
                            research=body.get('research') or pipeline.DEFAULT_RESEARCH,
                            index_version=body.get('index_version') or '',
                            budget_cents=body.get('budget_cents'),
                            on_event=attempt.on_event, done=done,
                            on_unit=attempt.on_unit)
    except Exception as problem:            # an attempt that raised is a result too
        error = '%s: %s' % (type(problem).__name__, problem)

    outcome, reason = decide(result, error, job['attempts'], job['max_attempts'])
    if outcome == 'retry':
        ops.retry(job_id, reason, jobs.backoff_seconds(job['attempts']))
        return outcome
    if outcome == 'failed':
        ops.fail(job_id, run_id, reason)
        if run is not None:
            run.fail(reason)
        return outcome

    rows = records_from(run_id, result, body.get('index_version') or '')
    result = dict(result, records_not_written=rows['not_written'])
    if body.get('source'):
        result['source'] = body['source']
    ops.finish(job_id, run_id, outcome, result, rows)
    if run is not None:
        cleared, set_aside = live.outcome(result)
        run.finish(result, cleared, set_aside, '/analyses/%s' % run_id)
    return outcome


def process_second(job, ops, make_model):
    """Write the other register of a finished analysis: one attempt. Returns the outcome.

    D105 and api/library.py. `ops` has four methods: `stored_result(run_id)`,
    `retry`, `fail_second(job_id, run_id, register, reason)` and
    `finish_second(job_id, run_id, register, combined, second)`, the last of
    which stores the result with both registers and enters the library when it
    may, in one transaction. The outcome is complete, retry or failed, by the
    same rule as an analysis: a reply that did not come or could not be read is
    asked again while attempts remain.

    Nothing here touches the live screen: the run has ended, its log is gone,
    and the reader already has their register.
    """
    import library
    body = job['payload']
    job_id, run_id, register = job['job_id'], body['run_id'], body['register']
    result = ops.stored_result(run_id)
    if result is None:
        ops.fail_second(job_id, run_id, register, 'the analysis has no stored result')
        return 'failed'
    if register in library.registers_of(result):
        # Already written by an earlier attempt that finished: nothing to pay for.
        ops.finish_second(job_id, run_id, register, result, None)
        return 'complete'
    error = None
    try:
        second = library.write_other(result, make_model(), register)
        if second['status'] != 'complete':
            error = 'the writing step gave %s: %s' % (second['status'], second['problem'])
    except Exception as problem:
        error = '%s: %s' % (type(problem).__name__, problem)
    if error is not None:
        if jobs.should_retry(job['attempts'], job['max_attempts']):
            ops.retry(job_id, error, jobs.backoff_seconds(job['attempts']))
            return 'retry'
        ops.fail_second(job_id, run_id, register, error)
        return 'failed'
    ops.finish_second(job_id, run_id, register, library.combine(result, second), second)
    return 'complete'


# ------------------------------------------------------- the analysis records

def _patterns():
    with _cache_lock:
        if 'patterns' not in _cache:
            with open(os.path.join(IDX, 'pattern-library.json'), encoding='utf-8') as handle:
                _cache['patterns'] = dict((p['id'], p) for p in json.load(handle)['patterns'])
        return _cache['patterns']


def index_lookup(ids):
    """Where each cited id lives in the knowledge index, for knowledge_record_ref.

    A finding cites the ids of the checks that produced it, which are pattern
    ids from the pattern library; an older prompt may cite record ids from
    records.jsonl. Returns {id: {source_id, locator, family}} for every id found
    in either, and leaves out an id found in neither: that id is not in the
    index, and a pointer to it would point at nothing.
    """
    found = {}
    patterns = _patterns()
    wanted = set()
    for rec_id in ids:
        pattern = patterns.get(rec_id)
        if pattern is not None:
            found[rec_id] = {'source_id': 'knowledge-index/pattern-library.json',
                             'locator': 'pattern ' + rec_id,
                             'family': pattern.get('family') or '',
                             'name': pattern.get('name') or ''}
        else:
            wanted.add(rec_id)
    if wanted:
        with _cache_lock:
            known = _cache.setdefault('records', {})
            missing = [w for w in wanted if w not in known]
        if missing:
            needles = dict(('"record_id": "%s"' % w, w) for w in missing)
            hits = {}
            with open(os.path.join(IDX, 'records.jsonl'), encoding='utf-8') as handle:
                for line in handle:
                    for needle in needles:
                        if needle in line:
                            record = json.loads(line)
                            family = record.get('family') or {}
                            if isinstance(family, dict):
                                family = family.get('existing') or family.get('proposed_new') or ''
                            hits[record['record_id']] = {
                                'source_id': record.get('source_id') or '',
                                'locator': record.get('locator') or '',
                                'family': family}
            with _cache_lock:
                for w in missing:
                    known[w] = hits.get(w)
        with _cache_lock:
            for w in wanted:
                if _cache['records'].get(w):
                    found[w] = _cache['records'][w]
    return found


def finding_uuid(run_id, claim_id):
    """A finding's row id, the same every time for the same run and claim.

    So writing a run's records twice writes the same rows, never a copy.
    """
    return str(uuid.uuid5(uuid.UUID(str(run_id)), claim_id))


def records_from(run_id, result, index_version_, lookup=None):
    """The rows of finding, provision_link and knowledge_record_ref for one result.

    One finding row per finding that was shown. A withheld claim is in the
    result only as an id and the gates it failed, so there is nothing to write
    a row from; the result keeps that list.

    The register the reader chose goes in its own column, plain_summary for
    plain and professional_detail for professional, and the other column is
    left empty. The second register, written in the background (D105), fills
    it: see `store.SecondOps.finish_second`.

    A row the database would refuse is not written, and the reason is listed in
    `not_written`, so one malformed finding cannot lose the whole result. The
    result itself, which `GET /analyses/{id}` reads, is stored whole either way.
    """
    lookup = lookup or index_lookup
    register = result.get('register') or pipeline.DEFAULT_REGISTER
    findings = result.get('findings') or []
    cited = sorted(set(r.get('rec_id') for f in findings for r in (f.get('records') or [])
                       if r.get('rec_id')))
    where = lookup(cited) if cited else {}

    rows = {'findings': [], 'links': [], 'refs': [], 'not_written': []}
    for claim in findings:
        cid = claim.get('claim_id') or ''
        problems = []
        for field, allowed in (('kind', schema.FINDING_KINDS),
                               ('severity', schema.SEVERITIES),
                               ('confidence', schema.CONFIDENCES)):
            if claim.get(field) not in allowed:
                problems.append('%s %r is not one of %s' % (field, claim.get(field),
                                                           ', '.join(allowed)))
        if claim.get('claims_absence'):
            problems.append('it claims an absence in current law and has no coverage record')
        if not cid:
            problems.append('it has no claim id')
        if problems:
            rows['not_written'].append({'claim_id': cid, 'why': '; '.join(problems)})
            continue

        fid = finding_uuid(run_id, cid)
        records = [r.get('rec_id') for r in (claim.get('records') or []) if r.get('rec_id')]
        family = next((where[r]['family'] for r in records if r in where and where[r]['family']), '')
        text = claim.get('text') or ''
        rows['findings'].append({
            'finding_id': fid, 'run_id': str(run_id), 'claim_id': cid,
            'family': family, 'kind': claim['kind'], 'title': claim.get('title') or '',
            'plain_summary': text if register == 'plain' else '',
            'professional_detail': text if register == 'professional' else '',
            'severity': claim['severity'], 'confidence': claim['confidence'],
            'claims_absence': False, 'shown': True})

        seen = set()
        for quote in claim.get('quotes') or []:
            start, end = quote.get('char_start'), quote.get('char_end')
            quoted = quote.get('quoted_text') or ''
            key = (quote.get('section_id') or '', start, end)
            if not (isinstance(start, int) and isinstance(end, int)) or start < 0 \
                    or end <= start or end - start != len(quoted) or key in seen:
                rows['not_written'].append({'claim_id': cid, 'why': 'a quote span %r to %r '
                                            'does not match its words' % (start, end)})
                continue
            seen.add(key)
            rows['links'].append({'finding_id': fid, 'section_id': key[0],
                                  'char_start': start, 'char_end': end,
                                  'quoted_text': quoted, 'role': 'trigger'})

        for rec_id in sorted(set(records)):
            if rec_id not in where:
                rows['not_written'].append({'claim_id': cid, 'why': 'cited id %s is not in '
                                            'the knowledge index' % rec_id})
                continue
            rows['refs'].append({'finding_id': fid, 'rec_id': rec_id,
                                 'source_id': where[rec_id]['source_id'],
                                 'locator': where[rec_id]['locator'],
                                 'index_version': index_version_})
    return rows


def run_status(outcome):
    """analysis_run.status for an outcome of `decide`."""
    return {'complete': 'complete', 'partial': 'partial'}.get(outcome, 'failed')


def reply_for(run_id, status, register, existing=False):
    """What `POST /analyses` answers for a run, new or found."""
    state = summary_state(status)
    out = {'id': str(run_id), 'state': state, 'register': register,
           'result': '/analyses/%s' % run_id, 'existing': existing}
    if state == live.RUNNING:
        out['events'] = '/analyses/%s/events' % run_id
    return out


def summary_state(status):
    """The three states the API speaks, from analysis_run.status."""
    if status in ('queued', 'running'):
        return live.RUNNING
    if status in ('complete', 'partial'):
        return live.DONE
    return live.FAILED
