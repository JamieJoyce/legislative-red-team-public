"""The real model client, tested without the SDK installed and without a key.

Everything here runs on the standard library, because `tools/check.py` installs
nothing and that is what lets continuous integration run on a bare machine. The
SDK is imported inside `complete`, so these tests exercise the prompt splitting,
the model mapping, the cost arithmetic and the refusal handling without it.
"""
import unittest as _unittest
raise _unittest.SkipTest("Needs the knowledge index or the current-law data, which are not in this public copy. It runs on every change in the project's private repository.")
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'api'))
import anthropic_model as am  # noqa: E402
import model as model_mod  # noqa: E402
import pipeline  # noqa: E402


class Usage(object):
    def __init__(self, input_tokens=0, output_tokens=0,
                 cache_read_input_tokens=0, cache_creation_input_tokens=0):
        self.input_tokens = input_tokens
        self.output_tokens = output_tokens
        self.cache_read_input_tokens = cache_read_input_tokens
        self.cache_creation_input_tokens = cache_creation_input_tokens


class NothingHereNeedsTheSdk(unittest.TestCase):
    def test_importing_the_module_does_not_import_anthropic(self):
        """The import is inside complete, so the suite runs on a bare machine."""
        with open(os.path.join(ROOT, 'api', 'anthropic_model.py'), encoding='utf-8') as h:
            source = h.read()
        top = source[:source.index('class AnthropicModel')]
        self.assertNotIn('\nimport anthropic\n', top)
        self.assertIn('import anthropic', source)

    def test_the_reason_is_written_down(self):
        with open(os.path.join(ROOT, 'api', 'anthropic_model.py'), encoding='utf-8') as h:
            self.assertIn('never needs', h.read())


class TheModelIdsAreTheCurrentOnes(unittest.TestCase):
    def test_both_roles_map_to_an_id(self):
        for role in model_mod.MODELS:
            self.assertIn(role, am.MODEL_IDS, role)

    def test_no_id_carries_a_date_suffix(self):
        """A date-suffixed id is a recalled string, not a current one."""
        for role, ident in am.MODEL_IDS.items():
            self.assertFalse(ident[-1].isdigit() and len(ident.split('-')[-1]) == 8,
                             '%s looks date-suffixed: %s' % (role, ident))

    def test_the_strong_model_is_the_default_opus(self):
        self.assertEqual(am.MODEL_IDS[model_mod.STRONG], 'claude-opus-5-5')

    def test_every_id_has_a_price(self):
        for ident in am.MODEL_IDS.values():
            self.assertIn(ident, am.PRICE_PER_MTOK, ident)

    def test_depth_is_set_explicitly_for_the_strong_model(self):
        """Claude Opus 5.5 defaults to medium, so findings work sets it on purpose."""
        self.assertEqual(am.EFFORT[model_mod.STRONG], 'high')

    def test_no_thinking_parameter_is_sent(self):
        """Thinking is always on and cannot be disabled; effort is the control."""
        with open(os.path.join(ROOT, 'api', 'anthropic_model.py'), encoding='utf-8') as h:
            source = h.read()
        self.assertNotIn("'thinking'", source)
        self.assertIn("output_config={'effort'", source)


class ThePromptSplitsWhereTheCacheKeysOn(unittest.TestCase):
    def prompt(self):
        return 'STANDING INSTRUCTIONS\n\n%s\n\nMEASURE:\nthe text' % pipeline.CACHE_BOUNDARY

    def test_the_prefix_is_everything_before_the_boundary(self):
        prefix, tail = am.split_for_cache(self.prompt())
        self.assertEqual(prefix, 'STANDING INSTRUCTIONS')
        self.assertIn('the text', tail)

    def test_the_boundary_itself_is_not_sent(self):
        prefix, tail = am.split_for_cache(self.prompt())
        self.assertNotIn(pipeline.CACHE_BOUNDARY, prefix)
        self.assertNotIn(pipeline.CACHE_BOUNDARY, tail)

    def test_a_prompt_with_no_boundary_is_all_tail(self):
        self.assertEqual(am.split_for_cache('just a prompt'), ('', 'just a prompt'))

    def test_a_real_pipeline_prompt_splits_into_a_big_prefix_and_a_small_tail(self):
        ctx = {'measure': 'SEC. 2. A.\n(a) Text here.',
               'sections': {'sec2': 'SEC. 2. A.', 'sec2/a': '(a) Text here.'}}
        prefix, tail = am.split_for_cache(pipeline.prompt_for('P04', ctx, 'sec2/a'))
        self.assertGreater(len(prefix), 10 * len(tail))

    def test_every_unit_of_a_step_shares_the_prefix_that_goes_in_the_cache(self):
        ctx = {'measure': 'SEC. 2. A.', 'sections': {'sec2': 'SEC. 2. A.', 'sec3': 'SEC. 3. B.'}}
        a, _ = am.split_for_cache(pipeline.prompt_for('P04', ctx, 'sec2'))
        b, _ = am.split_for_cache(pipeline.prompt_for('P04', ctx, 'sec3'))
        self.assertEqual(a, b)


class WhatACallCosts(unittest.TestCase):
    def test_a_cache_read_is_cheaper_than_a_fresh_read(self):
        fresh = am.cost_of(Usage(input_tokens=1000000), 'claude-opus-5-5')
        cached = am.cost_of(Usage(cache_read_input_tokens=1000000), 'claude-opus-5-5')
        self.assertLess(cached, fresh)
        self.assertAlmostEqual(fresh, 4.00, places=4)
        self.assertAlmostEqual(cached, 0.20, places=4)

    def test_output_costs_more_than_input(self):
        self.assertGreater(am.cost_of(Usage(output_tokens=1000), 'claude-opus-5-5'),
                           am.cost_of(Usage(input_tokens=1000), 'claude-opus-5-5'))

    def test_the_small_model_is_much_cheaper(self):
        self.assertLess(am.cost_of(Usage(input_tokens=1000000), 'claude-haiku-5-5'),
                        am.cost_of(Usage(input_tokens=1000000), 'claude-opus-5-5'))

    def test_an_unknown_model_gives_no_price_rather_than_a_wrong_one(self):
        self.assertIsNone(am.cost_of(Usage(input_tokens=10), 'claude-made-up'))

    def test_a_fresh_run_has_spent_nothing(self):
        self.assertEqual(am.AnthropicModel().spent(), 0)


class TheKeyIsNeverRead(unittest.TestCase):
    def test_the_presence_check_returns_a_boolean_and_not_the_key(self):
        self.assertIn(am.key_is_present(), (True, False))

    def test_the_key_file_is_where_infra_says_it_is(self):
        self.assertTrue(am.KEY_FILE.endswith('.lrt-api-key'))

    def test_the_key_file_is_not_committed(self):
        import subprocess
        out = subprocess.run(['git', 'ls-files', '.lrt-api-key'],
                             cwd=ROOT, capture_output=True, text=True).stdout
        self.assertEqual(out.strip(), '')

    def test_nothing_prints_or_logs_the_key(self):
        with open(os.path.join(ROOT, 'api', 'anthropic_model.py'), encoding='utf-8') as h:
            source = h.read()
        for forbidden in ('print(key', 'print(os.environ', 'logging.info(key'):
            self.assertNotIn(forbidden, source)


class ARefusalIsRecordedNotReturnedEmpty(unittest.TestCase):
    def test_fallbacks_are_on_by_default(self):
        with open(os.path.join(ROOT, 'api', 'anthropic_model.py'), encoding='utf-8') as h:
            source = h.read()
        self.assertIn("fallbacks='default'", source)
        self.assertIn('server-side-fallback-2026-07-01', source)

    def test_the_stop_reason_is_checked_before_the_content_is_read(self):
        with open(os.path.join(ROOT, 'api', 'anthropic_model.py'), encoding='utf-8') as h:
            source = h.read()
        refusal = source.index("stop_reason == 'refusal'")
        read = source.index('text = reply_text(blocks)')
        self.assertLess(refusal, read, 'the content is read before the decline is checked')

    def test_a_decline_raises_the_same_error_a_missing_reply_does(self):
        """So api/pipeline.py records it as no_reply and the run continues."""
        with open(os.path.join(ROOT, 'api', 'anthropic_model.py'), encoding='utf-8') as h:
            self.assertIn('ModelUnavailable', h.read())

    def test_why_an_empty_reply_is_refused_is_written_down(self):
        with open(os.path.join(ROOT, 'api', 'anthropic_model.py'), encoding='utf-8') as h:
            self.assertIn('found nothing', h.read())


class OneClientRenewsTheToken(unittest.TestCase):
    """D138: calls share one client, so an expired sign-in is renewed once."""

    def test_every_call_gets_the_same_client(self):
        import sys
        import types
        made = []

        class FakeClient(object):
            def __init__(self):
                made.append(self)

        fake = types.ModuleType('anthropic')
        fake.Anthropic = FakeClient
        saved = sys.modules.get('anthropic')
        sys.modules['anthropic'] = fake
        old_client, old_load = am._CLIENT, am._load_key_into_environment
        am._CLIENT, am._load_key_into_environment = None, lambda: None
        try:
            import threading
            got = []
            threads = [threading.Thread(target=lambda: got.append(am.shared_client()))
                       for _ in range(16)]
            for t in threads:
                t.start()
            for t in threads:
                t.join()
            self.assertEqual(len(made), 1)
            self.assertTrue(all(c is made[0] for c in got))
        finally:
            am._CLIENT, am._load_key_into_environment = old_client, old_load
            if saved is None:
                sys.modules.pop('anthropic', None)
            else:
                sys.modules['anthropic'] = saved

    def test_complete_does_not_make_its_own_client(self):
        with open(os.path.join(ROOT, 'api', 'anthropic_model.py'), encoding='utf-8') as h:
            source = h.read()
        body = source[source.index('    def complete(self, request'):]
        body = body[:body.index('    def spent(self):')]
        self.assertNotIn('anthropic.Anthropic(', body)
        self.assertIn('shared_client()', body)
        self.assertIn('invalid_grant', source)


if __name__ == '__main__':
    unittest.main()


class AnyCredentialTheSdkAcceptsIsAccepted(unittest.TestCase):
    """A key file is one source among several, not the only one.

    The Console offers "Your own machine", which signs in with the `ant` CLI and
    needs no key at all: the SDK reads the saved profile. An earlier version of
    this module raised whenever the key file was missing, which would have
    refused a machine that was perfectly well authenticated.
    """

    def test_it_names_a_source_rather_than_returning_a_value(self):
        self.assertIn(am.credential_source(),
                      ('environment', 'key_file', 'ant_profile', None))

    def test_the_environment_wins(self):
        saved = dict(os.environ)
        try:
            os.environ['ANTHROPIC_API_KEY'] = 'not-a-real-key'
            self.assertEqual(am.credential_source(), 'environment')
            self.assertTrue(am.key_is_present())
        finally:
            os.environ.clear()
            os.environ.update(saved)

    def test_a_cli_profile_counts_as_being_signed_in(self):
        saved = am.ANT_CREDENTIALS_DIR
        env = dict(os.environ)
        try:
            os.environ.pop('ANTHROPIC_API_KEY', None)
            os.environ.pop('ANTHROPIC_AUTH_TOKEN', None)
            import tempfile
            with tempfile.TemporaryDirectory() as folder:
                with open(os.path.join(folder, 'default.json'), 'w') as handle:
                    handle.write('{"token": "x"}')
                am.ANT_CREDENTIALS_DIR = folder
                if not (os.path.exists(am.KEY_FILE) and os.path.getsize(am.KEY_FILE) > 0):
                    self.assertEqual(am.credential_source(), 'ant_profile')
                    self.assertTrue(am.key_is_present())
        finally:
            am.ANT_CREDENTIALS_DIR = saved
            os.environ.clear()
            os.environ.update(env)

    def test_an_empty_profile_directory_is_not_being_signed_in(self):
        """`ant auth status` names those paths before anything is written, and a
        logout can leave the directory with empty subdirectories in it."""
        saved = am.ANT_CREDENTIALS_DIR
        env = dict(os.environ)
        try:
            os.environ.pop('ANTHROPIC_API_KEY', None)
            os.environ.pop('ANTHROPIC_AUTH_TOKEN', None)
            import tempfile
            with tempfile.TemporaryDirectory() as folder:
                os.mkdir(os.path.join(folder, 'configs'))
                am.ANT_CREDENTIALS_DIR = folder
                if not (os.path.exists(am.KEY_FILE) and os.path.getsize(am.KEY_FILE) > 0):
                    self.assertIsNone(am.credential_source())
        finally:
            am.ANT_CREDENTIALS_DIR = saved
            os.environ.clear()
            os.environ.update(env)

    def test_an_empty_json_file_is_not_a_credential(self):
        saved = am.ANT_CREDENTIALS_DIR
        env = dict(os.environ)
        try:
            os.environ.pop('ANTHROPIC_API_KEY', None)
            os.environ.pop('ANTHROPIC_AUTH_TOKEN', None)
            import tempfile
            with tempfile.TemporaryDirectory() as folder:
                with open(os.path.join(folder, 'default.json'), 'w') as handle:
                    handle.write('')
                am.ANT_CREDENTIALS_DIR = folder
                if not (os.path.exists(am.KEY_FILE) and os.path.getsize(am.KEY_FILE) > 0):
                    self.assertIsNone(am.credential_source())
        finally:
            am.ANT_CREDENTIALS_DIR = saved
            os.environ.clear()
            os.environ.update(env)

    def test_with_nothing_at_all_it_says_all_three_ways_in(self):
        saved = am.ANT_PROFILE_DIR
        env = dict(os.environ)
        try:
            os.environ.pop('ANTHROPIC_API_KEY', None)
            os.environ.pop('ANTHROPIC_AUTH_TOKEN', None)
            am.ANT_PROFILE_DIR = os.path.join('/nonexistent', 'anthropic')
            am.ANT_CREDENTIALS_DIR = os.path.join('/nonexistent', 'anthropic', 'credentials')
            if os.path.exists(am.KEY_FILE) and os.path.getsize(am.KEY_FILE) > 0:
                return
            try:
                am._load_key_into_environment()
                self.fail('it accepted having no credential')
            except Exception as problem:
                said = str(problem)
                self.assertIn('ant auth login', said)
                self.assertIn('ANTHROPIC_API_KEY', said)
                self.assertIn('.lrt-api-key', said)
        finally:
            am.ANT_PROFILE_DIR = saved
            os.environ.clear()
            os.environ.update(env)

    def test_it_still_never_returns_the_credential(self):
        with open(os.path.join(ROOT, 'api', 'anthropic_model.py'), encoding='utf-8') as h:
            source = h.read()
        self.assertIn('Never the value', source)


class AnEmptyReplyIsNotPassedOnAsAnAnswer(unittest.TestCase):
    """Seen in practice: a reply whose content is a thinking block and no text.

    Returning an empty string made the pipeline record `unparsed_reply`, which
    blames the model's formatting for a reply that never arrived, and loses the
    work and the money with a misleading reason.
    """

    def test_it_raises_rather_than_returning_nothing(self):
        with open(os.path.join(ROOT, 'api', 'anthropic_model.py'), encoding='utf-8') as h:
            source = h.read()
        self.assertIn("if not text.strip():", source)
        self.assertIn('returned no text', source)

    def test_the_error_carries_what_is_needed_to_diagnose_it(self):
        with open(os.path.join(ROOT, 'api', 'anthropic_model.py'), encoding='utf-8') as h:
            source = h.read()
        for needed in ('stop_reason', 'blocks', 'output '):
            self.assertIn(needed, source)

    def test_it_says_the_call_was_billed(self):
        """So nobody reads a failed step as a free one."""
        with open(os.path.join(ROOT, 'api', 'anthropic_model.py'), encoding='utf-8') as h:
            self.assertIn('was billed and produced nothing usable', h.read())

    def test_a_block_with_no_text_is_not_joined(self):
        """''.join([None]) raises; the filter has to catch it before that."""
        # Behaviour rather than source text since the reply is read by
        # `reply_text`, which research replies need (tests/test_research.py).
        class Block(object):
            def __init__(self, text):
                self.type, self.text = 'text', text
        self.assertEqual(am.reply_text([Block(None), Block('{}')]), '{}')
