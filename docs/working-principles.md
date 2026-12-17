# Legislative Red-Team Tool: Working Principles

These principles come from the review history of the tool's design and knowledge index. Each one is a standing rule for the tool's behaviour, its knowledge index and the way work on it is done. The turn numbers refer to the corrections log (`corrections-log.jsonl`), which quotes the original feedback exactly.

## 1. Build a tool, not a demo

1.1 When feedback identifies a problem in one bill's analysis, the fix is a change to the tool's method, so every future bill gets the same treatment. A fix that only changes that bill's output is incomplete. (Turns 14, 20, 67)
1.2 Every method, standard and check discussed belongs in the workflow itself, so any user can submit any federal measure and get the full treatment. (Turn 76)
1.3 Gaps and limitations are resolved by the tool, not handed to the user. The tool must be ready to use. (Turn 96)
1.4 Scope is United States federal legislation only. Material not about U.S. federal legislation is ignored. (Turn 130) State-level material already gathered is kept, tagged as state, for a later state version of the tool. It is never deleted.
1.5 The knowledge index and every output are structured data for a formal, enterprise-scale pipeline, not content embedded in a web page. (Turns 130, 208)

## 2. Knowledge index

2.1 No pattern is retired for lacking a source. Patterns stay whether or not provenance is found. (Turn 133)
2.2 The aim of enrichment is new patterns and families, and new detail for existing ones. (Turn 133)
2.3 Never abbreviate, simplify or drop detail to save space or compute. Do not over-specify or bias by omission either. More reference detail is better than less. (Turn 133)
2.4 Pattern wording is subject-agnostic: written as instructions that apply to any bill, not to one policy area. (Turn 42)
2.5 Every extracted record is checked in full against its source for invented content. A spot check is not enough. (Turn 147)
2.6 Effort follows value to a tool that reads federal bills. Accuracy on old state court citations matters less than getting the rule, its conditions and its federal relevance right, so source reading is trimmed to material that adds something the index does not already have.

## 3. Analysis quality

3.1 Findings must be specific and researched. When a critical risk is flagged, the tool researches and names exactly what is exempt, overlooked or excluded, rather than gesturing at a possible problem. Generic analysis is a failure. (Turns 12, 82)
3.2 Never invent arguments, reasons or justifications. A reason given for keeping or changing wording must come from a source or from the text. (Turn 82)
3.3 Vagueness is not a risk by rule. Precise wording can leave out entities that general wording covers. For any detected loophole, weigh the pros and cons of keeping it in light of the measure's purpose. (Turn 22)
3.4 Conflicts of interest include individual actors, not only branches and institutions. When a named official holds a role the measure assigns and has a personal relationship that bears on it, the tool says so plainly and directly. (Turns 76, 82)
3.5 The tool does not offer its own opinion. It sets out how different stakeholder roles (for example advocates, national security officials, lawyers, legislators, judges), named by role and not by person, would likely read the provisions. (Turn 24)
3.6 Questions put to a bill are generated from its own text and context, not hard-coded, and they reach outside the text: the industry, incentives, supply chains and communities affected. (Turn 4)
3.7 The tool tests whether the measure achieves its stated purpose even when the drafting is clean, compares the text with how its sponsors present it, and notes wider context the measure leaves out. (Turns 6, 8)
3.8 Highlighted language covers the whole operative phrase, not a fragment of it. (Turn 12)
3.9 Every statement of law is bound to a quoted passage from the authority it cites, and that passage must be read and must support the statement. A citation is never attached from memory, from a search snippet or because it sits nearby. Hedges in the source ("usually", "ordinarily", "occasionally") are kept at the same strength.
3.10 The tool states current law only, and current law is never taken from model memory. It comes from a reviewed rule library, where each rule cites the modern authority that sets it. Rules that courts have abandoned stay in the archive and are never used.
3.11 A finding that turns on a defined term is written only after checking how courts have applied that definition. (Added November 12, 2026, after a GRANITE Act finding that the European Union is not a "foreign state" proved wrong under European Community v. RJR Nabisco, 2d Cir. 2014.)
3.12 A deliberate design choice with arguments on both sides is labeled a tradeoff, not a defect or a critical risk, unless it defeats the measure's stated purpose. (Added November 12, 2026.)
3.13 A statement of law taken from an advocacy or commentary source is verified against the statute or case law before it is used. (Added November 12, 2026.)
3.14 A finding about drafting form cites the rule in the House or Senate drafting manual it relies on, or it is not raised. (Added November 12, 2026.)
3.15 A pattern match is not a finding until it is shown to change an outcome, given the measure's other provisions and existing law. A limit that every law of the same type shares belongs in the bigger picture, not in the findings. (Added November 12, 2026. The evaluation case evaluation-set/cases/granite-hr10174 tests this rule and rules 3.11 to 3.14.)

3.16 A claim that the law requires, forbids or supplies nothing is checked against the law before it is made. Such a claim is a statement of law in the negative, and rule 3.9 cannot hold it, because there is no passage to quote. The United States Code, the Statutes at Large, the Code of Federal Regulations and the rule library are searched for the provision that would fill the gap, including one that binds a different actor or covers only part of the ground, and the search is recorded with the claim whether or not it found anything. Anything found is read in full from an official source, never from a search snippet or a secondary account of it. The claim is then rewritten to what survives, dropped if a provision displaces it, or left standing with the record that the search found nothing. This applies to findings, to inquiry answers, to the reach labels in the bigger picture, and to the pattern library's own entries. (Added November 14, 2026, after two bigger-picture notes on the Surveillance Accountability Act overstated what the law leaves open: decision D25 in `docs/decisions.md`. The pipeline step that carries it out is substep 6.10 of M1 in `docs/roadmap.md`, and its gate is the ninth in How version 1 is checked.)

## 4. Interests and lobbying

4.1 Beneficiaries are often covert and unnamed. The tool suggests likely interests from context and inference, clearly marked as suggestions, and does not limit itself to documented evidence. (Turn 281)
4.2 The tool shows whether sponsors and cosponsors are funded by interests that could benefit from the measure, or by interests in the same field or industry. (Turn 281)

## 5. Amendments and comparison

5.1 Comparison works on any two texts: an original bill and an amendment bill, successive versions, or a bill and current law. It never assumes an amendment came from the tool. (Turn 281)
5.2 Amendments are labelled by purpose (for example update, close a loophole, narrow, broaden). Work on later amendments is supported. (Turn 281)
5.3 For professionals, amendments come in two forms: a new bill when the measure is already introduced, or a rewrite of a draft. The workflow says where that new text lives. (Turns 84, 86)

## 6. Tracking and alerts

6.1 Every feature has a defined user workflow: how the user finds it, asks for it and is alerted to it (for example a flag that an amendment to a bill is available). (Turn 283)
6.2 A whole session of Congress is tracked with minimal data. Full texts are imported only when a user asks for them. (Turn 283)

3.17 A cue is not a finding, and nothing the tool shows lets one be read as the other. A cue is a phrase the pattern library watches for, found in a measure's text, or a factor a source names as making a failure more likely. It says that something is worth a look. It does not say that anything is wrong. A cue is shown with the words that matched and where, the pattern or source behind it, and the question or check to apply, and with nothing else: no severity, no confidence, no statement about the measure, and no field in which such a statement could be written. It is never counted among the findings, and its marks in the measure's text stay off until a reader turns them on. The path runs one way. A cue that is examined and found to matter becomes a finding carrying its own evidence; a finding that cannot be supported is dropped, never softened into a cue. (Added November 14, 2026, by decision D29 in `docs/decisions.md`, after the merge pilot could not agree whether a stated corruption risk factor is evidence of a failure pattern. It is not. It is a cue.)

3.18 A case the tool reports is a dated account of what a court did, never a statement of what the law is now. It is shown with the year, and with the court and citation as the record gives them, and the tool adds nothing from its own knowledge. Where a pattern or a finding needs the case's rule to be current, that rule is a statement of law and goes through the check in rule 3.9 against a modern authority, and the status of that check is shown with it. A case whose record is flagged as possibly out of date says so where it is shown. A pattern itself carries no claim about today's law: a bill that repeats a mechanism courts once struck down is reported as repeating the mechanism, with the check question and the fix, and not as unlawful. (Added November 14, 2026, decision D31, when forty records of early cases voiding acts entered the merge. It follows rule 3.17: the weaker thing is shown as the weaker thing, and nothing the tool shows lets a dated case be read as current law. It governs what the tool shows and what the merge writes, not the original source files, which are never edited, so where an original entry names a case with no year the merged entry supplies the year from the record or from the authority, and says the year is not recorded where none can be found. The 147 candidate patterns in `knowledge-index/existing_patterns.json` are the first instance: their `src` field names the cases a pattern was found in and carries no year.)

## 7. Writing

7.1 Plain language must make sense to someone with no familiarity with policy, at about a 7th grade reading level. (Turns 50, 88)
7.2 Every sentence is complete and understandable on its own to someone who has not read the bill. No clipped, abbreviated or cryptic phrasing. (Turns 59, 67)
7.3 Plain language uses the plain statement style. The professional version uses the formal analyst style. The style guide applies to everything the tool generates for any new bill. (Turns 61, 65, 67)
7.4 No internal nomenclature (for example "family") in anything a user reads. (Turn 50)
7.5 The plain-language view carries only what a non-professional needs. (Turn 90)
7.6 No detail is repeated across tabs. (Turn 84)
7.7 Published material is professionally drafted, with no working notes. (Turn 110)
7.8 No em dashes.

## 8. Interface

8.1 Elegant, not busy. Remove extraneous directional text and labels; an arrow is enough where an arrow will do. (Turns 69, 78, 84)
8.2 Interaction cues follow researched best practice, so users can tell what can be opened or acted on. (Turns 16, 26)
8.3 The look must be formal and polished, not generic AI-generated styling. (Turn 16)
8.4 Long explanations read as paragraphs, not fragments. (Turn 80)
8.5 A weaker claim looks weaker. A cue (rule 3.17) is set in body text under its own heading below the findings, with no badge and no card, and its marks in the measure's text appear only when a reader asks for them. In plain language it carries the matched words and the pattern behind them, not the library's check question, which is written for an analyst and would fail rule 7.1. (Added November 14, 2026, decision D29.)
8.6 A case is labeled with its year wherever a reader sees it, in the findings, in the bigger picture and in a pattern's own entry, so the date comes before the holding. A case the record flags as possibly out of date carries that flag in plain words next to it, not in a footnote. Where the year cannot be found, the tool says the year is not recorded rather than showing the case undated. (Added November 14, 2026, decision D31. See rule 3.18 for why the original files are not edited to satisfy this.)
8.7 A drafting note looks like a note. A drafting note is a rule from a drafting manual or style authority that a measure's wording does not follow, where no consequence is claimed. It is shown only to the professional reader, under its own heading, with the rule it rests on and the authority that states it, and with nothing else: no severity, no confidence, no claim that the measure fails, and no field in which such a claim could be written. It is never counted among the findings. A drafting note whose breach is shown to change an outcome is not a note at all: it is a finding, and it carries its own evidence (rule 3.15). (Added November 14, 2026, decision D39, which amended D15 so that these rules are read rather than only collected. The structure is rule 3.17's, pointed at a different purpose.)

## 9. Planning and process

9.1 Plans are detailed and robust enough to drive a build-out later, not overviews. They are written step by step, in full, and never abbreviated or summarized to save space. Anything that is a proposal rather than an agreed decision is marked as one. (Turn 285)
9.2 For each feature, state how often it is used, how users come to know of it, and its cost. (Turn 294)
9.3 Show the thing working rather than describing it. (Turn 52)
9.4 Do the operational steps directly (open the right page, overwrite or delete files) rather than handing them to the user. (Turns 118, 120)
9.5 Opus does every kind of work on this project, mechanical work included. A cheaper model is used only where the project lead agrees to it for a named batch of work, and the reason is recorded with it. Comprehensiveness is never reduced to save compute either way. (Project lead, November 13, 2026, decision D20 in `docs/decisions.md`. This replaces the original rule, which read: "Use lower-compute agents for mechanical work and reserve the strongest model for analysis and checking, without reducing comprehensiveness." Turns 133, 208.)
9.6 Plans and work are saved where they can be picked up later, and backed up out of temporary workspaces. (Turns 294, 296)
9.7 Every plan, spec and instruction is written explicitly and in full, so it can be carried out by someone who has not seen the conversation behind it, including Claude working from a different account. Terms are defined where first used, files are named with where they live, decisions say who made them and when, and proposals are marked as proposals.

9.8 The codebase is Claude's to change. Refactors, deletions, cleanups, simplifications and renames are implementation details and Claude's judgment: they are done and then reported, not proposed and waited on. What the tool does and the order it is built in, the content of the knowledge index, the source texts, the feedback evidence, the decisions log and the strength of the checks are outside this. (Project lead, November 13, 2026, decision D21 in `docs/decisions.md`, which lists each exception and why.)
9.9 Where a judgment in a helper agent's brief resists being stated as a rule, it is taught by worked examples instead, and the rule is not written. A rule that names the parts of a judgment gives two careful readers a vocabulary for defending opposite answers, and they diverge on cases they would otherwise have agreed on. Examples carry the same distinction without that, because an example is a decision and not a test anyone has to apply. A brief is also all a helper agent has, so no example reasons from a rule the brief does not contain. Before a judgment is written as a rule, the rule is measured the way the pilot measured this one: two blind runs over the same records, with and without it. (Added November 14, 2026, decision D33 in `docs/decisions.md`. Close-match rule 8 of the tagger brief named the three kinds of clause a pattern's description can hold and said which two a record had to show. On the same twenty records the two runs disagreed on the pattern match for 7 with the rule and 2 without it. The rule was removed and its four worked examples were kept.)
