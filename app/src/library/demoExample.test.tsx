// The demo's examples in the library (D183): one opens in the tool's own result screen from the
// demo's files, unchanged, and says that it is the demo's.

import { act, cleanup, render, screen } from '@testing-library/react';
import { afterEach, describe, expect, it, vi } from 'vitest';
import analysis from '../../../demo/analysis/granite.json?raw';
import text from '../../../demo/texts/granite.json?raw';
import pro from '../../../demo/style/granite.pro.json?raw';
import plain from '../../../demo/style/granite.plain.json?raw';
import type { AnalysisSource } from '../api/client';
import type { LibraryEntry } from '../api/types';
import { DEMO_WORDS, LibraryEntryPage, LibraryPage } from './LibraryPage';

afterEach(cleanup);

const ENTRY: LibraryEntry = {
  id: 'demo-granite',
  title: 'GRANITE Act',
  source: 'demo',
  entered_at: null,
  counts: { critical: 0, significant: 12, minor: 13 },
  findings: 25,
  registers: ['plain', 'professional'],
  citation: 'H.R. 10174, 119th Congress',
  state: 'done',
  demo: {
    analysis: JSON.parse(analysis) as unknown,
    text: JSON.parse(text) as unknown,
    pro: JSON.parse(pro) as Record<string, string>,
    plain: JSON.parse(plain) as Record<string, string>,
    cues: [],
  },
};

function source(): AnalysisSource {
  return {
    create: vi.fn(),
    get: vi.fn(),
    subscribe: vi.fn(() => () => undefined),
    library: vi.fn(async () => [ENTRY]),
    libraryEntry: vi.fn(async () => ENTRY),
  };
}

describe('a demo example in the library', () => {
  it('is listed as the demo\'s, with what that means said on the page (D206)', async () => {
    render(<LibraryPage source={source()} />);
    await act(async () => {});
    expect(screen.getByRole('link', { name: 'GRANITE Act' })).toBeTruthy();
    expect(screen.getByText('From the demo', { selector: '.lib-tag' })).toBeTruthy();
    expect(document.querySelector('.lib-foot')?.textContent).toContain(
      "were analyzed with the demo's earlier method, not a run of this tool",
    );
  });
  it('opens in the result screen and says it is the demo\'s', async () => {
    render(<LibraryEntryPage id="demo-granite" source={source()} search="?view=full" />);
    await act(async () => {});
    expect(screen.getByText(new RegExp(DEMO_WORDS))).toBeTruthy();
    expect(screen.getAllByText('GRANITE Act').length).toBeGreaterThan(0);
    expect(screen.queryByText('Opening the analysis.')).toBeNull();
  });
});
