# Methods audit (D140)

D140 audit, November 21, 2026. Every methodology choice Claude made without the project lead's direction, every decision of the lead's the code does not carry out, and every method question left open, deduplicated from two independent reads (the step prompts against the demo's prompts, and the decision log D1 to D139) and spot-checked against the code. Each item waits for the lead's ruling. 'rec' is Claude's recommendation, marked as such; it decides nothing. 'verified' means Claude checked the item in the code itself; the rest come from the two reads and are not yet checked line by line.

How to read an item: **Now** is what the tool does today. **Before** is what the demo or your decision said. **Proposal** and **Recommendation** are Claude's, marked as such; nothing changes until you rule. Rulings are recorded in `docs/decisions.md` and approved in `docs/methods-approved.json` (check 12).

Counts: 56 items, 22 checked by Claude in the code.

## A. Decisions you already made that the code does not carry out

Each contradicts something you decided. Completing them changes nothing you have not already ruled on, but each still needs your yes.

### A1. The whole-bill review is still told to leave out limits every law of its kind shares

- **Now:** api/prompts/PW.txt line 12: "Leave out anything that changes no outcome, and any limit every law of this kind shares."
- **Before:** You ruled in D139 that a narrow limit "should at least have been caught and put into bigger picture". D139 removed the rule from the skeptic and the rating rules but missed this prompt.
- **Effect:** The whole-bill lens can still leave out the Epstein-type finding (records held by other agencies).
- **Where it came from:** D136 and D137 (Claude ported the demo rule); D139 (incomplete fix).
- **Proposal (Claude's):** Delete that clause from PW.txt so it matches the rating rules.
- **Recommendation (Claude's):** change it
- **Checked in the code by Claude:** yes
- **Ruling:** open

### A2. Steps that search the web are told "You cannot browse"

- **Now:** The house rules sent to every step say "You cannot browse; do not invent sources" (_rules.txt line 20). Research steps (P03 deep, P08, P09, PC) get this and also get web tools.
- **Before:** The demo's first pass could not browse, so the line was true there. You approved web research in D114, D121, D129 and D139.
- **Effect:** Contradictory instructions may make research steps search less.
- **Where it came from:** Demo text carried into the house rules (D52), then research added later.
- **Proposal (Claude's):** Say "You cannot browse" only to steps with no tools; research steps get "Every fact rests on a page you fetched".
- **Recommendation (Claude's):** change it
- **Checked in the code by Claude:** yes
- **Ruling:** open

### A3. Your D86 rule to recover a forgotten citation never runs

- **Now:** gates.py has ask_which_pattern, accept_citation and correction_request, and nothing calls them. A finding that fails gate 1, 2, 3, 6 or 9 is withheld with no second try.
- **Before:** You, D86: "If the model forgot to cite its record, double check... and then produce it." D95 also promised an overreaching absence claim "is not lost".
- **Effect:** Findings are withheld for a missing citation or pointer that one short follow-up call could fix. The two critical interaction findings on the Epstein run may be among them.
- **Where it came from:** D86 (built, never wired in).
- **Proposal (Claude's):** Wire the recovery in: a finding that fails only for a missing record, pointer or scope gets one follow-up call before it is withheld.
- **Recommendation (Claude's):** change it
- **Checked in the code by Claude:** yes
- **Ruling:** open

### A4. Cues and the cue tier are never shown

- **Now:** P09 is asked for cues; analyse.py never reads them; the app sets cues to an empty list. A finding's level never routes it to the cue tier. Process patterns go only to P09, so they reach no reader.
- **Before:** You decided the cue tier in D29, D39 and D49.
- **Effect:** Process red flags (rushed procedure, no cost estimate, no comparative print) never reach a reader.
- **Where it came from:** Not carried into version 1.
- **Proposal (Claude's):** Show cues as the demo did, under their own heading, with no severity.
- **Recommendation (Claude's):** change it
- **Checked in the code by Claude:** yes
- **Ruling:** open

### A5. The Questions step writes rated findings but is not given the rating rules

- **Now:** Since D139 P03 returns findings with a severity, but P03 is not in RATING_STEPS, so it never sees the severity scale, the harm rule or the open-choice rules.
- **Before:** You made the rating rules apply to every finding step in D133 to D135 (the may-versus-shall fix).
- **Effect:** Its findings can be under-rated, which is the problem D133 fixed.
- **Where it came from:** D139, Claude's gap.
- **Proposal (Claude's):** Add P03 to the rating steps.
- **Recommendation (Claude's):** change it
- **Checked in the code by Claude:** yes
- **Ruling:** open

## B. Rules that can drop, miss or under-rate findings

Choices Claude made, or demo rules Claude cut, that can cost real findings.

### B1. A finding that matches no pattern in the library is withheld

- **Now:** Gate 2 withholds any finding that cites no index record, except plain-review findings. On the Epstein run it withheld six whole findings, two of them critical.
- **Before:** The demo: "findings that match no pattern are welcome, label them 'novel'" (p2.txt line 12).
- **Effect:** New kinds of problems, which a red team most needs, are dropped.
- **Where it came from:** Gate 2 (D39, D49 for cues; applied to findings by Claude). Still open from the last run.
- **Proposal (Claude's):** Show such a finding labeled "not from the pattern library", still checked by the skeptic and the other gates.
- **Recommendation (Claude's):** change it
- **Checked in the code by Claude:** yes
- **Ruling:** open

### B2. A held finding is set aside when research finds nothing

- **Now:** D139: a finding the skeptic held for an outside fact is shown only if research confirms the fact. If research finds nothing, it is set aside (recorded in held_for_research).
- **Before:** No ruling. D86 said "do not lose a true finding"; D122 showed weak links with a label instead of hiding them.
- **Effect:** A true finding is lost when research, especially quick research with 5 searches, cannot find the fact.
- **Where it came from:** D139, Claude's choice.
- **Proposal (Claude's):** Show it labeled "depends on a fact research could not confirm: [the question]", and set it aside only when research shows it wrong.
- **Recommendation (Claude's):** change it
- **Checked in the code by Claude:** yes
- **Ruling:** open

### B3. Findings resting on law the corpus does not hold are withheld

- **Now:** A statement about a law the step was not given, including how courts have read a term, goes in 'unchecked'. If the finding cannot stand without it, gate 6 withholds the finding. The corpus has no court decisions.
- **Before:** The demo required findings on defined terms to say "how courts have read it, or mark the finding unverified". You asked whether an unchecked claim passed the gate, but did not choose between withholding and labeling.
- **Effect:** Findings that turn on court readings are lost rather than shown as unverified.
- **Where it came from:** D127, Claude's choice.
- **Proposal (Claude's):** Show them labeled as resting on an unchecked reading of law, as the demo did.
- **Recommendation (Claude's):** discuss it
- **Checked in the code by Claude:** not yet
- **Ruling:** open

### B4. A bigger-picture row is withheld when the search of current law does not settle

- **Now:** A row marked partly or untouched is withheld if P10's search does not settle it. This now includes findings the skeptic moved to the bigger picture.
- **Before:** No ruling. You asked for D139's scope gaps to be shown in the bigger picture.
- **Effect:** A finding moved to the bigger picture can still disappear.
- **Where it came from:** D130, Claude's choice.
- **Proposal (Claude's):** Show an unsettled row with the bounded note "we searched X and found nothing either way".
- **Recommendation (Claude's):** change it
- **Checked in the code by Claude:** not yet
- **Ruling:** open

### B5. Section review cannot claim something is missing from the whole bill

- **Now:** Each step may claim absence only as far as it read (ABSENCE_SCOPE_LIMIT). Section review reads one section, so "the bill never defines X" from it fails gate 9, with no retry. An unclear scope is read as the widest.
- **Before:** You approved the two kinds of absence claim (D95). The per-step limit and the widest-reading default are Claude's.
- **Effect:** Real missing-definition findings can be withheld.
- **Where it came from:** D95, Claude's choice.
- **Proposal (Claude's):** With A3's recovery, ask the step to restate the claim within its scope rather than withholding it.
- **Recommendation (Claude's):** change it
- **Checked in the code by Claude:** not yet
- **Ruling:** open

### B6. Section review skips a pattern when its trigger words are absent

- **Now:** A word-detected pattern is not sent for a section that lacks its trigger words (pattern-cues.json, 37 trigger sets written by Claude).
- **Before:** The demo applied every pattern to the whole text. You approved "build all four fixes" (D53); the trigger words are Claude's (D63 audit items 6 and 7).
- **Effect:** Variant wording can slip past. The whole-bill and Questions steps still get every pattern, which limits the risk.
- **Where it came from:** D53 and D54.
- **Proposal (Claude's):** Review the trigger sets with you, or send every pattern to section review (more cost, cached).
- **Recommendation (Claude's):** discuss it
- **Checked in the code by Claude:** not yet
- **Ruling:** open

### B7. Gate 1 withholds a text finding with no pointer, including some missing-provision findings

- **Now:** A finding at level 'text' with no sentence pointer is withheld. A finding about a missing provision with no natural anchor sentence can fail this.
- **Before:** The demo let an absence finding have no quote and a "where" field saying where the missing provision belongs.
- **Effect:** D100 lost 4 of 12 adversarial findings this way once.
- **Where it came from:** D92, Claude made gate 1 stricter.
- **Proposal (Claude's):** Let an absence finding carry 'where' instead of a pointer, as the demo did.
- **Recommendation (Claude's):** change it
- **Checked in the code by Claude:** not yet
- **Ruling:** open

### B8. A claim current law fully covers is dropped

- **Now:** P10 drops a finding whose missing provision current law already supplies (displaced_by_current_law).
- **Before:** D94 said a displaced verdict "cannot be allowed to drop the claim"; D25 asked to not overstate a case.
- **Effect:** Probably right, but it reverses what D94 recorded.
- **Where it came from:** D116, Claude's choice.
- **Proposal (Claude's):** Keep dropping, but show it in a 'checked and covered by current law' list.
- **Recommendation (Claude's):** discuss it
- **Checked in the code by Claude:** not yet
- **Ruling:** open

### B9. Process-tactic patterns can no longer produce findings

- **Now:** The demo's process tactics (expedited procedure, no comparative print, no cost statement) go only to P09 as cues, which carry no severity, and cues are not shown (A4).
- **Before:** In the demo they were in the adversarial pass and could produce findings.
- **Effect:** These red flags are lost twice over.
- **Where it came from:** READS, marked 'inferred' (Claude's reading).
- **Proposal (Claude's):** Decide with A4: cues only, or findings too.
- **Recommendation (Claude's):** discuss it
- **Checked in the code by Claude:** not yet
- **Ruling:** open

### B10. The demo's instruction to apply every fitting pattern was cut

- **Now:** Prompts say only: "Cite the ids of the ones that produced a finding."
- **Before:** The demo: "Apply every one that fits this measure whatever its subject."
- **Effect:** Less push to check the whole library against the bill.
- **Where it came from:** D52, Claude's wording.
- **Proposal (Claude's):** Restore the demo's sentence word for word.
- **Recommendation (Claude's):** change it
- **Checked in the code by Claude:** not yet
- **Ruling:** open

### B11. Stakeholder positions that fail the source check are left out

- **Now:** A stated position whose source fails gate 3 is not shown (stakeholder_positions_withheld).
- **Before:** For conflicts you chose to show weak links with a label (D122).
- **Effect:** A real position can be missing from the reader's view.
- **Where it came from:** D129, Claude's choice.
- **Proposal (Claude's):** Treat like conflicts: show it as a suggestion, without the source.
- **Recommendation (Claude's):** discuss it
- **Checked in the code by Claude:** not yet
- **Ruling:** open

### B12. Prompts push toward fewer findings

- **Now:** P03: "Return empty lists rather than filling a quota." P04: "A section with nothing wrong in it is a normal result."
- **Before:** Not in the demo.
- **Effect:** Mild pressure toward fewer findings.
- **Where it came from:** Claude's wording.
- **Proposal (Claude's):** Keep one neutral line ("Report what is there") or remove both.
- **Recommendation (Claude's):** discuss it
- **Checked in the code by Claude:** not yet
- **Ruling:** open

### B13. The test that a finding must name a concrete move was cut

- **Now:** There is an optional who_gains field; nothing is dropped for lacking it.
- **Before:** The demo required "use": the concrete move a party could make, "if you cannot name one, do not return the finding".
- **Effect:** More findings kept, some without a clear consequence. This cuts the other way from the rest of this group.
- **Where it came from:** D52, Claude's change.
- **Proposal (Claude's):** Restore the demo's 'use' field and rule, or keep it optional.
- **Recommendation (Claude's):** discuss it
- **Checked in the code by Claude:** not yet
- **Ruling:** open

### B14. Drafting-mechanics findings are shown in plain language too

- **Now:** No audience field; every finding shows in both registers.
- **Before:** The demo marked drafting points "pro" and hid them from the plain view.
- **Effect:** Plain readers see cross-reference and capitalization points.
- **Where it came from:** D52, Claude's change.
- **Proposal (Claude's):** Restore the audience field.
- **Recommendation (Claude's):** discuss it
- **Checked in the code by Claude:** not yet
- **Ruling:** open

## C. Ratings and what the skeptic may do

Rules Claude wrote when you asked a question about ratings, without you choosing the rule.

### C1. The skeptic is told it is expected to drop some, and to drop restatements

- **Now:** P07: "You are expected to drop some... Drop a finding when... it restates another finding." Since D137 consolidation merges duplicates and keeps the highest rating, so a duplicate the skeptic drops loses its rating first.
- **Before:** The demo skeptic had no quota pressure.
- **Effect:** Pushes toward drops; a higher rating carried by a duplicate can be lost.
- **Where it came from:** D109 and D136, Claude's wording.
- **Proposal (Claude's):** Remove the quota line and the restatement drop; let consolidation merge duplicates.
- **Recommendation (Claude's):** change it
- **Checked in the code by Claude:** yes
- **Ruling:** open

### C2. The skeptic can drop a finding from critical straight to minor

- **Now:** A downgrade may name any lower severity.
- **Before:** The demo lowered one level at a time (critical to significant, significant to minor).
- **Effect:** Under-rating risk.
- **Where it came from:** Claude's change.
- **Proposal (Claude's):** One level at a time, as the demo did.
- **Recommendation (Claude's):** change it
- **Checked in the code by Claude:** yes
- **Ruling:** open

### C3. The demo skeptic's four tests were cut

- **Now:** Not in P07: does it change an outcome given the remedy (with the demo's example); does it turn on a term courts have settled (downgrade); is it a drafting complaint no manual supports (drop); is it a design choice (tradeoff, not critical).
- **Before:** All four in p3.txt line 9.
- **Effect:** Weak findings survive; some strong ones lack a fair test.
- **Where it came from:** D52 and D109, Claude's rewrite.
- **Proposal (Claude's):** Restore the four tests word for word.
- **Recommendation (Claude's):** change it
- **Checked in the code by Claude:** not yet
- **Ruling:** open

### C4. A disagreed verdict on the repeat sample keeps no verdict, so a raise is lost

- **Now:** 20% of findings go to the skeptic twice. If the two verdicts differ, the finding keeps no verdict at all.
- **Before:** Roadmap 6.7.4 asked for the repeat check; the rule for disagreement is Claude's.
- **Effect:** A finding the skeptic raised once and confirmed once loses the raise.
- **Where it came from:** D93 and D109.
- **Proposal (Claude's):** On disagreement keep the higher rating and record the disagreement.
- **Recommendation (Claude's):** discuss it
- **Checked in the code by Claude:** not yet
- **Ruling:** open

### C5. The severity scale's wording

- **Now:** _rating.txt: critical, significant, minor, "judged by what it permits and not by whether officials will probably behave well". A protection that is allowed but not required is critical.
- **Before:** You asked "wouldn't the 'may' vs. 'shall' be considered serious?" (D133). The definitions are Claude's.
- **Effect:** Sets every rating.
- **Where it came from:** D133 and D134.
- **Proposal (Claude's):** Read the scale together and confirm or change it.
- **Recommendation (Claude's):** discuss it
- **Checked in the code by Claude:** not yet
- **Ruling:** open

### C6. "A tradeoff is never critical" and who holds the choice

- **Now:** Whether open wording is a risk or a tradeoff depends on who holds the choice; a tradeoff is never critical; it is critical when that party can use it against the protected people.
- **Before:** From the demo's TWO-SIDED MECHANISMS, restored in D134; the last clause is Claude's.
- **Effect:** Can cap ratings.
- **Where it came from:** D134.
- **Proposal (Claude's):** Confirm or change.
- **Recommendation (Claude's):** discuss it
- **Checked in the code by Claude:** not yet
- **Ruling:** open

### C7. 8 of the demo's 15 two-sided mechanisms and the two-sided object were cut

- **Now:** 7 mechanisms remain. Cut: feasibility, threshold, remedy limit, narrow scope, preemption, symbolic, funding left open, measurement. Two deciding questions were trimmed. The keep/close/views object is gone.
- **Before:** All 15 with their deciding questions, and the object (p2.txt lines 312 to 327).
- **Effect:** Fewer mechanisms get a fair two-sided test; narrow scope, the Epstein case, is one of the cut ones.
- **Where it came from:** D134, Claude's trim.
- **Proposal (Claude's):** Restore all 15 word for word; decide separately whether to bring back the object.
- **Recommendation (Claude's):** change it
- **Checked in the code by Claude:** yes
- **Ruling:** open

### C8. The kinds 'defect' and 'notice' were redefined

- **Now:** Defect: contradicts itself or cannot do what it says. Notice: harms no one by itself; anything that could harm people is never a notice.
- **Before:** Demo: defect, "an error on any reading"; risk, "a gap between purpose and effect"; notice used for non-binding measures. You said intent cannot be known (D134).
- **Effect:** Changes how findings are labeled.
- **Where it came from:** D134 and D135.
- **Proposal (Claude's):** Confirm or change.
- **Recommendation (Claude's):** discuss it
- **Checked in the code by Claude:** not yet
- **Ruling:** open

### C9. The skeptic may raise a rating

- **Now:** P07 may raise a rating with sentence evidence.
- **Before:** D133 left this as your open question; D134 answered it in code.
- **Effect:** Fixed the may-versus-shall rating; also adds a second judgment on every rating.
- **Where it came from:** D134.
- **Proposal (Claude's):** Confirm.
- **Recommendation (Claude's):** keep it
- **Checked in the code by Claude:** not yet
- **Ruling:** open

### C10. Drops must point at the bill's words; outside-fact objections become holds

- **Now:** Since D139 the skeptic may drop or downgrade only by pointing at sentences.
- **Before:** Roadmap 6.7.3 allowed "or point to the missing fact". The demo allowed dropping on an uncheckable outside fact.
- **Effect:** Fewer drops on facts the skeptic cannot know; depends on B2.
- **Where it came from:** D139, Claude's design.
- **Proposal (Claude's):** Confirm.
- **Recommendation (Claude's):** keep it
- **Checked in the code by Claude:** yes
- **Ruling:** open

### C11. Where a finding ends and a bigger-picture row begins

- **Now:** When the bill's own words name, list or promise what its limit leaves out, it stays a finding; otherwise it moves to the bigger picture.
- **Before:** You asked for scope gaps to be shown in the bigger picture (D139). The boundary is Claude's.
- **Effect:** Decides which narrow-scope problems are rated.
- **Where it came from:** D139.
- **Proposal (Claude's):** Confirm or redraw.
- **Recommendation (Claude's):** discuss it
- **Checked in the code by Claude:** yes
- **Ruling:** open

### C12. How consolidation merges

- **Now:** The highest severity in a group wins; the most specific wording is kept; when unsure, keep apart. On the Epstein run the merged #1 kept the most hedged wording ("if that list covers victims").
- **Before:** You chose to keep every lens (D137). The merge rules are Claude's.
- **Effect:** Decides the wording readers see for the top findings.
- **Where it came from:** D137.
- **Proposal (Claude's):** Keep the clearest correct wording, not the most hedged; confirm the rest.
- **Recommendation (Claude's):** change it
- **Checked in the code by Claude:** yes
- **Ruling:** open

### C13. Statements of law are restated at the strength of the passage

- **Now:** When the checker finds a statement stronger than its source, PL_restate rewrites it to the source's strength; a finding the checked law shows wrong is dropped.
- **Before:** Your rule against strengthening a hedge (working principle 3). The restate step is Claude's.
- **Effect:** Protects accuracy; can soften findings.
- **Where it came from:** D127 and D134.
- **Proposal (Claude's):** Confirm.
- **Recommendation (Claude's):** keep it
- **Checked in the code by Claude:** not yet
- **Ruling:** open

## D. What each step is given to read

Flows of information the demo had and the steps lost when the demo was split.

### D1. Finding steps no longer get the classification, so a non-binding resolution can get loophole findings

- **Now:** Only the conflicts step reads the classification. The demo rule "If the measure has no force of law, do not flag loopholes; return notices" is gone. P01's 'skipped' list is reported, not followed.
- **Before:** The demo's adversarial pass got CLASSIFICATION and that rule.
- **Effect:** A sense-of resolution can get critical loophole findings.
- **Where it came from:** D52 and D114.
- **Proposal (Claude's):** Give finding steps the classification and restore the rule word for word.
- **Recommendation (Claude's):** change it
- **Checked in the code by Claude:** yes
- **Ruling:** open

### D2. Purpose and promises reach no other step

- **Now:** P02's purpose and promise verdicts are read by nothing. A promise judged 'paper' or 'absent' never becomes a finding.
- **Before:** The demo gave PURPOSE AND PROMISES to the adversarial pass, and said "Measure against the purpose the sponsors actually state".
- **Effect:** Findings are judged against a purpose each step guesses; broken promises are not findings.
- **Where it came from:** D52.
- **Proposal (Claude's):** Pass purpose and promises to the finding steps; make an unkept promise a finding.
- **Recommendation (Claude's):** change it
- **Checked in the code by Claude:** not yet
- **Ruling:** open

### D3. The finding steps do not get the questions and answers

- **Now:** Since D139 the Questions step writes its own findings, but section review, interaction, adversarial and whole-bill review still do not see the answers.
- **Before:** The demo: YOUR EARLIER QUESTIONS AND ANSWERS went to the adversarial pass. You: "I never told you to do this".
- **Effect:** Only one step benefits from the answers. Passing them to others would make those steps wait for the Questions step (about 1 to 2 minutes later).
- **Where it came from:** D52; D139 replacement design is Claude's.
- **Proposal (Claude's):** Choose: keep D139's design (no delay), or also send the answers to adversarial and whole-bill review (findings from those two come later).
- **Recommendation (Claude's):** discuss it
- **Checked in the code by Claude:** yes
- **Ruling:** open

### D4. Stakeholders and conflicts no longer reach the finding steps; conflicts never become findings

- **Now:** The adversarial and whole-bill reviews get neither. Conflicts of interest are shown, but never rated, never checked by the skeptic, and get no safeguard list.
- **Before:** The demo: STAKEHOLDERS and CONFLICTS went to the adversarial pass, which returned a rated finding for each conflict that could defeat the purpose, with safeguards. D121 left "whether conflicts should pass the skeptic" open for you.
- **Effect:** A conflict that defeats the bill's purpose is not rated as a finding.
- **Where it came from:** D121 (open question).
- **Proposal (Claude's):** Restore the demo's conflict findings with its safeguard list.
- **Recommendation (Claude's):** discuss it
- **Checked in the code by Claude:** yes
- **Ruling:** open

### D5. Press material is never taken in

- **Now:** No input for a press release or sponsor statement exists, so 'marketed' promises are always empty.
- **Before:** The demo took press material, and roadmap 6.2 calls for "press releases and floor statements".
- **Effect:** Promises made in press material are never audited.
- **Where it came from:** Not built.
- **Proposal (Claude's):** Add a press-material field on the upload page, or have research fetch the sponsor's statement.
- **Recommendation (Claude's):** discuss it
- **Checked in the code by Claude:** not yet
- **Ruling:** open

### D6. The skeptic sees the substance, not the title, and downgrades keep confidence

- **Now:** The skeptic is sent substance, kind, severity, level, harm and the passage. A downgrade leaves confidence unchanged.
- **Before:** The demo sent the title and quote; a downgrade set confidence to low.
- **Effect:** Small.
- **Where it came from:** Roadmap 6.7.1; Claude's choice for confidence.
- **Proposal (Claude's):** Confirm.
- **Recommendation (Claude's):** keep it
- **Checked in the code by Claude:** not yet
- **Ruling:** open

### D7. Adversarial review reads 39 patterns, not the whole library

- **Now:** READS gives P06 only the adversarial stage. The whole-bill and Questions steps get all of them.
- **Before:** The demo's adversarial pass had the whole library.
- **Effect:** Low, since two other steps cover the rest.
- **Where it came from:** D51, marked 'inferred'.
- **Proposal (Claude's):** Confirm, or give P06 the whole library.
- **Recommendation (Claude's):** discuss it
- **Checked in the code by Claude:** not yet
- **Ruling:** open

## E. Research: scope, limits and defaults

How much is researched and what users get unless they choose otherwise.

### E1. Deep research is the default

- **Now:** The upload page starts on Deep; the server defaults to deep.
- **Before:** You proposed the option ("quick research versus deep research"); the default is Claude's.
- **Effect:** Every run costs more unless the user picks Quick.
- **Where it came from:** D139.
- **Proposal (Claude's):** Choose the default.
- **Recommendation (Claude's):** discuss it
- **Checked in the code by Claude:** yes
- **Ruling:** open

### E2. What quick research leaves out, and every research limit

- **Now:** Quick: no Questions-step research, no inquiry on critical findings, 5 searches and 5 page reads. Deep: 10 and 15; Questions step 10 and 15. Conflicts 20 and 20; stakeholders 8 and 8.
- **Before:** You approved raising the D137 limits; the other values are Claude's.
- **Effect:** Sets depth and cost.
- **Where it came from:** D121, D129, D137, D139.
- **Proposal (Claude's):** Confirm or set each value.
- **Recommendation (Claude's):** discuss it
- **Checked in the code by Claude:** yes
- **Ruling:** open

### E3. The Questions step's answers stay marked unverified

- **Now:** Even under deep research, answers resting on what the step read are 'unverified' and carry no source.
- **Before:** No ruling.
- **Effect:** Readers see research-based answers without sources.
- **Where it came from:** D139, Claude's choice.
- **Proposal (Claude's):** Check its answers' sources with gate 3 and show the ones that pass, sourced.
- **Recommendation (Claude's):** change it
- **Checked in the code by Claude:** yes
- **Ruling:** open

### E4. Per-family follow-up questions for research were dropped

- **Now:** Specific inquiry gets one general instruction.
- **Before:** The demo page gave each critical finding its family's follow-up question (a table of 19 families).
- **Effect:** Research is less targeted.
- **Where it came from:** Not carried over.
- **Proposal (Claude's):** Restore the demo's table of 19 follow-up questions.
- **Recommendation (Claude's):** change it
- **Checked in the code by Claude:** not yet
- **Ruling:** open

### E5. Research runs only on critical findings

- **Now:** Deep inquiry covers critical findings; facts any finding names are researched in batches.
- **Before:** Roadmap 6.8 ("every critical finding"). Your open question from earlier: should research cover more than critical findings?
- **Effect:** Significant findings get no research of their own.
- **Where it came from:** Roadmap; still open.
- **Proposal (Claude's):** Choose the scope.
- **Recommendation (Claude's):** discuss it
- **Checked in the code by Claude:** not yet
- **Ruling:** open

### E6. What the skeptic and gates removed is never shown in the finished result

- **Now:** The result records what was set aside, held, shown wrong or withheld, but no result view shows it.
- **Before:** No ruling.
- **Effect:** A reader cannot see what the tool decided not to show.
- **Where it came from:** Not built.
- **Proposal (Claude's):** Add a 'checked and set aside' section for professional readers.
- **Recommendation (Claude's):** discuss it
- **Checked in the code by Claude:** not yet
- **Ruling:** open

## F. Caps, batch sizes and models

Numbers and model choices that can change depth or quality.

### F1. The writing step, which writes every title, runs on the small model

- **Now:** P01 classification, P02 purpose and promises, and P11 writing run on the small model at low effort.
- **Before:** Roadmap: smaller models for classification, extraction and style. You said Opus does every kind of work on this project (D20, D30), about Claude's own work.
- **Effect:** Titles and promise verdicts may be weaker.
- **Where it came from:** MODEL_FOR, not in any entry.
- **Proposal (Claude's):** Move P02 and P11 to the strong model.
- **Recommendation (Claude's):** change it
- **Checked in the code by Claude:** yes
- **Ruling:** open

### F2. Thinking effort

- **Now:** Strong model at high effort, small at low.
- **Before:** D101 named this as yours to set.
- **Effect:** Depth of reasoning per step.
- **Where it came from:** D80 and D101.
- **Proposal (Claude's):** Choose per step.
- **Recommendation (Claude's):** discuss it
- **Checked in the code by Claude:** not yet
- **Ruling:** open

### F3. Batch sizes

- **Now:** Skeptic 6 findings per call, writing 10, fact research 4, repeat sample 20%.
- **Before:** Claude's values (D124, D131, D132).
- **Effect:** Smaller batches give each finding more attention; larger ones see more context.
- **Where it came from:** Claude's.
- **Proposal (Claude's):** Confirm or set.
- **Recommendation (Claude's):** discuss it
- **Checked in the code by Claude:** not yet
- **Ruling:** open

### F4. Current law given to the finding steps is capped at 200 sections and 400,000 characters

- **Now:** law_check.CURRENT_LAW_SECTIONS = 200, CURRENT_LAW_TOTAL_CHARS = 400000; what is left out is recorded in limits_hit. P10 takes at most 6 U.S. Code, 4 CFR and 4 Statutes candidates per claim.
- **Before:** D130 said 15 sections; 200 appears in no entry. You approved giving sections whole (D137).
- **Effect:** A bill citing very many laws gets some left out.
- **Where it came from:** D130 and D137.
- **Proposal (Claude's):** Confirm or set.
- **Recommendation (Claude's):** discuss it
- **Checked in the code by Claude:** yes
- **Ruling:** open

### F5. Plain is the default register

- **Now:** The upload page starts on Plain.
- **Before:** You said the reader chooses (D102); the default is Claude's.
- **Effect:** What most readers get.
- **Where it came from:** D102.
- **Proposal (Claude's):** Confirm.
- **Recommendation (Claude's):** keep it
- **Checked in the code by Claude:** not yet
- **Ruling:** open

### F6. Stakeholders 9 to 14, bigger-picture rows up to 9

- **Now:** P09's prompt asks for 9 to 14 stakeholders; the Epstein run hit 14 of 14.
- **Before:** Your open question from earlier.
- **Effect:** Caps who is shown as affected.
- **Where it came from:** Claude's ranges.
- **Proposal (Claude's):** Remove the caps, as D137 did for findings and questions.
- **Recommendation (Claude's):** change it
- **Checked in the code by Claude:** yes
- **Ruling:** open

## G. Questions left open for you that run on Claude's default

The log says these were yours. The code runs on a value Claude picked.

### G1. The test for a finding's 'level' runs in two different versions

- **Now:** P04 and the plain review carry D17's wording; the merger brief carries D42's; P03, P05, P06 and PW get no definition.
- **Before:** D17 and D42 both left it with you.
- **Effect:** Level is applied inconsistently across steps.
- **Where it came from:** D17, D42.
- **Proposal (Claude's):** Choose one definition, sent to every finding step.
- **Recommendation (Claude's):** discuss it
- **Checked in the code by Claude:** not yet
- **Ruling:** open

### G2. Executive orders and agency guidance are not in the current-law corpus

- **Now:** The corpus holds the U.S. Code, the CFR and the Statutes at Large only.
- **Before:** D26 left this with you.
- **Effect:** Findings touching executive orders (like the Epstein classification clause) cannot be checked.
- **Where it came from:** D26.
- **Proposal (Claude's):** Choose.
- **Recommendation (Claude's):** discuss it
- **Checked in the code by Claude:** not yet
- **Ruling:** executive orders and presidential memoranda: D152 and D153, searched live in the Federal Register by the check of statements of law and the absence search, never stored (`api/federal_register.py`). Agency guidance: open.

### G3. Conflicts leftovers from D121

- **Now:** Conflicts skip the skeptic and the writer; 'who holds each office' is not a visible part.
- **Before:** D121 left both with you.
- **Effect:** See D4.
- **Where it came from:** D121.
- **Proposal (Claude's):** Decide with D4.
- **Recommendation (Claude's):** discuss it
- **Checked in the code by Claude:** not yet
- **Ruling:** open

### G4. Pricing assumptions running as values

- **Now:** assumed_findings_per_call 3 and assumed_output_tokens 1,200 set the quote.
- **Before:** On the policy register as proposed (D97, D98).
- **Effect:** Quote accuracy only; the D137 run overran by $3.13.
- **Where it came from:** D97, D98.
- **Proposal (Claude's):** Replace with measured values from the runs so far.
- **Recommendation (Claude's):** change it
- **Checked in the code by Claude:** not yet
- **Ruling:** open

### G5. The D63 audit of Claude's readings of legal text, 13 items, never reviewed

- **Now:** docs/reading-audit.md: the level test, around_the_text, gate 7 verdicts, gate 8 tied to pass 5, READS, unfilterable patterns, trigger sets, routing by detect, squeeze and MIN_QUOTE, 'ambiguous' not clean, D31's use of D16, the 60/79 count, working principle 9.9.
- **Before:** Opened at your instruction November 17.
- **Effect:** Several overlap items above (G1, B6, D7). The rest are dormant with the merge paused.
- **Where it came from:** D63.
- **Proposal (Claude's):** Go through the active ones (1 to 8, 10) with you after this list.
- **Recommendation (Claude's):** discuss it
- **Checked in the code by Claude:** not yet
- **Ruling:** open
