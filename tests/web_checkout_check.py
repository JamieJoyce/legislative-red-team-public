"""Paying for an analysis at checkout (D82, D83, D98, D166): the routes in api/web.py.

Not named test_*.py: it needs FastAPI, so `tools/check.py` runs it in the "web api"
check with var/venv's Python. Stripe is a stand-in throughout: nothing here reaches
the network, and the webhook is signed with a test secret exactly as Stripe signs it.

  var/venv/bin/python -m unittest tests/web_checkout_check.py
"""
import json
import os
import sys
import time
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'api'))

from fastapi.testclient import TestClient  # noqa: E402

import payments  # noqa: E402
import web  # noqa: E402
sys.path.insert(0, ROOT)
from tests import web_fixture  # noqa: E402

SECRET = 'whsec_test'
TEXT = ('SEC. 1. Short title.\nThis Act may be cited as the Checkout Test Act.\n'
        'SEC. 2. Duty.\nThe Secretary may review each report within a reasonable time.\n')
STARTED = []


def fake_analyse(text, the_model, register, on_event, **options):
    STARTED.append(text)
    on_event('intake', {'characters': len(text), 'text': text, 'sections': []})
    return {'state': 'done', 'register': register, 'findings': [], 'leads': [], 'parts': {}}


def signed(event, secret=SECRET, when=None):
    """The body and Stripe-Signature header Stripe would send for this event."""
    body = json.dumps(event).encode('utf-8')
    when = int(when if when is not None else time.time())
    return body, 't=%d,v1=%s' % (when, payments.signature_for(body, when, secret))


def paid_event(checkout_id, amount, status='paid', kind='checkout.session.completed',
               paid=None):
    """`amount` is the price before codes; `paid` what was charged after them."""
    return {'type': kind, 'data': {'object': {
        'id': 'cs_test_1', 'payment_status': status, 'amount_subtotal': amount,
        'amount_total': amount if paid is None else paid,
        'client_reference_id': checkout_id, 'metadata': {'checkout_id': checkout_id}}}}


class Checkout(unittest.TestCase):

    def setUp(self):
        self.opened = []

        def stripe(amount, name, checkout_id, success_url, cancel_url, email=None):
            self.opened.append({'amount': amount, 'name': name, 'checkout': checkout_id,
                                'success': success_url, 'cancel': cancel_url, 'email': email})
            return {'id': 'cs_test_1', 'url': 'https://checkout.stripe.com/c/pay/cs_test_1'}

        web_fixture.fresh(ANALYSE=fake_analyse, CHECKOUT_ON=lambda: True, STRIPE_SESSION=stripe)
        del STARTED[:]
        self.client = TestClient(web.app)

    def quote(self, text=TEXT):
        got = self.client.post('/quotes', json={'text': text, 'register': 'plain'})
        self.assertEqual(got.status_code, 200, got.text)
        return got.json()

    def wait_started(self):
        for _ in range(100):
            if STARTED:
                return
            time.sleep(0.02)

    def test_a_new_analysis_is_priced_before_anything_runs(self):
        got = self.quote()
        self.assertFalse(got['existing'])
        self.assertGreater(got['price_cents'], 0)
        self.assertEqual(got['price_text'], '$%d.%02d' % divmod(got['price_cents'], 100))
        self.assertIn('flat price', got['terms'])
        self.assertEqual(STARTED, [], 'pricing must not start the analysis')

    def test_starting_without_paying_is_refused_once_checkout_is_on(self):
        got = self.client.post('/analyses', json={'text': TEXT, 'register': 'plain'})
        self.assertEqual(got.status_code, 402)
        self.assertEqual(got.json()['reason'], 'payment_required')
        self.assertEqual(STARTED, [])

    def test_pay_sends_the_reader_to_stripe_at_the_quoted_price(self):
        q = self.quote()
        got = self.client.post('/quotes/%s/pay' % q['checkout'])
        self.assertEqual(got.status_code, 200, got.text)
        self.assertTrue(got.json()['url'].startswith('https://checkout.stripe.com/'))
        self.assertEqual(self.opened[0]['amount'], q['price_cents'])
        self.assertIn('/paid?checkout=' + q['checkout'], self.opened[0]['success'])
        self.assertEqual(self.opened[0]['email'], 'reader-1@example.org')

    def test_a_stripe_refusal_shows_the_reader_plain_words_only(self):
        q = self.quote()

        def refuses(*args, **kwargs):
            raise payments.PaymentError('Stripe refused the checkout (401): Invalid API Key provided: sk_test_*abc')
        web.STRIPE_SESSION = refuses
        got = self.client.post('/quotes/%s/pay' % q['checkout'])
        self.assertEqual(got.status_code, 502)
        self.assertNotIn('sk_', got.text)
        self.assertIn('could not be opened', got.text)

    def test_a_paid_webhook_starts_the_analysis_once(self):
        q = self.quote()
        self.client.post('/quotes/%s/pay' % q['checkout'])
        body, header = signed(paid_event(q['checkout'], q['price_cents']))
        for _ in range(2):   # Stripe may send the same event twice
            got = self.client.post('/stripe/webhook', content=body,
                                   headers={'stripe-signature': header})
            self.assertEqual(got.status_code, 200, got.text)
        self.wait_started()
        self.assertEqual(len(STARTED), 1, 'one payment starts one analysis')
        self.assertIn('Checkout Test Act', STARTED[0])
        state = self.client.get('/quotes/%s' % q['checkout']).json()
        self.assertEqual(state['state'], 'started')
        self.assertTrue(state['result'].startswith('/analyses/'))

    def test_a_paid_checkout_whose_start_failed_starts_on_stripes_retry(self):
        q = self.quote()
        web.CHECKOUTS.mark_paid(q['checkout'])   # paid, then the server stopped
        body, header = signed(paid_event(q['checkout'], q['price_cents']))
        got = self.client.post('/stripe/webhook', content=body, headers={'stripe-signature': header})
        self.assertEqual(got.status_code, 200, got.text)
        self.wait_started()
        self.assertEqual(len(STARTED), 1)
        self.assertEqual(self.client.get('/quotes/%s' % q['checkout']).json()['state'], 'started')

    def test_a_discount_code_lowers_what_is_paid_and_the_analysis_starts(self):
        q = self.quote()
        body, header = signed(paid_event(q['checkout'], q['price_cents'], paid=q['price_cents'] // 2))
        got = self.client.post('/stripe/webhook', content=body, headers={'stripe-signature': header})
        self.assertEqual(got.status_code, 200, got.text)
        self.wait_started()
        self.assertEqual(len(STARTED), 1)

    def test_a_code_that_makes_it_free_starts_the_analysis(self):
        q = self.quote()
        body, header = signed(paid_event(q['checkout'], q['price_cents'],
                                         status='no_payment_required', paid=0))
        got = self.client.post('/stripe/webhook', content=body, headers={'stripe-signature': header})
        self.assertEqual(got.status_code, 200, got.text)
        self.wait_started()
        self.assertEqual(len(STARTED), 1)

    def test_a_forged_or_stale_webhook_starts_nothing(self):
        q = self.quote()
        event = paid_event(q['checkout'], q['price_cents'])
        body, _ = signed(event, secret='whsec_someone_else')
        _, header = signed(event, secret='whsec_someone_else')
        got = self.client.post('/stripe/webhook', content=body, headers={'stripe-signature': header})
        self.assertEqual(got.status_code, 400)
        body, header = signed(event, when=time.time() - 3600)
        got = self.client.post('/stripe/webhook', content=body, headers={'stripe-signature': header})
        self.assertEqual(got.status_code, 400)
        got = self.client.post('/stripe/webhook', content=body)
        self.assertEqual(got.status_code, 400)
        self.assertEqual(STARTED, [])
        self.assertEqual(self.client.get('/quotes/%s' % q['checkout']).json()['state'], 'open')

    def test_an_unpaid_or_wrong_amount_starts_nothing(self):
        q = self.quote()
        body, header = signed(paid_event(q['checkout'], q['price_cents'], status='unpaid'))
        self.client.post('/stripe/webhook', content=body, headers={'stripe-signature': header})
        body, header = signed(paid_event(q['checkout'], q['price_cents'] - 1))
        got = self.client.post('/stripe/webhook', content=body, headers={'stripe-signature': header})
        # 200, so Stripe stops repeating it; the mismatch is logged for a refund by hand.
        self.assertEqual(got.status_code, 200)
        self.assertEqual(got.json()['reason'], 'amount_mismatch')
        self.assertEqual(STARTED, [])
        self.assertEqual(self.client.get('/quotes/%s' % q['checkout']).json()['state'], 'open')

    def test_a_checkout_does_not_reveal_its_text(self):
        q = self.quote()
        got = self.client.get('/quotes/%s' % q['checkout']).json()
        self.assertNotIn('Checkout Test Act', json.dumps(got))

    def test_someone_else_cannot_pay_a_private_checkout(self):
        q = self.quote()
        web.ACCOUNT = lambda request: 'reader-2'
        got = self.client.post('/quotes/%s/pay' % q['checkout'])
        self.assertEqual(got.status_code, 404)
        self.assertEqual(self.opened, [])

    def test_an_expired_price_cannot_be_paid(self):
        q = self.quote()
        web.CHECKOUTS.rows[q['checkout']]['created'] -= 25 * 3600
        got = self.client.post('/quotes/%s/pay' % q['checkout'])
        self.assertEqual(got.status_code, 410)
        self.assertEqual(self.opened, [])

    def test_at_or_under_the_free_line_an_analysis_starts_with_no_payment(self):
        price = self.quote()['price_cents']
        with mock.patch.dict(os.environ, {'LRT_FREE_UP_TO_CENTS': str(price)}):
            got = self.client.post('/quotes', json={'text': TEXT, 'register': 'plain'}).json()
            self.assertTrue(got['free'])
            self.assertNotIn('checkout', got)
            got = self.client.post('/analyses', json={'text': TEXT, 'register': 'plain'})
            self.assertEqual(got.status_code, 202, got.text)
        self.wait_started()
        self.assertEqual(len(STARTED), 1)

    def test_over_the_free_line_payment_is_still_asked(self):
        price = self.quote()['price_cents']
        with mock.patch.dict(os.environ, {'LRT_FREE_UP_TO_CENTS': str(price - 1)}):
            got = self.client.post('/analyses', json={'text': TEXT, 'register': 'plain'})
            self.assertEqual(got.status_code, 402)
        self.assertEqual(STARTED, [])

    def test_while_checkout_is_off_analyses_start_as_before(self):
        web.CHECKOUT_ON = lambda: False
        got = self.client.post('/analyses', json={'text': TEXT, 'register': 'plain'})
        self.assertEqual(got.status_code, 202, got.text)
        # Nothing to price while checkout is off: no official text is fetched and no
        # checkout is stored, however many times it is asked (review of D194).
        fetched = []
        web.FETCH = lambda value: fetched.append(value)
        for _ in range(3):
            got = self.client.post('/quotes', json={'text': TEXT + 'x', 'register': 'plain'})
            self.assertEqual(got.status_code, 503)
            self.assertEqual(got.json()['reason'], 'payments_off')
        got = self.client.post('/quotes', json={'bill': 'H.R. 1, 119th Congress'})
        self.assertEqual(got.status_code, 503)
        self.assertEqual(fetched, [])
        self.assertEqual(web.CHECKOUTS.rows, {})

    def test_while_checkout_is_off_the_tester_list_refuses_a_price(self):
        # D193: with no checkout, nothing is priced, and the tester list refuses first.
        web.CHECKOUT_ON = lambda: False
        saved = web.RUNNERS
        web.RUNNERS = web.runner_list('a@example.org')
        try:
            web.EMAIL = lambda request: 'b@example.org'
            got = self.client.post('/quotes', json={'text': TEXT, 'register': 'plain'})
            self.assertEqual((got.status_code, got.json()['reason']), (403, 'not_a_tester'))
            web.EMAIL = lambda request: 'a@example.org'
            got = self.client.post('/quotes', json={'text': TEXT, 'register': 'plain'})
            self.assertEqual((got.status_code, got.json()['reason']), (503, 'payments_off'))
            self.assertEqual(web.CHECKOUTS.rows, {})
        finally:
            web.RUNNERS = saved

    def test_once_checkout_is_on_anyone_may_pay_for_an_analysis(self):
        # D200: a reader not on the tester list, signed in or not, is priced and
        # may pay; starting without paying is still refused.
        saved = web.RUNNERS
        web.RUNNERS = web.runner_list('a@example.org')
        try:
            for email in (None, 'b@example.org'):
                web.EMAIL = lambda request, email=email: email
                got = self.client.post('/quotes', json={'text': TEXT, 'register': 'plain'})
                self.assertEqual(got.status_code, 200, got.text)
                self.assertIn('checkout', got.json())
                got = self.client.post('/quotes/%s/pay' % got.json()['checkout'])
                self.assertEqual(got.status_code, 200, got.text)
                got = self.client.post('/analyses', json={'text': TEXT, 'register': 'plain'})
                self.assertEqual((got.status_code, got.json()['reason']), (402, 'payment_required'))
            self.assertEqual(STARTED, [])
        finally:
            web.RUNNERS = saved

    def test_the_free_line_is_for_the_tester_list_only(self):
        # D199: under the free line, a listed tester starts at no cost; anyone else
        # is priced and pays (D200).
        price = self.quote()['price_cents']
        saved = web.RUNNERS
        web.RUNNERS = web.runner_list('a@example.org')
        try:
            with mock.patch.dict(os.environ, {'LRT_FREE_UP_TO_CENTS': str(price)}):
                web.EMAIL = lambda request: 'b@example.org'
                got = self.client.post('/quotes', json={'text': TEXT, 'register': 'plain'}).json()
                self.assertNotIn('free', got)
                self.assertIn('checkout', got)
                got = self.client.post('/analyses', json={'text': TEXT, 'register': 'plain'})
                self.assertEqual(got.status_code, 402)
                self.assertEqual(STARTED, [])
                web.EMAIL = lambda request: 'a@example.org'
                got = self.client.post('/quotes', json={'text': TEXT, 'register': 'plain'}).json()
                self.assertTrue(got['free'])
                got = self.client.post('/analyses', json={'text': TEXT, 'register': 'plain'})
                self.assertEqual(got.status_code, 202, got.text)
            self.wait_started()
            self.assertEqual(len(STARTED), 1)
        finally:
            web.RUNNERS = saved

    def test_drafting_amendments_stays_with_the_invited_list(self):
        # D203: drafting is paid by the project, so only the invited list may draft,
        # checkout on or off; once it is on, the refusal does not say paying is unbuilt.
        saved = web.RUNNERS
        web.RUNNERS = web.runner_list('a@example.org')
        try:
            web.EMAIL = lambda request: 'b@example.org'
            got = self.client.post('/analyses/x/findings/P04/1/amendments')
            self.assertEqual((got.status_code, got.json()['reason']), (403, 'not_a_tester'))
            self.assertEqual(got.json()['error'], web.AMEND_TESTERS_ONLY)
            web.EMAIL = lambda request: None
            got = self.client.post('/analyses/x/findings/P04/1/amendments')
            self.assertEqual((got.status_code, got.json()['reason']), (401, 'sign_in_needed'))
            web.CHECKOUT_ON = lambda: False
            web.EMAIL = lambda request: 'b@example.org'
            got = self.client.post('/analyses/x/findings/P04/1/amendments')
            self.assertEqual(got.json()['error'], web.RUNNERS_NOT_LISTED)
            web.EMAIL = lambda request: 'a@example.org'
            got = self.client.post('/analyses/x/findings/P04/1/amendments')
            self.assertEqual(got.status_code, 404, got.text)
        finally:
            web.RUNNERS = saved


class Signatures(unittest.TestCase):
    """payments.verify, which is all that stands between a forged request and a free run."""

    def test_a_good_signature_gives_the_event(self):
        body, header = signed({'type': 'x'})
        self.assertEqual(payments.verify(body, header, SECRET), {'type': 'x'})

    def test_any_of_several_signatures_may_match(self):
        body, header = signed({'type': 'x'})
        header = header.replace('v1=', 'v1=deadbeef,v1=')
        self.assertEqual(payments.verify(body, header, SECRET)['type'], 'x')

    def test_a_changed_body_fails(self):
        body, header = signed({'type': 'x', 'amount': 1})
        with self.assertRaises(payments.PaymentError):
            payments.verify(body.replace(b'1', b'2'), header, SECRET)

    def test_no_header_or_no_time_fails(self):
        for header in ('', 'v1=abc', 't=notanumber,v1=abc'):
            with self.assertRaises(payments.PaymentError):
                payments.verify(b'{}', header, SECRET)

    def test_the_checkout_page_has_one_line_at_the_price(self):
        fields = payments.session_fields(930, 'Analysis', 'c-1', 'https://a/ok', 'https://a/no')
        self.assertEqual(fields['line_items[0][price_data][unit_amount]'], '930')
        self.assertEqual(fields['mode'], 'payment')
        self.assertEqual(fields['metadata[checkout_id]'], 'c-1')
        self.assertEqual(fields['allow_promotion_codes'], 'true', 'D196: the page takes discount codes')
        with self.assertRaises(ValueError):
            payments.session_fields(0, 'Analysis', 'c-1', 'https://a/ok', 'https://a/no')

    def test_stripe_refusing_is_an_error_not_a_page(self):
        class Reply(object):
            status_code = 401

            def json(self):
                return {'error': {'message': 'Invalid API Key provided'}}
        os.environ['STRIPE_SECRET_KEY'] = 'sk_test_x'
        try:
            with self.assertRaises(payments.PaymentError) as caught:
                payments.create_session(930, 'A', 'c-1', 'https://a', 'https://b',
                                        post=lambda *a, **k: Reply())
        finally:
            del os.environ['STRIPE_SECRET_KEY']
        self.assertIn('Invalid API Key', str(caught.exception))
        self.assertNotIn('sk_test_x', str(caught.exception))


if __name__ == '__main__':
    unittest.main()
