"""Conflicts of interest as their own step, with web search (D121).

Project lead, November 18, 2026: "state any widely documented tie between that
person and anyone the measure affects, or any industries they may have
associations with." The test the lead set: reading the Epstein Files
Transparency Act, the tool should find that Todd Blanche and Pam Bondi had
previously existing ties with Trump, and that Trump had previously existing ties
with Epstein. These hold:

1. The step is registered: it waits for classification, runs beside the finding
   steps, is given web search and web fetch with limits above specific
   inquiry's, reads the measure numbered and classification, and its prompt
   works in the lead's five steps in the lead's order. Adversarial review no
   longer asks for conflicts.
2. Every conflict is a claim through the gates, held to pages fetched in that
   call with the passage found on them. A tie with no source, a holder named
   from memory, a search result cited as a source, a page another call read and
   a passage not on the page are each not shown and recorded with the reason.
3. On a stubbed EFTA-like run where the search and fetch blocks support Blanche
   to Trump and Trump to Epstein, the two-link chain is reported, with each
   source's address and date, and the conflict is linked to the finding about
   the same words. Conflicts still arrive only with the finished result.
4. The quote prices the step's searches on its limit, and the library shows the
   conflicts that passed and never the record of those that did not.

The page texts below are stand-ins written for this test, at example.org
addresses. They are not quotations of any real page.
"""
import unittest as _unittest
raise _unittest.SkipTest("Needs the knowledge index or the current-law data, which are not in this public copy. It runs on every change in the project's private repository.")
import json
import os
import re
import sys
import types
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'api'))
import analyse  # noqa: E402
import credits  # noqa: E402
import anthropic_model as am  # noqa: E402
import gates  # noqa: E402
import library  # noqa: E402
import model as model_mod  # noqa: E402
import pipeline  # noqa: E402

B = types.SimpleNamespace
PC = pipeline.CONFLICTS

HOLDER = 'https://news.example.org/2026/blanche-confirmed'
BLANCHE = 'https://news.example.org/2024/blanche-trump-lawyer'
EPSTEIN = 'https://news.example.org/2019/trump-epstein-friendship'
ONLY_SEARCHED = 'https://listing.example.net/officials'
HOLDER_TEXT = ('The Senate confirmed Todd Blanche as Attorney General\non August 6, 2026. '
               'He had been acting Attorney General since April.')
BLANCHE_TEXT = ('Todd Blanche served as a personal defense lawyer for Donald Trump in his '
                'New York criminal trial in 2024.')
EPSTEIN_TEXT = ('Donald Trump and Jeffrey Epstein were  friends and socialized together in '
                'Palm Beach and New York in the 1990s, according to the report.')

MEASURE = ('SEC. 2. RELEASE OF RECORDS. (a) The Attorney General shall make publicly available '
           'all unclassified records relating to Jeffrey Epstein. (b) The Attorney General may '
           'withhold records that would identify a victim.')

FINDING = {'title': 'The Attorney General alone decides what is withheld from the records',
           'substance': 'The official whose department is in the records decides what is held '
                        'back, and no one outside reviews it.',
           'kind': 'risk', 'severity': 'significant', 'confidence': 'high', 'level': 'text',
           'sentences': [5], 'records': ['shall-may-ambiguity'],
           'who_gains': 'The department that controls the records.'}


def fetch(n, url, text, when):
    return [B(type='server_tool_use', id='f%d' % n, name='web_fetch', input={'url': url}),
            B(type='web_fetch_tool_result', tool_use_id='f%d' % n,
              content=B(type='web_fetch_result', url=url, retrieved_at=when,
                        content=B(type='document', title='Page %d' % n,
                                  source=B(type='text', media_type='text/plain',
                                           data=text))))]


def research(pages=None):
    """Two searches and the pages a conflicts call read, as the provider sends them."""
    blocks = [B(type='server_tool_use', id='s1', name='web_search',
                input={'query': 'current Attorney General'}),
              B(type='web_search_tool_result', tool_use_id='s1',
                content=[B(type='web_search_result', url=HOLDER, title='Confirmed',
                           encrypted_content='x', page_age=None),
                         B(type='web_search_result', url=ONLY_SEARCHED, title='Officials',
                           encrypted_content='y', page_age=None)]),
              B(type='server_tool_use', id='s2', name='web_search',
                input={'query': 'Trump Epstein relationship'}),
              B(type='web_search_tool_result', tool_use_id='s2',
                content=[B(type='web_search_result', url=EPSTEIN, title='Friendship',
                           encrypted_content='z', page_age=None)])]
    pages = pages if pages is not None else [(HOLDER, HOLDER_TEXT), (BLANCHE, BLANCHE_TEXT),
                                             (EPSTEIN, EPSTEIN_TEXT)]
    for n, (url, text) in enumerate(pages, 1):
        blocks += fetch(n, url, text, '2026-11-18T10:0%d:00Z' % n)
    use = B(input_tokens=1000, output_tokens=100, cache_read_input_tokens=0,
            cache_creation_input_tokens=0,
            server_tool_use=B(web_search_requests=2, web_fetch_requests=len(pages)))
    return am.research_from(blocks, use)


def source(url, passage, published=''):
    return {'url': url, 'title': 'A page', 'published': published, 'passage': passage}


HOLDS = {'name': 'Todd Blanche', 'as_of': '2026-08-06',
         'sources': [source(HOLDER, 'The Senate confirmed Todd Blanche as Attorney General '
                                    'on August 6, 2026.', '2026-08-06')]}
TO_TRUMP = {'from': 'Todd Blanche', 'to': 'Donald Trump', 'kind': 'client', 'date': '2024',
            'tie': 'Todd Blanche was Donald Trump\'s personal defense lawyer in 2024.',
            'sources': [source(BLANCHE, 'Todd Blanche served as a personal defense lawyer for '
                                        'Donald Trump', '2024-05-30')]}
TO_EPSTEIN = {'from': 'Donald Trump', 'to': 'Jeffrey Epstein', 'kind': 'personal',
              'date': '1990s',
              'tie': 'Donald Trump and Jeffrey Epstein were friends in the 1990s.',
              'sources': [source(EPSTEIN, 'Donald Trump and Jeffrey Epstein were friends and '
                                          'socialized together', '2019-07-09')]}
CHAIN = {'who': 'Todd Blanche', 'level': 'person', 'office': 'Attorney General',
         'power': 'what to release and what to withhold', 'sentences': [4, 5],
         'holder': HOLDS, 'affected': 'Jeffrey Epstein and the people named in his records',
         'links': [TO_TRUMP, TO_EPSTEIN],
         'claim': 'Attorney General Todd Blanche, who decides what Epstein records to withhold, '
                  'was the personal lawyer of Donald Trump, a friend of Epstein.',
         'detail': 'The Act gives the Attorney General the decision. It names no one outside '
                   'the Department to review it and has no recusal rule.'}
BODY = {'who': 'The Department of Justice', 'level': 'body',
        'office': 'The Department of Justice', 'power': 'what to release', 'sentences': [4],
        'affected': 'The Department of Justice itself',
        'links': [{'from': 'The Department of Justice', 'to': 'its own Epstein records',
                   'kind': 'other', 'tie': 'The Department decides on records about its '
                                           'own decisions.', 'sentences': [4]}],
        'claim': 'The Department of Justice decides what to release from records that '
                 'document its own decisions in the Epstein case.',
        'detail': 'No one outside the Department reviews what is withheld.'}


def with_(conflict, **change):
    out = json.loads(json.dumps(conflict))
    out.update(change)
    return out


def bondi_unsourced():
    return with_(CHAIN, who='Pam Bondi',
                 holder={'name': 'Pam Bondi', 'as_of': '2026-03-01', 'sources': []},
                 links=[{'from': 'Pam Bondi', 'to': 'Donald Trump', 'kind': 'client',
                         'tie': 'Pam Bondi was a lawyer for Donald Trump.'}],
                 claim='Pam Bondi, who decided what to withhold, was a lawyer for Trump.')


class Scripted(model_mod.Model):
    """Every step answers in its own shape; the conflicts step searches and reads."""

    name = 'scripted'

    def __init__(self, conflicts, pages=None, conf_note=''):
        self.conflicts = conflicts
        self.pages = pages
        self.conf_note = conf_note
        self.requests = []

    def complete(self, request):
        self.requests.append(request)
        step = request.step
        if step == 'P01':
            return json.dumps({'short': 'Epstein Records Act', 'force': 'binding-if-enacted'})
        if step == 'P06':
            return json.dumps({'findings': [FINDING]})
        if step == PC:
            return model_mod.Reply(json.dumps({'affected': [], 'deciders': [],
                                               'conflicts': self.conflicts,
                                               'conf_note': self.conf_note}),
                                   research(self.pages))
        if step == 'P11':
            return json.dumps({'written': [{'id': 'P06/measure/1',
                                            'text': 'One official decides what is withheld.'}],
                               'held': []})
        return json.dumps({'findings': []})

    def spent(self):
        return 0.0


def run(conflicts, pages=None, conf_note='', events=None):
    model = Scripted(conflicts, pages, conf_note)
    on_event = (lambda kind, data: events.append((kind, data))) if events is not None else None
    result = analyse.analyse(MEASURE, model, index_version='v-test', on_event=on_event)
    return model, result


# ------------------------------------------------------- 1. the step itself

class TheStepIsRegistered(unittest.TestCase):
    def test_it_runs_after_classification_and_beside_the_finding_steps(self):
        self.assertIn(PC, pipeline.RUN_STEPS)
        # D147 (audit items D2 and D4): it reads the purpose and promises, and its
        # rated findings go to the skeptic, which now waits for it.
        self.assertEqual(pipeline.DEPENDS_ON[PC], ('P01', 'P02'))
        self.assertIn(PC, pipeline.RUNS_BESIDE)
        self.assertIn(PC, pipeline.DEPENDS_ON[pipeline.SKEPTIC_STEP])
        self.assertEqual(pipeline.MODEL_FOR[PC], model_mod.STRONG)

    def test_it_has_web_search_and_fetch_with_limits_above_specific_inquiry(self):
        tools = pipeline.RESEARCH_TOOLS[PC]
        self.assertEqual(tools[model_mod.WEB_SEARCH]['max_uses'],
                         pipeline.CONFLICT_SEARCHES_PER_CALL)
        self.assertEqual(tools[model_mod.WEB_FETCH]['max_uses'],
                         pipeline.CONFLICT_FETCHES_PER_CALL)
        for name in model_mod.TOOLS:
            self.assertGreater(tools[name]['max_uses'],
                               pipeline.RESEARCH_TOOLS['P08'][name]['max_uses'], name)
        request = model_mod.Request(PC, '', model_mod.STRONG, 'p', tools=tools)
        sent = am.server_tools(request)
        self.assertEqual([t['max_uses'] for t in sent], [20, 20])
        self.assertTrue(all(t['allowed_callers'] == ['direct'] for t in sent))

    def test_it_reads_classification_and_the_numbered_measure(self):
        context = {'measure': MEASURE, 'carry': {'classification': {'short': 'ERA'}}}
        prompt = pipeline.prompt_for(PC, context)
        self.assertIn('CLASSIFICATION:', prompt)
        self.assertIn('"short": "ERA"', prompt)
        self.assertIn('MEASURE, one numbered sentence per line', prompt)

    def test_it_still_runs_when_classification_did_not_finish(self):
        prompt = pipeline.prompt_for(PC, {'measure': MEASURE})
        self.assertIn('CLASSIFICATION: none', prompt)

    def test_classification_is_carried_once_it_finishes(self):
        report = [{'step': 'P01', 'results': [{'status': 'complete', 'unit': '',
                                               'output': {'short': 'ERA'}}]}]
        context = pipeline.carry_forward({'measure': MEASURE}, report)
        self.assertEqual(context['carry']['classification'], {'short': 'ERA'})

    def test_the_prompt_works_in_the_leads_five_steps_in_order(self):
        body = pipeline.load_prompt(PC)
        marks = ['1. Who the measure affects', '2. Who decides', '3. Ties',
                 '4. The appointment chain', '5. State each connection plainly']
        at = [body.index(m) for m in marks]
        self.assertEqual(at, sorted(at))
        for words in ('people named in records the measure concerns',
                      'find by search who holds each office now, with the date',
                      'personal and family relationships', 'former employers, firms and clients',
                      'industry associations', 'financial holdings',
                      'major donors and political backers',
                      'who appointed them and who can remove them',
                      # D122: careful, attributed language; unsourced ties and
                      # partial chains reported, labelled; undated ties fine.
                      'Use careful language', 'according to', 'worth a look',
                      'report it with an empty "sources" list', 'date unknown',
                      'Report a chain even when only some of its links are sourced',
                      'Institutions'):
            self.assertIn(words, body)

    def test_the_prompt_adds_no_softening_of_its_own(self):
        body = pipeline.load_prompt(PC).lower()
        for softening in ('never allege', 'allegedly', 'as far as you know',
                          'return an empty list if'):
            self.assertNotIn(softening, body)

    def test_adversarial_review_no_longer_asks_for_conflicts(self):
        body = pipeline.load_prompt('P06')
        self.assertNotIn('"conflicts"', body)
        self.assertNotIn('conf_note', body)

    def test_every_tool_the_step_sends_goes_through_the_seam(self):
        sent = []

        class Model(model_mod.Model):
            def complete(self, request):
                sent.append(request)
                return model_mod.Reply('{"conflicts": []}', research([]))

        got = pipeline.run_unit(PC, '', {'measure': MEASURE}, Model())
        self.assertEqual(sent[0].tools, pipeline.RESEARCH_TOOLS[PC])
        self.assertEqual(got['research']['counts']['web_search_requests'], 2)


# ----------------------------------------------- 2. a conflict is a claim

def judged(*conflicts, **kw):
    report = [{'step': PC, 'results': [
        {'step': PC, 'unit': '', 'status': kw.get('status', 'complete'),
         'output': {'conflicts': list(conflicts), 'conf_note': kw.get('note', '')},
         'research': research(kw.get('pages'))}]}]
    report += kw.get('more', [])
    claims, outcome = analyse.conflict_claims(report, MEASURE)
    calls = analyse.research_calls(report)
    pages, about, searched = analyse.merged_calls(calls)
    verdict = gates.run_gates({'text': MEASURE, 'sections': {pipeline.MEASURE_UNIT: MEASURE},
                               'documents': pages, 'searched': sorted(searched),
                               'documents_by_call': dict((c, v['documents'])
                                                         for c, v in calls.items()),
                               'searched_by_call': dict((c, sorted(v['searched']))
                                                        for c, v in calls.items()),
                               'claims': claims})
    part, withheld = analyse.shown_conflicts(claims, verdict, outcome, about, [],
                                             {pipeline.MEASURE_UNIT: 0})
    return claims, verdict, part, withheld


def reasons(withheld):
    return json.dumps([w['reasons'] for w in withheld])


class EveryConflictFacesTheGates(unittest.TestCase):
    def test_a_sourced_chain_is_shown_with_both_links(self):
        claims, verdict, part, withheld = judged(CHAIN)
        self.assertEqual(claims[0]['claim_kind'], 'conflict')
        self.assertEqual(withheld, [])
        shown = part['conflicts'][0]
        self.assertEqual([(l['from'], l['to']) for l in shown['chain']],
                         [('Todd Blanche', 'Donald Trump'), ('Donald Trump', 'Jeffrey Epstein')])

    def test_a_tie_with_no_source_is_not_shown_and_the_reason_is_recorded(self):
        _, verdict, part, withheld = judged(bondi_unsourced())
        self.assertEqual(part['conflicts'], [])
        self.assertEqual(withheld[0]['who'], 'Pam Bondi')
        self.assertEqual(withheld[0]['gates'], [3])
        self.assertIn('a tie that cannot be sourced is left out', reasons(withheld))

    def test_one_unsourced_link_withholds_the_whole_chain(self):
        broken = with_(CHAIN, links=[TO_TRUMP, dict(TO_EPSTEIN, sources=[])])
        _, _, part, withheld = judged(broken)
        self.assertEqual(part['conflicts'], [])
        self.assertIn('Jeffrey Epstein were friends', reasons(withheld))

    def test_a_person_named_as_holder_from_memory_is_not_shown(self):
        for holder in (None, {'name': 'Todd Blanche', 'as_of': '2026-08-06', 'sources': []}):
            conflict = with_(CHAIN)
            if holder is None:
                conflict.pop('holder')
            else:
                conflict['holder'] = holder
            _, _, part, withheld = judged(conflict)
            self.assertEqual(part['conflicts'], [], holder)
            self.assertIn('holds the office of Attorney General', reasons(withheld))

    def test_a_search_result_is_never_a_source(self):
        link = dict(TO_TRUMP, sources=[source(ONLY_SEARCHED, 'Todd Blanche')])
        _, _, part, withheld = judged(with_(CHAIN, links=[link, TO_EPSTEIN]))
        self.assertEqual(part['conflicts'], [])
        self.assertIn('only a search result', reasons(withheld))

    def test_a_page_never_read_is_refused(self):
        link = dict(TO_TRUMP, sources=[source('https://made.up.example/x', 'Todd Blanche')])
        _, _, part, withheld = judged(with_(CHAIN, links=[link, TO_EPSTEIN]))
        self.assertEqual(part['conflicts'], [])
        self.assertIn('was not read in this call', reasons(withheld))

    def test_a_page_another_call_read_is_refused(self):
        """Specific inquiry read the Blanche page; this call did not."""
        other = {'step': 'P08', 'results': [{'step': 'P08', 'unit': 'P06/measure/1',
                                             'status': 'complete', 'output': {},
                                             'research': research([(BLANCHE, BLANCHE_TEXT)])}]}
        pages = [(HOLDER, HOLDER_TEXT), (EPSTEIN, EPSTEIN_TEXT)]
        _, _, part, withheld = judged(CHAIN, pages=pages, more=[other])
        self.assertEqual(part['conflicts'], [])
        self.assertIn('read by another research call', reasons(withheld))

    def test_a_passage_not_on_the_page_word_for_word_is_refused(self):
        link = dict(TO_TRUMP, sources=[source(BLANCHE, 'Todd Blanche was the closest adviser '
                                                       'of Donald Trump')])
        _, _, part, withheld = judged(with_(CHAIN, links=[link, TO_EPSTEIN]))
        self.assertEqual(part['conflicts'], [])
        self.assertIn('not on %s word for word' % BLANCHE, reasons(withheld))

    def test_the_passage_match_ignores_spacing_only(self):
        """The stand-in page has a line break and a double space inside passages."""
        _, _, part, _ = judged(CHAIN)
        self.assertEqual(len(part['conflicts']), 1)

    def test_an_undated_tie_is_refused(self):
        link = dict(TO_TRUMP, date='', sources=[dict(TO_TRUMP['sources'][0], published='')])
        _, _, part, withheld = judged(with_(CHAIN, links=[link, TO_EPSTEIN]))
        self.assertEqual(part['conflicts'], [])
        self.assertIn('no date for', reasons(withheld))

    def test_a_conflict_the_step_marked_unverified_is_not_shown(self):
        _, _, part, _ = judged(with_(CHAIN, unverified=True))
        self.assertEqual(part['conflicts'], [])

    def test_a_conflict_with_no_tie_at_all_is_not_shown(self):
        _, _, part, withheld = judged(with_(CHAIN, links=[]))
        self.assertEqual(part['conflicts'], [])
        self.assertIn('states no tie', reasons(withheld))

    def test_an_institution_rests_on_the_measures_own_words(self):
        claims, _, part, withheld = judged(BODY)
        self.assertEqual(withheld, [])
        shown = part['conflicts'][0]
        self.assertEqual(shown['level'], 'body')
        self.assertIsNone(shown['holder'])
        self.assertTrue(shown['links'][0]['passages'][0].startswith('(a) The Attorney General'))

    def test_a_tie_pointing_at_sentences_the_measure_does_not_have_is_not_shown(self):
        link = dict(BODY['links'][0], sentences=[99])
        _, _, part, withheld = judged(with_(BODY, links=[link]))
        self.assertEqual(part['conflicts'], [])
        self.assertIn('records about its own decisions', reasons(withheld))

    def test_a_conflict_at_no_known_level_is_not_shown(self):
        _, _, part, _ = judged(with_(CHAIN, level='rumour'))
        self.assertEqual(part['conflicts'], [])

    def test_shown_conflicts_come_people_first_then_offices_then_institutions(self):
        office = with_(CHAIN, who='The President', level='office', links=[TO_EPSTEIN],
                       holder=dict(HOLDS, name='Donald Trump'))
        _, _, part, _ = judged(BODY, office, CHAIN)
        self.assertEqual([c['level'] for c in part['conflicts']], ['person', 'office', 'body'])

    def test_the_notes_say_why_nothing_is_shown(self):
        self.assertEqual(judged(note='The Act gives no one a decision.')[2]['conf_note'],
                         'The Act gives no one a decision.')
        self.assertEqual(judged(bondi_unsourced(), note='ignored')[2]['conf_note'],
                         analyse.CONFLICT_NOTES['none_shown'])
        self.assertEqual(judged(CHAIN, status='no_reply')[2]['conf_note'],
                         analyse.CONFLICT_NOTES['not_run'])


# ----------------------------------------------- 3. the EFTA-like case end to end

class TheEftaTestTheLeadSet(unittest.TestCase):
    """Blanche to Trump, Trump to Epstein; Bondi's tie given with no source."""

    @classmethod
    def setUpClass(cls):
        cls.events = []
        cls.model, cls.result = run([CHAIN, bondi_unsourced(), BODY], events=cls.events)
        cls.part = cls.result['parts']['conflicts']
        cls.blanche = next(c for c in cls.part['conflicts'] if c['who'] == 'Todd Blanche')

    def test_the_conflicts_step_ran_once_with_its_tools_after_classification(self):
        calls = [r for r in self.model.requests if r.step == PC]
        self.assertEqual(len(calls), 1)
        self.assertEqual(calls[0].tools, pipeline.RESEARCH_TOOLS[PC])
        self.assertIn('Epstein Records Act', calls[0].prompt)

    def test_the_two_link_chain_is_reported(self):
        chain = self.blanche['chain']
        self.assertEqual([(l['from'], l['to']) for l in chain],
                         [('Todd Blanche', 'Donald Trump'), ('Donald Trump', 'Jeffrey Epstein')])
        self.assertEqual(chain[1]['sources'][0]['url'], EPSTEIN)
        self.assertEqual(self.blanche['holder']['name'], 'Todd Blanche')
        self.assertEqual(self.blanche['holder']['as_of'], '2026-08-06')

    def test_each_source_carries_its_address_and_its_dates(self):
        by_url = dict((s['url'], s) for s in self.blanche['sources'])
        self.assertEqual(sorted(by_url), sorted([HOLDER, BLANCHE, EPSTEIN]))
        self.assertEqual(by_url[BLANCHE]['published'], '2024-05-30')
        self.assertEqual(by_url[BLANCHE]['retrieved_at'], '2026-11-18T10:02:00Z')

    def test_the_power_is_quoted_and_the_finding_about_it_is_linked(self):
        self.assertIn('may withhold records', self.blanche['quotes'][-1]['quoted_text'])
        self.assertIn('P06/measure/1', [f['claim_id'] for f in self.result['findings']])
        self.assertEqual(self.blanche['findings'], ['P06/measure/1'])
        body = next(c for c in self.part['conflicts'] if c['level'] == 'body')
        self.assertEqual(body['findings'], [], 'sentence 4 is not what the finding is about')

    def test_an_unsourced_tie_is_shown_and_labelled_unconfirmed(self):
        # D122: "an unsourced link ... could be worth taking a look at", with
        # careful language. It is shown, labelled, never presented as sourced.
        bondi = next(c for c in self.part['conflicts'] if c['who'] == 'Pam Bondi')
        self.assertEqual(bondi['support'], analyse.SUPPORT_UNCONFIRMED)
        for link in bondi['links']:
            self.assertEqual(link['support'], analyse.SUPPORT_UNCONFIRMED)
            self.assertEqual(link['sources'], [])
            self.assertIn('not confirmed', link['support_note'])
        self.assertEqual(self.result['conflicts_withheld'], [])

    def test_a_sourced_link_says_it_is_reported_not_that_it_is_fact(self):
        for link in self.blanche['links']:
            self.assertEqual(link['support'], analyse.SUPPORT_SOURCED)
            self.assertIn('reported', link['support_note'])

    def test_conflicts_are_kept_out_of_the_findings_record(self):
        ids = set(w['claim_id'] for w in self.result['conflicts_withheld'])
        self.assertFalse(ids & set(self.result['withheld']))
        self.assertFalse(ids & set(f['claim_id'] for f in self.result['gate_failures']))

    def test_what_the_step_searched_and_read_is_counted(self):
        self.assertEqual(self.result['conflicts_research'],
                         {'searches': 2, 'fetches': 3, 'raised': 3, 'shown': 3})

    def test_conflicts_arrive_only_with_the_finished_result(self):
        parts = [d['part'] for kind, d in self.events if kind == 'part']
        self.assertNotIn('conflicts', parts)
        started = [d['step'] for kind, d in self.events if kind == 'step_started']
        self.assertIn(PC, started, 'the live screen hears the step like any other')

    def test_the_step_is_in_the_checks_applied(self):
        self.assertIn(PC, [s['step'] for s in self.result['checks_applied']['ran']])


# ------------------------------------------------------------ 4. price and library

class PricedAndPublished(unittest.TestCase):
    def test_the_quote_prices_the_searches_on_a_measurement_or_the_limit(self):
        # The limit until a live run has measured the step, then the measurement (D124).
        row = next(r for r in analyse.plan_for({'measure': MEASURE, 'sections': {}})
                   if r['step'] == PC)
        expected, measured = credits.searches_for(PC, pipeline.CONFLICT_SEARCHES_PER_CALL)
        self.assertEqual(row['searches_per_unit'], expected)
        self.assertEqual(row['searches_measured'], measured)
        self.assertEqual(row['units'], 1)

    def test_the_library_shows_every_conflict_with_its_support(self):
        _, result = run([CHAIN, bondi_unsourced()])
        public = library.public_result(result)
        shown = public['parts']['conflicts']['conflicts']
        self.assertEqual([c['who'] for c in shown], ['Todd Blanche', 'Pam Bondi'])
        self.assertEqual([c['support'] for c in shown],
                         [analyse.SUPPORT_SOURCED, analyse.SUPPORT_UNCONFIRMED])
        self.assertNotIn('conflicts_withheld', public)


class TheStageHasARow(unittest.TestCase):
    def test_the_schema_names_the_step_and_the_claim_kind(self):
        with open(os.path.join(ROOT, 'api', 'schema', '008_conflicts_stage.sql'),
                  encoding='utf-8') as handle:
            sql = handle.read()
        self.assertRegex(sql, r"\('PC',\s*13,\s*'Conflicts of interest'")
        self.assertIn("alter type claim_kind add value if not exists 'conflict'", sql)
        rows = re.findall(r"\('(\w+)',\s*(\d+),", sql)
        self.assertEqual(rows, [('PC', '13')])


if __name__ == '__main__':
    unittest.main()


class D122PartialChainsAndUndatedTies(unittest.TestCase):
    """A chain is not all or nothing, and an undated tie is shown with "date unknown"."""

    def test_a_chain_with_one_unconfirmed_link_is_shown_as_partly_supported(self):
        claim = {'claim_id': 'PC/measure/1', 'research_call': 'c', 'unverified': False,
                 'unsourced': [], 'office': 'Attorney General', 'who': 'A',
                 'holder': None,
                 'links': [{'tie': 'A worked for B.', 'date': '', 'passages': [],
                            'sources': [{'url': 'https://example.org/a', 'title': 'Paper',
                                         'published': '', 'passage': 'A worked for B.'}]},
                           {'tie': 'B knew C.', 'date': '', 'passages': [],
                            'sources': [{'url': 'https://example.org/never-read', 'title': 'X',
                                         'published': '', 'passage': 'B knew C.'}]}]}
        analyse.label_conflicts([claim], {'c': {'https://example.org/a': 'Records show A worked for B.'}})
        first, second = claim['links']
        self.assertEqual(first['support'], analyse.SUPPORT_SOURCED)
        self.assertEqual(second['support'], analyse.SUPPORT_UNCONFIRMED)
        self.assertEqual(second['sources'], [], 'a citation that does not hold up is taken off')
        self.assertEqual(claim['support'], 'partly')
        self.assertEqual(first['date'], analyse.DATE_UNKNOWN)
        self.assertFalse(first['date_known'])
        self.assertEqual(len(claim['world_claims']), 1)


class TheDemosGuideIsInTheInstructions(unittest.TestCase):
    """D186: the demo's conflicts guide is in the conflicts step's instructions word for word."""

    def test_every_question_tie_and_type_is_there_word_for_word(self):
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        with open(os.path.join(root, 'demo', 'coi.json'), encoding='utf-8') as h:
            guide = json.load(h)
        with open(os.path.join(root, 'api', 'prompts', 'PC.txt'), encoding='utf-8') as h:
            prompt = h.read()
        wanted = guide['jobs'] + guide['ties']
        for t in guide['types']:
            wanted += [t['name'], t['plain'], 'What to check: ' + t['check'],
                       'Safeguards to look for: ' + t['guard']]
        missing = [w for w in wanted if w not in prompt]
        self.assertEqual(missing, [], 'not in api/prompts/PC.txt word for word')
        self.assertEqual(len(guide['jobs']), 11)
        self.assertEqual(len(guide['ties']), 6)
        self.assertEqual(len(guide['types']), 14)


class AnUnsourcedTieIsStillReported(unittest.TestCase):
    """D187: the demo's "Report a tie only with a source." does not override D122."""

    def test_the_prompt_says_an_unsourced_tie_is_reported(self):
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        with open(os.path.join(root, 'api', 'prompts', 'PC.txt'), encoding='utf-8') as h:
            prompt = h.read()
        self.assertIn('report a tie you could not find a source for as well', prompt)
        self.assertIn('with an empty "sources" list and couched language', prompt)
