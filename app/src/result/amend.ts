// Asking for an amendment on a finding of a finished analysis (roadmap M1 step 7, D108).
//
//   POST /analyses/{id}/findings/{finding_id}/amendments   with optional {"fix": "..."}
//
// The server drafts one amendment from the first fix that fits: the source's own fix, then the
// reader's, then one the model writes. It answers 200 with `state` "drafted" (shown) or "held"
// (failed a check, with its reasons), or 404, 409, 413 or 503 (api/README.md, "Asking for an
// amendment"). The app keeps what was drafted in this browser, and for a signed-in reader the
// server keeps it on the account as well (measure/saved.tsx).
//
// This file reads the reply defensively, words it for the page, and turns a drafted amendment into
// the demo's amendment shape (vm.ts `Amendment`), so it joins the Amendments tab, where Include,
// the new bill and the rewrite already work.

import { ApiError } from '../api/client';
import type { Section } from '../api/types';
import { sectionLabel } from '../live/phase';
import type { Amendment, Analysis, Block, Op, VFinding } from './vm';
import { locate } from './vmText';

/** The longest fix a reader may give, in characters (api/amend_request.py MAX_READER_FIX). */
export const MAX_FIX = 2000;

export type FixSource = 'source_fix' | 'reader_fix' | 'generated';

export interface AmendInstruction {
  op: string;
  target: string;
  /** The measure's own words the instruction strikes or anchors on. */
  text?: string;
  insert?: string;
  relabel?: Record<string, string>;
}

export interface AmendChange {
  op: string;
  target: string;
  /** The unit's words before and after the instruction. */
  before: string;
  after: string;
}

export interface Basis {
  id: string;
  tier: string;
  kind: string;
  from: string;
  fix: string;
}

export interface NotOffered {
  from: string;
  fix: string;
  why: string;
}

export interface DraftedAmendment {
  state: 'drafted';
  findingId: string;
  register: string;
  source: FixSource;
  basis: Basis;
  passedOver: { basis: string; why: string }[];
  notOffered: NotOffered[];
  text: string;
  instructions: AmendInstruction[];
  changes: AmendChange[];
  confidence: string;
  style: { problems: string[]; advisory: string[] };
  /** When this browser received it, which keeps its id stable across reloads. */
  at: number;
}

export interface HeldAmendment {
  state: 'held';
  findingId: string;
  register: string;
  reasons: string[];
  notOffered: NotOffered[];
  source: FixSource | '';
}

export type AmendReply = DraftedAmendment | HeldAmendment;

type Obj = Record<string, unknown>;
const asObj = (v: unknown): Obj => (v && typeof v === 'object' && !Array.isArray(v) ? (v as Obj) : {});
const str = (v: unknown): string => (typeof v === 'string' ? v : typeof v === 'number' ? String(v) : '');
const list = (v: unknown): unknown[] => (Array.isArray(v) ? v : []);
const SOURCES = new Set<FixSource>(['source_fix', 'reader_fix', 'generated']);

function sourceOf(v: unknown): FixSource | '' {
  const s = str(v) as FixSource;
  return SOURCES.has(s) ? s : '';
}

function styleWords(v: unknown): string[] {
  return list(v)
    .map((x) => (typeof x === 'string' ? x : str(asObj(x).problem) || str(asObj(x).message)))
    .filter(Boolean);
}

function notOfferedOf(v: unknown): NotOffered[] {
  return list(v)
    .map(asObj)
    .map((x) => ({ from: str(x.from), fix: str(x.fix), why: str(x.why) }))
    .filter((x) => x.fix || x.why);
}

/** The server's reply in a fixed shape. A reply that is neither drafted nor held is read as held. */
export function amendReplyFrom(body: unknown, findingId: string, at = Date.now()): AmendReply {
  const b = asObj(body);
  // The server's time names the amendment, so the copy kept on the reader's account and the
  // copy in this browser are one amendment (M2 step 7).
  if (typeof b.created === 'number' && Number.isFinite(b.created)) at = Math.round(b.created * 1000);
  const fid = str(b.finding_id) || findingId;
  if (b.state === 'drafted' && str(b.text).trim()) {
    const basis = asObj(b.basis);
    const s = asObj(b.style);
    return {
      state: 'drafted',
      findingId: fid,
      register: str(b.register),
      source: sourceOf(b.source) || 'generated',
      basis: { id: str(basis.id), tier: str(basis.tier), kind: str(basis.kind), from: str(basis.from), fix: str(basis.fix) },
      passedOver: list(b.passed_over)
        .map(asObj)
        .map((x) => ({ basis: str(x.basis), why: str(x.why) }))
        .filter((x) => x.why),
      notOffered: notOfferedOf(b.not_offered),
      text: str(b.text).trim(),
      instructions: list(b.instructions)
        .map(asObj)
        .filter((x) => str(x.op))
        .map((x) => {
          const out: AmendInstruction = { op: str(x.op), target: str(x.target) };
          if (str(x.text)) out.text = str(x.text);
          if (str(x.insert)) out.insert = str(x.insert);
          const r = asObj(x.relabel);
          if (Object.keys(r).length) out.relabel = Object.fromEntries(Object.entries(r).map(([k, v]) => [k, str(v)]));
          return out;
        }),
      changes: list(b.changes)
        .map(asObj)
        .map((x) => ({ op: str(x.op), target: str(x.target), before: str(x.before), after: str(x.after) })),
      confidence: str(b.confidence),
      style: { problems: styleWords(s.problems), advisory: styleWords(s.advisory) },
      at,
    };
  }
  const reasons = list(b.reasons).map(str).filter(Boolean);
  return {
    state: 'held',
    findingId: fid,
    register: str(b.register),
    reasons: reasons.length ? reasons : ['The server sent no amendment and gave no reason.'],
    notOffered: notOfferedOf(b.not_offered),
    source: sourceOf(b.source),
  };
}

/** A refusal from the server, in words for the page. */
export function amendProblem(err: unknown): string {
  if (!(err instanceof ApiError)) {
    return err instanceof Error && err.message ? err.message : 'The amendment could not be asked for.';
  }
  const b = asObj(err.body);
  const reason = str(b.reason);
  const state = str(b.state);
  switch (err.status) {
    case 404:
      return reason === 'no_finding'
        ? 'This analysis has no such finding, so no amendment can be drafted on it. Reload the page to see the analysis as it is now.'
        : 'This analysis is no longer on the server, so no amendment can be drafted on it.';
    case 409:
      if (reason === 'withheld') {
        return 'That finding was held back by the checks, and amendments are drafted only on findings that are shown.';
      }
      if (reason === 'no_text') return 'This analysis does not carry the text of the measure, so there is nothing to amend.';
      if (state === 'running') return 'Amendments are drafted only on a finished analysis, and this one is still running.';
      if (state === 'failed') return 'Amendments are drafted only on a finished analysis, and this one failed.';
      return 'Amendments are drafted only on a finished analysis.';
    case 413:
      return 'Your fix is longer than 2,000 characters. Shorten it and ask again.';
    case 503:
      return 'The server cannot draft amendments just now: it has no access to the model. Try again later.';
    default:
      return err.message;
  }
}

/** Why a reader's fix cannot be sent, or null when it can. */
export function fixProblem(fix: string): string | null {
  return fix.trim().length > MAX_FIX ? amendProblem(new ApiError(413, '', null)) : null;
}

/** Where the fix came from, in a sentence. */
export function sourceWords(d: Pick<DraftedAmendment, 'source' | 'basis'>): string {
  const from = d.basis.from && d.basis.from !== 'reader' ? ' (' + d.basis.from + ')' : '';
  if (d.source === 'source_fix') return "From the source's own fix" + from + '.';
  if (d.source === 'reader_fix') {
    return d.basis.kind === 'reader_fix' || d.basis.from === 'reader'
      ? 'From your fix.'
      : "From a fix proposed by the knowledge index's reader" + from + '.';
  }
  return 'Written by the tool: no fix from the source or a reader fitted this finding.';
}

/** A short tag for the same. */
export const SOURCE_TAG: Record<FixSource, string> = {
  source_fix: "source's fix",
  reader_fix: "reader's fix",
  generated: 'generated',
};

/** A unit of the measure by its label, such as "Section 2(a)", or its path when it is not known. */
export function unitWords(path: string, sections: Section[]): string {
  const s = sections.find((x) => x.path === path);
  if (s) return sectionLabel({ ...s, heading: '' });
  const parts = path.split('/');
  if (!/^sec\d/.test(parts[0] ?? '')) return path;
  return parts.map((p, i) => (i === 0 ? p.replace(/^sec/, 'Section ') : '(' + p + ')')).join('');
}

const q = (s: string | undefined) => '“' + (s ?? '') + '”';

/** One instruction in words, in the form an amendment is written. */
export function instructionWords(i: AmendInstruction, sections: Section[] = []): string {
  const u = unitWords(i.target, sections);
  switch (i.op) {
    case 'strike':
      return `In ${u}, strike ${q(i.text)}.`;
    case 'strike_and_insert':
      return `In ${u}, strike ${q(i.text)} and insert ${q(i.insert)}.`;
    case 'strike_each_and_insert':
      return `In ${u}, strike ${q(i.text)} each place it appears and insert ${q(i.insert)}.`;
    case 'insert_after_text':
      return `In ${u}, insert ${q(i.insert)} after ${q(i.text)}.`;
    case 'insert_before_text':
      return `In ${u}, insert ${q(i.insert)} before ${q(i.text)}.`;
    case 'add_at_end':
      return `At the end of ${u}, add ${q(i.insert)}.`;
    case 'strike_unit':
      return `Strike ${u}.`;
    case 'replace_unit':
      return `Amend ${u} to read as follows: ${q(i.insert)}.`;
    case 'repeal':
      return `Repeal ${u}.`;
    case 'redesignate': {
      const moves = Object.entries(i.relabel ?? {}).map(([a, b]) => `${a} as ${b}`);
      return `In ${u}, redesignate ${moves.join(', ') || 'the units'}.`;
    }
    default:
      return `${i.op} in ${u}.`;
  }
}

// ---- the change as an edit the marked-up text can show

const isWord = (c: string) => c !== '' && /\S/.test(c);

/**
 * The part of a unit that an instruction changed, cut to whole words: the words struck (`q`), the
 * words put in their place (`w`), and some words around them (`ctx`) to find the right place.
 */
export function changedSpan(before: string, after: string): { q: string; w: string; ctx: string } | null {
  if (before === after) return null;
  const bl = before.length;
  const al = after.length;
  let p = 0;
  while (p < bl && p < al && before[p] === after[p]) p++;
  let s = 0;
  while (s < bl - p && s < al - p && before[bl - 1 - s] === after[al - 1 - s]) s++;
  // Whole words only: move the cut back to the start of a word and forward to the end of one.
  while (p > 0 && isWord(before.charAt(p - 1)) && (isWord(before.charAt(p)) || isWord(after.charAt(p)))) p--;
  while (s > 0 && isWord(before.charAt(bl - s)) && (isWord(before.charAt(bl - s - 1)) || isWord(after.charAt(al - s - 1)))) s--;
  let start = p;
  let w = after.slice(p, al - s);
  if (!before.slice(p, bl - s).trim()) {
    // Only words were added. Anchor on the word before them, or after them at the very start.
    let k = p;
    while (k > 0 && !isWord(before.charAt(k - 1))) k--;
    while (k > 0 && isWord(before.charAt(k - 1))) k--;
    if (k < p) {
      w = before.slice(k, p) + w;
      start = k;
    } else {
      let e = bl - s;
      while (e < bl && !isWord(before.charAt(e))) e++;
      while (e < bl && isWord(before.charAt(e))) e++;
      w = w + before.slice(bl - s, e);
      s = bl - e;
    }
  }
  const qText = before.slice(start, bl - s);
  if (!qText.trim()) return null;
  const ctx = before.slice(Math.max(0, start - 50), Math.min(bl, bl - s + 50));
  return { q: qText, w, ctx };
}

const squash = (t: string) => t.replace(/\s+/g, ' ');

function occurrences(blocks: Block[], t: string): number {
  let n = 0;
  for (const b of blocks) {
    let k = b.text.indexOf(t);
    while (k >= 0 && n < 2) {
      n++;
      k = b.text.indexOf(t, k + t.length);
    }
  }
  return n;
}

/**
 * The server's changes as replace operations on the measure's paragraphs, for the marked-up text
 * and the rewrite. A change whose words cannot be found once in one paragraph is left out rather
 * than placed by a guess; the amendment's text and instructions still say what it does.
 */
export function opsFromChanges(changes: AmendChange[], blocks: Block[]): Op[] {
  const out: Op[] = [];
  for (const c of changes) {
    const span = changedSpan(c.before, c.after);
    if (!span) continue;
    const tries: { q: string; ctx?: string }[] = [
      { q: span.q, ctx: span.ctx },
      { q: squash(span.q), ctx: squash(span.ctx) },
      { q: span.q },
      { q: squash(span.q) },
    ];
    const hit = tries.find((t) => (t.ctx ? locate(blocks, t).length > 0 : occurrences(blocks, t.q) === 1));
    if (!hit) continue;
    const op: Op = { t: 'replace', q: hit.q, w: hit.q === span.q ? span.w : squash(span.w) };
    if (hit.ctx) op.ctx = hit.ctx;
    out.push(op);
  }
  return out;
}

/** A drafted amendment in the demo's shape, so the Amendments tab can include it. */
export function amendmentFrom(d: DraftedAmendment, f: Pick<VFinding, 'id' | 'title'>, blocks: Block[]): Amendment {
  return {
    id: 'asked:' + f.id + ':' + d.at,
    // The new bill takes the words after the colon as the section's heading (vmText billText).
    label: 'Asked for: ' + (f.title || 'amendment'),
    instr: d.text,
    cost: sourceWords(d),
    ops: opsFromChanges(d.changes, blocks),
  };
}

/** The analysis with the amendments asked for in this browser added to their findings. */
export function withAsked(A: Analysis, asked: Record<string, DraftedAmendment[]>, blocks: Block[]): Analysis {
  if (!A.findings.some((f) => asked[f.id]?.length)) return A;
  return {
    ...A,
    findings: A.findings.map((f) => {
      const ds = asked[f.id];
      return ds?.length ? { ...f, am: [...f.am, ...ds.map((d) => amendmentFrom(d, f, blocks))] } : f;
    }),
  };
}
