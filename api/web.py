"""Version 1's HTTP API, on FastAPI (decision D104).

  var/venv/bin/python -m uvicorn web:app --app-dir api --port 8787

Three routes for an analysis, from docs/spec-live-analysis.md:

  POST /analyses                 start one, from text, a link or a bill number
  GET  /analyses/{id}            a running run, or its result once done
  GET  /analyses/{id}/events     the live stream, only while it runs (410 after)

And one for a finished analysis, M1 step 7, whose logic is `api/amend_request.py`:

  POST /analyses/{id}/findings/{finding_id}/amendments   draft one amendment

And the example library of D105, whose logic is `api/library.py`:

  POST /analyses/{id}/library    give, or take back, the uploader's consent
  GET  /library                  every entry, newest first, then the demo's six examples (D183)
  GET  /library/{entry_id}       one entry: its output, never a live view

And the figures the front page states, counted from the data (`api/figures.py`):

  GET  /figures                  index records, weakness patterns, sections of current law

And the Knowledge base page's material, read from the tool's files (`api/knowledge_page.py`):

  GET  /knowledge                patterns, sources, standards, writing guide, conflicts guide

The logic is in `api/live.py`, which has no dependencies; this file is only the
HTTP around it. No run is refused or stopped for cost (D83, D100): the quote
is the price, not a limit. The only size check is a guard on one request's
body (MAX_REQUEST_CHARACTERS), far above any measure.
"""
import contextlib
import json
import os
import queue
import sys
import time
import traceback

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from fastapi import FastAPI, Request  # noqa: E402
from fastapi.middleware.cors import CORSMiddleware  # noqa: E402
from fastapi.responses import JSONResponse, StreamingResponse  # noqa: E402
from pydantic import BaseModel, ConfigDict, Field  # noqa: E402

import accounts  # noqa: E402
import amend_request  # noqa: E402
import mailer  # noqa: E402
import reports  # noqa: E402
import saved  # noqa: E402
import shares  # noqa: E402
import code_citation  # noqa: E402
import page_link  # noqa: E402
import demo_examples  # noqa: E402
import durable  # noqa: E402
import fetch_text  # noqa: E402
import figures as front_figures  # noqa: E402
import knowledge_page  # noqa: E402
import analyse  # noqa: E402
import checkout  # noqa: E402
import credits  # noqa: E402
import payments  # noqa: E402
import identify  # noqa: E402
import keys  # noqa: E402
import live  # noqa: E402
import pipeline  # noqa: E402
import title_search  # noqa: E402
import version_match  # noqa: E402

# A comment line keeps the connection open through proxies while a long step
# runs, and lets the server notice a viewer who has gone.
HEARTBEAT_SECONDS = 15



@contextlib.asynccontextmanager
async def lifespan(_app):
    open_store()
    yield
    close_store()


app = FastAPI(title='Legislative Red Team', version='1', lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[o for o in os.environ.get(
        'LRT_APP_ORIGINS', 'http://localhost:5173,http://127.0.0.1:5173').split(',') if o],
    allow_methods=['GET', 'POST', 'DELETE'], allow_headers=['Content-Type', 'Last-Event-ID'],
    # The sign-in cookie goes with the app's requests (M2 step 7).
    allow_credentials=True)

RUNS = live.Registry()


def default_model():
    """The API key (D157), or Max accounts first with LRT_MODEL_PATH=max (D154)."""
    import max_model
    return max_model.default_model()


# What makes a model, and what runs an analysis. Both are module settings so the
# tests can run the whole route with no credential and no model call.
MAKE_MODEL = default_model
ANALYSE = None
NEEDS_CREDENTIAL = True

# What turns a link or a bill number into official text: `fetch_text.official_text`.
# A module setting so the tests run the route with no network.
FETCH = None
# The title search (roadmap M2 step 3.2); tests put a stand-in here.
TITLE_SEARCH = title_search.search
# Roadmap M2 step 3.3: the public laws in a Code section's source credit. Tests
# replace it.
CODE_LOOKUP = code_citation.lookup
# Roadmap M2 step 3.4: the bills a page on another site names. Tests replace it.
PAGE_READ = page_link.matches
# Roadmap M2 step 5 (D165): which official version a pasted text is. Tests
# replace it, or set it to None to skip the comparison.
MATCH = version_match.match


def no_account(_request):
    """Nobody is signed in. Tests use it to stand for a reader without an account."""
    return None


# Accounts (roadmap M2 step 7, D167 to D169): where they are kept, and the
# cookie that holds a browser's session. In memory unless the store is
# PostgreSQL. The cookie is HttpOnly, so the page's scripts never see it.
ACCOUNTS = accounts.MemoryAccounts()
SESSION_COOKIE = 'lrt_session'
# Where the emailed link opens: the app, which sends the token back here. The
# same host as the app's default server address (app/src/api/client.ts,
# 127.0.0.1): a browser treats localhost and 127.0.0.1 as two sites, and the
# sign-in cookie does not cross between them.
APP_URL = os.environ.get('LRT_APP_URL', 'http://127.0.0.1:5173')
# Sends one email; tests replace it (api/mailer.py).
SEND_MAIL = mailer.send


def session_token(request):
    return request.cookies.get(SESSION_COOKIE) if request is not None else None


def signed_in_account(request):
    """{'id', 'email'} of the reader signed in on this browser, or None."""
    return accounts.signed_in(ACCOUNTS, session_token(request))


def account_id(request):
    account = signed_in_account(request)
    return account['id'] if account else None


# Who sent the request: an account id, or None for a reader not signed in.
# Reader-supplied text is analyzed only for a signed-in reader (D167). Tests
# replace it.
ACCOUNT = account_id


def client_address(request):
    """The visitor's network address, for the sign-in limits (api/accounts.py).

    On Fly.io (D191) every request reaches the server through Fly's proxy, which
    puts the visitor's real address in the Fly-Client-IP header and overwrites
    any value a visitor sends. X-Forwarded-For is not used: its first entry is
    whatever the visitor wrote, so trusting it would let anyone dodge the
    per-address limit. Elsewhere, the connection's own address."""
    if os.environ.get('FLY_APP_NAME'):
        given = request.headers.get('fly-client-ip', '').strip()
        if given:
            return given
    return request.client.host if request.client else None


def account_email(request):
    account = signed_in_account(request)
    return account['email'].lower() if account and account.get('email') else None


# The signed-in reader's email, which a draft is shared with (D175). Tests replace it.
EMAIL = account_email

# Who may have model work done at the project's own cost (D193): the signed-in
# addresses in LRT_RUNNERS, separated by commas. Unset, as on a local machine,
# anyone may. Set on the hosted site, where every model call is paid from the
# project's own account. While checkout is off that is every analysis; once it
# is on, anyone may pay for an analysis (D200), and the list still decides who
# gets one free under the free line (D199). Drafting amendments stays with the
# list, checkout or not (D203). Reading is never restricted.
def runner_list(value=None):
    value = os.environ.get('LRT_RUNNERS') if value is None else value
    if value is None or not value.strip():
        return None
    return {part.strip().lower() for part in value.split(',') if part.strip()}


RUNNERS = runner_list()
RUNNERS_SIGN_IN = ('Starting a new analysis is open to invited testers for now, until paying '
                   'for an analysis is built. Sign in to continue. Every finished analysis in '
                   'the library is open to read.')
RUNNERS_NOT_LISTED = ('Starting a new analysis is open to invited testers for now, until paying '
                      'for an analysis is built, and this address is not on the list. Every '
                      'finished analysis in the library is open to read.')

# Said instead for amendments once checkout is on: analyses are then paid for by
# anyone (D200), but drafting is still for the invited list (D203).
AMEND_TESTERS_ONLY = ('Drafting amendments is open to invited testers for now. Every finished '
                      'analysis in the library is open to read.')


def runner_refusal(request):
    """A refusal when the reader may not start model work (D193), else None."""
    if RUNNERS is None:
        return None
    email = EMAIL(request)
    if not email:
        return problem(401, RUNNERS_SIGN_IN, reason='sign_in_needed')
    if email not in RUNNERS:
        return problem(403, RUNNERS_NOT_LISTED, reason='not_a_tester')
    return None


# Said when reader-supplied text is sent by a reader who is not signed in (D167).
SIGN_IN_NEEDED = ('Private drafts need an account. This text does not match an official bill '
                  'word for word, so it is analyzed as your own draft, and only you will be able '
                  'to open it. Enter your email and we will send you a link to sign in. Your '
                  'draft stays on this page.')
# Said instead when the text could not be compared with official bills, so
# whether it is one is not known (review of D167; working principle 4).
SIGN_IN_NEEDED_UNCHECKED = ('Private drafts need an account. This text could not be compared '
                            'with official bills just now, so it is not known whether it is '
                            'one, and it would be analyzed as your own draft, which only you '
                            'can open. Enter your email and we will send you a link to sign '
                            'in, try again later, or give the bill by its number or link, '
                            'which needs no account.')


# The store. None means in memory, through RUNS, which is what the tests use.
STORE = None


def current_store():
    if STORE is not None:
        return STORE
    return live.MemoryStore(RUNS, MAKE_MODEL, ANALYSE or _analyse())


def open_store():
    """At startup: the PostgreSQL store and its workers, when LRT_STORE=postgres."""
    global STORE
    if os.environ.get('LRT_STORE', 'memory') != 'postgres' or STORE is not None:
        return
    import store
    STORE = store.PostgresStore(
        store.database_url(), RUNS,
        # Read at call time, so the module settings above stay the one place
        # that decides which model runs and how.
        make_model=lambda: MAKE_MODEL(),
        analyse_fn=lambda *a, **k: (ANALYSE or _analyse())(*a, **k))
    STORE.start_workers()
    global ACCOUNTS, REPORTS, SAVED, SHARES, CHECKOUTS
    ACCOUNTS = accounts.PostgresAccounts(STORE.connect)
    REPORTS = reports.PostgresReports(STORE.connect)
    SAVED = saved.PostgresSaved(STORE.connect)
    SHARES = shares.PostgresShares(STORE.connect)
    CHECKOUTS = checkout.PostgresCheckouts(STORE.connect)


def close_store():
    if STORE is not None and hasattr(STORE, 'stop'):
        STORE.stop()


def _analyse():
    """The analysis the server runs: with the current-law corpus when one is built.

    Substep 6.10. Without a corpus P10 searches nothing and gate 9 withholds
    every claim that reaches past the measure (D94, D95); with one, those
    claims are searched for and released or dropped on the record.
    """
    import analyse
    import current_law
    import federal_register
    corpus = current_law.server_corpus()
    # Executive orders and memoranda are searched live, never stored (D152, D153).
    live = {'federal_register': federal_register.Client()}
    if corpus is not None:
        live['corpus'] = corpus
    return lambda *a, **k: analyse.analyse(*a, **dict(k, **live))


class NewAnalysis(BaseModel):
    # `register` is the field's name on the wire; inside it is `register_`,
    # because pydantic's BaseModel already has an attribute of that name.
    model_config = ConfigDict(populate_by_name=True)
    text: str = ''
    url: str = ''
    bill: str = ''
    register_: str = Field(default=pipeline.DEFAULT_REGISTER, alias='register')
    # Quick or deep research, chosen with the register (D139).
    research: str = pipeline.DEFAULT_RESEARCH
    # The uploader's leave to put the finished analysis in the public example
    # library (D105). Without it an upload stays private. A measure fetched
    # from congress.gov or govinfo.gov enters without it, being public already.
    library_consent: bool = False


# A guard on the size of one request, not a limit on what can be analysed: the
# roadmap removes every length cap (M1 step 4), and S. 5653 alone is 402,000
# characters, over the demo server's 400,000. This only refuses a body too large
# to be a measure at all.
MAX_REQUEST_CHARACTERS = 5000000


def index_version():
    """The index version every analysis records. One definition: durable's."""
    return durable.index_version()


def problem(code, message, **more):
    return JSONResponse(dict(more, error=message), status_code=code)


@app.get('/health')
def health():
    # Which Congress.gov key is in use, by name only ('demo' when none is set), and on the
    # hosted site the commit it runs, which tools/ship.py sets at deploy and waits for.
    return {'ok': True, 'credential': keys.is_present('anthropic'),
            'cost_cap': None, 'congress_gov_key': fetch_text.key_in_use(),
            'commit': os.environ.get('LRT_COMMIT') or None}


def official_text(value):
    """Resolve and fetch a link or a bill number (spec section 3), or answer why not.

    Returns (Fetched, None) or (None, the refusal to send). Nothing is guessed:
    an input that names no measure we can confirm is refused with the reason.
    """
    fetch = FETCH or fetch_text.official_text
    try:
        return fetch(value), None
    except identify.TitleGiven as given:
        # Roadmap M2 step 3.2: a title is never guessed. The reader is shown the
        # measures whose official title has every word, and picks one.
        try:
            matches = TITLE_SEARCH(given.query)
        except identify.Unresolvable as refused:
            return None, problem(422, refused.message, reason=refused.reason)
        except fetch_text.Unavailable as down:
            return None, problem(503, down.message, reason='unavailable', service=down.service)
        if not matches:
            return None, problem(422, 'No bill or resolution has every word of that title. '
                                      'Check the spelling, use fewer words, or give its number.',
                                 reason='no_match', query=given.query)
        return None, problem(422, 'More than one measure could be meant. Choose one.'
                             if len(matches) > 1 else 'Is this the measure you mean?',
                             reason='choose', query=given.query, matches=matches)
    except identify.PageGiven as given:
        # Roadmap M2 step 3.4: a house.gov or senate.gov page is read for the
        # bills it names, and the reader picks one (D163, D164). Never a guess,
        # even for one bill. A bill's name that matched no measure is said.
        try:
            read = PAGE_READ(given.url)
        except identify.Unresolvable as refused:
            return None, problem(422, refused.message, reason=refused.reason)
        except fetch_text.Unavailable as down:
            return None, problem(503, down.message, reason='unavailable', service=down.service)
        found, unmatched = read['matches'], read.get('unmatched') or []
        message = ('That page names these bills. Choose one.' if len(found) > 1
                   else 'That page names this bill. Is it the one you mean?')
        if unmatched:
            message += (' It also names %s, but no bill with that title was found.'
                        % page_link.listed(unmatched))
        return None, problem(422, message, reason='choose', query=given.url, matches=found,
                             unmatched=unmatched)
    except identify.CodeCitationGiven as cited:
        # Roadmap M2 step 3.3: a Code section is the work of several laws. The
        # reader is shown the ones its source credit lists, and picks one.
        try:
            found = CODE_LOOKUP(cited.title, cited.section)
        except identify.Unresolvable as refused:
            return None, problem(422, refused.message, reason=refused.reason)
        what = found['citation'] + (' (%s)' % found['heading'] if found['heading'] else '')
        return None, problem(422, 'The source credit of %s lists these public laws. Choose one '
                                  'to analyze the bill that became it.' % what,
                             reason='choose', query=cited.given, citation=found['citation'],
                             matches=found['matches'])
    except identify.Unresolvable as refused:
        return None, problem(422, refused.message, reason=refused.reason)
    except fetch_text.Unavailable as down:
        return None, problem(503, down.message, reason='unavailable', service=down.service)
    except fetch_text.TooLarge as large:
        return None, problem(413, large.message, reason='too_large')


def prepare(body, request):
    """Everything a new analysis needs before it starts or is priced: the request
    checked, the official text fetched for a link or a number, a pasted text matched
    against official versions, and the owner of a private draft. Returns (prepared,
    None), or (None, the refusal to send)."""
    text, url, bill = body.text.strip(), body.url.strip(), body.bill.strip()
    if [bool(text), bool(url), bool(bill)].count(True) != 1:
        return None, problem(400, 'send one of these: the measure as "text", a link to it as "url", '
                            'or its number as "bill"')
    register = body.register_.strip()
    if register not in pipeline.REGISTERS:
        return None, problem(400, 'choose which register to read the analysis in',
                       register=list(pipeline.REGISTERS),
                       default=pipeline.DEFAULT_REGISTER)
    research = (body.research or pipeline.DEFAULT_RESEARCH).strip()
    if research not in pipeline.RESEARCH_DEPTHS:
        return None, problem(400, 'choose quick or deep research',
                       research=list(pipeline.RESEARCH_DEPTHS),
                       default=pipeline.DEFAULT_RESEARCH)
    if len(text) > MAX_REQUEST_CHARACTERS:
        return None, problem(413, 'that text is too long for this version',
                       limit_characters=MAX_REQUEST_CHARACTERS)
    if NEEDS_CREDENTIAL and not keys.is_present('anthropic'):
        return None, problem(503, 'this server has no model credential')
    source = None
    if url or bill:
        # Spec section 3: a link or a number becomes official text before
        # intake. The fetch happens here, before the run exists, so that the
        # same text fetched twice finds the run that already exists, and so a
        # bill that cannot be confirmed starts nothing. The app shows "Getting
        # the official text" while this request is open, and the run's first
        # event, `source`, says what was fetched. MAX_REQUEST_CHARACTERS guards
        # a client's body only; a fetched text has no length cap.
        fetched, refusal = official_text(url or bill)
        if refusal is not None:
            return None, refusal
        text, source = fetched.text, fetched.source
    matched = None
    if source is None and MATCH is not None:
        # Roadmap M2 step 5 (D165): a pasted text whose every section has the
        # words of an official version is that version. The official text is
        # analyzed in its place, so the reader gets the analysis that exists,
        # or starts the one every later reader of that version will get. A
        # text that only shares some sections is analyzed as given, as the
        # reader's own text (D166), and the answer names the closest version
        # and the sections that differ.
        try:
            found = MATCH(text)
        except Exception:  # noqa: BLE001 - a failure is reported as unchecked
            traceback.print_exc()
            found = version_match.Match(version_match.UNCHECKED, reason=(
                'The text could not be compared with official versions.'))
        matched = found.describe()
        if found.outcome == version_match.SAME:
            text, source = found.fetched.text, dict(found.fetched.source)
    owner = ACCOUNT(request) if source is None else None
    if source is None and not owner:
        # D167: text that is not an official version is the reader's own
        # draft, private (D166), and a private draft needs an account ("I am
        # concerned about data privacy and so are our clients"). Nothing is
        # stored and nothing runs.
        # Text that was not compared (comparison failed or off) is not known
        # to differ from an official bill, and the reader is told so.
        compared = matched is not None and matched['outcome'] != version_match.UNCHECKED
        more = {'match': matched} if matched is not None else {}
        return None, problem(401, SIGN_IN_NEEDED if compared else SIGN_IN_NEEDED_UNCHECKED,
                       reason='sign_in_needed', **more)
    return {'text': text, 'register': register, 'research': research, 'source': source,
            'matched': matched, 'owner': owner, 'consent': body.library_consent}, None


def start_prepared(prep):
    """Start (or find) the analysis a prepared request asks for. The reply POST
    /analyses sends, and what a paid checkout starts."""
    text, source, owner, matched = prep['text'], prep['source'], prep['owner'], prep['matched']
    # No cost cap: the project lead decided a run is never stopped or refused
    # for cost (D83, "We'll eat the cost if it goes over"; D100, "No, let's not
    # cap it"). The quote is the price, not a limit.
    reply = current_store().start(text, prep['register'], budget_cents=None,
                                  index_version=index_version(), source=source,
                                  public=bool(source and source.get('public') is True),
                                  consent=prep['consent'], research=prep['research'],
                                  owner=owner,
                                  title=accounts.draft_title(text) if owner else None)
    if source:
        reply = dict(reply, source=source)
    if matched is not None:
        reply = dict(reply, match=matched)
    if reply.get('existing'):
        # The same text was already analysed, or is being analysed, in this
        # register with this index and pipeline: that run, at no new cost.
        return JSONResponse(reply, status_code=200)
    return reply


@app.post('/analyses', status_code=202)
def start_analysis(body: NewAnalysis, request: Request):
    paying = CHECKOUT_ON()
    if not paying:
        # No checkout: every analysis is at the project's cost, so the invited
        # list decides who starts one (D193).
        refused = runner_refusal(request)
        if refused is not None:
            return refused
    prep, refusal = prepare(body, request)
    if refusal is not None:
        return refusal
    # Once checkout is on, anyone may pay (D200); free under the free line is
    # for the invited list only (D199).
    if paying and not (runner_refusal(request) is None and free_now(prep)):
        # Once checkout is switched on, a new analysis is paid for first (D82, D83):
        # the app asks for a price at /quotes, and a paid checkout starts the run. A
        # text that was already analysed is the existing run, at no new cost.
        found = current_store().existing(prep['text'], prep['register'],
                                         index_version=index_version(),
                                         research=prep['research'], owner=prep['owner'])
        if found is None:
            return problem(402, 'This analysis is paid for at checkout before it starts.',
                           reason='payment_required')
    return start_prepared(prep)


# The checkouts readers open to pay for an analysis (D82, D83; api/checkout.py).
CHECKOUTS = checkout.MemoryCheckouts()
# The Stripe connection, replaceable in tests like the other outside connections:
# whether checkout is switched on, opening a payment page, and the webhook secret.
CHECKOUT_ON = payments.enabled
STRIPE_SESSION = payments.create_session
WEBHOOK_SECRET = lambda: keys.read('stripe_webhook')  # noqa: E731


def checkout_name(prep):
    """The line on Stripe's page: what is being bought, in plain words."""
    source = prep.get('source') or {}
    label = source.get('label') or source.get('title') or source.get('text_version_id')
    if label:
        return 'Legislative Red Team analysis: %s' % label
    return 'Legislative Red Team analysis of your text'


def free_now(prep):
    """True when this analysis is priced at or under the free line (D197). Priced
    with the same intake and plan the run makes, and only when a line is set."""
    if credits.free_up_to_cents() is None:
        return False
    quoted = analyse.quote_for(prep['text'], prep['register'], prep['research'])
    return credits.is_free(quoted['quoted_cents'])


@app.post('/quotes')
def quote_analysis(body: NewAnalysis, request: Request):
    """The price of a new analysis, before anything is spent (D82, D83).

    A text already analysed (or being analysed) answers with that run, at no new
    cost, and no checkout is made. Otherwise a checkout is opened holding the request
    and the price; POST /quotes/{id}/pay sends the reader to Stripe to pay it.

    While checkout is off there is nothing to price, and the tester list (D193)
    refuses first as at POST /analyses; both come before `prepare`, which fetches
    official text. Once it is on, anyone may ask for a price and pay (D200); the
    free line applies only to the tester list (D199)."""
    if not CHECKOUT_ON():
        refused = runner_refusal(request)
        if refused is not None:
            return refused
        return problem(503, 'Paying at checkout is not switched on yet.', reason='payments_off')
    prep, refusal = prepare(body, request)
    if refusal is not None:
        return refusal
    found = current_store().existing(prep['text'], prep['register'],
                                     index_version=index_version(),
                                     research=prep['research'], owner=prep['owner'])
    if found is not None:
        return dict(found, existing=True)
    quoted = analyse.quote_for(prep['text'], prep['register'], prep['research'])
    if credits.is_free(quoted['quoted_cents']) and runner_refusal(request) is None:
        # At or under the free line (D197), for an invited reader (D199): no
        # checkout; POST /analyses starts it. Anyone else pays (D200).
        return {'existing': False, 'free': True, 'price_cents': quoted['quoted_cents'],
                'price_text': quoted['quoted_text'],
                'estimated_seconds': quoted['estimated_seconds']}
    request_kept = {k: prep[k] for k in ('text', 'register', 'research', 'source',
                                          'matched', 'owner', 'consent')}
    checkout_id = CHECKOUTS.create(request_kept, quoted['subject_hash'],
                                   quoted['estimated_cents'], quoted['quoted_cents'],
                                   owner=prep['owner'])
    out = {'checkout': checkout_id, 'existing': False,
           'price_cents': quoted['quoted_cents'], 'price_text': quoted['quoted_text'],
           'terms': quoted['margin_basis'], 'estimated_seconds': quoted['estimated_seconds'],
           'payments': CHECKOUT_ON()}
    if prep['source']:
        out['source'] = prep['source']
    if prep['matched'] is not None:
        out['match'] = prep['matched']
    return out


def checkout_reply(row):
    out = {'checkout': row['id'], 'state': 'expired' if checkout.expired(row) else row['state'],
           'price_cents': row['quoted_cents'],
           'price_text': credits.cents_to_text(row['quoted_cents'])}
    if row['run_id']:
        out['run'] = row['run_id']
        out['result'] = '/analyses/%s' % row['run_id']
    return out


@app.get('/quotes/{checkout_id}')
def read_quote(checkout_id: str):
    """Where a checkout stands: open, paid, started (with its run) or expired. It
    never sends back the text, so a checkout's address reveals no private draft."""
    row = CHECKOUTS.get(checkout_id)
    if row is None:
        return problem(404, 'no such checkout')
    return checkout_reply(row)


@app.post('/quotes/{checkout_id}/pay')
def pay_quote(checkout_id: str, request: Request):
    """Stripe's payment page for one checkout. Returns {'url'} to send the reader to."""
    row = CHECKOUTS.get(checkout_id)
    if row is None:
        return problem(404, 'no such checkout')
    if row['owner'] and row['owner'] != ACCOUNT(request):
        return problem(404, 'no such checkout')
    if not CHECKOUT_ON():
        return problem(503, 'Paying at checkout is not switched on yet.', reason='payments_off')
    if checkout.expired(row):
        return problem(410, 'This price has expired. Ask for the analysis again.', reason='expired')
    if row['state'] != 'open':
        return checkout_reply(row)
    base = APP_URL.rstrip('/')
    try:
        session = STRIPE_SESSION(
            row['quoted_cents'], checkout_name(row['request']), row['id'],
            success_url=base + '/paid?checkout=' + row['id'],
            cancel_url=base + '/analyze', email=EMAIL(request))
    except payments.PaymentError as error:
        # Stripe's own words stay in the server log: they can name the key's form.
        print('checkout %s: %s' % (row['id'], error), file=sys.stderr, flush=True)
        return problem(502, 'The payment page could not be opened. Try again in a moment.',
                       reason='stripe')
    CHECKOUTS.attach_session(row['id'], session['id'])
    return {'url': session['url'], 'checkout': row['id']}


# The Stripe events that mean a checkout's money has arrived.
# Stripe's payment statuses that mean the checkout is settled: paid, or made free
# by a discount code (D196).
PAID_STATUSES = ('paid', 'no_payment_required')
PAID_EVENTS = ('checkout.session.completed', 'checkout.session.async_payment_succeeded')


@app.post('/stripe/webhook')
async def stripe_webhook(request: Request):
    """Stripe says a checkout was paid: start the analysis it paid for, once.

    The signature is checked before anything else (payments.verify), so no one but
    Stripe can start a paid analysis. Stripe repeats a webhook until it gets a 200,
    and may send one twice; `mark_paid` lets only the first through."""
    payload = await request.body()
    try:
        secret = WEBHOOK_SECRET()
    except KeyError:
        return problem(503, 'the webhook signing secret is not set')
    try:
        event = payments.verify(payload, request.headers.get('stripe-signature'), secret)
    except payments.PaymentError as error:
        return problem(400, str(error))
    if event.get('type') not in PAID_EVENTS:
        return {'received': True}
    session = (event.get('data') or {}).get('object') or {}
    # 'no_payment_required' is a checkout a discount code made free (D196).
    if session.get('payment_status') not in PAID_STATUSES:
        return {'received': True, 'waiting': True}
    checkout_id = (session.get('metadata') or {}).get('checkout_id') or session.get('client_reference_id')
    row = CHECKOUTS.get(checkout_id) if checkout_id else None
    if row is None:
        return problem(404, 'no such checkout')
    # The price before any discount code is what must match the quote; the amount
    # actually paid may be lower, by a code the Society Library made (D196).
    before_codes = session.get('amount_subtotal', session.get('amount_total'))
    if before_codes is not None and int(before_codes) != row['quoted_cents']:
        # Nothing starts. The answer is still 200: an error would only make Stripe
        # repeat this for days. The log line is what a person refunds by hand from.
        print('checkout %s: paid %s cents, quoted %s; not started' % (
            row['id'], before_codes, row['quoted_cents']), file=sys.stderr, flush=True)
        return {'received': True, 'started': False, 'reason': 'amount_mismatch'}
    # A checkout marked paid whose analysis did not start (the server stopped in
    # between) is started on Stripe's next retry, which comes because this route
    # did not answer 200. Starting twice is safe: the store finds the run that
    # already exists for the same text.
    if CHECKOUTS.mark_paid(row['id']) or (row['state'] == 'paid' and not row['run_id']):
        reply = start_prepared(row['request'])
        body = reply.body if isinstance(reply, JSONResponse) else None
        started = json.loads(body) if body else reply
        CHECKOUTS.mark_started(row['id'], started['id'])
    return {'received': True}


def visible(summary, request):
    """A draft is opened only by the account that ran it (D166, D167) and the
    people it shares it with (D175); any other run by whoever holds its address.
    The owner itself is never sent; `yours` says whether the reader is the owner,
    so the app offers sharing and publishing only to them."""
    if summary is None:
        return None
    owner = summary.get('owner')
    reader = ACCOUNT(request)
    if owner and owner != reader:
        email = EMAIL(request)
        if not (email and SHARES.is_shared(summary.get('id'), email)):
            return None
    out = {k: v for k, v in summary.items() if k != 'owner'}
    if owner:
        out['yours'] = owner == reader
    return out


def owned(summary, request):
    """True when the reader may share or publish: the owner of a draft, or anyone
    holding the address of a run with no owner."""
    return summary is not None and (not summary.get('owner') or summary['owner'] == ACCOUNT(request))


@app.get('/analyses/{run_id}')
def read_analysis(run_id: str, request: Request):
    # A draft someone else ran answers as if it did not exist, so its address
    # says nothing.
    summary = visible(current_store().read(run_id), request)
    if summary is None:
        return problem(404, 'no such analysis')
    return summary


def frame(event):
    return 'id: %d\nevent: %s\ndata: %s\n\n' % (
        event['seq'], event['event'], json.dumps(event['data'], ensure_ascii=False))


@app.get('/analyses/{run_id}/events')
def watch_analysis(run_id: str, request: Request):
    run = current_store().live(run_id)
    if run is not None and run.owner and run.owner != ACCOUNT(request):
        return problem(404, 'no such analysis')
    if run is None:
        summary = visible(current_store().read(run_id), request)
        if summary is None:
            return problem(404, 'no such analysis')
        if summary['state'] == live.RUNNING:
            # Stored and still running, but not in this process's memory: it
            # was resumed after a restart, and its log was never kept. There
            # is nothing to replay; the result is read when it finishes.
            return problem(409, 'this analysis is running without a live view; '
                                'read its result when it finishes',
                           state=summary['state'], result='/analyses/%s' % run_id)
        return problem(410, 'this analysis has finished; read its result',
                       state=summary['state'], result='/analyses/%s' % run_id)
    try:
        after = int(request.headers.get('last-event-id') or 0)
    except ValueError:
        after = 0
    try:
        q = run.watch(after)
    except live.Finished:
        # The play-once rule (spec section 2): a finished run has no stream.
        return problem(410, 'this analysis has finished; read its result',
                       state=run.state, result='/analyses/%s' % run.id)

    def stream():
        try:
            while True:
                try:
                    event = q.get(timeout=HEARTBEAT_SECONDS)
                except queue.Empty:
                    yield ': still working\n\n'
                    continue
                if event is live.END:
                    return
                yield frame(event)
        finally:
            run.unwatch(q)

    return StreamingResponse(stream(), media_type='text/event-stream',
                             headers={'Cache-Control': 'no-cache',
                                      'X-Accel-Buffering': 'no'})


class AmendmentRequest(BaseModel):
    # The reader's own fix, optional. It is tried after the source's own fix and
    # before a generated one (roadmap M1 step 7).
    fix: str = ''


# What each refusal from `amend_request.draft` answers over HTTP.
AMEND_REFUSALS = {'no_finding': 404, 'withheld': 409, 'unfinished': 409,
                  'no_text': 409, 'too_long': 413}


@app.post('/analyses/{run_id}/findings/{finding_id:path}/amendments')
def request_amendment(run_id: str, finding_id: str, request: Request,
                      body: AmendmentRequest = None):
    """Draft one amendment on one finding of a finished analysis. One model call at most.

    200 with `state` "drafted" (shown) or "held" (failed a gate, with `reasons`).
    A finding id holds slashes (P04/sec2/a/1), so the path takes them as they are.
    Drafting is not paid for, so the invited list (D193) decides who may, checkout
    or not (D203, reversing D201); once checkout is on, the refusal no longer says
    paying is not built.
    """
    refused = runner_refusal(request)
    if refused is not None:
        if CHECKOUT_ON():
            body = json.loads(refused.body)
            return problem(refused.status_code, AMEND_TESTERS_ONLY, reason=body['reason'])
        return refused
    # From the store, so a finished analysis can be amended after a restart.
    summary = visible(current_store().read(run_id), request)
    if summary is None:
        return problem(404, 'no such analysis')
    if summary.get('state') != live.DONE or not summary.get('result'):
        return problem(409, 'amendments are drafted on a finished analysis',
                       state=summary.get('state'))
    result = summary['result']
    fix = (body.fix if body is not None else '') or ''
    try:
        amend_request.find_finding(result, finding_id)
        if len(fix.strip()) > amend_request.MAX_READER_FIX:
            raise amend_request.NotDraftable(
                'too_long', 'a fix is at most %d characters' % amend_request.MAX_READER_FIX)
        if NEEDS_CREDENTIAL and not keys.is_present('anthropic'):
            return problem(503, 'this server has no model credential')
        drafted = amend_request.draft(result, finding_id, MAKE_MODEL(), reader_fix=fix)
    except amend_request.NotDraftable as refused:
        return problem(AMEND_REFUSALS.get(refused.code, 400), refused.message,
                       reason=refused.code)
    # A signed-in reader's drafted amendment is kept on their account as the
    # server wrote it (M2 step 7, api/saved.py). A held one is not an amendment.
    # `created` (seconds since 1970) names the amendment in the app, so the copy
    # the browser has and the copy kept on the account are the same amendment.
    if isinstance(drafted, dict) and drafted.get('state') == amend_request.DRAFTED:
        drafted = dict(drafted, created=time.time())
        owner = ACCOUNT(request)
        if owner:
            SAVED.add_draft(owner, run_id, finding_id, drafted)
    return drafted


class LibraryConsent(BaseModel):
    consent: bool


@app.post('/analyses/{run_id}/library')
def library_consent(run_id: str, body: LibraryConsent, request: Request):
    """Give, or take back, leave to put this analysis in the example library (D105).

    A draft run by an account is published only by that account (D167). A run
    with no owner, started before accounts, is published by whoever holds its
    address (api/library.py explains why that kept an upload private). Consent is recorded at once; the analysis enters
    the library when both registers exist. Taking it back is refused once the
    analysis has entered: entries are permanent.
    """
    summary = current_store().read(run_id)
    if visible(summary, request) is None:
        return problem(404, 'no such analysis')
    if not owned(summary, request):
        return problem(403, 'only the person who ran this draft can publish it', reason='not_owner')
    got = current_store().consent(run_id, body.consent)
    if got is None:
        return problem(404, 'no such analysis')
    summary, refusal = got
    if refusal:
        return problem(409, refusal, library=summary.get('library'))
    return {'id': run_id, 'library': summary.get('library')}


@app.get('/library')
def list_library():
    """Every analysis in the example library, newest first, then the demo's six examples (D183)."""
    return {'entries': current_store().library_list() + demo_examples.summaries()}


@app.get('/figures')
def read_figures():
    """What the front page counts: index records, weakness patterns, sections of current law."""
    return front_figures.figures()


@app.get('/knowledge')
def read_knowledge():
    """What the Knowledge base page shows, gathered from the tool's own files (D180, D188)."""
    return knowledge_page.content()


@app.get('/library/{entry_id}')
def read_library_entry(entry_id: str):
    """One entry of the library: the finished output in both registers, never a live view."""
    example = demo_examples.read(entry_id)
    if example is not None:
        return example
    entry = current_store().library_read(entry_id)
    if entry is None:
        return problem(404, 'no such entry in the library')
    return entry


# ------------------------------------------------------------------ accounts
# Roadmap M2 step 7 (D167 to D169): a reader signs in with a link emailed to
# them, and stays signed in on that browser. The logic is api/accounts.py.

class SignInRequest(BaseModel):
    email: str = Field(max_length=accounts.MAX_EMAIL + 10)
    # Where to return after signing in: a path on the app, such as /analyze.
    next: str = Field(default='/analyze', max_length=500)


class SignInLink(BaseModel):
    token: str = Field(max_length=200)


@app.post('/account/sign-in', status_code=202)
def sign_in(body: SignInRequest, request: Request):
    """Email a sign-in link. The same answer whether or not the address has an account."""
    client = client_address(request)
    try:
        email = accounts.request_link(ACCOUNTS, body.email, body.next, APP_URL, SEND_MAIL,
                                      client)
    except accounts.Refused as refused:
        return problem(429 if refused.reason == 'too_many_links' else 422, refused.message,
                       reason=refused.reason)
    except mailer.NotSent as failed:
        traceback.print_exc()
        return problem(503, 'The sign-in email could not be sent just now. Try again in a '
                            'few minutes.', reason='not_sent', detail=str(failed))
    return {'sent': True, 'email': email, 'minutes': accounts.LINK_MINUTES}


@app.post('/account/verify')
def verify_link(body: SignInLink, request: Request):
    """Open an emailed link: sign this browser in, and say where to go next."""
    try:
        account, session, next_path = accounts.redeem(ACCOUNTS, body.token)
    except accounts.Refused as refused:
        return problem(400, refused.message, reason=refused.reason)
    reply = JSONResponse({'email': account['email'], 'next': next_path})
    reply.set_cookie(SESSION_COOKIE, session, max_age=accounts.SESSION_DAYS * 86400,
                     httponly=True, samesite='lax', path='/',
                     secure=request.url.scheme == 'https'
                     or os.environ.get('LRT_COOKIE_SECURE') == '1')
    return reply


@app.get('/account')
def who_is_signed_in(request: Request):
    account = signed_in_account(request)
    if account is None:
        return problem(401, 'not signed in', reason='not_signed_in')
    return {'email': account['email']}


@app.post('/account/sign-out')
def sign_out(request: Request):
    accounts.sign_out(ACCOUNTS, session_token(request))
    reply = JSONResponse({'signed_in': False})
    reply.delete_cookie(SESSION_COOKIE, path='/')
    return reply


@app.get('/account/drafts')
def my_drafts(request: Request):
    """The signed-in reader's own analyses, newest first (D169, "My drafts")."""
    owner = ACCOUNT(request)
    if not owner:
        return problem(401, 'not signed in', reason='not_signed_in')
    return {'drafts': current_store().drafts(owner), 'shared': shared_with_reader(request)}


def shared_with_reader(request):
    """Drafts other people shared with this reader (D175), newest share first."""
    email = EMAIL(request)
    if not email:
        return []
    out = []
    for share in SHARES.shared_with(email):
        summary = current_store().read(share['id'])
        if summary is None:
            continue
        out.append({'id': share['id'], 'title': share['title'] or 'Untitled draft',
                    'state': summary.get('state'), 'added': share['added']})
    return out


# ------------------------------------------------------------------- reports
# Roadmap M2 step 10 (D167): a reader can report a problem with any finding, and
# reports go to the project lead. The logic is api/reports.py.

REPORTS = reports.MemoryReports()


# Where reports go: the project lead's answer of December 11, 2026 (D171), with
# the project lead's email address removed the same day (D173). LRT_REPORTS_TO overrides
# it, for tests and other servers.
REPORTS_TO = 'no-reply@societylibrary.com'


def reports_to():
    """The addresses reports are emailed to, and whose accounts may list them."""
    given = os.environ.get('LRT_REPORTS_TO', REPORTS_TO)
    return [a.strip().lower() for a in given.split(',') if a.strip()]


class FindingReport(BaseModel):
    what: str = Field(max_length=reports.MAX_WHAT + 100)
    # A way to reach the reader, if they want one. A signed-in reader's email is known.
    contact: str = Field(default='', max_length=reports.MAX_CONTACT + 10)


@app.post('/analyses/{run_id}/findings/{finding_id:path}/reports', status_code=201)
def report_finding(run_id: str, finding_id: str, body: FindingReport, request: Request):
    """Store a reader's report on one finding, then email it to the project lead."""
    summary = visible(current_store().read(run_id), request)
    if summary is None:
        return problem(404, 'no such analysis')
    if not summary.get('result'):
        return problem(409, 'a finding is reported on a finished analysis',
                       state=summary.get('state'))
    try:
        try:
            amend_request.find_finding(summary['result'], finding_id)
        except amend_request.NotDraftable as missing:
            # A withheld finding is still a finding, and can be reported.
            if missing.code != 'withheld':
                return problem(404, missing.message, reason=missing.code)
        what, contact = reports.clean(body.what, body.contact)
    except reports.Refused as refused:
        return problem(422, refused.message, reason=refused.reason)
    account = signed_in_account(request)
    stored = REPORTS.add(run_id, finding_id, what,
                         account_id=account['id'] if account else None, contact=contact)
    to = reports_to()
    # D172: every report is kept; at most EMAILS_PER_HOUR are emailed in an hour.
    if to and REPORTS.emailed_since(time.time() - 3600) < reports.EMAILS_PER_HOUR:
        subject, text = reports.email(dict(stored, email=account and account['email']),
                                      APP_URL.rstrip('/') + '/analysis/' + run_id,
                                      _finding_title(summary['result'], finding_id))
        try:
            for address in to:
                SEND_MAIL(address, subject, text)
            REPORTS.emailed(stored['id'])
        except mailer.NotSent:
            # Kept all the same; the project lead sees it in the list.
            traceback.print_exc()
    return {'id': stored['id'], 'received': True}


def _finding_title(result, finding_id):
    try:
        found = amend_request.find_finding(result, finding_id)
    except amend_request.NotDraftable:
        return None
    return found.get('title')


@app.get('/reports')
def list_reports(request: Request):
    """Every report, newest first, for the project lead (an account named in LRT_REPORTS_TO)."""
    account = signed_in_account(request)
    if account is None or account['email'].lower() not in reports_to():
        return problem(404, 'not found')
    return {'reports': REPORTS.listing()}


# -------------------------------------------------------- saved amendments
# Roadmap M2 step 7: "Accepted amendments and notes are saved to the user's
# account, not the browser." The logic is api/saved.py.

SAVED = saved.MemorySaved()


class AcceptedAmendments(BaseModel):
    accepted: dict


@app.get('/analyses/{run_id}/saved')
def saved_for_reader(run_id: str, request: Request):
    """The signed-in reader's drafted and accepted amendments on this analysis."""
    owner = ACCOUNT(request)
    if not owner:
        return problem(401, 'not signed in', reason='not_signed_in')
    if visible(current_store().read(run_id), request) is None:
        return problem(404, 'no such analysis')
    return {'drafted': SAVED.drafts(owner, run_id), 'accepted': SAVED.get_accepted(owner, run_id)}


@app.post('/analyses/{run_id}/saved/accepted')
def save_accepted(run_id: str, body: AcceptedAmendments, request: Request):
    """Replace the signed-in reader's accepted amendments on this analysis."""
    owner = ACCOUNT(request)
    if not owner:
        return problem(401, 'not signed in', reason='not_signed_in')
    if visible(current_store().read(run_id), request) is None:
        return problem(404, 'no such analysis')
    try:
        accepted = saved.clean_accepted(body.accepted)
    except saved.Refused as refused:
        return problem(422, refused.message)
    SAVED.set_accepted(owner, run_id, accepted)
    return {'accepted': accepted}


# ------------------------------------------------------------------ sharing
# D175: the owner of a private draft shares it with named people by email and
# can take it back. The logic is api/shares.py.

SHARES = shares.MemoryShares()


class ShareRequest(BaseModel):
    email: str = Field(max_length=320)


def own_draft(run_id, request):
    """(summary, None) for the reader's own private draft, or (None, problem reply)."""
    if not ACCOUNT(request):
        return None, problem(401, 'not signed in', reason='not_signed_in')
    summary = current_store().read(run_id)
    if visible(summary, request) is None:
        return None, problem(404, 'no such analysis')
    if not summary.get('owner'):
        return None, problem(409, 'this analysis is not a private draft, so anyone with its '
                                  'address can already open it', reason='not_private')
    if not owned(summary, request):
        return None, problem(403, 'only the person who ran this draft can share it',
                             reason='not_owner')
    return summary, None


@app.get('/analyses/{run_id}/shares')
def list_shares(run_id: str, request: Request):
    """Who the reader's private draft is shared with."""
    _, refused = own_draft(run_id, request)
    if refused:
        return refused
    return {'shared_with': SHARES.emails(run_id)}


@app.post('/analyses/{run_id}/shares', status_code=201)
def add_share(run_id: str, body: ShareRequest, request: Request):
    """Share the reader's private draft with one email, and tell that person."""
    _, refused = own_draft(run_id, request)
    if refused:
        return refused
    try:
        email = accounts.normalized_email(body.email)
    except accounts.Refused as refused:
        return problem(422, refused.message, reason=refused.reason)
    me = EMAIL(request)
    if email == me:
        return problem(422, 'this is your own draft, so you can already open it',
                       reason='own_email')
    owner = ACCOUNT(request)
    if SHARES.recent_by(owner, time.time() - 3600) >= shares.SHARE_EMAILS_PER_HOUR:
        return problem(429, 'you have shared drafts with many people in the last hour; '
                            'try again later', reason='too_many')
    title = next((d['title'] for d in current_store().drafts(owner) if d['id'] == run_id), None)
    if SHARES.add(run_id, email, owner, title):
        subject, text = shares.notice(me or 'Someone', title,
                                      APP_URL.rstrip('/') + '/analysis/' + run_id)
        try:
            SEND_MAIL(email, subject, text)
            told = True
        except mailer.NotSent:
            told = False
    else:
        told = None
    return {'shared_with': SHARES.emails(run_id), 'told': told}


@app.delete('/analyses/{run_id}/shares/{email}')
def remove_share(run_id: str, email: str, request: Request):
    """Take back one person's access to the reader's private draft, at once."""
    _, refused = own_draft(run_id, request)
    if refused:
        return refused
    SHARES.remove(run_id, (email or '').strip().lower())
    return {'shared_with': SHARES.emails(run_id)}
