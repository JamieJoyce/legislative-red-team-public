# Legislative Red-Team Tool

A tool from the Society Library that reads a United States federal bill the way an adversary would, and shows where its wording leaves gaps, loopholes or risks, and who could gain or lose from it. Each finding is sourced and written twice: in plain language, at about a 7th-grade reading level, and in professional language for counsel and policy staff. The tool also drafts an amendment that would fix a finding, and checks every statement it makes about existing law against that law's official text.

- **Use the tool:** https://legislation.societylibrary.org
- **The earlier demo, with bills analyzed in advance:** https://demo.legislation.societylibrary.org

## By the numbers

**The research behind it**

- **231 works read**, about **18,089 pages**: legislative drafting manuals, law school syllabi and course pages, textbooks and articles. `SOURCES.md` lists every one.
- **13,670 knowledge index records** drawn from 66 of those works. Each states one drafting rule, interpretive rule, technique or way a law fails, with the passage that supports it, quoted word for word. Every record was checked against its source: **7,329 confirmed** as first read, **5,550 corrected**, and **791 added** by a second pass looking for what the first had missed.

**What it started from**

The tool did not start from scratch. It inherits a library of **331 weakness patterns** built and vetted before version 1 began, and the demo that proved the approach:

- **183** patterns from the project's original lists of legislative weaknesses;
- **133** patterns from a dedicated research pass;
- **14** kinds of conflict of interest;
- **1** in subject packs for particular kinds of bill, such as bills about artificial intelligence;
- **6** measures (bills, resolutions and a pledge) analyzed in full in the demo.

Version 1 then merged the knowledge index into that library: **202 new patterns**, for **533 in all**, and **131** of the originals enriched with **694 new check questions**, **376 new warning signs** and **312 real cases**. None of the 331 originals was removed, and their vetted wording is unchanged.

**The analysis**

- **Up to 16 steps** read each bill. The first decides which of the others run, and one runs only when the reader asks for deep research. Together they read it section by section, as a whole, against the current law it cites, as an opponent would, with no checklist at all, and through a skeptic that argues against every finding before it is shown.
- **9 checks** run before a reader sees a finding or an amendment. They test whether its grounds are there, not whether it is true: that a quoted passage really is in the bill, that a claim about the world carries a source and a date, and that a statement of law carries a passage found word for word in the law it cites, confirmed by a separate checker. A finding that fails for a missing passage, record or scope is first sent back once to the step that wrote it. Some failures are then held back; others are shown with a label saying what is missing, such as a statement of law the tool could not check. Nothing is held back for how it reads.
- **About 510,000 sections of federal law** searchable when a statement about existing law is checked: the United States Code, the Code of Federal Regulations, and the Statutes at Large from 1956 to 2024.
- **24 instruction files**, about **17,816 words**, tell each step what to do. They are all in `api/prompts/`.

**How it was built**

- **199 recorded decisions**, each the project lead's ruling on a question of method, wording or scope, with what it changed. They are all in `docs/decisions.md`.
- **About 2,540 automated tests** and twelve checks run on every change in the private repository before it reaches the live site. See "Running the tests" below for what runs in this copy.
- **37,436 lines of code** in the analysis, the server and the website.
- **322 saved versions** in the private repository since November 12, 2026.

## What this repository is

This is a public copy of the tool's code and its record, for anyone who wants to see how it works. The tool itself runs from the project's private repository, and this copy is refreshed from it. Its history starts fresh: earlier versions are not included.

Two things are left out, so the analysis does not run from this copy alone:

1. **The source works and the knowledge index.** Many of the works the tool was built on are under copyright. We read them, but we cannot republish them, and the knowledge index quotes them. `SOURCES.md` lists every work that was read, with where to find it.
2. **Personal information.** Contributors' email addresses, private conversations and working notes are not here. In the decisions log, the project lead's own words are replaced by summaries of what they directed.

## What is here

| Folder | What it holds |
| --- | --- |
| `api/` | The analysis: each step's instructions (`api/prompts/`), the pipeline that runs them, the checks every finding must pass, and the web server. |
| `app/` | The website readers use. |
| `docs/` | The plans, specifications and `docs/decisions.md`, the record of every decision the project lead made and why. |
| `demo/`, `public-site/` | The earlier demo and the site built from it. |
| `evaluation-set/` | The test bills, the evaluation suite and the first trial. |
| `knowledge-index/` | How the knowledge index is structured and built (its README, schema and tools), without its records. |
| `tests/`, `tools/` | The tests and the checks every change must pass. |
| `CLAUDE.md` | The working rules for Claude, the AI model that writes the code under the project lead's direction. |

## Running the tests

In this copy, **553 Python tests** and **330 website tests** run and pass:

```
pip install -r api/requirements.txt
python -m unittest discover -s tests -t .
cd app && npm ci && npx vitest run
```

**49 test files, about 1,497 tests, are skipped here**, each with a one-line reason. They check the analysis against the knowledge index or the current-law data, which this copy does not include (see above). They run, and pass, on every change in the private repository.

## Where to start reading

1. `docs/roadmap.md`: what is built and in what order.
2. `docs/working-principles.md`: the standing rules for the tool.
3. `docs/decisions.md`: why the tool works the way it does, decision by decision.
4. `api/prompts/`: what each step of the analysis is told to do.

## License

PolyForm Noncommercial 1.0.0 (`LICENSE.md`). Anyone may read, use, change and share this code for any noncommercial purpose: personal use, research, teaching, and use by charities, schools and government bodies. Commercial use needs a separate license from the Society Library.

Required Notice: Copyright The Society Library (https://www.societylibrary.org)

*The figures above are counted from the private repository each time this copy is built, except the number of sections of federal law, which is from the corpus build recorded in `docs/current-law-corpus.md`.*
