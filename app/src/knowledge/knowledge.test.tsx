// The Knowledge base (D180, D185 to D188): its tabs and addresses, the pattern search, and that it
// shows what the server sends, inside the front page's top bar and footer.

import { act, cleanup, fireEvent, render, screen } from '@testing-library/react';
import { afterEach, describe, expect, it, vi } from 'vitest';
import type { AnalysisSource } from '../api/client';
import { matchRoute } from '../router';
import { checkTitle, filterPatterns, KnowledgePage, stagesOf, TABS, tabFrom } from './KnowledgePage';
import { SAMPLE } from './sample';

afterEach(() => {
  cleanup();
  window.history.replaceState(null, '', '/');
});

function source(over: Partial<AnalysisSource> = {}): AnalysisSource {
  return { create: vi.fn(), get: vi.fn(), subscribe: vi.fn(() => () => undefined), knowledge: vi.fn(async () => SAMPLE), ...over };
}

describe('the Knowledge base addresses', () => {
  it('has one address per tab, and /knowledge opens the patterns', () => {
    expect(matchRoute('/knowledge')).toEqual({ name: 'knowledge' });
    expect(matchRoute('/knowledge/method')).toEqual({ name: 'knowledge', tab: 'method' });
    expect(tabFrom(undefined)).toBe('patterns');
    expect(tabFrom('nothing')).toBe('patterns');
    for (const [t] of TABS) expect(tabFrom(t)).toBe(t);
  });

  it('has no two-sided tab (D185)', () => {
    expect(TABS.map((t) => t[0])).not.toContain('two');
    expect(TABS).toHaveLength(9);
  });
});

describe('the pattern search', () => {
  it('matches the name, the plain words and the headings, and filters by detection', () => {
    expect(filterPatterns(SAMPLE.patterns, 'SHALL', '').map((p) => p.id)).toEqual(['shall-may']);
    expect(filterPatterns(SAMPLE.patterns, 'sunset plainly', '').map((p) => p.id)).toEqual(['sunset']);
    expect(filterPatterns(SAMPLE.patterns, '', 'absence').map((p) => p.id)).toEqual(['sunset']);
    expect(filterPatterns(SAMPLE.patterns, '', '')).toHaveLength(3);
  });
});

describe('the Knowledge base page', () => {
  it('shows every pattern the server sends, counted in its tab, with no vetting label', async () => {
    render(<KnowledgePage source={source()} tab="patterns" />);
    await act(async () => {});
    expect(screen.getByRole('link', { name: 'Weakness patterns (3)' })?.getAttribute('aria-current')).toBe('page');
    expect(screen.getByText('Shall versus may ambiguity')).toBeTruthy();
    expect(screen.getByText('AI subject pack')).toBeTruthy();
    expect(screen.getByText('3 shown')).toBeTruthy();
    expect(screen.queryByText(/proposed/i)).toBeNull();
    expect(screen.queryByText(/two-sided/i)).toBeNull();
    expect(screen.getAllByText('Drawn from 2 records in the knowledge index')).toHaveLength(2);
  });

  it('narrows the patterns as the reader searches', async () => {
    render(<KnowledgePage source={source()} tab="patterns" />);
    await act(async () => {});
    fireEvent.change(screen.getByRole('searchbox', { name: 'Search patterns' }), { target: { value: 'sunset' } });
    expect(screen.getByText('1 shown')).toBeTruthy();
    expect(screen.queryByText('Shall versus may ambiguity')).toBeNull();
  });

  it("shows the tool's steps and checks under Method", async () => {
    render(<KnowledgePage source={source()} tab="method" />);
    await act(async () => {});
    expect(screen.getByText('Classify')).toBeTruthy();
    expect(screen.getByText('Decides what kind of measure this is.')).toBeTruthy();
    expect(screen.getByText('Every claim carries a source.')).toBeTruthy();
    expect(screen.getByText('Would a reader understand it?')).toBeTruthy();
  });

  it('lays the steps out in stages, with a menu for the three parts (D208)', async () => {
    const { container } = render(<KnowledgePage source={source()} tab="method" />);
    await act(async () => {});
    const menu = screen.getByRole('navigation', { name: 'Method sections' });
    expect([...menu.querySelectorAll('a')].map((a) => a.getAttribute('href'))).toEqual([
      '#method-steps',
      '#method-checks',
      '#method-writing',
    ]);
    const stages = [...container.querySelectorAll('.mstage h3')].map((h) => h.textContent);
    expect(stages).toEqual(['Understand the measure', 'Explain it']);
    expect(screen.getByText(/2 steps in 2 stages/)).toBeTruthy();
    expect(screen.getByText('Quotes are real')).toBeTruthy();
    // A check's text can name another by number, so the numbers show (D208 review).
    expect([...container.querySelectorAll('.mcheck .mnum')].map((n) => n.textContent)).toEqual(['Check 1', 'Check 2']);
    expect(container.querySelector('.mex del')).toBeTruthy();
  });

  it('puts every pipeline step in a stage, and keeps a step no stage names', () => {
    const ids = ['P01', 'P02', 'P03', 'P04', 'P05', 'P06', 'PC', 'PW', 'PR', 'P07', 'P08', 'PK', 'P09', 'P10', 'PL', 'P11'];
    const steps = ids.map((id) => ({ id, name: id, does: id }));
    const grouped = stagesOf(steps);
    expect(grouped.map((g) => g.name)).toEqual([
      'Understand the measure',
      'Look for weak spots',
      'Test every finding',
      'Check against the law',
      'Explain it',
    ]);
    expect(grouped.flatMap((g) => g.steps.map((x) => x.id)).sort()).toEqual([...ids].sort());
    const withNew = stagesOf([...steps, { id: 'PX', name: 'New step', does: 'Something new.' }]);
    expect(withNew[withNew.length - 1]).toMatchObject({ name: 'Other steps', steps: [{ id: 'PX' }] });
  });

  it('gives a short title to each of the nine checks the server sends', () => {
    for (const c of [
      "Every quoted passage appears in the measure's text.",
      'A separate checker, not the one that wrote the claim, confirms the passage.',
      'Every claim that the law requires, forbids or supplies nothing has been searched for.',
    ])
      expect(checkTitle(c)).not.toBeNull();
    expect(checkTitle('A brand new check.')).toBeNull();
  });

  it('shows the conflicts guide with the sentence about a tie with no source (D187)', async () => {
    render(<KnowledgePage source={source()} tab="coi" />);
    await act(async () => {});
    expect(screen.getByText(/A tie with no source is still reported/)).toBeTruthy();
    expect(screen.getByRole('link', { name: 'A news report' })?.getAttribute('href')).toBe('https://example.com');
  });

  it('lists the sources by kind, with their record counts', async () => {
    render(<KnowledgePage source={source()} tab="sources" />);
    await act(async () => {});
    expect(screen.getByText(/2 publications, 52 records/)).toBeTruthy();
    expect(screen.getByRole('link', { name: 'House Drafting Manual' })?.getAttribute('href')).toBe('https://example.gov/m');
  });

  it('switches tabs without asking the server again', async () => {
    const s = source();
    render(<KnowledgePage source={s} tab="patterns" />);
    await act(async () => {});
    fireEvent.click(screen.getByRole('link', { name: 'Glossary' }));
    expect(window.location.pathname).toBe('/knowledge/glossary');
    expect(s.knowledge).toHaveBeenCalledTimes(1);
  });

  it('has the front page top bar and footer, with the Knowledge base marked', async () => {
    render(<KnowledgePage source={source()} tab="patterns" />);
    await act(async () => {});
    const nav = screen.getByRole('navigation', { name: 'Pages' });
    expect(nav.querySelector('a[href="/knowledge"]')?.getAttribute('aria-current')).toBe('page');
    expect(screen.getByRole('link', { name: 'Instagram' })).toBeTruthy();
  });

  it('says so plainly when the material cannot be loaded', async () => {
    render(<KnowledgePage source={source({ knowledge: vi.fn(async () => Promise.reject(new Error('down'))) })} tab="patterns" />);
    await act(async () => {});
    expect(screen.getByText(/could not be loaded/)).toBeTruthy();
  });
});
