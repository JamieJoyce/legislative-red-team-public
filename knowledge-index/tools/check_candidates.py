#!/usr/bin/env python3
"""Check a pass 3 proposal set against its task (docs/m0-merge-plan.md, pass 3).

  python3 knowledge-index/tools/check_candidates.py <task.json> <candidate-patterns.json> [summary.md]

The plan's own check for this pass is that every novel record is in exactly one proposal, which is
the first thing enforced here: a record in no proposal is a record the library loses, and a record
in two is a record counted twice. The rest holds the shape pass 4 and the project lead will read.

Prints the counts and one line per problem, and exits non-zero if there are any.
"""
import json
import re
import sys


DETECT = {'word', 'structure', 'absence', 'external', 'process'}
ORIGIN = {'new from the sources', 'inferred, not yet supported by a source'}
ROLES = {'technique', 'statement_of_law', 'finding', 'other'}
DASHES = (chr(0x2014), chr(0x2013))
ID = re.compile(r'^[a-z0-9]+(-[a-z0-9]+)*$')


def check(task, out, summary=None):
    errors = []
    pool = [r['record_id'] for r in task['records']]
    known_patterns = {p['id'] for p in task['existing_patterns']}
    # A pattern the worked examples propose is not in the library yet, and a record may
    # still belong to it rather than to a near duplicate.
    addable = known_patterns | {p['id'] for p in task.get('already_proposed', [])}
    groups = set(task['existing_groups'])
    new_group_ids = {g['id'] for g in out.get('new_groups', [])}
    proposed_ids = []

    seen = {}
    for i, p in enumerate(out.get('proposals', [])):
        def bad(message, i=i):
            errors.append('proposal %d: %s' % (i + 1, message))

        kind = p.get('kind')
        for rid in p.get('record_ids', []):
            if rid not in pool:
                bad('names %s, which is not in the pool' % rid)
            seen.setdefault(rid, []).append(i + 1)
        # A record whose second mechanism this proposal covers. It belongs to another proposal's
        # record_ids, so it does not count for the exactly-one rule.
        for rid in p.get('also_supports', []) or []:
            if rid not in pool:
                bad('also_supports names %s, which is not in the pool' % rid)
            if rid in p.get('record_ids', []):
                bad('also_supports repeats %s, which this proposal already claims' % rid)
        if not str(p.get('why', '')).strip():
            bad('every proposal needs a reason')

        if kind == 'new_pattern':
            pat = p.get('pattern')
            if not isinstance(pat, dict):
                bad('a new pattern needs a pattern object')
                continue
            proposed_ids.append(pat.get('id'))
            if not ID.match(str(pat.get('id', ''))):
                bad('bad pattern id %r' % pat.get('id'))
            if pat.get('id') in addable:
                bad('%s already exists or is already proposed; add to it instead' % pat.get('id'))
            if pat.get('group') not in groups | new_group_ids:
                bad('group %r is not one of the library groups and not proposed' % pat.get('group'))
            if pat.get('detect') not in DETECT:
                bad('bad detect %r' % pat.get('detect'))
            if pat.get('origin') not in ORIGIN:
                bad('bad origin %r' % pat.get('origin'))
            for key in ('plain', 'check'):
                if not str(pat.get(key, '')).strip():
                    bad('a new pattern needs %s' % key)
            traced = pat.get('traced') or {}
            for key in ('plain', 'check'):
                if not traced.get(key):
                    bad('%s must name the record it came from' % key)
            # An element that is filled is traced; one that is empty is not. A pattern with a cue
            # or a fix nothing supports would put words in a source's mouth.
            for key in ('cues', 'fix'):
                filled = bool(pat.get(key))
                if filled and not traced.get(key):
                    bad('%s is filled but traced to no record' % key)
                if not filled and traced.get(key):
                    bad('%s is empty but traced to a record' % key)
            for key, ids in traced.items():
                for rid in ids or []:
                    if rid not in p.get('record_ids', []):
                        bad('%s traces to %s, which is not in this proposal' % (key, rid))
        elif kind == 'add_to_existing':
            if p.get('pattern_id') not in addable:
                bad('pattern_id %r is not in the library and not already proposed'
                    % p.get('pattern_id'))
            if not str(p.get('adds', '')).strip():
                bad('an addition must say what it adds')
        elif kind == 'no_pattern':
            if p.get('role') not in ROLES:
                bad('bad role %r' % p.get('role'))
        else:
            bad('bad kind %r' % kind)

    missing = [r for r in pool if r not in seen]
    doubled = {r: w for r, w in seen.items() if len(w) > 1}
    if missing:
        errors.append('records in no proposal, which the library would lose: %s' % missing)
    for rid, where in sorted(doubled.items()):
        errors.append('%s is in proposals %s; it must be in exactly one'
                      % (rid, ', '.join(str(w) for w in where)))

    for g in out.get('new_groups', []):
        if not ID.match(str(g.get('id', ''))):
            errors.append('bad new group id %r' % g.get('id'))
        if g.get('id') in groups:
            errors.append('%s is already a library group' % g.get('id'))
        for pid in g.get('pattern_ids', []):
            if pid not in proposed_ids:
                errors.append('group %s names %s, which is not proposed here' % (g.get('id'), pid))

    blob = json.dumps(out, ensure_ascii=False)
    if summary is not None:
        blob += summary
    for dash in DASHES:
        if dash in blob:
            errors.append('contains a dash character')

    # The summary is what the project lead actually reads, so it is checked like anything else.
    # A blind pass 3 run reported that a one line placeholder passed, which it did.
    if summary is not None:
        if not summary.strip():
            errors.append('the summary for the project lead is empty')
        else:
            low = summary.lower()
            for p in out.get('proposals', []):
                if p.get('kind') == 'new_pattern':
                    name = str((p.get('pattern') or {}).get('name', ''))
                    pid = str((p.get('pattern') or {}).get('id', ''))
                    if name and name.lower() not in low and pid.lower() not in low:
                        errors.append('the summary does not mention the proposed pattern %r'
                                      % (name or pid))
            for rid in pool:
                if rid.lower() in low:
                    errors.append('the summary quotes the record id %s, which means nothing to '
                                  'someone who has not seen the records' % rid)
            if len(summary.split()) < 12 * max(1, len(out.get('proposals', []))):
                errors.append('the summary is too short to describe %d proposals'
                              % len(out.get('proposals', [])))
    return errors


def main():
    if len(sys.argv) not in (3, 4):
        sys.exit(__doc__)
    with open(sys.argv[1], encoding='utf-8') as handle:
        task = json.load(handle)
    with open(sys.argv[2], encoding='utf-8') as handle:
        out = json.load(handle)
    summary = None
    if len(sys.argv) == 4:
        with open(sys.argv[3], encoding='utf-8') as handle:
            summary = handle.read()
    errors = check(task, out, summary)
    kinds = {}
    for p in out.get('proposals', []):
        kinds[p.get('kind')] = kinds.get(p.get('kind'), 0) + 1
    print('%d records, %d proposals %s, %d new groups, %d problems'
          % (len(task['records']), len(out.get('proposals', [])), kinds,
             len(out.get('new_groups', [])), len(errors)))
    for e in errors:
        print('  ' + e)
    sys.exit(1 if errors else 0)


if __name__ == '__main__':
    main()
