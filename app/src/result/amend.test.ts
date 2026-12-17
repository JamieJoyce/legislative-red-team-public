import { describe, expect, it } from 'vitest';
import { ApiError } from '../api/client';
import {
  amendmentFrom,
  amendProblem,
  amendReplyFrom,
  changedSpan,
  fixProblem,
  instructionWords,
  MAX_FIX,
  opsFromChanges,
  sourceWords,
  unitWords,
  withAsked,
  type DraftedAmendment,
} from './amend';
import { analysisFrom, type Block } from './vm';
import { billText, hardText, type Accepted } from './vmText';

const TEXT = 'SEC. 2. RULES.\n(a) In general.--The Secretary may issue rules within 1 year.';

function blocks(): Block[] {
  const lines = TEXT.split('\n');
  let at = 0;
  return lines.map((text, index) => {
    const b: Block = { index, start: at, end: at + text.length, text, indent: 0, heading: index === 0, section: 'sec2' };
    at += text.length + 1;
    return b;
  });
}

const DRAFTED = {
  state: 'drafted',
  finding_id: 'P04/sec2/a/1',
  register: 'professional',
  source: 'source_fix',
  basis: { id: 'B1', tier: 'source_fix', kind: 'pattern_fix', from: 'permissive-may', fix: 'Use shall for a duty.' },
  passed_over: [],
  not_offered: [{ from: 'x', fix: 'old fix', why: 'its source carries a currency flag' }],
  text: 'Section 2(a) is amended by striking "may" and inserting "shall".',
  instructions: [{ op: 'strike_and_insert', target: 'sec2/a', text: 'may', insert: 'shall', model_classified: true }],
  results: [{ status: 'applied' }],
  confidence: 'high',
  changes: [
    {
      op: 'strike_and_insert',
      target: 'sec2/a',
      before: '(a) In general.--The Secretary may issue rules within 1 year.',
      after: '(a) In general.--The Secretary shall issue rules within 1 year.',
    },
  ],
  style: { problems: [], advisory: ['A long sentence.'] },
};

function drafted(over: Record<string, unknown> = {}): DraftedAmendment {
  const d = amendReplyFrom({ ...DRAFTED, ...over }, 'P04/sec2/a/1', 7);
  if (d.state !== 'drafted') throw new Error('not drafted');
  return d;
}

describe('reading the reply', () => {
  it('reads a drafted amendment: its text, its source, its basis and its instructions', () => {
    const d = drafted();
    expect(d.text).toBe(DRAFTED.text);
    expect(d.source).toBe('source_fix');
    expect(d.basis.from).toBe('permissive-may');
    expect(d.instructions).toEqual([{ op: 'strike_and_insert', target: 'sec2/a', text: 'may', insert: 'shall' }]);
    expect(d.changes).toHaveLength(1);
    expect(d.notOffered[0]!.why).toMatch(/currency flag/);
    expect(d.style.advisory).toEqual(['A long sentence.']);
    expect(d.at).toBe(7);
  });

  it('reads a held one with its reasons, and anything else as held with a reason', () => {
    const h = amendReplyFrom({ state: 'held', finding_id: 'F1', register: 'plain', reasons: ['gate 5 (applies cleanly): no_match'] }, 'F1');
    expect(h).toMatchObject({ state: 'held', reasons: ['gate 5 (applies cleanly): no_match'], source: '' });
    expect(amendReplyFrom(null, 'F1')).toMatchObject({ state: 'held', findingId: 'F1', reasons: [expect.stringMatching(/no reason/)] });
    // A drafted reply with no text is never shown as drafted.
    expect(amendReplyFrom({ ...DRAFTED, text: '  ' }, 'F1').state).toBe('held');
  });
});

describe('the messages for a refusal', () => {
  const e = (status: number, body: unknown) => new ApiError(status, 'server words', body);
  it('says what each status means', () => {
    expect(amendProblem(e(404, { reason: 'no_finding' }))).toMatch(/no such finding/);
    expect(amendProblem(e(404, { error: 'no such analysis' }))).toMatch(/no longer on the server/);
    expect(amendProblem(e(409, { reason: 'withheld' }))).toMatch(/held back by the checks/);
    expect(amendProblem(e(409, { state: 'running' }))).toMatch(/still running/);
    expect(amendProblem(e(409, { state: 'failed' }))).toMatch(/this one failed/);
    expect(amendProblem(e(413, {}))).toMatch(/longer than 2,000 characters/);
    expect(amendProblem(e(503, {}))).toMatch(/no access to the model/);
    expect(amendProblem(e(0, null))).toBe('server words');
    expect(amendProblem(new Error('boom'))).toBe('boom');
  });

  it('refuses a fix over 2,000 characters before sending it', () => {
    expect(fixProblem('x'.repeat(MAX_FIX))).toBeNull();
    expect(fixProblem('  ' + 'x'.repeat(MAX_FIX) + '  ')).toBeNull();
    expect(fixProblem('x'.repeat(MAX_FIX + 1))).toMatch(/2,000/);
  });
});

describe('the words for an amendment', () => {
  it('says where the fix came from', () => {
    expect(sourceWords(drafted())).toBe("From the source's own fix (permissive-may).");
    expect(sourceWords({ source: 'reader_fix', basis: { id: 'B2', tier: 'reader_fix', kind: 'reader_fix', from: 'reader', fix: 'mine' } })).toBe(
      'From your fix.',
    );
    expect(
      sourceWords({ source: 'reader_fix', basis: { id: 'B2', tier: 'reader_fix', kind: 'index_reader_fix', from: 'P04', fix: 'x' } }),
    ).toMatch(/knowledge index's reader \(P04\)/);
    expect(sourceWords({ source: 'generated', basis: { id: 'generated', tier: '', kind: '', from: '', fix: '' } })).toMatch(
      /Written by the tool/,
    );
  });

  it('writes each instruction as an amendment is written', () => {
    const sections = [{ path: 'sec2', label: 'SEC. 2.', heading: 'RULES.', char_start: 0, char_end: 10 }] as never;
    expect(unitWords('sec2/a', [])).toBe('Section 2(a)');
    expect(unitWords('preamble', [])).toBe('preamble');
    expect(instructionWords({ op: 'strike', target: 'sec2', text: 'may' }, sections)).toBe('In Section 2, strike “may”.');
    expect(instructionWords({ op: 'strike_and_insert', target: 'sec2/a', text: 'may', insert: 'shall' })).toBe(
      'In Section 2(a), strike “may” and insert “shall”.',
    );
    expect(instructionWords({ op: 'insert_after_text', target: 'sec2/a', text: 'rules', insert: ' by rule' })).toMatch(/insert “ by rule” after “rules”/);
    expect(instructionWords({ op: 'add_at_end', target: 'sec2', insert: '(c) More.' })).toBe('At the end of Section 2, add “(c) More.”.');
    expect(instructionWords({ op: 'repeal', target: 'sec2' })).toBe('Repeal Section 2.');
    expect(instructionWords({ op: 'redesignate', target: 'sec2', relabel: { '3': '4' } })).toBe('In Section 2, redesignate 3 as 4.');
  });
});

describe('the change as an edit', () => {
  it('cuts a change to the whole words that differ', () => {
    expect(changedSpan('The Secretary may issue rules.', 'The Secretary shall issue rules.')).toMatchObject({ q: 'may', w: 'shall' });
    expect(changedSpan('may', 'must')).toMatchObject({ q: 'may', w: 'must' });
    expect(changedSpan('same', 'same')).toBeNull();
  });

  it('anchors a pure insertion on the word before it, or after it at the start', () => {
    expect(changedSpan('shall issue', 'shall not issue')).toMatchObject({ q: 'shall ', w: 'shall not ' });
    expect(changedSpan('issue rules', 'Each year, issue rules')).toMatchObject({ q: 'issue', w: 'Each year, issue' });
  });

  it('places a change in the paragraph that has its words, and leaves out one it cannot find', () => {
    const d = drafted();
    const ops = opsFromChanges(d.changes, blocks());
    expect(ops).toEqual([expect.objectContaining({ t: 'replace', q: 'may', w: 'shall' })]);
    expect(opsFromChanges([{ op: 'strike', target: 'x', before: 'nothing like it', after: 'nothing' }], blocks())).toEqual([]);
  });

  it('joins its finding, so the new bill and the rewrite carry it once included', () => {
    const B = blocks();
    const base = analysisFrom({
      id: 'a',
      short: 'Rules Act',
      cls: { force: 'binding' },
      findings: [{ id: 'P04/sec2/a/1', title: 'May is not a duty', kind: 'defect', sev: 'critical' }],
    });
    const d = drafted();
    expect(withAsked(base, {}, B)).toBe(base);
    const A = withAsked(base, { 'P04/sec2/a/1': [d] }, B);
    const am = A.findings[0]!.am[0]!;
    expect(am).toMatchObject({ id: 'asked:P04/sec2/a/1:7', label: 'Asked for: May is not a duty', instr: d.text });
    expect(am.cost).toMatch(/source's own fix/);
    const acc: Accepted = { [am.id]: true };
    expect(hardText(B, A, acc)).toContain('The Secretary shall issue rules');
    expect(billText(B, A, acc)).toContain('SEC. 2. MAY IS NOT A DUTY.\n' + d.text);
    expect(amendmentFrom(d, { id: 'F', title: '' }, B).label).toBe('Asked for: amendment');
  });
});
