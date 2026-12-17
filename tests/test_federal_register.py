"""Executive orders and presidential memoranda, searched and read live (D152, D153).

The project lead: executive orders are never downloaded, "we would need to
search for them live" (D152); a finding citing one is checked against it, and
the search behind a claim of absence also searches the Federal Register, at
most 4 per claim; orders and memoranda only; a revoked one is "Not current
law; label it" (D153). These hold, against answers recorded from the live
Federal Register on November 27, 2026 (`tests/data/federal-register/`), and
never touch the network. D155 then settled what D153 left open: superseded and
rescinded are "Same as revoked"; revoked or superseded in part is "Not current
law"; for an order revoked and reinstated, "Latest event decides"; and a
memorandum never carries weight, because its status cannot be confirmed.

  the client     searches executive orders and memoranda only, never
                 proclamations; records number, dates, citation, address, the
                 hash of the text read, and what revoked or amended it
  PL             a finding citing an order is checked against the order's own
                 text: numbered lines, the tool's own quote, a separate
                 checker, gates 6 to 8; a revoked order supports nothing and
                 the finding is labeled with what revoked it and when
  P10            one live search per claim, at most 4 documents offered,
                 revoked ones never offered, and the bounded wording names the
                 Federal Register search and its date
"""
import unittest as _unittest
raise _unittest.SkipTest("Needs the knowledge index or the current-law data, which are not in this public copy. It runs on every change in the project's private repository.")
import copy
import hashlib
import json
import os
import shutil
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'api'))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import analyse  # noqa: E402
import build_corpus  # noqa: E402
import current_law  # noqa: E402
import federal_register as fr  # noqa: E402
import fetch_text  # noqa: E402
import gates  # noqa: E402
import law_check  # noqa: E402
import model as model_mod  # noqa: E402
import pipeline  # noqa: E402

DATA = os.path.join(ROOT, 'tests', 'data', 'federal-register')
FIXTURES = os.path.join(ROOT, 'tests', 'data', 'current-law')
TMP = None
CORPUS = None

EO_14432_TEXT = 'https://www.federalregister.gov/documents/full_text/text/2026/10/02/2026-20319.txt'


def setUpModule():
    global TMP, CORPUS
    TMP = tempfile.mkdtemp()
    path = build_corpus.build_from_fixtures(FIXTURES, os.path.join(TMP, 'fixture.sqlite'))
    CORPUS = current_law.Corpus(path)


def tearDownModule():
    shutil.rmtree(TMP, ignore_errors=True)


def recorded():
    with open(os.path.join(DATA, 'manifest.json'), encoding='utf-8') as handle:
        return json.load(handle)['answers']


class Recorded(object):
    """The Federal Register as it answered on November 27, 2026. Never the network."""

    def __init__(self, override=None, status=None):
        self.answers = recorded()
        self.override = override or {}
        self.status = status
        self.asked = []

    def get(self, url, headers=None):
        self.asked.append(url)
        if self.status is not None:
            return fetch_text.Response(self.status, url, 'application/json', b'')
        for marker, body in self.override.items():
            if marker in url:
                return fetch_text.Response(200, url, 'application/json', body)
        if url not in self.answers:
            raise AssertionError('no recorded answer for %s' % url)
        answer = self.answers[url]
        with open(os.path.join(DATA, answer['file']), 'rb') as handle:
            return fetch_text.Response(answer['status'], url, answer['content_type'],
                                       handle.read())


def client(**options):
    return fr.Client(Recorded(**options), sleep=lambda s: None)


def search_with_revoked_first():
    """The recorded privacy search with EO 14110, which EO 14148 revoked, put first."""
    answers = recorded()
    search = next(u for u in answers if 'conditions%5Bterm%5D' in u)
    revoked = next(u for u in answers if 'executive_order_numbers' in u and '14110' in u)
    with open(os.path.join(DATA, answers[search]['file']), 'rb') as handle:
        payload = json.loads(handle.read().decode('utf-8'))
    with open(os.path.join(DATA, answers[revoked]['file']), 'rb') as handle:
        payload['results'].insert(0, json.loads(handle.read().decode('utf-8'))['results'][0])
    return {'conditions%5Bterm%5D': json.dumps(payload).encode('utf-8')}


# ------------------------------------------------------------------ the client

class CitationsAreReadByForm(unittest.TestCase):

    def test_the_forms_a_finding_uses(self):
        self.assertEqual(fr.citations_in(
            'Under Executive Order 14110, E.O. 13957, EO 14148, Executive Order No. 12866 '
            'and the Presidential Memorandum of January 20, 2025, and a memorandum dated '
            'March 13, 2023.'),
            ['Executive Order 14110', 'Executive Order 13957', 'Executive Order 14148',
             'Executive Order 12866', 'Memorandum of 2025-01-20', 'Memorandum of 2023-03-13'])

    def test_lower_case_eo_and_an_unnamed_memorandum_are_not_citations(self):
        self.assertEqual(fr.citations_in('a geo 2024 rule and an OMB Memorandum M-22-09'), [])

    def test_a_finding_citing_an_order_goes_to_the_check_of_statements_of_law(self):
        self.assertTrue(law_check.needs_check(
            {'title': 'x', 'substance': 'Executive Order 14432 already requires this.'}))
        self.assertEqual(law_check.fr_citations({'substance': 'x', 'outside_law': ['EO 14110']}),
                         ['Executive Order 14110'])


class DispositionNotes(unittest.TestCase):

    def test_revoked_by_is_read_with_what_revoked_it_and_when(self):
        events = fr.dispositions('See: EO 12250, November 2, 1980\r\n'
                                 'Revoked by: EO 14148, January 20, 2025')
        revoked = [e for e in events if e['label'] == 'revoked by']
        self.assertEqual(revoked, [{'label': 'revoked by', 'by': 'Executive Order 14148',
                                    'date': '2025-01-20', 'raw': 'EO 14148, January 20, 2025'}])
        status = fr.status_of({'executive_order_number': '14110', 'dispositions': events})
        self.assertEqual(status['status'], 'revoked')
        self.assertEqual(status['label'], 'Executive Order 14110 was revoked by Executive Order '
                                          '14148 on January 20, 2025, so it is not current law.')

    def test_an_amended_order_is_current_law_as_amended(self):
        status = fr.status_of({'executive_order_number': '13957', 'disposition_notes':
                               'Amended by: EO 14171, January 21, 2025; EO 14410, June 3, 2026'})
        self.assertEqual(status['status'], 'current')
        self.assertIn('as amended by Executive Order 14171 (January 21, 2025)', status['label'])
        self.assertEqual(len(status['amended_by']), 2)

    def test_old_notes_with_labels_run_together_and_partial_labels_are_kept(self):
        events = fr.dispositions('Amends: EO 12345 ;  Revoked (in part) by: EO 13316, '
                                 'September 17, 2003\r\nSuperseded by (in part): EO 14397, '
                                 'March 3, 2026')
        labels = [e['label'] for e in events]
        self.assertEqual(labels, ['amends', 'revoked in part by', 'superseded in part by'])

    def test_nothing_in_a_note_is_lost(self):
        events = fr.dispositions('Note: printed twice\r\nSee: Notice of March 24, 2026 '
                                 '(91 FR 15511)')
        self.assertEqual([e['raw'] for e in events],
                         ['printed twice', 'Notice of March 24, 2026 (91 FR 15511)'])


def order(notes, number='13957'):
    return fr.status_of({'executive_order_number': number, 'subtype': 'Executive Order',
                         'disposition_notes': notes})


class D155WhatIsNotCurrentLaw(unittest.TestCase):

    def test_superseded_and_rescinded_are_the_same_as_revoked(self):
        superseded = order('Superseded by: EO 14397, March 3, 2026', '14090')
        self.assertEqual(superseded['status'], 'revoked')
        self.assertEqual(superseded['label'], 'Executive Order 14090 was superseded by '
                         'Executive Order 14397 on March 3, 2026, so it is not current law.')
        rescinded = order('Rescinded by: EO 14148, January 20, 2025', '14075')
        self.assertEqual(rescinded['status'], 'revoked')
        self.assertIn('rescinded by Executive Order 14148 on January 20, 2025',
                      rescinded['label'])

    def test_revoked_or_superseded_in_part_is_not_current_law(self):
        for notes, said in (
                ('Revoked in part by: EO 14148, January 20, 2025', 'revoked in part by'),
                ('Superseded by (in part): EO 14397, March 3, 2026', 'superseded in part by'),
                ('Revoked (in part) by: EO 13316, September 17, 2003', 'revoked in part by')):
            status = order(notes, '14109')
            self.assertEqual(status['status'], 'revoked', notes)
            self.assertIn('was %s Executive Order' % said, status['label'])
            self.assertFalse(fr.carries_weight({'status': status['status']}))

    def test_the_latest_event_decides_for_a_reinstated_order(self):
        # EO 13957's own note, read November 27, 2026.
        status = order('Revoked by: EO 14003, January 22, 2021\r\nReinstated by: EO 14171, '
                       'January 20, 2025\r\nAmended by: EO 14171, January 21, 2025; '
                       'EO 14410, June 3, 2026')
        self.assertEqual(status['status'], 'current')
        self.assertEqual(status['label'], 'Executive Order 13957 was revoked by Executive Order '
                         '14003 on January 22, 2021 and reinstated by Executive Order 14171 on '
                         'January 20, 2025, so it is in force as amended by Executive Order '
                         '14171 (January 21, 2025), Executive Order 14410 (June 3, 2026).')
        # Revoked again after the reinstatement: the latest event is the revocation.
        again = order('Revoked by: EO 13807, August 15, 2017\r\nReinstated by: EO 14030, '
                      'May 20, 2021\r\nRevoked by: EO 14148, January 20, 2025', '13690')
        self.assertEqual(again['status'], 'revoked')
        self.assertIn('reinstated by Executive Order 14030 on May 20, 2021', again['label'])

    def test_a_revocation_with_no_date_is_not_undone_by_a_reinstatement(self):
        status = order('Revoked by: EO 14003\r\nReinstated by: EO 14171, January 20, 2025')
        self.assertEqual(status['status'], 'revoked')

    def test_a_memorandum_never_carries_weight_and_says_why(self):
        status = fr.status_of({'subtype': 'Memorandum', 'signing_date': '2026-09-16'})
        self.assertEqual(status['status'], 'unconfirmed')
        self.assertEqual(status['label'], 'Memorandum of 2026-09-16 cannot be used as current '
                         'law: the Federal Register does not record whether a memorandum is '
                         'still in force, so its status cannot be confirmed.')
        self.assertFalse(fr.carries_weight({'status': 'unconfirmed'}))
        self.assertTrue(fr.carries_weight({'status': 'current'}))


class TheClient(unittest.TestCase):

    def test_a_search_asks_for_orders_and_memoranda_only_and_records_each(self):
        c = client()
        found = c.search(['personal information', 'privacy'])
        self.assertEqual(found['query'], '"personal information" | "privacy"')
        asked = c.requests[0]
        self.assertIn('presidential_document_type%5D%5B%5D=executive_order', asked)
        self.assertIn('presidential_document_type%5D%5B%5D=memorandum', asked)
        self.assertNotIn('proclamation', asked)
        self.assertTrue(asked.startswith(fr.DOCUMENTS))
        self.assertTrue(found['documents'])
        first = found['documents'][0]
        self.assertEqual(first['citation_name'], 'Executive Order 14432')
        self.assertEqual((first['signing_date'], first['publication_date'], first['citation']),
                         ('2026-09-29', '2026-10-02', '91 FR 63121'))
        self.assertEqual(first['status'], 'current')
        self.assertTrue(all(d['kind'] in fr.KINDS for d in found['documents']))

    def test_a_term_cannot_become_an_operator_of_the_search(self):
        c = client(override={'conditions%5Bterm%5D': b'{"results": []}'})
        found = c.search(['-health', 'a(b) c', '~x', '"q"', '  '])
        self.assertEqual(found['query'], '"health" | "a b c" | "x" | "q"')

    def test_reading_a_document_records_the_address_and_the_hash_of_the_text_read(self):
        c = client()
        document = c.read(c.executive_order(14432))
        self.assertEqual(document['text_url'], EO_14432_TEXT)
        self.assertEqual(document['sha256'],
                         hashlib.sha256(document['text'].encode('utf-8')).hexdigest())
        lines = document['text'].split('\n')
        self.assertEqual(lines[0], 'Executive Order 14432 of September 29, 2026')
        self.assertNotIn('[FR Doc No:', document['text'])
        self.assertNotIn('\x00', document['text'])
        self.assertIn('(i) identify covered services in their respective agencies;', lines)
        summary = fr.summary(document)
        for key in ('citation_name', 'signing_date', 'publication_date', 'citation',
                    'text_url', 'sha256', 'status', 'revoked_by'):
            self.assertIn(key, summary)

    def test_a_revoked_order_is_recorded_as_revoked(self):
        document = client().executive_order(14110)
        self.assertEqual(document['status'], 'revoked')
        self.assertEqual(document['revoked_by'][0]['by'], 'Executive Order 14148')
        self.assertEqual(document['revoked_by'][0]['date'], '2025-01-20')

    def test_an_order_the_federal_register_lacks_is_none(self):
        self.assertIsNone(client().executive_order(99999))

    def test_a_memorandum_is_found_by_its_date(self):
        found = client().lookup('Memorandum of 2026-09-16')
        self.assertEqual([d['title'] for d in found],
                         ['Restoring Reciprocity in Government Procurement'])
        self.assertEqual(found[0]['citation_name'], 'Memorandum of 2026-09-16')
        self.assertEqual(found[0]['status'], 'unconfirmed')
        self.assertEqual(client().lookup('Memorandum of 2023-03-13'), [])

    def test_a_service_that_fails_is_reported_not_guessed_around(self):
        with self.assertRaises(fr.Unavailable):
            client(status=500).search(['privacy'])
        with self.assertRaises(fr.Unavailable):
            client(override={'documents.json': b'<html>'}).executive_order(14432)


# ------------------------------------------------------------------------ PL

STATEMENT = ('Executive Order 14432 makes it the policy of the United States to protect personal '
             'information through data minimization.')
PASSAGE = 'protect personal information through data minimization'
FINDING = {'id': 'P04/sec2/a', 'title': 'Agencies already list their services',
           'substance': 'Executive Order 14432 may already make agencies list covered services.'}


def judged(candidate='C1', lines=(8,)):
    return {'statements': [{'statement': STATEMENT, 'candidate': candidate,
                            'lines': list(lines), 'phrase': PASSAGE}],
            'unchecked': [], 'rewritten': 'Executive Order 14432 makes agencies list them.',
            'depends_on_unchecked': False}


class Judge(model_mod.Model):
    name = 'judge'

    def __init__(self, judge=None, verdict='supports'):
        self.judge = judge if judge is not None else judged()
        self.verdict = verdict
        self.requests = []

    def complete(self, request):
        self.requests.append(request)
        if request.unit.endswith('#' + law_check.CHECK_PART):
            return json.dumps({'checks': [{'statement': 'S1', 'verdict': self.verdict,
                                           'why': 'the words say so'}]})
        return json.dumps(self.judge)

    def spent(self):
        return 0.0


def pl_context(finding, the_client):
    carried = law_check.claims_for([finding], [])
    return {'carry': {pipeline.CONTEXT_FOR[law_check.STEP]: carried},
            'federal_register': the_client}


class PLChecksACitedOrderAgainstItsOwnText(unittest.TestCase):

    def run_pl(self, finding=FINDING, judge=None, the_client=None, verdict='supports'):
        the_model = Judge(judge, verdict)
        the_client = the_client if the_client is not None else client()
        result = law_check.run_unit(finding['id'], pl_context(finding, the_client), the_model)
        return result, the_model

    def test_the_judge_sees_the_full_text_with_numbered_lines(self):
        result, the_model = self.run_pl()
        prompt = the_model.requests[0].prompt
        self.assertIn('C1  Executive Order 14432', prompt)
        self.assertIn('[7] Sec. 2. Policy. It is the policy of the United States to:', prompt)
        self.assertIn('[1] Executive Order 14432 of September 29, 2026', prompt)
        self.assertEqual(result['output']['looked_up'], ['Executive Order 14432'])

    def test_the_quote_is_the_tools_own_copy_and_a_separate_checker_judges_it(self):
        result, the_model = self.run_pl()
        statement = result['output']['statements'][0]
        self.assertEqual(statement['quoted_passage'], PASSAGE)
        self.assertEqual(statement['url'], EO_14432_TEXT)
        self.assertTrue(statement['rec_id'].startswith('federal-register:Executive Order 14432'))
        self.assertEqual(statement['record_status'], 'current')
        check = [r for r in the_model.requests if r.unit.endswith('#check')]
        self.assertEqual(len(check), 1)
        self.assertNotIn('makes agencies list them', check[0].prompt)
        self.assertNotIn('Agencies already list their services', check[0].prompt)
        authority = result['output']['authorities'][statement['authority_sha256']]
        self.assertIn(statement['quoted_passage'], authority)

    def test_gates_6_to_8_pass_a_supported_statement_and_hold_an_unsupported_one(self):
        for verdict, held in (('supports', False), ('more_hedged', True)):
            result, _ = self.run_pl(verdict=verdict)
            output = result['output']
            self.assertEqual(len(output['statements']), 1)
            claim = {'claim_id': FINDING['id'], 'law_statements': law_check.law_statements(output)}
            failed = []
            for gate in (gates.gate_6, gates.gate_7, gates.gate_8):
                failed += gate({'claims': [claim], 'authorities': output['authorities']})
            self.assertEqual(bool(failed), held, (verdict, failed))

    def test_a_pointer_at_a_document_the_tool_did_not_read_is_refused(self):
        result, _ = self.run_pl(judge=judged(candidate='C9'))
        self.assertEqual(result['output']['statements'], [])
        self.assertEqual(len(result['output']['refused']), 1)

    def test_a_revoked_order_supports_nothing_and_is_labeled(self):
        finding = dict(FINDING, substance='Executive Order 14110 requires safety testing.')
        result, the_model = self.run_pl(finding=finding, judge=judged(candidate='C1'))
        output = result['output']
        self.assertIn('CANDIDATES: none', the_model.requests[0].prompt)
        self.assertEqual(output['statements'], [])
        self.assertEqual(output['looked_up'], [])
        label = ('Executive Order 14110 was revoked by Executive Order 14148 on January 20, '
                 '2025, so it is not current law.')
        self.assertEqual(output['unresolved'], [{'citation': 'Executive Order 14110',
                                                 'why': label, 'not_current': True}])
        # The revoked text is never read.
        self.assertFalse([u for u in the_model.requests if '2023-24283' in u.prompt])
        claims = [{'claim_id': FINDING['id'], 'title': 't', 'substance': 's'}]
        report = [{'step': law_check.STEP, 'results': [result]}]
        output['depends_on_unchecked'] = True
        output['unchecked'] = ['Executive Order 14110 requires safety testing.']
        kept, _, _, _ = law_check.attach(claims, [], report)
        self.assertEqual(kept[0]['revoked_law'], [label])
        self.assertEqual(kept[0]['unchecked_law'],
                         ['Executive Order 14110 requires safety testing.', label])

    def test_a_cited_memorandum_supports_nothing_and_is_labeled(self):
        finding = dict(FINDING, substance='The Memorandum of September 16, 2026 already '
                                          'requires reciprocity in procurement.')
        result, the_model = self.run_pl(finding=finding)
        output = result['output']
        self.assertIn('CANDIDATES: none', the_model.requests[0].prompt)
        self.assertEqual(output['statements'], [])
        self.assertTrue(output['unresolved'][0]['not_current'])
        self.assertIn('its status cannot be confirmed', output['unresolved'][0]['why'])
        self.assertEqual(law_check.revoked_law(output), [output['unresolved'][0]['why']])

    def test_the_label_reaches_the_reader_even_when_the_finding_does_not_rest_on_it(self):
        finding = dict(FINDING, substance='Executive Order 14110 is background here.')
        result, _ = self.run_pl(finding=finding)
        result['output']['depends_on_unchecked'] = False
        claims = [{'claim_id': FINDING['id'], 'title': 't', 'substance': 's'}]
        kept, _, _, _ = law_check.attach(claims, [], [{'step': law_check.STEP,
                                                       'results': [result]}])
        self.assertEqual(kept[0]['unchecked_law'], kept[0]['revoked_law'])
        self.assertIn('revoked by Executive Order 14148', kept[0]['unchecked_law'][0])

    def test_without_the_federal_register_the_citation_is_unchecked_and_says_why(self):
        finding = dict(FINDING)
        the_model = Judge(judged())
        context = pl_context(finding, None)
        context.pop('federal_register')
        result = law_check.run_unit(finding['id'], context, the_model)
        self.assertEqual(result['output']['unresolved'][0]['why'],
                         'the Federal Register was not searched in this run')
        self.assertEqual(result['output']['statements'], [])


# ----------------------------------------------------------------------- P10

CLAIM = {'claim_kind': 'finding', 'title': 'No rule protects driver records',
         'substance': 'No federal law limits how States disclose personal information.'}
FRAME = {'claim_actor': 'States', 'claim_duty': 'not disclose',
         'claim_subject': 'personal information privacy',
         'terms': {'actor': ['state'], 'duty': ['disclose'],
                   'subject': ['personal information', 'privacy']}}


class Absence(model_mod.Model):
    name = 'absence'

    def __init__(self):
        self.requests = []

    def complete(self, request):
        self.requests.append(request)
        if request.unit.endswith('#frame'):
            return json.dumps(FRAME)
        return json.dumps({'verdict': 'none_found', 'provisions': [], 'rewritten': ''})

    def spent(self):
        return 0.0


def p10(the_client):
    unit = 'P04/sec2/a'
    context = {'corpus': CORPUS, 'measure': 'SEC. 2. The Secretary shall study it.',
               'sections': {'sec2': 'SEC. 2. The Secretary shall study it.'},
               'carry': {pipeline.CONTEXT_FOR[current_law.STEP]: {unit: CLAIM}}}
    if the_client is not None:
        context['federal_register'] = the_client
    the_model = Absence()
    return current_law.run_unit(unit, context, the_model), the_model


class P10SearchesTheFederalRegisterLive(unittest.TestCase):

    def test_the_lead_set_4_per_claim_and_the_names_agree(self):
        self.assertEqual(current_law.PER_SOURCE['fr'], 4)
        self.assertEqual(current_law.SOURCE_NAMES['fr'], fr.SOURCE_NAME)

    def test_one_search_per_claim_and_at_most_4_documents_offered(self):
        the_client = client()
        result, the_model = p10(the_client)
        record = result['output']['coverage']
        searches = [u for u in the_client.requests if 'conditions%5Bterm%5D' in u]
        self.assertEqual(len(searches), 1)
        offered = [c for c in record['lexical_pass']['candidates']
                   if c['source'] == fr.SOURCE_NAME]
        self.assertEqual(len(offered), 4)
        self.assertEqual(len(record['federal_register']['offered']), 4)
        # Orders in force past the 4 are recorded, not dropped from the record.
        self.assertTrue(record['federal_register']['not_offered'])
        self.assertTrue(all(d['status'] == 'current'
                            for d in record['federal_register']['not_offered']))
        self.assertEqual([q for q in record['lexical_pass']['queries']
                          if q['source'] == fr.SOURCE_NAME][0]['match'],
                         '"personal information" | "privacy"')
        judge = [r for r in the_model.requests if '#' not in r.unit][0]
        self.assertIn('Executive Order 14432', judge.prompt)

    def test_the_bounded_wording_names_the_federal_register_search_and_its_date(self):
        result, _ = p10(client())
        record = result['output']['coverage']
        day = record['searched_at'][:10]
        self.assertEqual(record['verdict'], 'none_found')
        self.assertIn('Federal Register search of executive orders and presidential memoranda '
                      '(run live on %s)' % day, record['bounded_note'])
        self.assertNotIn(current_law.FR_NOT_SEARCHED, record['not_searched'])

    def test_a_revoked_order_is_never_offered_and_is_kept_with_its_label(self):
        result, the_model = p10(client(override=search_with_revoked_first()))
        record = result['output']['coverage']
        offered = [c['citation'] for c in record['lexical_pass']['candidates']
                   if c['source'] == fr.SOURCE_NAME]
        self.assertNotIn('Executive Order 14110', offered)
        self.assertEqual(len(offered), 4)
        revoked = record['federal_register']['not_current']
        self.assertEqual(revoked[0]['citation_name'], 'Executive Order 14110')
        self.assertIn('revoked by Executive Order 14148 on January 20, 2025',
                      revoked[0]['status_label'])
        judge = [r for r in the_model.requests if '#' not in r.unit][0]
        self.assertNotIn('Executive Order 14110', judge.prompt)

    def test_a_memorandum_the_search_finds_is_shown_labeled_and_never_offered(self):
        answers = recorded()
        search = next(u for u in answers if 'conditions%5Bterm%5D' in u)
        memo = next(u for u in answers if 'signing_date' in u and '2026-09-16' in u)
        with open(os.path.join(DATA, answers[search]['file']), 'rb') as handle:
            payload = json.loads(handle.read().decode('utf-8'))
        with open(os.path.join(DATA, answers[memo]['file']), 'rb') as handle:
            payload['results'].insert(0, json.loads(handle.read().decode('utf-8'))['results'][0])
        result, the_model = p10(client(override={
            'conditions%5Bterm%5D': json.dumps(payload).encode('utf-8')}))
        record = result['output']['coverage']
        offered = [c['citation'] for c in record['lexical_pass']['candidates']
                   if c['source'] == fr.SOURCE_NAME]
        self.assertEqual(len(offered), 4)
        self.assertNotIn('Memorandum of 2026-09-16', offered)
        shown = record['federal_register']['not_current'][0]
        self.assertEqual(shown['citation_name'], 'Memorandum of 2026-09-16')
        self.assertIn('its status cannot be confirmed', shown['status_label'])
        judge = [r for r in the_model.requests if '#' not in r.unit][0]
        self.assertNotIn('Restoring Reciprocity', judge.prompt)

    def test_without_a_client_the_record_says_the_federal_register_was_not_searched(self):
        result, _ = p10(None)
        record = result['output']['coverage']
        self.assertIn(current_law.FR_NOT_SEARCHED, record['not_searched'])
        self.assertNotIn('Federal Register search', record['bounded_note'])
        # D158: the note names the source this run did not search.
        self.assertIn('It did not cover %s or rules outside these sources.'
                      % current_law.FR_NOT_SEARCHED, record['bounded_note'])
        self.assertFalse(record['federal_register']['searched'])

    def test_a_federal_register_that_does_not_answer_is_named_as_not_searched(self):
        result, _ = p10(client(status=503))
        record = result['output']['coverage']
        self.assertIn(current_law.FR_NOT_SEARCHED, record['not_searched'])
        self.assertIn('did not answer', record['federal_register']['why'])


# ----------------------------------------------------------------------- D158

EO_13690 = ('Executive Order 13690 was revoked by Executive Order 13807 on August 15, 2017 and '
            'reinstated by Executive Order 14030 on May 20, 2021, but Executive Order 14030 was '
            'itself revoked by Executive Order 14148 on January 20, 2025 and revoked by '
            'Executive Order 14154 on January 20, 2025, so the status of Executive Order 13690 '
            'is unclear and it cannot be used as current law.')
LOOKUP_14030 = 'executive_order_numbers%5D%5B%5D=14030'


def search_with_first(number):
    """The recorded privacy search with the recorded order of this number put first."""
    answers = recorded()
    search = next(u for u in answers if 'conditions%5Bterm%5D' in u)
    order_url = next(u for u in answers if 'executive_order_numbers%%5D%%5B%%5D=%d&' % number in u)
    with open(os.path.join(DATA, answers[search]['file']), 'rb') as handle:
        payload = json.loads(handle.read().decode('utf-8'))
    with open(os.path.join(DATA, answers[order_url]['file']), 'rb') as handle:
        payload['results'].insert(0, json.loads(handle.read().decode('utf-8'))['results'][0])
    return {'conditions%5Bterm%5D': json.dumps(payload).encode('utf-8')}


class D158AReinstatementByALaterRevokedOrder(unittest.TestCase):
    """The project lead, on EO 13690 (reinstated by EO 14030, which was later revoked): "Status unclear"."""

    def test_eo_13690_is_unclear_and_labeled_with_every_event(self):
        the_client = client()
        document = the_client.executive_order(13690)
        self.assertEqual(document['status'], 'unclear')
        self.assertEqual(document['status_label'], EO_13690)
        self.assertFalse(fr.carries_weight(document))
        # The deciding order's own record was looked up at run time.
        self.assertTrue([u for u in the_client.requests if LOOKUP_14030 in u])
        self.assertEqual(document['deciding_order']['citation_name'], 'Executive Order 14030')
        self.assertEqual(document['deciding_order']['status'], 'revoked')
        self.assertEqual(fr.summary(document)['deciding_order']['status'], 'revoked')

    def test_a_reinstatement_by_an_order_in_force_still_counts(self):
        document = client().executive_order(13957)
        self.assertEqual(document['status'], 'current')
        self.assertEqual(document['deciding_order']['citation_name'], 'Executive Order 14171')
        self.assertEqual(document['deciding_order']['status'], 'current')

    def test_a_deciding_order_that_cannot_be_read_leaves_the_status_unclear(self):
        document = client(override={LOOKUP_14030: b'{"results": []}'}).executive_order(13690)
        self.assertEqual(document['status'], 'unclear')
        self.assertIn('the Federal Register record of Executive Order 14030 could not be read '
                      '(the Federal Register has no record of it)', document['status_label'])

    def test_d159_a_reinstatement_by_something_not_an_order_is_unclear(self):
        # The project lead: "Mark unclear". No live order has such a note
        # (November 28, 2026: 5 of 1,575 notes record a reinstatement, all by an
        # executive order), so the note here is made up.
        document = fr.record_of({'executive_order_number': 13001, 'subtype': 'Executive Order',
                                 'executive_order_notes': 'Revoked by: EO 13005, January 1, '
                                 '2020\nReinstated by: Proc. 9999, March 1, 2021'})
        self.assertEqual(document['status'], 'current')
        settled = fr.settle(document, None)
        self.assertEqual(settled['status'], 'unclear')
        self.assertFalse(fr.carries_weight(settled))
        self.assertEqual(settled['status_label'],
                         'Executive Order 13001 was revoked by Executive Order 13005 on January '
                         '1, 2020 and reinstated by Proc. 9999 on March 1, 2021, but Proc. 9999 '
                         'is not an executive order, and the tool cannot look up whether it is '
                         'still in force, so the status of Executive Order 13001 is unclear and '
                         'it cannot be used as current law.')

    def test_a_chain_is_followed_to_its_end(self):
        def record(number, notes):
            return fr.record_of({'executive_order_number': number, 'subtype': 'Executive Order',
                                 'executive_order_notes': notes})
        orders = {13002: record(13002, 'Revoked by: EO 13004, January 1, 2022\n'
                                       'Reinstated by: EO 13003, March 1, 2022'),
                  13003: record(13003, '')}
        first = record(13001, 'Revoked by: EO 13005, January 1, 2020\n'
                              'Reinstated by: EO 13002, January 1, 2021')
        self.assertEqual(fr.settle(first, orders.get)['status'], 'current')
        orders[13003] = record(13003, 'Revoked by: EO 13006, June 1, 2023')
        settled = fr.settle(first, orders.get)
        self.assertEqual(settled['status'], 'unclear')
        self.assertIn('the status of Executive Order 13002 is itself unclear',
                      settled['status_label'])
        # Every event down the chain is in the label, the last revocation too.
        self.assertIn('Executive Order 13003 was itself revoked by Executive Order 13006 on '
                      'June 1, 2023', settled['status_label'])
        # An order never reinstated needs no lookup.
        self.assertEqual(fr.settle(orders[13003], None)['status'], 'revoked')

    def test_pl_a_finding_citing_eo_13690_supports_nothing_and_is_labeled(self):
        finding = dict(FINDING, substance='Executive Order 13690 already sets a flood standard.')
        the_model = Judge(judged())
        result = law_check.run_unit(finding['id'], pl_context(finding, client()), the_model)
        output = result['output']
        self.assertIn('CANDIDATES: none', the_model.requests[0].prompt)
        self.assertEqual(output['statements'], [])
        self.assertEqual(output['unresolved'], [{'citation': 'Executive Order 13690',
                                                 'why': EO_13690, 'not_current': True}])
        self.assertEqual(law_check.revoked_law(output), [EO_13690])

    def test_p10_eo_13690_is_never_offered_and_is_kept_with_its_label(self):
        result, the_model = p10(client(override=search_with_first(13690)))
        record = result['output']['coverage']
        offered = [c['citation'] for c in record['lexical_pass']['candidates']
                   if c['source'] == fr.SOURCE_NAME]
        self.assertNotIn('Executive Order 13690', offered)
        self.assertEqual(len(offered), 4)
        shown = record['federal_register']['not_current'][0]
        self.assertEqual((shown['citation_name'], shown['status'], shown['status_label']),
                         ('Executive Order 13690', 'unclear', EO_13690))
        judge = [r for r in the_model.requests if '#' not in r.unit][0]
        self.assertNotIn('Executive Order 13690', judge.prompt)


class D158TheNoneFoundNoteNamesOnlyWhatWasNotSearched(unittest.TestCase):
    """The project lead, on the note saying the Statutes at Large went unsearched when searched: "Fix it"."""

    SOURCES = [{'source': 'United States Code', 'source_version': 'release point 119-142'}]

    def test_a_run_that_searched_everything_names_nothing_unsearched(self):
        result, _ = p10(client())
        record = result['output']['coverage']
        self.assertIn('stat', CORPUS.present())
        self.assertEqual(current_law.unsearched_sources(CORPUS, record['federal_register']), [])
        self.assertTrue(record['bounded_note'].endswith(
            'It did not cover rules outside these sources.'))
        self.assertNotIn('did not cover the Statutes', record['bounded_note'])

    def test_each_source_not_searched_is_named(self):
        note = current_law.bounded_note('none_found', self.SOURCES, [], '2026-11-27T00:00:00Z',
                                        ['the Statutes at Large', current_law.FR_NOT_SEARCHED])
        self.assertTrue(note.endswith('It did not cover the Statutes at Large, the Federal '
                                      'Register (executive orders and presidential memoranda) '
                                      'or rules outside these sources.'))

        class NoStatutes(object):
            def present(self):
                return ['usc', 'cfr']
        self.assertEqual(current_law.unsearched_sources(NoStatutes(), {'searched': True}),
                         ['the Statutes at Large'])


class TheServerSearchesLive(unittest.TestCase):

    def test_the_server_and_a_live_run_pass_a_federal_register_client(self):
        with open(os.path.join(ROOT, 'api', 'web.py'), encoding='utf-8') as handle:
            self.assertIn("'federal_register': federal_register.Client()", handle.read())
        with open(os.path.join(ROOT, 'tools', 'live_run.py'), encoding='utf-8') as handle:
            self.assertIn('federal_register=federal_register.Client()', handle.read())

    def test_analyse_puts_the_client_where_the_steps_read_it(self):
        seen = {}
        real = pipeline.run

        def spy(context, *a, **k):
            seen.update(context)
            return real(context, *a, **k)
        pipeline.run = spy
        try:
            marker = object()
            analyse.analyse('SEC. 1. The Secretary shall act.\n', Absence(),
                            index_version='t', federal_register=marker)
        finally:
            pipeline.run = real
        self.assertIs(seen['federal_register'], marker)


if __name__ == '__main__':
    unittest.main()
