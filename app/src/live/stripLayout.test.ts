import { describe, expect, it } from 'vitest';
import type { Section } from '../api/types';
import { tickX, withAlpha } from './StripCanvas';
import { hashFraction, layoutStrip, leadX, pathAtX, xForChar, zoneForPath } from './stripLayout';

const SECTIONS: Section[] = [
  { path: 'preamble', heading: '', char_start: 0, char_end: 100 },
  { path: 'sec1', heading: 'SHORT TITLE.', char_start: 100, char_end: 200 },
  { path: 'sec2', heading: 'RULE.', char_start: 200, char_end: 200 },
  { path: 'sec2/a', heading: '', char_start: 250, char_end: 700 },
  { path: 'sec2/b', heading: '', char_start: 700, char_end: 1000 },
];

describe('layoutStrip', () => {
  const L = layoutStrip(SECTIONS, 1000, 1000, { measureShare: 0.1, gap: 4 });

  it('gives each section a width in proportion to its characters', () => {
    expect(L.textWidth).toBe(900);
    const w = Object.fromEntries(L.sections.map((z) => [z.path, z.x1 - z.x0]));
    expect(w['preamble']).toBeCloseTo(90);
    expect(w['sec1']).toBeCloseTo(90);
    expect(w['sec2/a']).toBeCloseTo(405);
    expect(w['sec2/b']).toBeCloseTo(270);
    expect(w['sec2']).toBe(0);
  });

  it('leaves gaps between sections where the text has lines no section owns', () => {
    const a = L.sections.find((z) => z.path === 'sec2/a')!;
    expect(a.x0).toBeCloseTo(225);
    expect(pathAtX(L, 210)).toBeNull();
  });

  it('puts a last zone after the text for the whole bill', () => {
    expect(L.measure).toEqual({ path: 'measure', x0: 904, x1: 1000 });
  });

  it('uses the larger of the character count and the last section end', () => {
    expect(layoutStrip(SECTIONS, 0, 100).total).toBe(1000);
    expect(layoutStrip(SECTIONS, 2000, 100).total).toBe(2000);
    expect(layoutStrip([], 0, 100).total).toBe(1);
  });

  it('copes with a zero width before the canvas is measured', () => {
    const z = layoutStrip(SECTIONS, 1000, 0);
    expect(z.textWidth).toBe(0);
    expect(z.measure.x1).toBe(0);
  });

  it('places characters along the text part only', () => {
    expect(xForChar(L, 0)).toBe(0);
    expect(xForChar(L, 500)).toBeCloseTo(450);
    expect(xForChar(L, 5000)).toBeCloseTo(900);
    expect(xForChar(L, -5)).toBe(0);
  });
});

describe('placing ticks', () => {
  const L = layoutStrip(SECTIONS, 1000, 1000, { measureShare: 0.1, gap: 4 });

  it('finds a section by exact path, by the deepest section a path is inside, or by its first child', () => {
    expect(zoneForPath(L, 'sec1').path).toBe('sec1');
    expect(zoneForPath(L, 'sec2/a/3/B').path).toBe('sec2/a');
    expect(zoneForPath(L, 'sec2').path).toBe('sec2');
    expect(zoneForPath(L, 'sec3').path).toBe('measure');
    expect(zoneForPath(L, 'measure').path).toBe('measure');
    expect(zoneForPath(L, '').path).toBe('measure');
  });

  it('puts a whole-measure lead in the last zone', () => {
    const x = leadX(L, { id: 'P06/measure/1', path: 'measure' });
    expect(x).toBeGreaterThanOrEqual(904);
    expect(x).toBeLessThanOrEqual(1000);
  });

  it('puts a section lead inside its section, away from the edges, and always at the same place', () => {
    const z = L.sections.find((s) => s.path === 'sec2/a')!;
    const x = leadX(L, { id: 'P04/sec2/a/1', path: 'sec2/a' });
    expect(x).toBeGreaterThan(z.x0 + (z.x1 - z.x0) * 0.14);
    expect(x).toBeLessThan(z.x0 + (z.x1 - z.x0) * 0.86);
    expect(leadX(L, { id: 'P04/sec2/a/1', path: 'sec2/a' })).toBe(x);
    expect(leadX(L, { id: 'P04/sec2/a/2', path: 'sec2/a' })).not.toBe(x);
  });

  it('hashes ids into [0, 1)', () => {
    for (const id of ['a', 'b', 'P04/sec1/1', '', 'x'.repeat(500)]) {
      const h = hashFraction(id);
      expect(h).toBeGreaterThanOrEqual(0);
      expect(h).toBeLessThan(1);
    }
  });

  it('places a stored finding by its character, and a live lead by its path', () => {
    expect(tickX(L, { id: 'f', char: 500, severity: 'minor' })).toBeCloseTo(450);
    expect(tickX(L, { id: 'P06/measure/1', path: 'measure', severity: null })).toBeGreaterThanOrEqual(904);
    expect(tickX(L, { id: 'g', severity: null })).toBeGreaterThanOrEqual(904);
  });

  it('reads which section is under a click', () => {
    expect(pathAtX(L, 10)).toBe('preamble');
    expect(pathAtX(L, 300)).toBe('sec2/a');
    expect(pathAtX(L, 950)).toBe('measure');
  });
});

describe('withAlpha', () => {
  it('turns token colors into the same color with a new opacity', () => {
    expect(withAlpha('#86e0b0', 0.4)).toBe('rgba(134,224,176,0.4)');
    expect(withAlpha('#fff', 0)).toBe('rgba(255,255,255,0)');
    expect(withAlpha('rgba(255,255,255,.76)', 0.5)).toBe('rgba(255,255,255,0.5)');
    expect(withAlpha('rgb(1, 2, 3)', 1)).toBe('rgba(1,2,3,1)');
    expect(withAlpha('red', 0.5)).toBe('red');
  });
});
