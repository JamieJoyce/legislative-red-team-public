# Brief: section review of one part of S. 5653 for the Legislative Red Team demo

Root folder for every path below (call it ROOT):
`<working folder>`

## What this is

The Society Library's Legislative Red Team reads a bill of the U.S. Congress and reports what its
wording permits, requires or leaves out, and who is positioned to use that. Its public demo at
legislation.societylibrary.org shows worked examples. We are adding a fifth: **S. 5653, the
Bipartisan American Affordability and Jobs Act of 2026** (119th Congress, introduced in the Senate
September 30, 2026 by Sen. Capito with Sens. Lee, Whitehouse and Heinrich; a permitting reform
bill). We analyze the text **as introduced**. The bill is about 60,000 words, so it has been cut
into nine units, each reviewed by one reviewer. You are one of them. Your unit is named in your
task message.

You are doing the pipeline's steps P04 (section review), P05 (interaction and interpretation) and
P06 (adversarial review) for your unit only, by hand, with research. A separate reviewer handles the
whole-measure steps (purpose, promises, stakeholders, conflicts of interest). A skeptic will review
your findings afterwards and is expected to drop some, so do not pad.

## Read first

1. `ROOT/lrt/api/prompts/_rules.txt` (rules and the writing style guide every step follows).
2. `ROOT/lrt/api/prompts/P04.txt`, `P05.txt`, `P06.txt` (what each step looks for). Their JSON
   output shape is the pipeline's; **you return the demo's shape instead, given below.**
3. `ROOT/lrt/CLAUDE.md`, section "Rules that apply to every change" (binding, especially 3, 5, 6, 7).
4. One worked example, for the level of quality and the shape: the GRANITE Act analysis,
   `ROOT/lrt/demo/analysis/granite.json` (read findings R1, R7 and one notice in full).
5. Your unit's text: `ROOT/work/units/<UNIT>.txt`, one block per line: `block_id<TAB>text`. The
   whole bill is `ROOT/bill/baaja.txt` and `ROOT/bill/baaja.json`; read outside your unit only
   where your unit points to it (a definition, a cross reference).
6. Optional, as a coverage check: the pattern library of 331 vetted weakness patterns in
   `ROOT/lrt/demo/kb.json` (field `patterns`, each with `name`, `family`, `check`). Skim the
   families relevant to your unit and run the checks that apply. Name the pattern in `pat`.

## What to find

Three to eight findings for your unit, the strongest only. A good finding is specific to these words:
an undefined or elastic term that decides who is covered; a deadline with nothing behind it; a
"may" where the purpose needs "shall"; an exception wide enough to swallow the rule; a
limit on courts or remedies; a delegation with no standard; a provision that changes current law
in a way the bill's summary does not say; a cross reference that points to the wrong place; a
cost or risk moved onto someone; a power given to someone who gains from how it is used. Report
also a few `notice` findings (minor, no amendment) for things a careful reader should know that
are not defects.

Every kind is allowed: `defect` (a drafting error), `risk` (the wording permits an outcome against
the stated purpose), `tradeoff` (a deliberate choice with real arguments on both sides; say so
neutrally), `notice` (worth knowing, not a weakness). **Cover opposing interests evenly**: look as
hard for wording that would let a project opponent stall a project, or let an agency avoid the
bill's deadlines, as for wording that would let a project sponsor or an agency avoid environmental
review. Do not take a side on whether permitting reform is good.

## Hard rules (from the project's working principles)

- **A statement of current law must carry a passage, quoted word for word, from the authority it
  cites, and you must have read that passage in full** (fetch it: uscode.house.gov,
  law.cornell.edu, ecfr.gov, congress.gov, govinfo.gov, supreme.justia.com are good). Never cite
  from memory or a search snippet. Never strengthen a hedge. If you could not read it, say the
  point is unverified or leave it out.
- Never invent arguments, reasons, facts, numbers, dates, citations or URLs. Every URL in `s` must be
  one you actually opened and that says what you cite it for.
- Describe what the wording permits. Never say a weakness was intended or lobbied for.
  `use` names who could use it **by role**, never by a real person's name.
- A reason to keep or change wording (in `two`) may be given only when a named source actually
  gave it, with that source in `s`. If you have no documented positions, omit `two`.
- No em dashes or en dashes anywhere. Use "--" only where it is inside a quotation from the bill.
- Quotes from the bill must be **copied exactly from the unit file** (the validator checks).

## Output: write `ROOT/work/out/<UNIT>.json`

```json
{"unit": "<UNIT>",
 "findings": [ {
   "id": "<UNIT>1",
   "kind": "risk", "sev": "critical|significant|minor", "conf": "high|medium|low",
   "fam": "a family name from kb.json (obligation, definitions, timing, enforcement, exceptions, delegation, money, process, interaction, constitutional, ...)",
   "pat": "short pattern label, ideally a kb.json pattern name",
   "det": "word|structure|absence|external",
   "a": {"q": "the exact words to highlight", "ctx": "a longer exact passage from ONE block containing q, unique in the bill"},
   "where": "only for det=absence: where the missing text would belong, e.g. 'After new NEPA section 109(c)'",
   "title": "One professional sentence, 10 to 30 words, ending with a period, naming the section, the actor and the problem.",
   "plain": "Two to four short sentences a 7th grader can follow. No section numbers. Name the subject (permits, pipelines, power lines, endangered species).",
   "tech": "The legal reasoning for a professional: cite the section of the bill and the U.S. Code section it amends, quote current law word for word where you rely on it, and say what is inference.",
   "use": "One or two sentences: what the wording lets someone do, naming them by role.",
   "s": [{"l": "label of a source you opened", "u": "https://..."}],
   "am": [{"id": "<UNIT>1a", "label": "short name of the fix",
           "instr": "the amendment written as a drafting instruction (e.g. 'In section 1106(a), in new section 107(g)(1) of NEPA, strike \"may\" and insert \"shall\".')",
           "ops": [{"t": "replace", "q": "exact text in one block", "w": "replacement text"}
                   or {"t": "insert", "after": "exact text in one block", "w": " text to insert"}],
           "cost": "one or two sentences on what the fix costs or who it burdens"}],
   "two": {"m": "one of open_term, discretion, feasibility, exception, threshold, timing, delegation, remedy_limit, narrow_scope, preempt, confidentiality, symbolic, funding_flex, measurement, insider_role",
           "keep": [], "close": [], "dec": "the deciding question, ending with ?",
           "views": [{"r": "a stakeholder role id such as sponsor, enviro, industry, states, tribes, ratepayers", "pos": "keep|close|depends", "why": "what that named source said", "s": [{"l":"...","u":"..."}]}]},
   "inq": {"q": "a specific follow-up question", "items": [{"h": "heading", "d": "what is known, sourced", "s": [{"l":"...","u":"..."}]}], "open": "what remains unknown"}
 } ],
 "notes": [ {"with": "existing law or program this unit touches", "effect": "conflicts|displaces|overlaps|depends_on|leaves_untouched", "note": "two to four sentences", "s": []} ],
 "summary": "three to five sentences on what this unit does, for the person assembling the analysis"}
```

Field notes:
- `am` is required (may be an empty list). Give at least one amendment for every `risk` and
  `defect` where a textual fix exists; give none for `notice` and usually none for `tradeoff`.
  Amendment ops are applied to the page's copy of the text, so their target text must be exact.
- `inq` is optional; use it for at most two critical findings, and only with sourced items.
- `two` is optional; documented, sourced positions only.
- Anchors of different findings must not overlap on the same words.
- `notes` hold P05 interactions with existing law; they feed "the bigger picture".

## Before you finish

Run `python3 -I ROOT/work/validate.py ROOT/work/out/<UNIT>.json` and fix every issue until it
prints `ISSUES 0`. Then reply with: the number of findings by kind and severity, one line per
finding title, and anything you could not verify.
