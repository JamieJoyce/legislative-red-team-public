# Spec: the live analysis screen

Written November 18, 2026 by Claude, at the project lead's request (decision D104). It turns
`docs/live-analysis-plan.md` into something to build, using the design the project lead chose from
the interactive studies of the same day. The plan says why; this file says what.

## 1. What it is, in one paragraph

When someone asks for a new analysis, by uploading or pasting a bill or by giving a link to one,
they watch it happen. The bill's own text appears at once and scrolls as each section is reviewed.
A strip across the top shows the whole bill as one bar, with a hollow tick wherever a possible
problem is spotted. The analysis tabs fill as each part becomes final. At the end, every tick that
passed the skeptic and the checks fills with its severity color, the ones that did not stay hollow,
and the screen hands over to the three ways of reading an analysis: step by step, one-page summary
and full analysis.

## 2. The rule that it plays once

Project lead, November 18, 2026: "this should only run once someone uploads a bill. And then if
someone returns to the bill in the available example library, they should not see this play out
again. They should only see the output. ... once it happens on a bill, it should never happen
again."

So the live screen is a view of **a run in progress**, never of an analysis.

1. **It exists only while a run is running.** `GET /analyses/{id}` returns `state: running` or
   `state: done`. The front end shows the live screen only for `running`.
2. **The progress log is discarded when the run ends.** It is held in memory per run, and deleted
   the moment the run reaches `done` or `failed`. It is never written to the database and never
   served for a finished run, so no route, link or later visit can play it again. This is a
   property of the data, not a setting a page could get wrong.
3. **The person who started it sees the finish in place.** Their open screen receives the `done`
   event and transitions to the result (section 6). That is the one time the animation ends.
4. **Joining a run that is still going is not a replay.** Someone who opens the same run while it
   is running, or the starter after a dropped connection or a reload, joins it live: the server
   sends every event so far, then continues. M2 step 5.2 of the roadmap already requires this ("same
   version, analysis still running: open the wait screen for that run").
5. **Everything after the end is the output.** A reload after `done`, a link shared later, and every
   visit from the library open the result directly, in the reading mode chosen, with no animation.
6. **A failed run shows what it finished.** The `failed` event ends the stream; the page shows the
   error and does not offer a replay.
7. **A run resumed after a restart has no live view.** With results stored in the database (section
   9), a run interrupted by a server restart is resumed by the job queue from its checkpoints. Its
   log was in the memory of the process that stopped and is gone, so there is nothing to join and
   nothing to replay: the stream answers `409` with `{state, result}`, the screen reads the run
   until it is done, and then shows the result. The log is never written to the database to make
   this case look smoother, because that would make it replayable.

## 3. Input

`POST /analyses` with JSON:

| Field | Meaning |
| --- | --- |
| `text` | The measure's text, pasted or read from an uploaded file in the browser |
| `url` | A link to a bill on congress.gov or govinfo.gov |
| `bill` | A bill number, such as `S. 5653`, `HR9694` or `S.J.Res. 12`, read as the current Congress unless one is given (`S. 5653 (118th Congress)`), with an optional version code (`S. 5653 IS`) |
| `register` | `plain` or `professional`, the reader's choice (D102). Required to be one of `pipeline.REGISTERS` |
| `library_consent` | `true` to let an upload enter the public example library once both registers exist (D105, section 10). Optional, `false` by default. The app no longer sends it: since D166 the choice is offered only after the analysis |

Exactly one of `text`, `url` and `bill`. The reply is `202` with
`{id, state: "running", events, result}` where `events` is the stream address and `result` the
address of the analysis, and, for a link or a number, `source` (below).

**Uploads.** Plain text files are read in the browser and sent as `text`. PDF and Word files need
the extraction the demo does with pdf.js and mammoth, which is not in version 1 yet; until it is,
the page says which formats it reads rather than accepting a file it cannot.

**Pasted text is compared with official versions (roadmap M2 step 5, D165).** Before the run
starts, `api/version_match.py` compares the pasted text with official versions: those Congress.gov
lists for the measure its header names ("119th CONGRESS" and "H. R. 4405"), and every official
version already stored. Printing details are removed first (the front matter before the long title,
the attestation after the last section, page lines and line numbers), and the long title and each
section's words (letters and digits, in order, ignoring capitals and punctuation) are compared with
both GPO files of each version, the XML and the plain text. The attestation is removed only where its
whole printed shape is found ("Attest:" then "Clerk." or "Secretary.", or the enrolled signature lines
ending the text), never at a single line that could be a wrapped line of the measure. A pasted text
with no long title is not told its title is missing. The reply carries `match`:

| `match.outcome` | What happens |
| --- | --- |
| `same` | Every section has the words of an official version. That version's official text is analyzed instead, as if its number had been given: the reply carries `source`, and an existing analysis of it is reused. Versions with the same words (a bill passed unchanged) are named in `also`; the enrolled one, else the newest, is the one opened |
| `differs` | Some sections match one version. The text is analyzed as given, as the reader's own text (D166). `match` names the closest version (the one sharing the most sections, the newer on a tie) and lists `differ`, `missing` and `added` sections by name ("section 3"), with `matching` of `sections` |
| `none` | No official version shares a section. The text is analyzed as given |
| `unchecked` | The comparison could not be made (Congress.gov not answering, or an error); `reason` says why. The text is not known to be official, so it is treated as the reader's own draft (below) |

Text that is not an official version (`differs`, `none`, `unchecked`, or any text when the comparison is off) is the reader's own draft, private (D166), and is analyzed only for a signed-in reader (D167). A reader who is not signed in gets 401 with `reason` `sign_in_needed`, the reason in plain words, and `match`, and nothing is stored or run; the app then shows the sign-in box (D169, `app/src/account/AccountScreens.tsx`) and keeps the draft and choices in session storage until the reader comes back signed in. A signed-in reader's draft records the account as its owner (`owner_account`), and only that account can read it, watch it, ask for amendments on it or publish it; anyone else gets 404, as if it did not exist. When the text was not compared (`unchecked`, or the comparison off), the message does not say the text differs from an official bill: it says the comparison could not be made, and to try again or give the bill by its number or link.

The app keeps `match` in the browser's session storage by run id and shows it at the top of the analysis, live and finished, as one of four notes (`app/src/screens/matchNote.tsx`, the mockup approved December 10, 2026, D167). The analyze screen has no library checkbox; it says pasted text is private by default, that a private draft needs an account, and that the finished analysis can then be published to the library.

**Links and numbers.** A link or a number must resolve to official text before intake. That is the
resolver and the fetcher of roadmap M2 steps 3 and 4, built November 18, 2026 in `api/identify.py`,
`api/fetch_text.py` and `api/bill_xml.py`; `api/README.md`, "Analysing a bill from a link or a
number", says how each works.

1. The input becomes a canonical identifier (`119-s-5653`), confirmed through the Congress.gov API,
   and a text version (`119-s-5653-is`): the one the link or number names, or else the newest.
2. The official text is fetched: GovInfo's bill XML, then Congress.gov's, then each one's plain
   text. It is stored as retrieved, by its hash, with a record of its source, the source's
   identifier (`BILLS-119s5653is`), the retrieval time and the hash. A version already stored is
   read from the store.
3. The XML is written out as the lines the intake reads, and the run starts on that text exactly as
   on pasted text.

This happens inside `POST /analyses`, before the run exists, so that the same bill asked for twice
is the same text and finds the run that already exists, and so that a bill that cannot be confirmed
starts nothing. The app shows the first phase, "Getting the official text", while that request is
open, and the run's first event, `source`, says which official text it got.

What is refused, never guessed:

| Status | When |
| --- | --- |
| `422`, with `reason` | The input names no measure that can be confirmed: not a bill number or a congress.gov or govinfo.gov link (`not_a_number`, `not_a_bill_link`, `unsupported_site`), a measure Congress.gov does not have (`not_found`), one with no published text yet (`no_text_yet`), a version it does not have (`no_such_version`), and the inputs not built yet: titles, public laws, Code citations and amendments (`not_built`, `amendment`) |
| `503`, `reason: "unavailable"` | Congress.gov and GovInfo are both not answering. Congress.gov alone down is not a failure: the measure is confirmed from GovInfo's own file of it |
| `413`, `reason: "too_large"` | One official file is over 64 MB while downloading, more than any bill. A fetched text otherwise has no length cap: the 5,000,000 character guard is on a client's request body only |

**What the result records (D105).** `result.source` holds the identifier, the text version, the
citation, the version's name, the source and its identifier, the file's address, the retrieval time,
the hash, the retrieval record's hash and `public: true`, because a text fetched from congress.gov or
govinfo.gov enters the example library without asking. With `LRT_STORE=postgres`,
`analysis_run.subject_ref` is the text version identifier.

## 4. The event stream

`GET /analyses/{id}/events` is a server-sent event stream (`text/event-stream`). Each event has an
`id` (a sequence number), an `event` type and JSON `data` that always carries `seq` and `t`,
seconds since the run started. A client that reconnects sends `Last-Event-ID` and receives only what
it missed. For a finished run the route answers `410` with `{state, result}` and no stream. For a
run that is still running but not in this server's memory, because it was resumed after a restart,
it answers `409` with the same body (section 2, rule 7).

The stream carries **progress, and provisional findings marked as such** (D137). Until November 19,
2026 it carried only final material and a possible problem was a position with no words, because
the skeptic exists to set some of them aside. The project lead chose instead to show findings as
soon as each review finds them, marked as still being checked, and to update them in place as the
skeptic decides and consolidation merges: "the dashboard can always update or rewrite findings as
the analysis progresses". The finished result replaces all of it; nothing provisional is kept.

| Event | When | Data |
| --- | --- | --- |
| `source` | First, only for a link or a number: the official text that was fetched | `result.source` as section 3 lists it: `measure_id`, `text_version_id`, `citation`, `title`, `version`, `version_name`, `source`, `source_id`, `url`, `format`, `retrieved_at`, `sha256`, `public` and the rest |
| `intake` | Before any model call | `characters`, `text` (the normalized measure), `sections`: `[{path, heading, char_start, char_end}]`, `estimated_seconds`: how long the run is expected to take, from measured runs (`api/timing.py`, M1 step 10, D130); the screen counts down from it |
| `step_started` | A pipeline step begins, or the plain single-prompt review (`PR`, roadmap M1 step 5), which starts beside classification and reports like a step, or the conflicts of interest step (`PC`, D121), which starts after classification, runs beside the rest and reports like a step, or the check of statements of law (`PL`, D127), which runs after the skeptic and specific inquiry, beside the current law check | `step`, `name`, `units` (how many) |
| `unit_started` | One unit of a step is sent to the model | `step`, `unit` (for section review, the section path) |
| `unit_finished` | It returns | `step`, `unit`, `status` |
| `leads` | A finding step's unit returns possible problems | `step`, `unit`, `leads`: `[{id, path, title, severity, kind, harm, absence}]`. `id` is the finding id the skeptic and gates use (`P04/sec3/a/1`); `path` is the section it came from, or `measure` for a whole-measure step. Since D137 the finding step's own title, rating, kind and who could be harmed, shown as still being checked |
| `verdicts` | A first-pass skeptic batch returns (D137) | `step`, `unit`, `verdicts`: `[{id, verdict, severity}]`, only verdicts substep 6.7 accepts. Provisional: the repeated sample and the gates can still change the outcome. Since D139 a verdict may be `outside_scope`, which the screen shows as moved to the bigger picture, or `held`, shown as kept while research checks a fact it depends on |
| `merged` | Consolidation finishes (D137) | `groups`: `[{rank, keep, merge, why}]`: the findings it folded into one |
| `step_finished` | A step ends | `step`, `status` |
| `part` | A part of the analysis becomes final | `part` and `data`, below |
| `phase` | After the pipeline: anchoring, gates, writing the record | `phase` |
| `done` | The run is complete | `cleared`: ids shown, including a plain review lead combined into a shown pipeline finding; `set_aside`: ids not shown; `result`: the address |
| `failed` | The run stopped | `error` |

**When each part is final**, which is when its `part` event is sent:

| Part | Sent after | Why then |
| --- | --- | --- |
| `classification` | P01 | Nothing later revises it |
| `purpose` (stated purpose, promises) | P02 | The skeptic reviews findings, not promises |
| `questions` | P03 | Same |
| `stakeholders` | P09 | Runs after classification, beside the finding steps, since D131, so this part usually arrives while sections are still being read. It carries each role and what it would likely want, never a position a role is said to have taken: those are claims about the world, shown in the result only after gate 3 (D129) |
| `bigger_picture` | The checks, after the pipeline | "Partly" and "untouched" are claims that something is missing: each row is searched by P10 and decided by gate 9, and the row's reach is set from what the search found (D130). Sent once that is done, with each row's `checked` note |
| `conflicts` | `done` | They name people, and each is a claim that passes the gates at the end with every finding (D121). Nothing in the stream carries them, not even when the conflicts step finishes |
| findings | `done` | Every finding passes the skeptic and the gates, which run at the end |

## 5. The screen while it runs

Built in `app/` as the first screen of the version 1 web app (React and TypeScript, D35, D104),
from the design tokens in `app/design/`.

- **Header.** The measure's name once classification is in, the reading-mode switcher with step by
  step and one-page summary disabled ("Ready when the analysis finishes"), and "Live analysis"
  selected.
- **The strip.** The whole measure as one bar, each section as wide as its share of the characters,
  with a last zone for "across the whole bill". Sections not yet reviewed are dark, reviewed ones
  lighter, ones in review yellow. Each `leads` event draws one hollow tick per lead at its section,
  with a short ripple; whole-measure leads go in the last zone. After section review the bar keeps
  moving: a sweep while the skeptic runs, a light moving back and forth while the findings are researched and checked against the law (D131, with each running step's progress in words, such as "Researching 2 of 5"), a shimmer while writing. Above it, the phase in words and
  counts: possible problems found, and after `done`, cleared by severity.
- **The text.** The normalized measure, readable at once, with the sections under review marked and
  followed by scrolling unless the reader scrolls away (a "Follow the reading" switch).
- **The tabs.** Summary, Problems in the wording, What's missing, Conflicts of interest, Who is
  affected, Bigger picture (Amendments only in the professional register). Each shows a quiet
  "still working" state until its part is final, then fills. Problems and What's missing show the
  running count of possible problems, with one line saying they appear only after the checks.
- **No spinner that suggests a stall**, `prefers-reduced-motion` honored (no sweep, no ripple, no
  scrolling animation), keyboard reachable, and every live region announced politely.

## 6. The finish

On `done`: cleared ticks fill with their severity color, set-aside ticks stay hollow (a key under
the strip says "Hollow: checked and set aside"), the bar turns complete, and a banner says
"Analysis complete. Nothing more is coming", with the count and three buttons: Step by step,
One-page summary, Stay in the full analysis. The disabled modes unlock. Choosing one shrinks the
banner to a single line. From then on the page is the result; reloading it shows the result only.

## 7. The result

`GET /analyses/{id}` for a finished run returns `{state: "done", result}`, where `result` is what
`api/analyse.py` returns, including `text` (the normalized measure), `section_spans` (each
section's path, heading and character span), `parts` (classification, purpose, questions,
stakeholders, bigger picture, conflicts) and `leads`, so the result can be drawn in full without
the stream. It also carries `checks_applied` (which steps ran, which did not and why, and what
classification judged about them), `research` (how many web searches and page reads specific
inquiry made) and `conflicts_research` (the same for the conflicts step, with how many conflicts
it raised and how many passed). `parts.conflicts` holds only the conflicts that passed the gates
(D121): each with `who`, `level`, `office`, `claim`, `detail`, `holder` (name, the date it was
true, and its sources), `links` (each documented tie, from whom to whom, with its sources, or the
measure's words when the measure itself establishes it), `chain` (the links, when there are two
or more: the official to the appointer, the appointer to someone the measure affects), `sources`
(every page, with its address, published date and the date it was read), `quotes` (the measure's
words that give the power) and `findings` (the shown findings about those words), people first,
then offices, then institutions. A conflict that did not pass is not shown; it is recorded in
`conflicts_withheld` with the gates and reasons, which the library leaves out. Each shown finding carries `who_gains` (adversarial review's line on who is in a
position to use it), `family`, `families`, `pattern` and `pattern_name` (from the patterns or
records it cites) and, when it was critical and researched, `inquiry` (the question, the answers
that passed the gates with their sources and dates, and what is still open; roadmap M1 substep
6.8). A finding's quote positions are relative to its own section's text, which begins after
the section's label and heading, so the app locates the quoted words inside the section's span
rather than adding offsets. The reading modes render from it:
step by step is the default for a returning visitor, as the roadmap says (M2 step 8.2).

## 8. Where it lives

| Piece | File |
| --- | --- |
| Progress callback | `api/pipeline.py`: `run(..., on_event=None)` |
| Events from intake to done | `api/analyse.py`: `analyse(..., on_event=None)` |
| Runs, their event logs and the play-once rule | `api/live.py`, standard library only |
| The job, its checkpoints, retries and records | `api/durable.py`, standard library only |
| Stored runs and results, the queue's workers | `api/store.py`, PostgreSQL, with `LRT_STORE=postgres` |
| HTTP | `api/web.py`, FastAPI (D104), with `api/requirements.txt` |
| A link or a number into official text | `api/identify.py` (the resolver), `api/fetch_text.py` (the fetcher and its store), `api/bill_xml.py` (bill XML into lines), standard library only |
| The screen | `app/`, React, TypeScript and Vite |

## 9. Not in this first build

PDF and Word extraction, accounts and the review queue. Each is named in section 3 or 7 where the
screen depends on it. The resolver (M2 step 3) has since gained titles (D150), public law numbers
and Code citations (D160), and house.gov and senate.gov pages (D164). Links to news sites are not
read (D162); they are refused with a reason.

Link resolution and fetching was in this list until November 18, 2026, when M2 steps 3 and 4 were
built for links to congress.gov and govinfo.gov and for bill numbers (section 3).

Storing results was in this list until November 18, 2026, when M1 steps 1 and 3 were built. With
`LRT_STORE=postgres` every analysis is a job in the PostgreSQL queue, resumed from its checkpoints
after a failure or a restart, and its result is stored, so `GET /analyses/{id}` answers after a
restart. Without it, runs and results live in memory, as in the demo server, and are lost on
restart. The event log is in memory either way. The queue's workers run as threads in the web
process so that they emit into the same in-memory runs the viewers watch; running them in a
separate process needs the events relayed without being stored, which is later work.

## 10. After the run: the second register and the library

Decided November 18, 2026 (D105).

1. **The second register.** When a run is done, the writing step (P11) runs once more for the
   register the reader did not choose, from the same findings and their `substance`. It runs in
   the background: the reader already has their result, and the live screen neither waits for it
   nor shows it. A finding the writing step holds in one register is held in both, so the two
   never differ in what they say.
2. **The library.** An analysis enters the example library only when both registers exist, and
   from then on it is permanent and shows only the output (section 2).
   - A measure fetched from congress.gov or govinfo.gov enters automatically: its text is public.
   - An upload or pasted text enters only with the uploader's consent, asked when the run is
     started or at the finish. Without it, the analysis stays private to the uploader.
3. **Built November 18, 2026.** The logic is `api/library.py`, standard library only; the tables
   are `api/schema/007_library.sql`; the statements are in `api/store.py`; the routes in
   `api/web.py`. How each rule is kept:
   - **The second register is a job in the queue.** `store.Ops.finish` stores the first result and,
     in the same transaction, writes a `pending` row of `analysis_register` and queues a job of kind
     `second_register` at priority 0, below every analysis. A worker takes it only when no
     analysis is waiting, and `durable.process_second` runs P11 once, given each shown finding's
     id, title and `substance` and the other register, exactly as the run gave them for the first.
     A reply that did not come or could not be read is asked again with the same backoff as an
     analysis, five attempts in all. The live screen's log was thrown away when the run ended, so
     there is nothing the second register could appear in.
   - **The stored result carries both.** Each shown finding gains `texts`, `{plain, professional}`,
     and keeps `text` in the register the reader chose; the result gains `registers`, naming both,
     and `second_register`. The finding rows get the other register's text in the column the run
     left empty. A finding the writing step holds, or does not write, in the second register is
     taken out of `findings`, recorded in `held_by_writing` with the register and the reason, and
     its row is marked not shown: held in one, held in both. (A finding held in the first register
     was already out of `findings`; until this work it was marked held and shown anyway.)
   - **Reads say what is coming.** `GET /analyses/{id}` for a finished run carries
     `register_states`, each register `ready`, `coming` or `failed`, and `library`, with `state`
     (`entered`, `waiting`, `blocked` or `private`), `source`, `consent`, and `entry`, the library
     address, once entered.
   - **The same text in the other register is this analysis.** Once a run's second register is
     written, a request for the same text, index and pipeline in either register returns that run
     (`existing: true`) at no cost. Before then a request in the other register is a run of its own,
     which is why the register stays in the unique index of `005_results.sql`; when both such runs
     exist, a request returns the one started in its own register.
   - **The same text however it came.** "The same text" is the intake's `subject_hash`, the hash of
     the normalized text. `analysis_run.subject_ref` only labels the run: the text version
     identifier (`119-s-5653-is`) for a measure fetched from a link or a number (section 3),
     `text:<hash>` for pasted text. So the combined rule is: a request finds the run with the same
     `subject_hash`, index version, pipeline version and kind, not failed or superseded, that was
     started in the register asked for or whose second register in that register is written; failing
     that, it starts a new run (a failed one is superseded by it). A fetched text and the same text
     pasted are one analysis. When a fetch finds a run started from pasted text, the run becomes
     official, takes the text version identifier as its `subject_ref`, and takes the fetched
     `source` into its stored result (if it is not yet in the library) or into its queued job's
     payload, so its entry shows the citation and the file link.
   - **What enters.** `analysis_run.source` is `official` when the run's input says the text came
     from congress.gov or govinfo.gov (`source` naming either host, or `public: true`, which the
     fetcher of roadmap M2 step 4 sets in the `source` record of every text it fetches) and `upload`
     otherwise, including when the input says nothing. `POST /analyses` with `url` or `bill` passes
     that record to the store and into the run's input, so a fetched bill enters without consent;
     pasted or uploaded text is an upload. `POST /analyses` takes `library_consent`, and `POST
     /analyses/{id}/library` with `{consent}` gives it, or takes it back, at the finish or later.
     The analysis enters, in the transaction that writes its second register or records the consent,
     when both registers exist and it is official or consented. One entry per text, index and
     pipeline.
   - **Permanent, and output only.** `library_entry` is refused any update or delete by a trigger,
     its run cannot be deleted, and the stored result of a run in the library cannot be changed.
     Consent cannot be taken back after entry (409). `GET /library` lists entries and `GET
     /library/{entry_id}` returns one, always `state: done`, with no events address. An entry of a
     fetched text carries its `citation`, `text_version_id`, `version_name` and `source_url` (the
     official file) from `result.source`, and its result keeps `source`, so the entry page shows the
     citation and the file link as a result does. The library shows the result without the run's
     price and cost. Conflicts of interest are shown with the people they name, as the published
     demo shows them, under the project lead's ruling that names are in and precision is the
     requirement (D80, D119).
4. **How an upload stays private (M2 step 7).** Since December 11, 2026 (D169) a draft has an
   owner, its account, and only that account can open or publish it. What follows is how an upload
   started before accounts, which has no owner, stays private: holding a run id is what owning it means. A run id is a random 128 bit UUID given only to
   whoever started the run, or to someone who sends the very same text and so holds it already.
   Nothing lists runs. The library lists entries by an id of their own, so a visitor never learns a
   run id, and no library route serves a run that has not entered. The consent route accepts
   whoever holds the run id of a run with no owner.
5. **Without `LRT_STORE`** the in-memory store keeps the same rules (`library.MemoryLibrary`): the
   second register is written in the run's own thread after `done` has been sent, and is not
   retried; entries are lost on restart like every in-memory run.
6. **In the app.** The Analyze screen has a consent box, and the finish and every later visit to an
   upload that is not in the library offer to add it. A finished analysis whose second register is
   coming says so and checks back, and the plain and professional switch appears once both
   exist. `/library` lists the entries and `/library/:id` opens one straight to its result, with
   no animation.
