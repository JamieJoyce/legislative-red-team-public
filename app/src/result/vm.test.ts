import { describe, expect, it } from 'vitest';
import { resultFrom } from './model';
import { analysisFrom, analysisIn, blocksFromDemo, checksText, findingOf, inqFrom, inquirySource, longDate, measureFromResult } from './vm';
import {
  acceptedAms,
  billText,
  buildHard,
  cueGroups,
  cueScan,
  cueSpans,
  cut,
  glossPieces,
  hardText,
  listFindings,
  locate,
  marksByBlock,
  memoText,
  order,
  sevCounts,
  toggleAccepted,
  walkSteps,
  whereBlock,
} from './vmText';

const { text, blocks } = blocksFromDemo({
  blocks: [
    { id: 'b0', indent: 0, kind: 'heading', text: 'SEC. 2. DUTIES.' },
    { id: 'b1', indent: 1, kind: 'text', text: 'The Secretary may publish the report, and the Secretary may redact it.' },
    { id: 'b2', indent: 0, kind: 'heading', text: 'SEC. 3. FUNDS.' },
    { id: 'b3', indent: 1, kind: 'text', text: 'Such sums as may be necessary are authorized.' },
  ],
});

const A = analysisFrom({
  id: 'x',
  short: 'Test Act',
  cite: 'H.R. 1',
  cls: { force: 'binding', banner: 'A law.' },
  promises: [{ p: 'Publishes', v: 'paper', why: 'Optional.' }],
  findings: [
    {
      id: 'F1',
      kind: 'risk',
      sev: 'critical',
      det: 'word',
      a: { q: 'may', ctx: 'Secretary may redact' },
      title: 'Redaction is optional',
      plain: 'P',
      s: [{ l: 'A source', u: 'https://example.org' }],
      am: [
        { id: 'F1a', label: 'Minimal fix: shall', instr: 'Strike may, insert shall.', cost: 'None.', ops: [{ t: 'replace', q: 'may', ctx: 'Secretary may redact', w: 'shall' }] },
        { id: 'F1b', label: 'Add a rule', instr: 'Insert a paragraph.', cost: 'Some.', ops: [{ t: 'insert', after: 'Such sums', w: '(c) New rule.' }] },
      ],
    },
    { id: 'F2', kind: 'notice', sev: 'minor', det: 'absence', where: 'After section 2', title: 'No deadline', plain: 'P2' },
    { id: 'F3', kind: 'defect', sev: 'minor', det: 'word', note: true, a: { q: 'Such sums' }, title: 'Typo', plain: 'P3' },
    { id: 'F4', kind: 'tradeoff', sev: 'significant', det: 'external', title: 'Outside', plain: 'P4' },
  ],
});

describe('reading an analysis in the demo shape', () => {
  it('reads a finding defensively, with every field present', () => {
    const f = findingOf({ kind: 'odd', sev: 'odd', a: [{ q: 'w' }, { nope: 1 }], two: { m: 'x', views: [{ r: 'a', pos: 'bad' }] } }, 2);
    expect(f.id).toBe('F3');
    expect(f.kind).toBe('risk');
    expect(f.sev).toBe('minor');
    expect(f.a).toEqual([{ q: 'w' }]);
    expect(f.two?.views).toEqual([]);
    expect(f.inq).toBeNull();
    expect(analysisFrom(null).findings).toEqual([]);
  });

  it('joins demo blocks into one text with their positions', () => {
    expect(text.split('\n')).toHaveLength(4);
    expect(blocks[1]!.start).toBe(blocks[0]!.end + 1);
    expect(blocks[0]!.heading).toBe(true);
  });
});

describe('locating words', () => {
  it('finds the quote inside its context, every use with all, and a known span', () => {
    expect(locate(blocks, { q: 'may', ctx: 'Secretary may redact' })).toEqual([{ bi: 1, s: 56, e: 59 }]);
    expect(locate(blocks, { q: 'may', all: true })).toHaveLength(3);
    const at = blocks[3]!.start + 10;
    expect(locate(blocks, { q: 'as', at: { start: at, end: at + 2 } })).toEqual([{ bi: 3, s: 10, e: 12 }]);
    expect(locate(blocks, { q: 'absent words' })).toEqual([]);
  });

  it('cuts a block into runs, skipping an overlapping mark', () => {
    const per = marksByBlock(blocks, A.findings);
    const pieces = cut(blocks[1]!.text, per[1]!);
    expect(pieces.map((p) => p.text).join('')).toBe(blocks[1]!.text);
    expect(pieces.filter((p) => p.mark)).toHaveLength(1);
    expect(cut('abcdef', [{ s: 1, e: 4 }, { s: 2, e: 5 }]).map((p) => p.text)).toEqual(['a', 'bcd', 'ef']);
  });

  it('places a finding with no words after the section its where names, or at the end', () => {
    expect(whereBlock(blocks, A.findings[1]!)).toBe(2);
    expect(whereBlock(blocks, A.findings[3]!)).toBe(4);
  });
});

describe('ordering', () => {
  it('puts words first, then missing, then outside, most serious first, and leaves out drafting notes', () => {
    expect(order(A.findings).map((f) => f.id)).toEqual(['F1', 'F2', 'F4']);
    expect(sevCounts(A.findings)).toEqual({ critical: 1, significant: 1, minor: 1 });
  });

  it('builds the steps with a start and an end, in either order', () => {
    const s = walkSteps(blocks, A.findings, 'sev');
    expect(s[0]).toEqual({ t: 'intro' });
    expect(s[s.length - 1]).toEqual({ t: 'end' });
    const byText = walkSteps(blocks, A.findings, 'text').flatMap((x) => (x.t === 'f' ? [x.f.id] : []));
    expect(byText).toEqual(['F1', 'F2', 'F4']);
  });

  it('filters by kind and family', () => {
    expect(listFindings(A.findings, () => true, 'notice', '').map((f) => f.id)).toEqual(['F2']);
  });
});

describe('amendments', () => {
  it('accepts one amendment per finding, and a second click removes it', () => {
    const f = A.findings[0]!;
    let acc = toggleAccepted({}, f, 'F1a');
    expect(acc).toEqual({ F1a: true });
    acc = toggleAccepted(acc, f, 'F1b');
    expect(acc).toEqual({ F1b: true });
    expect(toggleAccepted(acc, f, 'F1b')).toEqual({});
  });

  it('applies replace and insert operations to the text', () => {
    const H = buildHard(blocks, A, { F1a: true });
    expect(H.edits[1]).toEqual([{ s: 56, e: 59, w: 'shall' }]);
    expect(hardText(blocks, A, { F1a: true })).toContain('the Secretary shall redact it.');
    expect(hardText(blocks, A, { F1b: true }).split('\n').pop()).toBe('(c) New rule.');
  });

  it('writes an amending bill for an enacted law, and the rewritten text otherwise', () => {
    const bill = billText(blocks, A, { F1a: true });
    expect(bill).toContain('To amend the Test Act, and for other purposes.');
    expect(bill).toContain('SEC. 2. SHALL.');
    expect(bill).toContain('Strike may, insert shall.');
    const draft = { ...A, cls: { ...A.cls, force: 'binding-if-enacted' } };
    expect(billText(blocks, draft, { F1a: true })).toBe(hardText(blocks, draft, { F1a: true }));
    expect(billText(blocks, A, {})).toBe('');
    expect(acceptedAms(A, { F1b: true }).map((x) => x.am.id)).toEqual(['F1b']);
  });
});

describe('the phrase scan', () => {
  const patterns = [
    { id: 'p1', name: 'Shall and may', plain: 'x', check: 'Is may meant?', family: 'obligation', detect: 'word', cues: ['may', 'shall'] },
    { id: 'p2', name: 'Open money', plain: 'y', check: 'Is a cap set?', family: 'money', detect: 'word', cues: ['such sums as may be necessary'] },
    { id: 'p3', name: 'Not words', plain: 'z', check: 'c', family: 'x', detect: 'absence', cues: ['report'] },
  ];

  it('matches multi-word cues and only the listed single words, once per place', () => {
    const cues = cueScan(blocks, patterns);
    expect(cues.map((c) => c.pid + ':' + c.phrase)).toEqual(['p1:may', 'p1:may', 'p1:may', 'p2:such sums as may be necessary']);
  });

  it('drops cues under a finding highlight and groups the rest by pattern', () => {
    // The finding's "may" and the drafting note's "Such sums" hide the cues they cover.
    const left = cueSpans(blocks, A.findings, cueScan(blocks, patterns));
    expect(left.map((c) => c.bi + ':' + c.s)).toEqual(['1:14', '3:13']);
    const g = cueGroups(left);
    expect(g.map((x) => [x.pid, x.n, x.words])).toEqual([['p1', 2, ['may']]]);
  });
});

describe('the glossary', () => {
  it('marks the first use of each term, case-insensitively, without overlaps', () => {
    const p = glossPieces('A statute and a Statute, with an appropriation.');
    expect(p.filter((x) => x.meaning).map((x) => x.text)).toEqual(['statute', 'appropriation']);
    expect(p.map((x) => x.text).join('')).toBe('A statute and a Statute, with an appropriation.');
  });
});

describe('the adapter from a version 1 result', () => {
  const raw = {
    register: 'professional',
    text: 'A BILL\nSEC. 1. SCOPE.\nThe agency may act.',
    section_spans: [
      { path: 'preamble', heading: '', char_start: 0, char_end: 6 },
      { path: 'sec1', heading: 'SCOPE.', char_start: 7, char_end: 41 },
    ],
    findings: [
      { claim_id: 'P04/sec1/1', title: 'May', text: 'Written.', severity: 'critical', kind: 'risk', confidence: 'high', unit: 'sec1', quotes: [{ section_id: 'sec1', quoted_text: 'may act' }] },
      { claim_id: 'P06/measure/1', title: 'No remedy', severity: 'significant', kind: 'risk', unit: '', absence_scope: 'in_this_measure' },
    ],
    parts: {
      classification: { short: 'Scope Act', force: 'binding-if-enacted', banner: 'A bill.', vehicle: 'bill' },
      purpose: { stated: [{ t: 'To scope', w: 'Title' }], marketed: [{ t: 'Big', l: 'Press' }], promises: [{ p: 'Scopes', v: 'partly', why: 'w' }] },
      stakeholders: [{ id: 'ag', role: 'The agency', g: 'Subject', want: 'Room' }],
      bigger_picture: { issue: 'I', lead: 'Even if', map: [{ part: 'P', reach: 'untouched', note: 'n' }] },
      conflicts: { conflicts: [], conf_note: 'None.' },
    },
  };

  it('fills what version 1 produces and leaves the rest empty', () => {
    const m = measureFromResult(resultFrom(raw), 'run-1');
    expect(m.register).toBe('professional');
    expect(m.registers.plain).toBeUndefined();
    const A2 = analysisIn(m, 'plain');
    expect(A2.short).toBe('Scope Act');
    expect(A2.purpose.marketed).toEqual([{ t: 'Big', l: 'Press', u: '' }]);
    expect(A2.promises[0]).toMatchObject({ p: 'Scopes', v: 'partly' });
    expect(A2.stake[0]).toMatchObject({ id: 'ag', role: 'The agency', want: 'Room', s: [] });
    expect(A2.bigger?.map[0]?.reach).toBe('untouched');
    const [f1, f2] = A2.findings;
    expect(f1).toMatchObject({ id: 'P04/sec1/1', sev: 'critical', conf: 'high', det: 'word', plain: 'Written.', where: 'Section 1, Scope', am: [], two: null, inq: null });
    expect(locate(m.blocks, f1!.a[0]!)).toEqual([{ bi: 2, s: 11, e: 18 }]);
    expect(f2).toMatchObject({ det: 'absence', a: [] });
    expect(memoText(m, A2, {})).toContain('[CRITICAL, Risk] May');
    // Pasted text has no official citation or file.
    expect(A2.cite).toBe('');
    expect(A2.sourceUrl).toBe('');
  });

  it('gives each conflict of interest its sources, its chain and its linked findings (D121)', () => {
    const src = (url: string, published: string) => ({ url, title: 'A page', published, retrieved_at: '2026-11-18T10:00:00Z' });
    const conflicted = {
      ...raw,
      parts: {
        ...raw.parts,
        conflicts: {
          conflicts: [
            {
              who: 'Todd Blanche',
              level: 'person',
              claim: 'The official who decides was the lawyer of a man tied to the subject.',
              detail: 'No recusal rule.',
              sources: [src('https://a.example.org/1', '2024-05-30'), src('https://a.example.org/2', '')],
              chain: [
                { from: 'Todd Blanche', to: 'Donald Trump', tie: 'Lawyer to client.', sources: [src('https://a.example.org/1', '2024-05-30')] },
                { from: 'Donald Trump', to: 'Jeffrey Epstein', tie: 'Friends.', sources: [src('https://a.example.org/2', '')] },
              ],
              findings: ['P04/sec1/1'],
            },
          ],
          conf_note: '',
        },
      },
    };
    const A2 = analysisIn(measureFromResult(resultFrom(conflicted)), 'plain');
    const c = A2.conflicts[0]!;
    expect(c.s.map((x) => x.u)).toEqual(['https://a.example.org/1', 'https://a.example.org/2']);
    expect(c.s[0]!.l).toContain('2024');
    expect(c.s[1]!.l).toContain('read');
    expect(c.chain.map((l) => [l.from, l.to])).toEqual([
      ['Todd Blanche', 'Donald Trump'],
      ['Donald Trump', 'Jeffrey Epstein'],
    ]);
    expect(c.f).toEqual(['P04/sec1/1']);
  });

  it('gives a fetched measure its citation and the official file', () => {
    const url = 'https://www.govinfo.gov/content/pkg/BILLS-119s5653is/xml/BILLS-119s5653is.xml';
    const m = measureFromResult(
      resultFrom({ ...raw, source: { citation: 'S. 5653', version_name: 'Introduced in Senate', url, public: true } }),
      'run-2',
    );
    const A2 = analysisIn(m, 'plain');
    expect(A2.cite).toBe('S. 5653, Introduced in Senate');
    expect(A2.sourceUrl).toBe(url);
  });

  const researched = {
    ...raw,
    checks_applied: {
      ran: [
        { step: 'P01', name: 'Classify' },
        { step: 'P05', name: 'Interaction and interpretation' },
      ],
      not_run: [{ step: 'P10', name: 'Check every claim of absence', why: 'no finding said that no law anywhere supplies something' }],
      classify_skipped: [{ step: 'P05', name: 'Interaction and interpretation', why: 'Nothing to interpret.' }],
      ran_anyway: ['P05'],
    },
    findings: [
      {
        ...raw.findings[0]!,
        who_gains: 'An agency that prefers not to act.',
        family: 'obligation',
        pattern: 'shall-may-ambiguity',
        pattern_name: 'Shall versus may ambiguity',
        inquiry: {
          q: 'Who is exempt?',
          items: [
            {
              heading: '412 firms are exempt',
              detail: 'The agency counts 412.',
              date: '2026-03-03',
              sources: [
                { url: 'https://news.example.org/a', title: 'Exempt firms', published: '2026-03-03', retrieved_at: '2026-11-18T10:00:00Z' },
                { url: 'https://other.example.org/b', title: '', published: '', retrieved_at: '2026-11-18T10:00:00Z' },
              ],
            },
          ],
          open: ['Whether affiliates count.', 'Firm count: not shown, because no page read in full confirms it.'],
          unverified: true,
          searches: 2,
        },
      },
      raw.findings[1]!,
    ],
  };

  it('carries what the wording lets someone do, the family and the specifics', () => {
    const m = measureFromResult(resultFrom(researched), 'run-2');
    const A2 = analysisIn(m, 'professional');
    const [f1, f2] = A2.findings;
    expect(f1).toMatchObject({ use: 'An agency that prefers not to act.', fam: 'obligation', pat: 'Shall versus may ambiguity' });
    expect(f1!.inq).toEqual({
      q: 'Who is exempt?',
      items: [
        {
          h: '412 firms are exempt',
          d: 'The agency counts 412.',
          s: [
            { l: 'Exempt firms, March 3, 2026', u: 'https://news.example.org/a' },
            { l: 'other.example.org, read November 18, 2026', u: 'https://other.example.org/b' },
          ],
        },
      ],
      open: 'Whether affiliates count. Firm count: not shown, because no page read in full confirms it.',
      unverified: true,
    });
    expect(f2).toMatchObject({ use: '', fam: '', pat: '', inq: null });
    expect(listFindings(A2.findings, () => true, '', 'obligation').map((f) => f.id)).toEqual(['P04/sec1/1']);
  });

  it('says which checks ran, which did not, and what classification judged', () => {
    const A2 = analysisIn(measureFromResult(resultFrom(researched)), 'professional');
    expect(A2.cls.checks).toBe(
      'Ran: Classify, Interaction and interpretation. Not run: Check every claim of absence, because no finding said that no law anywhere supplies something. Classification judged Interaction and interpretation not to apply (Nothing to interpret); it ran anyway, because version 1 runs every step.',
    );
    expect(analysisIn(measureFromResult(resultFrom(raw)), 'professional').cls.checks).toBe('');
  });

  it('keeps an inquiry with nothing shown, so what is open is never dropped', () => {
    expect(inqFrom({ question: 'Q', items: [], open: ['Nothing confirmed.'], unverified: true, searches: 1 })).toEqual({
      q: 'Q',
      items: [],
      open: 'Nothing confirmed.',
      unverified: true,
    });
    expect(inqFrom(null)).toBeNull();
  });

  it('writes dates the way the demo does', () => {
    expect(longDate('2026-03-03')).toBe('March 3, 2026');
    expect(longDate('2026-11-18T10:00:00Z')).toBe('November 18, 2026');
    expect(longDate('spring 2026')).toBe('spring 2026');
    expect(inquirySource({ url: 'https://x.org/p', title: '', published: '', retrievedAt: '' })).toEqual({ l: 'x.org', u: 'https://x.org/p' });
    expect(checksText(null)).toBe('');
  });

describe('stakeholders with positions they have taken (D129)', () => {
  it('shows what a role said, with its source, in place of what it would likely want', () => {
    const raw = {
      state: 'done',
      register: 'plain',
      text: 'SEC. 1. SCOPE.\nThe agency may act.',
      section_spans: [],
      findings: [],
      parts: {
        stakeholders: [
          { id: 'press', role: 'Journalists', g: 'Subject', want: 'Journalists may want the fullest release.', stated: [{ who: 'RCFP', said: 'The Reporters Committee said it backs the bill.', date: '2025-07-01', sources: [{ url: 'https://rcfp.org/x', title: 'RCFP', published: '', retrieved_at: '' }] }] },
          { id: 'ag', role: 'The agency', g: 'Subject', want: 'The agency would likely want room to decide.' },
        ],
      },
    };
    const A2 = analysisIn(measureFromResult(resultFrom(raw), 'run-s'), 'plain');
    expect(A2.stake[0]).toMatchObject({ want: 'The Reporters Committee said it backs the bill.', s: [{ u: 'https://rcfp.org/x' }] });
    expect(A2.stake[1]).toMatchObject({ want: 'The agency would likely want room to decide.', s: [] });
  });
});
});
