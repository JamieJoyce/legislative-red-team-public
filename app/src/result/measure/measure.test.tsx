import { useState } from 'react';
import { act, cleanup, fireEvent, render, screen, within } from '@testing-library/react';
import { afterEach, beforeAll, describe, expect, it } from 'vitest';
import { loadFullFixture } from '../../fixture/full';
import type { View } from '../../router';
import type { Measure } from '../vm';
import { MeasureScreen } from '../ResultScreen';
import { MeasureView } from './MeasureView';

let granite: Measure;

beforeAll(async () => {
  granite = await loadFullFixture('granite-full');
});

afterEach(() => {
  cleanup();
  window.history.replaceState(null, '', '/');
  window.localStorage.clear();
});

function Host({ m, start }: { m: Measure; start: View }) {
  const [view, setView] = useState<View>(start);
  return <MeasureView m={m} view={view} onView={setView} />;
}

const pro = () => fireEvent.click(screen.getByRole('button', { name: 'Professional' }));
const tab = (name: RegExp) => fireEvent.click(screen.getByRole('tab', { name }));

describe('the full analysis', () => {
  it('has no strip of findings across the bill once the analysis is finished (D176)', () => {
    render(<MeasureScreen m={granite} view="full" onView={() => undefined} />);
    expect(document.querySelector('.strip')).toBeNull();
    expect(screen.queryByText(/across the bill/)).toBeNull();
  });

  it('opens a card from its highlight, shows its words, and hides it again', () => {
    render(<Host m={granite} start="full" />);
    const f = granite.registers.plain!.findings.find((x) => x.id === 'R1')!;
    const mark = document.querySelector('mark[data-f="R1"]')!;
    fireEvent.click(mark);
    expect(screen.getByRole('tab', { name: /Problems in the wording/ }).getAttribute('aria-selected')).toBe('true');
    const card = document.getElementById('card-R1')!;
    const head = within(card).getByRole('button', { name: new RegExp('Hide') });
    expect(head.getAttribute('aria-expanded')).toBe('true');
    expect(card.textContent).toContain('“' + f.a[0]!.q + '”');
    expect(mark.className).toContain('sel');
    fireEvent.click(head);
    expect(within(document.getElementById('card-R1')!).getByRole('button', { name: /Show/ }).getAttribute('aria-expanded')).toBe('false');
  });

  it('shows the specifics, the two sides and the sources inside a card', () => {
    render(<Host m={granite} start="full" />);
    pro();
    tab(/In the text/);
    fireEvent.click(within(document.getElementById('card-R1')!).getByRole('button', { name: /Show/ }));
    const card = document.getElementById('card-R1')!;
    expect(card.textContent).toMatch(/Specifics \(\d+\)/);
    expect(card.textContent).toContain('Documented positions');
    expect(card.textContent).toContain('two-sided');
    expect(card.querySelectorAll('.src a').length).toBeGreaterThan(0);
  });

  it('hides minor findings behind a button, and filters by kind in the professional view', () => {
    render(<Host m={granite} start="full" />);
    tab(/Problems in the wording/);
    const btn = screen.getByRole('button', { name: /Show \d+ minor issues/ });
    const before = document.querySelectorAll('.card').length;
    fireEvent.click(btn);
    expect(document.querySelectorAll('.card').length).toBeGreaterThan(before);
    pro();
    tab(/In the text/);
    fireEvent.change(screen.getByLabelText('Filter by kind'), { target: { value: 'tradeoff' } });
    const ids = Array.from(document.querySelectorAll('.card')).map((c) => c.id);
    expect(ids).toEqual(['card-R7']);
  });

  it('marks the cue phrases in the text only when asked', () => {
    render(<Host m={granite} start="full" />);
    tab(/Problems in the wording/);
    expect(document.querySelectorAll('mark.cand').length).toBe(0);
    expect(screen.getByText('Worth a look')).toBeTruthy();
    fireEvent.click(screen.getByRole('button', { name: 'Show them in the text' }));
    expect(document.querySelectorAll('mark.cand').length).toBeGreaterThan(0);
  });

  it('lists what is missing and what is outside the text', () => {
    render(<Host m={granite} start="full" />);
    tab(/What's missing/);
    expect(screen.getByText('What the bill leaves out')).toBeTruthy();
    expect(document.getElementById('card-R15')).toBeTruthy();
    expect(document.getElementById('card-R3')).toBeTruthy();
  });

  it('shows the promise audit, the bigger picture map and the conflict note', () => {
    render(<Host m={granite} start="full" />);
    expect(screen.getByText('Does it do what it says?')).toBeTruthy();
    tab(/Bigger picture/);
    expect(document.querySelector('.tbl .reach')).toBeTruthy();
    tab(/Conflicts of interest/);
    expect(screen.getByText(granite.registers.plain!.conf_note)).toBeTruthy();
  });
});

describe('amendments, in the professional view', () => {
  it('includes an amendment, writes the new bill, and marks up the text', () => {
    render(<Host m={granite} start="full" />);
    pro();
    tab(/Amendments/);
    const am = granite.registers.professional!.findings.find((f) => f.id === 'R1')!.am[0]!;
    const group = document.getElementById('amg-R1')!;
    fireEvent.click(within(group).getByRole('button', { name: 'Include' }));
    expect(screen.getByRole('tab', { name: /Amendments/ }).textContent).toContain('1');
    expect(document.querySelector('pre.out')!.textContent).toContain(am.ops[0]!.w.slice(0, 20));
    fireEvent.click(screen.getByRole('button', { name: 'Rewrite of this text' }));
    fireEvent.click(screen.getByRole('button', { name: 'Show the marked-up text' }));
    expect(document.querySelectorAll('ins, .blk.new').length).toBeGreaterThan(0);
    expect(screen.getByRole('button', { name: 'Re-test with these changes' }).hasAttribute('disabled')).toBe(true);
    // The choice is kept in this browser.
    expect(window.localStorage.getItem('lrt-app.acc')).toContain(am.id);
  });

  it('is not offered in plain language', () => {
    render(<Host m={granite} start="full" />);
    expect(screen.queryByRole('tab', { name: /Amendments/ })).toBeNull();
  });
});

describe('step by step', () => {
  it('starts with the measure, steps to each finding, and ends with the promise audit', () => {
    render(<Host m={granite} start="step" />);
    expect(screen.getByText(/We found \d+ issues:/)).toBeTruthy();
    fireEvent.click(screen.getByRole('button', { name: 'Show the first issue' }));
    expect(screen.getByText(/^Issue 1 of \d+$/)).toBeTruthy();
    expect(document.querySelectorAll('mark.wm.cur, .ghost.on').length).toBeGreaterThan(0);
    act(() => {
      window.dispatchEvent(new KeyboardEvent('keydown', { key: 'ArrowRight' }));
    });
    expect(screen.getByText(/^Issue 2 of \d+$/)).toBeTruthy();
    const dots = screen.getByRole('navigation', { name: 'Steps' }).querySelectorAll('button');
    fireEvent.click(dots[dots.length - 1]!);
    expect(screen.getByText('That is every issue we found')).toBeTruthy();
    fireEvent.click(screen.getByRole('button', { name: 'Open the full analysis' }));
    expect(screen.getByRole('tablist', { name: 'Parts of the analysis' })).toBeTruthy();
  });

  it('opens a finding in the full analysis from Show more', () => {
    render(<Host m={granite} start="step" />);
    fireEvent.click(screen.getByRole('button', { name: 'Show the first issue' }));
    fireEvent.click(screen.getByRole('button', { name: 'Show more' }));
    fireEvent.click(screen.getByRole('button', { name: 'See everything about this issue' }));
    expect(document.querySelector('.card .head[aria-expanded="true"]')).toBeTruthy();
  });
});

describe('the one-page summary and the reading level', () => {
  it('lists the biggest problems and goes to one in the bill', () => {
    render(<Host m={granite} start="summary" />);
    expect(screen.getByText('The biggest problems')).toBeTruthy();
    fireEvent.click(screen.getAllByRole('button', { name: /See it in the bill/ })[0]!);
    expect(screen.getByText(/^Issue \d+ of \d+$/)).toBeTruthy();
  });

  it('switches between plain language and professional words', () => {
    render(<Host m={granite} start="full" />);
    expect(screen.getByRole('tab', { name: /Summary/ })).toBeTruthy();
    pro();
    expect(screen.getByRole('tab', { name: /Overview/ })).toBeTruthy();
    expect(screen.getByText('Promise audit')).toBeTruthy();
    expect(screen.getByText('Three levels of purpose')).toBeTruthy();
  });
});
