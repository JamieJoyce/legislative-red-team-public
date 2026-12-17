#!/usr/bin/env python3
"""Check 1 of pass 5: every quote in a topic file is in the stored authority.

  python3 knowledge-index/tools/check_law.py            check every topic
  python3 knowledge-index/tools/check_law.py <topic-id>  check one

A topic says what today's rule is, cites the authority that sets it, and quotes
the passages that support each sentence of the rule. This script is the part
that cannot be argued with: it finds each quote in the stored text or it does
not. `knowledge-index/tools/authority.py` stores that text.

The one judgment call in here, and its risk
-------------------------------------------
Text extracted from a PDF carries the typesetter's kerning as spaces, so the
Court's own sentence can come out as "Un like the word may". A literal
comparison would then fail on a quote that is genuinely present, which would
block true statements and teach whoever is writing topics to paraphrase until
the check passes. So whitespace is removed from both sides before comparing,
and nothing else is changed: no case folding, no punctuation stripping, no
letter substitution.

That is not free. Squeezing whitespace makes "may be" and "maybe" the same
string, so a quote could in principle match text that does not contain it. Two
things hold that down: the comparison is case sensitive and keeps every
punctuation mark, and a quote under MIN_QUOTE characters is refused outright,
because a short quote is both easy to match by accident and too thin to support
a statement of law anyway.
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
IDX = os.path.dirname(HERE)
ROOT = os.path.dirname(IDX)
TOPICS = os.path.join(IDX, 'current-law', 'topics')

sys.path.insert(0, HERE)
import authority  # noqa: E402

# Below this, a quote is refused rather than checked.
MIN_QUOTE = 40

STATUSES = ('current', 'superseded', 'unreviewed')
TOPIC_STATES = ('checked', 'needs_work')


def squeeze(text):
    """The comparison form: whitespace gone, everything else untouched."""
    return re.sub(r'\s+', '', text or '')


def check_topic(topic):
    """Problems with one topic. Empty list means every quote was found."""
    problems = []
    for field in ('topic_id', 'question', 'state'):
        if not (topic.get(field) or '').strip():
            problems.append('%s is missing' % field)
    if topic.get('state') not in TOPIC_STATES:
        problems.append('state is %r, not one of %s'
                        % (topic.get('state'), ', '.join(TOPIC_STATES)))

    if topic.get('state') == 'needs_work':
        if not (topic.get('why_it_needs_work') or '').strip():
            problems.append('a topic that needs work must say why')
        if topic.get('rule'):
            problems.append('a topic that needs work states no rule, because nothing '
                            'has been verified against an authority')
        if topic.get('assigns_status') != 'unreviewed':
            problems.append('a topic that needs work leaves its statements unreviewed, '
                            'so they cannot be shown as law')
        return problems

    if not (topic.get('rule') or '').strip():
        problems.append('a checked topic states the rule')
    for field in ('citation', 'authority_short_name', 'retrieved_at'):
        if not (topic.get(field) or '').strip():
            problems.append('%s is missing' % field)

    text = authority.stored_text(topic.get('authority_short_name') or '')
    if text is None:
        problems.append('the authority text for %r is not stored, so no quote can be '
                        'checked' % topic.get('authority_short_name'))
        return problems

    haystack = squeeze(text)
    supports = topic.get('supports') or []
    if not supports:
        problems.append('no passage is quoted, so the rule rests on nothing')
    for entry in supports:
        quote = entry.get('quote') or ''
        if len(quote.strip()) < MIN_QUOTE:
            problems.append('a quote of %d characters is too short to check or to rely '
                            'on: %r' % (len(quote.strip()), quote[:50]))
            continue
        if not (entry.get('supports_sentence') or '').strip():
            problems.append('a quote does not say which sentence of the rule it supports')
        if squeeze(quote) not in haystack:
            problems.append('this quote is not in the stored authority: %r' % quote[:70])
    return problems


def topics():
    if not os.path.isdir(TOPICS):
        return []
    out = []
    for name in sorted(os.listdir(TOPICS)):
        if name.endswith('.json'):
            with open(os.path.join(TOPICS, name), encoding='utf-8') as handle:
                out.append(json.load(handle))
    return out


def main():
    wanted = sys.argv[1] if len(sys.argv) > 1 else None
    found = [t for t in topics() if not wanted or t.get('topic_id') == wanted]
    if not found:
        print('no topic to check' if not wanted else 'no topic called %r' % wanted)
        sys.exit(1)
    bad = 0
    for topic in found:
        problems = check_topic(topic)
        state = topic.get('state')
        if problems:
            bad += 1
            print('FAIL  %s (%s)' % (topic.get('topic_id'), state))
            for problem in problems:
                print('        %s' % problem)
        else:
            print('ok    %s (%s)' % (topic.get('topic_id'), state))
    print()
    print('%d topic(s), %d with problems' % (len(found), bad))
    sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main()
