// Development fixtures that open a finished demo analysis in full: ?fixture=granite-full and
// ?fixture=baaja-full. They go straight to the result, with no live animation, so every feature
// of the result views can be seen with data behind it (docs/demo-parity.md).
//
// What they read, all from demo/ and none of it changed:
//   demo/analysis/<id>.json        the analysis
//   demo/texts/<id>.json           the measure's text as blocks
//   demo/style/<id>.pro.json       the professional lines, laid over the analysis
//   demo/style/<id>.plain.json     the plain-language lines, laid over a second copy
//   demo/legislative-red-team.html the built demo page, read only for the pattern library's cue
//                                  phrases, because the library the demo scans with is assembled
//                                  by demo/build.py from several files and exists whole only there
//
// The conversion itself is in demoMeasure.ts, which the library's demo examples use too (D183).

import type { Measure } from '../result/vm';
import { cuePatterns, demoData, measureFrom, type Files } from './demoMeasure';
import type { FullFixture } from './names';

export { cuePatterns, demoData, measureFrom, sectionsOf } from './demoMeasure';

// Read as text and parsed here, so the type checker does not have to type half a megabyte of JSON.
function files(analysis: string, text: string, pro: string, plain: string): Files {
  return {
    analysis: JSON.parse(analysis) as unknown,
    text: JSON.parse(text) as unknown,
    pro: JSON.parse(pro) as Record<string, string>,
    plain: JSON.parse(plain) as Record<string, string>,
  };
}

const LOADERS: Record<FullFixture, () => Promise<Files>> = {
  'granite-full': async () => {
    const [a, t, pro, plain] = await Promise.all([
      import('../../../demo/analysis/granite.json?raw'),
      import('../../../demo/texts/granite.json?raw'),
      import('../../../demo/style/granite.pro.json?raw'),
      import('../../../demo/style/granite.plain.json?raw'),
    ]);
    return files(a.default, t.default, pro.default, plain.default);
  },
  'baaja-full': async () => {
    const [a, t, pro, plain] = await Promise.all([
      import('../../../demo/analysis/baaja.json?raw'),
      import('../../../demo/texts/baaja.json?raw'),
      import('../../../demo/style/baaja.pro.json?raw'),
      import('../../../demo/style/baaja.plain.json?raw'),
    ]);
    return files(a.default, t.default, pro.default, plain.default);
  },
};

export async function loadFullFixture(name: FullFixture): Promise<Measure> {
  const [files, page] = await Promise.all([
    LOADERS[name](),
    import('../../../demo/legislative-red-team.html?raw').then((m) => m.default as string),
  ]);
  return measureFrom(name.replace(/-full$/, ''), files, cuePatterns(demoData(page)));
}
