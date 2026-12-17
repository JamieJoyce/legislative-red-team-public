# Brief: apply the skeptic's verdicts to findings on S. 5653

ROOT = <working folder>

Reviewers wrote findings (`ROOT/work/out/<UNIT>.json`) on units of S. 5653, a permitting bill,
following `ROOT/work/BRIEF.md`. A skeptic then judged each finding (`ROOT/work/skeptic/S1.json`,
`S2.json`, `S3.json`: verdict, severity, why, where, fix). Your job is to apply those verdicts to
your units and write `ROOT/work/rev/<UNIT>.json` in exactly the same shape as the input.

For each finding:
- "dropped": remove it from `findings`. Do not renumber the others.
- "downgraded": set `sev` to the skeptic's severity and correct the overstated sentences the
  skeptic named, so title, plain, tech and use all say the same, now accurate, thing at the
  same strength. Re-read the bill text to get it right.
- "confirmed" with a non-empty "fix": make the correction. Where the fix says a fact is
  unverified, either verify it (open the source and read it in full) or mark it as unverified in
  the text, or cut it. Where a fix asks you to check a citation the skeptic gave from memory,
  open the authority and read it; if you cannot, leave that point out entirely. Never add a
  claim or citation you have not read.
- After correcting, re-check every amendment (`am`) still fits the corrected finding.
Keep every rule in `ROOT/work/BRIEF.md` "Hard rules" (verbatim law, no invented facts or URLs,
no intent, roles not names, no em or en dashes). Add `"aud": "pro"` to any finding that is a
minor drafting `defect` (a typo or cross reference error that matters only to a drafter).
Keep `notes` and `summary`, correcting any note the skeptic's reasoning shows is wrong.

Validate with `python3 -I ROOT/work/validate.py ROOT/work/rev/<UNIT>.json` until `ISSUES 0`
(the validator reads the unit letter from the file name). Reply with one line per finding you
changed saying what changed, and the final count per unit.
