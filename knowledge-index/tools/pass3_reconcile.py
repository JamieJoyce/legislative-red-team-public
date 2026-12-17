#!/usr/bin/env python3
"""Stage C of pass 3: one reader over every bucket's proposals.

  python3 knowledge-index/tools/pass3_reconcile.py gather <bucket-dir> [out]
                                   every bucket's proposals in one task, with no records
  python3 knowledge-index/tools/pass3_reconcile.py apply <bucket-dir> <decisions.json> [out]
                                   the reconciled candidate list, and a check that nothing was
                                   lost on the way

Stage B runs the clusterer once per bucket, so two buckets can propose the same pattern from
different records and neither agent can see the other. A proposal is short, so every proposal in
the wave fits in one context even though the records never would. That is what restores a single
view over everything at the level where duplication between buckets survives
(docs/m0-merge-plan.md, pass 3, substep 1a).

A proposal is addressed as `<bucket name>/<index>`, counting from 1 in the order the bucket's
agent wrote them.
"""
import itertools
import json
import os
import sys

HERE_ = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE_)
import pass3_task  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
OUT = os.path.join(ROOT, 'build', 'merge', 'pass3')


def read_buckets(bucket_dir):
    """{bucket name: that bucket's clusterer output}, in folder order."""
    out = {}
    for name in sorted(os.listdir(bucket_dir)):
        path = os.path.join(bucket_dir, name, 'candidate-patterns.json')
        if os.path.exists(path):
            with open(path, encoding='utf-8') as handle:
                out[name] = json.load(handle)
    if not out:
        sys.exit('no bucket in %s holds a candidate-patterns.json' % bucket_dir)
    return out


def addressed(buckets):
    """Every proposal with its address, flattened."""
    out = []
    for bucket, result in buckets.items():
        for i, p in enumerate(result['proposals'], 1):
            out.append(('%s/%d' % (bucket, i), bucket, p))
    return out


STOP = set('a an the of to in on or and that which with for by is are be as it its no not from '
           'any one two where when what who whose this these those at into than then so can could '
           'law bill rule act text provision records record pattern'.split())


def words(p):
    import re
    source = [p['pattern']['name'], p['pattern']['plain']] if p.get('pattern') else []
    source += list(p['mechanisms'])
    return {w for w in re.findall(r'[a-z]+', ' '.join(source).lower())
            if w not in STOP and len(w) > 3}


def may_be_near_duplicates(task, limit=30):
    """A weak text hint, offered as a place to start reading and nothing more.

    Two stronger ideas were tried on wave 1 and both failed to discriminate, which is recorded
    here so nobody builds on them again. Using the second partition, flagging proposal pairs
    whose records the other reader grouped together, flagged 1,331 of about 18,000 cross-bucket
    pairs even when every record of both proposals fell in one shared bucket, because that
    reader's buckets hold about 58 records each. Word overlap is sparse in the other direction:
    on wave 1 only two pairs of 204 new-pattern proposals scored above 0.15, because the agents
    named the same ideas differently.

    So the reconciler reads every proposal, which is what this stage is for. This list only says
    which pairs share the most wording.
    """
    import itertools
    new_ones = [p for p in task['proposals'] if p['kind'] == 'new_pattern' and p.get('pattern')]
    bag = {p['address']: words(p) for p in new_ones}
    scored = []
    for a, b in itertools.combinations(new_ones, 2):
        if a['bucket'] == b['bucket']:
            continue
        x, y = bag[a['address']], bag[b['address']]
        if x and y:
            scored.append((len(x & y) / len(x | y), a, b))
    scored.sort(key=lambda s: -s[0])
    return [{'proposals': [a['address'], b['address']],
             'names': [a['pattern']['name'], b['pattern']['name']],
             'shared_words': round(score, 2)}
            for score, a, b in scored[:limit]]


def gather(bucket_dir, out_dir=None):
    """The reconciler's task: proposals only, never records.

    A proposal carries its pattern entry, the mechanism phrases behind it and the ids of the
    records it rests on. The ids travel so the reconciler can see that two proposals rest on
    different records, which is the usual sign that they are the same pattern found twice.
    """
    buckets = read_buckets(bucket_dir)
    groups, short = pass3_task.library()
    task = {'existing_groups': groups,
            'existing_patterns': short,
            'why': ('Every proposal from every bucket of this wave, with no records. Two buckets '
                    'could not see each other, so the same pattern can appear twice under two '
                    'names. The 331 patterns already in the library are here too, because a '
                    'proposal can duplicate one of those as easily as it can duplicate another '
                    'proposal, and this is the last step that sees all of them at once.'),
            'buckets': [{'name': n,
                         'new_groups': buckets[n].get('new_groups', []),
                         'proposal_count': len(buckets[n]['proposals'])} for n in buckets],
            'proposals': [{'address': a, 'bucket': b, 'kind': p['kind'],
                           'record_ids': p['record_ids'], 'mechanisms': p['mechanisms'],
                           'why': p['why'],
                           # The pattern is trimmed to what deciding "are these one pattern"
                           # needs. The traced ids, cues, fix and origin stay in the bucket
                           # files, which is where pass 4 reads them.
                           'pattern': ({k: p['pattern'][k]
                                        for k in ('id', 'name', 'group', 'detect', 'plain',
                                                  'check')
                                        if k in p['pattern']} if p.get('pattern') else None),
                           # An add_to_existing proposal names its library pattern in
                           # `pattern_id` and says what it adds in `adds`. An earlier version of
                           # this function looked for a key named `add_to`, which no clusterer
                           # writes, so all 69 such proposals reached the reconciler saying
                           # nothing about where they were going. A reconciler found it.
                           'pattern_id': p.get('pattern_id'),
                           'adds': p.get('adds'),
                           'also_supports': p.get('also_supports')}
                          for a, b, p in addressed(buckets)]}
    task['may_be_near_duplicates'] = may_be_near_duplicates(task)
    task['why_that_list'] = (
        'The thirty pairs of proposed patterns from different buckets that share the most '
        'wording. It is a place to start reading and not a finding: two proposals can be one '
        'pattern under quite different words, and two that share wording can be different '
        'failures. Every proposal is in this file and all of them need reading.')
    out_dir = out_dir or os.path.join(OUT, 'reconcile')
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, 'proposals.json')
    with open(path, 'w', encoding='utf-8') as handle:
        json.dump(task, handle, ensure_ascii=False, indent=1)
    return task, path


def check_decisions(decisions, task):
    """Refused rather than applied quietly: a reconciliation that loses a proposal or a record
    would lose a candidate pattern, which is the one thing this stage must not do."""
    problems = []
    known = {p['address'] for p in task['proposals']}
    records = {r for p in task['proposals'] for r in p['record_ids']}
    kept_addresses = list(decisions.get('kept', []))
    merged_away, survivors, seen = [], [], []
    for m in decisions['merges']:
        survivors.append(m['keep'])
        merged_away += list(m['with'])
        seen += [m['keep']] + list(m['with'])
        if not str(m.get('why', '')).strip():
            problems.append('merge %s has no reason' % m.get('keep'))
    # A merge's survivor listed in `kept` as well is unambiguous and loses nothing, so it is
    # accepted and counted once. Two reconcilers read the accounting rule two ways and one wrote
    # it this way; refusing a whole reconciliation over it would be brittle about something that
    # cannot be misread. Everything genuinely ambiguous is still refused below: a proposal merged
    # into two patterns, a proposal both merged away and kept, a proposal in neither.
    seen += [a for a in kept_addresses if a not in survivors]
    twice = sorted({a for a in seen if seen.count(a) > 1})
    if twice:
        problems.append('proposals named more than once: %s' % twice[:10])
    both = sorted(set(merged_away) & set(kept_addresses))
    if both:
        problems.append('proposals both merged away and kept: %s' % both[:10])
    unknown = sorted(set(seen) - known)
    if unknown:
        problems.append('proposals that do not exist: %s' % unknown[:10])
    missing = sorted(known - set(seen))
    if missing:
        problems.append('%d proposals neither kept nor merged: %s' % (len(missing), missing[:10]))
    placed = {r for s in decisions.get('splits', []) for part in s['parts'] for r in part['record_ids']}
    for s in decisions.get('splits', []):
        if s['address'] not in known:
            problems.append('split names a proposal that does not exist: %s' % s['address'])
        else:
            own = {r for p in task['proposals'] if p['address'] == s['address']
                   for r in p['record_ids']}
            lost = sorted(own - {r for part in s['parts'] for r in part['record_ids']})
            if lost:
                problems.append('split of %s drops records: %s' % (s['address'], lost[:10]))
    outside = sorted(placed - records)
    if outside:
        problems.append('a split names records outside the pool: %s' % outside[:10])
    return problems


def main():
    args = sys.argv[1:]
    if not args or args[0] not in ('gather', 'apply'):
        sys.exit(__doc__)
    if args[0] == 'gather':
        if len(args) < 2:
            sys.exit(__doc__)
        task, path = gather(args[1], args[2] if len(args) > 2 else None)
        print('%d proposals from %d buckets, written to %s (%.0f KB)'
              % (len(task['proposals']), len(task['buckets']), path,
                 os.path.getsize(path) / 1024))
    else:
        if len(args) < 3:
            sys.exit(__doc__)
        task, _ = gather(args[1], None)
        with open(args[2], encoding='utf-8') as handle:
            decisions = json.load(handle)
        problems = check_decisions(decisions, task)
        for p in problems:
            print('PROBLEM', p)
        if problems:
            sys.exit(1)
        print('%d proposals reconciled into %d, %d merges, %d splits'
              % (len(task['proposals']),
                 len(decisions.get('kept', [])) + len(decisions['merges']),
                 len(decisions['merges']), len(decisions.get('splits', []))))


if __name__ == '__main__':
    main()
