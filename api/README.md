# API and workers

Python with a PostgreSQL-backed job queue, served over HTTP by FastAPI (D104). The
stack is TypeScript and React in `app/`, Python here, and PostgreSQL (D35).

## What is here

| Path | What it is |
| --- | --- |
| `schema/001_analysis.sql` | Analysis records: runs, stages, findings, provision links, knowledge-record references, coverage records and bigger-picture rows. M1 steps 2 and 3. |
| `schema/002_jobs.sql` | The job queue and its checkpoints. M1 step 1. |
| `schema/004_credits.sql` | Accounts, the append-only credit ledger and quotes. Money is integer cents and a settlement cannot exceed its quote (D82). |
| `schema/003_cues.sql` | Cues, the third thing an analysis can show (D49). The `around_the_text` level lands here. |
| `schema/005_results.sql` | Finished analyses stored whole (`analysis_result`), the reader's register on each run and in the dedup key, and each finding's pipeline id. M1 steps 1 and 3. |
| `schema/006_plain_review_stage.sql` | The stage row for the plain review, step `PR`, which runs beside the eleven steps (M1 step 5). |
| `schema/008_conflicts_stage.sql` | The stage row for the conflicts of interest step, `PC` (D121), and `conflict` as a claim kind, since each conflict goes through the gates. |
| `schema/009_law_check_stage.sql` | The stage row for the check of statements of law, `PL` (D127). |
| `schema/007_library.sql` | D105. Where a run's text came from and the uploader's consent (`analysis_run.source`, `library_consent`), the second register's state (`analysis_register`), and the example library (`library_entry`), whose entries and their results a trigger keeps permanent. |
| `schema/verify_schema.sh` | Applies every schema file to a scratch database and proves each constraint refuses the row it exists to refuse. Needs PostgreSQL, so it is not part of `tools/check.py`. Run it after any change in `schema/`. |
| `analysis.py` | The analysis vocabularies, the stage list S01 to S11, and the gate checks a stage runs before it writes. |
| `jobs.py` | The queue's statements, written out once, and the decisions a worker makes between them: backoff, retry, state transitions, and which steps a resumed job still has to run. |
| `durable.py` | M1 steps 1 and 3. One attempt at an analysis job: a checkpoint for every unit as it returns, resuming from them without paying twice, retry or finish, and the rows of the analysis records a result becomes. Standard library only; the database is reached through an `ops` object. |
| `store.py` | The PostgreSQL store behind `web.py` when `LRT_STORE=postgres`: queues each analysis, runs worker threads in the web process, keeps their locks alive, reaps jobs whose worker died, and reads stored results. The only module that imports psycopg. |
| `schema/verify_store.sh` | Runs `tests/store_db_check.py` against a scratch database: a crash resumed in a new process without paying twice, retries, two workers never taking one job, and a result read back after a restart. Needs PostgreSQL and psycopg, so it is not part of `tools/check.py`. |
| `intake.py` | M1 step 4. Normalizes a measure's text, fingerprints it, and builds its section tree with stable paths such as `sec3/a/2/B`. No length cap. |
| `identify.py` | M2 step 3, the resolver, for links to congress.gov and govinfo.gov and for bill numbers: the input becomes a canonical identifier (`119-s-5653`) and a text version (`119-s-5653-is`), confirmed through the Congress.gov API. Refuses, with a reason, what it cannot confirm. |
| `fetch_text.py` | M2 steps 2 and 4, the fetcher: the official text from GovInfo or Congress.gov, bill XML first, stored once by its hash in `infra/object_store.py` with a retrieval record, and converted to the text the intake reads. Decides what happens when a service is down or a file is too large (below). |
| `bill_xml.py` | Writes bill and resolution XML out as the lines the intake reads, in GPO's layout: one unit to a line, quoted law marked as GPO marks it, the enacting or resolving clause added. |
| `gates.py` | M1 step 8. The nine gates of "How version 1 is checked", run over a finished result. Decides, claim by claim, what a reader may see. |
| `style.py` | The style check behind gate 4, at both levels, with the reading grade. |
| `amend.py` | M1 step 9 (D47). The instruction catalogue and executor, applied to the measure under analysis. Gate 5 runs on it. |
| `amend_request.py` | M1 step 7. Drafts an amendment when a reader asks for one on a finding of a finished analysis: one model call, the fix taken from the source, then the reader, then generated, and shown only if it passes the gates. Its prompt is `prompts/amend_request.txt`. |
| `model.py` | The one place a model call happens, and the stub and replay implementations that stand in for it. A request may carry server-side research tools, each with a limit per call, and a reply may carry what it looked up (`Reply`). Three steps send them: specific inquiry (P08, 5 searches and 5 page reads a call, for each critical finding and for each batch of facts findings asked for, D127), stakeholders (P09, 8 and 8, for positions named groups have actually taken, D129) and conflicts of interest (PC, 20 and 20). |
| `credits.py` | Estimating a run's cost from real prompt sizes, quoting it with a margin, and settling it. Takes no payments (D82). |
| `keys.py` | Where each of the four outside keys lives, and whether it is there. Never what it is (D81). |
| `anthropic_model.py` | The real model (D80). Imports the SDK inside `complete`, so the stdlib-only test suite needs neither the SDK nor a key. Sends web search and web fetch only on a request that names them, resumes a paused research turn, records each search and page read, and counts and prices the searches per call. |
| `max_model.py` | Off by default since D157, when the project lead chose the API key for every call; `LRT_MODEL_PATH=max` turns it on. When on (D154): one `cast exec` per call on a Claude Max account logged in on this Mac, with no tools, safe mode on and the step's prompt split exactly as `anthropic_model.py` splits it. Falls back to `anthropic_model.py` and the API key when no Max account has headroom or the Max call fails. Research steps (any request with web search or web fetch) always use the API, because the gates check sources against the API's research record. Each call's record says which path answered (`path`, `account`); a Max call costs 0 and carries `list_price_usd`, the API price the quote is measured at. |
| `current_law.py` | M1 substep 6.10. Reads the current-law corpus (the U.S. Code and the CFR, built by `tools/build_corpus.py` into the git-ignored `corpus/`), searches it for the provision a claim of absence says is missing, runs P10 on what it finds (frame, judge, separate check), writes the coverage record gate 9 reads, and drops, rewrites or bounds the claim. Without a built corpus nothing is searched and gate 9 withholds as before. `docs/current-law-corpus.md` says how to rebuild it. |
| `federal_register.py` | D152, D153. The live Federal Register client: searches executive orders and presidential memoranda (never proclamations) through the public API, reads a document's full text, and records its number, dates, citation, the address read, the sha256 of the text read, and what its disposition notes say revoked or amended it. Never stored. The check of statements of law fetches the orders and memoranda a finding cites through it; the absence search runs one search per claim and offers at most 4 executive orders in force. An order revoked, superseded or rescinded, in whole or in part, and every memorandum (whose status cannot be confirmed) is never offered and is labeled with why (D155). Tests answer from `tests/data/federal-register/`. |
| `law_check.py` | M1 step 8, gates 6 to 8 (D127). Since D130 it also builds the CURRENT LAW block interaction and interpretation (P05) reads: the official text of the sections the measure amends and cites, from the corpus. Step `PL`: every finding that says something about a law outside the measure (it cites the Code or the CFR, names the law in `outside_law`, or says it did not check) is checked against the corpus's copy of each section it cites, by a judge that points at lines and rewrites the finding to what the text says, and a separate checker that sees only each statement and its passage. Each statement becomes a law statement the gates decide on; a finding that rests on an unchecked statement is withheld, and one the checked law shows to be wrong is dropped with the passage. Research answers that state the law get the same separate check. Prompts `prompts/PL.txt` and `prompts/PL_check.txt`. |
| `timing.py` | M1 step 10 (D130). How long an analysis is expected to take: each step's measured seconds per call (`measured_usage.json`, the longest average), the rounds of the worker pool its calls need, and the dependency graph. Sent with the text in the `intake` event. |
| `facts.py` | D127. Facts a finding needs and could not state from the text (`facts_needed`), researched by specific inquiry in batches (`facts-01` and on, prompt `prompts/P08_facts.txt`), given to the writing step when they already pass gate 3, carried by the finding so gate 3 checks them again, and shown under it with their sources. |
| `pipeline.py` | M1 steps 5 and 6. Since D136 finding is one whole-bill review (P06) with close reading (P04) under it, and interaction (P05) is retired (`RETIRED`). The eleven steps, the plain single-prompt review beside them, the conflicts of interest step (`PC`, D121) and the check of statements of law (`PL`, D127), what each reads, the dependency graph, the runner, the research tools and their limits per call, and the skeptic's protections. |
| `live.py` | Runs in progress and their event logs, for the live screen (D104). A run's log exists only while it runs, so a finished analysis can never be played again. Standard library only. |
| `library.py` | D105. The second register, written by one more P11 call after the run, and what a finding held in either register means; who may enter the example library (official text, which is every text fetched from a link or a bill number, or an upload with consent); what the library shows, with the citation and file link of a fetched text; and the same rules in memory for the in-memory store. Standard library only. `docs/spec-live-analysis.md` section 10 is its spec. |
| `web.py` | The HTTP API on FastAPI (D104): start an analysis (from text, a link or a bill number), read it, watch it live, ask for an amendment on a finding, give consent to the example library, and list and read the library (D105). `docs/spec-live-analysis.md` is its spec, and the amendment route is described below. Needs `requirements.txt`. |
| `requirements.txt` | What `web.py`, `anthropic_model.py` and `store.py` need, pinned. |
| `prompts/` | One prompt per step, instructions only, plus `_rules.txt`, the house rules and style guide prepended to every one, and `plain_review.txt`, the plain review's prompt, which is sent without them. `P10_frame.txt` and `P10_check.txt` are the first and third calls of the current law check when a corpus is searched (`current_law.py`). `PL.txt` and `PL_check.txt` are the judge and the separate checker of statements of law (`law_check.py`), and `P08_facts.txt` is specific inquiry on the facts findings asked for (`facts.py`). The measure and the checks are appended by `pipeline.py`. |
| `style_rules.json` | Its rules and thresholds, lifted unchanged from `demo/style/style.json`. |

Everything is standard library only, because `tools/check.py` installs nothing,
with one deliberate exception: `anthropic_model.py` imports the official SDK
inside `complete`, never at module scope, so importing it costs nothing and the
whole suite still runs on a bare machine. The deployed server needs `anthropic`
and Python 3.10 or later; the Mac has 3.9.6, so the server is the one piece here
that does not run locally.

One more exception: `store.py` imports psycopg 3, the database driver, and no
other module imports `store.py` except `web.py`, and only when `LRT_STORE=postgres`.
So the standard library suite never needs the driver. The statements are
constants in `jobs.py`, and `durable.py` holds every decision between them, so
both are tested without a database.


## Running analyses through the database

`web.py` keeps runs in memory by default, as before, and loses them on restart.
To keep them, start the database, the server and the app together with
`bash tools/dev.sh` (from any folder), which first applies, after a backup, every
schema file the database lacks. To do only that step: `var/venv/bin/python
tools/migrate.py --apply`. Or start the server alone:

```
LRT_STORE=postgres var/venv/bin/python -m uvicorn web:app --app-dir api --port 8787
```

Never apply a schema file by hand: `tools/migrate.py` keeps a record, in the
table `schema_file`, of which files the database has, and a file applied by hand
is missing from it. A database set up by hand before that record existed is
adopted once with `tools/migrate.py --adopt-through NNN`, naming the last file
it has; until then `tools/migrate.py` and `tools/dev.sh` stop and say so.
The connection is `LRT_DATABASE_URL` if set, or else built from `infra/.env`
(`LRT_ENV_FILE` names another file, for example the main checkout's from a git
worktree). Two worker threads run (`store.DEFAULT_WORKERS`).

What happens to an analysis then:

1. `POST /analyses` writes an `analysis_run` row and a queued `job` in one
   transaction. The same text, index version and pipeline version returns the
   run that already exists, answered with 200 and `existing: true`, and costs
   nothing, when that run is in the register asked for: started in it, or with
   its second register written in it (D105). A failed run is marked superseded
   and replaced.
2. A worker thread claims the job (`jobs.CLAIM_SQL`, `FOR UPDATE SKIP LOCKED`)
   and runs `durable.process`. Each unit of each step writes its checkpoint the
   moment it returns, and each step's start and finish is a row of
   `analysis_run_stage` with its cost.
3. The events go to the in-memory run, as they always did, and nowhere else.
4. A unit the model did not answer, or an attempt that raised, sends the job
   back to the queue with a backoff (`jobs.backoff_seconds`), five attempts in
   all. The next attempt carries every checkpointed unit forward and calls the
   model only for what is missing and for what depends on it.
5. At the end, the result, the finding, provision_link and knowledge_record_ref
   rows, the run's status and the job's completion are one transaction. So is
   the second register's `pending` row and its job, of kind `second_register`
   at priority 0 (D105).
6. A worker takes a second register job only when no analysis is waiting, and
   runs `durable.process_second`: one P11 call for the other register, retried
   like an analysis. Its transaction stores the result with both registers,
   fills the finding rows' empty column, marks a finding held in that register
   as not shown, and enters the analysis in the library if its text is official
   or its uploader consented (`store.enter_if_due`).
7. If the process dies, the job's lock stops being refreshed, and after
   `jobs.LOCK_TIMEOUT_SECONDS` (ten minutes) the reaper of any process puts it
   back in the queue. The run resumed after a restart has no event log to
   replay: its live stream answers 409, and the screen reads the result when it
   is done.

Tests: `tests/test_durable.py` (no database), `tests/web_api_check.py` (the
routes, over a stand-in store), and `sh api/schema/verify_store.sh` (the real
database). Run the last after any change to `store.py`, `durable.py`, `jobs.py`
or `schema/`.

Tests: `tests/test_analysis_schema.py`, `tests/test_jobs.py`, `tests/test_intake.py`, `tests/test_fetch.py`,
`tests/test_durable.py`, `tests/test_library.py`, `tests/test_gates.py`, `tests/test_amend.py`, `tests/test_amend_request.py`,
`tests/test_pipeline.py`, `tests/test_plain_review.py`, `tests/test_skeptic.py`, `tests/test_research.py`, `tests/test_conflicts.py`. The HTTP routes: `tests/web_api_check.py` and
`tests/web_amend_check.py`, which need FastAPI and run as the web api check.

## Analysing a bill from a link or a number

Roadmap M2 steps 2 to 4 and `docs/spec-live-analysis.md` section 3. `POST /analyses` takes
`url` (a congress.gov or govinfo.gov link) or `bill` (a number such as `S. 5653`) in place of
`text`, and `web.official_text` turns it into official text before the run starts.

1. **Resolve** (`identify.parse`, no network). Links read: `congress.gov/bill/119th-congress/senate-bill/5653`
   (with `/text/is` for a version), any address naming a GPO package (`BILLS-119s5653is`, as
   GovInfo's details and content pages and Congress.gov's file links do), and GovInfo's link
   service (`govinfo.gov/link/bills/119/s/5653`). Numbers read: `H.R. 9694`, `HR9694`, `S.J.Res. 12`,
   `H. Con. Res. 1` and the rest of the eight kinds of bill and resolution, the canonical
   `119-hr-9694-ih`, and a GPO package name. The current Congress unless one is given, computed
   from the date (a Congress begins January 3 of an odd year).
2. **Confirm** (`identify.confirm`). The Congress.gov bill endpoint must know the measure, and its
   text endpoint lists the versions. The version is the one asked for, or the newest dated one;
   every version is listed in the result as `versions_available`.
3. **Fetch** (`fetch_text.official_text`). GovInfo's XML, then Congress.gov's XML, then GovInfo's
   plain text, then Congress.gov's. PDF is not tried, because nothing here reads PDF. A file is
   accepted only if it was served from an address naming its package (GovInfo answers a missing
   one by redirecting to an error page with a 200) and, for XML, its own header names the same
   Congress and number.
4. **Store** (roadmap M2 step 2). The file, exactly as retrieved, under its SHA-256 hash in the
   object store, and a retrieval record, also stored by its own hash: source, the source's
   identifier, address, retrieval time, hash, size, format. `var/sources/<text_version_id>/` holds
   one empty file per retrieval naming its record, written once. Nothing stored is ever changed; a
   newer version has a different identifier and is a new record. A version already stored is read
   from the store without asking either service, because a published version does not change. A
   correction GPO republishes under the same package name would not be noticed; noticing it is the
   daily sync's job, not built.
5. **Convert** (`bill_xml.render`). On the whole of S. 5653 as introduced, the words of the
   rendering are GPO's plain text word for word except that GPO prints the official title twice,
   and the XML's structure reads better than GPO's text, whose line wrapping opens false units.
   Two intake fixes came from it: a table of contents ("Sec. 1101." in mixed case) no longer opens
   a second copy of every section, and a label alone on its line ("(2)") opens its unit.

**The key.** `CONGRESS_GOV_KEY` (or `.lrt-congress-gov-key`), else `API_DATA_GOV_KEY`, which
Congress.gov's API also accepts because it runs on api.data.gov, else api.data.gov's public
`DEMO_KEY`, which allows about ten requests an hour. It is read at each request and sent in the
`X-Api-Key` header, never in an address, so it cannot reach a stored record, a log or an error
message. `GET /health` names which is in use (`congress_gov_key`), never the key. GovInfo's files
need no key.

**When a service is down.** Each request is tried twice, 1.5 seconds apart, with a 30 second
timeout; a 429, a 5xx or no answer counts as not answering. Congress.gov not answering is not a
failure: the measure is confirmed from GovInfo's own file of it instead (the package for a named
version; the link service, which answers with the newest version, for a number), the file's
header must name the measure, and the record says `confirmed_by: "govinfo"`. Both not answering is
`503` with a message to try again or paste the text. GovInfo not having a file is never reported as
"no such bill". Nothing is guessed and no run starts.

**When the text is large.** A fetched text has no length cap (roadmap M1 step 4); the
5,000,000 character guard is on what a client sends. The only limit is 64 MB on one file as it
downloads, far above any bill, so a service sending something else cannot fill the server's
memory; over it is `413` and nothing is stored. Every step but section review (P04) is sent the
whole measure in one model request, for fetched text as for pasted text, so a measure longer than
the model's context fails at the first such step; that is the pipeline's limit, not the
fetcher's, and nothing here refuses a long bill in advance.

Tests: `tests/test_fetch.py` (the three modules, from real GovInfo files cut small in
`tests/data/fetch/`, with no network), `tests/web_api_check.py` (the route), and the source event
and record in `tests/test_live.py` and `tests/test_durable.py`.

## Asking for an amendment

Roadmap M1 step 7. Amendments are not written during the analysis. A reader asks for
one on a finding of a finished analysis, and `amend_request.py` drafts it.

    POST /analyses/{id}/findings/{finding_id}/amendments
    body (optional): {"fix": "the reader's own fix, at most 2,000 characters"}

`finding_id` is a finding's `claim_id` from the result, such as `P04/sec2/a/1`. Its
slashes may be sent as they are or encoded as `%2F`.

**Where the fix comes from, in order.** First the source's own fix: for each pattern
the finding cites, the pattern's vetted `fix` (all 331 originals carry one, D88),
then the merged `fixes` marked `whose: source`, and for an index record cited
directly, its source's fix. Then the reader's fix: the one in the request, then the
merged `fixes` marked `whose: reader`, which are the index reader's proposals. Then a
fix the model generates. The model is given these as a numbered list, B1, B2 and so
on, and must use the first that fits and say why for each one it passes over. A
reply that skips one without a reason, or names one it was not given, is held. Not
offered at all, and listed in `not_offered` with the reason: a fix D87 withholds for
an unaffirmed old source, and the fix on `no-protection-from-later-implied-override`,
which D88 defers to version 2.

**What the model writes.** Instructions from the catalogue in `amend.py`, never the
amended text (D47). An instruction points at a unit, a sentence number and a phrase,
as a finding does (D92), and the tool takes the exact words from the measure. A
phrase that is not in the sentence is held, not widened to the sentence. Every
instruction is marked `model_classified`.

**What decides whether it is shown.** `gates.run_gates` over the analysis's text,
with the finding carrying the amendment and its written text: gate 5 (applies
cleanly), gate 1 (the finding's passages are still the measure's words) and every
other gate the finding is subject to. An amendment that changes nothing, or has no
written text, is held too. Style problems are returned and hold nothing, as gate 4
holds nothing (D84). The text is written in the analysis's own register.

**Replies.** One model call at most, and none when the request is refused first.

| Status | When | Body |
| --- | --- | --- |
| 200 | drafted | `state: "drafted"`, `created` (seconds since 1970, which names the amendment in the app), `finding_id`, `register`, `source` (`source_fix`, `reader_fix` or `generated`), `basis` (`id`, `tier`, `kind`, `from`, `fix`), `passed_over`, `not_offered`, `text`, `instructions`, `results` (the executor's, one per instruction), `confidence`, `changes` (each instruction's `op`, `target`, and the unit's words `before` and `after`), `style` (`problems`, `advisory`) |
| 200 | held | `state: "held"`, `finding_id`, `register`, `reasons`, `not_offered`, and `source` once the basis is known. No instruction and no text: a held amendment is not shown. |
| 404 | no such analysis, or no such finding in it (`reason: "no_finding"`) | `error` |
| 409 | the analysis is running or failed (`state`), or the finding was withheld by the gates (`reason: "withheld"`) | `error` |
| 413 | the reader's fix is over 2,000 characters | `error` |
| 503 | the server has no model credential | `error` |

Each request drafts afresh. The analysis is read from the store, so with `LRT_STORE=postgres` a finished analysis can be amended after a restart. No credit is charged for a request yet.

**Kept on the reader's account** (roadmap M2 step 7: "Accepted amendments and notes are saved to the user's account, not the browser"; `api/saved.py`, `api/schema/015_saved_amendments.sql`). For a signed-in reader the server keeps each drafted amendment as it answered it; a held one is not kept, and a reader who is not signed in has nothing kept. Two routes read and set the rest, each 401 for a reader who is not signed in and 404 for an analysis they cannot open:

| Route | Does |
| --- | --- |
| `GET /analyses/{id}/saved` | `drafted` (each `finding_id`, `reply`, `created`) and `accepted` (an object of amendment keys, or null when this reader has never saved a choice here) |
| `POST /analyses/{id}/saved/accepted` | replaces `accepted` with the body's `accepted`; keys set to anything but `true` are dropped; 422 past 2,000 keys or a key over 300 characters (Claude's bounds) |

Only the drafting route stores a drafted amendment, so the account holds only words the server wrote.

## Two things to know before changing these files

**The event log is never stored.** A live run's events stay in memory in
`live.py` and are thrown away when it ends (D104, `docs/spec-live-analysis.md`
section 2). That is why the workers run in the web process. Moving them to a
separate process would need the events relayed to the web process without
being stored, for example over PostgreSQL LISTEN and NOTIFY, which is later
work. No table holds an event, and `tests/test_durable.py` fails if one does.

**The ninth gate.** A claim that the law requires, forbids or supplies nothing
has no passage to quote, so the integrity gates for statements of law cannot hold
it. A coverage record holds it instead, and a finding or a bigger-picture row
that makes such a claim cannot be marked shown without one. That is a CHECK
constraint, enforced by the database and not only by code. Decisions D25 and D26
explain why; working principle 3.16 is the binding form.

**A prompt is a cached prefix and a small tail, and the order is load bearing.**
Everything before `pipeline.CACHE_BOUNDARY` is identical for every unit of a
step and for every measure: house rules, the step's instructions, and the checks
that must always be sent. The variable tail is the checks this unit's own wording
brought in, then the text. Putting anything that varies in front of the boundary
costs a provider's prompt cache and fails nothing, so a test asserts no measure
text appears there. On a hundred unit resolution the ordering is the difference
between 2.7 million tokens and 26,000 (D53).

A check is left out only when the pattern's own `detect` and `cues` say it cannot
fire: `absence` and `structure` patterns are always sent, and a `word` pattern is
left out only when none of the literal trigger strings it names is in the text.
`pipeline.omissions` prints every exclusion with the words it looked for. Nothing
is scored for resemblance.

**Two stage lists share the same numbering and are not the same list.** The
pipeline's eleven steps (`analysis.STAGES`, from roadmap M1 step 6) are an order
of operations. The knowledge index's eleven stages (`knowledge-index/workflow.json`,
which `routing.json` assigns every record to) partition the index by subject.
Both run S01 to S11 and they do not correspond: S04 is "Section review" in the
first and "Operative provisions" in the second. `READS` in `pipeline.py` is the
mapping, written out because nothing in the identifiers implies it, and reading
`routing['S04_operative']` for pipeline step S04 feeds that step the wrong part
of the index with no error anywhere.

**A cue is not a weak finding.** The pattern library's `level` says where a
failure lies, and this schema expresses it structurally rather than as a column:
`text` becomes a row in `finding`, `bigger_picture` a row in `bigger_picture_row`,
and `around_the_text`, added by D49 on November 16, 2026, a row in `cue`.
`analysis.LEVEL_GOES_TO` is the bridge and the only place the two vocabularies
meet. A cue carries the procedural fact, where it came from, and the question to
ask, with no severity and no confidence, and that rule is kept by the columns
that do not exist rather than by a constraint: there is nowhere to put a
severity, so a cue cannot acquire one.

**The plain review runs beside the pipeline and is judged like it (M1 step 5).**
It is step `PR` in `pipeline.py`: one strong-model call with the demo's plain
question, the shape of the answer and the numbered measure, and nothing else, no
house rules, no style guide and no index. It is not one of the eleven schema
steps (`STEP_IDS`) but it is in `RUN_STEPS`, so it is scheduled, checkpointed and
watched like one, and it emits the same live events, its leads at path
`measure`. It starts in the first wave and, being in `RUNS_BESIDE`, does not hold
the next wave; the skeptic waits for it. Its findings are claims with
`from_plain_review` set, which gate 2 accepts in place of an index record, and
gate 1 holds them to a passage like any other. After the skeptic and the gates,
`analyse.merge_plain_review` combines a plain review finding whose quoted words
overlap a shown pipeline finding's into that finding (`found_by` gains
`plain_review`, and `plain_review_ids` lists it), and keeps one that overlaps
nothing as its own finding, `found_by` `['plain_review']`. The result's
`by_source` records every finding each review raised and what became of it, so
the two can be scored apart.

**The skeptic is built not to agree (M1 substep 6.7).** It is sent each finding's
claim, section and passage under an opaque label (`F1`, `F2`), never the writer's
title, confidence, records or step, and its prompt does not say anyone wrote
them. It must argue `case_against` before its verdict. A confirm must point at
the sentences that make the finding true, and a drop or downgrade at the
sentences that make it false or name the `missing` fact; `pipeline.judge` checks
each pointer against the measure and cuts the passage from it, so the words are
the measure's. A verdict that breaks any of this is not accepted and counts as
no verdict, so the finding is kept as written, as silence always was. The order
is drawn from `skeptic_seed`, recorded in the result, and a fifth of the
findings, at least one, is sent again as unit `repeat`; a sampled finding whose
two accepted verdicts disagree keeps no verdict, and the agreement is recorded
under the result's `skeptic`. A finding the skeptic drops is never shown, and
one it downgrades is shown at the lower severity.

**Specific inquiry researches on the web, and the gates check what it read (M1 substep 6.8).**
P08 runs once per critical finding and is one of the two steps given tools: the provider's server-side
web search and web fetch, five of each per call (`pipeline.RESEARCH_TOOLS`), called directly so a
page is read in full and not trimmed by code first. `anthropic_model.research_from` records every
search with what it returned and every fetch with the whole text it read, and the unit's result
keeps that record (a checkpoint keeps it too, so a resumed run does not lose it). Each answer is a
claim of kind `inquiry_answer` (`analyse.inquiries_from`) and goes through the gates. Gate 3 holds
a fact to a page the step fetched in that call and a passage found on it word for word, ignoring
only spacing: an address its search merely returned is a snippet and is refused, an address
another research call read is refused, because the model citing it never saw it
(`analyse.research_calls`, `research_call` on the claim), and an address nothing returned is
refused as unverifiable. A statement of law, or any answer resting on an
official law site (`gates.OFFICIAL_LAW_HOSTS`), goes to gates 6 to 8: the passage must be in the
official text; the separate checker gate 7 needs is the check of statements of law (`PL`,
`law_check.py`, D127), and gate 8's current record is the corpus's copy of the same section when
the passage is found in it. Before D127 neither existed, so gates 7 and 8 withheld every one. A claim that no law anywhere supplies something waits on gate 9. An
answer that fails, or that the step marked unverified or left unsourced, is not shown as an
answer and is listed under the finding's `inquiry.open` with the reason in plain words
(`analyse.shown_inquiry`). Each search costs `credits.WEB_SEARCH_USD_PER_SEARCH`, recorded per
call as `web_search_requests` and `web_search_cost_usd` and folded into `cost_usd`; the quote
prices P08 at its search limit until a live run measures it (`tools/record_usage.py`).

**Conflicts of interest are their own step, and research on the web like P08 (D121).** Step `PC`
took the conflicts half out of adversarial review (P06 keeps the loophole and failure review). It
waits for classification, then runs beside the finding steps; nothing waits for it but the
finished result. It reads the numbered measure and P01's reply (and still runs, told so, if
classification did not finish), and has web search and web fetch, 20 of each per call
(`pipeline.CONFLICT_SEARCHES_PER_CALL`, `CONFLICT_FETCHES_PER_CALL`), because one call covers every
office the measure empowers. Its prompt (`prompts/PC.txt`) works in the project lead's five steps:
who the measure affects, who decides and who holds each office now (searched and dated), each
holder's documented ties, the appointment chain of two links, and each connection stated plainly.
Each conflict is a claim of kind `conflict` (`analyse.conflict_claims`): the office holder and every
link of the tie are world claims, one per source, held by gate 3 to a page this call fetched with
the passage on it; a link the measure's own words establish points at sentences, which gate 1
finds; a link or holder with no source at all is refused (`unsourced`). A conflict that fails is
not shown and is recorded in the result's `conflicts_withheld` with the gates and reasons, which
the library leaves out. What passed goes to `parts.conflicts` (`analyse.shown_conflicts`): who,
level, office, claim, detail, the holder, the links, `chain` when there are two or more, every
source with its address, published date and the date it was read, the measure's words that give
the power, and `findings`, the shown findings about those same words. People come first, then
offices, then institutions. `conflicts_research` counts its searches, page reads, conflicts raised
and conflicts shown. The quote prices it at its search limit, like P08.

**A gate that cannot run yet withholds; it does not pass.** `gates.UNIMPLEMENTED`
is the list of gates that have no implementation, and each one fails every claim
it is subject to rather than being skipped. Gate 5, that every amendment applies
cleanly, was its only entry until decision D47 of November 16, 2026, which built the
amendment executor in M1 and so turned it on. The dict is empty and all nine
gates run. It is kept, and its tests inject an entry of their own, because the
next gate added must withhold from the moment it is named rather than from the
moment someone finishes it. A gate that quietly passed until someone wrote it is
how a tool ends up showing an amendment nobody applied.

**Quoted language is not structure.** Most bills amend existing law by quoting
the new text, so a bill's text holds two kinds of structure: its own, and that of
the law it quotes. `intake.py` parses only the bill's own, and keeps quoted
language as the content of the unit that introduces it. Parsing it as structure
would file the amended law's subsections as if they were the bill's, so a finding
anchored at `sec2/a` would be reported against the wrong provision. Resolving
quoted language into the law it amends belongs to the amendment engine in M3.

## What is not here yet

A recorded corpus of model replies (the HTTP layer is `web.py`, D104). Every step now has a
prompt and the whole pipeline runs end to end against a stub, so what is left
before a real run is a key and the replies to record with it. The stages read the
knowledge-index records routed to each of them, which is `knowledge-index/routing.json`,
built on November 15, 2026 by decision D44. So the stages are no longer waiting
on anything: the routing says what each of S01 to S11 reads, and the pattern
library it reads from is built, with the merge adding to its contents wave by
wave on a separate branch (`docs/parallel-tracks.md`).
