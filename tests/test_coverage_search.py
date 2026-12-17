"""The search of current law behind every claim of absence (roadmap M1 substep 6.10).

What these tests hold, against a small corpus built from real sections saved in
`tests/data/current-law/` and stub models that spend nothing:

  the builder     reads the official XML into sections with their citation,
                  heading, text and status, records the release point and the
                  eCFR date, and leaves out notes and quoted text
  the search      finds the provision a claim says is missing, records every
                  query and the version of every source, and never offers a
                  repealed or reserved section
  the step        frames the claim, searches, has P10 point at lines rather
                  than retype them, has a separate call check the passage, and
                  records the search whether or not anything was found
  the claim       stands with a bounded note when nothing was found, is
                  rewritten when partly covered, and is dropped with the
                  displacing provision named when fully covered
  gate 9          releases a claim that reaches past the measure only on a
                  settled record whose every quote is in its authority word for
                  word, and withholds it otherwise
"""
import unittest as _unittest
raise _unittest.SkipTest("Needs the knowledge index or the current-law data, which are not in this public copy. It runs on every change in the project's private repository.")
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
import analysis_schema as schema  # noqa: E402
import build_corpus  # noqa: E402
import current_law  # noqa: E402
import gates  # noqa: E402
import model as model_mod  # noqa: E402
import pipeline  # noqa: E402

FIXTURES = os.path.join(ROOT, 'tests', 'data', 'current-law')
TMP = None
CORPUS = None


def setUpModule():
    global TMP, CORPUS
    TMP = tempfile.mkdtemp()
    path = build_corpus.build_from_fixtures(FIXTURES, os.path.join(TMP, 'fixture.sqlite'))
    CORPUS = current_law.Corpus(path)


def tearDownModule():
    shutil.rmtree(TMP, ignore_errors=True)


# A measure, and a finding that says current law supplies nothing. The Driver's
# Privacy Protection Act, 18 U.S.C. 2721, is one of the three seeded positives
# of roadmap M3 step 19.1, and is in the fixture corpus.
TEXT = ('SEC. 2. DRIVER RECORDS.\n'
        '(a) The Secretary shall study the sale of driver records by States.\n')

FINDING = {'title': 'No law stops a State motor vehicle office from selling driver data',
           'substance': 'Nothing in federal law bars a State department of motor vehicles '
                        'from disclosing personal information in motor vehicle records.',
           'kind': 'gap', 'severity': 'significant', 'confidence': 'medium',
           'level': 'text', 'sentences': [1], 'records': ['r1'],
           'absence': 'beyond_this_measure'}

FRAME = {'claim_actor': 'State department of motor vehicles',
         'claim_duty': 'not disclose',
         'claim_subject': 'personal information in motor vehicle records',
         'terms': {'actor': ['state department of motor vehicles', 'officer', 'employee'],
                   'duty': ['disclose', 'make available'],
                   'subject': ['motor vehicle record', 'personal information']}}

DPPA = '18 U.S.C. 2721'


def label_of(citation, frame=FRAME):
    found = CORPUS.search(current_law.terms_from(frame))
    for c in found['candidates']:
        if c['citation'] == citation:
            return c['label']
    raise AssertionError('%s was not found' % citation)


def judge(verdict, provisions=None, rewritten='The claim, as it survives.'):
    return dict(FRAME, verdict=verdict, provisions=provisions or [], rewritten=rewritten)


def dppa_pointer(**over):
    item = {'candidate': label_of(DPPA), 'lines': [2], 'phrase': '',
            'binds_actor': 'a State department of motor vehicles',
            'reach_note': 'It bars disclosure of personal information from motor '
                          'vehicle records, with exceptions.'}
    item.update(over)
    return item


def check(*findings):
    return {'checks': [{'provision': 'P%d' % n, 'finding': f, 'why': 'the words say so'}
                       for n, f in enumerate(findings, 1)]}


class Law(model_mod.Model):
    """One finding from P05; P10's three calls answered by what the test sets."""

    name = 'law'

    def __init__(self, frame=FRAME, verdict=None, checked=None, finding=FINDING):
        self.frame = frame
        self.verdict = verdict if verdict is not None else judge('none_found')
        self.checked = checked
        self.finding = finding
        self.requests = []

    def complete(self, request):
        self.requests.append(request)
        if request.step == 'P10':
            if request.unit.endswith('#frame'):
                return json.dumps(self.frame)
            if request.unit.endswith('#check'):
                if self.checked is None:
                    raise model_mod.ModelUnavailable('no check reply set')
                return json.dumps(self.checked)
            return json.dumps(self.verdict)
        # The whole-bill review produces the finding since D136 (P05 retired).
        if request.step == 'P06':
            return json.dumps({'findings': [dict(self.finding)]})
        return '{}'

    def calls(self, part):
        return [r for r in self.requests if r.step == 'P10' and
                (r.unit.endswith('#' + part) if part else '#' not in r.unit)]

    def spent(self):
        return 0.0


def run(the_model, corpus=None):
    return analyse.analyse(TEXT, the_model, index_version='test-index',
                           corpus=CORPUS if corpus is None else corpus)


def gate_9(got):
    return [f['problem'] for f in got['gate_failures'] if f['gate'] == 9]


# ------------------------------------------------------------------ builder

class TheBuilderReadsTheOfficialText(unittest.TestCase):

    def test_every_saved_section_is_in_the_index(self):
        # And one public law from the Statutes at Large, three sections (D130).
        self.assertEqual(build_corpus.counts(CORPUS.path), {'usc': 7, 'cfr': 4, 'stat': 3})

    def test_citations_are_written_as_they_are_cited(self):
        for citation in ('5 U.S.C. 555', '18 U.S.C. 2721', '16 CFR 312.5', '1 CFR 1.1'):
            self.assertIsNotNone(CORPUS.get(citation), citation)

    def test_a_section_numbered_with_an_en_dash_is_cited_with_a_hyphen(self):
        """CLAUDE.md standing rule 8: nothing the tool writes carries an en dash."""
        row = CORPUS.get('42 U.S.C. 2000ee-2')
        self.assertIsNotNone(row)
        self.assertNotIn(chr(0x2013), row['citation'] + row['url'])

    def test_each_unit_starts_its_own_line(self):
        lines = CORPUS.get('5 U.S.C. 555')['text'].split('\n')
        self.assertEqual(lines[0], '§ 555. Ancillary matters')
        self.assertTrue(lines[2].startswith('(b) A person compelled to appear'), lines[2])

    def test_the_heading_is_kept(self):
        self.assertEqual(CORPUS.get('5 U.S.C. 555')['heading'], 'Ancillary matters')
        self.assertEqual(CORPUS.get('16 CFR 312.5')['heading'], 'Parental consent.')

    def test_notes_and_source_credits_are_not_the_law_and_are_left_out(self):
        text = CORPUS.get('5 U.S.C. 552')['text']
        self.assertNotIn('Editorial Notes', text)
        self.assertNotIn('Amendments', text.split('\n')[0])
        self.assertNotIn('80 Stat. 383', text)

    def test_a_repealed_section_is_marked(self):
        self.assertEqual(CORPUS.get('5 U.S.C. 582')['status'], 'repealed')

    def test_a_reserved_regulation_is_marked(self):
        self.assertEqual(CORPUS.get('1 CFR 11.6')['status'], 'reserved')

    def test_a_current_section_has_no_status(self):
        self.assertEqual(CORPUS.get(DPPA)['status'], '')

    def test_the_text_hash_is_the_hash_of_the_text(self):
        row = CORPUS.get(DPPA)
        self.assertEqual(row['sha256'], build_corpus.sha(row['text']))

    def test_each_section_records_its_source_version_and_file(self):
        usc, cfr = CORPUS.get(DPPA), CORPUS.get('16 CFR 312.5')
        self.assertEqual(usc['source_version'], '119-142')
        self.assertEqual(cfr['source_version'], '2026-11-17')
        self.assertEqual(len(usc['file_sha256']), 64)
        self.assertTrue(usc['url'].startswith('https://uscode.house.gov/'))
        self.assertTrue(cfr['url'].startswith('https://www.ecfr.gov/'))

    def test_a_section_quoted_inside_another_is_not_a_section_of_the_code(self):
        xml = ('<uscDoc xmlns="http://xml.house.gov/schemas/uslm/1.0"><main>'
               '<section identifier="/us/usc/t9/s1"><num>§ 1.</num><heading>Real</heading>'
               '<content>Section 2 is amended to read: <quotedContent>'
               '<section identifier="/us/usc/t9/s2"><num>§ 2.</num>'
               '<content>Quoted</content></section></quotedContent></content></section>'
               '<notes><note><section identifier="/us/usc/t9/s3"><content>In a note'
               '</content></section></note></notes></main></uscDoc>')
        import io
        rows = list(build_corpus.parse_usc(io.BytesIO(xml.encode('utf-8')), 'x', 'y'))
        self.assertEqual([r['citation'] for r in rows], ['9 U.S.C. 1'])
        self.assertIn('Quoted', rows[0]['text'])

    def test_the_release_point_is_read_from_the_download_page(self):
        page = ('<p>All files are current through Public Law 119-142 (November 10, 2026).</p>'
                '<a href="download/releasepoints/us/pl/119/142/xml_uscAll@119-142.zip">x</a>')
        saved = build_corpus.fetch
        build_corpus.fetch = lambda url, **k: page.encode('utf-8')
        try:
            point, label, url = build_corpus.usc_release_point()
        finally:
            build_corpus.fetch = saved
        self.assertEqual(point, '119-142')
        self.assertEqual(label, 'Public Law 119-142 (November 10, 2026)')
        self.assertEqual(url, 'https://uscode.house.gov/download/releasepoints/us/pl/119/142/'
                              'xml_uscAll@119-142.zip')

    def test_the_index_records_what_it_was_built_from(self):
        versions = CORPUS.versions()
        self.assertEqual(versions['usc_release_point'], '119-142')
        self.assertEqual(versions['ecfr_date'], '2026-11-17')


# ------------------------------------------------------------------- search

class TheSearch(unittest.TestCase):

    def test_it_finds_the_provision_a_claim_says_is_missing(self):
        found = CORPUS.search(current_law.terms_from(FRAME))
        self.assertEqual(found['candidates'][0]['citation'], DPPA)

    def test_it_finds_the_data_broker_seed(self):
        """Roadmap M3 step 19.1: 15 U.S.C. 9901 already bars the sale."""
        terms = {'actor': ['data broker'], 'duty': ['sell', 'transfer', 'make available'],
                 'subject': ['sensitive data', 'foreign adversary']}
        cites = [c['citation'] for c in CORPUS.search(terms)['candidates']]
        self.assertEqual(cites[0], '15 U.S.C. 9901')

    def test_every_query_is_recorded_with_its_tier_source_and_hits(self):
        found = CORPUS.search(current_law.terms_from(FRAME))
        self.assertTrue(found['queries'])
        for query in found['queries']:
            self.assertIn(query['tier'], [t for t, _ in current_law.TIERS])
            self.assertIn(query['source'], current_law.SOURCE_NAMES.values())
            self.assertIn('"', query['match'])
            self.assertIsInstance(query['hits'], int)

    def test_a_repealed_or_reserved_section_is_never_offered(self):
        for terms in ({'subject': ['repealed']}, {'subject': ['reserved']},
                      {'subject': ['stat']}):
            cites = [c['citation'] for c in CORPUS.search(terms)['candidates']]
            self.assertNotIn('5 U.S.C. 582', cites)
            self.assertNotIn('1 CFR 11.6', cites)

    def test_a_search_with_no_match_offers_nothing(self):
        found = CORPUS.search({'subject': ['zebra crossing tariff']})
        self.assertEqual(found['candidates'], [])
        self.assertTrue(found['queries'], 'a search that found nothing still records its query')

    def test_the_sources_are_named_with_their_versions(self):
        self.assertEqual([s['source'] for s in CORPUS.sources()],
                         ['United States Code', 'Code of Federal Regulations (eCFR)',
                          'United States Statutes at Large (as enacted)'])
        self.assertIn('119-142', CORPUS.sources()[0]['source_version'])
        self.assertIn('2026-11-17', CORPUS.sources()[1]['source_version'])

    def test_terms_fall_back_to_the_claims_own_words(self):
        terms = current_law.terms_from({'claim_actor': 'the data broker',
                                        'claim_duty': 'shall not sell',
                                        'claim_subject': 'sensitive data'})
        self.assertEqual(terms['actor'], ['data', 'broker'])
        self.assertEqual(terms['duty'], ['sell'])

    def test_a_term_is_cleaned_before_it_reaches_the_index(self):
        self.assertEqual(current_law.clean_term('"Data" broker*'), 'data broker')
        self.assertEqual(current_law.clean_term('the'), '')
        self.assertEqual(current_law.match_group(['a b', 'c d']), '("a b" OR "c d")')

    def test_a_short_section_is_shown_whole_and_a_long_one_around_its_match(self):
        short = CORPUS.get('5 U.S.C. 555')['text']
        self.assertEqual(current_law.excerpt_lines(short, ['agency'], budget=100000),
                         list(range(1, len(short.split('\n')) + 1)))
        long_text = CORPUS.get('5 U.S.C. 552')['text']
        shown = current_law.excerpt_lines(long_text, ['expedited processing'])
        self.assertEqual(shown[0], 1)
        size = sum(len(long_text.split('\n')[n - 1]) for n in shown)
        self.assertLess(size, current_law.EXCERPT_CHARS + 3000)
        self.assertNotIn(2, shown, 'the window is not around the match')
        self.assertTrue(any('expedited processing' in long_text.split('\n')[n - 1].lower()
                            for n in shown))

    def test_no_corpus_is_no_corpus(self):
        saved = os.environ.get(current_law.CORPUS_ENV)
        os.environ[current_law.CORPUS_ENV] = os.path.join(TMP, 'not-built.sqlite')
        try:
            self.assertIsNone(current_law.server_corpus())
        finally:
            if saved is None:
                del os.environ[current_law.CORPUS_ENV]
            else:
                os.environ[current_law.CORPUS_ENV] = saved

    def test_the_server_reads_the_corpus_it_is_pointed_at(self):
        saved = os.environ.get(current_law.CORPUS_ENV)
        os.environ[current_law.CORPUS_ENV] = CORPUS.path
        try:
            self.assertEqual(current_law.server_corpus().path, CORPUS.path)
        finally:
            if saved is None:
                del os.environ[current_law.CORPUS_ENV]
            else:
                os.environ[current_law.CORPUS_ENV] = saved


# ------------------------------------------------------- the step, end to end

class TheSearchIsRecordedWhateverItFinds(unittest.TestCase):

    def test_none_found_releases_the_claim_with_a_bounded_note(self):
        got = run(Law())
        self.assertEqual(gate_9(got), [])
        shown = [c for c in got['findings'] if c.get('claims_absence')]
        self.assertEqual(len(shown), 1)
        note = shown[0]['coverage_note']
        self.assertIn('No provision that supplies this was found', note)
        self.assertIn('Public Law 119-142', note)
        self.assertIn('2026-11-17', note)
        self.assertNotIn('the law does nothing', note.lower())

    def test_the_record_carries_terms_sources_versions_and_date(self):
        got = run(Law())
        record = list(got['coverage'].values())[0]
        self.assertEqual(schema.check_coverage(record), [])
        self.assertEqual(record['search_terms'], current_law.terms_from(FRAME))
        self.assertEqual(record['claim_actor'], FRAME['claim_actor'])
        self.assertTrue(record['searched_at'].endswith('Z'))
        self.assertEqual(record['sources'], CORPUS.sources())
        self.assertTrue(record['lexical_pass']['queries'])
        self.assertTrue(record['lexical_pass']['candidates'])
        self.assertEqual(record['method'], 'corpus_search')
        self.assertEqual(record['run_id'], got['subject_hash'])

    def test_what_was_not_searched_is_said(self):
        record = list(run(Law())['coverage'].values())[0]
        # The fixture corpus holds the Statutes at Large (D130), so they were
        # searched; the rule library and a semantic pass still were not.
        self.assertNotIn('United States Statutes at Large', record['not_searched'])
        self.assertIn("the knowledge index's rule library", record['not_searched'])
        self.assertIsNone(record['semantic_pass'])

    def test_a_search_with_nothing_to_judge_skips_the_judge_and_is_still_recorded(self):
        frame = dict(FRAME, terms={'actor': ['zebra'], 'duty': ['paint'],
                                   'subject': ['zebra crossing tariff']})
        law = Law(frame=frame)
        got = run(law)
        self.assertEqual(law.calls(''), [], 'the judge was asked about no candidates')
        record = list(got['coverage'].values())[0]
        self.assertEqual(record['verdict'], 'none_found')
        self.assertTrue(record['lexical_pass']['queries'])
        self.assertEqual(gate_9(got), [])

    def test_the_search_is_summarised_beside_the_claim(self):
        got = run(Law())
        summary = list(got['absence_searches'].values())[0]
        self.assertEqual(summary['method'], 'corpus_search')
        self.assertTrue(summary['certified'])
        self.assertIn(summary['coverage_id'], got['coverage'])
        self.assertNotIn('authorities', summary)

    def test_the_judge_is_shown_the_candidates_with_numbered_lines(self):
        law = Law()
        run(law)
        prompt = law.calls('')[0].prompt
        self.assertIn('CANDIDATES', prompt)
        self.assertIn('%s  %s' % (label_of(DPPA), DPPA), prompt)
        self.assertIn('[2] (a) In General.', prompt)
        self.assertIn('MEASURE', prompt)

    def test_three_kinds_of_call_are_told_apart(self):
        law = Law(verdict=judge('displaced', [dppa_pointer()]),
                  checked=check('supplies_in_full'))
        run(law)
        self.assertEqual(len(law.calls('frame')), 1)
        self.assertEqual(len(law.calls('')), 1)
        self.assertEqual(len(law.calls('check')), 1)


class WhatTheClaimBecomes(unittest.TestCase):

    def test_displaced_drops_the_claim_and_names_the_provision(self):
        got = run(Law(verdict=judge('displaced', [dppa_pointer()]),
                      checked=check('supplies_in_full')))
        self.assertEqual([c for c in got['findings'] if c.get('claims_absence')], [])
        self.assertEqual(len(got['displaced_by_current_law']), 1)
        gone = got['displaced_by_current_law'][0]
        self.assertEqual(gone['displaced_by'][0]['citation'], DPPA)
        self.assertIn('shall not knowingly disclose', gone['displaced_by'][0]['quoted_passage'])
        outcomes = [e['outcome'] for e in got['by_source']['pipeline']]
        self.assertIn('displaced_by_current_law', outcomes)

    def test_a_displaced_claim_is_not_given_to_the_writing_step(self):
        law = Law(verdict=judge('displaced', [dppa_pointer()]),
                  checked=check('supplies_in_full'))
        run(law)
        self.assertEqual([r for r in law.requests if r.step == 'P11'], [],
                         'the writing step was asked to write a displaced claim')

    def test_partial_keeps_the_claim_rewritten_and_names_what_covers_it(self):
        rewritten = 'Federal law already bars State motor vehicle offices from this, not others.'
        law = Law(verdict=judge('partial', [dppa_pointer()], rewritten=rewritten),
                  checked=check('covers_part'))
        got = run(law)
        self.assertEqual(gate_9(got), [])
        shown = [c for c in got['findings'] if c.get('claims_absence')]
        self.assertEqual(len(shown), 1)
        self.assertEqual(shown[0]['substance'], rewritten)
        self.assertIn(DPPA, shown[0]['coverage_note'])
        written = [r for r in law.requests if r.step == 'P11']
        self.assertTrue(written and rewritten in written[0].prompt,
                        'the writing step did not get the rewrite')

    def test_a_displacement_the_checker_confirms_only_in_part_is_partial(self):
        got = run(Law(verdict=judge('displaced', [dppa_pointer()]),
                      checked=check('covers_part')))
        record = list(got['coverage'].values())[0]
        self.assertEqual(record['verdict'], 'partial')
        self.assertEqual(got['displaced_by_current_law'], [])

    def test_a_partial_the_checker_calls_full_stays_partial(self):
        got = run(Law(verdict=judge('partial', [dppa_pointer()]),
                      checked=check('supplies_in_full')))
        self.assertEqual(list(got['coverage'].values())[0]['verdict'], 'partial')

    def test_a_provision_the_checker_does_not_confirm_is_sent_back_and_the_claim_held(self):
        for finding in ('does_not_address', 'unclear', 'something else'):
            got = run(Law(verdict=judge('displaced', [dppa_pointer()]),
                          checked=check(finding)))
            self.assertEqual(got['displaced_by_current_law'], [], finding)
            self.assertEqual([c for c in got['findings'] if c.get('claims_absence')], [])
            self.assertTrue(any('did not settle' in p for p in gate_9(got)), gate_9(got))

    def test_the_checker_is_not_told_what_the_judge_concluded(self):
        law = Law(verdict=judge('displaced', [dppa_pointer(reach_note='SECRET REACH NOTE')],
                                rewritten='SECRET REWRITE'),
                  checked=check('supplies_in_full'))
        run(law)
        prompt = law.calls('check')[0].prompt
        self.assertNotIn('SECRET REACH NOTE', prompt)
        self.assertNotIn('SECRET REWRITE', prompt)
        self.assertNotIn('"verdict"', prompt)
        self.assertNotIn('displaced', prompt)
        self.assertIn('shall not knowingly disclose', prompt)


class TheQuoteIsTheLawsOwnWords(unittest.TestCase):

    def record(self, got):
        return list(got['coverage'].values())[0]

    def test_the_quote_is_taken_from_the_stored_text_not_typed(self):
        got = run(Law(verdict=judge('partial', [dppa_pointer()]), checked=check('covers_part')))
        provision = self.record(got)['provisions'][0]
        self.assertEqual(provision['quoted_passage'],
                         CORPUS.get(DPPA)['text'].split('\n')[1])
        self.assertIn(provision['quoted_passage'],
                      got['authorities'][provision['authority_sha256']])
        self.assertEqual(provision['authority_sha256'], CORPUS.get(DPPA)['sha256'])

    def test_a_phrase_narrows_the_quote_to_its_words(self):
        got = run(Law(verdict=judge('partial', [dppa_pointer(phrase='shall not knowingly '
                                                                    'disclose')]),
                      checked=check('covers_part')))
        self.assertEqual(self.record(got)['provisions'][0]['quoted_passage'],
                         'shall not knowingly disclose')

    def test_a_typed_quote_without_a_pointer_is_refused(self):
        typed = {'citation': DPPA, 'quoted_passage': 'shall not disclose',
                 'binds_actor': 'a State', 'reach_note': 'all of it'}
        got = run(Law(verdict=judge('displaced', [typed]), checked=check('supplies_in_full')))
        record = self.record(got)
        self.assertFalse(record['settled'])
        self.assertIn('recollection', record['refused'][0]['why'])
        self.assertEqual(got['displaced_by_current_law'], [])

    def test_a_line_the_step_was_not_shown_is_refused(self):
        got = run(Law(verdict=judge('partial', [dppa_pointer(lines=[9999])]),
                      checked=check('covers_part')))
        record = self.record(got)
        self.assertFalse(record['settled'])
        self.assertIn('not shown', record['refused'][0]['why'])
        self.assertTrue(gate_9(got))

    def test_none_found_that_also_points_at_a_provision_does_not_settle(self):
        got = run(Law(verdict=judge('none_found', [dppa_pointer()])))
        self.assertFalse(self.record(got)['settled'])
        self.assertTrue(gate_9(got))

    def test_an_unknown_verdict_does_not_settle(self):
        got = run(Law(verdict=judge('probably_fine')))
        self.assertFalse(self.record(got)['settled'])
        self.assertTrue(gate_9(got))


class WhenTheSearchCannotRun(unittest.TestCase):

    def test_a_claim_with_no_subject_is_not_searched_and_is_held(self):
        frame = {'claim_actor': 'x', 'claim_duty': 'y', 'claim_subject': '',
                 'terms': {'subject': []}}
        got = run(Law(frame=frame))
        self.assertEqual(got['coverage'], {})
        self.assertTrue(any('no search is recorded' in p for p in gate_9(got)))
        summary = list(got['absence_searches'].values())[0]
        self.assertFalse(summary['certified'])

    def test_a_model_failure_leaves_the_claim_held_rather_than_negative(self):
        class Down(Law):
            def complete(self, request):
                if request.step == 'P10':
                    raise model_mod.ModelUnavailable('down')
                return Law.complete(self, request)
        got = run(Down())
        self.assertEqual(got['coverage'], {})
        self.assertTrue(gate_9(got))
        self.assertIn(('P10', 'P06/measure/1', 'no_reply'),
                      [u[:3] for u in got['unfinished']])

    def test_a_finding_that_sends_the_scope_reaches_the_search(self):
        """Until November 18, 2026 only the old `claims_absence` flag reached P10,
        so a finding marked `absence: beyond_this_measure` was never searched."""
        law = Law()
        run(law)
        self.assertEqual(len(law.calls('frame')), 1)

    def test_without_a_corpus_nothing_changes_from_d94(self):
        got = analyse.analyse(TEXT, Law(), index_version='test-index')
        self.assertEqual(got['coverage'], {})
        self.assertEqual(got['displaced_by_current_law'], [])
        for summary in got['absence_searches'].values():
            self.assertEqual(summary['method'], 'model_recall')
            self.assertFalse(summary['certified'])
        self.assertTrue(any('no search is recorded' in p for p in gate_9(got)))

    def test_a_claim_about_the_measure_is_never_searched(self):
        law = Law(finding=dict(FINDING, absence='in_this_measure'))
        got = run(law)
        self.assertEqual([r for r in law.requests if r.step == 'P10'], [])
        self.assertEqual(got['coverage'], {})

    def test_the_quote_counts_three_calls_per_claim_with_a_corpus(self):
        context = {'measure': TEXT, 'sections': {'sec2': TEXT}, 'register': 'plain'}
        without = dict((r['step'], r['units']) for r in analyse.plan_for(context))
        context['corpus'] = CORPUS
        with_it = dict((r['step'], r['units']) for r in analyse.plan_for(context))
        self.assertEqual(with_it['P10'], without['P10'] * current_law.CALLS_PER_CLAIM)


# ------------------------------------------------------------------- gate 9

class GateNineReadsTheRecord(unittest.TestCase):
    """Gate 9 decides from the record, and the record has to hold up."""

    def settled_result(self):
        got = run(Law(verdict=judge('partial', [dppa_pointer()]), checked=check('covers_part')))
        claim = [c for c in got['findings'] if c.get('claims_absence')][0]
        return {'text': TEXT, 'sections': {}, 'authorities': dict(got['authorities']),
                'coverage': json.loads(json.dumps(got['coverage'])),
                'claims': [dict(claim, quotes=[])], 'run_strings': []}

    def gate_9_problems(self, result):
        return [f['problem'] for f in gates.gate_9(result)]

    def test_a_settled_record_passes(self):
        self.assertEqual(self.gate_9_problems(self.settled_result()), [])

    def test_a_quote_not_in_its_authority_word_for_word_fails(self):
        result = self.settled_result()
        record = list(result['coverage'].values())[0]
        record['provisions'][0]['quoted_passage'] = 'shall not disclose anything ever'
        self.assertTrue(any('word for word' in p for p in self.gate_9_problems(result)))

    def test_a_provision_whose_authority_is_not_stored_fails(self):
        result = self.settled_result()
        result['authorities'] = {}
        self.assertTrue(any('is not stored' in p for p in self.gate_9_problems(result)))

    def test_a_record_that_did_not_settle_fails(self):
        result = self.settled_result()
        list(result['coverage'].values())[0]['settled'] = False
        self.assertTrue(any('did not settle' in p for p in self.gate_9_problems(result)))

    def test_a_record_with_no_search_terms_fails(self):
        result = self.settled_result()
        list(result['coverage'].values())[0]['search_terms'] = {}
        self.assertTrue(any('no search terms' in p for p in self.gate_9_problems(result)))

    def test_a_displaced_claim_that_reaches_the_gates_is_not_shown(self):
        result = self.settled_result()
        list(result['coverage'].values())[0]['verdict'] = 'displaced'
        self.assertTrue(any('found the rule' in p for p in self.gate_9_problems(result)))

    def test_a_claim_that_reaches_past_the_measure_with_no_record_is_withheld(self):
        result = self.settled_result()
        result['claims'][0]['coverage_id'] = None
        self.assertTrue(any('no search is recorded' in p for p in self.gate_9_problems(result)))


class ThePromptsAskForPointers(unittest.TestCase):

    def test_p10_asks_for_lines_not_typed_quotes(self):
        text = pipeline.load_prompt('P10')
        self.assertIn('"lines"', text)
        self.assertIn('Never retype them', text)
        self.assertNotIn('"quoted_passage"', text)

    def test_the_frame_and_check_prompts_exist_and_say_what_they_return(self):
        self.assertIn('"terms"', current_law.load(current_law.FRAME_PROMPT))
        check_text = current_law.load(current_law.CHECK_PROMPT)
        for finding in current_law.CHECK_FINDINGS:
            self.assertIn('"%s"' % finding, check_text)

    def test_the_prompts_name_every_verdict_the_record_accepts(self):
        text = pipeline.load_prompt('P10')
        for verdict in schema.VERDICTS:
            self.assertIn('"%s"' % verdict, text)


if __name__ == '__main__':
    unittest.main()
