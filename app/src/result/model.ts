// The result, read defensively into what the screens draw (spec section 7).
//
// The result is what api/analyse.py returns plus `parts`. Nothing here assumes a field is
// present: a missing list is empty, a missing word is blank, and an unknown severity is minor
// rather than an error.

import type {
  AbsenceScope,
  PartName,
  RawChecks,
  RawFinding,
  RawInquiry,
  RawQuote,
  RawResult,
  Register,
  Section,
  Severity,
} from '../api/types';
import { SEVERITIES } from '../api/types';

type Obj = Record<string, unknown>;
const asObj = (v: unknown): Obj => (v && typeof v === 'object' && !Array.isArray(v) ? (v as Obj) : {});
const str = (v: unknown): string => (typeof v === 'string' ? v : '');
const list = (v: unknown): unknown[] => (Array.isArray(v) ? v : []);

// ---- words for the reader

export const SEVERITY_WORDS: Record<Register, Record<Severity, string>> = {
  plain: { critical: 'Serious', significant: 'Important', minor: 'Minor' },
  professional: { critical: 'Critical', significant: 'Significant', minor: 'Minor' },
};

export const SEVERITY_RANK: Record<Severity, number> = { critical: 0, significant: 1, minor: 2 };

/** The words the live site uses for each promise verdict (demo/template.html, VER and VERP). */
export const VERDICT_WORDS: Record<Register, Record<string, string>> = {
  plain: {
    delivered: 'Yes',
    paper: 'Stated, but nothing makes it happen',
    partly: 'Only partly',
    absent: 'Not in the bill',
    contradicted: 'The bill does the opposite',
  },
  professional: {
    delivered: 'Delivered',
    paper: 'Stated, no mechanism',
    partly: 'Partly',
    absent: 'Not in the text',
    contradicted: 'Contradicted',
  },
};

export const FORCE_WORDS: Record<string, string> = {
  binding: 'Binding law',
  'binding-if-enacted': 'Binding if enacted',
  none: 'No force of law',
  internal: 'Binds the chamber only',
};

export const REACH_WORDS: Record<string, string> = {
  reached: 'Reached',
  partly: 'Partly',
  untouched: 'Untouched',
};

// ---- findings

export interface Quote {
  /** Positions into the normalized text, when they could be found. */
  start: number | null;
  end: number | null;
  text: string;
  section: string;
}

export interface Finding {
  id: string;
  title: string;
  text: string;
  severity: Severity;
  kind: string;
  unit: string;
  quotes: Quote[];
  absenceScope: AbsenceScope | null;
  /** high, medium or low, as the finding step rated it; blank when it was not sent. */
  confidence: string;
  /** Who is in a position to use the finding, by role (P06's who_gains); blank when not sent. */
  whoGains: string;
  /** D142: the question a held finding turns on, when research could not settle it; blank otherwise. */
  worthConsidering: string;
  /** D143 (B14): "professional" for drafting mechanics, left out of the plain view. */
  audience: 'professional' | 'everyone';
  /** D143 (C6): a tradeoff marked important to weigh. */
  weigh: boolean;
  /** D143 (B7): where a missing provision would belong; blank otherwise. */
  where: string;
  /** D143 (B3): statements of law the finding rests on that the tool could not check. */
  uncheckedLaw: string[];
  /** D147 (D4): safeguards from the demo's list that would close a conflict. */
  safeguards: string[];
  /** The pattern family the finding's cited patterns or records belong to; blank when none. */
  family: string;
  pattern: string;
  patternName: string;
  /** Specific inquiry's answers, for a critical finding that was researched. */
  inquiry: Inquiry | null;
  /** The finding in each register that is written. `text` is the one the reader chose. */
  texts: Partial<Record<Register, string>>;
  /** The title in each register that is written (D134). `title` is the one the reader chose. */
  titles: Partial<Record<Register, string>>;
  /** Who could be harmed by what the wording allows, and how (D134). */
  harm: string;
  /** Consolidation's rank across every lens, most serious first (D137); null when unranked. */
  rank: number | null;
}

export interface InquirySource {
  url: string;
  title: string;
  published: string;
  retrievedAt: string;
}

export interface Inquiry {
  question: string;
  items: { heading: string; detail: string; date: string; sources: InquirySource[] }[];
  open: string[];
  unverified: boolean;
  searches: number;
}

export function severityOf(v: unknown): Severity {
  return SEVERITIES.includes(v as Severity) ? (v as Severity) : 'minor';
}

/** A finding about something missing goes under What's missing; the rest are wording problems. */
export function isMissing(f: Finding): boolean {
  return f.absenceScope !== null;
}

/**
 * Place a quote in the normalized text.
 *
 * api/analyse.py records a quote's positions inside the text of the section it names, and a
 * section's text starts after its label and heading, so its positions are not simply the
 * section's char_start plus the offset. The quoted words are carried with it, so they are found
 * inside the section's span first. A quote on the whole measure (section `measure`) is already in
 * the normalized text's own positions. When nothing matches, the positions are left out rather
 * than guessed, and the quote's words are still shown.
 */
export function resolveQuote(raw: RawQuote, text: string | null, sections: Section[]): Quote {
  const words = str(raw.quoted_text);
  const section = str(raw.section_id);
  const start = typeof raw.char_start === 'number' ? raw.char_start : null;
  const end = typeof raw.char_end === 'number' ? raw.char_end : null;
  const none: Quote = { start: null, end: null, text: words, section };
  if (!text) return none;
  if (section === 'measure' || !section) {
    if (start !== null && end !== null && end > start && (!words || text.slice(start, end) === words)) {
      return { start, end, text: words || text.slice(start, end), section };
    }
    if (words) {
      const at = text.indexOf(words);
      if (at >= 0) return { start: at, end: at + words.length, text: words, section };
    }
    return none;
  }
  const sec = sections.find((s) => s.path === section);
  if (sec && words) {
    const at = text.indexOf(words, sec.char_start);
    if (at >= 0 && at + words.length <= sec.char_end) {
      return { start: at, end: at + words.length, text: words, section };
    }
  }
  if (sec && start !== null && end !== null && end > start) {
    const a = sec.char_start + start;
    const b = sec.char_start + end;
    if (!words || text.slice(a, b) === words) return { start: a, end: b, text: words || text.slice(a, b), section };
  }
  if (words) {
    const at = text.indexOf(words);
    if (at >= 0) return { start: at, end: at + words.length, text: words, section };
  }
  return none;
}

function absenceOf(v: unknown): AbsenceScope | null {
  if (v === 'in_this_section' || v === 'in_this_measure' || v === 'beyond_this_measure') return v;
  // An unknown word is read as the widest claim, as api/analyse.py reads it.
  return typeof v === 'string' && v ? 'beyond_this_measure' : null;
}

/** Sources as api/analyse.py sends them: address, title, published and retrieved dates. */
function sourcesFrom(v: unknown): InquirySource[] {
  return list(v)
    .map(asObj)
    .map((s) => ({ url: str(s.url), title: str(s.title), published: str(s.published), retrievedAt: str(s.retrieved_at) }))
    .filter((s) => s.url);
}

export function inquiryFrom(raw: RawInquiry | undefined | null): Inquiry | null {
  if (!raw || typeof raw !== 'object') return null;
  const r = asObj(raw);
  const items = list(r.items)
    .map(asObj)
    .map((x) => ({
      heading: str(x.heading),
      detail: str(x.detail),
      date: str(x.date),
      sources: sourcesFrom(x.sources),
    }))
    .filter((x) => x.heading || x.detail);
  const open = list(r.open).filter((x): x is string => typeof x === 'string' && x.trim() !== '');
  if (!items.length && !open.length) return null;
  return {
    question: str(r.q),
    items,
    open,
    unverified: r.unverified === true,
    searches: typeof r.searches === 'number' ? r.searches : 0,
  };
}

export function findingFrom(raw: RawFinding, index: number, text: string | null, sections: Section[]): Finding {
  const r = asObj(raw);
  const title = str(r.title);
  return {
    id: str(r.claim_id) || 'finding-' + (index + 1),
    title: title || str(r.text).split('. ')[0] || 'Untitled finding',
    text: str(r.text),
    severity: severityOf(r.severity),
    kind: str(r.kind),
    unit: str(r.unit),
    quotes: list(r.quotes).map((q) => resolveQuote(asObj(q) as RawQuote, text, sections)),
    absenceScope: absenceOf(r.absence_scope),
    confidence: str(r.confidence),
    whoGains: str(r.who_gains),
    worthConsidering: str(r.worth_considering),
    audience: r.audience === 'professional' ? 'professional' : 'everyone',
    weigh: r.weigh === true,
    where: str(r.where),
    uncheckedLaw: strs(r.unchecked_law),
    safeguards: strs(r.safeguards),
    family: str(r.family),
    pattern: str(r.pattern),
    patternName: str(r.pattern_name),
    inquiry: inquiryFrom(r.inquiry as RawInquiry | undefined),
    texts: textsFrom(r.texts),
    titles: textsFrom(r.titles),
    harm: str(r.harm),
    rank: typeof r.rank === 'number' ? r.rank : null,
  };
}

function textsFrom(v: unknown): Partial<Record<Register, string>> {
  const o = asObj(v);
  const out: Partial<Record<Register, string>> = {};
  for (const r of ['plain', 'professional'] as const) if (typeof o[r] === 'string') out[r] = o[r] as string;
  return out;
}

/** Most serious first; within a severity, by consolidation's rank (D137), then in the order of the bill. */
export function byReadingOrder(a: Finding, b: Finding): number {
  const s = SEVERITY_RANK[a.severity] - SEVERITY_RANK[b.severity];
  if (s) return s;
  const ra = a.rank ?? Number.MAX_SAFE_INTEGER;
  const rb = b.rank ?? Number.MAX_SAFE_INTEGER;
  if (ra !== rb) return ra - rb;
  const pa = a.quotes[0]?.start ?? Number.MAX_SAFE_INTEGER;
  const pb = b.quotes[0]?.start ?? Number.MAX_SAFE_INTEGER;
  return pa - pb;
}

// ---- parts

export interface Classification {
  short: string;
  vehicle: string;
  function: string;
  force: string;
  money: string;
  banner: string;
  amends: string[];
  committees: string[];
}

export interface Promise_ {
  promise: string;
  source: string;
  verdict: string;
  provision: string;
  why: string;
}

export interface Purpose {
  stated: { text: string; where: string }[];
  /** How the measure has been described in press material: the claim, where it came from, a link. */
  marketed: { text: string; label: string; url: string }[];
  ladder: { mechanism: string; outcome: string; aim: string } | null;
  promises: Promise_[];
}

export interface Question {
  type: string;
  question: string;
  answer: string;
  unverified: boolean;
}

/** What a named group or person in a role actually said or did, with the pages that show it (D129). */
export interface StatedPosition {
  who: string;
  said: string;
  date: string;
  sources: InquirySource[];
}

export interface Stakeholder {
  id: string;
  role: string;
  group: string;
  /** What the role would likely want: a suggestion, inferred from the measure (D128). */
  want: string;
  /** Positions the role has actually taken, each passed by gate 3 (D129). */
  stated: StatedPosition[];
  /** D143 (B11): positions whose source did not pass gate 3, shown as suggestions without it. */
  unconfirmed: { who: string; said: string }[];
}

export interface BiggerPicture {
  issue: string;
  lead: string;
  /** `checked` is what the search of current law found for a partly or untouched row (D130). */
  map: { part: string; reach: string; note: string; checked: string }[];
}

/** One documented tie in a conflict of interest, with the pages it rests on (D121). */
export interface ConflictLink {
  from: string;
  to: string;
  tie: string;
  sources: InquirySource[];
  /** How the link is supported (D122): 'sourced', 'in_the_measure' or 'unconfirmed'. */
  support: string;
  /** The server's plain note on that support, for example "reported in the source shown". */
  supportNote: string;
  /** The tie's date, or "date unknown". */
  date: string;
}

export interface Conflict {
  who: string;
  level: string;
  claim: string;
  detail: string;
  unverified: boolean;
  /** How well the conflict is supported as a whole (D122): 'sourced', 'partly' or 'unconfirmed'. */
  support: string;
  /** Every page the conflict rests on, with its address and dates. */
  sources: InquirySource[];
  /** The ties in order; two or more is the appointment chain. */
  chain: ConflictLink[];
  /** The shown findings about the words that give the office its power. */
  findings: string[];
}

export interface Conflicts {
  list: Conflict[];
  note: string;
}

/** D142 (audit item A4): a cue, the procedural fact, where it came from and the question to ask.
 * No severity and no confidence: it says nothing about whether the measure fails (D39, D49). */
export interface Cue {
  patternId: string;
  factPlain: string;
  factProfessional: string;
  provenance: string;
  questionPlain: string;
  questionProfessional: string;
}

export interface Parts {
  classification: Classification | null;
  purpose: Purpose | null;
  questions: Question[] | null;
  stakeholders: Stakeholder[] | null;
  bigger_picture: BiggerPicture | null;
  conflicts: Conflicts | null;
  /** D142: the cues that passed the gates; null when the result carries none. */
  cues: Cue[] | null;
}

const strs = (v: unknown): string[] => list(v).filter((x): x is string => typeof x === 'string');

/** A part that was never sent is null (still working). A part that was sent is read, however thin. */
export function partsFrom(raw: Partial<Record<PartName, unknown>> | undefined | null): Parts {
  const p = raw ?? {};
  const has = (k: PartName) => Object.prototype.hasOwnProperty.call(p, k);

  let classification: Classification | null = null;
  if (has('classification')) {
    const c = asObj(p.classification);
    classification = {
      short: str(c.short),
      vehicle: str(c.vehicle),
      function: str(c.function),
      force: str(c.force),
      money: str(c.money),
      banner: str(c.banner),
      amends: strs(c.amends),
      committees: strs(c.committees),
    };
  }

  let purpose: Purpose | null = null;
  if (has('purpose')) {
    const u = asObj(p.purpose);
    const ladder = asObj(u.ladder);
    purpose = {
      stated: list(u.stated)
        .map(asObj)
        .map((x) => ({ text: str(x.t), where: str(x.w) }))
        .filter((x) => x.text),
      marketed: list(u.marketed)
        .map(asObj)
        .map((x) => ({ text: str(x.t), label: str(x.l), url: str(x.u) }))
        .filter((x) => x.text),
      ladder:
        str(ladder.mechanism) || str(ladder.outcome) || str(ladder.aim)
          ? { mechanism: str(ladder.mechanism), outcome: str(ladder.outcome), aim: str(ladder.aim) }
          : null,
      promises: list(u.promises)
        .map(asObj)
        .map((x) => ({
          promise: str(x.p),
          source: str(x.src),
          verdict: str(x.v),
          provision: str(x.prov),
          why: str(x.why),
        }))
        .filter((x) => x.promise),
    };
  }

  let questions: Question[] | null = null;
  if (has('questions')) {
    const q = Array.isArray(p.questions) ? p.questions : list(asObj(p.questions).questions);
    questions = q
      .map(asObj)
      .map((x) => ({ type: str(x.ty), question: str(x.q), answer: str(x.a), unverified: x.unverified === true }))
      .filter((x) => x.question);
  }

  let stakeholders: Stakeholder[] | null = null;
  if (has('stakeholders')) {
    const s = Array.isArray(p.stakeholders) ? p.stakeholders : list(asObj(p.stakeholders).stakeholders);
    stakeholders = s
      .map(asObj)
      .map((x) => ({
        id: str(x.id),
        role: str(x.role),
        group: str(x.g),
        want: str(x.want),
        stated: list(x.stated)
          .map(asObj)
          .map((y) => ({
            who: str(y.who),
            said: str(y.said),
            date: str(y.date),
            sources: sourcesFrom(y.sources),
          }))
          .filter((y) => y.said && y.sources.length),
        unconfirmed: list(x.unconfirmed)
          .map(asObj)
          .map((y) => ({ who: str(y.who), said: str(y.said) }))
          .filter((y) => y.said),
      }))
      .filter((x) => x.role);
  }

  let bigger_picture: BiggerPicture | null = null;
  if (has('bigger_picture')) {
    let b = asObj(p.bigger_picture);
    if (!b.issue && !b.map && b.bigger) b = asObj(b.bigger);
    bigger_picture = {
      issue: str(b.issue),
      lead: str(b.lead),
      map: list(b.map)
        .map(asObj)
        .map((x) => ({ part: str(x.part), reach: str(x.reach), note: str(x.note), checked: str(x.checked) }))
        .filter((x) => x.part || x.note),
    };
  }

  let conflicts: Conflicts | null = null;
  if (has('conflicts')) {
    const raw = p.conflicts;
    const c = asObj(raw);
    const items = Array.isArray(raw) ? raw : list(c.conflicts);
    conflicts = {
      list: items
        .map(asObj)
        .map((x) => ({
          who: str(x.who),
          level: str(x.level),
          claim: str(x.claim),
          detail: str(x.detail),
          unverified: x.unverified === true,
          support: str(x.support) || 'sourced',
          sources: sourcesFrom(x.sources),
          // Every link, one or many (D122 shows partial chains); the server's
          // `chain` holds two or more, `links` holds them all.
          chain: list(list(x.links).length ? x.links : x.chain)
            .map(asObj)
            .map((l) => ({
              from: str(l.from),
              to: str(l.to),
              tie: str(l.tie),
              sources: sourcesFrom(l.sources),
              support: str(l.support),
              supportNote: str(l.support_note),
              date: str(l.date),
            }))
            .filter((l) => l.tie),
          findings: strs(x.findings),
        }))
        .filter((x) => x.claim || x.who),
      note: str(c.conf_note),
    };
  }

  // D142 (audit item A4): cues are sent with the finished result only, not as a live part.
  let cues: Cue[] | null = null;
  if (Object.prototype.hasOwnProperty.call(p, 'cues')) {
    cues = list((p as Record<string, unknown>).cues)
      .map(asObj)
      .map((x) => ({
        patternId: str(x.pattern_id),
        factPlain: str(x.fact_plain),
        factProfessional: str(x.fact_professional),
        provenance: str(x.provenance),
        questionPlain: str(x.question_plain),
        questionProfessional: str(x.question_professional),
      }))
      .filter((x) => x.questionPlain || x.questionProfessional);
  }

  return { classification, purpose, questions, stakeholders, bigger_picture, conflicts, cues };
}

// ---- the checks applied

export interface StepNote {
  step: string;
  name: string;
  why: string;
}

/** Which steps ran, which did not and why, and what classification judged about them. */
export interface Checks {
  ran: StepNote[];
  notRun: StepNote[];
  classifySkipped: StepNote[];
  /** Steps classification judged not to apply that ran anyway, because version 1 runs every step. */
  ranAnyway: string[];
}

export function checksFrom(raw: RawChecks | undefined | null): Checks | null {
  if (!raw || typeof raw !== 'object') return null;
  const r = asObj(raw);
  const notes = (v: unknown): StepNote[] =>
    list(v)
      .map(asObj)
      .map((x) => ({ step: str(x.step), name: str(x.name) || str(x.step), why: str(x.why) }))
      .filter((x) => x.step);
  return { ran: notes(r.ran), notRun: notes(r.not_run), classifySkipped: notes(r.classify_skipped), ranAnyway: strs(r.ran_anyway) };
}

// ---- the whole result

export interface Result {
  register: Register;
  /** Every register the result is written in, the chosen one first. Both once the second is written (D105). */
  registers: Register[];
  text: string | null;
  sections: Section[];
  findings: Finding[];
  parts: Parts;
  /** Drafted amendments, when the result has them. Version 1 does not write them yet. */
  amendments: unknown[];
  /** Which checks ran on this measure; null when the result does not say. */
  checks: Checks | null;
  /** The official text's citation and file, for a measure given as a link or a number. */
  source: { cite: string; url: string } | null;
  /** D143 (B8): findings checked and found covered by current law, with the provisions. */
  coveredByLaw: { title: string; cites: string[] }[];
}

function sectionsFrom(v: unknown): Section[] {
  return list(v)
    .map(asObj)
    .filter((s) => typeof s.path === 'string')
    .map((s) => ({
      path: str(s.path),
      heading: str(s.heading),
      char_start: typeof s.char_start === 'number' ? s.char_start : 0,
      char_end: typeof s.char_end === 'number' ? s.char_end : 0,
    }));
}

/**
 * Read a result. `known` is what the screen already has from the stream (the text and sections
 * from intake, and the parts that arrived), used when the result itself leaves them out.
 */
export function resultFrom(
  raw: RawResult | null | undefined,
  known: { text?: string | null; sections?: Section[]; register?: Register; parts?: Partial<Record<PartName, unknown>> } = {},
): Result {
  const r = asObj(raw);
  const text = str(r.text) || known.text || null;
  // The server sends the section list as `section_spans`; `sections` there is a count.
  const ownSections = sectionsFrom(r.section_spans ?? r.sections);
  const sections = ownSections.length ? ownSections : known.sections ?? [];
  const register: Register =
    r.register === 'professional' || r.register === 'plain' ? r.register : known.register ?? 'plain';
  const parts = partsFrom({ ...(known.parts ?? {}), ...asObj(r.parts) });
  const findings = list(r.findings).map((f, i) => findingFrom(asObj(f) as RawFinding, i, text, sections));
  const src = asObj(r.source);
  const cite = [str(src.citation), str(src.version_name)].filter(Boolean).join(', ');
  const source = cite || str(src.url) ? { cite, url: str(src.url) } : null;
  // A second register counts only when every finding carries it, so the switch never shows a
  // register with words missing.
  const other: Register = register === 'plain' ? 'professional' : 'plain';
  const written = list(r.registers).includes(other) && findings.every((f) => typeof f.texts[other] === 'string');
  const registers: Register[] = written ? [register, other] : [register];
  return {
    register,
    registers,
    text,
    sections,
    findings,
    parts,
    amendments: list(r.amendments),
    checks: checksFrom(r.checks_applied as RawChecks | undefined),
    source,
    coveredByLaw: list(r.displaced_by_current_law)
      .map(asObj)
      .map((d) => ({ title: str(d.title), cites: list(d.displaced_by).map(asObj).map((p) => str(p.citation)).filter(Boolean) }))
      .filter((d) => d.title),
  };
}

export function severityCounts(findings: Finding[]): Record<Severity, number> {
  const c: Record<Severity, number> = { critical: 0, significant: 0, minor: 0 };
  for (const f of findings) c[f.severity] += 1;
  return c;
}
