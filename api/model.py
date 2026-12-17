"""The one place a model call happens, and the stubs that stand in for it.

M1 step 6 needs eleven pipeline steps, and only one line of each is a model
call: read the records routed to this step, build a prompt, send it, parse the
reply into the schema, write it, checkpoint. Everything but the send is
ordinary code that can be written and tested now. This module is the seam.

No API key exists yet (decision D32, November 14, 2026: no key until the full
tool is ready to run). So the implementations here make no network call at all.
`RecordedModel` replays replies captured earlier, and `StubModel` returns a
fixed reply for tests about structure rather than content. A real client is one
more class with the same `complete` method, added when there is a key.

Why the seam is worth having even once a key exists
---------------------------------------------------
The evaluation suite scores the pipeline. If a run's replies come from a live
model, two runs of one measure differ, and the suite measures the weather as
well as the prompt. Replaying recorded replies makes the rest of the pipeline
deterministic, so a change in score belongs to the thing that changed. It is
also what lets a test assert that section review fans out per section without
paying for forty model calls to find out.

A request is identified by its content, not by when it was made
---------------------------------------------------------------
`Request.key()` hashes the step, the unit, the model name and the full prompt.
A recorded reply is stored under that key, so replay is exact and a prompt that
changes by one character misses rather than quietly returning the old reply.
That miss is a loud error, not an empty string: a pipeline that carries on with
nothing is how a run produces an analysis with no findings and no failure.
"""
import hashlib
import json
import os

# What a step asks for. `model` is a name, not a client: which model runs a step
# is M1 step 6's choice (strong models for findings and review, smaller ones for
# classification, extraction and style), and it belongs in the request so the
# recorded reply is tied to the model that produced it.
STRONG = 'strong'
SMALL = 'small'
MODELS = (STRONG, SMALL)


# The server-side research tools a step may be given (roadmap M1 substep 6.8).
# Named here without any provider's wording, so the seam stays provider neutral:
# `anthropic_model.py` turns each into the API's own tool definition. Every one
# carries a per-call limit, `max_uses`, because a tool with no limit is a call
# whose cost nobody can state in advance.
WEB_SEARCH = 'web_search'
WEB_FETCH = 'web_fetch'
TOOLS = (WEB_SEARCH, WEB_FETCH)


class Request(object):
    """One model call, identified by its content.

    `tools` is None for every step except the ones that research outside the
    measure, and for those it is {tool name: {'max_uses': n}}. It is part of
    the key only when it is given, so every reply recorded before research
    existed keeps the key it was recorded under.
    """

    def __init__(self, step, unit, model, prompt, tools=None):
        self.step = step
        self.unit = unit or ''
        self.model = model
        self.prompt = prompt
        self.tools = dict(tools) if tools else None

    def key(self):
        digest = hashlib.sha256()
        parts = [self.step, self.unit, self.model, self.prompt]
        if self.tools:
            parts.append(json.dumps(self.tools, sort_keys=True))
        for part in parts:
            digest.update(part.encode('utf-8'))
            digest.update(b'\x00')
        return digest.hexdigest()

    def __repr__(self):
        return 'Request(%s, %r, %s)' % (self.step, self.unit, self.model)


class Reply(str):
    """A reply's text, with what the model looked up on the way to it.

    A step given research tools needs more back than its text: the gates check
    each source an answer names against what the search actually returned and
    what was actually read in full, so that record has to travel with the
    reply. A plain `str` is still a valid reply from any model, and `research_of`
    reads it as having looked nothing up.

    `research` is a plain dict that can be stored as JSON:

        searches   [{query, results: [{url, title, page_age}], error}]
        fetches    [{url, requested_url, title, retrieved_at, media_type, text, error}]
                   `text` is the whole document as the provider returned it,
                   or '' for a PDF, whose text this tool cannot read yet
        counts     {web_search_requests, web_fetch_requests}, as billed
    """

    def __new__(cls, text, research=None):
        made = str.__new__(cls, text)
        made.research = research
        return made


def research_of(reply):
    """What a reply looked up, or None when it looked nothing up."""
    return getattr(reply, 'research', None)


class ModelUnavailable(Exception):
    """Raised instead of returning nothing.

    A pipeline that treats a missing reply as an empty one produces an analysis
    with no findings and no error, which is the worst of the available
    outcomes: it looks like a clean bill.
    """


class Model(object):
    """The interface every implementation has. One method, and no state."""

    name = 'abstract'

    def complete(self, request):
        raise NotImplementedError


class StubModel(Model):
    """Returns the same reply for every request. For tests about shape.

    It counts what it was asked, so a test can assert that section review made
    one call per section without a real model and without a recorded corpus.
    """

    name = 'stub'

    def __init__(self, reply='{}'):
        self.reply = reply
        self.requests = []

    def complete(self, request):
        self.requests.append(request)
        return self.reply

    def calls_for(self, step):
        return [r for r in self.requests if r.step == step]


class RecordedModel(Model):
    """Replays replies captured earlier, keyed by the request's content.

    A miss raises. Recording is a separate job from replaying, so this class
    never writes: a corpus is built by a tool that runs against a real model,
    and this reads it.
    """

    name = 'recorded'

    def __init__(self, replies=None, path=None):
        self.replies = dict(replies or {})
        self.misses = []
        if path:
            with open(path, encoding='utf-8') as handle:
                self.replies.update(json.load(handle))

    def complete(self, request):
        key = request.key()
        if key not in self.replies:
            self.misses.append(request)
            raise ModelUnavailable(
                'no recorded reply for step %s unit %r on the %s model. The prompt has '
                'changed, or this call was never recorded. Record it rather than letting '
                'the run continue with nothing.' % (request.step, request.unit, request.model))
        return self.replies[key]


def load_recorded(folder, name):
    """A recorded corpus from `folder/name.json`, or an empty one if absent."""
    path = os.path.join(folder, name + '.json')
    if not os.path.exists(path):
        return RecordedModel()
    return RecordedModel(path=path)
