// A demo analysis turned into the tool's result view (D183, and the development fixtures in
// full.ts). Pure: it reads nothing itself. The library's demo examples get their files from the
// server (api/demo_examples.py); the development fixtures import them from demo/.
//
// The overlay is demo/build.py's, ported in overlay.ts.

import type { Section } from '../api/types';
import { analysisFrom, blocksFromDemo, type Block, type Measure } from '../result/vm';
import { cueScan, type CuePattern } from '../result/vmText';
import { overlay } from './overlay';

/**
 * Sections in the shape intake gives them (api/intake.py section_tree), worked out from the
 * blocks: the opening, each section, its lettered subsections, and numbered paragraphs that are
 * not inside quoted text. A section heading followed by subsections has no text of its own.
 */
export function sectionsFrom(bs: { depth: number; text: string }[]): Section[] {
  const out: Section[] = [];
  let at = 0;
  let cur: Section | null = null;
  let top = '';
  let sub = '';
  const open = (path: string, heading: string, start: number) => {
    cur = { path, heading, char_start: start, char_end: start };
    out.push(cur);
  };
  bs.forEach((b, i) => {
    const start = at;
    const end = start + b.text.length;
    at = end + (i < bs.length - 1 ? 1 : 0);
    const sec = /^(?:SECTION|SEC\.)\s*(\d+)\.\s*(.*)$/.exec(b.text);
    const lettered = /^\(([a-z])\)\s*(?:([^.]*?)\.--)?/.exec(b.text);
    const numbered = /^\((\d+)\)/.exec(b.text);
    if (b.depth === 0 && sec) {
      top = 'sec' + sec[1];
      sub = '';
      open(top, sec[2] ?? '', start);
      const next = bs[i + 1];
      if (next && /^\([a-z]\)/.test(next.text)) return; // a heading over subsections: no text of its own
    } else if (top && b.depth === 1 && lettered) {
      sub = top + '/' + lettered[1];
      open(sub, lettered[2] ?? '', start);
    } else if (sub && b.depth === 2 && numbered && !b.text.startsWith('"')) {
      open(sub.split('/').slice(0, 2).join('/') + '/' + numbered[1], '', start);
    } else if (!cur) {
      open('preamble', '', start);
    }
    if (cur) (cur as Section).char_end = end;
  });
  return out;
}

/** The four demo files of one measure. */
export interface Files {
  analysis: unknown;
  text: unknown;
  pro: Record<string, string>;
  plain: Record<string, string>;
}

/** The data block of the built demo page (demo/build.py `page`). */
export function demoData(html: string): Record<string, unknown> {
  const open = '<script id="data" type="application/json">';
  const i = html.indexOf(open);
  if (i < 0) return {};
  const j = html.indexOf('</script>', i);
  return JSON.parse(html.slice(i + open.length, j)) as Record<string, unknown>;
}

/** The library patterns the demo's phrase scan uses: those detected in the words, with cues. */
export function cuePatterns(data: Record<string, unknown>): CuePattern[] {
  const kb = (data.kb ?? {}) as { patterns?: Record<string, unknown>[] };
  return (kb.patterns ?? [])
    .filter((p) => p.detect === 'word' && Array.isArray(p.cues) && p.cues.length)
    .map((p) => ({
      id: String(p.id ?? ''),
      name: String(p.name ?? ''),
      plain: String(p.plain ?? ''),
      check: String(p.check ?? ''),
      family: String(p.family ?? ''),
      detect: 'word',
      cues: (p.cues as unknown[]).filter((c): c is string => typeof c === 'string'),
    }));
}

/** Sections for the strip, worked out from the blocks the way the GRANITE fixture does. */
export function sectionsOf(blocks: Block[]): Section[] {
  return sectionsFrom(blocks.map((b) => ({ depth: b.indent, text: b.text })));
}

/** A measure from the four demo files and the library's cue patterns. Pure, for the tests. */
export function measureFrom(id: string, files: Files, patterns: CuePattern[]): Measure {
  const { text, blocks } = blocksFromDemo(files.text);
  const sections = sectionsOf(blocks);
  for (const b of blocks) {
    let best: Section | undefined;
    for (const s of sections) {
      if (b.start >= s.char_start && b.start <= s.char_end && (!best || s.char_start >= best.char_start)) best = s;
    }
    b.section = best ? best.path : null;
  }
  const both = overlay(files.analysis, files.pro, files.plain);
  return {
    id: 'demo-' + id,
    text,
    blocks,
    sections,
    registers: { professional: analysisFrom(both.pro), plain: analysisFrom(both.plain) },
    register: 'plain',
    cues: cueScan(blocks, patterns),
  };
}
