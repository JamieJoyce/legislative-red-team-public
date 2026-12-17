"""The real model, behind the seam `api/model.py` defines. D62 authorized the key.

Written November 17, 2026 against the bundled Claude API reference rather than
from memory, which mattered: the default model is `claude-opus-5-5`, thinking is
always on and cannot be disabled, depth is set with `output_config.effort` whose
default on this model is `medium`, and a policy decline arrives as HTTP 200 with
`stop_reason: "refusal"` rather than as an error.

Why this file imports the official SDK and the rest of `api/` does not
---------------------------------------------------------------------
Everything else here is standard library only, because `tools/check.py` runs
with nothing installed and that is what lets continuous integration work on a
bare machine. That constraint is about the checks, not about the server. So the
SDK is imported inside `complete`, not at module scope: the test suite imports
this file, exercises the prompt splitting and the model mapping, and never needs
`anthropic` installed. Only a real call does.

The deployed server needs `anthropic` and Python 3.10 or later, which the 1.x SDK
requires. The Mac this repository is developed on has 3.9.6, so the server is
the one thing in this project that does not run locally.

Where the caching comes from
----------------------------
`api/pipeline.py` composes every prompt as a stable prefix, then
`CACHE_BOUNDARY`, then the part that varies by unit. That is not a coincidence:
it was built in D53 for exactly this. The prefix goes in `system` with
`cache_control`, and the tail goes in the user message, so a forty section bill
pays for the library once instead of forty times. A test asserts the split
happens and that the prefix is what goes in the cached block.

What a refusal does here
------------------------
A safety classifier can decline a request, and a tool that reads legislation
about crime, weapons or surveillance will meet that. Two things follow. Server
side fallbacks are on, so the API re-runs the request on another model inside
the same call rather than returning nothing. And if the whole chain declines,
this raises `ModelUnavailable` rather than returning empty text, because
`api/pipeline.py` treats a missing reply as a recorded failure and empty text as
a step that found nothing wrong.
"""
import json
import os
import threading
import time

import credits
import model as model_mod

# Current ids, from the bundled reference rather than recalled. Do not append a
# date suffix: these strings are complete.
MODEL_IDS = {
    model_mod.STRONG: 'claude-opus-5-5',
    model_mod.SMALL: 'claude-haiku-5-5',
}

# Depth per model. `medium` is the default on Claude Opus 5.5, so the strong
# model's level is set explicitly rather than inherited: findings and adversarial
# review are the work this tool exists to do.
EFFORT = {
    model_mod.STRONG: 'high',
    model_mod.SMALL: 'low',
}

# Prices per million tokens, for the cost record M1 step 11 requires.
PRICE_PER_MTOK = {
    'claude-opus-5-5': {'input': 4.00, 'output': 20.00, 'cache_read': 0.20},
    'claude-haiku-5-5': {'input': 0.10, 'output': 0.50, 'cache_read': 0.01},
}

# The most a reply may use, thinking included. 16,000 was too little twice on the
# second real run of the Epstein Files Act (D131): the stakeholder step, which
# searches and reads pages, ran out mid-research, and the writing step ran out
# thinking. A limit costs nothing unless it is used, so it is set high: 32,000
# for every call, 64,000 for a call that searches the web, whose page reads and
# reasoning between searches count against it.
MAX_TOKENS = 32000
MAX_TOKENS_RESEARCH = 64000
FALLBACK_BETA = 'server-side-fallback-2026-07-01'

# The server-side research tools (roadmap M1 substep 6.8), by the provider
# neutral names `api/model.py` gives them. Written November 18, 2026 from the
# provider's tool pages, read that day:
# platform.claude.com/docs/en/agents-and-tools/tool-use/web-search-tool and
# .../web-fetch-tool. The 20260209 versions are the newest the installed SDK
# (anthropic 2.10.0) and Claude Opus 5.5 both accept with the parameters used.
#
# `allowed_callers: ['direct']` turns off "dynamic filtering", in which the
# model writes code that trims a page before it reads it. That is a saving the
# tool cannot take: a statement of law must rest on an authority read in full,
# and a page filtered by code first was not. Direct calls also put every result
# block in the reply, which is what lets the gates check an answer's sources.
SERVER_TOOL_TYPES = {
    model_mod.WEB_SEARCH: 'web_search_20260209',
    model_mod.WEB_FETCH: 'web_fetch_20260209',
}

# A long research turn can come back `pause_turn`: the server stopped its own
# loop and the request is sent again to let it finish. Five resumptions is the
# bound the provider's guidance suggests; the per-call search limit still holds
# across them, because a resumed request continues the same turn.
MAX_CONTINUATIONS = 5


def server_tools(request):
    """The API tool definitions for a request, or [] when it sends none."""
    out = []
    for name in model_mod.TOOLS:
        spec = (request.tools or {}).get(name)
        if spec is None:
            continue
        tool = {'type': SERVER_TOOL_TYPES[name], 'name': name,
                'allowed_callers': ['direct']}
        if spec.get('max_uses') is not None:
            tool['max_uses'] = int(spec['max_uses'])
        if spec.get('allowed_domains'):
            tool['allowed_domains'] = list(spec['allowed_domains'])
        out.append(tool)
    return out


def _field(obj, name, default=None):
    if isinstance(obj, dict):
        return obj.get(name, default)
    return getattr(obj, name, default)


def research_from(blocks, usage=None):
    """What a reply looked up, from its content blocks, as `model.Reply` holds it.

    Every search and every fetch is recorded, the failed ones with their error
    code, because an answer that cites a page the fetch could not read must be
    refused, not quietly accepted. A fetched PDF arrives as base64 data, whose
    text this tool cannot read with the standard library, so its text is left
    empty: no passage can be found in it, and an answer resting on it is not
    shown as checked.
    """
    asked = {}
    for block in blocks:
        if _field(block, 'type') == 'server_tool_use':
            asked[_field(block, 'id')] = (_field(block, 'name'),
                                          dict(_field(block, 'input') or {}))
    searches, fetches = [], []
    for block in blocks:
        kind = _field(block, 'type')
        if kind not in ('web_search_tool_result', 'web_fetch_tool_result'):
            continue
        _, given = asked.get(_field(block, 'tool_use_id'), (None, {}))
        content = _field(block, 'content')
        if kind == 'web_search_tool_result':
            entry = {'query': given.get('query') or '', 'results': [], 'error': ''}
            if isinstance(content, (list, tuple)):
                for result in content:
                    entry['results'].append({'url': _field(result, 'url') or '',
                                             'title': _field(result, 'title') or '',
                                             'page_age': _field(result, 'page_age') or ''})
            else:
                entry['error'] = _field(content, 'error_code') or 'unknown'
            searches.append(entry)
            continue
        entry = {'url': given.get('url') or '', 'requested_url': given.get('url') or '',
                 'title': '', 'retrieved_at': '', 'media_type': '', 'text': '', 'error': ''}
        if _field(content, 'type') == 'web_fetch_result':
            document = _field(content, 'content') or {}
            source = _field(document, 'source') or {}
            entry['url'] = _field(content, 'url') or entry['url']
            entry['title'] = _field(document, 'title') or ''
            entry['retrieved_at'] = _field(content, 'retrieved_at') or ''
            entry['media_type'] = _field(source, 'media_type') or ''
            if _field(source, 'type') == 'text':
                entry['text'] = _field(source, 'data') or ''
        else:
            entry['error'] = _field(content, 'error_code') or 'unknown'
        fetches.append(entry)
    used = _field(usage, 'server_tool_use') if usage is not None else None
    counts = {'web_search_requests': int(_field(used, 'web_search_requests', 0) or 0),
              'web_fetch_requests': int(_field(used, 'web_fetch_requests', 0) or 0)}
    return {'searches': searches, 'fetches': fetches, 'counts': counts}


def reply_text(blocks):
    """The reply's own text: what follows the last research result.

    A research turn interleaves text with searches ("I will look up ..."), and
    only what comes after the last result is the answer. Citations split that
    answer into several text blocks, which are joined back together.
    """
    last = -1
    for at, block in enumerate(blocks):
        if _field(block, 'type') in ('web_search_tool_result', 'web_fetch_tool_result'):
            last = at
    parts = [_field(b, 'text') for b in blocks[last + 1:]
             if _field(b, 'type') == 'text' and _field(b, 'text')]
    if not ''.join(parts).strip():
        parts = [_field(b, 'text') for b in blocks
                 if _field(b, 'type') == 'text' and _field(b, 'text')]
    return ''.join(parts)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KEY_FILE = os.path.join(ROOT, '.lrt-api-key')


# Where the SDK itself looks for credentials, in its own order: the environment
# variable, then an auth token, then a profile saved by `ant auth login` under
# this directory. So a key file is one way to be authenticated and not the only
# one, which is what the Console's "Your own machine" option sets up.
ANT_PROFILE_DIR = os.path.join(os.path.expanduser('~'), '.config', 'anthropic')
# Where `ant auth login` puts the token. Checked rather than the directory:
# `ant auth status` reports those paths before anything is written, and a logout
# can leave the directory in place with empty subdirectories, so "the directory
# exists and is not empty" would start saying yes when the answer is no.
ANT_CREDENTIALS_DIR = os.path.join(ANT_PROFILE_DIR, 'credentials')


def _has_ant_profile():
    if not os.path.isdir(ANT_CREDENTIALS_DIR):
        return False
    for name in os.listdir(ANT_CREDENTIALS_DIR):
        path = os.path.join(ANT_CREDENTIALS_DIR, name)
        if name.endswith('.json') and os.path.isfile(path) and os.path.getsize(path) > 2:
            return True
    return False


def credential_source():
    """Which credential the SDK will use, by name. Never the value.

    Returns one of 'environment', 'key_file', 'ant_profile' or None. Claude
    never reads, prints or types a key (`infra/README.md`), so this says where
    one is, not what it is.
    """
    if os.environ.get('ANTHROPIC_API_KEY') or os.environ.get('ANTHROPIC_AUTH_TOKEN'):
        return 'environment'
    if os.path.exists(KEY_FILE) and os.path.getsize(KEY_FILE) > 0:
        return 'key_file'
    if _has_ant_profile():
        return 'ant_profile'
    return None


def key_is_present():
    """Whether the SDK will find a credential of any kind."""
    return credential_source() is not None


def _load_key_into_environment():
    """Put a key file where the SDK looks, and otherwise leave it alone.

    This used to raise whenever the key file was missing, which would have
    refused a machine signed in with `ant auth login` even though the SDK
    resolves that profile perfectly well on its own. A key file is one source
    among several, so the only thing worth refusing is having none of them.
    """
    if os.environ.get('ANTHROPIC_API_KEY') or os.environ.get('ANTHROPIC_AUTH_TOKEN'):
        return
    if os.path.exists(KEY_FILE) and os.path.getsize(KEY_FILE) > 0:
        with open(KEY_FILE, encoding='utf-8') as handle:
            os.environ['ANTHROPIC_API_KEY'] = handle.read().strip()
        return
    if _has_ant_profile():
        return                   # the SDK will find the profile itself
    raise model_mod.ModelUnavailable(
        'no credential. Either sign in on this machine with `ant auth login`, or set '
        'ANTHROPIC_API_KEY, or put a key in %s, which the project lead creates and which '
        'is never committed.' % KEY_FILE)


def split_for_cache(prompt):
    """(stable prefix, variable tail) from a prompt built by api/pipeline.py.

    The prefix is identical for every unit of a step and for every measure, so it
    is what the cache keys on. A prompt with no boundary is all tail, which is
    correct rather than an error: it just will not cache.
    """
    import pipeline
    marker = pipeline.CACHE_BOUNDARY
    if marker not in prompt:
        return '', prompt
    head, tail = prompt.split(marker, 1)
    return head.strip(), tail.strip()


def searches_of(usage):
    """How many web searches a reply was billed for. Fetches are not billed."""
    used = _field(usage, 'server_tool_use') if usage is not None else None
    return int(_field(used, 'web_search_requests', 0) or 0)


def cost_of(usage, model_id):
    """What one reply cost, in dollars, from the API's own counts.

    Tokens at the model's price, and each web search at
    `credits.WEB_SEARCH_USD_PER_SEARCH`, which is charged on top of the tokens.
    """
    price = PRICE_PER_MTOK.get(model_id)
    if price is None or usage is None:
        return None
    read = getattr(usage, 'cache_read_input_tokens', 0) or 0
    fresh = (getattr(usage, 'input_tokens', 0) or 0)
    written = getattr(usage, 'cache_creation_input_tokens', 0) or 0
    out = getattr(usage, 'output_tokens', 0) or 0
    return round(((fresh + written) * price['input']
                  + read * price['cache_read']
                  + out * price['output']) / 1000000.0
                 + credits.cost_of_searches(searches_of(usage)), 6)


# One client for the whole process (D138). The SDK keeps the sign-in token in a
# cache that belongs to the client, and that cache lets only one caller renew
# an expired token while the others wait for it. A new client per call gave
# every call its own cache, so when the token expired with many calls in
# flight, each sent its own renewal; the sign-in server accepts a renewal
# token once, so the first renewal succeeded and the rest were refused
# ("invalid_grant"). That failed the EFTA run of November 20, 2026 at its first
# two calls. The SDK's clients are safe to share across threads.
_CLIENT = None
_CLIENT_LOCK = threading.Lock()


def shared_client():
    """The process's one SDK client, made on first use."""
    global _CLIENT
    import anthropic
    with _CLIENT_LOCK:
        # Kept with the class it was made from, so a test that stands in its
        # own SDK gets a client of that SDK rather than an earlier one's.
        if _CLIENT is None or type(_CLIENT) is not anthropic.Anthropic:
            _load_key_into_environment()
            _CLIENT = anthropic.Anthropic()
        return _CLIENT


class AnthropicModel(model_mod.Model):
    """One call per request, with the library cached and refusals handled."""

    name = 'anthropic'

    def __init__(self, max_tokens=MAX_TOKENS):
        self.max_tokens = max_tokens
        self.calls = []          # one record per reply, for the cost report

    def complete(self, request, record=None):
        """The reply. `record` adds fields to this call's cost record: the
        Max-first client (`api/max_model.py`, D154) says there why Max did not
        answer."""
        import anthropic         # imported here so the test suite needs no SDK
        client = shared_client()

        model_id = MODEL_IDS[request.model]
        prefix, tail = split_for_cache(request.prompt)

        system = []
        if prefix:
            system.append({'type': 'text', 'text': prefix,
                           'cache_control': {'type': 'ephemeral'}})

        began = time.time()
        tools = server_tools(request)
        messages = [{'role': 'user', 'content': tail}]
        blocks, usages = [], []

        # Streamed because max_tokens is large: the SDKs require streaming at
        # these sizes so a long reply does not hit an HTTP timeout. A research
        # turn the server paused is sent again with what it has so far, and
        # continues where it stopped (MAX_CONTINUATIONS).
        for _ in range(1 + MAX_CONTINUATIONS):
            extra = {'tools': tools} if tools else {}
            with client.beta.messages.stream(
                    model=model_id,
                    max_tokens=max(self.max_tokens, MAX_TOKENS_RESEARCH) if tools
                    else self.max_tokens,
                    system=system or anthropic.NOT_GIVEN,
                    output_config={'effort': EFFORT[request.model]},
                    betas=[FALLBACK_BETA],
                    fallbacks='default',
                    messages=messages,
                    **extra) as stream:
                reply = stream.get_final_message()
            blocks.extend(reply.content)
            usages.append(reply.usage)
            if reply.stop_reason != 'pause_turn':
                break
            messages = messages + [{'role': 'assistant', 'content': reply.content}]

        usage = reply.usage
        cost = round(sum(cost_of(u, model_id) or 0 for u in usages), 6)
        searched = sum(searches_of(u) for u in usages)
        research = research_from(blocks, usage) if tools else None
        if research is not None:
            research['counts'] = {
                'web_search_requests': searched,
                'web_fetch_requests': sum(int(_field(_field(u, 'server_tool_use'),
                                                     'web_fetch_requests', 0) or 0)
                                          for u in usages)}
        self.calls.append(dict({'step': request.step, 'unit': request.unit,
                           'model': model_id,
                           # Which path answered (D154): the API key, never a
                           # Max account, so `account` is empty.
                           'path': 'api', 'account': '',
                           # How long the call took. The GRANITE run of
                           # November 17, 2026 took 246 seconds and nothing
                           # recorded where any of it went, so the answer had
                           # to be inferred from output lengths (D101).
                           'seconds': round(time.time() - began, 2),
                           # When it started, so a run's calls can be laid out
                           # on one clock and its slowest path read off (D132).
                           'began': round(began, 3),
                           'cost_usd': cost,
                           # The API's price for these tokens. On this path it
                           # is what was paid; on the Max path (D154) it is what
                           # the call would have cost, which the quote rests on.
                           'list_price_usd': cost,
                           'stop_reason': reply.stop_reason,
                           # M1 step 11's measurement. Kept per call because the
                           # output length is the number the cost estimate rests
                           # on and it has only ever been a guess.
                           'input_tokens': sum(getattr(u, 'input_tokens', 0) or 0
                                               for u in usages),
                           'output_tokens': sum(getattr(u, 'output_tokens', 0) or 0
                                                for u in usages),
                           'cache_read_tokens':
                               sum(getattr(u, 'cache_read_input_tokens', 0) or 0
                                   for u in usages),
                           'cache_write_tokens':
                               sum(getattr(u, 'cache_creation_input_tokens', 0) or 0
                                   for u in usages),
                           # M1 substep 6.8. Searches are billed per search on
                           # top of the tokens (credits.WEB_SEARCH_USD_PER_SEARCH);
                           # fetches cost only the tokens of what they read.
                           'web_search_requests': searched,
                           'web_fetch_requests': (research or {}).get(
                               'counts', {}).get('web_fetch_requests', 0),
                           'web_search_cost_usd': round(
                               credits.cost_of_searches(searched), 6)}, **(record or {})))

        # Checked before the content is read, because a decline is HTTP 200.
        if reply.stop_reason == 'refusal':
            details = getattr(reply, 'stop_details', None)
            raise model_mod.ModelUnavailable(
                'the model declined step %s unit %r (category %s). The fallback chain '
                'declined too. This is recorded rather than returned as an empty reply, '
                'because an empty reply reads downstream as a step that found nothing.'
                % (request.step, request.unit,
                   getattr(details, 'category', None) if details else None))

        text = reply_text(blocks)
        if not text.strip():
            # Seen in practice: a reply whose content is a thinking block and no
            # text block, intermittently, on calls that are not near max_tokens.
            # Returning '' made the pipeline record `unparsed_reply`, which
            # blames the model's formatting for a reply that never arrived, and
            # loses both the work and the money with a misleading reason.
            raise model_mod.ModelUnavailable(
                'step %s unit %r returned no text. stop_reason %s, blocks %s, %d output '
                'tokens. The call was billed and produced nothing usable.'
                % (request.step, request.unit, reply.stop_reason,
                   [getattr(b, 'type', None) for b in reply.content],
                   getattr(reply.usage, 'output_tokens', 0) or 0))
        if research is not None:
            return model_mod.Reply(text, research)
        return text

    def spent(self):
        """Total dollars across this run, for M1 step 11's per-analysis budget."""
        return round(sum(c['cost_usd'] or 0 for c in self.calls), 6)
