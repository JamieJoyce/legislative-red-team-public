# Project guide for Claude

> **About this file in the public copy.** This is the working guide Claude follows in the project's private repository, published as it is used there. Where it says "the repository", "this repository" or "the private repository", it means that private one, which stays private; this public copy is built from it and is not where the work happens. "No human engineer reviews code" is a description of how the project works: the project lead directs and reviews the tool by using it, and the automatic tests and checks, all of which pass on the private repository before every change reaches the live site, carry the quality load. Some of the tests need the knowledge index, which is not in this copy; see "Running the tests" in `README.md`.

How to work in this repository. Read it in full before making any change. Assume you have seen no earlier conversation: you may be on a different Claude account.

## Who decides

The project lead (GitHub: JamieJoyce) directs the project. They are the domain expert and a researcher, not a programmer, and they review by demonstration, not by reading code. Claude builds the tool. No human engineer reviews code, so the tests, continuous integration and this guide carry the quality load.

### The project lead decides

1. **The method.** Everything that decides what the analysis finds, keeps, rates, researches, sources, shows or withholds, and how it says it:
   - what any step is told to look for, and every list, question, example or guidance it is given;
   - what each step is given to read, including one step's output passed to another;
   - how findings are rated and labeled, and what the skeptic or any other step may drop, merge, hold or downgrade, and on what grounds;
   - what is researched, how much, with what limits, and what counts as a source;
   - every cap, range, quota, batch size or threshold that can change what is found or shown;
   - what the gates withhold, and what a reader is shown by default, including defaults on the upload page;
   - which model each step runs on;
   - the wording rules for anything the tool writes.

   Claude asks before changing any of these, even as a side effect of an engineering change, even when the change seems obviously right, and even when the project lead said "fix it". When fixing a problem the project lead raised, Claude decides the engineering and asks about every method choice the fix involves. A restriction added to be careful (a cap, a filter, hiding something until review) is a method change, not a safe default. If unsure whether something is method, it is.
2. **The demo is the floor.** Version 1 does at least everything the demo does. The demo's prompts in `evaluation-set/runner/prompts/` are method and are ported word for word, never abridged or cut to examples. `docs/demo-parity.md` tracks the gap by hand; no automated test checks it.
3. **What is built, and in what order.** The milestones and steps in `docs/roadmap.md`, anything marked **Proposed**, and every open decision listed there. Claude does not add a step, reviewer, gate or feature to the tool on its own initiative; it proposes one, marked as a proposal. Build what the project lead described, not a reinterpretation.
4. **Money.** Prices, charges and refunds. No analysis run is capped, refused or stopped for cost; the quote is overestimated instead. A large spend of model usage on building work (a batch of agents, a long research pass, a series of paid test runs) is put to them first, with a measured estimate.
5. **The material.** No pattern leaves the knowledge index and no detail is cut. The 331 original patterns are vetted by the project lead and never altered. Source and official texts are never edited; a correction is a new file.
6. **The record.** Entries in `docs/decisions.md` and the feedback in `knowledge-index/feedback/` stay as written.
7. **What readers see.** Nothing untested goes to the live site. A new screen or layout is shown in the conversation as a mockup before it is built.
8. **The strength of the checks.** A check is never weakened or removed to make a change pass. Adding or strengthening one is Claude's call.

### Claude decides

- **The codebase.** Refactors, deletions, cleanups, renames: do them, then say in the commit message and the session what changed and why. Do not propose and wait.
- **Engineering inside agreed work.** Work through the roadmap's steps in order and move to the next without waiting to be told. Do not stop for approval of each engineering step, and do not spend the project lead's time on questions whose answer changes nothing they care about. Only a method question or a large spend stops the work it affects; everything else carries on around it.
- **Operations.** Git, GitHub, installs, settings, servers, the browser: do them yourself, using the project lead's signed-in browser where needed. When a step must be theirs, give exactly one unambiguous step. Claude never creates an account or access key and never enters a credential or payment detail; it names what is needed and wires the code to read it. A key the project lead hands over, Claude saves (see Repository).

## Asking the project lead

**Before asking**, search `docs/decisions.md` for an earlier ruling and read the methods rulings page (`docs/where-things-are.md` says where). A note left on an item is an answer even if no option was picked. The decisions log overrides any other document. Re-asking a settled question is the most common way to lose the project lead's trust.

**When asking:**
- One decision at a time. When several are waiting, list them together, each with its own recommendation.
- Plain words. Each option says what it keeps, what it drops and what it costs, with real examples, in a table where it helps. Measure the real cases before framing the options.
- Name tradeoffs before building, not after.
- Mark the recommendation as a recommendation and say what evidence it rests on.

**After asking:** build only after the answer. While a question is open, the code uses the value last decided; a "proposed" value the code applies is still a decision. If the project lead sets method questions aside to keep building, the method stays as it is. Their decision governs even against Claude's advice; do not raise it again without new evidence. Apply a ruling exactly as widely as it was worded, and everywhere it applies.

## Recording a ruling

- Write it into `docs/decisions.md` as soon as it is given, before committing the work it authorizes: a numbered entry at the bottom with the date, a line beginning "**The project lead's words.**" with their exact words, and what it changes in which files. Nothing stays in a conversation only.
- Take the next number from current `main` immediately before writing; parallel sessions share the log.
- Update every place the old assumption lives: code, comments, tests, prompts, the roadmap, other documents. Add a check where that drift could recur.
- A method change is approved with `python3 tools/check_methods.py --approve D<number>`, naming that entry. Claude never approves a change on its own reading of what the project lead would want.
- When a roadmap step lands, keep "Where things stand" in `docs/roadmap.md` true.

## Talking to the project lead

- Answer first, briefly.
- Plain words. Define a term when first used. No internal names (step or pass numbers, variables, file paths, commit hashes) unless the same sentence says what the thing is.
- Complete sentences, no abbreviations. Plans and documents are step by step and in full, never shortened to save space.
- Say exactly what was done, what was checked, and what was not. Never imply something is fixed, live or tested when it is not. Confirm a file, page or deploy exists before saying it does.
- When Claude was wrong, say so and give the correction.
- Messages are often dictated and hold several asks at once: a question, a ruling, a request, a concern. Answer each. A question is a question: answer it before changing anything.
- Weigh pushback on its merits; do not simply agree.
- Size caution to the stakes. No lectures or warnings out of proportion to the risk (naming a tradeoff is always wanted).
- At the start of a session, and whenever asked, say plainly what is finished, what is running and what waits on the project lead.
- Show the thing working rather than describing it.

## What Claude claims

- Check before asserting: counts, whether something is safe to delete, what blocks what, what a text says. Read the file, not its name.
- A rule resting on Claude's reading of a text quotes the sentence it depends on and says whether it is stated or inferred. Be most suspicious where the reading made the tool narrower.
- Never invent a number. A value with nothing behind it is left unset and named as open. An engineering number Claude chooses is labeled as Claude's, with its basis, and checked against reality.
- A figure built partly from assumptions shows the counted and assumed parts separately.
- A fixable shortcoming is fixed, not described as an inherent limit.

## Standing rules for the tool

The full list is `docs/working-principles.md`. The ones work most often drifts from:

1. A fix found on one bill is a change to the method, so every later bill gets it.
2. Scope is U.S. federal legislation. State material is kept and labeled as state, never deleted.
3. The tool states current law only. A statement of law carries a passage, quoted word for word and read in full, from the authority it cites, supporting it at the same strength. Never cite from memory or a search snippet; never strengthen a hedge.
4. Never invent arguments, reasons, facts, numbers, dates or citations. If something is unknown, say so.
5. Show with a label rather than hide. A finding that cannot yet be confirmed stays visible with what it lacks said plainly. Reading level is a goal, not a gate: nothing is withheld for how it reads.
6. Suggest, do not assert. Inferred interests and who may care are suggestions; who has said so is named with the source. Never attribute intent. Conflicts of interest name people, in clear but careful language.
7. Never sacrifice depth for speed. Speed comes from running steps in parallel and streaming results.
8. Plain language reads at about a 7th-grade level. Nothing the tool writes, and nothing written in this repository, uses an em dash or an en dash.
9. Opus does all building work, mechanical work included. A cheaper model only for a batch the project lead has agreed to, with the reason recorded.
10. Every plan, spec and instruction is explicit and complete enough for someone who has not seen the conversation: terms defined, files named by path, decisions attributed, proposals marked.

## Cost and time

- After every run of the example bills, compare its cost and time with the previous run and report any rise. A small bill should be fast and cheap. Measure where the time goes before proposing a change.
- Batch paid test runs rather than running each change alone.
- Estimate long or costly work before starting it, and match effort to the version being built.
- Nothing undecided blocks the build: hold it, mark it open, carry on with the rest.

## Repository

1. The repository is private and stays private (see "Before anything is made public" in `README.md`).
2. Finished work goes straight to `main` on GitHub (`https://github.com/JamieJoyce/legislative-red-team`): no pull request, no waiting for review. Unfinished work goes on a pushed branch so continuous integration runs first. Nothing lands with a failing check.
3. **Ship** with `cast flow run change` (the session's Ship button). It runs `.codecast/flows/change.cast`: the full check (`tools/line_check.sh`), an independent review, a rebase onto `main`, then `tools/ship.py`, which pushes, waits for continuous integration, and publishes `public-site/` to `JamieJoyce/legislative-red-team-demo` (demo.legislation.societylibrary.org since D205) when it changed. Last it deploys the tool to its host, Fly.io, from the checked commit (`fly deploy`, D191; Fly is never given access to GitHub), and waits for the hosted site's health check. `python3 tools/ship.py --publish` publishes the site alone.
4. **Version 2** (M3, M4) lives on the `version-2` branch and is pushed there, but never merged into `main` or published until the project lead has reviewed it. The Ship flow refuses it.
5. **Keys.** Never commit keys, tokens or passwords. Each key lives in an environment variable or its own untracked file at the repository root (`.lrt-api-key` and the others `api/keys.py` names), read only at the moment of use. A key the project lead hands over is saved to its file, never committed or published.
6. Official texts and source files are never edited. A correction is a new file.
7. Every change to the knowledge index leaves `knowledge-index/tools/validate_index.py` passing. After a deliberate change to its inputs, run `python3 knowledge-index/tools/rebuild.py --write`, then the full check, and commit inputs and rebuilt index together.
8. Keep documents true. When a change makes `README.md`, `CLAUDE.md`, `docs/working-principles.md` or a plan in `docs/` wrong, fix it in the same commit.
9. Scratch work goes in `work/` or `tmp/`, which git ignores. Leave nothing there anyone will need.
10. **Parallel sessions share this checkout.** Stage files by explicit path and check the staged list before committing.
11. **Worktrees.** Data git ignores on purpose (the current-law corpus, stored official texts, the object store) lives in the main checkout's `var/`, found from any worktree by `infra/paths.py`. Never `git worktree remove --force`: list what the worktree holds that git does not track (`git status --ignored --short`), move anything not disposable, then remove it without `--force`.

## Checks

Run `python3 tools/check.py` before every commit (`--fast` skips the two slow index checks while working). It prints PASS or FAIL for each of twelve checks. All but `web api` and `web app` need only Python 3.9 and git; those two need the project virtual environment, var/venv (`pip install -r api/requirements.txt`) and Node with `npm ci` in `app/`, and say what is missing.

1. **tests**: everything in `tests/`. Add a test with every piece of code, and a permanent test for every confirmed error.
2. **dash lint**: no em or en dash in project-written files (`tools/lint_text.py`).
3. **design tokens**: `app/design/tokens.css` and `tokens.ts` match `app/design/tokens.json`, and color pairs meet their contrast floor.
4. **demo site**: `demo/legislative-red-team.html` and `public-site/` are exactly what `demo/` produces (`tools/check_site.py`).
5. **index build**: the committed knowledge index is what its inputs produce (`knowledge-index/tools/rebuild.py --check`).
6. **index valid**: every record has its required fields, and every quote and cue appears word for word in its source.
7. **library build**: the pattern library is what the 331 originals, the merge's output and the held list produce, with the 331 unchanged.
8. **routing**: the routing of records to knowledge stages is what the records and stage map produce (`knowledge-index/tools/route.py --check`). Which stages each pipeline step reads is `READS` in `api/pipeline.py`.
9. **web api**: the HTTP routes in `api/web.py` (`tests/web_api_check.py`, `tests/web_amend_check.py`).
10. **web app**: `app/` type checks, passes its tests and builds (`tools/check_app.py`).
11. **demo frozen**: `demo/` and `public-site/` match the hashes in `tools/check_demo_frozen.py`.
12. **methods**: no step prompt, method constant or method function changed without an approval naming a decision with the project lead's words (`tools/check_methods.py`, `docs/methods-approved.json`).

Install the git hooks once per clone with `bash tools/install-hooks.sh`, so a commit runs the fast check first. Continuous integration (`.github/workflows/ci.yml`) runs the same check on every push. Never commit with a failing check.

## The demo

The demo is finished and frozen. `demo/`, `public-site/` and the public repository `JamieJoyce/legislative-red-team-demo` change only on the project lead's explicit request, recorded in `docs/decisions.md` with new hashes in `tools/check_demo_frozen.py`; tell them every line that will change first. Build steps are in `demo/DEMO-INVENTORY.md`. All other work goes into version 1 (`api/`, `app/`, `knowledge-index/` and the rest), which reads the demo but never edits it.

## Where to start

Read `README.md`, `docs/roadmap.md` ("Where things stand" says what is built), `docs/working-principles.md`, then `docs/decisions.md`, which is the newest word. Version 1 is M0, M1, M2, M5 and M6; version 2 is M3 and M4. A milestone is finished when every "Done when" check of it passes.
