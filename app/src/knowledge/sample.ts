// A small Knowledge base, in the shape GET /knowledge sends, for the page's tests.
import type { Knowledge, KnowledgePattern } from '../api/types';

function pattern(id: string, name: string, family: string, detect: string, over: Partial<KnowledgePattern> = {}): KnowledgePattern {
  return { id, name, family, detect, origin: 'lists', headings: [], plain: name + ' plainly', check: '', fix: '', records: 2, ...over };
}

export const SAMPLE: Knowledge = {
  patterns: [
    pattern('shall-may', 'Shall versus may ambiguity', 'obligation', 'word', { check: 'Find every may.' }),
    pattern('sunset', 'Silent sunset', 'timing', 'absence', { origin: '', records: 0 }),
    pattern('ai-one', 'Model weights', 'design', 'structure', { origin: 'pack-ai' }),
  ],
  sources: [
    { title: 'House Drafting Manual', category: 'Manual', jurisdiction: 'United States', url: 'https://example.gov/m', records: 40 },
    { title: 'A Law Review Article', category: 'Article', jurisdiction: 'United States', url: '', records: 12 },
  ],
  standards: [{ n: 'House manual', who: 'House Office of the Legislative Counsel', says: 'Use shall for a duty.' }],
  tensions: [{ topic: 'Severability clause', says: 'Include one.', but: 'Both manuals call it unnecessary.' }],
  style: { test: 'Would a reader understand it?', all: ['No dashes.'], plain: ['Short words.'], pro: ['Cite sections.'], examples: [{ bad: 'It is utilized.', why: 'Long word.', plain: 'It is used.', pro: 'It is used.' }] },
  method: {
    steps: [
      { id: 'P01', name: 'Classify', does: 'Decides what kind of measure this is.' },
      { id: 'P11', name: 'Writing', does: 'Writes every finding.' },
    ],
    checks: ['Every quoted passage appears in the measure.', 'Every claim carries a source.'],
  },
  coi: {
    intro: 'A conflict of interest is a connection.',
    jobs: ['Who must carry out the main duty?'],
    ties: ['The holder is the subject.'],
    levels: [['People first', 'Name who holds each job.']],
    guards: ['A decision-maker outside the body.'],
    neutral: 'State the conflict directly.',
    types: [{ id: 'prior-tie', name: 'The current holder has a tie to an affected person', plain: 'Worked for them.', check: 'Report a tie only with a source. A tie with no source is still reported.', guard: 'A recusal rule.', ex: 'An example.', src: { l: 'A news report', u: 'https://example.com' } }],
  },
};
