# Decisions log

> This is the public copy of the project's decisions log. In the private log each decision records the project lead's own words; here each is a summary of what they directed (D209).

This file records each decision the project lead makes on a question the other documents list as open, with its date and its effect on the order of work. It is the newest word: where `docs/roadmap.md`, `docs/build-plan.md` or `START-HERE.md` (also saved as `docs/HANDOFF-DEMO-ROADMAP.md`) still call one of these questions open, this file settles it. Add new decisions at the bottom. Never rewrite an old entry; if a decision changes, add a new entry that says which one it replaces.

"The project lead" is Jamie Joyce (GitHub: JamieJoyce). "The roadmap" is `docs/roadmap.md`. Milestone names (M0 to M6) are defined there.

## November 13, 2026

These four decisions were made by the project lead in a Claude working session on November 13, 2026, in answer to four questions Claude asked before starting the build.

### D1. The tool's code lives in the private repository for now

**Question.** The project lead asked for the software to be published on GitHub. The repository's own rules say it must stay private, because it holds copyrighted source texts and unreviewed claims about named people. Where does the tool's code live?

**Decision.** Build in the existing private repository, `JamieJoyce/legislative-red-team`, on a working branch. What goes public, and when, is decided later.

**Effect.** Nothing changes in `README.md`, "Before anything is made public". No new public repository is created for the tool's code. The public demo site is a separate matter and keeps its own plan (section 4 of `START-HERE.md`).

### D2. Build the shared foundation first, then choose the architecture from measured scores

**Question.** `START-HERE.md` says the architecture is to be rethought, likely as an agent with evals and a constitution. The roadmap's M1 still describes a staged pipeline (classify, section review, skeptic review and so on). Which is built first?

**Decision.** Build the parts both designs need first. Then choose between the staged pipeline and the agent design from baseline scores measured on the evaluation set.

**The parts both designs need** (each is specified in the roadmap, M1, at the step named):

1. Intake for pasted and uploaded text, and the section tree with stable paths (M1, step 4).
2. Analysis schema version 1 and the analysis records (M1, steps 2 and 3).
3. The eight gates listed in the roadmap under "How version 1 is checked" (M1, step 8).
4. The job runner with checkpoints and retries (M1, step 1).
5. Cost and time measurement, and the per-analysis budget (M1, step 11).
6. The evaluation runner connected to the tool's own code (M1, step 12).
7. The plain single-prompt review (M1, step 5), because it is the baseline both designs are measured against.

**Effect.** M1, step 6 ("Build the pipeline steps") is not started until the baseline is recorded and the project lead has chosen the design. This settles open decision 3 in section 6 of `START-HERE.md` as to order. The scope of the agent design itself is still to be written when that choice is made.

### D3. Finish every step of M0 before any engine code

**Question.** The roadmap puts all of M0 before any engine code. M0 includes a current-law review of all 13,670 index records, which is a large model spend. May engine work start while that review runs?

**Decision.** No. Finish every M0 step, including the full current-law review (step 5) and the merge into the 331 patterns (step 9), before writing engine code.

**Effect.** The order of work is M0 steps 1 to 12 in order, then the shared foundation in D2, then the architecture choice, then the rest of M1. `CLAUDE.md`, "Where to start", item 3 applies with no exception.

### D4. The tool runs on the project lead's Mac while it is being built

**Question.** The roadmap lists hosting and budget as open and needed before M0. Where does the tool run during the build?

**Decision.** On the project lead's Mac, with PostgreSQL running locally and an API key file that only the project lead creates. A cloud provider is chosen when there is something to deploy.

**Effect on M0, step 2 ("Set up the environments").** The local environment is built now: PostgreSQL with full-text search and pgvector, local content-addressed file storage, and a daily local backup. The staging and production environments wait for the cloud decision, so the M0 check that depends on them is met locally until then. The monthly spending ceiling is still open. Until the project lead sets one, the working limit is the $100 a month of API credits recorded in `evaluation-set/COSTS.md`, and the evaluation runner's `--monthly-cap` default enforces it.

### D5. The stack is the one the build plan proposes

**Question.** The roadmap lists the stack as open: "TypeScript and React front end, Python API and workers, PostgreSQL. Confirm, or name a preference."

**Decision.** Confirmed by the project lead on November 13, 2026: a TypeScript and React front end, a Python (FastAPI) API and workers, and PostgreSQL, as set out in `docs/build-plan.md`, "Target architecture".

**Effect.** M0, step 3 (design tokens) and all later code use this stack.

### D6. The spending ceiling is set when M0, step 5 is costed, not before

**Question.** Does a model-spending budget need to be set now?

**Decision.** No (project lead, November 13, 2026, on Claude's advice). M0 steps 1 to 4 spend nothing on models. Before M0, step 5 (the current-law review of every record) starts, Claude gives the project lead a cost estimate for it, built from the record counts and the prices in `evaluation-set/COSTS.md`, and the project lead sets the ceiling then. Until then the working limit stays at the $100 a month of API credits.

### D7. API credits are dealt with when the tool is ready for public use

**Question.** D6 said a spending ceiling would be set when M0, step 5 was costed. Is that still needed?

**Decision.** No (project lead, November 13, 2026). This replaces D6. The current-law review and the rest of M0 run inside Claude sessions under the project lead's subscription, with helper agents, the same way the knowledge index was read and checked. They use the plan's usage allowance, not API credits. API credits and a spending ceiling are taken up when the tool is ready for public use.

**Effect.** M0, step 5 needs a work plan, not a cost estimate. See D8 for the plan. One thing still uses the API before public use: the evaluation runner (`evaluation-set/runner/`), which is limited to the existing $100 a month of credits by its own `--monthly-cap` setting.

### D8. Inside M0, the merge into the pattern library comes first, and current law is checked at the point of use

**Question.** The roadmap puts the current-law review of all 13,670 records (M0, step 5) before any merging into the 331 patterns (step 9). The project lead raised a concern on November 13, 2026 that the work had drifted from the purpose of reading the sources, which was to find new patterns and enrich the existing ones, and that the patterns had still not been integrated.

**Decision.** Rewrite the plan around the pattern merge (project lead, November 13, 2026). This changes the order inside M0 that D3 required. D3 still holds in that all of M0 is finished before any engine code.

**Effect.** The plan is `docs/m0-merge-plan.md`. It replaces the earlier draft plan for step 5, which was removed. Steps 5 to 9 of the roadmap are all still done, inside the merge, as section 2 of the plan sets out. A statement of law is checked against a modern authority when it is about to enter a pattern or a technique. Statements of law that enter neither stay unreviewed and can never be shown as law.

### D9. Records that are techniques, not law, go into a techniques index

**Decision.** Project lead, November 13, 2026: the project lead observed that records which are not law but describe techniques are useful to collect in an index of their own. Records that state no law but describe how to draft or how to examine a bill are kept and built into a techniques index (`docs/m0-merge-plan.md`, sections 5 and 6).

### D10. The evaluation set is worked on alongside the merge

**Decision.** Project lead, November 13, 2026. Processing the records also serves the evaluation set, and the two run in parallel (`docs/m0-merge-plan.md`, section 9). The existing eval materials in `evaluation-set/` guide the work: the sizing study's labels and mechanisms are reused, and the test-writing and review briefs set the standard for the new briefs.

### D11. Build this work for agents

**Decision.** Project lead, November 13, 2026: the project lead asked that the work keep in mind that agents will probably be built for this process. Each kind of work in the merge is written as an agent brief with input and output schemas and tested examples, and the library is written for lookup by an agent (`docs/m0-merge-plan.md`, section 10). This is consistent with D2, which leaves the choice between the staged pipeline and the agent design to be made from measured scores.

### D12. A regulatory capture group is added if the full reading supports it

**Decision.** Project lead, November 13, 2026, after asking whether records support it. The evidence found is in `docs/m0-merge-plan.md`, section 12, point 1. The group is settled by the wave 1 reading and shown in the wave 1 report.

### D13. New patterns enter the library after independent review, without a stop for the project lead

**Decision.** Project lead, November 13, 2026, approving that the work continue on this basis. Each wave's report lists the new patterns and groups.

### D14. An outside reviewer is a long-term step

**Decision.** Project lead, November 13, 2026: having someone such as a legislative drafter read a sample of merged patterns would be valuable in the long term, but the project lead directed that the work not stop for it now. The work does not wait for one.

### D15. Standard links are kept but not referenced

**Background.** In the pilot, the tagging agent declined to link a drafting rule to a pattern where the record gave the rule and described no failure. The project lead asked whether those links were useful to collect. Claude added a "standard" link for them and re-tagged the batch (29 of 80 records gained one).

**Decision.** Project lead, November 13, 2026: do not erase them, but do not reference them; the original decision to decline those matches was right.

**Effect.** The tagger keeps recording standard links. They are stored apart, in `knowledge-index/merge/standard-links.jsonl`, and the pattern library does not read or cite them. **Superseded in part by D39, November 14, 2026:** the project lead decided that general drafting issues are worth highlighting to improve the quality of legislation, so these links are now read, as drafting notes for the professional reader rather than as findings. They are still never cited as evidence that a measure fails. A pattern entry cites a record only when the record describes the failure or adds to it. If the tool later needs to cite a drafting-manual rule for a finding about drafting form (working principle 3.14), this file is where those citations are, and using it is a new decision.

### D16. A failure counts as pattern evidence wherever the source found it, if a bill could repeat the mechanism

**Background.** In the pilot's spot-check the two tagging models disagreed on whether 12 of 60 records were pattern evidence. Most of the disagreement was one question: does a failure count when the source describes it in judge-made law or as a policy outcome, not in the wording of a statute? Example: English courts of equity protected a wife's invested wealth and never her earnings, until the Married Women's Act of 1870 (Freund, 1917).

**Decision.** Project lead, November 13, 2026: the project lead judged that counting such failures makes sense. The test is whether a federal bill could repeat the mechanism.

**Effect.** `knowledge-index/agents/tagger/BRIEF.md` states the test, and six of the disputed records were added to its worked examples. Each pattern entry records where its failures actually arose (`provenance`). Material from outside the United States illustrates a type of failure only; it is never a drafting norm or a statement of law.

### D17. Policy-outcome failures are patterns for the Bigger Picture section

**Decision.** Project lead, November 13, 2026: the project lead stated that policy outcomes are among the kinds of loopholes the tool is also looking for, and that they are relevant to the Bigger Picture section.

**What already guides this.** Three things in the repository say what the Bigger Picture section is: the project lead's original description (`knowledge-index/feedback/user-messages-verbatim.md`, turn 8, which asks what context the legislation is missing from the broader picture of the topic its issue falls within, even if it achieves its stated purpose); working principle 3.7; and working principle 3.15 ("A limit that every law of the same type shares belongs in the bigger picture, not in the findings"). The demo's data shape for the section is in `evaluation-set/runner/prompts/p1.txt`, line 49: the larger issue, a lead sentence beginning "Even if this worked exactly as written,", and a map of the parts of the larger issue marked reached, partly, untouched or named. No document says when a newly found pattern belongs in that section.

**The rule now used (proposed by Claude, built from the three sources above; the project lead may change it).** A pattern is `bigger_picture` when the failure would remain even if the bill worked exactly as written: it lies in what the policy leaves untouched in the wider issue, or in how people, firms or governments respond to it. A pattern is `text` when the failure can be seen in the bill itself: its words, its structure, or something it omits. Every record tagged as pattern evidence gets one of the two.

**Still open after these decisions** (from the roadmap, "Needed before M0"): who reviews the evaluation set.

### D18. Push to GitHub as work is finished, with no pull request

**Decision.** Project lead, November 13, 2026: the project lead directed that work always be pushed to GitHub on the JamieJoyce account and always shipped as code is completed, with no pull requests, because this is a fast-moving project.

**Effect.** This replaces repository rule 2 in `CLAUDE.md`, which said never to push directly to `main` and that the project lead merges. Claude now pushes each finished piece to `https://github.com/JamieJoyce/legislative-red-team` and merges it into `main` itself, without opening a pull request and without waiting. Two things do not change. `python3 tools/check.py` must pass before anything is committed, and nothing unfinished reaches `main`. Continuous integration was changed on the same day to run on every push, `main` included, because a run on a working branch is no longer the last check before `main`. Unfinished work still goes to a branch and is pushed there first, so it is checked before the merge.

**How the push is authenticated.** GitHub Desktop had already stored a token for the GitHub account `JamieJoyce` in the Mac's login keychain. On November 13, 2026 that token was copied into git's own credential store, so `git push` works without a prompt. The token itself was never read or written into any file in this repository. If pushing ever stops working, sign in again in GitHub Desktop.

### D19. The public demo is published on the JamieJoyce account, at a Society Library domain

**Decision and action.** Project lead, November 13 and 14, 2026. This carries out the hosting decision recorded in `docs/HANDOFF-DEMO-ROADMAP.md`, section 4.

**What was done.** The project lead created the public repository `JamieJoyce/legislative-red-team-demo`, pushed the built site to it ("Add the Legislative Red Team demo site", November 13, 2026 at 22:56 UTC), and added and corrected a `CNAME` file over three commits ending November 14, 2026 at 01:56 UTC. GitHub Pages serves the `main` branch root and reports the build as finished. The site is reachable at https://legislation.societylibrary.org/.

**Checked on November 14, 2026.** The `index.html` that the domain serves is byte for byte the one committed in `public-site/`: all three of the file in the public repository, the file served over the domain and the file here hash to the git blob `99ff5412a2dcc6057b983dfdf87eec44a417cadd`. The published site therefore carries the Society Library logo and the "What comes next" section.

**What the public repository holds.** Two files, `index.html` and `CNAME`. Not `src/`, `docs/`, `README.md` or `.nojekyll`, which `public-site/` also holds. This is consistent with the hosting decision, which called for the HTML site only, with no extra documents.

**What followed from it.** `demo/make_site.py` did not write a `CNAME`, so publishing the package to that repository would have deleted the one file that holds the custom domain. It writes it now, from `demo/public-CNAME`, and the generated file is byte for byte the one already in the public repository (git blob `fce02985`). No license has been chosen for the public repository, which item 7 of "Before anything is made public" in `README.md` leaves to the project lead.

**No new material was disclosed.** Before this was checked, the site at a personal GitHub Pages site was fetched and compared with `public-site/index.html`. The only differences were the logo, its two lines of CSS and the "What comes next" section. Every bill analysis and every conflict-of-interest finding about a named person was already public, in the same bytes, at that address.

### D20. Opus does every kind of work, mechanical work included

**Question.** Rule 8 of `CLAUDE.md` and rule 9.5 of `docs/working-principles.md` said to use cheaper models (Haiku, Sonnet) for mechanical work and to keep the strongest model for architecture, analysis and checking. Does that still hold?

**Decision.** Project lead, November 13, 2026: the project lead stated a preference for Opus. Opus is the model for every kind of work on this project, mechanical work included. A cheaper model is used only where the project lead agrees to it for a named batch of work, and the reason is written down with it.

**Effect.** This replaces rule 8 in `CLAUDE.md` and rule 9.5 in `docs/working-principles.md`, where the wording it replaced is kept on the record. Four other documents carried the old split and were changed to match on the same day: `docs/roadmap.md` (the "Builder" row), `docs/build-plan.md` ("Open questions", item 1), `docs/HANDOFF-DEMO-ROADMAP.md`, and `docs/m0-merge-plan.md`, where the tagging of all 13,670 records (section 7, pass 1) was assigned to Sonnet and Haiku and is now Opus. `docs/roadmap.md` and `docs/HANDOFF-DEMO-ROADMAP.md` are exports of the project lead's own Claude docs, so the same edit is needed there.

**What follows from it.** Usage under the project lead's subscription will be higher for the merge than the plan's first version assumed, and the merge is the largest piece of model work left in M0. The pilot's own evidence supports the change: the two cheaper tagging models disagreed about 12 of 60 records (D16), and the sample check in pass 1 was already Opus re-reading what a cheaper model had tagged. The sample check stays, as a second Opus run that does not see the first tags.

### D21. The codebase is Claude's to change

**Decision.** Project lead, November 13, 2026: the project lead placed the codebase in Claude's hands to modify as Claude sees fit. Refactors, deletions, cleanups and simplifications are implementation details and entirely up to Claude's judgment as the collaboration proceeds.

**Effect.** Claude decides how the code, scripts, tests, folder layout and generated files are built, and changes or deletes them without asking first. A refactor, a rename, a simpler way of doing the same thing, a file removed because nothing reads it any more: each is done and then reported in the commit message and in the session, because the project lead reviews by demonstration and not by reading code. `CLAUDE.md` has a new section, "What Claude decides", and `docs/working-principles.md` a new rule 9.8.

**What this does not cover,** because other rules and decisions put it with the project lead or forbid the change outright:

1. What the tool does and the order it is built in: the milestones and steps in `docs/roadmap.md`, anything the roadmap marks as proposed, and every question it lists as open.
2. The material the tool rests on. No pattern leaves the knowledge index and no detail is cut to save space (working principles 2.1 and 2.3). Source and official texts are never edited; a correction is a new file (`CLAUDE.md`, repository rule 4).
3. The record of how the project got here: the feedback evidence in `knowledge-index/feedback/` and the entries in this file stay as they were written. A decision that changes is replaced by a new entry, never rewritten.
4. The strength of the checks. A check is never weakened or removed to make a change pass. Adding a check, strengthening one or rewriting how it works is implementation, so it is Claude's call.

### D22. Tagging in the merge runs on Sonnet

**Question.** D20 made Opus the model for every kind of work, and its effect on `docs/m0-merge-plan.md` was that pass 1, the tagging of all 13,670 records, moved from Sonnet and Haiku to Opus. Claude put that one pass back to the project lead, because it is the largest piece of model work left in M0 and the usage it costs is the project lead's to spend.

**Decision.** Project lead, November 13, 2026: allow Sonnet for tagging. Pass 1 of the merge runs on Sonnet, for every wave and every source. Haiku is not used. This is the "named batch of work" that D20's exception provides for, and it is the only batch agreed so far.

**Effect.** `docs/m0-merge-plan.md`, section 3 and section 7 pass 1, say Sonnet. Everything else stays on Opus under D20: passes 2 to 6, the briefs, the merging, the checking and the code. `CLAUDE.md`, rule 8 names this exception, so a later session reading the rule knows it exists.

**What guards it.** Two things already in the plan do their original job again. The sample check in pass 1, where Opus re-tags 150 records a wave without seeing the first tags, is a comparison across two different models. The thresholds that follow it (disagreement on more than 10 percent of the sample for the roles `pattern_evidence`, `statement_of_law` and `technique`, or more than 15 percent for the pattern match) correct the brief and re-tag the wave. The pilot measured that kind of disagreement between two cheaper models at 12 of 60 records (D16), so it is the thing to watch. If Sonnet crosses a threshold on wave 1, the brief is corrected and the wave re-tagged before the merge goes on. If it crosses again after that correction, Claude brings the model choice back to the project lead instead of re-tagging a third time.

### D23. The old public site is brought up to the current build, not retired

**Decision.** Project lead, November 14, 2026, asked whether to update or retire the earlier public location, directed that it be updated.

**Background.** The demo had been published twice. `JamieJoyce/legislative-red-team-demo` serves the current build at https://legislation.societylibrary.org/ (decision D19). `a repository on a personal GitHub account` is the earlier location, still public at a personal GitHub Pages site and it still served the build from before the Society Library logo and the "What comes next" section. Two public copies of the same site with different content invite a link to the wrong one.

**What was done.** The package `public-site/` was copied into that repository, every file except `CNAME`, and pushed as the `a personal GitHub account` account (commit `bb7bbc7`, November 14, 2026 at 06:46 UTC). Four files changed, `index.html`, `src/template.html`, `src/check_style.py` and `README.md`, and `.nojekyll` was added. GitHub Pages rebuilt in 37 seconds and both addresses now serve the same bytes: git blob `99ff5412` for `index.html`, confirmed by fetching both.

**Why `CNAME` was held back.** That file is what claims the custom domain. A second repository claiming `legislation.societylibrary.org` would break it. The old repository has no `CNAME` and its Pages has no custom domain, which was checked after the push, along with the live domain still answering from the other repository.

**What it changes in which files.** Nothing in this repository. The change is in the public repository `a repository on a personal GitHub account`, which this repository does not contain. `docs/where-things-are.md`, section 4, records both published locations.

**Still open, and the project lead's.** Neither public repository has a license, which item 7 of "Before anything is made public" in `README.md` leaves to the project lead. Whether the earlier location should eventually redirect to the domain, or be retired, is also open: updating it settled the content, not the question of two addresses.

### D24. Open: whether the analysis says what other law already covers

**Question.** Project lead, November 14, 2026, reading the Surveillance Accountability Act analysis, asked whether some of the bigger picture items fail to take into account that the loopholes left open may be addressed elsewhere. The two items named were the undefined term "the government", and the absence of any duty on companies that collect or sell personal data.

**Answer to the question itself.** Yes, and by design. `docs/roadmap.md` line 146 says that in version 1 the interaction layer "works from the measure's own text and the index's current-law rules", with the current-law engine deferred to M3. The analysis also says so about itself: finding S17's inquiry block ends "Statute citations are given so they can be checked; the sections themselves were not opened in this pass."

**What was done.** Those sections were opened. `docs/existing-law-saa-bigger-picture.md` holds the research, with every quoted provision fetched as official text from govinfo.gov and read in full at the quoted passage. The short version:

1. On "the government": a federal-only reading leaves state and local agencies bound by the Fourth Amendment, suable under 42 U.S.C. 1983, and covered by the Wiretap Act, the Stored Communications Act, the pen register statute and the Driver's Privacy Protection Act, each of which names States and their subdivisions in its own text. 18 U.S.C. 2711(4) is the closest drafting model, four sections from where the bill inserts section 3119. What a federal-only reading would actually lose is the bill's three additions on top of that floor: the third-party data rule, the limit on facial recognition and plate readers, and any constraint on purchases from brokers. So the map's "partly" is right but its note reads as a larger gap than the law leaves.
2. On collectors and sellers: the foreign half of the note is now too absolute. 15 U.S.C. 9901, enacted as Division I of Public Law 118-50 in April 2024, already makes it unlawful for a data broker to sell personally identifiable sensitive data to a foreign adversary country or an entity controlled by one. It is narrow: four countries, brokers only and not first-party collectors, a defined data list, and Federal Trade Commission enforcement with no private right. An executive rule, 28 C.F.R. part 202, reaches six countries and conditions brokerage to any foreign buyer. Domestically the note holds up: no comprehensive federal statute exists, only sector law for consumer reports, financial records and motor vehicle records.
3. A finding in passing: 15 U.S.C. 9901 defines "foreign adversary country" by cross-reference to 10 U.S.C. 4872(d)(2), which held the country list in the 2023 edition. Later defense authorizations moved that definition to 4872(f)(2), and subsection (d) is now "Delegation". Both versions were verified. This is the renumbering failure mode that `docs/roadmap.md` step 310 describes, sitting in an enacted statute.

**Still open, and the project lead's,** because `docs/roadmap.md` line 146 assigns this capability to M3 and marks the version 1 behavior proposed:

1. Whether the bigger-picture map gains a field for law that already covers a gap, and whether it lands in version 1 or waits for M3.
2. Whether a "reach" label is measured against the bill alone, as it is now, or against the whole body of law a reader faces. The two give different answers for both items above.
3. Whether a cross-reference that rots after enactment becomes a knowledge index pattern. The library has none.
4. Whether the Mapp v. Ohio quote in the research note is re-verified against the official reporter before any of this reaches the tool's output. Working principle 2.3 requires it, and this machine could not read the reporter PDF.

**What it changes in which files.** Nothing in the analysis or the index yet, because items 1 and 2 above are the project lead's. It adds `docs/existing-law-saa-bigger-picture.md` and this entry.

### D25. A claim that the law supplies nothing is checked against the law before it is made

**Decision.** Project lead, November 14, 2026, after reading `docs/existing-law-saa-bigger-picture.md` (decision D24): the project lead directed that a cross-reference that rots after enactment be added to the pattern library, noting that it is also a very nuanced item for the legislative red-teaming tool to point out. The project lead further directed that, in general, the tool have a step so that when a loophole, a red flag or an apparent drafting gap is flagged that could be read as implying an absence elsewhere in the legal code, the legal code is actually examined, as was done here, to make sure a specific case is not overstated. The project lead asked Claude to review where in the methodology this review step would be most appropriate, and called it incredibly important. The project lead also asked for the two Surveillance Accountability Act items to be amended and for the demo to be updated on GitHub. This closes open items 1 and 3 of D24 and leaves items 2 and 4 open.

**Where the review step goes, and why.** Claude was asked to pick the place. The claim at issue is a claim of absence: the measure "does not require", "places no duty", "nothing stops", or a bigger-picture row marked untouched. Such a claim is a statement of law in the negative, and the three integrity gates for statements of law cannot hold it, because a claim that no provision exists has no passage to quote. That is the hole, and it is why this is a gate and not only a step. It lands in three places:

1. **A new pipeline substep, 6.10 of M1 in `docs/roadmap.md`,** "Check every claim of absence against the code". It runs after substep 9, stakeholders and bigger picture, so that it sees the map's claims as well as the findings and the inquiry answers, and before substep 11, writing, so that a correction lands before any reader sees the text. The old substep 10, writing, is now 11. It searches the United States Code, the Statutes at Large, the Code of Federal Regulations and the rule library for a provision that supplies the missing rule, including one that binds a different actor or covers part of the ground; records the search terms, sources and date whether or not anything is found; reads anything found in full from an official source; and then rewrites the claim to what survives, drops it if a provision displaces it, or lets it stand with the record that nothing was found. The reach label on a bigger-picture row is set from this step's result. Where the same overstatement recurs across measures it becomes a check question on the pattern that produced it, under standing rule 1.1.
2. **A new gate, the ninth in "How version 1 is checked" in `docs/roadmap.md`,** so a result is held back until the search has been run and recorded. M1 step 8 now says nine gates, and M1's "Done when" has a matching line.
3. **Working principle 3.16 in `docs/working-principles.md`,** which is the binding form of the rule, and a new pass 5 item 9 in `docs/m0-merge-plan.md`, so the same check applies to the library's own entries and not only to an analysis of a measure.

**Why not elsewhere.** Substep 6.5, interaction and interpretation, is the natural-looking home, but the roadmap marks its version 1 behaviour proposed and defers the current-law engine to M3, so a check placed there would not run in version 1 at all. Substep 6.8, specific inquiry and research, runs only on critical findings and uses web search, while a claim of absence can sit in any finding at any severity and has to be checked against primary law. Substep 6.7, the skeptic review, sees one finding at a time and not the bigger-picture map, which is where both of the project lead's examples came from.

**The pattern.** `knowledge-index/merge/candidate-patterns.json` is created, which `docs/m0-merge-plan.md` section 6 item 2 already specified and nothing had yet written. Its first entry is `cross-reference-rot`, "Cross-reference that rots after enactment": a law borrows a definition or a list by citing a numbered subdivision of another law, the borrowing is correct at enactment, and a later law restructures the cited provision so the citation reaches different words or nothing. Neither law's substance has to change and the borrowing law is never amended, so nothing in its own text shows that its reach has moved. The entry names why it is distinct from the three nearest existing patterns, which pass 6 must confirm: `broken-circular-or-chained-cross-reference` is wrong when drafted, `incorporation-by-reference` needs the cited content to change, and `drafting-slip-with-substantive-effect` is an error in the measure under review. Its documented case is 15 U.S.C. 9901, which defines "foreign adversary country" by citing 10 U.S.C. 4872(d)(2); that subdivision held the four-country list in the 2023 edition and now holds a delegation provision, the list having moved to 4872(f)(2). Both versions were read in full from govinfo.gov. The entry carries no record ids, because no record in `records.jsonl` produced it, so section 6 item 4 of the merge plan gains a fourth `origin` value, "new, found in analysis". `knowledge-index/existing_patterns.json` is untouched, as the merge plan requires.

**What changed in the demo and the live site.** `demo/research_add.json` gained the pattern and `demo/gen_c.json` its check and fix, so it renders in the Knowledge base with the "proposed" chip and its source, like the other 133 researched patterns. The build now reports 318 patterns, 332 with the conflict types. The `METHOD` list in `demo/template.html` gained the step "Check the absences against the law" between the bigger picture and amend and re-test, and `STANDARD` gained the matching rule for what counts as a finding, so the method the tool shows its users matches the method the documents set out. In `demo/analysis/saa.json`: the bigger-picture note on state and local surveillance now says that the Fourth Amendment, the existing civil rights statute and four chapters of title 18 already bind those agencies, and names the three additions that turn on the undefined term; the note on collectors and sellers now names the 2024 statute and its four limits, and its reach moved from untouched to partly. Findings S1 and S20 carry the same correction, S1b's cost note points at 18 U.S.C. 2711(4) as existing words for the definition it proposes, and S17a's cost note now warns that naming each law by its numbered subdivision is itself exposed to `cross-reference-rot`. The styled text in `demo/style/saa.pro.json` and `saa.plain.json` was rewritten to match, the flattened base regenerated, and the style gate passes with the plain-language average unchanged at grade 7.3.

**Checks.** `python3 tools/check.py` passes all six. The page and `public-site/` were rebuilt with `demo/build.py` and `demo/make_site.py` and match what `demo/` produces.

**Still open from D24, and the project lead's.** Whether a reach label should be measured against the bill alone or against the whole body of law a reader faces, which this decision answers in practice for two rows but not as a rule; and whether the Mapp v. Ohio quote in the research note is re-verified against the official reporter before it reaches any output.

**One thing to mirror.** `docs/roadmap.md` is an export of the project lead's own Claude doc. The same edits, the new substep 6.10, the renumbered writing step, the ninth gate, the M1 "Done when" line and the new standing rule, need making in that doc so the two do not drift.

### D26. Version 2's current-law engine gains a second job: the coverage search

**Decision.** Project lead, November 14, 2026, after asking how a grant paragraph should change given D25: the project lead directed that work continue on developing version two of the platform.

**One thing was flagged before starting.** `CLAUDE.md` says to work through the milestones in order and not to start a later one until every "Done when" check of the current one passes. The current milestone is M0, whose merge is still in its pilot. What was done here is specification for M3, not construction of it, and nothing in M0 was touched or reordered. If the project lead wants M3 built before M0 finishes, that is a change to the build order and belongs in its own decision.

**What was found.** M3 as written could not carry the ninth gate that D25 created. Its seventeen steps, and every section of `docs/spec-current-law-and-amendment-engine.md`, start from a citation in a bill and resolve it into current text. The ninth gate asks the opposite question: a finding says the law supplies nothing, and the tool has to find the provision that would fill the gap, or establish that none was found. There is no citation to resolve, because the claim is that none exists. Roadmap substep 6.5 had promised that "the current-law engine is added in version 2 (M3)", which is what substep 6.10 defers to, so the promise was not being kept by anything actually specified. M4 does not cover it either: its relationship index joins bills to the laws they amend, which is again citation-driven.

**What was added.** The engine now answers two questions, stated in M3's goal paragraph.

1. **Roadmap M3 step 18, the coverage search.** A claim of absence is written as a triple: the actor not bound, the duty not imposed, the subject it would cover. The corpus is searched twice, lexically for the small set of forms a statutory duty takes and then semantically section by section, with the merge's rule library searched first. Every candidate is read in full from an official source and verified by the merge's own two checks, a script for the quote and a separate model for support at the same strength. The output is a record with one of three verdicts, `none_found`, `partial` or `displaced`, never a boolean, and it carries the full provenance chain.
2. **Roadmap M3 step 19, its test corpus,** kept separate from step 16 because the failure it must catch is the opposite one. Step 16 tests whether a shown text is right; this tests whether a negative is trustworthy. Its first six seeds are the cases that produced D25: three positives where a provision exists and must be found, and three negatives where none does and the search must come back empty. Each was found by hand and read in full, so each has a known right answer. Recall and the false-negative rate on the positives and the false-positive rate on the negatives are all reported, and a fall in any blocks a release.
3. **Roadmap M3 step 1 gains a fourth source,** the Code of Federal Regulations as eCFR bulk XML, because a duty an Act leaves out is often carried by a rule. The Surveillance Accountability Act case needed one. Regulations are searched and cited as regulations and never shown as statutes.
4. **Roadmap M3 step 6 gains a substep for `cross-reference-rot`,** the pattern D25 added. The resolver opens every subdivision the measure borrows from and reports whether it still holds what the citing text assumes. Because step 1 loads release points over time, the same check runs across them, so a reference that was right at enactment and severed later is found rather than assumed. That is the one new capability M3 already had the machinery for.
5. **A new section in `docs/spec-current-law-and-amendment-engine.md`, "The coverage search",** with a seventh decision at the top of that file, two further risks and three further open questions.

**The honesty constraint, which drove the design.** A search cannot prove a negative over the whole of federal law. So the tool never writes that the law does nothing. A `none_found` verdict is a dated record of what was searched and how, and the claim it supports is worded to that bound. Two risks are recorded against it: a `none_found` record looks identical whether the search was thorough or badly framed, and the corpus leaves out treaties, executive orders, agency guidance and judge-made law, all of which carry duties. The bounded wording has to name what was searched so that limit stays visible.

**Three questions this leaves open, and they are the project lead's.** Whether the corpus should include executive orders and agency guidance, which the Surveillance Accountability Act case suggests it should, since answering that question properly needed an executive order and a rule made under it. How a `partial` verdict is shown without burying the finding, given that the two amended bigger-picture rows each needed four or five sentences. And whether the wording of a bounded negative comes from a fixed template, which is auditable but repetitive, or from the writing step, which reads better and can drift past the bound.

**The grant paragraph.** The project lead asked how the grant's external-context example should change. The answer given was that the Surveillance Accountability Act half is now stronger and needs rewording, because the site it links to no longer says the supply side is untouched: it says one narrow statute already reaches it and names four limits. The example therefore shows the tool sizing a gap rather than only spotting one, which is the harder thing to do and the thing a one-shot model review does not do.

**What was not changed, and needs the project lead's answer.** The grant's other half cites the Epstein Files Transparency Act, where the bigger-picture row "Records at other agencies: financial, tax, immigration, intelligence, archives" is still marked untouched. Under D25 that row is a claim of absence and has to be checked. It does not survive the check unchanged. 5 U.S.C. 552(a)(3)(A) provides that "each agency, upon any request for records" that reasonably describes them and follows published rules "shall make the records promptly available to any person", and 552(f)(1) defines agency to include "any executive department, military department, Government corporation, Government controlled corporation, or other establishment in the executive branch of the Government (including the Executive Office of the President), or any independent regulatory agency". Both were retrieved from govinfo.gov and read in full on November 14, 2026. So those records are reachable, on request, with exemptions, rather than untouched, and the Act's real gap is that it compels a proactive release on a deadline where the general law only answers requests. The analysis already knows this law well, citing its case law for the privacy ground and describing a suit brought under it, which makes the untouched label harder to defend. It was left alone because the project lead is citing that page in a grant application and the correction changes what a reviewer would see. Whether to apply it now is the project lead's call.

**What changed in which files.** `docs/roadmap.md` (M3 goal, steps 1, 6, 17 to 19 and "Done when"), `docs/spec-current-law-and-amendment-engine.md` (a seventh decision, the new section, two risks, three open questions), and this entry. Nothing in the demo, the analysis or the index changed, so the live site is unchanged from D25. `python3 tools/check.py` passes all six.

**One thing to mirror.** As with D25, `docs/roadmap.md` is an export of the project lead's own Claude doc, so the M3 edits need making there too.

### D27. The analysis schema is built, and the demo's vocabulary wins over the spec's

**Decision.** Project lead, November 14, 2026: the project lead asked to start work on version two of the software and the rest of the milestones.

**What the state of the code actually was.** `api/` and `app/` each held one README saying "Empty until M1" and "pending the stack decision". Nothing of the platform existed. So the rest of the milestones, as the project lead asked, starts from almost nothing, and the first question was what can be built before the project lead answers anything.

**What is blocked, and by what.** Two of the roadmap's own open decisions block work, and they are the project lead's:

1. **Hosting and budget.** The cloud provider, who holds the model API account, and a monthly ceiling for M1 and M2. M0 step 2 is recorded as "Done locally", with staging and production waiting on this. Nothing can be deployed until it is answered. Local development is not blocked.
2. **The front end half of the stack.** TypeScript and React are proposed and unconfirmed, which blocks `app/` and therefore M2. Python and PostgreSQL are settled in practice rather than on paper: every tool in this repository is Python, and `infra/` installs and runs PostgreSQL 17.12 with pgvector. So the API half of the stack needed no answer to proceed.

A third thing is a real dependency rather than a decision. M1 step 6, the pipeline stages, each read "only the knowledge-index records routed to it", and that routing is M0 step 10, which has not started because the merge is still in its pilot. So the stages genuinely wait on M0. M1 steps 1 to 4 do not.

**What was built.** M1 steps 2 and 3, the analysis schema and the analysis records, because every remaining milestone needs them and none of the three blockers touches them.

* `api/schema/001_analysis.sql`: runs, per-stage rows with their own cost, findings, provision links, knowledge-record references, coverage records with their sources and provisions, and bigger-picture rows. Applied to the local database and verified: the DDL applies cleanly, and each gate was tested by trying to write a row that breaks it.
* `api/analysis.py`: the same vocabularies and gate checks in Python, standard library only, so a stage can correct a failing claim before it tries to write it rather than losing a run to a database error.
* `tests/test_analysis_schema.py`: 29 tests. They prove each gate refuses what it should, and they hold the SQL and the Python to each other so the two copies cannot drift.

**The ninth gate is now a database constraint, not a convention.** `Finding` carries `claims_absence` and `coverage_id`, and neither a finding nor a bigger-picture row can be marked shown while the gate is unmet. A bigger-picture row marked untouched or partly needs a coverage record, because its reach label is a claim about law outside the measure. Both are CHECK constraints, so a row that breaks them cannot be written at all. Confirmed against the running database: the untouched row was refused by `row_gate9_absence_is_checked`, a `none_found` coverage record that named a provision was refused by its trigger at commit, and a provision link whose character span did not match the length of its quote was refused too.

**S01 to S11 are now listed.** `docs/spec-data-schema.md` named the range and never said what the stages were. They are the eleven substeps of M1 step 6, in `analysis_stage_def` and in `api/analysis.py`. The count is exactly eleven because D25 added S10; before that there were ten, so the spec's range had been wrong by one since it was written.

**A mismatch found while testing, and how it was resolved.** The spec gave `severity` as "critical, high, medium, low, note". The demo uses critical, significant and minor, across 118 findings on four measures, and carries `confidence` separately as high, medium and low. The spec's list conflated the two and included a value nothing uses. M1 step 2 says the schema "starts from the demo's data shape", so the demo is the source and the spec was corrected, not the demo. The spec's `type` is the demo's `kind`, which is an enum of tradeoff, risk, defect and notice. A test now reads every demo analysis and fails if any value it uses would be rejected by the schema, so this cannot drift back.

**One document was wrong and is fixed.** `CLAUDE.md` said the checks need "Python 3.10 or later". This Mac has 3.9.6 and runs them, so the line said something untrue and would have invited 3.10 syntax that breaks the build. It now says 3.9 or later and records the version in use.

**What this does not decide.** Whether M3 and M4 are built before M1 and M2, which is what building version two would mean taken literally, and which `CLAUDE.md` puts with the project lead because it is the build order. Nothing here commits to either order: the schema is needed first on every path, and the coverage record it carries is the thing M3 step 18 will write. The order, and the two blocked decisions above, are the next things the project lead needs to answer.

**What changed in which files.** `api/schema/001_analysis.sql`, `api/analysis.py`, `api/README.md` and `tests/test_analysis_schema.py` are new or rewritten. `docs/spec-data-schema.md` gains the coverage record, the coverage source and provision tables, the bigger-picture row, the stage list and the corrected vocabularies. `CLAUDE.md` has the Python version fixed. Nothing in the demo, the index or the live site changed. `python3 tools/check.py` passes all six.

### D28. Version 2 waits for review, and M1 steps 1 and 4 are built

**Two decisions, from one message.** Project lead, November 14, 2026: the project lead approved the natural next piece of work. The project lead also asked that version two be developed but not pushed to production until the project lead has reviewed it.

**Version 2 waits for review.** There is no production yet, because nothing is deployed. The only live things are the two public demo sites recorded in `docs/where-things-are.md`, section 4. So the instruction is read as follows, and `CLAUDE.md` repository rule 2 now carries it:

* Work on M3 and M4 goes on a branch named `version-2`, and is pushed there so continuous integration runs on it.
* It is not merged into `main`, and nothing from it reaches either public site, until the project lead has reviewed it.
* Version 1, which is M0, M1, M2, M5 and M6, still merges straight to `main` as rule 2 says.

This is a deliberate exception to D18, which set no pull requests and no waiting for review. It is recorded rather than quietly observed, because a later session reading rule 2 alone would otherwise merge version 2 work without knowing.

Nothing has to be undone. The only version 2 work so far is the specification added by D26, which is documents rather than software and reaches no reader. This decision is about what happens from here.

**What was built, and why this piece.** M1 steps 1 and 4. The pipeline stages, M1 step 6, read the knowledge-index records routed to each of them, and that routing is M0 step 10, which waits on the merge. Steps 1 and 4 do not, so they are the work that can proceed.

1. **The job queue, M1 step 1.** `api/schema/002_jobs.sql` and `api/jobs.py`. The queue lives in the same database as the analysis records, and the reason is worth keeping: a stage writes its checkpoint in the same transaction that records its result, so a crash between the two cannot lose work or repeat a paid model call. A separate queue service would need an outbox or two-phase commit for the same guarantee. The claim is `SELECT ... FOR UPDATE SKIP LOCKED` inside an `UPDATE`, so several workers take different jobs without blocking each other. A worker that stops reporting leaves its lock behind, and the reaper hands the job back with a reason, because a job that vanishes without one is the hardest kind to diagnose.
2. **Intake, M1 step 4.** `api/intake.py`. Normalizes a measure's text, fingerprints it, and builds its section tree with stable paths such as `sec3/a/2/B`. The demo's caps of 1,200 blocks and 60,000 characters are gone and nothing truncates.

**Three things intake had to get right, each found by a test rather than by reasoning.**

* **Quoted language is not structure.** Most bills amend law by quoting the new text, so a bill's text holds its own structure and that of the law it quotes, and they look identical. In the Surveillance Accountability Act they nest: the bill's section 2(a) quotes a whole new section 3119 with its own subsections (a) to (e). Parsing those as units would file the amended law's subsections as if they were the bill's, so a finding anchored at `sec2/a` would be reported against the wrong provision, and the bill's own section 3 would collide with the quoted 3119. The test for inserted language is the quotation mark the drafting manuals require, and it holds across all four demo measures. The first run of this code was against `demo/history/plainai/saa.bill.txt`, a derived file with the quotation marks stripped, where the rule could not fire and produced exactly that failure: paths beginning `sec3119`. The committed tests use `demo/texts/`, which keeps the marks and also records each bill's real nesting depth, so they are ground truth rather than a fixture written to match the parser.
* **A resolution has no sections.** The Green New Deal resolution has seven Whereas clauses and a resolving clause, and each clause numbers its paragraphs from (1) again. Filing them all under one container gave 92 paths of which only 46 were distinct, so two different passages shared a path. Each Whereas clause now gets its own container, `whereas1` to `whereas7`, and the resolving clause is `resolved`.
* **(i) is both the ninth letter and the first roman numeral.** Which one depends on what is open above it: after (h) it is a subsection, inside a subparagraph it is a clause. The first version asked what label follows another without knowing the level, which cannot be answered, and it filed a clause list as a subsection list. The label that follows is now computed per level, so the question has one answer.

**How it is checked.** 48 new unit tests, which need no database. Then `api/schema/verify_schema.sh`, which applies both schema files to a scratch database and runs 17 checks that each constraint refuses the row it exists to refuse: both halves of the ninth gate, a `none_found` coverage record that also names a provision, a search that ran no pass, a provision link whose character span does not match the length of its quote, a duplicate run, a running job with no worker, a failed job with no reason, two workers claiming at once taking different jobs, a checkpoint being rewritten, and the reaper returning a stuck job. All 17 pass. It is not part of `tools/check.py` because that command runs with nothing installed, which is what lets continuous integration run it on a bare machine, and this needs PostgreSQL.

**What changed in which files.** New: `api/schema/002_jobs.sql`, `api/schema/verify_schema.sh`, `api/jobs.py`, `api/intake.py`, `tests/test_jobs.py`, `tests/test_intake.py`. Rewritten: `api/README.md`. `CLAUDE.md` repository rule 2 carries the version 2 exception. Nothing in the demo, the index or the live site changed. `python3 tools/check.py` passes all six.

**Still open, and the project lead's.** The two blockers named in D27 are unanswered: hosting and budget, which blocks every deployment, and the front-end half of the stack, which blocks `app/` and M2. Neither blocks the next piece of M1.

### D29. A stated risk factor is a cue, not pattern evidence, and a cue looks like one

**Date.** November 14, 2026. **Decided by.** The project lead.

**The question.** The merge pilot's round 3 spot-check disagreed on seven records. Three of them were corruption risk factors from Seidman's checklist for legislators: a new programme, a tight deadline or an imminent expiration date; cash dealings or the approval of licences, permits and certifications; and a large financial impact on private interests. Both taggers marked themselves unsure. The brief did not settle it, and what counts as a pattern is the project lead's call, so it went to the project lead with the recommendation that these are cues rather than evidence.

**What the project lead directed.** The project lead directed that it be counted as a cue but still surfaced, and that the interface flag it only as a cue, giving the user the impression of something to take a look at rather than something from which to immediately interpret a rule or meaning.

**What a cue is.** A phrase the pattern library watches for, found in a measure's text, or a factor a source names as making a failure more likely. It says where to look. It does not say what fails or how the wording produces it. The structural test, which the three Seidman records pass, is that the record states no failure mode and gives no fix.

**How the interface keeps a cue from being read as a finding.** Six rules, now working principle 3.17 and 8.5, and in the demo's "What counts as a finding" list:

1. A cue carries no severity and no confidence, and is never counted with the findings.
2. A cue has no field in which a statement about the measure could be written. This is the load-bearing rule: the schema is the guard, not a style convention. A cue holds the matched words, the count, the pattern behind them and the question to ask, and nothing else.
3. The question is the library's own check question, written before this measure was read, so it cannot be a conclusion about it.
4. A cue sits under its own heading below the findings, in body text, with no badge and no card.
5. Its marks in the measure's text are off until a reader turns them on. A finding is pushed at a reader; a cue is offered. A cue whose words already sit under a finding highlight is dropped, because the finding has accounted for them.
6. The path runs one way. A cue examined and found to matter becomes a finding with its own evidence. A finding that cannot be supported is dropped, never softened into a cue, or the tier becomes a place to park claims that failed.

In plain language a cue shows the matched words, the count and the pattern name, and not the library's check question, which is written for an analyst and would fail the 7th-grade reading rule.

**What it changes, in which files.**

* `docs/working-principles.md`: new rules 3.17 and 8.5.
* `docs/m0-merge-plan.md`: the role `cue` in section 5; the shape of a surfacing cue in section 6 item 4; substep 2b of pass 1; test 7a of pass 7.
* `knowledge-index/agents/tagger/BRIEF.md`: the role `cue` and close-match rule 6. `output.schema.json` gains the role. `examples/` gains the three records as examples 30 to 32, which is what pass 1 says to do with records a spot-check disagreed on.
* `knowledge-index/tools/check_tags.py`: a record cannot hold both `cue` and `pattern_evidence`, a cue's links all use `adds: ["cue"]`, and a cue has no novel mechanism.
* `knowledge-index/merge/candidate-cues.json`: new. The three cues, each with the patterns whose check it sharpens, confirmed in pass 2 like any other link. Nothing is in the library yet.
* `demo/template.html`: the cue tier, described below.
* `tests/test_cues.py`: new.

**The demo already had half of this.** The uploader has always matched the library's cue phrases against an uploaded text and marked them with dotted underlines. That mechanism now runs on the four stored measures as well, and it is the tier the three Seidman cues will join when the merge reaches them. On the Surveillance Accountability Act it raises four: `may` in three places, `reasonable` in two, the severability wording, and `publicly available`. Nothing about those matches was written for this measure, and nothing about them says the bill is wrong.

**Round 3 is not corrected by hand.** Neither agent could have applied a rule that did not exist when it ran, so editing their files to the settled answer and reporting that the comparison passes would measure nothing. The brief is corrected and the examples extended, which is what pass 1 says to do. Round 4 re-tags the three batches, and its spot-check decides whether pass 1 is done. It does not start until the second question from D22, whether tagging stays on Sonnet, is answered.

### D30. Tagging in the merge moves to Opus

**Date.** November 14, 2026. **Decided by.** The project lead.

**The question.** Round 3 of the merge pilot failed its spot-check on the role `pattern_evidence` by one record, 12 percent against a limit of 10. Under the rule in D22, a second failure after a correction goes back to the project lead rather than to a third re-tag, so two questions went up: what a stated risk factor is, answered in D29, and whether tagging stays on Sonnet.

**What the project lead directed.** The project lead directed that tagging move to Opus.

**Decision.** Pass 1 of the merge, the tagging of all 13,670 records, runs on Opus, for every wave and every source. This reverses D22 and restores D20, under which Opus does every kind of work here. No batch of cheaper-model work is agreed now. Haiku is not used.

**What Claude recommended, and that this went the other way.** The reading of the seven records on which round 3 disagreed found the model was not the cause in any of them: two were a rule Claude had written too broadly, two were the checker's own borderline calls, and three were the risk-factor question that D29 settled. On that evidence Claude's recommendation on file was to keep Sonnet. The project lead decided otherwise, which is the project lead's call under "Who decides" in `CLAUDE.md`. The recommendation is recorded here because a later session should be able to see that the evidence and the decision pointed different ways, and that the decision governs.

**What it costs.** `evaluation-set/COSTS.md`, measured November 13, 2026, puts Opus at $4 per million input tokens and $20 per million output, against $2 and $10 for Sonnet: twice the price per token for the same work. Pass 1 is the largest piece of model work left in M0, about 171 tagging tasks across the five waves, so this roughly doubles what the tagging costs. It is usage rather than money, because this work runs inside Claude sessions on the project lead's subscription and not on API credits (decision D7). How many sessions it takes is still not known and is not guessed here; the pilot is what measures it.

**What it changes in the check, which is Claude's call and not the project lead's.** The spot-check in pass 1 was designed as a cross-model comparison: Sonnet tagged, Opus re-tagged a blind sample, and a disagreement could come from the brief or from the weaker model. That was the thing D22 named as what made a cheaper tagger safe. With both runs on Opus it is gone, and the check now measures one thing: whether the brief determines the answer. The limits stay at 10 percent for the roles and 15 percent for the pattern match, because two runs of one model agree more readily than two models do, which makes the same number a weaker guard against the model's own blind spots and a stronger signal when it does trip. Tightening them would mean inventing a figure with nothing to calibrate it against. What replaces model diversity is context: the checking agent works blind, from a folder holding only the brief, the schema, the pattern list, the examples and its batch. Every round's report from now on names the models both runs used, so a passing number is never read later as cross-model evidence. This is written into `docs/m0-merge-plan.md`, pass 1, under "What the check measures now".

**What it changes, in which files.** `CLAUDE.md` rule 8 no longer names an agreed cheaper-model batch, because there is not one. `docs/m0-merge-plan.md`: the helper-agent definition in section 3, the pass 1 heading, its model paragraph, and its check. `knowledge-index/merge/pilot/README.md` records that round 4 is now unblocked.

**What it unblocks.** Round 4 of the pilot: the three batches re-tagged with the brief as corrected by D29, then a blind spot-check, then the comparison. That is the last thing standing between the pilot and pass 2.

### D31. A statute struck down is read for its mechanism, and D16 had already decided it

**The question as it was put to the project lead, and why that was the wrong question.** Round 4 of the merge pilot found that forty of the eighty loophole records are Freund's reports of early cases voiding acts, and that three of its four agents raised the same doubt about them unprompted. Claude escalated it to the project lead as an open decision: is a statute struck down as unconstitutional evidence of a failure pattern? The project lead asked what the question meant and what turned on it. Working through that, the answer turned out to be on the books already.

**What the project lead directed.** The project lead asked why this could not be made a recognizable pattern, and what in the project's decision making had stood in the way. After the answer, the project lead approved going ahead.

**Decision.** Nothing got in the way. Decision D16, project lead, November 13, 2026, reads: "A failure counts as pattern evidence wherever the source found it, if a bill could repeat the mechanism." Its own worked example is a failure Freund found in judge-made law. A record reporting that a court voided an act is a failure the source found in a court's decision, so D16 covers it. Where the record says what the legislature did in terms a federal bill could repeat, the record is pattern evidence. Where it is a bare holding with no mechanism, it is a statement of law alone, by D16's own test. No new decision was needed, and this entry records the application rather than a new rule.

**Why the escalation was badly formed.** Claude presented a binary: the class is pattern evidence, or it is a statement of law. Three facts dissolve it, and all three were in the repository when the question was asked.

1. A pattern has no field in which a claim about today's law can be written. Every one of the 331 carries id, name, family, detect, origin, headings, plain, cues, fix and check. Some carry `ex_ai` and `ex_other`, which illustrate the pattern in AI bills and elsewhere, and the 147 candidate patterns carry `cand`, `src`, `url` and `verified`, which say where the pattern was found. None of those states what the law is. A merged pattern adds `cases`, which reports a case as the record reports it, and `law`, which can only point at a rule in the rule library carrying its pass 5 status. So a pattern built from one of these records says that a provision repeats a mechanism, with the check and the fix, and asserts nothing about today's law, because there is nowhere to assert it. (Claude's first statement of this point said the patterns carry ten fields and nothing else, which the test written for it disproved at once: `src` and `url` on a candidate pattern name the case the pattern was found in, for example Lockhart and Duguid on `modifier-scope-after-a-list`. The point survives, because naming where a pattern was found is not a claim about what the law is now. The reason it is written out here is that those citations carry no year, which is what working principles 3.18 and 8.6 below are for.)
2. The route into the pattern library runs through the tag. Pass 3 reads only records carrying a `novel_mechanism` phrase, and the tagger brief sets that field only for records with the role `pattern_evidence`. So the tag is the single gate: tagging the class `statement_of_law` alone would not have reclassified it, it would have kept the mechanism out of the library altogether.
3. Those records would not even have reached the law check. Pass 5, point 8: a statement of law in a record placed in no pattern or technique is not checked, stays `unreviewed`, and cannot be shown as law. The class would have been shelved, not reclassified. Claude's first account of this said the records would fail the law check, which was wrong; they would never have been submitted to it.

**What the evidence showed about the models.** Claude cross-tabulated the eighty loophole records against whether each one states a mechanism. Thirty-five are case reports. Of the thirty-one that state a mechanism, round 4 tagged twenty-three as pattern evidence. Of the four bare holdings, it tagged none. The eight it left out are bulk list entries whose mechanism field holds the boilerplate "A regulation of the described kind was held unconstitutional", and the agent's note on each says exactly that. So Opus had already drawn the right line on its own. Round 3's Sonnet run was the deviant one, and D30 had already retired Sonnet from this pass, so the 25 percent cross-model gap was between a model no longer used and the one now in use.

**What it changes, in which files.** `knowledge-index/agents/tagger/BRIEF.md`: close-match rule 7 states the mechanism test for this class by name, and the count of worked examples goes from thirty-two to thirty-four. `knowledge-index/agents/tagger/examples/`: two records added, `FREUSTANAL17p5-012` (an act allowing a suit after limitation had run; pattern evidence, with the mechanism "statute revives a claim already barred by limitation") and `FREUSTANAL17p5-052` (a bare list entry; statement of law alone). `docs/working-principles.md`: rules 3.18 and 8.6, that a case is a dated account of what a court did and is shown with its year and its out-of-date flag, never as current law. `docs/m0-merge-plan.md`: pass 1 substep 2c, the `cases` field in section 6, a merger rule in pass 4, and a note on what caused round 4's figure. `tests/test_struck_down.py`: the rule, the two examples and the display rules are held by tests.

**What it unblocks.** The loophole batch is re-tagged under rule 7 and compared against round 4 and against the blind checker. Pass 1 of the pilot can then be signed off, which was the one thing waiting.

### D32. No API key until the full tool is ready to run

**The question.** `evaluation-set/HANDOFF-EVALS.md` section 7 step 1 asked the project lead to create a file named `.lrt-api-key` beside the runner, so that `evaluation-set/runner/run.py` could run the Sonnet baseline and the prompt variants over the Anthropic API. That step was the first thing standing between the evaluation package and a measured baseline.

**What the project lead directed.** The project lead stated that the API is not needed yet, and that it is for when the project is ready to run the full tool.

**Decision.** Project lead, November 14, 2026. No API key is created now, and step 1 of section 7 is deferred until the full tool is ready to run. Until then an evaluation run goes through Claude sessions on the subscription, which is how the November 12, 2026 trial was done.

**How this reached the log.** The lead said this in a different session, "Imported: method and demo (claude.ai)", which relayed it here because this session had uncommitted changes to this file. The words above are as that session gave them. If the wording is wrong, the lead should correct this entry; nothing else depends on it.

**What it changes, in which files.** `evaluation-set/HANDOFF-EVALS.md`: section 7 step 1 now records the deferral and names the subscription route, and the budget note for steps 2 to 7 says it applies only once the API is in use. `evaluation-set/runner/README.md` says the key is not created yet. The runner itself is unchanged: `run.py` already fails with a clear message when no key file is present, which is the right behavior for a deferred step.

**What it does not change.** The runner, the 36 tests, the judge and the trial results all stand. Nothing in the merge or in M1 waits on this.

### D33. A close call in a brief is taught by example, not by a rule, and the rule was measured before it was removed

**Not a project lead decision.** This is Claude's call under "What Claude decides" item 4 in `CLAUDE.md`, which puts the strength of the checks and how they work with Claude, and item 1 of the repository rules, which makes the briefs implementation. It is recorded here because `docs/decisions.md` is what a later session reads as the newest word, and because the evidence behind it took six helper agent runs to get and should not have to be got again.

**The question.** Round 5 of the merge pilot passed every role limit and failed the pattern match: the batch tagger and the blind checker disagreed on 4 of 20 records, 20 percent against a limit of 15. All four turned on one question that close-match rule 1 had never answered. Rule 1 says to list a pattern only when the record shows every element of the pattern's plain description, and those descriptions are single English sentences whose clauses are not all of a kind. `constructive-ambiguity` ends "The real meaning is then settled in later disputes"; `uncovered-close-substitute` begins "A rule names one item, asset type or instrument". The first is what follows from the mechanism and the second is part of it, and nothing said so.

**What Claude did first, and it was wrong.** Close-match rule 8 named three kinds of clause (the mechanism, the kind of thing it works on, and what follows) and said the first two had to appear in the record and the third did not. The four disputed records became worked examples, two listing the pattern and two not, and the batch was tagged again as round 6.

Round 6 was worse. On its own blind sample the two runs disagreed on the pattern match for 7 of 20, 35 percent. Rule 8 was named in the reasoning for 5 of the 7, and in opposite directions: it let the batch tagger justify listing a pattern on three records and let the checker justify both listing and refusing on two others. Both agents, independently and without seeing each other, reported that rule 8 contradicted itself, because it listed the actor a pattern names under the kind of thing (which must be shown) and "who then decides" under what follows (which need not be).

**The controlled comparison.** Round 6 changed two things at once, the rule and four new examples, so it could not say which caused the result. Round 7 held the examples fixed, removed rule 8, and had two blind Opus agents tag the same twenty records round 6's checker had tagged.

| Same twenty records | Pattern match disagreement | Limit |
| --- | --- | --- |
| Round 6: brief with rule 8 | 7 of 20 (35 percent) | 15 percent: fails |
| Round 7: rule 8 removed, examples kept | 2 of 20 (10 percent) | 15 percent: passes |

Role agreement in round 7 was better than any round of the pilot: `pattern_evidence` differed on 0 of 20, and no role differed on more than 1.

**Decision.** Rule 8 is removed. The four worked examples stay. Where a judgment in a brief resists being stated as a rule, it is taught by examples and the rule is not written. This is working principle 9.9.

**Why a rule did worse than an example.** A rule that names the parts of a judgment hands a careful reader a vocabulary for defending whichever answer it has already reached, and two careful readers then diverge on cases they would otherwise have agreed on. An example is a decision rather than a test, so there is nothing to apply in the wrong direction. Both round 7 agents reconstructed the distinction from the four examples on their own, described it correctly, and applied it consistently without being given it.

**What the remaining 2 of 20 are, and why no rule would fix them.** In both, one run listed a pattern and the other listed none, and neither contradicted the other's reading: each had scanned 331 patterns and found a slightly different subset. That is recall over a long list, not disagreement about meaning. Pass 4 of the plan reads every record linked to one pattern together, and pass 2 resolves the matches one pattern group at a time, which is where a missed candidate is caught. No wording in a batch tagger's brief can fix it, because the batch tagger never sees the other records that bear on the same pattern.

**A defect the round 7 agents found in the examples.** Four worked answers reasoned from "Rule 8" after the rule was removed from their copy of the brief, and both agents spent effort reconstructing a rule that was not there. The four notes now state their reasoning on their own. A test checks that no example cites a rule number the brief does not have. A second defect they found: an earlier draft of the `FREUSTANAL17p3-040` note said `omitted-case` needs a court to treat a silence as deliberate, which contradicted the older example `FREUSTANAL17p2-007`, where `omitted-case` is listed with no court doing so. The note now rests on its own ground, that the scheme leaves the close conduct lawful rather than passing a category over.

**Three smaller gaps the round 5 agents found, all fixed.** `plantable` told the tagger to write `no` for a record without the role `pattern_evidence` and also to write `kept` where a sizing-study answer existed; resolved in favor of `no`, with a new refusal in `check_tags.py` that none of the 898 records tagged so far breaks. `novel_mechanism` is one field and a record can state several mechanisms; the others now go in `note` after "Also:", which pass 3 reads. The brief said it held thirty-two examples when it held thirty-four; a test now counts the examples and the close-match rules rather than matching a word, because both counts have gone stale once.

**The confirming run, and what it is worth.** Round 8 tagged all 80 loophole records with the brief as it now stands and had a separate blind agent tag 20 of them. Every limit is met: `pattern_evidence` 0 percent, `cue` 0, `technique` 0, `level` 0, `statement_of_law` 10 percent, pattern match 15 percent. Two of those sit exactly on their limit, and on a sample of 20 one record moves a figure by 5 points, so the honest estimate of the pattern figure is both post-rule-8 rounds together: 5 of 40, or 12.5 percent. The strongest result is not a percentage: two agents in different rounds worked out all fourteen overlapping records for themselves before comparing, and reached the answer key every time. **So pass 1 of the pilot is done.** A real wave samples 150 records and will measure this far more tightly.

**Six defects the round 8 agents found, including one in the answer key.** All six were reported by the agents rather than by Claude. The key had `FREUSTANAL17p6-064` at `level: text` and its sibling `FREUSTANAL17p6-065`, cut from the same sentence of Freund, at `bigger_picture`, although both are parties responding to a law that works exactly as written, which is the brief's own definition of `bigger_picture`. The key was wrong and is corrected; `level` decides where the tool reports a finding (D17), and three more records of that family sit in the same batch, so the error was spreading. The other five: `support` now says it stands alone; close-match rule 2 now covers the case where another pattern fits in full so the mechanism is not novel; the two-sentence cap on `note` now yields where the brief itself sends several things there; the brief no longer cites `docs/m0-merge-plan.md`, because a helper agent is given only its own folder and must be able to work from it alone; and the missing answer for `adds: ["case"]` on a bare reporter citation is recorded as an open point for pass 2 rather than answered with a rule.

**Two things left open on purpose, under working principle 9.9.** The `omitted-case` description ends "and courts treat the silence as deliberate", while two worked examples list the pattern for a plain coverage gap with no court doing so; four agents split on it along exactly that line. And `state_only` may be righter as `unsure` than `no` for a few pre-1860 records resting on a state bill of rights with no federal counterpart. Both are judgments, so neither is settled by writing a rule. The first belongs to pass 2, which reads every candidate for one pattern at once; the second waits for a worked example in wave 1. Both are written up in `knowledge-index/merge/pilot/README.md` so that the later pass does not have to rediscover them.

**What it changes, in which files.** `knowledge-index/agents/tagger/BRIEF.md`: rule 8 removed, seven close-match rules again, the `plantable` conflict resolved, the `novel_mechanism` overflow rule added, `support` made exclusive, the `note` cap relaxed, the external file reference removed. `knowledge-index/agents/tagger/examples/`: thirty-eight records, the four new notes rewritten to stand alone, and `FREUSTANAL17p6-064` corrected to `bigger_picture`. `knowledge-index/tools/check_tags.py`: two new refusals. `docs/working-principles.md`: rule 9.9. `knowledge-index/merge/pilot/round5/`, `round6/`, `round7/` and `round8/`: every run, kept, because the comparison is the evidence. `tests/test_close_matches.py` recomputes the 7 of 20 and the 2 of 20 from the committed files, so the numbers in this entry cannot quietly stop being true.

### D34. Building does not wait on hosting; only deploying does

**The question.** The roadmap gave M0 one dependency: "The hosting decision (see Open decisions). Nothing else." In practice M0 steps 1 to 4 and most of the merge were built without it, and M1's analysis schema and job queue were written and tested without it, so the document and the work had come apart. The open decision on hosting and budget has been listed as blocking since November 12, 2026.

**What the project lead directed.** November 14, 2026: the project lead directed that hosting and budget be dealt with when the tool is ready to deploy, and that building the actual software continue until the first version is done.

**Decision.** Hosting and budget block deployment, not construction. Every milestone of version 1 is built as far as it can go without a deployed environment, and the hosting decision is taken when something is ready to deploy. The open decision stays open; it is no longer a dependency of M0.

**What this does not unblock.** Anything that needs the tool to be running: M1's cost measurement over real runs, M2's public pages, M6's load and cost tests, and the evaluation runner over the API, which decision D32 defers separately. Those stop at the point where a deployed environment is needed, and the work before that point is done.

**What it changes, in which files.** `docs/roadmap.md`: M0's "Starts after" line. The open decision on hosting and budget is unchanged and still the project lead's.

### D35. The stack is confirmed, and the web framework waits for M2

**The question.** The roadmap's open decisions held one line on the stack: "TypeScript and React front end, Python API and workers, PostgreSQL. Confirm, or name a preference." Everything built so far already assumed it. `app/design/tokens.ts` is TypeScript, `app/README.md` named React, `api/` is Python, and the local database is PostgreSQL 17 with pgvector in Docker. Nothing had been built against an alternative, so the line was a confirmation rather than a choice. Separately, the line does not name a Python web framework, and `api/` has no server and no entry point.

**The decision.** Project lead, November 14, 2026, choosing from two questions put to them: the stack is confirmed as written, and the web framework is chosen when M2 starts rather than now. The reason given for the second: nothing before M2 needs an HTTP server, so the choice is made with the real requirements in front of it instead of guessed at.

**What it settles.** `app/` is a TypeScript and React front end, rebuilt from the demo views in `demo/`, and may start as soon as M2 does. `api/` stays as Python modules and workers through M1, which is all M1 requires. PostgreSQL stays.

**What it does not settle.** The web framework. Also untouched: hosting and budget, which D34 put at the point of deployment, and the open decisions on access, organization workspaces and the review queue, which will bear on the framework choice when it is made and should be read together with it at M2.

**A correction recorded with it.** Claude told the project lead that the stack and framework questions would block work soon. That was wrong: both bear on M2, the public tool, and neither blocks M1, the analysis engine. The confirmation was taken because it is cheap and the design tokens and API modules already depend on it, not because anything was waiting.

**What it changes, in which files.** `docs/roadmap.md`: the stack line is marked decided and records that the framework waits. `app/README.md`: no longer says the stack is pending.

### D36. Pass 2 of the pilot ran, and its disagreement is a candidate pattern rather than noise

**Not a project lead decision.** Pass 2 is the next step of `docs/m0-merge-plan.md`, which the project lead approved as D8, and the build of its agent, tools and checks is implementation. This entry records what the run found, because two of the findings change what later passes must do and one of them nearly overturned a decision the lead had made.

**What ran.** The 206 pilot records carry 78 pattern links. 28 are standard links, which get no verdict (D15). Of the remaining 50, 13 are the resolver's worked examples and 37 were judged by two Opus agents, one on the `definitions` group and one on the nine small groups, with a third Opus agent judging all 37 blind. 42 links confirmed, 8 rejected. Files in `knowledge-index/merge/pilot/pass2/`, written up in `knowledge-index/merge/pilot/README.md`.

**The first measurement of agreement for this pass is 16 percent**, 6 of 37. The plan sets no limit here because none had ever been measured. A limit should be set from this figure rather than invented, and it should be set after reading what the six are, because five of them are one pattern boundary and the sixth was a fault in how the task was built.

**The five are an unnamed pattern.** Both runs settled, independently and with the same reasoning, the question pass 1 left open: `omitted-case`'s trailing clause "and courts treat the silence as deliberate" is satisfied when the silence stands because the applier will not fill it, and does not require a decided case, because the pattern's check asks whether a court could so treat it, which is a forecast made about a bill. They then drew different boundaries around what an omitted case is, and the blind run gave its two rejections one mechanism phrase: "new duty or right enacted without its correlative rule". No pattern covers that. It is a real drafting failure, a statute conferring a right or imposing a duty while saying nothing about the obligation or privilege that balances it, so the party who complies is the one left exposed. Pass 3 judges candidate patterns, so both readings are recorded and neither is forced. If pass 3 creates the pattern, four of the five disagreements stop being disagreements.

**The sixth could have overturned D29, and the fix is structural.** The blind run rejected a cue link that the project lead settled in D29 when the cue was agreed. The agent is given its own folder and nothing else, so it could not know the decision existed, and its reasoning was sound on the brief's own test. `pass2_tasks.py` now reads `knowledge-index/merge/candidate-cues.json` and marks every cue link the lead has settled, the brief tells the agent to confirm such a link as given, and `check_verdicts.py` refuses a rejection of one. The marks come from the cue file, so they follow it if it changes. **The general rule this establishes: where a decision of the project lead's bears on a judgment a helper agent is asked to make, the decision is carried into the agent's own input, not left in a document the agent cannot read.**

**Four defects, all found by the agents.** Three of the four were reported independently by two or three of them. The task builder tested for `adds` being exactly `["standard"]` and let five mixed standard links through, which all three caught and two correctly said made their verdicts on those links worthless. `standard` was missing from the brief's list of `adds` values. A confirmed link had nowhere to record a record's second, uncovered failure, so that half was dropped in silence. And the brief's own sample mechanism phrase was almost exactly a record two agents were judging, which read as a hint to reject it. All four are fixed, and the running total for the merge is thirteen defects found by the agents running a brief against five found by the person who wrote it.

**A test of Claude's broke continuous integration, and the fix is a check.** Two tests in `tests/test_resolver.py` read the task file the builder writes under `build/merge/pass2/`. `build/` is ignored by git, so the tests passed on the machine where the tool had been run and failed on a clean checkout: `python3 tools/check.py` passed locally and continuous integration failed on the same commit. `pass2_tasks.build` now takes an output directory, the tests build into a temporary folder, and `tests/test_docs.py` gained a check that refuses any test file building a path under `build/` or `var/`. That check was confirmed to bite by putting the fault back. Then it happened a second time, on the commit that fixed it: the full check passed, `docs/decisions.md` was edited, and the commit went out without re-running it, so continuous integration failed on a path the edit had named. Running the check is now a git pre-commit hook, `tools/hooks/pre-commit`, installed per clone by `bash tools/install-hooks.sh` and documented in `CLAUDE.md`. A promise to re-run the check is worth less than a hook that re-runs it. The lesson is one `tests/test_docs.py` already carried in a comment, that reading the filesystem makes a test's answer depend on which machine it runs on, and it is now enforced rather than written down.

**What it changes, in which files.** New: `knowledge-index/agents/resolver/` (brief, both schemas, and `examples/` holding a manifest and thirteen verdicts), `knowledge-index/tools/pass2_tasks.py`, `knowledge-index/tools/check_verdicts.py`, `knowledge-index/tools/compare_verdicts.py`, `knowledge-index/merge/pilot/pass2/`, `tests/test_resolver.py`. Changed: pass 2 of `docs/m0-merge-plan.md`, three lines before and now written out in full; `tests/test_docs.py` allows the generated task folder and refuses a test that reads an ignored one. The resolver's worked example input is stored as a manifest of ids and generated, because a committed copy would embed the sources' own words and source files are never edited.

### D37. Pass 3 of the pilot ran, and the project lead has one question to answer

**Not a project lead decision, except for the question at the end.** Pass 3 is the next step of `docs/m0-merge-plan.md`, and building its agent, tools and checks is implementation. The question in the last paragraph is the lead's, because it is what the tool counts as a pattern.

**What ran.** The novel pool is 63 records: 55 carrying a mechanism phrase from pass 1 and 8 from pass 2's rejections. Two Opus agents grouped them independently, each given all 63 at once with the 331 existing patterns and the 19 existing groups. One run is the output; the other could not see it. Output: `knowledge-index/merge/candidate-patterns.json` and `knowledge-index/merge/candidate-patterns-summary.md`, the version written for the lead. The blind run is kept in `knowledge-index/merge/pilot/pass3/`. Written up in `knowledge-index/merge/pilot/README.md`.

**The two runs agree about the substance.** 41 new patterns against 38, and the grouping, which is what this pass actually decides, agrees on 1,946 of 1,953 record pairs, or 99.6 percent. Where both put a record with a pattern the library already has, they named the same pattern 7 times out of 7. All six records they sorted differently are the same boundary question: a new pattern, or a detail added to an existing one. Names cannot be compared between two runs, so `knowledge-index/tools/compare_candidates.py` compares the grouping instead, pair by pair, which does not care what a group is called.

**They found the pattern pass 2 predicted, twice and independently.** Pass 2's largest disagreement produced the phrase "new duty or right enacted without its correlative rule". Both pass 3 runs split it rather than making one pattern, and both drew the same main line, between a duty to speak with no privilege for the person complying and a new right granted with the surrounding rules left as they were. Both gave the same reason: the check an analyst applies is different, and one pattern would give a question too broad to answer from a bill. That is pass 2's disagreement turning into two named patterns, which is what the passes are for.

**Seven defects, all found by the agents, five of them by both runs independently.** The worked examples' own proposed patterns were unreachable from `add_to_existing`, so a matching record could only be proposed as a near duplicate; a record stating two mechanisms had to drop one; `cues` asked for bill language while pointing at record fields that hold commentators' phrases; `fix` was tied to one field although some sources state the repair elsewhere; `real_case` asked for citations exactly as stated although these records were scanned from print and many citations are damaged; the pool told pass 3 what pass 2 rejected but not why, although the brief asked an agent to say what it saw that pass 2 did not; and the checker accepted a one-line placeholder summary. All seven are fixed, and the merge's running total is twenty defects found by the agents running a brief against five found by the person who wrote the briefs.

**The question for the project lead: how coarse is a pattern?** Both runs produced about two new patterns for every three records, and two thirds of the proposed patterns rest on a single record. That follows from a rule in the brief that is right as far as it goes: a single record describing a real mechanism no pattern covers is worth a pattern, and forcing it in with something it does not match would lose it. The consequence depends on which types the index holds, and the pilot's three batches behave so differently that an average of them is misleading: 60 percent of Freund's loophole records entered the novel pool, 28 percent of Seidman's red-flag records, and 2 percent of the House drafting manual's, whose records state drafting rules and become standard links instead. Taking each measured type at its own rate gives about 404 new patterns from the 2,685 records in those three types. The other 10,985 records are in six types with no measured rate, and they are mostly statements of law, findings and methods rather than accounts of a bill failing, so the honest range for the whole index is a few hundred new patterns rather than the thousand or more an average would suggest. Claude's first statement of this point gave the larger figure and was wrong, because it averaged three batches that have nothing in common. Three ways to go, set out in full in the pilot README: accept a library of several thousand narrow patterns; require more than one record before proposing, holding single-record mechanisms in a waiting list a later wave can promote; or keep the fine grouping underneath and group it into broader patterns that the interface shows. Claude has no recommendation worth the name, because the figure comes from one wave dominated by Freund's 1917 book, which is unusually rich in distinct mechanisms, and the honest next step is to measure the novel-pool rate for the six unmeasured types, which is what the projection turns on. That needs pass 1 only, on a small sample of each, not a whole wave. Drafting and best-practice records are wave 2 and not wave 1, which Claude also had wrong. **Pass 4 does not wait on the answer**, because it merges records into the 331 patterns that already exist, and the new patterns wait for approval either way.

**What it changes, in which files.** New: `knowledge-index/agents/clusterer/` (brief, both schemas, and `examples/` holding a pool manifest, the worked proposals and the worked summary), `knowledge-index/tools/pass3_task.py`, `check_candidates.py`, `compare_candidates.py`, `knowledge-index/merge/candidate-patterns.json`, `knowledge-index/merge/candidate-patterns-summary.md`, `knowledge-index/merge/pilot/pass3/`, `tests/test_clusterer.py`. Changed: pass 3 of `docs/m0-merge-plan.md`, written out in full; `tests/test_docs.py` allows the generated pool folder.

### D38. The measurement the project lead asked for: about 600 new patterns, and a hole in the brief

**Not a project lead decision.** This records the measurement they asked for before deciding how coarse a pattern should be (D37). The decision is still theirs and is not made here.

**What they chose.** November 14, 2026: measure first. Claude's own suggestion had been to measure "wave 1's drafting and best-practice records", which was wrong twice: those are wave 2, and the pilot already held drafting records, which is where the 2 percent came from. What the projection actually turns on is the share of each record type that enters the novel pool, and six of the index's nine types had no measured rate, holding 10,985 of the 13,670 records. Only pass 1 is needed, because the novel pool is made of pass 1's phrases. So the measurement is a stratified sample of 80 records across those six types rather than a wave of 1,208.

**The result: 2.5 percent, against Freund's 60.** Of 80 records, 6 were pattern evidence and 2 carried a mechanism no pattern covers. By type: `interpretive_rule` 1 of 20, `method_or_lens` 1 of 20, and zero from `empirical_finding` (20), `best_practice` (7), `procedural_constraint` (7) and `conflict` (6). These types are statements of law, findings and methods, and they behave like a drafting manual rather than like Freund.

**The projection, with its range.** Taking every type at its own measured rate gives 928 novel records in the whole index, and at 0.65 patterns per novel record about 600 new patterns, taking the library from 331 to roughly 930. The upper end has to be stated because four rates are zero out of small samples: a zero in 20 bounds the true rate at 14 percent, a zero in 6 or 7 at 35 to 39 percent, and if all four sat at their bounds the index would yield about 1,400. **So the honest range is 600 to 1,400 new patterns, best estimate 600, and the library ends between three and five times its present size.** Narrowing it means drawing twenty more `empirical_finding` records, the type with 2,543 records and the widest bound. The figure in D37, a thousand or more, was an average of three batches with nothing in common and is superseded by this.

**The brief transferred better than expected, which was not the point of the batch but is the better news.** On the four roles that gate pass 1 the two runs did not differ at all: `pattern_evidence`, `cue`, `statement_of_law` and `technique` each 0 percent, with the pattern match differing on 1 of 20. Every disagreement sat in a secondary role, which is where the plan sets no limit because nothing later turns on them alone. A brief written against loophole, red-flag and drafting records held its central line on five record types it had never seen.

**Nine places the brief has no answer for these types, recorded and not fixed.** Fixing them means worked examples of each record type, which is wave 3's work, not wave 1's, and wave 1 is loophole and red-flag records that the brief already handles. The most serious: **a failure in the machinery around a bill has no home.** Records on Legislative Counsel lacking the standing to coordinate drafting, on business settled in caucus before reaching the floor, and on judicial review arriving only after the fact if anyone has standing, all name a real failure that no bill's words can repeat, so they come out as `finding` and the failure is lost, although the library holds 22 patterns in its `process` family for exactly that. `level` cannot describe such a failure either, since it must be `text` or `bigger_picture`. The other seven are listed in `knowledge-index/merge/pilot/README.md`: no `adds` value for a reading rule that makes a pattern bite; no rule for `changed_since_source` on a bare date, which the examples answer inconsistently and which decided about 25 of 80 records; `procedural_constraint` having no home among the roles; `conflict` as defined not matching the conflict records; `finding` doing two unlike jobs; close-match rule 5 listing three consequences that exclude opacity to the reader; and rule 2's nearest-pattern note being required only for evidence records.

**What it changes, in which files.** New: `knowledge-index/tools/novel_rate_sample.py`, `knowledge-index/merge/novel-rate/`. Changed: the projection in D37 is superseded by the figures here; `docs/m0-merge-plan.md` gains pass 3 point 10, that how many patterns a wave proposes is measured per type and not guessed; `knowledge-index/merge/pilot/README.md` carries the full result and the nine gaps.

### D39. Process signals are cues, the 22 are sorted before anything is built, and drafting rules get their own layer

**What the project lead directed.** November 14, 2026, three statements in one exchange. On what the tool is for: the project lead stated that it is to detect loopholes, red flags, drafting errors and things that defeat stated legislative intent, and also to highlight external context, which is useful to show when a bill's intent is too narrow to address a problem it alludes to. Then: the project lead stated that general drafting issues are also fine to highlight, to improve the quality of legislation overall. Then, on the process patterns: the project lead agreed that treating them as cues makes sense, in response to Claude's proposal to "Sort the 22 by detection route before building anything, because a third of them need no new data and are being held up by a problem they do not have".

**The purpose, confirmed and unchanged.** The two halves map onto the `level` field decided in D17: a loophole, a red flag, a drafting error or anything defeating stated intent is `level: text` and is reported as a finding; external context, including whether a bill is too narrow for the problem it alludes to, is `level: bigger_picture` and is reported in the Bigger Picture section. The 41 patterns pass 3 proposed fall mostly in the first and a handful in the second, so the merge is on purpose.

**Decision 1: everything a process pattern surfaces is a cue.** Shown under working principle 3.17: the procedural fact, where it came from, and the question to ask, with no severity, no confidence and no statement about the measure. An analyst who follows a cue and finds something becomes able to write an ordinary finding with its own evidence. The path runs one way.

**Decision 2: the 22 are sorted by detection route before anything is built for them.** Written out in `docs/process-pattern-detection.md`, with the in-scope test, the four routes and what each would cost. Ten need no new data at all and are labeled `process` only because their subject is procedure; they become ordinary text patterns. Five more need a document the tool must fetch, three need two texts and a diff that M2 already stores, one waits for signature. Three fail the in-scope test and get no detection rule, and one moves to M5 as an interest signal. Claude had said a third of them need no new data; it is ten of 22, closer to half.

**What that document stops.** Claude had proposed loading the actions timeline for a corpus of past measures and computing base rates, so that a figure like "reported in six days" could be read against a median. That serves `committee-review-bypassed` and `committee-forum-shopping` above all, and both fail the in-scope test, because in each the complaint is the procedure itself and not anything the law says. It is not being built. The project lead's purpose check is what caught it: Claude had framed the missing process patterns as a hole without first asking whether the hole was worth filling.

**Decision 3: a drafting rule with no stated consequence gets its own layer, which amends D15.** The project lead agreed to Claude's recommendation in full: "So I would not make them findings. I would give them their own layer: drafting notes, shown to the professional reader only, each citing the manual rule it rests on, with no severity and no claim that the bill fails. Architecturally that is the cue tier from D29 pointed at a different purpose, and it is already built."

D15, November 13, 2026, had said such links were to be kept and never referenced. They are now referenced, but not as findings. Working principle 3.15 says a pattern match is not a finding until it is shown to change an outcome, and a style rule with no consequence does not clear that bar; making these findings would have forced that principle to be relaxed and filled the findings list with items that change nothing. The drafting-notes layer serves the project lead's aim of improving the quality of legislation overall without touching what a finding means, and the interface already anticipated a professional audience through the demo's `aud: "pro"` value for drafting mechanics.

**What it unlocks.** Twenty-nine percent of the House drafting manual's pilot batch became standard links: 23 of 80 records, with 5 more from Seidman and 7 from the measurement batch. That is also why the drafting manual looked unproductive at 2 percent novel. It was not unproductive; its output was being set aside by design. The index holds 2,492 `drafting_principle` and `best_practice` records, so at that rate something like 700 usable drafting rules, each traceable to a manual or style authority.

**What it changes, in which files.** New: `docs/process-pattern-detection.md`. `docs/working-principles.md` gains rule 8.7, that a drafting note looks like a note and not a finding. `knowledge-index/tools/pass2_tasks.py` no longer sets standard links aside unreviewed, since the library reads them now; the merge plan's pass 2 rule 6 and section 6 are corrected with it. D15's effect paragraph records that this entry supersedes it.

### D40. The congressional influence map is a separate project and does not belong in this repository

**What the project lead directed.** November 14, 2026: the project lead stated that the congressional influence map is a separate project. Another session relayed the same point in the same minute: the congressional influence project is entirely separate.

**What happened.** A third Claude session, working in this same working copy, created `influence-map/` at 22:24 on November 14, 2026, holding its own codebooks, data, snapshots and tools. Nothing in it was ever tracked by git, so none of it reached GitHub and no commit of this project contains any of it.

**Why it mattered here at all.** `tools/lint_text.py` reads untracked files as well as tracked ones, deliberately, so that a dash in a file someone is still writing is caught before it is committed. That meant a fetched news article under `influence-map/snapshots/` failed the dash lint, and because the pre-commit hook runs the lint, the folder blocked commits for every session in this tree, not only for the session that made it. The entry `influence-map/snapshots/` was added to the lint's skip list, which is what that list is for: it holds other people's words copied exactly, and such files are never edited to satisfy this check.

**It is already resolved.** That session moved the folder out the same evening, and the skip entry was removed before it was ever committed, so `tools/lint_text.py` is unchanged by the whole episode. This entry exists only because the lead's statement about what does not belong in this repository is worth having on the record, and because of the general point below.

**The general point, which is worth keeping.** Three Claude sessions shared one working copy on November 14, 2026, and two hazards showed up that are not obvious. A dash in any session's untracked file blocks every session's commits. And `git commit` commits the whole staged index even when the files were staged by name, so another session's staged work can ride along in a commit that looks like it only touches four files; `git commit -- <paths>` avoids it, and that is what this session now does. Both were found by the other sessions rather than by this one.

### D41. Two historical branches become tags, and the branches are deleted

**The question.** Five branches existed and all five were contained in `main`, so none held unmerged work. Claude said the three merged ones were safe to delete. The project lead asked whether that was really safe and what the best practice is, which was the right question, because Claude had asserted it without checking the one thing that could have broken something live.

**What was actually checked, after being asked.** The branch tip is an ancestor of `main` in every case, so no commit is lost. Continuous integration triggers on every push and every pull request and filters on no branch name. `main` has no branch protection and no required checks. And the one that mattered: **GitHub Pages is not configured on this repository at all**, so no live site is served from a branch here. Had it been, deleting that branch would have taken the site down and "every commit is in `main`" would have been no comfort. The live site is a separate repository.

**The best practice this settled on.** Branches are for work in progress; tags are for points worth naming. A branch kept only to mark where something happened is using the wrong object, because a tag is immutable, stays out of the branch list, and says landmark rather than workspace. Deleting merged branches matters most in a pull request workflow, where stale branches hide which work is open, and D18 removed pull requests from this project, so the benefit here is small. Never delete a branch something automated points at, and record the commit first, which tagging does better than writing it down.

**What the project lead directed.** November 14, 2026: The project lead approved tagging the two historical branches first and then deleting them.

**What was done.** `initial-import` became the annotated tag `import-2026-11-12` at `bf177a3`, and `granite-example-and-eval` became `granite-and-eval-2026-11-13` at `ae58601`. Each tag message says what it holds. Both tags were pushed and verified to resolve to the same commits the branches pointed at, and both were confirmed still reachable from `main`, before either branch was deleted. The branches were removed with `git branch -d`, not `-D`, so git itself refused to proceed unless the work was fully merged. Three branches remain: `main`, `m0-foundations` and `version-2`.

**What was deliberately kept.** `version-2`, because D28 says version 2 work goes there and is not merged until the project lead has reviewed it. It has not diverged from `main` because no version 2 work has happened since, not because it is abandoned, and deleting it would delete the place that decision names. And `m0-foundations`, because the question about it is a process question and not a tidying one: D18 says unfinished work goes on a branch and is pushed so continuous integration runs before it reaches `main`, while in practice commits go straight to `main` and the branch is moved to match. Either it is used as D18 describes or it should go, and that is the project lead's call.

**What the check turned up, which was worth more than the tidying.** `README.md` said "Tool code | Not started. Milestone M0 is under way on branch `m0-foundations`". Both halves were false: `api/` holds the analysis schema and the job queue, which is M1 steps 1 to 4, and M0's work lands on `main`. Corrected in commit `4177155`. `docs/HANDOFF-DEMO-ROADMAP.md` also still described the two branches as "not yet pushed or merged", which stopped being true on November 13; corrected here.

### D42. Pass 4 of the pilot ran, its machinery works, and its brief needs a second version

**Not a project lead decision.** Pass 4 is the next step of `docs/m0-merge-plan.md`. This records what the run found, because the honest summary is mixed and the mixed part matters.

**What ran.** The 42 links pass 2 confirmed, plus the 28 standard links decision D39 made usable, touch 32 patterns in 13 families. Three Opus agents: two split the 26 work patterns, a third did all 26 blind. The worked examples are four other families and six patterns. All three returned zero problems from `check_merge.py`, and all three sliced their quotes programmatically out of the record rather than retyping them, which is why the scanning damage and the curly quotes survive intact. Files in `knowledge-index/merge/pilot/pass4/`, written up in full in `knowledge-index/merge/pilot/README.md`.

**Where the shape is forced the runs agree, and where the brief left a judgment open they diverge.** `level`, which decides whether a finding is reported as a finding or in the Bigger Picture section, agrees on 25 of 26. Sources and drafting notes agree exactly, because the check forces one per link. Cases diverge: 27 against 31, with 19 named by both and 20 by only one. Law statements 3 against 6, findings 3 against 7, tradeoffs 2 against 3. Those are precisely the three fields the first answer key had no example of, and all three agents said so unprompted before the comparison was made.

**Only 4 of 34 shared source lines chose the same quote, which is 12 percent.** Every quote in every run is verbatim, and several spans of one record can genuinely support the same pattern, so this is not a defect by itself. It does mean the quote a user sees was not determined by the brief, and for a tool whose findings cite quotes that is worth knowing. The brief now says which quote to take when a record would support several.

**The clearest result of the pass.** Two runs independently found the same four pairs of duplicate standard links, each a record from the manual's second reading batch repeating one from the first, from the identical section. One recorded them and the other refused, because the brief's `duplicate_of` rule contradicted its drafting-note rule. Both were right about the pairs and the brief was wrong.

**Seventeen defects, every one found by an agent, seven reported independently by two or three of them.** Five are fixed, because they would have produced wrong data: `duplicate_of` contradicting the drafting-note rule; the cue rule contradicting the worked example, which was an error in Claude's own key; the no-dash rule colliding with the exact-quote rule, since statutory style uses em dashes freely and a quote is the source's words rather than the project's; `cases` defined twice, once as statutes and episodes and once as what a court did; and the brief never saying which fields are checked, although `drafting_notes.rule` and `law.rule_as_stated` are also meant to be the source's own words. All three runs wrote all 61 of those verbatim anyway, so `check_merge.py` now verifies them, which enforces what the agents already did. The answer key also gained the `law` and `findings` examples it lacked.

**Twelve are carried to a second version of the brief**, listed with their reasons in the pilot README. Two deserve naming here. **A drafting note holds only the rule, the authority and the locator, so a standard record's own cues, checks, fixes and law statements are dropped**, including a Supreme Court presumption quoted in one of them; that sits badly against the rule that no detail is cut and needs a shape decision rather than a wording fix. And **`bigger_picture` cannot be applied as the brief states it**: "would remain even if the bill worked exactly as written" is true of every absence pattern, which would make all of them bigger_picture. Both runs independently invented the same better rule, that a failure of the bill's own words is `text` and a failure in uptake, behaviour or provenance is `bigger_picture`, and that rule should replace the brief's with an example.

**So the machinery works and the brief is not ready for a wave.** The pilot's output is a usable first cut: every quote in it is verbatim and every item traces to a record. What it is not is reproducible in its judgment fields. Running a wave on this brief would produce a library whose cases, law statements and findings depended on which agent happened to read each pattern.

**The second version of the brief, written the same day.** All eleven carried defects are resolved, each answered where it arose so the reasoning sits beside the rule. Two needed a shape decision. A drafting note now carries the record's own `cues`, `fix`, `law` and `may_be_out_of_date`, all checked word for word, because holding only the rule and the locator dropped detail and ran against the principle that no detail is cut; it is still never a finding, since a cue and a fix tell a drafter what to look for and what to do. And the `bigger_picture` test is replaced by the one both runs invented independently: `text` where the failure is a failure of the bill's own words, `bigger_picture` where the words do what they say and the failure sits in take-up, behaviour or provenance. The old wording would have put all 46 `absence` patterns in the Bigger Picture section, which D17 cannot have meant. **That change is with the project lead**, because it decides where a finding appears and D17 is theirs. The nine wording fixes are listed in the pilot README.

**The pilot's output is not re-run.** It was produced under the first version and stays as it is, because an entry edited to match a rule that did not exist when it was written would measure nothing. That is the same reason round 3 of pass 1 was never hand corrected.

**What it changes, in which files.** New: `knowledge-index/agents/merger/` (brief, both schemas, and a worked key of four families and six patterns), `knowledge-index/tools/pass4_tasks.py`, `knowledge-index/tools/check_merge.py`, `knowledge-index/merge/pilot/pass4/`, `tests/test_merger.py`. Changed: pass 4 of `docs/m0-merge-plan.md`, written out in full; `tools/lint_text.py` skips the merged library and the pass 4 outputs, because they quote the sources word for word; `tests/test_docs.py` allows the generated task folder; and the D31 test in `tests/test_struck_down.py` now holds the substance of that decision rather than a sentence that moved when pass 4 was rewritten.

### D43. Set aside what is undecided, merge the rest, and move on to the software

**What the project lead directed.** November 15, 2026: The project lead suggested setting aside the undecided patterns, merging the rest, and returning to building the software. Said after two rounds of questions about where a finding belongs and about a pattern described as something a court has already done.

**Decision.** The merge stops iterating on its edge cases. Five patterns are set aside, the library is built from everything else, and the build returns to the software. **Nothing is excluded and no record is lost**: a held pattern is built like any other, with all its records, and only the single field that is unsettled is marked.

**What is held, and why.** `knowledge-index/merge/held.json`, five patterns and two questions.

- `deadline-that-distorts-priorities`, field `level`. Two independent pass 4 runs split on it, one `text` and one `bigger_picture`. The deadline is in the words and the neglect it causes is behaviour, so both readings are defensible, and the test that replaced the earlier one does not settle it.
- `omitted-case`, `pilot-programs`, `productivity-gains` and `vagueness-and-delegation`, field `plain`. All four describe the failure as something a court has already done. The project lead found this on the first of them, observing that they could not see how a court's silence affects a bill that has just been introduced. They are right, and the answer is that the pattern was always meant as a forecast, since its own check question asks whether a court *could* so read the silence. The description is the part that is wrong, and it is wrong in only four of the 331. Rewording one is the project lead's call, because the originals are the material the project rests on and the merge never changes a pattern's own field.

**How a held mark works, and its one limit.** A field named in `held` is left out of the entry's `usable` list, so a later pass or a pipeline step reading `usable` cannot act on an unsettled answer by accident. That has a mechanical effect for `level`. It cannot have one for `plain`, because `usable` lists what the merge added and `plain` was never in it, so for those four the mark is a warning to whoever reads the description, and the pipeline should prefer the pattern's `check`, which is already written as a question to ask about a bill.

**The library is built.** `knowledge-index/tools/build_library.py` writes `knowledge-index/pattern-library.json`: the original 331, each with whatever the merge added, the held marks, and a `usable` list. 32 patterns carry merged content, 5 have a field held, 299 are untouched so far. **Not one field of any original changed**, which a test holds field by field, and the build is reproducible, which is now the seventh check in `python3 tools/check.py`.

**One thing this corrected.** Pass 4's worked answer key merged six patterns of its own, written against the real records and verified by the same checker as the agents' work. Those entries were about to be left out of the library because of which file they sit in, which would have stranded six patterns' finished work. They are included, and the builder says why.

**What this unblocks.** M1's pipeline steps each read the records routed to them, so a library the pipeline can read was the prerequisite for building the pipeline at all. That is the work the project lead has asked to return to.

**What is still owed to the merge.** Passes 5, 6 and 7 are unbuilt, and the library covers only the 206 records of the pilot. The library will be rebuilt from every wave as the merge runs, which is what makes it a build script and not a one-off.

**What it changes, in which files.** New: `knowledge-index/tools/build_library.py`, `knowledge-index/pattern-library.json`, `knowledge-index/merge/held.json`. Changed: `tools/check.py` gains the library build as its seventh check, `CLAUDE.md` records it, and `tests/test_repository.py` holds the originals unchanged and the held marks honest.

### D44. M0 step 10 is built: the routing, and a declared count that was wrong

**Not a project lead decision.** M0 step 10 of `docs/roadmap.md`, "route patterns to stages", which the progress table had as not started. The project lead asked to move on with the software, and this is the first thing the software needs: every pipeline step reads only the records routed to it, so nothing can be built until something routes them.

**The rule was already declared and never implemented.** `knowledge-index/workflow.json` says it in one sentence: "A record runs at the stage of its family, plus the stage of its type when that differs, plus S11_remedy when it carries a fix." `knowledge-index/tools/route.py` implements exactly that and writes `knowledge-index/routing.json`.

**It is committed rather than computed at run time**, and the reason matters. A routing computed when a step runs would make that step's input depend on which version of the code was loaded, and the evaluation suite would stop measuring the prompt. Committed and checked, it is the same input every run. It is now the eighth check in `python3 tools/check.py`.

**12,704 records of 13,670 are routed.** The library's 331 patterns are all routed, one stage each, because every one of the 19 library families is in the map.

**The declared counts caught something, which is what they were for.** Each stage entry in `workflow.json` declares a `record_count`, written before any of this was implemented, so they are an independent statement of the answer. Ten of the eleven match exactly. `S02_structure` declares 3,174 and the rule produces 2,208, a difference of 966, which is **exactly** the number of records the rule cannot route at all.

So the declared count had swept every unroutable record into the structure stage, and the declared number is the wrong one. It is not a rule anyone would choose: of those 966, 558 are `method_or_lens` records whose own proposed families are "interpretive canons", "rules versus standards choice" and "legislative history", which belong at the interpretation stage and not at structure and drafting mechanics.

**What the 966 have in common is that their `family.existing` is empty.** They carry only a `family.proposed_new` that the library does not have, which is the 4,092 records and 449 family wordings the merge plan already counted. They are not waiting for a routing default. They are waiting for pass 3 of the merge to propose those families and for the approved ones to be added to `by_family`. Until then the rule leaves them unrouted and says so in the file, no stage silently inherits them, and `tests/test_routing.py` holds the number at 966 so it cannot drift without someone looking.

**What was deliberately not done.** No default stage was invented. The arithmetic match was tempting, and a default would have made the number disappear, which is the opposite of useful: 966 records, 7 percent of the index, would have gone to a stage whose purpose statement does not describe them.

**What it changes, in which files.** New: `knowledge-index/tools/route.py`, `knowledge-index/routing.json`, `tests/test_routing.py` (23 tests). Changed: `tools/check.py` gains the routing as its eighth check, and `CLAUDE.md` records it. `knowledge-index/workflow.json` is left exactly as it is, including the wrong count, because it is the independent statement the check compares against and correcting it would destroy the comparison.

### D45. The merge and the software run as two tracks at once

**Project lead, November 16, 2026.** The project lead asked whether the index could keep running in another session, in parallel, to build out the library's contents while building continued. They said they wanted to keep building out the demo, and that the library appeared to be something that could be built out in parallel.

**What this authorizes.** A second Claude session, working in its own git worktree on branch `m0-merge-wave-1`, runs wave 1 of the M0 merge: passes 1 to 4 over the roughly 1,002 loophole and red_flag records the 206 record pilot did not cover, then the library rebuild. This session carries on with milestone M1. The two run at the same time rather than one after the other.

**Why it is safe to parallelize, which was not obvious.** The merge adds content to the pattern library; the software reads the library. They would collide on three files, and the collision is avoided by holding those three still rather than by coordinating writes. `knowledge-index/records.jsonl`, `workflow.json` and `routing.json` stay with the software track, because each one decides what the pipeline sees. The merge track can hold to that because pass 3's new patterns do not enter the library until the independent review in pass 6, which is not built (`docs/m0-merge-plan.md` section 12 item 2). So no new family reaches the routing map during this wave, the 966 unrouted records stay at 966, and `tests/test_routing.py` keeps holding that number.

**Decision numbers are reserved, not shared.** Both tracks append to this file, which numbers in one sequence, so a shared counter would give two entries the same number. D45 to D54 are this session's; D55 upward are the merge track's. The gap that leaves is deliberate.

**Two assumptions each track is forbidden.** The software track does not assert a count from the library in a test, because the merge is changing those counts continuously and the test would fail for a reason that is not a defect; software tests assert the library's shape instead. The merge track does not change the meaning of a field that already exists, because from the moment the gates are built the library is a live input to running code rather than a document.

**What it changes, in which files.** New: `docs/parallel-tracks.md`, which is the full protocol and is deleted when wave 1 is merged and the second session is archived.

### D46. M1 step 8 is built: the nine gates, and an unbuilt gate that withholds

**Not a project lead decision.** M1 step 8 of `docs/roadmap.md`, "build the gates". The project lead asked for them on November 16, 2026 after asking what they were.

**What they are.** The nine conditions under "How version 1 is checked", run over a finished result, claim by claim. The rule they sit under is the design: a result is shown only if it passes every gate, and a failing result is held back, not shown with a warning. `api/gates.py` answers one question, which is whether a claim may be shown. It is not a quality score and has no middle setting.

**The decision inside this that is worth recording: an unimplemented gate withholds.** A gate with no implementation is not skipped and does not pass. It fails every claim it is subject to and says why. `gates.UNIMPLEMENTED` is that list and a test holds it to exactly what is unbuilt, so turning a gate on means removing its entry and nothing else. Gate 5, that every amendment applies cleanly, is the only entry, because it needs the amendment executor that the roadmap puts in M3. The alternative, a gate that quietly passes until someone writes it, is how a tool ends up showing an amendment nobody applied.

**Eight of the nine run today**, which is more than expected. Gate 7 looked as though it needed a second model, but the gate is structural: it checks that a checker exists, that it is not the writer, and that its verdict is `supports` rather than `contradicts`, `does_not_address` or `more_hedged`. That last value is where working principle 3's rule that "usually" is not "always" is actually enforced. Gate 9 likewise needed no coverage search, only the coverage record, which `api/analysis.py` and the database already held.

**Withholding is per claim, not per run.** One failing finding does not cost the others, which is why `analysis_run_status` has `partial`. Only a gate failure on the run's own strings holds everything, because there is no claim to drop. The average reading grade is the clearest case: a plain text can sit under the ceiling string by string and still be too hard throughout, and that failure belongs to no finding.

**Gate 4 was ported, not written.** `demo/style/lint.py` already had the rules, the thresholds and a Flesch-Kincaid grade function. They are now `api/style.py` and `api/style_rules.json`, with the thresholds unchanged. The demo's copy is advisory: it prints a failure and writes the page anyway (`demo/DEMO-INVENTORY.md` item 10). That is gate 4 as a warning, which is the design the roadmap rules out, so this copy refuses instead.

**Two defects were found in the demo's style rules by moving them.** Its verb test matched `-s` and `-ed` words only in lower case and carried no irregular verbs, so "Readers get no warning and no chance to comment." read as having no verb. A false alarm there withholds a true finding, which is the expensive direction to be wrong in, so the pattern now matches either case and carries the common irregulars. Its plain-language term list also reported "section " inside "subsection", naming a term the writer had not written. Both were found by the new tests on sentences the tool would really produce.

**What it changes, in which files.** New: `api/gates.py`, `api/style.py`, `api/style_rules.json`, `tests/test_gates.py` (63 tests). Changed: `api/README.md`, whose "what is not here yet" still said the stages were waiting on the routing, which D44 built the day before. The suite is 385 tests to 448. No check was added to `tools/check.py`: the gates are run by the pipeline, not by the repository, and a test holds them to the roadmap's list of nine.

### D47. The amendment executor is built in M1, so gate 5 can run in version 1

**Project lead, November 16, 2026.** Asked whether to build the amendment executor inside M1 to turn gate 5 on, or leave it to version 2 and drop amendment drafting from version 1, they approved building the executor in M1.

**What this settles.** Item 9 of M1 in `docs/roadmap.md` was marked **Proposed** and is now accepted: the instruction catalogue and executor are built in M1, applied to the analyzed text itself. M3 adds current-law resolution on top in version 2. The catalogue is the one in `docs/spec-current-law-and-amendment-engine.md` under "Instruction catalogue and execution", which is unchanged by this.

**Why it was worth asking rather than deciding.** M1 step 7 has the tool draft an amendment when a user asks for one on a finding, and gate 5 holds back any amendment that does not apply cleanly. With no executor, nothing can be shown to apply cleanly, so every amendment the tool drafted would be withheld. Version 1 would have carried a feature that could never reach a reader. The two honest options were to build the executor early or to drop amendment drafting from version 1, and which of those to take is a question about what version 1 is, which is the project lead's.

**What it does not change.** The executor applies instructions to the measure under analysis. It does not resolve or amend current law, which stays in M3 and version 2 (D28), and nothing here goes on the `version-2` branch. Rule 5 of the spec still holds: a language model never produces the amended text itself. It may classify an instruction into the catalogue, and the engine executes it.

**Building it found a bug in `api/intake.py` that had nothing to do with amendments.** For a unit introduced by a label, `char_end` was computed from the length of the text kept after the label and heading were stripped, rather than from where the line actually ends. Every span on a lettered subsection was therefore short by the length of its own label, and ended mid word. That is wrong for gate 1, which slices a measure at a span to check a quote, and for anything else that reads a unit out of the text. It was found because the executor sliced a unit and the string it was told to strike was not inside the piece it got back. Two tests in `tests/test_amend.py` hold it.

**A second trap in the same place.** `intake.section_tree` normalizes the text before it parses, so every span it returns is an offset into the normalized text and not into what the caller passed. Slicing the caller's own text with those offsets reads the wrong characters, silently, wherever normalizing changed a length. The executor now normalizes first and works on that throughout, on every return path, so an instruction that fails hands back text of the same shape as one that succeeds.

**What it changes, in which files.** New: `api/amend.py` (the catalogue, the executor, the spec's confidence table, and the failures that are findings about the bill) and `tests/test_amend.py` (49 tests). Changed: `api/intake.py` for the span bug; `api/gates.py`, where gate 5 leaves `UNIMPLEMENTED` and starts running; `tests/test_gates.py`, where the fail-closed property now injects an entry rather than relying on gate 5 being unbuilt, so emptying the list did not quietly retire the rule; and `api/README.md`. The suite is 448 tests to 497.

### D55. Pass 1 of wave 1 ran over 1,082 records, and its spot-check fails on one question the project lead decides

**Not a project lead decision, except for the question at the end.** Pass 1 of wave 1 is the next
step of `docs/m0-merge-plan.md`, which the project lead approved as D8. This records what ran and
what it found. The question in the last section is the project lead's, because it is what the tool
counts as a pattern, which `CLAUDE.md` puts with them.

**The scope was larger than anyone had written down.** Wave 1 is the 1,208 records of type
`loophole` or `red_flag`. The pilot covered 126 of them, not 206: its third batch of 80 was
`drafting_principle`, which is wave 2. So 1,082 records remained rather than the roughly 1,000 a
handover note gave, and this entry is also the correction of that count.

**What ran.** Fourteen Opus helper agents, thirteen batches of 80 records and one of 42, each in a
folder holding only the tagger brief as D33 left it, the output schema, the 331 pattern list, the
38 worked examples and its own batch, and told to read nothing else on the machine. Then a blind
spot-check of 150 records, drawn with seed 20261120 with the worked examples left out, tagged by
two further Opus agents. Then the same 150 tagged by two Sonnet agents as the cross-model
diagnostic that pass 1 point 4 of the plan added from wave 1 on, which reports and never gates.
Eighteen output files, every one passing `knowledge-index/tools/check_tags.py`. Written up in full
in `knowledge-index/merge/wave1/README.md`, with every agent's report in
`knowledge-index/merge/wave1/REPORTS.md`.

**What the tagging produced.** 825 of the 1,082 records are pattern evidence, 596 pattern links
touch 135 of the 331 patterns, 388 records carry a novel mechanism, 41 are cues of which 15 are
whole-bill cues with no pattern, and 27 are standard links. Every wave 1 record now carries a tag.

**The spot-check fails two of its five gated limits, each by three records.** `pattern_evidence`
differs on 18 of 150, which is 12 percent against a limit of 10, and the pattern match differs on
25 of 150, which is 17 percent against 15. The three role limits pass. A sample of 150 is a far
tighter measure than the pilot's 20, where one record moved a figure by five points; here one
record moves it by two thirds of a point.

**All eighteen were read in full against both taggers' notes, and they fall into three classes.**
Twelve are a failure that is real and is not in a bill's wording: a filibuster lost by yielding
the floor, two chambers passing deliberately different bills so each kills the other's, a court
labelling a question serious without analysis, double counting in a regulatory estimate, a mandate
that hands the existing maker of a device a far larger market. The brief's test is "a mechanism a
federal bill could repeat", and the library holds 22 `process` patterns plus `evidence`, `market`
and court-behaviour patterns for exactly these failures, so the test and the library disagree and
the two runs land on different sides. Three are a faulty form whose only consequence is that a
reader cannot see what the rule says, which close-match rule 5's three consequences leave out.
Three are a scholar's remark that a doctrine is arbitrary, which the brief excludes as a critique
of a legal doctrine while the record states a boundary problem a bill could repeat.

**The pattern-match figure is mostly recall and not disagreement about meaning.** Of the 25, only
5 are also evidence disagreements; of the other 20, sixteen are one run listing a pattern and the
other listing none, and four are the two runs naming different patterns. That is round 8's finding
measured on 150 records instead of 20. Pass 2 reads every candidate for one pattern together,
which is where a missed candidate is caught, so no wording in a batch tagger's brief fixes it.

**The cross-model diagnostic did its job.** Opus against Sonnet differs on `pattern_evidence` for
27 of 150 against the same-model 18, on `level` for 21 against 5, and on `state_only` for 13
against 0. Twenty-two of its 25 pattern differences are one-sided: a pattern Opus listed and
Sonnet did not. One Sonnet agent's own report explains it, saying it read every pattern name but
looked up the full description only for those it weighed. Nothing in the diagnostic corrects
anything, which is its rule.

**Fourteen further defects, every one found by an agent.** The count by how many agents found each
is in `REPORTS.md`. Three are flat contradictions inside the brief rather than judgments, and
those are Claude's to fix: nothing says a standard link must carry `standard` alone although
`check_tags.py` refuses anything else, and **both check failures of this wave were that**; the
`patterns` paragraph names standard links as the only exception to needing `pattern_evidence`
while close-match rule 6 makes cue links a second one; and close-match rule 2 contradicts the
`novel_mechanism` field for a record carrying two mechanisms. Eight agents independently reported
that `changed_since_source` has no rule for a bare date flag, and three wrote out the rule they
invented, all three different. The running total for the merge is 25 defects found by agents and 5
by the person who wrote the briefs; this wave adds 14, every one found by an agent.

**A measured correction to D38, which the project lead is using.** D38 projected the index from
the pilot's rates, 60 percent novel for `loophole` and 28 percent for `red_flag`, each taken from
one source. Measured over every record of those types, the rates are **42 percent and 25
percent**: Freund is richer in distinct mechanisms than the rest of the loophole records, which
the pilot said was likely and could not show. D38 expected 593 novel records from these two types
and the measured figure is 441. Carried into D38's own arithmetic that takes the index from 928
expected novel records to 776, and **from about 600 new patterns to about 505**. The upper end of
the range is unchanged, because it rests on four types whose rate is zero out of a small sample.
The granularity question itself is still the project lead's and this wave does not answer it.

**What pass 1 cost.** 4,431,513 tokens: 3,551,414 for the fourteen batch taggers, 529,089 for the
two blind checkers, 351,010 for the two Sonnet diagnostics. That is about 254,000 tokens per batch
of 80 and about 3,280 per record. Roughly 45,000 of each agent's tokens are the setup it reads
before doing any work, which is why a batch of 80 costs less per record than two of 40.

**One thing pass 3 cannot do as the plan describes it.** This wave's novel pool is 388 records,
which `pass3_task.py` writes as a single task of about 375,000 tokens. Pass 3 exists because only
an agent seeing the whole pool can tell two records with one phrase apart from one failure with
two phrases, and the pilot's pool of 63 fitted easily. A pool of 388 does not fit one context, and
splitting it arbitrarily defeats the pass. The design decision is Claude's and is recorded now
rather than discovered at the point of running.

**The wave is not re-tagged, and pass 2 does not start.** Under pass 1 of the plan a failed limit
means the brief is corrected, its examples are extended with the disagreements, and the wave is
re-tagged. Two thirds of this failure is a question about what the tool counts as a pattern, and
the pilot's history says what happens when Claude answers that kind of question instead: round 5
failed, Claude wrote close-match rule 8 to answer it, round 6 was twice as bad at 35 percent, and
round 7's controlled comparison showed the rule was the cause (D33, working principle 9.9). The
tags stand as they were measured. One re-tag can then carry the answer, the class B and class C
worked examples and the three contradictions together, rather than three re-tags.

**The question for the project lead.** Does a failure the source describes outside a bill's
wording count as pattern evidence, where the library already holds patterns for it? The three
kinds this wave met are a failure in how a bill is made or handled (the largest, and Luce holds
205 of this wave's records), a failure in how a court reads a statute, and a failure in how an
analysis a bill prescribes misleads. D16 answered the neighbouring question on November 13, 2026,
that a failure counts wherever the source found it if a bill could repeat the mechanism, and D31
applied it to statutes struck down. Neither reaches a failure a bill's words cannot repeat at all.
D39 decided on November 14, 2026 that what a process pattern surfaces is a cue, which settles what
a reader sees and not whether the record is evidence, so the tagger's test still sends these
records nowhere. Eighteen of eighteen agents raised this unprompted.

**What it changes, in which files.** New: `knowledge-index/merge/wave1/` (the fourteen tag files,
the blind check, the Sonnet diagnostic, the drawn sample, `README.md` and `REPORTS.md`),
`knowledge-index/tools/agent_folder.py`, `tests/test_worklist.py`. Changed:
`knowledge-index/tools/merge_worklist.py` gains `--exclude` and a `sample` command;
`knowledge-index/tools/pass3_task.py` and `pass4_tasks.py` take a wave's own files by name
instead of the pilot's hard-coded list. Nothing in the pattern library, the records, the routing
or the workflow changed, so the software track's three held files are untouched.

### D48. A failure outside a bill's wording is pattern evidence, where the library holds a pattern for it

**Project lead, November 16, 2026.** Asked, after pass 1 of wave 1 failed two of its five spot-check limits, whether a failure a source describes outside a bill's wording counts as pattern evidence where the library already holds patterns for it, they chose: **yes, it counts.**

**What raised it.** All eighteen agents on wave 1's pass 1 raised the same question unprompted, and twelve of the eighteen disputed records in the 150-record spot-check are this one class: a filibuster lost by yielding the floor, two chambers passing deliberately different bills so each kills the other's, a court calling a question serious without analysis, double counting in a regulatory estimate, a mandate that hands a device's existing maker a far larger market. Each is a real failure, and none of them is in a bill's words. `knowledge-index/merge/wave1/README.md` and `REPORTS.md` hold the full account, and D55 is the merge track's own entry.

**Why it was the project lead's to answer and not Claude's.** It is a question about what the tool counts as a pattern, which `CLAUDE.md` places with the project lead. The pilot also measured what happens when Claude answers this kind of question with a rule of its own instead: round 5 failed the pattern-match limit at 20 percent, Claude wrote close-match rule 8 to answer it, round 6 came out worse at 35 percent, and round 7's controlled comparison showed the rule was the cause (D33, working principle 9.9).

**The evidence that decided it.** The library already holds 44 patterns for exactly these failures: 22 in the `process` family, 13 in `evidence`, 9 in `market`. That is 13 percent of the 331. A record that is evidence for a pattern the library already contains is evidence for it, so the tagger's test, "a mechanism a federal bill could repeat", is narrower than the library it tags into. This is an inconsistency between a brief and the library rather than a change of scope. Answering no would have left those 44 patterns permanently without evidence and dropped most of the 205 Luce records in this wave.

**What it does not widen.** D39 already settled what such a pattern shows a reader: a cue, surfaced as a drafting note, never a finding and never a claim that the bill fails. So this decision changes which records are evidence, and changes nothing about what the tool asserts of a bill.

**Second decision in the same answer: the merge finishes wave 1 and then stops for review.** Pass 1 cost 4,431,513 tokens, measured, at about 3,280 per record. Passes 2 to 4 are estimated at 12 to 16 million, plus about 3.6 million to re-tag the wave with this answer, so wave 1 lands near 20 to 24 million. The remaining four waves hold 12,462 records, about eleven times this one, which projects to somewhere between 150 and 250 million tokens. The project lead chose to finish wave 1 and decide on the rest after seeing one complete wave, rather than authorizing all five now.

**A measured correction to D38, which is separate from both.** Novel-pool rates across every record of both wave 1 types are `loophole` 42 percent and `red_flag` 25, against the 60 and 28 that D38 projected from one source each. Carried into D38's arithmetic that takes the whole index from about 600 new patterns to about 505. The upper bound of 1,400 is unchanged. The granularity question D38 raised is still the project lead's and is still open.

**What it changes, in which files.** The merge track re-tags wave 1 once, carrying this answer, the two smaller dispute classes as worked examples, and the three flat contradictions the agents found in `knowledge-index/agents/tagger/BRIEF.md`. One re-tag rather than three, which is why it waited. Nothing in this repository changes here except this entry.

### D56. Wave 1 is tagged again on the corrected brief, and the spot-check passes

**Claude, November 16, 2026.** Decision D48 answered the question that carried two thirds of pass
1's failure, and pass 1 of `docs/m0-merge-plan.md` says what to do with a failed limit: correct
the brief, extend its examples with the disagreements, and tag the wave again. That is what this
entry records. **Both runs are kept**, in `knowledge-index/merge/wave1/pass1/` and
`knowledge-index/merge/wave1/retag/pass1/`, because the pair is the only evidence of what the
correction did. The full account is `knowledge-index/merge/wave1/retag/README.md` and every
agent's report is `knowledge-index/merge/wave1/retag/REPORTS.md`.

**What changed in `knowledge-index/agents/tagger/BRIEF.md` before the run.** D48's answer with the
evidence that decided it, because a helper agent cannot read this file. What the answer does not
widen, citing D39, because an agent that thinks the tool is about to accuse a bill of a filibuster
failure hedges the role. The three flat contradictions pass 1's agents found. A fourth consequence
in close-match rule 5, a reader who cannot tell what the rule requires, on the reasoning D48 used,
that the pattern list holds patterns for exactly that consequence. And thirteen worked examples,
every record the first spot-check split on that settles a class, taking the examples from 38 to
51. **No rule was written for the third class**, a critique with a mechanism under it: it is
taught by three examples, because a rule Claude wrote for a judgment of that kind doubled the
pilot's disagreement (D33, working principle 9.9).

**The result.** `pattern_evidence` disagreement fell from 18 of 150 to **6 of 150**, against a
limit of 15, and the pattern match from 25 to **19**, against a limit of 22. Both figures are
inside their limits, and the three other role limits pass as before. Across all 1,082 records the
role `pattern_evidence` moved on 116: 107 gained it and 9 lost it, taking the total from 825 to
923. Novel mechanisms went from 388 to 455 and pattern links from 596 to 648.

**Two things the run makes worse, neither hidden.** `level` disagreement doubled, from 5 to 10,
and 221 records of the 1,082 now say in their note that neither `level` definition describes their
failure. That field decides whether something reaches a reader as a finding or in the Bigger
Picture section, so a fifth of the wave is being filed under the nearer of two values its tagger
has said is wrong. **A third value, or a rule that these all take one value, is the project
lead's.** And `state_only` disagreement went from 0 to 5; six agents asked for that field to be
settled by rule and all six derived the same line, which is Claude's to write before wave 2.

**A trap this run uncovered.** `compare_tags.py` leaves worked examples out of the comparison, so
making the disputed records into examples, which the plan requires, changes what a re-run of the
tool reports for the earlier run. Running it against pass 1 today gives 5 of 137 rather than 18 of
150, for files that have not changed. The recorded figure is the true one for that run.
`tests/test_retag.py` holds the recorded figures and holds the reason a recomputation differs.

**The cross-model diagnostic is not comparable with pass 1's, and this is Claude's doing.** Pass
1's Sonnet agents reported weighing some patterns on their names alone, so this run's Sonnet
prompt told them to read all 331 plain descriptions first. That is a change to the method between
the two runs, so the improvement cannot be divided between the corrected brief and the changed
instruction. What it does show is that the one-sided pattern figure pass 1's diagnostic found was
a reading habit and not a limit of the model.

**What this does not do.** It does not fix the eight further brief defects the run earned, which
are listed at the end of the re-tag README. All fourteen batches had to run on one text or the
comparison would have measured two briefs at once, so those corrections wait for wave 2.

**What it changes, in which files.** New: `knowledge-index/merge/wave1/retag/` with eighteen tag
files, the drawn sample, the README and the reports; `tests/test_retag.py`;
`tests/test_outside_wording.py`. Changed: `knowledge-index/agents/tagger/BRIEF.md` and its
examples; the number table in `tests/test_struck_down.py` is now generated, so adding a worked
example never edits it again. Three places in `docs/m0-merge-plan.md` and one in
`knowledge-index/agents/resolver/BRIEF.md` that still carried D15, that a standard link is never
read, now carry D39, which superseded it; that correction also recorded a gap, that pass 4's check
requires a drafting note for every standard link and so leaves a merger no place to put a judgment
that one is wrong, which wave 1's pass 4 closes.

### D49. `level` gains a third value: the cue tier

**Project lead, November 16, 2026.** Asked what a reader should see for a failure that is neither in a bill's words nor a consequence of the bill working as written, they chose a third `level` value, the cue tier, over stretching `bigger_picture` to cover it and over showing nothing.

**What raised it.** The re-tag of wave 1 under D48. By the tenth of fourteen batches, a quarter of all records tagged carried a note saying neither `level` definition fits, about 180 records then and on course for roughly 270 across the wave. The largest single group is the Luce procedure material.

**The gap was between two existing decisions, not new ground.** D17 set `level` to two values and said "every record tagged as pattern evidence gets one of the two": `text` when the failure can be seen in the bill itself, `bigger_picture` when it would remain even if the bill worked exactly as written. D39 then created a third surface, the cue, shown under working principle 3.17 as the procedural fact, where it came from, and the question to ask, with no severity, no confidence and no statement about the measure. D39 gave that surface no `level` value. So the records were pointing at a surface that exists in the design and had no name in the field that routes them to it. D17's rule was written by Claude as a proposal with "the project lead may change it" on its face, which is what has now happened.

**What the third value covers that D39 did not.** D39 decided the question for process patterns. D48 admits three kinds: a failure in how a measure is made or handled, a failure in how a court reads a statute, and a failure in how an analysis a measure prescribes misleads. Only the first is a process pattern. The third `level` value covers all three.

**Why not `bigger_picture`.** It was the cheaper answer and it would have made the field wrong. D17 defines that section as what the policy leaves untouched in the wider issue, and a filibuster lost by yielding the floor is not that: it is a failure in how the measure was handled. Working principle 3.15 would have stopped distinguishing two unlike things.

**What it changes, in which files.** The merge track carries it into `knowledge-index/agents/tagger/BRIEF.md` and `knowledge-index/agents/merger/BRIEF.md`, since pass 4 assigns `level`. `api/analysis.py` and `api/schema/001_analysis.sql` gain the third value where `level` is represented, and the pipeline gains the third output section in M1 step 6.11. The one pattern held on `level` by D43, `deadline-that-distorts-priorities`, may now be resolvable, which is the merge track's to judge rather than this entry's to assert.

### D50. `around_the_text` lands in the analysis schema as a cue table

**Not a project lead decision.** The implementation of D49, and a correction to what D49 said it would change.

**The merge track named the value `around_the_text`**, and its reasoning is worth keeping: `text` and `bigger_picture` both name where the failure lies, so the third should too, rather than naming the surface it routes to. It rejected `cue` and `cue_tier` because `cue` is already a role value and an `adds` value in the tagger's vocabulary, and a record can have the role `cue` while having no level at all, so a level called `cue` would collide with a distinction the checker already enforces.

**D49 said `api/analysis.py` and the DDL would "gain the third value where `level` is represented". There is no such place.** The analysis schema never had a `level` column. It says the same thing structurally, by which table a claim is written to: `level: text` is a row in `finding`, `level: bigger_picture` is a row in `bigger_picture_row`. So the third value needed a third destination, not a third enum member.

**That destination is `api/schema/003_cues.sql`, a table of its own, and the reason is the reason D49 gave for not using `bigger_picture`.** A cue is not a weak finding. D39 and working principle 3.17 say what it is: the procedural fact, where it came from, and the question to ask, with no severity, no confidence and no statement about the measure. Putting it in `finding` would mean making severity and confidence nullable, weakening those columns for every real finding in order to describe something that is not one. In its own table the rule is kept by the columns that do not exist: there is nowhere to put a severity, so a cue cannot acquire one.

**What is enforced, and where.** The database refuses a cue whose question does not end in a question mark, because a cue asks rather than asserts, and refuses a shown cue with no knowledge-index record behind it, through a deferred trigger in the same shape as the coverage rule in `001_analysis.sql`. A cue with no record is the model's own idea of what is worth asking, which is the one thing a cue may never be. `analysis.check_cue` catches the same things before the write, and also refuses a cue carrying a severity, a confidence or a claim of absence.

**Gate 2 now reaches cues.** The roadmap's words are "every finding cites at least one knowledge-index record". A cue is held to it too. That is a widening of a check rather than a weakening, so it needed no permission, and it closes the same hole the trigger closes, one step earlier.

**Three checks were strengthened in passing, each because this change would otherwise have slipped past them.** `tests/test_analysis_schema.py` read only `001_analysis.sql`, so `002_jobs.sql` had never been compared against Python at all, and a type extended by `alter type add value` in a later file read as unchanged; it now reads every schema file and follows the alterations. And `verify_schema.sh` discarded the error text when a statement it expected to succeed was refused, so a failure said only that something was refused. It now prints why, which found the actual cause of the one failure in this change within a minute: a duplicate key in a case Claude had just written, not a fault in the schema.

**`deadline-that-distorts-priorities` is not resolved by this.** The merge track read it and reported that the pattern's deadline is written in the bill, so a reader can find it in the words, and what is behavioural is the neglect it causes. The two pass 4 runs split `text` against `bigger_picture`, which is the boundary between a failure in the words and a failure in how people respond to a law working as written. `around_the_text` is for a failure that is not in the words at all, so it does not reach this one. The hold stands and stays the project lead's.

**What it changes, in which files.** New: `api/schema/003_cues.sql`. Changed: `api/analysis.py` gains `PATTERN_LEVELS`, `LEVEL_GOES_TO` and `check_cue`, and `CLAIM_KINDS` gains `cue`; `api/gates.py` widens gate 2; `api/schema/verify_schema.sh` gains seven cases and reports its errors; `tests/test_gates.py` gains 16 tests; `tests/test_analysis_schema.py` reads the whole schema folder; `api/README.md`. Verified against the real database: all schema checks pass.
### D57. Pass 2 of wave 1, and a defect in every pass 2 run the project has ever made

**Claude, November 16, 2026.** Sixteen Opus agents judged 602 proposed pattern matches in 19
groups, eight tasks with a blind second opinion on each. **566 confirmed, 36 rejected**, over 500
distinct records, with 105 mechanism phrases going to pass 3 and 14 patterns added that no tagger
proposed. The blind runs differ on **24 of 602, 4 percent**, against the pilot's 16 percent on
fifty links (D36). That is the first wave-scale agreement figure this pass has had. **No limit is
proposed for it**, because a limit invented after one good number is not a limit.

**The defect.** Nine agents independently reported that the brief tells them to read
`examples/tasks.json` and the folder does not contain it. The resolver's worked examples are
generated rather than committed, because a committed copy would embed the sources' own words
(repository rule 4), and nothing in the folder assembly generated them. Every agent judged with
the examples' records and pattern entries missing, while the brief told them those examples carry
more weight than any general sentence in it. **The pilot's pass 2 ran the same way, so D36's
figures were measured under it too.**

**The fix, and the test that generalizes it.** `knowledge-index/tools/agent_folder.py` now builds
an agent's generated worked examples when it assembles the folder. A test reads every brief,
finds the example files it names, and fails when the assembled folder lacks one. That test found
the same defect in the merger, pass 4's agent, before pass 4 had run once.

**What the defect cost was measured, not guessed, and the measurement changed the conclusion.**
Three bundles holding every rejected cue link in the pass were judged again with the examples
present: 206 links, **8 verdicts changed, 7 of them from rejected to confirmed**. All three of
the pass's rejected cue links flipped. The agents named the example that did it, a worked cue
confirmed rather than stretched.

**So the run without the examples stays as pass 2's result**, which is Claude's call on how a
pass is run. Three reasons. It is one method across all 602 links with a blind twin on each,
where adopting the three re-judged bundles would leave the pass judged two ways. It is the
stricter run, and the brief's own prose asks for strictness here: it says not to confirm a cue
link to make the cue reachable, because a cue on the wrong pattern surfaces on every bill raising
that pattern. And the worked set confirms 11 of 13, a skew one agent flagged before any of this
was measured, so shipping the examples as they stand would make the pass more permissive without
making it more correct. **The next wave's fix is therefore not only to ship the examples but to
settle whether a marginal cue link is confirmed or refused, and to extend the worked set with
rejections, including a rejected cue link, which it has never contained.** Both runs are kept.

**One thing surfaced for the project lead and not decided.** `constructive-ambiguity` takes 72 of
the `definitions` group's 126 links. Both agents on that group found it independently, neither
let it change a verdict, and both named roughly the same narrower failures inside it. That is the
granularity question D38 raised and the project lead reserved, now with a number on it.

**Two faults of Claude's own, recorded because neither is the agents'.** The dispatch gave the
`process` pair a sentence about failures outside a bill's wording that the other fourteen agents
did not get, so the run used two instruction sets; within each bundle the first and blind runs
had identical instructions, so every per-bundle comparison stands. And sixteen agents shared one
scratch directory, which two of them reported: one agent's helper script was overwritten mid-run
by another's file of the same name. Later dispatches gave each agent its own directory.

**What it changes, in which files.** New: `knowledge-index/merge/wave1/pass2/` with the verdicts,
the blind run, the three re-judged bundles, the index, a README and the agents' reports;
`tests/test_pass2_wave1.py`. Changed: `agent_folder.py` generates worked examples for the
resolver, the clusterer and the merger; `tests/test_agents.py` holds that generally; the merger's
brief names the example file that exists.

### D51. The pipeline steps are built against a stubbed model, and the two stage lists are not the same list

**Not a project lead decision.** M1 step 6 of `docs/roadmap.md`, begun after the project lead said to continue. The approach was put to them first: build the eleven steps against a model seam that can be stubbed, rather than creating an API key and writing the pipeline against live calls.

**Why that order.** A pipeline step is: read the records routed to it, build a prompt, call a model, parse the reply, write it, checkpoint. Only the call needs a key. Writing the rest against live calls would pay for every iteration of what is mostly plumbing, and a recorded reply is what makes the evaluation suite honest later: if replies come from a live model, two runs of one measure differ and the suite measures the weather as well as the prompt. `api/model.py` is that seam. Nothing in it makes a network call, and a test holds that.

**The thing this turned up, which is the important part of the entry.** The repository has two sets of eleven identifiers, both numbered S01 to S11, and they do not correspond.

| | What they are | Where |
| --- | --- | --- |
| Pipeline steps | An order of operations: classify, purpose and promises, questions, section review, and so on | `analysis.STAGES`, from roadmap M1 step 6 |
| Knowledge stages | A partition of the index by subject: structure, definitions, operative provisions, money, and so on | `knowledge-index/workflow.json`, which `routing.json` assigns every record to |

So S04 is "Section review" in one list and "Operative provisions" in the other. Writing `routing['S04_operative']` for pipeline step S04 reads correctly and feeds the step the wrong part of the index, with no error anywhere: the step still gets records, still builds a prompt and still produces findings, drawn from the wrong material.

**A correction to D44 and to `knowledge-index/tools/route.py`.** Both said that each pipeline step reads only the records routed to it. That is the roadmap's sentence and it is true, but it skipped the mapping, and in doing so invited the confusion above. Records are routed to knowledge stages. A pipeline step reads one or more of those stages, and `READS` in `api/pipeline.py` is the mapping. Both documents are corrected rather than left standing.

**Where the mapping comes from.** One entry is stated outright: roadmap substep 6.4 says section review runs "with the records routed to structure, definitions, operative provisions, money, and delegation and enforcement", and a test holds `READS['S04']` to those words. The rest follow from each knowledge stage's purpose statement against each step's description, each marked in the code as inferred rather than stated, so a later reader knows which are Claude's reading and which are the project lead's. Four steps read nothing by design: questions are generated from the measure, the skeptic argues from the findings rather than from material they never rested on, the specific inquiry is a web search, and the absence check searches the Code. `S11_remedy` is read by no pipeline step at all, because amendments are not written during the analysis.

**Prompts are not invented.** The demo supplied first drafts for three of the eleven steps, and the plain single-prompt review of M1 step 5 already has its prompt. (This entry first said four and seven; the count was wrong and D52 corrects it along with the mapping behind it.) The other eight have none, and a step with no prompt refuses to run and says so, rather than improvising one. An invented prompt would be scored by the evaluation suite as though someone had written it on purpose.

**Nothing stops at the first failure.** A step with no prompt, no recorded reply or an unparsable reply is recorded and the run continues, because the caller needs the whole picture of what is missing rather than the first thing that was.

**The cue question mark is now a warning rather than a constraint**, as foreshadowed when it was questioned. What D39 requires is that a cue makes no statement about the measure, and a question mark does not test that: "Did the committee rush this, obviously?" ends in one and asserts freely. The constraint enforced punctuation and blocked a legitimate phrasing with no way around it. Working principle 9.9 covers the case: the rule lives in the merger brief's worked examples, and `analysis.check_cue` warns where a warning can be weighed. Nothing was failing the constraint, so this is not a check weakened to let something pass.

**What it changes, in which files.** New: `api/model.py`, `api/pipeline.py`, `tests/test_pipeline.py` (53 tests). Changed: `api/schema/003_cues.sql` and `api/schema/verify_schema.sh` for the question mark; `knowledge-index/tools/route.py` and `tests/test_routing.py` for the correction above. Verified against the real database: all schema checks pass.

### D52. Every pipeline step has a prompt, and the demo's prompts did not map the way D51 said

**Not a project lead decision.** The project lead said to write the missing prompts. Doing it corrected two things D51 got wrong.

**First correction: three, not four.** D51 and `api/pipeline.py` said the demo supplied first drafts for four of the eleven steps and seven were missing. Three had one and eight were missing. A miscount, repeated into two documents and into what the project lead was told.

**Second correction, which matters more: the demo's prompts do not divide the way the steps do.** D51 mapped step S04, section review, to the demo's `p1.txt`. Reading `p1.txt` shows it is a whole-measure first pass returning classification, purpose, promises, questions, stakeholders, conflicts and the bigger picture, which is steps S01, S02, S03 and S09 and part of S06. It is not a section review and contains no section review. The mapping was a guess from the file being "the first pass", and it would have given section review a prompt asking for a stakeholder map.

So the mapping to demo files is gone. Every step now has its own prompt in `api/prompts/`, written from the roadmap's substep for that step, drawing on whichever part of the demo's text actually applies. `api/` no longer reads anything from `evaluation-set/`.

**The writing style guide was in four places.** The same forty lines sat word for word in `p1.txt` line 52, `p2.txt` line 334, `p3.txt` line 12 and `pm.txt` line 16. It is now `api/prompts/_rules.txt`, prepended to every step, so a change to the house style reaches all eleven rather than three of four. A test refuses a step prompt that carries its own copy.

**A step's prompt carries the library's checks, not its records.** Section review is routed 6,834 records, which no prompt can hold and which is not what the step needs: what it needs is the question each pattern asks. So the prompt carries the patterns routed to its knowledge stages, 234 for section review, with each pattern's check and any check the merge added, and the record ids stay available for a finding to cite once it has one. This also turned up that an original `check` is a string while one the merge added is a dict carrying the record it came from, so both shapes are read rather than assumed, and a test refuses a dict leaking into a prompt.

**A step that needs an earlier step's output and has none does not run.** The skeptic given an empty finding list would return an empty verdict list, which reads downstream as a review that found nothing wrong. That is now `no_context`, in the same shape as `no_prompt`.

**The prompts ask for the schema's vocabulary.** The demo's prompts used their own keys, which the demo then reshaped. These ask for the severities, confidences, finding kinds, reaches, coverage verdicts and the three `level` values that `api/analysis.py` actually holds, and tests compare the prompts against those tuples, so a vocabulary change breaks the prompt that would otherwise ask for a value with nowhere to go.

**What it changes, in which files.** New: `api/prompts/` with `_rules.txt`, eleven step prompts and `plain_review.txt`. Changed: `api/pipeline.py` loads and composes them, gains `patterns_for`, `knowledge_block`, `strip_comments` and `ContextMissing`, and loses `PROMPT_DRAFT`; `tests/test_pipeline.py` grows to 72 tests; `docs/decisions.md` for the count in D51. All eleven steps now run end to end against a stub with nothing unfinished.

### D58. Wave 1 is merged into the library: passes 2, 3 and 4 are done and the wave stops here

**Claude, November 17, 2026.** The project lead authorized finishing wave 1 and then stopping for
review (D48). That is now done. Passes 2, 3 and 4 ran over the re-tagged wave, and
`knowledge-index/pattern-library.json` is rebuilt. Each pass has its own account in
`knowledge-index/merge/wave1/`, and this entry records what the wave produced and what it found.

**Pass 2** judged 602 proposed matches in 19 groups: 566 confirmed, 36 rejected, 105 mechanism
phrases carried forward, 14 patterns added that no tagger proposed. The blind second opinion
differs on 4 percent, against the pilot's 16 on fifty links (D57).

**Pass 3** proposed **202 new patterns**, with 69 additions to existing ones, from a pool of 523
records. It ran in three stages because the pool no longer fits one agent (D57 and the plan's
substep 1a). Nothing entered the library: the list is `knowledge-index/merge/wave1/pass3/`, for
the project lead.

**Pass 4** merged 566 confirmed links and 76 standard links into 135 patterns. **The library now
has 139 of its 331 patterns carrying merged content, against 32 before this wave**, with 608
sources, 312 cases, 376 cues, 694 checks, 92 fixes, 79 statements of law, 112 findings, 104
drafting notes and 31 tradeoffs. Levels across the library: 110 `text`, 18 `bigger_picture`, 11
`around_the_text`. The blind second opinion differs on `level` for 5 of 135 patterns.

**The third level value works.** On the `process` family two blind runs chose the same value for
all 15 patterns, 10 of them `around_the_text`, a value the project lead added the previous day
(D49, named in D50) with no worked example behind it.

**A pattern merged twice was losing one of its merges.** `build_library.py` kept the last entry
it read. Wave 1 shares 28 patterns with the pilot, so 165 items would have vanished silently. An
agent found it. The builder now combines, and refuses to build if two runs give one pattern
different levels rather than settling it by file order. The two runs agree on all 28.

**Four things for the project lead, none of them Claude's to decide.**

1. **202 new patterns against a library of 331** is the granularity question D38 raised, with a
   number on it. It is not reduced here by merging: a merge of two real patterns loses one for
   good, while two near neighbours left apart cost only tidiness.
2. **`level` is a property of a pattern and the pull toward `around_the_text` is a property of a
   record.** Four pass 4 agents said so independently. A pattern whose mechanism is textual can
   rest entirely on records describing how a measure was handled, and those records then reach a
   reader as support for a finding about the words. If D49 was meant to put such failures in
   front of a reader, either the value belongs on a record's contribution or a pattern needs a
   way to route one of its records differently.
3. **The standard-link definition does not describe what arrives.** It names a record that
   describes no failure, and in one family at least nine of nineteen have a filled failure mode.
   The documented failure then passes through as a note that by definition makes no claim that a
   measure fails.
4. **`rejected_standard_links`, which this entry's own author added the day before, is wrong in a
   way its first user diagnosed.** A rejection states a judgment and destroys the material in the
   same stroke, so a merger who is right about the classification can still be wrong to use it.
   It needs somewhere to send the record. The agent withdrew the rejection whose content nothing
   else carried and kept the one whose record is carried elsewhere, which is the right answer
   under a broken field rather than a reason to think the field is sound.

**What the checks caught, and what they did not.** Three defects in Claude's own tooling were
found by agents and not by any check: the library builder's overwrite, and two gaps in the
verbatim check, which refused a drafting note's fix taken from `source.fix` and its cues taken
from `source.cues` although the brief defines both that way. Five agents working blind each did
what the brief said and were refused. All three are fixed with tests. One check added on an
agent's prediction, refusing a quote that opens by reporting what the source said, caught a real
case in this wave's own output within the hour.

**Three worked-example defects, each found by the agents reading them.** Five of the clusterer's
seven example records were inside wave 1's own pool, which the plan asserted could not happen;
the reconciler's example taught an equivalence two agents independently rejected; and the
resolver's examples were never generated into the folders at all, in this wave or the pilot. The
tests now fail if an example record falls in any wave's pool, and if a brief names an example
file its assembled folder lacks.

**The wave stops here, as the project lead directed.** The remaining four waves are not
authorized. What is owed before wave 2 is listed at the end of each pass's README: the tagger
brief's eight items, the resolver's cue calibration, the clusterer's undocumented `pass 2
confirmed` value, which five agents raised and four resolved four ways, and the pass 4 items
above.

**What it changes, in which files.** New: `knowledge-index/merge/wave1/pass2/`, `pass3/` and
`pass4/`; `knowledge-index/tools/compare_merges.py`, `pass3_partition.py`, `pass3_reconcile.py`;
`knowledge-index/agents/partitioner/` and `reconciler/`; `tests/test_pass2_wave1.py`,
`test_pass3_partition.py`, `test_pass3_wave1.py`, `test_library_combine.py`,
`test_outside_wording.py`, `test_retag.py`. Changed: `knowledge-index/pattern-library.json`;
`build_library.py`, `check_merge.py`, `agent_folder.py`, `pass3_task.py`, `pass4_tasks.py`; the
tagger, resolver, clusterer and merger briefs; `docs/m0-merge-plan.md`.

### D59. Pass 4's eighteen reports are written down, and reading them found three more things

**Claude, November 17, 2026.** D58 recorded what wave 1 produced. Its pass 4 README listed a
`REPORTS.md` that was never written, while the retag and pass 2 both have one. Rather than delete
the row, the eighteen agents' reports were recovered from this session's own transcript and read
in full, about 168,000 characters, and `knowledge-index/merge/wave1/pass4/REPORTS.md` is written
from them. It counts each defect by how many of the eighteen found it independently, because two
agents raising the same thing from different bundles, neither able to see the other's work or the
repository, is evidence about the brief, while one agent raising it is worth reading and is not a
measurement.

The four questions D58 puts to the project lead now carry their counts: one case per record cuts
material, raised by **15 of 18**; `may_be_out_of_date` has no usable test, so each agent invented
one, **14 of 18**; the ambiguity of "the script also checks every cue", **11 of 18**; and the
`level` question, **4 of 18**. Twelve further items are listed as owed to the merger brief before
wave 2, none of them fixed, because each changes what an agent reads and wave 1 must stay
reproducible from the brief its agents actually read.

Reading the reports found three things no check had.

**A worked example names five patterns that wave 1 also merged.** A `Merge symbolic` agent
reported that its task gave `title-or-heading-at-odds-with-the-text` 23 links and no standard
link while the worked example held a finished entry for that same pattern id built from one link
and one standard link. Five of the six example pattern ids are live in wave 1's pass 4. The
examples are built from the pilot's links, so no agent was handed a record it had to judge and no
content was leaked. What was handed over is the `level`: both runs were shown `text` for those
five and both answered `text`, so their agreement measures nothing. The 4 percent disagreement
figure stands, because none of the five disagreements is among them, but it is 4 percent of 130
patterns rather than 135. `pass4_tasks.py` now computes the overlap, records it in `index.json`
and prints a warning naming every shared pattern, so no wave's task can be built without it being
seen. The test class that claimed the examples were outside the work asserted nothing of the kind;
it now holds the truth with the number, as the clusterer's did after the same discovery (D58).

**The merger brief's rule about dashes is wrong, and nothing was guarding those fields.** A
`Merge process blind` agent reported that rule 8's sentence, that a dash is banned in "anything
you write yourself, which means `note` and nothing else", is untrue: a check, a tradeoff, a case,
a finding and a cue's question are all the merger's own sentences. It is right. `check_merge.py`
now refuses a dash in `added_checks.check` and `tradeoffs.tradeoff`, the two fields no agent
reported as ever holding copied text. A case and a finding are still allowed one on purpose,
because agents copy reporter citations into them and three wave 1 cases did, and repository rule
4 forbids altering a source's words. This is the only dash guard those fields have ever had:
`tools/lint_text.py` reads no `.jsonl` file at all, because `.jsonl` is not in its list of
extensions. Two agents predicted the opposite, that the lint would trip on a copied citation and
that the tempting repair would be to alter a quote; it cannot, for a reason neither of them could
have seen from inside its own folder. All 15 strings in the committed output that carry a dash sit in
copied fields, and a test holds that.

**The brief's own sentence is left wrong on purpose.** Correcting it would change what a wave 2
agent reads, and wave 1's agents read it as it stands. The checker no longer depends on it, the
plan and `REPORTS.md` both record that it is wrong, and it is in the list owed before wave 2.

**What it changes, in which files.** New: `knowledge-index/merge/wave1/pass4/REPORTS.md`.
Changed: `knowledge-index/tools/check_merge.py` and `pass4_tasks.py`; `tests/test_merger.py`;
`knowledge-index/merge/wave1/pass4/README.md`; `docs/m0-merge-plan.md`.

### D53. A step's prompt is a cached prefix plus a small tail, and the library says when a check can be left out

**Not a project lead decision in substance, but it answers a question the project lead asked.** They asked why granularity was being discussed at all, what the problem with over-adding material actually is, and whether the tool could include as much as possible while still saving on compute. Measuring it showed the granularity question was close to irrelevant and that the real cost was a design fault in how prompts were built. The project lead then said to build all four fixes.

**What was wrong.** Section review sent every check routed to its stages with every section: 234 patterns, 100,077 characters, once per section. On the Green New Deal resolution, 100 units, that is about 2.7 million tokens of input for one step of one analysis. The proposed 202 new patterns would have added 57 percent to that, which is what the granularity discussion was about, and it was the wrong number to look at. The problem was present at a library of 331 and would be present at a library of 50.

**Four changes, and not one of them drops a pattern on a guess.**

1. **The stable part of a prompt now comes first.** The variable section text sat before the checks, which defeats a provider's prompt cache entirely, since a cache keys on a prefix. The step prompts are now instructions only, and `api/pipeline.py` composes house rules, instructions and always-sent checks, then `CACHE_BOUNDARY`, then the checks this unit's wording brought in, then the text. Everything before the boundary is identical for every unit of a step and for every measure.

2. **The always-sent set is in that prefix.** A pattern whose `detect` is `absence` fires on what is not in the text, so there is no trigger to look for and it must always be sent. The same holds for `structure`, which a cue string cannot test. So must any `word` pattern that names no trigger, and 39 of them do not.

3. **A pattern whose own trigger words are absent is left out, with its reason.** The library records `detect` for all 331 patterns and literal `cues` for 76 of the word-triggered ones, for example `["may", "shall", "may, in its discretion", "as appropriate"]`. If none of a pattern's own stated trigger strings is in the text, that pattern cannot fire on it. That is logic rather than likelihood, and `pipeline.omissions` prints every exclusion with the words it looked for. Between 59 and 76 of 219 are explained away per unit on the four demo measures.

4. **Patterns detected by outside facts or by procedure leave the text-reading steps.** `external` goes to the research step and `process` to stakeholders and bigger picture, which is also where cues reach a reader (D39, D49). That is a correctness fix before it is a saving: section review was being asked 15 questions its input could not answer, and 41 external patterns had no step at all.

**What it saves, measured on the four demo measures after converting them back from the demo's own block format to bill text.**

| measure | units | before | with the cache missing | cached |
| --- | --- | --- | --- | --- |
| Green New Deal | 100 | 2,702,000 tokens | 69% | 26,210 tokens, a 103x cut |
| EFTA | 27 | 729,540 | 69% | 23,222, a 31x cut |
| GRANITE | 8 | 216,160 | 70% | 20,533, a 10x cut |
| SAA | 6 | 162,120 | 72% | 23,908, a 7x cut |

The cache-missing column matters as much as the cached one: the saving does not depend on a provider feature. Items 3 and 4 alone take about 30 percent off every call.

**What was deliberately not built.** Embedding similarity over the patterns, scoring them against the section and keeping the best N. The project lead named the objection before Claude did: a family title does not tell you whether a pattern is worth checking. Similarity decides on resemblance, cannot explain an omission, and the patterns most worth catching are the ones whose wording looks least like the bill's. Every exclusion here is a pattern's own stated trigger being absent, and every one can be printed.

**The honest gap.** 39 of the 115 word-triggered patterns reaching section review record no cues, so they are sent every time. Writing their triggers is work on the library, not on the code, and until it is done the saving is smaller than it could be.

**What the granularity question becomes.** Mostly moot. With the prefix cached and cues filtering, a library of 533 costs barely more than one of 331, because no prompt carries the whole thing. The decision the project lead reserved in D38 is still theirs and is still open, but it is no longer a cost decision.

**What it changes, in which files.** `api/prompts/S01.txt` to `S11.txt` are instructions only, with the data blocks removed. `api/pipeline.py` gains `DETECT_ALWAYS`, `DETECT_WHEN_CUED`, `DETECT_HOME`, `CUE_MATCHED_STEPS`, `DATA_FOR`, `CACHE_BOUNDARY`, `cues_of`, `can_fire_on`, `split_patterns`, `matched_block`, `stable_prefix`, `data_section`, `unit_text` and `omissions`. `tests/test_pipeline.py` grows to 90 tests, including one that asserts no measure text appears before the boundary, because a broken prefix is silent: the prompt still works and costs forty times more.

### D54. Triggers written for the 43 word patterns that had none, and six recorded as unfilterable

**Not a project lead decision.** The project lead said to write them, after D53 named the gap.

**What the gap was.** 43 patterns say they are found by particular wording and record none of it, so `can_fire_on` sent them on every call. 39 of the 43 reach section review.

**37 now carry triggers, taken from their own text.** Most of these patterns quote the wording to look for in their own `check`, so the triggers were read off rather than invented: `provided that` for the uncertain proviso, `deem` and `deemed` for the legal fiction, `knowingly` and `willfully` for an unstated mental state, `by striking` and `redesignat` for an unexecutable amendatory instruction, `good cause` and `interim final` for a route around public comment, `$` for a dollar figure that is not indexed.

**Six are recorded as unfilterable, with the reason, and that half matters as much.** Their triggers would be a comma, or `shall`, or `a` and `the`, or the tense of a verb. A trigger that matches every section filters nothing while looking as though it does, which is worse than no trigger at all, because the next person reads the field as done. So `not_cue_filterable` carries a sentence saying why, `can_fire_on` returns true for them without consulting anything, and a test refuses a trigger drawn from a list of words that are in every provision. Two triggers of Claude's own, `unless` and `if the`, were caught by that test and removed.

**The 331 originals were not edited.** `cues` is an original field and `tests/test_repository.py` holds every field of every original unchanged, so this is a separate input, `knowledge-index/pattern-cues.json`, which `build_library.py` adds to the library as `cue_triggers` beside the originals' own `cues`. `pipeline.cues_of` reads both. An id in that file which is not a pattern, or which is a pattern that already had cues, raises at build time rather than being ignored, because a typo would leave its pattern sent on every call forever and look exactly like the state the file exists to fix.

**What it changed, measured.** The always-sent block for section review falls from 74,345 characters to 62,462. Checks explained away on a realistic subsection rise from 59 to 76 of 219, to between 77 and 109. With a provider cache missing entirely, section review now costs about 59 to 64 percent of what it did before D53, against 69 to 72 percent after D53 alone. Cached, the Green New Deal resolution's 100 units come to about 24,500 tokens against 2,702,000 before, a 110 times cut.

**What it changes, in which files.** New: `knowledge-index/pattern-cues.json`. Changed: `knowledge-index/tools/build_library.py` reads it and refuses a bad id; `api/pipeline.py` reads both cue sources and honours `not_cue_filterable`; `tests/test_pipeline.py` grows to 101 tests; `knowledge-index/pattern-library.json` rebuilt; `docs/parallel-tracks.md` records that the merge track has finished and its file ownership has lapsed.

### D60. The merger and clusterer briefs are corrected for wave 2, and six items are left alone

**Claude, November 18, 2026.** D59 wrote down what wave 1's eighteen pass 4 agents reported and
listed twelve items owed to the merger brief, plus the clusterer item that pass 3's README called
the first thing to fix before wave 2. Those are now fixed, and this entry records which were
deliberately not.

**The clusterer brief and its input schema never mentioned a value the task builder writes.** Both
said a mechanism phrase comes from pass 1 or from a rejected pass 2 link. The builder also writes
`pass 2 confirmed (<pattern-id>): <reason>`, and 41 of wave 1's 523 pool records carried one. On a
confirmed link the phrase is the half of the record the matched pattern does not reach, so the
record is covered and uncovered at once. Five of the eight bucket agents asked what it meant, four
answered it four different ways, and two filed bug reports against a field behaving as designed.
The brief now names all three forms, says what the third one is, and warns that a record whose
every phrase is confirmed may hold nothing novel at all, which `pass3_task.fully_confirmed` has
been able to compute all along without anything telling an agent those records existed.

**Ten of the merger brief's twelve items are written in.** The counts are the reason each is
there, from `knowledge-index/merge/wave1/pass4/REPORTS.md`: one case per distinct episode the
record names rather than one per record, which fifteen of eighteen agents said was cutting real
material; a usable test for `may_be_out_of_date`, which fourteen said they each had to invent,
now set true wherever a record carries any currency flag, because the field is a flag for a later
pass to check rather than a ruling, and because that is the rule the tagger brief already used
for its own dating flag; "every cue" meaning every cue, which eleven named as ambiguous; a table
naming every checked field and the places each may be taken from, which nine asked for and which
five had tripped over when their own checkers refused correct output; that a quote from a
`statement` must be a span in which the source speaks; that a pattern's `detect` does not decide
its `level`; that a check is the merger's own sentence, rewritten to stand alone and pruned where
it only restates the pattern's own; three duplicate rules, covering two editions of one document,
two sources describing one episode, and what the copy may carry; that a fix is a copied span and
that a fix which would produce the failure the pattern warns about is dropped; and rule 8, which
claimed the only field the merger writes is `note` and now names the rest.

**Two things the agents did unasked became instructions.** All eighteen wrote their own checker
before writing the output, several as a separate program so it would not inherit the builder's
mistakes, and four extracted every quote by anchor rather than retyping it. That is now in the
brief. So is a better question for the reply: where a record's own failure sits somewhere other
than its pattern's, which arose six times in one bundle, rather than only where the records
disagree with each other, which can hardly happen in a family of one-record patterns.

**One check is stronger.** `check_merge.py` now requires every added cue to be its record's own
words, against the source's fields or the reader's according to the cue's own `whose`. This
settles the ambiguous sentence by making the strict reading true, and it cost nothing: all 360 of
wave 1's added cues were already verbatim, 174 source cues in source fields and 178 reader cues
in reader fields. Two agents had asked for exactly this, on the ground that a cue is the field
most likely to be tidied while being shortened.

**What was measured rather than assumed.** `fixes.fix` was a candidate for the same treatment and
is not enforced, because 83 of wave 1's 86 fixes are verbatim and three are not: where both fix
fields are empty the worked example takes the fix out of the statement, and three agents composed
one. Enforcing it would have failed committed output, so the brief states the rule instead and
the next wave can be measured against it. `cases.case` is not enforced either, and deliberately:
it is the merger's rendering and it carries copied citations.

**Six items are left alone, and not for lack of time.** Three are questions D58 put to the project
lead, and the brief now says outright that it is not deciding them: the per-record `level`
question, the standard-link definition, and the field that destroys what it refuses. One is a
defect in a library pattern rather than a brief: `no-protection-from-later-implied-override` tells
a drafter to add a clause that its only record reports a court declining to honour. One belongs to
pass 2, which is the resolver's cue calibration, and its README sets out the measurement. The
last is the one six agents asked for and it cannot simply be written: a worked example at
`around_the_text` and one of a rejected standard link. Every pattern the pilot merged came out
`text`, and the examples are built from the pilot's links, so neither example exists to be drawn
from. Building them means taking examples from wave 1's own output, which is clean for wave 2
because its records are a different type, but which raises the pattern-id overlap D59 recorded.
That is a design question and it is named rather than guessed at.

**Wave 1 stays reproducible.** The brief its agents read is the version at commit `6145f34`. Git
history is the record, as it was for the second version of this brief (D42). `tests/test_merger.py`
holds every new sentence, so a later edit cannot quietly undo one, and it also re-runs the checker
over all 270 committed entries. That last test records something nobody had written down: the
pass 4 task is reproducible from the fourteen `wave1-rest-*.jsonl` tag files and
`pass2/verdicts.jsonl`, and from nothing else, because the two other files in that folder are
second taggings of the same records for the spot-check and the cross-model diagnostic, and
including either puts conflicting roles into the task.

**What it changes, in which files.** Changed: `knowledge-index/agents/merger/BRIEF.md`;
`knowledge-index/agents/clusterer/BRIEF.md` and its `input.schema.json`;
`knowledge-index/tools/check_merge.py`; `tests/test_merger.py` and `tests/test_clusterer.py`;
`knowledge-index/merge/wave1/pass4/REPORTS.md` and `pass3/README.md`; `docs/m0-merge-plan.md`,
where the pass 4 items are also put back in the order D59 left them out of.

### D61. Pass 5's machinery is built, and retrieving an official text is the hard part

**Not a project lead decision.** The project lead said to build pass 5, and to follow the "may" example through because they had checked it by hand and were confident it would resolve. They then suggested using the Internet Archive as a backup, which is what made it resolve.

**What was built.** `knowledge-index/tools/authority.py` retrieves an authority, stores the raw bytes and the extracted text under `sources/authorities/`, and records the sha256 of what was read. `knowledge-index/tools/check_law.py` is pass 5's check 1: it finds every quote in a topic file in the stored text, or refuses it. Topic files are `knowledge-index/current-law/topics/<topic-id>.json`, and one is worked end to end.

**The finding, which is the point of this entry. Retrieving an official text that a script can check a quote against is far harder than the plan assumed.** Measured on November 17, 2026:

| source | result |
| --- | --- |
| United States Reports to volume 501 (pre-1991) | govinfo, clean HTML |
| United States Reports 502 and after | supremecourt.gov bound volume PDFs only |
| a slip opinion, once its volume is bound | **removed from supremecourt.gov, 404** |
| the Library of Congress per-case PDFs of that era | image-only scans, no text layer |
| the Code, the Statutes at Large, bills | govinfo and uscode.house.gov, clean |

So for a case authority between 1991 and about two years ago there is no official machine-readable full text that a script can verify a quote against. The bound volumes do carry a text layer, but their opinion bodies are typeset with subset fonts whose glyph codes need the embedded mapping table, which `extract_pdf` does not decode: on volume 531 it returns the tables of cases and not the opinions. The project lead predicted this would cause problems throughout the project, and they were right.

**The project lead's suggestion is what resolved it, and it generalizes.** The Internet Archive holds a capture of the Court's own PDF from when it existed. That is not a secondary source: it is the same 109,638 bytes the Court served, now hashed and stored in this repository. The citation stays with the United States Reports, the official URL is recorded, and the archive URL is recorded as where the copy was obtained. Two traps found doing it, both now written into the worked topic: the archive's availability API returned a 2025 snapshot which is a capture of the **404 page**, and only the 2017 captures hold the opinion; and the plain archive URL serves the Wayback toolbar as HTML, so the raw bytes need the `id_` modifier.

**On the "may" question itself. (Corrected the same day: Claude read the sentence wrongly and the project lead caught it. The original paragraph said the authority was weaker than the project lead's recollection. On the half about may, it is not.)** *Kingdomware Technologies, Inc. v. United States*, 579 U.S. 162 (2016), says: "Unlike the word "may," which implies discretion, the word "shall" usually connotes a requirement." The sentence has exactly one qualifier, "usually", and it modifies what **shall** connotes. The clause about **may** is unqualified. Claude's first draft of the rule said the Court "says of may only that it implies discretion", which reads the unqualified half as the weaker one and inverts the sentence; the project lead said so and the rule was rewritten to state where the qualifier sits. What working principle 3.9 forbids here is not stating may's clause plainly, it is strengthening the Court's verb: "implies" is not "means", and neither is "absolutely permissive". A test now holds the rule to the Court's own verb and refuses "always", "in every case", "absolutely" and "never" in it. *Cortez Byrd Chips*, 529 U.S. 193 (2000), is reported to qualify this further, saying the mere use of may is not necessarily conclusive, and it is recorded as a lead and **not relied on**, because the only machine-readable copy found is an image scan and 3.9 forbids attaching a citation that has not been read.

**One judgment call in the checker, with its risk stated.** Extraction carries the typesetter's kerning into the text, so the Court's sentence stores as "Unlik e the word ... con notes a req uirement". A literal comparison would fail on a quote that is genuinely present, which would teach whoever writes topics to paraphrase until the check passes. So whitespace is removed from both sides and nothing else is changed: no case folding, no punctuation stripping. The cost is that "may be" and "maybe" become one string, held down by keeping case and punctuation significant and by refusing any quote under 40 characters.

**A decoding bug worth recording.** A PDF escapes bytes above 127 in octal, so the Court's curly quotation marks arrived as `\223` and `\224` and then as unprintable control bytes. A quote stored that way is not what the authority prints and a reader shown it would see mojibake, while the quote check would still pass. Both the octal escapes and the PDFDocEncoding quotation marks are now decoded, and a test refuses a control byte in the stored text.

**What is not built.** The agent half: pass 5 items 2, 4 and 6, meaning the writer that finds an authority for each of the remaining 74 questions and the separate checker that confirms each passage supports its sentence at the same strength. That is a session's work of the same shape as the merge. It waits on nothing except a decision about how to run it, since the retrieval problem above now has an answer.

**What it changes, in which files.** New: `knowledge-index/tools/authority.py`, `knowledge-index/tools/check_law.py`, `knowledge-index/current-law/topics/may-permissive-or-imperative.json`, `sources/authorities/` with the stored opinion, `tests/test_current_law.py` (20 tests). Changed: `docs/m0-merge-plan.md` records what pass 5 now has; `tests/test_docs.py` loses `sources/authorities/` from its not-committed list, since it is committed now.

### D62. D32 is lifted: the keys are obtained now rather than when the tool is ready

**Project lead, November 17, 2026:** The project lead directed that all the keys the project needs be obtained now, to speed up the work.

**What this reverses.** D32, November 14, 2026, held that no API key would be created until the full tool was ready to run, on the project lead's direction that the API was not needed yet and was for when the full tool was ready to run. Three days of building has changed what that costs. M1 steps 5, 6, 10, 11, 12 and 13 all need model calls from a server, and they are the largest remaining block of version 1. The pipeline runs end to end against a stub today, so the key is the only thing between it and a real run.

**Claude obtains none of them.** Creating an account or an access key, and entering any credential or payment detail, are things Claude does not do, whoever asks. What Claude does is name exactly which keys are needed, what each unblocks, where each is issued and what each costs, and wire the repository to read them once they exist. The project lead creates each one.

**Where a key goes, and the rule that does not change.** The model key is the file `.lrt-api-key` at the repository root, created by the project lead only, never committed, and never read, printed or typed by Claude (`infra/README.md`). Every other key goes in an environment variable on the server, never in a file in the repository. Repository rule 3 stands: keys, tokens and passwords are never committed.

**The list, with what each unblocks.**

| Key | Unblocks | Issued by | Cost |
| --- | --- | --- | --- |
| Anthropic API | M1 steps 5, 6, 10, 11, 12, 13: every real pipeline run, the plain single-prompt review, cost and timing, the evaluation runner and the baseline | console.anthropic.com | usage |
| api.data.gov, one key | GovInfo and OpenFEC both accept it | api.data.gov/signup | free |
| Congress.gov API | M2: measures, text versions, members and committees. The roadmap requires staying under 5,000 requests an hour per key | api.congress.gov/sign-up | free |
| Senate lobbying disclosure | M5 step 4: registrations and quarterly filings | lda.senate.gov | free |
| OpenSecrets | **Not needed for the plan as written.** M5 step 5 uses OpenFEC, which the api.data.gov key covers. OpenSecrets appears in the documents as an option the funding model decides, not a dependency | opensecrets.org | licensed |

No key is needed for `congress-legislators` (GitHub files), supremecourt.gov, uscode.house.gov, gao.gov or crsreports.congress.gov.

**What it does not unblock.** Hosting and budget, still open since November 12 (D34), which gates M6 and any deployment. And the merge waves 2 to 5, which are agent work on the subscription and need no key at all.

### D63. An audit is opened on every rule that rests on Claude's reading of a text

**Project lead, November 17, 2026**, after Claude misread a Supreme Court sentence: The project lead raised a concern that, as in that case, Claude may have overcorrected and misread legal text, and so imposed arbitrary restrictions or made arbitrary decisions through imprecise reading. They asked to review all of the rules and patterns, and the decisions Claude made about them, to confirm the same mistake had not been made throughout, and asked that this be bookmarked for a later review.

**The worklist is `docs/reading-audit.md`.** Thirteen items, with where each lives, what text it rests on, and a priority set by how much depends on the reading rather than by how likely it is to be wrong. Nothing in it is reviewed yet. This entry exists so the bookmark is in the record rather than in a conversation, since the next session may run from a different account.

**The concern is well founded and there are two confirmed instances, not one.** The first is the hedge in Kingdomware, where the sentence's one qualifier modifies what *shall* connotes and Claude read it as hedging the clause about *may*. The second is in the same exchange: Claude told the project lead that a pattern carried state and municipal law in its `law` field, in breach of working principle 2, when the record's own `federal_applicability` reads `direct` with a written reason that the principle reaches Congress. The judgment Claude said was missing had already been made by the tagger. In the same message Claude also said the index records applicability per source and not per record, which is false.

**Both errors point the same way, and that is what makes the audit tractable.** Each made the tool more restrictive than the material warrants: one invented a hedge, one invented a scope violation. A third of the same shape was caught before this entry existed, the database constraint requiring a cue's question to end in a question mark, which enforced punctuation and called it a principle (removed in D53). So the audit looks hardest wherever Claude narrowed something, marked something unusable, or added a constraint of its own, and not where Claude permitted something.

**What is out of scope**: decisions the project lead made, and the content of the original 331 patterns.

**The structural fix is worth more than the audit itself.** `READS` in `api/pipeline.py` marks each entry **stated** or **inferred**, so a reader can see which came from the roadmap's words and which are Claude's reading. That convention lives in one file and belongs everywhere Claude interprets a text: the rule says what it rests on and quotes it. Both confirmed errors would have been caught at writing time by that discipline, because writing out the sentence a rule depends on forces you to see which word the qualifier touches.

### D64. Version 1 ships on the patterns we have: the merge pauses and grounding is not a version 1 requirement

**Project lead, November 17, 2026**, in their words: The project lead stated that they have personally vetted the 331 patterns and questioned why so many tokens were being spent on this for version 1. They said the patterns are real, and that whether or not they are grounded, a version 1 of the tool can ship. They directed that the requirement that patterns be grounded in an authority source be exempted, so the work could move on to demonstrating the tool's capabilities. They directed that the merge pause where it stood, that the library hold the 331 patterns plus the additional patterns already extracted from authority sources that can be merged in, and that building the rest of the tool continue as version 1, so that there is a live demo online where people can upload legislation and run it through the tool. They described it as a demo for now, with a more rigorous version to be worked on later.

**Claude's part in this, stated plainly.** A grounding requirement that belongs to a later authoritative version had been allowed to set the schedule of a demo. That is the same over-restriction D63 opened an audit about, applied to the plan rather than to a rule, and it cost days.

**The library is now 533 patterns.** The 331 the project lead vetted, plus wave 1 pass 3's 202 proposals, which were already extracted from the sources and were waiting on a pass 6 review that does not exist. Each of the 202 carried exactly the six fields a library entry needs, every one uses one of the library's existing 19 families, there were no id collisions and no duplicates, so nothing in the stage map changed.

**Nothing pretends to be vetted that is not.** Every entry carries a `vetting` field: `project_lead_vetted` for the 331, `wave1_pass3_proposed` for the 202. A proposal keeps the record ids it was drawn from, the mechanisms that produced it and the reasoning, so what it rests on is one lookup away even though no human has reviewed it. The field is called `vetting` and not `origin` because the original patterns already have an `origin` field of their own, and overwriting it would have changed an original field: `tests/test_repository.py` refused the first attempt and caught it.

**The routing now reads the library rather than the originals file.** Without that the 202 would sit in the library and no pipeline step would ever be given one. Section review goes from 219 patterns to 339 and its standing instructions from 63,007 characters to 93,384. The per-section cost does not move, because that block is the cached prefix of D53: adding 202 patterns to the library is close to free at analysis time, which is the thing that work bought.

**What this cancels for version 1.** Merge waves 2 to 5, about 230 million tokens and four weeks. Passes 6 and 7. And pass 5 is no longer on the critical path, because a demo that reports what a bill's own words permit does not need the rule library at all. It is better to say the tool shows no statements of law in version 1 than to waive gate 8: gate 8 then has nothing to withhold, rather than being switched off.

**What does not get waived, and this is the one thing Claude would press.** The gates that stop invention are cheap and stay: a quote must be in the measure's text, a finding must cite a record, a claim about the world must carry a source and a date, generated text must pass the style check. And conflicts of interest naming living people are the real exposure in a public demo where strangers upload bills; M6 has a legal review for exactly that. Claude recommends the demo report conflicts at the level of offices and roles and not named individuals until that review has happened. That is the project lead's call and is not decided here.

**One debt, counted rather than hidden.** 28 of the 202 are word-detect patterns with no trigger strings, so they are sent on every call. That is safe, because a pattern with no trigger is always sent and nothing is lost, and it is not free, because each sits in the cached prefix. A test pins the number at 28 so it is visible, and finishing them makes that test fail and say so.

**What it changes, in which files.** `knowledge-index/tools/build_library.py` reads the proposals and marks every entry's `vetting`; `knowledge-index/tools/route.py` routes the library; `knowledge-index/pattern-library.json` and `routing.json` rebuilt. Tests rebased from counts of 331 onto the `vetting` field, which keeps the two invariants that matter, that no original is lost and no original field changed, while allowing the library to grow.

### D65. Rule 5 of the merger brief was wrong in both directions, measured across the whole index

**Claude, November 18, 2026.** D64 paused the merge and put wave 1's 202 proposed patterns into
the library. Checking that landing, two facts about `federal_applicability` turned up that bear on
the brief rather than on the library.

**No record in the index reads `state_only`.** All 13,670 carry the field and the values are 5,738
`direct`, 7,726 `transferable` and 206 `unclassified`. Rule 5 of
`knowledge-index/agents/merger/BRIEF.md` told a merger to leave a record's content out where the
level reads `state_only`, so that branch has never once fired and exists for a value the index
does not use. Several wave 1 agents reported "no record in this task is `state_only`"; that is
true of every task there will ever be, unless the index gains the value later.

**`unclassified` is a real value the rule never named.** A `Merge small families` agent met one,
reported that rule 5 names only `state_only`, `direct` and `transferable`, and had to decide for
itself; it kept the content, which is right. The rule now states what is kept rather than listing
values, so a value the index gains later is covered without another edit.

Both corrections are in the brief with the measurement beside them, and `tests/test_merger.py`
holds the three counts and the absence of `state_only`. That test is deliberately written to fail
if the index ever gains a `state_only` record, because that is the case which would make the
exclusion branch live, and discovering it from a test is better than discovering it mid-wave.

**A correction to the record, which the software track asked for.** That session told the project
lead the index records applicability per source rather than per record. It is per record: every
one of the 13,670 has its own `level` and its own written reason. The session has already
corrected it, and the measurement above is the confirmation. The brief now says so in rule 5,
because the field is always the thing to read and never the source it came from. The sampled Black
1911 records about city charters read `transferable` rather than `direct`, but nothing turns on
which of the two it is: only `state_only` would have excluded the content, and no record carries
it.

**What it changes, in which files.** Changed: `knowledge-index/agents/merger/BRIEF.md` and
`tests/test_merger.py`.

### D80. Conflicts of interest name people, precisely. And the real model client is written

**Project lead, November 17, 2026:** The project lead stated that a conflict of interest depends on how it is framed, and directed that the tool be precise about names.

**This overrules Claude's recommendation in D64**, which was to report conflicts at the level of offices and roles until M6's legal review. The project lead's answer is that the exposure is not in naming a person, it is in how the claim is framed, and the tool already has the machinery for framing: the demo's conflict-of-interest taxonomy sets the kinds of personal tie, the levels of evidence, the guards and the neutral wording, and M1 substep 6.6 already requires current, dated, sourced facts and marks an inferred interest as a suggestion. So names are in, and precision is the requirement.

What that means concretely, from the rules that already exist: a conflict entry states the tie in one direct sentence naming the person or body, carries the specifics and the safeguard the text provides or lacks, states only ties that are publicly documented, never alleges wrongdoing, marks anything not in the measure's text as unverified, and returns an empty list rather than reaching. Gate 3 requires every claim about the world to carry a source and a date, which is the part that keeps a named claim checkable, and M2 step 10's review queue holds any finding naming a living person before it appears publicly. None of that is new; what is new is that Claude is not to replace a name with a role in order to feel safer.

**Claude's one reservation, recorded and not acted on**: M6's legal review of claims about people is the project lead's to schedule, and until it happens the demo will name people on Claude's reading of what is publicly documented. That reading is the faculty D63's audit was opened about.

**Second part: `api/anthropic_model.py`, the real implementation of the seam.** Written against the bundled Claude API reference rather than from memory, which was the right call four times over. The default model is `claude-opus-5-5`, not the id Claude would have written. Thinking is always on and cannot be disabled, so depth is set with `output_config.effort`, whose default on this model is `medium`: the strong model is set to `high` explicitly because findings and adversarial review are the work. A policy decline arrives as HTTP 200 with `stop_reason: "refusal"`, not as an error, so it is checked before the content is read, and server-side fallbacks are on by default, which matters for a tool that reads legislation about crime, weapons and surveillance. And a reply that large has to be streamed or it hits an HTTP timeout.

**The caching built in D53 is what this plugs into.** Every prompt is a stable prefix, then `CACHE_BOUNDARY`, then the part that varies by unit. The prefix goes in `system` with `cache_control`, the tail in the user message. A test asserts that two units of one step produce the same prefix, which is the thing that makes a forty section bill pay for the library once.

**One deliberate exception to a standing constraint.** Everything else in `api/` is standard library only, because `tools/check.py` installs nothing and that is what lets continuous integration run on a bare machine. That constraint is about the checks, not the server, so the SDK is imported inside `complete` rather than at module scope: the test suite imports this file and exercises the splitting, the model mapping, the cost arithmetic and the refusal handling with no SDK and no key. A test holds the import where it is. The deployed server needs `anthropic` and Python 3.10 or later, which the 1.x SDK requires, so it is the one piece of this project that will not run on the Mac, which has 3.9.6.

**Cost is recorded per call**, from the API's own token counts, at the current prices: Claude Opus 5.5 at $4 and $20 per million tokens with cache reads at $0.20, Claude Haiku 5.5 at $0.10 and $0.50. That is M1 step 11's measurement, and `AnthropicModel.spent()` is what a per-analysis budget would read.

**What it changes, in which files.** New: `api/anthropic_model.py`, `tests/test_anthropic_model.py` (26 tests). Changed: `.gitignore` gains `.lrt-api-key`, so the key cannot be committed by accident even though it is the project lead who creates it.

### D81. The keys have one place to live, and a key pasted into a conversation is rotated rather than moved

**Project lead, November 17, 2026**, pasting an api.data.gov key into the session and asking whether Claude could create the Anthropic one.

**Two answers, one of which Claude overstated and the project lead corrected the same day.** The api.data.gov key was not written into the repository, into any file, or repeated back, and that part stands. But Claude said a key pasted into a conversation "is compromised whatever else is true" and should be rotated. The project lead replied that showing an API key for a government website is fine, and that they did not see a problem with it. They are right, and the correction is recorded here rather than left in the conversation.

An api.data.gov key is free, self-service, and gives read-only access to data that is already public. It exists for rate limiting and usage counting, not access control. No billing is attached and there is no account to take over. The realistic worst case if someone else holds it is that they consume the hourly request allowance and this tool's calls are throttled. That is an inconvenience. An Anthropic key, which spends money, is a different class of thing, and Claude applied one rule to both.

**What does still hold, for a different reason than secrecy.** A key stays out of git. Not because it is dangerous but because `README.md` has a section headed "Before anything is made public", so this repository is intended to become public, and anything in git history is permanent and tedious to remove. That reason applies to a rate-limit key as much as to a real secret, so `api/keys.py` and the ignore rules are right either way.

**And no, Claude does not create an API key or an account**: that means acting as the project lead on a service and entering a credential, which Claude does not do whoever asks. The three steps were given instead.

**What was built, so a key works the moment it is placed.** `api/keys.py` names all four services, the environment variable and the untracked file each may live in, what each unblocks and who issues it. Every function answers a yes or no question: `is_present`, `missing`, `report`. Only `read` returns a value, it is called at the point of a request and nowhere else, and it raises rather than returning an empty string, because an empty string would be sent as authentication and fail obscurely.

**The rule it follows is the one `infra/README.md` already set for the model key**, now applied to all four: created by the project lead only, never committed, never read, printed or typed by Claude. A key is not passed as a function argument anywhere in this project, because a value that travels through arguments reaches a traceback, a log line or an error message sooner or later.

**What the tests hold.** That git ignores each of the four key files, that none is tracked today, that nothing in the repository's history looks like a model key, that `report` prints no value even when a key file exists, and that a missing key raises with the environment variable and the issuing URL in the message. Only `anthropic` is marked as needed for the demo, and a test holds that too: the other three are for later milestones.

**Status of the four.** None is set. Only the Anthropic key is needed for a working demo. api.data.gov is for GovInfo and OpenFEC, Congress.gov is for opening a measure by number or link, and the Senate lobbying disclosure site was down when the project lead tried it, which costs nothing because that key belongs to M5.

**What it changes, in which files.** New: `api/keys.py`, `tests/test_keys.py` (13 tests). Changed: `.gitignore` gains the three key files it did not already carry.

### D82. People pay per analysis, credits can be granted, and the quote is a cap

**Project lead, November 17, 2026:** The project lead directed a pay per analysis model: the tool estimates what an analysis will cost and asks the visitor to pay for that analysis, rounding up a little to cover administrative costs. They also asked for the ability to give out token grants so people can use the tool for free, and for the ability to run analyses on the project's own account.

**This is new scope.** Payment appears nowhere in `docs/roadmap.md`. M2 step 7 has accounts with email sign-in and M6 has launch readiness, but nothing about charging for a run. So this entry opens it rather than recording a step.

**What is built: the estimate, the quote and the ledger.** `api/credits.py` and `api/schema/004_credits.sql`. A run is estimated from the prompt sizes the pipeline actually produces, quoted with a margin, held against a balance, run, then settled against what it really cost. Credits can be granted with who gave them and why. There is a single house account, so a run on the project's own budget appears in the same ledger as everyone else's instead of being invisible.

**The one decision inside it worth arguing about: the quote is a cap.** If a run costs more than quoted, the run stops and the charge is the quote. The schema refuses a settlement above its own quote, so an underestimate is the project's loss and never a surprise on someone's card. That is also the only thing that forces the estimate to be good, because the cost of being wrong lands on the person who wrote the estimator.

**What a quote looks like on the measures we have**, from the real prompt sizes:

| Measure | Units of work | Estimate | Quoted |
| --- | --- | --- | --- |
| GRANITE | 18 | $0.65 | $1.00 |
| EFTA | 37 | $1.21 | $1.90 |
| Green New Deal | 110 | $3.35 | $5.10 |

(Superseded within the hour by D83, which doubled the margin and made the quote a flat price rather than a cap. The current prices are in that entry.)

**The margin was 1.5 here and is 2 since D83. It is a judgment, not a calculation.** The estimate is exact about the text sent to the model and a guess about the length of what comes back, and output costs a hundred times a cached read, so the output guess dominates the price. `MARGIN_BASIS` says that in plain words and goes onto the quote the visitor sees, rather than living only in the source. The moment M1 step 11 measures real output lengths, the margin should shrink and the estimate should be re-derived.

**Four rules are in the database rather than in application code**, because an error in money is not fixed by rerunning anything. Money is integer cents, with no floating point column holding a price. The ledger is append only, so "why is this balance what it is" always has an answer. A balance cannot go negative, checked on the running total each row carries. And a settlement cannot exceed its quote. `api/schema/verify_schema.sh` proves all nineteen of these against a real database, including that a balance which is not the running total is refused by a trigger rather than trusted.

**A charge under 25 cents is not made at all.** Processing it costs more than it recovers, so such a run is free.

**What is deliberately not built, and what is not Claude's to decide.** This module takes no payments: no processor, no card, no checkout, and a test refuses payment code appearing in it. Connecting it to a processor needs decisions that are the project lead's and that have obligations attached: which processor and the account with it, tax and VAT handling, what happens when a run completes but the gates withhold everything so the visitor paid and saw nothing, how a dispute is handled, and what the tool promises about an analysis it sold. None of those is answered here.

**What it changes, in which files.** New: `api/credits.py`, `api/schema/004_credits.sql`, `tests/test_credits.py` (32 tests). Changed: `api/schema/verify_schema.sh` gains nineteen money cases.

### D83. Stripe, a flat price at double the estimate, and nothing shown means nothing charged

**Project lead, November 17, 2026**, three decisions in one exchange. On the processor, the project lead chose Stripe. On the margin, they directed a margin of 2 rather than 1.5, with the project absorbing the cost if a run goes over, while charging the margin regardless. And they asked a question that changed the design: why the gates would ever withhold everything.

**The margin is 2, and the quote is now the price rather than a cap.** D82 had the charge reduced to what a run actually cost. It is now flat: the project keeps the difference on a cheap run and absorbs it on a dear one, and nobody has to explain a bill that varies. Current prices, from the real prompt sizes: GRANITE **$1.30**, EFTA **$2.50**, the Green New Deal resolution **$6.70**. `margin_kept_cents` records which way each run went, so the margin can be judged against real runs rather than argued about.

**The wording the visitor sees had to change with it, and that is the part worth noting.** D82's text promised "if the run costs less than this, you are charged less", which stopped being true the moment the price became flat. Text shown to someone who is paying is part of the behaviour, not documentation, so a test now refuses the phrase "charged less" in it and requires "flat price" and "not charged at all".

**Why the gates would withhold everything, measured rather than listed.** The project lead asked, and the answer is specific. Only one gate withholds a whole run: gate 4's average reading grade across the run, because a failure of an average belongs to no single claim. It is calibrated tightly. The demo's own hand-written plain language, written by people to this style guide, averages **7.42 against a limit of 7.5**, and 28 of its 1,032 strings exceed the per-string ceiling of 9.5. So a measure denser than those four holds everything, and that is a threshold calibration problem to settle with real runs rather than a remote hazard. Every other gate withholds one claim, so all claims failing at once means a systematic fault: a prompt that makes the model paraphrase a quote rather than copy it, which fails gate 1 on every finding, or one that omits record ids, which fails gate 2.

**So the answer to "they paid and saw nothing" is not a refund policy.** A run is settled after the gates have run, and `shown_claims` of zero means a charge of zero whatever the run cost. Nothing to dispute, nothing to process, and no judgment call for anyone. D82 had left this as an open question for the project lead; it is closed by making it impossible instead.

**Stripe is the processor. What Claude does and does not do with that.** Claude does not create the Stripe account, does not handle the keys, and does not enter any payment detail: the account and its keys are the project lead's, and the key goes in an environment variable on the server like the others in `api/keys.py`. What Claude builds is the integration against it. Still open and still the project lead's: tax and VAT handling, which depends on where buyers are; what the tool promises about an analysis it sold, which is what M6's legal review covers; and whether a grant can be spent on a measure the grantor did not choose.

**What it changes, in which files.** `api/credits.py`: `MARGIN` is 2, `MARGIN_BASIS` is rewritten, `settle` takes `shown_claims` and charges the quote or nothing. `tests/test_credits.py` grows to 39 tests, including one holding the visible wording to what the code does.

### D85. What the gates actually do: show the grounds, not establish truth

**Project lead, November 17, 2026**, on Claude's phrase "withhold on truth, never on wording": The project lead asked whether the phrase meant withholding information that is not true.

**No, and the phrase claimed a capability the tool does not have.** Not one gate can tell whether a claim is true. Each checks whether the grounds are present and hold up: that the quoted words really are in the bill at that position (gate 1), that the finding names the index record it came from (gate 2), that a claim about the world carries a source and a date (gate 3), that an amendment applies (gate 5), that a statement of law carries a passage found word for word in its authority (gate 6), that a different reader confirms the passage supports it at the same strength (gate 7), that the record is labelled current (gate 8), and that a claim of absence carries the record of a search (gate 9).

**Two consequences, both real and both worth stating rather than glossing.** A true finding is withheld when the model forgot to cite the record it came from: gate 2 is not saying the finding is false, it is saying the tool cannot show why it believes it. And a false finding passes when it is well grounded in a source that happens to be wrong; gates 6 to 8 narrow that for statements of law by demanding a quoted passage and an independent check of its strength, and nothing removes it.

**So the rule is: withhold what the tool cannot show the grounds for, and never withhold something merely because it is badly written.** The second half is D84. The first half is what the nine gates have always done; only the description of them was wrong.

**Why this is worth a decision entry rather than a quiet edit.** Working principle 5 forbids inventing facts, and principle 3 forbids strengthening a hedge. A slogan that says the tool withholds untruth is the same error applied to the tool's own description of itself, and it was about to be the sentence that explained the gates to everyone who read the code next. Corrected in `api/gates.py` and `tests/test_gates.py`.

### D86. Every page of the demo gets an address of its own

**Project lead, November 17, 2026**, on the live demo at https://legislation.societylibrary.org/: The project lead observed that within the demo the one page summary, the full analysis and the amendments for each example do not have pages of their own, so a specific page cannot be linked to, and asked to change that. They then asked for a unique address for every page in the repository, and for each tab under the full analysis, such as problems in the wording and what is missing, to have its own address so it can be shared.

**Three further instructions came with it.** First, the project lead directed that nothing untested be pushed to the demo, and that the work start from the existing demo as it currently operates: the work starts from the demo as it is live, and nothing reaches the public repository without the project lead seeing it. Second, asked whether the unpublished cue section from D29 should stay or be taken back out, the project lead directed that it be kept, so it goes out with this work. Third, on the stale line in `docs/HANDOFF-DEMO-ROADMAP.md` that still names the old public demo, the project lead decided the stale document need not be fixed, since the demo will largely be replaced when version 1 is finished. It is left as it is, on the project lead's instruction.

**Where the demo lives, since this was not obvious.** The published site is the public repository `JamieJoyce/legislative-red-team-demo`, which holds `index.html` and `CNAME` only. Its source is `demo/` in this repository, built to `public-site/` by `python3 demo/make_site.py`. There is no separate demo codebase. Decision D19 and section 4 of `docs/where-things-are.md` already recorded this.

**The addresses.** The site is one static file, so the address after the `#` costs nothing and needs no new files. True paths such as `/saa/analysis/missing` would need a separate file for each of about a hundred addresses, each loading the whole page, so they were not used.

| Page | Address |
| --- | --- |
| Front page | the bare site address, no fragment |
| Analyze a measure | `#analyze` |
| Knowledge base | `#library/patterns`, and `standards`, `method`, `follow-up-questions`, `two-sided`, `conflicts`, `sources`, `measure-types`, `question-types`, `glossary` |
| A measure, step by step | `#saa/step-by-step`, and `#saa/step-by-step/5` for one step |
| A measure, one page summary | `#saa/summary` |
| A measure, full analysis | `#saa/analysis`, which opens `#saa/analysis/overview` |
| The tabs of the full analysis | `overview`, `wording`, `missing`, `conflicts`, `stakeholders`, `bigger-picture`, `amendments`, each under `#saa/analysis/` |

That is ten views for each of the four measures, ten knowledge base tabs, the front page and the upload page. Every address the site answered on before still works: `#efta`, `#saa`, `#gnd`, `#granite`, `#home`, `#library`, `#new` and `#live`. A short address is written out in full once the page opens, so `#saa` becomes `#saa/step-by-step`.

**Four things the work decided, each because the alternative would have the address bar name one page while another was on screen.** An address the page does not fully recognize is refused and replaced with the address of the page actually on screen, rather than resolved to the nearest page. An address naming the amendments tab switches the reader to the professional view, because that tab exists in that view only, and it does not change their saved preference. Stepping through the findings replaces the history entry instead of adding one, so the back button leaves the measure rather than walking back through thirty steps. An address the reader typed, followed or reached with the back button is never written back as a second history entry, which had left the back button walking on the spot.

**Two of those four were found by running the page in a browser, not by the tests.** The tests exercise the address code directly, so they could not see that a short address trapped the back button or that a refused address stayed in the bar. Both behaviours are now held by the `AnAddressTheReaderSupplied` tests in `tests/test_addresses.py`.

**What it changes, in which files.** `demo/template.html` gains an address section of about sixty lines holding four lists of address words, `addrFor`, `readAddr`, `setAddr` and a rewritten `goHash`; `render` and `walkGo` write the address, and nothing else does. `tests/test_addresses.py` is new, 24 tests: the structural ones hold every mode, tab and knowledge base tab to having an address, so a view added later cannot end up reachable by clicking and unreachable by link, and the behavioural ones run the page's own address code in node and hold every page to surviving the journey from state to address and back. Those skip where node is absent, because `tools/check.py` promises to need nothing but Python and git. `demo/legislative-red-team.html` and `public-site/` are rebuilt, as the sixth check requires.

**Published on November 17, 2026.** The project lead reviewed the build and approved publishing it. `public-site/index.html` was pushed to `JamieJoyce/legislative-red-team-demo` as "An address for every page, and the phrases the library watches for". `CNAME` was checked first and is byte for byte the file already there, so the custom domain is untouched; only `index.html` changed. This also put the D29 cue section on the live site for the first time, which is what the project lead decided when asked.

**Still the project lead's, and not built.** Whether the reading level belongs in the address, so that a link to a plain language summary opens in plain language for whoever receives it, proposed as `?read=plain` before the fragment. Whether a single finding should have an address, proposed as `#saa/analysis/wording/f12`. And the front page, which the project lead has said they want changed and has not yet described.

### D87. The front page leads with the examples, and the tour waits five seconds

**Project lead, November 17, 2026**, on the demo's front page. Claude had put seven faults and two directions to them. Their answers follow.

**The "What you get" section goes.** Those were four tiles describing step by step, the one page summary, the full analysis and amendments. The project lead judged the "What you get" section unnecessary and too much information for a front page, and asked instead for something closer to exploring an example, so that a visitor is shown an example immediately and learns what they get from it. The four worked examples move directly under the hero.

**Something stating the benefit stays, but as scale rather than navigation.** The project lead observed that the "What you get" list served navigation, and asked that the benefits be listed instead, for example how many loopholes the tool looks for. So what replaces it gives counts of what the tool checks against.

**The example cards lose their wall of text.** The project lead directed that the example cards not carry a wall of text and be made cleaner. Each card had been carrying the measure's whole classification paragraph, 20 words for the Epstein Files Act and 49 for the GRANITE Act.

**The upload feature is marked as not working.** The project lead asked for a clear, obvious indicator, such as a coming soon label, that the analyze a measure feature is not yet deployed, so that visitors who can see its page understand that it does not actually work yet. The published site is static and has no model access, so a pasted bill is classified and its phrases matched against the library's cue list, labeled unreviewed, and nothing else runs. The site already says this in small text at the foot of the analyze form, which a visitor reaches only after going there expecting it to work.

**How front page changes are approved.** The project lead directed that, before anything is pushed to production, Claude show the layout it is exploring in the conversation, and that the project lead then decide whether Claude builds it.

**The tour keeps opening itself, which goes the other way from Claude's recommendation.** Claude proposed removing the automatic start, on the grounds that it covered the page about a second after a first-time visitor landed, before they had read the headline, and that it was already a button. The project lead first said to keep it, then reconsidered and directed that, for first time visitors only, the tour launch after 5 seconds if the visitor has not already clicked on something. So it still opens itself, and the recommendation is recorded here, as D29 and D86 record theirs, so that a later session can see that Claude's advice and the decision pointed different ways and that the decision governs.

**What that means exactly, because the condition of having clicked on something had to be made precise.** The wait goes from 900 milliseconds to five seconds. The first click or key press anywhere on the page cancels it, and both listeners are in the capture phase so nothing can swallow the click first, and both remove themselves once they have fired. Scrolling is deliberately not counted: the project lead said a click, and reading is not the same as acting on the page. If that is wrong it is one word to change. The three conditions that were already there are unchanged: only for a reader who has never been through the tour, only on the front page, and only for a reader who arrived with no address of their own, so a shared link such as `#saa/analysis/wording` never opens it. The timer checks again when it fires, because five seconds is long enough for the reader to have moved somewhere else first.

**Checked in a browser, four ways.** Left alone, the tour opened at 5.06 seconds. Clicked at 1.2 seconds, it never opened. For a reader who had been through it before, it never opened. For a reader arriving on a shared address, it never opened. `tests/test_tour.py` holds all of it, nine tests, structurally, because `tools/check.py` runs without a browser.

**What is built, and what is not.** Only the tour change is built, in `demo/template.html` with `demo/legislative-red-team.html` and `public-site/` rebuilt. It is committed but not published: the live site still serves the D86 build. The front page layout is not built. Claude drew it as a rendered mockup in the conversation of November 17, 2026 and the project lead has not yet said to build it. Two pieces of that mockup's wording were already found wrong by Claude and would be corrected first: "18 official drafting standards it is held to", where the 18 are drafting manuals a bill's wording is measured against rather than rules binding the tool, and "332 ways wording has failed before", which claims every one of the 332 patterns is a proven past failure, which nobody has checked. They become "measured against" and "weakness patterns".

### D88. The front page is built as it was drawn

**Project lead, November 17, 2026**, after seeing the layout rendered in the conversation, the project lead directed that it be built as drawn. This closes the question D87 left open.

**What is on the front page now.** A shorter hero whose first button opens an example rather than the upload. Then the four worked measures, directly under it, each card carrying its kind, its title, one line, its counts, and a link straight into its one page summary, its full analysis and its step by step walkthrough, which the addresses from D86 made possible. Then "What it looks for", four counts of what the tool checks a bill against. Then one line saying it takes no position on the policy and gives no verdict. Then the coming soon block for the upload. The "What you get" tiles are gone.

**The two wordings Claude had flagged were corrected before building**, as D87 said they would be: the drafting manuals are what a bill's wording is "measured against" rather than standards the tool "is held to", and the 332 are "weakness patterns" rather than "ways wording has failed before", which would have claimed every one of them is a proven past failure.

**The counts are counted, never written down.** The four figures on the front page read `KB.length`, `COI.types.length`, `STD.length` and `SRC.length` at run time, and each card counts its own measure's findings the same way that measure's own tabs count them, leaving out drafting notes because the page says those are not findings. A number typed into the page is a number that goes stale the next time the work changes, and `tests/test_front_page.py` fails if one appears.

**The one line on each card is data, and gated.** It could not be written into the template, because it is the tool making a statement about a bill, and every such line is held to the writing standard. So `cls.card` was added to each measure's analysis, `card` was added to the list of reader-facing keys in `demo/style/flatten.py`, and both a professional and a plain version were written for all four measures. The gate then did its job: the first plain line for the Epstein Files Act came back at reading grade 11.3 against a limit of 9.5 and had to be rewritten. All four plain lines were then composed to sit well under the limit, so they pull the averages down rather than up.

**Three faults the drawing could not show, found by building it and looking.** The count pills were first given the class `chip`, which the demo already uses in six other places, so they silently restyled an existing component. The coming soon heading came out shouted in capitals, because an existing rule puts `text-transform` on `h3`. And four cards in a three column grid left the fourth alone with a hole beside it, so the grid now holds two by two.

**A fourth fault, which was the oldest and the worst, and had nothing to do with the front page.** `demo/legislative-red-team.html`, the standalone page meant to be opened straight from disk, had no doctype, no character set and no viewport. It rendered in quirks mode, it guessed its encoding, so every middle dot and curly quote became mojibake wherever a server did not send a character set, and on a phone it laid itself out at 980 pixels and zoomed out. The published site never had this, because `demo/make_site.py` wrapped the page in all three. That wrapper is now one constant in `demo/build.py`, used by both scripts and written into the public package's own build script from the same value, so they cannot drift. The standalone page now reflows at 375 pixels with no sideways scrolling and reports standards mode.

**Checked in a browser, not only in tests.** Every card link was clicked and each one landed on the view it names with the right address. The page was looked at at desktop width and at 375 pixels.

**What it changes, in which files.** `demo/template.html`: `homeHTML` rewritten, the styles it needs, the view action now accepts the mode and tab a link asks for, and the navigation carries the coming soon mark. `demo/build.py` and `demo/make_site.py`: the shared document head. `demo/analysis/*.json` and `demo/style/*.json`: the card line. `demo/style/flatten.py`: the new key. `tests/test_front_page.py` is new, 20 tests. The two pages are rebuilt.

**Published on November 17, 2026.** The project lead approved publishing it. `public-site/index.html` was pushed to `JamieJoyce/legislative-red-team-demo` as "A new front page, and the tour waits five seconds", carrying both this entry and D87. `CNAME` was compared first and is byte for byte the file already there, so the custom domain was not touched; only `index.html` changed. The live site was then fetched and matches `public-site/index.html` exactly.

### D89. The navigation fits a phone

**Project lead, November 17, 2026**: The project lead approved fixing the navigation. This was the sixth fault on the front page review and the one thing Claude left alone when building D88, because it is a change to the navigation rather than to the front page.

**What was wrong.** On a 375 pixel screen the navigation wrapped onto three rows, so the header took 181 pixels of an 812 pixel screen, 22 percent of it, before the headline began.

**What it is now.** One row that slides sideways when it does not fit. Nothing was hidden, shortened or taken out to make it fit: all five pills keep their full labels. The row carries a flex basis rather than a whole row, so it sits beside the reading level where there is room for both and drops below it where there is not. Above 900 pixels wide nothing changed at all.

**Measured in a browser at three widths.** A phone at 375 pixels: 145 pixels of header, down from 181, with the row sliding to reach the last pill. A tablet at 768: 106 pixels, sharing its row with the reading level. A desktop at 1024: 90 pixels, no sliding, exactly as before. No sideways scrolling of the page itself at any of them, and the same on a measure page, where the navigation also carries the measure's name.

**One thing had to be said twice.** Making the row `nowrap` was not enough on its own: the pills are flex items, so instead of overflowing they shrank to fit and every label was cut to an ellipsis, which read worse than the three rows did. They are held at their natural width as well, and `tests/test_front_page.py` holds that pair together, since either one alone is wrong.

**What it changes, in which files.** `demo/template.html`, the narrow screen block only, with the two pages rebuilt. Four tests added to `tests/test_front_page.py`, which is now 24.

**Published on November 17, 2026.** The project lead approved publishing it. Continuous integration was confirmed passing on the commit first, then `public-site/index.html` was pushed to `JamieJoyce/legislative-red-team-demo` as "The navigation fits a phone". `CNAME` was compared first and is byte for byte the file already there, so the custom domain was not touched. The live site was then fetched and matches `public-site/index.html` exactly.

### D90. A result the analysis never ran on reports no counts and no absences

**Project lead, November 17, 2026**, asking what a visitor actually gets if they try the upload: The project lead asked what happens if someone tries to analyze a measure, whether an appropriate message appears telling them the feature is coming soon, and whether a visitor who ignored all of the warnings would be kept from concluding that the tool is broken. Then, on being shown the answer, they directed that it be fixed immediately.

**What was happening, checked on the live site by doing it.** A bill was pasted in that was deliberately full of weak wording: "may", "as appropriate", "to the extent practicable", "reasonable", "notwithstanding any other provision of law". The page answered:

> We found 0 issues: 0 serious, 0 important, 0 minor. Go through them one at a time.

Under what the bill leaves out: "None found." Under problems in the wording: "No findings match these filters." In the summary: "0 serious, 0 important, 0 minor. This analysis was produced from the text alone." In the professional view: "Checks applied: All families run." The whole result page was searched for any mention that the analysis had not run, and there was none. The only admission anywhere was inside a box called "Test against your own goal", which said it was not available on this site.

**So the answer to the project lead's question was no, twice over, and the second failure is the worse one.** No error appeared and nothing said coming soon. And a reader who ignored the warning on the form was not left thinking the tool was broken. They were left thinking the tool worked and their bill was clean.

**This was a breach of the working principles, not a presentation fault.** Principle 5 forbids inventing findings. The absence rule holds that a claim the law supplies nothing is shown only after the law has been searched for what would fill the gap, with the search recorded. "None found" and "0 issues" are claims of absence. Nothing had been searched. The gates hold this line for the four worked examples; nothing held it on the upload path, because that path never goes near them.

**What it does now.** The result is marked `notRun` when it is produced without the analysis having run, and three things follow from that mark. A panel appears on every view of that result, carried by the measure banner so no view can miss it, saying the full analysis did not run, what did run, that nothing on the page means the bill is sound, and offering a completed analysis to look at instead. Every count is held back: the walkthrough no longer counts findings, the summary shows "Not checked" in place of three zeroes, and the tab headings carry no count badges. Every statement of absence becomes "Not checked". The line claiming an analysis was produced from the text is not shown, and "Checks applied: All families run." becomes "None were applied. The analysis did not run on this site."

**The one thing on that path that was already right** is the cue tier from D29. It fired correctly on the pasted text, matching "may, as appropriate" in three places and "reasonable, appropriate" in three, under the heading "Worth a look", saying plainly that no one has checked whether they matter. That is kept exactly as it was, and it is now the only thing on the page that reports anything.

**The mark is on the result, not on the view.** Guarding on the view being the uploaded one would also strip the counts from a real live run inside the artifact version, where the full pipeline does run and the counts are earned. A test holds that distinction.

**Checked in a browser by walking the path again**, in both reading levels, across all three views and all the tabs: the panel appears everywhere, no count or absence claim survives anywhere, and the four worked examples are untouched and still show every count they had.

**What it changes, in which files.** `demo/template.html`: the mark, `notRun`, `notRunHTML`, the panel's styles, and seven places where a count or an absence was stated. `tests/test_not_run.py` is new, 12 tests. The two pages are rebuilt.

**Published on November 17, 2026, together with D91.** See the note at the end of D91.

### D91. Nobody is offered an upload that cannot analyze anything

**Project lead, November 17, 2026**, on the panel D90 had just added, which explained at length what had and had not been done to a reader's bill: The project lead questioned why a visitor should spend any time looking at such a result, and directed that uploading be stopped altogether, with a message that the feature is not live yet but will be soon.

**They are right, and it supersedes the approach D90 took.** D90 made the result honest. It left the reader walking through a form, waiting, and reading a careful explanation of why what they had just done was worth nothing. The simpler answer is not to ask them in the first place.

**What it does now.** The published site does not show the form at all. Going to the upload page gives a short page: the feature is not live yet, it will be soon, and two buttons, one to a worked example and one to the method. Nothing to paste, nothing to upload, no button to press.

**The gate is whether this copy of the page can analyze anything**, not which site it is. `CAN_ANALYZE` is true when the Claude runtime is present. The published site is static and has no model access, so it is false there. Inside the Claude artifact, which runs this same template and does have model access, the form is offered exactly as before. That was checked by loading the built page twice, once with a stand-in for the runtime and once without: with it, the text box, the file picker and the button are all there and the heading reads "Analyze a measure"; without it, none of them exist and the heading reads "Analyzing your own measure is not live yet".

**The gate is the runtime, not the `sample` handle it returns.** `sample` arrives later, so gating on it would show the wrong page for a moment inside the artifact every time it loaded. A test holds that distinction.

**D90 is kept, as the second line of defence.** Inside the artifact the form is still offered, and the analysis service there can be denied or slow to answer, in which case the old offline path still runs. If it ever does, the result is still marked, still carries the panel, and still reports no count and no absence. Nothing from D90 was removed.

**Three other places described the upload as half working and were corrected**: the note under the button, the coming soon block on the front page, and the last step of the guided tour, which used to say "Upload a bill of your own here".

**Two tests written for D88 asserted the older wording and were updated rather than deleted.** They checked that the front page said "Not working yet on this site" and described what pasting a bill did do, which was right while it did something. They now check that the page says it is not live and that it is coming, and that nothing invites a paste. The requirement changed by the project lead's decision; the checks were not weakened to let a change through.

**What it changes, in which files.** `demo/template.html`: `CAN_ANALYZE`, `notLiveHTML`, the gate on `newHTML`, and the three corrected descriptions. `tests/test_not_run.py` grows to 18 tests, `tests/test_front_page.py` keeps its 24. The two pages are rebuilt.

**Published on November 17, 2026.** The project lead approved publishing it. Continuous integration was confirmed passing on `f3ca564` before anything was pushed, and the push was set up to hold if it had not. `public-site/index.html` then went to `JamieJoyce/legislative-red-team-demo` as "The upload is not offered until it works", carrying both D90 and D91. `CNAME` was compared first and is byte for byte the file already there, so the custom domain was not touched.

### D86. A missing citation is recovered from a closed list, not treated as a lost finding

**Project lead, November 17, 2026**, on Claude's statement that a true finding is withheld when the model forgot to cite the record behind it: The project lead objected, asking why this would be allowed, and then directed precisely that the tool simply perform better: if the model forgot to cite its record, the tool should double check that a record exists and then produce it.

**They are right, and Claude had described a gap as a law.** The first answer offered was a generic correction round, which is weaker than what was asked for. What is built instead uses something the pipeline already knows: a step is given a closed list of patterns, so a finding from that step came from something on the list, because the list is everything the step was shown. That turns an open question, where did this come from, into a closed one, which of these.

**A closed question has an answer that can be checked.** `gates.ask_which_pattern` puts the step's own list of pattern ids back to it with the finding. `gates.accept_citation` then refuses any id the step was never given, including a real pattern id belonging to a different step. Without that check, asking a model for a citation it did not supply the first time is an invitation to invent one, and the invented one would look exactly like a real one. One invented id spoils the whole answer rather than being filtered out of it, because a half invented answer is not evidence of anything.

**An empty answer is allowed and is a real answer.** The question says so: if none of the patterns produced the finding, replying with an empty list drops the finding, and that is better than naming a pattern that did not produce it. A model under pressure to name something will name something.

**Most gate failures are recoverable, and saying which are not is the substance of this entry.** Gates 1, 2, 3, 5, 6 and 9 are an incomplete answer: a quote not copied exactly, a citation left out, a source or date missing, an amendment that does not apply, a passage not supplied, a search not run. Each can be asked again. Two are terminal, and `TERMINAL_BECAUSE` records why in the code so nobody later decides to retry them:

- **Gate 7.** An independent checker read the passage and found it contradicts the claim, does not address it, or is more hedged than it. Asking again is asking for a passage that says what we want, which is the thing that gate exists to prevent.
- **Gate 8.** The record is superseded or unreviewed, so the law has moved or has never been checked. No rewording changes that, and pass 5 is what resolves it.

**A claim with any terminal failure is not retried at all**, even for its recoverable ones, because a retry on a claim that cannot be saved is an invitation to produce a better looking version of something unsupported.

**The second consequence Claude described as unavoidable is partly unbuilt too**, and is not addressed here. A false finding can pass when it rests on a source that is wrong. Gates 6 to 8 narrow that for statements of law. What is not used at all is the index's own warning about its sources: 9,307 of 13,670 records carry a `currency_flag` and every record carries `federal_applicability`, and no gate looks at either. Carrying those to a finding so a reader sees what the tool knows about its own source is open work, not a limit.

**What it changes, in which files.** `api/gates.py` gains `RECOVERABLE_GATES`, `TERMINAL_GATES`, `TERMINAL_BECAUSE`, `is_recoverable`, `to_correct`, `correction_request`, `candidate_patterns`, `ask_which_pattern` and `accept_citation`. `tests/test_gates.py` grows to 102 tests.

### D87. A fix resting on an unaffirmed old source is kept but not offered

**Project lead, November 17, 2026**, rejecting Claude's proposal to carry a source's currency flag to the reader. The project lead directed that where a source's currency is in doubt and no more recent authority affirms or amends it, it may be worthwhile to omit the material, but only for that one use case.

**Why omitting beats flagging.** A caveat on a statement about law is close to useless to a reader, who cannot evaluate "this 1912 treatise may be out of date" any better than the tool can. Not saying it is more honest than saying it hedged.

**Where the rule actually bites, measured before building anything.** Three of the four places an old source could reach a reader turn out not to need it:

- **Statements of law: already done.** All 79 are withheld today, because gate 8 requires a record labelled `current` and pass 5 has labelled none.
- **Cases: should not be withheld.** A case is a dated account of what a court did, not a claim about present law (working principle 3.18, D31). Showing an 1861 decision as an 1861 decision is honest, and omitting it would lose real material for no gain.
- **Checks: should not be withheld.** A check is a question to ask of a bill. It asserts nothing.
- **Fixes: this is the gap.** A fix is advice to a drafter, and advice implicitly claims it works now. 48 of the 92 fixes in the library rest on a record whose own `currency_flag` says the case law behind it was never checked for later change.

So the scope is fixes alone, which is what the project lead's limit to that one use case asked for and narrower than Claude would have drawn it.

**What happens to them.** Nothing is deleted, which working principle 4 requires. A withheld fix stays in the pattern, `fixes_not_offered` records which and why, and `fixes` leaves that pattern's `usable` list so no step can act on it. 34 patterns have a fix withheld and 44 fixes are still offered. Once pass 5 affirms a topic against a modern authority, its fix becomes offerable, so this unblocks itself rather than being permanent.

**And a correction to Claude's own example, which this does not fix.** Claude used `no-protection-from-later-implied-override` to argue for the rule: its fix tells a drafter to add a clause requiring express reference, and the only record attached to it reports a court declining to honour exactly such a clause. That fix is the **original pattern's own `fix` field**, which all 331 carry, which the project lead vetted, and which has no source attached to check the currency of. So this rule does not reach it and a test holds that the original field is untouched. That pattern's advice being contradicted by its own evidence is a question about the 331, not about currency, and it remains the project lead's.

**What it changes, in which files.** `knowledge-index/tools/build_library.py` gains `records_by_id` and `fix_is_affirmed`, and writes `fixes_not_offered`. `knowledge-index/pattern-library.json` rebuilt. `tests/test_library_combine.py` gains 10 tests, including ones refusing this rule being widened to cases or checks.

### D88. The 331 fixes stay as vetted content, and the one contradicted fix waits for version 2

**Project lead, November 17, 2026:** The project lead asked whether this related to the earlier discussion in which they established that the original 331 patterns were vetted by them and should be kept rather than omitted for lack of a source. They noted that finding sources had been paused only because it was too token intensive, and directed that the matter again be set aside and placed in the roadmap to revisit after version 1, a fully functional demo, is pushed.

**Yes, and Claude had run two different things together.** They are now separate.

**The 331 patterns' own `fix` field is vetted content and nothing touches it.** Each of the 331 carries one, median 92 characters, none empty: short practical drafting advice such as "Attach an action or default rule to each report and set deadlines." They have no source attached, so there is nothing whose currency could be checked, and D87's rule cannot and does not reach them. `tests/test_library_combine.py` holds every original `fix` unchanged.

**What D87 withheld is a different field.** `fixes` are entries the merge pulled out of index records and attached to patterns, and the record is what carries the currency flag. 48 of those 92 are not offered. That is a judgment about a source, not about the project lead's own writing, and the distinction was not clear in how Claude described it.

**So the position is D64's, unchanged: vetted content stays, and a missing source is not a reason to omit anything.** Finding sources was paused because it cost too much, and that remains the decision.

**One item is deferred rather than resolved.** `no-protection-from-later-implied-override` carries the fix "Add a clause requiring any later law that would displace this bill to refer to it expressly", and the single record the merge attached to it reports a court declining to honour exactly such a clause. That is not a missing-source problem: it is a possible error in one line of advice out of 331. It is deferred to after version 1 ships, on the project lead's instruction, along with the rest of the source-finding work. Claude raised it three times in one day; it is recorded here so it does not need raising again.

**What it changes, in which files.** Nothing in the code. This entry exists because the distinction between the two fields was unclear in what Claude said, and because the deferral needs to be in the record rather than in a conversation.

## M0 progress

Each line is added when a step's work is committed. A step is finished only when its "Done when" check in the roadmap passes.

| Step | State on November 13, 2026 |
| --- | --- |
| 1. Set up the repository | Done. Folders, the project guide and continuous integration are in place. The branch was pushed on November 13, 2026 and merged into `main`, and continuous integration passed on both (`m0-foundations` and `main` at `6801f5a`). |
| 2. Set up the environments | Done locally. The project lead ran `infra/setup-local.sh` on the Mac on November 13, 2026 at 7:25 in the evening and it printed `LOCAL ENVIRONMENT READY`: PostgreSQL 17.12 with pgvector 0.8.7, vector search and full-text search checks passed, first backup written, daily backup installed. Staging and production wait for the cloud decision. Backups are on the same disk as the database until the project lead names another folder (`infra/README.md`, known limit 1). |
| 3. Define the design tokens | Done, with one part awaiting review. `app/design/tokens.json` holds the colors, type, spacing, radii and shadows, and generates `tokens.css` and `tokens.ts`. The dark theme is the demo's design carried over. The light theme is a proposal, because the demo has none; it awaits the project lead's review (`app/design/README.md`). Contrast is tested in both themes. |
| 4. Bring the knowledge index into the repository | Done. `python3 tools/check.py` rebuilds the index from the repository's own files and the result is identical, byte for byte, to the committed `knowledge-index/records.jsonl` (13,670 records, 66 sources, 426 cleanup flags). Continuous integration ran the same rebuild and validation on a clean checkout on November 13, 2026 and passed, which meets the first "Done when" check of M0 in the roadmap. That checkbox is still unticked in `docs/roadmap.md`, because that file is an export of the project lead's Claude doc and the project lead ticks it there. |
| 5 to 9. Current law, cleanup flags, state material, duplicates, merge | Reordered by D8 into one merge. The plan is `docs/m0-merge-plan.md`. **Pass 1 of the pilot is done** (November 14, 2026, round 8). It took eight rounds and the last five are worth reading in `knowledge-index/merge/pilot/README.md`: round 4 found that the same-model spot-check could not see a 25 percent split between Sonnet and Opus on the largest class of records; D31 settled that class by applying D16, which had already answered it; round 5 then failed the pattern-match limit at 20 percent on a question close-match rule 1 had never answered; the rule Claude wrote to answer it made round 6 worse (35 percent); round 7's controlled comparison showed the rule was the cause and it was removed, leaving its worked examples (D33, working principle 9.9); round 8 passes every limit with the brief as it stands, two of them exactly at the limit. Two agents in different rounds reproduced all fourteen overlapping answers from their own reading. **Pass 2 of the pilot has also run** (D36): 50 links judged, 42 confirmed, and a blind second opinion differing on 16 percent, which is the first agreement figure this pass has ever had. Five of the six disagreements are one unnamed pattern, "new duty or right enacted without its correlative rule", which goes to pass 3. **Pass 3 has also run** (D37): 41 new patterns proposed from the 63 novel records, with a blind second run agreeing on 99.6 percent of the record pairs, and both finding the pattern pass 2's disagreement predicted. **Pass 4 has also run** (D42): three agents, zero problems, every quote verbatim, and `level` agreeing on 25 of 26 patterns, but cases, law statements and findings diverging because the brief had no example of them. Seventeen defects, five fixed and twelve carried to a second version of the brief, which is needed before a wave. The second version of that brief is written (all eleven resolved). **The library is built** (D43): `knowledge-index/pattern-library.json`, the original 331 with the merge's additions, 32 carrying merged content and 5 with a field held by the project lead's decision to set aside what is undecided. The build is the seventh check. Next: the software, which is M1, since a library the pipeline can read was the prerequisite. Passes 5, 6 and 7 of the merge remain, and the library is rebuilt from every wave. **One question is with the project lead**: two thirds of the proposed patterns rest on a single record. The project lead chose on November 14, 2026 to measure before deciding, and the measurement is done (D38): the six unmeasured types run at 2.5 percent against Freund's 60, so the whole index projects to about 600 new patterns, range 600 to 1,400, taking the library to three to five times its size. The granularity decision is still the project lead's. **Wave 1 of the merge has now run pass 1** (D55, November 16, 2026): all 1,082 records the pilot did not cover are tagged, every file passes its checker, and the spot-check over 150 records fails two of its five limits by three records each, 12 percent against 10 on `pattern_evidence` and 17 against 15 on the pattern match. All eighteen disputed records were read: two thirds of the failure is one question, whether a failure outside a bill's wording counts as pattern evidence, which every one of the eighteen agents raised and which is the project lead's. The wave is not re-tagged and pass 2 does not start until it is answered. The same wave measured the novel-pool rate over every `loophole` and `red_flag` record, 42 and 25 percent against the 60 and 28 D38 projected from one source each, which takes the whole-index estimate from about 600 new patterns to about 505. Pass 1 cost 4.43 million tokens. **The project lead answered on November 16, 2026** (D48): a failure outside a bill's wording is pattern evidence, because the pattern list already holds 44 patterns for exactly those failures. The wave was tagged again on the corrected brief (D56): `pattern_evidence` disagreement fell from 12 percent to 4 and the pattern match from 17 to 13, so **the spot-check now passes** and both runs are kept. The role moved on 116 of the 1,082 records, 107 gaining it and 9 losing it. Two costs are recorded rather than hidden: 221 records say neither `level` value describes their failure, which is the project lead's to settle, and `state_only` disagreement went from 0 to 5. The project lead also decided that the merge finishes wave 1 and then stops for review, so passes 2 to 4 and the library rebuild are authorized and the remaining four waves are not. **Wave 1 is finished and the merge stops there, as the project lead directed in D48** (D58, November 17, 2026). Pass 2 judged 602 links, 566 confirmed, with a blind second opinion differing on 4 percent against the pilot's 16 on fifty. Pass 3 proposed 202 new patterns from 523 records, none of which enters the library, and had to be split into three stages because the pool no longer fits one agent. Pass 4 merged 566 links and 76 standard links into 135 patterns, taking the library from 32 patterns carrying merged content to 139 of 331, and the third `level` value the project lead added reached 11 of them. Four questions wait on the project lead: the granularity of 202 new patterns, whether `level` can stay a property of a pattern when the records that need `around_the_text` sit inside textual patterns, the standard-link definition, and the rejection field that deletes what it refuses. Three defects in Claude's own tooling and three in the worked examples were found by the agents running them and not by any check. **Pass 4's eighteen reports were then read in full and written down** (D59, November 17, 2026): `knowledge-index/merge/wave1/pass4/REPORTS.md` counts each defect by how many agents found it independently, which puts 15 of 18 behind the one-case-per-record question and 14 of 18 behind `may_be_out_of_date`, and reading them found three more things no check had, including that five of the merger's six worked-example patterns are live in wave 1, so both runs were shown the `level` for those five. **The briefs are then corrected for wave 2** (D60, November 18, 2026): ten of the merger brief's twelve owed items and the clusterer's undocumented `pass 2 confirmed` value are written in, the added-cue check is enforced at no cost because all 360 of wave 1's cues were already verbatim, and six items are left alone with the reason recorded for each, three of them being questions that belong to the project lead. |
| 10 and 11. Route patterns to stages; rebuild, validate and version | Step 10 is done (D44, November 15, 2026). `knowledge-index/tools/route.py` implements the rule `workflow.json` declared and writes `routing.json`, which is now the eighth check: 12,704 records of 13,670 routed, all 331 patterns routed, and 966 left unrouted because their family is one the library does not have yet, which pass 3 of the merge is what unblocks. Ten of the eleven declared stage counts match exactly; the eleventh was wrong and D44 says why. Step 11 not started. |
| 12. Build the evaluation set | A 36-test suite, runner and trial exist (`evaluation-set/`). Worked on alongside the merge per D10. |

### D92. The model points at the measure's words and never retypes them

**Project lead, November 17, 2026**, on a live run of the Granite Act in which gate 1 withheld nine findings, the project lead asked how the tool could prevent this misquoting error. They called it a serious issue and asked for a structural solution, since instructing the model to copy verbatim appeared to fail.

**Why prompting cannot fix it.** A model does not copy text. It regenerates it token by token, so a long passage asked for verbatim comes back close but not identical: a comma moved, "shall" for "may", a subsection number dropped. Gate 1 compares the returned words against the bill and refuses the claim, which is correct and also means a true finding is lost because of a typing error. No wording of the instruction removes the class of error, because the instruction is asking for the one thing the model cannot do reliably.

**What replaced it.** Each section is now shown to the model as numbered sentences, one per line, split by `api/style.py` so the period in "5 U.S.C. 552" does not start a new sentence. A finding returns `"sentences"`, a list of whole numbers, and the tool takes the words out of its own copy of the text. The model never writes the measure's words, so it cannot get them wrong.

**A sentence is often coarser than the finding.** The project lead, the same day, observed that parts of a sentence may be irrelevant to a finding, which could rest on a single word within the sentence, and asked whether the tool could simply copy and paste the text. The answer to the second question is no, for the reason above, and the first is right. So a finding may also return `"phrase"`: the few words inside those sentences that carry it. `pipeline.locate` finds those words in the sentence ignoring case, spacing and punctuation, so "5 USC 552" lands on "5 U.S.C. 552", and the quote narrows to exactly that span of the tool's own text. A single word quotes a single word.

**A wrong pointer costs precision, never the finding.** A phrase that is not in the sentence is treated as absent and the whole sentence stands. The sentence number is the claim's real anchor; the phrase only narrows it.

**What can still go wrong, and what catches it.** Only a number outside the range, which is arithmetic rather than judgment. It leaves the claim with no passage, and a loop over passages would have walked past an empty list without looking, so gate 1 was strengthened: a finding whose level is "text" and which carries no passage from the text now fails gate 1. Strengthening a check needs no permission (CLAUDE.md, "What Claude decides", item 4).

**`api/prompts/S07.txt` also asked for a typed quote** from the skeptic step, which nothing in the code read and which was therefore inert. It now asks where in the measure the verdict rests, by section. No prompt in the repository now asks the model to reproduce the measure, and `tests/test_anchoring.py` fails if one does.

**What it changes, in which files.** `api/pipeline.py`: `numbered` and the new `locate`, and `data_section` emits the numbered block. `api/analyse.py`: `anchor` builds every span from the pointer, keeping the old string path for any step whose prompt was not changed. `api/gates.py`: gate 1 requires a passage for a text-level finding. `api/prompts/S04.txt`, `S06.txt`, `S07.txt`. `tests/test_anchoring.py` is new, 21 tests.

**One thing for the project lead to know about this log.** Three decision numbers are used twice in it: D86, D87 and D88 each appear for a front page decision and for a separate merge decision. The entries are left exactly as they were written, because the record of how the project got here is not Claude's to change (CLAUDE.md, "What Claude decides", item 3). This entry is D92, the next number free of any collision.

### D93. The steps that can run together do, and the two that were not running at all now run

**Project lead, November 17, 2026**, on the first live analysis, the project lead observed that analyzing the Granite Act had taken 8 minutes and said that for a very short bill this was far too long.

**Why it took eight minutes.** The eleven steps ran one after another, and the model calls were effectively the whole of the time. The dependency graph in `docs/analysis-pipeline.md` had been written on November 14 and says that five of the steps depend only on classification and on nothing else, so they had been waiting for each other for no reason. The project lead's condition for building the parallel executor, set the same day, was to measure a run first. The run has now been measured, so the condition is met.

**What runs now.** `pipeline.run` takes every remaining step whose dependencies have finished, which is a wave, and submits every unit of every step in that wave to one bounded thread pool. The waves for this pipeline are classification, then the five branches, then the skeptic, then consequence tracing and whatever runs beside it, then the current law check, then the writing. Six waves instead of eleven steps, and a bill with forty sections has its forty section reviews in flight together rather than in a queue. On a ten section measure against a stub model with a quarter second per call, the same forty six calls take 12.7 seconds in sequence and 2.8 seconds in waves.

**The cap is eight calls in flight**, `pipeline.DEFAULT_CONCURRENCY`, overridable with the `LRT_CONCURRENCY` environment variable. The pipeline document's own warning is the reason there is a cap at all: a forty section bill fired at once is forty concurrent calls, and a rate limit turns into retries, which costs more time and more money than queueing would have.

**Nothing about the analysis changed, and that is tested rather than asserted.** The report is still assembled in `order()` and each step's results still come back in unit order, so what a later step reads does not depend on which call finished first. `tests/test_carry_forward.py` holds that the set of prompts sent is identical at one worker and at eight, that a step never starts before every call of what it depends on has finished, and that the cap is respected. The existing test that two runs send identical prompts now compares them as a set rather than as a sequence, because which call lands first is no longer fixed and was never the thing that mattered.

**What measuring this found, which is worse than the eight minutes.** Two steps had been running zero times, silently, on every analysis. S08 traces the consequences of each critical finding and S10 checks each statement that the law requires, forbids or supplies nothing against current law. Both fan out over findings rather than over sections, so both read their unit list from the run context, and nothing in the repository ever wrote to it. `units_for` returned an empty list, the step ran no units, the report carried an empty entry, and nothing raised. The current law check is the step that keeps the tool's statements of law honest, which is working principle 3, so this was the most expensive silence in the pipeline.

**Why the tests did not catch it.** `tests/test_pipeline.py` built its context by hand, including the `carry` the later steps read. Every test of those steps therefore exercised a path that the server never took, and the fixture looked like evidence that the wiring worked. `pipeline.carry_forward` now fills the context from the steps that have finished, and `tests/test_carry_forward.py` runs the pipeline on a context holding only the measure and its sections, which is exactly what `api/analyse.py` builds.

**What the carry forward passes on.** The findings, with an id of step, unit and position, so an id says where a finding came from and is the same on a rerun. The skeptic sees those findings without their index records, because its own prompt says it reads no records on purpose, so that it cannot argue from material the finding never rested on. After the skeptic, a finding it dropped goes no further, a finding it downgraded carries the lower severity and a mark saying so, and a finding it returned no verdict on is kept, because silence is not a knockdown and dropping those would lose work for a reply that came back short rather than for anything about the finding. What is left feeds consequence tracing, the current law check and the plain language review. A key is only written when there is something to write, so a run that genuinely found nothing leaves the step recording `no_context` rather than running on nothing.

**The price was quoting those two steps at zero.** `plan_for` counts the units of each step, and the two that fan out over findings have no units before the run, so the quote left them out entirely while the run paid for them. With the margin charged flat and the project absorbing any overrun (D83), that shortfall was the project's. They are now quoted on an assumption: `credits.ASSUMED_FINDINGS_PER_CALL`, three findings per call. **This is a placeholder and it is on the policy register as undecided, because nothing has measured it.** It could not have been measured before today, since the steps that consume findings never ran. Three over-quotes a quiet bill rather than under-quoting a busy one, which is the safe direction, and the first live run with these steps working should replace it with a counted figure. Every plan row that rests on it is marked `assumed`.

**What it changes, in which files.** `api/pipeline.py`: `run_unit` split out of `run_step`, `run` rewritten as a wave scheduler, and `concurrency`, `findings_from`, `after_the_skeptic` and `carry_forward` added. `api/analyse.py`: `plan_for` quotes the two findings-driven steps. `api/credits.py`: the assumption and its register entry. `tests/test_carry_forward.py` is new, 20 tests. `tests/test_pipeline.py`: the identical-prompts test compares sets, and two tests added. `docs/analysis-pipeline.md` is brought up to date, including its own list of what was deliberately not being built yet.

### D94. The current law check was running and being ignored, and it is not fit to decide anything yet

**Project lead, November 17, 2026**, on Claude's own account of D93, the project lead asked whether Claude had fixed the problem, citing Claude's own statement that the current law check is the step that keeps the tool's statements of law honest and so was the worst thing that could have been quietly missing.

**The answer was no, and Claude's wording in the session had implied otherwise.** D93 made S10 run. It did not make anything read what S10 returned. This was measured rather than assumed: a run was put through `api/analyse.py` with a stub that returned a `displaced` verdict, meaning the search had found the provision the claim said was missing, and the claim was neither dropped nor annotated. The step's entire output was discarded.

**What was wrong, in three parts.**

1. **Nothing read S10's output.** `claims_from` reads the `findings` key of every step's reply. S10 does not return findings; it returns an actor, a duty, a subject, a verdict, the sources searched, the provisions found and a rewritten claim. All of it was dropped on the floor.

2. **The ids could not be matched even if something had read it.** S10 fans out over finding ids of the form `S04/sec2/a/1`, built by `pipeline.findings_from`. `claims_from` was building its own ids by counting claims as it collected them, so the same finding had one id inside the pipeline and a different one by the time it reached the gates. There was no way to say which search belonged to which claim. There is now one id scheme, the finding id, used by the skeptic, by the two fan-out steps, by the gates and by the result.

3. **Gate 9 was withholding every absence claim** for want of a recorded search, which is correct and remains the behaviour. So the tool has never shown a finding that says the law requires, forbids or supplies nothing. Nothing false was published; a whole class of true findings was silently suppressed.

**Why the search is recorded and still not acted on.** S10 has no corpus behind it. Its own prompt says so: it is the stopgap for the coverage search that M3 builds, and M3 is version 2. What it returns is the model's recollection of the law. Working principle 3 does not let the tool state current law from recollection, and that cuts both ways:

- A `none_found` verdict cannot certify an absence. Gate 9 goes on withholding the claim.
- A `displaced` verdict cannot be allowed to drop the claim either. Dropping a finding on an unverified recollection suppresses something that may well be true, which is the same error as publishing an unverified one, pointed the other way. The project lead's standing instruction on this is D86: do not lose a true finding, perform better instead.

So each search is now attached to the claim it was about and returned in the result as `absence_searches`, marked `method: model_recall`, `certified: False`, with the reason written into the record. It is material for a person to read, not evidence. No coverage record is fabricated: the record deliberately carries no `coverage_id`, no `lexical_pass` and no `semantic_pass`, because those fields are what gate 9 treats as proof that a search happened, and filling them from a model's recall would be a lie recorded as evidence.

**The open question, which is the project lead's.** Version 1 cannot certify an absence. There are three ways to ship it and Claude is not choosing between them:

- **a.** Leave it as it is. Absence findings are withheld and the reader never sees them. Safe, and the tool silently says less than it knows.
- **b.** Show them, labelled plainly as not checked against current law, with the search's own words shown beside them. The reader sees the finding and sees exactly how far it has been verified.
- **c.** Pull M3's coverage search forward into version 1, which means a real corpus and a real fetch, and accept the delay.

**What it changes, in which files.** `api/analyse.py`: `claims_from` rewritten onto `pipeline.findings_from` so there is one id, `absence_searches` added, and the result carries it. `tests/test_absence.py` is new, 12 tests, including that no verdict certifies an absence and no verdict drops a claim. Nothing in `api/gates.py` changed: gate 9 behaves exactly as before.

### D95. An absence in the bill is checked against the bill. An absence in current law waits for the search

**Project lead, November 17, 2026**, after reading D94 and asking whether the choice was really between trusting the model's recall and withholding the finding, the project lead asked Claude to confirm that the fourth option covers the reasonable kind of absence in Claude's first example, that the bill sets no consequence for missing the deadline, because that absence is inherent in the bill and detectable. If so, they directed that the rule be implemented. It does, and it is built.

**The question was the right one and the three options in D94 were wrong.** Claude had offered: withhold every absence finding, show them labelled as unchecked, or pull M3's coverage search into version 1. All three assumed a single kind of absence claim that needs a corpus search. There are two kinds, and only one of them does.

**The two kinds.** An absence in the measure, such as "the bill sets no consequence for missing the 30 day deadline", is a statement about text the tool holds in full. It is detectable, as the project lead said, and it is checked the ordinary way: gate 1 anchors the finding to a passage of the bill. An absence in current law, such as "no law anywhere requires this", is a statement about the United States Code, which the tool does not hold. That one needs the coverage search, and until M3 builds it the claim is withheld.

**How the two had been run together.** Every finding step was asked for `claims_absence`, described as "true when the finding says the law requires, forbids or supplies nothing". The writing guide in `api/prompts/_rules.txt` tells a step to say "the law" when it means the measure it is reading, so a finding about the bill in hand was flagged in the wording of a claim about the whole code, and gate 9 then demanded a corpus search for a claim that never reached past the bill.

**Measured before deciding, in the four analyses the project lead vetted.** Of 236 reader-facing strings, 74 are absence statements. **Seventy three are about the measure itself. One is about current law.** So the single flag was withholding 73 verifiable findings to protect against 1 unverifiable one. Examples of what was being withheld: "The Act requires a list of 'politically exposed persons' and does not define the term." "The reporting deadline runs from completion of the release, which the Act does not require anyone to certify."

**The field is now a scope, not a flag.** `absence` is one of `in_this_section`, `in_this_measure` or `beyond_this_measure`, and is left out when the finding says nothing is missing. A reply that still sends the old `claims_absence` flag, or a scope nobody recognises, is read as `beyond_this_measure`, which is the conservative reading: it keeps exactly the behaviour that was there before and cannot turn an unchecked statement about current law into a statement about the bill.

**A step may only speak for the text it was shown, and the tool knows what it sent.** This was found while building the rule and is the reason there are three scopes rather than two. Section review, S04, fans out over sections and is handed one section, never the rest of the measure. A claim from it that the whole measure supplies nothing is a claim about text it has not read, however confident it sounds. `pipeline.ABSENCE_SCOPE_LIMIT` holds each step to what `DATA_FOR` actually gives it: S04 to its section, the four steps that read the whole measure to the measure. Overreach is a gate 9 failure and gate 9 is recoverable, so the finding is not lost: the step is asked to say the same thing about the part it did read.

**What is unchanged.** A claim that reaches past the measure still needs a coverage record, the record must still be well formed, a stale one is still refused, and S10's recollection still certifies nothing (D94). Nothing shows on the strength of the model's memory of the code. The honest in-bill findings show because the bill is in front of us.

**What it changes, in which files.** `api/analysis.py`: `ABSENCE_SCOPES`, `ABSENCE_SCOPES_IN_THE_TEXT`, and `check_finding` reads the scope. `api/pipeline.py`: `ABSENCE_SCOPE_LIMIT` and `absence_scope_allowed`. `api/gates.py`: gate 9 rewritten around the two kinds. `api/analyse.py`: `absence_scope` and the claim carries it. `api/prompts/S04.txt`, `S06.txt`, `S08.txt`. `tests/test_absence.py` grows to 29 tests; `tests/test_analysis_schema.py` tracks one reworded message.

### D96. A pass over the codebase: four names that invited a mistake, and three copies of the same code

**Project lead, November 17, 2026**: the project lead asked Claude to analyze the whole codebase and identify the refactors it would like to make, stating that the codebase is Claude's to clean up as it sees fit. They directed that the rigorous standards and rules for content analysis not be sacrificed, and that everything else be analyzed to find the best ways to refactor the code. The codebase is Claude's to change under D21, so this is a record of what was done and why, not a request for approval.

**Nothing here changes what the tool asserts or what it checks.** No gate was weakened, no vocabulary narrowed, no pattern touched, no source or official text edited. The checks that ran green before this ran green after it, and two of them were made stricter.

**What was looked at first.** Every tracked Python file by size, an import graph to find modules nothing references, and a clone detector over the live code, which found 146 duplicated six-line blocks spanning more than one file. `demo/history/`, 102 files of superseded one-off scripts, was examined and **left alone**: its own readme justifies it under working principles 1.4 and 2.3, and D-entry 325 cites a file in it as evidence. The record of how the project got here is not Claude's to delete.

**1. `api/analysis.py` is now `api/analysis_schema.py`.** It sat one letter from `api/analyse.py` and did an unrelated job: one is the record schema and the vocabularies, the other runs an analysis end to end. Claude confused them inside this very session. Every importer now reads `import analysis_schema as schema`, which also says at the call site which of the two is meant.

**2. The pipeline's steps are P01 to P11, and were S01 to S11.** This is the change worth the most. The knowledge index's eleven stages are also numbered S01 to S11 and **do not correspond**: step S04 was Section review and stage `S04_operative` is operative provisions. `tests/test_pipeline.py` opened with a class whose only purpose was to document the trap, and `knowledge-index/tools/route.py` carried a correction (D-entry 1003) about the same confusion. Code reading `routing['S04_operative']` for step S04 looked right and fed a step the wrong half of the index with no error anywhere.

The two id spaces are now disjoint by their first letter, so the mistake cannot be made by eye. Checked before doing it: the step ids appear in no committed data, so nothing had to be migrated. The `S10` and `S11` in `demo/analysis/saa.json` are that bill's own section numbers. The prompt files follow the step, `api/prompts/S01.txt` to `P01.txt` and so on, and the seed rows in `api/schema/001_analysis.sql` were renamed with them. The test that documented the trap now holds the invariant instead: no id belongs to both lists, and the prefixes cannot collide.

**3. `knowledge-index/tools/idx.py` is where the index lives for the tools that read it.** Six tools had their own copy of the same three lines working out where the repository root is, and three had a byte for byte identical `records()`. Two more had an identical `load()`. Those are gone. `route.py` and `build_library.py` also had their own record loaders, which are now `each_record()` and `records()` from the one module. 79 lines removed from 7 files, and the one place left that reads `records.jsonl` is the one that documents itself.

**4. `evaluation-set/runner/pipeline.py` is now `demo_prompts.py`.** A second module named `pipeline` in a repository whose main one is `api/pipeline.py`. Nothing shadowed anything today, because the evaluation runner does not put `api/` on its path, but the next thing to do so would have imported the wrong module silently. The name now says what it is: a port of the demo page's prompt building.

**5. Two whole Python programs stopped being string literals.** `demo/make_site.py` wrote `public-site/src/check_style.py` and `src/build.py` by holding their entire source inside triple-quoted strings, quoted a level deep, where no editor or test could read them as code. They are templates in `demo/public/` now, with `demo/public/README.md` saying what fills each placeholder. The guards that made the old version safe are kept: `make_site.py` still fails loudly if a marker it cuts on has moved, if the one line it rewrites is not found exactly once, or now if a placeholder is missing. **The output was verified byte for byte identical** before and after, so `public-site/` did not change and nothing published moved.

**6. `api/pipeline.py` reads top to bottom.** 884 lines doing four jobs with no section markers at all. It was not split: a split plus a re-exporting facade would have made the imports worse, and what actually hurt was navigation. It now has seven banners, and the registry data that had drifted down below the runner, `FIND_STEPS` and `ABSENCE_SCOPE_LIMIT`, sits with the rest of the registry. `api/analysis_schema.py` got three banners for the same reason.

**7. `plan_for` no longer swallows every exception.** Written earlier the same day with two bare `except Exception` clauses, one of which would quietly drop a step from the quote if prompt assembly had any bug at all. A missing prompt file means the step cannot run and is still skipped; anything else is now raised, because a quote that silently omits a step the run will pay for is worse than no quote.

**8. `api/prompts/P04.txt` has its first line back.** The header comment of every prompt names its step; P04's first line had been lost before this session, so the file began mid-sentence. The comment is stripped before the prompt is sent, so nothing the model reads changed.

**Two checks were made stricter, not looser.** `tests/test_docs.py` grew a `RENAMED` map, because the entries in this log name the paths that existed on the day they were written and are not rewritten (CLAUDE.md, item 3). The map is held to being honest: two new tests fail if a renamed file's new name is not tracked, if its old name still exists, or if no document names the old path any more. And gate 1 keeps the requirement added in D92.

**What was considered and not done.** Splitting `api/pipeline.py` and `api/gates.py` into packages, for the reason in item 6. Removing `infra/object_store.py`, which nothing reads yet but which is M2's content-addressed store with a readme and tests. Collapsing the four-line header that 28 test files repeat, which would have touched 28 files to save about a hundred lines and bought nothing. Reformatting `demo/` and `knowledge-index/tools/` to the house style of `api/`, which is churn across generated and checked files for no behaviour.

**Checked.** `python3 tools/check.py` passes all eight checks: 1,143 tests, the dash lint over 287 files, the design tokens, the demo site byte for byte, the index rebuild of 13,670 records, the index validation, the pattern library and the routing. 47 files changed.

### D97. The two price reductions Claude invented are removed, which is what the project lead asked for the first time

**Project lead, November 17, 2026**, on being shown the four pricing entries as though they were open questions, the project lead asked whether they had already given feedback on this. Yes. The feedback was given earlier the same day: the project lead directed that Claude never make decisions of the kind that charge less when a run costs less than some amount, and said that doing so was a serious overstep.

**What Claude did with that instruction, which was not to follow it.** It wrote `api/credits.py`'s policy register, marked two invented price reductions `proposed`, wrote in a comment that a value marked proposed "has no decision behind it", and **left both of them running**. So the register documented the overstep rather than removing it. Then, listing what was outstanding, Claude presented both back to the project lead as open questions, which implied no answer had been given.

**The two reductions, both live until now, in `credits.settle`.**

1. `charge = 0 if shown_claims == 0 else quoted_cents`. A run whose findings were all withheld by the gates was charged nothing.
2. `if charge < FREE_BELOW_CENTS: charge = 0`, with `FREE_BELOW_CENTS = 25`. A run quoted under 25 cents was charged nothing. This is exactly the kind of decision the project lead had named: a lower charge when a run costs less than some amount.

**What happens now.** Neither is applied. The quoted price is the price, which is the project lead's own decision (D83, the project lead's decision to charge the margin regardless). `FREE_BELOW_CENTS` is deleted, and `POLICY['free_below_cents']` carries the question with **no value**, because a value in the code is a decision in the code. `quote()` no longer returns a `free` flag.

**Refusing to decide is not the same as charging.** For the one case that arises today, a run that showed nothing, `settle` returns `settled: False` and names the open question in `waiting_on`. No money may move on that run until the project lead answers. A caller that takes payment reads `settled` and stops. That case is not remote: gate 4's run-level average reading grade withholds a whole run, and the demo's own hand-written plain language clears it by 0.08 of a grade, so a denser measure holds everything.

**A third decision was in there and Claude had not noticed it.** `ROUND_TO_CENTS = 10`. Rounding up is the project lead's decision (D82); the step size was not, and ten cent steps added up to ten cents on top of the margin the project lead set. The step is one cent now, which is the smallest value that implements rounding up and decides nothing further. The question stays on the register.

**The one number that cannot be neutralised, stated plainly.** `ASSUMED_FINDINGS_PER_CALL = 3` is still live and still Claude's. It is not a price reduction: it is how many units the two findings-driven steps are expected to run, and a quote cannot exist without some figure. There is no neutral value, since too low makes the project absorb the difference and too high overcharges. It only ever raises the quote, every plan row resting on it is marked `assumed`, and the first live run with those steps working replaces it with a measurement (D93, D94). It is named here so that it is not mistaken for a measured number.

**The rule this leaves, which is wider than pricing.** A decision that belongs to the project lead is not made safe by being labelled. If Claude has no answer it may leave the question open, but it may not leave its own answer running while the question is open. A register records what is undecided; it does not license a default.

**What it changes, in which files.** `api/credits.py`: `settle` rewritten, `FREE_BELOW_CENTS` deleted, `ROUND_TO_CENTS` set to 1, three register entries reworded, `quote` no longer reports `free`. `tests/test_credits.py`: the class `NothingShownIsNothingCharged` becomes `NoPriceClaudeInventedIsApplied`, and five tests that asserted the invented behaviour now assert its absence, including that no floor constant exists and that an undecided run does not settle. 45 tests, all passing.

### D98. A run that showed nothing is charged, and a ruling of the project lead's had been left half carried out

**Project lead, November 17, 2026**, on the last question D97 left open, the project lead observed that it did not seem likely the gates would withhold everything, and decided that such a run would be charged. Both halves of that are acted on here: the second is the decision, and the first was a correction.

**The decision.** A run whose findings were all withheld is charged the quoted price, like any other. There is now no case anywhere in `api/credits.py` where the charge depends on how the analysis turned out, and no price reduction in the module at all. `POLICY['nothing_shown_nothing_charged']` is replaced by `POLICY['nothing_shown_is_charged']`, decided by the project lead, citing this entry.

**The correction, which matters more than the decision.** The project lead also said it did not seem likely that the gates would withhold everything. They were right, and Claude's claim to the contrary was out of date by the project lead's own earlier ruling.

On November 17, 2026 the project lead ruled that the reading level is a goal, and not a gate that prevents any information from being displayed when it is not met. Gate 4 was emptied that day. `api/gates.py` sets `GATE_4_WITHHOLDS = False` and `gate_4` returns an empty list, so **no gate withholds a whole run any more**. `run_held` survives in the gate report only for a claim that arrives with no id, which is a malformed result rather than a judgment about content.

`api/credits.py` was never told. It went on carrying the measurement from before the ruling, that gate 4's run-level average reading grade withholds a whole run and the demo's own plain language clears it by 0.08 of a grade. **Claude then repeated that stale sentence in D97, written earlier the same day, and argued from it back to the project lead as a reason the question was urgent.** A test in `tests/test_credits.py` was even pinning the stale text in place, asserting that `credits.py` mentions "average reading grade" and "7.42".

So the project lead's decision was recorded, and honoured in the gate, and left standing in the reasoning of another module. That is the answer to their question in the same exchange, in which the project lead asked why their decisions were not being acknowledged: every decision is written into this log and pushed to GitHub the same day, and this one was, but a consequence of it was not carried across, and Claude read its own stale comment back to them as current.

**What a run showing nothing actually takes, stated accurately.** Every individual claim failing a gate of its own. A run with no index records behind it does that, which is why Claude saw it in a stub. A healthy run on a real measure does not.

**Three checks added, so this class of thing fails rather than being noticed by the project lead.**

- No entry in the policy register marked `proposed` may carry a value the code applies. One exception is named in the test with its reason: `assumed_findings_per_call`, because a quote cannot exist without a unit count and there is no neutral value. This check immediately caught a second overstep Claude had not spotted, `round_to_cents`, still carrying a value of its own.
- Every entry marked as the project lead's must cite an entry in this log that exists. A policy that claims their authority now has to name where they gave it.
- No module in `api/` may say gate 4 withholds a whole run while `GATE_4_WITHHOLDS` is False. This is the drift that happened, caught at its own shape.

**`round_to_cents` is split in two**, which is what the first of those checks forced. Rounding up is the project lead's (D82) and one cent is the smallest step that carries it out, adding nothing to the margin they set, so `round_up_to_the_cent` is theirs and carries the value. Whether to round to a coarser step, which would add to the margin, is `coarser_rounding_step`, open and with no value.

**What is still open on price**, and it is three questions, none of them answered and none of them operating: a floor below which an analysis is free (`free_below_cents`, no value, nothing is free today), a coarser rounding step (`coarser_rounding_step`, no value), and the one number that cannot be neutralised (`assumed_findings_per_call`, 3, named as Claude's, replaced by the first live measurement).

**What it changes, in which files.** `api/credits.py`: `settle` charges the quote in every case and its docstring is corrected, the register is restructured, and the project lead's ruling on overstepping is written where the rule lives rather than in a function. `tests/test_credits.py`: the stale-text test is replaced by one that holds the decision, and the class `ARegisterDoesNotLicenseADefault` adds the first two checks above. `tests/test_gates.py`: `NothingClaimsAGateDoesWhatItDoesNotDo` adds the third. 49 and 104 tests respectively, all passing.

### D99. A quote that was four fifths guess, presented as one number

**Project lead, November 17, 2026**, shown a quote of $2.60 for a 2,548 character bill, the project lead observed that GRANITE is a very small bill and should not cost $2.60. They were right, and the figure was not a measurement of anything.

**Where the $2.60 came from, measured.** Of 88 model calls in the plan, **14 are counted and 74 are assumed**. The counted part costs 52 cents. The assumed part costs $2.08. Separately, 79 percent of the whole figure is output tokens, priced at a flat guess. So two assumptions of Claude's were multiplying each other inside a single number that read like a price.

**Assumption one, the call count.** `ASSUMED_FINDINGS_PER_CALL` is 3, and `plan_for` multiplies it by the twelve finding-step calls to get 36 findings. It then quotes **P08 at 36 calls and P10 at 36 calls**, which is to say it assumes every finding is critical and that every one of the same findings also claims an absence. The same population is counted twice over at 100 percent each time. That is an upper bound, not an estimate, and on an eight section bill it is not a plausible one.

Narrowing it needs a measured fraction of findings that are critical and a measured fraction that claim absence. Neither exists, because P08 and P10 ran zero times until November 17, 2026 (D93). Claude is not inventing two more fractions on top of the two already there; the correction is to stop presenting the bound as a price.

**Assumption two, the reply length.** `ASSUMED_OUTPUT_TOKENS_PER_UNIT` is a flat 1,200 tokens for every call of every step on either model: classification, which returns a small object, priced the same as adversarial review. Output costs five times input on the strong model, so this one assumption is about four fifths of the figure. It is now on the policy register as `assumed_output_tokens`, where it should have been from the start.

**What changed.** `estimate` returns `counted_cents`, `assumed_cents`, `assumed_share`, `assumed_units` and `counted_units` beside the total, and `quote` carries them through. A caller can no longer see the total without being able to see how much of it is a guess. The split for each demo measure:

| measure | counted | on | assumed | on | guess |
| --- | --- | --- | --- | --- | --- |
| GRANITE | $0.52 | 14 calls | $2.08 | 74 calls | 80% |
| Surveillance Accountability Act | $0.51 | 12 calls | $2.06 | 62 calls | 80% |
| Epstein Files Transparency Act | $1.09 | 33 calls | $5.69 | 188 calls | 84% |
| Green New Deal | $3.23 | 106 calls | $24.29 | 626 calls | 88% |

**What was not done, deliberately.** No fraction was invented for how many findings are critical or claim an absence. No per-step output figure was invented. Both would have been the same overstep the project lead corrected twice the same day (D97, D98), and a guess dressed as a measurement is worse than a guess that says so.

**The structural fix this points at, for after the measurement.** P08 and P10 fan out one call per finding, which is what makes 74 of GRANITE's 88 calls. Batching several findings into one call would cut the count and give each call more context, and both prompts would have to change, since each currently says it is examining one finding. That is a pipeline design change and it should be made against measured fan-out rather than against this bound.

**How both numbers get replaced.** One live run. `api/anthropic_model.py` already records input, output, cache read and cache write tokens per call, with the step and unit, which is exactly what is needed: the real number of critical findings and absence claims, and the real reply length per step. The counted floor for GRANITE is 52 cents, and the actual cost will be whatever the real fan-out is, which an eight section bill will not make 74 calls of.

**What it changes, in which files.** `api/credits.py`: `estimate` reports the split, `ASSUMED_OUTPUT_TOKENS_PER_UNIT` is documented and registered, and `estimate`'s docstring records both assumptions and why neither is being narrowed by invention. `tests/test_credits.py`: `AQuoteSaysHowMuchOfItselfIsGuessed`, 4 tests, and `assumed_output_tokens` joins the one named exception to the no-value rule with its reason. 53 tests, all passing.

### D100. The first live run of the real pipeline, and the three things it found

**Project lead, November 17, 2026**: the project lead decided against capping the run and directed that it run as the pipeline is designed. So the GRANITE Act went through the eleven steps against the real model, uncapped. This is the first end to end run of the pipeline since D92, and the first ever in which every step that had units actually ran.

**What it did.** 2,548 characters, 8 sections, **16 model calls, 246 seconds, $1.9357**. Twelve findings shown, five withheld, nothing unfinished. The run is kept at `evaluation-set/live-runs/granite-20261117.json` and its per-step usage is folded into `api/measured_usage.json` by `tools/record_usage.py`.

**D92 worked.** Not one finding was withheld for misquoting. Gate 1 withheld nine on the previous run for paraphrased quotes; this time it withheld four, all for the opposite reason, that a finding carried no pointer at all. The sentence-pointer scheme removed the error class it was built for.

**D95 worked, and it is why two steps ran zero times.** Of the twelve findings shown, four claim an absence in their section and one in the measure. **None reaches past the bill.** So `absence_claims` was empty and P10, the current law check, correctly never ran: there was nothing for it to check against a corpus it does not have. Nothing was rated critical either, so P08 never ran. The quote had assumed 36 calls for each of them.

**Finding one: P06 was asked for sentence numbers and never shown any.** D92 added `"sentences"` to P04 and P06 and numbered the text for P04 only. P06 reads the whole measure, which `data_section` sent unnumbered, so it had nothing to point into. All four of gate 1's withholdings were P06 findings with no pointer, which is a third of what adversarial review produced on this bill, lost to a defect introduced with the fix that was meant to save them.

Fixed: `POINTS_AT_SENTENCES` names the steps whose findings point rather than quote, the measure is numbered for them, and `anchor` resolves a whole-measure pointer against the measure and records it under `pipeline.MEASURE_UNIT`, which `api/analyse.py` adds to the sections the gates see. `tests/test_anchoring.py` now fails if any prompt asks for sentence numbers and its step is not shown numbered text, which is the shape of the defect rather than this instance of it.

**Finding two: the parallelism of D93 was destroying the prompt caching.** Every unit of a step sends the same stable prefix, 28,967 tokens for section review. All eight units were fired at once, so they all missed the cache: **six wrote that prefix and two read it.** Cache writes cost twenty times cache reads, so about 174,000 tokens were paid at the wrong rate, roughly **$0.66 of the $1.94**, a third of the run.

Fixed: a wave now runs in two rounds. The first unit of each step goes first, alone for that step, and the rest follow and read what it wrote. Different steps have different prefixes and do not contend, so every step's first unit still goes at the same time as every other step's, and the five branches still overlap. The cost is one unit's latency per multi-unit step. `tests/test_carry_forward.py` holds that the first unit finishes before any other starts, that the rest still run together, and that a single-unit step is not slowed.

**Finding three: both numbers the quote rested on were wrong, and now nine of eleven steps are measured.** The flat 1,200 output tokens per call was wrong by between 410 tokens low and 9,566 high:

| step | measured | against the guess |
| --- | --- | --- |
| P01 Classify | 790 | 410 low |
| P02 Purpose and promises | 2,244 | 1,044 high |
| P03 Questions | 6,972 | 5,772 high |
| P04 Section review | 1,582 | 382 high |
| P05 Interaction and interpretation | 10,035 | 8,835 high |
| P06 Adversarial review | 10,766 | 9,566 high |
| P07 Skeptic review | 5,137 | 3,937 high |
| P09 Stakeholders and bigger picture | 7,196 | 5,996 high |
| P11 Writing | 5,924 | 4,724 high |

`credits.output_tokens_for` now reads `api/measured_usage.json` and uses a measurement where there is one, falling back to the assumption where there is not and saying which. **A step with no measured reply length counts as a guess even when its unit count is counted**, so the split D99 added stays honest.

Findings per finding-step call came out at **1.42 against the guess of 3**. That figure is not used yet: one run on one measure cannot set a rate, and P08 and P10 fan out over critical findings and over claims reaching past the measure, of which this run produced none. The bound stays, and `api/measured_usage.json` records the caveat.

**What the quote looks like now.** GRANITE: $1.19 counted, $2.16 still bound, 64 percent of the figure a guess, against an actual of $1.94. The counted part is the honest number, and $0.66 of the gap between it and the actual is exactly the cache waste now fixed, so a second run should land near the counted figure. That is a prediction this entry records so the next run can check it.

**What it changes, in which files.** New: `tools/live_run.py`, `tools/record_usage.py`, `api/measured_usage.json`, `evaluation-set/live-runs/granite-20261117.json`. `api/pipeline.py`: `POINTS_AT_SENTENCES`, `MEASURE_UNIT`, the measure numbered for the steps that point into it, and `run` in two rounds per wave. `api/analyse.py`: `anchor` takes the measure, the plan names its step. `api/credits.py`: `measured_usage`, `output_tokens_for`, and `estimate` reading them. `tests/test_anchoring.py` 30 tests, `tests/test_carry_forward.py` 25, `tests/test_credits.py` 59.

### D101. Four minutes on the shortest bill, and the reason is not the number of calls

**Project lead, November 17, 2026**, on the GRANITE run, the project lead asked how long the run had taken, noting that this is about as short a bill as exists. 246 seconds, four minutes and six seconds, for 2,548 characters.

**Where the time went, measured from the run and the dependency graph.** The waves worked: six waves, and the five branch steps ran together as D93 intended. The time is not in the number of calls. It is in how much text the pipeline writes.

| wave | ran together | longest reply in the wave |
| --- | --- | --- |
| 1 | P01 | 790 tokens |
| 2 | P02, P03, P04, P05, P06 | P06 at 10,766 |
| 3 | P07 | 5,137 |
| 4 | P09 | 7,196 |
| 5 | P10 | nothing ran |
| 6 | P11 | 5,924 |

A wave is as slow as its longest reply, so **29,813 output tokens sat on the critical path**, which at 246 seconds is about 121 tokens per second end to end. That is the whole of the runtime.

**The number worth staring at.** All sixteen calls together produced **61,717 output tokens about a 2,548 character bill**: twenty four times the length of the bill itself. Adversarial review alone wrote 10,766 tokens, and interaction and interpretation 10,035. Half of all that output is on the critical path.

**So more parallelism buys nothing here.** Every step that could run beside another already does. The levers are the length of each reply and the depth of the chain, and both are tradeoffs against the quality of the analysis, so neither is Claude's to pull alone.

**Two levers, named rather than pulled.**

- **Thinking effort.** `api/anthropic_model.py` runs the strong model at `effort: 'high'` on every step. Thinking tokens are counted in output, so a large part of those 10,766 tokens may be reasoning rather than answer. Lowering it on some steps would cut both time and cost, and could cost depth on exactly the steps that need it most.
- **Writing the same finding twice.** P04 and P06 are each asked for `title`, `plain` and `professional` for every finding, so every finding is written out in two registers at the moment it is found, and then P11, whose whole job is Writing, writes the reader-facing text again. The finding steps could return the finding and leave both registers to P11. That would cut output on the critical path, and it would move where the writing standard is applied, which is a change to how the eleven steps divide the work and should be decided with the project lead rather than assumed.

**What was built instead, so the next run measures this rather than inferring it.** Every call now records `seconds` in `api/anthropic_model.py`, and `tools/record_usage.py` keeps `seconds_per_call` per step. The table above is an inference from output lengths; the next run will say directly which step took how long. Nothing in this repository recorded a per-call duration before, which is why the first answer to a plain question about timing had to be worked out backwards.

**One flaky test of Claude's was fixed, not skipped.** `test_every_step_in_a_wave_still_warms_at_the_same_time`, added minutes earlier, compared a latest start against an earliest end and failed once on a busy machine by half a millisecond. It is stated as elapsed time now, with a threshold well clear of both the concurrent and the sequential case, and it was run repeatedly to confirm. The git hook caught it before anything was committed, which is what D36 built the hook for.

**What it changes, in which files.** `api/anthropic_model.py`: a per-call duration. `tools/record_usage.py`: keeps it. `tests/test_carry_forward.py`: the flaky test restated.

### D102. One register is written, the reader chooses which, and every analysis goes to the public library

**Project lead, November 17, 2026**, after being shown that the finding steps write both registers and P11 then writes both again, the project lead directed that the double writing stop. They proposed that when people upload a bill or provide its URL for analysis, they select either the plain view or the professional view. They stated that all of these bills, whether run by a private individual or by the project, should go in the public library, and suggested that by the time an analysis is in the public library it keep the ability to toggle between views, while on first presentation the user chooses one view or the other.

**Four decisions, taken as four.**

1. The double writing stops.
2. A reader chooses one register, plain or professional, when they ask for the analysis, whether they upload text or give a URL. Only that one is written.
3. Every analysis goes into the public library, whoever ran it.
4. The library keeps the toggle, so the second register is written by the time an analysis is published there, not when it is first shown.

**It was worse than double writing.** Three writes, and the useful one was thrown away. P04 and P06 were each asked for `plain` and `professional` for every finding. P11, whose entire job is Writing, was asked to rewrite both. **And nothing in the repository read P11's output.** So the writing step ran, cost about 5,900 output tokens on a short bill, had its work discarded, and the text a reader saw was the finding steps' first draft. This is the third step found today whose output went nowhere, after P08 and P10 (D94).

**What the steps do now.** A finding step returns `substance`: what the finding is, once, plainly, as material for the writing step rather than text for a reader. P11 is told which register was asked for, with a sentence on what that register means, and returns one `text` per finding. `analyse.apply_writing` puts that text on the claim, records the register, and gives the style check the written text instead of a draft nobody chose. A finding P11 lists in `held` is marked with the reason and carries no prose, which is the correct outcome for a finding that cannot be written to the guide without changing what it says.

**The skeptic stopped being sent a register.** `FOR_THE_SKEPTIC` carried `professional`, not for any reason but because that text happened to exist. It carries `substance` now. The skeptic's job is whether the measure's words support the finding, which no register affects.

**What this is expected to save.** The finding steps stop writing two registers of prose for every finding, and P11 writes one instead of two. On the GRANITE run P04 and P06 produced 12,653 and 10,766 output tokens and P11 produced 5,924, and adversarial review sat on the critical path (D101). The saving is not yet measured, and the next live run measures it rather than this entry predicting it.

**`register` is a parameter, and an unknown one is refused.** `analyse()` in `api/analyse.py` takes it, `pipeline.REGISTERS` names the two, `pipeline.DEFAULT_REGISTER` is plain, and `POST /analyse` accepts it and answers 400 with the list when it is not one of them. A register is not guessed.

**One thing Claude is not building yet, and the reason.** The second register for the library. It is decision 4 and it needs a decision the project lead has not made: whether the second register is written when an analysis is published, as one more call, or only when the first reader toggles. The first costs a call for an analysis nobody may toggle; the second makes the first toggle slow. Both are defensible and neither is Claude's to pick, so `substance` is kept on every claim, which is what either choice needs.

**A question Claude is raising, which decision 3 does not answer.** The project lead stated that all of these bills, whether run by a private individual or by the project, should go in the public library. Bills are public documents and their analyses belong in the open, and that is clearly right for a bill given by URL or taken from Congress. An upload is different: nothing stops someone pasting a draft that is not public, a client's confidential text, or a document that is not a bill at all, and publishing it would be done by the tool rather than by them. **This is not a reason not to do what the project lead asked.** It is a rule the decision needs, and the shape of it is theirs: for example, a bill identified from a public source goes to the library automatically, and an upload goes there once the person uploading says it may. Nothing is published by the tool today, so nothing is at risk while this is open, and `README.md`'s "Before anything is made public" still governs.

**The live populating interface is planned and not built**, as the project lead asked: they wanted it planned out first so that it would not be clunky. The plan is `docs/live-analysis-plan.md`. Its short answer is yes, and most of the parts exist: the pipeline already finishes in waves, the server already models an analysis as a job with a poll address, and section review already walks the bill one section at a time, which is exactly what an animated highlight needs and costs no model call. **It adds no model cost at all.** The plan's substance is the one constraint that decides the design: a finding is not final when the step that found it returns, because the skeptic exists to knock findings down and the gates run after. So the stream carries progress and not conclusions, nothing drawn is ever removed, and the plan sets out what is honestly final at each wave. Three questions in it are left for the project lead, including whether the per-claim gates should run early so findings appear sooner.

**What it changes, in which files.** `api/prompts/P04.txt` and `P06.txt`: `substance` replaces two registers. `api/prompts/P11.txt`: one `text`, in the register it is told. `api/pipeline.py`: `REGISTERS`, `DEFAULT_REGISTER`, `REGISTER_MEANS`, the register in `DATA_FOR['P11']` and in `data_section`, `FOR_THE_SKEPTIC` and `written_input` carry `substance`. `api/analyse.py`: `register` parameter, `apply_writing`, and the claim's `text`, `register` and `substance`. `api/server.py`: the register on `POST /analyse`. New: `docs/live-analysis-plan.md`, `tests/test_registers.py` (17 tests).

### D103. A fifth worked example: S. 5653, the Bipartisan American Affordability and Jobs Act, as introduced

**Project lead, November 18, 2026**: the project lead noted that a live demo is running at legislation.societylibrary.org and that, although the software is being updated, they wanted another bill run for the demo. They asked Claude to use the methods to run the Bipartisan American Affordability and Jobs Act through the project's process and post it on legislation.societylibrary.org as another example.

**Two choices the project lead made when asked.** The Senate is debating a revised substitute (amendment SA 6883) on H.R. 2347, not S. 5653 as introduced. The project lead chose **the introduced text**, which is the official GovInfo text, with the status line saying the Senate is working on a revised version. The bill is about 60,000 words, and the project lead chose **the full bill, every title**, over the headline titles only.

**How it was run.** The live pipeline was not used: the project lead asked for the run to be done in the session. The pipeline's steps were carried out by Opus agents following the step prompts in `api/prompts/`, nine section reviewers in parallel, one whole-measure reviewer, three skeptics, three revisers and four writers. `demo/baaja-run/README.md` records each step and keeps every intermediate file. Of 100 findings, the skeptics confirmed 76, downgraded 17 and dropped 7, and the revisers corrected the survivors. One skeptic cited a 2011 court ruling from memory; the reviser read the opinion and found it held something narrower, so the finding states what the opinion says.

**What it changes, in which files.** New: `demo/analysis/baaja.json`, `demo/texts/baaja.json`, `demo/texts/baaja.txt`, `demo/style/baaja.flat.json`, `demo/style/baaja.pro.json`, `demo/style/baaja.plain.json`, `demo/baaja-run/`. `demo/build.py`: `baaja` added to `MEASURES`. `demo/template.html`: "four measures" now reads five, in six places. `README.md`, `demo/public-README.md`, `demo/DEMO-INVENTORY.md`: the fifth measure. The page and `public-site/` are rebuilt.

**One thing worth knowing.** The page grows from 1.4 MB to 2.6 MB, almost all of it the bill's own text. One conflict-of-interest entry, on the Secretary of Energy, was left out because no current source confirmed the office holder.

### D104. The live analysis screen: built now, in the web app, on FastAPI, and played once

**Project lead, November 18, 2026**, after choosing a design from interactive studies of the live screen run on S. 5653 and the GRANITE Act, the project lead approved the design and directed that it be built into the actual software. They specified that the visualization play only once, when someone uploads a bill, and that anyone returning to the bill in the example library see only the output, never the visualization again. They asked Claude to design the specification and begin building the code into the software, as what happens when someone uploads a bill or cites a URL for analysis.

**Four decisions, the last three chosen from options put to the project lead.**

1. The live screen plays once: it is a view of a run in progress, its progress log is discarded when the run ends, and every later visit shows the result. The spec is `docs/spec-live-analysis.md`.
2. **The web framework is FastAPI.** This ends the wait D35 set. The reason D35 gave for waiting, that nothing needed an HTTP server, no longer holds: the live screen needs a progress stream, long runs, and types the React app can share. FastAPI wraps the existing modules and the hand-written SQL schema as they are, streams natively and generates an API description the front end can be typed from. Django was offered for its built-in accounts and admin screen and was not chosen.
3. **The React and TypeScript app in `app/` starts now**, with this as its first screen, before M1's "Done when" checks pass. That reorders the roadmap, which is the project lead's to do (CLAUDE.md, "What Claude decides", item 1). The app brings a Node toolchain, so the checks gain one for it.
4. **Possible problems are drawn as hollow ticks with no words** as they are found, and at the end those that passed the skeptic and the gates fill with their severity color while the rest stay hollow. The pipeline is not changed: every finding is still checked only at the end. Running the skeptic part by part, so findings land during the run, was offered and not chosen.

**What it changes, in which files.** New: `docs/spec-live-analysis.md`; `api/live.py` (runs and their event logs, the play-once rule), `api/web.py` (FastAPI routes), `api/requirements.txt`; `tests/test_live.py` (23 tests), `tests/web_api_check.py` (9); `tools/check_app.py`; the web app in `app/` (React, TypeScript and Vite: the live screen, the finish, the three reading modes, the analyze screen and a GRANITE fixture for viewing it without a model, with 102 tests). Changed: `api/pipeline.py` (`run` takes `on_event`, `leads_from`), `api/analyse.py` (`analyse` takes `on_event`; the result carries `text`, `section_spans`, `parts` and `leads`), `tools/check.py` (two new checks, so ten), `.github/workflows/ci.yml` (installs the API packages and Node), `CLAUDE.md`, `README.md`, `api/README.md`, `app/README.md`, `docs/roadmap.md` (the framework is named), `docs/live-analysis-plan.md` (points to the spec).

**Not built yet, and named in the spec (section 9):** analysing from a link (needs the resolver and fetcher of M2 steps 3 and 4; the route says so with 501), PDF and Word uploads, storing results in the database, accounts and the review queue. Runs and results live in memory and are lost on restart. No live run of a real model has gone through the new routes; every test uses a stub, and the screen was checked end to end with the fixture.

### D105. The second register is written in the background, and what enters the example library

**Project lead, November 18, 2026**, settling the two questions D102 left open, the project lead directed that the person uploading the legislation choose either plain or professional, one or the other. The remaining version is then written quietly in the background before the bill enters the example library, where the example lives permanently. On whether analyses enter the library automatically, they decided that an upload of the uploader's own draft requires the uploader's consent, while a bill drawn from congress.gov is placed in the example library automatically because it is already publicly available.

**Two decisions.**

1. **The second register is written after the run, out of sight.** The reader sees the register they chose, as D102 settled. Once the run is done, the writing step runs again for the other register, in the background, and the analysis enters the library only when both exist. The reader is not kept waiting for it, and the live screen does not show it. In the library the reader can switch between the two (D102, decision 4).
2. **What enters the library.** A measure fetched from an official source, congress.gov or govinfo.gov, enters it automatically, because the text is already public. An upload or pasted text enters only if the uploader says it may: it may be their own draft. Without that consent it stays private to the uploader.

**What it changes, in which files.** `docs/spec-live-analysis.md`: section 10, "After the run". Building it waits on storage of results and the library (M2), since runs are held in memory today.

### D106. The evaluation baseline is set aside for later, and M1 does not wait on it

**Project lead, November 18, 2026**, after the evaluation run was explained to them as running `evaluation-set/suite-v1` (18 invented bills, each with a planted loophole, and a twin of each with the loophole closed) once through the pipeline as written, to record how many planted loopholes it catches and how often it flags a closed twin, with nothing tuned, the project lead decided to set this aside entirely for later.

**What it changes.** M1 steps 12 and 13 of `docs/roadmap.md`, the evaluation runner and the baseline, are deferred, and so are the three "Done when" checks that rest on them: the evaluation set run end to end, the baseline metrics, and the skeptic's keep and drop rates on planted findings. They are marked deferred in the roadmap, not removed, so the baseline can be run later against the same set. Nothing in `evaluation-set/` changes. Version 1 runs the method as written.

**A separate project.** Project lead, the same day, directed that the evaluation set and agent training be treated as a separate project. So the evaluation set, agent evals and any training or tuning against them are not part of version 1's milestones at all. The deferred steps and checks in M1 point to that project rather than waiting inside M1.

**What it changes, in which files.** `docs/roadmap.md`: M1 steps 12 and 13 and three of its checks marked deferred under D106.

### D107. The app's result views reach at least the demo's level

**Project lead, November 18, 2026**: the project lead directed that, at a minimum, everything in the demo also be included in the full version of the software. The project lead also said there is to be no automated test that checks the inventory; ordinary unit tests for the new code are still written.

**What it changes.** The result views of the web app (step by step, the one-page summary and the full analysis) are rebuilt to show everything the demo's measure views show, from a view model shaped like a demo analysis, with an adapter from the version 1 result that fills what the pipeline produces. Features whose data the pipeline does not produce yet render whenever the data is present. The demo's other pages (home, tour, knowledge base, method, the analyze page) are left for M2.

**What it changes, in which files.** New: `docs/demo-parity.md` (the inventory, before and after, and what waits on the pipeline); `app/src/result/vm.ts`, `app/src/result/vmText.ts`, `app/src/result/measure/`; `app/src/fixture/full.ts`, `app/src/fixture/overlay.ts`, `app/src/fixture/names.ts` (the fixtures `?fixture=granite-full` and `?fixture=baaja-full`); tests `app/src/result/vm.test.ts`, `app/src/result/measure/measure.test.tsx`, `app/src/fixture/full.test.ts`. Changed: `app/src/result/ResultScreen.tsx`, `app/src/result/views.tsx`, `app/src/result/model.ts`, `app/src/live/LiveScreen.tsx`, `app/src/App.tsx`, `app/src/styles/app.css`, `app/vite.config.ts`, `app/README.md`.

### D108. M1 step 7 is built: amendments drafted on request

**Not a project lead decision.** M1 step 7 of `docs/roadmap.md`, built November 18, 2026, after the project lead said to continue with what M1 still needs.

**What it does.** `POST /analyses/{id}/findings/{finding_id}/amendments`, with an optional reader's fix, drafts one amendment on one shown finding of a finished analysis in at most one model call. The fix comes from the source first (the cited pattern's vetted fix, then merged source fixes, then a cited record's source fix), then the reader (the requester's fix, then the index reader's proposals), then the model, and the order is enforced in code. The model writes catalogue instructions that point at the measure (D47, D92) and never the amended text; the executor applies them and the finding, carrying the amendment, goes back through every gate. A failure is held with its reasons. Fixes withheld by D87 and the fix deferred by D88 are never offered.

**Choices made conservatively, for the project lead to confirm or change.** Both meanings of "the reader's fix" are kept, the requester's first. Only shown findings can be amended. Nothing is cached, so asking twice spends twice. A failed source fix is held rather than retried with the next fix, which would be a second call. No credit is charged for a request yet.

**Files.** New: `api/amend_request.py`, `api/prompts/amend_request.txt`, `tests/test_amend_request.py` (36), `tests/web_amend_check.py` (13). Changed: `api/web.py`, `tools/check.py`, `api/README.md`.

### D109. The plain review runs beside the pipeline, and the skeptic is built not to agree

**Not a project lead decision.** M1 step 5 and substeps 6.7.1 to 6.7.4 of `docs/roadmap.md`, built November 18, 2026. Substep 6.7.5, the test on planted findings, belongs to the separate evaluation project (D106).

1. **The plain review.** Step `PR` is one strong-model call per measure: the demo's plain question, the answer shape and the numbered measure, with no house rules, style guide or index, so it stays an out-of-the-box baseline. It starts beside classify, holds no wave, and the skeptic waits for it. Its findings go through the skeptic and every gate; gate 1 no longer exempts them from carrying a passage. A plain review finding whose quoted words overlap a shown pipeline finding's is combined into it (`found_by`, `plain_review_ids`); one that overlaps nothing is kept and marked. `by_source` records what each review raised and what became of it, for the evaluation project.
2. **The skeptic.** It gets each finding's claim, kind, severity, level, section and passage under opaque labels, and is not told anyone wrote them. It argues `case_against` first. Its evidence is sentence numbers checked against the measure, or a named missing fact for a drop or downgrade. A verdict that breaks these rules counts as no verdict and the finding is kept. The order comes from `skeptic_seed`, recorded in the result. A fifth of the findings, at least one, is sent twice; when the two verdicts disagree the finding keeps no verdict, and agreement is recorded.
3. **A defect fixed.** `analyse.analyse` never applied the skeptic's verdicts: a dropped finding could still be shown and a downgraded one kept its severity. A dropped finding is now never shown, and a downgraded one is shown at the lower severity, with the original kept as `severity_as_found`.

**Files.** `api/pipeline.py`, `api/analyse.py`, `api/gates.py`, `api/live.py`, `api/prompts/P07.txt`, `api/prompts/plain_review.txt`, `api/README.md`, `docs/analysis-pipeline.md`, `docs/spec-live-analysis.md`. New tests: `tests/test_plain_review.py` (27), `tests/test_skeptic.py` (37).

### D110. Analyses run through the PostgreSQL job queue and are stored (M1 steps 1 and 3)

**Not a project lead decision.** Built November 18, 2026.

With `LRT_STORE=postgres`, each analysis is a job. Every unit of every step is saved as it returns. A later attempt reuses saved results, except anything downstream of a unit that ran again. Failures retry with backoff, five attempts in all, and end as partial or failed. Two worker threads run in the web process, so the live event log stays in memory and is never stored (the play-once rule, D104). A run resumed after a restart has no live view (409) and shows its result when done. The result is stored whole, and the shown findings, their quote positions and their index pointers are written as records in the same transaction that completes the job. The same text, index, pipeline and register returns the existing run at no cost; the register is in that key until D105's background writing exists. Without `LRT_STORE` the server keeps runs in memory as before, which is what the standard tests use. Two defects were fixed: web runs never passed the index version, so gate 2 withheld every finding citing the index (found independently by the D108 work too), and the queue's claim statement failed under psycopg 3. The schema is not yet applied to the real `lrt` database; the command is in `api/README.md`.

**Files.** New: `api/durable.py`, `api/store.py`, `api/schema/005_results.sql`, `api/schema/verify_store.sh`, `tests/test_durable.py`, `tests/store_db_check.py`. Changed: `api/pipeline.py`, `api/analyse.py`, `api/jobs.py`, `api/live.py`, `api/web.py`, `api/requirements.txt` (psycopg 3.2.13), `api/schema/verify_schema.sh`, `tests/test_jobs.py`, `tests/web_api_check.py`, `api/README.md`, `infra/README.md`, `docs/analysis-pipeline.md`, `docs/spec-live-analysis.md`.

### D111. Merging D107 to D110, and the cost cap that should not have been there

**Project lead, November 18, 2026**, on the list of what M1 still needed, the project lead questioned why Claude was saying a run that goes over budget would be stopped, explained that the approach is to overestimate the budget, and noted that they had already decided this. They had, twice: D83 (the project absorbs the cost if a run goes over, but charges the margin regardless) and D100 (runs are not capped). Roadmap M1 step 11 still said "Set a per-analysis budget that stops a run when exceeded", and Claude repeated it without checking the decisions log. Worse, `api/web.py`, written by Claude for D104, refused any measure quoted over $4 by passing the demo server's limit as a budget, which is a cost cap in fact.

**What changed.** `api/web.py` passes no budget, so no run is refused or stopped for cost, and a test holds that. Its size check is now a guard on one request's body at 5,000,000 characters rather than the demo server's 400,000, which would have refused S. 5653 (402,000) and contradicts the roadmap's removal of every length cap (M1 step 4). Roadmap M1 step 11 now says no run is stopped or refused for cost and cites D83 and D100.

**Where the four branches met, and what was fixed.** The plain review runs beside the waves on its own path, and that path never consulted the job runner's stored results nor marked the step as rerun, so a resumed run paid for the plain review again and a skeptic could run on stale material; it now follows the same carry rule as every step. The job runner records every step in `analysis_run_stage`, whose stage ids are the eleven pipeline steps, so the first plain review recorded against the real database would have failed its foreign key; `api/schema/006_plain_review_stage.sql` adds it. The amendment route read runs from memory only; it now reads the store, so a finished analysis can be amended after a restart. Both real-database checks pass (`verify_schema.sh`, `verify_store.sh`), and so do all ten checks of `tools/check.py`.

### D112. The $4 refusal is removed from the demo server too

**Project lead, November 18, 2026**, on learning that `api/server.py` refused any measure quoted over $4 (`MAX_CENTS = 400`, added November 17, 2026 with no decision behind it), the project lead judged it an outdated rule and directed that it be removed. They noted that cost parameters are set from estimates, which likely need to be revisited given new features.

**What changed.** `MAX_CENTS` is gone from `api/server.py`, its health reply and `tests/store_db_check.py`. D111 had already removed its use from `api/web.py`. No server in the repository now refuses or stops a run for cost (D83, D100).

**Where the estimate stands, for the revisit the project lead named.** The quote already counts the new plain review (step PR) and the skeptic's repeat sample. On GRANITE it now quotes $7.30, 67 percent of it assumed: almost all of the assumed part is P08 and P10 quoted as though every finding were critical and every finding claimed an absence, the upper bound D99 described. The real GRANITE run cost $1.94 (D100). Not in any quote yet: amendments drafted on request (one call each, D108) and the background second register (D105, not built).

**What it changes, in which files.** `api/server.py`, `tests/store_db_check.py`.

### D113. The demo is finished and frozen; all work is version 1

**Project lead, November 18, 2026**: the project lead raised a concern that work was crossing over into editing the demo when the focus should be the first version of the actual software. They directed that work on the demo be kept clearly separate and that effort go to version 1, then version 2. They stated that development of the demo is finished: it was evaluated only to confirm all its features were present, nothing in it is to change, and it is to remain exactly as published the previous day. What is being changed is version 1 of the software.

**What was checked first.** `demo/` and `public-site/` were unchanged since S. 5653 was published (commit 696aed3), and the public repository's last commit is that publish (2576c0d). The demo-parity work (D107) only read the demo. The confusion had one source: `api/server.py`, version 1 code whose own description called it "the demo server", which is where D112 removed the $4 refusal. The published demo was never touched by D104 to D112.

**What changed.**

1. `api/server.py` is retired. `api/web.py` replaced it in D104 and nothing else used it. The docs check records it as superseded by `api/web.py`.
2. `CLAUDE.md` says the demo is finished and frozen, and that all work goes into version 1.
3. A new check, `tools/check_demo_frozen.py`, the eleventh in `tools/check.py`, fails if `demo/` or `public-site/` differ in any way, committed or not, from their published state. It holds the two git tree hashes of that state. They change only on an explicit request from the project lead, recorded here.

**What it changes, in which files.** Removed: `api/server.py`. New: `tools/check_demo_frozen.py`. Changed: `api/web.py` (an unused import), `api/README.md`, `docs/live-analysis-plan.md`, `tests/test_docs.py`, `tools/check.py`, `CLAUDE.md`.

### D114. Specific inquiry researches on the web, and the result carries what the app was waiting for (M1 substep 6.8)

**Not a project lead decision.** Built November 18, 2026, after the project lead approved building every item that was waiting on a roadmap step (the project lead said that everything needed in milestone two should be built).

P08 is the only step given tools: server-side web search and web fetch, 5 of each per call (`pipeline.RESEARCH_TOOLS`), with the API's dynamic filtering off so pages are read in full. Every search and fetched page is recorded with the unit's result and checkpoint. Searches are priced per call at `credits.WEB_SEARCH_USD_PER_SEARCH` ($10 per 1,000, source quoted). Each answer is an `inquiry_answer` claim: gate 3 requires a researched fact to name a page fetched in that call with a passage found on it word for word; gate 6 refuses a statement of law from anything but an official law site (`gates.OFFICIAL_LAW_HOSTS`); gates 7 and 8 therefore withhold every P08 statement of law until a checker and a current record exist. An answer that fails is listed as still open with the reason. The result now carries P06's `who_gains`, each finding's pattern family, the inquiry on researched findings and `checks_applied`; the app shows them.

**Choices made conservatively, for the project lead.** Web fetch added beside search (no fee; pages cost input tokens). Limits of 5 searches and 5 fetches per critical finding. Pages not truncated. Facts, not only law, must be fetched and quoted. A failed answer is listed as open, not shown with a warning. P08 statements of law withheld until a gate 7 checker exists, which would be a new model call. P01's `skipped` list is reported, not followed. `who_gains` shown in P06's own words.

### D115. A bill is analyzed from a link or a number (M2 steps 2 to 4)

**Not a project lead decision.** Built November 18, 2026, under the same approval as D114.

`POST /analyses` takes `url` (congress.gov or govinfo.gov) or `bill` ("S. 5653"). `api/identify.py` resolves either to a canonical identifier and text version (`119-s-5653-is`) confirmed through the Congress.gov API, current Congress unless given; anything it cannot confirm is refused with a reason (422), never guessed. `api/fetch_text.py` takes GovInfo's bill XML, then Congress.gov's, then plain text, stores each file once by hash with its provenance in the object store, and reuses a stored version. `api/bill_xml.py` converts the XML; on S. 5653 it matches GPO's own text word for word. The run's first event is `source`; the result records it with `public: true`. Two intake defects found on S. 5653 are fixed: a table of contents opened a second copy of every section, and a label alone on its line was filed under the wrong paragraph.

**For the project lead to act on.** The project's Congress.gov key file is empty, so the public `DEMO_KEY` is used, at about ten requests an hour; set `CONGRESS_GOV_KEY` or `.lrt-congress-gov-key` (api.congress.gov/sign-up). The GovInfo fallback worked live on S. 5653; the Congress.gov path has been tested only with stand-ins. **Choices made conservatively.** If Congress.gov is down the bill is confirmed from GovInfo; if both are down, 503. A bare number means the newest dated version. A stored version is reused. No length cap on a fetched text; a bill longer than the model's context fails at the first whole-measure step, as pasted text would.

### D116. Claims of absence are searched against a local copy of the Code and the CFR (M1 substep 6.10)

**Not a project lead decision.** Built November 18, 2026, under the same approval.

`tools/build_corpus.py` builds `corpus/current-law.sqlite` (git-ignored, 1.27 GB, 287,025 sections; four and a half minutes from nothing) from the Code's official XML at release point 119-142 and the eCFR API dated 2026-11-17; `docs/current-law-corpus.md` says how to rebuild it. `api/current_law.py` runs P10 per claim: a frame call, a four-tier keyword search, P10 pointing at numbered lines of the stored text (the tool quotes, so quotes are verbatim by construction), and a separate check call that does not see P10's verdict. Each search is recorded with its terms, sources, versions and date. Claims with nothing found stand with a note limited to what was searched; partly covered claims are rewritten; fully covered claims are dropped with the provision named. Gate 9 requires a settled record with search terms and finds each quoted passage word for word in its stored source. Without a corpus nothing changes from D94 and D95. A defect fixed: P10 skipped findings that used D95's `absence: beyond_this_measure` field.

**Choices made conservatively.** Three calls per claim, the third a check modelled on pass 5's second check. "Nothing found" is not double checked, but its candidates are recorded. The reader's note comes from a fixed template. **Not built.** Statutes at Large, the rule library and semantic search, inquiry and bigger-picture claims, re-searching when the corpus moves, and 6.10.7.

### D117. The second register is written in the background, and the example library is built (D105)

**Not a project lead decision.** It builds D105, November 18, 2026.

When a run is done, P11 runs once more for the other register as a `second_register` job at priority 0, from the same findings and `substance`, retried like an analysis. The stored result then carries both registers, and a finding held in either is held in both. An analysis enters the library (`library_entry`, `api/library.py`, `api/schema/007_library.sql`) only when both registers exist: text from congress.gov or govinfo.gov automatically, an upload only with consent (`library_consent`, or `POST /analyses/{id}/library`). Entries are permanent, enforced by triggers, and are read by an entry id that is not the run id, which keeps run ids private until accounts exist. The library shows output only, without the price, and holds conflicts of interest back for review (README "Before anything is made public", item 3; M2 step 10). The app gains `/library`, consent controls and the register switch. A defect fixed: a finding P11 held was marked held and shown anyway.

**Choices made conservatively.** Conflicts hidden in the library until the review queue exists. Price hidden in the library. One entry per text, index and pipeline. Consent can be withdrawn only before entry. The second register's call is not in the quote yet.

### D118. Merging D114 to D117

Built in four worktrees and merged on `integrate-v1`. Where they met: gate checks now receive both kinds of stored authority, pages read by the research (D114) and provisions quoted by the absence search (D116), each `{sha256: text}`. A bill fetched by link or number (D115) passes its source into the store and enters the library without consent (D117); pasted text enters only with consent, even when it is word for word the official text. The same text is one analysis however it arrived: the key is the normalized text's hash with the index, pipeline and kind, reused when the run was started in the requested register or has its second register in it. A fetch that finds an earlier paste makes that run official and gives it the citation. A race in the library work was fixed: a run's origin and consent are recorded before its thread starts. All eleven checks, `verify_schema.sh` and `verify_store.sh` (36 tests) pass.

### D119. Conflicts of interest are shown in the library, names and all (D80 applies)

**Project lead, November 18, 2026**, on reading that the library hid conflicts of interest until a review queue for findings naming people is built, the project lead asked whether they had not already made a decision on this.

They had. D80, November 17, 2026: the project lead directed that conflicts of interest depend on how they are framed, and that the tool be precise about names. That overruled Claude's advice to report conflicts at the level of roles, and the published demo shows named conflicts on that ruling. The library work (D117) hid the whole conflicts part instead, citing roadmap M2 step 10's review queue and README "Before anything is made public" item 3. Neither supports it: the queue does not exist, so "held for review" became "never shown", which D80 rules out, and README item 3 is about making the private repository public, not about what the tool shows.

**What changed.** `api/library.py` holds no part back (`HELD_FOR_REVIEW` is empty; the mechanism stays so a part can be held later by the lead's decision). Conflicts appear in the library with the people they name and the documented ties that connect them to the decisions the bill gives them, as D80 rules. `tests/test_library.py` now holds that they are shown. `docs/spec-live-analysis.md` section 10 says so. Roadmap M2 step 10, the review queue, is unchanged and still to be built; it is not a reason to hide what D80 says to show.

**What it changes, in which files.** `api/library.py`, `tests/test_library.py`, `docs/spec-live-analysis.md`.

### D120. Keys: Claude saves the keys the project lead gives, and none is ever published (rewrites D81)

**Project lead, November 18, 2026**: the project lead directed that the rule in D81 be rewritten and the key saved, provided the key is never published on GitHub. Said after Claude reported that the api.data.gov key they gave on November 17 had never been saved, because D81 said Claude never reads, prints or types a key, so the fetcher had been falling back to the public `DEMO_KEY`.

**The rule now.** A key is given by the project lead. Claude saves it into its own untracked key file at the repository root (`.lrt-api-key`, `.lrt-api-data-gov-key`, `.lrt-congress-gov-key`, `.lrt-senate-lda-key`), and it is never committed to GitHub or published anywhere. Git ignores all four files and the tests hold that. What D81 got right stays: a key is read at the moment of use and is not passed through arguments, logs or reports. What changes is that Claude may handle a key the lead hands over.

**Done the same day.** The api.data.gov key the project lead fetched again is saved in `.lrt-api-data-gov-key` (git ignores it). It works: GovInfo accepts it, and Congress.gov accepts it with the fetcher's User-Agent (Congress.gov's firewall answers Python's default User-Agent with error 1010). `S. 5653` now resolves through the Congress.gov API and its official text is fetched in full (403,956 characters, Introduced in Senate) instead of through the `DEMO_KEY` fallback.

**What it changes, in which files.** `api/keys.py` (the rule in its header), `tests/test_keys.py` (the test pins the new wording), `infra/README.md`.

### D121. Conflicts of interest are their own step, research the web, and draw the connection

**Project lead, November 18, 2026.** Names are in and precision is the requirement (D80: the project lead's direction to be precise about names). On allegations, the project lead noted that suggesting something could plausibly be a conflict of interest is, to a certain extent, an allegation, so the tool does not directly accuse anyone of wrongdoing but does draw a connection. On what to look for, they directed that the tool state any widely documented tie between that person and anyone the measure affects, or any industries the person may be associated with. The test the lead set: reading the Epstein Files Transparency Act, the tool should find that Todd Blanche and Pam Bondi had previously existing ties with Trump, and that Trump had previously existing ties with Epstein. Asked why the conflicts step ran without web search, and told it was because the pipeline gave search only to P08 (and Claude's D114 brief kept it that way, with a test that forbade any other step from searching, although roadmap substep 6.6 requires "current, dated, sourced facts"), the lead directed that the conflicts step be built with web search.

**What changed.** Step `PC` takes the conflicts half out of P06, which now does only the loophole and failure review. `PC` runs after classification beside the finding steps, with web search and web fetch at 20 of each per call. `api/prompts/PC.txt` works in the lead's order: who the measure affects; who decides and who holds each office now, searched and dated; each holder's documented ties (personal and family, former employers, firms and clients, industry associations, financial holdings, donors and backers, who appointed and can remove them, and any other documented tie); the appointment chain, reporting a two-link chain when each link is documented; and each connection stated plainly, without softening, never saying a person acted on a conflict unless a source documents it. Office and institution levels stay. Each conflict is a claim of kind `conflict`: gate 3 holds the office holder and every link to a page fetched in that call, with the passage found on it word for word; a tie the measure itself establishes points at its sentences. A conflict that fails is not shown and is recorded in `conflicts_withheld` with the reasons. Gate 3 now holds every researched claim, P08's included, to its own call's pages. The quote prices `PC` at its search limit (about $0.50 quoted per bill, more on long bills, before the tokens of fetched pages, which no quote yet counts). A stub test of an EFTA-like case reports the Blanche to Trump to Epstein chain.

**Open for the project lead.** Whether a chain whose second link fails should still show its first link (today the whole conflict is withheld); whether an undated tie should take the date the page was read (today it is withheld); whether conflicts should pass the skeptic and the writing step; whether the quote should count fetched pages; whether "who holds each office" should be a visible part.

**Files.** New: `api/prompts/PC.txt`, `api/schema/008_conflicts_stage.sql`, `tests/test_conflicts.py` (38). Changed: `api/pipeline.py`, `api/analyse.py`, `api/gates.py`, `api/analysis_schema.py`, `api/library.py`, `api/credits.py`, `api/prompts/P01.txt`, `P06.txt`, `P08.txt`, the app's result model, view model, conflicts views and live phase, `tests/test_research.py`, `tests/test_durable.py`, `tests/store_db_check.py`, `api/README.md`, `docs/spec-live-analysis.md`, `docs/demo-parity.md`, `docs/analysis-pipeline.md`.

### D122. Conflicts show every link with how well it is supported, in careful language

**Project lead, November 18, 2026**, on two rules D121 had added, the project lead decided that chains are not all or nothing, and directed that the tool share what is worth a look in language that is clear but couched. They ruled that a tie with no date on the source page is acceptable, marked with a small flag or parenthetical saying the date is unknown. They added that an unsourced link may also be worth a look, and that even a sourced claim is not thereby established as fact, so careful language is what matters.

**What changed.**

1. **Nothing in a conflict is hidden for want of a source.** `analyse.label_conflicts` labels the office holder and every link: `sourced` (a page this call read carries the passage), `in_the_measure` (the measure's own sentences establish it) or `unconfirmed`. A cited source that does not hold up, a page never read or a passage not on it, is taken off rather than shown, and the link it was meant to support is shown as unconfirmed. Each conflict carries an overall `support`: sourced, partly or unconfirmed. Only a conflict that names no one is refused, since there is nothing to show.
2. **A chain is not all or nothing.** Every link is shown, each with its own label.
3. **An undated tie is shown with "date unknown".**
4. **Careful language, for sourced links too.** `api/prompts/PC.txt` now asks the step to attribute what a source says ("according to", "reported by"), to say a connection is worth a look rather than that wrongdoing occurred, to report a tie it knows of but cannot source with an empty source list and further couching, and to report partial chains. The labels read "reported in the source shown", "stated in the measure itself", and "not confirmed by a source the tool read; worth checking". The app shows the overall label beside the claim and each link's date, label and sources.

**What it changes, in which files.** `api/analyse.py`, `api/prompts/PC.txt`, `tests/test_conflicts.py` (the three tests that required hiding now require labelling; a new partial-chain and undated-tie test), the app's `result/model.ts`, `result/vm.ts`, `result/measure/Panes.tsx` and `result/model.test.ts`.

### D123. Local data lives in the main checkout's var/, and worktrees are never removed with --force

**Project lead, November 19, 2026**, on learning that the current-law corpus was gone, the project lead asked what led to the deletion and how much more had been deleted carelessly. Then, asked whether to move shared data to a shared place and rebuild, they approved doing so.

**What happened.** After merging each agent's branch, Claude removed its git worktree (a second working folder of the repository) with `git worktree remove --force`, which deletes untracked and ignored files without asking, and did not look inside first. Eight worktrees were removed that way on November 18. Two things were lost, both rebuildable: the current-law corpus (`corpus/`, about 2.1 GB, D116), built inside its worktree; and the fetcher's stored bill files and retrieval records (D115), written inside its worktree. Every committed change was on its branch and merged, so no work was lost; the shared `var/` (the Python environment, database backups, the object store) was linked, not copied, and is intact. Untracked scratch files an agent made and did not report cannot be listed now.

**What changed.**

1. `infra/paths.py` finds the main checkout from any worktree (reading `.git`, no subprocess) and `shared_var()` returns a path under its `var/`. The corpus (`var/corpus/current-law.sqlite`, with downloads in `var/corpus/downloads/`), the object store (`var/objects`) and the fetch records (`var/sources`) all default there. `LRT_CORPUS`, `LRT_OBJECT_DIR` and `LRT_SOURCE_DIR` still override. `tests/test_paths.py` holds it.
2. `CLAUDE.md`, repository rule 8: never remove a worktree with `--force`; list what it holds that git does not track, move what matters, then remove it.
3. The corpus is rebuilt in the shared place.

**What it changes, in which files.** New: `infra/paths.py`, `tests/test_paths.py`. Changed: `infra/object_store.py`, `api/fetch_text.py`, `api/current_law.py`, `tools/build_corpus.py`, `docs/current-law-corpus.md`, `CLAUDE.md`.

### D124. The first real run of version 1, what it found, and the three things fixed from it

**Project lead, November 19, 2026**: The project lead approved running the Epstein Files Transparency Act, then asked that all of this be run and built to completion.

**The run.** H.R. 4405, 5,003 characters, every step against the real model with web search, the plain review, the stricter skeptic and the current-law corpus loaded. 41 model calls, 589 seconds, **$4.29**. Kept as `evaluation-set/live-runs/efta-20261119.json`. (A first attempt stopped on its first call because the Anthropic sign-in had expired; nothing was spent, and the project lead signed in again.)

**What worked.**
- **Conflicts of interest passed the project lead's test in substance.** Six were shown and none withheld. Todd Blanche, Attorney General, decides what Epstein records to release and was President Trump's personal defense lawyer; Trump is named in the records (Time, December 23, 2025). Trump can fire the Attorney General, and Blanche became acting Attorney General on April 2, 2026 after Trump fired Pam Bondi, reportedly over her handling of the Epstein files. Blanche reportedly has a personal relationship with Ghislaine Maxwell's lawyer. And the Justice Department decides what to withhold in its own records. Each link is labelled (D122): the Blanche to Trump lawyer link came back unconfirmed, because the passage cited from a page that was read was not found on it word for word.
- Research made 6 searches and read 16 pages; 8 of 20 answers were shown with sources. The current-law step correctly ran zero times: no finding said that no law anywhere supplies something.

**What went wrong, and what was done.**
1. **The skeptic challenged nothing.** It was sent all 93 findings in one call, spent its whole 16,000 token budget thinking and wrote no verdict, so 90 findings were shown. **Fixed**: the skeptic is sent findings in batches of at most 12 (`pipeline.SKEPTIC_BATCH`), each a unit (`pass-01` and on, `repeat-01` and on for the repeated sample), so no call can run out of room. Tests hold that every finding is sent and no batch exceeds the limit.
2. **The plain review overclaimed.** Its 12 findings each merged into every pipeline finding whose words they overlapped, so 77 findings said the plain review also found them. **Fixed**: a plain review finding merges into the one pipeline finding it overlaps most.
3. **The quote was nine times the cost** ($37.40 against $4.29). **Fixed** (the cost revisit the project lead asked for in D112): the estimate now reads, from the two measured runs, findings per finding call (2.84), the share of findings that are critical (0.8 percent) and that reach past the measure (0 percent), each never quoted below 5 percent (`credits.MIN_SHARE`) while the sample is small, and what a research call really costs, pages read included (`measured_cost_per_unit`). The estimate is now $3.43 for GRANITE (actual $1.94) and $6.09 for the Epstein Files Act (actual $4.29); quotes are double that (D83).

**Not fixed, and worth knowing.** The conflicts step used 2 of its 20 searches; research is thin rather than wrong. Section review on a short bill returns many overlapping findings (79 from 27 sections), which is what the batched skeptic exists to cut; a second run will show how much it does. The run has not been repeated since the fixes.

**Built in the same commit, while the run went: in the app.** "Ask for an amendment" on every finding of a finished analysis (the D108 route): the reader's optional fix, the drafted amendment with where its fix came from, or the reasons it was held; drafted amendments also join the professional Amendments tab, kept in the browser by run id; not offered in the library, whose pages hold no run id. And PDF and Word uploads read in the browser (`pdfjs-dist` and `mammoth`, pinned, loaded only when such a file is chosen), with printed line numbers and repeated page headers dropped, and plain messages for scanned or locked PDFs and old .doc files. 226 app tests. The real `lrt` database also had schema files 001 to 008 applied, so `LRT_STORE=postgres` now saves analyses.

**What it changes, in which files.** `api/pipeline.py` (batched skeptic), `api/analyse.py` (plain review merge, measured estimate), and the app's `src/result/amend.ts`, `src/result/measure/AskAmendment.tsx`, `src/screens/readFile.ts` with their tests, `app/README.md`, `docs/demo-parity.md`, `api/credits.py` (`measured_rates`, `measured_cost_per_call`, `MIN_SHARE`), `tools/record_usage.py` (cost per call), `tools/live_run.py` (passes the corpus, committed earlier), `api/measured_usage.json`, `evaluation-set/live-runs/efta-20261119.json`, tests in `test_skeptic.py`, `test_plain_review.py`, `test_durable.py`, `test_credits.py`, `test_conflicts.py`, `test_research.py`.

### D125. Thirty-two model calls at once per run, set from the account's measured rate limits

**Project lead, November 19, 2026**, asking why the Epstein Files Act run took ten minutes: The project lead asked why the steps had run one after another when they were meant to run in parallel, then asked whether the limit on calls was arbitrary, and then approved setting it to 32.

**What was true.** The steps did run in parallel waves (D93), but every call of every wave shared a pool of eight. Eight was Claude's guess on November 17, not the project lead's decision and not checked against the account. The reason for having a cap is real (a rate limit turns into retries, which cost time and money), but in the Epstein Files Act run no call was ever rate limited, so the cap only made the second wave's 31 calls, 27 of them section reviews, queue for a slot.

**What the account allows.** Two one-token calls (about a hundredth of a cent) read the limits from the response headers, the same for `claude-opus-5-5` and `claude-haiku-5-5` on the account signed in as of November 19, 2026: 13,000 requests, 10 million input tokens and 2 million output tokens a minute. One run used 41 requests and about 163,000 output tokens over ten minutes. A key used by the public server may have different limits and should be read the same way.

**What changes.** `pipeline.DEFAULT_CONCURRENCY` is 32. That lets every call of a short bill's busiest wave go out together, and leaves room for several runs at once, since output tokens a minute is the limit many simultaneous runs would reach first. `LRT_CONCURRENCY` still overrides it. `docs/analysis-pipeline.md` also lost a stale line saying a per-analysis budget stops a run, which D83 and D100 had ruled out.

**Not yet measured.** How much time this saves on a real run. The estimate for the Epstein Files Act is that its second wave falls from about two to three minutes to about the length of its slowest call, roughly 95 seconds.

**What it changes, in which files.** `api/pipeline.py`, `docs/analysis-pipeline.md`, this entry.

### D126. The methodology page comes back, with the sources listed on a page of their own

**Project lead, November 19, 2026**: The project lead asked that the roadmap record a plan to revive the methodology page. That page should be very precise and specific about quantitative figures such as the number of sources, and the actual sources should be listed by name and reference URL as a citation list on a separate page. This does not need to be done now, but it should be part of the roadmap.

**What changes.** `docs/roadmap.md` M2 gains step 13: a methodology page with exact counts, read from the built index and corpus so they cannot drift, and a separate citation page listing every source by name and reference URL, generated from the index's source records. The demo's Knowledge base page (its Method and Source index tabs) is the starting point. Not scheduled; nothing is built.

**Also corrected in the roadmap.** M6 step 1 still said to "Confirm the per-analysis budget stops a run that exceeds it", which D83 and D100 ruled out (the same stale wording D125 removed from `docs/analysis-pipeline.md`). It now says no run is stopped for cost and the test confirms the estimate stays above actual cost.

### D127. Statements of law are checked against the official text, and findings get the facts they need

**Project lead, November 19, 2026**, reading two findings from the first real run (D124). On a section review finding about Epstein's detention, the project lead asked whether it was too generalized. On one that said 18 U.S.C. 2256 defines "child pornography" and not "child sexual abuse material", "as best known without checking the current code", the project lead asked whether it had passed the gate even though it could not be checked. Then the project lead directed that statements of law and facts in section review be addressed.

**What was wrong.** The 2256 finding was right (the corpus's copy of 2256(8) defines "child pornography", and the other phrase is not in the section), but nothing checked it. Gates 6 to 8 read only the statements of law a step declares in `law_statements`, and section review wrote this one into its prose, so it went around them, which broke M1's bar that no result contains a statement of law without a supporting passage. The corpus that settles it was loaded for the run and used only for claims of absence. Separately, every statement of law in a research answer was withheld, because gate 7's separate checker had never been built. And the detention finding hedged ("Epstein may have been held more than once") because section review reads one section and may not state a fact about the world without a source, so it had no way to say what was true: he was held in 2008 and 2009 in a Florida county jail on a state charge and in 2019 in federal custody in New York.

**What runs now.**
1. **A new step, PL, "Statements of law"** (`api/law_check.py`, prompts `PL.txt` and `PL_check.txt`, stage row `api/schema/009_law_check_stage.sql`). It runs after the skeptic and specific inquiry, beside the current law check, and the writing step waits for it. A finding goes to it by form: it lists the laws it relies on in the new `outside_law` field (section review and adversarial review are asked for it), or its words cite the U.S. Code or the CFR, or it says it did not check. Each cited section is looked up in the corpus, nothing searched and nothing recalled. A judge is shown those sections with numbered lines, states each statement of outside law as the text has it (corrected or unhedged, never stronger), points at the lines, and rewrites the finding's substance to carry them; the tool takes the law's words from its own copy. A separate call, shown only each statement and its passage, gives gate 7's verdict. Each statement then goes into gates 6, 7 and 8 with its citation, the stored section's hash, the passage, the corpus record (`corpus:18 U.S.C. 2256`, current) and the writer and checker. The writing step is given the rewrite. A finding that depends on a statement about a law the corpus does not hold carries it with no passage, so gate 6 withholds it; an unchecked statement it stands without is taken out. A finding the checked law shows to be wrong, confirmed by the checker, is dropped and recorded in `shown_wrong_by_law` with the passage.
2. **Research answers that state the law get the separate check.** PL sends each to the checker alone, and when its passage is also in the corpus's copy of the cited section, the answer carries that record, which gate 8 needs.
3. **Facts a finding needs** (`api/facts.py`, prompt `P08_facts.txt`). Section review and adversarial review may list, in `facts_needed`, the facts about the world a finding depends on, as questions, and write the finding without guessing. After the skeptic, specific inquiry researches them in batches of four findings a call (`facts.FACT_BATCH`), with its usual tools and rules. Facts that already pass gate 3 go to the writing step with their finding, whose prompt now says to use them to make a general finding specific and to add nothing else. The finding carries the same facts as claims about the world, so gate 3 checks them again on the finished result, and each is shown under the finding with its source; one that fails is listed as open with the reason. The second register is written from the same facts.

**Choices Claude made, listed for the project lead.** Four findings to a fact research call. The quote assumes, until a run measures them, that a quarter of findings state outside law (two calls each) and three in ten ask for facts (`law_check.ASSUMED_SHARE`, `facts.ASSUMED_SHARE`), on the high side as D83 asks. A finding that rests on an unchecked statement of law is withheld rather than shown with a label: that is the existing gate rule (M1 "Done when"), applied to prose as well.

**Not covered yet.** Laws the corpus does not hold: the Statutes at Large, a public law cited by number, a court decision, an Act named without a citation. A statement about one is unchecked. Interaction and interpretation (P05) still works without the text of the laws a measure amends; giving it that text from the corpus is the obvious next use of the lookup. None of this has run against the real model.

**What it changes, in which files.** New: `api/law_check.py`, `api/facts.py`, `api/prompts/PL.txt`, `api/prompts/PL_check.txt`, `api/prompts/P08_facts.txt`, `api/schema/009_law_check_stage.sql`, `tests/test_law_check.py` (27 tests), `tests/test_facts.py` (12 tests). Changed: `api/pipeline.py` (the step, its dependencies, P08's fact units, the carry), `api/analyse.py` (attaching both, the result's `law_check` and `shown_wrong_by_law`, the quote), `api/library.py` (facts for the second register), `api/prompts/P04.txt`, `P06.txt` and `P11.txt`, `tests/test_carry_forward.py` (its stub finding cites a law, so every step runs), `tests/store_db_check.py` (PL among the stages a stored run records), `app/src/live/phase.ts` (the live screen says it is checking current law while PL runs, rather than "reading the measure as a whole"), `api/README.md`, `docs/analysis-pipeline.md`, `docs/spec-live-analysis.md`, `docs/roadmap.md` (M1 step 8, and "Where things stand", which still said no code had been written).

### D128. What each stakeholder wants is written as a suggestion

**Project lead, November 19, 2026**, before the next test run: The project lead asked for a change in how definitively the stakeholder section describes who is affected. It was written in a very definitive, matter of fact way when it should be more suggestive, as discussed earlier.

**What was wrong.** On the first real run (D124), every stakeholder's `want` was stated as a fact: "Survivors want the Justice Department to hide their names and medical files", "The President's office wants to keep its power to set the rules for marking Epstein records secret", "This judge wants to apply the Epstein law's words". None of it came from anything those roles said: P09 has no research tools, and the want is inferred from the measure. The app already tells the reader so ("What each one wants is a suggestion, not something they have said"), and the roadmap marks inferred interests as suggestions (substep 6.6, and D80's framing), but the prompt only asked for "what that role wants", and the text contradicted the label above it. P09's stakeholders reach the reader without passing through the writing step, so the prompt is where the wording is set.

**What changes.** `api/prompts/P09.txt` asks for what each role "would likely want", written as a suggestion and never as a fact, with the wording to use ("would likely want", "may want", "could push for", "may worry that", and for a reader of the law "would likely read" or "may focus on"), what not to do (state a want as settled, present it as a position the role has taken, or put words in its mouth with "says", "demands", "insists" or "has called for"), and two before and after examples from the run. It still asks for wants specific to the measure: what in the text the role would likely care about and which way it would likely lean. A test holds the rule in the prompt (`tests/test_pipeline.py`).

**Not done.** Nothing checks the wording after the model writes it; the next real run will show whether the prompt is enough. A stakeholder position the tool could source (a statement the role actually made, as the demo's hand-run examples had) would be stated as said, with the source; P09 cannot search, so it has none.

### D129. Who may care is a suggestion; who has said so is named, with the source. A rule for the whole tool

**Project lead, November 19, 2026**, following D128: The project lead gave this tool output as an example of wording that is too definitive: "Journalists and open-government groups want as many Epstein records out as possible. They want the names of powerful people left showing. They want a reason given for all that is held back." For many pieces of legislation there may be no public information about how people are actually reacting, so the tool should suggest who may care, and where people definitely care and there are sources for it, they should be named. The project lead directed that this be a general rule for the tool.

**The rule, for every step.** `api/prompts/_rules.txt`, which every step but the plain review is sent and the writing step follows, now says: how people react is a suggestion unless a source shows it. What a person, group, office, company or industry wants, thinks, fears or will do, inferred from the measure, is written as who may care and what they would likely want, never "they want" or "they will", never presented as a position taken, and never with words put in their mouth. Where a source the step read shows that a named person or group actually said or did something about the measure, they are named, it is stated as theirs, and the source is carried. The two are never mixed. A test holds that every step's prompt carries it.

**Stakeholders can now find what was actually said.** P09 had no way to know what anyone said, so every want was inferred, and the app's "documented positions with sources" list, kept from the demo, was always empty in version 1. P09 now has web search and web fetch, eight of each per call (`pipeline.STAKEHOLDER_SEARCHES_PER_CALL`, Claude's choice, listed for the project lead), and returns, beside each role's suggested want, a `stated` list: the named group or person, what they said or did, the date, and the pages that show it with the passage. Each is a claim about the world (`analyse.stakeholder_claims`) held by gate 3 to a page P09 fetched in that call, with the passage found there word for word. What passes is shown under the role as theirs, with its sources (`analyse.shown_stakeholders`); what fails is left out and recorded in `stakeholder_positions_withheld` with its gates. The live screen is sent stakeholders when P09 finishes, before the gates, so that part never carries a stated position. In the app, a role with a stated position is listed among the documented positions with its sources, and one without stays among "others with something at stake", whose heading already says each interest is a suggestion.

**Cost.** P09 becomes a research call. The quote prices it at its search limit until a run measures it, as it did P08 and PC.

**Not done.** Nothing checks the wording of an inferred want after the model writes it; the next real run will show whether the rule is followed. Findings' "who is in a position to use this" line (P06's `who_gains`) is by role and is covered by the same house rule.

**What it changes, in which files.** `api/prompts/_rules.txt`, `api/prompts/P09.txt`, `api/pipeline.py` (P09's tools), `api/analyse.py` (stated positions as claims, the gated stakeholders part, the live part without them), `app/src/result/model.ts` and `vm.ts` (stated positions and their sources), tests in `tests/test_stakeholders.py` (new, 11), `tests/test_research.py` (three steps search now), `app/src/result/model.test.ts` and `vm.test.ts`, `api/README.md`, `docs/spec-live-analysis.md`.

### D130. Interaction reads the law it touches, every claim of absence is searched, the Statutes at Large are in the corpus, and the wait has an estimate

**Project lead, November 19, 2026**, choosing to keep building before the next paid run: The project lead said there was no need to run up bills with a lot of testing when more could be built and tested together later, then approved building the three remaining M1 pieces that change what an analysis produces.

**1. Interaction and interpretation (P05) was thrown away on every run, and now returns findings with the law in front of it.** Its prompt asked for `readings` and `interactions`; the pipeline reads only `findings`, and nothing else read those two keys, so on the Epstein Files Act its 94 seconds and roughly $0.30 reached no skeptic, no gate and no reader. Found while planning this work. P05 now returns findings in the shape of the other finding steps (pointing at numbered sentences, with `outside_law`, `facts_needed` and `absence`), and is given a CURRENT LAW block: the official text of the sections the measure amends (from classification's `amends`) and cites, from the corpus, up to fifteen sections and 60,000 characters, with the ones left out and the ones not available named (`law_check.current_law_block`). Its statements about those laws go through the check of statements of law (D127) like any other finding's.

**2. Every claim of absence is searched, not only findings' (substep 6.10.1, 6.10.6).** A research answer that says no law anywhere supplies something, and a bigger-picture row marked partly or untouched, now go to P10 (`current_law.other_absence_claims`); each coverage record names the kind of claim it checked. An answer current law covers is not shown and its finding's research says so; a partly covered one is rewritten. A row's reach is set by the result: covered in full becomes "reached", naming the provision; partly covered becomes "partly", rewritten; nothing found keeps its reach with the bounded note saying what was searched; a search that did not settle withholds the row, recorded in `bigger_picture_withheld`. Before this a row marked untouched was shown unchecked. The live screen used to be sent the bigger picture when P10 finished, before any of this was applied; it is now sent after the checks (`analyse.shown_bigger_picture`), and each row shows its `checked` note in the app.

**3. The Statutes at Large are in the corpus.** Volumes 70 to 138 (1956 to 2024) and the public laws of the 119th Congress, which have no volume yet, from GovInfo's bulk data: 223,694 sections, each public law section by section, cited "Pub. L. 118-2, sec. 3" (with the division where an omnibus law restarts its numbering), named "as enacted" because a later law may have changed a section. `tools/build_corpus.py --add-statutes` adds them to the existing corpus without touching the Code or the CFR. The absence search reaches them, and coverage records stop listing them as not searched once they are there. The check of statements of law reads public law citations ("Public Law 116-283", "Pub. L. 116-283, sec. 6305", "section 6305 of Public Law 116-283"); a whole public law cited with no section is named as such and stays unchecked.

**4. The wait has an estimate (M1 step 10).** `api/timing.py` estimates the run's length from each step's measured seconds per call (the longest measured average), the rounds of the 32-call pool each step needs, and the dependency graph; a step no run has measured is given a stated default (60 seconds, or 120 for a research step). It is sent with the text in the `intake` event and kept in the result, and the live screen counts down: "About 9 minutes left", "About a minute left", then "Taking a little longer than usual". For the Epstein Files Act it estimates about 9 minutes.

**Not done.** None of this has run against the real model. Statutes before 1957 (volumes 1 to 69) are downloaded and give nothing, because those laws are cited by chapter and page rather than public law number, which the parser does not read yet. The statements a P05 finding makes about a law the corpus lacks are unchecked, as for every step. A few sections in the oldest volumes of the Statutes at Large share a citation with another and keep only the first.

**What it changes, in which files.** New: `api/timing.py`, `tests/test_d130.py`, `tests/data/current-law/stat-137-sample.xml` (Public Law 118-2, cut whole from volume 137). Changed: `api/prompts/P05.txt` (rewritten), `api/pipeline.py` (P05's data and pointing, the absence carry), `api/law_check.py` (the CURRENT LAW block, public law citations), `api/current_law.py` (answers and rows as claims of absence, the Statutes as a source), `api/analyse.py` (attaching both, the gated bigger picture, the estimate), `tools/build_corpus.py` (the Statutes parser and `--add-statutes`), the app's live reducer and screen and the bigger-picture table, tests in `test_law_check.py`, `test_coverage_search.py`, `test_anchoring.py` and the app, `tests/data/current-law/manifest.json`, `api/README.md`, `docs/current-law-corpus.md`, `docs/spec-live-analysis.md`, `docs/roadmap.md`.

### D131. What the second real run found: writing in batches, room to finish, no step waiting on another it does not need, and a live screen that keeps moving

**The run.** November 19, 2026, the Epstein Files Transparency Act again, the same 5,003 characters, through the web server and the app with the live screen, which the project lead watched in the side panel. 557 seconds (9.3 minutes; estimate 523) and **$8.07** (estimate $9.87). 70 findings shown (48 section review, 12 adversarial review, 10 interaction and interpretation, which reached a reader for the first time, D130), 35 set aside by the skeptic, whose repeated sample agreed 20 of 24 times. Five conflicts of interest, better sourced than the first run's. Statements of law: 5 findings checked, 4 rewritten, 3 of 4 statements confirmed. Research: 13 searches, 25 pages read. Kept as `evaluation-set/live-runs/efta-20261119-run2.json`.

**Project lead, watching it**: The project lead observed that nothing had appeared so far, that the wave across the progress bar had stopped moving, and that the screen was not visually engaging, and asked what had happened to the way items used to fill in automatically. Then, on the five problems Claude listed from the run, the project lead directed that all five be fixed.

**What it found, and what was done.**
1. **No finding had any text.** The writing step (P11) was sent all 70 findings in one call, spent its whole 16,000 token allowance thinking, and wrote nothing, so every finding showed a title and no explanation: the skeptic's failure on the first run (D124), one step later. **Fixed**: the writing step is sent at most ten findings a call (`pipeline.WRITING_BATCH`, units `write-01` and on), the calls run together, and the library's second register is written the same way.
2. **"Who is affected" and the bigger picture were empty.** The stakeholder step, searching the web since D129, ran out of room at 17,605 tokens, mid-research. **Fixed**: a reply may now use 32,000 tokens, and 64,000 when it searches the web (`anthropic_model.MAX_TOKENS`, `MAX_TOKENS_RESEARCH`); both models were checked to accept them. A limit costs nothing unless it is used.
3. **Two and a quarter minutes lost waiting.** The runner went a wave at a time, and within a wave sent every step's first unit before any step's others, to fill the prompt cache. Research's first batch of facts returned at 4:13 and its other four waited until 6:29, behind the stakeholder call. **Fixed**: the runner no longer has waves. Each step starts when the steps it depends on finish, sends its first unit alone, and releases its others the moment that unit returns.
4. **Stakeholders waited for the skeptic for no reason.** P09 reads the measure and nothing a finding step wrote. **Fixed**: it starts after classification, beside the finding steps, so "Who is affected" fills while sections are still being read and the step is off the slowest path. The current law check still waits for its bigger-picture rows.
5. **The live screen went still for minutes.** The countdown froze, because it read the run's clock, which moves only when an event arrives, and research sends none for minutes. The bar's sweep belongs to the skeptic, so after it nothing moved, and the line above it never changed. **Fixed**: the countdown ticks from the browser's clock; the research stretch has its own motion, a light moving back and forth along the bar; and its line reads "Researching the findings and checking them against the law" with each running step's progress ("Researching 2 of 5 · Checking statements of law 1 of 4"). With item 4, "Who is affected" also arrives early.

**What it should save.** Items 3 and 4 together take roughly three to four minutes off this bill, bringing it to about five or six. Not measured until the next run. The time estimate (D130) reads measured step times, and this run's per-call times were not recorded, because the web server does not keep a per-call log as `tools/live_run.py` does; that is worth adding.

**What it changes, in which files.** `api/pipeline.py` (the runner, `WRITING_BATCH`, P09's dependency), `api/anthropic_model.py` (the limits), `api/library.py` (the second register in batches), `api/analyse.py` (the quote counts writing batches), `app/src/live/phase.ts`, `StripCanvas.tsx`, `reducer.ts` and `LiveScreen.tsx`, `tests/test_d131.py` (new, 6), tests updated in `test_pipeline.py` (P09's dependency), `test_durable.py` (a resumed run need not rerun stakeholders), `test_library.py`, and the app's `phase.test.ts` and `reducer.test.ts`, `docs/analysis-pipeline.md`, `docs/spec-live-analysis.md`.

### D132. Faster: only section review holds its first call, smaller skeptic batches, and every run records its calls

**Project lead, November 19, 2026**: The project lead directed that the timing be improved before running again.

**What changes.**
1. **Only section review holds back its other calls until the first returns** (`pipeline.WARM_FIRST`). The hold exists to fill the prompt cache (D100), and it pays only when the calls share a large cached prefix: section review's is about 29,000 tokens, with a call per section. Every other step's prefix is the house rules and its own instructions, a few thousand tokens, and there the hold cost a whole call's time (30 to 60 seconds on the second real run, for the skeptic, research, the check of statements of law and the writer) to save a few cents of cache writes. Those steps now send every call at once.
2. **The skeptic is sent six findings a call, not twelve** (`pipeline.SKEPTIC_BATCH`). Its batches run together, so it takes as long as its slowest batch, and a call's time grows with what it writes. The cost is the measure sent in twice as many calls.
3. **Every result records its model calls** (`calls`, each with step, unit, seconds, cost, tokens and `at`, seconds from the start of the run), so where the time goes can be read from any run, including one started from the web app, which recorded nothing before. `tools/record_usage.py` reads a result saved from the web server, so the time estimate (D130) learns from those runs too.

**Not measured yet.** Together with D131 these should bring the Epstein Files Act from 9.3 minutes to roughly five or six; the next run's `calls` will show the real slowest path.

**What it changes, in which files.** `api/pipeline.py`, `api/anthropic_model.py` (`began` on each call), `api/analyse.py` (`calls` in the result), `api/timing.py` (the hold in the estimate), `tools/record_usage.py`, tests in `tests/test_d130.py`.

### D133. Severity has a scale, judged by what the wording could do to real people

**Project lead, November 19, 2026**, looking at the second run's summary, which showed 0 serious findings: The project lead asked whether the "may" versus "shall" finding should be considered serious, since it affects survivors' lives.

**What was wrong.** No prompt defined "critical", "significant" or "minor"; each finding step, and the skeptic, picked a level by its own sense, which ran cautious. Both findings that the Attorney General "may" withhold victims' identifying and medical information and abuse images but is never required to (`P04/sec2/c/1/1`, `P05/measure/3`) were rated significant, and the skeptic confirmed them at that level. Nothing on the run was rated critical, which also meant specific inquiry, which researches critical findings, had nothing of its own to research.

**What changes.** The house rules, which every step but the plain review is sent, define the scale. Critical, shown as serious: the wording lets something happen that could seriously harm people (their safety, privacy, health, liberty, livelihood or legal rights) or lets the measure's central promise fail, and nothing in the text prevents it; a protection for victims or the public that an official "may" give but is never required to give is critical. Significant, shown as important: it weakens how the measure works or leaves a real gap, but the harm is narrower, less likely to reach people, or limited elsewhere in the text. Minor: a drafting or clarity problem with little practical effect. Severity is judged by what the wording permits, not by whether officials will probably behave well. The skeptic is told to use the same scale when it lowers a rating. A test holds the scale in the prompts of the three finding steps and the skeptic.

**Consequences worth knowing.** More findings will be critical, so specific inquiry, which researches each critical finding, will run more often, which adds research cost and time; the quote reads the measured share of critical findings, which will rise after the next run. The skeptic can lower a rating but not raise one; whether it should be able to raise one is a question for the project lead.

**What it changes, in which files.** `api/prompts/_rules.txt`, `tests/test_pipeline.py`.

### D134. A problem that can harm people is found, rated, labelled and titled as one; the demo's lost rating guidance is back

**Project lead, November 19, 2026**, on the second run's finding that the Attorney General "may" hide survivors' identifying and medical information but never must, shown as important, labelled good to know, and titled "The bill lets the Attorney General hide parts of records but never requires it": The project lead asked whether it was really written at a 7th grade reading level and whether it was as direct as it could be, and suggested a title saying that these words make protecting survivors' identities optional. The project lead said there is a fundamental problem with this finding being flagged as good to know alongside important, when it is an extremely serious oversight, because named people could be severely harmed, and asked how to change the analysis so that a finding like this is flagged appropriately. The project lead also noted that in earlier versions the may versus shall finding was the most serious example, and asked what changed in the prompts from the first demo to cause it to be treated as so unimportant. Earlier the same turn, the project lead asked why significant findings would be withheld.

**What changed from the demo.** The demo rated this finding critical, a risk, titled "Redaction of victims' identifying information is permitted but not required." Its main prompt (`evaluation-set/runner/prompts/p2.txt`) carried rating guidance that version 1 lost when that one prompt became separate steps: (1) "TWO-SIDED MECHANISMS", deciding questions for each kind of open choice, chief among them "Is the official who holds the discretion someone the measure relies on, or someone the measure is aimed at?", with a risk only "if the open choice rests with the party the measure constrains", which is exactly the Justice Department deciding whether to protect survivors in its own records; (2) definitions of the four kinds; (3) "A PATTERN MATCH IS NOT A FINDING. Return a finding only if it changes an outcome", over the whole measure, at most 22 findings ranked against each other, where version 1 reviews each of 27 sections alone with no cap; and (4) a skeptic that asked "Is the severity right?" and could correct either way. One caveat recorded honestly: the demo's analyses were prepared in advance and reviewed, so its result was not the prompts alone. Both versions' style guides also carry this very finding as a worked example, so the model was shown the point in both.

**What changes, for every measure.**
1. **Start from who could be harmed.** Every finding step (section review, interaction, adversarial review, and the plain review's shape) reports `harm`: who could be harmed by what the wording allows and what could happen to them, in everyday words. The house rules say that decides the severity, the kind and what the title leads with. The skeptic is shown it.
2. **The demo's guidance, restored to the house rules:** "a pattern match is not a finding" (report only what changes an outcome for someone, not a limit every law of the kind shares), and "who holds an open choice decides how serious it is", with the demo's deciding questions by mechanism; a choice held by the party the measure constrains is a risk, and critical when it can be used against the people the measure protects; a tradeoff is never critical.
3. **The four kinds are defined** (from the demo, sharpened): anything that could harm people is never "good to know".
4. **The skeptic may raise a rating** (`raised`), with the same evidence rule as lowering one: it points at the sentences that show the harm is greater than rated. A finding raised to critical is then researched by specific inquiry like any critical one.
5. **The writing step writes the title**, in the reader's register, leading with the people affected and what the wording lets happen to them; the analyst's title is kept as `title_as_found`, and the library's second register has its own (`titles`). The style guide adds the rule and this finding as a failing title with its plain fix: "Officials may hide survivors' names in the Epstein files, but they do not have to."
6. **What the skeptic sets aside is kept** (`set_aside_by_skeptic`): each dropped finding's title, substance, kind, severity and harm, and the skeptic's case, reason, the measure's words it pointed at and any missing fact. The second run dropped 35 and kept only their ids, so nobody could tell whether a serious one was among them.
7. **A statement of law that overreaches is restated, not the finding withheld.** When the separate checker finds a passage supports a statement only more weakly (`more_hedged`), one more call restates it at the passage's strength and rewrites the finding to carry it, and the checker checks it again; it is shown if confirmed. A statement the law contradicts or does not address is not restated. The second run withheld one finding this way; it is the only finding the gates withheld (the other sixteen withheld items were research facts, not findings).
8. **An empty "The specifics (0)" is not shown.**

**Not done.** The demo's two-sided object (`two`: the case for keeping the wording and for closing it, which the app can show) is still not produced by any version 1 step. Section review still reviews each section alone with no cap; the restored rules ask each finding to change an outcome, and the next run will show how far that narrows the 116. None of this has run against the real model.

**What it changes, in which files.** `api/prompts/_rules.txt`, `P04.txt`, `P05.txt`, `P06.txt`, `P07.txt`, `P11.txt`, `plain_review.txt`, new `PL_restate.txt`; `api/pipeline.py` (`raised`, the skeptic's reasons, `harm` carried); `api/analyse.py` (`harm`, the set-aside record, writer titles); `api/law_check.py` (the restate round); `api/library.py` (titles per register); `app/src/result/model.ts`, `vm.ts`, `measure/Card.tsx`; `tests/test_d134.py` (new, 13), and app tests.

### D135. The rating rules are their own module, sent only to the steps that rate; a defect is not called a mistake

**Project lead, November 19, 2026**: The project lead asked whether the demo's guidance had come back as one prompt or was appropriately broken out, then directed that both be fixed now. And, annotating a finding labelled "Mistake" (a law covering only unclassified records that also sets rules for classified ones), the project lead noted that intent cannot be known: this is a big problem, but there is no way to know whether it is a mistake.

**What changes.** The rules on who could be harmed, the severity scale, the four kinds, "a pattern match is not a finding" and who holds an open choice (D133, D134) move out of the house rules into `api/prompts/_rating.txt`, sent only to section review, interaction, adversarial review and the skeptic (`pipeline.RATING_STEPS`), after the house rules and before each step's own prompt. Classification, research, conflicts, the current-law check, the check of statements of law and the writer no longer receive rules they never use. Titles that lead with the people affected stay in the style guide, which every step that writes a title follows. A test holds that the module reaches exactly those four steps. The definition of a defect now reads "the wording contradicts itself or cannot do what it says it does. Say nothing about whether that was intended or an error", and the app's plain label for it is "Doesn't work as written" instead of "Mistake"; the professional label stays "Defect".

**What it changes, in which files.** `api/prompts/_rules.txt`, new `api/prompts/_rating.txt`, `api/pipeline.py` (`rating_rules`, `RATING_STEPS`), `app/src/result/vm.ts`, `tests/test_d134.py`.

### D136. Finding is one whole-bill call, ranked, with close reading as the net under it

**Project lead, November 19, 2026**, after the comparison Claude ran at their request: The project lead approved the rebuild. Before it, the project lead asked whether it made sense not to break up the prompt, so as to be sure the work was done in the most efficient and effective way to get the desired outputs, and asked for confirmation that the split technique would give the best of both approaches.

**The comparison** (`evaluation-set/live-runs/efta-20261119-split-vs-whole.json`, $5.68 in all). The Epstein Files Act, both arms given the same house rules, rating rules (D133 to D135) and patterns, compared before the skeptic. The split steps as the pipeline ran them (section review on each of 27 sections, interaction, adversarial review): 29 calls, 108 seconds in parallel, $5.03, 72 findings (7 serious, 56 important, 9 minor), the same problems repeated (the unenforceable 30-day deadline six times) and the survivors' finding found three times and rated two ways. One whole-bill call, the demo's approach: 205 seconds, $0.65, 13 findings ranked (3 serious, 8 important, 2 minor), the survivors' finding first and serious, each problem once, titles already leading with the people affected. The split steps caught three narrow points the whole call missed: "associates" and "related entity" undefined, and how the child abuse image exception rests on two federal laws.

**What runs now.**
1. **Adversarial review (P06) is the whole-bill review.** One call reads the whole measure with every finding pattern (section review's, interaction's and its own, `READS`), the rating rules and the current law the measure cites (D130's block), and returns at most 22 findings, most serious first, each with a `rank`, reporting a problem shared by several sections once. Its prompt is the one measured. The step id is kept so stored runs, checkpoints and the live screen go on working; its name is "Whole-bill review".
2. **Interaction and interpretation (P05) is folded into it** and no longer runs (`pipeline.RETIRED`). The skeptic no longer waits for it.
3. **Section review (P04) is close reading**, the net under the whole-bill review: the narrow points a whole read can miss (an undefined or loose term, a list that leaves something out, a cross-reference to the wrong place, a scope word, inconsistent terms), at most ten a call, only what changes an outcome. On a measure up to 60,000 characters (`pipeline.CLOSE_READING_WHOLE_CHARS`, about 15,000 tokens) it is one call over the whole text; above that it runs section by section as before, so a long measure is still read in full. It runs beside the whole-bill review, not after it, so it adds no time; the cost is that it is not shown the whole-bill list and may restate one of its findings, which the skeptic is told to drop.
4. **The live screen** says "Reading the whole bill, closely and as a whole" when close reading is one call, and marks every section read when it finishes.

**What is expected, and not yet measured.** About the whole-bill list plus a handful of close-reading catches, before the skeptic: roughly 15 to 25 findings, a few of them serious, for well under the split's $5 at the finding stage, with fewer findings for the skeptic, the checks and the writer to process downstream. The whole-bill call is a single long call (205 seconds on this bill), so the finding stage itself is slower than the split's 108 seconds; the run as a whole should not be, because everything after it has less to do. The next run measures both.

**Tests changed, and why.** Eleven test files exercise per-section mechanics (checkpoints, skeptic batches, resuming) on short sample bills, which close reading now reads whole; they pin per-section mode (`CLOSE_READING_WHOLE_CHARS = -1`) for their module. Tests that used interaction as a source of sample findings use the whole-bill review. `tests/test_d136.py` (new, 9) holds the new default.

**What it changes, in which files.** `api/prompts/P06.txt` (rewritten), `api/prompts/P04.txt` (rewritten), `api/pipeline.py` (`RETIRED`, names, `READS`, `DATA_FOR`, `CLOSE_READING_WHOLE_CHARS`, the whole-text unit), `api/analyse.py` (`rank`), `app/src/live/reducer.ts`, `phase.ts`, `LiveScreen.tsx`, the tests above, `api/README.md`, `docs/analysis-pipeline.md`.

### D137. Every lens at full depth, ranked and consolidated, streaming, with the limits that cut depth fixed

**Project lead, November 19, 2026**, on D136: The project lead asked why adversarial review had been replaced rather than kept as well, and whether all the benefits of these review processes were still kept or any review had been dropped, and directed that in the future tradeoffs be named before compute is spent building things. On the cap, the project lead stated that depth must never be sacrificed: fast calls can come first, and the dashboard can update or rewrite findings as the analysis progresses. The project lead preferred option B for keeping all the lenses, but did not want to delay the process. The project lead then asked for a review of every limit, out of concern that many had been carried over or assumed and might not be wanted as hard coded values, asked whether Claude was sure and what its recommendations were based on, and asked whether this would affect speed. Finally the project lead directed that those four be fixed and paired with streaming.

**The limit review.** Every prompt and setting was searched for limits on what is found, how deep research goes, and what is dropped after finding. Eighteen were listed with their origin. Checked against the saved runs, most were never reached on the Epstein Files Act (the whole-bill call returned 13 of 22; conflicts used 2 and 3 of 20 searches; the writer held nothing), so they stay as safety nets and are now recorded when reached. Four were reached or broke a rule, and are fixed. Claude's first list overstated one point (the stakeholder step ran out of output room, not searches, already fixed in D131) and recommended removals on principle rather than evidence; this entry keeps only what the runs or the lead's rules support.

**What changes.**
1. **Current law is given whole.** It was cut at 6,000 characters a section; 5 U.S.C. 552, which the Epstein Files Act turns on, is 50,808, so its exemptions never reached the model. A total of 400,000 characters stays as a safety limit; whatever it leaves out is named and recorded.
2. **Research goes deeper.** Specific inquiry may make 10 searches and 15 page reads a call (5 and 5 before); the first run used 5, 5 and 6 page reads.
3. **Questions are not capped.** The demo's "8 to 12" went; the second run returned exactly 12.
4. **A finding the writer cannot fit to the style guide is shown in the finding step's own words**, not hidden, in both registers, with the reason kept (`written_from_substance`, outcome `shown_in_analysts_words`). Hiding it broke D84: nothing is withheld for how it reads.
5. **Every limit a run reaches is recorded** (`limits_hit`): a research call that used its whole allowance, a current law search that filled every candidate slot, a list at its prompt's most, and cited law left out for length. A limit never reached is a safety net; one reached repeatedly is raised, with evidence.
6. **Every lens is back at full depth** (reversing D136's losses): section review per section, interaction and interpretation with its own instructions on competing readings and existing law, adversarial review with its own. The whole-bill review is a step of its own, `PW` (stage row `010`), beside them, ranking the whole measure with no cap: D136's "at most 22" and "at most 10" are gone.
7. **Consolidation, `PK`** (stage row `011`). After the skeptic, one call groups the findings every lens made that state the same problem about the same words, and ranks the groups on one scale. It merges and orders and does not rate: a merged finding takes the highest severity any of its group was given, keeps the others attached (`merged_from`), and is written once. A finding it did not group is left as it was.
8. **The skeptic streams** (`pipeline.STREAMING`). It starts reviewing a lens's findings as soon as that lens returns, and takes on each further lens as it finishes, instead of waiting for all of them; it finishes only when every lens is in, so nothing after it sees a partial review. Its plan is drawn per lens, with labels from the seed and the finding id, so a batch means the same findings however many lenses have returned, and the repeated sample is drawn from each lens.
9. **Findings appear live.** Each lens's findings are sent to the screen as soon as it returns, with their own title, rating and who could be harmed, marked "Being checked"; the skeptic's verdicts update them as it gives them ("The skeptic kept it", set aside, rating changed), and consolidation's merges fold them. The finished result replaces all of it. This reverses the live screen's rule that the stream carries only final material, by the project lead's choice.

**Tradeoffs, named before this was built** (and recorded per the lead's direction on naming them first). Cost returns to the split lenses' level, roughly $6 to $7 for a bill like the Epstein Files Act, against D136's $3.60, for full depth from every lens. Duplicates may be researched or law-checked twice before consolidation merges them: cost, not time. The skeptic's repeated sample is drawn per lens, a smaller pool per draw. A reader may see a finding that is later set aside or changed, which the "Being checked" label states. Deeper research can lengthen the research stretch after the skeptic, which no longer holds the reader up because findings show from the first minute.

**Not measured yet.** None of this has run against the real model.

**What it changes, in which files.** `api/prompts/P03.txt`, `P04.txt`, `P05.txt`, `P06.txt` (restored), `P11.txt`, new `PW.txt` and `PK.txt`; `api/pipeline.py` (`WHOLE_BILL`, `CONSOLIDATE`, `STREAMING`, the per-lens skeptic plan, `consolidation`, `skeptic_verdicts`, richer `leads_from`, research limits); `api/analyse.py` (`consolidate`, `limits_hit`, held findings shown); `api/law_check.py` (whole sections); `api/library.py`, `api/live.py`, `api/store.py` (a held finding stays shown); `api/schema/010_whole_bill_stage.sql`, `011_consolidation_stage.sql`; the app's `live/reducer.ts`, `LiveScreen.tsx`, `result/AnalysisTabs.tsx`, `result/model.ts`, `app/src/api/types.ts`, `styles/app.css`; tests `test_d137_limits.py`, `test_d137_consolidate.py`, `test_d136.py` (rewritten), and updates across the suite; `docs/spec-live-analysis.md`.

### D138. One model client per process, so an expired sign-in is renewed once

**What happened.** The first D137 run of the Epstein Files Act, on November 20, 2026, failed at its first two calls with "user_oauth refresh failed (HTTP 400): invalid_grant". The machine is signed in with `ant auth login`, whose token lasts eight hours. It expired as the run began. `AnthropicModel.complete` made a new SDK client for every call, and the SDK keeps the token in a cache that belongs to the client. That cache lets one caller renew an expired token while the others wait, but with a client per call every call had its own cache, so the two calls in flight each sent a renewal. The sign-in server accepts a renewal token once: the first renewal succeeded and the second was refused, which failed the run. At 32 calls in flight, any run that spans the token's expiry would fail the same way.

**What changed.** `api/anthropic_model.py` makes one client for the process, under a lock, on first use (`shared_client`), and every call uses it. The SDK's clients are safe to share across threads, and one cache means one renewal.

**Tradeoffs.** None to the analysis. A key file changed while the server runs is not picked up until the server restarts, which was already true, because the key is put in the environment once.

**Also: the live tab counts.** While the same run went on, "What's missing" showed 97, the same as "Problems in the wording", because both tabs counted every lead found. Each tab now counts its own kind of lead that is still being checked, the same leads its list shows (`pendingCount`), so the two counts read 33 and 38 for the 71 still open. The finished result already split them.

**What it changes, in which files.** `api/anthropic_model.py`; `app/src/result/AnalysisTabs.tsx`; tests `tests/test_anthropic_model.py` (`OneClientRenewsTheToken`) and `app/src/result/tabs.test.ts`. The run is saved as `evaluation-set/live-runs/efta-20261120-d137.json`.

### D139. What a measure leaves out goes to the bigger picture, the questions come back, and research is quick or deep

**Why.** On the D137 run of the Epstein Files Act (November 20, 2026), three lenses found that the law reaches only records "in the possession of the Department of Justice", so Epstein records held by other agencies are never released. The skeptic dropped all three: "the stated scope of the law, not a gap", "Every release order aimed at one department shares this limit", and the finding "rests on facts the text does not supply". Research runs after the skeptic, so it never saw them. The run of November 19 had kept the same finding and research had named Treasury's records. The difference was the demo's rule "Do not report a limit that every law of this kind shares", which the skeptic has read since D135. The project lead observed that even if the bill was very narrowly defined, this should at least have been caught and put into the bigger picture.

The Questions step had asked the right question, "Does the law reach Epstein records held only by agencies outside the Justice Department, such as the Treasury Department or Homeland Security?", and answered it. Nothing read the answer. When Claude first wrote the Questions prompt from the demo's first pass (D52), it cut the demo's fifteen question types to eight examples, and when the demo's passes became steps, the questions and answers stopped reaching the review that found problems. Neither was the project lead's direction. The project lead pointed out that they had never directed this and asked why Claude had done it.

**1. The skeptic.**
- That other laws share a limit is no longer a reason to drop a finding (`api/prompts/P07.txt`), and the rating rules no longer say "Do not report a limit that every law of this kind shares" (`api/prompts/_rating.txt`). A deliberate limit is judged by what it leaves out of the measure's subject.
- New verdict `outside_scope`: the finding is accurate, but about something the measure deliberately does not reach. It becomes a bigger-picture row marked untouched (`pipeline.scope_rows`), which the search of current law checks like any other row, and the result records it (`moved_to_bigger_picture`). When the measure's own words name, list or promise what its limit leaves out, the finding stays a finding.
- New verdict `held`: the finding turns on a fact about the world the measure does not give. The skeptic reads the text alone and cannot know such a fact either way, so a drop or a downgrade must now point at the measure's sentences (`pipeline.judge`). A held finding's fact is researched as one of the facts it needs (`api/prompts/P08_facts.txt`, which now looks for evidence on both sides and says whether the fact bears the finding out). The finding is shown only when a fact that passes gate 3 bears it out; a fact that shows it wrong, or no fact at all, sets it aside with the reason (`facts.held_outcomes`, `analyse.settle_held`, `held_for_research`).
- Consolidation now waits for research as well as the skeptic, so a held finding research bears out is merged like any other.

**2. The questions.** The demo's fifteen question types are back in `api/prompts/P03.txt`, word for word, with an instruction to work out first how the industry or system the measure acts on really works, since "loopholes live in the gap between the measure's words and how that industry or system really works". The step now also returns `findings`, which point at sentences and cite pattern records (it reads every finding pattern, as the whole-bill review does), and `outside`: what lies past the measure's reach. Its findings go to the skeptic with every lens's. Its `outside` rows join the bigger picture (`current_law.bigger_rows`). The skeptic already waited for this step, so findings start no later.

**3. Quick or deep research**, chosen on the upload page with the register (`pipeline.RESEARCH_DEPTHS`, `tools_for`). The project lead suggested offering a choice between quick research and deep research, and for new bills stressed that the tool must lean especially on an understanding of the industry itself to grasp the loopholes.
- **Quick**: research only what a finding cannot stand without, meaning the facts the finding steps named and the facts the skeptic held a finding for, at the limits before D137 (five searches, five page reads). No research in the Questions step and no inquiry on each critical finding.
- **Deep**, the default: everything quick does at the D137 limits, plus the Questions step researching the industry or system and the closest earlier laws before it writes (ten searches, fifteen page reads), plus specific inquiry on every critical finding, now told to work from how the industry works.
- Results stream the same way in both. A quick and a deep analysis of the same text are different analyses (`api/schema/012_research_depth.sql` adds `research` to the dedup key), and a queued job carries its depth.

**Tradeoffs, named before this was built.** More findings reach the reader, since scope limits and outside-fact findings are no longer dropped; some will be weaker. Held findings cost a fact search each. Merged events reach the live screen later, after research rather than after the skeptic, though writing still waits for the statements-of-law check, so the finished result is not later. The Questions step's prompt is larger (it carries the pattern library, cached), and under deep research it is a research call. Its answers that rest on what it read are still marked unverified: they are not sources, and a finding that needs such a fact names it for research, which gate 3 checks. Quick research gives up the "what has happened since" context on critical findings, which the D137 run showed changes no finding but can matter to a reader.

**Not measured yet.** None of this has run against the real model. The quote does not yet know what the Questions step's research costs; a run measured with `tools/record_usage.py` will supply it.

**What it changes, in which files.** `api/prompts/P03.txt`, `P07.txt`, `_rating.txt`, `P08.txt`, `P08_facts.txt`; `api/pipeline.py` (`READS['P03']`, `RESEARCH_DEPTHS`, `tools_for`, the two verdicts, `scope_rows`, `held_open`, consolidation's dependency); `api/facts.py` (`held_outcomes`, `supports`); `api/current_law.py` (`bigger_rows` reads three sources); `api/analyse.py` (`research`, `moved_to_bigger_picture`, `settle_held`, quick and deep in the quote); `api/web.py`, `api/durable.py`, `api/store.py`, `api/schema/012_research_depth.sql`; the app's `app/src/screens/AnalyzeScreen.tsx`, `app/src/api/types.ts`, `app/src/api/client.ts`, `app/src/live/reducer.ts`, `app/src/result/AnalysisTabs.tsx`; tests `tests/test_d139.py` and updates to `tests/test_skeptic.py`, `tests/test_plain_review.py`, `tests/test_research.py`, `tests/test_durable.py`, `tests/test_d137_consolidate.py`, `tests/web_api_check.py`, `tests/store_db_check.py`, `app/src/screens.test.tsx`, `app/src/live/reducer.test.ts`, `app/src/result/tabs.test.ts`.

### D140. The method is the project lead's: Claude asks before changing it, and a check enforces that

**What the project lead directed.** November 21, 2026: The project lead asked how many times Claude had made a decision without permission and overwritten something already decided, noting that this was costing more time fixing the problems that arose from decisions made without consulting them. The project lead said they would rather take the time to adjudicate decisions together than have Claude make a number of decisions about methods. As someone who does not program, the project lead said Claude should make the decisions about how to build the technology, but the methodology and methods decisions should be the project lead's, because the tool is meant to incorporate the research interests and the level of rigor the project lead is setting as its standard.

**What led here.** Claude had changed the method without asking more than once, and each time it surfaced only when a run lost something: the demo's fifteen question types cut to eight examples when the Questions prompt was first written (D52), and the questions' answers no longer passed to the finding steps; adversarial review replaced without the tradeoff named (D136); caps written into prompts (fixed in D137); the demo's rule against reporting a shared limit given to the skeptic, which then dropped every finding about Epstein records held outside the Justice Department (D135, fixed in D139). D139 itself, built at the lead's direction, still carried method choices of Claude's that were not put to the lead: deep research as the default, a held finding research cannot confirm set aside rather than shown, the quick and Questions-step research limits, and the Questions step's answers kept unverified. An audit of Claude's readings of legal text was opened at the lead's instruction on November 17 (D63, `docs/reading-audit.md`), and none of its thirteen items has been reviewed.

**What changes.**
1. `CLAUDE.md` gains a fifth item under "What Claude decides": the method, defined in full, is the lead's. Before changing any part of it, even as a side effect and even when told to fix something, Claude puts the decision to the lead, one decision at a time, with the options and what each keeps and drops, and builds only after the answer, recording the lead's words. No open method question runs on a default Claude chose. When unsure whether something is method or technology, it is method.
2. A twelfth check, `tools/check_methods.py`, fingerprints every step prompt and the method constants and functions it names, and fails when any changes without an approval in `docs/methods-approved.json`. An approval names a decision entry carrying a "**What the project lead directed.**" line, and the tool refuses one without it. The current method is recorded as the unreviewed `baseline`, which can be recorded only once.
3. An audit of every method choice Claude made, and of every method question left open for the lead, is written to `docs/methods-audit.md` for the lead to adjudicate, the D63 items included. Each answer becomes a decision and replaces `baseline` for what it covers. The audit has 56 items in seven groups, from two independent reads (the step prompts against the demo's prompts, and the whole decision log) deduplicated, 22 of them checked in the code by Claude; `docs/methods-audit.json` holds the same items as data. The lead rules on them on a private page that saves each ruling (https://claude.ai/artifact/A6yzrrSV3ja5JP72AQNL8B), and Claude records the rulings here before building anything they authorize.

**What it changes, in which files.** `CLAUDE.md`; new `tools/check_methods.py`, `docs/methods-approved.json`, `tests/test_check_methods.py`; `tools/check.py` (check 12); `docs/methods-audit.md`, `docs/methods-audit.json`.

### D141. The project lead's first rulings on the methods audit: eight changes built

**What the project lead directed.** Rulings recorded on the methods rulings page (https://claude.ai/artifact/A6yzrrSV3ja5JP72AQNL8B) on November 22 and 23, 2026, each a choice on one audit item of `docs/methods-audit.md`, with a note where the lead wrote one. Approved ("Approve proposal"): A1, A2, A3, A4, A5, B1, B2, B10, C1, C7, C12, D7. Kept as is ("Keep as is"): C9. Marked for discussion ("Discuss"): B3, B4, B5, B9. The lead's notes, in summary:
- B1: The lead directed that there is no need to say a finding is not from the pattern library; it should simply be included with no pattern label at all.
- B2: The lead suggested labelling it instead as a question worth considering, and asked whether it is a finding or a question; if it is a question, that label is fine.
- B4: The lead explained that the bigger picture is not limited to the search of current law. It includes the broader context of industry, actors, nation states, incentives, traditions, processes, technologies and more. It is meant to pick up on things such as that there are more files in other parts of the government, that thousands of data aggregation companies provide data, or that if the U.S. cannot access data about its own citizens it may have to rely on foreign intelligence. It is essentially a critical thinking step that looks at an issue through as many lenses as possible. It was never contingent on what current law settles, though that is part of it.
- D5 (no choice yet): The lead noted that press releases are not evidence of what the bill does, but they could be taken into account to see whether the way the bill is professed matches that intent, and that it is worthwhile to check how press releases may portray a bill inaccurately.
- F5 (no choice yet): The lead agreed that the plain view shows by default, that people can opt into the professional view, and that they can also choose between regular and deeper research.
- G2 (no choice yet): The lead stated that executive orders are fine to check.
And in the session of November 23, 2026, the project lead asked Claude to read their 17 decisions and notes and start making those changes, said they would then decide the remaining items, and asked that anything needing discussion be talked through in the session.

**Built in this entry.**
1. **A1.** The whole-bill review (`api/prompts/PW.txt`) no longer says to leave out "any limit every law of this kind shares", matching the rating rules since D139.
2. **A2.** The house rules no longer tell every step "You cannot browse". `api/prompts/_rules.txt` carries `{{BROWSING}}`, which `pipeline.house_rules(browses)` fills: a step sent no tools in this run is told "You cannot browse."; a step sent web tools is told it can search and fetch and that every fact about the world it states rests on a page it fetched. `stable_prefix` takes the run's context to decide, so the Questions step reads one or the other by research depth; fact research (`api/facts.py`) reads the browsing line.
3. **A5.** The Questions step (P03) is in `pipeline.RATING_STEPS`, so it is sent the rating rules with the other steps that write rated findings.
4. **B1.** Gate 2 no longer withholds a finding that cites no index record (`api/gates.py`). It is shown with no pattern label, as the lead directed, and is still checked by the skeptic and every other gate. A record a finding does cite must still name its id and index version, and a cue must still cite one (D39, D49, not part of this ruling). On the Epstein Files Act run of November 20 this would have shown six findings, two critical, that the skeptic had confirmed.
5. **B10.** The demo's sentence "Apply every one that fits this measure whatever its subject." is restored word for word before "Cite the ids of the ones that produced a finding." in the checks every finding step is sent (`pipeline.knowledge_block`).
6. **C1.** The skeptic (`api/prompts/P07.txt`) is no longer told "You are expected to drop some" or to drop a finding that restates another. Consolidation merges duplicates and keeps the highest rating.
7. **C7.** All fifteen of the demo's two-sided mechanisms and their deciding questions are back in the rating rules (`api/prompts/_rating.txt`), word for word from `evaluation-set/runner/prompts/p2.txt` lines 313 to 327, in place of the seven kept in shortened form in D134. The rest of that rule, including "a tradeoff is never critical" (audit item C6, still open), is unchanged.
8. **C12.** Consolidation (`api/prompts/PK.txt`) names as "keep" the finding whose wording states the problem most clearly and correctly, not the most hedged.
9. **C9** is kept as it is: the skeptic may raise a rating with sentence evidence (D134). No code changes; the lead's ruling replaces the baseline.

**Approved but not yet built, and why.**
- **A3** (recover a missing citation with one follow-up call) and **A4** (show cues under their own heading, with no severity): built next, in their own entry, because both change the run and the result screen, not only a prompt. With B1 built, A3's gate 2 case only adds a pattern to a finding that would now be shown anyway; its other cases (gates 1, 3, 6 and 9) still withhold a finding today.
- **B2**: the lead's note asks whether the item is a finding or a question. Put to the lead before building.
- **D7**: the proposal offered two options ("Confirm, or give P06 the whole library"). Put to the lead before building.
- **C7**'s second part, whether to bring back the demo's "two" object, is a separate question still open.
- **D5, F5, G2** have notes and no choice yet, and **B3, B4, B5, B9** are for discussion. Each is put to the lead in the session before anything is built.

**What it changes, in which files.** `api/prompts/PW.txt`, `_rules.txt`, `_rating.txt`, `P07.txt`, `PK.txt`; `api/pipeline.py` (`RATING_STEPS`, `NO_BROWSING`, `BROWSING`, `house_rules`, `stable_prefix`, `prompt_for`, `knowledge_block`); `api/facts.py` (`prompt_for`); `api/gates.py` (`gate_2`); `tools/check_methods.py` (the guard now also covers `knowledge_block` and `house_rules`, a strengthening); `tests/test_gates.py`, `tests/test_d141.py`; `docs/methods-approved.json`.

### D142. Held findings stay shown with their question, and cues are shown

**What the project lead directed.** On audit item B2, November 23, 2026, after Claude explained that a held finding is a finding, the project lead said the framing was wrong: it is not only about confirming a fact but about the plausibility of a fact. The project lead said the question should be whether other agencies outside the Justice Department might hold Epstein records, and agreed that the finding should be flagged as visible with a rating. On the label, the project lead accepted "questions worth considering". Audit item A4 was approved on the rulings page ("Approve proposal": "Show cues as the demo did, under their own heading, with no severity"), recorded in D141.

**1. B2: a held finding research cannot settle is shown.** Since D139 a finding the skeptic held, because it turns on a fact about the world, was set aside unless research bore the fact out. Now only a finding research shows wrong is set aside (`analyse.settle_held`). One research could not settle stays shown with its rating and carries `worth_considering`, the question it turns on, which the finding card shows as "Question worth considering:" followed by the question (`app/src/result/measure/Card.tsx`). The skeptic is told to write that question about whether the fact is plausible, with the lead's question as its example (`api/prompts/P07.txt`), and fact research is told the finding is shown either way unless it shows the finding wrong, and to mark a fact that shows the finding plausible as supporting it (`api/prompts/P08_facts.txt`). On the Epstein Files Act run of November 20 this applies to findings like the one about Epstein records held outside the Justice Department.

**2. A4: cues are read and shown.** P09 has been asked for cues since D39 and nothing read them. `analyse.cue_claims` reads them, refuses any that `analysis_schema.check_cue` refuses (a question that asserts, a severity, a confidence, no index record), and sends the rest through the gates with every other claim, so gate 2 still holds each to an index record. The ones that pass are in the result as `parts.cues`, and those refused or withheld are recorded in `cues_withheld`. The app shows them under their own heading with no severity, below the bigger picture (`Cues` in `app/src/result/measure/Panes.tsx`): each fact, where it was recorded, and its question.

**Claude's choices in this entry, put to the lead.** The heading and the line under it are Claude's wording: "Worth a look" in plain language, which is the demo's own heading for its phrase scan, and "Cues" in professional language, each with one line saying a cue is not a problem found in the bill. Placing them below the bigger picture is also Claude's. Both are put to the lead before this reaches `main`.

**Still approved and not built: A3.** Recovering a missing citation, pointer or scope with one follow-up call changes how a finding step is called after the gates, and is built in its own entry.

**What it changes, in which files.** `api/analyse.py` (`settle_held`, `cue_claims`, `shown_cues`, `CUE_FIELDS`, `parts.cues`, `cues_withheld`); `api/prompts/P07.txt`, `P08_facts.txt`; `app/src/api/types.ts`, `app/src/result/model.ts` (`Cue`, `parts.cues`, `worthConsidering`), `app/src/result/vm.ts` (`wc`, `pcues`), `app/src/result/measure/Card.tsx`, `app/src/result/measure/Panes.tsx`, `app/src/result/model.test.ts`; tests `tests/test_d139.py`, `tests/test_d142.py`; `tools/check_methods.py` (the guard now also covers `cue_claims` and `shown_cues`, a strengthening); `docs/methods-approved.json`.

### D143. The project lead's second batch of methods rulings

**What the project lead directed.** On the methods rulings page, November 23, 2026: "Approve proposal" on B5, B7, B8, B11, B12 (with a note to report what there is), B13 (with a note to keep it optional), B14 and C2; "Approve proposal" on D6; notes without a choice, read as answers at the lead's direction (the lead pointed out that Claude had not noticed comments left on some decisions and asked that those comments be read as the answers): F5, the plain view shows by default, people can opt into the professional view, and they can also choose between regular and deeper research; G2, executive orders are fine to check; D5, press releases are not evidence of what the bill does, but they could be taken into account to see whether the way the bill is professed meets that intent, and it is worthwhile to check how press releases may portray a bill inaccurately; C8, refer to the demo's decision; C3, the lead needed more information and wanted to explore some examples; C6, such a tradeoff could be critically important to look at, and there may be another word for it worth considering. In the session the same day, after Claude explained B3, B4, B6 and B9, the lead ruled: on B3, show the finding; on B4, accept Claude's suggestion; on B6, option (b); on B9, cues only; C3 to be revisited later; and on C6, "important to weigh" is an acceptable label.

**Built in this entry.**
1. **B3.** A finding that rests on a statement of law the tool could not check is no longer withheld by gate 6. It is shown, carrying `unchecked_law`, and the card says it rests on a reading of law that has not been checked (`api/law_check.py` `unchecked_law`, `attach`). The unchecked statement is not presented as checked law. On the Epstein Files Act run of November 20 this would have shown P05 #4, which turned on the federal child sexual abuse material laws.
2. **B4.** The bigger picture is context from many lenses, and P09 is told so in the lead's own words and examples (`api/prompts/P09.txt`). A row is sent to the search of current law, and held by gate 9, only when it says what current law outside the measure does or does not cover (`about_law`); every other row, including a finding the skeptic moved outside the measure's scope and the Questions step's `outside` rows, is shown as context (`analyse.bigger_claims`, `current_law.other_absence_claims`, `gates.gate_9`, `analysis_schema.check_bigger_row`). A row about current law that was searched and not settled is shown with the note "We searched current law for this and found nothing either way." (`analyse.shown_bigger_picture`); one never searched is still held. `api/schema/001_analysis.sql` still carries the older rule in its `bigger_picture_row` constraint; nothing writes that table today (results are stored whole), and it is to be brought in line when the table is used.
3. **B6, option (b).** The trigger lists in `knowledge-index/pattern-cues.json` gain variant wordings for 18 word-detected patterns (the only kind a trigger filters), including patterns with their own original cues, which the new triggers add to without editing the originals. Among them: "is authorized to", "at the discretion of", "has discretion" and "as the attorney general determines" for shall versus may; "will be", "is to be" and "shall be made" for a duty with no named actor; and variants for shall-consider duties, feasibility qualifiers, good-faith shields, contingency triggers, deadlines, time computation, deeming, mental states, private suits, national security carve-outs, reporting, trade secrets, exclusions, thresholds, waivers and studies. The pattern library is rebuilt.
4. **B7.** A finding that something is missing may give `where`, where the missing provision would belong, in place of a sentence pointer, as the demo's "where" did; gate 1 accepts it (`api/gates.py`). Every finding step is asked for it.
5. **B8.** A finding current law already covers is still dropped, and is now listed for professional readers under "Checked and covered by current law" with the provisions (`displaced_by_current_law`, shown in the bigger picture tab).
6. **B9: cues only.** The process tactics stay cues, shown since D142. No change.
7. **B11.** A stakeholder's stated position whose only failure is its source (gate 3) is shown as a suggestion without the source (`unconfirmed`), as a weak conflict link is (D122), and stays recorded as withheld.
8. **B12.** The Questions step and section review are told "Report what there is." in place of the lines that pushed toward fewer findings.
9. **B13.** `who_gains` stays optional. No change.
10. **B14.** Every finding step returns `audience`, the demo's "aud": "professional" for drafting mechanics only a drafter or lawyer would act on. The plain view leaves those out (`app/src/result/vm.ts`).
11. **C2.** A skeptic downgrade lowers one level at a time (`pipeline.judge`, `api/prompts/P07.txt`).
12. **C6.** A tradeoff is still never critical; a tradeoff whose consequences for people would otherwise be critical is marked "important to weigh" (`weigh`), shown as a label on the card (`api/prompts/_rating.txt` and the finding steps).
13. **C8.** The kinds use the demo's definitions again: defect, "an error on any reading"; risk, "a gap between purpose and effect"; tradeoff, "a policy choice with a cost"; notice. The rule that nothing is said about intent stays (D134, where the lead noted that intent cannot be known).
14. **D6** confirmed as it stands. **F5** confirmed: plain is the default and the reader may choose professional and the research depth.

**Decided, built next.** G2 (executive orders join the current-law corpus) and D5 (press material taken in to compare how a bill is professed with what its text does, and to check how press releases may portray it inaccurately) need new inputs and are built in their own entries. B5 is built with A3. C3 is to be revisited with examples.

**Claude's wording in this entry, put to the lead.** The labels the reader sees: "Where it would go:" (plain) and "Where the missing provision belongs:" (professional); "Rests on a reading of law we have not checked:" (plain) and "Rests on statements of law the tool could not check:" (professional); "Reported, but we could not confirm the source:" (plain) and "Reported position, source not confirmed:" (professional); the heading "Checked and covered by current law"; the chip "important to weigh" (the lead's words). And the variant trigger strings in item 3.

**What it changes, in which files.** `api/prompts/P03.txt`, `P04.txt`, `P05.txt`, `P06.txt`, `P07.txt`, `P09.txt`, `PW.txt`, `_rating.txt`; `api/analyse.py` (`claims_from`, `bigger_claims`, `shown_bigger_picture`, `shown_stakeholders`); `api/current_law.py` (`other_absence_claims`); `api/gates.py` (gates 1 and 9); `api/analysis_schema.py` (`check_bigger_row`); `api/law_check.py` (`law_statements`, `unchecked_law`, `attach`); `api/pipeline.py` (`judge`); `knowledge-index/pattern-cues.json` and the rebuilt pattern library; `app/src/result/model.ts`, `model.test.ts`, `vm.ts`, `measure/Card.tsx`, `measure/Panes.tsx`; tests `tests/test_d143.py`, `tests/test_gates.py`, `tests/test_d139.py`, `tests/test_law_check.py`; `tools/check_methods.py` (the guard now also covers `bigger_claims`, `shown_bigger_picture`, `shown_stakeholders`, `law_statements` and `unchecked_law`, a strengthening); `docs/methods-approved.json`.

### D144. Adversarial review reads the whole library; the research choices are "Regular" and "Deeper dive"

**What the project lead directed.** November 23, 2026, on audit item D7, the project lead directed that the step get the whole library. On the names of the research depths (F5), asked whether to rename Quick and Deep, the project lead chose "Regular" and "Deeper dive".

**What changes.**
1. **D7.** Adversarial review (P06) reads every finding pattern (`pipeline.READS['P06']`, all eight stages from S02 to S09), as the demo's adversarial pass did, instead of only the 39 adversarial-stage patterns, which was Claude's inference from roadmap substep 6.6. The library is cached with the step's prompt, so the cost is paid once per run.
2. **F5.** The upload page names the two research depths "Regular" and "Deeper dive" (`app/src/screens/AnalyzeScreen.tsx`). The values the server reads stay `quick` and `deep`, and the default is unchanged (audit item E1 is still open).

**What it changes, in which files.** `api/pipeline.py` (`READS`); `app/src/screens/AnalyzeScreen.tsx`, `app/src/screens.test.tsx`; `docs/methods-approved.json`.

### D145. The reader-facing labels of D142 and D143 confirmed

**What the project lead directed.** November 23, 2026, on the labels Claude had worded in D142 and D143, the project lead confirmed they were fine, listing "Worth a look" (plain) and "Cues" (professional); "Where it would go:" and "Where the missing provision belongs:"; "Rests on a reading of law we have not checked:" and "Rests on statements of law the tool could not check:"; "Reported, but we could not confirm the source:" and "Reported position, source not confirmed:"; and "Checked and covered by current law".

**What changes.** Nothing in the code. The labels stand as built, and D142 to D144 are merged into `main`.

### D146. One follow-up call for a finding withheld for a missing passage, record or scope

**What the project lead directed.** On the methods rulings page, "Approve proposal" on audit item A3, whose proposal read: "Wire the recovery in: a finding that fails only for a missing record, pointer or scope gets one follow-up call before it is withheld"; and on B5: "With A3's recovery, ask the step to restate the claim within its scope rather than withholding it". Both recorded in D141 and D143. The rule behind A3 is the project lead's, November 17, 2026 (D86): if the model forgot to cite its record, check that a record exists and then produce it. On November 23, 2026, asked whether anything more was needed from them for A3, the project lead pointed out that they had already given direction on A3 and G2.

**What changes.** After the gates run, `api/recovery.py` finds each finding withheld only at gates 1, 2 or 9, and asks the step that wrote it once more, with its own prompt, its earlier finding and the gates' own words for what is missing:
- **gate 1, no passage:** the step points at sentences again, or, for something missing, says where it would belong (D143's `where`);
- **gate 2, a cited record not well formed:** the step names pattern ids again from the closed list it was given, and an id it was never given is refused (`gates.accept_citation`, built in D86 and never called until now);
- **gate 9, a claim of absence wider than the step read (B5):** the step restates the scope as the part it did read, and the scope is changed only if the step says the finding still holds about that part alone.

Then every gate runs again on everything, so a recovered finding is held to all nine. Each finding gets at most one call. What was asked, what came back and whether the finding is now shown is recorded in the result as `recovered`.

**What is not asked again, and why.** A finding that also fails any other gate. Gates 3, 5 and 6 need a fetched source or a stored authority that a follow-up call cannot supply, and gates 7 and 8 are terminal by design (`gates.TERMINAL_BECAUSE`).

**Claude's choices in this entry, put to the lead.** The follow-up's wording (`recovery.request_for`), which asks only for the missing keys. Under B5 the finding's wording is not rewritten: only its scope changes, and only when the step says the finding holds about the part it read. The recovery calls are not yet in the price quote, which assumes none.

**What it changes, in which files.** New `api/recovery.py`; `api/analyse.py` (the gates' input is kept as `gate_input`, recovery runs after the first verdict, `recovered` in the result); `tools/check_methods.py` (the guard covers `api/recovery.py`, a strengthening); new `tests/test_d146.py`; `docs/methods-approved.json`.

### D147. The finding steps read the classification and the purpose; broken promises and conflicts become findings; professional runs pass the questions on

**What the project lead directed.** November 24, 2026, asked to rule on four audit items that change how the steps connect: on D2, the project lead agreed that a broken promise should become a finding; on D3, directed that it apply only in professional mode, not plain; on D4, approved it; and on D1, directed that D1 follow the demo's rule. Asked the day before whether the remaining method decisions could be paused: the project lead had asked whether the methodological decisions could be set aside for a later time so that the build of the software could continue.

**What changes.**
1. **D1.** Every finding step (P03 to P06 and the whole-bill review) is given P01's classification and the demo's rule, word for word from `evaluation-set/runner/prompts/p2.txt`: "If the measure has no force of law, do not flag loopholes; return notices explaining the gap between stated goals and legal effect, with no amendments." (`pipeline.NO_FORCE_RULE`).
2. **D2.** Every finding step and the conflicts step is given P02's stated purposes, marketed claims, ladder and promises, with the demo's sentence "Measure against the purpose the sponsors actually state, never one you attribute to them." (`pipeline.PURPOSE_RULE`), and waits for P02. P02 now returns a finding for every promise whose verdict is "paper", "absent" or "contradicted", pointing at the sentences; Claude read "broken" as those three verdicts and not "partly". P02 is sent the rating rules and the numbered measure, and its findings go to the skeptic with every other step's.
3. **D3.** In a professional run, adversarial review and the whole-bill review are given the Questions step's questions and answers and wait for it (`pipeline.PROFESSIONAL_DEPENDS_ON`, `depends_on`). A plain run is unchanged.
4. **D4.** The conflicts step (PC) returns a rated finding for each conflict that would let its holder defeat the stated purpose, with the demo's conflict review and safeguard list word for word, except the clause "never allege that anyone acted wrongly", which D122 left out of this prompt as softening (`tests/test_conflicts.py` holds that). Amendment language stays on request only, so each finding names its safeguards (`safeguards`), and the card shows them. The skeptic now waits for the conflicts step, which until now nothing waited for.

**Tradeoffs, named.** Every finding step starts after P02 as well as P01, a short call on the small model. The skeptic now waits for the conflicts step, which searches and reads pages and can take minutes, so a run can finish later; the skeptic already reviews each lens as it returns, so findings still appear early. A professional run's adversarial and whole-bill reviews start a minute or two later. P02 writes findings on the small model (audit item F1, moving it to the strong model, is still open). These changes were not run against the real model.

**Claude's choices in this entry, put to the lead.** Reading "broken" as paper, absent or contradicted. Placing D4's findings in the conflicts step rather than in adversarial review as the demo did, because that step holds the conflicts and their sources and adversarial review would otherwise wait minutes for it. The card's labels "What could prevent this:" (plain) and "Safeguards that would close it:" (professional).

**The rest of the audit is paused**, at the lead's request, and runs as it does today until each item is ruled. Check 12 still refuses any change to them without a recorded decision.

**What it changes, in which files.** `api/pipeline.py` (`DEPENDS_ON`, `PROFESSIONAL_DEPENDS_ON`, `depends_on`, `run`, `DATA_FOR`, `data_section`, `NO_FORCE_RULE`, `PURPOSE_RULE`, `carry_forward`, `FIND_STEPS`, `RATING_STEPS`, `POINTS_AT_SENTENCES`); `api/prompts/P02.txt`, `PC.txt`; `api/analyse.py` (`safeguards`); `app/src/result/model.ts`, `model.test.ts`, `vm.ts`, `measure/Card.tsx`; `tools/check_methods.py` (the guard covers the dependencies and what each step reads, a strengthening); tests `tests/test_d147.py`, `test_pipeline.py`, `test_conflicts.py`, `test_absence.py`, `test_anchoring.py`, `test_carry_forward.py`, `test_d136.py`; `docs/methods-approved.json`.

### D148. The DNC Fair Campaign Practices Pledge is added to the demo as a sixth example, shown without the style gate

November 24, 2026. The project lead asked for a loophole review of the Democratic National Committee's Presidential Primary Fair Campaign Practices Pledge, released November 23, 2026, using the tool's principles even though it is not legislation, and then asked Claude to check its work and push it through to the demo, shown like the other pieces of legislation. On the writing style, the project lead directed that the style be bypassed and the pledge kept in the same format as the PDF displays it, for this one time only. Asked whether the demo was only being added to, the lead was told every line that changed and gave approval.

**What the project lead directed.** Summarized above.

**What it changes.** This is an explicit change to the frozen demo (D113), so the frozen tree hashes in `tools/check_demo_frozen.py` move to the new state. The pledge is added as measure `dncpledge`: `demo/texts/dncpledge.json` and `.txt` (the pledge text as the DNC's PDF lays it out, headings and bullets kept), `demo/analysis/dncpledge.json` (13 findings, 5 promises, 9 questions, bigger picture, 10 stakeholder roles, 1 conflict at the level of the institution), and `demo/style/dncpledge.flat.json`, `.pro.json`, `.plain.json`. `demo/build.py` lists the measure and skips the style lint for it alone (`STYLE_EXEMPT`); `demo/public/check_style.py.in` skips it in the public repository's style check (`EXEMPT`). `demo/template.html` says "six" where it said "five", and gains a document kind for a party pledge (`FORCE.party`, "Party rule, not law"; home card label "A party pledge"), styled as the chamber-rule tag is. `demo/legislative-red-team.html` and `public-site/` are rebuilt from these. The internal-id check and the highlight check still run on the pledge, and every highlight is found in its text.

**Scope.** The tool's scope stays U.S. federal legislation (working principle on scope). This entry adds one party document to the demo at the lead's request. It changes no method, prompt or rule of the version 1 software.


### D148. A promise the text may not deliver is stated as a gap, not as broken; D147's choices confirmed

**What the project lead directed.** November 24, 2026, on D147: the project lead directed that the tool not be so definitive as to state that a promise is broken, and that something less definitive be used. On placing conflict findings in the conflicts step, the project lead approved. On the card labels "What could prevent this:" and "Safeguards that would close it:", the project lead approved.

**What changes.** P02 no longer calls such a finding a broken promise or says the sponsors failed. It states what is promised and what the text does or does not do to deliver it, with an example in that form (`api/prompts/P02.txt`). Which verdicts produce such a finding, "paper", "absent" and "contradicted", is put to the lead again after Claude explained that "paper" means the text says it but nothing compels or enforces it.

**What it changes, in which files.** `api/prompts/P02.txt`, `tests/test_d147.py`, `docs/methods-approved.json`.

**Settled the same day.** Asked whether a promise kept only partly also produces a finding, the project lead chose option (b): it does. P02 now returns a finding for every promise whose verdict is "paper", "partly", "absent" or "contradicted". The on-screen names of those verdicts are unchanged ("Stated, but nothing makes it happen", "Only partly", "Not in the bill", "The bill does the opposite" in plain language); "paper" is only the internal tag.

### D149. Two entries carry the number D148

November 24, 2026, written by Claude. Two sessions working the same day each wrote an entry numbered D148: "The DNC Fair Campaign Practices Pledge is added to the demo as a sixth example, shown without the style gate" (committed first, in commit 022f5c5) and "A promise the text may not deliver is stated as a gap, not as broken; D147's choices confirmed" (commit 8318f7b). Both stay as written, because entries in this log are not edited. Where a reference to D148 is about the demo, the DNC pledge or `tools/check_demo_frozen.py`, it means the first. Where it is about P02, the gap wording or `docs/methods-approved.json`, it means the second. New entries continue from D149.

The DNC pledge work reached `main` inside commit 022f5c5, whose message names only a timing test, because the other session's files were in the shared working tree when that commit was made. Its content is as the other session left it and passed every check. From now on Claude stages only the files a commit is about, by name. One test was failing on `main` because of it: `tests/test_intake.py` requires every demo text to have sections or Whereas clauses, and the pledge has neither because it is not a measure of Congress. The test now names the pledge as the one demo document that is not legislation (`NOT_LEGISLATION`) and still holds every bill and resolution to the rule.

### D150. A bill can be opened by its title (M2 step 3.2)

November 24, 2026. The project lead asked Claude to accomplish as many milestones as possible and ship as soon as possible. Roadmap M2 step 3.2 says: "A short or popular title: search the library first, then the Congress.gov titles data. Show the user the matches to pick from rather than guessing." This is engineering under an agreed step, not a method change: it decides how a bill is found, not what the analysis finds.

**What it does.** An input to the bill field that is not a link, a number or a citation, and reads as two or more words, is a title (`identify.TitleGiven`, `identify.looks_like_title`). An input that holds a bill number but does not read as one, such as two Congresses given, is still refused with its reason rather than searched. The server searches GovInfo's official search (`api/title_search.py`) for bills and resolutions whose official title has every word given, and answers 422 with `reason: "choose"` and up to ten matches, one per measure, each with its citation, Congress, the title of its newest text version and that version's date. No match answers `reason: "no_match"`. The Analyze screen shows the matches as buttons; choosing one starts the run from that measure's identifier, through the same route as a number. Nothing is ever chosen for the reader, even when there is one match.

**Claude's choices in this entry, put to the lead.** (1) GovInfo's search is used instead of "the Congress.gov titles data", because the Congress.gov API has no search by title; GovInfo's runs on the same api.data.gov key. (2) The library is not searched first. A measure already in the library is found by the official search too, and choosing it reuses the existing run, as D115 provides for the same text fetched twice. If the lead wants library matches listed first or marked, that is a small change.

**What it changes, in which files.** New `api/title_search.py`, `tests/test_title_search.py`; `api/identify.py` (`TitleGiven`, `looks_like_title`, the refusal wording no longer says title search is not built); `api/fetch_text.py` (`Http.post`); `api/web.py` (`TITLE_SEARCH`, the `choose` and `no_match` answers); `app/src/screens/AnalyzeScreen.tsx` (`matchesIn`, the match list), `app/src/screens/analyzeInput.ts` (the note), `app/src/styles/app.css`; tests in `tests/test_fetch.py`, `tests/web_api_check.py`, `app/src/screens.test.tsx`, `app/src/misc.test.ts`.

**Also in this commit.** `docs/roadmap.md`'s M1 "Done when" line and its gate 2 in "How version 1 is checked" still said every finding must cite a record. D141 (item B1) changed that; both lines now say what gate 2 checks.

### D151. The Ship button lands a change on main and publishes the site

November 25, 2026. Asked to make the Ship button reliably take a change to production, Claude reported that nothing of version 1 is deployed yet (hosting is still open, D34) and asked where production is.

**What the project lead directed.** The project lead stated that deploys go to the legislative-red-team-demo folder, which is a static GitHub page.

**What it does.** A session's Ship button runs `cast flow run change`, which now resolves to this repository's own flow, `.codecast/flows/change.cast`, rather than codecast's library flow, which opens a pull request (D18 forbids one). The flow runs the full check (`tools/line_check.sh`, which first installs the web app's packages in a fresh worktree), an independent review, at most two fix rounds when the review asks for changes, then rebases onto `main` and runs `tools/ship.py`. Version 2 work is refused (D28): when the flow runs the check, `tools/line_check.sh` first runs `tools/ship.py --guard`, which refuses a change holding commits of the `version-2` branch, by id or by the same patch, and a change made in a checkout that is on `version-2` or holds its commits, since codecast replays a session's edits onto `main` before the check and gives them new ids. The ship step checks again for a merge. A plain verify of version 2 work skips the guard, because it lands nothing. The script then pushes `main`, waits for continuous integration on the pushed commit, and only then publishes `public-site/index.html` and `CNAME` to `JamieJoyce/legislative-red-team-demo` when they differ from what is there, waiting until https://legislation.societylibrary.org/ serves the new page. The demo stays frozen (D113): the check fails on any change to `public-site/` the lead has not asked for, so in practice the publish step pushes nothing unless the frozen hashes moved by the lead's request. The fix round is told not to change the method (D140) and to stop and name the decision instead.

**Not covered.** The second address, a personal GitHub Pages site still serves the build from November 14 (git blob `a835b388`) and is not published by the Ship button: it needs the `a personal GitHub account` credential, and whether it should stay is the lead's open question (`docs/where-things-are.md`, section 4). Version 1 itself (`api/`, `app/`) is not deployed anywhere until hosting is decided (D34).

**What it changes, in which files.** New `.codecast/line.toml`, `.codecast/workspace.toml`, `.codecast/flows/change.cast`, `.codecast/flows/change/fix.md`, `tools/ship.py`, `tools/line_check.sh`, `tests/test_ship.py`. `tools/check.py` finds the API's virtual environment in the main checkout's `var/` from a worktree (D123). `.gitignore` ignores codecast's working folders. `CLAUDE.md` repository rule 2 and `docs/where-things-are.md` section 3 describe the button.


### D152. Executive orders are searched live, never downloaded into the corpus

November 25, 2026. Claude listed, among the things blocking launch, a one-click script to download executive orders into the current-law corpus, because the desktop app's workspace could not reach the Federal Register when G2 was to be built (D143 recorded G2 as decided, with the lead's note that executive orders are fine to check).

**What the project lead directed.** The project lead directed that executive orders not be downloaded but searched for live, because new executive orders are released all the time.

**What it decides.** Executive orders are not added to the current-law corpus (`var/corpus/current-law.sqlite`) or to any other stored copy. When the tool checks them, it searches the Federal Register at the time of the run, so an order signed after the corpus was built is still found. The one-click download in Claude's launch list is withdrawn. The Federal Register's public API (`https://www.federalregister.gov/api/v1/`, no key) answers from this Mac; it did not from the desktop app's workspace.

**Still the project lead's, and put to the lead before anything is built.** Which steps search executive orders: the check of a finding that cites one (PL), the search behind a claim of absence (P10), the current law given to the finding steps, or research. How many orders each search may offer one claim (P10 offers 6 United States Code, 4 CFR and 4 Statutes at Large candidates). Whether revoked or amended orders are shown, and how. Whether other presidential documents (proclamations, memoranda) count. Agency guidance, the other half of the D26 question, stays open.

**What it changes, in which files.** `docs/decisions.md` only. No code changes until the questions above are answered.

### D153. Where executive orders are searched, how many, which kinds, and revoked orders

November 25 to 27, 2026. Put to the project lead as the four questions D152 left open, with Claude's recommendation marked on each.

**What the project lead directed.** Asked which parts of an analysis search executive orders live, the lead chose "Check findings citing an EO" and "Absence claims search EOs", and not "Give finding steps related EOs" or "Research may search EOs". The lead then set a limit of 4 executive orders per claim, ruled that revoked orders are not current law and are shown with a label, and chose orders and memoranda as the document types.

**What it decides.**
1. **The check of a finding that cites one (PL).** When a finding names an executive order or a presidential memorandum, the tool fetches that document's text from the Federal Register at run time and checks the finding's statements against it, the way it checks a finding that cites the United States Code: the passage is quoted word for word from the fetched text, read in full, and a separate call judges support at the same strength (gates 6 to 8).
2. **The search behind a claim of absence (P10).** Before the tool says current law leaves something uncovered, it also searches the Federal Register live, and may offer the judge up to 4 executive orders or memoranda per claim, the same as the CFR and the Statutes at Large. The bounded wording of a `none_found` record names the Federal Register search and its date.
3. **Not searched.** The finding steps are not given executive orders up front, and research steps get no Federal Register tool.
4. **Kinds.** Executive orders and presidential memoranda. Proclamations are not searched.
5. **Revoked orders.** An order or memorandum that a later document revoked is not current law: it cannot settle a claim or support a statement of current law. When one comes up, it is shown labeled with what revoked it and when. An amended order counts as current law as amended.

**What it changes, in which files.** Built in the commit that carries this entry's approval in `docs/methods-approved.json`. The files are named there and in that commit.

### D154. Bill analyses run on the project lead's Claude Max accounts first, then the API key

November 27, 2026. The project lead asked that the bill processing jobs run through their Claude Max accounts before charging API costs, without adding sessions to the codecast sidebar. Claude raised that Anthropic's consumer plans are meant for the account holder's own use, and recommended that public runs, once the tool is hosted, use the API key only.

**What the project lead directed.** The project lead directed that every run use Max first. Initially, when the tool goes public, that will be just before the project lead's public demos of the website, so it will still be the project lead's own use. The project lead will say when the tool needs to move to the API.

**What it decides.** Every model call of a bill analysis is sent first through a Claude Max account logged in on this Mac, by way of `cast exec` (one process per call, no codecast inbox card), and goes to the API key only when no Max account has headroom or the call fails on the Max path. The model named for each step (D20, `MODEL_FOR`) and its effort are unchanged: this changes which account pays, not which model answers. Public runs stay on Max first until the lead says otherwise; the lead will say when to move to the API.

**What Claude keeps the same, so results stay comparable.** Each call carries the step's own prompt as the whole of what the model is told, with the agent's tools turned off, so no Claude Code system prompt, tool or project file is added to it. A step that needs web research keeps its search and fetch limits; where the Max path cannot give the same research records the gates need, that step uses the API key, and the commit says which steps those are.

**What it changes, in which files.** The model seam (`api/model.py`) and a new Max client beside `api/anthropic_model.py`; named in the commit that builds it.

### D155. Superseded, partly revoked and reinstated executive orders, and memoranda

November 27, 2026. Building D153, Claude read every note the Federal Register API holds on executive orders (1,575 orders from 1994 on) and memoranda (810) and found four cases D153 did not settle. Each was put to the project lead with Claude's recommendation marked.

**What the project lead directed.** On orders marked "superseded by" (47) or "rescinded by" (4), the lead ruled they are treated the same as revoked. On orders revoked or superseded "in part" (18), where the note does not say which part, the lead ruled they are not current law (Claude had recommended counting them as current law with a label). On orders revoked and later reinstated (5, for example EO 13957), the lead ruled that the latest event decides. On memoranda, for which the Federal Register keeps no revocation record (a revoked memorandum appears only in a later order's note, by date alone), the lead ruled that memoranda are never used (Claude had recommended a date-match check).

**What it decides.**
1. An order superseded or rescinded by a later order is treated as revoked (D153 item 5): not current law, labeled with what superseded or rescinded it and when.
2. An order revoked or superseded in part is not current law: it never supports a statement of current law or settles a claim. It may be shown, labeled with what revoked it in part and when.
3. An order revoked and later reinstated is decided by the latest event, so a reinstated order is current law. The label shows both events.
4. A presidential memorandum never supports a statement of current law or settles a claim, because its status cannot be confirmed from the Federal Register. A memorandum the search finds may be shown, labeled that its status cannot be confirmed. This narrows D153 item 4 in effect: only executive orders carry weight.

**What it changes, in which files.** Built with D153 in the same commit, whose approval in `docs/methods-approved.json` names D153 and D155.

### D156. The Claude Code note on Max calls is accepted; all three Max accounts rotate

November 27, 2026. Building D154, Claude found that a call through Claude Code on a Max account carries about 430 tokens that no setting removes: one sentence saying the model is a Claude agent, the account's email address, and the working folder, platform and date. D154 had said the step's prompt is the whole of what the model is told. Calls ran only on the the first account account, the one with a stored one-year sign-in.

**What the project lead directed.** The project lead accepted the added note, and directed that the jamie and contact accounts be added.

**What it decides.** Max-first stays as built in commit 7514095, with that note on every Max call. The jamie and contact Max accounts join the first account in the rotation once each has a stored sign-in (`cast accounts token`), which only the account holder can create.

**What it changes, in which files.** `docs/decisions.md` only. The rotation already uses every account that has a stored sign-in.

### D157. Every analysis call goes to the API key again, for more calls at once

November 27, 2026. Claude reported that D154's Max path runs at most 8 calls at once, because each is a whole Claude Code process, against 32 on the API key.

**What the project lead directed.** The project lead said they prefer more calls at once so that runs move more quickly, and directed that this be reversed and calls charged to the API so the call limit can be increased.

**What it decides.** D154 is reversed: every model call of a bill analysis goes to the API key, as before D154, with the API path's concurrency (`pipeline.DEFAULT_CONCURRENCY`, 32, or `LRT_CONCURRENCY`). D156's acceptance of the Claude Code note and the account rotation no longer apply while the Max path is off. The Max path stays in the code, off, and `LRT_MODEL_PATH=max` turns it on again.

**What it changes, in which files.** `api/max_model.py` (`default_model` returns the API client unless `LRT_MODEL_PATH=max`), `api/web.py`, `tools/live_run.py`, `api/README.md`, `infra/README.md`, `tests/test_max_model.py`.

### D158. A reinstatement by a later-revoked order leaves the status unclear; the none-found note names only what was not searched

November 27, 2026. Two points from the D153 build, put to the project lead with Claude's recommendation marked.

**What the project lead directed.** On an order reinstated by an order that was itself later revoked (EO 13690: revoked by EO 13807 in 2017, reinstated by EO 14030 in 2021; EO 14030 revoked by EO 14148 and EO 14154 on January 20, 2025), which the D153 build counted as in force by reading only the order's own record, the lead ruled its status unclear. On the none-found note, whose last sentence says the search "did not cover the Statutes at Large" even on a run that searched them, the lead directed that it be fixed.

**What it decides.**
1. When the order that reinstated an executive order (or the order that decides its status under D155 item 3) has itself been revoked, superseded or rescinded, the first order's status is unclear. It may be shown, labeled with each event, including the later revocation of the reinstating order, and it never supports a statement of current law or settles a claim, as a memorandum does not (D155 item 4). The tool looks up the deciding order's own record at run time to find this.
2. The none-found note names only the sources that were not searched on that run, so it never says a source went unsearched when it was searched.

**What it changes, in which files.** `api/federal_register.py` and `api/current_law.py`, with tests; named in the commit that builds it, whose approval in `docs/methods-approved.json` names D158.

### D159. A reinstatement the tool cannot verify leaves the status unclear

November 28, 2026. Two choices the D158 build made without a ruling, put to the project lead with Claude's recommendation marked on the first.

**What the project lead directed.** On an order whose reinstating order cannot be read at run time (the Federal Register has no record of it or does not answer), the lead ruled to keep the status unclear. On an order whose record says it was reinstated by something other than an executive order (free text or a proclamation), which the D158 build left in force under D155 item 3, the lead ruled to mark it unclear.

**What it decides.** An executive order's reinstatement counts only when the tool can look up the reinstating executive order and finds it current. When the reinstating document cannot be read, or is not an executive order, the first order's status is unclear: it may be shown, labeled with each event and why its status cannot be confirmed, and it never supports a statement of current law or settles a claim (D158 item 1).

**What it changes, in which files.** `api/federal_register.py`, with tests; the approval in `docs/methods-approved.json` names D159.

### D160. A bill can be opened by its public law number or a U.S. Code citation (M2 step 3.3)

**Not a project lead decision.** Built November 28, 2026, as engineering under an agreed roadmap step, like D150. The project lead asked Claude to continue building out the milestones for the tool. Roadmap M2 step 3.3 says: "A public law number or U.S. Code citation: map it to the enacting measure through Congress.gov or GovInfo." This decides how a bill is found, not what the analysis finds.

**A public law number.** "Pub. L. 118-5", "P.L. 118-5", "Public Law 118-5", "Pub. L. No. 118-5", "pl-118-5" and private laws ("Private Law 118-1") are read by `identify.parse_law`. Congress.gov's law endpoint (`/law/{congress}/pub/{number}`) answers with the bill that became the law, and the tool opens that bill's enrolled text, the version that became law. Checked live on November 28, 2026: Pub. L. 119-38 opens H.R. 4405 as enrolled, Pub. L. 118-5 opens H.R. 3746 as enrolled, Pub. L. 102-190 opens H.R. 2100 as enrolled, and Pub. L. 101-336 opens S. 933 as enrolled.

**A U.S. Code citation.** "5 U.S.C. 552", "5 USC 552(b)(3)", "42 U.S.C. sec. 2000e-2" and "usc-5-552" are read by `identify.code_citation`; a subsection is read as its section. A Code section is usually the work of several laws, which its source credit lists. The answer is the same "choose one" answer as a title (D150): every public law the credit names, newest first, each with its date, its Statutes at Large page and the parts of it the credit cites. The law listed first in the credit is marked "Listed first in the section's source credit." Choosing one opens it as a law number. Nothing is chosen for the reader. The credits come from the Code's own XML at the corpus's release point, kept in a new table of the current-law corpus (`tools/build_corpus.py --add-credits`, 59,779 sections; 13,331 of them name no numbered public law, for example a section from the Revised Statutes, and are refused with that reason).

**Two defects found and fixed while building it.** (1) For an enacted bill, Congress.gov often lists the enrolled version with no date, so the newest dated version was an earlier one: Pub. L. 119-38 first opened H.R. 4405 as received in the Senate. A law number now prefers the enrolled version. (2) Bill text from before the 103rd Congress (1993) is published on Congress.gov under file names without the Congress ("BILLS-hr5006eas.htm"), which the fetcher did not recognize, so a bill from the 101st or 102nd Congress was refused as having no text. Those names are now read.

**Claude's choices in this entry, put to the lead.** (1) A Code citation lists every law in the source credit rather than picking "the enacting measure", because the first law in a credit is often not the one a reader means: 5 U.S.C. 552 opens with Pub. L. 89-554, which recodified title 5, not the Freedom of Information Act itself. (2) Laws are listed newest first. (3) A bill given by its number, rather than its law number, still opens the newest dated version (D115), so "H.R. 4405" opens the version received in the Senate, not the enrolled text. Whether a bare bill number should also prefer an enrolled version when one exists is the lead's call; it changes which text is analyzed.

**What it changes, in which files.** `api/identify.py` (`LawWanted`, `parse_law`, `resolve_law`, `CodeCitationGiven`, `code_citation`, `LEGACY_PACKAGE`, `Wanted.prefer`, `Resolved.legacy_package_id`); `api/fetch_text.py` (a law number resolved before confirming; older file names accepted); new `api/code_citation.py`; `api/web.py` (`CODE_LOOKUP`, the `choose` answer for a citation); `tools/build_corpus.py` (`credit_laws`, `parse_usc_credits`, `add_credits`, `--add-credits`); `app/src/screens/AnalyzeScreen.tsx` (a choice can carry a note), `app/src/screens/analyzeInput.ts` (the note under the field); `docs/current-law-corpus.md`, `docs/roadmap.md`; tests in new `tests/test_law_and_code.py`, `tests/test_fetch.py`, `tests/web_api_check.py`, `app/src/screens.test.tsx`, `app/src/misc.test.ts`.

### D161. A bill that became law is analyzed in the text that became law

November 28, 2026. D160 put to the project lead that a bill given by its number opened the newest dated version (D115), so for a bill that became law it opened an earlier text, such as H.R. 4405 as received in the Senate rather than as enrolled, and recommended the enrolled text instead.

**What the project lead directed.** The project lead directed that when a bill has become law, the text analyzed be the text that became law.

**What it decides.** When Congress.gov lists a law that a bill became, the tool analyzes that bill's enrolled text, however the bill was given: by its number, a link, a title match, or its law number (D160). A bill that has not become law still opens its newest dated version (D115); an enrolled bill can be vetoed, so being enrolled alone is not enough. Checked live on November 28, 2026: "H.R. 4405" and a congress.gov link to H.R. 3746 (118th Congress) open their enrolled text, and "S. 5653", not law, opens its introduced text as before.

**Claude's choices in this entry, put to the lead.** (1) A version the reader names on purpose (for example a link to the introduced text, or "H.R. 4405 rds") is still the one analyzed, because they asked for it. (2) When Congress.gov is down and GovInfo confirms the bill instead (D115), whether it became law cannot be read, so GovInfo's newest version is used, as before.

**What it changes, in which files.** `api/identify.py` (`confirm` reads the bill's `laws` and prefers the enrolled version), `tests/test_law_and_code.py`, `docs/roadmap.md`.


### D162. A link to a news page is not read for bills (M2 step 3.4 narrowed)

November 30, 2026. Roadmap M2 step 3.4 said: "A link from congress.gov, govinfo.gov, house.gov, senate.gov or a news page: read the identifier from the link where it is there; otherwise read the page for a bill number and confirm it." Claude built reading any page for the bills it names, on a branch that was never merged, and put two method questions to the project lead about it (how many bills a page may show, and which Congress a written bill number belongs to). The project lead asked why the tool reads pages at all; Claude recommended dropping it.

**What the project lead directed.** The project lead directed that reading news pages be cut. Users must enter the name of a bill, a bill number, or a link from those websites, not a news source.

**What it decides.** The tool does not read news pages, press releases or any other page for the bills they name. A reader gives a bill's name (title), its number, or a link from the sites the roadmap step names, and not a link to a news source. The two method questions about reading pages fall away. A link to any other site is refused with a reason asking for the bill's number, its title or a congress.gov link, as the live tool already does (D115).

**Still open, put to the project lead.** (1) Whether the websites the lead referred to include house.gov and senate.gov. Their pages, such as a member's press release or a roll call vote, rarely carry the bill in the link, so supporting them means reading the page, which raises the same two method questions. Until answered, they stay refused, as now. (2) Whether limiting input to a bill's name or number is meant to remove the public law number and U.S. Code citation entries that are live (D160). Until answered, they stay, as last decided.

**What it changes, in which files.** `docs/roadmap.md` (step 3.4), `docs/platform-plan.md` (the link row). The page-reading code on branch `codecast/change-ct-103272` is not merged; no live code changes.

### D163. Links to house.gov and senate.gov pages open the bills they name; law numbers and Code citations stay

November 30, 2026. D162 left two questions open: whether the websites the project lead named include house.gov and senate.gov, and whether opening a bill by its public law number or a U.S. Code citation (D160) stays.

**What the project lead directed.** On the second question, the project lead decided to keep both ways of opening a bill, by public law number and by U.S. Code citation. On the first, the project lead approved finding legislation from the House and Senate websites.

**What it decides.** (1) A link to a page on house.gov or senate.gov (including their subdomains, such as a member's site or clerk.house.gov) is read for the bills it names, and the reader chooses one. A link to any other site except congress.gov and govinfo.gov is still refused (D162). (2) A public law number and a U.S. Code citation stay as ways to open a bill (D160).

**Still open, put to the project lead.** Reading a page brings back two method questions D162 had set aside: how many bills one page may show, and which Congress a bill number written without one belongs to. The page reading is not merged until they are answered.

**What it changes, in which files.** `docs/roadmap.md` (step 3.4), `docs/platform-plan.md` (the link row). The page-reading code (branch `codecast/change-ct-103272`) is to be limited to house.gov and senate.gov before it is merged.

### D164. A house.gov or senate.gov page is read for bill numbers and bill names; every bill found is shown

November 30, 2026. D163 left two method questions open, and building the reading raised a third. Claude tested the reading on 42 recent press releases from 9 senators' and representatives' websites: a bill number or a link to a bill was found on 2 of them, because press releases name a bill by its title ("The FOIA Clarification Act", "Housing Retention Act of 2026", "The Illegal War Refund Act"). Run through the title search (D150), a new bill's name found exactly that bill (H.R. 10498, H.R. 10968), while a law mentioned in passing ("Privacy Act", "Freedom of Information Act", "One Big Beautiful Bill Act") brought back 10 unrelated bills each.

**What the project lead directed.** Asked what the tool should read on a house.gov or senate.gov page, the project lead directed that it read bill numbers and bill names. The project lead accepted all of Claude's recommendations to show every bill found and to read a number written without a Congress as the current Congress, offering the page's Congress too. The project lead also accepted Claude's recommendation to offer, for a bill's name, only measures whose title is that name.

**What it decides.**
1. A house.gov or senate.gov page is read for links to bills on congress.gov or govinfo.gov, for bill numbers written in its words, and for bills' names written in its words (a run of capitalized words ending in "Act", perhaps with a year).
2. Every bill found is shown. There is no cap on how many numbers are looked up or how many choices are shown.
3. A bill number written without a Congress is read as the current Congress. When the page names exactly one Congress and it is another, that Congress is offered too. Each choice says where its Congress came from ("Named on the page, which says the 118th Congress." or "Named on the page without a Congress; read as the current one, the 119th.").
4. A bill's name is looked up with the title search, and only measures whose title is that name are offered, ignoring case, punctuation, a leading "The", a closing year ("of 2026") and a lead-in before a colon. A name that finds no such measure is said in the answer ("It also names the Privacy Act, but no bill with that title was found."), not dropped silently.

**Claude's engineering choices in this entry.** (1) A name read off the page can take in words before it ("Senator Cornyn's FOIA Clarification Act"), so its shorter forms are tried in turn, longest first, until one has a measure with that title. (2) The lookups for one page run 4 at a time, so a page naming many bills is answered in the time of a few, and a GovInfo search answered 429 (too many requests) is asked again up to 3 more times, waiting longer each time; every lookup still runs. Checked live on November 30, 2026 with the server's key: Representative Khanna's release gave H.R. 10498, Representative Pelosi's gave H.R. 10968, Senator Grassley's gave S. 3525 (linked from the page), and Senator Cornyn's gave H.R. 1 (the One Big Beautiful Bill Act) and said that the FOIA Clarification Act matched no bill's title, its text not yet being published; each page took 1 to 4 seconds. (3) A redirect from a house.gov or senate.gov page to any other site is refused, so the page read is always on those sites. (4) With no cap, a page naming very many bills spends that many requests of the api.data.gov key's hourly allowance (5,000 an hour); none of the 42 press releases named more than one.

**What it changes, in which files.** `api/page_link.py` (house.gov and senate.gov only, names, no caps, both Congresses), `api/identify.py` (`chamber_site`; any other site refused), `api/title_search.py` (`search` takes a `limit`), `api/web.py` (the `choose` answer carries `unmatched`), `app/src/screens/analyzeInput.ts` (the note under the field), tests in `tests/test_page_link.py`, `tests/test_fetch.py`, `tests/web_api_check.py`, `app/src/misc.test.ts`, `app/src/screens.test.tsx`; `docs/roadmap.md`, `docs/platform-plan.md`, `docs/spec-live-analysis.md`.

### D165. An uploaded or pasted text is matched to official versions section by section, exactly, after printing details are removed (M2 step 5)

November 30, 2026. Roadmap M2 step 5 said a near match is "measured section by section" without saying how alike two texts must be. Claude measured real copies on November 30, 2026, by word order over the whole text: two copies of the same official version came out 97.5% alike (H.R. 4405 as enrolled, the XML file against GPO's plain text file) and 99.9% alike (H.R. 3746 as enrolled), and two different versions came out 99.9% alike (H.R. 3746 as passed by the House against as enrolled) and 95.7% alike (H.R. 4405 as introduced against as enrolled). The differences between copies of one version were printing details, such as the Government Publishing Office's banner line and the signature lines. So no single whole-text percentage tells "the same version" from "another version". Claude recommended removing the printing details, calling a text the same version only when every section's words match, and otherwise naming the closest official version and the sections that differ, with no percentage cutoff.

**What the project lead directed.** The project lead accepted Claude's recommendation to strip printing details.

**What it decides.**
1. Before an uploaded or pasted text is compared with an official version, printing details that are not part of the measure are removed from both: the printer's banner and page lines, the line numbers, and the signature and attestation lines.
2. The comparison is section by section. A text is the same version as an official one only when every section's words match exactly after that removal. There is no similarity percentage and no cutoff.
3. When no official version matches exactly, the reader is told the closest official version and which sections differ from it, for example "matches H.R. 4405 as passed by the House, except sections 3 and 5". A single changed word makes a section differ, and the reader is shown which section.

**Claude's engineering choices in this entry, measured November 30, 2026.** GPO's XML file and plain text file of one version (H.R. 4405 as introduced, as passed by the House and as enrolled; S. 5653 as introduced; H.R. 1 as passed by the House and as enrolled) differ in more than the banner and signatures: capitals in headings, quotation marks around defined terms, a word broken across a line ("rights-of- way"), spacing around ".--", and in H.R. 4405 whether "(CSAM)" opens a line. So "a section's words" are compared as its letters and digits in order, ignoring capitals and punctuation, with every label and heading. With that, every section of every version above matched between its two files, except two sections of H.R. 1 (a formula with a Greek letter, and a table GPO's plain text prints with its columns in another order), so each version is compared as both files and matching either counts. The front matter before the long title (the banner, the Congress and session lines, the sponsors, the referral, and the "A BILL" or "AN ACT" line) is not compared: it differs between versions of a bill passed unchanged. The long title is compared like a section, since it is part of the measure and not a printing detail; a pasted text with no long title is not told it is missing (corrected after independent review, November 30, 2026: the first build dropped the long title too, wider than point 1 above). The attestation is cut only where its whole printed shape is found: "Attest:" followed by "Clerk." or "Secretary." (with the "Passed the ..." line before it), or the enrolled signature lines when nothing else follows them (corrected after the same review: the first build cut at any line reading "Speaker of the House of Representatives.", so a sentence wrapping onto such a line ended the comparison and a changed amount later in the bill was called the same version). These rules are guarded by `tools/check_methods.py` under this entry. The three versions of H.R. 4405 have the same words in every section; among versions with the same words the enrolled one is opened (D161), else the newest, and the others are named. "Closest" is the version sharing the most sections, the newer on a tie. Two errors this comparison found were fixed: a wrapped line of GPO plain text beginning "section 6." or "section 3809.5 of title 43" was read as a new section of the bill (S. 5653: three false sections, which also misplaced the text the analysis reads), and the XML converter wrote "12½ percent" as "121/2 percent" (H.R. 1 as enrolled, section 50102). Checked live: H.R. 4405's plain text, its XML, and a copy with no header each matched it; with one word changed in section 3 the answer was "differs in section 3"; an unrelated draft matched nothing. A bill's versions are fetched once and their section words kept, after which a comparison takes under a second; the first comparison of H.R. 1 (about 1,000,000 characters, several versions) took 29 seconds.

**What it changes, in which files.** `api/version_match.py` (new), `api/web.py` (`POST /analyses` compares pasted text and answers with `match`), `api/intake.py` (a section heading begins with a capital), `api/bill_xml.py` (fractions), `tests/test_version_match.py` (new), `tests/web_api_check.py`, `tests/web_amend_check.py`, `tests/store_db_check.py`, `docs/roadmap.md` (M2 step 5), `docs/spec-live-analysis.md`. Not yet built: showing the answer on screen, which waits on a mockup.

### D166. Who sees an analysis, and when an account is needed; reader-supplied text is private until the reader publishes it

November 30, 2026. The roadmap's open decisions "Access" (whether analyses are public by default and whether running a new analysis needs an account) and "Unmatched uploads" (the plan's proposal: analyze text that matches no official version as user-supplied with the same engine, and never merge it into the official record) were put to the project lead, with a third, "Reviewers" (who staffs the review queue for findings about named people, roadmap M2 step 10).

**What the project lead directed.** On access, the project lead directed that existing analyses be public by default. Running a new bill needs no account, since it is public by default, and the reader only pays its cost; a reader who marks an analysis private needs an account. On text that matches no official version, the project lead agreed that it be treated as reader-supplied, not mixed into the official record, and not offered for public posting until after the analysis is performed. Reader-supplied text has no private or public choice at the start; the screen simply says it is private by default. After the analysis, the reader is offered an option to publish it to the public library. On reviewers, the project lead said they were not sure anyone needs to review these findings.

**What it decides.**
1. An analysis of an official bill is public by default. Running one needs no account, only payment of its cost.
2. A reader who marks an analysis of an official bill private needs an account.
3. Text that matches no official version is analyzed as reader-supplied text, with the same engine, and is never mixed into the official record.
4. Reader-supplied text is private by default. The analyze screen offers no public or private choice for it before the analysis; it says the analysis is private by default. After the analysis is finished, the reader is offered the option to publish it to the public library. This replaces the checkbox the analyze screen has shown since D105 ("Add the finished analysis to the public example library"); the offer after the analysis, which already exists, stays.

**Still open, put to the project lead.** (1) Reviewers: the words above are not yet a ruling. Whether M2 step 10's hold before publication for findings naming a living person is dropped, and with it the milestone check "Findings about named people wait in the review queue before publication". Until answered, nothing changes: the queue is not built and, per D80 and D119, nothing is held back waiting for it. (2) Whether a reader uploading their own text needs an account, since it is private by default and point 2 ties private analyses to accounts. Until answered, reader-supplied text is run as now, without an account, reachable only by its unguessable link.

**What it changes, in which files.** `docs/roadmap.md` (Open decisions: Access, Unmatched uploads and Reviewers; M2 steps 3.6 and 7); `app/src/screens/AnalyzeScreen.tsx` (the start checkbox is replaced with "private by default" words, after the project lead sees a mockup); accounts (M2 step 7) when built.

### D167. No hold before publication for findings about named people; private drafts need an account; the two screens are approved

December 10, 2026. Three questions left open by D166 were put to the project lead again: the two screen mockups (the analyze screen saying "Private by default" in place of the library checkbox, and a note at the top of an analysis of pasted text saying it matched an official version, differed from one, or matched nothing), whether M2 step 10's hold before publication for findings naming a living person is dropped, and whether a reader pasting their own draft needs an account.

**What the project lead directed.** The project lead noted that they had already given direction on findings about named people, said the mockups were fine, and, on accounts, said that they and the project's clients are concerned about data privacy and that accounts are needed for non-public drafts. Earlier the same day, the project lead asked why work had stopped, said they had not asked for anything to be held, and directed Claude to proceed.

**Claude's error, recorded.** The named-people question had been answered. D80, November 17, 2026: the project lead directed that the tool be precise about names. D119, November 18, 2026: the project lead pointed out that they had already decided this. Claude put it to the project lead again in D166 instead of applying those rulings to M2 step 10.

**What it decides.**
1. Nothing about a named person, a conflict of interest or an inferred interest is held back from readers waiting for review. M2 step 10 keeps what it says about reports: a reader can report a problem with any finding, reports go to the project lead, and a confirmed error becomes a test case and, where it shows a gap in method, a change to the method. The milestone check "Findings about named people wait in the review queue before publication" is removed, and so are the same holds in M5 step 9.7 and M6 step 4.2. M6's correction and takedown process (step 4.4) stays.
2. Reader-supplied text, which is private (D166), is analyzed only for a reader who is signed in to an account. The project lead's dictated message is read as requiring accounts for non-public drafts (inferred from a dictated message; the stated reason is that the project lead and the project's clients are concerned about data privacy). Pasted text that is an official version, word for word in every section (D165), is that official bill, is public, and needs no account (D166 point 1).
3. Until accounts are built (M2 step 7, built next), the server refuses to analyze reader-supplied text, and says why. Before this ruling it ran without an account, reachable only by its unguessable link (D166).
4. The two mockups are built as shown. The analyze screen's note gains two facts that follow from the rulings and were not in the mockup: that a private draft needs the reader to be signed in, and that a text matching an official bill word for word is analyzed as that bill, publicly.

**What it changes, in which files.** `api/web.py` (reader-supplied text needs an account), `app/src/screens/AnalyzeScreen.tsx` (the note replaces the checkbox), `app/src/result/` (the note on the result of pasted text), their tests, `docs/roadmap.md` (M2 steps 5, 7 and 10 and the milestone check, M5 step 9.7, M6 step 4.2, Open decisions: Access and Reviewers, Where things stand), `docs/spec-live-analysis.md`.

### D168. Sign-in links are sent from a Society Library mailbox, not a paid email service

December 10, 2026. Accounts (roadmap M2 step 7, needed since D167) sign readers in with a single-use link sent by email. Claude first proposed a paid sending service (Postmark, Amazon SES or Resend). The project lead asked whether a purchase was really necessary or whether the project could write its own program for it. Claude answered that the sending code is the project's own either way, that mail sent straight from a server is commonly put in spam or refused, and that the Society Library's existing email could carry it at no new cost.

**What the project lead directed.** The project lead confirmed that the Society Library uses Google Workspace, then said they would create the mailbox no-reply@societylibrary.com.

**What it decides.** Sign-in links are sent through Google Workspace's mail server as no-reply@societylibrary.com, by the tool's own code (Python's standard `smtplib`), with nothing purchased. The mailbox's app password lives in the untracked file `.lrt-mail-password` or the environment variable `LRT_MAIL_PASSWORD`, read only when a message is sent (D120), never committed or printed. Google limits how much one mailbox sends a day; if sign-ins outgrow it, a paid service replaces the mail server by configuration, and that purchase is the project lead's to make.

**What it changes, in which files.** `.gitignore` (`.lrt-mail-password`), `api/keys.py`, the sign-in code of M2 step 7 when built.

### D169. Readers sign in with an emailed link and stay signed in; the sign-in screens are approved; radio buttons drawn as standard

December 10 and 11, 2026. Claude showed screenshot mockups of signing in (a box on the analyze screen when a reader who is not signed in starts a draft, a "Check your email" page with the email, and a "My drafts" page), then the whole analyze screen with the box in place, and asked whether returning readers sign in with an emailed link or a password.

**What the project lead directed.** On the screens, the project lead approved them, apart from the radio buttons, which still needed fixing. Earlier, the project lead had said the radio buttons were not clear: they should be more obvious and standard, matching the app's look, because with both options colored it was hard to tell which one was selected. On how readers sign in, the project lead approved the emailed link.

**What it decides.**
1. A reader signs in with a single-use link emailed from no-reply@societylibrary.com (D168). There are no passwords, so the tool stores none.
2. The three screens are built as shown: the sign-in box on the analyze screen, shown only when a reader who is not signed in starts text that is not an official bill; the "Check your email" page; and "My drafts", reached from the top bar, which shows who is signed in and a way to sign out. After signing in the reader returns to the analyze screen with their text and choices as they left them.
3. Claude's engineering numbers, labeled as Claude's: a link works once, for 15 minutes; a reader stays signed in on that browser for 30 days. Both are common lengths for this kind of sign-in, not measured, and the project lead may change them.
4. Radio buttons are drawn by the app as standard ones: an empty circle when off, a filled dot when on, in the app's colors. On this page the browser had drawn the unselected one filled too.

**What it changes, in which files.** `app/src/styles/app.css` (radio buttons), and the accounts of M2 step 7: `api/accounts.py`, `api/mailer.py`, `api/web.py`, the schema, the app's sign-in screens, their tests, `docs/roadmap.md`, `docs/spec-live-analysis.md`.

### D170. On the demo site, an example opens on its full analysis, not step by step

**What the project lead directed.** December 11, 2026: the project lead asked that when someone explores one of the example pages, the first page shown be the analysis page rather than the step by step page, and that the change then be pushed to production.

**What changes.** The demo is frozen (D113) and changes only at the project lead's explicit request, which this is. In `demo/template.html` three defaults move from step by step (`walk`) to the full analysis (`dash`, opening on its overview tab): clicking an example's card, a link to an example that names no view (`#efta`), and the starting view of a reader with no saved choice. The "Step by step" and "One page summary" links under each example still open those views, a reader's own saved choice is kept, and the tour still shows step by step at its own stop. Checked in a simulated browser on the built page: the card opens `#efta/analysis/overview`, the "Step by step" link opens `#efta/step-by-step`, and `#efta` opens the full analysis.

**What it changes, in which files.** `demo/template.html`, rebuilt into `demo/legislative-red-team.html` and `public-site/`; `tools/check_demo_frozen.py` (the new frozen trees); `tests/test_front_page.py` and `tests/test_addresses.py` (the default they pin); the public repository `JamieJoyce/legislative-red-team-demo` (`index.html`).

### D171. Readers' problem reports on findings go to the project lead's email address and no-reply@societylibrary.com (M2 step 10)

December 11, 2026. Claude asked the project lead which email address should receive readers' problem reports on findings (roadmap M2 step 10: "A reader can report a problem with any finding, and reports go to the project lead").

**What the project lead directed.** The project lead named the project lead's email address and no-reply@societylibrary.com as the addresses to receive reports.

**What it changes.** `api/web.py` `REPORTS_TO` holds both addresses as the default; `LRT_REPORTS_TO` overrides it on another server or in tests. Each report is stored, then emailed to both. An account signed in with either address can list every report (`GET /reports`). `api/reports.py` says so. Whether report emails are limited per hour was a separate question, answered in D172.

### D172. Every problem report is kept; at most 20 report emails go out an hour (M2 step 10)

December 11, 2026. The review of the reports server work found that anyone could send reports without limit, each one emailed, which could flood the project lead's inbox and use up the sending mailbox's daily allowance (about 2,000), stopping readers' sign-in emails too. Claude asked the project lead whether every report should be emailed, with three options: limit the emails and keep every report (recommended), a digest email, or no limit.

**What the project lead directed.** The project lead chose to limit the emails and keep every report, the recommended option.

**What it changes.** `api/reports.py` `EMAILS_PER_HOUR = 20`, across the whole site: past that, a report is still stored and listed (`GET /reports`) but not emailed. The number 20 is Claude's estimate, labeled as such in the code: it was the example in the option the project lead chose, enough for a busy hour of real reports and a small share of the mailbox's allowance. `api/web.py` checks it before emailing; tests in `tests/web_api_check.py` and `tests/store_db_check.py`.

### D173. Problem reports go to no-reply@societylibrary.com only

December 11, 2026, later the same day as D171. The project lead removed one of the two addresses D171 gave.

**What the project lead directed.** The project lead asked that the project lead's email address be removed.

**What it changes.** `api/web.py` `REPORTS_TO` is `no-reply@societylibrary.com` alone, so each report is emailed there and only an account signed in as that address can list reports (`GET /reports`). The test in `tests/web_api_check.py` holds it; `docs/roadmap.md` M2 step 10 says so. D171 stays as written.

### D174. A friendlier message for an analysis a reader cannot open, and a "Sign in" link in the top bar

December 11, 2026. After testing saved amendments, Claude reported that a signed-out reader opening a private draft saw only "no such analysis", and that the top bar offered no way to sign in, so a reader coming back for their drafts had no way in unless they pasted private text.

**What the project lead directed.** The project lead approved changing the wording to make it friendlier and clearer, asked for a mockup of a sign-in link in the header, and asked that the note be added.

**What it changes.**
1. `app/src/account/AccountScreens.tsx` `CannotOpen`, used by `RunPage` in `app/src/App.tsx` when the server answers 404. It opens "We can't open this analysis." A reader who is not signed in is told that their own private draft opens once they sign in with the email that made it, is given the sign-in box there, and is told that a link someone sent may be to a private analysis or may be incomplete. A signed-in reader is told which email they are signed in with, that the analysis may be another email's private draft or the address may be wrong, and where their own drafts are. The server still answers the same for a draft of another account and for an address that names nothing, so the message names both and says neither.
2. The top bar shows "Sign in" to a reader who is not signed in (`SignedInTag`), leading to a sign-in page at `/sign-in` (`AskForLink`), which returns them to the page they were on. Shown to the project lead as screenshots before shipping, as rule 7 of the project guide requires; it ships only once they approve it.
3. The sign-in box carries its own sheet colors (`app/src/styles/app.css` `.signin-box`), so its words read on the page itself as they do on the analyze form; found while making the screenshots, when they were white on white.
4. The note the project lead asked to add is held until Claude confirms which note the project lead meant.

### D175. A private draft is shared with named people by email, and the owner can take it back

December 11, 2026. Prompted by the new "We can't open this analysis" message (D174), the project lead asked for a way to share a private draft with others, with the access revocable. Claude laid out sharing by email and sharing by a secret link, and recommended email, resting on the project lead's concern in D167 that they and the project's clients care about data privacy. The card said that people a draft is shared with could read it and ask for amendments, each request one model call.

**What the project lead directed.** The project lead chose sharing with named people by email, the recommended option.

**What it changes.**
1. `api/shares.py` and `api/schema/016_draft_shares.sql`: the owner of a private draft shares it with an email. Whoever signs in with that email opens the draft, reads it and asks for amendments, as the card described. Only the owner shares, removes, or publishes to the library (`api/web.py` `owned`, `own_draft`; publishing by anyone else is refused with 403). Removing a person takes the access away at the next request. An analysis with no owner, such as an official bill, cannot be shared because anyone with its address already opens it.
2. The person added is emailed (`shares.notice`): who shared it, its title, and its address, with a note that they sign in with that email and that there is no password. Sharing again with the same email sends nothing. Claude's engineering number, labeled in the code: at most 20 shares an hour from one account (`SHARE_EMAILS_PER_HOUR`), so the email cannot be used to mail strangers in bulk.
3. The app (`app/src/account/SharePanel.tsx`): "Who can open it" on the owner's draft, with each person and Remove, and an email field with Share; "Shared with you" on a draft someone shared with the reader, in place of the publishing controls; and a "Shared with you" list on My drafts. Shown to the project lead as screenshots before shipping, as rule 7 of the project guide requires.
4. Words that said only the owner can open a draft now say the people they share it with can too: the My drafts heading, and "This draft is private." on the owner's draft, where the sharing panel says who can open it.

### D176. A finished analysis has no strip of findings across the bill; the D174 and D175 screens approved

December 11, 2026. Looking at a finished analysis, the project lead sent a screenshot of the strip above the full analysis that showed "90 findings across the bill" as marks along one bar.

**What the project lead directed.** The project lead directed that this graph be shown only while an analysis is being conducted, and not once an analysis is finished. The project lead approved the other screenshots for D174 and D175. On the note held in D174 item 4, the project lead said they had lost track of it and that it should be disregarded.

**What it changes.**
1. The strip of findings is drawn only on the live screen while an analysis runs (`app/src/live/LiveScreen.tsx`). The finished analysis, in every place it opens (a run, a library entry, the development fixtures), has none: `ResultStrip` and `measureTicks` are removed from `app/src/result/ResultScreen.tsx`, and `MeasureView` no longer takes a strip. A test in `app/src/result/measure/measure.test.tsx` holds it.
2. The screens of D174 (the "Sign in" link and the "We can't open this analysis" message) and D175 (sharing) are approved as shown.
3. D174 item 4, the note the project lead had asked to add, is set aside: nothing is built for it.

### D177. The front page is reworked from scratch, explored first; the library gets a search bar and lists newest first

December 11, 2026. Claude asked which analyses the front page should show as examples (the tool's own library, started by running the demo's example bills; the demo's six; or both), recommending the library. The project lead answered with a different direction.

**What the project lead directed.** The project lead directed that the front page be reworked entirely. They asked whether it could have an animated opening, what would effectively convey that the brand applies AI to look for gaps, loopholes and similar weaknesses in legislation, and whether it could include some 3D, responsive web design, and asked that these be explored. For the library itself, the project lead asked for a search bar and a listing by most recent.

**What it changes.**
1. Roadmap M2 step 8.1, "Home with the guided tour", is no longer a port of the demo's front page. The front page is designed anew, starting with an exploration of animated openings, some in 3D and responsive to the reader, shown to the project lead as working pages before anything is built into the tool. The guided tour waits on the new front page.
2. The public library gets a search bar, and lists its analyses newest first.
3. No example bills are run through the tool to fill the library: the card's paid batch was not chosen.

### D178. The new front page replaces only the demo's home page; every other demo page is kept

December 12, 2026. While reviewing the sixteenth round of the front page mockup (D177), the project lead asked that the other pages of the demo site (legislation.societylibrary.org) not be lost when the new front page is chosen.

**What the project lead directed.** The project lead pointed out that the demo site, legislation.societylibrary.org, has other pages not shown in the mockup, such as the methods and pattern library pages, and asked that a note be made that once a front page design is chosen, those pages already built are not removed.

**What it changes.**
1. The front page designed under D177 replaces only the demo's home page (`homeHTML`). It does not remove or stand in for any other page.
2. Every other page of the demo stays in the plan for version 1, as `docs/demo-parity.md` already lists them: the Knowledge base with its ten tabs (weakness patterns, official standards, method, follow-up questions, two-sided patterns, conflicts of interest, source index, measure types, question types and glossary), the Method, Examples, Analyze a measure and the guided tour.
3. The new front page's top bar must link to these pages once they are in the tool. The mockup's top bar (How it works, Library, Sign in, Analyze a bill) is not the final set of links.

### D179. The front page names U.S. federal law as today's coverage and says more countries come later, naming none

December 12, 2026. The project lead asked whether the front page figure "510,719 sections of federal law" meant U.S. law, believing the index to be mostly U.S. and Canadian law, and suggested saying which countries come later. Claude checked: all 510,719 sections of the current-law corpus are U.S. federal (U.S. Code 59,779, Code of Federal Regulations 227,246, Statutes at Large 223,694), all 66 sources of the knowledge index are labeled United States or U.S. federal, and no Canadian law is in it. The front page mockup was corrected to "sections of current U.S. federal law". Claude asked whether the page should name other countries, since no plan for them exists in the roadmap or this log.

**What the project lead directed.** The project lead decided that the page should say more countries will come later, without naming any.

**What it changes.**
1. The front page states its coverage as U.S. federal law today and adds "More countries later." It names no country and no date.
2. This is not a decision to add any country. Which countries, if any, and when, stays open and unplanned until the project lead decides it.

### D180. The Knowledge base, Methodology and sources pages, and the guided tour are built right after the front page

December 12, 2026. The project lead asked that every page in the demo's top bar (legislation.societylibrary.org) also be in the full tool, with a sign-in page. Claude reported that only Analyze, the Library (in place of the demo's Examples) and Sign in exist in the tool. Of the rest, the guided tour was a scheduled step waiting on the front page; the Methodology and sources pages were a roadmap step marked "Not to be built yet" (D126); and the Knowledge base had no roadmap step at all. The project lead asked whether these were really scheduled and whether the content could be pulled from the demo. Claude answered that they were not scheduled, and that most of the demo's layout and text carries over but its pattern list (332 patterns, against the tool's 533) and its Method tab (13 steps, against the analysis's 16) are out of date and should be read from what the tool uses now.

**What the project lead directed.** The project lead decided that these pages be built right after the front page.

**What it changes.**
1. `docs/roadmap.md` M2 step 8 gains 8.7, the Knowledge base with the demo's ten tabs, built right after the front page.
2. Step 13 (the Methodology page and the separate sources page, D126) is no longer "Not to be built yet"; it is built right after the front page with the Knowledge base and the guided tour.
3. These pages take the demo's layout and text but read the tool's current pattern library, index and method, not the demo's frozen copies, so their counts match what the tool uses (D126).
4. Each new screen is still shown to the project lead as a mockup before it is built.

### D181. The front page has a clear "Take the tour" button that runs the demo's original tour; no tour of the front page itself

December 12, 2026. Claude had added a five-step tour of the new front page to the mockup, ending with a hand-off into an example analysis.

**What the project lead directed.** The project lead said the original tour was much better, because it walks people through the analysis and the step by step view and so shows what the tool actually looks like, and that a tour of the front page does not make much sense. They asked for a more obvious button or section to take the tour, which should go straight into the original tour designed to take people through the tool itself.

**What it changes.**
1. The front page has no tour of its own. A prominent "Take the tour" button under the Analyze box, and the "Take the tour" links in the top bar and footer, start the demo's original thirteen-step tour through an example analysis (`TOUR` in the demo), ported into the tool (roadmap M2 step 8.1, D180).
2. The tour's steps are the demo's, except where they describe the demo itself rather than the tool: its last step says the reader's own measure "is not live yet", which is no longer true, and its first step sits on the demo's old home page. Those two get new wording, shown to the project lead before they are built.
3. Whether the tour still opens by itself for a first-time visitor after five seconds (D87) is unchanged by this entry; D87 stands until the project lead says otherwise.

### D182. "Take the tour" starts the original tour at step 2, "Pick your reading level", and skips the welcome on the old home page

December 12, 2026. With D181 in the mockup, "Take the tour" opened the demo, whose tour begins on the demo's old home page.

**What the project lead directed.** The project lead asked that selecting "Take the tour" jump directly to the step that begins with picking a reading level, which they believed is step 2 of 13, and continue the tour from there, showing the features of the analysis tool, including the step by step view and the summary page.

**What it changes.**
1. In the tool, "Take the tour" opens an example analysis and starts the demo's tour at its second step, "Pick your reading level", then runs on through the reading modes, the bill, each tab, amendments, step by step and the one-page summary. The first step, "Welcome", which sits on the demo's old home page, is not shown.
2. The last step no longer says the reader's own measure "is not live yet" or returns to the demo's home page. In the mockup it reads "Analyze a bill of your own, or open a finished analysis from the library.", and finishing or skipping the tour returns to the front page. That wording is a proposal shown in the mockup, for the project lead to confirm.
3. Shown in the mockup with a copy of the demo (`tour.html` in the mockup bundle); the demo itself is unchanged and stays frozen.

### D183. The library shows the demo's six finished examples

December 12, 2026. With the new front page built (D182), its library was empty: the tool's library holds only analyses the tool has run, and no example bills were run to fill it (D177, item 3).

**What the project lead directed.** The project lead asked that the library also be populated with the existing examples from the demo, such as EFTA and BAAJA.

**What it changes.**
1. The library, on the front page and on its own page, lists the demo's six finished analyses as they stand in `demo/`: the Epstein Files Transparency Act, the Surveillance Accountability Act, the Green New Deal resolution, the GRANITE Act, the Bipartisan American Affordability and Jobs Act of 2026, and the DNC Fair Campaign Practices Pledge, in the demo's own order (`MEASURES` in `demo/build.py`), after any analysis the tool has run.
2. Each opens in the tool's own result screen, in plain or professional language, from the demo's files, unchanged. Nothing is run and nothing is paid for: these are the demo's analyses, made with the demo's method, not runs of the tool.
3. Each says so where it is listed and where it opens, so a reader does not take it for a run of the tool's current method. The wording is Claude's, shown to the project lead with the change.
4. The demo stays frozen; the tool reads its files and changes none of them.

### D184. The front page is built as the approved mockup; "Take the tour" opens the tool's copy of the demo tour until the tour is ported

December 12, 2026. Claude showed the twenty-seventh round of the front page mockup with D182 in it: "Take the tour" opened a copy of the demo whose tour starts at step 2, "Pick your reading level", whose last step reads "Analyze a bill of your own, or open a finished analysis from the library." (Claude's proposed wording, with "Tell me if you'd like it worded differently"), and whose "Finish" or "Skip the tour" returns to the front page. Claude asked to be told when to build it.

**What the project lead directed.** The project lead approved the mockup and asked that it be built.

After the build, Claude reported that the front page's figure for sections of current law had been wrong (510,719 counted 15,870 repealed, omitted, reserved, renumbered and transferred sections the law check never searches; the page now states 494,849, counted by the server), and that the Knowledge base, Methodology and "Take the tour" links opened the demo's pages in a new tab until those pages and the tour are in the tool.

**What the project lead directed.** The project lead directed Claude to proceed.

**What it changes.**
1. The front page is built into the tool at the address `/` (`app/src/front/`), as the approved mockup, stating 494,849 sections of current U.S. federal law.
2. The project lead did not ask for other wording for the tour's last step, so the tool uses the mockup's.
3. An independent review then found that the demo has no address that starts its tour: the demo opens its tour only for a first-time visitor, after five seconds, at step 1, "Welcome" (D87), so a reader who had seen or skipped it once got no tour at all. "Take the tour" therefore opens the tool's own copy of the demo page at `/tour.html`, as the mockup did, in the same tab. It is made from `demo/legislative-red-team.html` each time the app is built or served (`app/src/front/tourCopy.ts`), changing only what D182 lists, and the demo itself is unchanged. The Knowledge base and Methodology links still open the demo's pages in a new tab.
4. When the tour is ported into the tool's own pages (roadmap M2 step 8.1, D180), the copy is removed.

### D185. The Knowledge base shows what the tool really does; conflicts of interest are compared first; two-sided patterns are revisited later

December 12, 2026. Claude reported that three of the demo's ten Knowledge base tabs describe things the tool does not do as the demo wrote them: the follow-up question for each category of weakness (the tool's research step writes its own questions per serious finding), the two-sided marks on 188 patterns (no step of the tool uses them), and the demo's four-step conflicts guide and list of conflict types (the tool's conflicts step has its own instructions, with the demo's conflict review and safeguard list word for word). Claude recommended that each tab show what the tool does and say where a demo idea is not in the tool yet.

**What the project lead directed.** The project lead thanked Claude for flagging these. They said the two-sided patterns may be worth revisiting in the tool later. They asked Claude to compare the differences in conflicts of interest and otherwise to show what the tool really does. They directed that the patterns be listed as 533, saying they would review the rest before launch and the list could be updated as needed. They said there was no need to mention which demo ideas are not yet in the tool, and that the work should instead go into bringing those ideas into the tool.

**What it changes.**
1. Every Knowledge base tab shows what the tool really does. No tab says that a demo idea is not in the tool yet.
2. The weakness patterns tab lists all 533 patterns of `knowledge-index/pattern-library.json`. The project lead reviews the 202 not yet vetted before launch, and the list is updated then.
3. Conflicts of interest: Claude compares the demo's conflicts guide (`demo/coi.json`) with the tool's conflicts step (`api/prompts/PC.txt`) and shows the difference to the project lead before the tab is settled.
4. Two-sided patterns are to be revisited in the tool later. Until the tool uses them there is nothing of the tool's to show, so Claude's reading is that the tab is left out until then; Claude says so to the project lead.
5. The demo ideas the tool lacks are to be brought into the tool, as the project lead directed. Each is a method change, proposed to the project lead before it is built.

### D186. The conflicts check takes the demo's full conflicts guide, word for word

December 12, 2026. Following D185, Claude compared the demo's conflicts guide (`demo/coi.json`) with the tool's conflicts step (`api/prompts/PC.txt`) and published the comparison (https://codecast.sh/a/umLBMmRhnvle). The tool already had the three levels, the ten safeguards word for word and the neutral wording; it lacked the demo's eleven questions for finding every deciding job, four of its six kinds of structural tie, and all fourteen conflict types. Claude recommended adding all three word for word, leaving out the fourteen documented examples, which are background for readers rather than instructions.

**What the project lead directed.** The project lead decided to add all three, word for word, the recommended option.

**What it changes.**
1. `api/prompts/PC.txt` gains, word for word from `demo/coi.json` and under the demo's own headings: the eleven questions ("Find every deciding job in the text, and who holds it"), the six ties ("Ties to look for"), and the fourteen types ("Match the tie to a type of conflict"), each type with its description, "What to check:" and "Safeguards to look for:". The documented examples are not added to the instructions; they stay on the Knowledge base page.
2. The instructions file grows from 1,560 words to 3,009, counted with its header notes; the instructions are read once per bill.
3. `tests/test_conflicts.py` checks that every question, tie and type is in the prompt word for word, so the guide cannot drift from the demo's.
4. The Knowledge base's conflicts tab describes the check as it now runs.

### D187. A conflict-of-interest tie with no source is still shown, carefully worded and labeled

December 12, 2026. The independent review of D186 found that the demo's conflicts guide, now in the conflicts step word for word, says "Report a tie only with a source." under the type "The current holder has a tie to an affected person", while the step's existing instructions, from D122 (November 18, 2026: the project lead said an unsourced link could be worth looking at, as long as the language is careful), tell it to report a tie it could not source, couched, and the tool labels such a tie as not confirmed by a source it read. Claude asked whether such a tie is still shown.

**What the project lead directed.** Answering the card, the project lead directed that such a tie be shown.

**What it changes.**
1. `api/prompts/PC.txt` keeps the demo's guide word for word and adds one sentence before its conflict types: where the guide says "Report a tie only with a source", a tie with no source is reported as well, with an empty sources list and couched language, and the tool marks it as not confirmed by a source it read. D122 stands unchanged.
2. `tests/test_conflicts.py` checks that the sentence is there, so the clash cannot return unnoticed.

### D188. Version 1 rebuilds inside the tool everything taken from the demo: the Knowledge base and the guided tour next

December 12, 2026. Claude had shown a mockup of the Knowledge base that kept the demo's whole page around it; the project lead pointed out that the Knowledge base is one page of the demo, said the restyling could be slight but the page should stay largely the same, and asked for the next push.

**What the project lead directed.** The project lead pointed out that the Knowledge base is just one page of the demo site, but the mockup appeared to import the whole demo site. They said light restyling was fine, but the page should stay largely the same. For the next major push, they asked that the work focus on version 1 of the software, taking everything meant to be copied over from the demo and rebuilding it inside the tool itself: the newly designed front page, the demo's Knowledge base page as part of the tool's website, and the guided tour brought into the new tool. They asked Claude to confirm their assumption that the analysis layout in the new tool, including the step by step, summary and analysis pages for a bill, looks the same as the demo's, and if so, to build all of this into the tool.

**What it changes.**
1. The Knowledge base is built into the tool at `/knowledge`, one address per tab (`/knowledge/method` and so on), inside the front page's own top bar and footer, unchanged (`app/src/knowledge/`). It keeps the demo's layout, text and look, lightly restyled to match the front page: a larger heading and a wider page. It has no plain and professional switch, because none of the tool's patterns has text for the professional view only.
2. Its material comes from the tool's own files through `GET /knowledge` (`api/knowledge_page.py`): the 533 patterns with no vetting label (D185); the tool's steps, named as the pipeline names them, with short descriptions in Claude's words drawn from each step's instructions; the nine checks of "How version 1 is checked" in this roadmap; the writing guide; the conflicts guide the conflicts step reads (D186) with D187's sentence; the 66 publications the knowledge index was built from; and the demo's standards table. The demo's measure types, question types, glossary and labels are copied word for word by script into `app/src/knowledge/demoText.ts`, and a test holds them to the demo. There is no two-sided patterns tab (D185).
3. The top bar's and footer's Knowledge base link opens this page in the same tab. Methodology opens its Method tab until the methodology page of its own is built (roadmap M2 step 13); that interim target is Claude's choice.
4. The guided tour is rebuilt in the tool next (roadmap M2 step 8.1).
5. Claude answered the question: yes, the step by step, summary and full analysis screens are the tool's own, rebuilt from the demo's design (roadmap M2 steps 8.2 to 8.5); Claude will show them side by side with the demo's.
6. The guided tour is built in the tool (`app/src/tour/`): "Take the tour" opens the demo's Epstein Files Transparency Act example in the tool's library, in the full analysis, and the tour runs over the tool's own bill screen, pressing the page's own buttons before each step as a reader would. Its words are the demo's for steps 2 to 13, held to the demo by a test, with the approved last step (D182, D184), and it keeps the demo's numbering, "2 of 13". Back, the arrow keys and Escape work as on the demo; finishing or skipping returns to the front page. As D184 item 4 said, the demo-page copy at `/tour.html` is removed.

### D189. The front page's top bar and footer are on every page

December 12, 2026. Comparing the tool's bill screens with the demo's (D188), Claude found that every page but the front page and the Knowledge base still had the tool's older, plain top bar, and asked whether the other pages should take the front page's top bar and footer, recommending yes.

**What the project lead directed.** The project lead first asked, with a picture of the front page's top bar, whether this header had already been agreed. They then directed that the top bar and footer stay consistent so the website looks like one tool, that the plain bar not be kept, and that the header and footer already mocked up for the front page be kept, or minimally adjusted to fit the navigation choices available in different parts of the website.

**What it changes.**
1. Every page of the tool has the front page's top bar and footer, unchanged except that each marks the page the reader is on (`TopBar` in `app/src/front/FrontPage.tsx`, placed by `app/src/App.tsx`): the bill screens, the library, the analyze page, sign-in and My drafts. The old bar ("Analyze a bill", "Example library", "My drafts" and "Signed in as") is removed.
2. The approved top bar has no "Sign out". So that a reader can still sign out, "Signed in as ... Sign out" moves to the top of the My drafts page, which the top bar links to when the reader is signed in. That placement is Claude's choice.
3. The footer is on every page as well. Where a page offers different choices, the top bar and footer may be adjusted minimally to fit them, keeping the approved design.

### D190. Version 1 launches before money and interests (M5), which follows in an update

December 12, 2026. The project lead asked what is left to get version 1 shipped and working as soon as possible. Claude listed what remains: hosting (where the site runs, who holds the model account, a monthly ceiling), the launch checks of M6, the smaller M2 pieces, and M5, the largest piece left, which also waits on the funding model. Claude recommended launching without M5 and adding it afterward.

**What the project lead directed.** The project lead decided to launch first and add money and interests after, the recommended option.

**What it changes.**
1. M6, launch readiness, starts after M0, M1 and M2; it no longer waits for M5 (`docs/roadmap.md`).
2. M5 is built after launch and released as an update. Its open decisions (the funding model, interest flags) no longer block launch.
3. The M6 legal review covers what the launched tool says about people: conflicts of interest and stakeholders. M5's interest and money claims get the same review when M5 ships.
4. Next: the hosting decision, which gates any deployment (D34), brought to the project lead with measured costs.

### D191. The tool is hosted on Fly.io, deployed from this computer, with no host given access to GitHub

December 12, 2026. Claude recommended Render at about $50 a month (sd-6461), and the project lead chose it, the recommended option. After signing in to Render with GitHub, the project lead raised two concerns: whether Render could act on their GitHub account and harm Society Library's repositories, and why Claude had recommended Render at all, asking whether Render had paid for placement. Claude answered that no one pays for its recommendations, corrected its earlier claim that a GitHub sign-in grants nothing (GitHub's approval lets an app act on the person's behalf, limited to the repositories it is installed on, its permissions and the person's own access), and admitted the first comparison was thin. Asked by the project lead to price all the alternatives, Claude priced four hosts from their own price pages for the same setup.

**What the project lead directed.** The project lead directed that Render not be given any permission to access the Society Library repository, and that Claude never give permissions to Render or change any permission settings without consulting them. They then chose Fly.io, at about $20 a month to start, the recommended option. On the keys, they approved copying them, the recommended option.

**What it changes.**
1. The tool runs on Fly.io, app `legislative-red-team`, region iad (Ashburn, Virginia): one shared-cpu-2x machine with 2 GB ($13.39 a month), a 20 GB encrypted volume for `var/` ($3), and a Managed Postgres Developer database ($4). Prices are Fly's own list, read December 12, 2026; the sizes are Claude's, from measured needs. Settings in `fly.toml`.
2. Claude deploys from this computer with `fly deploy`. No host is given access to GitHub. Render's GitHub authorization was revoked by the project lead.
3. Claude never grants a service access to a repository, and never changes a permission setting on GitHub, Fly.io or elsewhere, without asking the project lead first.
4. One server serves the pages and the analysis server at one address (`api/serve.py`), built by the `Dockerfile` and started by `tools/start_hosted.sh`.
5. Keys live in Fly's secret storage. With the project lead's approval, Claude copied the keys already on this computer without displaying them: the api.data.gov key and the no-reply mail password. The Anthropic key file and the Congress.gov key file on this computer turned out to be empty, so the Anthropic key is requested by secure card. Congress.gov requests use the api.data.gov key when no Congress.gov key is set (`api/fetch_text.py`).
6. The open decision "Hosting and budget" in `docs/roadmap.md` is settled by this entry, apart from a ceiling on model spend, which stays open.

### D192. legislation.societylibrary.org shows the new tool; the demo moves to a second address

December 12, 2026. Claude asked what the main address should show once the tool is public.

**What the project lead directed.** The project lead chose the new tool, with the demo kept at a second address, the recommended option.

**What it changes.**
1. When the tool is ready to go public, legislation.societylibrary.org points to the Fly.io server instead of the demo's GitHub Pages site.
2. The frozen demo stays online at a second address. The exact address (Claude proposes demo.legislation.societylibrary.org) and the domain change are put to the project lead as one step when the move is made.
3. Until then the tool is reachable only at https://legislative-red-team.fly.dev, for testing.

### D193. Until checkout exists, only listed testers may start an analysis on the hosted site

December 12, 2026. With the tool running on Fly.io on the project's own model key (D191) and no checkout yet, anyone who found the address could start analyses at the project's cost. Claude asked who may start one until checkout is built.

**What the project lead directed.** The project lead chose to allow only people Claude lists, signed in, the recommended option.

**What it changes.**
1. When `LRT_RUNNERS` is set (a comma separated list of email addresses), starting an analysis or drafting an amendment needs a signed-in reader whose address is on it (`runner_refusal` in `api/web.py`). A reader not signed in is asked to sign in; a signed-in reader not on the list is told the tool is open to invited testers for now. Reading is never restricted.
2. `LRT_RUNNERS` is set on the hosted site only, to the addresses the project lead gives. Unset, as on a local machine, nothing changes.
3. It is temporary: when paying at checkout is built, D166 applies again (anyone may run an official bill by paying its cost), and this list is removed. Test: `test_only_listed_testers_start_work_while_the_tester_list_is_set` in `tests/web_api_check.py`.

### D194. Paying at checkout is built, and stays off until the Stripe account exists

December 12, 2026. Asked what was needed to put the tool live, Claude listed payment, a server and storage.

**What the project lead directed.** The project lead directed that the features needed to get the tool live and working be turned on, including payment, server and storage. Later, while a card was being found for the host, they asked Claude to continue building what it could.

**What is built.** It carries out D82, D83, D98 and D166 as they were decided; no price, margin or charge rule changes.
1. **The price before anything runs.** `POST /quotes` prices a new analysis with the same intake and plan the run itself makes (`quote_for` in `api/analyse.py`, then `credits.quote`), so the price shown is the price the run would have quoted. A text that was already analysed answers with that analysis and no price (the roadmap's M2 check: "A second request for the same text redirects to the existing analysis.").
2. **Stripe takes the payment.** `POST /quotes/{id}/pay` opens Stripe's own payment page for that one flat price (`api/payments.py`). Card details never reach the tool. The price is charged once, at checkout, before the run, which is what a flat price charged whatever the run shows (D83, D98) comes to.
3. **Payment starts the analysis.** Stripe tells the tool a checkout was paid (`POST /stripe/webhook`). The tool checks Stripe's signature before anything else, checks the amount paid is the price quoted, and starts the analysis once however many times Stripe repeats the message. The request and its price wait in a new table, `checkout` (`api/schema/018_checkout.sql`, `api/checkout.py`).
4. **Off until switched on.** Checkout turns on only when both Stripe keys are present (`STRIPE_SECRET_KEY` and `STRIPE_WEBHOOK_SECRET`, `api/keys.py`). Until then nothing changes: analyses start as before, and on the hosted site only the listed testers may start one (D193). Once it is on, `POST /analyses` refuses a new analysis that was not paid for (402, "paid for at checkout").

**Claude's engineering number.** A price is honoured for 24 hours (`CHECKOUT_HOURS` in `api/checkout.py`), because Stripe's own payment page expires after 24 hours.

**Not built: the screen.** The price and a Pay button on the analyze page are a new screen, shown to the project lead as a mockup before they are built.

**Still the project lead's, and not decided here.**
1. The Stripe account and its two keys (D83: "the account and its keys are the project lead's").
2. Sales tax, which depends on where buyers are (D83). No tax is added.
3. What happens to the money when a paid analysis fails partway with an error, as opposed to finishing and showing little (which D98 charges). Nothing is refunded automatically; a refund would be made by hand in Stripe.
4. When the tester list of D193 is removed. D193 says it goes when checkout exists; Claude takes that to mean when checkout is switched on, not when the code is written (inferred).
5. Whether granted credits (D82) can pay at checkout. Not built.

**What it changes, in which files.** New: `api/payments.py`, `api/checkout.py`, `api/schema/018_checkout.sql`, `tests/web_checkout_check.py` (17 tests). Changed: `api/web.py` (`prepare` and `start_prepared` split out of `start_analysis`; the quote, pay and webhook routes), `api/analyse.py` (`quote_for`), `api/store.py` and `api/live.py` (`existing`, which finds an earlier analysis without starting one), `api/keys.py` and `.gitignore` (the two Stripe keys), `tests/test_keys.py`, `tests/web_fixture.py`, `tools/check.py` (the web api check runs the new tests).

### D195. The price and pay panel is built as mocked up

December 12, 2026. Claude showed a screenshot mockup of the analyze page with a panel in place of the Analyze button: the price, the bill and how long it takes, the approved price wording (`credits.visible_terms`), a "Pay and start" button, a "Change something" button, and a line saying the payment is taken on Stripe's page. Claude asked whether to build it as shown or change it.

**What the project lead directed.** The project lead approved the mockup of the page.

**What it changes.** `app/src/screens/AnalyzeScreen.tsx` gains the panel, shown only when the server asks for payment (D194); while checkout is off, the button starts the analysis as before. A bill already analysed opens that analysis with no price. Changing anything in the request takes the price away. `app/src/checkout/PaidPage.tsx` is where Stripe sends the reader back (`/paid`): it says "Payment received. Starting your analysis." and opens the analysis once it starts. This waiting line was not in the mockup; it is one sentence on the page's usual message layout. `app/src/api/client.ts` gains the three calls, `app/src/styles/app.css` the panel's look, `app/src/checkout/checkout.test.tsx` 10 tests. A refusal from Stripe shows the reader a plain sentence; Stripe's own words go to the server log only.

### D196. Free and cheaper analyses are given with Stripe discount codes only

December 12, 2026. The project lead asked how to give someone complimentary access, whether through a coupon code or by giving Claude a person's email address so that person gets free usage. Claude asked whether to build discount codes in Stripe, free credit given by email, or both, recommending both.

**What the project lead directed.** The project lead decided on discount codes in Stripe only.

**What it changes.**
1. Stripe's payment page shows a box for a discount code (`allow_promotion_codes` in `api/payments.py`). The codes are made, limited and ended by the Society Library in its own Stripe dashboard; the tool keeps no list of codes and decides nothing about them.
2. A payment lowered by a code starts the analysis like any other, and so does a checkout a code made free (Stripe's status `no_payment_required`). The price before codes must still match the quote, or nothing starts (`PAID_STATUSES` and the webhook in `api/web.py`).
3. Free credit given by email is not built. The ledger of `api/schema/004_credits.sql` (D82) stays as it is, unused by checkout. The question of whether credit is counted in dollars or analyses was withdrawn with it.

Tests: `tests/web_checkout_check.py`, a code that halves the price and a code that makes it free.

### D197. Analyses up to a set price are free, and the line is a setting each place the tool runs sets for itself

December 12, 2026. After discount codes (D196), the project lead asked for a free line for the promotion.

**What the project lead directed.** The project lead said this will be very important for the long-term build out of the tool, but that in the interim it should be easy to make every analysis free under a certain analysis cost, around ten dollars, because the tool will be given away as a free promotion, which they described as a promotional university. They asked that the tool stay flexible, since as a software tool it will be licensed by other organizations, so this infrastructure needs to exist, and asked that this be kept in mind during the build.

**What it decides.** The question `credits.POLICY['free_below_cents']` held open since D97 ("Should there be a floor below which an analysis is simply free?") is answered yes. D97 removed two free floors Claude had invented; this one is the project lead's own.

**What it changes.**
1. `credits.free_up_to_cents` reads the price, in cents, up to which an analysis is free from the setting `LRT_FREE_UP_TO_CENTS`, each time it is asked. The amount is never written in the code: changing it is a change of setting, and each organization that licenses the tool sets its own. Unset, nothing is free, as before.
2. An analysis whose price is at or under the line starts with no payment; the price panel is not shown for it (`api/web.py`).
3. Above the line, checkout applies as before (D194, D196).

**Asked, not yet answered.** The amount (the project lead suggested around ten dollars; Claude recommended $10) and who may start a free analysis (anyone signed in with an email, recommended; anyone; or invited people only). Until the amount is given, the setting stays unset on the hosted site, so nothing changes there. Whether "promotional university" meant a promotion for universities is asked with the second question.

Tests: `tests/test_credits.py` (the setting) and `tests/web_checkout_check.py` (free analyses start with no checkout).

### D198. The free line on the hosted site is $15

December 12, 2026. Asked up to what price an analysis should be free during the promotion (D197), with $10 recommended.

**What the project lead directed.** The project lead set the line at $15.

**What it changes.** The hosted site's setting `LRT_FREE_UP_TO_CENTS` is 1500, set on Fly.io (`fly secrets set`), not in the code. At the prices measured on December 12, 2026, the five shorter example bills ($8.10 to $9.92) are free and the longer ones (the official Epstein Files Transparency Act at $25.12, BAAJA at $33.94) are not. Who may start a free analysis is still asked.

### D199. During the free promotion, only invited people may start a free analysis

December 12, 2026. Asked who may start a free analysis during the promotion (D197): anyone signed in with an email (recommended), anyone, or only invited people.

**What the project lead directed.** The project lead decided that only people Claude invites may start a free analysis.

**What it changes.** Nothing in the code: the invited list of D193 (`LRT_RUNNERS`, checked by `runner_refusal` in `api/web.py` before any analysis is priced or started) already applies to free analyses. The list stays in place through the promotion instead of being removed when checkout is switched on, as D193 had planned. People are added to it by the project lead giving Claude their email addresses. While checkout is off, an invited person's analysis starts at any price, as since D193; once it is on, theirs are free up to $15 (D198) and paid above it.

### D200. Anyone may pay for an analysis; the invited list keeps only the free ones

December 13, 2026. Told that, under D199, a reader not on the invited list could not start an analysis at all, even by paying.

**What the project lead directed.** The project lead directed that anyone viewing the website, even if not invited, be able to pay for an analysis. They said the project is moving past withholding capabilities from everyday users and is getting ready to fully ship, and asked that this be enabled.

**What it changes.** In `api/web.py`, once checkout is switched on (both Stripe keys present), the invited list (`LRT_RUNNERS`, D193) no longer stops anyone from asking for a price, paying, or starting an analysis they paid for, signed in or not; drafts still need an account (D167). The list still decides who gets an analysis free under the free line (D199), so a reader not on it is priced and pays even under $15. While checkout is off, nothing changes: no one can pay, and the list decides who starts an analysis, as since D193. Drafting amendments, which is not paid for, stays with the list; its refusal no longer says paying is not built once checkout is on. Tests: `tests/web_checkout_check.py`. Open: whether free analyses and amendment drafting also open to everyone; this ruling was worded about paying.

### D201. Anyone may draft amendments; a free analysis is for invited people or a Stripe discount code

December 13, 2026. Asked, after D200, whether free analyses and amendment drafting also open to everyone.

**What the project lead directed.** The project lead directed that drafting amendments be open to anyone, but that a free analysis be available only by invitation or with a Stripe coupon code.

**What it changes.** In `api/web.py`, drafting an amendment no longer checks the invited list (`LRT_RUNNERS`, D193), whether checkout is on or off; anyone, signed in or not, may draft one on a finding they can open. A free analysis stays as D199 and D196 have it: under the free line only for the invited list, and otherwise only through a Stripe discount code on the payment page. Tests: `tests/web_checkout_check.py`, `tests/web_api_check.py`. This settles the question D200 left open.

### D202. Money and interests (M5) is an add-on a reader chooses, not part of every analysis

December 13, 2026. Shown the measured timing study (the file m5-timing-options.md in docs/ on the branch m5-data, not yet on main): bill, cosponsor, committee and lobbying lookups take seconds; campaign money takes about 40 seconds a member because of the election data service's request limit; the model step that suggests who could gain is estimated at 2 to 5 minutes and $0.65 to $1.60 on a bill the size of the Epstein Files Transparency Act. Claude had recommended running that step beside every analysis.

**What the project lead directed.** The project lead said that running some of these steps in parallel makes sense, but the added cost concerned them. They asked that this be its own option, which people can select ahead of time when uploading a bill, alongside choices such as fast versus deep, to add industry and lobbying information, and also a button presented after an analysis is performed so people can look deeper, and potentially also ahead of time. On earlier Congresses, they said the tool needs to identify the appropriate Congress in which a bill was introduced and gather information about that Congress specifically. On the prompt, they said it needs close attention: for the Epstein Files Transparency Act, for example, Epstein was not an industry; as with the conflicts of interest step, the question is how many representatives may have received campaign donations from friends of Epstein, which differs from industry and lobbying, which are easier to establish.

**What it changes.**
1. M5 does not run inside every analysis and adds nothing to its price or wait. A reader chooses it as an option when starting an analysis, beside the other options, or with a button on a finished analysis.
2. Members, committees and money are taken for the Congress in which the bill was introduced, not today's. A source for earlier Congresses' committee members is still to be found.
3. What the M5 step looks for covers personal and donor ties tied to a bill's subject, like the conflicts-of-interest step, not only industries and lobbying. Its prompt is method and is brought to the project lead before it is used.

4. The free public data (members, committees, lobbying filings, campaign money) is loaded ahead of time in the background, so the add-on is quick. Asked the same day whether to load it ahead of time or look everything up when a reader asks, the project lead decided to load the free data ahead of time, the recommended option.

**Still open.** the add-on's price and whether invited people get it free; how naming individual donors fits M5 step 5 of `docs/roadmap.md`, which says contributions are "stored as totals, never itemized in the product"; the lobbying search terms; grouping money into sectors and the data licence; the senator cycle.

### D203. Drafting amendments goes back to the invited list, until a ceiling or subscription is decided

December 13, 2026. Told that, under D201, anyone could draft amendments without limit and the project pays for each draft (one call to the strongest model; Claude's estimate, not measured, is 5 to 15 cents a draft, from the measured 5 cents a call of the per-finding step on the Epstein Files Transparency Act). The project lead asked how much drafting costs, whether there should be a ceiling, whether drafting amendments should require a subscription, and what that subscription should cost. Claude recommended putting drafting back on the invited list until that is decided.

**What the project lead directed.** The project lead agreed and directed that drafting be put back on the invited list.

**What it changes.** In `api/web.py`, drafting an amendment again checks the invited list (`LRT_RUNNERS`, D193), checkout on or off, reversing D201 for amendments. Once checkout is on, the refusal says drafting is open to invited testers, not that paying is unbuilt. A free analysis stays as D201 has it. Tests: `tests/web_checkout_check.py`, `tests/web_api_check.py`.

**Still open.** The measured cost of one draft (a test of about five drafts, about $1 by the estimate, not yet run), and whether drafting needs a ceiling, a subscription and at what price.

### D204. Front page example: cards 2 to 4 show real fixes, in short words

December 13, 2026. The project lead found three of the five cards in the front page animation poor examples: card 2 left "a reasonable time" in place and only offered a deadline as an option ("If you want a deadline: set a firm date for review"), card 3 kept the escape from reporting, and card 4's "without limitation" did not really tighten the list. Claude offered fuller fixes, then shorter ones that keep the animation brief.

**What the project lead directed.** For card 2, the project lead asked that "a reasonable time" be replaced with something definite, such as 90 days. For card 3, they suggested that a covered entity report each incident within 24 hours, with a backstop for when it must be reported if reporting is not practical in that period. They said examples two through four were poor and needed to be addressed. On the fuller version, they said it would make the bill animation too long, and then suggested simply choosing different examples that convert more easily to abbreviated text. They then approved the abbreviated ones, the shorter fix, and asked that the change be made.

**How the approval was read.** Between the project lead's suggestion to choose different examples and the approval, Claude offered a second, different set in which every fix is a word swap or a deletion: card 3 strikes "to the extent practicable" from "shall, to the extent practicable, report each incident within 24 hours", and card 4 replaces the financial institutions list with "There is authorized to be appropriated $50,000,000", striking "authorized to be". Claude did not build that second set: it read the project lead's approval of the shorter fix as the earlier table, whose column was headed "Shorter fix", and built that table, listed below. This is Claude's reading of the words, not a confirmation from the project lead: they were shown screenshots of the built animation afterward and raised no objection, but did not say which set they meant. If they meant the second set, the cards are rebuilt to it.

**What it changes.** In `app/src/front/FrontPage.tsx`, the sample bill and its cards:
1. Card 2, "No deadline": "a reasonable time" becomes "90 days". The card reads "Fixed: a firm 90-day deadline".
2. Card 3, "An easy way out": "except where reporting is not practicable" becomes "within 24 hours, or 72 if that is not practicable". The card reads "Fixed: 24 hours, 72 at the latest".
3. Card 4, "A list that could be read narrowly": "include banks, credit unions, and other financial institutions" becomes "are all financial institutions under 31 U.S.C. 5312(a)(2)", the full legal definition. The card reads "Fixed: uses the full legal definition".

### D205. Launch tonight without payments, at legislation.societylibrary.org, with the demo at demo.legislation.societylibrary.org

December 13, 2026. Told what was left before launch (the web address move of D192, Stripe keys, a published contact for corrections and takedown requests, and a cap on model spending), the project lead answered each.

**What the project lead directed.** The project lead said they could not obtain the Stripe keys, so the tool should launch without payments. For the contact for corrections and takedown requests, they chose the no-reply email address. They said they would handle the cap on Anthropic spending themselves. They directed that the tool be set up at legislation.societylibrary.org and the old demo moved to demo.legislation.societylibrary.org, asked Claude for the DNS information to change, update or add in GoDaddy, which they had open, and asked Claude to handle the secure certificate on Fly and get the launch under way.

**What it changes.**
1. The tool launches with checkout off: anyone may read the library, and only the invited list runs analyses and drafts amendments (D193, D203). Payments come when the Stripe keys do.
2. legislation.societylibrary.org points to the Fly.io server (D192, item 1). Its certificate is on Fly; the project lead changes the address's record in GoDaddy. Sign-in emails link to the new address (`LRT_APP_URL` in `fly.toml`).
3. The frozen demo moves to demo.legislation.societylibrary.org (D192, item 2): `demo/public-CNAME` and `public-site/CNAME` name the new address, with new frozen hashes in `tools/check_demo_frozen.py`, and `tools/ship.py` checks the demo at its new address. No other line of the demo changes.
4. The contact for corrections and takedown requests is no-reply@societylibrary.com, the address sign-in emails come from (D168). Where it appears on the site is shown to the project lead before it goes live.
5. The project lead sets the cap on model spending in the Anthropic console.

### D206. The library page is rebuilt as horizontal white strips on the site's navy

December 15 to 16, 2026. The project lead said the example library's design was somewhat underwhelming and asked that it be revisited. Claude showed two light designs, then, when the project lead asked for a design matching the elegance and color scheme of the rest of the website, two in the front page's navy: white paper cards in a grid, and navy rows. The project lead said they liked a more horizontal layout but also the detail in the cards, and asked Claude to reimagine the horizontal strips with better designed information, similar to the cards. Claude showed the strip design, saying that the heading "Legislation, red-teamed." and moving the demo note to the bottom of the page were its own suggestions, and that the faint outline on the first strip was its own touch.

**What the project lead directed.** The project lead approved the design and asked that it be shipped to production.

**What it changes.** The library's own page (`/library`, `app/src/library/LibraryPage.tsx`, styles in `app/src/styles/app.css`), as the approved mockup:
1. A small label "Example library" above the heading "Legislation, red-teamed." (Claude's wording), and one sentence below it: "Finished analyses anyone can read, in plain language or professional language."
2. A search box, the front page's (it matches the title, citation and text version), and the number of analyses.
3. Each analysis is a white strip. On the left: its kind (Law, Bill, Resolution or Pledge, read from its citation or title; none when neither names one), its citation and text version, its title, and a tag for where it came from ("From the demo", "Official text", or "Shared by the person who ran it"). In the middle: how many weak spots were found, a bar showing the share that is serious, important and minor, and the three counts with the front page's wavy underlines. On the right: "Read the analysis", and "Official text" when there is an official file.
4. The demo label. D183, item 3, had each demo example say where it is listed that it is the demo's, in full. Now the listing gives the short tag "From the demo", and the full words ("analyzed with the demo's earlier method, not a run of this tool") are in one note at the bottom of the page, with the rule for what enters the library. Where a demo example opens, it still says so in full.
5. The front page's library section is unchanged; it is shown to the project lead in this style before it changes.

### D207. A library entry opens in the full analysis

December 16, 2026. With the new library page live (D206), clicking an entry opened its analysis in the step by step view, the default for any analysis address without a view named (`viewFrom` in `app/src/router.ts`).

**What the project lead directed.** The project lead reported that clicking a library card opened the step by step analysis page, and asked that the full analysis page be the default instead.

**What it changes.** Every link to a library entry from a library list, on the library page and in the front page's library section, opens it in the full view (`entryHref` in `app/src/library/LibraryPage.tsx`, adding `?view=full`). The reader can still switch views there. Other ways into an analysis keep their own view: an analysis address with no view named still opens step by step, and the link a reader gets after their own analysis enters the library is unchanged. Tests: `app/src/library/library.test.tsx`, `app/src/front/front.test.tsx`.

### D208. The Method tab of the Knowledge base is laid out in five stages

December 16, 2026. The Methodology link opens the Knowledge base's Method tab, which showed its sixteen steps, nine checks and the writing guide as long numbered lists. Claude showed two layouts as mockups: A, the steps in five stages across the page with a menu for the three parts, and B, a contents list down the side with the steps as a timeline.

**What the project lead directed.** The project lead said the methodology section also looked messy and asked whether it could be organized better. After the mockups, they chose design A and asked that it be implemented and pushed to production.

**What it changes.** Only the layout of the Method tab (`Method` in `app/src/knowledge/KnowledgePage.tsx`, styles in `app/src/knowledge/knowledge.css`). Every step description, check sentence, writing rule and example is the same text as before, from the server unchanged.
- A menu at the top jumps to the three parts: how a measure is red-teamed, what a finding must pass, and how the tool writes.
- The steps sit in five stages, grouped by what they do and shown left to right in a rough order, not the exact order they run. The real order is the waits in `api/pipeline.py` (`DEPENDS_ON`): some steps in a stage wait for others, and Stakeholders and bigger picture, shown in the last stage, waits only for Classify, so it starts before stages 3 and 4. The stages: Understand the measure (Classify, Purpose and promises); Look for weak spots (Questions, Section review, Interaction and interpretation, Adversarial review and conflicts, Conflicts of interest, Whole-bill review, Plain review); Test every finding (Skeptic review, Specific inquiry and research, Consolidation); Check against the law (Check every claim of absence against the code, Statements of law); Explain it (Stakeholders and bigger picture, Writing). The stage names and their one-line descriptions are Claude's words, shown in the mockup the project lead approved. A step's description opens when its name is clicked. A step the stages do not name is shown in a sixth group, "Other steps", so a new step is never hidden.
- Each check is a numbered card ("Check 1" to "Check 9", since the ninth check's sentence names checks 6 and 7 by number) with a short title in Claude's words (for example "Quotes are real") above the check's own sentence.
- The writing guide shows the stranger test as a quotation, its three rule lists side by side, and each example as a card: the sentence that fails the guide, crossed out with the reason, beside the plain and professional versions.
Tests: `app/src/knowledge/knowledge.test.tsx`.

### D209. A cleaned public copy of the code; the tool keeps working from this private repository

December 16, 2026. The project lead asked to make the repository public. Claude read README.md's "Before anything is made public" and D1, measured each item, and recommended a new public repository built from a cleaned copy with a fresh history, leaving this one private. The measurements: no key or password in any of the 319 commits; 515 copyrighted or source files (about 36 MB) under `sources/text`, `sources/raw` and `sources/ocr` in the history; 13,670 knowledge index records quoting their sources, with no source marked as copyrighted or public domain; twelve commits carrying a contributor's personal email address; and the conflicts file and demo analyses, which are already public on the demo site.

**What the project lead directed.** The project lead approved the idea: the tool keeps working from the private copy, and a demonstrative public copy is created. They directed that all personal information be left out, and that a note be made about copyrighted works, saying the project accessed copyrighted works it cannot place in the public copy and giving information about what was accessed. They said they were unsure what the AGPL license means for publishers. They directed that the knowledge index be left out of the public copy, with only a mention of the materials collected, and gave a direction on the named-people material. They asked that the decisions record not quote them directly, but give a more professional, polished account of them directing the decisions, since the way they spoke was often informal.

**What it decides.**
1. This repository stays private, and the tool runs and is built from it as before. D1 stands for this repository.
2. A separate public copy is made from a cleaned snapshot with a fresh history, so nothing removed from it survives in an earlier version. It is a demonstration of the code and the record, not a working install: without the knowledge index the analysis does not run.
3. All personal information is left out: personal email addresses, the project lead's personal GitHub account, home folder paths, the feedback file of the project lead's messages, the conversation archive (`docs/conversation-archive.md`) and the table of past sessions and accounts (`docs/where-things-are.md`). The project lead's name and the project's GitHub account, JamieJoyce, which owns the repositories, stay.
4. The copyrighted works are not placed in it. A note says the project read copyrighted works it cannot republish, and lists what was read: each source's title, kind, jurisdiction and where it can be found, from `sources/source-registry.json`, without its text.
5. The knowledge index is left out. The note describes the materials collected instead.
6. The named-people material (the conflicts file and the demo analyses) is kept, read from the project lead's direction on the named-people material together with Claude's recommendation to keep it, since it is already public on the demo site. Claude reads the project lead's word "leave" as keep, not leave out, and the project lead was told this reading.
7. The decisions record goes into the public copy with each place that quotes the project lead rewritten as a professional summary of what they directed. This private log stays as written.
8. The license is still open: the project lead asked what AGPL means. Nothing is made public without one, or without the project lead choosing to publish with none.
9. Making the copy public is a change to who can see the project lead's GitHub, so that step is theirs.

**What it changes.** `tools/make_public.py` builds the public copy into a folder outside this repository, from a list of what goes in, and checks that nothing excluded slipped through. Its inputs are in `public-copy/`: the public README, the opening of `SOURCES.md`, and `decisions-polish.json`, the summary that replaces each line quoting the project lead. A new decision that quotes the project lead stops the build until its summary is added. `README.md`'s "Before anything is made public" gains a line pointing here. Tests: `tests/test_make_public.py`.

### D210. The public copy is licensed under PolyForm Noncommercial 1.0.0

December 16, 2026. D209 left the public copy's license to the project lead and they asked what the AGPL means. Claude explained no license, MIT and AGPL; the project lead asked instead for free use with no commercial use. Claude said such a license is called source-available rather than open source, and recommended PolyForm Noncommercial 1.0.0, written for software, over Creative Commons Attribution-NonCommercial, written for other kinds of work, as a reading of the two licenses and not legal advice.

**What the project lead directed.** The project lead asked for a license that keeps the code free to use but does not allow commercial use, and chose PolyForm Noncommercial.

**What it changes.** The public copy carries `LICENSE.md`, the license's official text unchanged (from the PolyForm Project's repository, `polyformproject/polyform-licenses`), kept in `public-copy/LICENSE.md`. The public README's license section says what it allows and carries the `Required Notice:` line naming The Society Library as the licensor, which the license's Notices clause asks for. Anyone may use, change and share the code for a noncommercial purpose; commercial use needs a separate license from the project. This private repository has no license file and is unchanged. Also in this change: the public README's "By the numbers" section, each figure counted by `tools/make_public.py` when the copy is built, at the project lead's request for memorable figures showing how much work stands behind the tool.
