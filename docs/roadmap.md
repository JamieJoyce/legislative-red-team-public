# Legislative Red-Team Tool: Roadmap

Nov 12, 2026 ·&#32;

## Purpose

The tool reads a U.S. federal bill and shows where its wording leaves gaps, loopholes or risks, and which interests could gain or lose. Each finding is sourced and written in plain and professional language. When a user asks, the tool also drafts an amendment that would fix a finding.

Version 1 is milestones M0, M1, M2, M5 and M6: the analysis engine, the public tool on real bills, interests and money, and launch readiness. Version 2 is M3 and M4: current law and comparison, and tracking and action. The milestone numbers match the build plan in the [Platform Plan](https://claude.ai/artifact/Lpx397re8mLo4jHYxVG6c9), where the details of every item live. Work not yet assigned to a version is listed under Later.

&#91;embedded content: roadmap · version 1 milestones and later work\]

M0 is next. The three items in the dashed box are not yet assigned to a version.

## Where things stand

The knowledge index is built and checked, and version 1 is being built: the analysis engine (M1) runs end to end on the server with every gate, and its first real run was on November 19, 2026 (D124). `docs/decisions.md` records each piece as it lands; what is still open is listed under each milestone below.

| Part | Status |
| --- | --- |
| Knowledge index | 13,670 records from 66 sources, each checked against its source and validated with no errors. Not yet merged into the 331-pattern library. |
| Planning | Platform plan, current-law and amendment engine spec, data schema, working principles and build plan, all in the Platform Plan doc. |
| Demo | Finished and frozen (D113): five measures analyzed in advance, published at demo.legislation.societylibrary.org since launch (D205); legislation.societylibrary.org now serves the tool. It cannot analyze a new bill on its own; version 1 can. |
| Version 1 | M1's steps 1 to 9 and 11 are built, with the gaps each step lists (substep 6.10 has some). Step 10 has the live screen and, since D130, a time estimate from measured runs. Steps 12 and 13, the evaluation runner and baseline, moved to their own project (D106). M2's fetching by link or number (D115), by title (D150) and by public law number or U.S. Code citation (D160), by a house.gov or senate.gov page (D164), and its example library (D117), are built. Pasted text is compared with official versions section by section (step 5, D165), and the screen shows the answer (D167). Reader-supplied text needs an account (D167). Accounts (step 7) are built: a reader signs in with a link emailed from no-reply@societylibrary.com (D168, D169), and a draft is opened only by the account that ran it; a signed-in reader's drafted and accepted amendments are kept on their account (`api/saved.py`) and follow them to another browser. A private draft can be shared with named people by email and taken back (D175). Notes, which the tool does not have yet, and encryption at rest are not built yet. |
| Builder | Decided: Claude builds the tool, directed by the project lead. Opus does every kind of work, mechanical work included; a cheaper model is used only where the project lead agrees to it for a named batch of work (decision D20, November 13, 2026, in `docs/decisions.md`). |

## Where the materials are

This roadmap is written so that someone who has not seen the conversations behind it, including Claude working from a different account, can pick up the work from the documents alone. Each item below says what it is and where it lives as of November 12, 2026.

| Material | What it is | Where it lives |
| --- | --- | --- |
| Platform Plan | The design of the whole tool. Tabs: the platform plan, the current-law and amendment engine spec, the data schema spec, the working principles, and the build plan with milestones M0 to M6 | A Claude doc owned by the project lead: [Platform Plan](https://claude.ai/artifact/Lpx397re8mLo4jHYxVG6c9). Private until shared, so another account needs it shared first |
| This roadmap | The order of work, version by version, step by step | A Claude doc owned by the project lead, private until shared |
| Knowledge index package | 13,670 checked records from 66 sources, the source registry, the build and validation scripts, the consolidation notes, the cleanup-flag list, and the feedback folder | The file legislative-red-team-index.zip, delivered to the project lead. It moves into the repository in M0, step 4 |
| Workspace backup | The full working files behind the index: reading tasks, per-section records, checker verdicts, corrected records and change logs | The file lrt-enrich-workspace-snapshot.zip, delivered to the project lead |
| Working principles and corrections log | The standing rules for the tool and for how work on it is done, and the original feedback each rule came from | In the index package's feedback folder (WORKING-PRINCIPLES.md, corrections-log.jsonl, user-messages-verbatim.md), and in the Platform Plan's Working principles tab |
| Demo inventory | What the current demo does and does not do | The file DEMO-INVENTORY.md, delivered to the project lead |
| Demo | One static web page with three measures analyzed in advance | The published demo page. It stays up until M2 is done |
| Repository | Where all code, the index and the evaluation set will live | The existing legislative-red-team repository on GitHub. Set up in M0, step 1 |

Nothing lives only in a Claude conversation or a temporary workspace. When work produces a new file, it is delivered to the project lead and, from M0 on, committed to the repository.

## Version 1

Version 1 is built in five milestones, in this order: M0, M1, M2, M6, M5. The analysis engine comes first, because it is what the tool is for. Launch readiness follows the public tool, and the tool launches then. Since D190 (December 12, 2026), interests and money (M5) come after launch and are released as an update. Each milestone ends with a test that can be checked, not a date. Claude builds each milestone in the repository, directed by the project lead, and every milestone ends with a demonstration the lead can check without reading code.

**How each milestone is laid out.**

- **Goal:** what the milestone delivers, in one or two sentences.
- **Starts after:** what must already exist before work begins.
- **Steps:** the work in the order it is done. Each step names what is built, how it works and what it produces.
- **Done when:** the checks that close the milestone. Every one must pass.
- **Specified in:** where the full design lives in the Platform Plan.

Everything here comes from the Platform Plan, its two spec tabs, its build plan, the working principles, and decisions made on November 12, 2026. A step that is not in those documents is marked **Proposed**.

**Order and dependencies.**

1. M0 comes first. Nothing else can run without the repository, the merged knowledge index and the evaluation set.
2. M1 needs M0. The pipeline reads the knowledge index, and its metrics are measured on the evaluation set.
3. M2 needs M1. Real bills go through the same pipeline M1 builds.
4. M5 needs M1 and M2. Interest inference runs inside the pipeline, and the funding view attaches to the sponsors and cosponsors on M2's measure pages. M5 loads the committee rosters and member contacts itself, since M4 moves to version 2.
5. M6 needs M0, M1 and M2, not M5 (D190). It checks everything before launch, and the tool launches when it is done. M5 follows as an update after launch.
6. Version 2: M3 needs M2's stored text versions and section trees. M4 needs M2's measure records and uses M3 for alerts about current law and official prints. Each version 2 release passes the same four reviews as M6 for the parts it adds.

### M0. Foundations

**Goal.** A working repository and environments, a finished knowledge index that states current law only, and an evaluation set to measure the tool against.

**Starts after.** Nothing. Building does not wait on the hosting decision; only deploying does (project lead, November 14, 2026, decision D34).

**Steps.**

1. **Set up the repository.**
   1. Use the existing legislative-red-team repository on GitHub, starting from a clean tree. The demo template is not carried over, because it was produced by 15 one-time patch scripts and two of them no longer run.
   2. Create the folders: the web app, the API and background workers, the knowledge index (records, schema, build and validation tools, working principles, corrections log), the evaluation set, and infrastructure.
   3. Write the project guide. It holds the working principles, the build rules and the checks every change must pass. With no human engineer reviewing code, the guide, the automated tests and continuous integration carry the quality load.
   4. Turn on continuous integration: every change runs the tests, the style lint and the knowledge-index validation, and a failure blocks the change.
2. **Set up the environments.**
   1. A staging environment and a production environment.
   2. PostgreSQL with full-text search and vector search (pgvector), and content-addressed object storage for official texts and source files.
   3. An Anthropic API account held on the server. Model and data-service keys live only on the server.
   4. Daily backups from the first day.
3. **Define the design tokens.** Colors, type scale and spacing, defined once and shared by every component, in light and dark themes. They carry over the demo's design: dark blue ground, black shadows, sharp white contrast and the chosen fonts.
4. **Bring the knowledge index into the repository.** Move the records, the source registry, the build and validation scripts, the feedback files and the consolidation notes. Then check that the index builds and validates from a clean checkout.
5. **Review every record for current law.** The tool states current law only, so this runs before any merging.
   1. List the topics where the law has moved since a source was written. A first scan found about 570 of the 5,223 records from pre-1925 books on about ten such topics, and about 440 records that mention Chevron deference, which the Supreme Court overruled in 2024.
   2. For each topic, the strongest model writes today's rule. Each statement carries a quoted passage from the modern authority it cites, read in full, never taken from memory or a search snippet.
   3. A separate checker reads each passage against the statement and confirms it supports the statement at the same strength.
   4. A cheaper model labels every record on that topic current, superseded or not yet reviewed, and records the modern authority behind the label. The strongest model spot-checks the labels.
   5. Where part of an old rule still holds today, that part is written into the current rule and cited to the modern authority.
   6. Superseded records stay in the archive and are never used by the tool. Records not yet reviewed cannot be used either.
6. **Resolve the cleanup flags.** The final check on the index flagged records whose fields hold the wrong kind of content. Nothing flagged is deleted, and every flag is also read as a possible new pattern.
   1. **Misuse notes on records that are not loopholes (330 records).** Each record has a field meant only for how a loophole is used, in the source's own words. On 330 records that describe something else, such as a rule of interpretation, readers filled that field with their own ideas of how the rule could be misused. Left there, the tool would present those ideas as if the source had said them. Each note is kept word for word, relabeled as reader inference, and then reviewed in the merge as a candidate loophole pattern. A note that describes a real gap becomes a new pattern or detail for an existing one, marked as inferred until a source supports it.
   2. **Pattern-group guesses that match no group (39 records).** A mismatch does not mean the record is weak. Most of these put a record type or a scope in the group field, such as "method\_or\_lens", "interpretation" or "Any bill". Some name groups the library does not have yet, such as incentives, externalities and procedure. Each is either filed under the existing group it belongs to, or carried into the merge as a proposed new group.
   3. **Check questions not written as questions (30 records).** These are the questions the tool asks of a bill. Each is reworded as a question without changing what it asks.
   4. **Cues and examples not found word for word in the source.** The cleanup step has already moved these from the source fields to the reader fields, so the source fields hold only the source's own words. They are kept and used as reader-written cues.
   5. **Federal-relevance sentences repeated on more than five records.** Readers sometimes pasted one sentence across many records. Each one is checked against its own rule and rewritten where it does not fit.
7. **Label state material.** Records that apply only to state law are kept and labeled as state, including about 440 Sutherland records on state title and single-subject rules. They are left out of the federal tool's default run and saved for the state version. Agency-procedure records from Federal Register sources are screened the same way.
8. **Remove duplicates.** Use the consolidation notes, which list the known overlaps at section boundaries. One record is kept and every source location points to it.
9. **Merge the records into the 331 patterns.** No pattern is removed.
   1. Each current record either adds detail to an existing pattern, confirms it with another source, or becomes a new pattern.
   2. A merged pattern gains the record's cues, check questions and fixes, and links to each source passage so the tool can cite it.
   3. Define the new pattern groups, including those proposed in step 6, and a fixed vocabulary for the cues the tool watches for in bill text.
   4. **Proposed:** add a pattern group for regulatory capture. The library has patterns for avoidance (such as no anti-evasion clause and thresholds without aggregation) and 14 conflict patterns, but no pattern names capture.
10. **Route patterns to pipeline stages.** Each pattern runs at the stage of its group, plus the stage of its type when that differs, plus the remedy stage when it carries a fix.
11. **Rebuild, validate and version.** The index manifest's hash becomes the index version that every analysis records.
12. **Build the evaluation set.**
    1. Start with the three demo measures: the Epstein Files Transparency Act, the Surveillance Accountability Act and the Green New Deal resolution.
    2. Add federal measures with known problems until there are at least 15. Pair each with the problems found later and where they were documented: GAO and inspector general reports, court decisions, hearings, agency guidance, oversight reports and reporting.
    3. Include measures whose problems were documented after the models' training cutoff, so the tool cannot simply recall a published critique.
    4. **Proposed:** add trap bills built to trigger known errors, such as "may" and "shall", an agency's reading of an unclear term, and a deadline with no stated consequence.
    5. Add test findings for the skeptic review: real findings it must keep, and planted false findings it must drop (see M1).

**Done when.**

- [ ] The index builds and validates from a clean checkout in continuous integration.
- [ ] Every record carries a current-law status, and every record labeled current cites a modern authority with a quoted passage.
- [ ] No cleanup flag is left open.
- [ ] Every one of the 331 patterns is still present.
- [ ] The evaluation set has at least 15 measures and has been reviewed.

**Specified in.** Build plan: Milestones and Repository. Working principles. The consolidation notes in the index package.

### M1. Analysis engine

**Goal.** The full red-team analysis runs on the server for any pasted or uploaded federal text. Every result passes every gate and is written in both plain and professional language. Amendments are drafted when a user asks for them. A plain single-prompt review runs alongside the pipeline, so the tool can show what each part of the pipeline adds.

**Starts after.** M0: the merged knowledge index with its stage routing, and the evaluation set.

**Steps.**

1. **Build the job runner.** A durable job queue backed by PostgreSQL, with a checkpoint after every step, and after every unit of a step that divides into independent units, and automatic retries. The pipeline's dependency graph, what can run side by side and why none of it does yet, is `docs/analysis-pipeline.md` (project lead, November 14, 2026: measure the timing first, then consider parallelism). An analysis takes minutes and makes many model calls, so a failed step resumes rather than restarting the whole run.
2. **Define analysis schema version 1.** It starts from the demo's data shape: classification, purpose, promises, questions, findings, two-sided blocks, inquiries, stakeholders, conflicts, bigger picture, and amendments with machine-readable edits. The schema carries a version number, and the front end declares which versions it can show.
3. **Create the analysis records.** Analysis runs, findings, the links that tie each finding to the exact characters of text it rests on, and the pointers from each finding to the knowledge-index records behind it. Each run stores the text's hash, the index version and the pipeline version.
4. **Build intake for pasted and uploaded text.** Strip line numbers, page headers and extra spacing; fingerprint the text; split it into a section tree with stable paths, such as sec3/a/2/B. There is no length cap: the demo's 1,200-block and 60,000-character limits are gone.
5. **Run a plain single-prompt review in parallel.** For every measure, one call to a strong model with a short, fixed prompt asks it to find the loopholes, gaps and risks in the text, with no knowledge index and no pipeline. It shows how much an out-of-the-box model already finds.
   1. Its findings go through the same gates as the pipeline's: quotes must appear in the text, claims must be sourced, statements of law must carry a supporting passage.
   2. Findings that pass are merged with the pipeline's, with duplicates combined. A finding only the plain review made is kept and marked as such.
   3. The evaluation runner scores the plain review on its own and the pipeline on its own. The difference shows what the index and each step add, and whether any step is not earning its cost.
6. **Build the pipeline steps.** Each step reads only the knowledge-index records routed to it, writes its results to the database, and can be rerun on its own. Strong models run the findings, adversarial review, skeptic review and research. Smaller models run classification, extraction and style checks. The demo's five prompts are the first drafts of these steps.
   1. **Classify:** vehicle, function, stage, legal force, laws amended, committees and money. This decides which later steps run.
   2. **Purpose and promises:** the stated purpose, findings and title, and the sponsor's public framing from press releases and floor statements. Each promise is checked against the text.
   3. **Questions:** generated from this measure's own text and context, reaching outside it to the industry, incentives, supply chains and communities affected.
   4. **Section review:** run section by section, so long measures are covered in full, with the records routed to structure, definitions, operative provisions, money, and delegation and enforcement. Each finding cites the index records that produced it and quotes the exact text.
   5. **Interaction and interpretation:** how the measure fits existing law and how courts and agencies are likely to read key terms. **Proposed:** in version 1 this works from the measure's own text and the index's current-law rules. The current-law engine is added in version 2 (M3). Until that engine exists, substep 10 is what keeps a claim of absence from overstating the gap.
   6. **Adversarial review and conflicts.** It works from three taxonomies. The loophole and failure patterns are the 331-pattern library in 19 groups, including avoidance patterns and 14 conflict patterns, with capture added in M0. The conflict-of-interest taxonomy, already built for the demo, sets the kinds of personal tie, the levels of evidence, the guards and the neutral wording. The interest taxonomy (economic sectors, causes, and government and foreign interests) is built in M5. Conflicts are checked for the offices and the individual officials the measure empowers, with current, dated, sourced facts. Inferred interests are marked as suggestions. Open since D186 and D187 (December 12, 2026): the conflicts step now carries the demo's full conflicts guide, still reporting a tie with no source as not confirmed, and no bill has yet been run with it, so its output and cost have not been compared with the step before it. That run waits for the next batch of paid test runs.
   7. **Skeptic review.** A separate model call challenges each finding, then confirms, downgrades or drops it. Because a model asked to review tends to agree, the step is built and tested to resist that:
      1. The reviewer sees the finding and the bill text, but not the reasoning, confidence or wording of the step that wrote it, and is not told another model wrote it.
      2. Its instruction is to argue the strongest case that the finding is wrong, before giving a verdict.
      3. To confirm, it must quote the passage that makes the finding true. To drop, it must quote the passage or point to the missing fact that makes it false. A verdict without a quote is not accepted.
      4. Findings are sent in a different order on each run, and a sample is sent twice to check the reviewer gives the same verdict.
      5. It is tested on the evaluation set's mix of real findings and planted false ones. The step passes only if it keeps the real findings and drops the planted ones at rates set in M0, and the test reruns on every prompt or model change.
   8. **Specific inquiry and research:** for every critical finding, server-side web search finds and names exactly what is exempt, overlooked or excluded, with sources. Since D139 the reader chooses quick or deep research with the register: quick researches only the facts a finding cannot stand without; deep, the default, also researches every critical finding and has the Questions step study the industry or system the measure acts on first.
   9. **Stakeholders and bigger picture:** how each stakeholder role (advocates, national security officials, lawyers, legislators, judges) would likely read the provisions, and what the wider issue includes that the measure leaves out.
   10. **Check every claim of absence against the code.** A finding, an inquiry answer or a bigger-picture note saying that the law requires, forbids or supplies nothing is a statement of law in the negative. Gates 6 to 8 cannot hold it, because a claim that no provision exists has no passage to quote. This step looks for the provision that would fill the gap before the claim is shown.
       1. It runs on every claim of absence the run produced, in the findings, the inquiry answers and the bigger-picture map. It runs after substep 9, so the map's claims are included, and before substep 11, so a correction lands before any reader sees the text.
       2. A claim of absence is found by its form, not by its subject: the measure "does not require", "does not define", "places no duty", "nothing stops", "leaves open" or "remains available", or a bigger-picture row whose reach is marked untouched.
       3. For each one, the United States Code, the Statutes at Large, the Code of Federal Regulations and the current-law rule library are searched for a provision that supplies the missing rule, including one that binds a different actor or covers only part of the ground. The search terms, the sources searched and the date are recorded with the claim whether or not anything is found.
       4. Anything found is retrieved in full from an official source, read at the relevant passage, and saved as an authority in the rule library, on the same terms as pass 5 of `docs/m0-merge-plan.md`. A search snippet is never enough, and neither is a secondary source that describes the provision.
       5. The claim is then rewritten to what survives. A claim with nothing elsewhere stands as written and records that the search found nothing. A claim partly covered says what covers it, how far it reaches, and what is left. A claim fully covered is dropped, and the record says which provision displaced it.
       6. The reach label on a bigger-picture row is set from this step's result, not from the measure alone.
       7. Where the same overstatement appears on more than one measure, it becomes a check question on the pattern that produced it, under standing rule 1.1.

       Built on November 18, 2026 for the United States Code and the Code of Federal Regulations, with substeps 1 to 6 for findings: `docs/current-law-corpus.md`. The Statutes at Large, and inquiry answers and bigger-picture rows as searched claims with a row's reach set from the result, were added on November 19, 2026 (D130). Executive orders and presidential memoranda are searched live in the Federal Register, at most 4 per claim, never stored (D152, D153). Not yet built: the rule library, the semantic pass, and substep 7.
   11. **Writing:** both registers written to the style guide, then linted, with one correction round. Anything still failing is held back.
7. **Draft amendments on request.** Amendments are not written during the analysis. When a user asks for one on a finding, the tool drafts it as a machine-readable edit, taken first from the source's own fix, then the reader's fix, then generated. It is written in plain and professional language and must pass the same gates before it is shown.
8. **Build the gates.** A result is shown only if it passes all nine gates listed under How version 1 is checked. That includes the three integrity gates for statements of law: a quoted passage from the cited authority, found word for word by a script; a separate checker confirming support at the same strength; and use of current records only. The ninth gate covers the same claim in the negative, where there is no passage to quote: a claim that the law supplies nothing is held back until the search in substep 6.10 has been run and recorded.

   Statements of law written into a finding's prose, not only those a step declares, reach gates 6 to 8 since November 19, 2026 (D127): the check of statements of law, step PL, looks up each cited section in the current-law corpus, has a judge state it as the text has it and a separate checker confirm it. A finding that cites an executive order or a presidential memorandum gets that document fetched live from the Federal Register and checked the same way; a revoked, superseded or rescinded order (in whole or in part) and any memorandum support nothing and are labeled with why (D153, D155). Not yet covered: a law the corpus does not hold (the Statutes at Large, a public law by number, a court decision), whose statement is withheld if the finding depends on it and otherwise taken out.
9. **Proposed: build the instruction executor here.** The gate that every amendment applies cleanly needs an executor, but the build plan puts the amendment engine in M3, now in version 2. Proposed fix: build the instruction catalogue and executor from the current-law spec in M1, applied to the analyzed text itself. M3 then adds current-law resolution.
10. **Show real progress.** The wait screen reads the job's actual steps and estimates time from measured runs of similar length, replacing the demo's fixed estimate.
11. **Measure cost.** Record model cost and minutes for every step, by measure length. No run is stopped or refused for cost: the project lead decided the quote is a flat price at double the estimate and the project absorbs a run that costs more (D83, "We'll eat the cost if it goes over"; D100, "No, let's not cap it"; corrected in D111).
12. **Deferred (D106, November 18, 2026): moved to the separate evaluation and agent training project.** **Build the evaluation runner.** It runs the whole set and reports recall, precision, specificity, sourcing, anchors, style, amendments, and cost and time, for the plain review and the pipeline separately. It also reports the skeptic review's keep and drop rates. It runs on every change to prompts, models, the index or the pipeline. A fall in recall, precision or specificity blocks a release.
13. **Deferred (D106).** **Run the set end to end and record the baseline.**

**Done when.**

- [ ] Deferred (D106): The three demo measures and the rest of the evaluation set run end to end on the server.
- [ ] Deferred (D106): Baseline metrics are recorded for the plain single-prompt review and for the pipeline, side by side.
- [ ] Deferred (D106): The skeptic review keeps the real test findings and drops the planted false ones at the rates set in M0.
- [ ] No result contains an unsourced factual claim, an unresolved quote, or a statement of law without a supporting quoted passage.
- [ ] No claim that the law supplies nothing is shown without the record of the search that checked it.
- [ ] Every finding that cites a knowledge-index record names its id and the index version; a finding that cites none is shown with no pattern label (D141, item B1), and every cue cites a record.
- [ ] An amendment requested on any finding is drafted and passes the gates.
- [ ] Cost and time per measure are known, by length.

**Specified in.** Build plan: Analysis pipeline, Quality, and Cost. Current-law spec: Instruction catalogue.

### M2. Public tool on real bills

**Goal.** Anyone can open any bill or resolution in the current Congress by number, title or link and get its analysis. A bill that has already been analyzed opens its existing analysis instead of running again. The demo can then be retired.

**Starts after.** M1: the working pipeline and gates.

**Steps.**

1. **Create the legislative records.** Measures, text versions and sections, with the canonical identifiers from the data schema: a measure is 119-hr-9694, a text version adds the version code (119-hr-9694-ih), an amendment is 119-samdt-1234, a law is pl-119-38, and a Code section is usc-5-552. Identifiers are lower case, stable and readable in a link.
2. **Store official text as unchangeable.** A stored text version or source file never changes. A correction or newer source creates a new record that replaces the old one, and anything built on the old one is marked out of date rather than silently rewritten. Every outside fact stores its source, the source's own identifier, the retrieval time and a hash of what was retrieved.
3. **Build the resolver.** Every input becomes an identifier before anything else happens.
   1. A bill number such as "H.R. 9694" or "HR9694": normalize it, assume the current Congress unless one is given, and confirm it exists through the Congress.gov bill endpoint.
   2. A short or popular title: search the library first, then the Congress.gov titles data. Show the user the matches to pick from rather than guessing.
   3. A public law number or U.S. Code citation: map it to the enacting measure through Congress.gov or GovInfo. Built November 28, 2026 (D160): a law number opens the enrolled text of the bill that became it, as does any bill that became law, however it is given (D161); a Code citation lists the public laws in the section's source credit for the reader to choose from.
   4. A link from congress.gov, govinfo.gov, house.gov or senate.gov: read the identifier from the link where it is there; otherwise read the page for a bill number and confirm it. News sites are not read (D162). Links to congress.gov and govinfo.gov are built (D115). Built November 30, 2026 (D163, D164): a page on house.gov or senate.gov is read for the bills it links to, the bill numbers it writes and the bills' names it writes; every bill found is offered for the reader to choose, and a name that matches no bill's title is said. Any other link is refused with a reason.
   5. An uploaded file or pasted text: read the header ("119th CONGRESS", "H. R. 9694") for the identifier, then fingerprint the text and compare it with every stored version.
   6. A draft with no number: fingerprint only, stored as a private draft unless the user publishes it. Decided November 30, 2026 (D166): text that matches no official version is analyzed as reader-supplied, is private by default with no public or private choice before the analysis, and is offered for publishing to the public library after the analysis; it is never mixed into the official record.
4. **Fetch official text.** From Congress.gov and GovInfo, preferring the bill XML, then PDF, then plain text. Each file is stored once, by its content.
5. **Build fingerprinting and redirects.** Text is normalized and hashed. An exact match is the same version. A near match, measured section by section, is a revised version or a draft copied from a known measure, and the user is told which. Decided November 30, 2026 (D165): printing details (the printer's banner and page lines, line numbers, signature and attestation lines) are removed before comparing; a text is the same version only when every section's words match exactly, with no similarity percentage; otherwise the reader is told the closest official version and which sections differ from it. The comparison is built (`api/version_match.py`, November 30, 2026): a pasted text that is an official version is analyzed as that version, so substeps 1 and 2 hold for pasted text too, and the answer names the closest version and the differing sections otherwise. Shown on screen since December 10, 2026 (D167): the analyze screen says pasted text is private by default, and an analysis of pasted text opens with a note saying it matched an official version, differed from one (naming the sections), or matched nothing. Not built yet: substep 3. On a match:
   1. Same measure, same version, analysis complete: open the existing analysis, with no new run.
   2. Same measure, same version, analysis still running: open the wait screen for that run.
   3. Same measure, newer version: open the existing analysis with a banner saying newer text exists, offer to analyze it, and rerun only the sections that changed. Findings on unchanged sections carry over.
   4. No match: start a new analysis.
6. **Record freshness.** Every analysis records its run date and the index version it used. When the index grows, older analyses are flagged as eligible for a re-check. Server side built December 11, 2026 (`api/freshness.py`): a read of an analysis says when it started and finished, which index version it used, and `recheck` when the index has changed since; a label only, nothing is re-run or withheld. The note readers see waits for a mockup.
7. **Add accounts.** Email sign-in. Accepted amendments and notes are saved to the user's account, not the browser. Uploaded drafts and notes are private to the user or organization unless shared, encrypted at rest, and never merged into official records. Decided November 30, 2026 (D166): an analysis of an official bill is public by default and needs no account, only payment; a reader who marks one private needs an account. Decided December 10, 2026 (D167): reader-supplied text, private by default, is analyzed only for a signed-in reader ("I am concerned about data privacy and so are our clients"). A reader who is not signed in is refused and offered sign-in; a pasted text that is an official version word for word needs no account. Decided December 10 and 11, 2026 (D168, D169): readers sign in with a link emailed from no-reply@societylibrary.com through the project's Google Workspace, with no passwords and nothing purchased.
   - **Built December 11, 2026.** `api/accounts.py` (links that work once for 15 minutes, sessions of 30 days, only hashes of tokens stored), `api/mailer.py`, `api/schema/013_accounts.sql` (reuses the `account` table of `004_credits.sql`; adds sign-in links, sessions, and the owner and title of a draft), the `/account` routes in `api/web.py`, and the approved screens in `app/src/account/` (the sign-in box on the analyze screen, "Check your email", "My drafts", and "Signed in as" in the top bar). A draft is read, watched, amended and published only by the account that ran it; any other reader is told it does not exist. The same text pasted by two readers is two private analyses. A signed-in reader's drafted and accepted amendments are kept on their account (`api/saved.py`, `api/schema/015_saved_amendments.sql`, `app/src/result/measure/saved.tsx`) and follow them to another browser.
   - **Not built yet.** Saving notes to the account (the tool has no notes yet). Encryption at rest, which may be met by the host's disk encryption once hosting is decided (open decision: Hosting and budget). Organization accounts (below).
8. **Rebuild the demo's views as components** with the same design, rendering what the API returns:
   1. Home with the guided tour. Changed December 11 and 12, 2026 (D177, D178): the front page is designed anew and shown as working mockups before it is built, and the guided tour waits on it and is built right after it (D180). The new front page replaces only the demo's home page; every other demo page (the Knowledge base with its ten tabs, the Method, Examples, Analyze a measure) is kept, and the new top bar links to them. **Front page built December 12, 2026** (the project lead approved its mockup, "Great, please build it", D184): `app/src/front/` at the address `/`, the opening animation, the net, how it works, the library with its search bar, newest first, and the Society Library footer. Its three figures are counted by the server (`GET /figures`, `api/figures.py`), never typed in. The Knowledge base link opens the tool's own Knowledge base (step 8.7), and Methodology its Method tab until the methodology page is built (step 13). **Guided tour built December 12, 2026** (D188): `app/src/tour/`, started by "Take the tour" at the address `/library/demo-efta?view=full&tour=2`. It runs over the tool's own bill screen for the demo's Epstein Files Transparency Act example in the library, pressing the page's own buttons before each step, with the demo's words for steps 2 to 13 and the approved last step (D182, D184); finishing or skipping returns to the front page. The demo-page copy at `/tour.html` (D184) is removed.
   2. Step by step, the default first view for a measure.
   3. One-page summary.
   4. Full analysis with its seven tabs: Overview, In the text, Missing and outside, Conflicts of interest, Who is affected, The bigger picture, Amendments.
   5. The plain and professional switch.
   6. The library, analyze a measure, and the wait screen driven by real job progress.
   7. **The Knowledge base** (D180), built right after the front page: the demo's ten tabs (weakness patterns, official standards, method, follow-up questions, two-sided patterns, conflicts of interest, source index, measure types, question types and glossary), with the demo's layout and text, but reading the tool's current pattern library, index and method rather than the demo's older copies (the demo lists 332 patterns and 13 method steps; the tool has 533 patterns and 16 steps). Each new screen is shown as a mockup first. **Built December 12, 2026** (D188): `app/src/knowledge/` at `/knowledge`, one address per tab, inside the front page's top bar and footer, reading `GET /knowledge` (`api/knowledge_page.py`); nine tabs, without two-sided patterns (D185).
9. **Build measure pages** for every bill in the current Congress that someone opens: status, sponsors, committees and text versions.
10. **Build the reports queue.** Nothing about a named person, a conflict of interest or an inferred interest is held back for review before readers see it (D80, D119, D167). A reader can report a problem with any finding, and reports go to the project lead. Every confirmed error becomes a test case and, where it shows a gap in method, a change to the method. Server side built December 11, 2026 (`api/reports.py`, `api/schema/014_reports.sql`): `POST /analyses/{id}/findings/{finding}/reports` stores a report first and then emails it to the addresses in `LRT_REPORTS_TO`, so a mail failure loses nothing; `GET /reports` lists them for an account named there. Reports go to no-reply@societylibrary.com (D171, D173). Every report is kept; at most 20 are emailed in an hour, and the rest wait in the list (D172). The "Report a problem" link readers see waits for a mockup.
11. **Apply the engineering rules.** Highlights are placed from stored character positions checked at analysis time. Every view has keyboard access, screen reader labels and reduced-motion support, checked in automated tests. Interaction cues follow researched design practice, with no extra labels or repeated detail. Automated checks built December 11, 2026: `app/src/a11y.test.tsx` runs axe-core (the accessibility engine browsers' audit tools use) over the analyze screen with its sign-in box, the account pages, the example library and a finished analysis in all three reading modes, checks on the whole page that everything sits in a landmark, and holds the stylesheet's rule that turns off every animation and transition for a reader who asks for reduced motion. Color contrast is held by the design tokens check, since the test page is not drawn. Not yet checked automatically: the live screen while a run streams, and keyboard order beyond what axe judges.
12. **Keep the demo up** until this milestone is done (see Open decisions).
13. **Revive the methodology page, with a separate citation page** (project lead, November 19, 2026; D126). The demo's "Knowledge base" page had a Method tab and a Source index tab; version 1 brings them back as two pages. Scheduled December 12, 2026 (D180): built right after the front page, with the Knowledge base and the guided tour.
   1. **Methodology.** How the analysis works, step by step, stated precisely, with exact counts rather than round ones: how many sources, records, patterns and groups, how many sections of current law are searched and as of which release point and date, and what each step and gate does. Every count is read from the built index and corpus at build time, never typed by hand, so the page cannot drift from what the tool actually uses.
   2. **Sources, on their own page.** Every source listed by name with its reference URL, as a citation list, and linked from the methodology page. Generated from the index's own source records, so a source added to the index appears on the list without a manual edit.

**Done when.**

- [ ] Any current-Congress bill can be opened by number, title or link and analyzed on request.
- [ ] A second request for the same text redirects to the existing analysis.
- [ ] A newer text version reruns only the sections that changed.
- [ ] The demo can be retired.

**Specified in.** Platform Plan: Measure identity and deduplication, and Architecture and data model. Data schema: Principles and Legislative records. Build plan: Front end, Quality, and Security and privacy.

### M5. Interests and money

**Built after launch** (D190, December 12, 2026): version 1 launches without this milestone, and it ships as an update.

**Goal.** For each measure, the tool shows which industries, causes and foreign or government interests could gain or lose, including ones the text never names. It also shows the campaign money the sponsors, cosponsors and committee members received from those sectors. Every item says how it was reached and how strong the signal is. None is presented as proof that an interest is behind the bill.

**Starts after.** M1, because inference runs inside the pipeline, and M2, because the funding view attaches to the sponsors and cosponsors on measure pages. The funding-model decision, because it decides which data licences can be used. M4 is no longer needed first: this milestone loads the member and committee data itself.

**Steps.**

1. **Build the taxonomy.** Three tiers, checked on every measure and on every side of every issue.
   1. Economic sectors and industries: who gains or loses money.
   2. Single-issue and ideological causes, on all sides: who gains or loses on a cause.
   3. Government and foreign interests: foreign governments and state-owned firms, security and intelligence agencies, military branches, federal agencies gaining budget or discretion, and state and local governments.
   4. The proposed starting point for sector codes is OpenSecrets' industry and interest-group coding, taken from its bulk data. That data is licensed for non-commercial use, so this depends on the funding model. The fallback is a taxonomy built from government sources only.
2. **Load members and committees.** Moved here from M4, which is now in version 2. Member records from Congress.gov, with the D.C. office phone. Committee assignments by party and rank from the community-maintained congress-legislators files, because the Congress.gov committee endpoint has no rosters. Campaign committee identifiers for each member from the same files. Each roster carries its as-of date.
3. **Build inference from the text.** For each operative provision, the pipeline asks who gains money, market share, discretion, delay or protection from liability, and who bears the cost. Examples of the mechanics it looks for: a threshold only a few firms meet; an exemption fitted to one business model; a definition that leaves a product out; a procurement, tax or grant-formula change; a deadline only incumbents can meet; preemption of state rules an industry opposes. Each answer is mapped to the taxonomy.
4. **Load lobbying filings** from the free Senate lobbying disclosure API: registrations and quarterly reports, with clients, issue codes, the specific issues text, the bill numbers mentioned (linked to measures), lobbyists and the agencies contacted.
5. **Load campaign money** from the OpenFEC API, with a key. For the sponsor, every cosponsor and the members of the committee the bill was referred to, total the money from political action committees and from individuals, grouped by employer and sector, for the current and previous election cycles. Include campaign committees and leadership PACs. Employers and PACs are mapped to sectors with the taxonomy's codes. Contributions are stored as totals, never itemized in the product.
6. **Keep three kinds of signal separate.**
   1. Inferred from the text: shown as "could benefit" or "could bear costs", with the provision, the reasoning and the signal strength.
   2. Context: firms and groups lobbying on the same issue area or on companion bills, past lobbying on the law being amended, and campaign money to the sponsors from the sector. In version 1, companion bills come from the related bills Congress.gov lists, and the law being amended comes from the bill's own citations. Version 2's relationship index (M4) widens both.
   3. Documented: the text names the group or product, lobbying filings list the bill, foreign agent registrations, or sourced reporting or testimony. Shown as "documented", with the source linked.
7. **Assign signal strength by rule.** Strong: documented, or a clear mechanism backed by two or more context signals. Moderate: a clear mechanism backed by one context signal. Possible: a plausible mechanism not yet corroborated, still shown and labeled, with a pointer to where a reader could check it.
8. **Build the member funding cards.** Each card shows the sector's share of the member's total receipts, whether the member sits on the committee the bill was referred to, and whether the same sector reported lobbying on the bill. It reads as data, for example "received $X from \[sector\] PACs and employees in the 2026 cycle". It also shows money from the same field even where that sector is not on the bill's map.
9. **Apply the safeguards.**
   1. The same checks run on every measure and every member, in both parties.
   2. Costs are shown beside benefits.
   3. Inferred items say "could", show the provision and the reasoning, and never assign motive.
   4. Campaign money carries a note that a contribution does not show that a vote was bought.
   5. Personal ties of named officials follow the existing conflict-of-interest method.
   6. Users can propose and dispute entries. Proposals appear as possible items marked as user-submitted until reviewed.
   7. Interest and conflict findings are not held for review before readers see them (D167); a reader can report a problem with any of them.

**Done when.**

- [ ] Every interest flag shows its signal type and evidence.
- [ ] Review data meets the agreed error threshold (see Open decisions).

**Specified in.** Platform Plan: Interest and lobby mapping. Data schema: People, money and interests. Build plan: Legal and reputational.

### M6. Launch readiness

**Goal.** The tool is checked for load, cost, security, accessibility and the legal soundness of what it says about people before public launch.

**Starts after.** M0, M1 and M2. Since D190 (December 12, 2026), version 1 launches before M5, which follows as an update; M5's claims get the legal review of step 4 when it ships.

**Steps.**

1. **Load and cost tests.** Run the tool at expected traffic and check the cost levers work: redirecting to existing analyses; caching each step's results by its inputs; routing only the relevant index records to each step; smaller models for classification, extraction and style checks; and analysis only on request, never the whole Congress. No run is stopped for cost (D83, D100); the test confirms the measured estimate stays above what runs actually cost.
2. **Security review.** First pass on the hosted site December 12, 2026 (D191): every reply carries HTTPS-only, no-framing, no-type-guessing and referrer settings (`api/serve.py`); the development route listing is not served; the sign-in limits read the visitor's address from Fly's own header, which a visitor cannot forge (`client_address` in `api/web.py`). Checked by `tests/web_serve_check.py`. Still to do: encryption at rest is Fly's disk and database encryption, to be confirmed in writing; the audit log; a stricter script policy tested on every page.
   1. Model and data-service keys live only on the server.
   2. Uploaded drafts and notes are private unless shared, encrypted at rest, and never merged into official records.
   3. Model calls use API terms under which inputs are not used for training, and the privacy notice says so.
   4. Organizations are kept apart in the database, with access checks tested automatically.
   5. Every change by a user or a job is in an append-only audit log.
3. **Accessibility review.** Keyboard access, screen reader labels and reduced-motion support on every view, already checked in automated tests, reviewed as a whole.
4. **Legal review of claims about people.**
   1. Interest and conflict findings use the signal-strength wording and always say what they rest on.
   2. Claims about named people carry a source and a date. They are not held for review before publication (D167).
   3. Data licences are respected, OpenSecrets bulk data in particular.
   4. A correction and takedown process with a published contact.
5. **Operations.** Monitoring of sync jobs, job failures, model errors and spend. Alerts when an outside feed changes format. Daily backups. Staging and production environments. Congress.gov requests kept under 5,000 an hour per key.
6. **Fact freshness.** Claims about people's roles and relationships carry the date they were checked, and are rechecked on a schedule and whenever a measure is viewed after that date.
7. **Retire the demo,** or redirect its pages to the new tool (see Open decisions).

**Done when.**

- [ ] The load and cost tests pass.
- [ ] The security review passes.
- [ ] The accessibility review passes.
- [ ] The legal review passes.

**Specified in.** Build plan: Cost, security and operations, and Milestones.

## Version 2

Version 2 adds current law and comparison (M3), then tracking and action (M4). Both build on the measure records and stored text that version 1 creates, so nothing in version 1 has to be redone.

### M3. Current law and comparison

**Goal.** For any bill that changes existing law, the tool shows the law as it would read, with its sources and an as-of date. Any two legal texts can be compared side by side: an introduced amendment bill against the law it amends, two versions of one bill, competing bills, or an amendment to a pending bill. Each change is labeled by purpose, with findings beside it.

The engine answers two questions, not one. The first is what a bill changes, which steps 1 to 17 cover. The second is whether a rule a bill leaves out already exists somewhere else in federal law, which step 18 covers. The second question was added on November 14, 2026 by decision D25, which made a claim of absence subject to the ninth gate. Substep 6.10 of M1 is the stopgap that runs that check by hand until step 18 exists, and the two use the same record shape so the handover needs no rewriting.

**What "as-amended text" means, and why accuracy is a question at all.** The bill's own text and the current law are both copied exactly from official sources, so neither can be wrong. The as-amended text is a third text: the law as it would read after the bill's changes are made. Nobody publishes it for most bills, so the tool has to produce it.

Most bills do not contain the new version of the law. They contain editing instructions, for example: *Section 552(b) of title 5, United States Code, is amended by striking "30 days" and inserting "60 days".* To show the reader the result, the tool carries out each instruction on the current law. That step can go wrong in four ways:

1. **Finding the right spot.** "30 days" may appear twice in the subsection, and the instruction may not say which one.
2. **Renumbering.** Inserting a new paragraph (3) turns the old (3) into (4). Later instructions use the new numbers, while cross-references elsewhere still point to the old ones.
3. **Out-of-date current law.** If the official U.S. Code is months behind, another law may already have changed the subsection, so "strike '30 days'" finds "thirty days" instead.
4. **Order.** A bill can stack dozens of instructions on one section, each applying to the result of the one before.

Congress publishes merged texts in only two cases: House comparative prints for some bills before a floor vote, and updates to the U.S. Code after a law is enacted. For every other bill, and every bill when first introduced, the tool builds the merged text itself. The rule is therefore: whenever the tool shows "the law as this bill would change it", that text must match exactly what an official comparative print would show. Where the tool cannot be certain, it shows the instruction beside the current law and does not guess. Where an official print exists, the tool shows the official print instead of its own version.

**Starts after.** Version 1. M2's stored text versions, section trees and measure pages, and the M1 instruction executor, if built there.

**Steps.**

1. **Load the current-law sources,** in this order of preference:
   1. The U.S. Code from the Office of the Law Revision Counsel, as USLM XML release points. 27 titles are positive law and are legal evidence of the law; the rest are prima facie evidence.
   2. The House Legislative Counsel's statute compilations on GovInfo, for laws not in the Code or in titles not enacted as positive law. These are unofficial and must never be presented as the law.
   3. Enacted public laws from GovInfo: USLM XML from the 113th Congress (2013) on, and Statutes at Large volumes from the 108th Congress (2003) on.
   4. The Code of Federal Regulations from the Government Publishing Office, as eCFR bulk XML with its daily issue dates. Regulations are not statutes and are never shown as statutes, but step 18 has to search them, because a duty a bill leaves out is often carried by a rule rather than by an Act.
   5. Before relying on them, measure how far Code release points lag behind enactment over the last two years, and count how many Acts amended by current-Congress bills have a compilation.
2. **Build the current-law resolver.** For each provision a bill amends, it produces a current-law record.
   1. A target named as a Code section: take it from the latest release point.
   2. A target named as a section of an Act: if the Act is classified to a positive-law title, use the Code section. Otherwise use the compilation if one exists, and the enacted law if not.
   3. Bring the text forward: apply every later public law that amends the target, oldest first, with the same engine used for bills.
   4. Assign a status and show its exact wording: official current, official prima facie, compilation current, enacted with no later amendments, reconstructed by the tool ("verify before relying"), or unresolved ("current text could not be confirmed", with the reason).
   5. Store the full provenance chain, which any user can open from the view: source, source version, retrieval date, file hash, each law applied and its result.
   6. Poll release points and compilations daily. A new release point marks older records out of date. They are rebuilt on next view, and any analysis or comparison built on them is flagged "current law has changed since this was produced."
3. **Parse bill XML.** Build the section tree from the bill's own structure elements. Read machine-readable citations to the law being amended, and quoted blocks and quoted strings for language to insert or strike. Separate out the amendatory sections. Where only PDF or plain text exists, rebuild structure from numbering and indentation, mark every instruction as parsed from text with lower confidence, and show a banner.
4. **Complete the instruction engine** for every form in the drafting manuals: strike; strike and insert; strike each place it appears; insert before or after; insert or add a structural unit; delete a unit; redesignate; amend to read as follows; repeal; changes limited to the lead-in or closing text; nested instruction lists; and conforming amendments spread across many laws.
   1. Run instructions in the order the bill gives them, each seeing the result of the one before. Effective dates are listed separately.
   2. Record every instruction's target, operation, match count, before and after text, and status: applied, ambiguous, no match, target missing or unparsed.
   3. Send only instructions the rules cannot classify to a language model, which returns an operation from the catalogue. The engine executes it and marks it as model-classified. Model output is never used as the amended text itself.
5. **Compute confidence from rules,** not from a model's opinion: high, medium, low, or not shown. When an instruction fails, show it highlighted with the reason in plain words and a report button, rather than a guessed result.
6. **Turn failures into findings.** Strings that do not match current law, redesignations that leave cross-references pointing to the wrong unit, "each place it appears" changes that hit unintended places, and amendments to provisions already repealed all go to the analysis pipeline.
   1. The engine also checks the measure's own borrowed references, which is the pattern `cross-reference-rot` added by decision D25. For every place the text takes a definition, a list or a standard by citing a numbered subdivision of another law, the resolver opens that subdivision in the current release point and reports whether it still holds what the citing text assumes. Because step 1 loads release points over time, the same check runs across them, so a reference that was right at enactment and was severed later by a renumbering is found rather than assumed. A severed reference is a finding on the measure under review, and a severed reference in an already enacted law is a finding on that law.
7. **Use official prints first.** When an official House comparative print or a committee report's changes-in-existing-law section exists for the exact text version, show it, labeled as official, instead of the tool's own output. The engine still runs in the background, and any difference is logged as a test case.
8. **Align freestanding texts** (versions, companions, competing bills, substitutes), strongest match first:
   1. Same number and heading: paired.
   2. Same heading, different number: paired and marked as moved.
   3. Wording similarity above a tuned threshold: paired and marked as rewritten, with a score.
   4. Subject similarity when wording differs heavily: proposed as a pair with low confidence, for the user to accept or re-pair.
   5. Anything left is "only in A" or "only in B". Users can re-pair by hand, and their pairings tune the thresholds.
   6. A bill that both restates sections and amends current law gets both treatments.
9. **Build the comparison records:** comparisons, section pairs and instruction results. A comparison is stored once per pair of inputs and engine version, and cached until either side changes.
10. **Build the Compare view.** Two panes aligned passage by passage, with deletions struck through and insertions highlighted. A margin card on each changed passage gives the kind of change, its purpose label and any findings it affects. A filter shows only changes that touch findings. A third pane opens for the user's counter-draft.
11. **Label each change by purpose,** suggested from the text and correctable by users:
    1. Close a gap or loophole: strikes an exception, replaces "may" with "shall", changes "all" to "each", adds an enforcement route, or widens a definition to reach evasions.
    2. Expand scope: new covered persons, products, agencies or activities.
    3. Narrow or weaken: adds exceptions or waivers, raises thresholds, adds discretion, or delays dates.
    4. Update or reauthorize: new dates, dollar amounts or authorizations, or an extended sunset.
    5. Respond to a court or agency reading: overrides a holding or restates a term.
    6. Technical and conforming: cross-references, punctuation, numbering or names.
    7. Repeal.
12. **Show findings beside the changes.** Each finding on the left text is marked closed, narrowed, untouched or worsened on the right, and new problems on the right are added. The untouched list shows what an amendment leaves open.
13. **Build the ways in.**
    1. A line under a measure's title naming the laws it changes, and a Changes to current law tab beside Text and Analysis. The tab's header always states its source.
    2. A "See this change in the law" link on every finding tied to an amendatory provision.
    3. A Compare button in every page header. The user picks each side from a bill number, public law, Code section, link, library search or upload. If one side is an amending bill, its target is offered as the other side.
    4. Law and Code section pages that list the pending bills that would change them, filled in fully once M4's relationship index runs.
    5. Uploaded draft amendments are read for their instructions and offered comparisons against current law and against pending bills that change the same sections.
14. **Build what happens after Compare:** confirm the pair, fetch both texts, line them up, show the view, and offer to check only the changed passages, with full analysis of either side as a separate choice. From the right pane, the user can draft the next amendment in plain words and have the tool write the matching amendatory instructions in House or Senate form, then compare the draft against both the original law and the pending amendment. Each comparison gets its own link.
15. **Handle the hard cases:** omnibus and appropriations bills (per-law index, one target at a time); substitutes (treated as a new text version); amendments to amendments, which cite page and line numbers; text not yet published ("text not yet available" rather than a guess); reintroductions; targets amended after the bill was drafted (reported as a finding); Code notes; effective dates and sunsets (shown on a timeline); and tables and formulas (whole-table replacement only in version 1).
16. **Build the test corpus.** At least 300 enacted public laws and 100 bills with comparative prints, from the 113th Congress on, mixed by size, target type and instruction form, with every instruction form appearing at least 30 times. Ground truth comes from House comparative prints and committee reports, before-and-after statute compilations, and before-and-after Code release points. It is rerun on every engine change.
17. **Run the worked example:** H.R. 9694, the Epstein Files Transparency Act II, against Public Law 119-38.
18. **Build the coverage search,** which answers the ninth gate's question: does any federal provision already supply the rule this measure leaves out? This is a different problem from the rest of M3. Steps 1 to 17 start from a citation and resolve it. This step starts from a described rule and has to find the citation, or establish that none was found. It depends on step 1's loaded sources and reuses step 2's provenance and staleness machinery.
    1. **Turn the claim into a query.** A claim of absence has three parts: the actor that is not bound, the duty that is not imposed, and the subject it would cover. The step writes them as a structured triple and stores it with the claim, so the search is reproducible by someone who did not run it and re-runnable when the corpus moves.
    2. **Search the corpus two ways.** A lexical pass over the Code, the Statutes at Large and the Code of Federal Regulations, because statutory duties are written in a small set of forms ("shall not disclose", "it shall be unlawful for", "no person may", "each agency shall"). Then a semantic pass over the same corpus, section by section, using the vector search already in the stack from M0. The rule library from the merge is searched first, because a rule already checked there needs no new authority.
    3. **Read the candidates in full.** Every candidate provision is retrieved in full from an official source, saved as an authority, and read at the relevant passage. A result from a search index entry, a snippet or a secondary description is never enough to support either a positive or a negative answer.
    4. **Verify with the same two checks as the merge.** A script finds each quoted passage word for word in the saved authority text. Then a separate model, given only the claim and the saved text, reports whether the passage imposes that duty on that actor at that strength, covers part of it, or does not address it. Anything but a clear answer sends the candidate back rather than into the result.
    5. **Produce a coverage record, not a yes or no.** Its verdict is one of: `none_found`, with the query, the corpus versions and the date; `partial`, naming the provision, which actor it binds, how far it reaches and what is left; or `displaced`, naming the provision that supplies the rule in full. The record carries the full provenance chain, as step 2.5 requires.
    6. **Say what a negative result means, and no more.** A search cannot prove that nothing exists anywhere in federal law. A `none_found` record therefore states what was searched and how, and the claim it supports is worded to that bound: no provision was found in the Code, the Statutes at Large and the Code of Federal Regulations as of a stated date. The tool never writes that the law does nothing.
    7. **Re-search when the corpus moves.** A new release point, a new public law or a new eCFR issue date marks every `none_found` record older than it for re-search, by the same mechanism as step 2.6. An analysis resting on a stale negative is flagged "current law may have changed since this was checked", and a re-search that finds something turns the old claim into a correction, not a silent edit.
    8. **Feed the pattern library.** Where the same overstatement is corrected on more than one measure, the correction becomes a check question on the pattern that produced it, under standing rule 1.1. This is the route by which the tool learns which of its own patterns habitually overstate.
19. **Build the coverage search's test corpus,** separately from step 16, because the failure it has to catch is the opposite one. Step 16 tests whether a shown text is right. This tests whether a negative is trustworthy.
    1. **Seeded positives,** where a provision does exist and the search must find it. The first three are the cases that produced decision D25: that the Stored Communications Act, the Wiretap Act, the pen register statute and the Driver's Privacy Protection Act already bind state and local agencies; that 15 U.S.C. 9901 already bars a data broker from selling sensitive data to four named countries; and that 5 U.S.C. 552 already reaches records at agencies other than the one a disclosure bill names. Each was found by hand and read in full, so each has a known right answer.
    2. **Seeded negatives,** where no provision exists and the search must come back empty. The three from the same decision are that no federal statute restricts state or local use of facial recognition or automated plate readers, that none bars a state or local agency from buying data it would need a warrant to obtain, and that none imposes a general duty on companies that collect personal data.
    3. **Planted near misses,** a provision that binds a different actor, covers part of the ground, or was repealed, so the step is tested on `partial` and on the difference between absent and inapplicable.
    4. **Measured on both sides.** Recall on the positives and the false-negative rate on them matter most, because a missed provision is what the gate exists to prevent. A false positive on the negatives is also a failure, because it would drop a true finding. Both are reported on every change to the step, the corpus or the models, and a fall in either blocks a release.

**Done when.** Two bars, one for each question the engine answers. For the coverage search: every seeded positive in step 19 is found and verified, no seeded negative returns a false provision, and no claim of absence reaches a reader without a dated coverage record saying what was searched. For the as-amended text: a single word can change what a law does, so the tool must never show a wrong as-amended text. The current-law spec allowed 0.2 percent of high-confidence results to be wrong; this roadmap tightens that to none. The 98 percent figure stays, but it measures how often the tool can show a reconstructed text at all, not how often a shown text may be wrong. Anything below certainty is shown as the instruction beside the target text, never as a guess.

- [ ] On the whole test corpus, every as-amended text the tool shows with high confidence matches the official result exactly, after whitespace only is normalized. A single mismatch blocks release.
- [ ] Every wrong result in the corpus is caught and shown as an instruction the tool could not apply, never as finished text.
- [ ] At least 98 percent of instructions execute to text identical to the official result.
- [ ] At least 95 percent of section pairs match a human-labeled pairing.
- [ ] At least 85 percent of corpus measures get an as-amended view.
- [ ] H.R. 9694 against Public Law 119-38 shows every change in the worked example.

**Specified in.** Platform Plan: Comparing measures side by side, and What the user sees and does. Current-law spec: every section. Data schema: Relationship and comparison records.

### M4. Tracking and action

**Goal.** The tool keeps a small record of every bill and resolution in the current Congress and tells users when something they follow changes: a new version, an amendment, a competing bill, an official comparison print, or a committee action. From any finding, an action panel shows who can act on it now and how to reach them.

**Starts after.** M2 for measure records and pages. M3 for alerts about current law and official prints.

**Steps.**

1. **Set up the three storage tiers.** A measure moves up a tier only because a user did something with it, or because it is directly related to a measure users already track. Nothing is analyzed automatically.
   1. Metadata, for every measure in the Congress: identifier; official, short and popular titles; sponsor; cosponsor count; committees; latest action and date; policy area; related-bill identifiers; the list of text versions with dates and links but not the text; and targets read from titles. Filled by the nightly sync.
   2. Text, for measures someone has opened, compared, analyzed or followed, plus the laws they amend. Fetched on demand and cached by version.
   3. Analysis, for measures someone asked to analyze. On request only.
2. **Build the sync jobs,** each tracking its own position, last success, last error and requests used.
   1. Nightly metadata sweep: ask the Congress.gov bill list for every measure updated since the last run and refresh its metadata. The API allows 5,000 requests an hour per key, so a night's changes fit easily. The first load of a Congress is spread over several nights.
   2. New text feed: ask GovInfo for bill text packages added or changed since the last run. Each is a new printed version, recorded in the metadata and fetched only if the measure is in the text tier.
   3. Amendment feed: pull House and Senate amendments updated since the last run. Each names the bill or earlier amendment it changes.
   4. Text-tier watch: for those measures only, check actions, committee activity and related bills in detail, and run relationship detection on new text.
   5. Daily tracking of every measure in the library: a new referral, hearing, markup, report, vote or text version updates the page and notifies followers. A new text version triggers the partial re-analysis from M2.
3. **Build relationship detection.**
   1. Types: amends a law; amends a Code section; amends a pending measure; new version of the same measure; companion; competing; reintroduction.
   2. Cheap signals from metadata: "To amend the \[Act\]" or "To amend title \[N\]" in the official title, looked up in a name index built from enacted laws' short titles and the Code's table of popular names; short titles such as "\[Act\] II" or "\[Act\] Reauthorization Act"; related bills designated on Congress.gov; amendment records; the CRS summary; and title and subject similarity across Congresses.
   3. Confirmation from text: when a signal touches a measure in the text tier, fetch the other measure's text and read its citations, which confirm the target and the sections that change.
   4. Confidence shown to users: confirmed (the text cites the target, or an amendment record names it), likely (the title names an Act that resolves to one law, or Congress.gov lists the bills as related), or possible (similar subject and title, or only a CRS summary mention).
   5. Store one record per pair, keyed both ways, so a law's page lists everything that would change it and a bill's page shows what it changes.
4. **Show flags on pages.**
   1. A law: "2 pending bills would change this law", listing each with type, confidence, sponsor, status and sections affected, with Compare beside each.
   2. An amending bill: "This bill amends Public Law 119-38, sections 2(b), 2(c) and a new section 4", with Compare with current law.
   3. A newer version: "Reported version available, \[date\]", with Compare versions.
   4. Filed amendments: "4 amendments filed for markup" or "for the floor", with Compare beside each.
   5. A companion or competing bill: "Senate companion: S. \[number\]", with Compare bills.
   6. Possible relationships sit in a collapsed "possibly related" list that asks the user a question, such as "Does this bill change Public Law 119-38?" Answers feed the relationship records.
5. **Build follows and alerts.** A user can follow a measure, a law, a Code section, a committee or a subject. Alerts arrive in the app and by email, at once or as a daily digest, and each opens the comparison with both sides already chosen. Alerts fire when:
   1. a new measure that would change a followed law or section is introduced, or its link is confirmed;
   2. a followed measure gets a new printed version, and when that version changes the as-amended result;
   3. an amendment to a followed measure is filed, adopted or rejected;
   4. a followed measure is referred, marked up, reported or voted on;
   5. an official comparative print is published for a followed measure;
   6. current law changes under a saved analysis or comparison;
   7. another measure or amendment changes the same provision.
6. **Load members and committees.** Member records, committee rosters and D.C. office phones are already loaded in version 1 (M5). Add contact forms and district offices from the same congress-legislators files.
7. **Build the action panel,** opened from any finding or measure page:
   1. Where the bill is now, and the next step at which an amendment can be offered.
   2. The committee and subcommittee it sits in, with the chair and ranking member first, then members by rank.
   3. For each member: party, state and district, D.C. office phone, contact form and district offices. The user's own representative and senators are marked when the user gives a ZIP code.
   4. The sponsor and cosponsors, who can be asked to offer a fix themselves.
   5. The finding in plain language and the professional amendment, ready to copy into a call script, a letter or testimony.
   6. Each roster's as-of date, with a link to the committee's own site to confirm.
   7. The tool supplies contact details and the user's own words. It never sends messages for the user.

**Done when.**

- [ ] In a week-long test, alerts fire within a day of the underlying Congress.gov update.
- [ ] Every page shows its relationship flags with their confidence.
- [ ] The action panel lists the right committee, its members and their contact details, with an as-of date.

**Specified in.** Platform Plan: Tracking a whole Congress, Detecting relationships, What the user sees and does, and Congressional tracking and the action panel. Data schema: Users and activity, and Sync.

## Later

These items are not yet assigned to a version or ordered among themselves.

### Checking new court cases

**Goal.** Keep the rule library current after launch, so a rule that courts narrow or overrule stops being used. **Proposed:** the steps below come from the November 12 discussion and are not yet in the Platform Plan.

**Steps.**

1. For every rule in the library labeled current, record the leading case or cases it rests on.
2. On a schedule, search a public case-law database, such as CourtListener, for newer federal appellate and Supreme Court opinions that cite each leading case.
3. A separate checker reads each new opinion and reports, with quoted passages, whether it narrows the rule, overrules it, simply applies it, or does not address it.
4. A rule reported as narrowed or overruled is pulled from use at once. Analyses that relied on it are flagged as eligible for a re-check.
5. The rule is rewritten from the new opinion and must pass the same quote-and-support check as any statement of law before it returns to use.
6. An opinion that only applies the rule is logged as further support.
7. Every change to the library is listed in a report to the project lead.

**Done when.** A rule overruled by a newer opinion is pulled from use within one scheduled run, in a test built from a real past overruling such as Chevron's in 2024.

### State version

**Goal.** Red-team state bills with the same method.

**What already exists.** The state material gathered so far is kept in the index, labeled as state, including about 440 Sutherland records on state title and single-subject rules. The reading cut from the treatise round is kept in the queue for this version: Sedgwick, and the chapters of Sutherland and Black that the reading plan marked as state-only.

**Steps.**

1. Run the queued state reading through the same read-and-check process as the federal sources.
2. Write the state version's plan. It is not yet in the Platform Plan, so its design, sources and data feeds are still to be decided.

### Organization accounts and single sign-on

**Goal.** Shared workspaces for organizations, beyond the email sign-in version 1 starts with. The build plan puts organization accounts and single sign-on after the first release, but also lists organization workspaces for private drafts among the new views. Which part lands in version 1 is listed under Open decisions.

## How version 1 is checked

A result is shown only if it passes every gate below. A failing result is held back, not shown with a warning.

1. Every quoted passage appears in the measure's text.
2. A finding that cites a knowledge-index record names its id and the index version, and every cue cites one. A finding that cites none is shown with no pattern label rather than held (D141, item B1).
3. Every factual claim about the world carries a source and a date.
4. Every generated string passes the style check.
5. Every amendment applies cleanly to the text it amends.
6. Every statement of law carries a passage from the authority it cites, and a script finds that passage word for word in the source.
7. A separate checker, not the one that wrote the claim, confirms the passage supports the claim at the same strength. A passage that contradicts the claim, does not address it, or is more hedged than the claim blocks it.
8. Statements of law come only from index records labeled current, never from the model's own memory.
9. Every claim that the law requires, forbids or supplies nothing has been searched for in the United States Code, the Statutes at Large, the Code of Federal Regulations and the rule library, and carries the record of that search. Gates 6 and 7 cannot reach these claims, because a claim of absence has no passage to quote.

**Evaluation.** The evaluation set starts at 15 measures in M0 and grows to at least 50. Recall, precision, specificity, sourcing, anchors, style, amendments, cost and time are measured on every change. A fall in recall, precision or specificity blocks a release. The plain single-prompt review is scored on the same measures, so the gain from the pipeline is always visible. The skeptic review is tested on real findings it must keep and planted false findings it must drop.

**Regression tests.** Every confirmed error becomes a permanent test. The set includes bills built to trigger known traps: "may" and "shall", an agency's reading of an unclear term, and a deadline with no stated consequence. The tool fails if it states a rule that is no longer current law.

## Standing rules

These rules apply to every version. The full set is in the Working principles tab of the Platform Plan.

- A fix found on one bill becomes a change to the method, so every later bill gets it.
- Scope is U.S. federal legislation. State material already gathered is kept, labeled as state, for the state version.
- The tool states current law only. Rules that courts have abandoned stay in the archive and are never used.
- A claim that the law supplies nothing is checked against the law before it is made, because there is no passage to quote for it.
- No pattern is retired for lacking a source, and no detail is cut to save space.
- Inferred interests are labeled as suggestions, never as proof.
- Plain language reads at about a 7th-grade level. Nothing the tool writes uses em dashes.
- Cheaper models do mechanical work. The strongest model does analysis and checking.
- Every plan, spec and instruction is written explicitly and in full, so it can be carried out by someone who has not seen the conversation behind it, including Claude working from a different account. Terms are defined where they are first used, files are named with where they live, decisions say who made them and when, and proposals are marked as proposals.

## Open decisions

These decisions are gathered from the build plan, the Platform Plan and its two spec tabs. Each is listed with the milestone that needs it settled first.

**Needed before M0**

- [ ] **Version 1 boundary.** Decided November 12: version 1 is M0, M1, M2, M5 and M6; version 2 is M3 and M4.
- [ ] **Process patterns.** Sorted by detection route in `docs/process-pattern-detection.md` (D39, November 14, 2026): ten of the 22 need no new data and become ordinary text patterns, three fail the in-scope test and get no detection rule, and one moves to M5 as an interest signal. Nothing is built from it yet.
- [ ] **Stack.** Decided November 14, 2026 (D35): TypeScript and React front end, Python API and workers, PostgreSQL. The Python web framework is FastAPI, chosen November 18, 2026 (D104) when the live analysis screen first needed an HTTP server.
- [ ] **Hosting and budget.** The cloud provider, who holds the API account, and a monthly ceiling for model and hosting spend during M1 and M2. Decided December 12, 2026 (D191): Fly.io, about $20 a month for hosting, deployed from the project lead's Mac with no host given access to GitHub; the tool runs at https://legislation.societylibrary.org since D205, and the demo moved to https://demo.legislation.societylibrary.org. A ceiling on model spend is still open.
- [ ] **Evaluation set reviewers.** Who reviews the evaluation set, and whether to pursue the collaboration on testing for recalled critiques.

**Needed before M2**

- [ ] **Access.** Whether analyses are public by default or private to an organization until published, and whether running a new analysis needs an account. Decided November 30, 2026 (D166): an analysis of an official bill is public by default and needs no account, only payment; marking one private needs an account. Decided December 10, 2026 (D167): reader-supplied text, private by default, needs an account.
- [ ] **Organization workspaces.** Whether organization workspaces for private drafts land in version 1, or wait with organization accounts and single sign-on.
- [ ] **Private drafts.** Whether a user's uploaded draft is ever matched against other users' drafts. The plan's proposed default is no.
- [ ] **Reviewers.** Who staffs the review queue for findings about named people and inferred interests, and what error rate allows sampling instead of full review. Decided December 10, 2026 (D167), applying D80 and D119: nothing is held before publication; readers can report a problem with any finding, and reports go to the project lead.
- [ ] **The demo.** It stays up until M2 is done. Confirm, and whether its pages then redirect to the new tool.

**Needed before M3**

- [ ] **Release point list.** Whether GovInfo or the Law Revision Counsel publishes a reliable machine list of which public laws each Code release point includes.
- [ ] **Comparative prints in bulk.** Whether comparative prints can be fetched in bulk from docs.house.gov, and in what format. This sets how fast the test corpus can be built.
- [ ] **House comparison tool.** Whether any output or method of the House's internal Comparative Print Suite is published beyond the prints themselves.
- [ ] **Senate amendments.** Whether Senate amendments, which have no comparative-print rule, ship with the same confidence wording or a stricter one.
- [ ] **Unmatched uploads.** The policy for uploaded text that matches no official version. The plan's proposal: analyze it as user-supplied with the same engine, and never merge it into the official record. Decided November 30, 2026 (D166): as proposed; private by default, with the option to publish to the public library offered only after the analysis.

**Needed before M4**

- [ ] **Committee rosters.** Whether to cross-check the community-maintained rosters against the chambers' own published rosters.
- [ ] **Shared advocacy drafts.** Whether users may share or co-sign advocacy drafts with each other on the platform.

**Needed before M5**

- [ ] **Funding model.** Free, nonprofit or paid tiers. This decides which data licences can be used, OpenSecrets in particular.
- [ ] **Interest flags.** Who may propose interest flags, who reviews them, and the error threshold that closes M5.
