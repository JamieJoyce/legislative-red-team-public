# Web app

The version 1 web app: TypeScript, React 18 and Vite (decisions D35 and D104 in `docs/decisions.md`). Its first screen is the live analysis screen, built to `docs/spec-live-analysis.md`, which is the contract for everything here. The look comes from the design tokens in `design/` (see `design/README.md`); the app imports `design/tokens.css` and reads the token names, and never edits the tokens.

## What is here

| Path | What it is |
| --- | --- |
| `index.html` | The page. Loads Public Sans and Source Serif 4 from Google Fonts, as the tokens name them |
| `src/main.tsx`, `src/App.tsx` | Start-up, the top bar, and the two routes |
| `src/router.ts` | A small history router: `/analyze`, `/analysis/:id`, `/library` and `/library/:id`, and the reading mode in `?view=step|summary|full` |
| `src/library/` | The example library (D105): the library page, an entry opened straight to its result, the consent control shown at the finish and on later visits, and the note while the second register is being written |
| `src/api/types.ts` | The API's shapes, typed from the spec: the request, the run, every event, the result |
| `src/api/client.ts` | `POST /analyses`, `GET /analyses/{id}`, the event stream through `EventSource`, and `POST /analyses/{id}/findings/{finding_id}/amendments` |
| `src/live/reducer.ts` | `liveReducer(state, event)`: the pure function that turns the stream into screen state |
| `src/live/phase.ts` | What the run is doing now, in words, and whether the strip sweeps or shimmers |
| `src/live/stripLayout.ts` | The strip's geometry: sections by their share of the characters, then the last zone for the whole bill |
| `src/live/StripCanvas.tsx` | The strip on a canvas at the screen's pixel density: hollow ticks, ripples, sweep, shimmer |
| `src/live/LiveScreen.tsx` | The live screen and the finish (spec sections 5 and 6) |
| `src/result/model.ts` | Reads the result defensively: findings, quotes placed in the text, and the parts |
| `src/result/AnalysisTabs.tsx` | The tabs while a run is live, each with its "still working" state: Summary, Problems in the wording, What's missing, Conflicts of interest, Who is affected, Bigger picture, and Amendments in the professional register only |
| `src/result/vm.ts` | The view model every result view draws from, shaped like a demo analysis, and `measureFromResult`, the adapter from a version 1 result |
| `src/result/amend.ts` | Asking for an amendment (D108): reads the server's reply, words its refusals, writes each instruction as an amendment is written, and turns a drafted amendment into the demo's amendment shape so it joins the Amendments tab |
| `src/result/vmText.ts` | Pure functions ported from the demo: placing words in the text, accepted amendments, the new bill and the rewrite, the memo, the phrase scan, the order of the steps, the glossary |
| `src/result/measure/` | The finished analysis, at the demo's level (`docs/demo-parity.md`): the banner with the reading modes and reading levels, the full analysis (text column, tabs, finding cards, amendments), step by step and the one-page summary, and the control to ask for an amendment on a finding (`AskAmendment.tsx`) |
| `src/result/ResultScreen.tsx`, `src/result/views.tsx` | The result screen with its strip of the whole bill, and helpers the live screen shares |
| `src/text/` | The measure's text as paragraphs with their sections, and the pane that shows it |
| `src/screens/` | The Analyze screen and the checks on what it accepts: a link or a bill number, or text, pasted or read from a file (`readFile.ts`: plain text, PDF with pdf.js, Word .docx with mammoth) |
| `src/fixture/` | Development fixtures: the GRANITE Act played as a run, with no server, and finished demo analyses opened in full (`full.ts`, `overlay.ts`, `names.ts`) |
| `src/styles/app.css` | The app's styles, written with the token names |
| `src/**/*.test.ts(x)` | The tests, run by Vitest in jsdom |

## Running it

Node 20 or later. Once per clone:

```
cd app
npm ci
```

| Command | What it does |
| --- | --- |
| `npm run dev` | The development server at http://localhost:5173 |
| `npm run typecheck` | TypeScript in strict mode, with no output files |
| `npm test` | Every test, once |
| `npm run build` | The production build, into `dist/` (git ignores it and `node_modules/`) |

`tools/check.py` runs `typecheck`, `test` and `build` as its web app check (`tools/check_app.py`).

**Seeing the screen with no server.** Run `npm run dev` and open http://localhost:5173/?fixture=granite. A tag in the top bar says it is a fixture. It plays the GRANITE Act as a run of events in about 50 seconds, then the result. The text and every word of the result come from `demo/texts/granite.txt` and `demo/analysis/granite.json`; the timing, which step raised each finding, and the possible problems that are set aside are made up, and the set-aside ones carry no words. `&speed=10` plays it faster, `&register=professional` asks for the professional register, and "Play the fixture again" in the tag starts it over. A reload after it ends opens the result with no animation, as the real rule says. The fixture exists only in the development server: the build leaves it out.

**Seeing every feature of the result.** http://localhost:5173/?fixture=granite-full and http://localhost:5173/?fixture=baaja-full open the finished demo analysis of the GRANITE Act or of S. 5653 straight in the result, with no live animation. They read `demo/analysis/`, `demo/texts/` and both styled overlays in `demo/style/`, laid on as `demo/build.py` lays them (`src/fixture/overlay.ts`), and the pattern library's cue phrases from the built demo page. Both reading levels exist, so the plain language and professional switch shows, and so do the specifics, the two sides, sources, amendments and cue phrases, which a version 1 result does not carry yet. `&view=step`, `&view=summary` or `&view=full` chooses the mode, and `&tab=` and `&step=` the place. These fixtures are development only too.

## How it talks to the API

The address of the API is `VITE_API_BASE`, read when the app is built or the development server starts, and `http://127.0.0.1:8787` when it is not set, which is where `api/web.py` runs (`var/venv/bin/python -m uvicorn web:app --app-dir api --port 8787`). The API allows the development server's origin by default (`LRT_APP_ORIGINS`).

1. **Starting.** The Analyze screen has a field for a link or a bill number and a box for text, and sends `POST /analyses` with exactly one of `{url}` (a congress.gov or govinfo.gov link), `{bill}` (a number such as S. 5653) or `{text}`, with the register. A lone link pasted into the text box is sent as a link. A chosen file is read in the browser and only its text is sent, in the text box first so the reader can check it: plain text as it is, a PDF with pdf.js (`pdfjs-dist`) and a Word file (.docx) with mammoth, as the demo did. Both are pinned npm dependencies loaded with a dynamic import the first time such a file is chosen, so neither is in the main bundle; the PDF worker is a separate file the build emits. A PDF keeps its line breaks, a wider gap between lines becomes a blank line between paragraphs, the printed line numbers of a bill are dropped when they form a column in the margin, and running heads and feet repeated on most pages are dropped. A PDF with no text layer, such as a scan, is refused with a note that says so, as are a password-locked PDF, an older Word file (.doc) and any other kind of file. A link to another site is refused on the page with a note saying why (spec section 3). While the server resolves a link or a number and fetches the official text, the page says "Getting the official text", the first phase of the live screen; a bill the server cannot find or a service that is down comes back as the server's own sentence, shown on the page. The run's first event, `source`, puts a line under the header saying which official text it is, from where and when, with a link to the file, and the finished result carries the same citation and link.
2. **Opening a run.** `/analysis/:id` asks `GET /analyses/{id}`. `running` opens the live screen. `done` opens the result directly, in the reading mode in the address, with no animation: this is the play-once rule (spec section 2). `failed` shows the error and offers no replay.
3. **Watching.** The live screen opens `GET /analyses/{id}/events` with `EventSource`. The server sends every event so far and then each new one, so joining late or reloading gives the same screen as watching from the start, and `liveReducer` skips any event it has already applied. A dropped connection is reconnected by the browser with `Last-Event-ID`. After `done` or `failed` the stream is closed so the browser does not reconnect. If the stream closes for good without either, as with a 410 for a run that ended while the page was away, the screen asks for the run again and shows what it now is.
4. **Finishing.** On `done` the screen asks `GET /analyses/{id}` for the result. Findings' words come only from there: the stream sends possible problems as ids and places, never words. Ticks whose ids are in `cleared` fill with their finding's severity color; those in `set_aside` stay hollow. Choosing a reading mode writes it into the address, so a reload opens that mode.
5. **Asking for an amendment (D108).** On a finished run opened at `/analysis/:id`, every finding card in the full analysis, and the finding under "Show more" in step by step, has "Ask for an amendment". The reader may type their own fix (at most 2,000 characters, counted on the page and refused before sending when over). The app sends `POST /analyses/{id}/findings/{finding_id}/amendments` with `{"fix": ...}` or `{}`, the finding id encoded with `%2F` for its slashes. A drafted amendment is shown in the demo's amendment box with its text, where its fix came from (the source's own fix, the reader's, or generated), the fix itself, its instructions written out, and any fixes passed over with why. A held one is shown with its reasons. A 404, 409, 413 or 503 is shown as a sentence saying what it means. The server stores nothing about an amendment, so drafted ones are kept in this browser's local storage (`lrt-app.asked`), by run id. They also join their finding in the professional Amendments tab, where Include, the new bill and the rewrite work as for any amendment: each change the server reports (the unit's words before and after) is cut to the words that differ and placed in the paragraph that holds them, and a change that cannot be found once is left out of the marked-up text rather than placed by a guess. A library entry has no control, because the server finds the analysis by its run id and a library page has only the entry id; the development fixtures have none either.

## Known gaps, written down rather than guessed

- The stored result carries the measure's `text` and its `section_spans`, so a visitor who comes back after the end reads the findings in the bill's own text. (`sections` in the result is a count.)
- A quote's positions are into its section's own text, which starts after the section's label and heading, so they are not the section's `char_start` plus the offset. The app finds the quoted words inside the section's span, and leaves the place out rather than guessing when they are not there.
- The result views show everything the demo's measure views show whenever the data is present. What a version 1 result does not carry yet (amendments, specifics, two-sided views, sources, the second register and more) is listed in `docs/demo-parity.md` section 7; the Amendments tab says when none were drafted.
- Accepted amendments are kept in this browser's local storage, as on the demo site, and so are the amendments asked for, which the server does not store.
- Amendments cannot be asked for on a library entry: the route reads the run id, and the library hands out entry ids only.
- There is no token for the color of a section under review. The app uses `--status-tag-bg` with a `--status-risk` edge, the nearest tokens to the study's yellow.
