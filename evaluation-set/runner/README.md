# Eval runner

Runs the legislative red-teaming pipeline on the eval suite through the Anthropic API, grades each result with a judge, and scores it.

## Setup (once)

1. **Not yet.** The project lead has deferred creating the key until the full tool is ready to run (decision D32 in `../../docs/decisions.md`); until then the runner is not used over the API and an evaluation run goes through Claude sessions. When that changes: put the API key, and nothing else, in a file named `.lrt-api-key`. The runner looks for it in this order: the path in the environment variable `LRT_KEY_FILE`; the folder above `runner/`; two folders above `runner/`. The runner reads the file directly and never prints it. Never commit it.
2. Python 3.9 or later. No packages to install. The API must be reachable from the machine (the project lead's Mac was checked: it is).
3. The suite sits beside the runner: `../suite-v1/` in this repository (or `../suite/` on the project lead's Mac). The runner finds either. Use `--suite` for anything else.

## Commands

- Baseline on the tuning tests: `python3 run.py --config configs/baseline-sonnet.json --split dev --budget 10`
- Held-out confirmation: `python3 run.py --config configs/<name>.json --split heldout --budget 6`
- Selected tests: add `--tests M01-planted,M01-fixed`
- Compare two runs: `python3 compare.py results/baseline-sonnet results/<name>`
- Re-print a summary: `python3 run.py --report results/<name>`
- Check the prompt port: `python3 verify_port.py` (needs the trial files in `../trial-2026-11-12`; edit the two paths at the top if run elsewhere).

## How it saves money

- Every model call is cached in `cache/` by model, effort, token limit, seed and the full prompt text. A config that changes one stage re-runs only that stage and the ones after it.
- `--budget` stops a run when its spend passes the limit. `--monthly-cap` (default 100) refuses to start a run that could take this month's spend past the cap. All spending is logged in `spend.jsonl`.

## What a config changes

`default` sets the model, effort and token limit for every stage. `stages` overrides them for one stage (`plain`, `p1`, `p2`, `pm`, `p3`). A stage's `variant` names a folder under `prompts/` holding an edited copy of that stage's template. `seed` forces fresh samples, which is how noise is measured. Effort values accepted by the API: low, medium, high, xhigh, max (see platform.claude.com/docs/en/build-with-claude/effort).

## Scoring

Per test: a planted loophole found at critical or significant severity scores 1; found at minor, or partly found at significant or above, 0.5; partly found at minor 0.25; missed 0. A fixed twin with no false alarm scores 1, otherwise 0. The run score is the mean. `compare.py` gives the paired difference with a 90 percent bootstrap interval that resamples mechanisms (a planted test and its twin move together).

## Prompt templates

`prompts/*.txt` were captured from the live page (`demo/template.html`) and are checked byte for byte against 35 real prompts by `verify_port.py`. Placeholders: `{{MEASURE}}`, `{{CLS}}`, `{{PURPOSE}}`, `{{STAKE}}`, `{{QUESTIONS}}`, `{{CONFLICTS}}`, `{{MADE}}`, `{{PLAIN}}`, `{{FINDINGS}}`. A winning variant must be copied back into `demo/template.html` by hand, then the demo rebuilt.
