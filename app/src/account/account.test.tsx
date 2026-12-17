// The sign-in screens (roadmap M2 step 7; D167, D169).
import { act, cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react';
import { StrictMode } from 'react';
import { TopBar } from '../front/FrontPage';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { ApiError, type AccountApi, type AnalysisSource } from '../api/client';
import { matchRoute } from '../router';
import { AnalyzeScreen } from '../screens/AnalyzeScreen';
import { CannotOpen, CheckEmailPage, DraftsPage, safeNext, SignedInTag, SignInPage } from './AccountScreens';
import { SharePanel, SharedWithYou } from './SharePanel';
import { resetSignedIn } from './session';

const SAID =
  'Private drafts need an account. This text does not match an official bill word for word, so it is analyzed ' +
  'as your own draft, and only you will be able to open it.';

function fakeAccount(over: Partial<AccountApi> = {}): AccountApi {
  return {
    whoami: vi.fn(async () => null),
    requestLink: vi.fn(async (email: string) => ({ email, minutes: 15 })),
    verify: vi.fn(async () => ({ email: 'a@example.org', next: '/analyze' })),
    signOut: vi.fn(async () => undefined),
    drafts: vi.fn(async () => []),
    sharedWithMe: vi.fn(async () => []),
    shares: vi.fn(async () => ({ shared_with: [] })),
    share: vi.fn(async (_id: string, email: string) => ({ shared_with: [{ email, added: 1765400000 }], told: true })),
    unshare: vi.fn(async () => ({ shared_with: [] })),
    ...over,
  };
}

function refusingSource(account: AccountApi): AnalysisSource {
  return {
    create: vi.fn(async () => {
      throw new ApiError(401, SAID, { error: SAID, reason: 'sign_in_needed' });
    }),
    get: vi.fn(),
    subscribe: vi.fn(() => () => undefined),
    account,
  } as unknown as AnalysisSource;
}

beforeEach(() => {
  window.sessionStorage.clear();
  window.localStorage.clear();
  resetSignedIn();
});
afterEach(() => {
  cleanup();
  window.history.replaceState(null, '', '/');
});

describe('accounts', () => {
  it('has addresses for the sign-in link, the check-email page and My drafts', () => {
    expect(matchRoute('/sign-in').name).toBe('sign_in');
    expect(matchRoute('/check-email').name).toBe('check_email');
    expect(matchRoute('/drafts').name).toBe('drafts');
  });

  it('offers the sign-in box when a draft needs an account, and keeps the draft across sign-in', async () => {
    const account = fakeAccount();
    render(<AnalyzeScreen source={refusingSource(account)} search="" />);
    fireEvent.change(screen.getByLabelText('Or the text of the measure'), { target: { value: 'My draft.' } });
    fireEvent.click(screen.getByLabelText(/Professional/));
    await act(async () => {
      fireEvent.click(screen.getByRole('button', { name: 'Start the analysis' }));
    });
    const box = document.querySelector('.signin-box')!;
    expect(box.textContent).toMatch(/^Private drafts need an account\. This text does not match/);
    expect(screen.queryByRole('alert')).toBeNull();
    fireEvent.change(screen.getByLabelText('Your email'), { target: { value: 'a@example.org' } });
    await act(async () => {
      fireEvent.click(screen.getByRole('button', { name: 'Send me a sign-in link' }));
    });
    expect(account.requestLink).toHaveBeenCalledWith('a@example.org', '/analyze');
    expect(window.location.pathname).toBe('/check-email');
    // The emailed link opens a new tab, which starts with nothing of this tab's own storage. Back on the
    // analyze screen there after signing in: the draft and the choices are as they were, and only once.
    // Rendered as the app renders it, in StrictMode, which runs the screen's setup twice in development.
    cleanup();
    window.sessionStorage.clear();
    render(
      <StrictMode>
        <AnalyzeScreen source={refusingSource(account)} search="" />
      </StrictMode>,
    );
    expect((screen.getByLabelText('Or the text of the measure') as HTMLTextAreaElement).value).toBe('My draft.');
    expect((screen.getByLabelText(/Professional/) as HTMLInputElement).checked).toBe(true);
    cleanup();
    render(<AnalyzeScreen source={refusingSource(account)} search="" />);
    expect((screen.getByLabelText('Or the text of the measure') as HTMLTextAreaElement).value).toBe('');
  });

  it('does not bring back a draft saved for a sign-in more than an hour ago', () => {
    const old = Date.now() - 2 * 3600 * 1000;
    const form = { bill: '', text: 'Old draft.', fileName: '', register: 'plain', research: 'deep', savedAt: old };
    window.localStorage.setItem('lrt-analyze-form', JSON.stringify(form));
    render(<AnalyzeScreen source={refusingSource(fakeAccount())} search="" />);
    expect((screen.getByLabelText('Or the text of the measure') as HTMLTextAreaElement).value).toBe('');
    expect(window.localStorage.getItem('lrt-analyze-form')).toBeNull();
  });

  it('says where the link went and can send another', async () => {
    window.sessionStorage.setItem('lrt-sign-in-sent', JSON.stringify({ email: 'a@example.org', next: '/analyze' }));
    const account = fakeAccount();
    render(<CheckEmailPage api={account} />);
    expect(screen.getByText(/We sent a sign-in link to/).textContent).toBe('We sent a sign-in link to a@example.org.');
    expect(document.body.textContent).toMatch(/works once, for 15 minutes/);
    await act(async () => {
      fireEvent.click(screen.getByRole('button', { name: 'send another link' }));
    });
    expect(account.requestLink).toHaveBeenCalledWith('a@example.org', '/analyze');
    expect(document.body.textContent).toMatch(/Another link is on its way/);
  });

  it('signs in from the emailed link and returns the reader where they were', async () => {
    const account = fakeAccount();
    render(<SignInPage api={account} search="?token=abc" />);
    await waitFor(() => expect(window.location.pathname).toBe('/analyze'));
    expect(account.verify).toHaveBeenCalledWith('abc');
  });

  it('shows the reader signed in when the question asked at page load answers after the link signs in', async () => {
    let answerWhoami: (v: null) => void = () => undefined;
    const account = fakeAccount({
      whoami: vi.fn(() => new Promise<null>((resolve) => (answerWhoami = resolve))),
    });
    render(
      <>
        <SignedInTag api={account} />
        <SignInPage api={account} search="?token=late" />
      </>,
    );
    await waitFor(() => expect(window.location.pathname).toBe('/analyze'));
    await act(async () => answerWhoami(null));
    expect(document.body.textContent).toMatch(/Signed in as a@example\.org/);
  });

  it('sends the link to the server once even when the page renders twice in development', async () => {
    const said = 'That sign-in link has been used or is more than 15 minutes old. Ask for a new one.';
    let calls = 0;
    const account = fakeAccount({
      verify: vi.fn(async () => {
        calls += 1;
        if (calls > 1) throw new ApiError(400, said, { error: said });
        return { email: 'a@example.org', next: '/analyze?draft=1' };
      }),
    });
    window.history.replaceState(null, '', '/sign-in?token=strict');
    render(
      <StrictMode>
        <SignInPage api={account} search="?token=strict" />
      </StrictMode>,
    );
    await waitFor(() => expect(window.location.pathname + window.location.search).toBe('/analyze?draft=1'));
    expect(account.verify).toHaveBeenCalledTimes(1);
    expect(screen.queryByRole('alert')).toBeNull();
  });

  it('says plainly when a link is used or old', async () => {
    const said = 'That sign-in link has been used or is more than 15 minutes old. Ask for a new one.';
    const account = fakeAccount({
      verify: vi.fn(async () => {
        throw new ApiError(400, said, { error: said });
      }),
    });
    render(<SignInPage api={account} search="?token=old" />);
    expect((await screen.findByRole('alert')).textContent).toMatch(/^That sign-in link has been used/);
  });

  it('lists the reader\'s drafts, and shows who is signed in with a way to sign out', async () => {
    const account = fakeAccount({
      whoami: vi.fn(async () => ({ email: 'a@example.org' })),
      drafts: vi.fn(async () => [
        { id: 'r1', title: 'Plain Rules Act', state: 'done' as const, started: 1765400000, finished: 1765400000 },
        { id: 'r2', title: 'Untitled draft', state: 'running' as const, started: 1765410000 },
      ]),
    });
    const site = { create: vi.fn(), get: vi.fn(), subscribe: vi.fn(() => () => undefined), account };
    render(
      <>
        <TopBar source={site} here="/drafts" />
        <DraftsPage api={account} />
      </>,
    );
    expect(await screen.findByText('Plain Rules Act')).toBeTruthy();
    expect(document.body.textContent).toMatch(/Finished December 1\d · private · Publish to the library/);
    expect(document.body.textContent).toMatch(/Running now · started \d+:\d\d [AP]M/);
    expect(screen.getByRole('link', { name: 'Plain Rules Act' }).getAttribute('href')).toBe('/analysis/r1');
    expect(document.querySelector('.who')!.textContent).toBe('Signed in as a@example.org · Sign out');
    await act(async () => {
      fireEvent.click(screen.getByRole('button', { name: 'Sign out' }));
    });
    expect(account.signOut).toHaveBeenCalled();
    // D174: signed out, the top bar (the front page's since D189) offers a way back in.
    const back = screen.getAllByRole('link', { name: 'Sign in' })[0]!;
    expect(back.getAttribute('href')).toBe('/sign-in?next=%2Fdrafts');
  });

  it('asks a reader who is not signed in to sign in before showing drafts', async () => {
    render(<DraftsPage api={fakeAccount()} />);
    expect(await screen.findByText(/Sign in to see your drafts/)).toBeTruthy();
  });
});

describe('opening, sharing and taking back a private draft (D174, D175)', () => {
  it('asks for a link from the top bar and returns the reader to their page, never to another site', async () => {
    const account = fakeAccount();
    render(<SignInPage api={account} search="?next=%2Fanalysis%2Fr1" />);
    fireEvent.change(screen.getByLabelText('Your email'), { target: { value: 'a@example.org' } });
    await act(async () => {
      fireEvent.click(screen.getByRole('button', { name: 'Send me a sign-in link' }));
    });
    expect(account.requestLink).toHaveBeenCalledWith('a@example.org', '/analysis/r1');
    expect(safeNext('//evil.example')).toBe('/drafts');
    expect(safeNext('https://evil.example')).toBe('/drafts');
  });

  it("says plainly that an analysis cannot be opened, and offers sign-in to a reader who is not signed in", async () => {
    await act(async () => {
      render(<CannotOpen api={fakeAccount()} here="/analysis/r1" />);
    });
    expect(screen.getByRole('alert').textContent).toContain("We can't open this analysis.");
    expect(screen.getByRole('button', { name: 'Send me a sign-in link' })).toBeTruthy();
  });

  it('tells a signed-in reader which email they used and where their drafts are', async () => {
    await act(async () => {
      render(<CannotOpen api={fakeAccount({ whoami: vi.fn(async () => ({ email: 'b@example.org' })) })} here="/analysis/r1" />);
    });
    await waitFor(() => expect(screen.getByRole('alert').textContent).toContain('You are signed in as b@example.org.'));
    expect(screen.getByRole('link', { name: 'My drafts' })).toBeTruthy();
  });

  it('shares with an email, says the person was told, and takes the access back', async () => {
    const account = fakeAccount();
    await act(async () => {
      render(<SharePanel api={account} id="r1" />);
    });
    expect(screen.getByRole('group').textContent).toContain('Only you.');
    fireEvent.change(screen.getByLabelText('Their email'), { target: { value: 'B@example.org' } });
    await act(async () => {
      fireEvent.click(screen.getByRole('button', { name: 'Share' }));
    });
    expect(account.share).toHaveBeenCalledWith('r1', 'B@example.org');
    expect(screen.getByRole('status').textContent).toBe('Shared. We emailed b@example.org to tell them.');
    expect(screen.getByRole('group').textContent).toContain('You and the people below.');
    await act(async () => {
      fireEvent.click(screen.getByRole('button', { name: 'Remove' }));
    });
    expect(account.unshare).toHaveBeenCalledWith('r1', 'B@example.org');
    expect(screen.getByRole('status').textContent).toBe('B@example.org can no longer open it.');
  });

  it('tells someone a draft was shared with that only its owner can share or publish it', () => {
    render(<SharedWithYou />);
    expect(screen.getByRole('note').textContent).toContain('Only they can share it or publish it.');
  });
});
