"""The Max-first client (D154), tested without running cast and without the network.

`max_model.run_cast` is the one place a process starts; every test here puts a
stand-in there, so nothing is spawned and no account is touched.
"""
import json
import os
import shutil
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'api'))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import anthropic_model as am  # noqa: E402
import max_model as mm  # noqa: E402
import model as model_mod  # noqa: E402
import pipeline  # noqa: E402

PREFIX = 'STANDING INSTRUCTIONS'
TAIL = 'THE MEASURE'
PROMPT = PREFIX + '\n\n' + pipeline.CACHE_BOUNDARY + '\n\n' + TAIL


def reply_json(text='{"ok": true}', model=None, is_error=False,
               status=None, stop='end_turn'):
    return json.dumps({
        'type': 'result', 'is_error': is_error, 'result': text,
        'stop_reason': stop, 'session_id': '00000000-0000-0000-0000-000000000000',
        'api_error_status': status,
        'usage': {'input_tokens': 10, 'output_tokens': 100,
                  'cache_read_input_tokens': 0, 'cache_creation_input_tokens': 1000},
        'modelUsage': {model: {}} if model else {}})


class FakeCast(object):
    """Stands in for run_cast: answers each call from a list, and records it."""

    def __init__(self, answers):
        self.answers = list(answers)
        self.seen = []

    def __call__(self, args, timeout=60, stdin=None, env=None):
        self.seen.append({'args': list(args), 'stdin': stdin, 'env': dict(env or {})})
        answer = self.answers.pop(0)
        if isinstance(answer, Exception):
            raise answer
        return answer


class FakeAccounts(object):
    def __init__(self, names):
        self.names = list(names)
        self.spent = []

    def usable(self):
        return [(n, {'CLAUDE_CODE_OAUTH_TOKEN': 'tok-' + n}) for n in self.names
                if n not in self.spent]

    def mark_spent(self, name):
        self.spent.append(name)


class FakeApi(model_mod.Model):
    name = 'fake-api'

    def __init__(self):
        self.calls = []

    def complete(self, request, record=None):
        self.calls.append(dict({'step': request.step, 'path': 'api', 'cost_usd': 0.5,
                                'began': 0}, **(record or {})))
        return 'from the api'

    def spent(self):
        return sum(c['cost_usd'] for c in self.calls)


class WithFakeCast(unittest.TestCase):
    def setUp(self):
        self.saved = mm.run_cast
        self.saved_forget = mm._forget_transcript
        mm._forget_transcript = lambda session_id: None

    def tearDown(self):
        mm.run_cast = self.saved
        mm._forget_transcript = self.saved_forget

    def routed(self, answers, accounts=('one', 'two')):
        mm.run_cast = FakeCast(answers)
        self.cast = mm.run_cast
        self.accounts = FakeAccounts(accounts)
        self.api = FakeApi()
        return mm.MaxFirstModel(max_model=mm.MaxModel(accounts=self.accounts),
                                api_model=self.api)


class TheCallMatchesTheApi(unittest.TestCase):
    def test_prefix_is_the_system_prompt_and_tail_the_message(self):
        """The same split AnthropicModel makes: prefix in system, tail as the user turn."""
        args, stdin = mm.command_for(model_mod.Request('P03', 's1', model_mod.STRONG, PROMPT))
        self.assertEqual(args[args.index('--system-prompt') + 1], PREFIX)
        self.assertEqual(stdin, TAIL)
        self.assertEqual((PREFIX, TAIL), am.split_for_cache(PROMPT))

    def test_model_and_effort_come_from_anthropic_model(self):
        for name in model_mod.MODELS:
            args, _ = mm.command_for(model_mod.Request('P01', '', name, PROMPT))
            self.assertEqual(args[args.index('--model') + 1], am.MODEL_IDS[name])
            self.assertEqual(args[args.index('--effort') + 1], am.EFFORT[name])

    def test_no_tools_json_out_and_a_scratch_folder(self):
        args, _ = mm.command_for(model_mod.Request('P01', '', model_mod.SMALL, PROMPT))
        self.assertEqual(args[0], 'exec')
        self.assertIn('--answer-only', args)
        self.assertEqual(args[args.index('--output-format') + 1], 'json')
        self.assertEqual(args[args.index('-C') + 1], mm.SCRATCH)
        self.assertIn('--timeout', args)
        self.assertEqual(args[-1], '-', 'the message goes in on stdin, not the command line')

    def test_bare_is_not_used_because_it_refuses_a_max_login(self):
        args, _ = mm.command_for(model_mod.Request('P01', '', model_mod.SMALL, PROMPT))
        self.assertNotIn('--bare', args)

    def test_a_prompt_with_no_prefix_gets_an_invisible_system_prompt(self):
        """Empty gives Claude Code's default prompt and a space is refused by the API."""
        args, stdin = mm.command_for(model_mod.Request('PL', 'c1', model_mod.STRONG, 'ALL OF IT'))
        system = args[args.index('--system-prompt') + 1]
        self.assertEqual(system, mm.EMPTY_SYSTEM)
        self.assertTrue(system.strip(), 'a whitespace-only system block is refused')
        self.assertEqual(stdin, 'ALL OF IT')

    def test_scratch_folder_is_in_the_main_checkouts_var(self):
        if os.environ.get('LRT_MAX_DIR'):
            self.skipTest('overridden')
        self.assertTrue(mm.SCRATCH.endswith(os.path.join('var', 'max-calls')))
        self.assertNotIn(os.sep + '.codecast' + os.sep + 'worktrees', mm.SCRATCH)


class TheChildEnvironment(unittest.TestCase):
    def test_api_key_and_session_variables_are_removed(self):
        saved = dict(os.environ)
        try:
            os.environ['ANTHROPIC_API_KEY'] = 'sk-should-not-pass'
            os.environ['ANTHROPIC_BASE_URL'] = 'http://elsewhere'
            os.environ['CLAUDE_CODE_SESSION_ID'] = 'parent'
            os.environ['CLAUDE_SECURESTORAGE_CONFIG_DIR'] = '/somewhere'
            os.environ['CODECAST_CONVERSATION_ID'] = 'parent'
            env = mm.child_environment({'CLAUDE_CODE_OAUTH_TOKEN': 'tok'})
        finally:
            os.environ.clear()
            os.environ.update(saved)
        for name in ('ANTHROPIC_API_KEY', 'ANTHROPIC_BASE_URL', 'CLAUDE_CODE_SESSION_ID',
                     'CLAUDE_SECURESTORAGE_CONFIG_DIR', 'CODECAST_CONVERSATION_ID'):
            self.assertNotIn(name, env)
        self.assertEqual(env['CLAUDE_CODE_OAUTH_TOKEN'], 'tok')
        self.assertEqual(env['CLAUDE_CODE_SAFE_MODE'], '1')
        self.assertEqual(env['CLAUDE_CODE_MAX_OUTPUT_TOKENS'], str(am.MAX_TOKENS))


class MaxFirst(WithFakeCast):
    def test_max_answers_and_the_record_says_so(self):
        model = self.routed([(0, reply_json('{"a": 1}'), '')])
        request = model_mod.Request('P03', 's1', model_mod.STRONG, PROMPT)
        self.assertEqual(model.complete(request), '{"a": 1}')
        self.assertEqual(self.api.calls, [])
        call = model.calls[0]
        self.assertEqual((call['path'], call['account'], call['cost_usd']), ('max', 'one', 0))
        self.assertEqual(call['model'], 'claude-opus-5-5')
        self.assertEqual(call['list_price_usd'],
                         am.cost_of(mm._Usage({'input_tokens': 10, 'output_tokens': 100,
                                               'cache_creation_input_tokens': 1000}),
                                    'claude-opus-5-5'))
        self.assertEqual(model.spent(), 0)
        self.assertEqual(self.cast.seen[0]['stdin'], TAIL)
        self.assertEqual(self.cast.seen[0]['env']['CLAUDE_CODE_OAUTH_TOKEN'], 'tok-one')

    def test_the_record_has_every_field_the_api_record_has(self):
        model = self.routed([(0, reply_json(), '')])
        model.complete(model_mod.Request('P03', 's1', model_mod.STRONG, PROMPT))
        wanted = {'step', 'unit', 'model', 'seconds', 'began', 'cost_usd', 'stop_reason',
                  'input_tokens', 'output_tokens', 'cache_read_tokens', 'cache_write_tokens',
                  'web_search_requests', 'web_fetch_requests', 'web_search_cost_usd',
                  'path', 'account', 'list_price_usd'}
        self.assertEqual(wanted - set(model.calls[0]), set())

    def test_research_steps_go_to_the_api(self):
        model = self.routed([])
        request = model_mod.Request('P08', 'c1', model_mod.STRONG, PROMPT,
                                    tools={model_mod.WEB_SEARCH: {'max_uses': 3}})
        self.assertEqual(model.complete(request), 'from the api')
        self.assertEqual(self.cast.seen, [], 'cast was not run for a research step')
        self.assertIn('research', self.api.calls[0]['max_declined'])

    def test_a_usage_limit_moves_to_the_next_account(self):
        model = self.routed([
            (1, reply_json("You've hit your limit · resets 3pm", is_error=True), ''),
            (0, reply_json('second'), '')])
        self.assertEqual(model.complete(model_mod.Request('P01', '', model_mod.SMALL, PROMPT,)),
                         'second')
        self.assertEqual(self.accounts.spent, ['one'])
        self.assertEqual(model.calls[0]['account'], 'two')

    def test_every_account_spent_goes_to_the_api(self):
        limit = (1, reply_json('Claude AI usage limit reached', is_error=True), '')
        model = self.routed([limit, limit])
        self.assertEqual(model.complete(model_mod.Request('P01', '', model_mod.SMALL, PROMPT)),
                         'from the api')
        self.assertEqual(self.accounts.spent, ['one', 'two'])
        self.assertIn('no Max account with headroom', self.api.calls[0]['max_declined'])

    def test_no_account_at_all_goes_to_the_api(self):
        model = self.routed([], accounts=())
        self.assertEqual(model.complete(model_mod.Request('P01', '', model_mod.SMALL, PROMPT)),
                         'from the api')
        self.assertEqual(self.cast.seen, [])

    def test_a_login_failure_tries_the_next_account_without_marking_it_spent(self):
        model = self.routed([
            (1, reply_json('Not logged in · Please run /login', is_error=True), ''),
            (0, reply_json('ok'), '')])
        self.assertEqual(model.complete(model_mod.Request('P01', '', model_mod.SMALL, PROMPT)),
                         'ok')
        self.assertEqual(self.accounts.spent, [])

    def test_any_other_failure_goes_straight_to_the_api(self):
        model = self.routed([(1, reply_json('API Error: 500 overloaded', is_error=True), '')])
        self.assertEqual(model.complete(model_mod.Request('P01', '', model_mod.SMALL, PROMPT)),
                         'from the api')
        self.assertEqual(len(self.cast.seen), 1, 'the second account was not tried')
        self.assertIn('overloaded', self.api.calls[0]['max_declined'])

    def test_a_timeout_goes_to_the_api(self):
        import subprocess
        model = self.routed([subprocess.TimeoutExpired('cast', 1)])
        self.assertEqual(model.complete(model_mod.Request('P01', '', model_mod.SMALL, PROMPT)),
                         'from the api')
        self.assertIn('timed out', self.api.calls[0]['max_declined'])

    def test_unreadable_output_goes_to_the_api(self):
        model = self.routed([(1, 'not json', 'boom')])
        self.assertEqual(model.complete(model_mod.Request('P01', '', model_mod.SMALL, PROMPT)),
                         'from the api')

    def test_a_different_model_is_not_accepted(self):
        """The model is method (D20): a reply from another model goes to the API."""
        model = self.routed([(0, reply_json(model='claude-sonnet-5-5'), '')])
        self.assertEqual(model.complete(model_mod.Request('P03', 's', model_mod.STRONG, PROMPT)),
                         'from the api')
        self.assertIn('not claude-opus-5-5', self.api.calls[0]['max_declined'])

    def test_a_refusal_goes_to_the_api_and_its_fallback_chain(self):
        model = self.routed([(0, reply_json('no', stop='refusal'), '')])
        self.assertEqual(model.complete(model_mod.Request('P03', 's', model_mod.STRONG, PROMPT)),
                         'from the api')

    def test_an_empty_reply_goes_to_the_api(self):
        model = self.routed([(0, reply_json('  '), '')])
        self.assertEqual(model.complete(model_mod.Request('P03', 's', model_mod.STRONG, PROMPT)),
                         'from the api')

    def test_calls_and_spend_cover_both_paths(self):
        model = self.routed([(0, reply_json(), ''),
                             (1, reply_json('API Error: 500', is_error=True), '')])
        model.complete(model_mod.Request('P03', 'a', model_mod.STRONG, PROMPT))
        model.complete(model_mod.Request('P03', 'b', model_mod.STRONG, PROMPT))
        self.assertEqual(sorted(c['path'] for c in model.calls), ['api', 'max'])
        self.assertEqual(model.spent(), 0.5)


class RecordedRepliesAreUnchanged(unittest.TestCase):
    def test_the_request_key_does_not_depend_on_the_path(self):
        request = model_mod.Request('P03', 's1', model_mod.STRONG, PROMPT)
        before = request.key()
        mm.command_for(request)
        self.assertEqual(request.key(), before)
        recorded = model_mod.RecordedModel({before: 'old reply'})
        self.assertEqual(recorded.complete(request), 'old reply')


class WhichAccounts(unittest.TestCase):
    def setUp(self):
        self.home = tempfile.mkdtemp()
        self.saved = (mm.CODECAST_HOME, mm.run_cast)
        mm.CODECAST_HOME = self.home
        with open(os.path.join(self.home, 'cc-accounts.json'), 'w') as handle:
            json.dump({'profiles': {'tokened': {'uuid': 'u1'}, 'machine': {'uuid': 'u2'},
                                    'unreachable': {'uuid': 'u3'}, 'full': {'uuid': 'u4'}}},
                      handle)
        with open(os.path.join(self.home, 'cc-active.json'), 'w') as handle:
            json.dump({'key': 'u2'}, handle)
        with open(os.path.join(self.home, 'cc-token-tokened.env'), 'w') as handle:
            handle.write("export CLAUDE_CODE_OAUTH_TOKEN='abc'\n")
        with open(os.path.join(self.home, 'cc-token-full.env'), 'w') as handle:
            handle.write('export CLAUDE_CODE_OAUTH_TOKEN=def\n')
        report = [{'name': 'tokened', 'has_room': True, 'worst': 40},
                  {'name': 'machine', 'has_room': True, 'worst': 5},
                  {'name': 'unreachable', 'has_room': True, 'worst': 0},
                  {'name': 'full', 'has_room': False, 'worst': 100}]
        mm.run_cast = lambda args, **k: (0, json.dumps(report), '')

    def tearDown(self):
        mm.CODECAST_HOME, mm.run_cast = self.saved
        shutil.rmtree(self.home)

    def test_reachable_accounts_with_headroom_most_headroom_first(self):
        usable = mm.Accounts().usable()
        self.assertEqual([n for n, _ in usable], ['machine', 'tokened'])
        self.assertEqual(dict(usable)['machine'], {}, 'the machine login needs no token')
        self.assertEqual(dict(usable)['tokened'], {'CLAUDE_CODE_OAUTH_TOKEN': 'abc'})

    def test_a_spent_account_is_left_alone(self):
        accounts = mm.Accounts()
        accounts.mark_spent('machine')
        self.assertEqual([n for n, _ in accounts.usable()], ['tokened'])

    def test_no_cast_means_no_accounts(self):
        def broken(args, **k):
            raise OSError('no cast')
        mm.run_cast = broken
        self.assertEqual(mm.Accounts().usable(), [])


class WhatTheServerUses(unittest.TestCase):
    def test_api_by_default_and_max_first_when_told(self):
        # D157: the API key by default; D154's Max-first path only on request.
        saved = os.environ.get(mm.PATH_ENV)
        try:
            os.environ.pop(mm.PATH_ENV, None)
            self.assertIsInstance(mm.default_model(), am.AnthropicModel)
            os.environ[mm.PATH_ENV] = 'max'
            self.assertIsInstance(mm.default_model(), mm.MaxFirstModel)
        finally:
            if saved is None:
                os.environ.pop(mm.PATH_ENV, None)
            else:
                os.environ[mm.PATH_ENV] = saved

    def test_web_default_model_is_the_max_first_one(self):
        with open(os.path.join(ROOT, 'api', 'web.py'), encoding='utf-8') as handle:
            source = handle.read()
        body = source[source.index('def default_model'):source.index('MAKE_MODEL = ')]
        self.assertIn('max_model.default_model()', body)

    def test_live_run_uses_it_too(self):
        with open(os.path.join(ROOT, 'tools', 'live_run.py'), encoding='utf-8') as handle:
            self.assertIn('max_model.default_model()', handle.read())


class TheQuoteStaysAtTheApiPrice(unittest.TestCase):
    def test_record_usage_measures_a_max_call_at_its_list_price(self):
        import record_usage
        run = {'calls': [{'step': 'P03', 'output_tokens': 100, 'seconds': 1,
                          'cost_usd': 0, 'list_price_usd': 0.2, 'path': 'max'},
                         {'step': 'P03', 'output_tokens': 100, 'seconds': 1,
                          'cost_usd': 0.4}]}
        row = record_usage.summarise(run, 'x.json')
        self.assertEqual(row['per_step']['P03']['cost_usd_per_call'], 0.3)


class Transcripts(unittest.TestCase):
    def test_only_a_well_formed_session_id_is_removed(self):
        removed = []
        saved = os.remove
        os.remove = removed.append
        try:
            mm._forget_transcript('../../etc/passwd')
            mm._forget_transcript('')
            mm._forget_transcript('12345678-1234-1234-1234-123456789abc')
        finally:
            os.remove = saved
        self.assertEqual(len(removed), 1)
        self.assertTrue(removed[0].endswith('12345678-1234-1234-1234-123456789abc.jsonl'))
        self.assertIn(os.path.join('.claude', 'projects'), removed[0])


if __name__ == '__main__':
    unittest.main()
