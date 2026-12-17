# M0 work plan: merge the knowledge index into the pattern library

Written November 13, 2026 by Claude at the direction of the project lead (Jamie Joyce). It is written so that a Claude session on a different account, with no memory of the conversation behind it, can carry it out from this file alone. Read `CLAUDE.md`, `docs/working-principles.md` and `docs/decisions.md` first.

**Status.** The order of work in this plan was decided by the project lead on November 13, 2026 (decisions D8 to D11 in `docs/decisions.md`). The details of each pass are Claude's design. Section 12 records the project lead's answers on three points. The pilot in section 11 was started on November 13, 2026.

## 1. Purpose

The 66 sources were read for one reason: to find new loophole and failure patterns, and to add detail to the patterns the tool already has (`docs/working-principles.md`, rule 2.2). The reading is finished. It produced 13,670 checked records in `knowledge-index/records.jsonl`. None of them has yet been joined to the pattern library, which still holds the same 331 patterns as before the reading (`knowledge-index/existing_patterns.json`).

This plan joins the two. When it is done:

1. Every one of the 331 patterns is still present and carries what the sources add to it: more cues, more check questions, fixes, real cases, and a citation to each source passage.
2. New patterns found in the sources are in the library, each traced to the records that support it.
3. Records that are not patterns but are useful techniques are in a techniques index.
4. Every statement of law the library carries is either checked against a modern authority with a quoted passage, or is marked as not yet checked and cannot be shown as law.
5. The evaluation set and the pattern library point to each other.
6. The instructions for each kind of work are saved as agent briefs, with test examples, so the same work can later be run by agents inside the tool.

## 2. How this changes the roadmap's order

`docs/roadmap.md` lists M0 steps 5 to 9 in this order: review every record for current law (5), resolve cleanup flags (6), label state material (7), remove duplicates (8), merge into the 331 patterns (9). Step 5 says it "runs before any merging".

On November 13, 2026 the project lead decided to put the merge first (decision D8), because reviewing all 13,670 records for current law before any merging delays the purpose of the reading and builds something the reading was not for. The five steps are still all done. They are done inside the merge, in the passes below, in this way:

| Roadmap step | Where it happens in this plan |
| --- | --- |
| 5. Current law | Pass 5. Checked at the point of use: a statement of law is checked when it is about to enter a pattern or a technique, not across the whole index first. The safeguard is unchanged: nothing unchecked can be shown as law (pass 7, test 6). |
| 6. Cleanup flags | Pass 1 and pass 2. The 330 misuse notes on records that are not loopholes are read as candidate patterns, which is what the roadmap asks. The 39 pattern-group guesses, the 30 check questions not written as questions, and the repeated federal-relevance sentences are resolved when each record is tagged or merged. |
| 7. State material | Pass 1 tags each record as state-only, not state-only, or unsure. State-only records are kept, labeled, and left out of the federal library's default build. |
| 8. Duplicates | Pass 4. Duplicate records link to the same pattern, and one is marked as the copy of the other. Nothing is deleted. |
| 9. Merge | Passes 1 to 7. |

Step 12 (the evaluation set) runs alongside, as section 9 describes (decision D10).

## 3. Terms used in this plan

- **Record:** one line of `knowledge-index/records.jsonl`: one rule, technique, failure mode or finding, with the source passage behind it.
- **Pattern:** one entry in the pattern library: a named way a bill's wording can fail its purpose, with the cues that reveal it, a check question, and a fix. Example: `shall-may-ambiguity`.
- **Pattern group:** the library's grouping of patterns. There are 19 today (for example definitions, enforcement, timing). The interface never shows the internal word for this (`docs/working-principles.md`, rule 7.4).
- **Technique:** a record that is not a failure pattern but tells an analyst or drafter how to do something: a drafting rule, a best practice, a way of examining a bill.
- **Statement of law:** a sentence that says what the law is or how courts or Congress apply it.
- **Finding:** a dated observation about how Congress, agencies or courts actually behave, for example a survey result. It is not law and not a pattern.
- **Mechanism phrase:** a short neutral phrase naming how a loophole works, written so that two records describing the same mechanism get the same phrase. Example: "deadline runs from party-controlled document date". The evaluation sizing study introduced these.
- **Helper agent:** a separate Claude run that Claude starts inside a session to do one batch of work. Every helper agent runs on Opus, the tagging pass included (decision D20, November 13, 2026, and decision D30, November 14, 2026, in `docs/decisions.md`). D22 had put tagging on Sonnet; D30 moved it back.
- **Brief:** the fixed instruction file a helper agent is given.
- **Wave:** a group of record types taken through all the passes together, so that results arrive in order of value and not all at the end.

## 4. What already exists (measured November 13, 2026)

1. **The pattern library:** 331 patterns in 19 groups. Each has an id, a name, a group, how it is detected (in a word, in the structure, in something absent, from outside the text, or from the process), a plain description, cues, a fix and a check question. 14 are conflict-of-interest patterns.
2. **The records, by type:** interpretive_rule 3,873; empirical_finding 2,543; method_or_lens 2,079; drafting_principle 1,477; best_practice 1,015; procedural_constraint 907; loophole 794; conflict 568; red_flag 414. Total 13,670. The type `conflict` does not mean conflict of interest. The reading instructions (`enrichment/SPEC.md`) define it as "conflict or disagreement": the source disagrees with another authority, or practice differs between the House and Senate or has changed over time. Conflict-of-interest material is spread across the other types and is found by its content, not by this type.
3. **Pattern groups in the records:** 9,578 records name one of the 19 existing groups. 4,092 name a group the library does not have, in 449 different wordings, many of them near-duplicates of each other ("legislative history", "legislative history reliability", "legislative history and its reliability").
4. **The evaluation sizing study** (`evaluation-set/trial-2026-11-12/sizing/`) already labeled every loophole and red-flag record, 1,208 in all, with Sonnet. For each it recorded the closest existing pattern or "novel", a mechanism phrase, whether the record can be planted in a test bill, whether it names a real case, and a difficulty. Its results:
   - 452 records were matched to 119 of the existing patterns.
   - 756 records were labeled novel: no existing pattern was close. This is the largest single pool of candidate new patterns.
   - 177 can be planted in a test from the text alone, 61 more if outside law is supplied, 970 cannot. A blind Opus audit of 95 found the "no" label wrong for 7 of 60 sampled, so some plantable records are hidden in the 970.
   - The 238 plantable records were grouped into 143 distinct mechanisms (`clusters.json`).
   - Limits: one labeling pass by Sonnet, audited only for the plantable question. The pattern matches and the novel labels have not been audited.
5. **Other measured counts:** 1,123 records carry a fix the source itself gives, and 452 carry a fix the reader proposed. 4,598 carry cues in the source's own words. 12,876 carry check questions. 776 carry a wording hint of state-only material. 9,307 carry a note from the original reader that the record may be out of date.
6. **The cleanup flags:** 426, listed in `knowledge-index/AUDIT-fields.txt`. Of these, 330 are misuse notes on records that are not loopholes.
7. **The duplicate notes:** `knowledge-index/CONSOLIDATION-NOTES.txt` lists the known overlaps at the boundaries between reading sections.

## 5. Where each record goes

Every record is given one or more roles. No record is dropped: a record with no better role is kept under "other" with the reason.

| Role | What it means | Where it ends up |
| --- | --- | --- |
| `pattern_evidence` | The record describes a way a law fails its purpose by a mechanism a federal bill could repeat, or adds a cue, case, check or fix for one. The test is whether the mechanism could recur in a bill, not where the source found it: a failure described in judge-made law, in another country's law, or as a policy outcome counts (decision D16). | Linked to one or more patterns, existing or new. Each carries a level: `text` or `bigger_picture` (decision D17). |
| `cue` | The record names something to watch for in a bill and the question to ask about it, but describes no failure: a phrase that has caused trouble elsewhere, or a factor the source says makes a failure more likely. Two tests, and both must hold: the record states no failure mode and gives no fix, and what it offers is a thing to look for rather than an account of something going wrong. | Attached to the patterns whose check it sharpens, as a surfacing cue in `added_cues`. Shown under working principle 3.17: the matched words, the pattern behind them and the question, and nothing that states anything about the measure. Never `pattern_evidence` on its own (decision D29). |
| `technique` | The record tells an analyst or drafter how to do something. | The techniques index (decision D9). |
| `statement_of_law` | The record says what the law is. | The rule library, after the check in pass 5. Until checked it cannot be shown as law. |
| `finding` | A dated observation about how institutions behave. | Kept as context with its date, attached to the patterns or techniques it bears on. |
| `disagreement` | The source disagrees with another authority, or reports that practice differs or has changed. Most records of type `conflict` have this role. | Kept as context on the pattern, technique or rule it bears on. In pass 5 it is a sign that the law on that point may be unsettled, so the rule must say so. |
| `other` | None of the above. | Kept, with the reason. |

A record can hold more than one role. A canon of interpretation, for example, is a statement of law, and it can also be evidence for a pattern (wording that triggers the canon against the drafter's intent).

## 6. What is built, and where it is stored

Nothing in `records.jsonl` or `existing_patterns.json` is edited. `existing_patterns.json` stays as the unchanged original, and a test holds every one of its 331 patterns in the new library with its original fields intact.

1. `knowledge-index/merge/tags.jsonl`: one line per record, from pass 1.
2. `knowledge-index/merge/candidate-patterns.json`: the proposed new patterns and new groups, from pass 3, with the record ids behind each, and `knowledge-index/merge/candidate-patterns-summary.md` beside it, which is the version the project lead reads.
3. `knowledge-index/merge/links.jsonl`: one line per link between a record and a pattern or technique entry: `record_id`, `target_id`, `target_kind` (pattern or technique), `adds` (which of: cue, check, fix, case, exception, condition, finding, law), `duplicate_of` (another record id, or empty), `linked_by` (model and date), `reviewed` (verdict, pass 6).
4. `knowledge-index/pattern-library.json`: the merged library, written by a build script from items 1 to 3 and the original 331. For each pattern it holds the original fields unchanged, plus added fields:
   - `sources`: for each linked record, the record id, the source, the locator and one quote, so the tool can cite it.
   - `cases`: real statutes, court cases or documented episodes where the pattern occurred, each as the record states it. Never invented. Every case carries its year, and a case from a record flagged as possibly out of date carries that flag, because a case is a dated account of what a court did and not a statement of what the law is now (working principles 3.18 and 8.6, decision D31). A case a court decided against the statute does not put a claim about today's law into the pattern: a pattern has no field for one, and where its rule is needed it is a statement of law in `law`, with its pass 5 status.
   - `added_cues`: cues from the records, each marked as the source's own words or the reader's. A cue carries `surfaces`: true when the interface may raise it on its own, which is how a record with the role `cue` reaches a reader. A surfacing cue also carries the question to show and the record behind it, and it carries no field in which a statement about any measure could be written (working principle 3.17). The first of these are the three Seidman corruption risk factors in `knowledge-index/merge/candidate-cues.json` (decision D29).
   - `added_checks`: further check questions.
   - `fixes`: each fix marked as the source's own fix or the reader's proposal. The tool offers the source's fix first.
   - Standard links are not part of a pattern entry. A standard link joins a record that states a drafting rule to a pattern that a breach of the rule would produce, where the record describes no failure. The project lead's decision of November 13, 2026 (D15 in `docs/decisions.md`) kept these links and never referenced them. **D39 of November 14, 2026 superseded that**: the library reads them now, as drafting notes for the professional reader. A drafting note carries the rule in the source's own words with its authority and locator, carries no severity, makes no claim that a measure fails, and is never a finding (working principle 8.7). Pass 4 writes them into the pattern entry's `drafting_notes`, which is where they live; nothing is kept in a separate file. A pattern entry cites a record **as evidence** only when the record describes the failure itself or adds a cue, check, fix, case, exception or condition to it, and a drafting note is not evidence.
   - `tradeoffs`: reasons a drafter might keep the wording, where a source gives them. Vagueness is not a risk by rule (`docs/working-principles.md`, rule 3.3). Never invented (rule 3.2).
   - `law`: statements of law the pattern relies on, each pointing to a rule in the rule library, with its check status.
   - `findings`: dated context.
   - `eval`: mechanism phrases and evaluation test ids tied to the pattern (section 9).
   - `level`: `text` when the failure can be seen in the bill itself (its words, its structure, or something it omits), or `bigger_picture` when the failure would remain even if the bill worked exactly as written: it lies in what the policy leaves untouched in the wider issue, or in how people, firms or governments respond. The tool reports text-level patterns as findings and bigger-picture patterns in the Bigger Picture section (decision D17).
   - `provenance`: where each linked failure actually arose: a federal statute, a state statute, judge-made law, another country's law, or a policy outcome. Material from outside the United States is used only as an illustration of a type of failure, never as a drafting norm or a statement of law.
   - `scope`: federal, or state-only.
   - `origin`: original; or new from the sources; or inferred by a reader and not yet supported by a source; or new, found in analysis, for a pattern first seen while a measure was being analyzed rather than in a source that was read. A pattern with that last value still names the documented case in enacted law that it rests on, and carries no record ids, because no record produced it. The first of these is `cross-reference-rot` (decision D25, November 14, 2026).
5. `knowledge-index/techniques.json`: the techniques index. Each entry: an id, a name, what the technique is for, the steps or the rule in full, when it applies, the source records with locators and quotes, and any statements of law it relies on.
6. `knowledge-index/current-law/topics/<topic-id>.json` and `sources/authorities/<short-name>.txt`: the rule library and the saved text of each modern authority, as pass 5 describes.
7. `knowledge-index/agents/<name>/`: one folder per kind of agent (tagger, clusterer, merger, law-writer, law-checker, reviewer). Each holds `BRIEF.md` (the instruction), `input.schema.json` and `output.schema.json` (the exact shape of what goes in and comes out), and `examples/` (at least ten worked inputs with the right outputs, used as a test before a brief is used at scale and again whenever it changes).

Wording rule for everything written into the library: subject-agnostic, as instructions that apply to any bill (rule 2.4). No detail from a record is cut to save space (rule 2.3): the library entry may summarize, but every linked record stays attached in full.

## 7. The order of the waves

Each wave goes through passes 1 to 7 before the next wave starts, so the library improves wave by wave and each wave's lessons correct the briefs for the next.

| Wave | Record types | Records | Why in this position |
| --- | --- | --- | --- |
| 1 | loophole, red_flag | 1,208 | These are the failure patterns themselves. All 1,208 already carry sizing-study labels. |
| 2 | drafting_principle, best_practice | 2,492 | Each drafting rule implies a failure when it is broken, and most are techniques. |
| 3 | method_or_lens | 2,079 | Mostly techniques. Fills the techniques index. |
| 4 | interpretive_rule, procedural_constraint, conflict | 5,348 | Mostly statements of law, and the disagreements about them. Heaviest use of pass 5. The 330 misuse notes are concentrated here. |
| 5 | empirical_finding | 2,543 | Context for patterns and techniques already merged. |

## 8. The passes

Every pass saves its output to the repository as it goes, so a session that stops is picked up by the next. Every pass ends with a check that must pass before the next pass begins.

### Pass 0. Prepare (no model; scripts)

1. Write `knowledge-index/tools/merge_worklist.py`. For each record it writes a short view: `record_id`, `source_id`, the source's year, `type`, `title`, `family` (the existing group or the proposed new one), `source.statement`, `source.failure_mode`, `source.exceptions`, `source.cues`, `source.fix`, `reader.fix`, `reader.note`, `currency_flag`, `federal_applicability.level`, any cleanup flag from `AUDIT-fields.txt`, and, for the 1,208 records the sizing study covered, its labels. Quotes and examples are left out of the view to keep it short; they stay in the record.
2. The script writes the pattern list the agents match against: each pattern's id, name, group, how it is detected and plain description.
3. It splits each wave into batches of 80 records, grouped by source and in source order. 13,670 records make about 171 batches.
4. Write the six agent folders in section 6, item 7, with briefs, schemas and examples. The examples for the tagger are drawn from records Claude (Opus) tags by hand first.
5. **Check:** every record id is in exactly one batch. Each brief passes its own examples when run by the model that will use it.

### Pass 1. Tag every record in the wave (Opus; one task per batch)

For each record the tagger answers, and nothing more:

1. **Roles** (section 5): one or more.
2. **Level:** for a record with the role `pattern_evidence`, `text` or `bigger_picture` (section 6, item 4).
2b. **Risk factors are cues.** Where the source says that some feature of a programme makes a failure more likely, without saying what fails in the words of a law or how the wording produces it, the record gets the role `cue`, is linked with `adds: ["cue"]` to the patterns whose check it sharpens, and does not get `pattern_evidence`. A risk factor the source does tie to a mechanism in a law's wording is ordinary pattern evidence (decision D29, November 14, 2026).
2a. **Patterns:** up to three existing pattern ids the record supports, each with what it adds (cue, check, fix, case, exception or condition). A drafting rule that describes no failure is recorded as a standard link, which becomes a drafting note for the professional reader and never evidence (section 6, item 4, and decision D39). Or "novel" with a mechanism phrase. For the 1,208 records the sizing study covered, the tagger sees the earlier answer and either keeps it or changes it with a reason.
2c. **A struck-down statute is read for its mechanism.** Where a record reports that a court held an act void or unconstitutional, the tagger asks what the legislature did, not what the court held. If the record states the act in terms a federal bill could repeat, the record has the role `pattern_evidence` and the decision is a case it reports. If the record is a bare holding with no mechanism, it has `statement_of_law` alone. The doctrine having moved since is not a reason to refuse the record: `changed_since_source` carries that warning. This applies decision D16 to the class, and is close-match rule 7 of the tagger brief (decision D31, November 14, 2026).
3. **Technique:** if the role applies, a short phrase naming the technique.
4. **Statement of law:** if the role applies, the legal question in a short phrase and the rule as the record states it in one sentence. The tagger does not say whether the rule is still law. That is decided only in pass 5, against a quoted authority, never from a model's memory (rule 3.10).
5. **State-only:** yes, no or unsure.
6. **Plantable in an evaluation test:** yes, needs outside law, or no, using the wording of `evaluation-set/trial-2026-11-12/sizing/INSTRUCTIONS.md`. Asked only for records with the `pattern_evidence` role that the sizing study did not cover.
7. **Cleanup flag, if the record has one:** how it is resolved (the group it belongs to; the check question reworded as a question; the misuse note marked as reader inference and kept word for word).

Model: Opus, for every wave and every source (decision D30, project lead, November 14, 2026). This line has moved four times and the history matters, because the check under it was designed around one of those answers. The plan's first version used Sonnet for waves 1 and 4 and for the six pre-1925 sources and Haiku for the rest. D20 moved the whole pass to Opus. D22 moved it back to Sonnet as the one named batch its exception allowed. D30 moved it to Opus again, and no batch of cheaper-model work is agreed now. Haiku is not used.

**Check:** a script confirms every record in the wave has a valid tag line. A second Opus agent tags a random sample of 150 records per wave without seeing the first tags. The comparison (`knowledge-index/tools/compare_tags.py`) is made role by role. Where the two disagree on whether a record has the role `pattern_evidence`, `cue`, `statement_of_law` or `technique` for more than 10 percent of the sample, or on the pattern match for more than 15 percent, the brief is corrected, its examples are extended with the disagreements, and the wave is re-tagged. The roles `finding`, `disagreement` and `other` are reported without a limit, because nothing later in the merge turns on them alone. (The first version of this check required the two whole sets of roles to match on 95 percent of records. The pilot showed that measure treats a difference in a minor role the same as a difference that matters, and it was replaced on November 13, 2026.)

**What the check measures now, and what it no longer measures.** Until November 14, 2026 the tagger was Sonnet and the sample was re-tagged by Opus, so a disagreement could come from the brief or from the weaker model, and the check was the thing that made a cheaper tagger safe (decision D22). With both runs on Opus (decision D30) that is gone. The check now measures one thing: whether the brief determines the answer. Three consequences, and they are Claude's implementation decisions, not the project lead's:

1. The limits are unchanged, at 10 percent for the roles and 15 percent for the pattern match. Two runs of one model agree more often than two models do, so the same number is a weaker guard against a model's own blind spot and a stronger signal when it does trip: a disagreement that survives sameness of model is almost certainly ambiguity in the brief. Tightening the limits to compensate would mean inventing a figure with nothing to calibrate it against.
2. The checker's independence now has to come from its context, because it no longer comes from its model. It works blind, and its folder holds only the brief, the schema, the pattern list, the examples and its batch, with no sight of the first tags, the earlier rounds or this plan.
3. Every round's report says which models the two runs used. A passing number from a same-model comparison must never be read later as cross-model evidence.
4. **A cross-model sample runs beside it as a diagnostic, and never gates.** Round 4 of the pilot is the reason, and it is worth stating in full because it is the clearest thing the pilot has produced. Round 4 passed the same-model check easily: the two Opus runs disagreed on `pattern_evidence` for 3 of 60 records, 5 percent against a limit of 10. The same 206 records had been tagged by Sonnet in round 3, so the cross-model comparison could be made for nothing, and it disagreed on 29 of 206, 14 percent, and on 20 of the 80 loophole records, 25 percent. The same-model check could not see any of that. So from wave 1 on, a cheaper model also tags the sample, and the two comparisons are reported side by side. The cheaper run is a diagnostic only: it does no work that enters the merge, it corrects nothing on its own, and a figure it produces never re-tags a wave. What it does is tell the difference between a brief that determines the answer and two runs of one model agreeing with each other, which the main check stopped being able to do when tagging moved to Opus (decision D30). This addition is Claude's call under "The project lead decides" item 8 in `CLAUDE.md`, which puts the strength of a check with Claude; it does not touch D30, which decides who does the tagging and not who audits it. What caused round 4's 25 percent is now known and settled: forty of the eighty loophole records report a court voiding an act, the brief had not named that class, and decision D16 had already answered it. Close-match rule 7 and substep 2c above say so (decision D31). The diagnostic stays, because it is what found the split.

**Open point: a cue that no pattern's check is sharpened by.** Two round 4 agents that could not see each other found the same hole in close-match rule 6: a risk factor sometimes sharpens no pattern's check, and both left `patterns` empty rather than stretch to a link, which is right. But a cue reaches a reader only through the pattern it hangs on, so a cue with no pattern is recorded and then never shown. Whether such a whole-bill cue gets a route to a reader, and what it would look like, is decided when the library build is written in pass 7. Until it is, pass 7 must not claim a surface that does not exist.

### Pass 2. Resolve the pattern matches (Opus; one task per pattern group)

Pass 1 proposed the matches from a short view of each record, one batch at a time. Pass 2 judges
them with the full record and every record proposed for the same pattern side by side, which is the
only reason the pass exists: a match that looks right alone can be wrong once the pattern's other
candidates are visible, and a pattern the batch tagger never considered can be obvious when its own
records are together.

1. **The unit is one pattern group.** `knowledge-index/tools/pass2_tasks.py` reads the wave's tag
   files and writes one task per group to `build/merge/pass2/`, each holding, for every pattern in
   the group, the full library entry and the full record behind every proposed match. It also
   writes `all.json`, every group in one file, and `index.json`, which says what went where.
2. **The agent** is `knowledge-index/agents/resolver/`: `BRIEF.md`, `input.schema.json`,
   `output.schema.json`, and `examples/` holding three worked groups with thirteen links and their
   verdicts. The worked examples come from different groups than the work, so no agent is ever
   writing out an answer key it was handed (a fault the pass 1 pilot had and its agents reported).
   This holds for the resolver and not for every agent: the clusterer's and the merger's examples
   do overlap the live work, in records and in pattern ids respectively, and each overlap is
   recorded where it happens, in pass 3 substep 1a and in pass 4 item 11.
3. **Two questions, not one.** An evidence link asks whether the record describes the same
   mechanism as the pattern, matched on mechanism and never on topic. A cue link, which is a link
   whose `adds` is exactly `["cue"]`, asks instead whether the cue would sharpen that pattern's
   check question (decision D29). A cue is never confirmed merely to give it a route to a reader.
4. **A rejection keeps the record.** A rejected evidence link carries a mechanism phrase, which is
   what sends the record to the novel pool for pass 3 to read as a candidate new pattern. A
   rejected cue link names the pattern whose check it does sharpen, or `whole-bill` where none
   does. The checker refuses a rejection that carries neither, because that is how a record would
   be lost.
5. **What the agent may add.** Up to two patterns from its own task that the record also matches in
   full and pass 1 did not propose. Nothing outside the task, and nothing it would call a close or
   nearest fit.
6. **Standard links are not judged in this pass.** A standard link joins a record stating a
   drafting rule to the pattern a breach of it would produce. `index.json` counts them so the
   number is not lost, and the resolver's brief tells it to report one if it ever sees one. The
   first reason for leaving them out was D15, that the library never reads them, and D39 retired
   that reason: the library reads them now, as drafting notes. They stay out of this pass because
   the judgment a standard link needs is the same one pass 4 makes, with the record, the pattern
   and the note it would write all in front of it, so a verdict here would be the same judgment
   made twice and paid for twice.
   **What that left, and how it was closed.** Pass 4's check required a drafting note for every
   standard link and for nothing else, so a merger that judged a standard link wrong had nowhere
   to put that judgment. Closed on November 16, 2026, before wave 1's pass 4 ran: the merger's
   output carries `rejected_standard_links`, each entry naming the record and the reason, and
   `check_merge.py` now wants a note for every standard link the merger did not reject and
   refuses a rejection with no reason, a rejection of a record that is not a standard link of
   that pattern, a link both rejected and noted, and, as before, a note quietly dropped.
7. **Check:** `knowledge-index/tools/check_verdicts.py` confirms that every link in the task has
   exactly one verdict, in order, with a reason, and that every rejection carries what it needs.
   This is the plan's original check for this pass, enforced by a script.
8. **A blind second opinion runs beside it, and does not gate.** A separate Opus agent judges the
   same links without seeing the first verdicts, and `knowledge-index/tools/compare_verdicts.py`
   reports how often the two differ. No limit is set, because none has ever been measured for this
   pass; the figure is reported so that a limit can be set from evidence rather than invented. This
   addition is Claude's call under "The project lead decides" item 8 in `CLAUDE.md`. Pass 1's pilot is
   the reason: its gating check passed while a 25 percent split sat underneath it, and the only way
   that was found was a second run nobody had planned to make.

### Pass 3. Find the new patterns (Opus; then the project lead)

This pass ends with a list the project lead approves, so everything it produces has to be readable
by someone who has not seen the records, and every part of a proposed pattern has to be traceable
to the record it came from.

1. **The novel pool** is every record carrying a mechanism phrase no pattern covers: from pass 1's
   `novel_mechanism`, and from a pass 2 verdict that carries one. `knowledge-index/tools/pass3_task.py`
   gathers it and writes one task to `build/merge/pass3/`, holding the full record behind every
   phrase, plus all 331 existing patterns and the 19 existing groups so the agent can tell a new
   pattern from one that exists under another name.

1a. **At wave scale the pool does not fit one task, so the pass runs in three stages** (Claude,
   November 16, 2026, an implementation decision under "Claude decides" of
   `CLAUDE.md`, which leaves how a pass is run to Claude). The pilot's pool was 63 records and
   fitted easily. Wave 1's is **523 once pass 2's verdicts are counted**, carrying 560 mechanism
   phrases, which `pass3_task.py` writes as 1.7 MB, roughly 440,000 tokens of full records, well
   past one agent's context. (455 of those come from pass 1's tags alone; pass 2 adds the rest,
   including 41 records whose only phrase comes from a link pass 2 **confirmed**, where the
   phrase is the half the matched pattern does not cover.) Splitting it arbitrarily would
   defeat the pass, whose whole reason is that one reader sees everything at once.

   The three stages each keep that property, at the level of detail each needs:

   - **Stage A, partition.** The agent is `knowledge-index/agents/partitioner/`: `BRIEF.md`,
     both schemas, and `examples/` holding a worked pool of twelve records with a good partition
     of it. **The example records come from the pilot's pool, which shares no record with any
     wave's**, so no agent is handed its own answers.
     `knowledge-index/tools/pass3_partition.py` writes the whole pool in
     a compact form for one agent: one line per record with its id, its mechanism phrases, its
     title, its group and its source, plus the 331 pattern lines. The same tool turns the
     partition the agent writes back into one clusterer task per bucket, and refuses a partition
     that loses a record, duplicates one, invents one, or hands the clusterer a bucket too large
     to fit, rather than writing tasks quietly.
     That is 302 KB for 523 records against 1.7 MB for the full task, so it fits with room to
     spare. It writes
     buckets of 50 to 80 records that plausibly bear on the same small number of patterns, and
     names every record it was unsure about with the other bucket it might belong to. **The
     partition does not have to be right, only safe.** Putting unrelated records together costs
     nothing, because stage B separates them. Splitting a true cluster loses a pattern, so the
     agent is told to err toward keeping plausibly related records together.
   - **Stage B, cluster.** The existing clusterer agent runs once per bucket, unchanged, with the
     full records for its bucket only. Its brief, schemas and worked examples are not touched.
     Buckets run in parallel.
   - **Stage C, reconcile.** The agent is `knowledge-index/agents/reconciler/`: `BRIEF.md`, its
     output schema, and `examples/` holding a small worked wave of eight proposals whose records
     are invented, so no agent is handed an answer and nothing of a source is committed.
     `knowledge-index/tools/pass3_reconcile.py` gathers every bucket's proposals into one task,
     carrying the 331 library patterns as well, because a proposal can duplicate one of those as
     easily as another proposal, and refuses a reconciliation that loses a proposal or a record.
     One agent reads every proposal from every bucket, with no records:
     a proposal is short, so a hundred and more of them fit in one context. It merges proposals
     that are one pattern, splits one that covers two, and acts on the records stage B flagged as
     belonging to another bucket. This restores a single view over everything at the level where
     duplication between buckets would otherwise survive.

   **Why not a simpler partition.** By family would need no agent and is reproducible, but the
   family on a record is the extractor's unaudited guess, and two records of one mechanism in
   different families would be split with nothing to recover them. Overlapping windows with a
   merge at the end leaves no agent seeing the whole pool at any point. Running the buckets in
   sequence, each told what the earlier ones proposed, was considered and dropped in favour of
   stage C: it serialises seven agent runs to avoid duplicates that one cheap agent can merge
   afterwards, and it makes each bucket's result depend on the order the buckets happened to run.

   **Two ways of pointing stage C at the likely duplicates were tried on wave 1 and neither
   discriminates, which is recorded so nobody builds on them again.** Using the second partition,
   flagging proposal pairs whose records the other reader grouped together, flagged 1,331 of
   about 18,000 cross-bucket pairs even when every record of both proposals fell inside one
   shared bucket, because that reader's buckets hold about 58 records each. Word overlap fails in
   the other direction: only two pairs of 204 new-pattern proposals scored above 0.15, because
   the readers named the same ideas differently. So stage C reads every proposal, which is what
   the stage is for, and the task carries the thirty highest-overlap pairs as a place to start
   and nothing more.

   **What is measured.** Stage A runs twice, blind, and `pass3_partition.py compare` reports how
   often a pair of records lands in the same bucket in both, which is the measure the pilot used for the
   clusterer (99.6 percent of record pairs). Stage C runs twice, blind, on the same proposals.
   Both are reported and neither gates, because no limit has been measured for either.
2. **The agent** is `knowledge-index/agents/clusterer/`: `BRIEF.md`, both schemas, and `examples/`
   with a worked pool of seven records, the right proposals and the summary written for the project
   lead.
   **Five of those seven records are inside wave 1's own pool, which is a fault and not a
   design.** The seven were chosen when the pool was the pilot's 206 records; wave 1 draws on
   1,082 records from sources the pilot never touched, and nobody re-checked before it ran. So
   for five records of 523 the agent could read its own answer, four of them in one bucket. A
   clusterer agent found it by noticing a record in both files, and this sentence used to claim
   the opposite. `tests/test_pass3_partition.py` now fails if any worked-example record falls in
   **any** wave's pool, so wave 2 is checked before it runs rather than after, and the five are
   named there so a sixth cannot appear quietly. The affected proposals are flagged where pass 3's
   output is recorded; they are not wrong, because the example's answer is the adjudicated one,
   but they are not independent work either.
3. **The phrases are a starting point and not the answer.** They were written by agents that saw one
   batch at a time. Two records with the same phrase can be different failures and two with
   different phrases can be one, so the full records are read wherever two phrases are close. This
   is the whole reason the pass exists.
4. For each group the agent proposes one of three things, as before: a new pattern, a detail to add
   to an existing pattern, or no pattern with the reason. A group may hold one record: a single
   record describing a real mechanism no pattern covers is worth a pattern, and forcing it in with
   something it does not match would lose it.
5. **Nothing is invented.** Every element of a proposed pattern names the record it came from.
   `cues` and `fix` are left empty where the records give none, and a pattern with a cue or a fix
   that traces to no record is refused by the check. A pattern supported only by a reader's
   inference carries `origin: inferred, not yet supported by a source`, because the project lead
   treats that kind differently.
6. New groups are proposed only where a new pattern fits none of the nineteen.
7. **Output:** `knowledge-index/merge/candidate-patterns.json` and `candidate-patterns-summary.md`, the readable list
   for the project lead: each proposed pattern in plain words, how many records support it, the
   real case where a record gives one, and whether it is inferred rather than sourced.
8. **Check:** `knowledge-index/tools/check_candidates.py` confirms that every record in the pool is
   in exactly one proposal, which is the plan's own check for this pass, and holds the rest of the
   shape. A record in no proposal is a record the library loses; a record in two is counted twice.
9. **A blind second opinion runs beside it, and does not gate.** A separate Opus agent groups the
   same pool without seeing the first proposals. Where the two propose different patterns for the
   same records, both go to the project lead, because this pass ends in a decision that is theirs
   and a disagreement is information they should have rather than something to settle first.
10. **How many patterns a wave will propose is measured, not guessed.** What share of a record type
   enters the novel pool decides it, and the pilot's three batches differed by a factor of thirty:
   60 percent of Freund's `loophole` records, 28 percent of Seidman's `red_flag` records, 2 percent
   of the House drafting manual's `drafting_principle` records, whose records state drafting rules
   and become standard links instead. So the rate is measured per type before the library's
   granularity is settled. `knowledge-index/tools/novel_rate_sample.py` draws a stratified sample
   of the types that have no rate yet, weighted toward the largest, with a fixed seed recorded in
   `knowledge-index/merge/novel-rate/`; the batch is rebuilt into `build/merge/novel-rate/`. Only
   pass 1 is run on it, because the novel pool is made of pass 1's phrases. A drawn record that is
   already a worked example is dropped, because its answer is in the examples and it would measure
   nothing.

### Pass 4. Merge (Opus; one task per pattern)

This is the pass that produces what the tool reads. A finding shown to a user cites a quote written
here and a fix chosen here, so two rules carry the weight and both are enforced by a script rather
than asked for: every quote appears word for word in its record, and no field of the pattern itself
is rewritten.

1. **The unit is one pattern.** `knowledge-index/tools/pass4_tasks.py` writes one task per pattern
   family to `build/merge/pass4/`, holding for each pattern the library entry exactly as it stands,
   the full record behind every link pass 2 confirmed, the standard links that become drafting
   notes, and the consolidation notes that bear on the sources involved. Every record linked to a
   pattern must be in the same task, because a merged entry cannot be written from a part of them:
   two records saying the same thing from overlapping text have to be seen together to be marked as
   duplicates. Several small patterns may share a task, and that is all grouping by family does.
2. **The agent** is `knowledge-index/agents/merger/`: `BRIEF.md`, both schemas, and `examples/`
   holding four families, six patterns and their merged entries. The example families are not among
   the work, so no agent writes out an answer key it was handed.
3. **The mechanical fields are filled by the build script, not asked of the agent.** `origin`,
   `scope`, `provenance` and `eval` each follow from the records: the origin of an existing pattern
   is `original`, the scope follows the state-only tags, the provenance follows each record's
   federal applicability, and the mechanism phrases already exist. An agent asked for a mechanical
   field spends judgment where none is needed and can get it wrong. The agent writes only what
   takes reading.
4. **Rules in the merger's brief**, unchanged in substance from the first version of this plan and
   now written out in the brief itself: the original fields of a pattern are never changed; every
   added item names the record it came from and an item with no record is not allowed; a cue or
   example in the source's own words is marked as the source's and anything the reader added is
   marked as the reader's; a fix the source gives comes before a fix the reader proposed; a real
   case is stated as the record states it, with its year and with the out-of-date flag from its
   record (decision D31), and nothing is added from the model's own knowledge; wording the agent
   writes itself is subject-agnostic; state-only material is marked and kept out of the federal
   entry; and evaluation test bills are never copied into the library as examples.
5. **Statements of law are copied, never judged.** The agent records the question and the rule as
   the record states it, with its hedges, and says nothing about whether it is still law. Pass 5
   checks each one against a modern authority, and anything the merger wrote about currency would
   be a claim nobody had verified.
6. **Drafting notes come from the standard links** (decision D39, working principle 8.7), except
   any the merger rejects with a reason, which is the only judgment anyone makes on them. A record
   stating a drafting rule the pattern is a breach of, which describes no failure, becomes a
   drafting note: the rule in the source's own words, the authority and the locator. It is shown
   only to the professional reader, carries no severity, makes no claim that a measure fails, and
   is never a finding. A pattern may have drafting notes and no evidence at all, which is the usual
   shape for the patterns a drafting manual bears on.
7. **Duplicates:** where two linked records say the same thing from overlapping text, both stay in
   `sources`, one is marked `duplicate_of` the other, and its content is not added twice.
   `CONSOLIDATION-NOTES.txt` says where the reading sections overlapped, and the lines that bear on
   a task's sources are carried into it.
8. Techniques are merged the same way into `techniques.json`: records naming the same technique
   become one entry with all their sources.
9. **Check:** `knowledge-index/tools/check_merge.py` confirms that every added item names a record
   linked to that pattern, that every quote in `sources` is found character by character in that
   record and is a span in which the source itself speaks rather than the index reporting it,
   that every added cue is likewise found word for word, against the source's fields or against
   the reader's where the merger marks the cue as the reader's, that no field of the pattern
   itself appears in the output, that a drafting note exists for every standard link the merger
   did not reject and for nothing else, that a cue surfaces only where pass 1 made it a cue link,
   and that a source's fix precedes a reader's.

   The added-cue check was added on November 18, 2026 (D60). The brief said the script "checks
   every cue", which eleven of wave 1's eighteen pass 4 agents reported as ambiguous between
   every cue anywhere and only the cues inside a drafting note; only a drafting note's were
   checked. All 360 of that wave's added cues were verbatim regardless, 174 source cues in the
   source's own fields and 178 reader cues in the reader's, so enforcing the strict reading
   settled the sentence at no cost. `tests/test_merger.py` now re-runs the checker over all 270
   committed entries, kept and blind, so a later change to it has to answer for anything it
   breaks. That test also records which tag files reproduce the wave's task: the fourteen
   `wave1-rest-*.jsonl` files and nothing else, because `check.jsonl` and
   `diagnostic-sonnet.jsonl` in the same folder are second taggings of the same records and
   including either puts conflicting roles into the task. Dashes are refused in the three fields
   that are the agent's own prose and nowhere else: `note`, `added_checks.check` and
   `tradeoffs.tradeoff`. Every other field is copied or holds copied matter, and statutory and
   reporter style use dashes freely, so refusing them there would force a quote to be altered and
   source texts are never edited (repository rule 6). A case and a finding are therefore allowed a
   dash on purpose: agents copy reporter citations into them, and three wave 1 cases did.

   Until November 17, 2026 only `note` was checked, because the merger brief says a dash is
   banned in "anything you write yourself, which means `note` and nothing else". A pass 4 agent
   reported that this is untrue, and it is: a check, a tradeoff, a case, a finding and a cue's
   question are all written by the merger. This is the only dash guard those fields have, because
   `tools/lint_text.py` reads no `.jsonl` file at all: `.jsonl` is not in its list of extensions,
   so it sees no merge output, no tag file and no verdict file. The brief's own sentence is still
   wrong and is owed a correction before wave 2 runs; it was left as it stands so that wave 1
   remains reproducible from the brief its agents read.
10. **A blind second opinion runs beside it, and does not gate.** A separate Opus agent merges the
   same patterns without seeing the first entries, and
   `knowledge-index/tools/compare_merges.py` reports the difference. Where the two choose
   different quotes from the same record both are usable, so the comparison counts quote choices
   without calling them disagreements, and what it looks for is a different `level`, a
   duplicate one found and the other missed, a case or fix one wrote and the other did not, and
   a standard link one refused and the other wrote up as a drafting note. No limit is set,
   because none has been measured for this pass.
11. **The worked examples name five patterns that wave 1 also merges, and the task builder says
   so.** The merger's examples are built from the pilot's links, so no agent is ever handed a
   record it has to judge. But each example entry states a `level`, and five of the six pattern
   ids are patterns wave 1's own pass 4 merged from its own different links. For those five, both
   runs were shown `text` before deciding and both answered `text`, so their agreement measures
   nothing; the five patterns where the runs actually differ are a different set, none of them
   shared, so the recorded 4 percent stands. `pass4_tasks.example_patterns()` and
   `pass4_tasks.shared_with_examples()` compute the overlap, `build()` records it in `index.json`
   as `shared_with_examples`, and the script prints a warning naming every shared pattern, so no
   wave's task can be built without it being seen. A `Merge symbolic` agent found this by reading
   its own folder on November 16, 2026. `tests/test_merger.py` holds wave 1's figure, holds that
   both runs were shown `text`, and holds that the warning does not fire where there is no
   overlap.
12. **The third version of the merger brief** (November 18, 2026, D60). Wave 1's eighteen pass 4
   agents reported sixteen distinct defects, counted by independent discovery in
   `knowledge-index/merge/wave1/pass4/REPORTS.md`. Ten are now written into the brief: one case
   per distinct episode rather than one per record (15 of 18); a usable test for
   `may_be_out_of_date`, namely that any currency flag makes it true, which is the rule the
   tagger brief already used for its own dating flag (14 of 18); "every cue" meaning every cue,
   now enforced (11 of 18); a table naming every checked field and the places each may be taken
   from (9 of 18); that a quote from a `statement` must be a span in which the source speaks
   (2 of 18); that `detect` does not decide `level` (5 of 18); that a check is the merger's own
   sentence, rewritten to stand alone and pruned where it restates the pattern's own (5 of 18);
   three duplicate rules, for two editions of one document, for two sources describing one
   episode, and for what the copy may carry (6 and 5 of 18); that a fix is a copied span, and
   that a fix which would produce the failure the pattern warns about is dropped; and rule 8,
   which now names every field the merger writes rather than claiming it is only `note`
   (2 of 18). Two practices the agents adopted unasked became instructions: write an independent
   checker before writing the file, which all eighteen did, and report where a record's own
   failure sits somewhere other than its pattern's, which is the tension that actually arises in
   a family of one-record and two-record patterns.

   Six items are deliberately not in the brief, and `REPORTS.md` says why for each: three are
   questions D58 put to the project lead, one needs worked examples that cannot be built from the
   pilot's links because every pilot pattern came out `text`, one belongs to pass 2, and one is a
   defect in a library pattern's own `fix` rather than in any brief. Wave 1 stays reproducible
   because the brief its agents read is the version at commit `6145f34`, and
   `tests/test_merger.py` holds every new sentence so a later edit cannot quietly undo one.

### Pass 5. Check the law at the point of use (Opus writer, separate Opus checker)

**Built on November 17, 2026 (decision D61).** `knowledge-index/tools/authority.py` retrieves an
authority, stores the bytes and the extracted text under `sources/authorities/` and records the
sha256. `knowledge-index/tools/check_law.py` is check 1: it finds every quote in a topic file in
the stored text or refuses it. Topic files are `knowledge-index/current-law/topics/<topic-id>.json`.
One topic is worked: `may-permissive-or-imperative`. The remaining 74 are agent work.

1. Gather every statement of law that pass 4 placed in a pattern or a technique. Group them into topics: one legal question each.
2. For each topic, an Opus agent finds the controlling modern authority, retrieves its full text from an official or primary source (supremecourt.gov, govinfo.gov, congress.gov, uscode.house.gov, the House and Senate rules pages, gao.gov, crsreports.congress.gov), saves it under `sources/authorities/`, and reads the relevant part in full. It writes `knowledge-index/current-law/topics/<topic-id>.json`: the question; today's rule in full, hedged exactly as the authority hedges it; the citation, link, retrieval date and saved text file; the quoted passages; and which sentence of the rule each quote supports. It never cites from memory or from a search snippet (rule 3.9). A statement taken from commentary is verified against the statute or case itself (rule 3.13).
3. Where part of an old rule still holds, that part is written into today's rule and cited to the modern authority, not to the old source.
4. If no authority can be read in full, or authorities conflict, the topic is marked as needing work, with the reason. The agent does not guess.
5. **Check 1 (script):** every quote is found word for word in the saved authority text.
6. **Check 2 (separate checker):** a second Opus agent, given only the rule and the saved text, reports for each sentence whether the passage supports it at the same strength, contradicts it, does not address it, or is more hedged. Anything but "supports at the same strength" sends the topic back.
7. Each statement of law in the library then gets a status: `current` (matches a checked rule), `superseded` (the checked rule says otherwise; the statement stays in the archive and is removed from the pattern's usable content), or `unreviewed` (not yet checked, or the topic needs work).
8. Statements of law in records that were not placed in any pattern or technique are not checked in this plan. They stay `unreviewed`, cannot be shown as law, and are checked if they are ever used. This is the difference from the roadmap's step 5, and it is what decision D8 accepts.
9. The same check runs in the negative. Where a pattern, a technique or a statement of law in the library says that the law requires, forbids or supplies nothing, the writer searches the United States Code, the Statutes at Large, the Code of Federal Regulations and the rule library for the provision that would fill the gap, and records the search with the entry. Checks 1 and 2 above cannot hold such a claim, because a claim of absence has no passage to quote. An entry whose claim of absence turns out to be displaced by a provision is rewritten before it enters the library. This is working principle 3.16, added November 14, 2026 (decision D25).

### Pass 6. Independent review (Opus; a different agent from the merger)

1. Modeled on `evaluation-set/suite-v1/REVIEW-BRIEF.md`. For each merged pattern and technique entry the reviewer checks:
   - every added item is supported by the record it cites, at the same strength;
   - nothing was invented, and no case, citation, date or quotation appears that the record does not give;
   - no detail in a linked record that belongs in the entry was left out;
   - the wording is subject-agnostic and has no internal jargon in any field a user will read;
   - no state-only material is in a federal entry;
   - nothing is added twice;
   - for a new pattern: it is a distinct mechanism, not a restatement of an existing pattern.
2. Verdict for each entry: use, or fix with the exact old and new text. The reviewer edits nothing. Fixes are applied by a script and logged.
3. **Check:** every entry has a verdict of "use" before it is built into the library.

### Pass 7. Build, test and report

1. Write `knowledge-index/tools/build_library.py`, which writes `pattern-library.json` and `techniques.json` from the merge files. Add it to `python3 tools/check.py` so the committed library is always exactly what the merge files produce.
2. Tests added to `tests/`:
   1. all 331 original patterns are in the library and their original fields are unchanged;
   2. every record in a finished wave has a tag and at least one role, and every `pattern_evidence` record is linked to a pattern or sits in a reviewed "no pattern" proposal;
   3. every link names a record id and a target id that exist;
   4. every added item names a record, and every quote is found word for word in it;
   5. every entry was reviewed with the verdict "use";
   6. a function `usable_as_law(statement)` returns true only for a statement whose status is `current` and whose rule file is checked with at least one quote, and tests prove it returns false for a superseded and an unreviewed example. Every later part of the tool must go through this function to state law;
   7. the federal library's default build contains no state-only entry;
   7a. no cue entry carries a severity, a confidence, or any field that states something about a measure, and every surfacing cue names the record it came from (working principle 3.17);
   8. every agent brief passes its examples.
3. Record the count of patterns (original, new, inferred), links, techniques and law statuses in `knowledge-index/manifest.json`. The index version changes, as it should.
4. Report to the project lead after each wave, on one page: patterns enriched, new patterns added, techniques added, statements of law by status, topics needing work with the reason, review fixes applied, and ten entries to read.

## 9. The evaluation set alongside (decision D10)

1. **Mechanisms become patterns.** The sizing study's 143 mechanisms seed pass 3 for wave 1. Each one ends as a new pattern or as a real case on an existing pattern.
2. **Patterns point to tests, and tests to patterns.** Each of the 18 mechanisms in `evaluation-set/suite-v1/` (M01 to M18) is linked to its pattern id in the library's `eval` field and in `suite-v1/manifest.json`. Results can then be reported by pattern as well as by group.
3. **New test candidates.** Pass 1 asks the plantable question for records the sizing study did not cover: records of other types that turn out to describe a failure in a bill's wording, such as a drafting rule whose breach is a loophole. Records answered yes or "needs outside law" are listed in `evaluation-set/candidates/` with their mechanism phrase and pattern id, ready for the test-writing brief (`suite-v1/GEN-BRIEF.md`). Writing new tests is not part of this plan.
4. **Keeping the tests honest.** Test bills, answer keys and the rewritten subjects of the tests are never copied into the pattern library or the techniques index, and never shown to a merger agent. The library may hold the real case behind a mechanism, because the tests were deliberately rewritten onto different subjects so a model must reason and not recall. The held-out tests (M13 to M18) keep their rule: never used while tuning prompts.
5. **One dependency.** An answer key that rests on a statement of law is checked against pass 5 for that topic. If the rule turns out to be superseded, the key is corrected or the test is dropped, and the change is logged in the suite.

## 10. Built for agents (decision D11)

The project lead expects the tool itself to be built as agents. Three things in this plan follow from that:

1. Each kind of work has its own agent folder with a brief, input and output schemas, and tested examples (section 6, item 7). The same folders can later be loaded by agents running inside the tool, and the examples become their regression tests.
2. The library and the techniques index are written for lookup, not only for a fixed sequence of pipeline stages. Every entry has a stable id, a plain description, cues and a check question, so an agent reading a bill can search for the entries that fit what it sees. Loading them into PostgreSQL for full-text and vector search is part of the shared foundation built after M0 (decision D2), not of this plan.
3. The existing routing of records to eleven pipeline stages (`knowledge-index/workflow.json`) is kept as data. Whether the tool uses it is decided with the architecture choice in D2.

## 11. Pilot first

Before wave 1 runs in full, take three batches (206 records: 80, 46 and 80) through every pass: one batch of loophole records (Freund, 1917), one of red_flag records (Seidman's manual for legislators) and one of drafting_principle records (the House Legislative Counsel's Manual on Drafting Style, 2022). The pilot measures the time and usage each pass takes, how often the checks send work back, and how the disagreement rates compare with the limits in pass 1. It ends with a short report to the project lead and any proposed change to this plan. The briefs and examples are corrected from what the pilot shows before the full run.

How large the full job is, from the counts: about 171 tagging tasks; one merge task and one review task for each pattern that gains records (up to 331, plus the new patterns); one writing and one checking task for each legal topic that reaches pass 5. The project's cost notes (`evaluation-set/COSTS.md`) found a helper agent carries about 70,000 tokens of setup each time it starts, so usage is driven by the number of tasks. The work runs inside Claude sessions under the project lead's subscription, not on API credits (decision D7), and will take several sessions. How many is not known and is not guessed here; the pilot measures it.

## 12. Points the project lead has answered

All three were answered on November 13, 2026 (decisions D12 to D14 in `docs/decisions.md`).

1. **A pattern group for regulatory capture.** The project lead asked whether records support it. A check of record titles and types on November 13, 2026 found: 133 records from the two "Preventing Regulatory Capture" chapters; 66 records across the index that use a capture phrase directly; 28 records on which the original readers proposed a capture group. Most are methods for diagnosing capture, findings and best practices, which belong in the techniques index. The two chapters hold 24 loophole and red-flag records, and roughly ten of them describe something a bill's text can do. (They also hold 7 records of type `conflict`, which are disagreements among scholars about the idea of capture, not conflicts of interest.) Six existing patterns already cover parts of capture: `advisory-capture`, `revolving-door`, `coi-regulated-control`, `coi-revolving-door`, `coi-dual-mandate` and `certification-bottlenecks`. The full reading in wave 1, pass 3 settles the list. The group is added if that reading supports it, and is shown in the wave 1 report.
2. **Review of new patterns.** Pass 3 does not stop for the project lead. New patterns and groups enter the library after the independent review in pass 6, and each wave's report lists them.
3. **An outside reviewer.** Wanted in the long term. The work does not wait for one.

## 13. What this plan does not do

1. It does not delete or edit any record, and it removes no pattern.
2. It does not check statements of law that enter no pattern or technique (pass 5, item 8).
3. It does not write new evaluation tests or run the evaluation runner.
4. It does not load anything into the database or build any part of the tool's engine. Both follow M0.
5. It does not set up the later, scheduled check for new court cases, which the roadmap lists under "Later".
