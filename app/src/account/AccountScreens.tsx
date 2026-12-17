// The sign-in screens approved as mockups on December 10 and 11, 2026 (D169): the box on the analyze
// screen, "Check your email", the page an emailed link opens, and "My drafts".

import { useEffect, useId, useState, type KeyboardEvent } from 'react';
import type { AccountApi, Draft, SharedDraft } from '../api/client';
import { navigate } from '../router';
import { lastSent, rememberSent, setSignedIn, useSignedIn } from './session';

/** Shown on the analyze screen when a reader who is not signed in starts their own draft. */
export function SignInBox({
  api,
  message,
  next,
  beforeLeaving,
  lead = 'Private drafts need an account.',
}: {
  api: AccountApi;
  /** The server's words: why this text needs an account. */
  message: string;
  next: string;
  /** Saves what is on the screen before going to "Check your email". */
  beforeLeaving?: () => void;
  /** The bold words that open the box. */
  lead?: string;
}) {
  const [email, setEmail] = useState('');
  const [sending, setSending] = useState(false);
  const [problem, setProblem] = useState<string | null>(null);
  const ids = { email: useId(), problem: useId() };
  const rest = message.startsWith(lead) ? message.slice(lead.length).trim() : message;

  async function send() {
    if (sending || !email.trim()) return;
    setSending(true);
    setProblem(null);
    try {
      const sent = await api.requestLink(email, next);
      rememberSent(sent.email, next);
      beforeLeaving?.();
      navigate('/check-email');
    } catch (err) {
      setProblem(err instanceof Error ? err.message : 'The link could not be sent.');
      setSending(false);
    }
  }

  return (
    <div className="signin-box" role="group" aria-labelledby={ids.email + '-lead'}>
      <p id={ids.email + '-lead'}>
        <b>{lead}</b> {rest}
      </p>
      {/* Inside the analyze form, so not a form itself: Enter in the field sends the link. */}
      <div className="signin-row">
        <label htmlFor={ids.email} className="visually-hidden">
          Your email
        </label>
        <input
          id={ids.email}
          className="bill-input"
          type="email"
          autoComplete="email"
          placeholder="you@example.org"
          value={email}
          onChange={(e) => setEmail(e.target.value)}
          onKeyDown={(e: KeyboardEvent<HTMLInputElement>) => {
            if (e.key === 'Enter') {
              e.preventDefault();
              void send();
            }
          }}
          aria-describedby={problem ? ids.problem : undefined}
          aria-invalid={problem ? true : undefined}
        />
        <button type="button" className="btn primary" disabled={sending || !email.trim()} onClick={() => void send()}>
          {sending ? 'Sending' : 'Send me a sign-in link'}
        </button>
      </div>
      {problem ? (
        <p className="problem" id={ids.problem} role="alert">
          {problem}
        </p>
      ) : null}
    </div>
  );
}

/** After a link is sent. */
export function CheckEmailPage({ api }: { api: AccountApi | undefined }) {
  const sent = lastSent();
  const [again, setAgain] = useState<'idle' | 'sending' | 'sent' | string>('idle');
  if (!sent || !api) {
    return (
      <div className="analyze">
        <h1 className="page-title">Check your email</h1>
        <p className="lead">
          No sign-in link was sent from this browser. <a href="/analyze">Go back to analyze a bill</a>.
        </p>
      </div>
    );
  }
  async function sendAgain() {
    if (!api || !sent) return;
    setAgain('sending');
    try {
      await api.requestLink(sent.email, sent.next);
      setAgain('sent');
    } catch (e) {
      setAgain(e instanceof Error ? e.message : 'The link could not be sent.');
    }
  }
  return (
    <div className="analyze">
      <h1 className="page-title">Check your email</h1>
      <div className="sheet analyze-form">
        <p className="sent">
          We sent a sign-in link to <b>{sent.email}</b>.
        </p>
        <p>
          The link works once, for 15 minutes. Open it in this browser and you will come back here signed in, with your
          draft where you left it.
        </p>
        <p className="dim" aria-live="polite">
          {again === 'sent' ? (
            'Another link is on its way. Use the newest one.'
          ) : again === 'idle' || again === 'sending' ? (
            <>
              Did not get it? Check your spam folder, or{' '}
              <button type="button" className="link-btn" disabled={again === 'sending'} onClick={() => void sendAgain()}>
                send another link
              </button>
              .
            </>
          ) : (
            <span role="alert">{again}</span>
          )}
        </p>
      </div>
    </div>
  );
}

// A link works once, so it is sent to the server once per page load, however many times the page's effect
// runs (React runs it twice in development).
const redeemed = new WeakMap<AccountApi, Map<string, ReturnType<AccountApi['verify']>>>();

function redeemOnce(api: AccountApi, token: string): ReturnType<AccountApi['verify']> {
  let byToken = redeemed.get(api);
  if (!byToken) redeemed.set(api, (byToken = new Map()));
  let pending = byToken.get(token);
  if (!pending) byToken.set(token, (pending = api.verify(token)));
  return pending;
}

/** What an emailed link opens: signs this browser in, then returns the reader where they were. */
/**
 * Where "Sign in" in the top bar leads (D174): ask for a link by email. `next` is the page to
 * return to, kept to this site's own paths.
 */
function AskForLink({ api, search }: { api: AccountApi; search: string }) {
  const next = safeNext(new URLSearchParams(search).get('next'));
  return (
    <div className="analyze">
      <h1 className="page-title">Sign in</h1>
      <SignInBox
        api={api}
        lead="Sign in with your email."
        message="We will email you a link. There is no password. Once you are signed in, you can open your private drafts and the amendments you saved."
        next={next}
      />
    </div>
  );
}

/** A path on this site, or "My drafts". */
export function safeNext(next: string | null): string {
  return next && next.startsWith('/') && !next.startsWith('//') ? next : '/drafts';
}

export function SignInPage({ api, search }: { api: AccountApi | undefined; search: string }) {
  const token = new URLSearchParams(search).get('token') || '';
  if (api && !token) return <AskForLink api={api} search={search} />;
  return <RedeemLink api={api} token={token} />;
}

function RedeemLink({ api, token }: { api: AccountApi | undefined; token: string }) {
  const [problem, setProblem] = useState<string | null>(null);
  useEffect(() => {
    if (!api) return;
    let alive = true;
    redeemOnce(api, token)
      .then((r) => {
        if (!alive) return;
        setSignedIn(r.email);
        navigate(r.next || '/analyze', { replace: true });
      })
      .catch((e: unknown) => alive && setProblem(e instanceof Error ? e.message : 'That link did not work.'));
    return () => {
      alive = false;
    };
  }, [api, token]);
  if (!api) return <p className="message">Signing in needs the analysis server.</p>;
  if (problem) {
    return (
      <div className="message failed" role="alert">
        <p>{problem}</p>
        <p>
          <a href="/analyze">Go back to analyze a bill</a>
        </p>
      </div>
    );
  }
  return <p className="message">Signing you in.</p>;
}

/** As the approved mockup has it (D169): "Running now · started 2:14 PM", "Finished December 9 · private". */
function draftState(d: Draft): string {
  if (d.state === 'running') return 'Running now · started ' + when(d.started);
  const ended = d.finished ? ' ' + day(d.finished) : '';
  if (d.state === 'failed') return 'Stopped' + ended;
  const lib = d.library;
  if (lib?.state === 'entered') return 'Finished' + ended + ' · in the public library';
  if (lib?.state === 'waiting') return 'Finished' + ended + ' · going into the public library';
  return 'Finished' + ended + ' · private';
}

function day(seconds: number): string {
  return new Date(seconds * 1000).toLocaleDateString('en-US', { month: 'long', day: 'numeric' });
}

function when(seconds: number): string {
  return new Date(seconds * 1000).toLocaleTimeString('en-US', { hour: 'numeric', minute: '2-digit' });
}

/** The signed-in reader's own analyses (D169). */
export function DraftsPage({ api }: { api: AccountApi | undefined }) {
  const { email, known } = useSignedIn(api);
  const [drafts, setDrafts] = useState<Draft[] | null>(null);
  const [shared, setShared] = useState<SharedDraft[]>([]);
  const [problem, setProblem] = useState<string | null>(null);
  useEffect(() => {
    if (!api || !email) return;
    let alive = true;
    // Drafts shared with this reader (D175); none listed if they cannot be read.
    api.sharedWithMe().then(
      (d) => alive && setShared(d),
      () => undefined,
    );
    api
      .drafts()
      .then((d) => alive && setDrafts(d))
      .catch((e: unknown) => alive && setProblem(e instanceof Error ? e.message : 'Your drafts could not be read.'));
    return () => {
      alive = false;
    };
  }, [api, email]);
  if (!known) return <p className="message">Opening your drafts.</p>;
  if (!email) {
    return (
      <div className="analyze">
        <h1 className="page-title">My drafts</h1>
        <p className="lead">
          Sign in to see your drafts. Start one on <a href="/analyze">Analyze a bill</a> and you will be asked to sign in.
        </p>
      </div>
    );
  }
  return (
    <div className="analyze">
      <h1 className="page-title">My drafts</h1>
      {/* Signing out lives here since the site's top bar became the front page's (D189). */}
      <p className="drafts-who">
        <SignedInTag api={api} />
      </p>
      <p className="lead">
        Analyses of your own text. Only you, and the people you share one with, can open them. When one is finished you
        can publish it to the public library.
      </p>
      <div className="sheet analyze-form">
        {problem ? (
          <p className="problem" role="alert">
            {problem}
          </p>
        ) : !drafts ? (
          <p className="dim">Reading your drafts.</p>
        ) : drafts.length === 0 ? (
          <p className="dim">
            No drafts yet. Paste your own text on <a href="/analyze">Analyze a bill</a>.
          </p>
        ) : (
          <ul className="draft-list">
            {drafts.map((d) => (
              <li key={d.id}>
                <a href={'/analysis/' + encodeURIComponent(d.id)}>
                  <b>{d.title}</b>
                </a>{' '}
                (your draft)
                <br />
                <span className="dim">
                  {draftState(d)}
                  {d.state === 'done' && d.library?.state !== 'entered' && d.library?.state !== 'waiting' ? (
                    <>
                      {' · '}
                      <a href={'/analysis/' + encodeURIComponent(d.id)}>Publish to the library</a>
                    </>
                  ) : null}
                </span>
              </li>
            ))}
          </ul>
        )}
      </div>
      {shared.length ? (
        <>
          <h2 className="section-title">Shared with you</h2>
          <div className="sheet analyze-form">
            <ul className="draft-list">
              {shared.map((d) => (
                <li key={d.id}>
                  <a href={'/analysis/' + encodeURIComponent(d.id)}>
                    <b>{d.title}</b>
                  </a>
                  <br />
                  <span className="dim">Shared with you {day(d.added)} · someone else's private draft</span>
                </li>
              ))}
            </ul>
          </div>
        </>
      ) : null}
    </div>
  );
}

/** "Signed in as … · Sign out" in the top bar. */
export function SignedInTag({ api }: { api: AccountApi | undefined }) {
  const { email, known } = useSignedIn(api);
  if (!api || !known) return null;
  if (!email) {
    // D174: a reader coming back for their drafts has a way in from every page.
    const here = window.location.pathname + window.location.search;
    if (window.location.pathname === '/sign-in' || window.location.pathname === '/check-email') return null;
    return (
      <span className="who">
        <a href={'/sign-in?next=' + encodeURIComponent(here)}>Sign in</a>
      </span>
    );
  }
  async function out() {
    if (!api) return;
    try {
      await api.signOut();
    } finally {
      setSignedIn(null);
      navigate('/analyze');
    }
  }
  return (
    <span className="who">
      Signed in as {email} ·{' '}
      <button type="button" className="link-btn" onClick={() => void out()}>
        Sign out
      </button>
    </span>
  );
}

/** "My drafts" in the top menu, only when signed in. */
export function DraftsLink({ api }: { api: AccountApi | undefined }) {
  const { email } = useSignedIn(api);
  if (!api || !email) return null;
  return <a href="/drafts">My drafts</a>;
}

/**
 * An analysis this reader cannot open (D174). The server answers the same for a private draft of
 * another account and for an address that names nothing, so this says both are possible and does
 * not say which. A reader who is not signed in can sign in from here and come back to this page.
 */
export function CannotOpen({ api, here }: { api: AccountApi | undefined; here: string }) {
  const { email, known } = useSignedIn(api);
  if (api && !known) return <p className="message">Opening the analysis.</p>;
  if (api && email) {
    return (
      <div className="message cannot-open" role="alert">
        <p>
          <b>We can't open this analysis.</b>
        </p>
        <p>
          You are signed in as {email}. This analysis may be a private draft made with a different email, or
          the address may be wrong.
        </p>
        <p>
          Your own analyses are in <a href="/drafts">My drafts</a>.
        </p>
      </div>
    );
  }
  return (
    <div className="message cannot-open" role="alert">
      <p>
        <b>We can't open this analysis.</b>
      </p>
      <p>If it is your own private draft, sign in with the email you used to make it, and it will open here.</p>
      {api ? (
        <SignInBox api={api} lead="Sign in to open it." message="We will email you a link. There is no password." next={here} />
      ) : null}
      <p>
        If someone sent you this link, their analysis may be private. You can ask them to add it to the public
        example library. Or check that the address is complete.
      </p>
    </div>
  );
}
