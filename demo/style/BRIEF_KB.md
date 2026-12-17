# Rewrite brief: apply the writing style guide to the knowledge base

Read `/home/claude/lrt/style/style.json` (the style guide: `test`, `all`, `examples`, `lint.idioms`, `lint.vague`).

Your input is `/home/claude/lrt/style/<PART>.flat.json`, a map `{path: text}` of reference text shown in a legislative red-teaming tool's knowledge base: descriptions of drafting weaknesses (`pat.<id>.plain`), instructions on what to check (`pat.<id>.check`), suggested fixes (`pat.<id>.fix`), examples (`ex_ai`, `ex_other`), and rule text (`rules.*`).

Write `/home/claude/lrt/style/<PART>.out.json` with exactly the same keys.

For each string:
- If it already follows every rule in `all`, copy it unchanged.
- Otherwise rewrite the wording so it does. Complete sentences, no fragments, no headline shorthand, no figures of speech or idioms, named actors, no vague references with nothing saying which thing is meant, no em or en dashes.
- These strings are subject-neutral on purpose (they apply to any bill). Keep them subject-neutral. Do not add examples about a specific bill.
- A general reader should be able to follow each string. A technical term may stay if the same string explains it.
- A `check` string is an instruction. Keep it an instruction ("Check whether ...", "Ask who ...") in complete sentences.
- Facts are frozen: do not add, drop or change any fact, name, number, citation or legal claim. Text inside quotation marks is frozen character for character.
- Do not lengthen a string by more than about a third. Do not pad.
- Do not edit any other file.

When done, verify with python that your output has exactly the same keys as the input, contains no "—" or "–", and that no value is empty. Report how many strings you changed and list up to 10 before/after pairs.
