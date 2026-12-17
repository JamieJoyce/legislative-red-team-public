# Legislative Red Team demo: inventory

Scope: /home/claude/lrt, top level plus analysis/, plain/, texts/, style/. The enrich/ and archive/ folders are only noted. Counts below were taken by loading the embedded JSON in legislative-red-team.html (900,237 bytes) and the source files. Line numbers refer to /home/claude/lrt/template.html (1,081 lines) unless stated.

## 0. What has changed since this was written

This inventory was written in the sandbox folder `/home/claude/lrt`, before the demo reached
this repository. Everything it describes is still here, and nothing below has been cut, but
seven things have changed. Read the list first, then the body.

1. **The folder is `demo/` in this repository.** Wherever the body says `/home/claude/lrt`, read
   `demo/`. The public site is written to `public-site/` at the repository root, not to
   `/home/claude/lrt-site`.
2. **There is a fourth measure, the GRANITE Act.** The body counts three. See the addendum at
   the end, and `demo/analysis/granite.json`.
3. **`build.py` was rewritten** on November 13, 2026 into named steps, with the same output. It
   writes the page and `build/demo-app.js`, and takes an output folder
   (`python3 demo/build.py DIR`) so it can build without touching anything tracked. The stray
   absolute scratchpad path the body describes is gone. It runs from any folder.
4. **The style gate now stops the build.** The body says a lint failure is collected but does
   not stop it. It does now: nothing is written and the exit status is 1. The gate also covers
   `make_site.py`, which refuses to write a site the gate rejected.
5. **`make_site.py` takes its data from `build.py`.** It calls `build_data()`, the same function
   that builds the page, instead of re-reading the built page and slicing the embedded JSON back
   out of it. It no longer writes the standalone page: `python3 demo/build.py` does that.
6. **Files the build no longer reads moved to `demo/history/`** on November 13, 2026. That
   includes `patches/`, `plain/`, `plainai/`, the earlier analysis and style versions, and the
   loose scripts and design drafts from the top of `demo/` (`coi2.py`, `coi_build.py`,
   `mkrules.py`, `verify.py`, `views.css`, `views.js`, `newstyle.css`, `over.css`,
   `headings.txt`, `posture.json`, `split.json`). Section 7 below lists them under their old
   paths. `demo/history/README.md` says what each group is. Nothing was edited or deleted.
7. **The page and the site are checked against a fresh build.** `python3 tools/check_site.py`,
   which `python3 tools/check.py` runs, fails if `demo/legislative-red-team.html` or anything in
   `public-site/` differs from what `demo/` produces. Neither is ever edited by hand.
8. **The library has one more pattern, and the method has one more step.** On November 14, 2026
   (decision D25) `research_add.json` gained the pattern `cross-reference-rot`, with its check and
   fix in `gen_c.json`. So the body's counts move by one: 134 researched patterns, 318 before the
   conflict types are added and 332 after. The build now prints `patterns 318 merged 4 pack 1 with
   check 318`. The `METHOD` list in `template.html` gained a step, "Check the absences against the
   law", between the bigger picture and amend and re-test, and `STANDARD` gained the matching rule
   for what counts as a finding. The two Surveillance Accountability Act bigger-picture notes on
   state and local surveillance and on collectors and sellers were rewritten at the same time, and
   the second one's reach moved from untouched to partly.

## 1. Build pipeline

### What runs
There are two entry points.

1. `python3 build.py` produces `legislative-red-team.html`. It also writes a copy of the page's final inline script to an absolute scratchpad path (`.../scratchpad/app.js`), which is a stray debug side effect hard-coded in the last lines of build.py.
2. `python3 make_site.py` produces a separate "clean public repo" in `/home/claude/lrt-site` (that folder already exists). It calls build.py first, then re-splits the embedded JSON into `src/data/*.json`, writes a self-contained `check_style.py` and a second `build.py` into the repo, writes `docs/style-guide.md` and `docs/conflict-of-interest-review.md`, and produces `index.html`.

### Order of operations inside build.py
1. Loads `style/style.json` (STYLE) and, for each of efta, saa, gnd:
   - `analysis/{n}.json` is the professional-register analysis. It is flattened with `style/flatten.py` into a path-to-string map.
   - If `style/{n}.pro.json` and `style/{n}.plain.json` both exist, it runs `style/lint.py {n}` as a gate. A lint failure is appended to a GATE list but does not stop the build; the build only prints "STYLE GATE: pass" or the list.
   - It overlays the `pro` strings onto the analysis and the `plain` strings onto a deep copy (`pla`). Plain-language findings with `aud:"pro"` are dropped.
   - It loads `texts/{n}.json` (the bill text as blocks).
2. Loads `kb.json` (188 patterns) and `rules.json`.
3. Appends 133 patterns from `research_add.json` (`origin:"research"`, `cand:true`). Adds the non-duplicate entries of `research_add.sources` to `rules.src` (61 becomes 111). It replaces `rules.standards` (18) and `rules.conflicts` (9) from research_add and marks the Senate drafting manual `public:false`.
4. Loads `gen_a.json` and `gen_b.json`. Each is keyed by pattern id and holds `status` (general, pack, lists, merge), `merge_into`, `name`, `plain`, `check`, `fix`, `cues`, `ex_ai`, `ex_other`. They overwrite the kb pattern fields, and merge entries fold one pattern's headings into another and delete it (4 merged). `split.json` is only the id lists for which of the three gen files covers which patterns; it is not read by build.py.
5. Loads `gen_c.json` (`kb` for 74 ids and `research` for 133 ids). It overwrites name, plain, check, fix, cues and ex_ai for kb patterns, and sets check and fix for research patterns.
6. Loads `style/kb1.out.json`, `kb2.out.json`, `kb3.out.json` (style-rewritten text keyed `pat.<id>.<field>` or `rules.<path>`) and overwrites matching strings in kb and rules.
7. Loads `coi.json` and appends its 14 conflict types to the kb as patterns with `family:"conflict"`, `origin:"conflict"` (kb is now 331 patterns).
8. Serializes `{measures, kb, rules, style, coi}` to JSON, escapes `</`, and substitutes it for the token `__DATA__` in `template.html`.

### Reproducibility
- Test run: I copied the pipeline files (not enrich/ or archive/) to `/tmp/claude-0/-home-claude/ea124806-66f2-5cb0-b738-1e996bb913e4/scratchpad/lrtcopy` and ran `python3 build.py` there. Output: `patterns 317 merged 4 pack 1 with check 317`, `STYLE GATE: pass`, `900223 0 0`. The resulting HTML is byte-identical (`cmp`) to the existing `legislative-red-team.html`. So the data-to-HTML step is reproducible from the files present.
- `make_site.py` also ran cleanly in the copy, with its output path redirected to the scratchpad. Lint output: efta 453 lines at reading grade 7.5, gnd 268 lines at grade 6.8, saa 502 lines at grade 7.2, 0 issues, "Wrote index.html (3 measures, 331 patterns)".
- Not reproducible: `template.html` is the result of 15 in-place patch scripts applied to an original that is not in the folder. The patches are not idempotent and cannot be re-run. I tried patch5.py and patch15.py in the copy, and both fail with AssertionError because the strings they replace are already gone. The same is true of the analysis/*.json files (patch1, 4, 8, 9 rewrite them in place). The source of truth is therefore the current state of template.html and analysis/*.json, not the scripts.
- `views.js`, `views.css`, `newstyle.css` and `over.css` are not read by build.py or make_site.py and are not referenced in template.html. Their content (for example the `walkSteps` and `modeSwitch` functions of views.js) was folded into template.html by patch2 (reads over.css) and patch7 (step-by-step and brief views), so they are historical fragments. views.js (15,247 bytes) is older than the in-template version: it defaults `S.mode` to "dash", while template.html (line 790 area) defaults to "walk".
- Output detail: the page includes Google Fonts (Public Sans, Source Serif 4) from fonts.googleapis.com. PDF.js and mammoth are loaded lazily from cdnjs.cloudflare.com only when a PDF or Word file is uploaded.

### Input files and what each contributes
| File | Contribution |
|---|---|
| template.html | Entire front end: CSS (lines 4-428), the `<script id="data">__DATA__</script>` slot (line 439) and about 640 lines of vanilla JS (440-1081). |
| analysis/{efta,saa,gnd}.json | Hand-built professional-register analysis of each bill (findings, promises, questions, stakeholders, conflicts, bigger picture, amendments). |
| plain/{n}.json | Earlier plain-language layer (banner, bigger_lead, promises, findings). Raw material for the style rewrite; build.py does not read it. |
| style/{n}.pro.json, {n}.plain.json | The final path-keyed rewrites, one per measure and register, produced by sub-agents following style/BRIEF.md. They are overlaid onto the analysis. |
| style/{n}.flat.json, kb*.flat.json | Flattened source strings handed to the rewriters. build.py only rewrites {n}.flat.json when the .pro.json does not exist. |
| style/kb{1,2,3}.out.json | Styled rewrites of kb and rules text. |
| style/style.json | The writing style guide and lint thresholds. Embedded as `D.style` and also injected into model prompts. |
| texts/{n}.json | The bill text split into blocks (`id`, `indent`, `kind`, `text`). Embedded as `measures.{n}.text`. |
| kb.json | Base 188 weakness patterns. |
| research_add.json | 133 research-derived patterns, 50 sources, 18 drafting standards, 9 conflicts between standards. |
| gen_a/b/c.json | Rewritten or merged pattern fields (check, fix, cues, examples) for kb and research patterns. |
| rules.json | Follow-up inquiry questions (`inq`, 19 families), reference sources (`src`), candidate patterns (`cand`), two-sided mechanisms (`mech`, 15), and `posture` (pattern id to mechanism). |
| posture.json | Source for `rules.posture`, merged into rules.json by patch3. |
| coi.json | Conflict-of-interest method and 14 types. |
| headings.txt | List of 226 heading lines ("G:" and similar prefixes) from the original source pattern lists; used by verify.py. |

### What the patch scripts do (one line each)
- patch1.py: Adds sourced anchors, plain text, uses and links to selected findings in efta and saa and a new gnd update, with source links (CBS and others).
- patch2.py: Restyles template.html to a formal look (Public Sans plus Source Serif 4 fonts) and inlines over.css.
- patch3.py: Adds the `MECH` two-sided mechanism table and posture to rules.json and updates the findings and live prompt.
- patch4.py: Adds the stakeholder roster and institution entries with sources to all three analyses and patches the live prompts in the template.
- patch5.py: Renames internal jargon in the Method/Library text of template.html (for example "inquiry rule" to follow-up question set).
- patch6.py: Adds plain-language variants for headings such as "What the bill leaves out" in the template.
- patch7.py: Adds the step-by-step ("walk") and one-page summary ("brief") views and CSS to the template.
- patch8.py: Rewrites finding titles in plain and professional variants as full sentences and extends plain/check.py.
- patch9.py: Rewrites professional-register titles as sentence-form with section cites and patches the template.
- patch10.py: Introduces the `mk()` measure object with separate professional and plain copies and the style pass for live analysis.
- patch11.py: Adds conflict-of-interest families, the `COI` data, the "Who is in charge" and Conflicts tabs, and the build.py hook for coi.json.
- patch12.py: Restricts the two-sided block to documented positions only, replaces the roles pane with a conflicts pane, and edits style.json.
- patch13.py: Rebuilds the finding card ("one job only"), the Amendments tab, stakeholder view, and adds the upload form's "what is this text" selector.
- patch14.py: Adds the Home page, the example picker, and the guided tour overlay.
- patch15.py: Adds the waiting screen to the Analyze view and updates the "six steps" copy.

Other scripts: `mkrules.py` writes the `INQ` follow-up table into rules.json; `coi_build.py` and `coi2.py` build and extend coi.json and the conflicts entries inside the analyses (coi2 also edits flatten.py and lint.py); `verify.py` is a sanity checker for kb.json; `style/flatten.py` and `style/lint.py` implement the flatten and style lint; `plain/check.py` validates a plain layer against its analysis.

## 2. Data model of the embedded JSON

Top-level keys of `<script id="data">`: `measures` (3), `kb` (1 key: `patterns`, 331), `rules` (5 keys: inq, src, cand, mech, posture, plus standards and conflicts added by build.py, so 7), `style` (6), `coi` (7).

### measures.{efta|saa|gnd}
Each has `text`, `analysis` (professional register) and `pla` (plain-language copy of the whole analysis, with `aud:"pro"` findings removed). The browser exposes whichever copy matches the reading level through a getter.

- `text`: `{blocks:[{id,indent,kind("heading"|"text"),text}]}`. Counts: efta 33 blocks, saa 63, gnd 102. Example: `{"id":"b6","indent":1,"kind":"text","text":"(a) In General.--Not later than 30 days after the date of enactment of this Act, the Attorney General shall, subject to subsection (b), make publicly..."}`.
- `analysis` keys: `id, short, cite, sponsor, status, sourceUrl, cls, purpose, promises, questions, findings, bigger, stake, conflicts, conf_note`. Numbers: efta 16 findings, 5 promises, 10 questions, 12 stake entries, 4 conflicts; saa 21 findings, 7 promises, 11 questions, 15 stake, 2 conflicts; gnd 12 findings, 6 promises, 8 questions, 13 stake, 0 conflicts.
  - Header example: `short:"Epstein Files Transparency Act"`, `cite:"H.R. 4405, Public Law 119-38"`, `sponsor:"Rep. Ro Khanna, with Rep. Thomas Massie"`, `status:"Enacted November 19, 2025"`.
  - `cls`: `{vehicle, function, stage, force("binding"|"binding-if-enacted"|"none"|"internal"), banner, checks}`. efta is `binding`, saa `binding-if-enacted`, gnd `none` (a simple resolution).
  - `purpose`: `{stated:[{t,w}], marketed:[{t,l,u}], ladder:{mechanism,outcome,aim}}`.
  - `promises[]`: `{p, src, v("delivered"|"paper"|"partly"|"absent"|"contradicted"), prov, why, f:[finding ids]}`. efta verdicts: partly 2, paper 3. saa: partly 5, absent 1, paper 1. gnd: paper 1, absent 4, partly 1.
  - `questions[]`: `{ty, q, a}`. Types include Language, Purpose, and others from the QTYPES list at line 452.
  - `bigger`: `{issue, lead, map:[{part, reach("reached"|"partly"|"untouched"|"named"), note}], others}`.
  - `stake[]`: `{id, role, g("Subject"|"Politics"|"Law"), want, s:[{l,u}]}`. 5 of 12 (efta), 10 of 15 (saa) and 9 of 13 (gnd) have no sources.
  - `conflicts[]`: `{who, level("person"|"office"|"body"), claim, detail, s:[{l,u}], f:[finding ids]}`. Example: Todd Blanche, "Attorney General since April 2026", with a claim that he is President Trump's former personal lawyer and a detail paragraph citing The Week and Star Tribune.
  - `conf_note`: one-sentence summary string.

### Finding structure (efta E1 as the example)
| Field | Meaning | Example |
|---|---|---|
| `id` | Finding id | `"E1"` |
| `kind` | defect, risk, tradeoff, notice | `"risk"` |
| `sev` | critical, significant, minor | `"critical"` |
| `conf` | high or medium (or low for downgraded live findings) | `"high"` |
| `fam` | Taxonomy family (19 families, see FAM line 446) | `"obligation"` |
| `pat` | Free-text pattern label (not a kb id) | `"Shall versus may"` |
| `det` | How it is detected: word, structure, absence, external | `"word"` |
| `a` | Anchor in the text: `{q: exact quote, ctx: context}` (absent for absence and external findings) | `{"q":"may","ctx":"The Attorney general may withhold or redact"}` |
| `where` | For absence findings, where it would belong | `"After section 3"` |
| `title` | One-sentence headline | "Section 2(c)(1) ... permits, but does not require, the Attorney General to redact victims' identifying information..." |
| `plain`, `tech`, `use` | Plain explanation, legal reasoning, "what the wording lets someone do" | |
| `s` | Sources `[{l,u}]` (7 of 16 efta, 12 of 21 saa, 8 of 12 gnd findings have none) | DOJ letter in S.D.N.Y. (CourtListener) |
| `am` | Amendments `[{id,label,instr,ops:[{t:"replace"|"insert"|"append", q|before|after, ctx, w}], cost}]` | E1a "Minimal fix: change 'may' to 'shall'" with a replace op; E1b inserts a mandatory-redaction paragraph |
| `two` | Two-sided block `{m: mechanism key, keep:[], close:[], dec: deciding question, views:[{r: stake id, pos: keep|close|depends, why, s:[]}]}`. efta 4 findings and 7 views, saa 3 and 5, gnd 2 and 4. | `m:"discretion"` |
| `inq` | Follow-up inquiry `{q, items:[{h,d,s}], open}`. efta 4, saa 3, gnd 1. | The question about what happened to survivors' information |
| `aud` | `"pro"` marks professional-only findings (efta 4, saa 4, gnd 1) | |
| `note` | true for a defect shown as a drafting note | efta E15 |
| `conf` references from conflicts use `f:[ids]` | | |

Findings mix by kind: efta risk 12, defect 3, tradeoff 1; saa risk 14, tradeoff 3, defect 2, notice 2; gnd notice 11, tradeoff 1 (the Green New Deal is a non-binding resolution so loophole checks are turned into notices). Total amendments: efta 13, saa 18, gnd 0.

The `pat` labels of findings do not link to kb ids. Only 1 of 16 efta, 1 of 21 saa and 0 of 12 gnd `pat` values equal a kb pattern name.

### kb.patterns (331)
Fields: `id, name, family, detect, origin, headings, plain, cues, fix, check` on all; `ex_ai` (128), `ex_other` (123), `src/url/verified` (147), `cand` (133, the research patterns).
- By family: definitions 32, enforcement 28, timing 27, mechanics 23, process 22, interaction 21, money 20, delegation 18, design 16, constitutional 16, information 16, response 15, conflict 14, evidence 13, actors 13, exceptions 12, symbolic 11, market 9, obligation 5.
- By detect: word 126, structure 99, absence 46, external 41, process 19.
- By origin: lists 183, research 133, conflict 14, pack-ai 1.
- 171 patterns have non-empty `cues` (keywords for text scanning).
- Example: `{"id":"shall-may-ambiguity","family":"obligation","detect":"word","cues":["may","shall","may, in its discretion","as appropriate"],"check":"Find every use of 'may'. For each one, ask whether the stated purpose depends on that act being done..."}`.

### rules
- `inq` (19 families): per family `[question, what to look for, where to look]`, used for the specific-inquiry step.
- `src` (111): `{n,k(kind),u,y(why),fam,st("used"|"listed"|"found")}`. Kinds: Drafting standards 22, Oversight bodies 20, Policy institutes 18, Journals 15, Investigative journalism 9, Courts 7, Landmark studies 7, Data 7, Books 3, Practitioner alerts 3. Status: used 46, listed 46, found 19.
- `cand` (13): `[name, description, source]` triples of unverified candidate patterns.
- `mech` (15): two-sided mechanisms, each `[name, benefit, risk, deciding question]` (open_term, discretion, feasibility, exception, threshold, timing, delegation, remedy_limit, narrow_scope, preempt, confidentiality, symbolic, funding_flex, measurement, insider_role).
- `posture` (188 ids): pattern id to a mechanism key or `"none"` (none 51, narrow_scope 18, timing 14, delegation 13, remedy_limit 13, open_term 12, and others).
- `standards` (18): `{n,who,u,says,public}`, official drafting manuals and what they say.
- `conflicts` (9): `{pattern,topic,says,but,src,url}`, places where two drafting standards disagree.

### coi (conflict of interest)
Keys: `intro, jobs (11), ties (6), levels (3: People first, Offices, institutions), guards (10), neutral, types (14)`. Type fields: `id,name,plain,check,guard,ex,src,src2`. Type ids: self-review, self-disclosure, appointment, prior-tie, personal-money, body-money, dual-mandate, regulated-control, paid-by-examined, advisor-competitor, self-exemption, info-control, sole-enforcer, revolving-door.

### style
Keys: `test` (the "stranger test"), `all` (14 rules), `plain` (10), `pro` (6), `examples` (6 bad, plain, pro triples), `lint` (`plain` title 8-20 words, sentence 22, grade max 9.5 and average 7.5; `pro` title 10-30, sentence 45; banned idioms; vague words; plain jargon list).

### Posture, step-by-step, one-page summary, amendments
- Posture: only the id-to-mechanism map in `rules.posture`. The UI uses it to show a chip on library patterns and to look up `MECH`.
- Step-by-step: there is no stored step data. `walkSteps(m)` (line 752) orders the findings by severity (or by position in the text) at runtime. `walkText`, `walkCard` and `walkGo` (754-814) render each step.
- One-page summary: no stored data. `briefHTML(m)` (line 815) builds it from the analysis (banner, promises, top findings, conflicts).
- Amendments: stored per finding in `am[]` with machine-readable `ops`; the Amendments tab (`paneDraft`, ~line 638) lets the user accept them, then `buildHard`, `billText` and `hardText` apply the ops to the text to give a marked-up rewrite or a "new bill" text. Acceptances persist in localStorage (`lrt.acc`).

## 3. Hand-authored versus computed

### Demo bills (all pre-generated)
- `saa` (the Massie/Boebert measure): the Surveillance Accountability Act, `binding-if-enacted`. Sponsor string: "Rep. Thomas Massie, with Rep. Lauren Boebert". 21 findings.
- `efta`: the Epstein Files Transparency Act, H.R. 4405, Public Law 119-38. 16 findings.
- `gnd`: the Green New Deal resolution, `none`. 12 findings, all notices apart from one trade-off.
- There are no other bills. The Home view says "Three measures that have already been analyzed."
- Every title, explanation, quote anchor, amendment, source link, stakeholder position, conflict claim and promise verdict for these three is static text in analysis/*.json plus the style overlays. Nothing is recomputed from the bill text in the browser. The anchors are matched to the text at render time by `locate()` (exact string search) to place highlights.
- Pre-generated content was produced by sub-agents (style/BRIEF.md, BRIEF7.md, BRIEF_KB.md describe the briefs) and by hand patches (patch1, 4, 8, 9, 12, coi_build, coi2). I cannot tell from the files which strings a human reviewed.

### Computed in the browser, with no model
- Rendering, tabs, filters, search of the pattern library, tour, wait screen, step navigation, brief, amendment selection and text application, copy buttons, localStorage state (level, mode, accepted amendments, marks, tour-seen).
- For an uploaded text without model access: `toBlocks` (paragraph and section segmentation, line 925), `offlineClassify` (regex classification into bill, resolution, sense-of, amendatory; line 934), `cueScan` (line 941: finds keyword cues from `kb` word patterns in the text and marks them as dotted "candidate" highlights; only single words in the whitelist `CUE1` (may, practicable, feasible, appropriate, reasonable, substantially, notwithstanding) and multi-word cues are scanned, capped at 400 hits).

### Upload and URL input: what they do
- File upload (`#n-file`, line 712, `readFile` line 921): reads PDF (pdf.js from cdnjs), DOCX (mammoth from cdnjs) or text/HTML into the textarea. Client-side only.
- URL input (`#n-url`, line 711): never fetched. The page states "This page cannot retrieve pages from other sites. A link is used to identify the type of measure; the text still needs to be pasted or uploaded." (line 711). `classifyUrl` (line 918) only pattern-matches the URL string for "house-bill", "hres", and similar to label the measure type. The URL is saved as `cite` and `sourceUrl` on the result. There is no Congress.gov code, API key handling or fetch() call anywhere (grep for `fetch(`, `XMLHttpRequest` finds nothing).

### Does any code analyze a new bill or call a model?
Yes, but only through a host-provided capability. Lines 473-474:
```
var sample=null;
if(window.claude&&window.claude.use){window.claude.use("sample").then(function(s){sample=s;render()})...}
```
When the page runs inside Claude as an artifact and the viewer grants the "sample" capability, `analyze()` (line 947) runs a five-pass pipeline using `sample.json(prompt, {modelTier})`:
1. Pass 1 (complex tier): classification, purpose, promises, 8-12 questions, stakeholders (by function, not named people), conflicts, "bigger picture".
2. Pass 2 (complex): findings with exact quotes, amendments with machine ops, two-sided blocks, using `kbDigest()` (all non-process, non-external patterns grouped by family with their check text), `MECH` and COI guards in the prompt.
3. Pass 3 (default tier): skeptic review returning confirm, downgrade or drop per finding.
4. Pass 4 (complex): specific inquiry on up to 6 critical findings using `INQ`.
5. Style pass (`stylePass`, line 1029): rewrites every string twice (professional, then plain) against `style.json`, runs a JS port of the lint (`sLint`, line 1016) and asks for one correction round.
Post-processing in JS discards findings whose quote is not found in the text (`findBlock`), drops skeptic "drop" verdicts, demotes severity on "downgrade", and requires each risk to have a `use` line. Results are stored in `S.live`. Also `askFinding` (ask a question about a finding), `testGoal` (test the text against a reader's own goal) and `retest` (re-test amended text) each make one `sample()` call. If `sample` is unavailable the Ask, Test and Retest controls are disabled, and `retest` falls back to concatenating the accepted amendments' cost lines.

I did not run this pipeline (no browser or model capability here), so its output quality is untested.

Outside Claude (opened as a plain file or on a static host) none of the model features work. The page says so: "This demonstration site cannot run a full analysis of a new measure. It will classify the measure and mark phrases that match known patterns, labeled as unreviewed." (line 721).

## 4. Front end

Vanilla JS in one file, no framework, no build tooling beyond string substitution. `render()` (line 840) rebuilds the DOM from a global state object `S` (line 470) with delegated click and input handlers (~line 864-902). Sizes: template.html 161,668 bytes; CSS about 425 lines inline; data 738 KB of the 900 KB output; views.js 15,247 bytes and views.css 6,376 bytes (orphans); newstyle.css 11,572 and over.css 5,432 (already inlined).

Views and components:
- Home (`homeHTML`, line 1040): hero, "What you get" tiles (Step by step, One-page summary, Full analysis, Amendments), "Explore an example" cards for the 3 bills plus the user's live upload.
- Measure view with the reading-level switch (Plain language vs Professional), implemented as the `analysis` getter swapping `pro` and `pla`; plain mode drops `aud:"pro"` findings and shows plainer labels (SEVP, KINDP, VERP at lines 545-547).
- Three reading modes (`MODES`, line 739): Step by step (walk, one finding at a time with arrows, dots and "scroll to the words"), One-page summary (brief), and Full analysis (dash: text column plus tabbed panel).
- Dashboard tabs (`TABS`, line 664): Overview, In the text (findings), Missing and outside, Conflicts of interest, Who is affected, The bigger picture, Amendments (pro only).
- Document column with highlighted anchors (`textHTML`, `locate`, `mark.hl`), a marked-up "hard" view of accepted amendments, mobile text/panel toggle.
- Finding cards (`cardHTML`, line 569) with severity and kind tags, two-sided "keep or change" blocks (`twoHTML`), follow-up inquiry blocks (`inqHTML`), amendment toggles (`amHTML`), and an "ask about this finding" box.
- Library view (`libHTML`, line 672): tabs Weakness patterns (331, searchable, filterable by origin), Official standards, Method, Follow-up questions, plus the rules and sources tables.
- Analyze a measure (`newHTML`, line 709): URL field, file upload, text box, "bill vs draft" selector, press release box, run and stop buttons.
- Wait screen (`waitHTML`, line 725): animated paper SVG, six step list (WSTEPS), time-left estimate based on block count (`waitStart`), stop button.
- Guided tour (`TOUR`, line 1046; `tourStart` etc. 1060-1075): 13 steps with spotlight overlay, shown on first visit.
- Copy-to-clipboard memo (`memoText`, line 629) and bill text output.
- Accessibility touches: aria-pressed segmented controls, aria-expanded cards, prefers-reduced-motion check.

## 5. The analysis workflow as encoded

### Stages stated in the Method tab (`METHOD`, line 453)
Ingest (text into addressable blocks), Classify (vehicle, function, stage, force; this decides which checks run), Promise audit, Self-questioning (question types in `QTYPES`), Loophole scan against the pattern library, Skeptic pass, Specific inquiry, Conflict-of-interest review, Amendments, Plain-language rewrite. Method text is displayed from the template and mirrored in the live prompts.

### How the data files are applied
- kb.json (patterns): shown in the Library, and in live mode `kbDigest()` pastes every pattern name and `check` into the pass-2 prompt "as a vocabulary and coverage check"; `cueScan` uses `cues` offline to mark candidate phrases. `detect` values (word, structure, absence, external, process) determine how a finding is anchored. `pack-ai` patterns are included only if the text is about AI (`packDigest`).
- rules.json: `inq` is looked up by finding family in pass 4; `mech` entries (name plus deciding question) are pasted into pass 2 to decide risk versus tradeoff; `posture` maps patterns to mechanisms (display chip); `src`, `standards`, `conflicts` and `cand` are display-only reference tables.
- coi.json: types and guards are pasted into the pass-1 and pass-2 prompts; the Conflicts tab displays it.
- style.json: pasted into every model prompt via `guideText` and enforced by the JS lint after generation.
- For the three demo bills, none of these files is applied at runtime. Their effect is baked into the pre-written analyses.

### Method and prompt documents in the folder
- /home/claude/lrt/style/BRIEF.md: rewrite brief for sub-agents to restyle one measure's analysis (professional and plain files, facts frozen, no em dashes).
- /home/claude/lrt/style/BRIEF7.md: later brief with the stricter sentence and title rules.
- /home/claude/lrt/style/BRIEF_KB.md: brief for restyling kb and rules text.
- /home/claude/lrt/style/blind.txt: tab-separated path and text lines (pro and plain) for blind style checks; only sampled.
- /home/claude/lrt/headings.txt: the 226 source heading lines the first pattern list came from.
- /home/claude/lrt/enrich/SPEC.md: extraction spec for enriching the index from federal source documents (federal only, exact quotes, per-record fields).
- /home/claude/lrt/enrich/FIX.md and VERIFY.md and VF.md: correction and independent line-by-line verification specs.
- /home/claude/lrt/enrich/index/README.md: describes a "source-verified index of checks" (records.jsonl plus schema).
- The live prompts themselves are in template.html, lines 947-1039, the best written statement of the method.

## 6. Gaps between the demo and a real tool

1. No analysis engine ships with the page. The only analyzer is the `window.claude.use("sample")` hook (template.html 473-474). Outside the Claude host `sample` is null and a new bill gets only regex classification plus keyword cue marking (lines 934-941, 948-952). That fallback sets promises, findings, stakeholders and conflicts to empty and inserts the placeholder question "Full self-questioning was not run." (line 952).
2. The URL box does nothing but label the measure type (lines 711, 897, 918). No Congress.gov, GovInfo or API integration exists, so a user must paste or upload text.
3. The three demo analyses are static and hand-curated. Nothing connects them to kb.json or rules.json at runtime. Finding `pat` is free text, matching a kb pattern name in only 2 of 49 findings. The claim that "the tool ran every family of checks" (cls.checks in efta) is narrative, not backed by a computed coverage table.
4. Sources are partial. 27 of 49 findings have no `s` links, and 24 of 40 stakeholder entries have none, even though the UI copy says each tie has a source and the tour says stakeholder views have a link. Generated live results always get `s: []` and `unverified` flags for any outside fact (lines 960-1000).
5. The gnd (Green New Deal) analysis has 0 amendments, and the Amendments tab says "No amendments have been drafted for this measure." For a no-force resolution the tab says there is no text to amend.
6. Time-sensitive claims are hard-coded: efta conflicts name officials with dates ("Attorney General since April 2026", Senate vote "50 to 49, in August 2026"). `status` strings are static. There is no refresh mechanism.
7. Wait-screen timing is a heuristic (300 + 4 s per block, capped at 1200 s), not measured. The copy says "six steps" while the pass labels read "Pass N of 5" plus two style passes (line 944 and WSTEPS, line 722).
8. Cap on input: the text is cut to 1,200 blocks, and to 500 blocks if the raw text is over 180,000 characters (line 949-950). The style pass sends only the first 60,000 characters of the measure (line 1029).
9. Anchoring relies on exact string matches (`locate`, `findBlock`). Any later edit to a bill text file breaks highlights for that finding without a build error, since build.py performs no anchor validation.
10. The build has no automated test that every finding anchor resolves in texts/{n}.json, and the style lint gate is advisory: a failure only prints (build.py `GATE` list) and the build still writes the page.
11. The build is brittle: `template.html` cannot be regenerated, the patch scripts are one-shot, build.py has hard-coded absolute paths (scratchpad app.js write, `/home/claude/lrt/` in lint.py and check.py), and `kb` merging order matters (gen_a, gen_b, then gen_c, then style outputs).
12. Duplicated or dead files: views.js, views.css, newstyle.css, over.css, coi2.py and coi_build.py edits are already baked in, and style/kb.flat.json plus the three kb*.flat.json are intermediates. `style/__pycache__` is present.
13. The enrich/ index (records.jsonl, final/, work/) is not connected to kb.json or the page.
14. The knowledge base contains 133 "candidate" research patterns (`cand:true`) and 13 `rules.cand` entries that are flagged unverified in the UI but are still fed into live prompts via `kbDigest` (only `process`, `external` and `pack-ai` are excluded).
15. Model dependence and privacy: in live mode the full bill text and optional press release go to the model host, and the page loads fonts from Google and, for PDF and DOCX uploads, libraries from cdnjs. There is no offline PDF or DOCX parsing.
16. I did not verify the factual accuracy of any finding, source link or conflict claim; the build only checks style, not truth. Several claims are about living people and time-sensitive events.

## 7. File inventory

### /home/claude/lrt top level
| File | Size (bytes) | Description |
|---|---|---|
| legislative-red-team.html | 900,237 | Built single-file demo page with embedded data. |
| template.html | 161,668 | Source of the page: CSS, JS and the `__DATA__` slot (patched 15 times). |
| views.js | 15,247 | Old standalone copy of the walk and brief views (already folded into the template). |
| views.css | 6,376 | Old CSS for the walk and brief views. |
| newstyle.css | 11,572 | Old "reading desk on deep blue" CSS, superseded. |
| over.css | 5,432 | Formal-pass CSS overrides, inlined by patch2. |
| build.py | 5,119 | Builds legislative-red-team.html from template and data files. |
| make_site.py | 6,299 | Builds the clean public repo in /home/claude/lrt-site. |
| verify.py | 1,640 | Sanity checks for kb.json. |
| mkrules.py | 18,319 | Writes the follow-up inquiry (INQ) table into rules.json. |
| coi_build.py | 48,330 | Builds coi.json and the conflicts entries in the analyses. |
| coi2.py | 18,083 | Extends coi data, adds extra conflicts, edits flatten.py and lint.py. |
| patch1.py | 16,951 | One-shot edit of efta and saa and gnd analyses (anchors, sources). |
| patch2.py | 5,281 | Formal restyle of the template, inlines over.css. |
| patch3.py | 20,549 | Adds mech and posture to rules.json and two-sided analysis text. |
| patch4.py | 22,915 | Adds stakeholder rosters and sources to all analyses. |
| patch5.py | 11,309 | Renames jargon in template Method text. |
| patch6.py | 7,913 | Plain-language labels in the template. |
| patch7.py | 13,504 | Adds walk and brief views to the template. |
| patch8.py | 10,897 | Sentence-form finding titles (plain and pro) and checker update. |
| patch9.py | 10,370 | Professional titles with cites and template edits. |
| patch10.py | 11,130 | `mk()` measure object, plain/pro getter, live style pass. |
| patch11.py | 10,223 | Conflict-of-interest tabs, data and build hook. |
| patch12.py | 11,670 | Documented-positions-only two-sided block, conflicts pane. |
| patch13.py | 10,564 | Card, amendments tab, stakeholders, upload selector rework. |
| patch14.py | 11,586 | Home page, example picker and tour. |
| patch15.py | 6,416 | Wait screen in the Analyze view. |
| kb.json | 105,505 | Base 188 weakness patterns. |
| research_add.json | 87,800 | 133 research patterns, 50 sources, 18 standards, 9 conflicts. |
| gen_a.json | 52,834 | Rewritten or merged pattern fields, 57 ids. |
| gen_b.json | 51,911 | Same, 57 ids. |
| gen_c.json | 89,263 | Same, 74 kb ids and 133 research ids. |
| split.json | 4,620 | Which pattern ids belong to gen_a, gen_b, gen_c (unused by build). |
| rules.json | 37,209 | inq, src, cand, mech, posture. |
| posture.json | 6,930 | Pattern id to mechanism map (merged into rules.json by patch3). |
| coi.json | 14,327 | Conflict-of-interest method and 14 types. |
| headings.txt | 8,845 | Source heading list for the first pattern set. |
| DEMO-INVENTORY.md | this file | This report. |
| enrich/ | dir | Separate pipeline that extracts source-verified check records from federal documents (SPEC.md, VERIFY.md, FIX.md, pilot_records.jsonl 1.8 MB, queue.json, tasks/, work/, final/, records/, index/); not used by the demo build. |
| archive/ | dir | Contains unsourced_two.json (25,075 bytes): two-sided "keep or close" entries (keys like efta.E1) that were removed for lacking sources. |

### analysis/
| File | Size | Description |
|---|---|---|
| efta.json | 68,126 | Professional analysis of the Epstein Files Transparency Act (16 findings). |
| saa.json | 76,617 | Analysis of the Surveillance Accountability Act (21 findings). |
| gnd.json | 29,072 | Analysis of the Green New Deal resolution (12 findings). |

### plain/
| File | Size | Description |
|---|---|---|
| efta.json | 17,889 | Earlier plain-language layer (banner, bigger_lead, promises, findings). |
| saa.json | 20,796 | Same for saa. |
| gnd.json | 9,080 | Same for gnd. |
| check.py | 4,910 | Validates a plain layer against its analysis (jargon list, structure). |

### texts/
| File | Size | Description |
|---|---|---|
| efta.txt | 5,136 | Official text, `indent|kind|text` lines (33 lines). |
| efta.json | 6,833 | Same as blocks (33). |
| saa.txt | 7,980 | Surveillance bill text. |
| saa.json | 11,223 | Blocks (63). |
| gnd.txt | 14,058 | Green New Deal resolution text. |
| gnd.json | 19,286 | Blocks (102). |

### style/
| File | Size | Description |
|---|---|---|
| style.json | 9,507 | The writing style guide and lint thresholds. |
| BRIEF.md | 5,315 | Rewrite brief for sub-agents. |
| BRIEF7.md | 3,417 | Later, stricter brief. |
| BRIEF_KB.md | 1,780 | Brief for kb and rules text. |
| blind.txt | 32,516 | Blind-test material for style rewrites. |
| flatten.py | 1,929 | Flattens an analysis into path-to-string. |
| lint.py | 5,545 | Style linter (word limits, idioms, reading grade). |
| efta.flat.json | 37,999 | Flattened professional strings (source for rewrites). |
| efta.pro.json | 49,125 | Final professional rewrite, overlaid by build.py. |
| efta.plain.json | 48,955 | Final plain-language rewrite. |
| saa.flat.json | 43,309 | Flattened strings. |
| saa.pro.json | 54,032 | Professional rewrite. |
| saa.plain.json | 55,236 | Plain rewrite. |
| gnd.flat.json | 16,791 | Flattened strings. |
| gnd.pro.json | 22,442 | Professional rewrite. |
| gnd.plain.json | 24,446 | Plain rewrite. |
| kb.flat.json | 219,728 | Flattened kb text for rewrite. |
| kb1.flat.json / kb2.flat.json / kb3.flat.json | 79,761 / 76,608 / 63,363 | Three shards of kb.flat.json. |
| kb1.out.json / kb2.out.json / kb3.out.json | 83,193 / 79,347 / 69,109 | Styled rewrites applied by build.py. |
| __pycache__/ | dir | Python bytecode. |

## Addendum, November 12, 2026: fourth example, the GRANITE Act

A fourth measure, H.R. 10174 (GRANITE Act, 119th Congress), was added under the ID `granite`.

- Analysis source: `analysis/granite_src.py`, run from the `demo/` folder, writes `analysis/granite.json`. It is version 2. Version 1 (11 findings) is kept as `analysis/granite_src_v1.py` and `analysis/granite_v1.json`, and its styled text as `style/granite_v1.*.json`. Version 2 has 6 findings after review: 4 version 1 findings were cut and 6 were reframed. The labels and reasons are in `evaluation-set/cases/granite-hr10174/labels.json`.
- Bill text: `texts/granite.json` and `texts/granite.txt`.
- Styled text: `style/granite.pro.json` and `style/granite.plain.json`, which pass `style/lint.py granite`.
- `build.py` now builds four measures. `template.html` changes: the home page says "Four measures", the knowledge base source count says "the first three demo analyses" (the GRANITE sources are not in `rules.json`), and the live analysis and skeptic prompts carry working principles 3.11 to 3.15.

## Addendum, November 18, 2026: fifth example, the Bipartisan American Affordability and Jobs Act

S. 5653 (119th Congress), as introduced, was added under the ID `baaja` (decision D103). Its
analysis is `analysis/baaja.json` (93 findings), its text `texts/baaja.json` and `texts/baaja.txt`
(2,820 blocks), and its styled text `style/baaja.pro.json` and `style/baaja.plain.json`. How it was
produced, with every intermediate file, is in `baaja-run/`. `build.py` now builds five measures and
the template's "four measures" wording says five.
