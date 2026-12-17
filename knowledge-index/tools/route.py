#!/usr/bin/env python3
"""Route every record and every pattern to the pipeline stages that read it.

M0 step 10 of docs/roadmap.md. The rule is declared in knowledge-index/workflow.json and was
never implemented:

  "A record runs at the stage of its family, plus the stage of its type when that differs, plus
   S11_remedy when it carries a fix."

  python3 knowledge-index/tools/route.py            write knowledge-index/routing.json
  python3 knowledge-index/tools/route.py --check     build and compare, write nothing

What this file routes records to, and what it does not. The stages here are the eleven KNOWLEDGE
stages of `knowledge-index/workflow.json`, which partition the index by subject matter: structure,
definitions, operative provisions, money, and so on. They are not the eleven PIPELINE steps of
roadmap M1 step 6, which are an order of operations and share the same S01 to S11 numbering without
corresponding: S04 is "Operative provisions" here and "Section review" there. `READS` in `api/pipeline.py`
is the mapping from a pipeline step to the knowledge stages it reads, and it is written out because
nothing in the identifiers implies it. Earlier text in this file and in decision D44 said each
pipeline step reads the records routed to it, which skipped that mapping and invited exactly the
confusion it describes.

Why a committed file rather than a function the pipeline calls. The routing decides what every
step sees. A
computed-at-runtime routing would make a step's input depend on which version of this file was
loaded, and the evaluation suite would stop measuring the prompt. Committed and checked, it is the
same input every run, and `tools/check.py` refuses a routing that is not what the inputs produce.

The stage entries in workflow.json each declare a `record_count`. Those numbers were written before
this was implemented, so they are an independent statement of what the answer should be, and the
build reports every stage where the computed count differs. A difference is a real finding either
way round: either the rule is implemented wrongly or the declared number is wrong.

One stage differs, and the declared number is the wrong one. `S02_structure` declares 3,174 and
the rule produces 2,208. The difference is 966, which is exactly the number of records the rule
cannot route at all, so the declared count had swept every unroutable record into the structure
stage. That is not a rule anyone would choose: of those 966, 558 are `method_or_lens` records and
their own proposed families are "interpretive canons", "rules versus standards choice" and
"legislative history", which belong at the interpretation stage and not at structure and drafting
mechanics.

What those 966 records actually have in common is that their `family.existing` is empty: they carry
only a `family.proposed_new` the library does not have. They are not waiting for a routing default.
They are waiting for pass 3 of the merge, which proposes the new families, and for those families
to be approved and added to `by_family`. Until then the rule leaves them unrouted and says so, and
no stage silently inherits them. `tests/test_routing.py` holds the number at 966 so that it cannot
drift without someone looking.
"""
import collections
import json
import os
import sys

from idx import IDX, load, each_record
OUT = os.path.join(IDX, 'routing.json')




def has_fix(record):
    """A record carries a fix when the source gives one or the reader proposed one."""
    return bool((record['source'].get('fix') or '').strip()
                or (record['reader'].get('fix') or '').strip())


def stages_for_record(record, by_family, by_type, remedy):
    """The stages one record runs at, in the order the stage list declares.

    The family stage, then the type stage when it differs, then the remedy stage when the record
    carries a fix. A record whose family is not in the map (the index holds 449 family wordings the
    library does not have) runs only at its type's stage, and its family is reported.
    """
    out = []
    family = record['family'].get('existing') or ''
    if family in by_family:
        out.append(by_family[family])
    typ = record.get('type')
    if typ in by_type and by_type[typ] not in out:
        out.append(by_type[typ])
    if has_fix(record) and remedy not in out:
        out.append(remedy)
    return out


def build():
    workflow = load(IDX, 'workflow.json')
    routing = workflow['routing']
    by_family = routing['by_family']
    by_type = routing['by_type']
    order = [s['stage_id'] for s in workflow['stages']]
    remedy = next((s for s in order if s.endswith('_remedy')), order[-1])

    recs = list(each_record())
    per_stage = collections.defaultdict(list)
    unmapped = collections.Counter()
    no_stage = []
    for r in recs:
        stages = stages_for_record(r, by_family, by_type, remedy)
        family = r['family'].get('existing') or ''
        if family and family not in by_family:
            unmapped[family] += 1
        if not stages:
            no_stage.append(r['record_id'])
        for s in stages:
            per_stage[s].append(r['record_id'])

    # The library, not the originals file. Since D64 the library is the 331 the
    # project lead vetted plus wave 1 pass 3's 202 proposals, and the pipeline
    # reads the library, so routing the originals alone would leave 202 patterns
    # in the library that no step is ever given. `tools/check.py` builds the
    # library (check 7) before it checks the routing (check 8), so the order holds.
    patterns = load(IDX, 'pattern-library.json')['patterns']
    pat_stage = collections.defaultdict(list)
    for p in patterns:
        stage = by_family.get(p['family'])
        if stage:
            pat_stage[stage].append(p['id'])

    declared = {s['stage_id']: s.get('record_count') for s in workflow['stages']}
    stages = []
    for sid in order:
        ids = sorted(per_stage.get(sid, []))
        stages.append({'stage_id': sid,
                       'records': len(ids),
                       'declared_records': declared.get(sid),
                       'patterns': len(pat_stage.get(sid, [])),
                       'record_ids': ids,
                       'pattern_ids': sorted(pat_stage.get(sid, []))})
    return {'schema_version': '1.0.0',
            'rule': routing['rule'],
            'totals': {'records': len(recs),
                       'routed': len(recs) - len(no_stage),
                       'records_at_no_stage': len(no_stage),
                       'family_wordings_not_in_the_map': len(unmapped)},
            'records_at_no_stage': sorted(no_stage),
            'family_wordings_not_in_the_map': dict(sorted(unmapped.most_common())),
            'stages': stages}


def main():
    built = build()
    text = json.dumps(built, ensure_ascii=False, indent=1) + '\n'
    if '--check' in sys.argv:
        if not os.path.exists(OUT):
            print('routing.json has not been built yet')
            sys.exit(1)
        with open(OUT, encoding='utf-8') as handle:
            if handle.read() != text:
                print('the committed routing is not what the inputs produce')
                sys.exit(1)
        print('the committed routing matches a fresh build')
        return
    with open(OUT, 'w', encoding='utf-8') as handle:
        handle.write(text)
    t = built['totals']
    print('%d records routed of %d; %d reach no stage; %d family wordings are not in the map'
          % (t['routed'], t['records'], t['records_at_no_stage'],
             t['family_wordings_not_in_the_map']))
    for s in built['stages']:
        mark = ''
        if s['declared_records'] is not None and s['declared_records'] != s['records']:
            mark = '   DECLARED %d' % s['declared_records']
        print('  %-26s %5d records  %3d patterns%s'
              % (s['stage_id'], s['records'], s['patterns'], mark))


if __name__ == '__main__':
    main()
