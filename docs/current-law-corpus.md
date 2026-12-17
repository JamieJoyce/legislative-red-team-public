# The current-law corpus and the search behind gate 9

Built November 18, 2026, for roadmap M1 substep 6.10 ("Check every claim of absence against the
code"). This document says what the corpus is, how to rebuild it, how the search uses it, and what
it does not do yet. The code is `tools/build_corpus.py` (the build) and `api/current_law.py` (the
search and the step); the tests are `tests/test_coverage_search.py`.

## Why it exists

A finding that says current law requires, forbids or supplies nothing has no passage to quote, so
gates 6 to 8 cannot hold it. Gate 9 holds it until the search for the provision that would fill
the gap has run and been recorded (D25). Until this corpus existed there was nothing to search:
P10 asked the model what it remembered, which certifies nothing in either direction (D94), and
every claim that reached past the measure was withheld (D95). Claims about the measure itself ("the
bill sets no consequence for missing the deadline") were never affected and still are not: they
are checked against the measure, which the tool holds.

## What the corpus holds

One SQLite file, `var/corpus/current-law.sqlite` in the main checkout. `var/` is git-ignored
and never committed, and every git worktree resolves to the main checkout's `var/` rather than its
own (`infra/paths.py`, D123), so removing a worktree can never delete the corpus. The server reads that file, or the file named by the
`LRT_CORPUS` environment variable. With no file there is no corpus, and P10 and gate 9 behave
exactly as they did before (D94, D95).

| Source | From | Version recorded | Sections (November 18, 2026) |
| --- | --- | --- | --- |
| United States Code | The official USLM XML of the Office of the Law Revision Counsel, `xml_uscAll@<release point>.zip` from `https://uscode.house.gov/download.html` | The release point, for example `119-142`, "current through Public Law 119-142 (November 10, 2026)", and the sha256 of the zip | 59,779 |
| Code of Federal Regulations | The eCFR versioner API, `https://www.ecfr.gov/api/versioner/v1/full/<date>/title-<n>.xml`, every title not reserved | Each title's `up_to_date_as_of` date, for example `2026-11-17`, and the sha256 of each file | 227,246 |

Each section is stored with its citation (`5 U.S.C. 552`, `42 U.S.C. 2000ee-2`, `16 CFR 312.5`),
its heading, its text, its status, the version of its source, a link to the official page, the
sha256 of its text and the sha256 of the file it was read from. The text has one structural unit
per line (a subsection, paragraph, subparagraph and so on), so a passage can be pointed at by line
number. A full text index (SQLite FTS5, with porter stemming) covers citation, heading and text.

What is left out, deliberately, and said in every coverage record under `not_searched`:

1. **The Statutes at Large, added November 19, 2026 (D130).** Volumes 70 to 138 (1956 to 2024),
   and the public laws of the 119th Congress, which have no volume yet, from GovInfo's public law
   files: 223,694 sections, each public law section by section, cited "Pub. L. 118-2, sec. 3" (and
   "Pub. L. 118-5, div. A, sec. 101" where an omnibus law restarts its numbers in each division).
   The text is as enacted: a later law may have changed a section, so the source is named "as
   enacted" wherever it is shown. Private laws are left out. Volumes 1 to 69 (1789 to 1955) are
   downloaded but give nothing: laws were not numbered as public laws until 1957 and are cited by
   chapter and page ("ch. 404, 48 Stat. 881"), which the parser does not read yet. A handful of sections in the oldest
   volumes share a citation with another (a law that restarts numbering by chapter); the first
   is kept. Added to an existing corpus without touching the Code or the CFR:
   `python3 tools/build_corpus.py --add-statutes` (`--stat-volumes 136,137` for some).
2. **The notes under each Code section.** Editorial notes are not law, but statutory notes
   sometimes carry uncodified law, so this is the same gap as the first item, partly.
3. **The knowledge index's rule library** (`knowledge-index/current-law/topics/`). It holds one
   topic, about the word "may", so nothing of substance is lost yet.
4. **A semantic pass.** Only the lexical pass runs (`semantic_pass` is recorded as `null`).

## Executive orders and presidential memoranda, searched live (D152, D153)

Executive orders and presidential memoranda are never stored in the corpus or anywhere else. The
project lead: "We don't want to download executive orders - we would need to search for them
live. New EOs get released all the time" (D152). `api/federal_register.py` searches and reads them
from the Federal Register's public API (`https://www.federalregister.gov/api/v1/`, no key) at the
time of the run. Proclamations are not searched (D153).

1. **The absence search (P10).** Each claim gets one live search on its subject terms. The judge
   is offered at most 4 executive orders in force (`PER_SOURCE['fr']`), each read in full, among the
   CANDIDATES, and a provision it points at is quoted from the tool's own copy and checked like
   any other. The coverage record keeps the query, the address searched, the hit count, each
   document offered (number, signing and publication dates, Federal Register citation, the
   address its text was read from and the sha256 of that text) and, under `federal_register`, the
   documents the search returned that are not current law, each with its label. The bounded note
   names "the Federal Register search of executive orders and presidential memoranda (run live on
   <date>)" among the sources.
2. **The check of statements of law (PL).** A finding that cites "Executive Order 14110", "E.O.
   14110", "EO 14110" or a "Memorandum of <date>" gets that document fetched and checked exactly
   as a cited Code section is (`api/law_check.py`).
3. **What is not current law (D153, D155, D158, D159).** The Federal Register's disposition notes ("Revoked
   by: EO 14148, January 20, 2025") decide. An order revoked, superseded or rescinded, in whole or
   in part, is not current law. An order revoked and later reinstated is decided by the latest
   event, and its label names both. A presidential memorandum never carries weight, because the
   Federal Register does not record whether one is still in force. None of these is ever offered
   to a judge, so none can settle a claim or support a statement of current law; each is kept in
   the record (`not_current`) and labeled with why: what revoked the order and when, or that the
   memorandum's status cannot be confirmed. An amended order is current law as amended. For a
   reinstated order, the tool looks up the reinstating order's own record at run time, and
   follows a chain to its end (`settle`): if the reinstating order was itself revoked, superseded
   or rescinded, the first order's status is unclear (D158). It is labeled with every event,
   including the later revocation of the reinstating order, and like a memorandum it never
   supports a statement or settles a claim. EO 13690, reinstated by EO 14030, which EO 14148 and
   EO 14154 revoked, is the case. If the reinstating order's record cannot be read, the status
   cannot be confirmed and is unclear too, as it is when the record says the order was
   reinstated by something that is not an executive order, such as a proclamation (D159).
4. **When it does not run.** A run started without a Federal Register client (tests, or a caller
   that passes none), or a search the service did not answer, lists the Federal Register under
   `not_searched`, and the bounded note names it among the sources the search did not cover. The server and `tools/live_run.py` always
   pass a client.

Seven Code sections share a citation with another section (the Code sometimes has two sections
with one number). The build keeps the first and counts the rest; the count is in the build log.

Section numbers that the Code writes with an en dash ("2000ee" en dash "2") are cited with a
hyphen, because nothing the tool writes carries an en dash (CLAUDE.md standing rule 8). Spaces of every
width become one ordinary space, since a quote is compared character for character.

## How to rebuild it

From the repository root, with Python 3.9 or later and nothing installed:

    python3 tools/build_corpus.py

That reads the current release point from the uscode.house.gov download page, downloads the Code
(109 MB zipped) and every eCFR title (774 MB of XML), parses them and builds the index. Downloads
are kept in `var/corpus/downloads/` and reused when the same release point or eCFR date is asked for
again. The new index is written to `var/corpus/current-law.sqlite.building` and moved into place only
when complete, so a failed build never leaves half an index where the server reads one.

Measured on November 18, 2026, on the project Mac:

| Run | Time | Downloaded | Result |
| --- | --- | --- | --- |
| First build, nothing downloaded yet | 264 seconds | 109 MB Code zip and 774 MB of eCFR XML | `current-law.sqlite`, 1,271 MB, 287,025 sections |
| Rebuild from the saved downloads | 116 seconds | nothing but the two index pages | the same |

Other forms:

    python3 tools/build_corpus.py --usc-only
    python3 tools/build_corpus.py --usc-titles 5,18 --cfr-titles 28
    python3 tools/build_corpus.py --out /some/other/place.sqlite
    python3 tools/build_corpus.py --from-fixtures tests/data/current-law --out /tmp/x.sqlite

    python3 tools/build_corpus.py --add-credits

`--add-credits` writes the `usc_credits` table: each Code section's citation, heading, status and
the public laws its source credit names, in the credit's order, with each law's date, Statutes at
Large page and the parts of it cited. It reads the downloaded release point the corpus records, so
it needs no network, and takes about 15 seconds. A full build with the whole Code writes it too.
The search of current law does not read this table; it is what lets a reader open a bill by a
U.S. Code citation (roadmap M2 step 3.3, D160, `api/code_citation.py`).

The fixtures form builds a small index from the real sections saved in `tests/data/current-law/` (seven
Code sections, four CFR sections, with a manifest recording where each came from). The tests use
it, so they never touch the network or the full corpus.

**When to rebuild.** When the Office of the Law Revision Counsel publishes a new release point or
the eCFR moves. Nothing does this automatically yet. A record built on an older corpus says which
corpus it was (`corpus` in each record: build time, release point, eCFR date), which is what the
re-search of roadmap M3 step 18.7 will key on; marking older negatives for re-search is not built.

## What one claim of absence goes through

P10 fans out over the findings that survived the skeptic and say current law supplies nothing
(`absence: beyond_this_measure`, or the old `claims_absence` flag). With a corpus, one claim is:

1. **Frame** (`api/prompts/P10_frame.txt`). One model call writes the triple of roadmap M3 step
   18.1, the actor not bound, the duty not imposed and the subject it would cover, and the words a
   statute or rule would use for each. Those words are the search terms, recorded with the claim.
2. **Search.** A lexical pass in four tiers, strictest first: actor and duty and subject, duty and
   subject, actor and subject, subject alone. Up to six Code sections and four regulations are
   taken. Every query, its tier, its source and its hit count is recorded. A repealed, omitted,
   transferred, renumbered or reserved section is never offered.
3. **Judge** (`api/prompts/P10.txt`). P10 is given the claim, the measure and the candidates, each
   with numbered lines (the whole section when short, otherwise the first line and a window around
   the best match). It returns `none_found`, `partial` or `displaced`. For a provision it gives the
   candidate's label, the line numbers and, optionally, a phrase inside them. It never types the
   law's words: the tool takes the passage from its own stored copy, so the quote is word for word
   by construction, the same structure D92 gave quotes from the measure. A provision that is not a
   candidate, or a line the step was not shown, is refused and recorded. If no candidate was found
   at all the judge is not called and the verdict is `none_found`.
4. **Check** (`api/prompts/P10_check.txt`). For `partial` or `displaced`, a separate call is given
   only the claim and each passage with the text around it, not P10's verdict, reasoning or
   rewrite, and says whether the passage supplies the rule in full, covers part of it, does not
   address it, or cannot be told. This is check 2 of pass 5 of `docs/m0-merge-plan.md`, which
   substep 6.10.4 names. A provision it does not confirm goes back. A `displaced` it confirms only
   in part becomes `partial`; a `partial` is never raised to `displaced`.
5. **Record.** A coverage record in the shape `check_coverage` in `api/analysis_schema.py` reads: the
   triple, the search terms, the verdict, whether it settled and why not, the date, the sources and
   their versions, what was not searched, the corpus it was built from, the queries and
   candidates, each provision with its citation, the sha256 of its stored authority, the quoted
   passage, who it binds, how far it reaches and what the checker said, and anything refused. The
   authority texts go into the result's `authorities`, keyed by sha256.

## What happens to the claim (substep 6.10.5)

| Verdict, settled | The claim | What the reader sees |
| --- | --- | --- |
| `none_found` | Stands as written | A note from a fixed template: no provision that supplies this was found in the named sources, at their versions, on the date of the search, and the search did not cover rules outside these sources, naming before them each source that run did not search (the Statutes at Large when the corpus lacks them, the Federal Register when it was not searched) and no other (D158). Never "the law does nothing" (M3 step 18.6). |
| `partial` | Stands, rewritten by P10 to what survives before the writing step sees it | A note naming the provisions that cover part of it, the date and the sources |
| `displaced` | Dropped. It is not written by P11 and not shown | The result's `displaced_by_current_law` names the provision, with its quoted passage and link. `by_source` records the outcome `displaced_by_current_law` |

A search that did not settle (every pointer refused, a checker that did not confirm, a verdict that
contradicts itself or is not a verdict) is still attached to the claim as a record, and gate 9
withholds the claim, saying why. So does a model failure, a claim that could not be framed, and a
run with no corpus. In every case the failure is the one that was already there: the claim is held,
never turned into a negative.

## What gate 9 checks

For a claim that reaches past the measure, gate 9 (`api/gates.py`) requires a coverage record that
is present, well formed (`check_coverage`: the triple, the date, a verdict, a pass that ran, the
sources with versions, the search terms, and `settled`), not marked for recheck, for the same kind
of claim, and not `displaced`. Each provision it names must have its authority stored, and its
quoted passage must be found in that authority word for word, as gate 6 does for a statement of
law. The search terms and `settled` requirements and the quote check were added with this work
(strengthening a check needs no permission, CLAUDE.md "The project lead decides" item 8).

## Not built yet

1. Substep 6.10.7: where the same overstatement is corrected on more than one measure, turning it
   into a check question on the pattern that produced it. Left for later.
2. The rule library and the semantic pass, listed above.
3. Re-search when the corpus moves (M3 step 18.7) and a scheduled rebuild.
4. Substep 6.10.1 names inquiry answers and bigger-picture rows as well as findings. Built
   November 19, 2026 (D130): both are searched, and a row's reach is set from the result
   (6.10.6).
5. Saving a found authority into the rule library (substep 6.10.4 says "saved as an authority in
   the rule library"). The authority text is stored with the result instead, keyed by its sha256,
   because the rule library is committed, reviewed content and a run does not write to it.
