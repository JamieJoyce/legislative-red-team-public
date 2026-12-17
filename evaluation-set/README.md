# Evaluation set

Built in M0, step 12 of `docs/roadmap.md`. It will hold at least 15 federal measures with documented problems, each paired with the problems found later and where they were documented, plus trap bills and skeptic-review test findings.

## Layout

Each case is a folder under `cases/`, named for the measure. A case folder holds the measure text, the findings under test, a `labels.json` with the expected result for each finding and the authority that decides it, and a `README.md` that says what the case tests, how it was made and how to score a run.

## Cases

| Case | What it tests | Status |
| --- | --- | --- |
| `cases/granite-hr10174/` | Over-application of patterns: 11 findings the method produced on H.R. 10174, labeled 1 keep, 6 reframe and 4 cut after review. Skeptic-review test findings for M0, step 12.5 and M1. | Labeled by Claude on November 12, 2026. Not yet reviewed by the project lead. |
