# Legislative Red-Team Tool: Platform Plan

Nov 11, 2026 ·&#32;

## Overview

The tool becomes a shared library: each federal measure is analyzed once, every user lands on that one analysis, and new work happens only when the text changes. Four capabilities sit on top of the verified knowledge index now being built.

| Capability | What the user sees | What it depends on |
| --- | --- | --- |
| Measure identity and deduplication | Searching, pasting a link or uploading a bill that is already analyzed opens its existing analysis | A canonical identifier for every measure and text version |
| Side-by-side comparison | Any two texts aligned passage by passage: an amending bill against the law it amends, versions, competing bills; each change labelled by purpose, with findings beside it | Texts from any source, and an engine that applies amendatory instructions |
| Interest and lobby mapping | Which industries, causes and foreign interests could gain or lose, including unnamed ones, and the sponsors' funding from them | A fixed taxonomy, lobbying disclosures and FEC data |
| Congressional tracking and action panel | Status, the committee the bill was referred to, its members and their office phone numbers, alongside the user's findings | Congress.gov data and a committee roster source |

Scope stays United States federal legislation only. Every factual claim the platform shows about a person, office or interest carries a source; anything inferred is labelled as an inference and shows its reasoning.

## Measure identity and deduplication

Every measure gets one permanent identifier, and every analysis is stored against a specific text version of it, so a repeat submission redirects instead of re-running.

**The identifier.** Congress, measure type and number, for example `119-hr-9694`. The same scheme covers bills (hr, s), joint resolutions (hjres, sjres), concurrent and simple resolutions (hconres, sconres, hres, sres) and enacted laws, which also carry their public law number (Public Law 119-38). Each printed version adds a suffix from the official text version code: `119-hr-9694-ih` for introduced in the House, `-rh` reported, `-eh` engrossed, `-enr` enrolled. These are the codes GovInfo uses in its file names, as in [BILLS-119hr9694ih](https://www.govinfo.gov/content/pkg/BILLS-119hr9694ih/xhtml/BILLS-119hr9694ih.html).

**Resolving what a user gives us.** Every input is turned into an identifier before anything else happens.

| Input | How it resolves |
| --- | --- |
| A bill number ("H.R. 9694", "HR9694") | Normalize; current Congress assumed unless one is given; confirm it exists through the Congress.gov bill endpoint |
| A short or popular title ("Epstein Files Transparency Act II") | Search our library first, then the Congress.gov titles data; show the user the matches to pick from rather than guessing |
| A public law number or U.S. Code citation | Map to the enacting measure through Congress.gov or GovInfo |
| A link (congress.gov, govinfo.gov, house.gov, senate.gov; not a news site, D162, D163) | Read the identifier out of the URL where it is there; otherwise read the house.gov or senate.gov page for bill numbers and bills' names and confirm each (D164) |
| An uploaded file or pasted text | Read the header ("119th CONGRESS", "H. R. 9694") for the identifier; then fingerprint the text and compare it with every stored version |
| A draft with no number | Fingerprint only; stored as a private draft unless the user publishes it |

**Fingerprinting.** The text is normalized (line numbers, page headers and whitespace removed) and hashed. An exact match is the same version. A near match, measured section by section, means a revised version of a known measure, or a draft copied from one. The user is told which.

**What happens on a match.**

1. Same measure, same version, analysis complete: open the existing analysis. No new run.
2. Same measure, same version, analysis still running: open the waiting screen for that run.
3. Same measure, newer version: open the existing analysis with a banner saying a newer text exists, offer to analyze it, and re-run only the sections that changed. Findings on unchanged sections carry over.
4. No match: start a new analysis.

**Freshness.** An analysis records the date it was run and the version of the knowledge index it used. When the index grows, older analyses are flagged as eligible for a re-check rather than silently left behind.

**Open question.** Whether private drafts that a user uploads should ever be matched against other users' drafts. The default proposed here is no: drafts are visible only to their owner and their organization.

## Comparing measures side by side

The tool compares any two legal texts side by side, whether or not either one came through the tool: an amending bill against the law it amends, two versions of one bill, competing bills, or an amendment to a pending bill. Each change is labelled with what it does and why it appears to exist, and findings on the affected text sit beside it.

**Congress already works this way.** The House's Ramseyer rule and the Senate's Cordon rule require committee reports to show [every change a bill makes to existing law](https://webarchive.library.unt.edu/web/20121204181256/http:/thomas.loc.gov/home/lawsmade.bysec/reported.bills.html). Since December 31, 2017, House Rule XXI, clause 12 has also required [comparative prints](https://usgpo.github.io/innovation/resources/Gullickson_BDTF-Feb2018_ComparativePrintProject.pdf) of a bill against current law, and of the text going to the floor against the text as reported. The tool brings the same view to any pair of texts, at any time, with analysis layered on.

**What can be compared.**

| Comparison | Left pane | Right pane | Typical use |
| --- | --- | --- | --- |
| Amending measure against the law it changes | The law as it stands: a public law or a U.S. Code section | The law as it would read | Most amendment bills, such as H.R. 9694 against Public Law 119-38 |
| Version against version | Introduced text | Reported, engrossed or enrolled text | What changed in committee or on the floor |
| Measure against a competing measure | One bill | A companion or rival bill | House and Senate versions; rival approaches to one problem |
| Amendment to a pending measure | The pending measure | The measure as a committee or floor amendment would leave it | Amending an amendment bill; arguing for changes before markup |
| A user's draft against any of the above | Any text | The user's counter-draft | Drafting a further amendment |

**Where the texts come from.** Any source: the library, Congress.gov text versions, GovInfo, the official U.S. Code, or an upload or paste. Neither side needs an existing analysis. The comparison works on the text alone; findings are layered on when an analysis exists, and either side can be sent for analysis from the comparison view.

**How the two sides are lined up.**

- **Amendatory text** ("is amended by striking ... and inserting ..."): the tool carries out each instruction on the target text to produce the as-amended version. An instruction that cannot be carried out, such as words to strike that do not appear, is flagged as a drafting error.
- **Freestanding text** (versions, competing bills): sections are matched by heading, then by matching wording, then by subject. Sections with no match are listed as added or dropped.

**The view.** Two panes, aligned passage by passage, with deletions struck through and insertions highlighted. A margin card on each changed passage gives the kind of change, its purpose label and any findings it affects. A filter shows only the changes that touch findings. A third pane opens for a user's counter-draft.

**Why an amendment exists: purpose labels.** Every change gets one or more labels, suggested from the text and correctable by users.

| Purpose | Signals in the text |
| --- | --- |
| Close a gap or loophole | Strikes an exception; replaces "may" with "shall"; replaces a collective duty with an individual one ("all" to "each"); adds an enforcement route or a private right of action; widens a definition to reach evasions |
| Expand scope | New covered persons, products, agencies or activities |
| Narrow or weaken | Adds exceptions or waivers; raises thresholds; adds discretion; delays dates |
| Update or reauthorize | New dates, dollar amounts or authorizations of appropriations; extends a sunset |
| Respond to a court or agency reading | Overrides a holding; restates a term an agency or court read differently |
| Technical and conforming | Fixes cross-references, punctuation, numbering or names |
| Repeal | Strikes a provision or a whole law |

**Findings beside the changes.** Where the left-hand text has findings, each is marked on the right as closed, narrowed, untouched or worsened, and new problems in the right-hand text are added. The untouched list shows what an amendment leaves open.

**Worked example.** [H.R. 9694, the Epstein Files Transparency Act II](https://www.govinfo.gov/content/pkg/BILLS-119hr9694ih/xhtml/BILLS-119hr9694ih.html), introduced July 15, 2026 and referred to the House Judiciary Committee, amends Public Law 119-38.

| Change in H.R. 9694 | Text it changes in Public Law 119-38 | Suggested purpose |
| --- | --- | --- |
| New section 4: suits by State attorneys general and victims, victim access, State production, classified review, congressional access within 7 days, penalties | None; new section | Close a gap (enforcement); expand scope (who may enforce) |
| New section 2(b)(2): no common law privilege may be invoked to withhold, delay or redact | Section 2(b) | Close a gap |
| Strikes section 2(c)(1)(E), with punctuation fixes to (C) and (D) | Section 2(c)(1) | Close a gap (fewer grounds to withhold); technical |
| "All redactions" becomes "Each redaction" in the justification requirement | Section 2(c)(2) | Close a gap |

**Working on the next amendment.** From any comparison, a user can open a draft pane holding the as-amended text, edit it in plain words, and have the tool write the matching amendatory instructions in House or Senate form. The new draft is then compared against both the original law and the pending amendment.

## Tracking a whole Congress with minimal data

The tool keeps a small metadata record for every bill and resolution in the current Congress and fetches full text only when someone opens, compares, analyzes or follows a measure. That is enough to detect relationships and raise flags across the whole session without storing every text.

**Three storage tiers.**

| Tier | Held for | Contents | When it is filled |
| --- | --- | --- | --- |
| 1. Metadata | Every measure in the Congress | Identifier; official, short and popular titles; sponsor; cosponsor count; committees; latest action and date; policy area; related-bill identifiers; list of text versions with dates and URLs (not the text); targets read from titles | Nightly sync |
| 2. Text | Measures someone has opened, compared, analyzed or followed, plus the laws they amend | Each text version in structured XML, normalized, fingerprinted, split into sections | On demand, then cached by version |
| 3. Analysis | Measures someone asked to analyze | Findings, interest map, comparison results | On request only |

A measure moves up a tier only because a user did something with it, or because it is directly related to a measure users already track. Nothing is analyzed automatically.

**The sync jobs.**

1. **Nightly metadata sweep.** Ask the Congress.gov bill list for every measure updated since the last run, using its update-time window ([fromDateTime and toDateTime](https://ua-libraries-research-data-services.github.io/UALIB_ScholarlyAPI_Cookbook/python/congress.html)). Refresh tier 1 for each. The API allows [5,000 requests an hour](https://github.com/LibraryOfCongress/api.congress.gov), so a night's changes fit comfortably; the first load of a Congress is spread over several nights.
2. **New text feed.** Ask GovInfo's [collections service](https://github.com/usgpo/api) for BILLS packages added or modified since the last run. Each result is a new printed version. Record it in tier 1, and fetch the text only if the measure is in tier 2.
3. **Amendment feed.** Pull House and Senate amendments updated since the last run. Each Congress.gov amendment record names the [bill or earlier amendment it changes](https://github.com/LibraryOfCongress/api.congress.gov/blob/main/Documentation/AmendmentEndpoint.md), with its purpose and latest action.
4. **Tier 2 watch.** For measures in tier 2 only, check actions, committee activity and related bills in detail, and run relationship detection on any newly fetched text.
5. **Relationship detection.** After the sweeps, run the matching described in the next section, and queue flags and alerts.

**What the nightly run touches.** Only measures that changed. A typical night is new introductions, new actions on active bills and a handful of new text versions. Full text is fetched for the measures users are working with and for the laws those measures amend, not for the session.

## Detecting relationships between measures

Most relationships can be spotted from titles and metadata alone, then confirmed from text only when one side is something users are working with. The result is a relationship index the flags read from.

**Relationship types.**

| Type | Example |
| --- | --- |
| Amends a law | H.R. 9694 amends Public Law 119-38 |
| Amends a U.S. Code section | A bill "to amend title 18, United States Code" |
| Amends a pending measure | A House floor amendment to H.R. 9694, or a bill rewriting a bill not yet passed |
| New version of the same measure | H.R. 9694 as reported, after the introduced text |
| Companion | The Senate bill with the same text as a House bill |
| Competing | Another bill on the same problem with a different approach |
| Reintroduction | The same bill brought back in a later Congress |

**Cheap signals, from metadata only.**

- **The official title:** "To amend the \[Act\] ...", "To amend title \[N\], United States Code ...". The Act's name is looked up in a name index built from enacted laws' short titles and the U.S. Code's table of popular names.
- **The short title:** "\[Act\] II", "\[Act\] Amendments Act", "\[Act\] Reauthorization Act".
- **Related bills** as designated by the House, the Senate or the Congressional Research Service on Congress.gov.
- **Amendment records,** which name the measure they change.
- **The CRS summary,** which usually names the law a bill amends.
- **Title and subject similarity** across Congresses, for reintroductions and competing bills.

**Confirmation from text.** When a cheap signal touches a measure in tier 2, the tool fetches the other measure's text (one document) and reads its amendatory instructions. A citation such as "(Public Law 119-38)" or "(18 U.S.C. 1519)" confirms the target and tells the tool which sections change.

**Confidence shown to users.**

| Level | Basis |
| --- | --- |
| Confirmed | The text cites the target, or a Congress.gov amendment record names it |
| Likely | The title names an Act that resolves to one law, or Congress.gov lists the bills as related |
| Possible | Similar subject and title, or a mention in the CRS summary only |

**The relationship index.** One record per pair: the two identifiers, the type, the confidence, the sections affected once known, and the status of the newer measure. It is keyed both ways, so a law's page can list everything that would change it, and a bill's page can show what it changes. The index lives in tier 1 and costs no text storage until a relationship is confirmed.

## What the user sees and does

Users meet comparisons in four ways: a flag on a page, an alert, the Compare button, or an upload. Each one leads to the same view.

&#91;embedded content: comparison workflow · from nightly sync to next steps\]

The background work stops at the flag; full text is fetched only once a user starts a comparison.

**1. Flags on a page.** Every measure page and law page reads the relationship index and shows what applies.

| Page | Flag | Button |
| --- | --- | --- |
| A law (Public Law 119-38) | "2 pending bills would change this law", listing each with its type, confidence, sponsor, status and sections affected | Compare, beside each bill |
| An amending bill (H.R. 9694) | "This bill amends Public Law 119-38, sections 2(b), 2(c) and a new section 4" | Compare with current law |
| Any bill with a newer version | "Reported version available, \[date\]" | Compare versions |
| Any bill with filed amendments | "4 amendments filed for markup" or "for the floor" | Compare, beside each amendment |
| Any bill with a companion or competing bill | "Senate companion: S. \[number\]" | Compare bills |

Confirmed and likely relationships show as flags. Possible ones sit in a collapsed list, "possibly related", with a question for the user: "Does this bill change Public Law 119-38?" Answers feed the relationship index.

**2. Alerts.** A user can follow a measure, a law, a U.S. Code section or a subject. Alerts go in the app and by email, at once or as a daily digest. Each alert opens the comparison with both sides already chosen. Alerts fire when:

- a new measure that would change a followed law or section is introduced, or its link is confirmed
- a followed measure gets a new printed version
- an amendment to a followed measure is filed, adopted or rejected
- a followed measure is referred, marked up, reported or voted on

**3. The Compare button, by hand.** Compare sits in the header of every page. The user picks a left and right side from a bill number, a public law number, a U.S. Code section, a link, a search of the library, or an upload or paste. If one side is an amending bill, the tool offers its target as the other side.

**4. An uploaded draft.** When a user uploads a draft amendment, the tool reads its amendatory instructions and offers comparisons against current law and against any pending measures that change the same sections.

**What happens after Compare.**

1. **Confirm the pair.** The tool shows both sides and the relationship's confidence; the user can swap either side.
2. **Fetch the texts.** Each text is fetched once and cached by version. This takes seconds.
3. **Line them up.** Amendatory text is applied to the target; freestanding texts are matched section by section.
4. **Show the view.** A change list runs down the side, with filters by purpose label and "only changes that touch findings".
5. **Check the changes.** If neither side has been analyzed, the tool offers to check only the changed passages. A full analysis of either side is a separate choice, with its estimated time shown.
6. **Act.** Draft the next amendment from the right-hand pane, or open the action panel for the committee now holding the bill.
7. **Save and share.** The comparison gets its own link. Later visitors see the stored result, recomputed only when either side gets a new version.

## Interest and lobby mapping

The tool surfaces which industries, causes and foreign or government interests could gain or lose from a measure, including ones the text never names, as context for readers who would not know where to look. Each item shows how it was reached and how strong the signal is; none is presented as proof that an interest is behind the bill.

**The taxonomy.** Three tiers, checked on every measure and on every side of every issue.

| Tier | What it covers | Examples |
| --- | --- | --- |
| Economic sectors and industries | Who gains or loses money | Pharmaceuticals and health products, sugar and food processing, defense contractors, oil and gas, renewables, banking, private equity, technology platforms, telecom, insurance, agriculture, real estate, private prisons |
| Single-issue and ideological causes | Who gains or loses on a cause | Foreign policy groups on all sides of a region (pro-Israel and pro-Palestinian, pro-Ukraine and Russia-aligned), gun rights and gun control, abortion rights and anti-abortion, immigration restriction and immigrant advocacy, environmental and anti-regulation groups |
| Government and foreign interests | Which states and institutions gain | Foreign governments and state-owned firms, national security and intelligence agencies, branches of the military, federal agencies gaining budget or discretion, State and local governments |

The proposed starting point for sector codes is the industry and interest-group coding OpenSecrets has used for decades, extended where federal legislation needs finer grain. Its API closed to new registrations in April 2025, so the codes would come from its bulk data, licensed [for non-commercial use with attribution](https://bellingcat.gitbook.io/toolkit/more/all-tools/opensecrets).

**Three kinds of signal, shown separately.**

| Signal | What it is | How the reader sees it |
| --- | --- | --- |
| Inferred from the text | Who the mechanics favor without naming them: a threshold only a few firms meet or fall under; an exemption fitted to one business model; a definition that leaves a product out; a procurement, tax or grant-formula change; a deadline only incumbents can meet; preemption of State rules an industry opposes | "Could benefit" or "could bear costs", with the provision, the reasoning and a signal strength |
| Context | Firms and groups lobbying on the same issue area or on companion bills, using Lobbying Disclosure Act issue codes; past lobbying on the law being amended; campaign money to the sponsors from the sector | "Context", with the data behind it |
| Documented | The text names the group or product; lobbying filings list the bill through the free [Senate LDA API](https://ai-analytics.org/writing/lobbying-disclosure-data/); foreign agent registrations; sourced reporting or testimony | "Documented", with the source linked |

**How inference works.** For each operative provision the pipeline asks who gains money, market share, discretion, delay or protection from liability, and who bears the cost. Each answer is mapped to the taxonomy and then checked against the context and documented signals.

| Signal strength | Rule |
| --- | --- |
| Strong | Documented, or a clear mechanism backed by two or more context signals |
| Moderate | A clear mechanism backed by one context signal |
| Possible | A plausible mechanism with no corroboration yet |

A possible item still shows, labelled as such, with a pointer to where a reader could check it.

**Sponsors, cosponsors and their funding.** For the sponsor and every cosponsor, and for committee members in the action panel, the tool shows campaign money from the sectors on the measure's interest map. That covers contributions from political action committees and from individuals, grouped by employer and sector, for the current and previous election cycles. It counts their campaign committees and leadership PACs. It also shows money from the same field or industry even where that sector is not on the bill's map. FEC data supplies this: the OpenFEC API gives itemized receipts, totals [by employer and by occupation for a committee, and the committees tied to a candidate](https://learn.microsoft.com/en-us/connectors/openfec/), with an API key. Employers and PACs are mapped to sectors with the same coding as the taxonomy.

Each member's card shows the sector's share of their total receipts and whether they sit on the committee the bill was referred to. It also shows whether the same sector reported lobbying on the bill. It reads as data: "received $X from \[sector\] PACs and employees in the 2026 cycle".

**Safeguards.**

- The same checks run on every measure and every member, in both parties.
- Costs are shown beside benefits: a measure that helps one sector often hurts another.
- Inferred items say "could", show the provision and the reasoning, and never assign motive.
- Campaign money is shown with a note that a contribution does not show that a vote was bought.
- Personal ties of named officials still follow the existing conflict-of-interest method.
- Users can propose and dispute entries; proposals appear as possible items marked as user-submitted until reviewed.

## Congressional tracking and the action panel

Every analyzed measure is tracked through Congress, and an action panel turns each finding into a request a user can take to the members who can act on it now. No single public source has all of this, so the panel joins three.

| Need | Source | Note |
| --- | --- | --- |
| Status, actions, cosponsors, related bills, text versions, CRS summary | [Congress.gov API, bill endpoint](https://github.com/LibraryOfCongress/api.congress.gov/blob/main/Documentation/BillEndpoint.md) | Text comes as Formatted Text, PDF or Formatted XML, though not every format exists for every version |
| Committee and subcommittee referrals, markups, reports | Congress.gov bill committees sub-endpoint | Each committee activity is dated: "Referred to", "Markup by", "Reported by" |
| Who sits on that committee | [unitedstates/congress-legislators](https://github.com/unitedstates/congress-legislators), committee-membership-current | The Congress.gov committee endpoint has [no member roster](https://github.com/LibraryOfCongress/api.congress.gov/blob/main/Documentation/CommitteeEndpoint.md); this community-maintained file lists assignments by party and rank, updated periodically |
| Washington office phone and address | [Congress.gov member endpoint](https://github.com/LibraryOfCongress/api.congress.gov/blob/main/Documentation/MemberEndpoint.md) | Gives the D.C. office phone; for House members only the building, not the full address |
| Contact forms and district offices | congress-legislators: legislators-current and legislators-district-offices | Lets users reach the office that serves them, not only the D.C. one |

**Tracking.** A daily job polls Congress.gov for every measure in the library. A new action (referral, hearing, markup, report, floor vote, a newer text version) updates the measure's page and notifies anyone following it. A newer text version triggers the partial re-analysis described under deduplication.

**The panel.** Opened from any finding or from the measure page:

1. Where the bill is now, and the next step at which an amendment can be offered (committee markup, then the floor).
2. The committee and subcommittee it sits in, with the chair and ranking member first, then members by rank.
3. For each member: party, state and district, D.C. office phone, contact form and district offices, with the user's own representative and senators marked when the user has given a ZIP code.
4. The sponsor and cosponsors, who can be asked to offer a fix themselves.
5. The finding in plain language and the professional amendment, ready to copy into a call script, a letter or testimony.

**Limits to state on the panel.** Committee rosters change during a Congress and the community data may lag. The panel shows each roster's as-of date and links to the committee's own site to confirm. The tool supplies contact details and the user's own words; it does not send messages for the user.

**Open questions.**

- Whether to add Senate and House roster files from the chambers' own sites as a cross-check on the community data.
- Whether users may share or co-sign advocacy drafts with each other on the platform.

## Architecture and data model

Every input passes through the resolver first, so the pipeline runs only on text the library has not seen.

&#91;embedded content: platform architecture · resolver, pipeline, library, measure page\]

A match sends the user straight to the stored analysis; a new text goes through the pipeline and is stored before the page renders. Public data feeds the library daily, which is how status changes and new text versions reach existing pages.

**Core records.**

| Record | Key fields |
| --- | --- |
| Measure | Canonical ID, Congress, type, number, titles, sponsor, public law number if enacted |
| Text version | Measure ID, version code, date, source URL, normalized text, fingerprint, section map |
| Analysis | Text version ID, knowledge index version, run date, findings, status |
| Finding | Analysis ID, check record IDs from the index, provisions it rests on, evidence quotes, plain and professional text, amendment |
| Amendment link | Amending measure, target measure or U.S. Code section, the instructions, the scorecard |
| Interest flag | Measure, taxonomy category, direction (gains or loses), signal type (inferred, context, documented), signal strength, reasoning and source |
| Committee referral | Measure, committee, activity, date |
| Follow | User, measure, notification preferences |

Tying each finding to the exact provisions it rests on is the piece the amendment scorer and partial re-analysis both depend on, so it should be built first.

## Build phases and open decisions

The order follows the dependencies: the server and the library come first, because deduplication, tracking and amendment scoring all need stored analyses with stable identifiers.

1. **Server and library.** Hosting, an Anthropic API account, user accounts, the measure and text-version records, the resolver, the existing pipeline moved server-side with web research.
2. **Knowledge index in the pipeline.** Consolidation of the enrichment work finishes; checks run by stage; each finding records the provisions it rests on.
3. **Tracking.** Nightly metadata sync for the whole Congress, the relationship index, page flags, follows and alerts, partial re-analysis of new text versions.
4. **Action panel.** Committee referrals, rosters, member contacts, the user's own members, copy-ready amendment text.
5. **Side-by-side comparison.** Side-by-side comparison of any two texts, applying amendatory instructions, purpose labels, findings beside the changes, and drafting the next amendment. Tested first on H.R. 9694 against Public Law 119-38.
6. **Interest mapping.** Taxonomy, inference from the text, lobbying disclosure matching, FEC funding for sponsors, cosponsors and committee members.

Phases 3 and 4 can run alongside 2. Phase 5 needs phase 2, because the scorer re-runs individual checks.

**Decisions for the team.**

- [ ] Hosting and who holds the API account and its spending limit.
- [ ] Whether analyses are public by default, or private to an organization until published.
- [ ] Licensing: whether OpenSecrets bulk data fits the platform's use, or the sector taxonomy is built from government sources only.
- [ ] Who may propose interest flags, and who reviews them.
- [ ] Whether to cross-check community committee rosters against the chambers' own published rosters.

## Sources

- [H.R. 9694, Epstein Files Transparency Act II, as introduced (GovInfo)](https://www.govinfo.gov/content/pkg/BILLS-119hr9694ih/xhtml/BILLS-119hr9694ih.html)
- [Congress.gov API: bill endpoint](https://github.com/LibraryOfCongress/api.congress.gov/blob/main/Documentation/BillEndpoint.md)
- [Congress.gov API: member endpoint](https://github.com/LibraryOfCongress/api.congress.gov/blob/main/Documentation/MemberEndpoint.md)
- [Congress.gov API: committee endpoint](https://github.com/LibraryOfCongress/api.congress.gov/blob/main/Documentation/CommitteeEndpoint.md)
- [unitedstates/congress-legislators](https://github.com/unitedstates/congress-legislators)
- [Senate LDA lobbying disclosure data](https://ai-analytics.org/writing/lobbying-disclosure-data/)
- [OpenSecrets access and licensing (Bellingcat toolkit)](https://bellingcat.gitbook.io/toolkit/more/all-tools/opensecrets)
- [Ramseyer and Cordon rules (Library of Congress, How Our Laws Are Made)](https://webarchive.library.unt.edu/web/20121204181256/http:/thomas.loc.gov/home/lawsmade.bysec/reported.bills.html)
- [House comparative print requirement, Rule XXI clause 12 (GPO)](https://usgpo.github.io/innovation/resources/Gullickson_BDTF-Feb2018_ComparativePrintProject.pdf)
- [OpenFEC API operations](https://learn.microsoft.com/en-us/connectors/openfec/)
