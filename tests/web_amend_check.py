"""The amendment route of api/web.py, M1 step 7, against a stub model.

Not named test_*.py, for the reason tests/web_api_check.py gives: it needs
FastAPI. `tools/check.py` runs it in the web api check beside that file.

  var/venv/bin/python -m unittest tests/web_amend_check.py
"""
import json
import os
import sys
import time
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'api'))
sys.path.insert(0, ROOT)

from fastapi.testclient import TestClient  # noqa: E402

import live  # noqa: E402
import web  # noqa: E402
from tests import test_amend_request as fixtures  # noqa: E402
from tests import web_fixture  # noqa: E402

FID = fixtures.FID


class Routes(unittest.TestCase):

    def setUp(self):
        # No network, a signed-in reader (D167), mail recorded and never sent.
        web_fixture.fresh()
        self.models = []

        def make(answer=fixtures.reply('B1')):
            the_model = fixtures.Replies(answer)
            self.models.append(the_model)
            return the_model
        web.MAKE_MODEL = make
        self.client = TestClient(web.app)

    def finished(self, **more):
        result = fixtures.result(**more)
        result['findings'] = [fixtures.finding(records=('shall-may-ambiguity',))]
        run = web.RUNS.create('plain', len(result['text']))
        run.finish(result, [FID], [], '/analyses/%s' % run.id)
        return run.id

    def ask(self, run_id, finding_id=FID, **body):
        return self.client.post('/analyses/%s/findings/%s/amendments' % (run_id, finding_id),
                                json=body)

    def test_a_finished_analysis_gets_a_drafted_amendment(self):
        got = self.ask(self.finished())
        self.assertEqual(got.status_code, 200)
        body = got.json()
        self.assertEqual(body['state'], 'drafted', body)
        self.assertEqual(body['source'], 'source_fix')
        self.assertEqual(body['basis']['from'], 'shall-may-ambiguity')
        self.assertEqual(len(self.models), 1)
        self.assertEqual(len(self.models[0].requests), 1)

    def test_a_signed_in_readers_drafts_and_choices_are_kept_on_their_account(self):
        # Roadmap M2 step 7: amendments saved to the account, not the browser.
        run_id = self.finished()
        drafted = self.ask(run_id).json()
        saved = self.client.get('/analyses/%s/saved' % run_id).json()
        self.assertEqual([(d['finding_id'], d['reply']) for d in saved['drafted']],
                         [(FID, drafted)])
        self.assertIsNone(saved['accepted'])
        self.assertIsInstance(drafted['created'], float)
        got = self.client.post('/analyses/%s/saved/accepted' % run_id,
                               json={'accepted': {FID + ':a1': True, 'off': False}})
        self.assertEqual(got.json(), {'accepted': {FID + ':a1': True}})
        self.assertEqual(self.client.get('/analyses/%s/saved' % run_id).json()['accepted'],
                         {FID + ':a1': True})
        # Another reader sees none of it.
        web.ACCOUNT = lambda request: 'reader-2'
        other = self.client.get('/analyses/%s/saved' % run_id).json()
        self.assertEqual(other, {'drafted': [], 'accepted': None})

    def test_without_an_account_nothing_is_saved_and_the_saved_route_says_so(self):
        web.ACCOUNT = lambda request: None
        run_id = self.finished()
        self.assertEqual(self.ask(run_id).json()['state'], 'drafted')
        self.assertEqual(web.SAVED.drafted, [])
        self.assertEqual(self.client.get('/analyses/%s/saved' % run_id).status_code, 401)

    def test_a_held_amendment_is_not_saved(self):
        web.MAKE_MODEL = lambda: fixtures.Replies(fixtures.reply('B1', instructions=[
            fixtures.edit(target='sec9/z')]))
        run_id = self.finished()
        self.assertEqual(self.ask(run_id).json()['state'], 'held')
        self.assertEqual(web.SAVED.drafted, [])

    def test_accepted_amendments_must_be_an_object_of_short_keys(self):
        run_id = self.finished()
        bad = self.client.post('/analyses/%s/saved/accepted' % run_id,
                               json={'accepted': {'x' * 400: True}})
        self.assertEqual(bad.status_code, 422)

    def test_the_readers_fix_reaches_the_prompt_after_the_source_fix(self):
        self.ask(self.finished(), fix='Make the review period 60 days.')
        prompt = self.models[0].requests[0].prompt
        mine = '[reader_fix] (from reader): Make the review period 60 days.'
        self.assertIn(mine, prompt)
        self.assertLess(prompt.index('B1 [source_fix]'), prompt.index(mine))

    def test_a_finding_id_with_its_slashes_encoded_is_the_same_finding(self):
        got = self.ask(self.finished(), finding_id=FID.replace('/', '%2F'))
        self.assertEqual(got.json()['state'], 'drafted')

    def test_an_edit_that_does_not_apply_is_held_with_the_reason(self):
        web.MAKE_MODEL = lambda: fixtures.Replies(fixtures.reply('B1', instructions=[
            fixtures.edit(target='sec9/z')]))
        got = self.ask(self.finished())
        self.assertEqual(got.status_code, 200)
        body = got.json()
        self.assertEqual(body['state'], 'held')
        self.assertTrue(body['reasons'])
        self.assertNotIn('instructions', body)

    def test_an_unknown_analysis_is_not_found(self):
        got = self.ask('nope')
        self.assertEqual(got.status_code, 404)
        self.assertEqual(self.models, [])

    def test_a_running_analysis_is_refused_without_a_model_call(self):
        run = web.RUNS.create('plain', 10)
        got = self.ask(run.id)
        self.assertEqual(got.status_code, 409)
        self.assertEqual(got.json()['state'], 'running')
        self.assertEqual(self.models, [])

    def test_a_failed_analysis_is_refused(self):
        run = web.RUNS.create('plain', 10)
        run.fail('it broke')
        got = self.ask(run.id)
        self.assertEqual(got.status_code, 409)
        self.assertEqual(got.json()['state'], 'failed')

    def test_an_unknown_finding_is_not_found(self):
        got = self.ask(self.finished(), finding_id='P04/sec9/1')
        self.assertEqual(got.status_code, 404)
        self.assertEqual(got.json()['reason'], 'no_finding')
        self.assertEqual(self.models, [])

    def test_a_withheld_finding_is_refused(self):
        got = self.ask(self.finished(), finding_id='P04/sec2/b/2/1')
        self.assertEqual(got.status_code, 409)
        self.assertEqual(got.json()['reason'], 'withheld')

    def test_a_fix_that_is_too_long_is_refused_without_a_model_call(self):
        got = self.ask(self.finished(), fix='x' * 2001)
        self.assertEqual(got.status_code, 413)
        self.assertEqual(self.models, [])

    def test_no_credential_is_said_rather_than_tried(self):
        web.NEEDS_CREDENTIAL = True
        web.keys.is_present = lambda name: False
        try:
            got = self.ask(self.finished())
        finally:
            import importlib
            importlib.reload(web.keys)
        self.assertEqual(got.status_code, 503)
        self.assertEqual(self.models, [])

    def test_no_body_at_all_is_a_request_with_no_reader_fix(self):
        run_id = self.finished()
        got = self.client.post('/analyses/%s/findings/%s/amendments' % (run_id, FID))
        self.assertEqual(got.status_code, 200)
        self.assertNotIn('[reader_fix] (from reader)', self.models[0].requests[0].prompt)


class AnAnalysisRecordsItsIndexVersion(unittest.TestCase):
    """Found while building this route: runs started over HTTP passed no index
    version, so every finding citing the index failed gate 2 and nothing was
    left to draft an amendment on."""

    def test_the_route_passes_the_manifests_index_version(self):
        seen = {}

        def capture(text, the_model, register, on_event, **options):
            seen.update(options)
            return {'state': 'done', 'register': register, 'findings': [], 'leads': []}
        web_fixture.fresh(ANALYSE=capture)
        started = TestClient(web.app).post('/analyses', json={'text': 'SEC. 1. A.\nText.'})
        run_id = started.json()['id']
        run = web.RUNS.get(run_id)
        for _ in range(200):
            if run.state != live.RUNNING:
                break
            time.sleep(0.01)
        with open(os.path.join(ROOT, 'knowledge-index', 'manifest.json'), encoding='utf-8') as h:
            wanted = json.load(h)['records_sha256']
        self.assertTrue(wanted)
        self.assertEqual(seen.get('index_version'), wanted)


if __name__ == '__main__':
    unittest.main()
