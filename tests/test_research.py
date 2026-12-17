"""Specific inquiry and research, roadmap M1 substep 6.8.

"For every critical finding, server-side web search finds and names exactly
what is exempt, overlooked or excluded, with sources." These hold four things:

1. Only the research step sends a tool, and every tool it sends has a limit
   per call (`pipeline.RESEARCH_TOOLS`).
2. The real model turns the provider's search and fetch blocks into a record
   of what was looked up and read, and counts and prices the searches. Tested
   with a stand-in for the SDK, so no network and no key: the search tool use
   blocks are built here, in the shapes the provider documents.
3. Every answer is a claim the gates decide on. A fact rests on a page the step
   fetched and a passage on it word for word; a search result is never a
   source; an invented address is refused; a statement of law needs an official
   text, a separate check and a current record. What fails is listed as still
   open with the reason, never dropped.
4. A whole analysis with a critical finding carries its specifics, its "what
   the wording lets someone do" line, its pattern family and the checks applied.
"""
import unittest as _unittest
raise _unittest.SkipTest("Needs the knowledge index or the current-law data, which are not in this public copy. It runs on every change in the project's private repository.")
import json
import os
import sys
import types
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'api'))
import analyse  # noqa: E402
import anthropic_model as am  # noqa: E402
import credits  # noqa: E402
import durable  # noqa: E402
import gates  # noqa: E402
import model as model_mod  # noqa: E402
import pipeline  # noqa: E402

B = types.SimpleNamespace

NEWS = 'https://news.example.org/2026/exempt-firms'
LAW = 'https://uscode.house.gov/view.xhtml?req=granuleid:USC-prelim-title5-section552'
BLOG = 'https://blog.example.com/what-552-says'
ONLY_SEARCHED = 'https://other.example.net/listing'
NEWS_TEXT = ('Regulators said on March 3, 2026 that   412 firms\nqualify for the small '
             'operator exemption. The figure was released by the agency.')
LAW_TEXT = ('(b) This section does not apply to matters that are specifically exempted '
            'from disclosure by statute.')


# ------------------------------------------------- the provider's blocks

def search_blocks():
    """A reply that searched twice (one failed), fetched three pages, then answered."""
    return [
        B(type='text', text='I will look this up.'),
        B(type='server_tool_use', id='s1', name='web_search',
          input={'query': 'small operator exemption firms'}),
        B(type='web_search_tool_result', tool_use_id='s1',
          content=[B(type='web_search_result', url=NEWS, title='Exempt firms',
                     encrypted_content='xx', page_age='March 3, 2026'),
                   B(type='web_search_result', url=ONLY_SEARCHED, title='A listing',
                     encrypted_content='yy', page_age=None)]),
        B(type='server_tool_use', id='s2', name='web_search', input={'query': 'again'}),
        B(type='web_search_tool_result', tool_use_id='s2',
          content=B(type='web_search_tool_result_error', error_code='too_many_requests')),
        B(type='server_tool_use', id='f1', name='web_fetch', input={'url': NEWS}),
        B(type='web_fetch_tool_result', tool_use_id='f1',
          content=B(type='web_fetch_result', url=NEWS, retrieved_at='2026-11-18T10:00:00Z',
                    content=B(type='document', title='Exempt firms',
                              source=B(type='text', media_type='text/plain',
                                       data=NEWS_TEXT)))),
        B(type='server_tool_use', id='f2', name='web_fetch', input={'url': LAW}),
        B(type='web_fetch_tool_result', tool_use_id='f2',
          content=B(type='web_fetch_result', url=LAW, retrieved_at='2026-11-18T10:01:00Z',
                    content=B(type='document', title='5 USC 552',
                              source=B(type='text', media_type='text/plain',
                                       data=LAW_TEXT)))),
        B(type='server_tool_use', id='f3', name='web_fetch',
          input={'url': 'https://www.govinfo.gov/x.pdf'}),
        B(type='web_fetch_tool_result', tool_use_id='f3',
          content=B(type='web_fetch_result', url='https://www.govinfo.gov/x.pdf',
                    retrieved_at='2026-11-18T10:02:00Z',
                    content=B(type='document', title=None,
                              source=B(type='base64', media_type='application/pdf',
                                       data='JVBERi0=')))),
        B(type='server_tool_use', id='f4', name='web_fetch', input={'url': BLOG}),
        B(type='web_fetch_tool_result', tool_use_id='f4',
          content=B(type='web_fetch_tool_result_error', error_code='url_not_accessible')),
        B(type='text', text='{"q": "Who is exempt?", ', citations=[]),
        B(type='text', text=None),
        B(type='text', text='"answers": [], "open": []}', citations=[B()]),
    ]


def usage(searches=0, fetches=0, out=100):
    return B(input_tokens=1000, output_tokens=out, cache_read_input_tokens=0,
             cache_creation_input_tokens=0,
             server_tool_use=B(web_search_requests=searches, web_fetch_requests=fetches))


class FakeSdk(object):
    """Stands in for the `anthropic` package: records each request, plays replies."""

    def __init__(self, replies):
        self.replies = list(replies)
        self.sent = []
        sdk = self

        class Stream(object):
            def __init__(self, kwargs):
                self.kwargs = kwargs

            def __enter__(self):
                sdk.sent.append(self.kwargs)
                return self

            def __exit__(self, *exc):
                return False

            def get_final_message(self):
                return sdk.replies.pop(0)

        class Messages(object):
            def stream(self, **kwargs):
                return Stream(kwargs)

        class Client(object):
            def __init__(self):
                self.beta = B(messages=Messages())

        self.module = types.ModuleType('anthropic')
        self.module.Anthropic = Client
        self.module.NOT_GIVEN = object()

    def __enter__(self):
        self.saved = sys.modules.get('anthropic')
        self.saved_key = os.environ.get('ANTHROPIC_API_KEY')
        sys.modules['anthropic'] = self.module
        os.environ['ANTHROPIC_API_KEY'] = 'test-not-a-key'
        return self

    def __exit__(self, *exc):
        if self.saved is None:
            sys.modules.pop('anthropic', None)
        else:
            sys.modules['anthropic'] = self.saved
        if self.saved_key is None:
            os.environ.pop('ANTHROPIC_API_KEY', None)
        else:
            os.environ['ANTHROPIC_API_KEY'] = self.saved_key
        return False


def message(blocks, stop='end_turn', use=None):
    return B(content=blocks, stop_reason=stop, usage=use or usage(), stop_details=None)


def research_request():
    return model_mod.Request('P08', 'P06/measure/1', model_mod.STRONG,
                             'RULES\n\n%s\n\nCRITICAL FINDINGS: x' % pipeline.CACHE_BOUNDARY,
                             tools=pipeline.RESEARCH_TOOLS['P08'])


# ----------------------------------------------------------- 1. the seam

class OnlyTheResearchStepSendsATool(unittest.TestCase):
    def test_only_specific_inquiry_stakeholders_and_the_conflicts_step_are_given_tools(self):
        """Exactly these three (D114, D121, D129), and no other step can search."""
        self.assertEqual(sorted(pipeline.RESEARCH_TOOLS),
                         sorted(['P08', 'P09', pipeline.CONFLICTS]))

    def test_every_tool_has_a_limit_per_call(self):
        for step, tools in pipeline.RESEARCH_TOOLS.items():
            self.assertEqual(sorted(tools), sorted(model_mod.TOOLS), step)
            for name, spec in tools.items():
                self.assertGreater(int(spec['max_uses']), 0, (step, name))

    def test_a_request_without_tools_keeps_its_old_key(self):
        """Replies recorded before research existed must still replay."""
        old = model_mod.Request('P04', 'sec2', model_mod.STRONG, 'prompt')
        self.assertIsNone(old.tools)
        import hashlib
        digest = hashlib.sha256()
        for part in ('P04', 'sec2', model_mod.STRONG, 'prompt'):
            digest.update(part.encode('utf-8'))
            digest.update(b'\x00')
        self.assertEqual(old.key(), digest.hexdigest())

    def test_the_tools_are_part_of_the_key(self):
        bare = model_mod.Request('P08', 'u', model_mod.STRONG, 'p')
        armed = model_mod.Request('P08', 'u', model_mod.STRONG, 'p', tools={'web_search': {}})
        self.assertNotEqual(bare.key(), armed.key())

    def test_a_reply_carries_what_was_looked_up_and_is_still_text(self):
        reply = model_mod.Reply('{"a": 1}', {'searches': []})
        self.assertEqual(json.loads(reply), {'a': 1})
        self.assertEqual(model_mod.research_of(reply), {'searches': []})
        self.assertIsNone(model_mod.research_of('{"a": 1}'))

    def test_the_pipeline_sends_tools_on_p08_and_records_what_came_back(self):
        sent = []

        class Model(model_mod.Model):
            def complete(self, request):
                sent.append(request)
                return model_mod.Reply('{"answers": []}', {'searches': [{'query': 'q'}]})

        context = {'measure': 'm', 'carry': {'critical_findings': {'F': {'id': 'F'}}}}
        got = pipeline.run_unit('P08', 'F', context, Model())
        self.assertEqual(sent[0].tools, pipeline.RESEARCH_TOOLS['P08'])
        self.assertEqual(got['research'], {'searches': [{'query': 'q'}]})

    def test_a_step_without_tools_sends_none_and_records_nothing(self):
        sent = []

        class Model(model_mod.Model):
            def complete(self, request):
                sent.append(request)
                return model_mod.Reply('{"findings": []}', {'searches': [{'query': 'q'}]})

        got = pipeline.run_unit('P06', '', {'measure': 'The text.'}, Model())
        self.assertIsNone(sent[0].tools)
        self.assertNotIn('research', got)

    def test_a_research_step_given_a_plain_reply_records_that_it_found_nothing(self):
        context = {'measure': 'm', 'carry': {'critical_findings': {'F': {'id': 'F'}}}}
        got = pipeline.run_unit('P08', 'F', context, model_mod.StubModel('{"answers": []}'))
        self.assertEqual(got['research']['fetches'], [])

    def test_a_checkpoint_keeps_what_was_read(self):
        """Without it a resumed run would carry answers forward without their pages."""
        value = durable.stored_value({'status': 'complete', 'output': {},
                                      'research': {'fetches': [{'url': NEWS}]}}, 0.1)
        self.assertEqual(value['research'], {'fetches': [{'url': NEWS}]})


# ------------------------------------------------- 2. the real model, stubbed

class TheProvidersBlocksAreRead(unittest.TestCase):
    def test_the_tool_definitions_are_direct_and_limited(self):
        tools = am.server_tools(research_request())
        self.assertEqual([t['type'] for t in tools],
                         ['web_search_20260209', 'web_fetch_20260209'])
        for tool in tools:
            self.assertEqual(tool['allowed_callers'], ['direct'],
                             'dynamic filtering would read pages through code, not in full')
            # 10 searches and 15 page reads since D137 (5 and 5 before).
            self.assertEqual(tool['max_uses'], {'web_search_20260209': 10,
                                                'web_fetch_20260209': 15}[tool['type']])

    def test_a_request_without_tools_gets_none(self):
        self.assertEqual(am.server_tools(model_mod.Request('P04', '', 'strong', 'p')), [])

    def test_every_search_and_fetch_is_recorded_with_its_outcome(self):
        got = am.research_from(search_blocks(), usage(searches=1, fetches=4))
        self.assertEqual([s['query'] for s in got['searches']],
                         ['small operator exemption firms', 'again'])
        self.assertEqual([r['url'] for r in got['searches'][0]['results']],
                         [NEWS, ONLY_SEARCHED])
        self.assertEqual(got['searches'][1]['error'], 'too_many_requests')
        by_url = dict((f['url'], f) for f in got['fetches'])
        self.assertEqual(by_url[NEWS]['text'], NEWS_TEXT)
        self.assertEqual(by_url[NEWS]['retrieved_at'], '2026-11-18T10:00:00Z')
        self.assertEqual(by_url['https://www.govinfo.gov/x.pdf']['text'], '',
                         'a PDF cannot be read as text, so nothing may be found in it')
        self.assertEqual(by_url[BLOG]['error'], 'url_not_accessible')
        self.assertEqual(got['counts'], {'web_search_requests': 1, 'web_fetch_requests': 4})

    def test_the_answer_is_the_text_after_the_last_result_rejoined(self):
        self.assertEqual(json.loads(am.reply_text(search_blocks())),
                         {'q': 'Who is exempt?', 'answers': [], 'open': []})

    def test_a_block_with_no_text_is_not_joined(self):
        """''.join([None]) raises; the filter has to catch it before that."""
        blocks = [B(type='text', text=None), B(type='text', text='{}')]
        self.assertEqual(am.reply_text(blocks), '{}')

    def test_a_search_is_priced_on_top_of_the_tokens(self):
        plain = am.cost_of(usage(searches=0), 'claude-opus-5-5')
        searched = am.cost_of(usage(searches=3), 'claude-opus-5-5')
        self.assertAlmostEqual(searched - plain, 0.03, places=6)

    def test_a_fetch_costs_nothing_of_its_own(self):
        self.assertEqual(am.cost_of(usage(fetches=4), 'claude-opus-5-5'),
                         am.cost_of(usage(), 'claude-opus-5-5'))


class ACallWithToolsEndToEnd(unittest.TestCase):
    def test_tools_are_sent_and_the_reply_carries_the_research(self):
        sdk = FakeSdk([message(search_blocks(), use=usage(searches=1, fetches=4))])
        model = am.AnthropicModel()
        with sdk:
            reply = model.complete(research_request())
        self.assertEqual([t['name'] for t in sdk.sent[0]['tools']], ['web_search', 'web_fetch'])
        self.assertEqual(len(model_mod.research_of(reply)['fetches']), 4)
        call = model.calls[0]
        self.assertEqual(call['web_search_requests'], 1)
        self.assertEqual(call['web_fetch_requests'], 4)
        self.assertAlmostEqual(call['web_search_cost_usd'], 0.01, places=6)
        self.assertAlmostEqual(call['cost_usd'],
                               am.cost_of(usage(searches=1), 'claude-opus-5-5'), places=6)

    def test_a_step_without_tools_sends_no_tools_key(self):
        sdk = FakeSdk([message([B(type='text', text='{}')])])
        with sdk:
            reply = am.AnthropicModel().complete(
                model_mod.Request('P04', 'sec2', model_mod.STRONG, 'p'))
        self.assertNotIn('tools', sdk.sent[0])
        self.assertIsNone(model_mod.research_of(reply))

    def test_a_paused_turn_is_resumed_and_every_part_is_counted(self):
        first = message(search_blocks()[:3], stop='pause_turn', use=usage(searches=1))
        second = message([B(type='text', text='{"answers": []}')], use=usage(searches=2))
        sdk = FakeSdk([first, second])
        model = am.AnthropicModel()
        with sdk:
            reply = model.complete(research_request())
        self.assertEqual(len(sdk.sent), 2)
        resent = sdk.sent[1]['messages']
        self.assertEqual(resent[-1]['role'], 'assistant')
        self.assertIs(resent[-1]['content'], first.content)
        self.assertEqual(model.calls[0]['web_search_requests'], 3)
        self.assertEqual(json.loads(reply), {'answers': []})
        self.assertEqual(len(model_mod.research_of(reply)['searches']), 1)

    def test_the_stop_reason_is_checked_before_the_content_is_read(self):
        """A decline is HTTP 200; its content must not be read as an answer."""
        declined = message([B(type='text', text='{"answers": []}')], stop='refusal')
        with FakeSdk([declined]):
            with self.assertRaises(model_mod.ModelUnavailable):
                am.AnthropicModel().complete(research_request())


# ------------------------------------------------------------- 3. the gates

def p08_result(answers, open_=(), status='complete', fid='P06/measure/1'):
    research = am.research_from(search_blocks(), usage(searches=1, fetches=4))
    return {'step': 'P08', 'results': [
        {'step': 'P08', 'unit': fid, 'status': status,
         'output': {'q': 'Who is exempt?', 'answers': list(answers), 'open': list(open_)},
         'research': research}]}


FACT = {'heading': '412 firms are exempt', 'detail': 'The agency counts 412 exempt firms.',
        'kind': 'fact', 'date': '2026-03-03',
        'sources': [{'url': NEWS, 'title': 'Exempt firms', 'published': '2026-03-03',
                     'passage': '412 firms qualify for the small operator exemption.'}]}


def judged(*answers):
    report = [p08_result(answers)]
    documents, about, searched = analyse.documents_from(report)
    claims, inquiries = analyse.inquiries_from(report, documents)
    calls = analyse.research_calls(report)
    verdict = gates.run_gates({'text': '', 'sections': {}, 'coverage': {},
                               'authorities': analyse.authorities_from(documents),
                               'documents': documents, 'searched': sorted(searched),
                               'documents_by_call': dict((c, v['documents'])
                                                         for c, v in calls.items()),
                               'searched_by_call': dict((c, sorted(v['searched']))
                                                        for c, v in calls.items()),
                               'claims': claims, 'run_strings': []})
    return claims, inquiries, verdict, about


def with_source(**change):
    answer = json.loads(json.dumps(FACT))
    answer['sources'][0].update(change)
    return answer


class EveryAnswerFacesTheGates(unittest.TestCase):
    def test_a_fact_on_a_page_read_in_full_with_its_passage_is_shown(self):
        claims, _, verdict, _ = judged(FACT)
        self.assertEqual(verdict['shown'], [claims[0]['claim_id']])
        self.assertEqual(claims[0]['claim_kind'], 'inquiry_answer')

    def test_the_passage_match_ignores_spacing_only(self):
        """The fetched page has three spaces and a line break inside the passage."""
        claims, _, verdict, _ = judged(FACT)
        self.assertIn(claims[0]['claim_id'], verdict['shown'])
        _, _, verdict, _ = judged(with_source(passage='412 firms qualify for the small '
                                                      'operators exemption.'))
        self.assertEqual(verdict['shown'], [])

    def test_a_search_result_is_never_a_source(self):
        _, _, verdict, _ = judged(with_source(url=ONLY_SEARCHED))
        self.assertEqual(verdict['shown'], [])
        self.assertIn('only a search result', json.dumps(verdict['failures']))

    def test_an_address_nothing_returned_is_refused(self):
        _, _, verdict, _ = judged(with_source(url='https://made.up.example/page'))
        self.assertEqual(verdict['shown'], [])
        self.assertIn('was not read in this call', json.dumps(verdict['failures']))

    def test_a_page_another_call_read_is_not_a_source(self):
        """Fetched in that call (D114): a second finding's research read NEWS, and
        this answer, from a call that read nothing, cites it."""
        report = [p08_result([], fid='P06/measure/1')]
        report[0]['results'].append(
            {'step': 'P08', 'unit': 'P06/measure/2', 'status': 'complete',
             'output': {'q': 'x', 'answers': [FACT], 'open': []},
             'research': {'searches': [], 'fetches': [],
                          'counts': {'web_search_requests': 0, 'web_fetch_requests': 0}}})
        documents, _, searched = analyse.documents_from(report)
        claims, _ = analyse.inquiries_from(report, documents)
        calls = analyse.research_calls(report)
        verdict = gates.run_gates({'claims': claims, 'documents': documents,
                                   'searched': sorted(searched),
                                   'documents_by_call': dict((c, v['documents'])
                                                             for c, v in calls.items())})
        self.assertEqual(verdict['shown'], [])
        self.assertIn('read by another research call', json.dumps(verdict['failures']))

    def test_a_claim_naming_a_call_with_nothing_given_for_it_is_refused(self):
        """Fail closed: a caller that passes no pages for the call shows nothing."""
        claims = judged(FACT)[0]
        verdict = gates.run_gates({'claims': claims})
        self.assertEqual(verdict['shown'], [])

    def test_a_page_that_could_not_be_read_is_not_a_source(self):
        for url in (BLOG, 'https://www.govinfo.gov/x.pdf'):
            _, _, verdict, _ = judged(with_source(url=url))
            self.assertEqual(verdict['shown'], [], url)

    def test_a_fact_with_no_passage_or_no_date_is_withheld(self):
        self.assertEqual(judged(with_source(passage=''))[2]['shown'], [])
        undated = with_source(published='')
        undated['date'] = ''
        self.assertEqual(judged(undated)[2]['withheld'], {'P06/measure/1#inq1': [3]})

    def test_an_unsourced_or_unverified_answer_is_withheld_and_not_dropped(self):
        bare = {'heading': 'Firm count', 'detail': 'About 400 firms.', 'kind': 'fact',
                'date': '2026-03-03', 'unverified': True}
        claims, inquiries, verdict, about = judged(bare)
        self.assertEqual(len(claims), 1, 'an unsourced answer is still a claim')
        self.assertEqual(verdict['withheld'], {claims[0]['claim_id']: [3]})
        shown = analyse.shown_inquiry(inquiries['P06/measure/1'], claims,
                                      verdict['withheld'], about)
        self.assertEqual(shown['items'], [])
        self.assertEqual(shown['open'], ['Firm count: not shown, because no page read in '
                                         'full confirms it.'])
        self.assertTrue(shown['unverified'])

    def test_a_statement_of_law_on_the_official_text_passes_gate_6_and_waits_on_7_and_8(self):
        law = {'heading': 'Statutes can exempt records', 'kind': 'law', 'date': '2026-11-18',
               'detail': 'The disclosure rule does not reach records another statute exempts.',
               'sources': [{'url': LAW, 'title': '5 U.S.C. 552', 'published': '',
                            'passage': 'specifically exempted from disclosure by statute'}]}
        claims, _, verdict, _ = judged(law)
        self.assertEqual(claims[0]['law_statements'][0]['written_by'], 'P08')
        self.assertEqual(verdict['withheld'], {claims[0]['claim_id']: [7, 8]})

    def test_a_statement_of_law_read_on_an_unofficial_page_fails_gate_6(self):
        law = {'heading': 'x', 'kind': 'law', 'detail': 'The law says so.', 'date': '2026-11-18',
               'sources': [{'url': NEWS, 'title': 'news', 'published': '',
                            'passage': '412 firms qualify'}]}
        _, _, verdict, _ = judged(law)
        self.assertIn(6, verdict['withheld']['P06/measure/1#inq1'])

    def test_a_source_on_an_official_law_host_is_held_as_law_whatever_it_is_called(self):
        sneaky = {'heading': 'x', 'kind': 'fact', 'detail': 'Exempt by statute.',
                  'date': '2026-11-18',
                  'sources': [{'url': LAW, 'title': 'USC', 'published': '',
                               'passage': 'specifically exempted from disclosure by statute'}]}
        claims, _, verdict, _ = judged(sneaky)
        self.assertTrue(claims[0]['law_statements'])
        self.assertEqual(verdict['shown'], [])

    def test_a_claim_that_no_law_anywhere_supplies_it_waits_for_the_search_of_the_code(self):
        answer = dict(FACT, absence='beyond_this_measure')
        _, _, verdict, _ = judged(answer)
        self.assertEqual(verdict['withheld'], {'P06/measure/1#inq1': [9]})

    def test_the_specifics_show_what_passed_and_list_the_rest_as_open(self):
        bare = {'heading': 'Firm count', 'detail': 'About 400.', 'unverified': True}
        claims, inquiries, verdict, about = judged(FACT, bare)
        inquiries['P06/measure/1']['open'] = ['Whether the count includes affiliates.']
        shown = analyse.shown_inquiry(inquiries['P06/measure/1'], claims,
                                      verdict['withheld'], about)
        self.assertEqual(shown['q'], 'Who is exempt?')
        self.assertEqual([i['heading'] for i in shown['items']], ['412 firms are exempt'])
        source = shown['items'][0]['sources'][0]
        self.assertEqual((source['url'], source['published'], source['retrieved_at']),
                         (NEWS, '2026-03-03', '2026-11-18T10:00:00Z'))
        self.assertEqual(shown['open'][0], 'Whether the count includes affiliates.')
        self.assertIn('Firm count: not shown', shown['open'][1])
        self.assertEqual(shown['searches'], 1)

    def test_research_that_did_not_finish_says_so(self):
        report = [p08_result([], status='no_reply')]
        _, inquiries = analyse.inquiries_from(report)
        shown = analyse.shown_inquiry(inquiries['P06/measure/1'], [], {})
        self.assertEqual(shown['open'], ['The research for this finding did not finish.'])

    def test_a_finding_claim_without_an_address_is_held_as_before(self):
        """The new checks apply only to research; gate 3 is otherwise unchanged."""
        verdict = gates.run_gates({'claims': [{'claim_id': 'c', 'claim_kind': 'finding',
                                               'from_plain_review': True,
                                               'world_claims': [{'statement': 's',
                                                                 'source': 'A report',
                                                                 'date': '2026'}]}]})
        self.assertEqual(verdict['shown'], ['c'])


# ------------------------------------------------------ 4. a whole analysis

SECTION = 'Small operators are exempt from the reporting rule in section 3.'
MEASURE = 'SEC. 2. EXEMPTION.\n(a) ' + SECTION
CRITICAL = {'title': 'The exemption covers an undefined class of small operators',
            'substance': 'Small operator is not defined, so the exemption has no edge.',
            'kind': 'defect', 'severity': 'critical', 'confidence': 'high', 'level': 'text',
            'sentences': [1], 'records': ['shall-may-ambiguity'],
            'who_gains': 'A large firm that splits itself into small operators.'}


class Scripted(model_mod.Model):
    """Every step answers in its own shape; P08 searches and reads."""

    name = 'scripted'

    def __init__(self):
        self.requests = []

    def complete(self, request):
        self.requests.append(request)
        step = request.step
        if step == 'P01':
            return json.dumps({'short': 'Exemption Act', 'force': 'binding-if-enacted',
                               'runs': ['P02', 'P04', 'P06', 'P08'],
                               'skipped': [{'step': 'P05', 'why': 'Nothing to interpret.'},
                                           {'step': 'P99', 'why': 'Not a step.'}]})
        if step == 'P06':
            return json.dumps({'findings': [CRITICAL], 'conflicts': [], 'conf_note': ''})
        if step == 'P08':
            return model_mod.Reply(json.dumps({'q': 'Who is exempt?', 'answers': [FACT],
                                               'open': []}),
                                   am.research_from(search_blocks(),
                                                    usage(searches=1, fetches=4)))
        if step == 'P11':
            return json.dumps({'written': [{'id': 'P06/measure/1',
                                            'text': 'Small operator is never defined.'}],
                               'held': []})
        return json.dumps({'findings': []})

    def spent(self):
        return 0.0


class AWholeAnalysisCarriesTheResearch(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.model = Scripted()
        cls.result = analyse.analyse(MEASURE, cls.model, index_version='v-test')
        cls.finding = next(f for f in cls.result['findings']
                           if f['claim_id'] == 'P06/measure/1')

    def test_research_ran_once_on_the_critical_finding_with_tools(self):
        p08 = [r for r in self.model.requests if r.step == 'P08']
        self.assertEqual([r.unit for r in p08], ['P06/measure/1'])
        self.assertEqual(p08[0].tools, pipeline.RESEARCH_TOOLS['P08'])
        # D139: with deep research, the default, the Questions step is sent tools too.
        self.assertTrue(all(r.tools is None for r in self.model.requests
                            if pipeline.tools_for(r.step, {}) is None))

    def test_the_specifics_are_on_the_finding(self):
        inquiry = self.finding['inquiry']
        self.assertEqual(inquiry['q'], 'Who is exempt?')
        self.assertEqual([i['heading'] for i in inquiry['items']], ['412 firms are exempt'])
        self.assertEqual(inquiry['items'][0]['sources'][0]['url'], NEWS)
        self.assertEqual(self.result['research']['searches'], 1)
        self.assertEqual(self.result['research']['answers_shown'], 1)

    def test_what_the_wording_lets_someone_do(self):
        self.assertEqual(self.finding['who_gains'],
                         'A large firm that splits itself into small operators.')

    def test_the_family_comes_from_the_pattern_it_cites(self):
        self.assertEqual(self.finding['family'], 'obligation')
        self.assertEqual(self.finding['pattern'], 'shall-may-ambiguity')
        self.assertEqual(self.finding['pattern_name'], 'Shall versus may ambiguity')

    def test_the_checks_applied_say_what_ran_and_what_classification_said(self):
        checks = self.result['checks_applied']
        ran = [s['step'] for s in checks['ran']]
        self.assertIn('P08', ran)
        self.assertIn('P05', ran)
        self.assertEqual([s['step'] for s in checks['classify_skipped']], ['P05'],
                         'a step that does not exist is not repeated')
        self.assertEqual(checks['ran_anyway'], ['P05'])
        self.assertEqual(next(s for s in checks['not_run'] if s['step'] == 'P10')['why'],
                         analyse.NOTHING_TO_RUN_ON['P10'])

    def test_the_quote_prices_the_searches_on_a_measurement_or_the_limit(self):
        # The limit until a live run has measured the step, then the measurement (D124).
        row = next(r for r in analyse.plan_for({'measure': MEASURE,
                                                'sections': {'sec2/a': SECTION}})
                   if r['step'] == 'P08')
        expected, measured = credits.searches_for('P08', 5)
        self.assertEqual(row['searches_per_unit'], expected)
        self.assertEqual(row['searches_measured'], measured)


class SearchesArePricedWithoutChangingThePolicy(unittest.TestCase):
    def test_the_price_is_ten_dollars_a_thousand(self):
        self.assertAlmostEqual(credits.WEB_SEARCH_USD_PER_SEARCH, 0.01, places=9)
        self.assertAlmostEqual(credits.cost_of_searches(7), 0.07, places=9)
        self.assertEqual(credits.cost_of_searches(-1), 0)

    def test_the_source_is_written_beside_it(self):
        with open(os.path.join(ROOT, 'api', 'credits.py'), encoding='utf-8') as handle:
            source = handle.read()
        self.assertIn('platform.claude.com/docs/en/agents-and-tools/tool-use/web-search-tool',
                      source)
        self.assertIn('$10 USD per 1,000', source)

    def test_the_margin_is_untouched(self):
        self.assertEqual(credits.MARGIN, 2.0)

    def test_an_estimate_adds_the_searches_and_counts_them_as_assumed(self):
        row = {'step': 'P08', 'model': 'claude-opus-5-5', 'prefix_tokens': 0, 'units': 4,
               'tail_tokens': 0, 'assumed': False}
        without = credits.estimate([row])
        with_ = credits.estimate([dict(row, searches_per_unit=5)])
        self.assertEqual(with_['estimated_cents'] - without['estimated_cents'], 20)
        self.assertEqual(with_['assumed_cents'], with_['estimated_cents'])

    def test_a_measured_search_rate_replaces_the_limit(self):
        self.assertEqual(credits.searches_for('NO_SUCH_STEP', 5), (5, False))

    def test_a_live_runs_searches_are_folded_into_the_measurement(self):
        sys.path.insert(0, os.path.join(ROOT, 'tools'))
        import record_usage
        row = record_usage.summarise({'calls': [
            {'step': 'P08', 'output_tokens': 10, 'web_search_requests': 3,
             'web_fetch_requests': 2},
            {'step': 'P08', 'output_tokens': 10, 'web_search_requests': 1,
             'web_fetch_requests': 0},
            {'step': 'P04', 'output_tokens': 10}]}, 'run.json')
        self.assertEqual(row['per_step']['P08']['web_searches_per_call'], 2.0)
        self.assertEqual(row['per_step']['P08']['web_fetches_per_call'], 1.0)
        self.assertNotIn('web_searches_per_call', row['per_step']['P04'],
                         'a call from before research existed measured nothing')


if __name__ == '__main__':
    unittest.main()
