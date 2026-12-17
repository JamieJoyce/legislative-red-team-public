import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import type { StreamEvent } from '../api/types';
import { replay } from '../live/reducer';
import { resultFrom } from '../result/model';
import { blocksFrom, fixtureEvents, fixtureResult, sections, text } from './granite';
import { fixtureSource } from './source';

describe('the GRANITE fixture', () => {
  it('strips the depth and kind prefixes from each block', () => {
    expect(blocksFrom('0|t|A BILL\n2|h|"Sec. 4106. x|y\n\n')).toEqual([
      { depth: 0, text: 'A BILL' },
      { depth: 2, text: '"Sec. 4106. x|y' },
    ]);
    expect(text.startsWith('A BILL To amend title 28')).toBe(true);
    expect(text).not.toMatch(/^\d\|/m);
  });

  it('cuts the sections the way intake does', () => {
    expect(sections.map((s) => s.path)).toEqual([
      'preamble',
      'sec1',
      'sec2',
      'sec2/a',
      'sec2/b',
      'sec2/b/1',
      'sec2/b/2',
      'sec2/b/3',
      'sec2/c',
    ]);
    const sec2 = sections.find((s) => s.path === 'sec2')!;
    expect(sec2.char_end).toBe(sec2.char_start);
    for (const s of sections) expect(s.char_end).toBeLessThanOrEqual(text.length);
  });

  it('is a well formed stream: increasing seq and t, one intake first, done last', () => {
    const ev = fixtureEvents('plain');
    expect(ev[0]!.type).toBe('intake');
    expect(ev[ev.length - 1]!.type).toBe('done');
    const d = ev.map((e) => e.data as { seq: number; t: number });
    d.forEach((x, i) => {
      expect(x.seq).toBe(i + 1);
      if (i) expect(x.t).toBeGreaterThanOrEqual(d[i - 1]!.t);
    });
  });

  it('sends no finding words in the stream, only ids and places', () => {
    for (const e of fixtureEvents('plain').filter((x) => x.type === 'leads')) {
      for (const l of (e.data as { leads: Record<string, unknown>[] }).leads) {
        expect(Object.keys(l).sort()).toEqual(['id', 'path']);
      }
    }
  });

  it('plays to done with every lead either cleared or set aside, and every cleared one in the result', () => {
    const s = replay(fixtureEvents('plain'));
    expect(s.done).not.toBeNull();
    expect(s.leads.every((l) => l.status !== 'open')).toBe(true);
    const r = resultFrom(fixtureResult('plain'), { text: s.text, sections: s.sections });
    const ids = new Set(r.findings.map((f) => f.id));
    for (const l of s.leads) expect(ids.has(l.id)).toBe(l.status === 'cleared');
    expect(r.findings.length).toBeGreaterThan(10);
    // Every quote that has a position points at its own words.
    for (const f of r.findings) {
      for (const q of f.quotes) if (q.start !== null) expect(text.slice(q.start, q.end!)).toBe(q.text);
    }
  });

  it('sends each part once, conflicts only with the result', () => {
    const parts = fixtureEvents('plain')
      .filter((e) => e.type === 'part')
      .map((e) => (e.data as { part: string }).part);
    expect(parts).toEqual(['classification', 'purpose', 'questions', 'stakeholders', 'bigger_picture']);
    expect(fixtureResult('plain').parts?.conflicts).toBeDefined();
  });

  it('writes the result in the register asked for', () => {
    const plain = fixtureResult('plain').findings![0]!.text;
    const pro = fixtureResult('professional').findings![0]!.text;
    expect(plain).not.toBe(pro);
  });
});

describe('the fixture source', () => {
  let clock = 0;
  beforeEach(() => {
    vi.useFakeTimers();
    clock = 1_000_000;
    window.sessionStorage.clear();
  });
  afterEach(() => vi.useRealTimers());

  it('plays the run, then reads as done with no stream, as the play-once rule says', async () => {
    const src = fixtureSource({ speed: 100, now: () => clock });
    const created = await src.create({ text: 'x', register: 'plain' });
    expect((await src.get(created.id)).state).toBe('running');
    const got: StreamEvent[] = [];
    src.subscribe(created.id, { onEvent: (e) => got.push(e), onClosed: () => {} });
    vi.runAllTimers();
    expect(got[got.length - 1]!.type).toBe('done');
    clock += 10_000; // 1000 run seconds at speed 100
    const after = await src.get(created.id);
    expect(after.state).toBe('done');
    expect(after.result?.findings?.length).toBeGreaterThan(0);
    const closed = vi.fn();
    const late: StreamEvent[] = [];
    src.subscribe(created.id, { onEvent: (e) => late.push(e), onClosed: closed });
    vi.runAllTimers();
    expect(late).toEqual([]);
    expect(closed).toHaveBeenCalled();
  });

  it('lets a late viewer join a run in progress with everything so far at once', async () => {
    const src = fixtureSource({ speed: 1, now: () => clock });
    await src.create({ text: 'x', register: 'plain' });
    clock += 70_000; // 70 run seconds in
    const got: StreamEvent[] = [];
    src.subscribe('fixture-granite', { onEvent: (e) => got.push(e), onClosed: () => {} });
    vi.advanceTimersByTime(0);
    const s = replay(got);
    expect(s.text).not.toBeNull();
    expect(s.parts.classification).toBeDefined();
    expect(s.parts.purpose).toBeDefined();
    expect(s.done).toBeNull();
  });
});
