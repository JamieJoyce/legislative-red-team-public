"""Where each outside key lives, and whether it is there. Never what it is.

The rule this file follows is `infra/README.md`'s, written for the model key and
applied here to all of them, as rewritten by the project lead on November 18, 2026
(D120): a key is given by the project lead, saved into its own untracked key file
(Claude may save it when the lead hands it over), and never committed to GitHub
or published anywhere. So every function here
answers a yes or no question. None returns a key, and `missing()` is what a
health check or a startup log can safely print.

Why a key is not passed as a function argument anywhere in this project
-----------------------------------------------------------------------
A value that travels through arguments ends up in a traceback, a log line, a
test fixture or an error message sooner or later. So a key is read at the moment
of use, from the environment or from its own untracked file, by the one function
that needs it, and goes nowhere else. `api/anthropic_model.py` does this for the
model key and is the pattern.

Not every key here carries the same stakes, and the first version of this note
treated them as though they did. An Anthropic key spends money. An api.data.gov
key is free, self-service, read-only access to data that is already public, and
exists for rate limiting rather than access control: if someone else holds it
they can consume an hourly allowance, which is an inconvenience. Rotate on that
scale, not on a single rule.

The reason every key stays out of git is separate from how secret it is.
`README.md` intends this repository to become public, and anything in git
history is permanent and tedious to remove. That applies to a rate-limit key as
much as to a real secret, which is why the ignore rules cover all four.
"""
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# Each key: the environment variable that holds it, an untracked file that may
# hold it instead, what it unblocks, and where the project lead gets one.
KEYS = {
    'anthropic': {
        'env': 'ANTHROPIC_API_KEY',
        'file': '.lrt-api-key',
        'unblocks': 'every real pipeline run, the plain review, cost and timing, '
                    'the evaluation runner and the baseline (M1 steps 5, 6, 10, 11, 12, 13)',
        'issued_by': 'console.anthropic.com',
        'needed_for_the_demo': True,
    },
    'api_data_gov': {
        'env': 'API_DATA_GOV_KEY',
        'file': '.lrt-api-data-gov-key',
        'unblocks': 'GovInfo and OpenFEC, which one key covers (M2 step 4, M5 step 5)',
        'issued_by': 'api.data.gov/signup',
        'needed_for_the_demo': False,
    },
    'congress_gov': {
        'env': 'CONGRESS_GOV_KEY',
        'file': '.lrt-congress-gov-key',
        'unblocks': 'measures, text versions, members and committees by number or link '
                    '(M2 steps 1, 3, 4)',
        'issued_by': 'api.congress.gov/sign-up',
        'needed_for_the_demo': False,
    },
    'mail': {
        'env': 'LRT_MAIL_PASSWORD',
        'file': '.lrt-mail-password',
        'unblocks': 'sign-in links for accounts, sent from no-reply@societylibrary.com '
                    '(M2 step 7, D168): a Google Workspace app password',
        'issued_by': 'myaccount.google.com/apppasswords, signed in as the sending mailbox',
        'needed_for_the_demo': False,
    },
    'senate_lda': {
        'env': 'SENATE_LDA_KEY',
        'file': '.lrt-senate-lda-key',
        'unblocks': 'lobbying registrations and quarterly filings (M5 step 4)',
        'issued_by': 'lda.senate.gov',
        'needed_for_the_demo': False,
    },
    'stripe': {
        'env': 'STRIPE_SECRET_KEY',
        'file': '.lrt-stripe-key',
        'unblocks': 'paying for an analysis at checkout (D82, D83): a secret key, sk_test_ '
                    'while testing and sk_live_ once the project lead switches it on',
        'issued_by': 'dashboard.stripe.com/apikeys, in the Society Library Stripe account',
        'needed_for_the_demo': False,
    },
    'stripe_webhook': {
        'env': 'STRIPE_WEBHOOK_SECRET',
        'file': '.lrt-stripe-webhook-secret',
        'unblocks': 'knowing a payment went through, so the paid analysis starts: the signing '
                    'secret (whsec_) of the webhook endpoint pointed at /api/stripe/webhook',
        'issued_by': 'dashboard.stripe.com/webhooks, in the Society Library Stripe account',
        'needed_for_the_demo': False,
    },
}


def path_for(name):
    return os.path.join(ROOT, KEYS[name]['file'])


def is_present(name):
    """Whether this key can be found. Never what it is.

    For the model credential this is wider than a key file: the SDK also reads a
    profile saved by `ant auth login`, which is what the Console's "Your own
    machine" option sets up and which needs no key at all.
    """
    spec = KEYS[name]
    if os.environ.get(spec['env']):
        return True
    path = path_for(name)
    if os.path.exists(path) and os.path.getsize(path) > 0:
        return True
    if name == 'anthropic':
        import anthropic_model
        return anthropic_model.credential_source() is not None
    return False


def read(name):
    """The key itself, for the one caller that is about to use it.

    Deliberately not called anywhere except at the point of a request. Raises
    rather than returning an empty string, so a missing key is a stop and not a
    request sent without authentication.
    """
    spec = KEYS[name]
    from_env = os.environ.get(spec['env'])
    if from_env:
        return from_env.strip()
    path = path_for(name)
    if not os.path.exists(path):
        raise KeyError(
            '%s is not set. Put it in the environment variable %s, or in the file %s, '
            'which the project lead creates and which git ignores. Get one from %s.'
            % (name, spec['env'], spec['file'], spec['issued_by']))
    with open(path, encoding='utf-8') as handle:
        value = handle.read().strip()
    if not value:
        raise KeyError('%s exists but is empty' % spec['file'])
    return value


def missing(for_the_demo_only=False):
    """The names of the keys that are not there. Safe to print anywhere."""
    out = []
    for name, spec in sorted(KEYS.items()):
        if for_the_demo_only and not spec['needed_for_the_demo']:
            continue
        if not is_present(name):
            out.append(name)
    return out


def report():
    """Lines a person can read, saying what is set and what is not. No key values."""
    lines = []
    for name, spec in sorted(KEYS.items()):
        mark = 'set' if is_present(name) else 'NOT SET'
        demo = ' (needed for the demo)' if spec['needed_for_the_demo'] else ''
        lines.append('%-14s %-8s %s%s' % (name, mark, spec['issued_by'], demo))
        if not is_present(name):
            lines.append('%-14s          put it in %s or %s'
                         % ('', spec['env'], spec['file']))
    return lines


if __name__ == '__main__':
    for line in report():
        print(line)
