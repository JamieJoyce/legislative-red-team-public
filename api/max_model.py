"""Bill analyses on the project lead's Claude Max accounts first, then the API key (D154).

Off by default since D157: the project lead chose the API key for every call,
for more calls at once. Set LRT_MODEL_PATH=max to use this path again.

The project lead, November 27, 2026: "Make every run on Max first." So every
model call of an analysis is offered first to a Claude Max account logged in on
this Mac, and goes to the API key (`anthropic_model.AnthropicModel`) only when
no Max account has headroom or the call fails on the Max path. The model and
effort of each step are unchanged: this decides which account pays, not which
model answers.

How a call runs on Max
----------------------
One `cast exec` process per call, which makes no codecast inbox card. It runs
Claude Code in print mode with:

  --answer-only            no tools and no MCP servers
  --system-prompt          the step's stable prefix, exactly as AnthropicModel
                           puts it in `system`; the tail goes in on stdin as the
                           user message, exactly as AnthropicModel sends it
  --model, --effort        `MODEL_IDS` and `EFFORT` from anthropic_model.py
  --output-format json     the reply, its stop reason and its token counts
  --timeout                CALL_TIMEOUT
  -C                       a scratch folder under the main checkout's var/

and in the environment CLAUDE_CODE_SAFE_MODE=1, which turns off CLAUDE.md,
memory, hooks, skills, plugins and MCP servers, and CLAUDE_CODE_MAX_OUTPUT_TOKENS
set to anthropic_model.MAX_TOKENS so a reply may be as long as on the API and no
longer.

Why not `--bare`. Bare mode reads only an API key: with it, every Max call came
back "Not logged in" (tried November 27, 2026), because bare mode never reads a
Claude subscription login. Safe mode turns off the same customizations and
keeps the login.

What Claude Code still adds, measured November 27, 2026 by capturing the
request it sent: a billing header line, the line "You are a Claude agent, built
on Anthropic's Claude Agent SDK." before the step's system prompt, a note in
the user message giving the account's email address, and a system note naming
the working folder, platform and date. About 430 tokens in all. No Claude Code
system prompt, tool, CLAUDE.md or project file. No setting removes those four;
they are reported to the project lead rather than hidden.

A prompt with no stable prefix
------------------------------
AnthropicModel sends such a prompt with no system block at all. Claude Code
cannot: an empty `--system-prompt` gives back its whole default system prompt,
and a space is refused by the API ("text content blocks must contain
non-whitespace text"). So the system prompt is EMPTY_SYSTEM, a single zero
width space, which is accepted and says nothing.

Which account
-------------
`cast usage --all --json` lists each saved Max account and whether it has
headroom. An account is used only if it can be reached without switching this
machine's login, which would move the lead's running sessions: either it has a
stored one-year sign-in (`cast accounts token <name>`, the same thing
`cast spawn --account` runs on), passed to this one process as
CLAUDE_CODE_OAUTH_TOKEN; or it is the machine's own login. Accounts are tried
most headroom first (Claude's choice, so the lead's busiest account is used
last). A call that hits a usage limit marks that account spent for
SPENT_FOR_SECONDS and is tried on the next; when none is left, the API answers.

What stays on the API
---------------------
A research step (a request with `tools`: web_search and web_fetch) needs the
API's own record of every search and page read, which the gates check each
source against (`anthropic_model.research_from`). `cast exec --answer-only` has
no web tools, and Claude Code's own search tool returns a different record, so
every research request goes to the API. A refusal, an unexpected model, an
empty reply, a timeout or any other failure on Max also goes to the API, which
has the server-side fallback chain the method was measured with.

What is recorded
----------------
Every call's record has the same fields as AnthropicModel's, plus `path`
('max' or 'api') and `account` (the Max account's profile name, or '' on the
API). A Max call costs nothing, so `cost_usd` is 0 and the run's spend stays
true. `list_price_usd` is what the same tokens would have cost on the API, so
the measured cost per call that the quote rests on (`tools/record_usage.py`,
`credits.measured_cost_per_call`) is still the API's price.
"""
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import threading
import time

import anthropic_model as am
import model as model_mod

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
from infra.paths import shared_var  # noqa: E402

# Where each call runs: an empty folder under the main checkout's var/, which
# git ignores and every worktree shares (D123). Its sessions are kept out of
# codecast with `cast sharing unsync`, done once on this Mac on November 27, 2026.
SCRATCH = os.environ.get('LRT_MAX_DIR') or shared_var('max-calls')

# Which path answers. 'max' (the default, D154) tries Max first; 'api' sends
# every call to the API key, for when the lead says to move to the API.
PATH_ENV = 'LRT_MODEL_PATH'

# Claude's choices, November 27, 2026, with their basis:
# - CALL_TIMEOUT: the longest a single call may run. The slowest calls on live
#   runs are strong-model writing and review calls of a few minutes; twenty
#   minutes is far past them, and a call killed here is answered by the API.
# - MAX_CONCURRENCY: Max calls in flight at once. Each is a whole Claude Code
#   process, unlike an API call, so fewer run together than pipeline.concurrency()
#   allows; the rest wait for a free place rather than going to the API.
#   Override with LRT_MAX_CONCURRENCY.
# - SPENT_FOR_SECONDS: how long an account that hit a limit is left alone
#   before it is asked again.
CALL_TIMEOUT_SECONDS = 20 * 60
DEFAULT_MAX_CONCURRENCY = 8
SPENT_FOR_SECONDS = 15 * 60
USAGE_CACHE_SECONDS = 60
# macOS refuses a command line over 1 MB; the longest stable prefix is about
# 165 KB. A prompt over this goes to the API rather than fail to start.
MAX_SYSTEM_BYTES = 800 * 1000

EMPTY_SYSTEM = '​'

CODECAST_HOME = os.environ.get('LRT_CODECAST_HOME') or os.path.join(
    os.path.expanduser('~'), '.codecast')

# What a usage-limit reply says. Claude Code words it several ways.
LIMIT_WORDS = re.compile(r'usage limit|hit your limit|limit reached|limit will reset|'
                         r'out of extra usage', re.IGNORECASE)
LOGIN_WORDS = re.compile(r'not logged in|/login|invalid api key|oauth token|'
                         r'authentication', re.IGNORECASE)


class MaxFailed(Exception):
    """The Max path could not answer this call; `reason` says why."""

    def __init__(self, reason, limit=False, login=False, busy=False):
        Exception.__init__(self, reason)
        self.reason = reason
        self.limit = limit       # this account is spent: leave it alone a while
        self.login = login       # this account cannot sign in: try the next
        self.busy = busy         # refused for load (HTTP 429): try the next


def max_concurrency():
    try:
        want = int(os.environ.get('LRT_MAX_CONCURRENCY', '') or 0)
    except ValueError:
        want = 0
    return want if want > 0 else DEFAULT_MAX_CONCURRENCY


# ---------------------------------------------------------------- accounts

def _read_json(path):
    try:
        with open(path, encoding='utf-8') as handle:
            return json.load(handle)
    except (IOError, OSError, ValueError):
        return None


def _token_env(name):
    """{'CLAUDE_CODE_OAUTH_TOKEN': ...} from a profile's stored sign-in, or None.

    Read at the moment of use and passed to one child process only. Never
    logged, printed or written anywhere.
    """
    path = os.path.join(CODECAST_HOME, 'cc-token-%s.env' % name)
    try:
        with open(path, encoding='utf-8') as handle:
            text = handle.read()
    except (IOError, OSError):
        return None
    for line in text.splitlines():
        line = line.strip()
        if line.startswith('export '):
            line = line[len('export '):]
        if line.startswith('CLAUDE_CODE_OAUTH_TOKEN='):
            parts = shlex.split(line[len('CLAUDE_CODE_OAUTH_TOKEN='):] or "''")
            value = parts[0] if parts else ''
            if value:
                return {'CLAUDE_CODE_OAUTH_TOKEN': value}
    return None


def _machine_login():
    """The profile name this machine's own Claude Code login belongs to, or None."""
    active = _read_json(os.path.join(CODECAST_HOME, 'cc-active.json')) or {}
    profiles = (_read_json(os.path.join(CODECAST_HOME, 'cc-accounts.json')) or {}).get(
        'profiles') or {}
    for name, profile in profiles.items():
        if profile.get('uuid') and profile.get('uuid') == active.get('key'):
            return name
    return None


def run_cast(args, timeout=60, stdin=None, env=None):
    """Run `cast` with these arguments; (exit code, stdout, stderr). Tests replace it."""
    cast = shutil.which('cast') or os.path.join(os.path.expanduser('~'), '.local', 'bin', 'cast')
    done = subprocess.run([cast] + list(args), input=stdin, capture_output=True,
                          text=True, timeout=timeout, env=env)
    return done.returncode, done.stdout, done.stderr


class Accounts(object):
    """The Max accounts a call may use now, most headroom first."""

    def __init__(self):
        self.lock = threading.Lock()
        self.report = None
        self.read_at = 0
        self.spent = {}          # name -> when it hit a limit

    def _usage(self):
        now = time.time()
        if self.report is not None and now - self.read_at < USAGE_CACHE_SECONDS:
            return self.report
        try:
            code, out, _ = run_cast(['usage', '--all', '--json'], timeout=60)
            report = json.loads(out) if code == 0 else []
        except (OSError, ValueError, subprocess.SubprocessError):
            report = []
        self.report = report if isinstance(report, list) else []
        self.read_at = now
        return self.report

    def mark_spent(self, name):
        with self.lock:
            self.spent[name] = time.time()
            self.read_at = 0     # read the windows again before the next call

    def usable(self):
        """[(name, extra environment)] in the order to try them."""
        with self.lock:
            report = self._usage()
            now = time.time()
            machine = _machine_login()
            out = []
            for row in sorted(report, key=lambda r: r.get('worst', 100)):
                name = row.get('name')
                if not name or not row.get('has_room'):
                    continue
                if now - self.spent.get(name, 0) < SPENT_FOR_SECONDS:
                    continue
                token = _token_env(name)
                if token is not None:
                    out.append((name, token))
                elif name == machine:
                    out.append((name, {}))
            return out


ACCOUNTS = Accounts()


# ---------------------------------------------------------------- one call

def child_environment(extra):
    """The environment one cast exec runs in.

    An API key in the environment would make Claude Code bill it instead of
    the Max login, so it is removed. So is everything a surrounding Claude Code
    or codecast session sets, which would make the call that session's worker
    and send its result there (seen November 27, 2026). The profile store
    variable goes too, so the machine's own login is used unless a token is given.
    """
    env = dict((k, v) for k, v in os.environ.items()
               if not k.startswith(('CLAUDE', 'CODECAST', 'ANTHROPIC_')))
    env['CLAUDE_CODE_SAFE_MODE'] = '1'
    env['CLAUDE_CODE_MAX_OUTPUT_TOKENS'] = str(am.MAX_TOKENS)
    env.update(extra or {})
    return env


def command_for(request):
    """(cast arguments, stdin) for one request: the prompt split as on the API."""
    prefix, tail = am.split_for_cache(request.prompt)
    args = ['exec', '--agent', 'claude', '-C', SCRATCH, '--answer-only',
            '--system-prompt', prefix or EMPTY_SYSTEM,
            '--model', am.MODEL_IDS[request.model],
            '--effort', am.EFFORT[request.model],
            '--output-format', 'json',
            '--timeout', '%ds' % CALL_TIMEOUT_SECONDS,
            '-']
    return args, tail


def _parse(out):
    for line in reversed((out or '').strip().splitlines()):
        line = line.strip()
        if line.startswith('{'):
            try:
                return json.loads(line)
            except ValueError:
                continue
    try:
        return json.loads(out)
    except (TypeError, ValueError):
        return None


class _Usage(object):
    """The reply's token counts in the shape `anthropic_model.cost_of` reads."""

    def __init__(self, usage):
        usage = usage or {}
        self.input_tokens = int(usage.get('input_tokens') or 0)
        self.output_tokens = int(usage.get('output_tokens') or 0)
        self.cache_read_input_tokens = int(usage.get('cache_read_input_tokens') or 0)
        self.cache_creation_input_tokens = int(usage.get('cache_creation_input_tokens') or 0)


def _forget_transcript(session_id):
    """Delete the one transcript Claude Code saved for this call, if it did.

    Every print-mode run saves its conversation under ~/.claude/projects/, the
    whole bill prompt included, and cast exec has no way to turn that off. The
    file is this call's own, in the folder named for SCRATCH.
    """
    if not session_id or not re.match(r'^[0-9a-f-]{36}$', session_id):
        return
    folder = re.sub(r'[^A-Za-z0-9]', '-', os.path.abspath(SCRATCH))
    path = os.path.join(os.path.expanduser('~'), '.claude', 'projects', folder,
                        session_id + '.jsonl')
    try:
        os.remove(path)
    except OSError:
        pass


class MaxModel(model_mod.Model):
    """One `cast exec` per request, on the Max accounts with headroom."""

    name = 'max'

    def __init__(self, accounts=None):
        self.accounts = accounts or ACCOUNTS
        self.calls = []
        self.slots = threading.Semaphore(max_concurrency())

    def complete(self, request):
        """The reply text, or MaxFailed saying why Max could not give it."""
        if request.tools:
            raise MaxFailed('research step: the gates need the API research record')
        args, tail = command_for(request)
        system = args[args.index('--system-prompt') + 1]
        if len(system.encode('utf-8')) > MAX_SYSTEM_BYTES:
            raise MaxFailed('system prompt too long for one command line')
        tried = []
        for name, extra in self.accounts.usable():
            try:
                return self._once(request, args, tail, name, extra)
            except MaxFailed as failed:
                tried.append('%s: %s' % (name, failed.reason))
                if failed.limit or failed.login or failed.busy:
                    if failed.limit:
                        self.accounts.mark_spent(name)
                    continue
                raise MaxFailed('; '.join(tried))
        raise MaxFailed('no Max account with headroom' +
                        (' (%s)' % '; '.join(tried) if tried else ''), limit=True)

    def _once(self, request, args, tail, account, extra):
        model_id = am.MODEL_IDS[request.model]
        with self.slots:
            began = time.time()
            try:
                code, out, err = run_cast(args, timeout=CALL_TIMEOUT_SECONDS + 60,
                                          stdin=tail, env=child_environment(extra))
            except subprocess.TimeoutExpired:
                raise MaxFailed('timed out after %d seconds' % CALL_TIMEOUT_SECONDS)
            except OSError as problem:
                raise MaxFailed('cast could not start: %s' % problem)
            seconds = round(time.time() - began, 2)
        reply = _parse(out)
        if not isinstance(reply, dict):
            words = ((err or '') + ' ' + (out or '')).strip()[:300]
            raise MaxFailed('no JSON reply (exit %s): %s' % (code, words),
                            limit=bool(LIMIT_WORDS.search(words)),
                            login=bool(LOGIN_WORDS.search(words)))
        _forget_transcript(reply.get('session_id'))
        text = reply.get('result') or ''
        if reply.get('is_error') or code != 0:
            said = '%s %s' % (text, reply.get('api_error_status') or '')
            raise MaxFailed('error (exit %s): %s' % (code, text[:300]),
                            limit=bool(LIMIT_WORDS.search(said)),
                            login=bool(LOGIN_WORDS.search(said)),
                            busy=reply.get('api_error_status') == 429)
        used = sorted((reply.get('modelUsage') or {}).keys())
        if used and used != [model_id]:
            raise MaxFailed('answered by %s, not %s' % (', '.join(used), model_id))
        if reply.get('stop_reason') == 'refusal':
            raise MaxFailed('the model declined')
        if not text.strip():
            raise MaxFailed('empty reply, stop reason %s' % reply.get('stop_reason'))
        usage = _Usage(reply.get('usage'))
        self.calls.append({
            'step': request.step, 'unit': request.unit, 'model': model_id,
            'path': 'max', 'account': account,
            'seconds': seconds, 'began': round(began, 3),
            'cost_usd': 0,
            'list_price_usd': am.cost_of(usage, model_id),
            'stop_reason': reply.get('stop_reason'),
            'input_tokens': usage.input_tokens,
            'output_tokens': usage.output_tokens,
            'cache_read_tokens': usage.cache_read_input_tokens,
            'cache_write_tokens': usage.cache_creation_input_tokens,
            'web_search_requests': 0, 'web_fetch_requests': 0,
            'web_search_cost_usd': 0})
        return text

    def spent(self):
        return 0


class MaxFirstModel(model_mod.Model):
    """Max when it can answer, the API key when it cannot (D154)."""

    name = 'max-first'

    def __init__(self, max_model=None, api_model=None):
        self.max = max_model or MaxModel()
        self.api = api_model or am.AnthropicModel()

    def complete(self, request):
        try:
            return self.max.complete(request)
        except MaxFailed as failed:
            return self.api.complete(request, record={'max_declined': failed.reason})

    @property
    def calls(self):
        return sorted(self.max.calls + self.api.calls, key=lambda c: c.get('began') or 0)

    def spent(self):
        return round(self.max.spent() + self.api.spent(), 6)


def default_model():
    """What the server and the live-run tool use: the API key (D157), or Max
    first when LRT_MODEL_PATH=max (D154)."""
    if os.environ.get(PATH_ENV, 'api').strip().lower() == 'max':
        return MaxFirstModel()
    return am.AnthropicModel()
