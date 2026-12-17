# Two tracks running at once

Written November 16, 2026, when the project lead asked for the merge to continue in a second
session while the software build carried on in the first. This file is the rule that keeps them
from writing the same file. Read it before your first commit on either track.

**Wave 1 finished on November 17, 2026** (D58, D59), and the merge session is still committing: the
brief repairs owed before wave 2 need nobody's permission, and it is doing them. So the ownership
rules below still apply, and so does the number reservation.

The reservation caught Claude out the same day. With the merge track's entries at D59, the software
track took D60 as "the next free number", forgetting that D55 upward belongs to the merge track
while it is still writing. Both tracks pushed a D60 within minutes and the second push was rejected.
The software track's entry was renumbered to D61. **The reservation is not about which numbers are
free, it is about whose they are, and it holds until the merge session is archived.** The first version of this rule said the software track should take "the next free number above the
merge track's highest". That collided three times in one day, on D60, D65 and D65 again, because the
merge track's highest moves while it is working, so "the next free number" is a different number
depending on when you look. A reserved block that nobody has to compute is the fix: the software
track takes D80 upward and never looks at what the merge track has reached.

Nothing in the merge beyond wave 1 is authorized. Passes 5, 6 and 7 and waves 2 to 5 wait on the
project lead, and three of M0's five "Done when" checks wait on those passes.

The branch name is the one the app made when the worktree was created, not the slug asked for, so
it is written out in full above. Anything naming the branch uses that full name.

## The two tracks

| Track | Session | Branch | What it is doing |
| --- | --- | --- | --- |
| Software | the one the project lead is talking in | `main` | Milestone M1: the gates, the pipeline steps, the demo |
| Merge | `merge-wave-1` | `claude/m0-merge-wave-1-e26534` | Wave 1 of the M0 merge, passes 1 to 4, then the library rebuild |

The merge track works in its own git worktree, so the two never share a working tree and neither
can leave the other's files half written.

## Who owns which file

The rule is ownership, not locking. A file has exactly one owner. The other track reads it and
asks rather than editing it.

**The merge track owns** everything under `knowledge-index/` except the three files named below,
plus the tests for its own tools, plus `docs/m0-merge-plan.md`, plus the skip list in
`tools/lint_text.py` when one of its new outputs quotes sources word for word.

**The software track owns** `api/`, `app/`, `demo/`, `public-site/`, `tools/check.py`,
`tests/test_routing.py`, `docs/roadmap.md`, and this file.

**Three files in `knowledge-index/` belong to the software track**, although everything around them
belongs to the merge track, because the pipeline reads them and a change to any of them changes
what every pipeline step sees:

| File | Why it is held still |
| --- | --- |
| `records.jsonl` | The index itself. Rebuilt only from its inputs, and nothing in the merge changes those. |
| `workflow.json` | Holds the routing map. A new family in it moves records between pipeline stages. |
| `routing.json` | Generated from the two above. Deciding what each step reads, it is the pipeline's input. |

This is why the merge track runs pass 3 and then stops: pass 3 proposes new families, and new
patterns enter the library only after the independent review in pass 6, which is not built
(`docs/m0-merge-plan.md` section 12 item 2). Until pass 6 exists, no new family reaches the routing
map, so the 966 unrouted records stay at 966 and `tests/test_routing.py` keeps holding that number.

## Decision numbers

Both tracks append to `docs/decisions.md`, which numbers its entries in one sequence, so a shared
counter would collide and two entries would claim the same number. The numbers are reserved
instead. The last entry before the split is D44.

| Range | Track |
| --- | --- |
| D45 to D54 | Software (used up) |
| D55 to D79 | Merge |
| **D80 upward** | **Software** |

A gap in the sequence is the cost of this and is deliberate. If the software track needs more than
ten, it takes the next free numbers above the merge track's highest, and adds a row here.

## What each track must not assume about the other

**The software track must not assert a count from the library in a test.** The merge track is
adding to `knowledge-index/pattern-library.json` continuously, so a test that asserts 32 patterns
carry merged content, or that 299 are untouched, will start failing for a reason that is not a
defect. Software tests assert the shape of the library: that every pattern has an `id`, that
`usable` never names a field listed in `held`, that a pattern the pipeline reads has the fields the
pipeline needs. The merge track's own tests are where the counts belong, because there a change in
the count is the thing being tested.

**The merge track must not assume the library is read only by it.** From the moment the gates are
built, `pattern-library.json` is a live input to running code. A field it removes or renames breaks
the pipeline, so it adds fields and does not change the meaning of one that exists.

## Merging into `main`

`CLAUDE.md` repository rule 2 stands: work is pushed and merged by whoever did it, with no pull
request and no waiting for review. The merge track adds one step. It merges at each pass boundary
rather than at the end of the wave, and before each merge it runs:

```
git fetch origin && git rebase origin/main
python3 tools/check.py
```

All eight checks must pass on the rebased result, not on the branch as it stood before the rebase.
Merging at pass boundaries keeps the two histories close together, so a conflict is small when it
happens, and it keeps continuous integration honest about the combination rather than about each
track alone.
