import { describe, expect, it } from 'vitest';
import type { Lead } from '../live/reducer';
import { pendingCount, type TabsProps } from './AnalysisTabs';

function lead(id: string, status: Lead['status'], absence = ''): Lead {
  return { id, path: '', step: 'P04', order: 0, status, title: 'T ' + id, severity: 'minor', kind: '', harm: '', absence };
}

function props(leads: Lead[] | undefined, leadCount = 99): TabsProps {
  return {
    parts: {} as TabsProps['parts'],
    findings: null,
    leadCount,
    leads,
    register: 'plain',
    amendments: null,
    sectionName: (u) => u,
  };
}

describe('the tab counts while the run goes on (D138)', () => {
  const leads = [
    lead('a', 'open'),
    lead('b', 'held'),
    lead('c', 'set_aside'),
    lead('d', 'merged'),
    lead('e', 'open', 'beyond_this_measure'),
  ];

  it('counts each kind on its own tab, not every lead on both', () => {
    expect(pendingCount(props(leads), false)).toBe('2');
    expect(pendingCount(props(leads), true)).toBe('1');
  });

  it('leaves out what the skeptic set aside and what was merged', () => {
    expect(pendingCount(props([lead('c', 'set_aside'), lead('d', 'merged')]), false)).toBe('0');
  });

  it('counts a lead research is checking, and not one moved to the bigger picture (D139)', () => {
    expect(pendingCount(props([lead('r', 'researching'), lead('m', 'moved')]), false)).toBe('1');
  });

  it('falls back to the total when no leads came with it', () => {
    expect(pendingCount(props(undefined, 7), true)).toBe('7');
  });
});
