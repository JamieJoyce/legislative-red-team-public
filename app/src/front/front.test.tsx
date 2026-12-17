// The front page (D177 to D182): what its one box hands to the analyze screen, the library's
// search, and the figures, which come from the server and are never typed in.

import { act, cleanup, fireEvent, render, screen, within } from '@testing-library/react';
import { afterEach, describe, expect, it, vi } from 'vitest';
import type { AnalysisSource } from '../api/client';
import type { LibraryEntrySummary } from '../api/types';
import { savedForm } from '../account/session';
import { formFor, FrontPage, TEXT_OVER } from './FrontPage';
import { matching } from '../library/search';

afterEach(() => {
  cleanup();
  window.history.replaceState(null, '', '/');
  window.localStorage.clear();
});

function entry(id: string, title: string, citation?: string): LibraryEntrySummary {
  return {
    id,
    title,
    source: 'official',
    entered_at: '2026-12-01T00:00:00Z',
    counts: { critical: 0, significant: 0, minor: 0 },
    findings: 3,
    registers: ['plain'],
    ...(citation ? { citation } : {}),
  };
}

const ENTRIES = [entry('b', 'Epstein Files Transparency Act', 'H.R. 4405'), entry('a', 'GRANITE Act', 'S. 5653')];

function source(over: Partial<AnalysisSource> = {}): AnalysisSource {
  return {
    create: vi.fn(),
    get: vi.fn(),
    subscribe: vi.fn(() => () => undefined),
    library: vi.fn(async () => ENTRIES),
    figures: vi.fn(async () => ({ index_records: 13670, patterns: 533, law_sections: null })),
    ...over,
  };
}

describe('the front page box', () => {
  it('sends a number, link or title to the link-or-number field', () => {
    expect(formFor('  H.R. 4405 ')).toEqual({ bill: 'H.R. 4405', text: '' });
  });
  it('sends anything longer than a title could be to the pasted-text field', () => {
    const long = 'x'.repeat(TEXT_OVER + 1);
    expect(formFor(long)).toEqual({ bill: '', text: long });
  });
  it('opens the analyze screen with what was typed, keeping its defaults', () => {
    render(<FrontPage source={source()} />);
    fireEvent.change(screen.getByLabelText('A bill to analyze'), { target: { value: 'S. 5653' } });
    fireEvent.click(screen.getByRole('button', { name: 'Analyze' }));
    expect(window.location.pathname).toBe('/analyze');
    expect(savedForm()).toMatchObject({ bill: 'S. 5653', text: '', register: 'plain', research: 'deep' });
  });
});

describe('the library on the front page', () => {
  it('keeps the server order, newest first, and searches titles and citations', () => {
    expect(matching(ENTRIES, '').map((e) => e.id)).toEqual(['b', 'a']);
    expect(matching(ENTRIES, 'granite').map((e) => e.id)).toEqual(['a']);
    expect(matching(ENTRIES, 'h.r. 4405').map((e) => e.id)).toEqual(['b']);
  });
  it('links each analysis and narrows as the reader types', async () => {
    render(<FrontPage source={source()} />);
    await act(async () => {});
    const lib = document.getElementById('library')!;
    expect(within(lib).getByRole('link', { name: 'GRANITE Act' }).getAttribute('href')).toBe('/library/a?view=full');
    fireEvent.change(within(lib).getByLabelText('Search the library'), { target: { value: 'epstein' } });
    expect(within(lib).queryByText('GRANITE Act')).toBeNull();
    expect(within(lib).getByText('1 match, newest first')).toBeTruthy();
  });
});

describe('the figures', () => {
  it('shows the counts the server gives and leaves out one it could not count', async () => {
    render(<FrontPage source={source()} />);
    await act(async () => {});
    expect(screen.getByText('13,670')).toBeTruthy();
    expect(screen.getByText('533')).toBeTruthy();
    expect(screen.queryByText('sections of current U.S. federal law')).toBeNull();
  });
  it('shows none when the server cannot say', async () => {
    render(<FrontPage source={source({ figures: vi.fn(async () => Promise.reject(new Error('down'))) })} />);
    await act(async () => {});
    expect(document.querySelector('.stats')).toBeNull();
  });
});
