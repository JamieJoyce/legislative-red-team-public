import { describe, expect, it } from 'vitest';
import type { Section } from '../api/types';
import { paragraphs, sectionAt, segments } from './paragraphs';

const TEXT = 'A BILL\n\nSEC. 1. SHORT TITLE.\nThis Act.\nSEC. 2. RULE.\n(a) First.';
const SECTIONS: Section[] = [
  { path: 'preamble', heading: '', char_start: 0, char_end: 6 },
  { path: 'sec1', heading: 'SHORT TITLE.', char_start: 8, char_end: 38 },
  { path: 'sec2', heading: 'RULE.', char_start: 39, char_end: 39 },
  { path: 'sec2/a', heading: 'First', char_start: 53, char_end: 63 },
];

describe('paragraphs', () => {
  const ps = paragraphs(TEXT, SECTIONS);

  it('splits on lines, skips blank ones and keeps exact positions', () => {
    expect(ps.map((p) => p.text)).toEqual(['A BILL', 'SEC. 1. SHORT TITLE.', 'This Act.', 'SEC. 2. RULE.', '(a) First.']);
    for (const p of ps) expect(TEXT.slice(p.start, p.end)).toBe(p.text);
  });

  it('knows each paragraph section, depth and heading', () => {
    expect(ps.map((p) => p.section)).toEqual(['preamble', 'sec1', 'sec1', 'sec2', 'sec2/a']);
    expect(ps.map((p) => p.depth)).toEqual([0, 0, 0, 0, 1]);
    expect(ps.map((p) => p.heading)).toEqual([false, true, false, true, false]);
  });

  it('gives a zero-length section only its own first character', () => {
    expect(sectionAt(SECTIONS, 39)?.path).toBe('sec2');
    expect(sectionAt(SECTIONS, 45)).toBeUndefined();
  });

  it('handles empty text', () => {
    expect(paragraphs('', [])).toEqual([]);
  });
});

describe('segments', () => {
  const p = paragraphs('one two three four', [])[0]!;

  it('marks spans inside a paragraph', () => {
    const s = segments(p, [{ start: 4, end: 7, id: 'x' }]);
    expect(s.map((x) => [x.text, x.span?.id ?? null])).toEqual([
      ['one ', null],
      ['two', 'x'],
      [' three four', null],
    ]);
  });

  it('clips spans that run past the paragraph and ignores ones outside it', () => {
    const s = segments(p, [
      { start: 14, end: 99, id: 'end' },
      { start: 100, end: 110, id: 'away' },
      { start: 5, end: 5, id: 'empty' },
    ]);
    expect(s.map((x) => [x.text, x.span?.id ?? null])).toEqual([
      ['one two three ', null],
      ['four', 'end'],
    ]);
  });

  it('never nests overlapping spans and loses no text', () => {
    const s = segments(p, [
      { start: 0, end: 7, id: 'a' },
      { start: 4, end: 13, id: 'b' },
    ]);
    expect(s.map((x) => x.text).join('')).toBe(p.text);
    expect(s.map((x) => [x.text, x.span?.id ?? null])).toEqual([
      ['one two', 'a'],
      [' three', 'b'],
      [' four', null],
    ]);
  });
});
