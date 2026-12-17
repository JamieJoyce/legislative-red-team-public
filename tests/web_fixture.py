"""One reset for the server's replaceable parts, shared by the route tests.

api/web.py keeps its outside connections (the store, the model, the fetchers,
accounts, reports, email) in module globals so tests can replace them. Each test
class used to reset its own list, and a part one list missed carried over from
an earlier test. `fresh()` sets every one, each time, to a safe value:

  - email is recorded in the list it returns, never sent (reports go to a real
    mailbox by default since D173, so a test that forgot this would send mail);
  - the bill fetcher is a stand-in that fails the test if called, so nothing
    reaches Congress.gov or GovInfo unless the test passes its own FETCH (the
    title, Code and page lookups run only behind a fetch);
  - a fresh in-memory registry, accounts and reports;
  - checkout is off and Stripe is a stand-in that fails the test if called;
  - ACCOUNT says a reader is signed in as 'reader-1', since drafts need an
    account (D167). A test about signing in passes ACCOUNT=web.account_id.

Anything a test passes by name replaces the default.
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'api'))
import accounts  # noqa: E402
import checkout  # noqa: E402
import live  # noqa: E402
import reports  # noqa: E402
import saved  # noqa: E402
import shares  # noqa: E402
import web  # noqa: E402

# The real lookups, kept so a test that replaced one does not leave it replaced.
ORIGINAL = {name: getattr(web, name) for name in ('TITLE_SEARCH', 'CODE_LOOKUP', 'PAGE_READ')}


def no_fetch(value):
    """The default fetcher: a test that gives a bill must pass its own FETCH."""
    raise AssertionError('test fetched %r without a FETCH of its own; '
                         'the real fetcher would reach the network' % (value,))


def no_stripe(*args, **kwargs):
    """The default payment page: a test that pays must pass its own STRIPE_SESSION."""
    raise AssertionError('test opened a Stripe checkout without a STRIPE_SESSION of its own')


def fresh(**over):
    """Reset every replaceable part of api/web.py; return the list mail is recorded in."""
    sent = []
    values = dict(ORIGINAL,
                  STORE=None, RUNS=live.Registry(), ANALYSE=None, MAKE_MODEL=lambda: None,
                  NEEDS_CREDENTIAL=False, FETCH=no_fetch, MATCH=None,
                  ACCOUNT=lambda request: 'reader-1',
                  ACCOUNTS=accounts.MemoryAccounts(), REPORTS=reports.MemoryReports(),
                  SAVED=saved.MemorySaved(), SHARES=shares.MemoryShares(),
                  CHECKOUTS=checkout.MemoryCheckouts(), CHECKOUT_ON=lambda: False,
                  STRIPE_SESSION=no_stripe, WEBHOOK_SECRET=lambda: 'whsec_test',
                  EMAIL=lambda request: 'reader-1@example.org',
                  SEND_MAIL=lambda to, subject, body: sent.append((to, subject, body)))
    unknown = set(over) - set(values)
    if unknown:
        raise AttributeError('web has no replaceable part named %s' % sorted(unknown))
    values.update(over)
    for name, value in values.items():
        setattr(web, name, value)
    return sent
