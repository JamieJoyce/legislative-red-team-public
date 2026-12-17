import { describe, expect, it } from 'vitest';
import page from '../../../demo/legislative-red-team.html?raw';
import { analysisFrom } from '../result/vm';
import { cuePatterns, demoData, loadFullFixture } from './full';
import { isFullFixture } from './names';
import { flatten, overlay, setPath } from './overlay';

describe('the overlay, ported from demo/style/flatten.py and demo/build.py', () => {
  it('flattens only reader-facing strings, keying list items of findings by id', () => {
    const A = {
      short: 'Not prose',
      cls: { banner: 'B', vehicle: 'Bill', stage: 'Introduced' },
      findings: [{ id: 'X1', title: 'T', a: { q: 'quoted' }, s: [{ l: 'src' }], am: [{ id: 'X1a', label: 'L', ops: [{ w: 'w' }] }] }],
      questions: [{ q: 'Q?', a: 'A.' }],
      purpose: { stated: [{ t: 'skip' }], ladder: { aim: 'Aim' } },
    };
    expect(flatten(A)).toEqual({
      'cls.banner': 'B',
      'findings.X1.title': 'T',
      'findings.X1.am.X1a.label': 'L',
      'questions.0.q': 'Q?',
      'questions.0.a': 'A.',
      'purpose.ladder.aim': 'Aim',
    });
  });

  it('sets a path by item id and refuses a path that is not a string', () => {
    const A = { findings: [{ id: 'Z', title: 'old' }] };
    setPath(A, 'findings.Z.title', 'new');
    expect(A.findings[0]!.title).toBe('new');
    expect(() => setPath(A, 'findings.Z', 'x')).toThrow();
  });

  it('leaves professional-only findings out of the plain copy', () => {
    const A = { findings: [{ id: 'A', title: 't', aud: 'pro' }, { id: 'B', title: 't' }] };
    const out = overlay(A, { 'findings.A.title': 'pro words' }, { 'findings.B.title': 'plain words' });
    expect((out.pro as typeof A).findings.map((f) => f.title)).toEqual(['pro words', 't']);
    expect((out.plain as typeof A).findings).toEqual([{ id: 'B', title: 'plain words' }]);
  });
});

describe('the full fixtures', () => {
  it('knows their names', () => {
    expect(isFullFixture('granite-full')).toBe(true);
    expect(isFullFixture('baaja-full')).toBe(true);
    expect(isFullFixture('granite')).toBe(false);
    expect(isFullFixture(null)).toBe(false);
  });

  it('gives exactly the analysis the built demo page shows, in both reading levels', async () => {
    const m = await loadFullFixture('granite-full');
    const D = demoData(page) as { measures: Record<string, { analysis: unknown; pla: unknown }> };
    expect(m.registers.professional).toEqual(analysisFrom(D.measures.granite!.analysis));
    expect(m.registers.plain).toEqual(analysisFrom(D.measures.granite!.pla));
    expect(m.registers.plain!.findings.length).toBeLessThan(m.registers.professional!.findings.length);
  });

  it('places every highlight in the text and finds the cue phrases the demo marks', async () => {
    const m = await loadFullFixture('granite-full');
    expect(m.blocks.length).toBeGreaterThan(10);
    expect(m.text.split('\n')).toHaveLength(m.blocks.length);
    expect(m.blocks.every((b) => m.text.slice(b.start, b.end) === b.text)).toBe(true);
    expect(m.cues.length).toBeGreaterThan(0);
    expect(m.sections.length).toBeGreaterThan(3);
  });

  it('reads the cue patterns of the pattern library from the built page', () => {
    const ps = cuePatterns(demoData(page));
    expect(ps.length).toBeGreaterThan(50);
    expect(ps.every((p) => p.detect === 'word' && p.cues.length > 0)).toBe(true);
  });
});
