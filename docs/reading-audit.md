# Audit: rules that rest on Claude's reading of a text

Opened November 17, 2026, at the project lead's instruction, after a misreading of a Supreme
Court sentence. Their concern, in their words: that "similar to that, you have overcorrected and
misinterpreted legal text, and therefore have put a bunch of arbitrary restrictions or made a
bunch of arbitrary decisions based on a failure of precise reading comprehension."

This file is the worklist for checking that. It is not the audit. Nothing here has been reviewed
yet.

## Why the concern is well founded: two confirmed instances, not one

**1. The hedge in Kingdomware, inverted.** The sentence is "Unlike the word "may," which implies
discretion, the word "shall" usually connotes a requirement." It has one qualifier, "usually", and
it modifies what **shall** connotes. The clause about **may** is unqualified. Claude wrote that the
Court "says of may only that it implies discretion", which reads the unqualified half as the weaker
one. Corrected in `knowledge-index/current-law/topics/may-permissive-or-imperative.json` and in
D61, and three tests in `tests/test_current_law.py` now pin the reading.

**2. A scope violation that does not exist.** Claude told the project lead that the pattern
`no-protection-from-later-implied-override` carried "state and municipal law standing in the law
field of a federal tool", and called it a breach of working principle 2. The record's own
`federal_applicability` reads `direct`, with a written reason: the principle that a legislature
cannot bind its successors to a mode of repeal applies to Congress. The judgment Claude said was
missing had already been made, and recorded, by the tagger. In the same message Claude also stated
that the index records applicability only per source and not per record, which is false: every
record carries the field.

**The two errors point the same way, and that is the useful part.** Both made the tool more
restrictive than the material warrants. One invented a hedge that was not there; one invented a
scope rule the record already satisfied. A third, caught before this file existed, is the same
shape: a database constraint requiring a cue's question to end in a question mark, which enforced
punctuation and called it a principle (removed in D53).

So the audit's hypothesis is: **look hardest wherever Claude narrowed something, marked something
unusable, or added a constraint of its own.** Not wherever Claude permitted something.

## What is in scope, and what is not

In scope: any rule, check, vocabulary or field that Claude wrote by reading a legal text, a source
record, a working principle or the roadmap, and then acting on that reading.

Not in scope: decisions the project lead made (D8, D15, D16, D28, D39, D48 and the rest), and the
content of the original 331 patterns, which are theirs.

## The worklist

Priority is about how much depends on the reading being right, not how likely it is to be wrong.

| # | What | Where | Rests on | Priority |
| --- | --- | --- | --- | --- |
| 1 | The `level` test: a pattern is `bigger_picture` when the failure would remain even if the bill worked exactly as written | D17 | Claude's reading of three sources, and D17 says outright it is Claude's proposal and the lead may change it. It routes every finding to a section | High |
| 2 | `around_the_text`, the third `level` value, and the claim that D17 and D39 left a surface with no name | D49, D50 | Claude's reading of D17 against D39 | High |
| 3 | Gate 7's verdicts: `supports`, `contradicts`, `does_not_address`, `more_hedged` | `api/gates.py` | Claude's reading of one roadmap sentence. This gate is the one that enforces hedge strength, which is where both confirmed errors happened | High |
| 4 | Gate 8 coupling a statement of law to a pass 5 status, so every one of the 79 is withheld today | `api/gates.py` | Claude's reading of the roadmap's gate 8 and D8 | High |
| 5 | `READS`: which knowledge stages each pipeline step reads. Seven of eleven entries are marked `inferred` rather than stated | `api/pipeline.py` | Claude's reading of each stage's purpose against each step's description | High |
| 6 | The six patterns marked `not_cue_filterable`, each asserting its trigger is too common to filter on | `knowledge-index/pattern-cues.json` | Claude's reading of each pattern's own check | Medium |
| 7 | The 37 trigger sets written for word-detect patterns | `knowledge-index/pattern-cues.json` | Claude's reading of each pattern's check text | Medium |
| 8 | `detect` routing: `external` to P08, `process` to P09, and out of the text-reading steps | `api/pipeline.py` | Claude's reading of what each `detect` value means | Medium |
| 9 | `check_law.squeeze`, which removes whitespace before comparing a quote, and `MIN_QUOTE = 40` | `knowledge-index/tools/check_law.py` | A judgment with its risk stated, and a number Claude chose with no basis given | Medium |
| 10 | The amendment executor's statuses, in particular that `ambiguous` is not clean | `api/amend.py` | Claude's reading of the amendment spec | Medium |
| 11 | D31's application of D16 to struck-down statutes: read for mechanism, not for holding | D31 | Claude's reading of a decision the lead had already made | Medium |
| 12 | The claim that 60 of 79 law statements rest on a flagged record, against the merge track's 56 of 75 | D61, `REPORTS.md` | Two counting bases that have not been reconciled | Low |
| 13 | Working principle 9.9 as Claude applies it: that a judgment resisting statement as a rule should be taught by examples | D33, D53 | Claude's reading of its own earlier conclusion | Low |

## The structural fix, which is worth more than the audit

In `api/pipeline.py` every entry in `READS` is marked **stated** or **inferred**, so a reader can
see which came from the roadmap's words and which are Claude's reading. That convention exists in
one file and should exist everywhere Claude interprets a text: the rule says what it rests on, and
quotes it, so a later reader can check it in one pass instead of reconstructing the reasoning.

Both confirmed errors would have been caught at writing time by that discipline, because writing
out "this rests on: *usually connotes a requirement*" forces you to look at which word the
qualifier touches.

## What actually caught these, measured across both tracks on November 17, 2026

Five defects of this class were found in one day, three on the software track and two on the
merge track:

| Defect | What caught it |
| --- | --- |
| The hedge in Kingdomware, inverted | The project lead reading the sentence |
| A scope violation claimed on a record whose `federal_applicability` already read `direct` | The project lead asking, then the field itself |
| `vetting` colliding with the originals' own `origin` field | A test written to hold every original field unchanged |
| `route.py` reading `existing_patterns.json` instead of the library | Noticing 202 patterns had no stage |
| Merger brief rule 5 branching on `state_only`, a value no record in the index carries | An agent reporting that no record in its task was `state_only` |

**Not one was caught by the check that was supposed to cover it.** In every case the check passed
or the code ran while being wrong, because the checker and the thing it checked were written from
the same understanding. What caught them was a test written for something else, a field read
directly, an agent reading its own inputs, or a person reading the sentence.

Two consequences for how the audit is run, and for the rest of the build. A check written by the
same reading it is meant to verify is worth very little, so an item on the worklist above is not
cleared by its own test passing: it is cleared by reading the source text. And an agent that
reports something odd about its own inputs is the most reliable detector this project has, which
is worth more than it sounds, because the merger brief rule 5 case had agents reporting the fact
plainly for a whole wave before anyone understood what they were saying.

## How to run the audit

For each item: find the text it rests on, read that text in full, quote the part the rule depends
on, and say whether the rule follows from it at the same strength. Where it does not, correct the
rule and record what the reading error was, as D61 does. A rule that turns out to be right still
gets its source quoted into the code or the entry, which is the structural fix above.

Nothing in this file is reviewed. When an item is done, mark it and link the entry that records
the result.
