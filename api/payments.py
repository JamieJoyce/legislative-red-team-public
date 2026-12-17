"""Paying for an analysis through Stripe (D82, D83): the processor the project lead chose.

The project lead, November 17, 2026: "we will use Stripe", a flat price at double the
estimate (D83), and a run that shows nothing is charged like any other (D98). So the
price a reader is shown (`analyse.quote_for`) is the amount taken, once, at checkout,
before the run starts. Nothing is captured later or adjusted afterwards.

What this module does, and only this:
- `create_session` opens a Stripe Checkout page for one price. Stripe hosts the page:
  card details never reach this server.
- `verify` checks that a webhook really came from Stripe, by its signature, before the
  server acts on it (a paid checkout starts the analysis).

It talks to Stripe's HTTP interface with httpx, already a dependency, rather than adding
Stripe's library. The keys are read at the moment of use (`api/keys.py`): the secret key
STRIPE_SECRET_KEY and the webhook signing secret STRIPE_WEBHOOK_SECRET. The Stripe
account and both keys are the project lead's; Claude never creates or enters them.

Discounts and free access are discount codes made in the Stripe dashboard, and only
those (D196): the payment page has a box for a code, and Stripe applies it.

Still the project lead's, and not decided here (D83): sales tax, which depends on where
buyers are, so no tax is added.
"""
import hashlib
import hmac
import time

import keys

API = 'https://api.stripe.com/v1'
# Stripe's own advice for webhook signatures: refuse one signed more than five
# minutes ago, so a captured webhook cannot be replayed later.
TOLERANCE_SECONDS = 300
CURRENCY = 'usd'


class PaymentError(Exception):
    """Stripe refused, or could not be reached. The message is safe to log."""


def enabled():
    """True when checkout can run: both Stripe keys are present."""
    return keys.is_present('stripe') and keys.is_present('stripe_webhook')


def session_fields(amount_cents, name, checkout_id, success_url, cancel_url, email=None):
    """The form fields of one Checkout Session: one line, one flat price."""
    if int(amount_cents) <= 0:
        raise ValueError('a checkout needs a price above nothing')
    fields = {
        'mode': 'payment',
        'line_items[0][quantity]': '1',
        'line_items[0][price_data][currency]': CURRENCY,
        'line_items[0][price_data][unit_amount]': str(int(amount_cents)),
        'line_items[0][price_data][product_data][name]': name[:250],
        'client_reference_id': checkout_id,
        'metadata[checkout_id]': checkout_id,
        'payment_intent_data[metadata][checkout_id]': checkout_id,
        'success_url': success_url,
        'cancel_url': cancel_url,
        # Discount codes, made by the Society Library in its Stripe dashboard (D196).
        # Stripe's page shows a box for one; the tool keeps no list of codes.
        'allow_promotion_codes': 'true',
    }
    if email:
        fields['customer_email'] = email
    return fields


def create_session(amount_cents, name, checkout_id, success_url, cancel_url, email=None,
                   post=None):
    """Open a Stripe Checkout page. Returns {'id', 'url'}.

    The checkout id is also Stripe's idempotency key, so asking twice for the same
    checkout (a double click, a retry) gets the same page, not a second one."""
    fields = session_fields(amount_cents, name, checkout_id, success_url, cancel_url, email)
    if post is None:
        import httpx
        post = httpx.post
    try:
        reply = post(API + '/checkout/sessions', data=fields, timeout=30,
                     headers={'Authorization': 'Bearer ' + keys.read('stripe'),
                              'Idempotency-Key': 'checkout-' + checkout_id})
    except Exception as error:  # noqa: BLE001 - network failures become one error
        raise PaymentError('Stripe could not be reached: %s' % type(error).__name__)
    if reply.status_code != 200:
        try:
            said = reply.json().get('error', {}).get('message', '')
        except Exception:  # noqa: BLE001
            said = ''
        raise PaymentError('Stripe refused the checkout (%d)%s'
                           % (reply.status_code, ': ' + said if said else ''))
    body = reply.json()
    return {'id': body['id'], 'url': body['url']}


def signature_for(payload, timestamp, secret):
    signed = ('%d.' % int(timestamp)).encode('utf-8') + payload
    return hmac.new(secret.encode('utf-8'), signed, hashlib.sha256).hexdigest()


def verify(payload, header, secret=None, now=None):
    """The webhook's event, once its Stripe-Signature header proves Stripe sent it.

    Raises PaymentError for a missing, malformed, wrong or stale signature, so the
    server answers 400 and acts on nothing."""
    import json
    if not header:
        raise PaymentError('no Stripe signature')
    parts = {}
    for item in header.split(','):
        key, _, value = item.strip().partition('=')
        parts.setdefault(key, []).append(value)
    try:
        timestamp = int(parts['t'][0])
    except (KeyError, ValueError):
        raise PaymentError('the Stripe signature has no time')
    secret = secret if secret is not None else keys.read('stripe_webhook')
    expected = signature_for(payload, timestamp, secret)
    if not any(hmac.compare_digest(expected, given) for given in parts.get('v1', [])):
        raise PaymentError('the Stripe signature does not match')
    if abs((now if now is not None else time.time()) - timestamp) > TOLERANCE_SECONDS:
        raise PaymentError('the Stripe signature is too old')
    return json.loads(payload.decode('utf-8'))
