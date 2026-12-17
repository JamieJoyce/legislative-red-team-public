#!/usr/bin/env python3
"""Draw a stratified sample for measuring the novel-pool rate of a record type.

  python3 knowledge-index/tools/novel_rate_sample.py [out]

Why this exists. Pass 3 of the pilot proposed about two new patterns for every three records in
the novel pool, and two thirds of them rest on a single record. Whether that means the library
grows by a few hundred patterns or by several thousand turns entirely on what share of each record
type enters the novel pool at all, and the pilot's three batches gave wildly different answers:
60 percent for Freund's loophole records, 28 percent for Seidman's red-flag records, 2 percent for
the House drafting manual's. Six of the index's nine types, holding 10,985 of its 13,670 records,
have no measured rate. This draws a sample of them so pass 1 can be run on it and the rate read
off. Only pass 1 is needed, because the novel pool is made of pass 1's mechanism phrases.

The sample is weighted toward the three largest unmeasured types, because they dominate the
projection. It is drawn with a fixed seed and the sample is recorded, so the figure can be checked.

Output goes to build/merge/novel-rate/ by default (not committed; rebuilt at any time):
  batch.json    the short record views, in the shape the tagger brief expects
  sample.json   what was drawn, how, and from which sources
"""
import collections
import json
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
OUT = os.path.join(ROOT, 'build', 'merge', 'novel-rate')
SEED = 20261120

# The six types with no measured rate, and how many to draw from each. The first three hold 8,495
# of the 10,985 unmeasured records, so they carry the projection.
WANT = [('interpretive_rule', 20), ('empirical_finding', 20), ('method_or_lens', 20),
        ('best_practice', 7), ('procedural_constraint', 7), ('conflict', 7)]

sys.path.insert(0, HERE)
import merge_worklist as W  # noqa: E402


def main():
    out_dir = sys.argv[1] if len(sys.argv) > 1 else OUT
    records = W.records()
    flags = W.flags()
    sizing = W.sizing()
    by_type = collections.defaultdict(list)
    for r in records:
        by_type[r['type']].append(r)

    rnd = random.Random(SEED)
    drawn = []
    note = {}
    for typ, n in WANT:
        pool = by_type[typ]
        take = sorted(rnd.sample(pool, min(n, len(pool))),
                      key=lambda r: [x['record_id'] for x in pool].index(r['record_id']))
        drawn.extend(take)
        note[typ] = {'in the index': len(pool), 'drawn': len(take),
                     'sources': sorted({r['source_id'] for r in take})}

    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, 'batch.json'), 'w', encoding='utf-8') as handle:
        json.dump([W.view(r, flags, sizing) for r in drawn], handle,
                  ensure_ascii=False, indent=1)
    with open(os.path.join(out_dir, 'sample.json'), 'w', encoding='utf-8') as handle:
        json.dump({'why': 'measuring the novel-pool rate of the six unmeasured record types',
                   'seed': SEED, 'by_type': note,
                   'record_ids': [r['record_id'] for r in drawn]},
                  handle, ensure_ascii=False, indent=1)
    print('%d records drawn, seed %d, written to %s' % (len(drawn), SEED, out_dir))
    for typ, n in WANT:
        print('  %-24s %2d drawn from %5d in the index, %d sources'
              % (typ, note[typ]['drawn'], note[typ]['in the index'], len(note[typ]['sources'])))


if __name__ == '__main__':
    main()
