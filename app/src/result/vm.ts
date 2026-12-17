// The view model every result view renders from. It is shaped like an analysis on the demo site
// (demo/template.html, the `analysis` of a measure), so that everything the demo shows can be
// shown here whenever the data is present (docs/demo-parity.md).
//
// Two things fill it:
//
//   analysisFrom(raw)        reads an analysis in the demo's own shape, defensively. The
//                            fixtures ?fixture=granite-full and ?fixture=baaja-full use it.
//   measureFromResult(r)     the adapter from a version 1 result (model.ts). It fills what the
//                            version 1 pipeline produces and leaves the rest empty.
//
// Nothing here assumes a field is present: a missing list is empty, a missing word is blank.

import type { Register, Section } from '../api/types';
import { sectionLabel } from '../live/phase';
import { paragraphs } from '../text/paragraphs';
import type { Checks, Inquiry as ResultInquiry, InquirySource, Result } from './model';

type Obj = Record<string, unknown>;
const asObj = (v: unknown): Obj => (v && typeof v === 'object' && !Array.isArray(v) ? (v as Obj) : {});
const str = (v: unknown): string => (typeof v === 'string' ? v : typeof v === 'number' ? String(v) : '');
const list = (v: unknown): unknown[] => (Array.isArray(v) ? v : v && typeof v === 'object' ? [v] : []);
const strs = (v: unknown): string[] => list(v).map(str).filter(Boolean);

// ---- the shape

export interface Source {
  l: string;
  u: string;
}

/** Where a finding's words are. `q` inside `ctx` inside a block, every `q` when `all`, or a known span. */
export interface Anchor {
  q: string;
  ctx?: string;
  all?: boolean;
  /** Character positions into the whole text, when the result gives them. */
  at?: { start: number; end: number };
}

export interface Op {
  t: 'replace' | 'insert' | 'append';
  q?: string;
  ctx?: string;
  all?: boolean;
  before?: string;
  after?: string;
  w: string;
}

export interface Amendment {
  id: string;
  label: string;
  instr: string;
  cost: string;
  ops: Op[];
}

export type Position = 'keep' | 'close' | 'depends';

export interface View2 {
  /** The stakeholder id in `stake`. */
  r: string;
  pos: Position;
  why: string;
  s: Source[];
}

export interface TwoSided {
  m: string;
  keep: string[];
  close: string[];
  dec: string;
  views: View2[];
}

export interface InquiryItem {
  h: string;
  d: string;
  s: Source[];
}

export interface Inquiry {
  q: string;
  items: InquiryItem[];
  open: string;
  unverified: boolean;
}

export type Kind = 'defect' | 'risk' | 'tradeoff' | 'notice';
export type Sev = 'critical' | 'significant' | 'minor';
export type Det = 'word' | 'structure' | 'absence' | 'external' | 'process';

export interface VFinding {
  id: string;
  kind: Kind;
  sev: Sev;
  conf: string;
  fam: string;
  pat: string;
  det: Det;
  a: Anchor[];
  where: string;
  /** The section path a finding belongs to, when the result names one. Places an absence. */
  path: string;
  title: string;
  plain: string;
  tech: string;
  use: string;
  s: Source[];
  am: Amendment[];
  two: TwoSided | null;
  inq: Inquiry | null;
  /** D142: "Question worth considering": what a held finding turns on, when research could not settle it. */
  wc: string;
  /** D143 (C6): a tradeoff marked important to weigh. */
  weigh: boolean;
  /** D143 (B3): statements of law the finding rests on that were not checked. */
  unl: string[];
  /** D143 (B7): where a missing provision would belong. */
  goes: string;
  /** D147 (D4): safeguards that would close a conflict. */
  sg: string[];
  aud: 'pro' | 'everyone';
  note: boolean;
  unverified: boolean;
}

export interface Promise2 {
  p: string;
  src: string;
  v: string;
  prov: string;
  why: string;
}

export interface Question2 {
  ty: string;
  q: string;
  a: string;
  s: Source[];
  unverified: boolean;
}

export interface Stake {
  id: string;
  role: string;
  g: string;
  want: string;
  s: Source[];
  /** D143 (B11): positions whose source did not pass, shown as suggestions without it. */
  unconfirmed: { who: string; said: string }[];
}

/** One documented tie: who to whom, as its source states it, and the pages it rests on. */
export interface ConflictTie {
  from: string;
  to: string;
  tie: string;
  s: Source[];
  /** 'sourced', 'in_the_measure', 'unconfirmed' or '' (D122). */
  support: string;
  /** Plain note on the support, shown beside an unconfirmed link. */
  note: string;
  /** The tie's date, or "date unknown". */
  date: string;
}

export interface Conflict {
  who: string;
  level: string;
  claim: string;
  detail: string;
  s: Source[];
  unverified: boolean;
  /** 'sourced', 'partly', 'unconfirmed' or '' for a hand-written analysis (D122). */
  support: string;
  /** The ties in order when there are two or more: the appointment chain (D121). */
  chain: ConflictTie[];
  /** Ids of the findings about the words that give the office its power (the demo's `f`). */
  f: string[];
}

export interface Bigger {
  issue: string;
  lead: string;
  map: { part: string; reach: string; note: string; s: Source[]; checked?: string }[];
  binding: { goal: string; need: string }[];
  others: { l: string; u: string; n: string }[];
}

export interface Classification2 {
  vehicle: string;
  function: string;
  stage: string;
  force: string;
  banner: string;
  checks: string;
  card: string;
}

export interface Analysis {
  id: string;
  short: string;
  cite: string;
  sponsor: string;
  status: string;
  sourceUrl: string;
  cls: Classification2;
  purpose: {
    stated: { t: string; w: string }[];
    marketed: { t: string; l: string; u: string }[];
    ladder: { mechanism: string; outcome: string; aim: string } | null;
  };
  promises: Promise2[];
  questions: Question2[];
  findings: VFinding[];
  bigger: Bigger | null;
  /** D142 (audit item A4): procedural cues, each a fact, its source and a question, by register. */
  pcues: { fact: Record<'plain' | 'professional', string>; prov: string; q: Record<'plain' | 'professional', string> }[];
  /** D143 (B8): findings checked and found covered by current law, for professional readers. */
  covered: { t: string; c: string[] }[];
  stake: Stake[];
  conflicts: Conflict[];
  conf_note: string;
  /** Produced from the text alone, with nothing researched: shown as a warning. */
  live: boolean;
}

/** One line of the measure: a block on the demo site, a paragraph in the app. */
export interface Block {
  index: number;
  /** Character positions into the whole text. */
  start: number;
  end: number;
  text: string;
  indent: number;
  heading: boolean;
  section: string | null;
}

/** A phrase the pattern library watches for, found in the text. Not a finding (demo cueScan). */
export interface Cue {
  i: number;
  bi: number;
  s: number;
  e: number;
  pid: string;
  pname: string;
  check: string;
  fam: string;
  phrase: string;
  name: string;
}

export interface Measure {
  /** Keys the accepted amendments in the browser. */
  id: string;
  text: string;
  blocks: Block[];
  sections: Section[];
  /** The analysis in each register that exists. At least one does. */
  registers: Partial<Record<Register, Analysis>>;
  register: Register;
  cues: Cue[];
}

// ---- words for the reader (demo/template.html: FAM, DET, KIND, KINDP, SEVP, VER, VERP, FORCE, POS)

export const FAM: Record<string, string> = {
  obligation: 'Obligation strength',
  definitions: 'Definitions and scope',
  actors: 'Actors and jurisdiction',
  timing: 'Timing and triggers',
  exceptions: 'Exceptions and discretion',
  enforcement: 'Enforcement and remedies',
  money: 'Money',
  delegation: 'Delegation and process',
  information: 'Information and accountability',
  interaction: 'Interaction with other law',
  constitutional: 'Constitutional and litigation exposure',
  symbolic: 'Symbolic and non-binding form',
  evidence: 'Evidence and measurement',
  market: 'Market structure',
  process: 'Process tactics (outside the text)',
  mechanics: 'Sentence and amendatory mechanics',
  response: 'Response of the regulated party',
  design: 'Program design and implementation',
  conflict: 'Conflicts of interest and independence',
};

export const DET: Record<Det, string> = {
  word: 'In the words',
  structure: 'Across sections',
  absence: 'Missing',
  external: 'Outside the text',
  process: 'In the process',
};

export const KINDS: Kind[] = ['defect', 'risk', 'tradeoff', 'notice'];

export const KIND_WORDS: Record<Register, Record<Kind, string>> = {
  professional: { defect: 'Defect', risk: 'Risk', tradeoff: 'Trade-off', notice: 'Notice' },
  // "Doesn't work as written", not "Mistake" (D135): the tool cannot know whether wording was
  // intended, and the problem is the same either way.
  plain: { defect: "Doesn't work as written", risk: 'Possible gap', tradeoff: 'Trade-off', notice: 'Good to know' },
};

export const SEV_WORDS: Record<Register, Record<Sev, string>> = {
  professional: { critical: 'critical', significant: 'significant', minor: 'minor' },
  plain: { critical: 'Serious', significant: 'Important', minor: 'Minor' },
};

export const SEVN: Record<Sev, number> = { critical: 0, significant: 1, minor: 2 };

export const VER: Record<string, string> = {
  delivered: 'Delivered',
  paper: 'Stated, no mechanism',
  partly: 'Partly',
  absent: 'Not in the text',
  contradicted: 'Contradicted',
};

export const VERP: Record<string, string> = {
  delivered: 'Yes',
  paper: 'Stated, but nothing makes it happen',
  partly: 'Only partly',
  absent: 'Not in the bill',
  contradicted: 'The bill does the opposite',
};

export const FORCE: Record<string, string> = {
  binding: 'Binding law',
  'binding-if-enacted': 'Binding if enacted',
  none: 'No force of law',
  internal: 'Binds the chamber only',
};

export const REACH: Record<string, string> = {
  reached: 'Reached',
  partly: 'Partly',
  untouched: 'Untouched',
  named: 'Named only',
};

export const POS: Record<Position, string> = { keep: 'Keep as written', close: 'Change the text', depends: 'Depends' };

/** The demo's glossary (GLOSS). The first use of each term in a passage carries its meaning. */
export const GLOSS: Record<string, string> = {
  'sense of the House': 'A statement of one chamber\'s opinion. It has no force of law.',
  'simple resolution': 'A measure adopted by one chamber only. It is not sent to the President and is not law.',
  amendatory: 'Changes the wording of an existing law by striking or inserting text.',
  'cause of action': 'A legal right to bring a lawsuit.',
  'qualified immunity':
    'A court-made defense that shields officials from damages unless the right they violated was already clearly established.',
  severability: 'A clause saying that if one part is struck down, the rest survives.',
  cloture: 'A Senate vote to end debate, usually needing 60 votes.',
  engrossed: 'The version of a measure as passed by one chamber.',
  enrolled: 'The final version passed by both chambers and sent to the President.',
  appropriation: 'A law that actually provides money.',
  authorization: 'A law that permits spending up to a limit without providing the money.',
  'rule of construction': 'An instruction in a statute about how its words should be read.',
  warrant: 'Written permission from a judge to search, based on evidence that a crime is likely.',
  redact: 'To black out words in a document before it is released.',
  classified: 'Government information kept secret for national security reasons.',
  'Fourth Amendment': 'The part of the U.S. Constitution that protects people from unreasonable searches by the government.',
  statute: 'A law passed by a legislature.',
  amendment: 'A change to the wording of a bill or a law.',
  resolution: 'A formal statement adopted by Congress or one chamber. Some resolutions have no force of law.',
  sunset: 'A date when a law or part of a law stops having effect unless it is renewed.',
};

// ---- reading an analysis in the demo's shape

function sources(v: unknown): Source[] {
  return list(v)
    .map(asObj)
    .map((x) => ({ l: str(x.l), u: str(x.u) }))
    .filter((x) => x.l || x.u);
}

function anchorsOf(v: unknown): Anchor[] {
  return list(v)
    .map(asObj)
    .filter((x) => str(x.q))
    .map((x) => {
      const a: Anchor = { q: str(x.q) };
      if (str(x.ctx)) a.ctx = str(x.ctx);
      if (x.all === true) a.all = true;
      const at = asObj(x.at);
      if (typeof at.start === 'number' && typeof at.end === 'number') a.at = { start: at.start, end: at.end };
      return a;
    });
}

const OPS = new Set(['replace', 'insert', 'append']);

function amendmentsOf(v: unknown): Amendment[] {
  return list(v)
    .map(asObj)
    .filter((x) => str(x.id) || str(x.instr))
    .map((x, i) => ({
      id: str(x.id) || 'am-' + (i + 1),
      label: str(x.label) || 'Amendment',
      instr: str(x.instr),
      cost: str(x.cost),
      ops: list(x.ops)
        .map(asObj)
        .filter((o) => OPS.has(str(o.t)))
        .map((o) => {
          const op: Op = { t: str(o.t) as Op['t'], w: str(o.w) };
          for (const k of ['q', 'ctx', 'before', 'after'] as const) if (str(o[k])) op[k] = str(o[k]);
          if (o.all === true) op.all = true;
          return op;
        }),
    }));
}

function twoOf(v: unknown): TwoSided | null {
  if (!v || typeof v !== 'object') return null;
  const t = asObj(v);
  return {
    m: str(t.m),
    keep: strs(t.keep),
    close: strs(t.close),
    dec: str(t.dec),
    views: list(t.views)
      .map(asObj)
      .filter((x) => str(x.r) && (x.pos === 'keep' || x.pos === 'close' || x.pos === 'depends'))
      .map((x) => ({ r: str(x.r), pos: x.pos as Position, why: str(x.why), s: sources(x.s) })),
  };
}

function inqOf(v: unknown): Inquiry | null {
  if (!v || typeof v !== 'object') return null;
  const q = asObj(v);
  const items = list(q.items)
    .map(asObj)
    .filter((x) => str(x.h))
    .map((x) => ({ h: str(x.h), d: str(x.d), s: sources(x.s) }));
  if (!items.length) return null;
  return { q: str(q.q), items, open: str(q.open), unverified: q.unverified === true };
}

const KIND_SET = new Set<string>(KINDS);
const SEV_SET = new Set<string>(['critical', 'significant', 'minor']);
const DET_SET = new Set<string>(Object.keys(DET));

export function findingOf(v: unknown, i: number): VFinding {
  const f = asObj(v);
  return {
    id: str(f.id) || 'F' + (i + 1),
    kind: (KIND_SET.has(str(f.kind)) ? str(f.kind) : 'risk') as Kind,
    sev: (SEV_SET.has(str(f.sev)) ? str(f.sev) : 'minor') as Sev,
    conf: str(f.conf),
    fam: str(f.fam),
    pat: str(f.pat),
    det: (DET_SET.has(str(f.det)) ? str(f.det) : 'word') as Det,
    a: anchorsOf(f.a),
    where: str(f.where),
    path: str(f.path),
    title: str(f.title) || 'Untitled finding',
    plain: str(f.plain),
    tech: str(f.tech),
    use: str(f.use),
    s: sources(f.s),
    am: amendmentsOf(f.am),
    two: twoOf(f.two),
    inq: inqOf(f.inq),
    wc: str(f.wc),
    weigh: f.weigh === true,
    unl: list(f.unl).filter((x): x is string => typeof x === 'string'),
    goes: str(f.goes),
    sg: list(f.sg).filter((x): x is string => typeof x === 'string'),
    aud: f.aud === 'pro' ? 'pro' : 'everyone',
    note: f.note === true,
    unverified: f.unverified === true,
  };
}

export function analysisFrom(raw: unknown): Analysis {
  const A = asObj(raw);
  const cls = asObj(A.cls);
  const purpose = asObj(A.purpose);
  const ladder = asObj(purpose.ladder);
  const bigger = A.bigger && typeof A.bigger === 'object' ? asObj(A.bigger) : null;
  return {
    id: str(A.id),
    short: str(A.short),
    cite: str(A.cite),
    sponsor: str(A.sponsor),
    status: str(A.status),
    sourceUrl: str(A.sourceUrl),
    cls: {
      vehicle: str(cls.vehicle),
      function: str(cls.function),
      stage: str(cls.stage),
      force: str(cls.force),
      banner: str(cls.banner),
      checks: str(cls.checks),
      card: str(cls.card),
    },
    purpose: {
      stated: list(purpose.stated)
        .map(asObj)
        .map((x) => ({ t: str(x.t), w: str(x.w) }))
        .filter((x) => x.t),
      marketed: list(purpose.marketed)
        .map(asObj)
        .map((x) => ({ t: str(x.t), l: str(x.l), u: str(x.u) }))
        .filter((x) => x.t),
      ladder:
        str(ladder.mechanism) || str(ladder.outcome) || str(ladder.aim)
          ? { mechanism: str(ladder.mechanism), outcome: str(ladder.outcome), aim: str(ladder.aim) }
          : null,
    },
    promises: list(A.promises)
      .map(asObj)
      .map((x) => ({ p: str(x.p), src: str(x.src), v: str(x.v), prov: str(x.prov), why: str(x.why) }))
      .filter((x) => x.p),
    questions: list(A.questions)
      .map(asObj)
      .map((x) => ({ ty: str(x.ty), q: str(x.q), a: str(x.a), s: sources(x.s), unverified: x.unverified === true }))
      .filter((x) => x.q),
    findings: list(A.findings).map(findingOf),
    pcues: [],
    covered: [],
    bigger: bigger
      ? {
          issue: str(bigger.issue),
          lead: str(bigger.lead),
          map: list(bigger.map)
            .map(asObj)
            .map((x) => ({ part: str(x.part), reach: str(x.reach), note: str(x.note), s: sources(x.s) }))
            .filter((x) => x.part || x.note),
          binding: list(bigger.binding)
            .map(asObj)
            .map((x) => ({ goal: str(x.goal), need: str(x.need) }))
            .filter((x) => x.goal || x.need),
          others: list(bigger.others)
            .map(asObj)
            .map((x) => ({ l: str(x.l), u: str(x.u), n: str(x.n) }))
            .filter((x) => x.l),
        }
      : null,
    stake: list(A.stake)
      .map(asObj)
      .map((x, i) => ({ id: str(x.id) || 'r' + (i + 1), role: str(x.role), g: str(x.g), want: str(x.want), s: sources(x.s), unconfirmed: [] }))
      .filter((x) => x.role),
    conflicts: list(A.conflicts)
      .map(asObj)
      .map((x) => ({
        who: str(x.who),
        level: str(x.level),
        claim: str(x.claim),
        detail: str(x.detail),
        s: sources(x.s),
        unverified: x.unverified === true,
        support: '',
        chain: [],
        f: list(x.f).filter((v): v is string => typeof v === 'string'),
      }))
      .filter((x) => x.claim || x.who),
    conf_note: str(A.conf_note),
    live: A.live === true,
  };
}

// ---- blocks

/** The text's lines as blocks, with the depth and section each paragraph has in the app. */
export function blocksFromText(text: string, sections: Section[]): Block[] {
  return paragraphs(text, sections).map((p, i) => ({
    index: i,
    start: p.start,
    end: p.end,
    text: p.text,
    indent: p.depth,
    heading: p.heading,
    section: p.section,
  }));
}

/** Blocks in the demo's shape (demo/texts/<id>.json), joined into one text with a newline each. */
export function blocksFromDemo(raw: unknown): { text: string; blocks: Block[] } {
  const out: Block[] = [];
  let at = 0;
  const parts: string[] = [];
  list(asObj(raw).blocks)
    .map(asObj)
    .forEach((b, i) => {
      const t = str(b.text);
      if (i > 0) at += 1;
      out.push({
        index: i,
        start: at,
        end: at + t.length,
        text: t,
        indent: typeof b.indent === 'number' ? b.indent : 0,
        heading: b.kind === 'heading',
        section: null,
      });
      parts.push(t);
      at += t.length;
    });
  return { text: parts.join('\n'), blocks: out };
}

// ---- the adapter from a version 1 result

const MONTHS = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'];

/** An ISO date or timestamp as the demo writes dates ("March 3, 2026"); anything else as it is. */
export function longDate(v: string): string {
  const m = /^(\d{4})-(\d{2})-(\d{2})/.exec(v || '');
  if (!m) return v || '';
  const month = MONTHS[Number(m[2]) - 1];
  return month ? `${month} ${Number(m[3])}, ${m[1]}` : v;
}

/** A source a researched answer rests on, labeled with its publisher or title and its date. */
export function inquirySource(s: InquirySource): Source {
  const name = s.title || s.url.replace(/^https?:\/\//, '').split('/')[0] || s.url;
  const when = s.published ? longDate(s.published) : s.retrievedAt ? 'read ' + longDate(s.retrievedAt) : '';
  return { l: when ? `${name}, ${when}` : name, u: s.url };
}

/** Specific inquiry's answers in the demo's shape: the question, each item with its sources, what is open. */
export function inqFrom(q: ResultInquiry | null): Inquiry | null {
  if (!q) return null;
  const items = q.items.map((x) => ({ h: x.heading, d: x.detail, s: x.sources.map(inquirySource) }));
  if (!items.length && !q.open.length) return null;
  return { q: q.question, items, open: q.open.join(' '), unverified: q.unverified };
}

/** "Checks applied", from what ran and what classification judged (professional Overview). */
export function checksText(c: Checks | null): string {
  if (!c || (!c.ran.length && !c.notRun.length)) return '';
  const out: string[] = [];
  if (c.ran.length) out.push('Ran: ' + c.ran.map((x) => x.name).join(', ') + '.');
  for (const x of c.notRun) out.push(`Not run: ${x.name}${x.why ? ', because ' + x.why : ''}.`);
  for (const x of c.classifySkipped) {
    const anyway = c.ranAnyway.includes(x.step);
    const why = x.why ? ` (${x.why.replace(/\.$/, '')})` : '';
    out.push(
      `Classification judged ${x.name} not to apply${why}${anyway ? '; it ran anyway, because version 1 runs every step' : ''}.`,
    );
  }
  return out.join(' ');
}

/**
 * A version 1 result as the view model. It fills what the pipeline produces (findings with their
 * title, written text, severity, kind, confidence and quoted passages, what the wording lets
 * someone do, the pattern family, and for a critical finding the specifics found by research;
 * classification with the checks applied, purpose, promises, questions, stakeholders, the bigger
 * picture and conflicts) and leaves empty what it does not produce yet: sources on findings,
 * two-sided views and amendments. docs/demo-parity.md lists each.
 */
export function measureFromResult(result: Result, id = 'result'): Measure {
  const text = result.text ?? '';
  const blocks = text ? blocksFromText(text, result.sections) : [];
  const c = result.parts.classification;
  const u = result.parts.purpose;
  const b = result.parts.bigger_picture;
  const conf = result.parts.conflicts;
  const label = (unit: string) => {
    if (!unit || unit === 'measure') return '';
    const s = result.sections.find((x) => x.path === unit);
    return s ? sectionLabel(s) : unit;
  };
  const findingsIn = (register: Register): VFinding[] => result.findings.map((f, i) => {
    const anchors: Anchor[] = f.quotes
      .filter((q) => q.text || q.start !== null)
      .map((q) =>
        q.start !== null && q.end !== null
          ? { q: q.text || text.slice(q.start, q.end), at: { start: q.start, end: q.end } }
          : { q: q.text },
      );
    const placed = anchors.some((a) => a.at);
    const det: Det = f.absenceScope ? 'absence' : placed || anchors.length ? 'word' : 'structure';
    const base = findingOf({}, i);
    return {
      ...base,
      id: f.id,
      kind: (KIND_SET.has(f.kind) ? f.kind : 'risk') as Kind,
      sev: f.severity,
      conf: f.confidence,
      det,
      a: f.absenceScope ? [] : anchors,
      where: label(f.unit),
      path: f.unit && f.unit !== 'measure' ? f.unit : '',
      title: register === result.register ? f.title : f.titles[register] ?? f.title,
      plain: register === result.register ? f.text : f.texts[register] ?? f.text,
      use: f.whoGains,
      wc: f.worthConsidering,
      aud: (f.audience === 'professional' ? 'pro' : 'everyone') as VFinding['aud'],
      weigh: f.weigh,
      unl: f.uncheckedLaw,
      goes: f.where,
      sg: f.safeguards,
      fam: f.family,
      pat: f.patternName,
      inq: inqFrom(f.inquiry),
    };
  // D143 (audit item B14): drafting mechanics only a drafter or lawyer would act on are
  // left out of the plain view, as the demo did.
  }).filter((f) => register !== 'plain' || f.aud !== 'pro');
  const analysis: Analysis = {
    ...analysisFrom({}),
    id,
    short: c?.short || '',
    cite: result.source?.cite ?? '',
    sourceUrl: result.source?.url ?? '',
    cls: {
      vehicle: c?.vehicle ?? '',
      function: c?.function ?? '',
      stage: '',
      force: c?.force ?? '',
      banner: c?.banner ?? '',
      checks: checksText(result.checks),
      card: '',
    },
    purpose: {
      stated: (u?.stated ?? []).map((x) => ({ t: x.text, w: x.where })),
      marketed: (u?.marketed ?? []).map((x) => ({ t: x.text, l: x.label, u: x.url })),
      ladder: u?.ladder ?? null,
    },
    promises: (u?.promises ?? []).map((x) => ({ p: x.promise, src: x.source, v: x.verdict, prov: x.provision, why: x.why })),
    questions: (result.parts.questions ?? []).map((x) => ({ ty: x.type, q: x.question, a: x.answer, s: [], unverified: x.unverified })),
    findings: findingsIn(result.register),
    covered: (result.coveredByLaw ?? []).map((d) => ({ t: d.title, c: d.cites })),
    pcues: (result.parts.cues ?? []).map((c) => ({
      fact: { plain: c.factPlain || c.factProfessional, professional: c.factProfessional || c.factPlain },
      prov: c.provenance,
      q: { plain: c.questionPlain || c.questionProfessional, professional: c.questionProfessional || c.questionPlain },
    })),
    bigger: b
      ? { issue: b.issue, lead: b.lead, map: b.map.map((m) => ({ ...m, s: [] })), binding: [], others: [] }
      : null,
    // A role with positions it has actually taken is shown with them and their sources;
    // one with none shows what it would likely want, as a suggestion (D128, D129).
    stake: (result.parts.stakeholders ?? []).map((x, i) => {
      const stated = x.stated ?? [];
      return {
        id: x.id || 'r' + (i + 1),
        role: x.role,
        g: x.group,
        want: stated.length ? stated.map((y) => y.said).join(' ') : x.want,
        s: stated.flatMap((y) => y.sources.map(inquirySource)),
        unconfirmed: x.unconfirmed ?? [],
      };
    }),
    conflicts: (conf?.list ?? []).map((x) => ({
      who: x.who,
      level: x.level,
      claim: x.claim,
      detail: x.detail,
      unverified: x.unverified,
      support: x.support,
      s: x.sources.map(inquirySource),
      chain: x.chain.map((l) => ({
        from: l.from,
        to: l.to,
        tie: l.tie,
        s: l.sources.map(inquirySource),
        support: l.support,
        note: l.supportNote,
        date: l.date,
      })),
      f: x.findings,
    })),
    conf_note: conf?.note ?? '',
  };
  return {
    id,
    text,
    blocks,
    sections: result.sections,
    // Each register the result is written in (D105). Only the findings' words differ.
    registers: Object.fromEntries(
      (result.registers.length ? result.registers : [result.register]).map((r) => [
        r,
        r === result.register ? analysis : { ...analysis, findings: findingsIn(r) },
      ]),
    ),
    register: result.register,
    cues: [],
  };
}

/** The analysis in a register, or the one that exists. */
export function analysisIn(m: Measure, register: Register): Analysis {
  return m.registers[register] ?? m.registers[m.register] ?? m.registers.plain ?? m.registers.professional ?? analysisFrom({});
}
