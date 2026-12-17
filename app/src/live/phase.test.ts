import { describe, expect, it } from 'vitest';
import type { StreamEvent } from '../api/types';
import { phaseOf, sectionLabel, sourceLine } from './phase';
import { replay } from './reducer';

const ev = (type: string, data: Record<string, unknown>, seq: number): StreamEvent => ({
  type,
  data: { ...data, seq, t: seq },
});
const intake = ev('intake', { text: 'x', sections: [{ path: 'sec1', heading: 'SHORT TITLE.', char_start: 0, char_end: 1 }] }, 1);

describe('phaseOf', () => {
  it('says the analysis is starting before anything arrives', () => {
    expect(phaseOf(replay([])).words).toBe('Starting the analysis');
  });

  it('says it got the official text when a fetched bill has not reached intake yet', () => {
    const s = replay([ev('source', { citation: 'S. 5653', version_name: 'Introduced in Senate', source: 'govinfo' }, 1)]);
    expect(phaseOf(s)).toEqual({
      key: 'fetching',
      words: 'Got the official text',
      detail: 'S. 5653, Introduced in Senate, from GovInfo',
      motion: 'none',
    });
    const after = replay([ev('source', { citation: 'S. 5653' }, 1), { ...intake, data: { ...(intake.data as object), seq: 2 } }]);
    expect(phaseOf(after).key).toBe('starting');
  });

  it('says it is classifying while P01 runs', () => {
    const s = replay([intake, ev('step_started', { step: 'P01', name: 'Classify', units: 1 }, 2)]);
    expect(phaseOf(s).key).toBe('classifying');
  });

  it('counts sections during section review and names the one being read', () => {
    const s = replay([
      intake,
      // Section by section, as on a long measure (D136): more than one unit.
      ev('step_started', { step: 'P04', name: 'Section review', units: 2 }, 2),
      ev('unit_started', { step: 'P04', unit: 'sec1' }, 3),
    ]);
    const p = phaseOf(s);
    expect(p.key).toBe('reading');
    expect(p.words).toBe('Reviewing section by section: 0 of 2 done');
    expect(p.detail).toBe('Now: Section 1, Short title');
    expect(p.motion).toBe('none');
  });

  it('says it is reading the whole bill when close reading is one call (D136)', () => {
    const s = replay([intake, ev('step_started', { step: 'P04', name: 'Close reading', units: 1 }, 2), ev('unit_started', { step: 'P04', unit: '' }, 3)]);
    expect(phaseOf(s).words).toBe('Reading the whole bill, closely and as a whole');
    expect(s.sectionStatus.sec1).toBe('reading');
  });

  it('sweeps while the skeptic runs and shimmers while writing', () => {
    const skeptic = replay([intake, ev('step_started', { step: 'P07', name: 'Skeptic review', units: 1 }, 2)]);
    expect(phaseOf(skeptic).motion).toBe('sweep');
    const writing = replay([intake, ev('step_started', { step: 'P11', name: 'Writing', units: 1 }, 2)]);
    expect(phaseOf(writing).motion).toBe('shimmer');
    expect(phaseOf(writing, 'plain').words).toBe('Writing the findings in plain language');
    expect(phaseOf(writing, 'professional').words).toBe('Writing the findings for a professional reader');
  });

  it('shows research progress, with motion, while the findings are researched and checked (D131)', () => {
    const s = replay([
      intake,
      ev('step_started', { step: 'P08', name: 'Specific inquiry', units: 5 }, 2),
      ev('unit_started', { step: 'P08', unit: 'facts-01' }, 3),
      ev('unit_finished', { step: 'P08', unit: 'facts-01', status: 'complete' }, 4),
      ev('step_started', { step: 'PL', name: 'Statements of law', units: 4 }, 5),
    ]);
    const p = phaseOf(s);
    expect(p.key).toBe('mapping');
    expect(p.words).toBe('Researching the findings and checking them against the law');
    expect(p.detail).toBe('Researching 1 of 5 · Checking statements of law 0 of 4');
    expect(p.motion).toBe('search');
  });

  it('says it is looking up office holders when only the conflicts step is still running', () => {
    const alone = replay([intake, ev('step_started', { step: 'PC', name: 'Conflicts of interest', units: 1 }, 2)]);
    expect(phaseOf(alone).key).toBe('conflicts');
    expect(phaseOf(alone).words).toBe('Looking up who holds each office and their documented ties');
    const beside = replay([
      intake,
      ev('step_started', { step: 'PC', name: 'Conflicts of interest', units: 1 }, 2),
      ev('step_started', { step: 'P07', name: 'Skeptic review', units: 1 }, 3),
    ]);
    expect(phaseOf(beside).key).toBe('skeptic');
  });

    it('names the phases after the pipeline, and an unknown one by its own name', () => {
    expect(phaseOf(replay([intake, ev('phase', { phase: 'checks' }, 2)])).words).toBe('Running the final checks');
    expect(phaseOf(replay([intake, ev('phase', { phase: 'storing' }, 2)])).words).toBe('Finishing: storing');
  });

  it('ends complete, or stopped with the error', () => {
    expect(phaseOf(replay([intake, ev('done', { cleared: [], set_aside: [] }, 2)])).key).toBe('done');
    const f = phaseOf(replay([intake, ev('failed', { error: 'boom' }, 2)]));
    expect(f.key).toBe('failed');
    expect(f.detail).toBe('boom');
  });
});

describe('sourceLine', () => {
  it('names the measure, its version and where it came from', () => {
    expect(sourceLine({ citation: 'H.R. 1', version: 'eh', source: 'congress.gov' })).toBe('H.R. 1, version EH, from Congress.gov');
    expect(sourceLine({ source: 'govinfo' })).toBe('from GovInfo');
    expect(sourceLine({ citation: 'S. 1' })).toBe('S. 1');
  });
});

describe('sectionLabel', () => {
  it('writes section paths in plain words', () => {
    expect(sectionLabel({ path: 'preamble', heading: '', char_start: 0, char_end: 1 })).toBe('The opening');
    expect(sectionLabel({ path: 'sec2/a', heading: 'In General', char_start: 0, char_end: 1 })).toBe(
      'Section 2(a), In General',
    );
    expect(sectionLabel({ path: 'sec2/b/1', heading: '', char_start: 0, char_end: 1 })).toBe('Section 2(b)(1)');
    expect(sectionLabel(undefined)).toBe('');
  });
});
