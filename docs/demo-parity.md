# Demo parity: what the demo's measure views do, and where the app stands

Written November 18, 2026 by Claude, at the project lead's request: "make sure that everything that's in the demo as a minimum is also included in the full version of the software."

**The demo** is the static site built from `demo/template.html` (live at demo.legislation.societylibrary.org since D205). Its JavaScript renders every view from one data object per measure; `demo/DEMO-INVENTORY.md` sections 2 and 4 describe that data and the front end. **The app** is the React and TypeScript web app in `app/` (decisions D104 and D105 in `docs/decisions.md`; `docs/spec-live-analysis.md`).

This file is the inventory. The project lead asked for no automated test of it; the new code has ordinary unit tests (`app/src/result/vm.test.ts`, `app/src/result/measure/measure.test.tsx`, `app/src/fixture/full.test.ts`).

## How the app now renders a result

1. **A view model shaped like the demo's analysis**, in `app/src/result/vm.ts`: findings with `id, kind, sev, conf, fam, pat, det, a` (anchors), `where, title, plain, tech, use, s, am, two, inq, aud, note`, and the analysis's `promises, questions, stake, conflicts, conf_note, bigger, cls, purpose`. A measure holds its text as numbered blocks, an analysis per reading level, and the cue phrases found in it.
2. **An adapter from a version 1 result** (`measureFromResult` in the same file) reads what `api/analyse.py` returns, through `app/src/result/model.ts`, and fills what the pipeline produces. Everything else is left empty, and every view draws a feature whenever its data is present.
3. **The views** are in `app/src/result/measure/`: the banner and the three reading modes (`MeasureView.tsx`), the full analysis (`Dashboard.tsx`, `TextColumn.tsx`, `Panes.tsx`, `Card.tsx`), step by step (`Walk.tsx`) and the one-page summary (`Brief.tsx`). The demo's logic that is not drawing (finding words in the text, applying amendments, the new bill, the memo, the phrase scan, the order of the steps, the glossary) is ported as pure functions in `app/src/result/vmText.ts`, each named after the demo function it ports.
4. **Two development fixtures** open a finished demo analysis in full, with no live animation: `?fixture=granite-full` and `?fixture=baaja-full` (`app/src/fixture/full.ts`). They read the analysis, the text and the two styled overlays from `demo/`, and lay the overlays on exactly as `demo/build.py` does, using the path keys of `demo/style/flatten.py` (ported in `app/src/fixture/overlay.ts`). A test holds the result equal to what the built page `demo/legislative-red-team.html` carries, in both reading levels.

## Status words

- **present**: the app does what the demo does.
- **partial**: the app does some of it.
- **missing**: the app does not do it.

"Before" is the app on `main` before this work. "After" is the app now. "Data" says whether a version 1 result carries what the feature needs: **yes**, or **waits** when the pipeline does not produce it yet (the feature still renders when the data is present, as the full fixtures show). The demo function is the one in `demo/template.html`.

## 1. The measure banner and the switches

| # | Feature | Demo function | Data fields | Before | After | Data |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Force of law tag, colored by force | `bannerHTML`, `FORCE` | `cls.force` | partial | present | yes |
| 2 | Professional: vehicle, function (glossed) and stage; plain: the citation | `bannerHTML` | `cls.vehicle`, `cls.function`, `cls.stage`, `cite` | missing | present | stage and citation wait |
| 3 | What the measure is, in a sentence or two, glossed; hidden in the compact banner of step by step and the summary | `bannerHTML` | `cls.banner` | partial | present | yes |
| 4 | Sponsor and status line | `bannerHTML` | `sponsor`, `status` | missing | present | waits |
| 5 | "How to read it": step by step, one-page summary, full analysis | `modeSwitch`, `MODES` | none | present | present | yes |
| 6 | Reading level switch, plain language or professional, swapping every word on the page | the `analysis` getter in `mk`, `lv-plain`, `lv-pro` | a second register | missing | present | yes, once the second register is written in the background (D105): `texts` on each finding and `registers` on the result |
| 7 | Every view has an address: the mode, the tab of the full analysis and the step | `addrFor`, `readAddr`, `setAddr` | none | partial | present | yes |

## 2. The full analysis: the text column

| # | Feature | Demo function | Data fields | Before | After | Data |
| --- | --- | --- | --- | --- | --- | --- |
| 8 | The text as numbered blocks, indented, with headings set apart | `textHTML` | text blocks | partial | present | yes |
| 9 | Citation and a link to the official text above it | `textHTML` | `cite`, `sourceUrl` | missing | present | waits |
| 10 | Each finding's words highlighted in the color of its kind | `textHTML`, `locate` | `a` (`q`, `ctx`, `all`), `kind` | partial | present | yes |
| 11 | A legend of the highlight colors, with a line on what to do | `textHTML` | `kind` | missing | present | yes |
| 12 | Choosing a highlight (click, Enter or Space) opens its card on its tab and scrolls to it | `select(id,"text")`, `reveal` | `id`, `det` | missing | present | yes |
| 13 | Opening a card scrolls the text to its words and marks them selected | `select(id,"card")`, `reveal` | `a` | partial | present | yes |
| 14 | Glossary terms underlined with their meaning, in banners and explanations | `gloss`, `GLOSS` | none | missing | present | yes |
| 15 | Cue phrases from the pattern library shown as dotted marks, off until asked | `cueSpans`, `S.cues` | the phrase scan | missing | present | waits: no cue scan in a version 1 result |
| 16 | Professional: "Flagged text" or "With amendments (n)" | `textHTML`, `hard0`, `hard1` | `am` | missing | present | yes, once a reader asks for one (D108, section 11) |
| 17 | The text with accepted amendments written in: struck words, inserted words, new lines | `buildHard`, `newBlocks` | `am[].ops` | missing | present | yes, once a reader asks for one (D108, section 11) |
| 18 | On a narrow screen, a switch between the text and the analysis | `mobtabs`, `S.mob` | none | missing | present | yes |

## 3. The full analysis: the tabs

| # | Feature | Demo function | Data fields | Before | After | Data |
| --- | --- | --- | --- | --- | --- | --- |
| 19 | Seven tabs, named per reading level; Amendments in the professional view only | `TABS`, `TABSP`, `panelHTML` | none | partial | present | yes |
| 20 | Counts on the tabs: findings, missing and outside, accepted amendments, conflicts | `panelHTML` | findings, `conflicts` | partial | present | yes |

**Overview** (`paneOverview`)

| # | Feature | Demo function | Data fields | Before | After | Data |
| --- | --- | --- | --- | --- | --- | --- |
| 21 | Name and a tally by severity, drafting notes left out; professional adds amendments drafted | `paneOverview` | `sev`, `note`, `am` | partial | present | yes |
| 22 | Professional: "Checks applied" | `paneOverview` | `cls.checks` | missing | present | yes: from the result's `checks_applied`, which says what ran, what did not and why, and what classification (P01) judged in `runs` and `skipped` |
| 23 | A warning when the analysis came from the text alone | `paneOverview` | `live` | missing | present | waits: the adapter does not set it |
| 24 | "What it says it is for": the stated purposes with where they are stated | `paneOverview` | `purpose.stated` | missing | present | yes |
| 25 | "How it has been described": press claims with their links | `paneOverview` | `purpose.marketed` | missing | present | yes |
| 26 | Professional: three levels of purpose | `paneOverview` | `purpose.ladder` | missing | present | yes |
| 27 | The promise audit: verdict words per level; professional adds where the promise is made and the provision | `paneOverview`, `VER`, `VERP` | `promises` | partial | present | yes |
| 28 | "Test against your own goal". The demo has no model on the public site and says "Not available on this demonstration site." | `testGoal` | a model | missing | present | needs a model: the app says so, as the demo does |

**In the text** (`paneFindings`)

| # | Feature | Demo function | Data fields | Before | After | Data |
| --- | --- | --- | --- | --- | --- | --- |
| 29 | Heading and instruction per level | `paneFindings` | none | missing | present | yes |
| 30 | Professional: filters by kind and by family | `filtersHTML`, `listFindings` | `kind`, `fam` | missing | present | yes |
| 31 | Cards for serious and important findings; minor ones behind "Show n minor findings", except the one selected | `paneFindings` | `sev` | missing | present | yes |
| 32 | Drafting notes, apart from the findings, each with "Accept the fix" | `paneFindings` | `note`, `am` | missing | present | waits |
| 33 | "Worth a look" or "Phrases the library watches for": one row per pattern, with the words and the count, and the switch to mark them in the text | `cuesHTML`, `cueGroups` | the phrase scan | missing | present | waits |

**Finding cards** (`cardHTML`)

| # | Feature | Demo function | Data fields | Before | After | Data |
| --- | --- | --- | --- | --- | --- | --- |
| 34 | The title as a button with Show or Hide and a caret, expanding the body | `cardHTML` | `title` | missing | present | yes |
| 35 | Tags: severity and kind in the level's words; professional adds detection, family and confidence; "two-sided" and "unverified" chips | `chipRow` | `sev`, `kind`, `det`, `fam`, `conf`, `two`, `unverified` | partial | present | two-sided and unverified wait |
| 36 | Every quoted passage, in quotation marks | `cardHTML` | `a[].q` | partial | present | yes |
| 37 | The explanation, glossed | `cardHTML`, `fText` | `plain` | partial | present | yes |
| 38 | Professional: the legal reasoning as well | `cardHTML` | `tech` | missing | present | waits: version 1 writes one text per register |
| 39 | Why it matters, or what the wording lets someone do | `cardHTML`, `fWhy` | `use` | missing | present | yes: P06's `who_gains`, on findings from adversarial review |
| 40 | "Specifics (n)": the specific inquiry, each item with its linked sources | `cardHTML` | `inq` | missing | present | yes: P08's answers that passed the gates, on critical findings, with each source's address and date, and what is still open |
| 41 | Source links | `links` | `s` | missing | present | waits: claims carry index record ids, not sources |
| 42 | The two sides: reasons given to keep and to change the wording, the deciding question, and each stakeholder's position with its source. The demo defines `twoHTML` but its current card does not call it; the app draws it in the card, as `demo/DEMO-INVENTORY.md` section 4 describes | `twoHTML` | `two`, `stake` | missing | present | waits |
| 43 | Professional: "n amendments drafted" opens the Amendments tab at that finding | `cardHTML`, `toam` | `am` | missing | present | yes, once a reader asks for one (D108, section 11) |

**Missing and outside** (`paneMissing`)

| # | Feature | Demo function | Data fields | Before | After | Data |
| --- | --- | --- | --- | --- | --- | --- |
| 44 | What the bill leaves out, and what only research beyond it shows, as two sections of cards with their own notes | `paneMissing` | `det` | partial | present | outside the text waits: version 1 has no such kind |

**Conflicts of interest** (`paneRoles`, `confList`)

| # | Feature | Demo function | Data fields | Before | After | Data |
| --- | --- | --- | --- | --- | --- | --- |
| 45 | People first, then offices, then institutions: claim, detail, sources, and a note when unverified; the note on why none was found; a warning for a text-only analysis | `paneRoles`, `confList` | `conflicts`, `conf_note` | partial | present | yes, sources included: the conflicts step searches the web and every shown conflict carries the pages it rests on, with dates, and its chain of ties (D121). The text-only warning waits on `live` |

**Stakeholders** (`paneStake`)

| # | Feature | Demo function | Data fields | Before | After | Data |
| --- | --- | --- | --- | --- | --- | --- |
| 46 | Only documented positions, each with its source, including the positions stated in two-sided views | `paneStake` | `stake[].s`, `two.views` | partial | present | waits. The app also lists the roles version 1 infers, under their own heading, each labeled a suggestion (working principle 6) |

**Bigger picture** (`paneBigger`)

| # | Feature | Demo function | Data fields | Before | After | Data |
| --- | --- | --- | --- | --- | --- | --- |
| 47 | The issue, the "Even if this worked exactly as written" line, and a note that these are context, not defects | `paneBigger` | `bigger.issue`, `bigger.lead` | partial | present | yes |
| 48 | The map as a table: part, reach (reached, partly, untouched, named only) and note with sources | `paneBigger` | `bigger.map` | partial | present | sources wait |
| 49 | "What a binding version would need" | `paneBigger` | `bigger.binding` | missing | present | waits |
| 50 | "How others have approached the untouched parts" | `paneBigger` | `bigger.others` | missing | present | waits |

**Amendments** (`paneDraft`, professional only)

| # | Feature | Demo function | Data fields | Before | After | Data |
| --- | --- | --- | --- | --- | --- | --- |
| 51 | A measure with no force of law says there is nothing to amend; none drafted says so | `paneDraft` | `cls.force`, `am` | partial | present | yes |
| 52 | Amendments grouped by finding, each with Include or Included, one per finding, and its cost | `paneDraft`, the `acc` action | `am[].label`, `instr`, `cost` | missing | present | yes, once a reader asks for one (D108, section 11) |
| 53 | The choices kept in the browser | `ls("acc")` | none | missing | present | yes |
| 54 | Output as a new bill (an amending bill for an enacted law, the full text for a bill) with "Copy the bill" | `billText` | `am`, `cls.force` | missing | present | yes, once a reader asks for one (D108, section 11) |
| 55 | Output as a rewrite: show the marked-up text, copy the rewritten text | `hardText` | `am[].ops` | missing | present | yes, once a reader asks for one (D108, section 11) |
| 56 | "Re-test with these changes". The demo disables it when there is no model | `retest` | a model | missing | present | needs a model: disabled with a line saying why |
| 57 | Copy with a fallback: when the clipboard is refused, the text is offered to select | `copyText` | none | missing | present | yes |

## 4. Step by step

| # | Feature | Demo function | Data fields | Before | After | Data |
| --- | --- | --- | --- | --- | --- | --- |
| 58 | A start card: the name, what it is, the counts, the order switch (most serious first, or in the order of the bill) and a button to the first issue | `walkCard` (intro), `walkSteps` | findings | missing | present | yes |
| 59 | The text in a window that moves to the current words and marks them, fading across a long jump | `walkText`, `walkGo` | `a` | partial | present | yes |
| 60 | A finding with no words shown at the place it would belong | `walkText` (ghost), `whereBlock` | `where`, `det` | missing | present | yes |
| 61 | Above the window, the heading of the current place and "Issue i of n" | `walkGo` (`wloc`, `wcount`) | text blocks | partial | present | yes |
| 62 | Previous and next buttons, a dot per step with its title, and the arrow keys | `walkHTML`, keydown handler | none | present | present | yes |
| 63 | Choosing a highlight in the window goes to its step | the `mark.wm` click handler | `a` | missing | present | yes |
| 64 | The finding: severity and kind, title, explanation, why it matters; "Show more" with the specifics and a way to open it in the full analysis | `walkCard`, `wfull` | `sev`, `kind`, `plain`, `use`, `inq` | partial | present | yes |
| 65 | An end card: the promise audit in one sentence and the ways onward | `walkCard` (end) | `promises` | missing | present | yes |

## 5. The one-page summary

| # | Feature | Demo function | Data fields | Before | After | Data |
| --- | --- | --- | --- | --- | --- | --- |
| 66 | The citation, the name and what it is | `briefHTML` | `cite`, `short`, `cls.banner` | partial | present | citation waits |
| 67 | The promise audit with the reason for each verdict | `briefHTML` | `promises` | partial | present | yes |
| 68 | The five biggest problems (serious or important, not two-sided), each with why it matters and "See it in the bill", which opens step by step at it | `briefHTML`, `wfrom` | findings | partial | present | yes |
| 69 | Conflicts of interest, as claims | `briefHTML`, `confList` | `conflicts` | present | present | yes |
| 70 | The bigger picture line and what the bill leaves untouched | `briefHTML` | `bigger` | partial | present | yes |
| 71 | A closing note that it takes no side, and buttons to step through or open the full analysis | `briefHTML` | none | partial | present | yes |

## 6. Counts

| | Present | Partial | Missing | Total |
| --- | --- | --- | --- | --- |
| Before | 3 | 27 | 41 | 71 |
| After | 71 | 0 | 0 | 71 |

Of the 71, 24 need data the version 1 pipeline does not yet put in a result, in whole or in part (section 7). Six of those (16, 17, 43, 52, 54 and 55) have their data since November 19, 2026 whenever a reader asks for an amendment on a finding (section 11). They render with the full fixtures and will render for a live result as soon as the pipeline carries the data. Six more (6, 22, 30, 39, 40 and 64) waited until November 18, 2026, when the pipeline began to carry checks applied, the pattern family, what the wording lets someone do, the specifics found by research and the second register. Two more (28 and 56) need a model at reading time, and the app does what the demo does without one (section 8).

## 7. Waiting on the pipeline

Each of these renders whenever the data is present; a version 1 result does not carry it yet. What is needed is for `api/analyse.py` (or the step named) to put the field on the result, and for `measureFromResult` in `app/src/result/vm.ts` to read it.

| Data | Features | Where it would come from |
| --- | --- | --- |
| `cite`, `sourceUrl`, `sponsor`, `status`, `cls.stage` | 2, 4, 9, 66 | `cite` and `sourceUrl` are filled for a measure given as a link or a number, from the result's `source` (the fetcher of M2 step 4, November 18, 2026); pasted text has neither. `sponsor`, `status` and `cls.stage` wait on the measure pages of M2 step 9 |
| `live` (text only) | 23, 45 (warning) | A decision on when to warn; the adapter leaves it off |
| Cue phrase scan | 15, 33 | Not run on a version 1 result. P09 returns `cues` of another kind (procedural facts), which `part_data` does not pass on |
| `tech` (second text) | 38 | P11 writes one text per register (D102) |
| `s` (sources) on findings, stakeholders, map rows, questions | 41, 46, 48 | No step returns sources with links. Conflicts (45) carry them since D121 |
| `two` (two-sided views) | 35, 42, 46 | No step returns them |
| `am` (amendments with operations) | 32 | No step drafts amendments during the analysis. A reader asks for one on a finding afterwards (D108, section 11), which fills 16, 17, 43, 52, 54 and 55 for that finding; drafting notes (32) still wait on `note` |
| `det: external` | 44 | Version 1 marks absences only; nothing marks a finding as outside the text |
| `note` (drafting notes) | 32 | No step marks a finding as a drafting note |
| `bigger.binding`, `bigger.others` | 49, 50 | P09 does not return them |
| `unverified` on findings | 35 | Not on a claim |

### Carried since, and how

Moved out of the table above on November 18, 2026 (roadmap M1 substep 6.8 and the demo parity work):

| Data | Features | Where it comes from now |
| --- | --- | --- |
| `cls.checks` | 22 | `api/analyse.py` `checks_applied`: the steps that ran, the ones that did not and why, and P01's `runs` and `skipped`. P01's judgment is reported, not followed: version 1 runs every step, so a step P01 judged not to apply is listed as having run anyway. `checksText` in `app/src/result/vm.ts` writes the line |
| `fam`, `pat` | 30, 35 | `analyse.families_for`: the family of each pattern or record a shown finding cites, in the order cited, from the pattern library or `records.jsonl` (`durable.index_lookup`). A finding that cites nothing, such as a plain review finding, has none |
| `use` | 39, 64 | P06's `who_gains`, carried on the claim by `analyse.claims_from`. It is P06's own words, by role and never by a real person's name; the writing step does not rewrite it |
| A second register | 6 | D105: the writing step runs once more in the background for the register the reader did not choose (`api/library.py`, a `second_register` job with the database store). The stored result carries `texts` on each finding and `registers`; the plain and professional switch appears once both exist |
| `inq` | 40, 64 | P08, specific inquiry, with server-side web search and web fetch. Each answer is a claim of kind `inquiry_answer` held by the gates to a page read in full and a passage on it word for word (`analyse.inquiries_from`, `analyse.shown_inquiry`). What passes is an item with its sources and dates; what fails, or was unverified or unsourced, is listed in what is still open with the reason. Only critical findings are researched |

## 8. Behaviors that need a model, and what the demo does without one

The public demo has no model, so it decides these by what it can do (decision D91):

- **Test against your own goal** (`testGoal`): the demo shows "Not available on this demonstration site." The app shows the section with a line saying the service does not offer it yet.
- **Re-test with these changes** (`retest`): the demo's button is disabled when there is no model. The app's is disabled too, with a line saying why.
- **Ask about a finding** (`askFinding`): the function is in the demo, but no card renders the box that would call it, so a reader never sees it. The app does not have it either. It is listed here so it is not lost.

## 9. Demo code that is not drawn

- `twoHTML`, `inqHTML` and `amHTML` are defined in `demo/template.html` and no longer called. The app draws the two-sided view in the card (feature 42), the specifics as the card's "Specifics" list (feature 40, which is what the demo card shows), and amendments in the Amendments tab, as the demo does.
- `memoText` builds a memo that no button calls. The app ports it and offers "Copy the memo" on the professional Overview, because the project lead listed it.
- `paneReason`, the reasoning trail of questions, is not on any tab. The app keeps the questions on the Overview, where it already showed them.
- `PL`, `pf` and the `plain` field of a measure are never set, so the plain words always come from the plain copy of the analysis, as in the app.
- The "not run" banner (`notRun`, decision D90) is for a result made without the analysis; the app never shows such a result.

## 10. The rest of the demo: later, in M2

These are the demo's pages outside a measure's views. None is trivial, and each belongs with the M2 library and accounts work, so none is ported here.

| Page | Demo function | What it does |
| --- | --- | --- |
| Home | `homeHTML` | The headline, the five example measures with their counts and links to each reading mode, the library's numbers, and the "coming soon" note |
| Top bar | `render` (picker) | Home, Analyze a measure (marked Soon), Examples, Knowledge base, Take the tour, and the name of the open measure |
| Guided tour | `TOUR`, `tourStart`, `tourGo`, `tourPlace` | Thirteen steps with a spotlight, opening by itself for a first visitor after five seconds unless they act first (decision D87) |
| Knowledge base | `libHTML` | Ten tabs: weakness patterns (searchable, filtered by detection and origin), official standards, method, follow-up questions, two-sided patterns, conflicts of interest, source index, measure types, question types and glossary |
| Method | `libHTML` (method tab), `METHOD`, `NEXT` | The thirteen steps of the method and what is changing next |
| Analyze a measure | `newHTML`, `notLiveHTML`, `analyze`, `waitHTML` | On the public site a "not live yet" page (D91); with a model, the form (link, PDF or Word upload, text, bill or draft, press release), the five passes, the style pass and the waiting screen. The app's own Analyze screen and live screen replace the run itself. The PDF and Word upload is in the app since November 19, 2026 (section 11) |

## 11. Added since: amendments on request, and PDF and Word uploads

Added November 19, 2026 by Claude, at the project lead's request.

**Asking for an amendment** (the server route is D108, roadmap M1 step 7; `api/README.md`, "Asking for an amendment"). The demo had amendments written in advance into its data and drew them with `amHTML` and `paneDraft`. Version 1 drafts none during the analysis; a reader asks for one on a finding of a finished run. The app puts "Ask for an amendment" on every finding card in the full analysis and on the finding under "Show more" in step by step (`app/src/result/measure/AskAmendment.tsx`). The reader may type their own fix, at most 2,000 characters. A drafted amendment is drawn in the demo's amendment box (`.am`) with its text in the analysis's register, where the fix came from (the source's own fix, the reader's, or generated), the fix, the instructions written out, and any fixes passed over with why; a held one shows its reasons; 404, 409, 413 and 503 each get a sentence saying what they mean. A drafted amendment joins its finding's `am` (`withAsked` in `app/src/result/amend.ts`), so the professional Amendments tab lists it with Include, and the new bill and the rewrite use it: its label becomes the new bill's section heading, its text the instruction, where the fix came from the cost line, and each change the server reports (a unit's words before and after) becomes a replace operation on the words that differ, placed only when those words are found once. The app keeps drafted ones in the browser by run id, and for a signed-in reader the server keeps them on the account too (roadmap M2 step 7, `api/saved.py`). There is no control on a library entry: the route reads the run id, and a library page has only the entry id.

**PDF and Word uploads.** The demo's form read a PDF with pdf.js and a Word file with mammoth, each loaded from cdnjs only when such a file was chosen (`readFile`). The app does the same with pinned npm packages, `pdfjs-dist` 4.10.38 and `mammoth` 1.13.0, loaded with a dynamic import so neither is in the main bundle (`app/src/screens/readFile.ts`). It keeps the demo's line by line reading of a PDF and adds blank lines between paragraphs, drops a bill's printed line numbers only when they form a column in the margin (the demo dropped any one or two digit number at the start of a line, which could cut "30 days" from wrapped text), and drops running heads and feet. A PDF with no text layer, a password-locked PDF, an older Word file (.doc) and other kinds of file are refused with a note saying why.
