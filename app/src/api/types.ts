// The shapes the API sends, typed from docs/spec-live-analysis.md (sections 3, 4 and 7)
// and from what api/web.py and api/live.py return. Every field the server might leave out
// is optional here, and the code that reads it checks first.

export type Register = 'plain' | 'professional';
/** How deep the research goes, chosen with the register (D139). Results stream the same way in both. */
export type Research = 'quick' | 'deep';
export const REGISTERS: readonly Register[] = ['plain', 'professional'];

export type RunState = 'running' | 'done' | 'failed';

/** POST /analyses. Exactly one of text, url (a congress.gov or govinfo.gov link) and bill (its number). */
export interface NewAnalysis {
  text?: string;
  url?: string;
  bill?: string;
  register: Register;
  /** Quick or deep research (D139). Left out, the server uses its default, deep. */
  research?: Research;
  /** Leave to put the finished analysis in the public example library (D105). */
  library_consent?: boolean;
}

/**
 * Where an official text came from, for a measure given as a link or a number (api/fetch_text.py).
 * The `source` event carries it before intake, and the result keeps it.
 */
export interface SourceInfo {
  measure_id?: string;
  text_version_id?: string;
  citation?: string;
  title?: string;
  version?: string;
  version_name?: string;
  /** 'govinfo' or 'congress.gov'. */
  source?: string;
  /** GPO's own identifier, such as BILLS-119s5653is. */
  source_id?: string;
  url?: string;
  format?: string;
  retrieved_at?: string;
  sha256?: string;
  /** True for an official text: it enters the example library without asking (D105). */
  public?: boolean;
}

/** The 202 reply to POST /analyses. */
export interface CreatedReply {
  id: string;
  state: RunState;
  register?: Register;
  events?: string;
  result?: string;
  /** Pasted text only: how it compared with official versions (D165). */
  match?: MatchReply;
}

/**
 * The price of a new analysis before anything runs (POST /quotes, D194). A text already analysed answers
 * `existing: true` with that analysis's id instead of a price.
 */
export interface QuoteReply {
  existing: boolean;
  /** When existing: the analysis to open. */
  id?: string;
  checkout?: string;
  price_cents?: number;
  price_text?: string;
  /** The approved words about the price (api/credits.py visible_terms), shown word for word. */
  terms?: string;
  estimated_seconds?: number;
  source?: { citation?: string; title?: string; version_name?: string; label?: string } | null;
  match?: MatchReply;
}

/** Where a checkout stands (GET /quotes/:id). */
export interface CheckoutReply {
  checkout: string;
  state: 'open' | 'paid' | 'started' | 'expired';
  price_text?: string;
  run?: string;
}

/** A text version, as `api/version_match.py` describes one. */
export interface MatchVersion {
  measure_id?: string | null;
  text_version_id?: string | null;
  citation?: string | null;
  version?: string | null;
  version_name?: string | null;
  version_date?: string | null;
  title?: string | null;
}

/** The server's `match`: docs/spec-live-analysis.md, "Pasted text is compared with official versions". */
export interface MatchReply extends MatchVersion {
  outcome: 'same' | 'differs' | 'none' | 'unchecked';
  differ?: string[];
  missing?: string[];
  added?: string[];
  matching?: number;
  sections?: number;
  also?: MatchVersion[];
  reason?: string;
}

/** Whether each register of a finished analysis is written (D105). */
export type RegisterState = 'ready' | 'coming' | 'failed';

/** What a read says about the example library (D105, api/library.py `describe`). */
export interface LibraryState {
  state: 'entered' | 'waiting' | 'blocked' | 'private';
  source: 'official' | 'upload';
  consent: boolean;
  /** The entry's address in the API, /library/{entry id}, once entered. */
  entry?: string;
}

/** GET /analyses/{id}. */
export interface RunReply {
  id?: string;
  state: RunState;
  register?: Register;
  characters?: number;
  events?: string;
  result?: RawResult;
  error?: string;
  register_states?: Partial<Record<Register, RegisterState>>;
  library?: LibraryState;
  /** On a private draft: true for its owner, false for someone it was shared with (D175). */
  yours?: boolean;
}

/** One row of GET /library. */
export interface LibraryEntrySummary {
  id: string;
  title: string;
  /** 'demo' is one of the demo's six finished analyses (D183), never a run of the tool. */
  source: 'official' | 'upload' | 'demo';
  /** When it entered the library. None for a demo example: the demo records no date for it. */
  entered_at: string | number | null;
  counts: Record<Severity, number>;
  findings: number;
  registers: Register[];
  /** For an official text fetched from a link or a number: its citation, version and file (api/library.py citation_of). */
  citation?: string;
  text_version_id?: string;
  version_name?: string;
  source_url?: string;
}

/** GET /library/{id}: an entry and its output. Always done: an entry is never a live view. */
export interface LibraryEntry extends LibraryEntrySummary {
  state: 'done';
  register?: Register;
  /** A run's output. A demo example has none: it has its demo files instead (D183). */
  result?: RawResult;
  demo?: DemoFiles;
  register_states?: Partial<Record<Register, RegisterState>>;
}

/** One section of the measure, from intake. Character positions are into the normalized text. */
export interface Section {
  path: string;
  heading: string;
  char_start: number;
  char_end: number;
}

/** A position where a possible problem was spotted. No words, by design (spec section 4). */
export interface LeadRef {
  id: string;
  path: string;
  /** The finding step's own words and rating, sent at once since D137, shown as still being checked. */
  title?: string;
  severity?: string;
  kind?: string;
  harm?: string;
  absence?: string;
}

// ---- events (spec section 4). Every event's data carries seq and t.

interface Base {
  seq: number;
  t: number;
}

export interface IntakeData extends Base {
  characters: number;
  text: string;
  sections: Section[];
  /** How long the run is expected to take, from measured runs (M1 step 10, D130). */
  estimated_seconds?: number;
}
export interface StepStartedData extends Base {
  step: string;
  name: string;
  units: number;
}
export interface UnitData extends Base {
  step: string;
  unit: string;
  status?: string;
}
export interface LeadsData extends Base {
  step: string;
  unit: string;
  leads: LeadRef[];
}
export interface StepFinishedData extends Base {
  step: string;
  status?: string;
}
export interface PartData extends Base {
  part: PartName;
  data: unknown;
}
export interface PhaseData extends Base {
  phase: string;
}
export interface DoneData extends Base {
  cleared: string[];
  set_aside: string[];
  result: string;
}
export interface FailedData extends Base {
  error: string;
}
export type SourceData = Base & SourceInfo;

export type LiveEvent =
  | { type: 'source'; data: SourceData }
  | { type: 'intake'; data: IntakeData }
  | { type: 'step_started'; data: StepStartedData }
  | { type: 'unit_started'; data: UnitData }
  | { type: 'unit_finished'; data: UnitData }
  | { type: 'leads'; data: LeadsData }
  | { type: 'step_finished'; data: StepFinishedData }
  | { type: 'part'; data: PartData }
  | { type: 'phase'; data: PhaseData }
  | { type: 'done'; data: DoneData }
  | { type: 'failed'; data: FailedData };

/** What the client hands the reducer. Unknown types are allowed through and ignored there. */
export interface StreamEvent {
  type: string;
  data: unknown;
}

export const EVENT_TYPES = [
  'source',
  'intake',
  'step_started',
  'unit_started',
  'unit_finished',
  'leads',
  'verdicts',
  'merged',
  'step_finished',
  'part',
  'phase',
  'done',
  'failed',
] as const;

// ---- the parts of an analysis, and the result

export type PartName =
  | 'classification'
  | 'purpose'
  | 'questions'
  | 'stakeholders'
  | 'bigger_picture'
  | 'conflicts';

export const PART_NAMES: readonly PartName[] = [
  'classification',
  'purpose',
  'questions',
  'stakeholders',
  'bigger_picture',
  'conflicts',
];

export type Severity = 'critical' | 'significant' | 'minor';
export const SEVERITIES: readonly Severity[] = ['critical', 'significant', 'minor'];

export type AbsenceScope = 'in_this_section' | 'in_this_measure' | 'beyond_this_measure';

/** A quoted passage as api/analyse.py anchors it: positions into the section named. */
export interface RawQuote {
  section_id?: string;
  char_start?: number;
  char_end?: number;
  quoted_text?: string;
}

/** One finding as the result carries it (a claim from api/analyse.py). */
export interface RawFinding {
  claim_id?: string;
  title?: string;
  text?: string;
  severity?: string;
  confidence?: string;
  kind?: string;
  unit?: string;
  step?: string;
  quotes?: RawQuote[];
  absence_scope?: string | null;
  /** Adversarial review's (P06) "who is in a position to use this", by role. */
  who_gains?: string;
  /** The pattern family of the first pattern or record the finding cites, and all of them. */
  family?: string;
  families?: string[];
  /** The first pattern the finding cites, by id and name. */
  pattern?: string;
  pattern_name?: string;
  /** Specific inquiry (P08) on a critical finding: the answers that passed the gates. */
  inquiry?: RawInquiry;
  /** D142: a held finding research could not settle, shown with the question it turns on. */
  worth_considering?: string;
  /** The finding in each register, once the second one is written (D105). */
  texts?: Partial<Record<Register, string>>;
}

/** A web source an inquiry answer rests on: a page the research step read in full. */
export interface RawInquirySource {
  url?: string;
  title?: string;
  /** When the page says it was published or updated, YYYY-MM-DD, or blank. */
  published?: string;
  /** When the page was read, as the provider stamped it. */
  retrieved_at?: string;
}

export interface RawInquiry {
  q?: string;
  items?: { claim_id?: string; heading?: string; detail?: string; date?: string; sources?: RawInquirySource[] }[];
  /** What is still open: what the step could not settle, and each answer not shown, with why. */
  open?: string[];
  unverified?: boolean;
  searches?: number;
  fetches?: number;
}

/** Which checks ran, and what classification (P01) said about them (api/analyse.py checks_applied). */
export interface RawChecks {
  ran?: { step?: string; name?: string }[];
  not_run?: { step?: string; name?: string; why?: string }[];
  classify_runs?: { step?: string; name?: string }[];
  classify_skipped?: { step?: string; name?: string; why?: string }[];
  ran_anyway?: string[];
}

/** The result object: what api/analyse.py returns, plus parts (spec section 7). */
export interface RawResult {
  state?: string;
  register?: string;
  findings?: RawFinding[];
  parts?: Partial<Record<PartName, unknown>>;
  leads?: LeadRef[];
  amendments?: unknown;
  /** The normalized measure, so a finished result reads without the stream. */
  text?: string;
  /** A count of sections on the server. Read as a list only if one is sent. */
  sections?: unknown;
  /** Each section's path, heading and span in `text` (the server's list; `sections` is a count there). */
  section_spans?: unknown;
  checks_applied?: RawChecks;
  /** Where the text came from, when the measure was given as a link or a number. */
  source?: SourceInfo;
  /** The registers the result is written in: both, once the second is written (D105). */
  registers?: string[];
  /** Parts the public library holds back for review, such as conflicts. */
  held_for_review?: string[];
}

/** GET /figures: what the front page states, counted from the data. A figure the server cannot count is null. */
export interface Figures {
  index_records: number | null;
  patterns: number | null;
  law_sections: number | null;
}

/** A demo example's files as api/demo_examples.py sends them, read unchanged from demo/ (D183). */
export interface DemoFiles {
  analysis: unknown;
  text: unknown;
  pro: Record<string, string>;
  plain: Record<string, string>;
  cues: { id: string; name: string; plain: string; check: string; family: string; detect: 'word'; cues: string[] }[];
}

/** GET /knowledge: the Knowledge base page's material, from the tool's own files (D180, D188). */
export interface KnowledgePattern {
  id: string;
  name: string;
  family: string;
  detect: string;
  origin: string;
  headings: string[];
  plain: string;
  check: string;
  fix: string;
  /** How many index records the pattern is drawn from. */
  records: number;
}

export interface KnowledgeSource {
  title: string;
  category: string;
  jurisdiction: string;
  url: string;
  records: number;
}

export interface ConflictType {
  id: string;
  name: string;
  plain: string;
  check: string;
  guard: string;
  ex?: string;
  src?: { l: string; u?: string };
  src2?: { l: string; u?: string };
}

export interface Knowledge {
  patterns: KnowledgePattern[];
  sources: KnowledgeSource[];
  standards: { n: string; who: string; u?: string; says: string; public?: boolean }[];
  tensions: { topic: string; says: string; but: string; src?: string; url?: string }[];
  /** The tool's steps in the order they run, and the checks every result passes. */
  method: { steps: { id: string; name: string; does: string }[]; checks: string[] };
  style: {
    test: string;
    all: string[];
    plain: string[];
    pro: string[];
    examples: { bad: string; why: string; plain: string; pro: string }[];
  };
  coi: {
    intro: string;
    jobs: string[];
    ties: string[];
    levels: [string, string][];
    guards: string[];
    neutral: string;
    types: ConflictType[];
  };
}
