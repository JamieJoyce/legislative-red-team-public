// The demo's Knowledge base labels and tables that live only in its page script
// (demo/template.html), copied word for word by script for the tool's Knowledge base (D188).
// demoText.test.ts holds each to the demo, so they cannot drift. Do not edit by hand.

/** The pattern groups, in the demo's order. */
export const FAM = {
  "obligation": "Obligation strength",
  "definitions": "Definitions and scope",
  "actors": "Actors and jurisdiction",
  "timing": "Timing and triggers",
  "exceptions": "Exceptions and discretion",
  "enforcement": "Enforcement and remedies",
  "money": "Money",
  "delegation": "Delegation and process",
  "information": "Information and accountability",
  "interaction": "Interaction with other law",
  "constitutional": "Constitutional and litigation exposure",
  "symbolic": "Symbolic and non-binding form",
  "evidence": "Evidence and measurement",
  "market": "Market structure",
  "process": "Process tactics (outside the text)",
  "mechanics": "Sentence and amendatory mechanics",
  "response": "Response of the regulated party",
  "design": "Program design and implementation",
  "conflict": "Conflicts of interest and independence"
} as const;

/** How a pattern can be detected. */
export const DET = {
  "word": "In the words",
  "structure": "Across sections",
  "absence": "Missing",
  "external": "Outside the text",
  "process": "In the process"
} as const;

/** Formal vehicles: vehicle, designation, who must approve, becomes law, typical uses. */
export const VEH = [
  [
    "Bill",
    "H.R., S.",
    "Both chambers and the President",
    "Yes",
    "Most legislation: programs, changes to law, spending, taxes"
  ],
  [
    "Joint resolution",
    "H.J. Res., S.J. Res.",
    "Both chambers and the President",
    "Yes",
    "Continuing appropriations, disapproval of agency rules, war powers"
  ],
  [
    "Constitutional amendment (joint resolution)",
    "H.J. Res., S.J. Res.",
    "Two thirds of both chambers, then three quarters of the States",
    "Amends the Constitution if ratified",
    "Constitutional amendments only"
  ],
  [
    "Concurrent resolution",
    "H. Con. Res., S. Con. Res.",
    "Both chambers; not sent to the President",
    "No",
    "Budget resolution, adjournment, sense of Congress"
  ],
  [
    "Simple resolution",
    "H. Res., S. Res.",
    "One chamber",
    "No",
    "Chamber rules, sense of the House or Senate, commemorations, discipline"
  ]
] as const;

/** Functional types: function, vehicle, what to watch. */
export const FUNC = [
  [
    "Freestanding mandate or program",
    "Bill",
    "Needs its own definitions, enforcement and funding"
  ],
  [
    "Amendatory bill",
    "Bill",
    "Judge only after applying the changes to current law"
  ],
  [
    "Authorization or reauthorization",
    "Bill",
    "Permits spending up to a limit; does not provide the money"
  ],
  [
    "Appropriations, continuing resolution, supplemental",
    "Bill or joint resolution",
    "Usually one fiscal year; limitation riders make policy through funding"
  ],
  [
    "Omnibus or consolidated measure",
    "Bill",
    "Unrelated provisions receive little individual scrutiny"
  ],
  [
    "Reconciliation, revenue, debt limit",
    "Bill",
    "Budget rules shape what can be included"
  ],
  [
    "Repeal, technical corrections, codification",
    "Bill",
    "Check for substantive change under a housekeeping label"
  ],
  [
    "Private bill; commemorative or naming law",
    "Bill",
    "Binding but narrow or symbolic in effect"
  ],
  [
    "Rule disapproval (Congressional Review Act)",
    "Joint resolution",
    "Cancels an agency rule and bars a similar one"
  ],
  [
    "War and emergency measures; arms sale disapproval",
    "Joint resolution",
    "Scope, duration and sunset language"
  ],
  [
    "Budget resolution",
    "Concurrent resolution",
    "Binds congressional procedure, not agencies or the public"
  ],
  [
    "Sense of Congress",
    "Concurrent resolution",
    "No legal effect"
  ],
  [
    "Sense of the House or Senate",
    "Simple resolution",
    "No legal effect"
  ],
  [
    "Commemorative, congratulatory, condolence",
    "Simple resolution",
    "No legal effect"
  ],
  [
    "Chamber rules; special rule for debate",
    "Simple resolution",
    "Binds the chamber; special rules can be self-executing"
  ],
  [
    "Discipline, impeachment, contempt, inquiry",
    "Simple resolution",
    "Internal or accusatory effect"
  ],
  [
    "Amendments: perfecting, substitute, in the nature of a substitute, manager's, en bloc, limitation",
    "Not a measure",
    "The text that passes can differ sharply from the text debated"
  ],
  [
    "Conference report and amendments between the houses",
    "Not a measure",
    "Final compromise text; not open to amendment"
  ],
  [
    "Treaty resolution of ratification; nominations",
    "Senate executive business",
    "Two-thirds vote for treaties"
  ]
] as const;

/** The fifteen question types (also in api/prompts/P03.txt, D139). */
export const QTYPES = [
  [
    "Purpose",
    "What does this claim to achieve: the mechanism, the outcome, or the larger aim?"
  ],
  [
    "Promise to provision",
    "For each promise, which words deliver it, and how strong are they?"
  ],
  [
    "Language",
    "For each may, qualifier, narrowing word and undefined term: what does it allow, and who decides?"
  ],
  [
    "Actors",
    "Who is bound, who is not, who is missing, and who holds discretion?"
  ],
  [
    "Conflicts of interest",
    "Is each person or body the measure puts in charge independent of the people, records or money the measure is about, and what checks that holder?"
  ],
  [
    "System and supply chain",
    "Who creates, holds, moves, sells and uses the regulated thing? Where on that chain does the measure act?"
  ],
  [
    "Industry and incentives",
    "Who profits from the current arrangement, and what is their cheapest way to continue?"
  ],
  [
    "Other routes",
    "If the measure blocks one way of doing something, what other way leads to the same result?"
  ],
  [
    "History",
    "What happened under the closest earlier laws, and how were they avoided?"
  ],
  [
    "Enforcement",
    "If the obligated party does nothing, what happens, and who can force it?"
  ],
  [
    "Capacity",
    "Does this need money, staff, expertise or time the measure does not provide?"
  ],
  [
    "Legal setting",
    "What existing statutes, doctrines and constitutional limits will shape how this is read?"
  ],
  [
    "Affected people",
    "Who bears the effects if this works exactly as written, including those it is meant to protect?"
  ],
  [
    "Time",
    "When does it start and end, and what happens as conditions change?"
  ],
  [
    "Best design",
    "What would the strongest version look like, and what is the smallest set of changes that gets there?"
  ]
] as const;

/** The glossary. */
export const GLOSS = {
  "sense of the House": "A statement of one chamber's opinion. It has no force of law.",
  "simple resolution": "A measure adopted by one chamber only. It is not sent to the President and is not law.",
  "amendatory": "Changes the wording of an existing law by striking or inserting text.",
  "cause of action": "A legal right to bring a lawsuit.",
  "qualified immunity": "A court-made defense that shields officials from damages unless the right they violated was already clearly established.",
  "severability": "A clause saying that if one part is struck down, the rest survives.",
  "cloture": "A Senate vote to end debate, usually needing 60 votes.",
  "engrossed": "The version of a measure as passed by one chamber.",
  "enrolled": "The final version passed by both chambers and sent to the President.",
  "appropriation": "A law that actually provides money.",
  "authorization": "A law that permits spending up to a limit without providing the money.",
  "rule of construction": "An instruction in a statute about how its words should be read.",
  "warrant": "Written permission from a judge to search, based on evidence that a crime is likely.",
  "redact": "To black out words in a document before it is released.",
  "classified": "Government information kept secret for national security reasons.",
  "Fourth Amendment": "The part of the U.S. Constitution that protects people from unreasonable searches by the government.",
  "statute": "A law passed by a legislature.",
  "amendment": "A change to the wording of a bill or a law.",
  "resolution": "A formal statement adopted by Congress or one chamber. Some resolutions have no force of law.",
  "sunset": "A date when a law or part of a law stops having effect unless it is renewed."
} as const;
