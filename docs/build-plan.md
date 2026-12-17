# Build plan

## Where the demo stands

The demo is a single web page (about 900 KB) built by a Python script from an HTML template, inline JavaScript with no framework, and JSON data. It shows three measures that were analyzed in advance: the Epstein Files Transparency Act (16 findings, 13 amendments), the Massie and Boebert Surveillance Accountability Act (21 findings, 18 amendments) and the Green New Deal resolution (12 findings, no amendments). Every finding, quote, source, stakeholder view and conflict claim for those three is stored text. Nothing about them is computed when a user opens the page.

The page can analyze a new measure only when it runs inside Claude and the viewer grants it access to a model. In that case it runs five model passes in the browser: classification and promises, findings and amendments, a skeptic review, a specific inquiry on critical findings, and a style rewrite checked against the style guide. Anywhere else, a new measure gets only a type label and keyword highlights. The link box never fetches anything; a user must paste or upload text.

**What carries over**

| Asset | Use in the real tool |
| --- | --- |
| The method: the five live passes and their prompts (template lines 947 to 1039) | The first draft of the server-side pipeline's prompts |
| The style guide, its examples and the reading-level lint | Enforced as a hard gate on every generated string |
| The analysis data shape (classification, purpose, promises, questions, findings, two-sided blocks, inquiries, stakeholders, conflicts, bigger picture, amendments with machine-readable edits) | The basis of the versioned analysis schema the API returns |
| The 331-pattern library, the conflict-of-interest taxonomy and guards, the mechanism list, the drafting standards | Merged with the source-verified knowledge index into one versioned index |
| The views: home, step by step, one-page summary, full analysis with seven tabs, library, analyze, wait screen, tour, plain and professional switch | Rebuilt as components with the same design |
| The three analyzed measures | The first entries in the evaluation set, compared against what the pipeline produces |

**What does not carry over**

1. The template cannot be regenerated: it was produced by 15 one-time patch scripts, two of which no longer run. The real tool starts from a clean repository.
2. Findings are not linked to the knowledge base. Their pattern labels are free text and match a pattern name in only 2 of 49 findings, so the tool cannot say which check produced a finding.
3. Sources are missing for 27 of 49 findings and 24 of 40 stakeholder entries, although the interface implies every one is sourced.
4. Time-sensitive claims about named officials are stored as fixed text with no refresh.
5. Long measures are cut off (1,200 blocks; the style pass sees only the first 60,000 characters).
6. The build checks style but does not fail on a style violation, and nothing checks that each quoted passage still appears in the bill text.
7. Model calls run in the browser through the viewer's own Claude access, which a public tool cannot rely on.

## Target architecture

The tool becomes a server-backed web application. All model calls, research and data retrieval happen on the server, so any visitor can use it without a Claude account. The diagram in Architecture and data model on the main tab shows the parts; this section names the technology.

| Part | Proposed choice | Why |
| --- | --- | --- |
| Web app | TypeScript with React, server-rendered pages for measure and law pages | Public pages need to load fast and be indexable by search engines; the demo's views map cleanly to components |
| API | Python (FastAPI) | The bill XML parsing, amendment engine, knowledge-index tools and existing scripts are Python |
| Background jobs | A durable job queue with per-step checkpoints and retries (Postgres-backed to start) | An analysis takes minutes and makes many model calls; a failed step must resume, not restart |
| Database | PostgreSQL with full-text search and vector search (pgvector) | Matches the data schema tab; vector search serves related-measure detection, section alignment and knowledge-index retrieval |
| File storage | Object storage, content-addressed | Official texts and source files are immutable and stored once |
| Models | Claude through the Anthropic API, server-side, with the model chosen per step | Strong models for findings, skeptic review and research; smaller models for classification, extraction and style checks |
| Research | Server-side web search and fetch tools available to the research steps | Findings, stakeholders and conflicts must be sourced by the tool itself |
| Outside data | Congress.gov API, GovInfo, OLRC, House Legislative Counsel compilations, Senate LDA, OpenFEC, unitedstates/congress-legislators | As specified in the main tab and the current-law spec |
| Accounts | Email sign-in to start, organization accounts and single sign-on later | Multiple users and private drafts |
| Notifications | In-app and email | Alerts from the tracking design |

**Repository.** One repository (the existing legislative-red-team repository on GitHub) with folders for the web app, the API and workers, the knowledge index (records, schema, build and validation tools, working principles and corrections log), the evaluation set, and infrastructure. The demo stays published as it is until the new tool replaces it.

## Analysis pipeline

The demo's five passes become a job with steps that follow the knowledge index's eleven workflow stages. Each step reads only the index records routed to it, writes its results to the database, and can be rerun on its own.

| Step | Index stage | What it does | Carries over from the demo |
| --- | --- | --- | --- |
| 0. Intake |  | Look up the measure; if the same text has already been analyzed with the current index and pipeline, redirect instead of rerunning. Fetch the official text and parse it into a section tree. | Replaces paste-only input and the 1,200-block cap |
| 1. Classify | Intake and classification | Vehicle, function, stage, legal force, laws amended, committees, money. Decides which later steps run. | Pass 1 classification |
| 2. Purpose and promises | Intake | Stated purpose, findings, title, and the sponsor's public framing (press release, floor statements); audit each promise against the text. | Pass 1 promises |
| 3. Questions | All | Questions generated from this measure's text and context, including industry, incentives, supply chains and affected communities. | Pass 1 questions |
| 4. Section review | Structure, Definitions, Operative provisions, Money, Delegation and enforcement | Run section by section with the records routed to each stage, so long measures are covered in full. Each finding must cite the index records that produced it and quote the exact text. | Pass 2, which pasted the whole library into one prompt |
| 5. Interaction and interpretation | Interaction with existing law, Interpretation forecast | Uses the current-law engine and the amendment execution results; reports conflicts, preemption, and how courts and agencies would read key terms. | New |
| 6. Adversarial review and conflicts | Adversarial review | Loopholes, avoidance, capture; conflicts of interest for the offices and the individual officials the measure empowers, with current, dated, sourced facts; inferred interests marked as suggestions. | Pass 2 and the conflict-of-interest data |
| 7. Skeptic review |  | A separate model call challenges each finding: confirm, downgrade or drop. | Pass 3 |
| 8. Specific inquiry and research | Process and political context | For every critical finding, research and name exactly what is exempt, overlooked or excluded, with sources. | Pass 4, extended with server-side search |
| 9. Stakeholders and bigger picture |  | How each stakeholder role would read the provisions; what the wider issue includes that the measure leaves out. | Pass 1 stakeholders and bigger picture |
| 10. Amendments | Remedies and amendments | Amendments in machine-readable edit form, from the source's fix first, then the reader's fix, then generated; executed by the amendment engine to check they apply. | Pass 2 amendments |
| 11. Writing |  | Write both registers to the style guide; lint; one correction round; anything still failing is held back, not shown. | Style pass |

**Gates that stop a result from being shown**

1. Every quoted passage must appear in the measure's text.
2. Every finding must cite at least one knowledge-index record.
3. Every factual claim about the world (a person's role, a relationship, a dollar figure, an event) must carry a source and a date; claims about named people go through the review rule in Quality.
4. Every generated string must pass the style lint.
5. Every amendment must execute cleanly against the text it amends.

**Progress.** The wait screen shows the job's real steps and an estimate based on measured times for measures of similar length, replacing the demo's fixed heuristic.

## Front end

The new web app keeps the demo's design (dark blue ground, black shadows, sharp white contrast, the chosen fonts) and its views, rebuilt as components that render the analysis returned by the API rather than data baked into the page.

**Views carried over:** home with the guided tour; step by step (the default first view for a measure); one-page summary; full analysis with its seven tabs (Overview, In the text, Missing and outside, Conflicts of interest, Who is affected, The bigger picture, Amendments); the plain and professional switch; the library; analyze a measure; and the wait screen, now driven by real job progress.

**New views from the plan:** measure pages for every bill in the current Congress (status, sponsors, committees, versions, the amendment-available flag); the Changes to current law tab; Compare; law and Code section pages listing pending bills that would change them; follows and alerts; the action panel with committee members and office phone numbers; organization workspaces for private drafts; and a review queue for editors.

**Engineering rules**

1. Design tokens (colors, type scale, spacing) defined once and shared by every component, in both light and dark themes.
2. The analysis schema is versioned; the front end declares which versions it can render.
3. Highlights are placed from stored character offsets checked at analysis time, not by searching for strings in the browser.
4. Accepted amendments and notes are saved to the user's account, not the browser.
5. Keyboard access, screen reader labels and reduced-motion support on every view, checked in automated tests.
6. Interaction cues follow researched design practice, and the interface stays elegant: no extraneous labels or repeated detail.

## Quality

**Evaluation set.** A set of federal measures with known problems, each paired with the problems that were found later and where they were documented (GAO and inspector general reports, court decisions, hearings, agency guidance, oversight reports, reporting). It starts with the three demo measures and grows to at least 50, across measure types and subjects. To guard against a model recalling a published critique instead of finding the problem, the set includes measures whose problems were documented after the models' training cutoff, and recently introduced bills reviewed by experts before any critique is published.

**Metrics, run on every change to prompts, models, the index or the pipeline**

| Metric | What it measures |
| --- | --- |
| Recall | Share of known problems the pipeline finds |
| Precision | Share of findings an expert reviewer accepts as real and correctly explained |
| Specificity | Share of critical findings that name exactly what is exempt, overlooked or excluded |
| Sourcing | Share of factual claims with a working source and date (target: all of them) |
| Anchors | Share of quoted passages found in the text (target: all of them) |
| Style | Share of strings passing the lint on the first try, and after correction (target after correction: all of them) |
| Amendments | Share of proposed amendments that execute cleanly |
| Cost and time | Model cost and minutes per measure, by length |

A fall in recall, precision or specificity blocks a release.

**Human review.** Findings that name a living person, a conflict of interest, or an inferred interest are held in a review queue before they appear publicly, until review data shows the error rate is low enough to sample instead. User reports on any finding go to the same queue, and every confirmed error becomes a test case and, where it reveals a gap in method, a change to the method (Working principles, rule 1.1).

**Fact freshness.** Claims about people's roles and relationships carry the date they were checked and are rechecked on a schedule and whenever the measure is viewed after that date.

## Cost, security and operations

**Cost.** The cost per analysis is not yet known. It is measured on the evaluation set in the first milestone, by measure length and by step, and then managed with these levers: redirecting to existing analyses; caching each step's results by its inputs; routing only the relevant index records to each step instead of the whole library; using smaller models for classification, extraction and style checks; and analyzing only on request, never the whole Congress. A per-analysis budget stops a run that exceeds it and reports which step did.

**Security and privacy**

1. Model and data-service keys live only on the server.
2. Uploaded drafts and user notes are private to the user or organization unless shared, encrypted at rest, and never merged into official records.
3. Model calls use API terms under which inputs are not used for training; the privacy notice says so.
4. Organizations are isolated in the database, with access checks tested automatically.
5. Every change by a user or a job is in the audit log.

**Legal and reputational**

1. Interest and conflict findings use the signal-strength wording from the interest-mapping design and always say what they rest on.
2. Claims about named people require a source and a date and pass review before publication.
3. Data licences are respected: OpenSecrets bulk data is non-commercial, so its use depends on how the tool is funded and offered.
4. A correction and takedown process with a published contact.

**Operations.** Monitoring of sync jobs, job failures, model errors and spend; alerts when an outside feed changes format; daily backups; staging and production environments; Congress.gov requests kept under its limit of 5,000 an hour per key.

## Milestones

Each milestone ends with a test that can be checked, not a date. The order puts the analysis engine first, because it is what the tool is for, and the data integrations after it.

| Milestone | Scope | Done when |
| --- | --- | --- |
| M0. Foundations | Repository, environments, design tokens; finish the knowledge index (complete reading, consolidation into the 331 patterns, new families, routing to stages); evaluation set of at least 15 measures with documented problems | The index builds and validates from a clean checkout; the evaluation set is reviewed |
| M1. Analysis engine | The pipeline on pasted or uploaded text, server-side, with all five gates, both registers and amendments; results in the versioned schema | The three demo measures and the rest of the set run end to end; baseline metrics recorded; no unsourced factual claim and no unresolved quote in any result |
| M2. Public tool on real bills | Congress.gov intake by number or link, measure pages, dedup and redirect, accounts, the ported views, the review queue | Any current-Congress bill can be opened and analyzed on request; a second request for the same text redirects; the demo site can be retired |
| M3. Current law and comparison | The current-law resolver, the amendment engine, Compare, the Changes to current law tab | The ship gate in the current-law spec is met |
| M4. Tracking and action | Whole-Congress metadata sync, follows, alerts, the amendment-available flag, the action panel with committee members and phone numbers | Alerts fire within a day of the underlying Congress.gov update in a week-long test |
| M5. Interests and money | Lobbying filings, FEC aggregates, inferred interest suggestions with signal strength, sponsor funding view | Every interest flag shows its signal type and evidence; review data meets the agreed error threshold |
| M6. Launch readiness | Load and cost tests, security review, accessibility review, legal review of claims about people | All four reviews passed |

## Decisions needed

1. **Who builds it.** Decided: Claude builds it in the repository, directed by the project lead, with no other developers. Claude Opus does every kind of work: architecture, specs, the hard components (pipeline, current-law and amendment engine, data model), the code and tests, review, checking and mechanical work. A cheaper model is used only where the project lead agrees to it for a named batch of work (decision D20, November 13, 2026, in `docs/decisions.md`, which replaced the earlier split of Opus for architecture, Sonnet for most code and Haiku for mechanical work). Because no human engineer reviews the code, automated tests, continuous integration and a written project guide (with the working principles) carry the quality load, and every milestone ends in a demonstration the lead can check without reading code
2. **Stack.** The proposal is a TypeScript and React front end, a Python API and workers, and PostgreSQL. Confirm, or name a preference.
3. **Hosting and budget.** Which cloud provider, and a monthly ceiling for model and hosting spend during M1 and M2.
4. **Access.** Whether analyses are public by default, and whether running a new analysis needs an account.
5. **Funding model.** Free, nonprofit, or paid tiers. This decides which data licences can be used, OpenSecrets in particular.
6. **Reviewers.** Who staffs the review queue for findings about named people and inferred interests, and what error rate allows moving from full review to sampling.
7. **Evaluation set.** Who the expert reviewers are, and whether to pursue the collaboration on testing for recalled critiques.
8. **The demo.** It stays up until M2 is done; confirm that, and whether its pages should then redirect to the new tool.
