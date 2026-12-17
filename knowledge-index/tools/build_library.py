#!/usr/bin/env python3
"""Build the merged pattern library (pass 7 of docs/m0-merge-plan.md, section 6 item 4).

  python3 knowledge-index/tools/build_library.py            write knowledge-index/pattern-library.json
  python3 knowledge-index/tools/build_library.py --check    build and compare, write nothing

The library is the original 331 patterns, each with whatever the merge added to it. The originals
are never touched: every field of every original appears unchanged, and a test holds that. The
added fields come from pass 4's merged entries, the mechanical fields from the records, and the
held marks from knowledge-index/merge/held.json.

**Held patterns.** Project lead, November 15, 2026: set aside what is undecided and merge the rest.
A held pattern is built like any other, with all its records, and the single field that is
unsettled is marked in `held` and left out of `usable`. Nothing is excluded and no record is lost,
which is the point: a pattern the tool cannot yet use is still a pattern whose evidence is kept.

What `usable` means: the fields a later pass or the pipeline may rely on. A field named in `held`
is absent from `usable`, so a step that reads `usable` cannot act on an unsettled answer by
accident, and a step that wants everything reads the entry itself.

One limit worth knowing. `usable` lists what the merge added, plus `level`, so holding `level` has
a mechanical effect and holding an original field such as `plain` does not: `plain` was never in
`usable` to remove. For the three patterns whose description is held, the mark is a warning to
whoever reads that description, and the pipeline should prefer the pattern's `check` question,
which is already written as something to ask about a bill rather than something a court has done.
"""
import json
import os
import sys

from idx import IDX, load, records
OUT = os.path.join(IDX, 'pattern-library.json')

# Pass 4's two work runs, and the worked answer key, which merged six patterns of its own. The
# key's entries are as valid as the agents': they cover real patterns, they were written against
# the real records, and the same checker verified every quote in them. Leaving them out would
# strand six patterns' finished work on the floor because of where the file sits.
MERGED = ['merge/pilot/pass4/merged-a.jsonl', 'merge/pilot/pass4/merged-b.jsonl',
          'agents/merger/examples/expected.jsonl',
          'merge/wave1/pass4/merged.jsonl']
ADDED = ['sources', 'cases', 'added_cues', 'added_checks', 'fixes', 'tradeoffs', 'law',
         'findings', 'drafting_notes', 'duplicate_of']




def jsonl(rel):
    path = os.path.join(IDX, rel)
    if not os.path.exists(path):
        return []
    with open(path, encoding='utf-8') as handle:
        return [json.loads(l) for l in handle if l.strip()]


PROPOSED = 'merge/wave1/pass3/candidate-patterns.json'

# Who vetted a pattern. Named `vetting`, not `origin`: the original patterns
# already carry an `origin` field of their own, and overwriting it would change
# an original field, which tests/test_repository.py refuses and which caught this.
#
# The project lead vetted the original 331 personally;
# the rest are wave 1 pass 3's proposals, which no human has reviewed. The field
# exists so nothing has to guess later: a reader, a prompt and a future
# authoritative version can all tell the two apart.
VETTING_LEAD = 'project_lead_vetted'
VETTING_PROPOSED = 'wave1_pass3_proposed'


def proposed_patterns():
    """The new patterns wave 1 pass 3 proposed, as library entries.

    Added by decision D64, November 17, 2026. The project lead: the 331 are
    personally vetted, grounding in an authority source is not a version 1
    requirement, and the patterns already extracted from the sources go in.

    Each proposal carries exactly the six fields a library entry needs, and all
    202 use one of the library's existing 19 families, so nothing in the stage
    map changes. Their record ids travel with them, so what each rests on is
    still one lookup away even though no pass checked it.
    """
    path = os.path.join(IDX, PROPOSED)
    if not os.path.exists(path):
        return []
    data = load(IDX, PROPOSED)
    out = []
    for proposal in data.get('proposals', []):
        if proposal.get('kind') != 'new_pattern':
            continue
        pattern = dict(proposal.get('pattern') or {})
        if not pattern.get('id'):
            continue
        pattern['family'] = pattern.pop('group', '')
        pattern['proposed_from_records'] = list(proposal.get('record_ids') or [])
        pattern['proposed_mechanisms'] = list(proposal.get('mechanisms') or [])
        pattern['why_proposed'] = proposal.get('why') or ''
        pattern['may_duplicate_a_library_pattern'] = (
            proposal.get('may_duplicate_a_library_pattern') or '')
        out.append(pattern)
    return out




def fix_is_affirmed(entry, index_records):
    """Whether a fix rests on something that has been affirmed as still good.

    Project lead, November 17, 2026: "when it comes to currency with no more
    modern item affirming or amending, it may be worthwhile omit for JUST that
    use case."

    A fix is advice to a drafter, and advice implicitly claims it works now. So
    a fix resting only on records whose own `currency_flag` says the case law
    behind them was never checked for later change is not offered, because the
    alternative is advising someone to add a clause on the strength of an
    understanding nobody has confirmed since 1912.

    Scoped deliberately to fixes. A case is a dated account of what a court did
    and is honest as that (working principle 3.18, D31). A check is a question
    to ask, not an assertion. A statement of law is already withheld by gate 8
    until pass 5 labels it current. Only a fix claims, without saying so, that
    the law today rewards following it.

    Affirmation comes from pass 5. Until it runs, a fix on a flagged record is
    not offered; afterwards, a fix whose topic is checked can be.
    """
    rid = entry.get('record_id') if isinstance(entry, dict) else None
    if not rid:
        return True              # nothing to doubt, nothing to check
    record = index_records.get(rid)
    if record is None:
        return True
    return not (record.get('currency_flag') or '').strip()


def cue_triggers():
    """Trigger strings for word-detect patterns whose original entry records none.

    A separate input because the 331 originals are never edited: `cues` is an
    original field and `tests/test_repository.py` holds every field of every one
    unchanged. So these arrive as `cue_triggers`, beside the originals' own
    `cues`, and `api/pipeline.can_fire_on` reads both.

    An id that is not a pattern raises rather than being ignored, because a
    typo would silently leave that pattern sent on every call forever, which
    looks exactly like the state this file exists to fix.
    """
    path = os.path.join(IDX, 'pattern-cues.json')
    if not os.path.exists(path):
        return {}, {}
    data = load(IDX, 'pattern-cues.json')
    return data.get('triggers', {}), data.get('not_filterable', {})


def held_marks():
    path = os.path.join(IDX, 'merge', 'held.json')
    if not os.path.exists(path):
        return {}
    out = {}
    for h in load(IDX, 'merge', 'held.json')['held']:
        out.setdefault(h['pattern_id'], []).append(
            {'field': h['field'], 'reason': h['reason'], 'until': h['until']})
    return out


def combine(entries):
    """Fold several merged entries for one pattern into one.

    A pattern can be merged more than once, because a wave merges whatever records reach it and
    an earlier run may already have merged the same pattern from different records. Wave 1 and
    the pilot share 28 patterns that way.

    This used to be `merged[pattern_id] = entry`, so the last file read won and the earlier
    entry's work vanished without a word. It never bit, because the pilot's three files are
    disjoint; adding wave 1 would have dropped 165 items. A pass 4 agent found it by noticing
    that its own worked example merged a pattern its live task also merged.

    Lists are concatenated and the identical item is kept once, because two runs reading
    different records produce different items and two runs reading the same record produce the
    same one. `level` is the one field that cannot be concatenated: the runs agree on all 28
    today, and a disagreement is refused rather than resolved here, because which section a
    reader meets a pattern in is not a thing to settle by file order.
    """
    first = entries[0]
    out = dict(first)
    levels = {e['level'] for e in entries}
    if len(levels) > 1:
        sys.exit('%s is merged %d times with different levels (%s). Two runs cannot both be '
                 'right about where a reader meets it, so this is settled before the library is '
                 'built, not by the order the files happen to load.'
                 % (first['pattern_id'], len(entries), ', '.join(sorted(levels))))
    for field in ADDED:
        seen, items = set(), []
        for e in entries:
            for item in e.get(field) or []:
                key = json.dumps(item, sort_keys=True, ensure_ascii=False)
                if key not in seen:
                    seen.add(key)
                    items.append(item)
        out[field] = items
    notes = [e['note'].strip() for e in entries if (e.get('note') or '').strip()]
    out['note'] = ' '.join(notes)
    return out


def build():
    originals = load(IDX, 'existing_patterns.json')['patterns']
    index_records = records()
    triggers, unfilterable = cue_triggers()
    known = set(p['id'] for p in originals)
    for group, name in ((triggers, 'triggers'), (unfilterable, 'not_filterable')):
        for pid in group:
            if pid not in known:
                raise SystemExit('pattern-cues.json %s names %r, which is not a pattern'
                                 % (name, pid))
    both = sorted(set(triggers) & set(unfilterable))
    if both:
        raise SystemExit('pattern-cues.json lists %s as both filterable and not' % both)
    by_id = {}
    for rel in MERGED:
        for entry in jsonl(rel):
            by_id.setdefault(entry['pattern_id'], []).append(entry)
    merged = {pid: combine(entries) for pid, entries in by_id.items()}
    held = held_marks()

    proposed = proposed_patterns()
    taken = set(p['id'] for p in originals)
    clashes = sorted(p['id'] for p in proposed if p['id'] in taken)
    if clashes:
        raise SystemExit('a proposed pattern reuses an original id: %s' % clashes)
    seen = set()
    for p in proposed:
        if p['id'] in seen:
            raise SystemExit('two proposed patterns share the id %r' % p['id'])
        seen.add(p['id'])

    patterns = []
    for original in originals:
        pid = original['id']
        entry = dict(original)          # every original field, unchanged
        m = merged.get(pid)
        held_fields = held.get(pid, [])
        entry['merged'] = bool(m)
        for field in ADDED:
            entry[field] = (m or {}).get(field, [])
        if m:
            entry['level'] = m['level']
            if (m.get('note') or '').strip():
                entry['merge_note'] = m['note']
        entry['cue_triggers'] = sorted(triggers.get(pid, []))
        entry['not_cue_filterable'] = unfilterable.get(pid, '')
        entry['held'] = held_fields
        # The fields a later pass may rely on. A held field is left out, so nothing can act on an
        # unsettled answer without reading the entry and seeing why.
        names = {f for f in held_fields and [h['field'] for h in held_fields] or []}
        entry['vetting'] = VETTING_LEAD

        # A fix on an unaffirmed old source is kept but not offered. Nothing is
        # deleted (working principle 4); `fixes_not_offered` says which and why.
        held_fixes = [f for f in (entry.get('fixes') or [])
                      if not fix_is_affirmed(f, index_records)]
        entry['fixes_not_offered'] = [
            {'record_id': f.get('record_id'),
             'why': 'its source carries a currency flag and no modern authority has '
                    'affirmed it; pass 5 is what would'}
            for f in held_fixes]
        fixes_offered = len(entry.get('fixes') or []) - len(held_fixes)

        entry['usable'] = sorted(
            [f for f in ADDED if entry[f] and f not in names and f != 'fixes']
            + (['fixes'] if fixes_offered and 'fixes' not in names else [])
            + (['level'] if m and 'level' not in names else [])
            + (['cue_triggers'] if entry['cue_triggers'] else []))
        patterns.append(entry)

    # The proposals go in beside them, carrying nothing the merge added, because
    # nothing was merged into them. They are patterns with a check and a plain
    # description, which is what a pipeline step needs to ask a question.
    for pattern in sorted(proposed, key=lambda p: p['id']):
        entry = dict(pattern)
        entry['vetting'] = VETTING_PROPOSED
        entry['fixes_not_offered'] = []
        entry['merged'] = False
        for field in ADDED:
            entry[field] = []
        entry['cue_triggers'] = sorted(triggers.get(entry['id'], []))
        entry['not_cue_filterable'] = unfilterable.get(entry['id'], '')
        entry['held'] = []
        entry['usable'] = sorted(['cue_triggers'] if entry['cue_triggers'] else [])
        patterns.append(entry)

    return {'schema_version': '1.0.0',
            'built_from': {'originals': len(originals),
                           'proposed_added': len(proposed),
                           'cue_triggers_added': len(triggers),
                           'not_cue_filterable': len(unfilterable),
                           'merged_entries': len(merged),
                           'merged_more_than_once': sum(1 for v in by_id.values() if len(v) > 1),
                           'held_patterns': len(held)},
            'patterns': patterns}


def main():
    library = build()
    text = json.dumps(library, ensure_ascii=False, indent=1) + '\n'
    if '--check' in sys.argv:
        if not os.path.exists(OUT):
            print('pattern-library.json has not been built yet')
            sys.exit(1)
        with open(OUT, encoding='utf-8') as handle:
            current = handle.read()
        if current != text:
            print('the committed pattern library is not what the inputs produce')
            sys.exit(1)
        print('the committed pattern library matches a fresh build')
        return
    with open(OUT, 'w', encoding='utf-8') as handle:
        handle.write(text)
    b = library['built_from']
    merged_n = sum(1 for p in library['patterns'] if p['merged'])
    not_offered = sum(len(p.get('fixes_not_offered') or []) for p in library['patterns'])
    if not_offered:
        print('%d fix(es) kept but not offered: their source is old and unaffirmed'
              % not_offered)
    vetted = sum(1 for p in library['patterns'] if p['vetting'] == VETTING_LEAD)
    print('%d patterns written: %d vetted by the project lead, %d proposed and unreviewed'
          % (len(library['patterns']), vetted, len(library['patterns']) - vetted))
    print('    of the vetted: %d carry merged content, %d have a field held, %d untouched'
          % (merged_n, b['held_patterns'], vetted - merged_n))


if __name__ == '__main__':
    main()
