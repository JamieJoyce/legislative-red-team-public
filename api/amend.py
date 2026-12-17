"""The instruction catalogue and executor. M1 step 9, accepted by decision D47.

Gate 5 says every amendment applies cleanly to the text it amends. Nothing can
be shown to apply cleanly without something that applies it, so with no executor
every amendment the tool drafted would be withheld. This is that executor, and
it is what lets gate 5 run in version 1.

Scope. It applies instructions to the measure under analysis: the text the user
pasted. It does not resolve or amend current law, which is M3 and version 2.
The catalogue below is the one in docs/spec-current-law-and-amendment-engine.md,
which was written for the current-law engine; M3 adds resolution on top of this
rather than replacing it.

One rule from that spec governs everything here. A language model never produces
the amended text. It may classify an instruction into the catalogue, and the
instruction is then marked `model_classified`; the engine does the editing. So
the amended text a reader sees was produced by string operations that can be
replayed, not written by a model and checked afterwards.

How a unit is addressed
-----------------------
`api/intake.section_tree` returns units in document order with stable paths
(`sec3/a/2/B`) and character spans into the normalized text. A unit's own span
stops where its first child begins, because the child becomes the open unit.
That is right for the lead-in text and wrong for an instruction, since "strike
'30 days' in subsection (b)" means (b) and everything under it. `scope_of`
returns the whole range, and `lead_in_of` returns the unit alone, which is what
"in the matter preceding subparagraph (A)" narrows to.

Why the tree is rebuilt between instructions
--------------------------------------------
The spec says each instruction sees the result of the one before. After an edit
every later character span has moved, so the executor re-parses the text after
each instruction rather than trying to adjust the spans it holds. Amendments
carry a handful of instructions, so this costs nothing worth saving, and the
alternative is an offset bug that would show a reader the wrong passage.

Statuses, from the spec
-----------------------
  applied           the edit was made
  ambiguous         the target string occurs more than once and the instruction
                    does not say which, so no edit was made
  no_match          the string is not in the cited unit
  target_missing    the cited unit is not in the measure
  unparsed          the operation is not in the catalogue

Only `applied` is clean. An ambiguous instruction has not applied cleanly, so
gate 5 withholds it like the rest. `no_match` is also a finding about the bill,
not only a failure of the tool, which is why `findings_from` exists.
"""
import re

import intake

# The catalogue. Each operation names what it needs beyond `target`.
#
#   strike                   text
#   strike_and_insert        text, insert
#   strike_each_and_insert   text, insert      every occurrence in the unit
#   insert_after_text        text, insert
#   insert_before_text       text, insert
#   add_at_end               insert
#   strike_unit              (the unit and its children go)
#   replace_unit             insert            "amended to read as follows"
#   repeal                   (strike_unit, with a marker kept)
#   redesignate              relabel           {"3": "4", "4": "5"}
OPERATIONS = (
    'strike', 'strike_and_insert', 'strike_each_and_insert',
    'insert_after_text', 'insert_before_text', 'add_at_end',
    'strike_unit', 'replace_unit', 'repeal', 'redesignate',
)

NEEDS_TEXT = ('strike', 'strike_and_insert', 'strike_each_and_insert',
              'insert_after_text', 'insert_before_text')
NEEDS_INSERT = ('strike_and_insert', 'strike_each_and_insert', 'insert_after_text',
                'insert_before_text', 'add_at_end', 'replace_unit')

# Operations that change which units exist, rather than the words inside one.
# A failure on one of these is never shown, per the spec's confidence table.
STRUCTURAL = ('strike_unit', 'replace_unit', 'repeal', 'redesignate', 'add_at_end')

STATUSES = ('applied', 'ambiguous', 'no_match', 'target_missing', 'unparsed')
CLEAN = 'applied'

CONFIDENCE = ('high', 'medium', 'low', 'not_shown')


def _units(text):
    return intake.section_tree(text)


def normalized(text):
    """The text the spans refer to.

    `intake.section_tree` normalizes before it parses, so every char_start and
    char_end it returns is an offset into the normalized text and not into what
    the caller passed. Slicing the caller's text with those offsets reads the
    wrong characters, silently, wherever normalizing changed a length. So the
    executor normalizes first and works on that throughout, and the text it
    returns is normalized too. `intake.normalize` is idempotent, so text that
    has already been through it is unchanged.
    """
    return intake.normalize(text)


def _find(units, path):
    for unit in units:
        if unit['path'] == path:
            return unit
    return None


def scope_of(units, path):
    """The span of a unit and everything under it, which is what an instruction cites."""
    unit = _find(units, path)
    if unit is None:
        return None
    start, end = unit['char_start'], unit['char_end']
    prefix = path + '/'
    for other in units:
        if other['path'].startswith(prefix):
            end = max(end, other['char_end'])
    return (start, end)


def lead_in_of(units, path):
    """The unit's own span, without its children: "the matter preceding"."""
    unit = _find(units, path)
    return None if unit is None else (unit['char_start'], unit['char_end'])


def _result(instruction, status, **extra):
    out = {'target': instruction.get('target'),
           'op': instruction.get('op'),
           'status': status,
           'matches': extra.get('matches', 0),
           'before': extra.get('before'),
           'after': extra.get('after'),
           'note': extra.get('note', '')}
    if instruction.get('model_classified'):
        out['model_classified'] = True
    return out


def _relabel(text, span, relabel):
    """Rewrite "(3)" as "(4)" for each child label named, at one level.

    Every move is read off the original text before any is written, so a pair
    that swaps or shifts into a label that still exists cannot overwrite the
    one it is about to move.
    """
    start, end = span
    body = text[start:end]
    pattern = re.compile(r'\((%s)\)' % '|'.join(re.escape(k) for k in relabel))
    count = [0]

    def swap(match):
        count[0] += 1
        return '(%s)' % relabel[match.group(1)]

    return text[:start] + pattern.sub(swap, body) + text[end:], count[0]


def apply_instruction(text, instruction):
    """Apply one instruction to the measure's text.

    Returns (new_text, result). On any status but `applied` the text comes back
    unchanged, so a failed instruction never half edits the measure.
    """
    # Before anything else, so every return path hands back text of the same
    # shape. Normalizing only on the paths that edit would mean an `unparsed`
    # instruction returned the caller's text and a `no_match` returned the
    # normalized one, and a caller comparing the two would see a phantom change.
    text = normalized(text)
    op = instruction.get('op')
    target = instruction.get('target')
    if op not in OPERATIONS:
        return text, _result(instruction, 'unparsed',
                             note='%r is not an operation in the catalogue' % (op,))
    for field, needed in (('text', NEEDS_TEXT), ('insert', NEEDS_INSERT)):
        if op in needed and not (instruction.get(field) or '').strip():
            return text, _result(instruction, 'unparsed',
                                 note='a %s instruction needs %s' % (op, field))

    units = _units(text)
    span = (lead_in_of(units, target) if instruction.get('lead_in_only')
            else scope_of(units, target))
    if span is None:
        return text, _result(instruction, 'target_missing',
                             note='%r is not a unit of this measure' % (target,))
    start, end = span
    body = text[start:end]
    wanted = instruction.get('text') or ''
    insert = instruction.get('insert') or ''

    if op in ('strike', 'strike_and_insert', 'insert_after_text', 'insert_before_text'):
        count = body.count(wanted)
        if count == 0:
            return text, _result(instruction, 'no_match',
                                 note='"%s" is not in %s' % (wanted[:40], target))
        if count > 1:
            return text, _result(
                instruction, 'ambiguous', matches=count,
                note='"%s" appears %d times in %s and the instruction does not say which'
                     % (wanted[:40], count, target))
        at = body.index(wanted)
        if op == 'strike':
            new_body = body[:at] + body[at + len(wanted):]
        elif op == 'strike_and_insert':
            new_body = body[:at] + insert + body[at + len(wanted):]
        elif op == 'insert_after_text':
            new_body = body[:at + len(wanted)] + insert + body[at + len(wanted):]
        else:
            new_body = body[:at] + insert + body[at:]
        return (text[:start] + new_body + text[end:],
                _result(instruction, CLEAN, matches=1, before=span,
                        after=(start, start + len(new_body))))

    if op == 'strike_each_and_insert':
        count = body.count(wanted)
        if count == 0:
            return text, _result(instruction, 'no_match',
                                 note='"%s" is not in %s' % (wanted[:40], target))
        new_body = body.replace(wanted, insert)
        return (text[:start] + new_body + text[end:],
                _result(instruction, CLEAN, matches=count, before=span,
                        after=(start, start + len(new_body)),
                        note='replaced %d occurrence(s) in %s, and only there'
                             % (count, target)))

    if op == 'add_at_end':
        new_body = body.rstrip() + '\n' + insert.strip()
        return (text[:start] + new_body + text[end:],
                _result(instruction, CLEAN, matches=1, before=span,
                        after=(start, start + len(new_body))))

    if op == 'replace_unit':
        new_body = insert.strip()
        return (text[:start] + new_body + text[end:],
                _result(instruction, CLEAN, matches=1, before=span,
                        after=(start, start + len(new_body))))

    if op in ('strike_unit', 'repeal'):
        note = ''
        if op == 'repeal':
            note = ('repealed. Repealing an amendment does not revive the text it '
                    'replaced unless the measure says so (1 U.S.C. 108).')
        return (text[:start] + text[end:],
                _result(instruction, CLEAN, matches=1, before=span, after=(start, start),
                        note=note))

    # redesignate
    relabel = instruction.get('relabel') or {}
    if not isinstance(relabel, dict) or not relabel:
        return text, _result(instruction, 'unparsed',
                             note='a redesignate instruction needs relabel, '
                                  'such as {"3": "4", "4": "5"}')
    new_text, moved = _relabel(text, span, relabel)
    if moved == 0:
        return text, _result(instruction, 'no_match',
                             note='none of %s is a label in %s'
                                  % (', '.join(sorted(relabel)), target))
    return new_text, _result(
        instruction, CLEAN, matches=moved, before=span,
        after=(start, start + (len(new_text) - len(text)) + (end - start)),
        note='renumbered %d unit(s). Cross references to the old numbers elsewhere in '
             'the measure are not updated, which is itself a finding.' % moved)


def apply_amendment(text, instructions):
    """Run an amendment's instructions in order, each seeing the one before.

    Returns a report:

        text          the measure as amended, or the original when nothing applied
        results       one per instruction, in order
        applied       True when every instruction is `applied`
        confidence    from the spec's table
        stopped_at    the index of the first instruction that did not apply

    Execution stops at the first failure. An amendment is one edit made of
    several steps, and running the rest against a text the earlier step did not
    change would report failures that are only consequences of the first.
    """
    results = []
    text = normalized(text)
    current = text
    stopped_at = None
    for index, instruction in enumerate(instructions or []):
        current, result = apply_instruction(current, instruction)
        results.append(result)
        if result['status'] != CLEAN:
            stopped_at = index
            break

    applied = bool(results) and all(r['status'] == CLEAN for r in results)
    return {'text': current if applied else text,
            'results': results,
            'applied': applied,
            'confidence': confidence_of(results),
            'stopped_at': stopped_at}


def confidence_of(results):
    """The spec's confidence table, for the part of it version 1 can see.

    The source dimensions in that table are about current law, which this
    executor does not touch, so what remains is the instruction statuses.
    """
    if not results:
        return 'not_shown'
    statuses = [r['status'] for r in results]
    for result in results:
        if result['status'] in ('no_match', 'target_missing', 'unparsed'):
            if result['op'] in STRUCTURAL or result['status'] != 'no_match':
                return 'not_shown'
    if 'ambiguous' in statuses:
        return 'low'
    if any(s != CLEAN for s in statuses):
        return 'not_shown'
    if any(r.get('model_classified') for r in results):
        return 'medium'
    return 'high'


def findings_from(results):
    """Failures that are facts about the measure, not only about the tool.

    The spec is explicit that several statuses are findings in their own right.
    A string the bill tells us to strike that is not there is a defect in the
    bill, and a renumbering leaves cross references pointing at the wrong unit.
    """
    findings = []
    for result in results:
        if result['status'] == 'no_match':
            findings.append(
                'The amendment strikes or moves language that is not in %s, so either the '
                'amendment or the text it names is wrong.' % result['target'])
        elif result['status'] == 'ambiguous':
            findings.append(
                'The amendment names language that appears %d times in %s without saying '
                'which, so it has more than one reading.' % (result['matches'], result['target']))
        elif result['status'] == 'target_missing':
            findings.append('The amendment edits %s, which this measure does not contain.'
                            % result['target'])
        elif result['op'] == 'redesignate' and result['status'] == CLEAN:
            findings.append(
                'Renumbering in %s leaves any cross reference to the old numbers pointing at '
                'the wrong unit, because renumbering does not update them.' % result['target'])
        elif result['op'] == 'strike_each_and_insert' and result['matches'] > 1:
            findings.append(
                'The amendment replaces %d occurrences in %s, so it should be read for places '
                'it reaches that were not intended.' % (result['matches'], result['target']))
    return findings
