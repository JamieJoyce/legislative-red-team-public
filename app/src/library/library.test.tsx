// The second register and the example library in the app (D105, docs/spec-live-analysis.md
// section 10): the consent control, the note while the second register is written, the switch
// once both exist, the library page and an entry opened straight to its result.

import { act, cleanup, fireEvent, render, screen, waitFor, within } from '@testing-library/react';
import { afterEach, describe, expect, it, vi } from 'vitest';
import type { AnalysisSource } from '../api/client';
import { httpSource } from '../api/client';
import type { LibraryEntry, LibraryState, RawResult, RunReply } from '../api/types';
import { RunPage } from '../App';
import { resultFrom } from '../result/model';
import { measureFromResult } from '../result/vm';
import { matchRoute } from '../router';
import { comingRegister, LibraryConsent, libraryWords, RegisterNote } from './LibraryConsent';
import { kindOf, LibraryEntryPage, LibraryPage } from './LibraryPage';

afterEach(() => {
  cleanup();
  window.history.replaceState(null, '', '/');
  try {
    window.sessionStorage.clear();
  } catch {
    // nothing to clear
  }
});

const TEXT = 'A BILL\nSEC. 1. SHORT TITLE.\nThis Act may be cited as the Test Act.';
const SPANS = [
  { path: 'preamble', heading: '', char_start: 0, char_end: 6 },
  { path: 'sec1', heading: 'SHORT TITLE.', char_start: 7, char_end: TEXT.length },
];

function result(both: boolean): RawResult {
  return {
    register: 'plain',
    text: TEXT,
    section_spans: SPANS,
    registers: both ? ['plain', 'professional'] : undefined,
    findings: [
      {
        claim_id: 'P04/sec1/1',
        title: 'The short title names no one',
        text: 'Plain words about it.',
        texts: both ? { plain: 'Plain words about it.', professional: 'Counsel words about it.' } : undefined,
        severity: 'critical',
        unit: 'sec1',
        quotes: [{ section_id: 'sec1', quoted_text: 'Test Act' }],
      },
    ],
    parts: { classification: { short: 'Test Act' } },
  };
}

const PRIVATE: LibraryState = { state: 'private', source: 'upload', consent: false };

function source(over: Partial<AnalysisSource> = {}): AnalysisSource {
  return {
    create: vi.fn(),
    get: vi.fn(),
    subscribe: vi.fn(() => () => undefined),
    consent: vi.fn(async (_id: string, consent: boolean) => ({
      library: consent
        ? ({ state: 'waiting', source: 'upload', consent: true } as LibraryState)
        : PRIVATE,
    })),
    ...over,
  };
}

describe('the result in both registers', () => {
  it('counts a second register only when the result names it and every finding has it', () => {
    expect(resultFrom(result(false)).registers).toEqual(['plain']);
    expect(resultFrom(result(true)).registers).toEqual(['plain', 'professional']);
    const partial = result(true);
    partial.findings![0]!.texts = { plain: 'x' };
    expect(resultFrom(partial).registers).toEqual(['plain']);
  });

  it('builds an analysis in each register, differing only in the findings words', () => {
    const m = measureFromResult(resultFrom(result(true)), 'r');
    expect(m.registers.plain?.findings[0]?.plain).toBe('Plain words about it.');
    expect(m.registers.professional?.findings[0]?.plain).toBe('Counsel words about it.');
    expect(m.registers.professional?.short).toBe(m.registers.plain?.short);
    expect(Object.keys(measureFromResult(resultFrom(result(false)), 'r').registers)).toEqual(['plain']);
  });
});

describe('what the reader is told', () => {
  it('says where the analysis stands with the library', () => {
    expect(libraryWords(PRIVATE, 'professional')).toMatch(/private/);
    expect(libraryWords({ state: 'waiting', source: 'upload', consent: true }, 'professional')).toMatch(
      /once the professional version is written/,
    );
    expect(libraryWords({ state: 'waiting', source: 'official', consent: false }, null)).toMatch(/official text is public/);
    expect(libraryWords({ state: 'entered', source: 'upload', consent: true }, null)).toMatch(/is in the public example library/);
    expect(libraryWords({ state: 'blocked', source: 'official', consent: false }, null)).toMatch(/could not be written/);
  });

  it('says the other register is coming, or could not be written, and nothing once it is there', () => {
    const { rerender, container } = render(<RegisterNote states={{ plain: 'ready', professional: 'coming' }} chosen="plain" />);
    expect(container.textContent).toMatch(/professional version is being written in the background/);
    rerender(<RegisterNote states={{ plain: 'failed', professional: 'ready' }} chosen="professional" />);
    expect(container.textContent).toMatch(/plain version could not be written/);
    rerender(<RegisterNote states={{ plain: 'ready', professional: 'ready' }} chosen="plain" />);
    expect(container.textContent).toBe('');
    expect(comingRegister({ plain: 'ready', professional: 'coming' })).toBe('professional');
    expect(comingRegister({ plain: 'ready', professional: 'ready' })).toBeNull();
  });
});

describe('the consent control', () => {
  it('offers a private upload to the library and sends the consent', async () => {
    const src = source();
    const onChange = vi.fn();
    render(<LibraryConsent id="r1" source={src} library={PRIVATE} other="professional" onChange={onChange} />);
    await act(async () => {
      fireEvent.click(screen.getByRole('button', { name: 'Add it to the public example library' }));
    });
    expect(src.consent).toHaveBeenCalledWith('r1', true);
    expect(onChange).toHaveBeenCalledWith({ state: 'waiting', source: 'upload', consent: true });
  });

  it('lets consent be taken back until the analysis has entered', async () => {
    const src = source();
    render(
      <LibraryConsent
        id="r1"
        source={src}
        library={{ state: 'waiting', source: 'upload', consent: true }}
        other="plain"
        onChange={vi.fn()}
      />,
    );
    await act(async () => {
      fireEvent.click(screen.getByRole('button', { name: 'Keep it private instead' }));
    });
    expect(src.consent).toHaveBeenCalledWith('r1', false);
  });

  it('asks nothing of an entry or of an official text, and links an entry', () => {
    const { container, rerender } = render(
      <LibraryConsent
        id="r1"
        source={source()}
        library={{ state: 'entered', source: 'upload', consent: true, entry: '/library/e1' }}
        other={null}
        onChange={vi.fn()}
      />,
    );
    expect(screen.queryByRole('button')).toBeNull();
    expect(screen.getByRole('link', { name: 'Open it in the library' }).getAttribute('href')).toBe('/library/e1');
    rerender(
      <LibraryConsent
        id="r1"
        source={source()}
        library={{ state: 'waiting', source: 'official', consent: false }}
        other="professional"
        onChange={vi.fn()}
      />,
    );
    expect(screen.queryByRole('button')).toBeNull();
    expect(container.textContent).toMatch(/official text is public/);
  });

  it('says why when the consent could not be saved', async () => {
    const src = source({ consent: vi.fn(async () => Promise.reject(new Error('The server said no.'))) });
    render(<LibraryConsent id="r1" source={src} library={PRIVATE} other={null} onChange={vi.fn()} />);
    await act(async () => {
      fireEvent.click(screen.getByRole('button', { name: 'Add it to the public example library' }));
    });
    expect(screen.getByRole('alert').textContent).toBe('The server said no.');
  });
});

describe('a finished run', () => {
  it('says the second register is coming and offers the library, with no switch yet', async () => {
    const reply: RunReply = {
      state: 'done',
      register: 'plain',
      result: result(false),
      register_states: { plain: 'ready', professional: 'coming' },
      library: PRIVATE,
    };
    const src = source({ get: vi.fn(async () => reply) });
    render(<RunPage id="r1" source={src} search="?view=full" />);
    await screen.findByText(/professional version is being written/);
    expect(screen.getByRole('button', { name: 'Add it to the public example library' })).toBeTruthy();
    expect(screen.queryByLabelText('Reading level')).toBeNull();
  });

  it('shows the plain and professional switch once both exist, opening in the register chosen', async () => {
    window.sessionStorage.setItem('lrt-register-r1', 'professional');
    const reply: RunReply = {
      state: 'done',
      register: 'plain',
      result: result(true),
      register_states: { plain: 'ready', professional: 'ready' },
      library: { state: 'entered', source: 'official', consent: false, entry: '/library/e1' },
    };
    render(<RunPage id="r1" source={source({ get: vi.fn(async () => reply) })} search="?view=full" />);
    const level = await screen.findByLabelText('Reading level');
    const pressed = within(level).getByRole('button', { pressed: true });
    expect(pressed.textContent).toBe('Professional');
    expect(screen.queryByText(/being written/)).toBeNull();
  });
});

describe('the library page', () => {
  it('lists each entry with a link straight to it', async () => {
    const src = source({
      library: vi.fn(async () => [
        {
          id: 'e1',
          title: 'Test Act',
          source: 'official' as const,
          entered_at: '2026-11-18T00:00:00Z',
          counts: { critical: 1, significant: 0, minor: 0 },
          findings: 1,
          registers: ['plain', 'professional'] as ('plain' | 'professional')[],
        },
      ]),
    });
    render(<LibraryPage source={src} />);
    const link = await screen.findByRole('link', { name: 'Test Act' });
    expect(link.getAttribute('href')).toBe('/library/e1?view=full');
    expect(screen.getByText('Official text')).toBeTruthy();
    expect(screen.getByText(/weak spot found/).textContent).toBe('1 weak spot found');
    expect(screen.getByText(/1 serious/)).toBeTruthy();
  });

  it('reads the kind of text from its citation or title', () => {
    expect(kindOf({ title: 'X', citation: 'H.R. 4405, Public Law 119-38' })).toBe('Law');
    expect(kindOf({ title: 'X', citation: 'H. Res. 109, 116th Congress' })).toBe('Resolution');
    expect(kindOf({ title: 'X', citation: 'S. 5653, 119th Congress' })).toBe('Bill');
    expect(kindOf({ title: 'X', citation: 'H.R. 8470' })).toBe('Bill');
    expect(kindOf({ title: 'DNC Fair Campaign Practices Pledge', citation: 'Democratic National Committee' })).toBe('Pledge');
    expect(kindOf({ title: 'Test Act' })).toBeNull();
  });

  it('searches by title or citation, and says when nothing matches', async () => {
    const row = (id: string, title: string, citation: string) => ({
      id,
      title,
      citation,
      source: 'official' as const,
      entered_at: 1,
      counts: { critical: 0, significant: 1, minor: 0 },
      findings: 1,
      registers: ['plain'] as ('plain' | 'professional')[],
    });
    render(<LibraryPage source={source({ library: vi.fn(async () => [row('a', 'Alpha Act', 'H.R. 1'), row('b', 'Beta Act', 'S. 2')]) })} />);
    await screen.findByRole('link', { name: 'Alpha Act' });
    expect(screen.getByText(/2 analyses/)).toBeTruthy();
    fireEvent.change(screen.getByLabelText('Search the library'), { target: { value: 's. 2' } });
    expect(screen.queryByRole('link', { name: 'Alpha Act' })).toBeNull();
    expect(screen.getByRole('link', { name: 'Beta Act' })).toBeTruthy();
    expect(screen.getByText(/1 match/)).toBeTruthy();
    fireEvent.change(screen.getByLabelText('Search the library'), { target: { value: 'gamma' } });
    expect(screen.getByText('Nothing matches.')).toBeTruthy();
  });

  it('shows the citation and the official file of a fetched bill, and the entry carries them', async () => {
    const official = {
      citation: 'S. 5653',
      version_name: 'Introduced in Senate',
      text_version_id: '119-s-5653-is',
      url: 'https://www.govinfo.gov/content/pkg/BILLS-119s5653is/xml/BILLS-119s5653is.xml',
      public: true,
    };
    const src = source({
      library: vi.fn(async () => [
        {
          id: 'e2',
          title: 'Test Act',
          source: 'official' as const,
          entered_at: 2,
          counts: { critical: 1, significant: 0, minor: 0 },
          findings: 1,
          registers: ['plain', 'professional'] as ('plain' | 'professional')[],
          citation: official.citation,
          version_name: official.version_name,
          text_version_id: official.text_version_id,
          source_url: official.url,
        },
      ]),
      libraryEntry: vi.fn(
        async (): Promise<LibraryEntry> => ({
          id: 'e2',
          title: 'Test Act',
          source: 'official',
          entered_at: 2,
          counts: { critical: 1, significant: 0, minor: 0 },
          findings: 1,
          registers: ['plain', 'professional'],
          state: 'done',
          register: 'plain',
          result: { ...result(true), source: official },
        }),
      ),
    });
    render(<LibraryPage source={src} />);
    await screen.findByRole('link', { name: 'Test Act' });
    expect(screen.getByText('Bill \u00b7 S. 5653 \u00b7 Introduced in Senate')).toBeTruthy();
    expect(screen.getByRole('link', { name: 'Official text' }).getAttribute('href')).toBe(official.url);
    cleanup();
    render(<LibraryEntryPage id="e2" source={src} search="?view=full" />);
    await screen.findByLabelText('Reading level');
    const file = screen.getByRole('link', { name: 'official text' });
    expect(file.getAttribute('href')).toBe(official.url);
    expect(screen.getAllByText(/S\. 5653, Introduced in Senate/).length).toBeGreaterThan(0);
  });

  it('says when the library is empty', async () => {
    render(<LibraryPage source={source({ library: vi.fn(async () => []) })} />);
    await screen.findByText(/There is nothing in the library yet/);
  });

  it('opens an entry straight to its result, with no live screen, and the switch', async () => {
    const entry: LibraryEntry = {
      id: 'e1',
      title: 'Test Act',
      source: 'upload',
      entered_at: 1,
      counts: { critical: 1, significant: 0, minor: 0 },
      findings: 1,
      registers: ['plain', 'professional'],
      state: 'done',
      register: 'plain',
      result: { ...result(true), held_for_review: ['conflicts'] },
    };
    const src = source({ libraryEntry: vi.fn(async () => entry) });
    render(<LibraryEntryPage id="e1" source={src} search="?view=full" />);
    await screen.findByLabelText('Reading level');
    expect(src.subscribe).not.toHaveBeenCalled();
    expect(screen.queryByText(/Live analysis/)).toBeNull();
    expect(screen.getByText(/held for review/)).toBeTruthy();
  });

  it('offers no amendment request on an entry: the server drafts by run id, and an entry has its own id', async () => {
    const entry: LibraryEntry = {
      id: 'e1',
      title: 'Test Act',
      source: 'upload',
      entered_at: 1,
      counts: { critical: 1, significant: 0, minor: 0 },
      findings: 1,
      registers: ['plain'],
      state: 'done',
      register: 'plain',
      result: result(false),
    };
    const amend = vi.fn(async () => ({}));
    const src = source({ libraryEntry: vi.fn(async () => entry), amend });
    render(<LibraryEntryPage id="e1" source={src} search="?view=full" />);
    fireEvent.click(await screen.findByRole('tab', { name: /Problems in the wording/ }));
    const heads = document.querySelectorAll<HTMLButtonElement>('.card .head');
    expect(heads.length).toBeGreaterThan(0);
    for (const head of heads) fireEvent.click(head);
    expect(document.querySelector('.card .body')).toBeTruthy();
    expect(screen.queryByRole('button', { name: /Ask for an amendment/ })).toBeNull();
    expect(amend).not.toHaveBeenCalled();
  });

  it('says so when an entry is not there', async () => {
    const src = source({ libraryEntry: vi.fn(async () => Promise.reject(new Error('no such entry in the library'))) });
    render(<LibraryEntryPage id="nope" source={src} search="" />);
    await waitFor(() => expect(screen.getByRole('alert').textContent).toMatch(/no such entry/));
  });
});

describe('routes and the client', () => {
  it('routes the library and its entries', () => {
    expect(matchRoute('/library')).toEqual({ name: 'library' });
    expect(matchRoute('/library/')).toEqual({ name: 'library' });
    expect(matchRoute('/library/e1')).toEqual({ name: 'entry', id: 'e1' });
    expect(matchRoute('/library/a/b').name).toBe('not_found');
  });

  it('sends consent, lists the library and reads an entry', async () => {
    const f = vi.fn(async (url: string) => {
      const body = url.endsWith('/library') ? { entries: [{ id: 'e1' }] } : { id: 'e1', library: PRIVATE };
      return new Response(JSON.stringify(body), { status: 200, headers: { 'Content-Type': 'application/json' } });
    });
    const src = httpSource({ base: 'http://api.test', fetchImpl: f as unknown as typeof fetch });
    await src.consent!('r 1', true);
    const [url, init] = f.mock.calls[0] as unknown as [string, RequestInit];
    expect(url).toBe('http://api.test/analyses/r%201/library');
    expect(JSON.parse(init.body as string)).toEqual({ consent: true });
    expect(await src.library!()).toEqual([{ id: 'e1' }]);
    await src.libraryEntry!('e1');
    expect((f.mock.calls[2] as unknown as [string])[0]).toBe('http://api.test/library/e1');
  });

  it('sends library_consent with a new analysis only when it is given', async () => {
    const f = vi.fn(
      async () => new Response(JSON.stringify({ id: 'a', state: 'running' }), { status: 202 }),
    );
    const src = httpSource({ base: 'http://api.test', fetchImpl: f as unknown as typeof fetch });
    await src.create({ text: 'A BILL', register: 'plain', library_consent: true });
    await src.create({ text: 'A BILL', register: 'plain', library_consent: false });
    const bodies = f.mock.calls.map((c) => JSON.parse(((c as unknown as [string, RequestInit])[1].body as string)));
    expect(bodies[0]).toEqual({ register: 'plain', text: 'A BILL', library_consent: true });
    expect(bodies[1]).toEqual({ register: 'plain', text: 'A BILL' });
  });
});
