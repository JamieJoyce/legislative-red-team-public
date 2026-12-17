# Does existing law already close two of the Surveillance Accountability Act's bigger-picture gaps?

Written November 14, 2026, at the project lead's request. The lead asked whether two items in
the bigger-picture map for the Surveillance Accountability Act (H.R. 8470, 119th Congress) fail
to take account of other law that may already cover the same ground.

This note answers that question. It is research, not a change to the tool. Whether the analysis
itself gains a layer for "already covered elsewhere" is the project lead's decision, because
`docs/roadmap.md` line 146 puts that work in version 2 (M3) and marks the version 1 behavior
**Proposed**: "in version 1 this works from the measure's own text and the index's current-law
rules. The current-law engine is added in version 2 (M3)."

So the short answer to the lead's question is yes, and it is a known limit by design. The
analysis says so itself. Finding S17's inquiry block closes with: "Statute citations are given
so they can be checked; the sections themselves were not opened in this pass." This note opens
them.

## How the sources below were checked

Every statute and rule quoted in this note was fetched as the official text and read in full at
the quoted provision, as working principle 2.3 requires. Sources used:

* The United States Code, 2023 edition, from the Government Publishing Office at govinfo.gov.
* Public Law 118-50, as published in the Statutes at Large, from govinfo.gov.
* The Data Security Program final rule, 90 Fed. Reg. 1636 (January 8, 2025), from govinfo.gov.
* Bill texts for H.R. 7816 and S. 4082 as introduced, from govinfo.gov.
* 10 U.S.C. 4872 in both the 2023 edition and the current text, to settle a renumbering question.

Three things in this note were **not** verified from primary text and are labeled where they
appear: the Mapp v. Ohio holding sentence (taken from a secondary law-school source because the
official reporter PDF could not be read on this machine), the current committee status of the two
pending bills, and the enforcement history of the Data Security Program.

## 1. The undefined term "the government"

### What the analysis says now

The bigger-picture map lists "State and local surveillance" with reach "partly" and the note
"Depends on the undefined term 'the government'." Finding S1 is the detail behind it, rated
critical and high confidence.

### The drafting defect is real

S1 is correct that the bill never defines the term, and correct about the pull toward a
federal-only reading. Two things it names are worth stating plainly:

1. New section 3119 goes into chapter 205 of title 18, which is federal criminal procedure.
2. New section 1979A reaches conduct "under color of any statute, ordinance, regulation, custom,
   or usage, of the United States" (bill text, section 3(a)). That is the federal counterpart of
   42 U.S.C. 1983, which reaches the same conduct "of any State or Territory or the District of
   Columbia."

So the bill's own remedy section is deliberately federal-only, which is strong evidence that
"the government" in section 3119 was meant to be federal too.

### What already covers state and local agencies

This is the part the map does not account for. A federal-only reading of section 3119 would not
leave state and local surveillance unregulated. It would leave it under the law that governs it
today, and that law is not thin.

**The Fourth Amendment itself binds state and local police.** This is the baseline the bill sits
on top of. Mapp v. Ohio, 367 U.S. 643 (1961), held "that all evidence obtained by searches and
seizures in violation of the Constitution is", "by that same authority, inadmissible in a state
court." (Quoted in two segments as the source supplied them. This is the one quote in this note
taken from a secondary source rather than the official reporter, so it should be re-checked
against 367 U.S. 643 before it is used in any output of the tool.)

**42 U.S.C. 1983 already supplies the remedy for state and local violations.** Its operative
text: "Every person who, under color of any statute, ordinance, regulation, custom, or usage, of
any State or Territory or the District of Columbia, subjects, or causes to be subjected, any
citizen of the United States or other person within the jurisdiction thereof to the deprivation
of any rights, privileges, or immunities secured by the Constitution and laws, shall be liable
to the party injured in an action at law, suit in equity, or other proper proceeding for
redress". Fourth Amendment claims against state and local officers run through this section. The
bill's section 1979A is filling the federal half of a pair whose state half already exists.

**Federal surveillance statutes already reach state and local agencies by name.** Congress has
done this repeatedly, in the same title the bill amends:

* The Stored Communications Act defines the regulated actor at 18 U.S.C. 2711(4): "the term
  'governmental entity' means a department or agency of the United States or any State or
  political subdivision thereof." This is the closest existing model for what S1 says the bill
  is missing. Congress already has settled words for the idea, four sections away in the same
  title.
* The Wiretap Act reaches state officers through its definitions. 18 U.S.C. 2510(6): "'person'
  means any employee, or agent of the United States or any State or political subdivision
  thereof, and any individual, partnership, association, joint stock company, trust, or
  corporation". 18 U.S.C. 2510(7): "'Investigative or law enforcement officer' means any officer
  of the United States or of a State or political subdivision thereof, who is empowered by law
  to conduct investigations of or to make arrests for offenses enumerated in this chapter, and
  any attorney authorized by law to prosecute or participate in the prosecution of such
  offenses".
* The Wiretap Act also sets the terms on which state officers may intercept at all. 18 U.S.C.
  2516(2) lets a state's principal prosecuting attorney apply to a state judge for an
  interception order, but only "in conformity with section 2518 of this chapter and with the
  applicable State statute", and only for a listed set of serious offenses. Federal law is the
  ceiling; a state may be stricter but not looser.
* Its suppression rule reaches state proceedings. 18 U.S.C. 2515 bars use of unlawfully
  intercepted communications "in any trial, hearing, or other proceeding in or before any court,
  grand jury, department, officer, agency, regulatory body, legislative committee, or other
  authority of the United States, a State, or a political subdivision thereof".
* The pen register statute does the same. 18 U.S.C. 3122(a)(2): "Unless prohibited by State law,
  a State investigative or law enforcement officer may make application for an order or an
  extension of an order under section 3123 of this title ... to a court of competent
  jurisdiction of such State."
* The Driver's Privacy Protection Act regulates state agencies directly. 18 U.S.C. 2721(a): "A
  State department of motor vehicles, and any officer, employee, or contractor thereof, shall
  not knowingly disclose or otherwise make available to any person or entity" personal
  information from a motor vehicle record, except as the section allows.

**So the honest reading of the gap is narrower than the map suggests.** A federal-only section
3119 would leave state and local agencies bound by the Fourth Amendment, suable under 42 U.S.C.
1983, and subject to the Wiretap Act, the Stored Communications Act, the pen register statute
and the DPPA. What they would not get is the bill's additions on top of that floor.

### What genuinely would not reach state and local agencies

Those additions are the real content of the gap, and they are worth naming precisely, because
they are exactly the places where the bill goes beyond current law:

1. **The third-party data rule.** Section 3119(a)(2)(A) overrides the third-party doctrine for
   data held by companies. Nothing in current law does that for state and local agencies. The
   Stored Communications Act's own standard is lower: finding S17's inquiry already notes that 18
   U.S.C. 2703(d) permits a court order on "specific and articulable facts".
2. **The limit on government-run sensors.** Section 3119(c) addresses facial recognition and
   automated plate readers. There is no federal statute restricting state or local use of either.
   The DPPA restricts what a state DMV may disclose, but 18 U.S.C. 2721(b)(1) permits disclosure
   "For use by any government agency, including any court or law enforcement agency, in carrying
   out its functions, or any private person or entity acting on behalf of a Federal, State, or
   local agency in carrying out its functions." So the DPPA does not stand in the way of a police
   plate lookup.
3. **Purchases from data brokers.** No federal statute bars a state or local agency from buying
   data it would otherwise need a warrant to get. The analysis already notes that Montana did
   this at state level in 2025. That is still the exception rather than the rule.

### What this suggests for the analysis

The map's note, "Depends on the undefined term 'the government'", is accurate but incomplete, in
a way that could mislead a reader into thinking state and local surveillance is largely
unregulated. A fuller note would say that the Fourth Amendment, 42 U.S.C. 1983 and several
chapters of title 18 already bind state and local agencies, and that what turns on the undefined
term is whether the bill's three additions above reach them.

The S1 amendment options are also stronger than they look. Option S1b's "includes" list already
tracks 18 U.S.C. 2711(4) closely. Pointing at that existing definition, or copying its words, is
a drafting move with precedent in the same title, and that is worth saying in the cost note.

## 2. No duty on companies that collect or sell personal data

### What the analysis says now

The bigger-picture map lists "Collection and sale of personal data by private companies" with
reach "untouched" and the note "No duty on collectors or sellers. The data remains available to
other buyers, including foreign ones." Finding S20 is the detail behind it, rated significant and
high confidence.

### The foreign half of that sentence is now wrong, or at least too absolute

Congress enacted a statute on exactly this in 2024. The Protecting Americans' Data from Foreign
Adversaries Act of 2024 is Division I of Public Law 118-50 (April 24, 2024), codified at 15
U.S.C. 9901. Its section 2(a):

> "It shall be unlawful for a data broker to sell, license, rent, trade, transfer, release,
> disclose, provide access to, or otherwise make available personally identifiable sensitive
> data of a United States individual to (1) any foreign adversary country; or (2) any entity
> that is controlled by a foreign adversary."

This is a duty on sellers, aimed at foreign buyers, already on the books. Four limits matter:

1. **It reaches only four countries.** "Foreign adversary country" means "a country specified in
   section 4872(d)(2) of title 10, United States Code" (section 2(c)(4)). In the 2023 edition of
   the Code, 10 U.S.C. 4872(d)(2) defined "covered nation" as North Korea, China, Russia and
   Iran. Sale to a buyer in any other country is untouched by this statute.
2. **It reaches only data brokers, not first-party collectors.** "Data broker" is defined at
   section 2(c)(3)(A) as an entity that for valuable consideration makes available "data of
   United States individuals that the entity did not collect directly from such individuals".
   A company that collects data from its own users and sells it is not a broker under this
   definition. S20's cost note already spots this problem in its own proposed amendment, and the
   same hole exists in the enacted law.
3. **It covers only "personally identifiable sensitive data"**, a defined list at section 2(c)(7)
   that includes government identifiers, health, financial, biometric, genetic and precise
   geolocation data, private communications and login credentials. It is broad but it is a list.
4. **Enforcement is by the Federal Trade Commission only.** Section 2(b)(1) treats a violation as
   a violation of an unfair or deceptive practice rule under section 18(a)(1)(B) of the FTC Act.
   There is no private right of action.

**A cross-reference problem worth flagging.** The statute points at 10 U.S.C. 4872(d)(2). That
was the "covered nation" definition when the statute was enacted in April 2024. Later defense
authorizations restructured section 4872, and in the current text the definitions sit in
subsection (f), with "covered nation" at 4872(f)(2), while subsection (d) is now "Delegation".
I verified both versions: the 2023 edition has the country list at (d)(2), the current text has
it at (f)(2). This is the renumbering failure mode that `docs/roadmap.md` step 310 describes, and
it is now sitting in an enacted statute. This note does not resolve what effect it has, which
would need case law the tool has not read. It is recorded as an observation.

### An executive rule covers more ground than the statute does

This is a rule, not legislation, so it is outside what the lead asked, but it changes the answer
and belongs in the record. The Department of Justice Data Security Program, 28 C.F.R. part 202,
was issued under Executive Order 14117 and the International Emergency Economic Powers Act. The
rule's authority line reads: "50 U.S.C. 1701 et seq.; 50 U.S.C. 1601 et seq.; E.O. 14117, 89 FR
15421." It took effect April 8, 2025.

* 28 C.F.R. 202.301(a): "Except as otherwise authorized pursuant to subparts E or H of this part
  or any other provision of this part, no U.S. person, on or after the effective date, may
  knowingly engage in a covered data transaction involving data brokerage with a country of
  concern or covered person."
* 28 C.F.R. 202.302(a) goes further, and this is the part that matters most for the map's
  sentence. It bars a U.S. person from knowingly engaging in data brokerage "with any foreign
  person that is not a covered person" unless the U.S. person contractually requires that the
  foreign person refrain from onward transfer to a country of concern or covered person. So
  brokerage to buyers in friendly countries is not prohibited, but it is conditioned.
* 28 C.F.R. 202.601(a) lists the countries of concern: China, Cuba, Iran, North Korea, Russia and
  Venezuela. That is a longer list than the statute's four.

I did not verify the rule's enforcement history from a primary source. A secondary search
suggested no public enforcement action had been announced as of mid-2026, which should be treated
as unconfirmed.

### The domestic half of the sentence holds up, with sector exceptions

There is no general federal duty on companies that collect personal data, and no general federal
limit on selling it domestically. As of November 2026 no comprehensive federal consumer privacy
statute has been enacted; several bills are pending, including the SECURE Data Act (H.R. 8413,
introduced April 2026). That status came from a search, not from a primary source, and is labeled
accordingly.

What exists instead is sector law. Three that I opened and read:

* **Consumer reports.** 15 U.S.C. 1681b(a) is a closed list: "any consumer reporting agency may
  furnish a consumer report under the following circumstances and no other". 15 U.S.C. 1681b(f)
  puts the duty on the buyer too: "A person shall not use or obtain a consumer report for any
  purpose unless (1) the consumer report is obtained for a purpose for which the consumer report
  is authorized to be furnished under this section". This is a real duty on a seller, confined to
  consumer reporting agencies.
* **Financial institutions.** 15 U.S.C. 6802(a): "a financial institution may not, directly or
  through any affiliate, disclose to a nonaffiliated third party any nonpublic personal
  information, unless such financial institution provides or has provided to the consumer a
  notice that complies with section 6803 of this title". 15 U.S.C. 6802(b)(1) adds an opt out.
  Notice and opt out, not consent.
* **Motor vehicle records.** 18 U.S.C. 2721(c) controls resale: an authorized recipient "may
  resell or redisclose the information only for a use permitted under subsection (b)", and must
  keep five years of records of who received it and why. This is the one place in federal law
  where a resale chain is tracked.

The general backstop is the FTC Act, 15 U.S.C. 45(a)(1): "Unfair methods of competition in or
affecting commerce, and unfair or deceptive acts or practices in or affecting commerce, are
hereby declared unlawful." That is a conduct standard applied case by case, not a duty about
collection or sale.

Three more sector statutes are relevant and are listed here with citations only. Following the
practice of finding S17's inquiry block, these were **not opened in this pass** and must be
read before they are used: the health privacy provisions at 42 U.S.C. 1320d through 1320d-9 and
their rules, the Children's Online Privacy Protection Act at 15 U.S.C. 6501 through 6506, and
the Video Privacy Protection Act at 18 U.S.C. 2710.

### What this suggests for the analysis

The map's note should lose the word "untouched" or qualify it. A defensible replacement: no
general federal duty on collectors or sellers, but sale of sensitive data to buyers in four named
countries is already unlawful under 15 U.S.C. 9901, an executive rule conditions brokerage to any
foreign buyer, and sector statutes cover consumer reports, financial records and motor vehicle
records.

S20's claim "Any agency or partner outside the bill's reach can still buy" remains right. None of
the laws above stops a government buyer.

## 3. Pending bills, for completeness

The analysis's "others" list names the Fourth Amendment Is Not For Sale Act and the Government
Surveillance Reform Act of 2026, each cited to news coverage. Both now have bill numbers and
official texts, which I read:

* **S. 4082**, introduced March 12, 2026 by Mr. Wyden, with Mr. Lee, Ms. Warren and Ms. Lummis,
  is the Government Surveillance Reform Act of 2026. Its Title II is the Fourth Amendment Is Not
  For Sale Act. So the two entries in the "others" list are one vehicle, not two.
* **H.R. 7816**, introduced March 5, 2026 by Mr. Biggs of Arizona, with Mr. Crane and Mr. Clyde,
  is the Protect Liberty and End Warrantless Surveillance Act of 2026, which also carries the
  data broker purchase ban.

Worth noting for question 1: S. 4082's Title II defines "Federal law enforcement agency" as "a
law enforcement agency of a department or agency of the United States". The leading reform bill
is federal-only as well. The state and local gap the lead asked about is not closed by the
pending legislation either.

Committee status for both bills was not verified from a primary source.

## 4. What the project lead may want to decide

These are decisions, not recommendations Claude can make, because `docs/roadmap.md` line 146
assigns this capability to M3 and marks the version 1 behavior **Proposed**.

1. Whether the bigger-picture map gains a field for law that already covers a gap, and whether
   that lands in version 1 or waits for M3.
2. Whether "reach" labels should be relative to the bill alone, as they are now, or relative to
   the whole body of law a reader would face. These give different answers for both items above.
3. Whether the renumbering problem in 15 U.S.C. 9901's cross-reference to 10 U.S.C. 4872(d)(2)
   should become a knowledge index pattern. The library has no pattern for a cross-reference that
   rots after enactment, and `docs/roadmap.md` step 310 shows the project already treats
   renumbering as a failure mode worth catching.
4. Whether the Mapp v. Ohio quote above is re-verified against the official reporter before any
   of this reaches the tool's output. Working principle 2.3 requires it; this machine could not
   read the reporter PDF.
