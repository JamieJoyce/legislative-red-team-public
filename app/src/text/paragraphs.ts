// The measure's normalized text as paragraphs, each knowing where it sits: its character
// positions, the section it belongs to and how deep that section is. Pure, and tested.

import type { Section } from '../api/types';

export interface Paragraph {
  index: number;
  start: number;
  end: number;
  text: string;
  /** The path of the section this paragraph starts in, or null outside every section. */
  section: string | null;
  depth: number;
  /** The first line of a top-level section, such as "SEC. 2. LIMITATION ...". */
  heading: boolean;
}

/** The section a character falls in. A zero-length section owns only its own first character. */
export function sectionAt(sections: Section[], offset: number): Section | undefined {
  let found: Section | undefined;
  for (const s of sections) {
    const inside = offset >= s.char_start && (offset < s.char_end || offset === s.char_start);
    if (inside && (!found || s.char_start >= found.char_start)) found = s;
  }
  return found;
}

export function paragraphs(text: string, sections: Section[]): Paragraph[] {
  const out: Paragraph[] = [];
  let start = 0;
  const lines = text.split('\n');
  lines.forEach((line, i) => {
    const end = start + line.length;
    if (line.trim()) {
      const sec = sectionAt(sections, start);
      const path = sec ? sec.path : null;
      const depth = path && path !== 'preamble' ? path.split('/').length - 1 : 0;
      const heading =
        !!sec && sec.char_start === start && depth === 0 && path !== 'preamble' && /^(SECTION|SEC\.)\s/i.test(line);
      out.push({ index: out.length, start, end, text: line, section: path, depth, heading });
    }
    start = end + (i < lines.length - 1 ? 1 : 0);
  });
  return out;
}

export interface Span {
  start: number;
  end: number;
  id: string;
  severity?: string;
  title?: string;
}

export interface Segment {
  text: string;
  span?: Span;
}

/**
 * Cut a paragraph into plain runs and marked runs. Spans are positions into the whole text.
 * Overlapping spans are not nested: the earliest wins and a later one that overlaps it is
 * shortened to start where the first ends.
 */
export function segments(p: Paragraph, spans: Span[]): Segment[] {
  const inside = spans
    .filter((s) => s.end > p.start && s.start < p.end && s.end > s.start)
    .map((s) => ({ ...s, start: Math.max(s.start, p.start), end: Math.min(s.end, p.end) }))
    .sort((a, b) => a.start - b.start || b.end - a.end);
  const out: Segment[] = [];
  let at = p.start;
  for (const s of inside) {
    const from = Math.max(s.start, at);
    if (from >= s.end) continue;
    if (from > at) out.push({ text: p.text.slice(at - p.start, from - p.start) });
    out.push({ text: p.text.slice(from - p.start, s.end - p.start), span: s });
    at = s.end;
  }
  if (at < p.end) out.push({ text: p.text.slice(at - p.start) });
  return out;
}
