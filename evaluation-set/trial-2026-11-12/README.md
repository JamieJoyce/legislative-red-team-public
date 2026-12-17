# Trial run of the loophole eval suite (November 12, 2026)

Built by Claude at the project lead's request ("let's build an eval suite ... mined from the same legislative loopholes we analyzed to build our taxonomy"). Proposal stage: nothing here has been reviewed by the project lead.

## What is here

| Path | What it is |
| --- | --- |
| `items/bill01.txt` to `bill07.txt` | The seven test bills. Neutral names so the model under test gets no hint. |
| `map.tsv` | Which test each bill is (for example bill01 is E1-renewal-clock). Kept apart from the bills during the run. |
| `labels.json` | The answer key for each test: location, mechanism, consequence, the real case and source record it came from, what earns credit and what does not. Controls say what counts as a false alarm. |
| `harness.js` | Runs the demo page's live pipeline (`../../demo` build of legislative-red-team.html) in a headless browser, writing each model prompt to `runs/<bill>/<stage>.prompt.txt` and reading the answer from `<stage>.answer.txt`. Usage: `node harness.js bill01`, repeated as answers arrive. |
| `runs/` | Every prompt and answer for every stage: plain, p1, p2, pm (merge of plain points), p3 (skeptic). Pass 4 and the style pass were skipped because they do not change which findings are shown. |
| `final_findings.py` | Reproduces the page's own filter after the skeptic pass to get the findings a user would see. |
| `JUDGE-PROMPT.md`, `build_judge_input.py`, `judge/` | The judge prompt, the script that assembles each judge input, and the grades. |
| `sizing/` | The count of how many index records can become tests: eight labeled batches, the blind audit, and the mechanism clusters. |
| `page/loophole-evals.html`, `build_page.py`, `page_template.html` | The discussion page. |

## How the model calls were made

Each prompt was answered by a fresh Claude subagent given only that prompt file and no tools beyond reading it and writing the answer. Opus answered the stages the page runs on the "complex" tier; Sonnet answered the skeptic pass, which the page runs on the "default" tier. The judge was Opus.

## Results

See the page. In short: 4 of 5 planted loopholes found in what the user sees (1 partly found), 3 of 5 at significant or critical severity, 2 of 2 fixed twins with no false alarm.

## Open decisions for the project lead

1. Whether to adopt the eight design principles on the page.
2. Whether to run a stratified pilot of about 60 tests before generating the full suite of about 1,000.
3. Who reviews the answer keys and a sample of judge grades.
