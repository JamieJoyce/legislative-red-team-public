# Brief: skeptic review (step P07) of findings on S. 5653

ROOT = <working folder>

You are the skeptic for the Society Library's Legislative Red Team analysis of S. 5653, the
Bipartisan American Affordability and Jobs Act of 2026, as introduced (a 60,000 word permitting
bill). Other reviewers each wrote findings for one unit of the bill. Your job is the pipeline's
step P07: read `ROOT/lrt/api/prompts/P07.txt` and `ROOT/lrt/api/prompts/_rules.txt` first, and
follow them. Try to knock each finding down. A reviewer asked to review tends to agree; a pass
that confirms everything has not reviewed anything.

Inputs: the findings files named in your task, `ROOT/work/out/<UNIT>.json`; the unit texts
`ROOT/work/units/<UNIT>.txt` (block_id TAB text); the whole bill `ROOT/bill/baaja.txt`.
For each finding, read the anchored words and the whole section around them, and anything the
section cross-references (search the whole bill: a duty the finding says is missing may be
supplied elsewhere in the bill). Where a finding's `tech` quotes current law, you may re-fetch
that law (law.cornell.edu, uscode.house.gov, ecfr.gov) to check the quote and that it supports
the claim at the same strength. Check that `s` URLs plausibly support what they are cited for
when in doubt.

For each finding decide:
- "confirmed": the text supports it as stated.
- "downgraded": real but overstated; give the severity it should carry, and say exactly which
  sentence of title, plain, tech or use overstates (and how to correct it) in "fix".
- "dropped": the text does not support it, it is cured elsewhere in the bill, it restates another
  finding (name which), or it describes something every bill of this kind does.
Also flag, in "fix", any factual or legal statement in the finding that is wrong even when the
finding survives (wrong section number, wrong citation, misquote, a hedge strengthened, a claim
of intent, a real person named in "use"). Do not add findings. Do not rewrite findings yourself.

Write `ROOT/work/skeptic/<YOUR_NAME>.json`:
{"verdicts": [{"id": "A1", "verdict": "confirmed|downgraded|dropped", "severity": "only when downgraded",
  "why": "one to three sentences on what in the text decided it",
  "where": "the bill section the verdict rests on",
  "fix": "optional: precise corrections needed to title/plain/tech/use/am, or empty"}]}
Every finding id in your files must have exactly one verdict. No em dashes or en dashes.
Reply with counts of each verdict and the ids dropped, with one line each.
