# Handoff: redesigning the Legislative Red Team demo interface

Read this first. It is written for a Claude session that has not seen the earlier work.

## What this is

The public demonstration site for the Legislative Red Team tool, published from the GitHub repository a repository on a personal GitHub account with GitHub Pages (main branch, root folder). The live site is a personal GitHub Pages site This zip holds the complete contents of that repository. Uploading these files to the repository replaces the site.

The project lead is Jamie Joyce (GitHub: a personal GitHub account for the public site; the private development repository is JamieJoyce/legislative-red-team). Jamie makes every decision about scope and wording.

## Files

| Path | What it is | Edit it? |
| --- | --- | --- |
| `src/template.html` | The whole interface: HTML, CSS and JavaScript in one file. The string `__DATA__` marks where the build inserts the data. | Yes. Design work happens here. |
| `src/data/measures/*.json` | The four analyzed measures (efta, saa, gnd, granite). Each holds the bill text blocks, the professional analysis and the plain-language analysis. | No, unless the task is about content. |
| `src/data/knowledge-base.json`, `rules.json`, `conflict-types.json`, `style-guide.json` | The pattern library, follow-up questions, conflict method and writing rules the page reads. | No. |
| `src/build.py` | Runs the style check, then puts the data into the template and writes `index.html`. | Rarely. |
| `src/check_style.py` | Checks every stored line against the writing style guide. The build stops if any line fails. | No. |
| `index.html` | The built site. Never edit by hand; rebuild it. | Rebuild only. |
| `docs/` | The style guide and conflict-of-interest method as readable pages. | No. |
| `README.md` | The repository's public readme. | Update if features change. |
| `.nojekyll` | Tells GitHub Pages to serve files as they are. Keep it. | No. |

## How to rebuild

Python 3.9 or later, no packages needed:

```
cd src
python3 build.py
```

## Rules that apply to everything

1. No em dashes or en dashes anywhere, in code comments, copy or data.
2. Every reader-facing line exists in a plain-language version (about a 7th-grade reading level) and a professional version. The plain view is the default. Keep both views working.
3. Never invent facts, sources or claims. The analyses are sourced; do not change their content during design work.
4. The site must work as a static page on GitHub Pages: no server, no build step beyond `build.py`, no external services. The "analyze a new measure" feature cannot run on the static site; on the site it only classifies the text and marks pattern matches, labeled unreviewed. Keep that behavior honest.
5. Check the page at phone width (about 390 pixels) and desktop width, and click through every tab of every example measure for console errors before publishing.

## What the interface contains today

- Home: the four example measures, a guided tour and the knowledge base.
- Per measure, tabs for step-by-step walkthrough, one-page summary, full analysis (findings, what is missing, conflicts of interest, stakeholders, sources, bigger picture), and amendments (professional view: choose drafted amendments and produce a new bill or marked-up rewrite).
- Highlights in the bill text tied to each finding. Highlights must not overlap; findings without exact words are shown as named absences.
- A plain/professional toggle.

## How to publish

1. Rebuild with `python3 build.py`.
2. On a repository on a personal GitHub account, choose Add file, Upload files, and drag in all the files and folders from this zip (including `src` and `docs`). Commit to main.
3. GitHub Pages updates within a few minutes.
