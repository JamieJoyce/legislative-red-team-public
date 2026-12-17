#!/usr/bin/env python3
"""Check one resolver output against its task (pass 2 of docs/m0-merge-plan.md).

  python3 knowledge-index/tools/check_verdicts.py <tasks.json> <verdicts.jsonl>

Prints the number of links and one line per problem, and exits non-zero if there are any.
The plan's own check for pass 2 is that every tagged match has a verdict, which is the first
thing this enforces. The rest holds the shape the merge build will read.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))

KEYS = ['record_id', 'pattern_id', 'verdict', 'why', 'mechanism', 'cue_instead', 'also', 'note']
DASHES = (chr(0x2014), chr(0x2013))


def links_of(tasks):
    """Every link in the task file, in order.

    (record_id, pattern_id, kind, group, settled). `settled` is true for a cue link the project
    lead has already decided, which pass 2 confirms as given rather than re-judging.
    """
    out = []
    for task in tasks['tasks']:
        for item in task['patterns']:
            for link in item['links']:
                out.append((link['record_id'], item['pattern']['id'], link['kind'],
                            task['group'], bool(link.get('settled'))))
    return out


def pattern_ids_of(tasks):
    return {item['pattern']['id'] for task in tasks['tasks'] for item in task['patterns']}


def check(tasks, lines):
    errors = []
    want = links_of(tasks)
    known = pattern_ids_of(tasks)
    if len(lines) != len(want):
        errors.append('%d verdicts for %d links: every link gets exactly one'
                      % (len(lines), len(want)))
    for i, line in enumerate(lines):
        expect = want[i] if i < len(want) else None
        label = '%s/%s' % (expect[0], expect[1]) if expect else 'line %d' % (i + 1)

        def bad(message):
            errors.append('line %d (%s): %s' % (i + 1, label, message))

        for dash in DASHES:
            if dash in line:
                bad('contains a dash character')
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
        if expect and (v['record_id'], v['pattern_id']) != (expect[0], expect[1]):
            bad('out of order: got %s/%s' % (v['record_id'], v['pattern_id']))
            continue
        kind = expect[2] if expect else None
        # A settled cue link carries a decision the agent cannot see. Rejecting one would
        # overturn it silently, so the checker refuses the rejection instead.
        if expect and expect[4] and v['verdict'] != 'confirmed':
            bad('this cue link is settled, so it is confirmed as given and not re-judged')
        if v['verdict'] not in ('confirmed', 'rejected'):
            bad('bad verdict %r' % v['verdict'])
        for key in ('why', 'mechanism', 'cue_instead', 'note'):
            if not isinstance(v[key], str):
                bad('%s must be a string' % key)
        if not isinstance(v['also'], list) or len(v['also']) > 2:
            bad('also must be a list of at most two')
        else:
            for a in v['also']:
                if not isinstance(a, dict) or sorted(a) != ['id', 'why']:
                    bad('bad also entry')
                elif a['id'] not in known:
                    bad('also names %r, which is not a pattern in this task' % a['id'])
                elif a['id'] == v['pattern_id']:
                    bad('also repeats the pattern being judged')
                elif not str(a['why']).strip():
                    bad('also without a reason')
        if not str(v['why']).strip():
            bad('every verdict needs a reason')

        rejected = v['verdict'] == 'rejected'
        # A rejection sends the record to the novel pool, and the mechanism phrase is what
        # carries it there, so a rejected evidence link without one loses the record.
        if kind == 'evidence':
            if rejected and not v['mechanism'].strip():
                bad('a rejected evidence link needs a mechanism phrase')
            # A confirmed link may carry the record's other, uncovered failure, so that half
            # is not lost. Two pass 2 agents reported that the first shape dropped it silently.
            if not rejected and v['mechanism'].strip() and not v['note'].strip():
                bad('a mechanism on a confirmed link needs a note saying it is the other half')
            if v['cue_instead'].strip():
                bad('cue_instead is only for a cue link')
        elif kind == 'cue':
            if v['mechanism'].strip():
                bad('a cue describes no mechanism, so it has none to record')
            if rejected and not v['cue_instead'].strip():
                bad('a rejected cue link must say where the cue belongs instead')
            if not rejected and v['cue_instead'].strip():
                bad('cue_instead is only for a rejected cue link')
            elif rejected and v['cue_instead'] not in known | {'other-group', 'whole-bill'}:
                bad('cue_instead %r is not a pattern in this task, other-group or whole-bill'
                    % v['cue_instead'])
        if len(v['mechanism'].split()) > 12:
            bad('mechanism phrase is longer than 12 words')
        if v['mechanism'] and v['mechanism'] != v['mechanism'].lower():
            bad('mechanism phrase must be lower case')
    return errors


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    with open(sys.argv[1], encoding='utf-8') as handle:
        tasks = json.load(handle)
    with open(sys.argv[2], encoding='utf-8') as handle:
        lines = [l for l in handle.read().split('\n') if l.strip()]
    errors = check(tasks, lines)
    print('%d links, %d problems' % (len(links_of(tasks)), len(errors)))
    for e in errors:
        print('  ' + e)
    sys.exit(1 if errors else 0)


if __name__ == '__main__':
    main()
