# Brief: the writing step (P11) for the S. 5653 demo analysis

ROOT = <working folder>

The Society Library's Legislative Red Team demo shows each analysis in two reading levels, which
the reader toggles: Professional and Plain language. You write both for one chunk of the analysis
of S. 5653, the Bipartisan American Affordability and Jobs Act of 2026 (a permitting bill).

Read first, in full: `ROOT/lrt/api/prompts/_rules.txt` (the style guide), `ROOT/lrt/api/prompts/P11.txt`,
`ROOT/lrt/demo/style/style.json` (the guide and the lint thresholds), `ROOT/lrt/demo/style/BRIEF7.md`
and `ROOT/lrt/demo/style/BRIEF.md` (the briefs earlier examples were written to). For calibration,
compare a few paths of `ROOT/lrt/demo/style/granite.flat.json` with the same paths in
`granite.pro.json` and `granite.plain.json`.

Your input: `ROOT/work/write/<CHUNK>.flat.json`, a map of path to text. Paths say what each string
is (findings.<ID>.title, .plain, .tech, .use, .am.<ID>.label/.cost, promises.N.why, ...). The full
analysis, for context, is `ROOT/lrt/demo/analysis/baaja.json`, and the bill is `ROOT/bill/baaja.txt`.

Write two files with exactly the same keys as the input:
1. `ROOT/work/write/<CHUNK>.pro.json`: the professional register. It already holds a copy of the
   input. Change only what the lint rejects or what fails the style guide, minimally.
2. `ROOT/work/write/<CHUNK>.plain.json`: every string rewritten for a 7th-grade reader, following
   the plain-language rules: titles 8 to 20 words, sentences of 8 to 16 words and never over 22,
   no semicolons, no section numbers ("section 1205", "subsection (b)") anywhere, short common
   words, every technical word explained in the same sentence. The `tech` field in plain becomes
   a plain explanation of the legal reasoning, shorter, keeping the substance, the key quoted
   words of the bill and of current law (a short quote is fine), and every name, number, date and
   case name (cite cases by name and year). Labels (`label`, `role`, `part`, `issue`) may be noun
   phrases.

Never add, drop or change a fact, number, date, name, source or quoted word. Rewriting changes
only the wording. Do not soften or strengthen a claim: an inference stays an inference, a hedge
stays a hedge. No em dashes or en dashes. If a string cannot meet the rules without changing what
it says, get as close as you can and report its path in your reply.

Check with `python3 -I ROOT/work/write/lint_chunk.py <CHUNK>` and fix every issue until it prints
`ISSUES 0` with a plain average grade of 7.5 or lower. Lint warnings about numbers are
advice: keep every number except section and citation numbers in plain. It is easiest to write
the plain file with a short Python script that holds your rewrites, so you can rerun it. Edit
nothing outside `ROOT/work/write/`, and commit nothing. Reply with the final lint line and any
path you could not fully fit.
