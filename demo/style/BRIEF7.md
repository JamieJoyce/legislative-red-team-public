# Rewrite brief: bring the plain-language text down to a seventh-grade reading level

You are rewriting ONLY the plain-language file for one measure: `/home/claude/lrt/style/<ID>.plain.json` (a map `{path: text}`). Keep exactly the same keys. Do not touch any other file.

## Read first
1. `/home/claude/lrt/style/style.json`: read `test`, `all`, `plain`, the last entry in `examples` (the seventh-grade example), and `lint.plain`.
2. `/home/claude/lrt/style/<ID>.pro.json`: the professional version of every line. It is your source of facts. Same keys.
3. `/home/claude/lrt/texts/<ID>.txt`: the measure itself, for reference.

## The job
Rewrite every value in `<ID>.plain.json` so a seventh grader can follow it.
- Short, common words. Short sentences: most 8 to 16 words, none over 22.
- Titles (`...title`, `...claim`): 8 to 20 words, one or two short sentences, stating the problem itself. Name the subject (for example "the Epstein files", "your personal data", "the Green New Deal resolution") but do not use the measure's full official name unless needed.
- In explanations, say "the law", "the bill" or "the resolution". Do not repeat the measure's full name in every sentence. Each line must still make sense by itself: name the subject once (which files, which data, which goal) and name who acts.
- When a word from the measure matters, quote it and say what it means in plain terms.
- Say who an office-holder is the first time in a line where a reader would not know (the Attorney General, the country's top law enforcement official).
- No abstract summing-up phrases ("the difference between a duty and a choice", "no legal duty to point to"). Say the concrete thing that follows.
- No figures of speech, no fragments, no section numbers, no semicolons, no em or en dashes.
- Questions (`...dec`, `...q`) stay complete questions ending in a question mark.
- Short labels (`label`, `role`, `part`, `issue`, `function`, `who`) stay short noun phrases in plain words.
- Why-it-matters lines (`...use`) say what can happen to a real person or the public. They do not start with "This matters because".

## Facts are frozen
Do not add, drop or change any fact, number, date, name or quotation. Every fact in your plain line must be in the professional line for the same key (or in the current plain line). Keep quotations from the measure character for character. If you must drop a secondary detail to keep a line short, keep the main fact and all numbers. Stay neutral: describe what the wording allows; do not say anyone acted wrongly; attribute reports to "news reports" exactly as the professional line does.

## Check your work
Run `python3 /home/claude/lrt/style/lint.py <ID>` and keep fixing until it prints `ISSUES 0`. The lint measures a reading grade for each plain line (maximum 9.5) and the average across the file (maximum 7.5), sentence length, title length and the other rules. Review every WARNING about a dropped number: a number may be dropped only if it is a section or citation number. The lint will not let you pass by padding: write genuinely simpler sentences. Only issues that start with `plain` are yours to fix; do not edit the pro file.

Then reread your titles and questions one at a time as a seventh grader who has never heard of this measure, and fix any that are still hard.

Report: the final average grade, anything you could not make comply, and five before/after pairs.
