# Brief: review eval test pairs before use

Each mechanism has a planted bill (`tests/<ID>-planted.txt`), a fixed twin (`tests/<ID>-fixed.txt`), the answer key (`keys.json`, keys `<ID>-planted` and `<ID>-fixed`) and the source records it came from (`gen/<ID>.source.json`). Review each assigned mechanism as a careful legislative drafter and a skeptical eval designer. Check:

1. The planted loophole is really there, can be found from the bill text alone, and defeats the bill's stated purpose.
2. The planted bill has no OTHER defect at least as serious as the planted one. Name any you find.
3. The fixed twin really closes the loophole and does not open a new serious gap. The two bills differ only where the fix is.
4. The key is accurate: the location quote matches, the mechanism and consequence are right, "acceptable" and "not_sufficient" are fair, and the false-alarm test for the twin is fair.
5. The precedent matches what the source records say. Nothing invented.
6. The bill does not give the loophole away (no hints) and does not reuse the real case's famous wording.

For each mechanism write a verdict: "use" (fine as is), "fix" (give exact old text and new text for each change, as a list of {"file": "tests/<ID>-planted.txt" or "tests/<ID>-fixed.txt" or "key:<ID>-planted" or "key:<ID>-fixed", "field": key field name if a key, "old": exact text, "new": replacement}), or "drop" (with the reason). Prefer "fix" over "drop". Do not edit any files yourself.

Write your result to `review/<your batch name>.json` as {"<ID>": {"verdict": ..., "why": short, "changes": [...]}}. Reply with one line per mechanism.
