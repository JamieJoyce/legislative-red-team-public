import { describe, expect, it } from 'vitest';
import type { Section } from '../api/types';
import {
  byReadingOrder,
  findingFrom,
  isMissing,
  partsFrom,
  resolveQuote,
  resultFrom,
  severityCounts,
  severityOf,
} from './model';

const TEXT = 'SEC. 1. SHORT TITLE.\nThis Act may be cited as the Test Act.\n(a) In General.--A court shall not enforce a foreign judgment.';
// As api/intake.py records it: sec1/a starts at its line, but its own text starts after the heading.
const SECTIONS: Section[] = [
  { path: 'sec1', heading: 'SHORT TITLE.', char_start: 0, char_end: 59 },
  { path: 'sec1/a', heading: 'In General', char_start: 60, char_end: TEXT.length },
];

describe('resolveQuote', () => {
  it('finds a section quote by its words inside the section, not by adding offsets', () => {
    // Offsets into the section's own text, which starts after "(a) In General.--".
    const q = resolveQuote(
      { section_id: 'sec1/a', char_start: 2, char_end: 7, quoted_text: 'court' },
      TEXT,
      SECTIONS,
    );
    expect(q.start).toBe(TEXT.indexOf('court'));
    expect(TEXT.slice(q.start!, q.end!)).toBe('court');
  });

  it('takes a whole-measure quote at its own positions when they match', () => {
    const at = TEXT.indexOf('Test Act');
    const q = resolveQuote({ section_id: 'measure', char_start: at, char_end: at + 8, quoted_text: 'Test Act' }, TEXT, SECTIONS);
    expect([q.start, q.end]).toEqual([at, at + 8]);
  });

  it('falls back to the words when a whole-measure position is wrong', () => {
    const q = resolveQuote({ section_id: 'measure', char_start: 0, char_end: 3, quoted_text: 'foreign judgment' }, TEXT, SECTIONS);
    expect(q.start).toBe(TEXT.indexOf('foreign judgment'));
  });

  it('uses the section start plus offset when no words came with it', () => {
    const q = resolveQuote({ section_id: 'sec1', char_start: 0, char_end: 4 }, TEXT, SECTIONS);
    expect([q.start, q.end, q.text]).toEqual([0, 4, 'SEC.']);
  });

  it('leaves the positions out rather than guessing, and keeps the words', () => {
    const q = resolveQuote({ section_id: 'sec1/a', quoted_text: 'not in the bill' }, TEXT, SECTIONS);
    expect(q).toEqual({ start: null, end: null, text: 'not in the bill', section: 'sec1/a' });
    const noText = resolveQuote({ section_id: 'sec1', char_start: 0, char_end: 4, quoted_text: 'SEC.' }, null, SECTIONS);
    expect(noText.start).toBeNull();
    expect(noText.text).toBe('SEC.');
  });
});

describe('findings', () => {
  it('reads a claim from api/analyse.py', () => {
    const f = findingFrom(
      {
        claim_id: 'P04/sec1/a/1',
        title: 'No time limit',
        text: 'The bill sets no deadline.',
        severity: 'critical',
        unit: 'sec1/a',
        quotes: [{ section_id: 'sec1/a', char_start: 0, char_end: 5, quoted_text: 'court' }],
        absence_scope: null,
      },
      0,
      TEXT,
      SECTIONS,
    );
    expect(f.id).toBe('P04/sec1/a/1');
    expect(f.severity).toBe('critical');
    expect(isMissing(f)).toBe(false);
    expect(f.quotes[0]!.start).toBe(TEXT.indexOf('court'));
  });

  it('is defensive about every missing field', () => {
    const f = findingFrom({}, 3, null, []);
    expect(f).toEqual({
      id: 'finding-4',
      title: 'Untitled finding',
      text: '',
      severity: 'minor',
      kind: '',
      unit: '',
      quotes: [],
      absenceScope: null,
      confidence: '',
      whoGains: '',
      worthConsidering: '',
      audience: 'everyone',
      weigh: false,
      where: '',
      uncheckedLaw: [],
      safeguards: [],
      family: '',
      pattern: '',
      patternName: '',
      inquiry: null,
      texts: {},
      titles: {},
      harm: '',
      rank: null,
    });
  });

  it('reads the specifics of a researched finding, keeping only sources with an address', () => {
    const f = findingFrom(
      {
        inquiry: {
          q: 'Q',
          items: [{ heading: 'H', detail: 'D', sources: [{ url: 'https://a.org', title: 'A' }, { title: 'no address' }] }, { nope: 1 } as never],
          open: ['Still open.', 3 as never],
          unverified: true,
          searches: 2,
        },
      },
      0,
      null,
      [],
    );
    expect(f.inquiry).toEqual({
      question: 'Q',
      items: [{ heading: 'H', detail: 'D', date: '', sources: [{ url: 'https://a.org', title: 'A', published: '', retrievedAt: '' }] }],
      open: ['Still open.'],
      unverified: true,
      searches: 2,
    });
    expect(findingFrom({ inquiry: { items: [], open: [] } }, 0, null, []).inquiry).toBeNull();
  });

  it('puts a finding with any absence scope under What is missing, and reads an unknown scope as the widest', () => {
    expect(isMissing(findingFrom({ absence_scope: 'in_this_measure' }, 0, null, []))).toBe(true);
    expect(findingFrom({ absence_scope: 'somewhere' }, 0, null, []).absenceScope).toBe('beyond_this_measure');
  });

  it('reads an unknown severity as minor', () => {
    expect(severityOf('critical')).toBe('critical');
    expect(severityOf('huge')).toBe('minor');
    expect(severityOf(undefined)).toBe('minor');
  });

  it('orders most serious first, then by place in the bill, then the ones with no place', () => {
    const mk = (id: string, severity: string, start: number | null) =>
      findingFrom(
        { claim_id: id, severity, quotes: start === null ? [] : [{ section_id: 'measure', char_start: start, char_end: start + 1 }] },
        0,
        TEXT,
        [],
      );
    const list = [mk('a', 'minor', 1), mk('b', 'critical', 50), mk('c', 'critical', null), mk('d', 'critical', 5)];
    expect(list.sort(byReadingOrder).map((f) => f.id)).toEqual(['d', 'b', 'c', 'a']);
  });

  it('counts by severity', () => {
    const fs = ['critical', 'minor', 'minor', 'x'].map((s) => findingFrom({ severity: s }, 0, null, []));
    expect(severityCounts(fs)).toEqual({ critical: 1, significant: 0, minor: 3 });
  });
});

describe('partsFrom', () => {
  it('leaves a part that was never sent as null, so its tab says it is still working', () => {
    const p = partsFrom({ classification: { short: 'Test Act' } });
    expect(p.classification?.short).toBe('Test Act');
    expect(p.purpose).toBeNull();
    expect(p.questions).toBeNull();
    expect(p.stakeholders).toBeNull();
    expect(p.bigger_picture).toBeNull();
    expect(p.conflicts).toBeNull();
  });

  it('reads the shapes api/analyse.py part_data sends', () => {
    const p = partsFrom({
      classification: { short: 'A', vehicle: 'bill', force: 'binding-if-enacted', amends: ['28 U.S.C. 4106', 5] },
      purpose: { stated: [{ t: 'To limit', w: 'Long title' }], promises: [{ p: 'Dead on arrival', v: 'partly' }] },
      questions: [{ ty: 'Scope', q: 'Who is covered?', a: 'Courts.' }, { ty: 'Empty' }],
      stakeholders: [{ id: 'x', role: 'Courts', g: 'Law', want: 'Clarity' }],
      bigger_picture: { issue: 'Speech', lead: 'Even if...', map: [{ part: 'Abroad', reach: 'untouched', note: 'n' }] },
      conflicts: { conflicts: [], conf_note: 'No official has a role.' },
    });
    expect(p.classification?.amends).toEqual(['28 U.S.C. 4106']);
    expect(p.purpose?.promises[0]).toMatchObject({ promise: 'Dead on arrival', verdict: 'partly' });
    expect(p.questions).toHaveLength(1);
    expect(p.stakeholders?.[0]).toEqual({ id: 'x', role: 'Courts', group: 'Law', want: 'Clarity', stated: [], unconfirmed: [] });
    expect(p.bigger_picture?.map[0]?.reach).toBe('untouched');
    expect(p.conflicts).toEqual({ list: [], note: 'No official has a role.' });
  });

  it('reads a stated position with its sources, and drops one with none (D129)', () => {
    const p = partsFrom({
      stakeholders: [
        {
          id: 'press',
          role: 'Journalists',
          g: 'Subject',
          want: 'Journalists may want the fullest release.',
          stated: [
            { who: 'The Reporters Committee', said: 'The Reporters Committee said it backs the bill.', date: '2025-07-01', sources: [{ url: 'https://rcfp.org/x', title: 'RCFP', published: '2025-07-01', retrieved_at: '2026-11-19' }] },
            { who: 'Someone', said: 'Unsourced.', sources: [] },
          ],
        },
      ],
    });
    expect(p.stakeholders?.[0]?.stated).toEqual([
      { who: 'The Reporters Committee', said: 'The Reporters Committee said it backs the bill.', date: '2025-07-01', sources: [{ url: 'https://rcfp.org/x', title: 'RCFP', published: '2025-07-01', retrievedAt: '2026-11-19' }] },
    ]);
  });

  it('accepts wrapped and bare lists alike', () => {
    const p = partsFrom({
      questions: { questions: [{ q: 'Why?' }] },
      stakeholders: { stakeholders: [{ role: 'Agencies' }] },
      bigger_picture: { bigger: { issue: 'Wrapped' } },
      conflicts: [{ who: 'The Secretary', claim: 'Decides on own budget' }],
    });
    expect(p.questions?.[0]?.question).toBe('Why?');
    expect(p.stakeholders?.[0]?.role).toBe('Agencies');
    expect(p.bigger_picture?.issue).toBe('Wrapped');
    expect(p.conflicts?.list[0]?.who).toBe('The Secretary');
    expect(p.conflicts?.list[0]?.sources).toEqual([]);
    expect(p.conflicts?.list[0]?.chain).toEqual([]);
  });

  it('reads a conflict with its sources, chain and linked findings (D121)', () => {
    const p = partsFrom({
      conflicts: {
        conflicts: [
          {
            who: 'A Person',
            level: 'person',
            claim: 'A documented tie.',
            sources: [{ url: 'https://a.example.org/1', title: 'Page', published: '2024-05-30', retrieved_at: '2026-11-18' }, { title: 'no address' }],
            chain: [{ from: 'A Person', to: 'B', tie: 'Worked for B.', sources: [{ url: 'https://a.example.org/1' }] }, { from: 'x' }],
            findings: ['P06/measure/1', 3],
          },
        ],
      },
    });
    const c = p.conflicts!.list[0]!;
    expect(c.sources).toEqual([{ url: 'https://a.example.org/1', title: 'Page', published: '2024-05-30', retrievedAt: '2026-11-18' }]);
    expect(c.chain).toHaveLength(1);
    expect(c.chain[0]!.tie).toBe('Worked for B.');
    expect(c.findings).toEqual(['P06/measure/1']);
  });

  it('reads junk without throwing', () => {
    const p = partsFrom({ classification: 'x', purpose: null, questions: 7, stakeholders: 'no', bigger_picture: [], conflicts: null });
    expect(p.classification?.short).toBe('');
    expect(p.purpose?.promises).toEqual([]);
    expect(p.questions).toEqual([]);
    expect(p.stakeholders).toEqual([]);
    expect(p.bigger_picture?.map).toEqual([]);
    expect(p.conflicts?.list).toEqual([]);
    expect(partsFrom(undefined).classification).toBeNull();
  });
});

describe('resultFrom', () => {
  it('uses what the stream already gave when the result leaves it out', () => {
    const r = resultFrom(
      { register: 'professional', findings: [{ claim_id: 'x', quotes: [{ section_id: 'measure', quoted_text: 'Test Act' }] }], parts: { conflicts: { conflicts: [] } } },
      { text: TEXT, sections: SECTIONS, parts: { classification: { short: 'From the stream' } } },
    );
    expect(r.register).toBe('professional');
    expect(r.text).toBe(TEXT);
    expect(r.sections).toBe(SECTIONS);
    expect(r.parts.classification?.short).toBe('From the stream');
    expect(r.parts.conflicts).not.toBeNull();
    expect(r.findings[0]!.quotes[0]!.start).toBe(TEXT.indexOf('Test Act'));
  });

  it('prefers the result own text and sections when it has them', () => {
    const r = resultFrom({ text: 'own', sections: [{ path: 's', char_start: 0, char_end: 3 }] }, { text: TEXT, sections: SECTIONS });
    expect(r.text).toBe('own');
    expect(r.sections.map((s) => s.path)).toEqual(['s']);
  });

  it('copes with nothing at all', () => {
    const r = resultFrom(null);
    expect(r).toMatchObject({ register: 'plain', text: null, sections: [], findings: [], amendments: [], checks: null });
    // The server sends a count of sections, not a list. That is not a list of sections.
    expect(resultFrom({ sections: 12 as unknown }).sections).toEqual([]);
  });
});

describe('conflicts carry how well each link is supported (D122)', () => {
  it('keeps every link, its support, its note and an unknown date', () => {
    const p = partsFrom({
      conflicts: {
        conflicts: [
          {
            who: 'A',
            claim: 'A is tied to B, who is tied to C.',
            support: 'partly',
            links: [
              { from: 'A', to: 'B', tie: 'A worked for B.', support: 'sourced', support_note: 'reported in the source shown', date: 'date unknown', sources: [] },
              { from: 'B', to: 'C', tie: 'B knew C.', support: 'unconfirmed', support_note: 'not confirmed by a source the tool read; worth checking', date: 'date unknown', sources: [] },
            ],
          },
        ],
      },
    });
    const c = p.conflicts?.list[0];
    expect(c?.support).toBe('partly');
    expect(c?.chain.map((l) => l.support)).toEqual(['sourced', 'unconfirmed']);
    expect(c?.chain[1]?.supportNote).toContain('not confirmed');
    expect(c?.chain[0]?.date).toBe('date unknown');
  });
});

