import { act, cleanup, fireEvent, render, screen, waitFor, within } from '@testing-library/react';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { ApiError, type AnalysisSource, type StreamHandlers } from './api/client';
import type { CreatedReply, RawResult, RunReply, StreamEvent } from './api/types';
import { RunPage } from './App';
import { LiveScreen } from './live/LiveScreen';
import { AnalyzeScreen } from './screens/AnalyzeScreen';

afterEach(() => {
  cleanup();
  // The result views keep the tab and the step in the address; each test starts with none.
  window.history.replaceState(null, '', '/');
});

const TEXT = 'A BILL\nSEC. 1. SHORT TITLE.\nThis Act may be cited as the Test Act.';
const SECTIONS = [
  { path: 'preamble', heading: '', char_start: 0, char_end: 6 },
  { path: 'sec1', heading: 'SHORT TITLE.', char_start: 7, char_end: TEXT.length },
];

const RESULT: RawResult = {
  register: 'plain',
  findings: [
    {
      claim_id: 'P04/sec1/1',
      title: 'The short title names no one',
      text: 'Plain words about it.',
      severity: 'critical',
      unit: 'sec1',
      quotes: [{ section_id: 'sec1', quoted_text: 'Test Act' }],
      absence_scope: null,
    },
  ],
  parts: { conflicts: { conflicts: [], conf_note: 'No official has a role.' } },
};

/** A source the test drives by hand: it records the handlers and answers get() as told. */
function fakeSource(first: RunReply, later: RunReply = { state: 'done', result: RESULT }) {
  let handlers: StreamHandlers | null = null;
  let calls = 0;
  const src: AnalysisSource = {
    create: vi.fn(async () => ({ id: 'abc', state: 'running' as const })),
    get: vi.fn(async () => (calls++ === 0 ? first : later)),
    subscribe: vi.fn((_id: string, h: StreamHandlers) => {
      handlers = h;
      return () => {
        handlers = null;
      };
    }),
  };
  let seq = 0;
  const send = (type: string, data: Record<string, unknown> = {}) =>
    act(() => {
      seq += 1;
      handlers?.onEvent({ type, data: { ...data, seq, t: seq } } as StreamEvent);
    });
  return { src, send, handlers: () => handlers };
}

describe('LiveScreen', () => {
  // LiveScreen asks for the run only at the end, so the fake answers done.
  function mount(src: AnalysisSource) {
    const onView = vi.fn();
    render(<LiveScreen id="abc" source={src} register="plain" onGone={() => {}} onViewChosen={onView} />);
    return onView;
  }

  it('shows the text at intake, locks two reading modes, and announces the phase politely', async () => {
    const f = fakeSource({ state: 'done', result: RESULT });
    mount(f.src);
    await f.send('intake', { characters: TEXT.length, text: TEXT, sections: SECTIONS });
    expect(screen.getByText('This Act may be cited as the Test Act.')).toBeTruthy();
    const step = screen.getByRole('button', { name: 'Step by step' });
    expect(step.getAttribute('aria-disabled')).toBe('true');
    expect(screen.getByRole('button', { name: 'Live analysis' }).getAttribute('aria-pressed')).toBe('true');
    expect(screen.getByText('Ready when the analysis finishes')).toBeTruthy();
    const live = document.querySelector('[aria-live="polite"]')!;
    expect(live.textContent).toContain('Starting the review');
  });

  it('shows each possible problem as being checked as soon as it is found, and a part fills only its own tab (D137)', async () => {
    const f = fakeSource({ state: 'done', result: RESULT });
    mount(f.src);
    await f.send('intake', { characters: TEXT.length, text: TEXT, sections: SECTIONS });
    await f.send('leads', { step: 'P04', unit: 'sec1', leads: [{ id: 'P04/sec1/1', path: 'sec1' }, { id: 'P04/sec1/2', path: 'sec1' }] });
    expect(screen.getByText(/possible problems found/).textContent).toContain('2');
    await f.send('part', { part: 'stakeholders', data: [{ role: 'Federal courts', g: 'Law', want: 'A clear rule' }] });
    fireEvent.click(screen.getByRole('tab', { name: /Who is affected/ }));
    expect(screen.getByText('Federal courts')).toBeTruthy();
    fireEvent.click(screen.getByRole('tab', { name: /Bigger picture/ }));
    expect(screen.getByText(/Placing the bill in its wider issue/)).toBeTruthy();
    fireEvent.click(screen.getByRole('tab', { name: /Problems in the wording/ }));
    expect(screen.getByText(/is still being checked/)).toBeTruthy();
    await f.send('leads', { step: 'P06', unit: '', leads: [{ id: 'P06/measure/1', path: 'measure', title: 'Survivors may be named.', severity: 'critical' }] });
    expect(screen.getByText('Survivors may be named.')).toBeTruthy();
    expect(screen.getByText(/Being checked/)).toBeTruthy();
  });

  it('on done, shows the finish banner, unlocks the modes and fills the findings from the result', async () => {
    const f = fakeSource({ state: 'done', result: RESULT });
    const onView = mount(f.src);
    await f.send('intake', { characters: TEXT.length, text: TEXT, sections: SECTIONS });
    await f.send('leads', { step: 'P04', unit: 'sec1', leads: [{ id: 'P04/sec1/1', path: 'sec1' }, { id: 'P04/sec1/2', path: 'sec1' }] });
    await f.send('done', { cleared: ['P04/sec1/1'], set_aside: ['P04/sec1/2'], result: '/analyses/abc' });
    expect(screen.getByText(/Analysis complete. Nothing more is coming./)).toBeTruthy();
    await waitFor(() => expect(screen.getByText(/1 finding, 1 serious/)).toBeTruthy());
    expect(screen.getByText(/Hollow: checked and set aside/)).toBeTruthy();
    const modes = screen.getByRole('group', { name: 'How to read it' });
    expect(within(modes).getByRole('button', { name: 'Step by step' }).getAttribute('aria-disabled')).toBeNull();
    expect(within(modes).getByRole('button', { name: 'Full analysis' })).toBeTruthy();
    // The findings tab is shown, with the words that only the result carries.
    expect(screen.getByRole('tab', { name: /Problems in the wording/ }).getAttribute('aria-selected')).toBe('true');
    expect(screen.getAllByText('The short title names no one').length).toBeGreaterThan(0);
    expect(document.querySelector('.tally')!.textContent).toContain('1 set aside');
    // Conflicts arrive with the result.
    fireEvent.click(screen.getByRole('tab', { name: /Conflicts of interest/ }));
    expect(screen.getByText('No official has a role.')).toBeTruthy();
    // Choosing a mode shrinks the banner and records the choice.
    const banner = screen.getByRole('region', { name: 'Analysis complete' });
    fireEvent.click(within(banner).getByRole('button', { name: 'Step by step' }));
    expect(onView).toHaveBeenCalledWith('step');
    expect(screen.queryByText(/Nothing more is coming\./)).toBeNull();
    // Step by step opens on its start card, then steps to the one finding.
    expect(screen.getByText(/We found 1 issue: 1 serious/)).toBeTruthy();
    fireEvent.click(screen.getByRole('button', { name: 'Show the first issue' }));
    expect(screen.getByText('Issue 1 of 1')).toBeTruthy();
  });

  it('a fetched bill says first which official text it is and where it came from', async () => {
    const f = fakeSource({ state: 'done', result: RESULT });
    mount(f.src);
    await f.send('source', {
      citation: 'S. 5653',
      version_name: 'Introduced in Senate',
      source: 'govinfo',
      url: 'https://www.govinfo.gov/content/pkg/BILLS-119s5653is/xml/BILLS-119s5653is.xml',
      retrieved_at: '2026-11-18T20:00:00Z',
      public: true,
    });
    const line = document.querySelector('.source-line')!;
    expect(line.textContent).toContain('Official text: S. 5653, Introduced in Senate, from GovInfo, retrieved 2026-11-18');
    expect(screen.getByRole('link', { name: 'the file as published' }).getAttribute('href')).toContain('BILLS-119s5653is');
    expect(document.querySelector('[aria-live="polite"]')!.textContent).toContain('Got the official text');
    await f.send('intake', { characters: TEXT.length, text: TEXT, sections: SECTIONS });
    expect(screen.getByText('This Act may be cited as the Test Act.')).toBeTruthy();
    expect(document.querySelector('.source-line')).toBeTruthy();
  });

  it('pasted text has no source line', async () => {
    const f = fakeSource({ state: 'done', result: RESULT });
    mount(f.src);
    await f.send('intake', { characters: TEXT.length, text: TEXT, sections: SECTIONS });
    expect(document.querySelector('.source-line')).toBeNull();
  });

  it('a locked mode does nothing before the end', async () => {
    const f = fakeSource({ state: 'done', result: RESULT });
    const onView = mount(f.src);
    fireEvent.click(screen.getByRole('button', { name: 'One-page summary' }));
    expect(onView).not.toHaveBeenCalled();
  });

  it('shows a failure and keeps what was finished', async () => {
    const f = fakeSource({ state: 'done', result: RESULT });
    mount(f.src);
    await f.send('intake', { characters: TEXT.length, text: TEXT, sections: SECTIONS });
    await f.send('failed', { error: 'RuntimeError: the model did not answer' });
    expect(screen.getByRole('alert').textContent).toContain('the model did not answer');
    expect(screen.getByText('This Act may be cited as the Test Act.')).toBeTruthy();
    expect(screen.queryByText(/Nothing more is coming/)).toBeNull();
  });

  it('asks for the run again when the stream closes for good', async () => {
    const onGone = vi.fn();
    const f = fakeSource({ state: 'done', result: RESULT });
    render(<LiveScreen id="abc" source={f.src} register="plain" onGone={onGone} onViewChosen={() => {}} />);
    await act(async () => f.handlers()?.onClosed());
    await waitFor(() => expect(onGone).toHaveBeenCalledWith(expect.objectContaining({ state: 'done' })));
  });
});

describe('RunPage, the play-once rule', () => {
  it('opens a finished run straight in the result, with no live screen and no stream', async () => {
    const f = fakeSource({ state: 'done', register: 'plain', result: RESULT });
    render(<RunPage id="abc" source={f.src} search="" />);
    await waitFor(() => expect(screen.getByText(/We found 1 issue: 1 serious/)).toBeTruthy());
    expect(f.src.subscribe).not.toHaveBeenCalled();
    expect(screen.queryByText(/Live analysis/)).toBeNull();
    expect(screen.queryByText(/Nothing more is coming/)).toBeNull();
    expect(screen.getByRole('button', { name: 'Step by step' }).getAttribute('aria-pressed')).toBe('true');
  });

  it('offers an amendment request on a finished run, sent with its run id (D108)', async () => {
    const f = fakeSource({ state: 'done', register: 'plain', result: RESULT });
    const amend = vi.fn(async () => ({
      state: 'drafted',
      finding_id: 'P04/sec1/1',
      register: 'plain',
      source: 'generated',
      basis: { id: 'generated', tier: 'generated', kind: 'generated', from: '', fix: '' },
      text: 'Name who the Act is for.',
      instructions: [{ op: 'strike_and_insert', target: 'sec1', text: 'Test Act', insert: 'Test Act for Farmers' }],
      changes: [],
    }));
    f.src.amend = amend;
    render(<RunPage id="abc" source={f.src} search="?view=full" />);
    await screen.findAllByRole('tab');
    fireEvent.click(screen.getByRole('tab', { name: /Problems in the wording/ }));
    fireEvent.click(document.querySelector<HTMLButtonElement>('.card .head')!);
    fireEvent.click(screen.getByRole('button', { name: 'Ask for an amendment' }));
    await act(async () => {
      fireEvent.click(screen.getByRole('button', { name: 'Draft the amendment' }));
    });
    expect(amend).toHaveBeenCalledWith('abc', 'P04/sec1/1', '');
    expect(document.querySelector('.am.asked')!.textContent).toContain('Written by the tool');
  });

  it('opens the reading mode in the address', async () => {
    const f = fakeSource({ state: 'done', register: 'plain', result: RESULT });
    render(<RunPage id="abc" source={f.src} search="?view=summary" />);
    await waitFor(() => expect(screen.getByText('One-page summary', { selector: '.eyebrow' })).toBeTruthy());
  });

  it('subscribes to a running run', async () => {
    const f = fakeSource({ state: 'running', register: 'professional' });
    render(<RunPage id="abc" source={f.src} search="" />);
    await waitFor(() => expect(f.src.subscribe).toHaveBeenCalled());
    // Amendments only in the professional register.
    expect(screen.getByRole('tab', { name: /Amendments/ })).toBeTruthy();
  });

  it('shows a failed run with its error and offers no replay', async () => {
    const f = fakeSource({ state: 'failed', error: 'ValueError: too long' });
    render(<RunPage id="abc" source={f.src} search="" />);
    await waitFor(() => expect(screen.getByRole('alert').textContent).toContain('ValueError: too long'));
    expect(f.src.subscribe).not.toHaveBeenCalled();
  });
});

describe('AnalyzeScreen', () => {
  it('says which formats it reads, and starts a run with the register chosen', async () => {
    const f = fakeSource({ state: 'running' });
    render(<AnalyzeScreen source={f.src} search="" />);
    expect(screen.getByText(/choose a file: plain text \(\.txt\), PDF or Word \(\.docx\)/)).toBeTruthy();
    fireEvent.click(screen.getByRole('button', { name: 'Start the analysis' }));
    expect(screen.getByRole('alert').textContent).toMatch(/paste the text/);
    fireEvent.change(screen.getByLabelText('Or the text of the measure'), { target: { value: 'A BILL To do a thing.' } });
    fireEvent.click(screen.getByLabelText(/Professional/));
    await act(async () => {
      fireEvent.click(screen.getByRole('button', { name: 'Start the analysis' }));
    });
    expect(f.src.create).toHaveBeenCalledWith({
      text: 'A BILL To do a thing.',
      register: 'professional',
      research: 'deep',
    });
    expect(window.location.pathname).toBe('/analysis/abc');
  });

  it('offers quick or deep research, deep unless quick is chosen (D139)', async () => {
    const f = fakeSource({ state: 'running' });
    render(<AnalyzeScreen source={f.src} search="" />);
    fireEvent.change(screen.getByLabelText('Or the text of the measure'), { target: { value: 'A BILL To do a thing.' } });
    expect((screen.getByLabelText(/Deeper dive/) as HTMLInputElement).checked).toBe(true);
    fireEvent.click(screen.getByLabelText(/Regular/));
    await act(async () => {
      fireEvent.click(screen.getByRole('button', { name: 'Start the analysis' }));
    });
    expect(f.src.create).toHaveBeenCalledWith(expect.objectContaining({ research: 'quick' }));
  });

  it('fetches a bill by its number, saying it is getting the official text', async () => {
    const f = fakeSource({ state: 'running' });
    let answer: (v: CreatedReply) => void = () => undefined;
    f.src.create = vi.fn(() => new Promise<CreatedReply>((resolve) => (answer = resolve)));
    render(<AnalyzeScreen source={f.src} search="" />);
    fireEvent.change(screen.getByLabelText('A link to the bill, its number or its title'), { target: { value: 'S. 5653' } });
    await act(async () => {
      fireEvent.click(screen.getByRole('button', { name: 'Start the analysis' }));
    });
    expect(f.src.create).toHaveBeenCalledWith({ bill: 'S. 5653', register: 'plain', research: 'deep' });
    expect(screen.getByRole('status').textContent).toBe('Getting the official text');
    expect((screen.getByRole('button', { name: 'Getting the official text' }) as HTMLButtonElement).disabled).toBe(true);
    await act(async () => {
      answer({ id: 'abc', state: 'running' });
    });
    expect(window.location.pathname).toBe('/analysis/abc');
  });

  it('sends a congress.gov link as a link', async () => {
    const f = fakeSource({ state: 'running' });
    render(<AnalyzeScreen source={f.src} search="" />);
    const link = 'https://www.congress.gov/bill/119th-congress/senate-bill/5653';
    fireEvent.change(screen.getByLabelText('A link to the bill, its number or its title'), { target: { value: link } });
    await act(async () => {
      fireEvent.click(screen.getByRole('button', { name: 'Start the analysis' }));
    });
    expect(f.src.create).toHaveBeenCalledWith({ url: link, register: 'plain', research: 'deep' });
  });

  it("shows the server's reason when a bill cannot be found, and lets the reader try again", async () => {
    const f = fakeSource({ state: 'running' });
    f.src.create = vi.fn(async (): Promise<CreatedReply> => {
      throw new Error('Congress.gov has no S. 99999 in the 119th Congress.');
    });
    render(<AnalyzeScreen source={f.src} search="" />);
    fireEvent.change(screen.getByLabelText('A link to the bill, its number or its title'), { target: { value: 'S. 99999' } });
    await act(async () => {
      fireEvent.click(screen.getByRole('button', { name: 'Start the analysis' }));
    });
    expect(screen.getByRole('alert').textContent).toBe('Congress.gov has no S. 99999 in the 119th Congress.');
    expect(screen.getByRole('status').textContent).toBe('');
    expect((screen.getByRole('button', { name: 'Start the analysis' }) as HTMLButtonElement).disabled).toBe(false);
  });

  it('shows the measures a title could name, and starts the one the reader chooses (M2 step 3.2)', async () => {
    const f = fakeSource({ state: 'running' });
    const matches = [
      { measure_id: '119-hr-4405', congress: 119, citation: 'H.R. 4405', title: 'Epstein Files Transparency Act', date: '2025-11-19' },
      { measure_id: '119-s-2557', congress: 119, citation: 'S. 2557', title: 'Epstein Files Transparency Act', date: '2025-07-29' },
    ];
    f.src.create = vi
      .fn()
      .mockRejectedValueOnce(
        new ApiError(422, 'More than one measure could be meant. Choose one.', { reason: 'choose', matches }),
      )
      .mockResolvedValueOnce({ id: 'abc', state: 'running' });
    render(<AnalyzeScreen source={f.src} search="" />);
    fireEvent.change(screen.getByLabelText('A link to the bill, its number or its title'), {
      target: { value: 'Epstein Files Transparency Act' },
    });
    await act(async () => {
      fireEvent.click(screen.getByRole('button', { name: 'Start the analysis' }));
    });
    expect(screen.getByRole('alert').textContent).toBe('More than one measure could be meant. Choose one.');
    const list = screen.getByRole('list', { name: 'Choose one' });
    expect(within(list).getAllByRole('listitem')).toHaveLength(2);
    await act(async () => {
      fireEvent.click(within(list).getByRole('button', { name: 'S. 2557, 119th Congress' }));
    });
    expect(f.src.create).toHaveBeenLastCalledWith({ bill: '119-s-2557', register: 'plain', research: 'deep' });
    expect(window.location.pathname).toBe('/analysis/abc');
  });

  it('shows the laws behind a U.S. Code section, with the note on the first listed, and starts the one chosen (M2 step 3.3)', async () => {
    const f = fakeSource({ state: 'running' });
    const matches = [
      { measure_id: 'pl-114-185', congress: 114, citation: 'Pub. L. 114-185', title: '\u00a7 2; 130 Stat. 538', date: '2016-06-30' },
      {
        measure_id: 'pl-89-554',
        congress: 89,
        citation: 'Pub. L. 89-554',
        title: '80 Stat. 383',
        date: '1966-09-06',
        note: "Listed first in the section's source credit.",
      },
    ];
    f.src.create = vi
      .fn()
      .mockRejectedValueOnce(
        new ApiError(422, 'The source credit of 5 U.S.C. 552 lists these public laws.', { reason: 'choose', matches }),
      )
      .mockResolvedValueOnce({ id: 'law', state: 'running' });
    render(<AnalyzeScreen source={f.src} search="" />);
    fireEvent.change(screen.getByLabelText('A link to the bill, its number or its title'), {
      target: { value: '5 U.S.C. 552' },
    });
    await act(async () => {
      fireEvent.click(screen.getByRole('button', { name: 'Start the analysis' }));
    });
    expect(f.src.create).toHaveBeenCalledWith({ bill: '5 U.S.C. 552', register: 'plain', research: 'deep' });
    const list = screen.getByRole('list', { name: 'Choose one' });
    const items = within(list).getAllByRole('listitem');
    expect(items[1]?.textContent).toContain("Listed first in the section's source credit.");
    expect(items[0]?.textContent).not.toContain('Listed first');
    await act(async () => {
      fireEvent.click(within(list).getByRole('button', { name: 'Pub. L. 114-185, 114th Congress' }));
    });
    expect(f.src.create).toHaveBeenLastCalledWith({ bill: 'pl-114-185', register: 'plain', research: 'deep' });
  });

  it('shows the bills a house.gov page names, with how each was found, and starts the one chosen (M2 step 3.4)', async () => {
    const f = fakeSource({ state: 'running' });
    const matches = [
      { measure_id: '119-hr-4405', congress: 119, citation: 'H.R. 4405', title: 'Epstein Files Transparency Act', date: null, note: 'Linked from the page.' },
    ];
    f.src.create = vi
      .fn()
      .mockRejectedValueOnce(
        new ApiError(422, 'That page names this bill. Is it the one you mean?', { reason: 'choose', matches }),
      )
      .mockResolvedValueOnce({ id: 'news', state: 'running' });
    render(<AnalyzeScreen source={f.src} search="" />);
    fireEvent.change(screen.getByLabelText('A link to the bill, its number or its title'), {
      target: { value: 'https://khanna.house.gov/media/press-releases/x' },
    });
    await act(async () => {
      fireEvent.click(screen.getByRole('button', { name: 'Start the analysis' }));
    });
    expect(f.src.create).toHaveBeenCalledWith({ url: 'https://khanna.house.gov/media/press-releases/x', register: 'plain', research: 'deep' });
    const list = screen.getByRole('list', { name: 'Choose one' });
    expect(within(list).getAllByRole('listitem')[0]?.textContent).toContain('Linked from the page.');
    await act(async () => {
      fireEvent.click(within(list).getByRole('button', { name: 'H.R. 4405, 119th Congress' }));
    });
    expect(f.src.create).toHaveBeenLastCalledWith({ bill: '119-hr-4405', register: 'plain', research: 'deep' });
  });

  it('says pasted text is private by default and offers no library choice before the analysis (D166, D167)', async () => {
    const f = fakeSource({ state: 'running' });
    render(<AnalyzeScreen source={f.src} search="" />);
    expect(screen.queryByRole('checkbox')).toBeNull();
    const note = document.querySelector('.private-note')!.textContent!;
    expect(note).toMatch(/^Private by default\. Text you paste or upload is analyzed privately/);
    expect(note).toMatch(/needs you to be signed in to an account/);
    fireEvent.change(screen.getByLabelText('Or the text of the measure'), { target: { value: 'A BILL To do a thing.' } });
    await act(async () => {
      fireEvent.click(screen.getByRole('button', { name: 'Start the analysis' }));
    });
    expect(f.src.create).toHaveBeenCalledWith({ text: 'A BILL To do a thing.', register: 'plain', research: 'deep' });
  });

  it('says why a draft is refused to a reader who is not signed in (D167)', async () => {
    const f = fakeSource({ state: 'running' });
    const said = 'A private draft can be analyzed only for a reader signed in to an account.';
    f.src.create = vi.fn(async () => {
      throw new ApiError(401, said, { error: said, reason: 'sign_in_needed' });
    });
    render(<AnalyzeScreen source={f.src} search="" />);
    fireEvent.change(screen.getByLabelText('Or the text of the measure'), { target: { value: 'My draft.' } });
    await act(async () => {
      fireEvent.click(screen.getByRole('button', { name: 'Start the analysis' }));
    });
    expect(screen.getByRole('alert').textContent).toBe(said);
  });

  it('shows at the top of the analysis how the pasted text compared, in this browser only (D167)', async () => {
    window.sessionStorage.clear();
    const f = fakeSource({ state: 'running' });
    f.src.create = vi.fn(async () => ({
      id: 'abc',
      state: 'running' as const,
      match: { outcome: 'differs' as const, citation: 'H.R. 4405', version_name: 'Enrolled Bill', differ: ['section 3'], matching: 3, sections: 4 },
    }));
    render(<AnalyzeScreen source={f.src} search="" />);
    fireEvent.change(screen.getByLabelText('Or the text of the measure'), { target: { value: 'My text.' } });
    await act(async () => {
      fireEvent.click(screen.getByRole('button', { name: 'Start the analysis' }));
    });
    cleanup();
    render(<RunPage id="abc" source={f.src} search="" />);
    const note = await screen.findByRole('note', { name: 'Your text and the official versions' });
    expect(note.textContent).toBe(
      'Differs from an official versionYour text is closest to H.R. 4405 (Enrolled Bill). 3 of its 4 sections match; ' +
        'section 3 differs. It is analyzed as you gave it, as your own text, and it is private.',
    );
    cleanup();
    const other = fakeSource({ state: 'running' });
    render(<RunPage id="other" source={other.src} search="" />);
    await waitFor(() => expect(other.src.get).toHaveBeenCalled());
    expect(screen.queryByRole('note', { name: 'Your text and the official versions' })).toBeNull();
  });

  it('reads a PDF in the browser with the library loaded only then, and sends its text', async () => {
    const f = fakeSource({ state: 'running' });
    const page = [
      { str: 'A BILL', transform: [10, 0, 0, 10, 72, 700], width: 30, height: 10 },
      { str: 'To do a thing, and for other purposes.', transform: [10, 0, 0, 10, 72, 686], width: 200, height: 10 },
    ];
    const pdf = vi.fn(async () => ({
      getDocument: () => ({
        promise: Promise.resolve({ numPages: 1, getPage: async () => ({ getTextContent: async () => ({ items: page }) }) }),
      }),
    }));
    const word = vi.fn(async () => ({ extractRawText: async () => ({ value: '' }) }));
    render(<AnalyzeScreen source={f.src} search="" libraries={{ pdf, word }} />);
    expect(pdf).not.toHaveBeenCalled();
    const input = screen.getByLabelText('Choose a file (.txt, PDF or Word)');
    expect(input.getAttribute('accept')).toContain('.pdf');
    await act(async () => {
      fireEvent.change(input, { target: { files: [new File(['%PDF'], 'bill.pdf', { type: 'application/pdf' })] } });
    });
    await waitFor(() =>
      expect((screen.getByLabelText('Or the text of the measure') as HTMLTextAreaElement).value).toBe(
        'A BILL\nTo do a thing, and for other purposes.',
      ),
    );
    expect(pdf).toHaveBeenCalledTimes(1);
    expect(word).not.toHaveBeenCalled();
    expect(document.querySelector('.file-name')!.textContent).toMatch(/Read from bill\.pdf \(45 characters\)/);
    await act(async () => {
      fireEvent.click(screen.getByRole('button', { name: 'Start the analysis' }));
    });
    expect(f.src.create).toHaveBeenCalledWith({
      text: 'A BILL\nTo do a thing, and for other purposes.',
      register: 'plain',
      research: 'deep',
    });
  });

  it('reads a Word file with mammoth', async () => {
    const f = fakeSource({ state: 'running' });
    const word = vi.fn(async () => ({ extractRawText: async () => ({ value: 'SECTION 1.\n\nThis Act.\n\n' }) }));
    render(<AnalyzeScreen source={f.src} search="" libraries={{ pdf: vi.fn(), word }} />);
    await act(async () => {
      fireEvent.change(screen.getByLabelText('Choose a file (.txt, PDF or Word)'), {
        target: { files: [new File(['PK'], 'draft.docx')] },
      });
    });
    await waitFor(() =>
      expect((screen.getByLabelText('Or the text of the measure') as HTMLTextAreaElement).value).toBe('SECTION 1.\n\nThis Act.'),
    );
  });

  it('says a scanned PDF has no text to read, and sends nothing', async () => {
    const f = fakeSource({ state: 'running' });
    const pdf = vi.fn(async () => ({
      getDocument: () => ({
        promise: Promise.resolve({ numPages: 2, getPage: async () => ({ getTextContent: async () => ({ items: [] }) }) }),
      }),
    }));
    render(<AnalyzeScreen source={f.src} search="" libraries={{ pdf, word: vi.fn() }} />);
    await act(async () => {
      fireEvent.change(screen.getByLabelText('Choose a file (.txt, PDF or Word)'), {
        target: { files: [new File(['%PDF'], 'scan.pdf', { type: 'application/pdf' })] },
      });
    });
    await waitFor(() => expect(screen.getByRole('alert').textContent).toMatch(/looks like a scan/));
    expect((screen.getByLabelText('Or the text of the measure') as HTMLTextAreaElement).value).toBe('');
    expect(f.src.create).not.toHaveBeenCalled();
  });

  it('refuses a file it cannot read with a clear note, loading no library', async () => {
    const f = fakeSource({ state: 'running' });
    const pdf = vi.fn();
    const word = vi.fn();
    render(<AnalyzeScreen source={f.src} search="" libraries={{ pdf, word }} />);
    await act(async () => {
      fireEvent.change(screen.getByLabelText('Choose a file (.txt, PDF or Word)'), {
        target: { files: [new File(['x'], 'bill.pages')] },
      });
    });
    expect(screen.getByRole('alert').textContent).toMatch(/cannot be read here/);
    expect(pdf).not.toHaveBeenCalled();
    expect(word).not.toHaveBeenCalled();
  });
});
