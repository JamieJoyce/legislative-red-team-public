// Pure functions over the view model: where each finding's words are, the text with accepted
// amendments applied, the copyable outputs, the phrase scan, the order of the step by step view
// and the glossary. Each one ports a function of demo/template.html, named beside it, so the app
// behaves as the demo does. All of them are tested in vmText.test.ts.

import {
  FAM,
  GLOSS,
  KIND_WORDS,
  SEVN,
  VER,
  type Analysis,
  type Anchor,
  type Block,
  type Cue,
  type Measure,
  type Sev,
  type VFinding,
} from './vm';

export interface Hit {
  bi: number;
  s: number;
  e: number;
}

/** demo locate(): every place an anchor's words are, as a block and positions inside it. */
export function locate(blocks: Block[], a: Anchor): Hit[] {
  const out: Hit[] = [];
  if (a.at) {
    for (let i = 0; i < blocks.length; i++) {
      const b = blocks[i]!;
      if (a.at.start >= b.start && a.at.start < b.end) {
        return [{ bi: i, s: a.at.start - b.start, e: Math.min(b.end, a.at.end) - b.start }];
      }
    }
  }
  if (!a.q) return out;
  if (a.all) {
    blocks.forEach((b, i) => {
      let k = b.text.indexOf(a.q);
      while (k >= 0) {
        out.push({ bi: i, s: k, e: k + a.q.length });
        k = b.text.indexOf(a.q, k + a.q.length);
      }
    });
    return out;
  }
  const key = a.ctx || a.q;
  for (let i = 0; i < blocks.length; i++) {
    const b = blocks[i]!.text;
    const c = b.indexOf(key);
    if (c < 0) continue;
    const s = a.ctx ? (a.ctx.indexOf(a.q) >= 0 ? c + a.ctx.indexOf(a.q) : b.indexOf(a.q)) : c;
    if (s >= 0) return [{ bi: i, s, e: s + a.q.length }];
  }
  return out;
}

/** demo findBlock(). */
export function findBlock(blocks: Block[], words: string): number {
  return blocks.findIndex((b) => b.text.indexOf(words) >= 0);
}

export interface Mark {
  s: number;
  e: number;
  f?: VFinding;
  cue?: Cue;
}

/** Every finding's highlight, by block (demo textHTML, walkText). Drafting notes are left out when asked. */
export function marksByBlock(blocks: Block[], findings: VFinding[], skipNotes = false): Record<number, Mark[]> {
  const per: Record<number, Mark[]> = {};
  for (const f of findings) {
    if (skipNotes && f.note) continue;
    for (const a of f.a) for (const r of locate(blocks, a)) (per[r.bi] ??= []).push({ s: r.s, e: r.e, f });
  }
  return per;
}

/** Cut one block's text into plain runs and marked runs. A mark that overlaps an earlier one is skipped. */
export function cut(text: string, marks: Mark[]): { text: string; mark?: Mark }[] {
  const rs = marks.slice().sort((x, y) => x.s - y.s || y.e - x.e);
  const out: { text: string; mark?: Mark }[] = [];
  let p = 0;
  for (const r of rs) {
    if (r.s < p) continue;
    if (r.s > p) out.push({ text: text.slice(p, r.s) });
    out.push({ text: text.slice(r.s, r.e), mark: r });
    p = r.e;
  }
  if (p < text.length) out.push({ text: text.slice(p) });
  return out;
}

/** The block a finding's first anchor is in, or -1 (demo anchorBlock). */
export function anchorBlock(blocks: Block[], f: VFinding): number {
  for (const a of f.a) {
    const r = locate(blocks, a)[0];
    if (r) return r.bi;
  }
  return -1;
}

/**
 * Where a finding with no words belongs (demo whereBlock): after the section its `where` names,
 * or after the section its `path` names, or at the end for the whole measure.
 */
export function whereBlock(blocks: Block[], f: VFinding): number {
  if (f.path) {
    let last = -1;
    blocks.forEach((b, i) => {
      if (b.section && (b.section === f.path || b.section.startsWith(f.path + '/'))) last = i;
    });
    if (last >= 0) return last + 1;
  }
  const w = (f.where || '').toLowerCase();
  if (!w || /outside|whole/.test(w)) return blocks.length;
  const mm = w.match(/(?:section|sec\.?)\s*([0-9]+[a-z]?)/i);
  if (!mm) return blocks.length;
  const re = new RegExp('^(SECTION|SEC\\.|Sec\\.)\\s*' + mm[1]!.toUpperCase() + '\\b', 'i');
  for (let i = 0; i < blocks.length; i++) {
    const b = blocks[i]!;
    if (b.heading && re.test(b.text)) {
      let j = i + 1;
      while (j < blocks.length && !(blocks[j]!.heading && blocks[j]!.indent <= b.indent)) j++;
      return j;
    }
  }
  return blocks.length;
}

/** demo fPos(). */
export function fPos(blocks: Block[], f: VFinding): number {
  const b = anchorBlock(blocks, f);
  return b >= 0 ? b : whereBlock(blocks, f);
}

/** demo order(): words first, then what is missing, then what is outside; most serious first in each. */
export function order(findings: VFinding[]): VFinding[] {
  const g = (f: VFinding) => (f.det === 'absence' ? 1 : f.det === 'external' ? 2 : 0) * 10 + SEVN[f.sev];
  return findings.filter((f) => !f.note).sort((a, b) => g(a) - g(b));
}

export type WalkOrder = 'sev' | 'text';
export type Step = { t: 'intro' } | { t: 'f'; f: VFinding } | { t: 'end' };

/** demo walkSteps(): an opening, one step per finding, and an end. */
export function walkSteps(blocks: Block[], findings: VFinding[], how: WalkOrder): Step[] {
  let fs = order(findings);
  if (how === 'text') fs = fs.slice().sort((a, b) => fPos(blocks, a) - fPos(blocks, b) || SEVN[a.sev] - SEVN[b.sev]);
  return [{ t: 'intro' as const }, ...fs.map((f) => ({ t: 'f' as const, f })), { t: 'end' as const }];
}

/** Counts by severity, drafting notes left out (demo paneOverview). */
export function sevCounts(findings: VFinding[]): Record<Sev, number> {
  const c: Record<Sev, number> = { critical: 0, significant: 0, minor: 0 };
  for (const f of findings) if (!f.note) c[f.sev] += 1;
  return c;
}

export const isOutside = (f: VFinding) => f.det === 'absence' || f.det === 'external';

/** demo listFindings(): by a test, then by kind and family when filtered, most serious first. */
export function listFindings(findings: VFinding[], pred: (f: VFinding) => boolean, kind: string, fam: string): VFinding[] {
  return findings
    .filter(pred)
    .filter((f) => !kind || f.kind === kind)
    .filter((f) => !fam || f.fam === fam)
    .slice()
    .sort((a, b) => SEVN[a.sev] - SEVN[b.sev]);
}

// ---- amendments (demo acceptedAms, buildHard, hardText, billText)

export type Accepted = Record<string, true>;

export function acceptedAms(A: Analysis, acc: Accepted): { f: VFinding; am: VFinding['am'][number] }[] {
  const out: { f: VFinding; am: VFinding['am'][number] }[] = [];
  for (const f of A.findings) for (const am of f.am) if (acc[am.id]) out.push({ f, am });
  return out;
}

/** Accepting one amendment of a finding replaces any other of the same finding; accepting it again removes it. */
export function toggleAccepted(acc: Accepted, f: VFinding, amId: string): Accepted {
  const was = !!acc[amId];
  const next: Accepted = { ...acc };
  for (const x of f.am) delete next[x.id];
  if (!was) next[amId] = true;
  return next;
}

export interface Hard {
  edits: Record<number, { s: number; e: number; w: string }[]>;
  before: Record<number, string[]>;
  after: Record<number, string[]>;
  tail: string[];
}

export function buildHard(blocks: Block[], A: Analysis, acc: Accepted): Hard {
  const H: Hard = { edits: {}, before: {}, after: {}, tail: [] };
  for (const x of acceptedAms(A, acc)) {
    for (const o of x.am.ops) {
      if (o.t === 'replace') {
        const r = locate(blocks, { q: o.q ?? '', ctx: o.ctx, all: o.all })[0];
        if (r) (H.edits[r.bi] ??= []).push({ s: r.s, e: r.e, w: o.w || '' });
      } else if (o.t === 'insert') {
        const k = o.before || o.after || '';
        const bi = k ? findBlock(blocks, k) : -1;
        if (bi >= 0) ((o.before ? H.before : H.after)[bi] ??= []).push(o.w);
      } else if (o.t === 'append') H.tail.push(o.w);
    }
  }
  return H;
}

/** The measure with the accepted amendments written in, as plain text (demo hardText). */
export function hardText(blocks: Block[], A: Analysis, acc: Accepted): string {
  const H = buildHard(blocks, A, acc);
  const out: string[] = [];
  blocks.forEach((b, i) => {
    for (const w of H.before[i] ?? []) out.push(w);
    let t = b.text;
    const ed = (H.edits[i] ?? []).slice().sort((x, y) => y.s - x.s);
    for (const e of ed) t = t.slice(0, e.s) + e.w + t.slice(e.e);
    if (t.trim()) out.push(t);
    for (const w of H.after[i] ?? []) out.push(w);
  });
  for (const w of H.tail) out.push(w);
  return out.join('\n');
}

/** The new bill (demo billText): an amending bill for an enacted law, the rewritten text otherwise. */
export function billText(blocks: Block[], A: Analysis, acc: Accepted): string {
  const ac = acceptedAms(A, acc);
  if (!ac.length) return '';
  if (A.cls.force !== 'binding') return hardText(blocks, A, acc);
  const L = [
    'A BILL',
    '',
    'To amend the ' + A.short + ', and for other purposes.',
    '',
    'Be it enacted by the Senate and House of Representatives of the United States of America in Congress assembled,',
    '',
    'SECTION 1. SHORT TITLE.',
    'This Act may be cited as the "' + A.short.replace(/ Act$/, '') + ' Amendments Act".',
  ];
  ac.forEach((x, i) => {
    L.push('', 'SEC. ' + (i + 2) + '. ' + x.am.label.replace(/^[^:]{0,24}:\s*/, '').toUpperCase() + '.', x.am.instr);
  });
  return L.join('\n');
}

// ---- the phrase scan (demo cueScan, cueSpans, cueGroups)

export interface CuePattern {
  id: string;
  name: string;
  plain: string;
  check: string;
  family: string;
  detect: string;
  cues: string[];
}

/** Single words the scan looks for. Every other single-word cue is too common to mean anything. */
export const CUE1: Record<string, true> = {
  may: true,
  practicable: true,
  feasible: true,
  appropriate: true,
  reasonable: true,
  substantially: true,
  notwithstanding: true,
};

const reEscape = (s: string) => s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');

export function cueScan(blocks: Block[], patterns: CuePattern[]): Cue[] {
  const out: Cue[] = [];
  const seen = new Set<string>();
  for (const p of patterns) {
    if (p.detect !== 'word') continue;
    for (const raw of p.cues) {
      const c = raw.toLowerCase();
      if (c.indexOf(' ') < 0 && !CUE1[c]) continue;
      const re = new RegExp('\\b' + reEscape(c) + '\\b', 'gi');
      blocks.forEach((b, bi) => {
        re.lastIndex = 0;
        let mm: RegExpExecArray | null;
        while ((mm = re.exec(b.text)) && out.length < 400) {
          const key = bi + ':' + mm.index;
          if (seen.has(key)) continue;
          seen.add(key);
          out.push({
            i: out.length,
            bi,
            s: mm.index,
            e: mm.index + mm[0].length,
            pid: p.id,
            pname: p.name,
            check: p.check || '',
            fam: p.family,
            phrase: c,
            name: p.name + ': ' + p.plain,
          });
        }
      });
    }
  }
  return out;
}

/** Cues whose words are not already inside a finding's highlight. */
export function cueSpans(blocks: Block[], findings: VFinding[], cues: Cue[]): Cue[] {
  const taken: Hit[] = [];
  for (const f of findings) for (const a of f.a) taken.push(...locate(blocks, a));
  return cues.filter((c) => !taken.some((r) => r.bi === c.bi && c.s < r.e && r.s < c.e));
}

export interface CueGroup {
  pid: string;
  pname: string;
  check: string;
  fam: string;
  words: string[];
  n: number;
}

/** One row per pattern, not per match, most matches first. */
export function cueGroups(cues: Cue[]): CueGroup[] {
  const by: Record<string, CueGroup> = {};
  const out: CueGroup[] = [];
  for (const c of cues) {
    if (!c.check) continue;
    let g = by[c.pid];
    if (!g) {
      g = by[c.pid] = { pid: c.pid, pname: c.pname, check: c.check, fam: c.fam, words: [], n: 0 };
      out.push(g);
    }
    g.n += 1;
    if (!g.words.includes(c.phrase)) g.words.push(c.phrase);
  }
  return out.sort((a, b) => b.n - a.n);
}

// ---- the memo (demo memoText)

export function memoText(m: Measure, A: Analysis, acc: Accepted): string {
  const L: string[] = [];
  L.push('RED TEAM MEMO: ' + A.short + (A.cite ? ' (' + A.cite + ')' : ''), '', A.cls.banner, '', 'PROMISE AUDIT');
  for (const p of A.promises) L.push('- ' + p.p + ': ' + (VER[p.v] ?? p.v) + '. ' + p.why);
  L.push('', 'FINDINGS');
  A.findings
    .slice()
    .sort((a, b) => SEVN[a.sev] - SEVN[b.sev])
    .forEach((f) => {
      L.push('[' + f.sev.toUpperCase() + ', ' + KIND_WORDS.professional[f.kind] + '] ' + f.title, '  ' + f.plain);
      for (const a of f.a) L.push('  Text: "' + a.q + '"');
      for (const s of f.s) if (s.u) L.push('  Source: ' + s.l + ' ' + s.u);
    });
  const cg = cueGroups(cueSpans(m.blocks, A.findings, m.cues));
  if (cg.length) {
    L.push('', 'PHRASES TO CHECK (not findings, not reviewed, not answered)');
    for (const g of cg) {
      L.push('- ' + g.check, '  Matched on "' + g.words.join('", "') + '" in ' + g.n + ' place(s). Library pattern: ' + g.pname);
    }
  }
  const ac = acceptedAms(A, acc);
  if (ac.length) {
    L.push('', 'ACCEPTED AMENDMENTS');
    for (const x of ac) L.push('- ' + x.am.instr, '  Cost: ' + x.am.cost);
  }
  return L.join('\n');
}

// ---- the glossary (demo gloss)

export interface GlossPiece {
  text: string;
  meaning?: string;
}

/** The first use of each glossary term, as a piece carrying its meaning. Pieces never overlap. */
export function glossPieces(text: string, gloss: Record<string, string> = GLOSS): GlossPiece[] {
  const hits: { s: number; e: number; meaning: string }[] = [];
  for (const k of Object.keys(gloss)) {
    const m = new RegExp('\\b(' + reEscape(k) + ')\\b', 'i').exec(text);
    if (!m) continue;
    const s = m.index;
    const e = s + m[0].length;
    if (hits.some((h) => s < h.e && h.s < e)) continue;
    hits.push({ s, e, meaning: gloss[k]! });
  }
  hits.sort((a, b) => a.s - b.s);
  const out: GlossPiece[] = [];
  let p = 0;
  for (const h of hits) {
    if (h.s > p) out.push({ text: text.slice(p, h.s) });
    out.push({ text: text.slice(h.s, h.e), meaning: h.meaning });
    p = h.e;
  }
  if (p < text.length) out.push({ text: text.slice(p) });
  return out;
}

// ---- small helpers the views share

export const famLabel = (k: string) => FAM[k] ?? k;

