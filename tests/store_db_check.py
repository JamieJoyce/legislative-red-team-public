"""The PostgreSQL store against a real database. M1 steps 1 and 3.

Not named test_*.py on purpose, and not part of tools/check.py: it needs
psycopg and a running PostgreSQL, and that command runs on a bare machine. Run
it through the script that makes a scratch database for it and removes it after:

  sh api/schema/verify_store.sh

The script applies every file in api/schema/ to a database named
lrt_store_verify in the local container and runs this file against it. Nothing
it does touches the real lrt database: the tests refuse to run on a database
whose name does not end in _verify.

tests/test_durable.py holds the same logic without a database. These hold what
only a database can show: that the statements run, that a job survives the
process that started it, that two workers never take the same job, and that a
stored result reads back after a restart.
"""
import datetime
import json
import os
import sys
import threading
import time
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'api'))
sys.path.insert(0, os.path.join(ROOT, 'tests'))

import psycopg  # noqa: E402

import durable  # noqa: E402
import jobs  # noqa: E402
import live  # noqa: E402
import store  # noqa: E402
from test_durable import MEASURE, Counting, Crash, clean_run  # noqa: E402

DB = os.environ.get('LRT_STORE_TEST_DB', 'lrt_store_verify')
if not DB.endswith('_verify'):
    raise SystemExit('refusing to run on %s: these tests empty the tables of the '
                     'database they are given' % DB)
URL = store.database_url(DB)


def make_store(the_model=None, registry=None, **kw):
    holder = {'model': the_model or Counting()}
    made = store.PostgresStore(URL, registry or live.Registry(),
                               make_model=lambda: holder['model'], **kw)
    made.holder = holder
    return made


def sql(query, *args):
    with psycopg.connect(URL) as conn:
        cur = conn.execute(query, args or None)
        return cur.fetchall() if cur.description else None


class Base(unittest.TestCase):
    def setUp(self):
        sql('truncate job, analysis_run cascade')
        os.environ['LRT_CONCURRENCY'] = '1'

    def tearDown(self):
        os.environ.pop('LRT_CONCURRENCY', None)


class AnAnalysisIsAJob(Base):

    def test_start_writes_a_run_and_a_queued_job_in_one_go(self):
        s = make_store()
        reply = s.start(MEASURE, 'plain')
        self.assertEqual(reply['state'], 'running')
        self.assertFalse(reply['existing'])
        runs = sql('select status, register, subject_ref, index_version, pipeline_version '
                   'from analysis_run')
        self.assertEqual(runs[0][0], 'queued')
        self.assertEqual(runs[0][1], 'plain')
        self.assertTrue(runs[0][2].startswith('text:'))
        self.assertEqual(runs[0][3], durable.index_version())
        self.assertEqual(runs[0][4], durable.pipeline_version())
        queued = sql("select kind, status, payload ->> 'run_id' from job")
        self.assertEqual(queued, [('analysis', 'queued', reply['id'])])
        self.assertIsNotNone(s.live(reply['id']))

    def test_a_worker_runs_it_and_writes_the_result_and_the_records(self):
        s = make_store()
        run_id = s.start(MEASURE, 'plain')['id']
        q = s.live(run_id).watch()
        self.assertTrue(s.work_once('w-test'))

        got = s.read(run_id)
        self.assertEqual(got['state'], 'done')
        self.assertTrue(got['result']['findings'])
        self.assertEqual(sql('select status from analysis_run'), [('complete',)])
        self.assertEqual(sql('select kind, status from job order by priority desc'),
                         [('analysis', 'complete'), ('second_register', 'queued')])

        findings = sql('select claim_id, plain_summary, professional_detail, shown '
                       'from finding order by claim_id')
        self.assertEqual([f[0] for f in findings],
                         sorted(f['claim_id'] for f in got['result']['findings']))
        self.assertTrue(all(f[1] and f[2] == '' and f[3] for f in findings))
        self.assertGreater(sql('select count(*) from provision_link')[0][0], 0)
        self.assertGreater(sql('select count(*) from knowledge_record_ref')[0][0], 0)

        stages = dict(sql('select stage_id, status from analysis_run_stage'))
        # The eleven steps, the plain review beside them (api/schema/006), the
        # conflicts step (api/schema/008, D121) and the check of statements of
        # law (api/schema/009, D127).
        self.assertEqual(sorted(stages),
                         sorted(['P%02d' % n for n in range(1, 12)] +
                                ['PR', 'PC', 'PL', 'PW', 'PK']))
        self.assertEqual(stages['P04'], 'complete')

        units = sql('select step, unit from job_checkpoint order by step, unit')
        self.assertEqual(sorted(units), sorted(set(s.holder['model'].asked)))

        kinds = []
        while True:
            item = q.get(timeout=2)
            if item is live.END:
                break
            kinds.append(item['event'])
        self.assertEqual(kinds[-1], 'done')

    def test_a_fetched_text_is_recorded_by_its_text_version_and_keeps_its_source(self):
        """A measure given as a link or a number (api/fetch_text.py): the run's
        subject is the text version, the first event says what was fetched, and
        the stored result carries the source, public, for the library (D105)."""
        source = {'text_version_id': '119-s-5653-is', 'source': 'govinfo',
                  'source_id': 'BILLS-119s5653is', 'public': True}
        s = make_store()
        run_id = s.start(MEASURE, 'plain', source=source)['id']
        q = s.live(run_id).watch()
        self.assertEqual(q.get(timeout=2)['event'], 'source')
        self.assertEqual(sql('select subject_ref from analysis_run'), [('119-s-5653-is',)])
        self.assertTrue(s.work_once('w-test'))
        stored = make_store().read(run_id)
        self.assertEqual(stored['result']['source'], source)

    def test_the_result_reads_back_after_a_restart(self):
        first = make_store()
        run_id = first.start(MEASURE, 'professional')['id']
        first.work_once('w-test')
        before = first.read(run_id)

        after = make_store()                     # a new process: nothing in memory
        got = after.read(run_id)
        self.assertEqual(got['state'], 'done')
        self.assertEqual(got['register'], 'professional')
        self.assertEqual(json.dumps(got['result'], sort_keys=True),
                         json.dumps(before['result'], sort_keys=True))
        self.assertIsNone(after.live(run_id))

    def test_nothing_in_the_database_holds_an_event(self):
        s = make_store()
        run_id = s.start(MEASURE, 'plain')['id']
        s.work_once('w-test')
        columns = sql("select table_name, column_name from information_schema.columns "
                      "where table_schema = 'public'")
        for table, column in columns:
            self.assertNotIn('event', table + column)
        stored = json.dumps(sql('select result from analysis_result')[0][0])
        self.assertNotIn('"unit_started"', stored)
        self.assertNotIn('"seq"', stored)
        del run_id


class ACrashResumes(Base):

    def test_a_crash_resumes_in_a_new_process_without_paying_twice(self):
        crashing = Counting(crash=lambda s, u: (s, u) == ('P04', 'sec3/a'))
        first = make_store(crashing)
        run_id = first.start(MEASURE, 'plain')['id']
        self.assertRaises(Crash, first.work_once, 'w-dies')
        self.assertEqual(sql('select status, locked_by from job'), [('running', 'w-dies')])
        kept = set(sql('select step, unit from job_checkpoint'))
        self.assertIn(('P01', ''), kept)

        # The reaper of the next process finds the job its worker stopped
        # reporting on and puts it back in the queue.
        second = make_store(Counting())
        reaped = second.reap(timeout=0)
        self.assertEqual([r['status'] for r in reaped], ['queued'])
        self.assertTrue(second.work_once('w-next'))

        asked = set(second.holder['model'].asked)
        self.assertFalse(kept & asked, kept & asked)
        whole, clean = clean_run()
        self.assertEqual(sorted(kept | asked), sorted(set(whole.asked)))
        got = second.read(run_id)
        self.assertEqual(got['state'], 'done')
        self.assertEqual([f['claim_id'] for f in got['result']['findings']],
                         [f['claim_id'] for f in clean['findings']])
        self.assertEqual(sql("select attempts, status from job where kind = 'analysis'"),
                         [(2, 'complete')])

    def test_a_worker_that_lost_its_job_writes_nothing(self):
        s = make_store()
        run_id = s.start(MEASURE, 'plain')['id']
        job = s.claim('w-old')
        # Reaped and taken by another worker while the first was still going.
        s.reap(timeout=0)
        self.assertIsNotNone(s.claim('w-new'))
        ops = store.Ops(s, 'w-old')
        self.assertRaises(store.LostJob, ops.finish, str(job['job_id']), run_id, 'complete',
                          {'state': 'done', 'register': 'plain'},
                          {'findings': [], 'links': [], 'refs': [], 'not_written': []})
        self.assertEqual(sql('select count(*) from analysis_result'), [(0,)])
        self.assertEqual(sql('select status, locked_by from job'), [('running', 'w-new')])


class Retries(Base):

    def test_an_unanswered_unit_comes_back_after_its_backoff(self):
        s = make_store(Counting(fail=lambda st, u: st == 'P03'))
        run_id = s.start(MEASURE, 'plain')['id']
        self.assertTrue(s.work_once('w-test'))
        row = sql("select status, attempts, last_error, run_after > now() from job")[0]
        self.assertEqual(row[:2], ('queued', 1))
        self.assertIn('P03', row[2])
        self.assertTrue(row[3])                      # not due yet: the backoff holds it
        self.assertFalse(s.work_once('w-test'))
        self.assertEqual(s.read(run_id)['state'], 'running')

        sql('update job set run_after = now()')
        s.holder['model'] = Counting()
        self.assertTrue(s.work_once('w-test'))
        self.assertIn(('P03', ''), s.holder['model'].asked)
        self.assertNotIn(('P01', ''), s.holder['model'].asked)
        self.assertEqual(s.read(run_id)['state'], 'done')

    def test_attempts_used_up_by_errors_fail_the_run(self):
        def boom(*a, **k):
            raise ValueError('nothing works')
        s = make_store(analyse_fn=boom)
        run_id = s.start(MEASURE, 'plain')['id']
        sql('update job set max_attempts = 1')
        s.work_once('w-test')
        self.assertEqual(sql('select status from job'), [('failed',)])
        got = s.read(run_id)
        self.assertEqual(got['state'], 'failed')
        self.assertIn('nothing works', got['error'])


class TheSameAnalysisIsNotPaidForTwice(Base):

    def test_the_same_text_and_register_returns_the_first_run(self):
        s = make_store()
        first = s.start(MEASURE, 'plain')
        again = s.start(MEASURE, 'plain')
        self.assertTrue(again['existing'])
        self.assertEqual(again['id'], first['id'])
        self.assertEqual(sql('select count(*) from job'), [(1,)])

    def test_the_other_register_is_a_run_of_its_own_until_it_is_written(self):
        """Until the second register of the first run is written (D105), an
        analysis exists in one register only."""
        s = make_store()
        plain = s.start(MEASURE, 'plain')
        pro = s.start(MEASURE, 'professional')
        self.assertNotEqual(plain['id'], pro['id'])
        self.assertFalse(pro['existing'])

    def test_quick_and_deep_research_are_runs_of_their_own(self):
        """D139: they research different things, so neither stands for the other."""
        s = make_store()
        deep = s.start(MEASURE, 'plain')
        quick = s.start(MEASURE, 'plain', research='quick')
        self.assertNotEqual(deep['id'], quick['id'])
        self.assertFalse(quick['existing'])
        self.assertTrue(s.start(MEASURE, 'plain', research='quick')['existing'])
        self.assertEqual(sorted(r[0] for r in sql('select research from analysis_run')),
                         ['deep', 'quick'])
        jobs = sorted(r[0]['research'] for r in sql('select payload from job'))
        self.assertEqual(jobs, ['deep', 'quick'])

    def test_a_failed_run_is_replaced(self):
        def boom(*a, **k):
            raise ValueError('nothing works')
        s = make_store(analyse_fn=boom)
        first = s.start(MEASURE, 'plain')['id']
        sql('update job set max_attempts = 1')
        s.work_once('w-test')
        second = s.start(MEASURE, 'plain')
        self.assertFalse(second['existing'])
        self.assertNotEqual(second['id'], first)
        old = sql('select status, superseded_by_run_id::text from analysis_run '
                  'where run_id = %s', first)[0]
        self.assertEqual(old, ('superseded', second['id']))
        self.assertEqual(s.read(first)['superseded_by'], '/analyses/%s' % second['id'])


class TheQueue(Base):

    def test_two_workers_never_take_the_same_job_and_never_wait(self):
        s = make_store()
        s.start(MEASURE, 'plain')
        s.start(MEASURE, 'professional')
        with psycopg.connect(URL) as one, psycopg.connect(URL) as two:
            two.execute("set statement_timeout = '2s'")
            a = one.execute(jobs.CLAIM_SQL, {'worker': 'a', 'kind': durable.KIND}).fetchone()
            # `one` has not committed, so its row is still locked.
            b = two.execute(jobs.CLAIM_SQL, {'worker': 'b', 'kind': durable.KIND}).fetchone()
            c = two.execute(jobs.CLAIM_SQL, {'worker': 'b', 'kind': durable.KIND}).fetchone()
        self.assertIsNotNone(a)
        self.assertIsNotNone(b)
        self.assertNotEqual(a[0], b[0])
        self.assertIsNone(c)

    def test_a_heartbeat_keeps_a_live_worker_from_being_reaped(self):
        s = make_store()
        s.start(MEASURE, 'plain')
        s.claim('w-alive')
        sql("update job set locked_at = now() - interval '1 hour'")
        with s.held_lock:
            s.held.add('w-alive')
        self.assertEqual(len(s.heartbeat()), 1)
        self.assertEqual(s.reap(), [])
        self.assertEqual(sql('select status from job'), [('running',)])

    def test_the_reaper_fails_a_job_with_no_attempts_left_and_says_why(self):
        s = make_store()
        run_id = s.start(MEASURE, 'plain')['id']
        sql('update job set max_attempts = 1')
        s.claim('w-gone')
        s.reap(timeout=0)
        row = sql('select status, last_error from job')[0]
        self.assertEqual(row[0], 'failed')
        self.assertIn('stopped reporting', row[1])
        self.assertEqual(s.read(run_id)['state'], 'failed')


class OverHTTP(Base):
    """The routes of api/web.py with the PostgreSQL store and its worker threads."""

    def test_a_run_streams_live_then_reads_back_after_a_restart(self):
        from fastapi.testclient import TestClient
        import web
        web.MATCH = None  # no comparison with official versions (network)
        # Drafts need an account (D167), and an owner is a real account.
        reader = __import__('accounts').PostgresAccounts(make_store().connect).account_for_email(
            'reader@example.org')['id']
        web.ACCOUNT = lambda request: reader
        gate = threading.Event()

        def slow(text, the_model, **options):
            gate.wait(5)
            import analyse
            return analyse.analyse(text, the_model, **options)

        s = make_store(registry=web.RUNS, analyse_fn=slow, poll_seconds=0.1)
        web.STORE = s
        web.NEEDS_CREDENTIAL = False
        s.start_workers()
        try:
            client = TestClient(web.app)
            run_id = client.post('/analyses', json={'text': MEASURE}).json()['id']
            threading.Timer(0.3, gate.set).start()
            # If the worker never finishes the run, end it so the stream ends
            # and the test fails rather than waiting for ever.
            watchdog = threading.Timer(60, lambda: s.live(run_id).fail('the test timed out'))
            watchdog.daemon = True
            watchdog.start()
            with client.stream('GET', '/analyses/%s/events' % run_id) as stream:
                body = ''.join(stream.iter_text())
            watchdog.cancel()
            self.assertIn('event: intake', body)
            self.assertIn('event: done', body)
        finally:
            s.stop()
            web.STORE = None

        web.STORE = make_store()                 # the server restarted
        try:
            client = TestClient(web.app)
            got = client.get('/analyses/' + run_id).json()
            self.assertEqual(got['state'], 'done')
            self.assertTrue(got['result']['findings'])
            self.assertEqual(client.get('/analyses/%s/events' % run_id).status_code, 410)
            again = client.post('/analyses', json={'text': MEASURE})
            self.assertEqual(again.status_code, 200)
            self.assertEqual(again.json()['id'], run_id)
        finally:
            web.STORE = None

    def test_a_running_run_from_before_a_restart_has_no_live_view(self):
        from fastapi.testclient import TestClient
        import web
        web.MATCH = None  # no comparison with official versions (network)
        # Drafts need an account (D167), and an owner is a real account.
        reader = __import__('accounts').PostgresAccounts(make_store().connect).account_for_email(
            'reader@example.org')['id']
        web.ACCOUNT = lambda request: reader
        s = make_store()
        run_id = s.start(MEASURE, 'plain')['id']
        web.STORE = make_store()                 # restarted before it ran
        try:
            got = TestClient(web.app).get('/analyses/%s/events' % run_id)
            self.assertEqual(got.status_code, 409)
        finally:
            web.STORE = None


class Accounts(Base):
    """Roadmap M2 step 7 (D167 to D169) on the real database: sign-in, and drafts kept apart."""

    def test_a_link_signs_in_once_and_the_session_finds_the_account(self):
        import accounts
        store = accounts.PostgresAccounts(make_store().connect)
        sent = []
        accounts.request_link(store, 'Signer@Example.org', '/analyze', 'https://x',
                              lambda to, subject, body: sent.append(body))
        token = sent[-1].split('/sign-in?token=')[1].split()[0]
        account, session, _next = accounts.redeem(store, token)
        self.assertEqual(account['email'], 'signer@example.org')
        self.assertEqual(accounts.signed_in(store, session), account)
        with self.assertRaises(accounts.Refused):
            accounts.redeem(store, token)
        accounts.sign_out(store, session)
        self.assertIsNone(accounts.signed_in(store, session))

    def test_links_are_counted_per_address_and_for_every_address(self):
        import accounts
        store = accounts.PostgresAccounts(make_store().connect)
        at = accounts.now()
        hour_ago = at - datetime.timedelta(hours=1)
        before = store.recent_links(None, hour_ago)
        for email in ['count-a@example.org', 'count-a@example.org', 'count-b@example.org']:
            store.add_link(accounts.new_token(), email, '/analyze', at,
                           at + datetime.timedelta(minutes=15), '192.0.2.77')
        self.assertEqual(store.recent_links('count-a@example.org', hour_ago), 2)
        self.assertEqual(store.recent_links(None, hour_ago), before + 3)
        self.assertEqual(store.recent_links(None, hour_ago, '192.0.2.77'), 3)
        self.assertEqual(store.recent_links(None, hour_ago, '192.0.2.78'), 0)

    def test_two_readers_pasting_the_same_draft_get_their_own_private_runs(self):
        import accounts
        s = make_store()
        people = accounts.PostgresAccounts(s.connect)
        a = people.account_for_email('a@example.org')['id']
        b = people.account_for_email('b@example.org')['id']
        first = s.start(MEASURE, 'plain', owner=a, title='Mine')
        second = s.start(MEASURE, 'plain', owner=b, title='Theirs')
        self.assertNotEqual(first['id'], second['id'])
        self.assertEqual(s.start(MEASURE, 'plain', owner=a)['id'], first['id'])
        self.assertEqual(s.read(first['id'])['owner'], a)
        self.assertEqual([d['title'] for d in s.drafts(a)], ['Mine'])
        self.assertEqual([d['id'] for d in s.drafts(b)], [second['id']])

    def test_a_report_on_a_finding_is_kept_and_listed(self):
        import reports
        s = make_store()
        run_id = s.start(MEASURE, 'plain')['id']
        shelf = reports.PostgresReports(s.connect)
        stored = shelf.add(run_id, 'P04/sec1/1', 'The quote is wrong.', contact='r@example.org')
        shelf.emailed(stored['id'])
        mine = [r for r in reports.PostgresReports(make_store().connect).listing()
                if r['id'] == stored['id']]
        self.assertEqual([(r['finding_id'], r['what'], r['emailed'], r['status']) for r in mine],
                         [('P04/sec1/1', 'The quote is wrong.', True, 'new')])
        self.assertGreaterEqual(shelf.emailed_since(time.time() - 60), 1)
        self.assertEqual(shelf.emailed_since(time.time() + 60), 0)

    def test_a_draft_is_shared_by_email_and_taken_back(self):
        # D175.
        import accounts
        import shares
        s = make_store()
        a = accounts.PostgresAccounts(s.connect).account_for_email('sharer-a@example.org')['id']
        run_id = s.start(MEASURE, 'plain')['id']
        book = shares.PostgresShares(s.connect)
        self.assertTrue(book.add(run_id, 'friend@example.org', a, 'Plain Rules Act'))
        self.assertFalse(book.add(run_id, 'friend@example.org', a, 'Plain Rules Act'))
        again = shares.PostgresShares(make_store().connect)       # after a restart
        self.assertTrue(again.is_shared(run_id, 'friend@example.org'))
        self.assertFalse(again.is_shared(run_id, 'stranger@example.org'))
        self.assertEqual([x['email'] for x in again.emails(run_id)], ['friend@example.org'])
        self.assertEqual([x['id'] for x in again.shared_with('friend@example.org')], [run_id])
        self.assertGreaterEqual(again.recent_by(a, 0), 1)
        self.assertTrue(again.remove(run_id, 'friend@example.org'))
        self.assertFalse(again.is_shared(run_id, 'friend@example.org'))
        # Removing a share does not lower the count of share emails sent.
        told = again.recent_by(a, 0)
        self.assertTrue(again.add(run_id, 'friend@example.org', a, 'Plain Rules Act'))
        self.assertTrue(again.remove(run_id, 'friend@example.org'))
        self.assertEqual(again.recent_by(a, 0), told + 1)

    def test_a_readers_drafts_and_choices_are_kept_and_private(self):
        import accounts
        import saved
        s = make_store()
        people = accounts.PostgresAccounts(s.connect)
        a = people.account_for_email('saver-a@example.org')['id']
        b = people.account_for_email('saver-b@example.org')['id']
        run_id = s.start(MEASURE, 'plain')['id']
        shelf = saved.PostgresSaved(s.connect)
        shelf.add_draft(a, run_id, 'P04/sec1/1', {'state': 'drafted', 'text': 'Strike "may".'})
        shelf.set_accepted(a, run_id, {'P04/sec1/1:a1': True})
        shelf.set_accepted(a, run_id, {'P04/sec1/1:a2': True})   # replaced, not added
        again = saved.PostgresSaved(make_store().connect)        # after a restart
        self.assertEqual([(d['finding_id'], d['reply']['text']) for d in again.drafts(a, run_id)],
                         [('P04/sec1/1', 'Strike "may".')])
        self.assertEqual(again.get_accepted(a, run_id), {'P04/sec1/1:a2': True})
        self.assertEqual(again.drafts(b, run_id), [])
        self.assertIsNone(again.get_accepted(b, run_id))

    def test_a_stored_analysis_says_which_index_it_used(self):
        s = make_store()
        run_id = s.start(MEASURE, 'plain', index_version='an-older-index')['id']
        got = make_store().read(run_id)['freshness']   # read back after a restart
        self.assertEqual(got['index_version'], 'an-older-index')
        self.assertTrue(got['recheck'])
        self.assertTrue(got['started_at'].endswith('Z'))
        self.assertIsNone(got['finished_at'])


class InBothRegisters(Counting):
    """The counting stub, which holds one finding when told to write `hold_in`."""

    def __init__(self, hold_in=None, **kw):
        Counting.__init__(self, **kw)
        self.hold_in = hold_in

    def complete(self, request):
        if request.step == 'P11' and self.hold_in and \
                'WRITE IN THIS REGISTER: %s' % self.hold_in in request.prompt:
            import re
            ids = sorted(set(re.findall(r'P0[46]/[a-z0-9/]+/\d+', request.prompt)))
            with self.lock:
                self.asked.append((request.step, request.unit))
            return json.dumps({'written': [{'id': i, 'text': 'x'} for i in ids[1:]],
                               'held': [{'id': ids[0], 'why': 'It cannot be said so.'}]})
        return Counting.complete(self, request)


def run_through(s, run_id):
    """Run the analysis job, then the second register job."""
    assert s.work_once('w-test')
    assert s.work_once('w-test')
    return s.read(run_id)


class TheSecondRegister(Base):
    """D105: written once more by the writing step, as a job in the queue."""

    def test_finishing_a_run_queues_its_second_register_and_says_it_is_coming(self):
        s = make_store()
        run_id = s.start(MEASURE, 'plain')['id']
        s.work_once('w-test')
        self.assertEqual(sql('select register, status from analysis_register'),
                         [('professional', 'pending')])
        job = sql("select priority, payload ->> 'register' from job "
                  "where kind = 'second_register'")
        self.assertEqual(job, [(0, 'professional')])
        got = s.read(run_id)
        self.assertEqual(got['register_states'], {'plain': 'ready', 'professional': 'coming'})
        self.assertEqual(got['library']['state'], 'private')

    def test_the_worker_writes_it_and_the_result_carries_both(self):
        s = make_store()
        run_id = s.start(MEASURE, 'plain')['id']
        s.work_once('w-test')
        asked = len(s.holder['model'].asked)
        self.assertTrue(s.work_once('w-test'))
        self.assertEqual(s.holder['model'].asked[asked:], [('P11', 'write-01')])
        got = s.read(run_id)
        self.assertEqual(got['register_states'], {'plain': 'ready', 'professional': 'ready'})
        self.assertEqual(got['result']['registers'], ['plain', 'professional'])
        for finding in got['result']['findings']:
            self.assertEqual(sorted(finding['texts']), ['plain', 'professional'])
        rows = sql('select plain_summary, professional_detail from finding')
        self.assertTrue(rows and all(p and q for p, q in rows))
        self.assertEqual(sql('select status from analysis_register'), [('written',)])
        self.assertEqual(sql("select status from job where kind = 'second_register'"),
                         [('complete',)])

    def test_an_analysis_waiting_is_taken_before_any_second_register(self):
        s = make_store()
        s.start(MEASURE, 'plain')
        s.work_once('w-test')
        other = s.start(MEASURE + 'SEC. 5. MORE.\n(a) More words here.\n', 'plain')['id']
        job = s.claim('w-test') or s.claim('w-test', durable.SECOND_KIND)
        self.assertEqual(job['kind'], 'analysis')
        self.assertEqual(job['payload']['run_id'], other)

    def test_a_finding_held_in_the_second_register_is_shown_in_the_analysts_words(self):
        s = make_store(InBothRegisters(hold_in='professional'))
        run_id = s.start(MEASURE, 'plain')['id']
        s.work_once('w-test')
        before = [f['claim_id'] for f in s.read(run_id)['result']['findings']]
        s.work_once('w-test')
        got = s.read(run_id)['result']
        held = sorted(before)[0]
        # Shown, in the analyst's words, since D137; the reason is kept.
        self.assertIn(held, [f['claim_id'] for f in got['findings']])
        self.assertIn(held, got['held_by_writing'])
        self.assertEqual(sql('select shown from finding where claim_id = %s', held), [(True,)])
        self.assertEqual(sql('select held from analysis_register')[0][0], [held])

    def test_the_same_text_in_the_other_register_is_this_analysis_once_written(self):
        s = make_store()
        first = s.start(MEASURE, 'plain')['id']
        run_through(s, first)
        again = s.start(MEASURE, 'professional')
        self.assertTrue(again['existing'])
        self.assertEqual(again['id'], first)
        self.assertEqual(again['register'], 'professional')
        self.assertEqual(sql("select count(*) from job where kind = 'analysis'"), [(1,)])

    def test_a_second_register_that_never_comes_is_recorded_as_failed(self):
        s = make_store()
        run_id = s.start(MEASURE, 'plain')['id']
        s.work_once('w-test')
        sql("update job set max_attempts = 1 where kind = 'second_register'")
        s.holder['model'] = Counting(fail=lambda st, u: st == 'P11')
        s.work_once('w-test')
        self.assertEqual(sql('select status from analysis_register'), [('failed',)])
        got = s.read(run_id)
        self.assertEqual(got['register_states']['professional'], 'failed')
        self.assertEqual(got['state'], 'done')

    def test_the_reaper_fails_a_second_register_whose_worker_died(self):
        s = make_store()
        s.start(MEASURE, 'plain')
        s.work_once('w-test')
        sql("update job set max_attempts = 1 where kind = 'second_register'")
        s.claim('w-gone', durable.SECOND_KIND)
        s.reap(timeout=0)
        self.assertEqual(sql('select status from analysis_register'), [('failed',)])
        self.assertEqual(sql('select status from analysis_run'), [('complete',)])


class TheLibrary(Base):
    """D105: what enters the example library, and that it stays."""

    def test_an_upload_without_consent_stays_private(self):
        s = make_store()
        run_id = s.start(MEASURE, 'plain')['id']
        got = run_through(s, run_id)
        self.assertEqual(got['library'], {'state': 'private', 'source': 'upload',
                                          'consent': False})
        self.assertEqual(s.library_list(), [])
        self.assertEqual(sql('select visibility from analysis_run'), [('private',)])

    def test_consent_with_the_text_enters_only_once_both_registers_exist(self):
        s = make_store()
        run_id = s.start(MEASURE, 'plain', consent=True)['id']
        s.work_once('w-test')
        self.assertEqual(s.read(run_id)['library']['state'], 'waiting')
        self.assertEqual(sql('select count(*) from library_entry'), [(0,)])
        s.work_once('w-test')
        got = s.read(run_id)
        self.assertEqual(got['library']['state'], 'entered')
        self.assertEqual(sql('select reason, title from library_entry'),
                         [('consent', 'Guidance Act')])
        self.assertEqual(sql('select visibility from analysis_run'), [('library',)])

    def test_consent_at_the_finish(self):
        s = make_store()
        run_id = s.start(MEASURE, 'plain')['id']
        run_through(s, run_id)
        summary, refusal = s.consent(run_id, True)
        self.assertIsNone(refusal)
        self.assertEqual(summary['library']['state'], 'entered')
        self.assertIsNone(s.consent('nope', True))
        self.assertIsNone(s.consent('11111111-1111-1111-1111-111111111111', True))

    def test_a_measure_from_govinfo_enters_without_being_asked(self):
        s = make_store()
        run_id = s.start(MEASURE, 'plain',
                         source='https://www.govinfo.gov/app/details/BILLS-119s5653is')['id']
        got = run_through(s, run_id)
        self.assertEqual(got['library']['state'], 'entered')
        self.assertEqual(sql('select source from analysis_run'), [('official',)])
        self.assertEqual(sql('select reason from library_entry'), [('official',)])

    FETCHED = {'measure_id': '119-s-5653', 'text_version_id': '119-s-5653-is',
               'citation': 'S. 5653', 'version': 'is', 'version_name': 'Introduced in Senate',
               'source': 'govinfo', 'source_id': 'BILLS-119s5653is',
               'url': 'https://www.govinfo.gov/content/pkg/BILLS-119s5653is/xml/'
                      'BILLS-119s5653is.xml',
               'public': True}

    def assert_entered_with_citation(self, s, run_id):
        got = s.read(run_id)
        self.assertEqual(got['library']['state'], 'entered')
        self.assertEqual(got['library']['source'], 'official')
        self.assertEqual(sql('select subject_ref, source from analysis_run '
                             'where run_id = %s', run_id), [('119-s-5653-is', 'official')])
        self.assertEqual(sql('select reason from library_entry'), [('official',)])
        listing = s.library_list()
        self.assertEqual(len(listing), 1)
        self.assertEqual(listing[0]['citation'], 'S. 5653')
        self.assertEqual(listing[0]['version_name'], 'Introduced in Senate')
        self.assertEqual(listing[0]['text_version_id'], '119-s-5653-is')
        self.assertEqual(listing[0]['source_url'], self.FETCHED['url'])
        entry = s.library_read(listing[0]['id'])
        self.assertEqual(entry['citation'], 'S. 5653')
        self.assertEqual(entry['result']['source'], self.FETCHED)
        return got

    def test_a_fetched_bill_enters_on_its_own_with_its_citation_and_file(self):
        """What POST /analyses passes for a link or a number: the fetch's source
        record, `public: true`, and no consent."""
        s = make_store()
        run_id = s.start(MEASURE, 'plain', source=self.FETCHED, public=True)['id']
        self.assertEqual(sql("select payload -> 'source' ->> 'url' from job"),
                         [(self.FETCHED['url'],)])
        run_through(s, run_id)
        got = self.assert_entered_with_citation(s, run_id)
        self.assertFalse(got['library']['consent'])

    def test_the_source_record_alone_makes_a_text_official(self):
        """`public: true` inside the record is enough, without the `public` argument."""
        s = make_store()
        run_id = s.start(MEASURE, 'plain', source=self.FETCHED)['id']
        run_through(s, run_id)
        self.assert_entered_with_citation(s, run_id)

    def test_pasted_text_of_the_same_words_stays_private_until_fetched(self):
        """Pasted is an upload, even word for word an official text. A later fetch
        of the same text is the same analysis (the same subject_hash): it finds the
        run, makes it official, and gives it the text version and the source."""
        s = make_store()
        run_id = s.start(MEASURE, 'plain')['id']
        got = run_through(s, run_id)
        self.assertEqual(got['library']['state'], 'private')
        self.assertNotIn('source', got['result'])
        again = s.start(MEASURE, 'plain', source=self.FETCHED, public=True)
        self.assertTrue(again['existing'])
        self.assertEqual(again['id'], run_id)
        self.assertEqual(sql("select count(*) from job where kind = 'analysis'"), [(1,)])
        self.assert_entered_with_citation(s, run_id)

    def test_a_fetch_that_finds_a_queued_paste_gives_it_the_source(self):
        s = make_store()
        run_id = s.start(MEASURE, 'plain')['id']
        again = s.start(MEASURE, 'plain', source=self.FETCHED, public=True)
        self.assertEqual(again['id'], run_id)
        run_through(s, run_id)
        self.assert_entered_with_citation(s, run_id)

    def test_a_paste_that_finds_a_fetched_run_changes_nothing(self):
        s = make_store()
        run_id = s.start(MEASURE, 'plain', source=self.FETCHED, public=True)['id']
        run_through(s, run_id)
        again = s.start(MEASURE, 'plain')
        self.assertTrue(again['existing'])
        self.assertEqual(again['id'], run_id)
        self.assert_entered_with_citation(s, run_id)

    def test_an_entry_is_permanent(self):
        s = make_store()
        run_id = s.start(MEASURE, 'plain', consent=True)['id']
        run_through(s, run_id)
        summary, refusal = s.consent(run_id, False)
        self.assertIn('permanent', refusal)
        self.assertEqual(sql('select library_consent from analysis_run'), [(True,)])
        for statement in ('delete from library_entry',
                          "update library_entry set title = 'x'",
                          'delete from analysis_result',
                          "update analysis_result set written_at = now()",
                          'delete from analysis_run'):
            self.assertRaises(psycopg.Error, sql, statement)
        self.assertEqual(sql('select count(*) from library_entry'), [(1,)])

    def test_the_list_and_an_entry_show_output_only(self):
        s = make_store()
        run_id = s.start(MEASURE, 'plain', consent=True)['id']
        run_through(s, run_id)
        listing = s.library_list()
        self.assertEqual(len(listing), 1)
        self.assertNotEqual(listing[0]['id'], run_id)
        self.assertEqual(listing[0]['registers'], ['plain', 'professional'])
        entry = s.library_read(listing[0]['id'])
        self.assertEqual(entry['state'], 'done')
        self.assertNotIn('quote', entry['result'])
        self.assertEqual(entry['result']['parts']['conflicts']['conflicts'], [])
        self.assertIsNone(s.library_read(run_id))
        self.assertIsNone(s.library_read('nope'))

    def test_one_text_is_one_entry(self):
        s = make_store()
        plain = s.start(MEASURE, 'plain', consent=True)['id']
        pro = s.start(MEASURE, 'professional', consent=True)['id']
        self.assertNotEqual(plain, pro)
        for _ in range(4):
            s.work_once('w-test')
        self.assertEqual(sql('select count(*) from library_entry'), [(1,)])
        # Both say the text is in the library, at the one entry.
        entries = set(s.read(r)['library'].get('entry') for r in (plain, pro))
        self.assertEqual(len(entries), 1)
        self.assertEqual(entries, set(e['address'] for e in s.library_list()))


if __name__ == '__main__':
    unittest.main()
