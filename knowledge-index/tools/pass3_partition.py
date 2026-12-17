#!/usr/bin/env python3
"""Stage A of pass 3: split a novel pool that does not fit one agent's context.

  python3 knowledge-index/tools/pass3_partition.py pool <tags.jsonl>[,<more>...] <verdicts|-> [out]
                                        the whole pool in compact form, one line per record,
                                        for the partitioner agent to read in a single task
  python3 knowledge-index/tools/pass3_partition.py buckets <partition.json> <tags>[,...] <verdicts|-> <outdir>
                                        one clusterer task per bucket, each holding the full
                                        records of that bucket only
  python3 knowledge-index/tools/pass3_partition.py compare <a.json> <b.json>
                                        how often two partitions put the same pair of records
                                        in one bucket

Why this exists: pass 3 reads the whole pool at once because two records with the same mechanism
phrase can be different failures and two with different phrases can be one. The pilot's pool was
63 records. Wave 1's is 455, which is about 440,000 tokens of full records, so no agent can hold
it. The compact pool is about a tenth of that and keeps one reader over everything, at the level
of detail that deciding which records belong together actually needs (docs/m0-merge-plan.md,
pass 3, substep 1a).

A partition does not have to be right, only safe. Putting unrelated records in one bucket costs
nothing, because the clusterer separates them. Splitting a true cluster loses a pattern.

The partition file the agent writes, and that `buckets` reads:
  {"buckets": [{"name": "...", "why": "...", "record_ids": [...]}, ...],
   "unsure": [{"record_id": "...", "bucket": "...", "also_fits": "...", "why": "..."}]}
"""
import itertools
import json
import os
import sys

from idx import ROOT, TOOLS as HERE
OUT = os.path.join(ROOT, 'build', 'merge', 'pass3')
sys.path.insert(0, HERE)
import pass3_task  # noqa: E402


def found(tag_paths, verdict_path):
    """The novel pool, from the same function pass 3 itself uses, so the two cannot drift."""
    return pass3_task.pool(tag_paths, None if verdict_path in (None, '-') else verdict_path)


def compact(found_map, out_dir=None):
    """One short entry per pool record, plus the pattern list, as a single task.

    Carries what deciding "do these belong together" needs and nothing else: the mechanism
    phrases, the record's own title, the family the extractor guessed, and the source. The full
    record is what stage B reads.
    """
    recs = pass3_task.records()
    groups, short = pass3_task.library()
    task = {'existing_groups': groups,
            'existing_patterns': short,
            'records': [{'record_id': rid,
                         'mechanisms': [phrase for _, phrase in found_map[rid]],
                         'title': recs[rid]['title'],
                         'group': (recs[rid]['family']['existing']
                                   or ('new: ' + recs[rid]['family']['proposed_new']
                                       if recs[rid]['family']['proposed_new'] else '')),
                         'source_id': recs[rid]['source_id']}
                        for rid in found_map]}
    out_dir = out_dir or OUT
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, 'pool.json')
    with open(path, 'w', encoding='utf-8') as handle:
        json.dump(task, handle, ensure_ascii=False, indent=1)
    return task, path


def read_partition(path):
    with open(path, encoding='utf-8') as handle:
        return json.load(handle)


def check_partition(part, pool_ids):
    """A partition is refused unless it covers the pool exactly once. Silence here would lose
    records, which is the one thing this stage must not do."""
    problems = []
    seen = []
    for b in part['buckets']:
        if not b.get('name') or not str(b.get('why', '')).strip():
            problems.append('a bucket has no name or no reason')
        seen += b['record_ids']
    twice = sorted({i for i in seen if seen.count(i) > 1})
    if twice:
        problems.append('records in more than one bucket: %s' % twice[:10])
    missing = sorted(set(pool_ids) - set(seen))
    if missing:
        problems.append('%d pool records in no bucket: %s' % (len(missing), missing[:10]))
    extra = sorted(set(seen) - set(pool_ids))
    if extra:
        problems.append('records that are not in the pool: %s' % extra[:10])
    names = [b['name'] for b in part['buckets']]
    if len(set(names)) != len(names):
        problems.append('two buckets share a name')
    for b in part['buckets']:
        if len(b['record_ids']) > 90:
            problems.append('bucket %s holds %d records, which will not fit one task'
                            % (b['name'], len(b['record_ids'])))
    for u in part.get('unsure', []):
        if u['record_id'] not in pool_ids:
            problems.append('unsure names a record outside the pool: %s' % u['record_id'])
    return problems


def write_buckets(part, found_map, out_dir):
    """One clusterer task per bucket, built by pass 3's own builder so the shape is identical."""
    made = []
    for b in part['buckets']:
        subset = {rid: found_map[rid] for rid in b['record_ids']}
        d = os.path.join(out_dir, b['name'])
        task = pass3_task.build(subset, d)
        made.append((b['name'], len(task['records']), os.path.getsize(os.path.join(d, 'task.json'))))
    return made


def pairs(part):
    """Every unordered pair of records that this partition puts in one bucket."""
    out = set()
    for b in part['buckets']:
        for x, y in itertools.combinations(sorted(b['record_ids']), 2):
            out.add((x, y))
    return out


def compare(a, b):
    """Agreement between two partitions, measured on record pairs, as the pilot measured the
    clusterer. Reported, never gating: no limit has been measured for this stage."""
    pa, pb = pairs(a), pairs(b)
    ids_a = {i for bucket in a['buckets'] for i in bucket['record_ids']}
    ids_b = {i for bucket in b['buckets'] for i in bucket['record_ids']}
    shared = ids_a & ids_b
    total = len(shared) * (len(shared) - 1) // 2
    pa = {p for p in pa if p[0] in shared and p[1] in shared}
    pb = {p for p in pb if p[0] in shared and p[1] in shared}
    agree = total - len(pa ^ pb)
    return {'records': len(shared), 'pairs': total, 'together_in_both': len(pa & pb),
            'together_in_one_only': len(pa ^ pb),
            'agreement': (100.0 * agree / total) if total else 100.0}


def main():
    args = sys.argv[1:]
    if not args or args[0] not in ('pool', 'buckets', 'compare'):
        sys.exit(__doc__)
    if args[0] == 'pool':
        if len(args) < 3:
            sys.exit(__doc__)
        task, path = compact(found(args[1].split(','), args[2]),
                             args[3] if len(args) > 3 else None)
        print('%d pool records, %d mechanism phrases, written to %s (%.0f KB)'
              % (len(task['records']), sum(len(r['mechanisms']) for r in task['records']),
                 path, os.path.getsize(path) / 1024))
    elif args[0] == 'buckets':
        if len(args) != 5:
            sys.exit(__doc__)
        found_map = found(args[2].split(','), args[3])
        part = read_partition(args[1])
        problems = check_partition(part, set(found_map))
        if problems:
            for p in problems:
                print('PROBLEM', p)
            sys.exit(1)
        for name, n, size in write_buckets(part, found_map, args[4]):
            print('%-28s %3d records %6.0f KB' % (name, n, size / 1024))
    else:
        if len(args) != 3:
            sys.exit(__doc__)
        r = compare(read_partition(args[1]), read_partition(args[2]))
        print('%(records)d records, %(pairs)d pairs: %(together_in_both)d together in both, '
              '%(together_in_one_only)d in one only, %(agreement).1f percent agreement' % r)


if __name__ == '__main__':
    main()
