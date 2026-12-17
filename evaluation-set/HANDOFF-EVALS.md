# Handoff: eval suite development

Written November 13, 2026, for a Claude session (or person) that has not seen the conversation behind this work. Read it in full before doing anything. Read `../CLAUDE.md` and `../docs/working-principles.md` next.

## 1. What this project is

The Legislative Red Team tool reads a U.S. federal bill and finds where its wording lets the bill's purpose fail (loopholes, gaps, conflicts of interest). This project builds the evaluation suite that measures how well the tool does that, and a runner that lets an agent improve the tool's prompts, models and effort settings against the suite.

The project lead is Jamie Joyce (GitHub JamieJoyce for the private repository, a personal GitHub account for the public demo). The project lead makes every decision marked open below.

The stated goal for this phase (project lead, November 12, 2026): "establish that the workflow is helpful by improving our scores with some confidence, and presenting a summary of the prompt change and why it helped. That will help us justify greater investment." Start with Sonnet.

## 2. Where everything is

| Path | What it is |
| --- | --- |
| `runner/` | The eval runner. `run.py` (runs tests through the API, judges, scores), `compare.py` (paired comparison with bootstrap interval), `demo_prompts.py` (prompt builders and the page's own finding filter), `prompts/*.txt` (the five stage prompts as editable templates), `configs/baseline-sonnet.json`, `JUDGE-PROMPT.md`, `verify_port.py` (proves the templates reproduce the live page's prompts byte for byte: 35 of 35 match), `make_templates.py` (how the templates were captured), `README.md` (setup and commands). |
| `suite-v1/` | The working suite: 36 tests. `tests/<ID>-planted.txt` and `tests/<ID>-fixed.txt` for 18 mechanisms (M01 to M18), `keys.json` (answer key per test), `manifest.json` (test, mechanism, kind, split), `gen/` (source packets from the knowledge index and the generators' original files), `review/` (independent review verdicts, all applied), `GEN-BRIEF.md` (how tests are written), `REVIEW-BRIEF.md` (how they are reviewed). |
| `trial-2026-11-12/` | The first trial: 7 tests run through the live page's pipeline by a browser harness, every prompt and answer, judge grades, the sizing study (`sizing/`), and the discussion page (`page/loophole-evals.html`). Its README says what each file is. |
| `cases/granite-hr10174/` | An over-application case: 11 findings the old method produced on the GRANITE Act, labeled keep, reframe or cut, with the deciding authority for each. Labels not yet reviewed by the project lead. |
| `COSTS.md` | Unit costs, the four budget scenarios, and how to set a token budget. |
| `../knowledge-index/` | The 13,670-record index the tests are mined from. `records.jsonl` is the data; `existing_patterns.json` is the 331-pattern library. |
| `../demo/template.html` | The live page whose prompts the runner reproduces. A winning prompt change must be copied back here. |

Published pages (private to the project lead until shared): the trial discussion page "Loophole Eval Suite" at https://claude.ai/artifact/KAtzewoB42BrH81kPgQoBe.

## 3. How the suite is built (design principles)

These were proposed by Claude on November 12, 2026 and the project lead said "all of this sounds good". Treat them as agreed.

1. Every test traces to a real loophole record in the knowledge index; the answer key quotes it.
2. The mechanism is rewritten into a new bill on a different subject, so the model reasons rather than recalls. Famous wording is removed (the reviewers removed King v. Burwell, Oklahoma art. 9 sec. 46, and RESPA-like phrasing).
3. Every planted bill has a fixed twin: the same bill with the loophole closed by the smallest natural change. Recall is measured on the planted bill, false alarms on the twin.
4. Credit requires the location (or named absence), the mechanism (who exploits it and how), and the consequence for the bill's purpose. A keyword alone earns nothing. Keys list near-misses that do not count.
5. The judge grades three outputs: FINAL (what a user sees after the skeptic pass and the page's filter), PASS2 (main analysis before review), PLAIN (the plain prompt alone).
6. Severity counts: a critical loophole reported as minor is partial credit.
7. Results are broken down by family and difficulty.
8. A held-out set is never used while tuning.

## 4. What has been measured

Trial (November 12, 2026; 5 planted tests, 2 fixed twins; model calls made by fresh Claude subagents standing in for the API, Opus for complex stages, Sonnet for the skeptic, Opus judge):

| Test | FINAL | PASS2 | PLAIN |
| --- | --- | --- | --- |
| Renewal resets the deadline (Smale v. Burr) | partial, minor | miss | miss |
| Fee kept by one company (Freeman v. Quicken Loans) | hit, critical | hit, critical | miss |
| Fee, fixed twin | clean | clean | clean |
| Only corporations covered (express companies, Freund 1917) | hit, critical | hit, critical | hit |
| Only corporations, fixed twin | clean | clean | clean |
| Contractors left out (gig classification; Darden) | hit, critical | hit, critical | hit |
| Ban voids earlier settlements (L&N R. Co. v. Mottley, 219 U.S. 467) | hit, minor | hit, minor | hit |

Lessons: the pipeline and the plain prompt miss different things (keep both); finding is not ranking (Mottley found but minor); the skeptic dropped 10 to 20 findings per bill but never the planted one; the plain prompt recognized Freeman on the fixed twin (famous cases need heavier rewriting); one output used an invalid severity ("moderate").

Sizing study (all 1,208 loophole and red-flag records labeled by Sonnet; blind Opus audit of 95; Opus clustering):
- First pass: 238 plantable (177 from text alone, 61 need outside law supplied).
- Audit: 7 of 60 sampled "no" records were plantable; 31 of 35 plantable held up. Corrected: about 325 plantable (range about 230 to 440).
- 238 records formed 143 distinct mechanisms (90 with a named real case). Projected: about 200 distinct mechanisms.
- Projected full suite: about 800 planted and twin tests plus about 215 others (real-text memory probes, long multi-loophole bills, over-application cases, clean bills): about 1,000 (750 to 1,300).

## 5. The working suite (suite-v1)

- 18 mechanisms, each a planted bill plus a fixed twin: 36 tests.
- Tuning (dev): M01 to M12 (24 tests). Held out: M13 to M18 (12 tests).
- M01 to M05 are the trial's five mechanisms (fixed twins added for M01, M04, M05 by Claude).
- M06 to M18 were written by Opus generators from source packets (`suite-v1/gen/M*.source.json`) following `GEN-BRIEF.md`, then reviewed by three independent Opus reviewers following `REVIEW-BRIEF.md`. All 43 requested changes were applied. Not yet reviewed by the project lead or a drafting expert.

| ID | Split | Mechanism | Family |
| --- | --- | --- | --- |
| M01 | dev | deadline runs from a document date the regulated party controls | timing |
| M02 | dev | "share, division, or percentage" misses a fee kept by one company | definitions |
| M03 | dev | regulated class defined by corporate form only | actors |
| M04 | dev | worker status left to the employer's classification | definitions |
| M05 | dev | prohibition silent on pre-existing contracts | actors |
| M06 | dev | classification turns on factors the party sets by contract | definitions |
| M07 | dev | cost on an activity but not its economic equivalent | definitions |
| M08 | dev | offense limited to the professional form; casual form uncovered | actors |
| M09 | dev | self-certified necessity bypasses a waiting period | exceptions |
| M10 | dev | enforcement left to parties with no incentive | enforcement |
| M11 | dev | qualifying clause on the means narrows a broader prohibition | obligation |
| M12 | dev | specific list plus catch-all omits the obvious member | definitions |
| M13 | held out | requirement covers foreign payments only | obligation |
| M14 | held out | benefit limited on its face to one administering entity | actors |
| M15 | held out | exemption by device type reached by a new technology | exceptions |
| M16 | held out | punctuation confines an exception to the nearest clause | exceptions |
| M17 | held out | liability only on a central intermediary | actors |
| M18 | held out | waiver authority with no standard, procedure or record | delegation |

## 6. The runner

See `runner/README.md` for commands. Key facts:
- It reproduces the live page's pipeline: plain prompt and pass 1 in parallel, pass 2 (main analysis), merge of plain-review points, pass 3 (skeptic), then the page's own filter. Pass 4 (specific inquiry) and the style pass are skipped because they do not change which findings are shown.
- Calls the Anthropic Messages API directly with Python's standard library. Per-stage model, effort (`output_config.effort`) and prompt variant.
- Caches every call by exact prompt and settings; stops at `--budget`; refuses to start past `--monthly-cap` (default $100); logs spend to `spend.jsonl`.
- Judge: Opus 5.5 with `JUDGE-PROMPT.md`.
- The API key file `.lrt-api-key` is created by the project lead only, and is not created yet (decision D32). Claude never reads, prints or types it.

Status on November 13, 2026: installed on the project lead's computer, but that folder was later moved or renamed and the key file had not been created. No API run has happened yet.

## 7. Next steps, in order

1. **Deferred.** No API key is created yet: "We don't need the API yet. That's for when we are ready to run the full tool" (project lead, November 14, 2026, decision D32 in `docs/decisions.md`). Until the full tool is ready, an evaluation run goes through Claude sessions on the subscription, as the November 12, 2026 trial did. When that changes, this step is: ask the project lead where the runner folder lives (or re-deliver this package) and to create `.lrt-api-key` beside it, then confirm the runner can see the key without opening it (`python3 -c "import run; run.key()"` prints nothing on success).
2. Baseline: `python3 run.py --config configs/baseline-sonnet.json --split dev --budget 12`. Expected cost about $8 to $15 (24 tests at about $0.50 each on Sonnet including an Opus judge).
3. Noise: copy the config with `"seed": 1` and run 6 dev tests again; compare. Gains smaller than this difference are not real.
4. Read every FINAL, PASS2 and PLAIN grade. Classify each miss: not found in PASS2 (analysis), found then dropped by the skeptic, found but ranked too low, or a judge error. Fix judge errors in the key, not the prompt.
5. Make one targeted change at a time, as a prompt variant (`prompts/<variant>/p2.txt` etc.) or a model or effort change for one stage. Run it first on the tests it should affect, then on all dev tests if promising. Use `compare.py` against the baseline.
6. Candidate ideas already supported by the trial: (a) severity calibration in pass 2 and the skeptic (loopholes that defeat the stated purpose should not be minor); (b) ask pass 2 explicitly how a regulated party would respond over time (the renewal miss); (c) a stronger model or higher effort for pass 2 only; (d) keep the plain review, since it catches different things.
7. Confirm the best variant on the held-out split once. Report it only if it beats the baseline beyond the noise floor on held-out.
8. Write a one-page summary for the project lead: the change, the tests it fixed, the score difference with its interval, the cost, and why it worked. Then copy the winning prompt into `../demo/template.html`.

Budget for steps 2 to 7: about $25 to $40 at Sonnet prices, which applies only once the API is in use. While step 1 is deferred these runs go through Claude sessions and cost nothing beyond the subscription.

## 8. Open decisions (the project lead's)

1. Whether to run a stratified pilot of about 60 tests before generating the full suite of about 1,000.
2. Who reviews the answer keys and a sample of judge grades (a person, before the suite gates releases).
3. Whether "true but changes no outcome" points stay as minor findings or are dropped (working principle 3.15 versus the merge-unless-wrong rule).
4. The GRANITE case labels in `cases/granite-hr10174/labels.json` await review (`reviewed_by_project_lead` is false).
5. Lean versus thorough eval workflow, and 3 versus 12 months (see `COSTS.md`).

## 9. Standing rules for this work

- No em dashes or en dashes in anything written.
- Never invent cases, citations, quotes or numbers. Every key's precedent must match its source record; say so when a record names no case.
- Use cheaper models for mechanical work (labeling, restyling), Opus for writing tests, reviewing and judging.
- Keep everything private: the repository and these materials are not public.
- Write plans and instructions explicitly enough that a different Claude account can carry them out.
- Do operational steps yourself; leave only the project lead's decisions to the project lead.
