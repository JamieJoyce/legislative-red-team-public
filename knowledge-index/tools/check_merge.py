#!/usr/bin/env python3
"""Check one merge output against its task (pass 4 of docs/m0-merge-plan.md).

  python3 knowledge-index/tools/check_merge.py <tasks.json> <merged.jsonl>

Dashes are refused only in the `note` field, which is the agent's own prose. Every other field
here is copied from a record, and statutory drafting uses em dashes freely; refusing them would
force a quote to be altered, and source texts are never edited.

The plan's check for this pass is three things, and they are the first three here: every added item
names a record that is actually linked to that pattern, every quote in `sources` appears word for
word in that record, and no original field of the pattern changed. The quote check is the one that
matters most, because a finding the tool shows a user will cite it.

Prints the counts and one line per problem, and exits non-zero if there are any.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))

KEYS = ['pattern_id', 'sources', 'cases', 'added_cues', 'added_checks', 'fixes', 'tradeoffs',
        'law', 'findings', 'drafting_notes', 'rejected_standard_links', 'level', 'duplicate_of',
        'note']
LISTS = ['sources', 'cases', 'added_cues', 'added_checks', 'fixes', 'tradeoffs', 'law',
         'findings', 'drafting_notes', 'rejected_standard_links', 'duplicate_of']
DASHES = (chr(0x2014), chr(0x2013))

# A quote is shown to a user as the source speaking. A record's `statement` is usually the
# source's own sentence, but 444 of the index's 13,670 records open theirs by reporting what the
# source said ("The source says ...", "Quoting the D.C. Circuit ..."), and those words are the
# index reader's, not the source's. A pass 4 agent found that the brief permits quoting them and
# that nothing stopped it; no merger in wave 1 did, so this refuses the shape before one does.
REPORTING = ('the source ', 'the author ', 'quoting ', 'the record ', 'the index ',
             'per the source', 'according to the source')


def patterns_of(tasks):
    """Every pattern in the task file, in order."""
    out = []
    for task in tasks['tasks']:
        for item in task['patterns']:
            out.append(item)
    return out


def haystack(record):
    """Everything a checked string may be taken from, as one string per place.

    The dividing line is the source against the reader: a string taken from the reader's fields
    would be presented as the source's words, and that is what this refuses. So the places are
    the record's own statement, its failure mode, each of its quotes and transcriptions, and its
    fix.

    `source.fix` and `source.cues` were missing until November 17, 2026, and the omission
    contradicted the merger's brief, which defines a drafting note's `fix` as "the repair the
    source itself states" and its cues as "in the source's own words". Five of wave 1's eighteen
    pass 4 outputs failed on it, from five agents that had each done exactly what the brief said:
    every refused string was its record's own `source.fix` or `source.cues` entry, character for
    character. The pilot never hit it because its drafting notes carried no fix. Adding the two
    fields makes the check agree with the brief; neither loosens the rule, because the index
    keeps `source.cues` apart from `reader.cues` for exactly this reason, and a source's own
    repair and its own cue words are the source's own words.
    """
    src = record.get('source', {})
    places = [src.get('statement') or '', src.get('failure_mode') or '', src.get('fix') or '']
    places.extend(src.get('quotes') or [])
    places.extend(src.get('cues') or [])
    places.extend(src.get('pdf_transcriptions') or [])
    return [p for p in places if p]


def reader_haystack(record):
    """Where a string the merger marks as the reader's own may be taken from.

    Only `added_cues` uses this, and only for a cue whose `whose` is `reader`. The index's reader
    wrote those words, the merger marks them as the reader's, and nothing presents them as the
    source speaking, so the rule that governs a quote does not apply. The source places are
    included as well, because a reader cue sometimes quotes the source's own wording, and 8 of
    wave 1's 178 reader cues did.
    """
    reader = record.get('reader', {})
    places = list(haystack(record))
    for field in ('cues', 'fix', 'note'):
        value = reader.get(field)
        if isinstance(value, str):
            places.append(value)
        elif isinstance(value, list):
            places.extend(x for x in value if isinstance(x, str))
    for field in ('questions',):
        value = reader.get(field)
        if isinstance(value, list):
            places.extend(x for x in value if isinstance(x, str))
    return [p for p in places if p]


def check(tasks, lines):
    errors = []
    items = patterns_of(tasks)
    if len(lines) != len(items):
        errors.append('%d entries for %d patterns: every pattern gets exactly one'
                      % (len(lines), len(items)))

    for i, line in enumerate(lines):
        item = items[i] if i < len(items) else None
        pid = item['pattern']['id'] if item else '?'

        def bad(message, i=i, pid=pid):
            errors.append('entry %d (%s): %s' % (i + 1, pid, message))

        try:
            v = json.loads(line)
        except Exception as exc:
            bad('not valid JSON: %s' % exc)
            continue
        if not isinstance(v, dict):
            bad('not an object')
            continue
        if sorted(v) != sorted(KEYS):
            bad('keys differ: missing %s extra %s'
                % (sorted(set(KEYS) - set(v)), sorted(set(v) - set(KEYS))))
            continue
        if item is None:
            continue
        if v['pattern_id'] != pid:
            bad('out of order: got %s' % v['pattern_id'])
            continue

        linked = {l['record_id']: l for l in item['links']}
        standard = {l['record_id']: l for l in item['standard_links']}
        known = set(linked) | set(standard)

        if v['level'] not in ('text', 'bigger_picture', 'around_the_text'):
            bad('bad level %r' % v['level'])
        for key in LISTS:
            if not isinstance(v[key], list):
                bad('%s must be a list' % key)
        if not isinstance(v['note'], str):
            bad('note must be a string')
        # Dashes are refused in the fields that are the agent's own prose, and nowhere else.
        # A copied field may carry a dash freely, because statutory and reporter style use them
        # and repository rule 6 forbids editing a source's words, a quote of one included.
        #
        # `note` was the only field checked until November 17, 2026, because the merger brief
        # says a dash is banned in "anything you write yourself, which means `note` and nothing
        # else". A `Merge process blind` agent reported that this is simply untrue: a check, a
        # tradeoff, a case, a finding and a cue's question are all composed by the merger. Two
        # fields are added here, the two no agent reported as ever holding copied text. A case
        # and a finding are left out on purpose: agents copy reporter citations into them, and
        # three cases in wave 1 copied one with an en dash, so a ban there would force the
        # alteration rule 4 forbids. The brief's own sentence is still wrong and is owed a
        # correction before wave 2 runs; it is not corrected here, because wave 1's agents read
        # it as it stands and the wave has to stay reproducible.
        #
        # This is the only dash guard these two fields have. tools/lint_text.py reads no .jsonl
        # file at all, because .jsonl is not in its EXT list, so nothing else would have caught
        # a dash the merger wrote. Two agents predicted the opposite, that the lint would trip
        # on a copied citation; it cannot, for a reason neither of them had any way to see.
        for dash in DASHES:
            if dash in (v['note'] or ''):
                bad('note contains a dash character')
        for key, field in (('added_checks', 'check'), ('tradeoffs', 'tradeoff')):
            for n, entry in enumerate(v[key] if isinstance(v[key], list) else []):
                if isinstance(entry, dict):
                    for dash in DASHES:
                        if dash in (entry.get(field) or ''):
                            bad('%s[%d].%s contains a dash character' % (key, n, field))

        # 1. every added item names a record linked to this pattern
        for key in LISTS:
            for n, entry in enumerate(v[key] if isinstance(v[key], list) else []):
                if not isinstance(entry, dict) or 'record_id' not in entry:
                    bad('%s[%d] has no record_id' % (key, n))
                    continue
                if entry['record_id'] not in known:
                    bad('%s[%d] names %s, which is not linked to this pattern'
                        % (key, n, entry['record_id']))

        # 2. one source line per link, in order, with an exact quote
        got = [s.get('record_id') for s in v['sources'] if isinstance(s, dict)]
        want = [l['record_id'] for l in item['links']]
        if got != want:
            bad('sources must list every linked record once, in order: got %s want %s'
                % (got, want))
        for s in v['sources']:
            if not isinstance(s, dict) or s.get('record_id') not in linked:
                continue
            rec = linked[s['record_id']]['record']
            quote = s.get('quote') or ''
            if not quote.strip():
                bad('%s has an empty quote' % s['record_id'])
            elif not any(quote in place for place in haystack(rec)):
                bad("%s: the quote is not in the record word for word" % s['record_id'])
            quote = (s.get('quote') or '').strip().lower()
            if any(quote.startswith(w) for w in REPORTING):
                bad('%s: the quote opens by reporting what the source said, so those words are '
                    'the index reader and not the source' % s['record_id'])
            if s.get('source') and s['source'] != rec.get('source_id'):
                bad('%s: source is %r, the record says %r'
                    % (s['record_id'], s['source'], rec.get('source_id')))

        # 2b. the other two fields that must be the source's own words are checked the same way.
        # All three pass 4 runs already wrote these verbatim, so this enforces what they did
        # rather than asking for it.
        for key, field in (('drafting_notes', 'rule'), ('drafting_notes', 'fix'),
                           ('law', 'rule_as_stated')):
            for entry in v[key]:
                if not isinstance(entry, dict):
                    continue
                link = linked.get(entry.get('record_id')) or standard.get(entry.get('record_id'))
                if link is None:
                    continue
                text = entry.get(field) or ''
                if text.strip() and not any(text in place for place in haystack(link['record'])):
                    bad('%s: %s.%s is not in the record word for word'
                        % (entry['record_id'], key, field))
        # A drafting note's own cues and law statements are the source's words too.
        for entry in v['drafting_notes']:
            if not isinstance(entry, dict):
                continue
            link = standard.get(entry.get('record_id'))
            if link is None:
                continue
            for cue in entry.get('cues') or []:
                if cue.strip() and not any(cue in place for place in haystack(link['record'])):
                    bad('%s: a drafting note cue is not in the record word for word'
                        % entry['record_id'])
            for st in entry.get('law') or []:
                text = (st or {}).get('rule_as_stated') or ''
                if text.strip() and not any(text in place for place in haystack(link['record'])):
                    bad('%s: a drafting note law statement is not in the record word for word'
                        % entry['record_id'])

        # 3. a drafting note per standard link the merger did not reject, and only from a
        # standard link. Pass 2 does not judge standard links, so pass 4 is the first and only
        # reader to see the rule and the pattern together. Until November 16, 2026 this rule
        # demanded a note for every standard link without exception, which left a merger that
        # judged one wrong nowhere to put that judgment. It may now reject one with a reason,
        # and the rejection is held to the same standard as the note it replaces.
        rejected = []
        for r in v['rejected_standard_links']:
            if not isinstance(r, dict) or sorted(r) != ['record_id', 'why']:
                bad('a rejected standard link needs exactly record_id and why')
                continue
            if not str(r['why']).strip():
                bad('%s: a rejected standard link needs a reason' % r['record_id'])
            if r['record_id'] not in standard:
                bad('%s: rejected as a standard link, but it is not one of this pattern s'
                    % r['record_id'])
            rejected.append(r['record_id'])
        if len(set(rejected)) != len(rejected):
            bad('a standard link is rejected twice')
        notes = [d.get('record_id') for d in v['drafting_notes'] if isinstance(d, dict)]
        want = [s for s in standard if s not in rejected]
        if sorted(notes) != sorted(want):
            bad('drafting_notes must cover every standard link the merger did not reject, and '
                'nothing else: got %s want %s' % (sorted(notes), sorted(want)))

        # 4. a cue surfaces only when its link was a cue link, and is its record's own words
        #
        # The brief says the script "checks every cue", which eleven of wave 1's eighteen pass 4
        # agents reported as ambiguous: every cue anywhere, or only the cues inside a drafting
        # note? Only the drafting note's were checked. Every one of wave 1's 360 added cues is
        # verbatim anyway, 174 source cues in the source's fields and 178 reader cues in the
        # reader's, so enforcing the strict reading costs nothing and settles the sentence.
        # A cue is the field most likely to be tidied while being shortened, which is the drift
        # two agents asked for this to close.
        for c in v['added_cues']:
            if not isinstance(c, dict):
                continue
            link = linked.get(c.get('record_id'))
            cue = (c.get('cue') or '').strip()
            if cue and link:
                where = (reader_haystack if c.get('whose') == 'reader' else haystack)
                if not any(cue in place for place in where(link['record'])):
                    bad('%s: added cue is not in that record word for word: %r'
                        % (c.get('record_id'), cue[:60]))
            kind = linked.get(c.get('record_id'), {}).get('kind')
            if c.get('surfaces') and kind != 'cue':
                bad('%s: a cue surfaces only when pass 1 made it a cue link' % c.get('record_id'))
            if c.get('surfaces') and not (c.get('question') or '').strip():
                bad('%s: a surfacing cue needs the question to show with it' % c.get('record_id'))
            if not c.get('surfaces') and (c.get('question') or '').strip():
                bad('%s: only a surfacing cue carries a question' % c.get('record_id'))

        # 5. a fix the source gave comes before a fix a reader proposed
        whose = [f.get('whose') for f in v['fixes'] if isinstance(f, dict)]
        if 'source' in whose and 'reader' in whose:
            if whose.index('reader') < len(whose) - 1 - whose[::-1].index('source'):
                bad("a fix the source gives comes before a fix a reader proposed")

        # 6. a duplicate names two records that are both linked here
        for d in v['duplicate_of']:
            if not isinstance(d, dict):
                continue
            if d.get('of') not in known:
                bad('duplicate_of names %r, which is not linked to this pattern' % d.get('of'))
            if d.get('of') == d.get('record_id'):
                bad('a record cannot be a duplicate of itself')

        # 7. the pattern's own fields are untouched
        for field in item['pattern']:
            if field in v:
                bad('%s is a field of the pattern itself and is never rewritten here' % field)
    return errors


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    with open(sys.argv[1], encoding='utf-8') as handle:
        tasks = json.load(handle)
    with open(sys.argv[2], encoding='utf-8') as handle:
        lines = [l for l in handle.read().split('\n') if l.strip()]
    errors = check(tasks, lines)
    items = patterns_of(tasks)
    print('%d patterns, %d links, %d standard links, %d problems'
          % (len(items), sum(len(i['links']) for i in items),
             sum(len(i['standard_links']) for i in items), len(errors)))
    for e in errors:
        print('  ' + e)
    sys.exit(1 if errors else 0)


if __name__ == '__main__':
    main()
