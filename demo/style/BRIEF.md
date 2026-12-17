# Rewrite brief: apply the writing style guide to one measure

You are rewriting every reader-facing sentence of a legislative analysis so it follows a style guide. You change WORDING ONLY. You must not add, drop or alter any fact, number, date, name, quotation or legal conclusion.

## Read first
1. `/home/claude/lrt/style/style.json` : the style guide. `test`, `all`, `plain`, `pro`, `examples`, and `lint` (word limits, banned idioms, vague words, words banned in plain language). Follow all of it.
2. `/home/claude/lrt/texts/<ID>.txt` : the measure's text, so you know what each finding refers to.
3. `/home/claude/lrt/analysis/<ID>.json` : the full analysis, for context (which finding each string belongs to, sources, anchors).
4. `/home/claude/lrt/style/<ID>.flat.json` : a flat map `{path: current professional text}`. These are the strings to rewrite. The path tells you what the string is (for example `findings.E3.title`, `findings.E3.two.dec`, `findings.E1.inq.items.2.h`, `questions.4.a`, `stake.surv.want`, `bigger.map.3.note`).
5. `/home/claude/lrt/plain/<ID>.json` : an earlier plain-language layer. Use it as raw material for the plain version where it exists, but it does NOT yet meet the guide. Rewrite it.

## Produce two files
- `/home/claude/lrt/style/<ID>.pro.json` : `{path: text}` in the PROFESSIONAL style (formal analyst).
- `/home/claude/lrt/style/<ID>.plain.json` : `{path: text}` in the PLAIN LANGUAGE style (plain statement).

Both files must contain exactly the same keys as `<ID>.flat.json`. Every key, no extras.

## What each kind of path needs
- `...title` : one complete sentence stating the problem. It must pass the stranger test alone: name the measure's subject matter (which records, which data, which goal) and the actor. Plain 10 to 28 words. Pro 10 to 30 words, ends with a period, cites the section if known.
- `...plain` (the finding's explanation) : 2 to 4 sentences explaining the finding to someone who has not read the measure. In the plain file this is the plain-language explanation. In the pro file it is a clear summary in analyst register.
- `...tech` : the legal reasoning. In the pro file: full analyst reasoning with section cites. In the plain file: the same reasoning in everyday words, 2 to 4 sentences.
- `...use` : what the wording lets someone do, or what a reader would wrongly believe. Complete sentences naming the actor. In the plain file this is the why-it-matters line: a concrete result, 1 to 2 sentences, not starting with "This matters because".
- `...two.keep.N` / `...two.close.N` : one reason to leave the wording / to change it. Complete sentences that say what wording is being discussed, since the reader may see only this line.
- `...two.dec` : one complete question ending in a question mark.
- `...two.views.N.why` : why a stakeholder role would likely hold that position. Complete sentence with a subject (for example "Survivors want ..."), never a fragment starting with a verb.
- `...inq.q` : a complete question. `...inq.items.N.h` : a short complete sentence stating the specific fact (not a label like "Treasury: bank reports"; write "The Treasury Department holds bank reports about Epstein that this law does not reach" if that is what the detail says). `...inq.items.N.d` : the detail, complete sentences. `...inq.open` : what remains unknown, complete sentences.
- `...am.X.label` : short label naming the option (noun phrase allowed, plain words). `...am.X.cost` : the trade-off of that amendment, complete sentences. In the plain file, write `am.X.cost` so that it first says in one sentence what the amendment would change, then its cost.
- `promises.N.p` : the promise as the sponsors made it (keep meaning). `promises.N.why` : why the verdict, complete sentences.
- `questions.N.q` / `questions.N.a` : question and answer, each understandable alone.
- `stake.X.role` : label. `stake.X.want` : what this group wants, complete sentences with the group as subject.
- `bigger.*`, `cls.banner`, `cls.checks`, `cls.function`, `purpose.ladder.*` : complete sentences (labels may stay noun phrases).
- In the plain file never use section numbers and never use the words in `lint.plain_jargon` unless explained in the same sentence. In the pro file keep or add section cites that the current text or the analysis supports. Never invent a cite.

## Hard rules
- Facts are frozen. If the current text gives a number, date, name, count or quotation, the rewrite keeps it exactly. Do not introduce any fact that is not in the flat file, the analysis file or the measure text.
- Keep quotations from the measure character for character.
- Neutral: describe what the wording allows. No verdict on the policy. Stakeholder views are attributed to the role.
- No em dashes or en dashes anywhere. No semicolons in the plain file.
- Do not edit any file other than your two output files.

## Before you finish
Run `python3 /home/claude/lrt/style/lint.py <ID>` and fix every issue it reports, then run it again until it prints `ISSUES 0`. Then reread all your plain titles and `two.dec` questions one at a time applying the stranger test, and fix any that fail. Report: counts, anything you could not make comply, and any place where the existing text looked factually inconsistent with the measure (do not fix facts, just report them).
