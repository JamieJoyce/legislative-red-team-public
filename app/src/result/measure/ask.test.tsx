import { useState } from 'react';
import { act, cleanup, fireEvent, render, screen, waitFor, within } from '@testing-library/react';
import { afterEach, beforeAll, describe, expect, it, vi } from 'vitest';
import { ApiError } from '../../api/client';
import { loadFullFixture } from '../../fixture/full';
import type { View } from '../../router';
import type { Measure } from '../vm';
import { withAccountDrafts, type AmendFn } from './AskAmendment';
import { MeasureView } from './MeasureView';
import type { SavedOnAccount } from '../../api/client';
import type { SavedFns } from './saved';

let granite: Measure;
let quote: string;

beforeAll(async () => {
  granite = await loadFullFixture('granite-full');
  quote = granite.registers.plain!.findings.find((x) => x.id === 'R1')!.a[0]!.q;
});

afterEach(() => {
  cleanup();
  window.history.replaceState(null, '', '/');
  window.localStorage.clear();
});

function Host({ m, start, amend, saved }: { m: Measure; start: View; amend?: AmendFn; saved?: SavedFns }) {
  const [view, setView] = useState<View>(start);
  return <MeasureView m={m} view={view} onView={setView} amend={amend} saved={saved} />;
}

function drafted(source = 'reader_fix') {
  return {
    state: 'drafted',
    finding_id: 'R1',
    register: 'plain',
    source,
    basis: { id: 'B1', tier: source, kind: source, from: source === 'reader_fix' ? 'reader' : 'P01', fix: 'Name a date.' },
    passed_over: [{ basis: 'B0', why: 'It names no deadline.' }],
    not_offered: [],
    text: 'Add a date by which the agency must act.',
    instructions: [{ op: 'insert_after_text', target: 'sec2', text: quote, insert: ' within 90 days' }],
    confidence: 'high',
    changes: [{ op: 'insert_after_text', target: 'sec2', before: quote, after: quote + ' within 90 days' }],
    style: { problems: [], advisory: [] },
  };
}

const pro = () => fireEvent.click(screen.getByRole('button', { name: 'Professional' }));
const tab = (name: RegExp) => fireEvent.click(screen.getByRole('tab', { name }));

function openR1() {
  fireEvent.click(document.querySelector('mark[data-f="R1"]')!);
  return document.getElementById('card-R1')!;
}

describe('asking for an amendment on a finding (D108)', () => {
  it('is not offered without a server to ask, as on a library entry or a fixture', () => {
    render(<Host m={granite} start="full" />);
    const card = openR1();
    expect(within(card).queryByRole('button', { name: /Ask for an amendment/ })).toBeNull();
  });

  it("sends the reader's fix and shows the drafted amendment with its source and instruction", async () => {
    const amend = vi.fn<AmendFn>(async () => drafted());
    render(<Host m={granite} start="full" amend={amend} />);
    const card = openR1();
    fireEvent.click(within(card).getByRole('button', { name: 'Ask for an amendment' }));
    fireEvent.change(within(card).getByLabelText(/Your own idea for a fix/), { target: { value: 'Name a date.' } });
    await act(async () => {
      fireEvent.click(within(card).getByRole('button', { name: 'Draft the amendment' }));
    });
    expect(amend).toHaveBeenCalledWith('R1', 'Name a date.');
    const box = card.querySelector('.am.asked')!;
    expect(box.textContent).toContain('Add a date by which the agency must act.');
    expect(box.textContent).toContain('From your fix.');
    expect(box.textContent).toContain('It names no deadline.');
    expect(box.textContent).toContain('insert “ within 90 days” after');
    expect(within(card).getByRole('button', { name: 'Ask for another amendment' })).toBeTruthy();
  });

  it('joins the Amendments tab, where it can be included and written into the text', async () => {
    const amend = vi.fn<AmendFn>(async () => drafted('source_fix'));
    render(<Host m={granite} start="full" amend={amend} />);
    pro();
    tab(/In the text/);
    const head = within(document.getElementById('card-R1')!).getByRole('button', { name: /Show/ });
    fireEvent.click(head);
    const card = document.getElementById('card-R1')!;
    fireEvent.click(within(card).getByRole('button', { name: 'Ask for an amendment' }));
    await act(async () => {
      fireEvent.click(within(card).getByRole('button', { name: 'Draft the amendment' }));
    });
    expect(amend).toHaveBeenCalledWith('R1', '');
    expect(card.querySelector('.am.asked')!.textContent).toContain("From the source's own fix (P01).");
    fireEvent.click(within(card).getByRole('button', { name: /Include it in the Amendments tab/ }));
    expect(screen.getByRole('tab', { name: /Amendments/ }).getAttribute('aria-selected')).toBe('true');
    const group = document.getElementById('amg-R1')!;
    const row = Array.from(group.querySelectorAll('.am')).find((x) => x.textContent!.includes('Add a date by which'))!;
    expect(row.textContent).toContain("From the source's own fix");
    fireEvent.click(within(row as HTMLElement).getByRole('button', { name: 'Include' }));
    expect(screen.getByText(/Output \(1 included\)/)).toBeTruthy();
    // Kept in this browser too, for a reader who is not signed in.
    expect(window.localStorage.getItem('lrt-app.asked')).toContain('Add a date by which');
  });

  it('shows the reasons when the amendment is held', async () => {
    const amend = vi.fn<AmendFn>(async () => ({
      state: 'held',
      finding_id: 'R1',
      reasons: ['gate 5 (applies cleanly): the words are not in the unit'],
    }));
    render(<Host m={granite} start="full" amend={amend} />);
    const card = openR1();
    fireEvent.click(within(card).getByRole('button', { name: 'Ask for an amendment' }));
    await act(async () => {
      fireEvent.click(within(card).getByRole('button', { name: 'Draft the amendment' }));
    });
    const held = within(card).getByRole('alert');
    expect(held.textContent).toContain('No amendment can be shown for this finding');
    expect(held.textContent).toContain('gate 5 (applies cleanly): the words are not in the unit');
    expect(card.querySelector('.am.asked')).toBeNull();
  });

  it.each([
    [404, { reason: 'no_finding' }, /no such finding/],
    [409, { reason: 'withheld' }, /held back by the checks/],
    [409, { state: 'running' }, /still running/],
    [413, {}, /longer than 2,000 characters/],
    [503, {}, /no access to the model/],
  ])('says clearly what a %i means', async (status, body, words) => {
    const amend = vi.fn<AmendFn>(async () => {
      throw new ApiError(status, 'server', body);
    });
    render(<Host m={granite} start="full" amend={amend} />);
    const card = openR1();
    fireEvent.click(within(card).getByRole('button', { name: 'Ask for an amendment' }));
    await act(async () => {
      fireEvent.click(within(card).getByRole('button', { name: 'Draft the amendment' }));
    });
    expect(within(card).getByRole('alert').textContent).toMatch(words);
  });

  it('will not send a fix over 2,000 characters', () => {
    const amend = vi.fn<AmendFn>(async () => drafted());
    render(<Host m={granite} start="full" amend={amend} />);
    const card = openR1();
    fireEvent.click(within(card).getByRole('button', { name: 'Ask for an amendment' }));
    fireEvent.change(within(card).getByLabelText(/Your own idea for a fix/), { target: { value: 'x'.repeat(2001) } });
    expect(card.textContent).toContain('2,001 of 2,000 characters');
    expect((within(card).getByRole('button', { name: 'Draft the amendment' }) as HTMLButtonElement).disabled).toBe(true);
    expect(amend).not.toHaveBeenCalled();
  });

  it('says it is drafting while the server works', async () => {
    let answer: (v: unknown) => void = () => undefined;
    const amend = vi.fn<AmendFn>(() => new Promise((resolve) => (answer = resolve)));
    render(<Host m={granite} start="full" amend={amend} />);
    const card = openR1();
    fireEvent.click(within(card).getByRole('button', { name: 'Ask for an amendment' }));
    await act(async () => {
      fireEvent.click(within(card).getByRole('button', { name: 'Draft the amendment' }));
    });
    expect((within(card).getByRole('button', { name: 'Drafting the amendment' }) as HTMLButtonElement).disabled).toBe(true);
    await act(async () => answer(drafted()));
    await waitFor(() => expect(card.querySelector('.am.asked')).not.toBeNull());
  });

  it('is offered in step by step too, under Show more', async () => {
    const amend = vi.fn<AmendFn>(async () => drafted());
    render(<Host m={granite} start="step" amend={amend} />);
    fireEvent.click(screen.getByRole('button', { name: 'Show the first issue' }));
    fireEvent.click(screen.getByRole('button', { name: 'Show more' }));
    fireEvent.click(screen.getByRole('button', { name: 'Ask for an amendment' }));
    await act(async () => {
      fireEvent.click(screen.getByRole('button', { name: 'Draft the amendment' }));
    });
    expect(amend).toHaveBeenCalledTimes(1);
    // The finding in view in step by step is the most serious one, whichever it is.
    expect(amend.mock.calls[0]![1]).toBe('');
    expect(document.querySelector('.am.asked')!.textContent).toContain('Add a date by which the agency must act.');
  });
});

describe("a signed-in reader's amendments, kept on their account (M2 step 7)", () => {
  const CREATED = 1765400000.25;
  const AT = Math.round(CREATED * 1000);
  const onAccount = () => ({ ...drafted('source_fix'), created: CREATED });

  async function openAmendments(saved: SavedFns) {
    const amend = vi.fn<AmendFn>(async () => onAccount());
    await act(async () => {
      render(<Host m={granite} start="full" amend={amend} saved={saved} />);
    });
    pro();
    tab(/Amendments/);
    return document.getElementById('amg-R1');
  }

  it("shows the account's drafted amendment and the account's choice in a new browser", async () => {
    const saved: SavedFns = {
      load: vi.fn(async () => ({
        drafted: [{ finding_id: 'R1', reply: onAccount() }],
        accepted: { ['asked:R1:' + AT]: true as const },
      })),
      saveAccepted: vi.fn(async () => undefined),
    };
    const group = await openAmendments(saved);
    expect(group!.textContent).toContain('Add a date by which');
    expect(screen.getByText(/Output \(1 included\)/)).toBeTruthy();
    expect(saved.saveAccepted).not.toHaveBeenCalled();
  });

  it('sends each change of choice to the account', async () => {
    const saved: SavedFns = {
      load: vi.fn(async () => ({ drafted: [{ finding_id: 'R1', reply: onAccount() }], accepted: {} })),
      saveAccepted: vi.fn(async () => undefined),
    };
    const group = await openAmendments(saved);
    const row = Array.from(group!.querySelectorAll('.am')).find((x) => x.textContent!.includes('Add a date by which'))!;
    fireEvent.click(within(row as HTMLElement).getByRole('button', { name: 'Include' }));
    expect(saved.saveAccepted).toHaveBeenLastCalledWith({ ['asked:R1:' + AT]: true });
  });

  const include = (group: HTMLElement | null) => {
    const row = Array.from(group!.querySelectorAll('.am')).find((x) => x.textContent!.includes('Add a date by which'))!;
    fireEvent.click(within(row as HTMLElement).getByRole('button', { name: 'Include' }));
  };

  it('keeps the choice, on screen and on the account, when the reading level changes', async () => {
    const saved: SavedFns = {
      load: vi.fn(async () => ({ drafted: [{ finding_id: 'R1', reply: onAccount() }], accepted: {} })),
      saveAccepted: vi.fn(async () => undefined),
    };
    include(await openAmendments(saved));
    expect(screen.getByText(/Output \(1 included\)/)).toBeTruthy();
    await act(async () => {
      fireEvent.click(screen.getByRole('button', { name: 'Plain language' }));
    });
    pro();
    tab(/Amendments/);
    expect(screen.getByText(/Output \(1 included\)/)).toBeTruthy();
    expect(JSON.parse(window.localStorage.getItem('lrt-app.acc')!)[granite.id]).toEqual({ ['asked:R1:' + AT]: true });
    expect(saved.saveAccepted).toHaveBeenCalledTimes(1);
    expect(saved.saveAccepted).toHaveBeenLastCalledWith({ ['asked:R1:' + AT]: true });
  });

  it('sends choices one at a time, so the newest is what the account keeps', async () => {
    const sent: unknown[] = [];
    let finish: () => void = () => undefined;
    const saved: SavedFns = {
      load: vi.fn(async () => ({ drafted: [{ finding_id: 'R1', reply: onAccount() }], accepted: {} })),
      saveAccepted: vi.fn((a) => {
        sent.push(a);
        return new Promise<void>((r) => (finish = r));
      }),
    };
    const group = await openAmendments(saved);
    include(group);
    const row = Array.from(group!.querySelectorAll('.am')).find((x) => x.textContent!.includes('Add a date by which'))!;
    const toggle = () => fireEvent.click(within(row as HTMLElement).getAllByRole('button')[0]!);
    toggle();
    toggle();
    // One save is out; the two later choices wait, and only the newest of them is sent.
    expect(sent).toHaveLength(1);
    await act(async () => finish());
    await waitFor(() => expect(sent).toHaveLength(2));
    expect(sent[1]).toEqual(sent[0]);
    await act(async () => finish());
    expect(sent).toHaveLength(2);
  });

  it('keeps a choice made before the account was read, and sends it', async () => {
    let answer: (v: { drafted: never[]; accepted: Record<string, true> }) => void = () => undefined;
    const saved: SavedFns = {
      load: vi.fn(() => new Promise<SavedOnAccount | null>((r) => (answer = r))),
      saveAccepted: vi.fn(async () => undefined),
    };
    await act(async () => {
      render(<Host m={granite} start="full" saved={saved} />);
    });
    pro();
    tab(/Amendments/);
    const before = JSON.parse(window.localStorage.getItem('lrt-app.acc') ?? '{}');
    const choose = document.querySelector('#amg-R1 .am button, .am button') as HTMLElement | null;
    expect(choose).toBeTruthy();
    fireEvent.click(choose!);
    const chosen = JSON.parse(window.localStorage.getItem('lrt-app.acc')!)[granite.id];
    expect(chosen).not.toEqual(before[granite.id]);
    expect(saved.saveAccepted).not.toHaveBeenCalled();
    await act(async () => answer({ drafted: [], accepted: { other: true } }));
    expect(saved.saveAccepted).toHaveBeenLastCalledWith(chosen);
    expect(JSON.parse(window.localStorage.getItem('lrt-app.acc')!)[granite.id]).toEqual(chosen);
  });

  it("sends up this browser's earlier choice when the account has never held one", async () => {
    window.localStorage.setItem('lrt-app.acc', JSON.stringify({ [granite.id]: { kept: true } }));
    const saved: SavedFns = {
      load: vi.fn(async () => ({ drafted: [], accepted: null })),
      saveAccepted: vi.fn(async () => undefined),
    };
    await openAmendments(saved);
    expect(saved.saveAccepted).toHaveBeenCalledWith({ kept: true });
  });

  it('keeps the account out of it when no one is signed in', async () => {
    const saved: SavedFns = { load: vi.fn(async () => null), saveAccepted: vi.fn(async () => undefined) };
    const group = await openAmendments(saved);
    expect(group?.textContent ?? '').not.toContain('Add a date by which');
    const any = document.querySelector('#amg-R1 .am button');
    if (any) fireEvent.click(any);
    expect(saved.saveAccepted).not.toHaveBeenCalled();
  });

  it('names an amendment by the time the server set, so both copies are one amendment', () => {
    expect(withAccountDrafts({}, [{ finding_id: 'R1', reply: onAccount() }]).R1![0]!.at).toBe(AT);
    const once = withAccountDrafts({}, [{ finding_id: 'R1', reply: onAccount() }]);
    expect(withAccountDrafts(once, [{ finding_id: 'R1', reply: onAccount() }])).toBe(once);
  });
});
