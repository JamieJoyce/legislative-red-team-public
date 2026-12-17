// Helpers the live screen uses to draw a result's passages in the text while it runs. The three
// ways to read a finished analysis are in measure/ and render from the view model (vm.ts).

import type { Section } from '../api/types';
import { sectionLabel } from '../live/phase';
import type { Span } from '../text/paragraphs';
import type { Finding } from './model';

export function findingSpans(findings: Finding[]): Span[] {
  const out: Span[] = [];
  for (const f of findings) {
    f.quotes.forEach((q, i) => {
      if (q.start !== null && q.end !== null && q.end > q.start) {
        out.push({ start: q.start, end: q.end, id: f.id + '#' + i, severity: f.severity, title: f.title });
      }
    });
  }
  return out;
}

export function sectionNamer(sections: Section[]): (unit: string) => string {
  return (unit: string) => {
    if (!unit || unit === 'measure') return 'About the whole bill';
    const s = sections.find((x) => x.path === unit);
    return s ? sectionLabel(s) : unit;
  };
}

