# The 22 process patterns, sorted by how each would be detected

Written November 14, 2026, by decision D39 in `docs/decisions.md`. The project lead asked for the
process patterns to be sorted by detection route before anything is built for them, because some
of them need no new data and were being held up by a problem they do not have.

Nothing here is built yet. This is the sort, the in-scope test and what each route would cost.

## The test for whether a process pattern is in scope at all

The tool's purpose, from `README.md` and the project lead's own words on November 14, 2026, is
three things: loopholes, red flags, drafting errors and anything that defeats a bill's stated
intent; external context that shows whether a bill's intent is too narrow for the problem it
alludes to; and which interests could gain or lose.

So the test is: **does the procedural fact change what the law means or does, or show whose
interest it serves?**

- **If yes, it is in scope**, and the procedural fact is only the route by which a gap in the
  wording is found. The finding is about the wording.
- **If the complaint is the procedure itself** (how fast it moved, which committee saw it, whether
  anyone estimated the cost), it is out of scope for this tool. It may be true and it may matter to
  someone, but it is not what this tool is for.

Seventeen of the 22 pass that test on the first limb. Two more pass on the third limb, as interest
signals rather than as wording patterns, and belong with M5. Three do not pass at all.

## Everything a process pattern surfaces is a cue, not a finding

Decision D39, project lead, November 14, 2026. A procedural fact is shown under working principle
3.17: the fact itself, where it came from, and the question to ask, with no severity, no
confidence, and no statement about the measure. "Reported four days after introduction, against a
median of 47 for this committee" is a fact worth surfacing. "This bill was rushed" is a conclusion
the tool has not earned.

If an analyst follows the cue and finds that the fast track actually hid something, that becomes an
ordinary finding carrying its own evidence. The path runs one way, as 3.17 says: a cue examined and
found to matter becomes a finding; a finding that cannot be supported is dropped, never softened
into a cue.

## Route A: in the bill's own text, or in the index we already hold

Ten of the 22. These need no new data source, no new feed and no new infrastructure. Several are
labeled `detect: process` only because their subject is procedure, not because finding them
requires anything procedural.

| Pattern | What finds it |
| --- | --- |
| `expedited-procedure-that-limits-amendment` | The fast-track language is in the bill. Already `detect: word`. |
| `strategic-complexity` | Counted from the text: cross-references followed, nesting depth, distance from a provision to the definitions it uses. No model call needed for the count. |
| `holman-rule` | A provision limiting the pay or positions of named people or offices. In the text. |
| `age-verification-poison-pill` | A required verification, registration or documentation step. In the text. |
| `procedure-that-favors-a-constituency` | Procedural rules inside the bill that decide who gets information, who may sue, who may block. In the text. |
| `cra-window` | Deadlines in the text, read against the calendar. |
| `retroactive-redefinition` | Sections described as clarifying earlier law. The label is in the text; confirming that the meaning changed needs the earlier law, which is M3 in version 2. |
| `drafting-and-reading-conventions-differ` | The text read against the canons courts apply, and the canons are already in the knowledge index: 3,873 `interpretive_rule` records. |
| `technical-corrections` | Sections labeled technical or conforming, read against the law being amended. Text plus existing law. |
| `self-executing-rules` | Whether a procedural measure deems the text adopted. In the text where the bill carries it; otherwise Route B. |

**Cost: none beyond ordinary analysis.** These should be treated as text patterns in version 1 and
taken out of the process family's special case entirely.

## Route B: needs a document or a field the tool must fetch, available before passage

Five in scope, three out.

| Pattern | What it needs | In scope |
| --- | --- | --- |
| `no-comparative-print` | docs.house.gov comparative prints. A claim of absence, so working principle 3.16 applies: the search is recorded with the claim. | Yes. No document showing how the bill changes existing law is a gap a reader cannot close. |
| `rider-omnibus-bundling` | The text plus the measure's policy-area terms, to tell unrelated subjects apart. | Yes. It changes unrelated policy with little scrutiny. |
| `legislative-history-staging` | The committee report and floor statements, from GovInfo and the Congressional Record, compared with the text. | Yes. A report written to narrow plain text defeats stated intent directly. |
| `self-executing-rules` (where the rule is a separate resolution) | The rule resolution from Congress.gov. | Yes. It places policy where no separate vote reaches it. |
| `signing-statements` | See Route D. | Yes, but only after signature. |
| `externally-drafted-or-model-text` | A corpus of model legislation, matched by text similarity. The biggest build of the set, and the licensing of such a corpus needs checking. | **Not as a wording pattern.** It says nothing about what the law means. It is a strong interest signal, so it belongs with M5, which is already loading lobbying and money data. |
| `committee-forum-shopping` | The referral, plus a base rate of where bills on that subject usually go. | **No** as a wording pattern. Weakly an interest signal for M5. The complaint is the procedure. |
| `no-cost-or-regulatory-impact-statement` | GovInfo committee reports. A claim of absence. | **No.** Missing scrutiny does not change what the law does. |
| `no-agency-technical-review` | Nothing public records whether an agency gave technical assistance. Only a proxy: drafting-error density, misused terms of art. | **No.** It would infer a process fact from a textual symptom, which would be the weakest claim in the library. |

## Route C: needs two texts and a diff

Three patterns, and M2 already stores text versions and section trees, so the expensive half exists.

| Pattern | The diff |
| --- | --- |
| `provision-added-or-dropped-late` | Consecutive versions of the same bill. The finding is the missing safeguard; the lateness is how you find it. |
| `conference-rewrites` | The conference text against both chamber-passed texts. |
| `enrolled-bill-doctrine` | The signed text against the text each chamber passed. |

All three are in scope on the first limb of the test, because each one locates a difference in what
the law says.

## Route D: only after the fact

`signing-statements` does not exist until the bill is signed, and `enrolled-bill-doctrine` cannot
bite until there is an enrolled text to differ from. Both belong with M4, tracking and action,
which is version 2.

This is also a general property of the whole family: a process signal is time-dependent. The same
bill yields nothing in week one and a full record in week thirty, so any process cue carries an
as-of date and must be able to appear later. The current design analyses once and caches. M4 is
where that changes.

## What is deliberately not being built

**Timing and base rates.** An earlier draft of this thinking proposed loading the actions timeline
for a corpus of past measures and computing distributions, so that "reported in six days" could be
read against a median. That work serves `committee-review-bypassed` and `committee-forum-shopping`
above all, and both fail the in-scope test: the complaint in each is the procedure itself. It is
not being built. If a timing signal is ever wanted it will be because a specific in-scope pattern
needs it, and `provision-added-or-dropped-late` is the only candidate, where what matters is which
provision changed and not how many days were left.

**A sixth `detect` value.** Two pass 1 agents asked for one, for a failure in the machinery around
a bill rather than in its words. The answer is that such a record is usually not a pattern: records
on Legislative Counsel lacking the standing to coordinate drafting, or on business settled in
caucus before reaching the floor, describe properties of the system and not of any bill. No
per-bill signal could detect them and inventing one would overstate what the tool knows. Their home
is context in the Bigger Picture section, which is the second purpose, and the gap that remains is
the same one pass 1 already left open: a record that attaches to no pattern has no route to a
reader. One fix, not two.

## What this changes in the plan

Nothing is built from this document yet. When pass 7 builds the library:

1. The ten Route A patterns are treated as ordinary text patterns.
2. The five in-scope Route B and three Route C patterns keep their process family and are built
   when their data source arrives: Route B with M2's fetching, Route C with M2's text versions.
3. `externally-drafted-or-model-text` moves to M5 as an interest signal, and
   `committee-forum-shopping` is considered there too.
4. `no-cost-or-regulatory-impact-statement` and `no-agency-technical-review` are kept in the
   library, as nothing is ever removed from it, and are not given detection rules.
5. Route D waits for M4, in version 2.
