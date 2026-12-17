# GRANITE Act: plain single-prompt review compared with the tool's method

## What is being compared

1. **Method, version 1.** The demo's method, run by Claude (Opus) on November 12, 2026: research, then findings written against the 331-pattern library. Stored in `analysis-v1.json` (11 findings). Labeled in `labels.json`.
2. **Baseline.** A single plain request to Claude Opus 5.5 by the project lead, asking it to find loopholes and gaps in H.R. 10174. No pattern library, no pipeline. Stored verbatim in `baseline-plain-opus.txt`.

The project lead judged the baseline to be substantially better. This file records, point by point, where each was right or wrong, so the comparison can be rerun as the architecture changes. Every point below was checked against the primary source named in `../../../demo/analysis/granite_src.py` (version 3) on November 12, 2026.

## Points the baseline found and the method missed (recall gap)

All of these were verified and added to the demo analysis as version 3.

| Point | Verified against |
| --- | --- |
| Article III standing and ripeness may defeat the declaratory suit when the regulator never seeks U.S. enforcement. | Spokeo v. Robins (2016); MedImmune v. Genentech (2007); the February 2025 ripeness ruling in Trump Media v. De Moraes |
| Only a person named or served may sue, so orders sent to foreign internet providers, app stores or subsidiaries leave the U.S. speaker without a claim. | Text of section 4106(b) |
| The 4chan dispute concerned information demands and a required risk report, so a regulator can argue the penalty is procedural and not a restriction on expression. | Byrne, The Lesson of 4chan v. Ofcom; Columbia Global Freedom of Expression case summary |
| Foreign age verification duties may not conflict with the First Amendment after Free Speech Coalition v. Paxton (2025). | CRS Legal Sidebar LSB11354 |
| Court help under 28 U.S.C. 1782 is arguably not "recognizing or enforcing", and executive cooperation and extradition are not addressed. | 28 U.S.C. 1782; Wyoming HB 70 coverage |
| The immunity exception leaves service rules, comity and act of state in place, and the 4chan court tied immunity to reciprocity. | 28 U.S.C. 1608; the 4chan v. Ofcom opinion as quoted by Byrne |
| "United States person" is borrowed from the SPEECH Act, whose clause for resident noncitizens refers to "the foreign defamation action". | 28 U.S.C. 4101(6)(C) |
| The definition has no carve-outs for privacy, harassment, intimate images or intellectual property. | Text of section 4106(c)(1) |
| Supporters' view: R Street praised the bill's "restraint". | R Street, How the GRANITE Act Fights Foreign Censorship |
| The HOMEFRONT Act provides injunctive relief as well as fees and statutory damages. The first verification pass wrongly marked this unconfirmed because it relied on a secondary description; the bill text confirms it. | H.R. 10309, section 2(a), new section 4106(g), Congress.gov |
| The 4chan court's own statements that U.S. courts decline to enforce unconstitutional and penal foreign judgments; Ofcom's two of eleven fines paid. | Byrne, The Lesson of 4chan v. Ofcom; Dexerto; Michael Tsai |

## Errors in the baseline (precision)

| Baseline claim | Problem | Deciding authority |
| --- | --- | --- |
| The European Commission "may be outside both the definition ... and the immunity fix". | Overstated. The Second Circuit has held the European Community is an agency or instrumentality of a foreign state under the definition the bill adopts. Kept as a minor, unsettled point. | European Community v. RJR Nabisco (2d Cir. 2014) |
| "no effective date" listed as a basic missing term. | A law takes effect on enactment absent contrary direction. Application to pending cases is predictable. | Gozlon-Peretz v. United States (1991); Landgraf v. USI Film Products (1994) |
| Immunity of individual foreign officials listed as a gap. | True in law, but of little effect when the only remedy is a declaration against the state. Kept as one sentence. | Samantar v. Yousuf (2010) |
| "Critics of the broader concept argue" the bill makes the U.S. a haven and invites retaliation. | No critic is cited. The only sourced basis found is the 4chan court's statement that immunity is motivated in part by reciprocity, which was used instead. | Byrne, The Lesson of 4chan v. Ofcom |
| The Commission's 120 million euro fine on X as the example of what the bill would miss. | That fine was for transparency breaches, which may not meet clause (A) of the definition in any event. Added as context. | European Commission announcement, December 5, 2025 |

## Points the method found and the baseline did not

| Point | Source |
| --- | --- |
| The President's company, Trump Media, is a plaintiff in a pending suit where Brazil claims the immunity the bill removes for claims under it. | Clearinghouse case summary; ABC News |
| The bill's marketed promises compared with its operative text. | Sponsor statements via The Times, Reason, Reclaim The Net |
| The European Community holding in RJR Nabisco, which answers the EU question the baseline left open. | RJR Nabisco (2d Cir. 2014) |
| First Amendment overbreadth doctrine as the domestic basis for a whole-statute reading. | United States v. Stevens (2010) |
| Any money award would be owed by the foreign state, and its property is largely immune from execution. | 28 U.S.C. 1609 |
| The burden of proof matters less than it appears, because the key questions are questions of law. | Federal Rule of Civil Procedure 44.1 |
| The tools that reach enforcement abroad: the 2025 visa restriction policy, Global Magnitsky sanctions on Justice de Moraes, the February 2025 presidential memorandum, the EU Blocking Statute as a foreign model. | Sources listed in the demo analysis |
| Drafted amendment text for each fixable finding. | Not applicable |

## What this comparison suggests (for the architecture discussion, not decided)

1. **Recall:** the plain review found eleven material points the pattern-driven method missed. Working through a fixed pattern list did not make the method look at the procedural posture of the actual disputes (standing, service, what the 4chan fines were for) or at recent case law (Paxton).
2. **Precision:** both produced errors, and the same kinds of errors. Each had at least one unverified legal claim taken from commentary, and each included a point that changed no outcome. Neither verified its claims before presenting them.
3. **Verification:** most of the quality in the final version came from checking each claim against a primary source, which neither the method nor the baseline did on its own.

This file records evidence. The architecture decision belongs to the project lead.
