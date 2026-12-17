"""The second register, written in the background, and the example library (D105).

Project lead, November 18, 2026: "quietly in the background, before the bill is
populated into the example library, that's second version, whatever is
remaining shall be written, and then the example will forever live in the
example library. ... Uploaders consent if it's their own draft, but if it is
being called from congress.gov, it's automatically put into the example library
because it's already publicly available information."

What these hold, with stub models and no database:

  - the writing step runs once more, for the other register, from the same
    findings and their substance, after the reader has their result;
  - a finding held in one register is held in both;
  - an analysis enters the library only when both registers exist, and then
    only if its text is official or its uploader consented;
  - when the run's input does not say where the text came from, it is private;
  - an entry is permanent and shows output only.

The same rules against a real PostgreSQL are in tests/store_db_check.py, and
over HTTP in tests/web_api_check.py.
"""
import unittest as _unittest
raise _unittest.SkipTest("Needs the knowledge index or the current-law data, which are not in this public copy. It runs on every change in the project's private repository.")
import json
import os
import re
import sys
import threading
import time
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'api'))
sys.path.insert(0, os.path.join(ROOT, 'tests'))
import durable  # noqa: E402
import library  # noqa: E402
import live  # noqa: E402
import model as model_mod  # noqa: E402
import pipeline  # noqa: E402
from test_durable import MEASURE, Counting  # noqa: E402

REGISTER_LINE = re.compile(r'WRITE IN THIS REGISTER: (\w+)')


class InBoth(Counting):
    """The counting stub, whose writing step writes each finding in the register it is told.

    `hold` names findings to hold in one register; `block` is an event the
    second register's call waits on, to see what a reader sees meanwhile.
    """

    def __init__(self, hold=None, block=None, **kw):
        Counting.__init__(self, **kw)
        self.hold = hold or {}
        self.block = block
        self.registers = []

    def complete(self, request):
        if request.step != 'P11':
            return Counting.complete(self, request)
        register = REGISTER_LINE.search(request.prompt).group(1)
        with self.lock:
            self.registers.append(register)
            self.asked.append((request.step, request.unit))
        if self.fail and self.fail(request.step, request.unit):
            raise model_mod.ModelUnavailable('no reply this time')
        with self.lock:
            self.calls.append({'step': 'P11', 'unit': '', 'cost_usd': 0.01})
        if self.block is not None and len(self.registers) > 1:
            self.block.wait(5)
        ids = sorted(set(re.findall(r'P0[46]/[a-z0-9/]+/\d+', request.prompt)))
        held = [i for i in ids if self.hold.get(i) == register]
        return json.dumps({'written': [{'id': i, 'text': '%s text for %s' % (register, i)}
                                       for i in ids if i not in held],
                           'held': [{'id': i, 'why': 'It cannot be said that way.'}
                                    for i in held]})


def finished(register='plain', findings=None):
    """A stored result as `analyse` returns it, cut down to what this module reads."""
    if findings is None:
        findings = [{'claim_id': 'P04/sec2/a/1', 'title': 'No penalty',
                     'substance': 'The deadline has no consequence.',
                     'text': '%s words' % register, 'severity': 'minor'},
                    {'claim_id': 'P04/sec3/a/1', 'title': 'No date',
                     'substance': 'The report has no date.', 'text': '%s more' % register,
                     'severity': 'critical'}]
    return {'state': 'done', 'register': register, 'text': MEASURE,
            'subject_hash': 'h1', 'findings': findings, 'held_by_writing': {},
            'parts': {'classification': {'short': 'Guidance Act'},
                      'conflicts': {'conflicts': [{'name': 'A Person'}], 'conf_note': ''}},
            'quote': {'quoted_cents': 700}, 'settled': {'charged_cents': 194},
            'actual_cost_usd': 1.94}


class TheOtherRegister(unittest.TestCase):

    def test_each_register_has_one_other(self):
        self.assertEqual(library.other_register('plain'), 'professional')
        self.assertEqual(library.other_register('professional'), 'plain')
        self.assertRaises(ValueError, library.other_register, 'breezy')

    def test_the_writing_step_runs_once_for_the_register_not_chosen(self):
        the_model = InBoth()
        second = library.write_other(finished('plain'), the_model)
        self.assertEqual(the_model.registers, ['professional'])
        self.assertEqual(second['register'], 'professional')
        self.assertEqual(second['status'], 'complete')
        self.assertEqual(second['written']['P04/sec2/a/1'], 'professional text for P04/sec2/a/1')
        self.assertEqual(second['cost_usd'], 0.01)

    def test_it_is_given_the_same_substance_and_nothing_written_in_the_first(self):
        the_model = InBoth()
        library.write_other(finished('plain'), the_model)
        # One batch of at most pipeline.WRITING_BATCH findings (D131).
        self.assertEqual(the_model.asked, [('P11', 'write-01')])
        items = library.writing_input(finished('plain'))
        self.assertEqual(items[0], {'id': 'P04/sec2/a/1', 'title': 'No penalty',
                                    'substance': 'The deadline has no consequence.'})
        self.assertNotIn('text', items[0])

    def test_the_prompt_carries_the_substance_and_names_the_other_register(self):
        seen = []

        class Watch(InBoth):
            def complete(self, request):
                seen.append(request.prompt)
                return InBoth.complete(self, request)

        library.write_other(finished('professional'), Watch())
        self.assertIn('WRITE IN THIS REGISTER: plain', seen[0])
        self.assertNotIn('WRITE IN THIS REGISTER: professional', seen[0])
        self.assertIn('The deadline has no consequence.', seen[0])
        self.assertNotIn('professional words', seen[0])

    def test_a_result_with_nothing_shown_needs_no_call(self):
        the_model = InBoth()
        second = library.write_other(finished('plain', findings=[]), the_model)
        self.assertEqual(second['status'], 'complete')
        self.assertEqual(the_model.asked, [])

    def test_a_reply_that_did_not_come_is_reported_for_a_retry(self):
        second = library.write_other(finished(), InBoth(fail=lambda s, u: s == 'P11'))
        self.assertEqual(second['status'], 'no_reply')

    def test_a_finding_the_step_did_not_write_counts_as_held(self):
        class Skips(InBoth):
            def complete(self, request):
                return json.dumps({'written': [{'id': 'P04/sec2/a/1', 'text': 'Words.'}],
                                   'held': []})
        second = library.write_other(finished(), Skips())
        self.assertIn('P04/sec3/a/1', second['held'])
        self.assertIn('did not write it', second['held']['P04/sec3/a/1'])


class AFindingHeldInOneIsHeldInBoth(unittest.TestCase):

    def test_both_registers_are_carried_and_the_chosen_one_stays_the_text(self):
        result = finished('plain')
        both = library.combine(result, library.write_other(result, InBoth()))
        self.assertEqual(both['registers'], ['plain', 'professional'])
        self.assertTrue(library.has_both(both))
        f = both['findings'][0]
        self.assertEqual(f['text'], 'plain words')
        self.assertEqual(f['texts'], {'plain': 'plain words',
                                      'professional': 'professional text for P04/sec2/a/1'})
        self.assertEqual(both['register'], 'plain')

    def test_a_finding_held_in_the_second_register_is_shown_in_the_analysts_words(self):
        # D137: nothing is withheld for how it reads (D84); before, it was taken out.
        result = finished('plain')
        second = library.write_other(result, InBoth(hold={'P04/sec3/a/1': 'professional'}))
        both = library.combine(result, second)
        self.assertEqual([f['claim_id'] for f in both['findings']],
                         ['P04/sec2/a/1', 'P04/sec3/a/1'])
        held = next(f for f in both['findings'] if f['claim_id'] == 'P04/sec3/a/1')
        self.assertTrue(held['texts']['professional'])
        self.assertIn('P04/sec3/a/1', both['held_by_writing'])
        self.assertIn('professional register', both['held_by_writing']['P04/sec3/a/1'])
        self.assertEqual(both['second_register']['held'], ['P04/sec3/a/1'])

    def test_a_finding_held_in_the_first_register_is_never_sent_to_the_second(self):
        """It is not in `findings` at all (analyse leaves it out), so it is held in both."""
        result = finished('plain', findings=[finished()['findings'][0]])
        result['held_by_writing'] = {'P04/sec3/a/1': 'It cannot be said plainly.'}
        the_model = InBoth()
        both = library.combine(result, library.write_other(result, the_model))
        self.assertIn('P04/sec3/a/1', both['held_by_writing'])
        self.assertEqual([f['claim_id'] for f in both['findings']], ['P04/sec2/a/1'])


class WhereTheTextCameFrom(unittest.TestCase):

    def test_nothing_said_is_an_upload_and_stays_private(self):
        self.assertEqual(library.origin_of(), library.UPLOAD)
        self.assertEqual(library.origin_of(None, None), library.UPLOAD)
        self.assertIsNone(library.library_reason(library.origin_of(), False))

    def test_congress_gov_and_govinfo_gov_are_official(self):
        for source in ('congress.gov', 'govinfo.gov', 'https://www.congress.gov/bill/119/s/5653',
                       'https://www.govinfo.gov/app/details/BILLS-119s5653is', 'GovInfo.gov'):
            self.assertEqual(library.origin_of(source), library.OFFICIAL, source)

    def test_a_look_alike_host_is_not_official(self):
        for source in ('notcongress.gov', 'https://congress.gov.example.com/x', 'upload',
                       'congress', '', 7):
            self.assertEqual(library.origin_of(source), library.UPLOAD, source)

    def test_public_true_is_official_and_anything_else_is_not(self):
        self.assertEqual(library.origin_of(public=True), library.OFFICIAL)
        for value in (False, 'true', 1, None):
            self.assertEqual(library.origin_of(public=value), library.UPLOAD, value)

    def test_the_fetchers_source_record_is_official(self):
        """api/fetch_text.py's record for a link or a bill number says public: true."""
        record = {'text_version_id': '119-s-5653-is', 'source': 'govinfo',
                  'url': 'https://www.govinfo.gov/content/pkg/BILLS-119s5653is/xml/x.xml',
                  'public': True}
        self.assertEqual(library.origin_of(record), library.OFFICIAL)
        self.assertEqual(library.origin_of(dict(record, public=None)), library.OFFICIAL)
        self.assertEqual(library.origin_of({'source': 'congress.gov'}), library.OFFICIAL)
        for record in ({}, {'public': 'true'}, {'url': 'https://example.com/congress.gov'},
                       {'source': 'govinfo', 'public': False}):
            self.assertEqual(library.origin_of(record), library.UPLOAD, record)

    def test_an_entry_of_a_fetched_text_shows_its_citation_and_file(self):
        result = {'register': 'plain', 'registers': ['plain', 'professional'],
                  'source': {'citation': 'S. 5653', 'version_name': 'Introduced in Senate',
                             'text_version_id': '119-s-5653-is', 'title': 'A bill.',
                             'url': 'https://www.govinfo.gov/x.xml', 'public': True}}
        row = library.entry_summary('e', '', 'official', 1, result)
        self.assertEqual(row['citation'], 'S. 5653')
        self.assertEqual(row['version_name'], 'Introduced in Senate')
        self.assertEqual(row['text_version_id'], '119-s-5653-is')
        self.assertEqual(row['source_url'], 'https://www.govinfo.gov/x.xml')
        self.assertEqual(library.title_of(result), 'A bill.')
        pasted = library.entry_summary('e', 'T', 'consent', 1, {'register': 'plain'})
        self.assertNotIn('citation', pasted)
        self.assertNotIn('source_url', pasted)

    def test_who_may_enter(self):
        self.assertEqual(library.library_reason(library.OFFICIAL, False), 'official')
        self.assertEqual(library.library_reason(library.UPLOAD, True), 'consent')
        self.assertIsNone(library.library_reason(library.UPLOAD, False))
        self.assertIsNone(library.library_reason(library.UPLOAD, 'yes'))

    def test_what_a_read_says(self):
        self.assertEqual(library.describe('upload', False, 'coming')['state'], 'private')
        self.assertEqual(library.describe('upload', True, 'coming')['state'], 'waiting')
        self.assertEqual(library.describe('official', False, 'failed')['state'], 'blocked')
        entered = library.describe('official', False, 'ready', 'e1')
        self.assertEqual((entered['state'], entered['entry']), ('entered', '/library/e1'))

    def test_register_states_while_pending_and_after(self):
        self.assertEqual(library.register_states(finished('plain'), 'coming'),
                         {'plain': 'ready', 'professional': 'coming'})
        self.assertEqual(library.register_states(finished('plain'), 'failed'),
                         {'plain': 'ready', 'professional': 'failed'})
        both = dict(finished('plain'), registers=['plain', 'professional'])
        self.assertEqual(library.register_states(both, 'ready'),
                         {'plain': 'ready', 'professional': 'ready'})


class AReadIsOneSnapshot(unittest.TestCase):
    """A read of a run pairs its result with the register states that match it.

    The second register replaces the result and is marked ready under the
    library's lock, so the summary is taken under that lock too. Without it the
    web test of both registers failed about one run in three (review of M2 step 6).
    """

    def test_the_summary_is_taken_while_the_second_register_cannot_land(self):
        shelf = library.MemoryLibrary()
        run = live.Run('r1', 'plain', 10)
        run.state, run.result = live.DONE, {'register': 'plain', 'findings': []}
        shelf.note(run.id, library.UPLOAD, False)
        taken = run.summary
        held = []

        def summary():
            held.append(not shelf.lock.acquire(blocking=False))
            if not held[-1]:
                shelf.lock.release()
            return taken()
        run.summary = summary
        got, described = shelf.read_run(run)
        self.assertEqual(held, [True])
        self.assertIs(got['result'], run.result)
        self.assertIn('register_states', described)


class AnEntryShowsOutputOnly(unittest.TestCase):

    def test_the_price_is_not_public(self):
        shown = library.public_result(finished())
        for key in library.NOT_PUBLIC:
            self.assertNotIn(key, shown)
        self.assertEqual(shown['findings'], finished()['findings'])

    def test_conflicts_of_interest_are_shown_with_their_names(self):
        # D80, "We want to be precise about names", and D119: no hold.
        result = finished()
        result.setdefault('parts', {})['conflicts'] = {
            'conflicts': [{'who': 'A named official', 'claim': 'A documented tie.'}],
            'conf_note': ''}
        shown = library.public_result(result)
        self.assertEqual(shown['parts']['conflicts'], result['parts']['conflicts'])
        self.assertEqual(shown['held_for_review'], [])

    def test_an_entry_has_no_events_address(self):
        view = library.entry_view('e1', 'Guidance Act', 'official', '2026-11-18',
                                  dict(finished(), registers=['plain', 'professional']))
        self.assertEqual(view['state'], 'done')
        self.assertNotIn('events', view)
        self.assertEqual(view['counts'], {'critical': 1, 'significant': 0, 'minor': 1})
        self.assertEqual(view['source'], 'official')
        self.assertEqual(view['address'], '/library/e1')


def wait_for(check, seconds=5.0):
    end = time.time() + seconds
    while time.time() < end:
        got = check()
        if got:
            return got
        time.sleep(0.01)
    raise AssertionError('the condition was not met in time')


class InMemory(unittest.TestCase):
    """The in-memory store `api/web.py` uses by default, end to end with a stub model."""

    def setUp(self):
        os.environ['LRT_CONCURRENCY'] = '1'
        self.model = InBoth()
        self.store = live.MemoryStore(live.Registry(), lambda: self.model)

    def tearDown(self):
        os.environ.pop('LRT_CONCURRENCY', None)

    def start(self, register='plain', **kw):
        return self.store.start(MEASURE, register, index_version='idx-test', **kw)['id']

    def both(self, run_id):
        return wait_for(lambda: (self.store.read(run_id).get('register_states') or {})
                        .get('professional') == 'ready' and self.store.read(run_id))

    def test_the_stored_result_carries_both_registers(self):
        run_id = self.start()
        got = self.both(run_id)
        self.assertEqual(got['register_states'], {'plain': 'ready', 'professional': 'ready'})
        finding = got['result']['findings'][0]
        self.assertEqual(sorted(finding['texts']), ['plain', 'professional'])
        self.assertEqual(self.model.registers, ['plain', 'professional'])

    def test_the_reader_is_not_kept_waiting_and_the_live_screen_never_shows_it(self):
        block = threading.Event()
        self.model = InBoth(block=block)
        run_id = self.start()
        q = self.store.live(run_id).watch()
        events = []
        while True:
            item = q.get(timeout=5)
            if item is live.END:
                break
            events.append(item)
        # The run is done and its stream has ended while the second register
        # is still being written.
        self.assertEqual(events[-1]['event'], 'done')
        got = wait_for(lambda: len(self.model.registers) == 2 and self.store.read(run_id))
        self.assertEqual(got['state'], 'done')
        self.assertEqual(got['register_states']['professional'], 'coming')
        self.assertNotIn('texts', got['result']['findings'][0])
        steps = [e['data'].get('step') for e in events if e['event'] == 'step_started']
        self.assertEqual(steps.count('P11'), 1)
        self.assertRaises(live.Finished, self.store.live(run_id).watch)
        block.set()
        self.both(run_id)

    def test_an_upload_without_consent_stays_private(self):
        run_id = self.start()
        got = self.both(run_id)
        self.assertEqual(got['library']['state'], 'private')
        self.assertEqual(self.store.library_list(), [])

    def test_an_upload_with_consent_enters_once_both_registers_exist(self):
        run_id = self.start(consent=True)
        got = wait_for(lambda: self.store.read(run_id)['library']['state'] == 'entered'
                       and self.store.read(run_id))
        listing = self.store.library_list()
        self.assertEqual(len(listing), 1)
        self.assertEqual(got['library']['entry'], listing[0]['address'])
        self.assertEqual(listing[0]['title'], 'Guidance Act')
        self.assertEqual(listing[0]['registers'], ['plain', 'professional'])
        self.assertNotEqual(listing[0]['id'], run_id)

    def test_consent_at_the_finish_enters_it(self):
        run_id = self.start()
        self.both(run_id)
        summary, refusal = self.store.consent(run_id, True)
        self.assertIsNone(refusal)
        self.assertEqual(summary['library']['state'], 'entered')

    def test_consent_before_the_second_register_waits_for_it(self):
        block = threading.Event()
        self.model = InBoth(block=block)
        run_id = self.start()
        wait_for(lambda: len(self.model.registers) == 2)
        summary, _ = self.store.consent(run_id, True)
        self.assertEqual(summary['library']['state'], 'waiting')
        self.assertEqual(self.store.library_list(), [])
        block.set()
        wait_for(lambda: self.store.read(run_id)['library']['state'] == 'entered')

    def test_a_measure_from_congress_gov_enters_without_being_asked(self):
        run_id = self.start(source='https://www.congress.gov/bill/119th-congress/senate-bill/5653')
        wait_for(lambda: self.store.read(run_id)['library']['state'] == 'entered')
        self.assertEqual(self.store.library_list()[0]['source'], 'official')

    def test_an_entry_is_permanent(self):
        run_id = self.start(consent=True)
        wait_for(lambda: self.store.read(run_id)['library']['state'] == 'entered')
        summary, refusal = self.store.consent(run_id, False)
        self.assertIn('permanent', refusal)
        self.assertEqual(summary['library']['state'], 'entered')
        self.assertEqual(len(self.store.library_list()), 1)

    def test_consent_can_be_taken_back_before_it_enters(self):
        block = threading.Event()
        self.model = InBoth(block=block)
        run_id = self.start(consent=True)
        wait_for(lambda: len(self.model.registers) == 2)
        _, refusal = self.store.consent(run_id, False)
        self.assertIsNone(refusal)
        block.set()
        self.both(run_id)
        self.assertEqual(self.store.read(run_id)['library']['state'], 'private')
        self.assertEqual(self.store.library_list(), [])

    def test_a_failed_second_register_never_enters(self):
        self.model = InBoth(fail=lambda s, u: s == 'P11' and len(self.model.registers) > 1)
        run_id = self.start(consent=True)
        got = wait_for(lambda: (self.store.read(run_id).get('register_states') or {})
                       .get('professional') == 'failed' and self.store.read(run_id))
        self.assertEqual(got['library']['state'], 'blocked')
        self.assertEqual(self.store.library_list(), [])

    def test_the_entry_reads_as_output_with_both_registers_and_no_conflicts(self):
        run_id = self.start(consent=True)
        got = wait_for(lambda: self.store.read(run_id)['library'].get('entry'))
        entry = self.store.library_read(got.split('/')[-1])
        self.assertEqual(entry['state'], 'done')
        self.assertEqual(entry['register_states'], {'plain': 'ready', 'professional': 'ready'})
        self.assertNotIn('quote', entry['result'])
        self.assertEqual(entry['result']['parts']['conflicts']['conflicts'], [])
        self.assertIsNone(self.store.library_read(run_id))
        self.assertIsNone(self.store.library_read('nope'))

    def test_one_text_is_one_entry(self):
        first = self.start(consent=True)
        wait_for(lambda: self.store.read(first)['library']['state'] == 'entered')
        second = self.start('professional', consent=True)
        wait_for(lambda: (self.store.read(second).get('register_states') or {})
                 .get('plain') == 'ready')
        self.assertEqual(len(self.store.library_list()), 1)


class SecondOps(object):
    """The four operations `durable.process_second` uses, in memory."""

    def __init__(self, result):
        self.result = result
        self.outcomes = []

    def stored_result(self, run_id):
        return json.loads(json.dumps(self.result)) if self.result is not None else None

    def retry(self, job_id, reason, delay):
        self.outcomes.append(('retry', reason, delay))

    def fail_second(self, job_id, run_id, register, reason):
        self.outcomes.append(('failed', register, reason))

    def finish_second(self, job_id, run_id, register, combined, second):
        self.outcomes.append(('complete', register, combined, second))


def second_job(attempts=1, max_attempts=5, register='professional'):
    return {'job_id': 'job-2', 'attempts': attempts, 'max_attempts': max_attempts,
            'kind': durable.SECOND_KIND,
            'payload': durable.second_payload('run-1', register)}


class TheBackgroundJob(unittest.TestCase):

    def test_it_writes_the_register_it_was_queued_for(self):
        ops = SecondOps(finished('plain'))
        the_model = InBoth()
        self.assertEqual(durable.process_second(second_job(), ops, lambda: the_model),
                         'complete')
        outcome, register, combined, second = ops.outcomes[0]
        self.assertEqual((outcome, register), ('complete', 'professional'))
        self.assertTrue(library.has_both(combined))
        self.assertEqual(the_model.registers, ['professional'])
        self.assertEqual(sorted(second['written']), ['P04/sec2/a/1', 'P04/sec3/a/1'])

    def test_a_reply_that_did_not_come_is_retried_then_failed(self):
        failing = InBoth(fail=lambda s, u: True)
        ops = SecondOps(finished('plain'))
        self.assertEqual(durable.process_second(second_job(1), ops, lambda: failing), 'retry')
        self.assertEqual(ops.outcomes[0][0], 'retry')
        self.assertEqual(durable.process_second(second_job(5), ops, lambda: failing),
                         'failed')
        self.assertEqual(ops.outcomes[1][:2], ('failed', 'professional'))

    def test_an_error_is_retried_like_an_analysis(self):
        def broken():
            raise RuntimeError('no credential')
        ops = SecondOps(finished('plain'))
        self.assertEqual(durable.process_second(second_job(), ops, broken), 'retry')
        self.assertIn('no credential', ops.outcomes[0][1])

    def test_a_register_already_written_is_not_paid_for_again(self):
        done = dict(finished('plain'), registers=['plain', 'professional'])
        ops = SecondOps(done)
        the_model = InBoth()
        self.assertEqual(durable.process_second(second_job(), ops, lambda: the_model),
                         'complete')
        self.assertEqual(the_model.asked, [])
        self.assertIsNone(ops.outcomes[0][3])

    def test_no_stored_result_fails_with_a_reason(self):
        ops = SecondOps(None)
        self.assertEqual(durable.process_second(second_job(), ops, InBoth), 'failed')
        self.assertIn('no stored result', ops.outcomes[0][2])

    def test_it_is_queued_below_every_analysis(self):
        self.assertLess(durable.SECOND_PRIORITY, 10)
        self.assertNotEqual(durable.SECOND_KIND, durable.KIND)


class TheDocs(unittest.TestCase):

    def test_the_spec_says_the_second_register_and_the_library_are_built(self):
        with open(os.path.join(ROOT, 'docs', 'spec-live-analysis.md'), encoding='utf-8') as h:
            spec = h.read()
        section = spec.split('## 10.')[1]
        self.assertIn('api/library.py', section)
        self.assertIn('007_library.sql', section)
        self.assertNotIn('Not built yet', section)

    def test_the_writing_step_is_the_only_one_run_again(self):
        self.assertEqual(library.WRITING_STEP, 'P11')
        self.assertEqual(library.REGISTERS, pipeline.REGISTERS)


if __name__ == '__main__':
    unittest.main()
