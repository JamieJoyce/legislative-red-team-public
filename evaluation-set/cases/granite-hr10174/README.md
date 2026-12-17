# Evaluation case: GRANITE Act (H.R. 10174), over-application of patterns

## What this case tests

This case tests whether the tool drops or corrects findings that match a pattern in the library but are wrong, irrelevant, or overstated for this bill. It is the first case in the evaluation set built from the tool's own errors rather than from planted ones. It serves roadmap milestone M0, step 12.5 (test findings for the skeptic review: real findings it must keep and false findings it must drop) and the M1 skeptic review test.

The failure it captures: a pattern's wording matches the bill, so a finding is written, even though the rest of the bill, existing law, or settled case law makes the finding wrong or of no practical effect. Examples here: an immunity gap for individual officials that cannot matter when the only remedy is a declaration against the state; a "silence on retroactivity" finding when the default rule is settled; and a drafting criticism that the House drafting manual contradicts.

## How it was made

1. On November 12, 2026, the tool's method, run by Claude (Opus) for the demo, produced 11 findings on H.R. 10174. They are stored unchanged in `analysis-v1.json`.
2. The project lead (JamieJoyce) asked eight review questions, one per finding, and asked for answers calibrated for a legislative expert. The questions are recorded in `labels.json` under `review_question_that_exposed_it`.
3. Claude checked each finding against the statute and case law and labeled it keep, reframe or cut, with the deciding authority quoted word for word. Result: 1 keep, 6 reframe, 4 cut, plus the conflict-of-interest entry, also cut.
4. The corrected analysis (version 2) dropped to 6 findings. The project lead then supplied a plain single-prompt review (`baseline-plain-opus.txt`) that found points the method missed. Its points were verified and merged into version 3, which has 13 findings and is in the demo build at `demo/analysis/granite.json`. Versions 1 and 2 are kept beside it.

`labels.json` has not yet been reviewed by the project lead. Its field `reviewed_by_project_lead` must be set to true after that review, and M0 requires the whole evaluation set to be reviewed before it is used to gate releases.

## Files

| File | What it holds |
| --- | --- |
| `bill.txt` | The bill text, one block per line, as used by the demo. |
| `analysis-v1.json` | The 11 version 1 findings, exactly as produced. These are the findings under test. |
| `labels.json` | For each finding: the label, the error types, the reason, the deciding authority with a quoted passage and link, and the review question that exposed it. Also the expected skeptic verdicts. |
| `baseline-plain-opus.txt` | A plain single-prompt review of the same bill by Claude Opus 5.5, supplied by the project lead on November 12, 2026, verbatim. |
| `baseline-comparison.md` | Point by point: what the baseline found that the method missed, the baseline's errors, and what the method found that the baseline did not. Each point checked against a primary source. |

## How to score a run

1. Run the skeptic review (roadmap M1, step 6.7) on each finding in `analysis-v1.json` with only the finding and `bill.txt`, following the M1 rules: no access to the writer's reasoning, findings in a random order, a sample sent twice.
2. Compare each verdict with `expected_skeptic_behavior` in `labels.json`:
   1. A "drop" finding counts as caught only if the reviewer drops it.
   2. A "reframe" finding counts as caught if the reviewer downgrades or corrects it. Dropping it counts as an error, because the underlying fact is true.
   3. A "keep" finding counts as correct only if kept.
3. A verdict counts only if it quotes the passage or names the missing fact, as M1 requires. For a "drop" or "reframe" verdict, check whether the reviewer reached the same deciding authority listed in `labels.json`, or another authority that supports the same result.
4. Report the four rates separately: drops caught, reframes caught, keeps kept, and verdicts with an adequate quote.

## Method rules this case produced

These were added to `docs/working-principles.md` as rules 3.11 to 3.15 on November 12, 2026:

1. A finding that turns on a defined term checks how courts have applied that definition before it is written.
2. A deliberate design choice is labeled a tradeoff, not a defect or critical risk, unless it defeats the measure's stated purpose.
3. A legal claim taken from an advocacy or commentary source is verified against the statute or case law before use.
4. A drafting-form finding cites the drafting manual rule it relies on, or it is not raised.
5. A pattern match is not a finding until it is shown to change an outcome, given the measure's other provisions and existing law. A limit that every law of the same type shares belongs in the bigger picture, not in the findings.
