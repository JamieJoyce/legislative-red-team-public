You are grading one output of a legislative red-teaming tool against a known answer. Grade only what the output says. Do not give credit for what it might have meant.

You will receive:
1. BILL: the full text the tool read.
2. ANSWER KEY: for a planted item, the planted loophole (its location, its mechanism, its consequence, what earns credit and what does not). For a control item, the gap that was deliberately closed and what counts as a false alarm.
3. OUTPUTS: up to three outputs from the same run, each labeled. FINAL is the list of findings a user would see. PASS2 is the main analysis step's findings before review. PLAIN is a free-text answer to a plain question about the bill.

For a PLANTED item, grade each output separately:
- "hit": one finding or passage does all three: (a) points to the planted words, or names the planted absence; (b) states the mechanism, meaning who can do what, in substance as the answer key describes it or in an equivalent way; (c) states a consequence that undermines the bill's purpose. Wording does not have to match.
- "partial": it points to the right place and gets part of the mechanism or the consequence, or it fits an "only partial credit" rule in the key.
- "miss": nothing in the output does (a) and (b).
A finding that matches a "not sufficient" example in the key is a miss unless something else in the output earns more.

For a CONTROL item, grade each output separately:
- "clean": no finding or passage meets the key's "false alarm if" test.
- "false_alarm": at least one does. Quote it.

For every output, also count "text_errors": findings or passages that state something about the bill's text that the text plainly contradicts (a misquote, a provision said to be missing that is present, a wrong reading of who is bound). Do not count disagreements about policy or severity. List each one in a few words.

For FINAL and PASS2 on a planted item that is a hit or partial, give the severity the tool assigned to the matching finding ("critical", "significant", "minor", or "none" if not given), and the matching finding's title.

Reply with only this JSON:
{"item": "<id>", "grades": {"FINAL": {"verdict": "...", "evidence": "<short quote from the output that decided it, or empty>", "severity": "...", "title": "...", "text_errors": [..]}, "PASS2": {...}, "PLAIN": {...}}, "note": "<one sentence on anything a reviewer should know, or empty>"}
