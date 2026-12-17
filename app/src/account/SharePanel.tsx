// Sharing a private draft with named people by email, and taking it back (D175: "Share with named
// people by email (recommended)"). The owner sees who can open the draft, adds an email, and removes
// anyone; the server stops that person's access at once. Someone the draft was shared with sees a
// line saying so instead, since only the owner may share or publish it.

import { useEffect, useId, useState, type KeyboardEvent } from 'react';
import type { AccountApi, ShareList } from '../api/client';

export function SharePanel({ api, id }: { api: AccountApi; id: string }) {
  const [list, setList] = useState<ShareList['shared_with'] | null>(null);
  const [email, setEmail] = useState('');
  const [busy, setBusy] = useState(false);
  const [said, setSaid] = useState<string | null>(null);
  const [problem, setProblem] = useState<string | null>(null);
  const ids = { email: useId(), head: useId() };

  useEffect(() => {
    let alive = true;
    api.shares(id).then(
      (r) => alive && setList(r.shared_with),
      (e: unknown) => alive && setProblem(e instanceof Error ? e.message : 'Who can open it could not be read.'),
    );
    return () => {
      alive = false;
    };
  }, [api, id]);

  async function add() {
    const who = email.trim();
    if (busy || !who) return;
    setBusy(true);
    setProblem(null);
    setSaid(null);
    try {
      const r = await api.share(id, who);
      setList(r.shared_with);
      setEmail('');
      setSaid(
        r.told === false
          ? 'Shared with ' + who.toLowerCase() + '. The email to tell them could not be sent, so let them know yourself.'
          : r.told === null
            ? 'It was already shared with ' + who.toLowerCase() + '.'
            : 'Shared. We emailed ' + who.toLowerCase() + ' to tell them.',
      );
    } catch (e) {
      setProblem(e instanceof Error ? e.message : 'It could not be shared.');
    } finally {
      setBusy(false);
    }
  }

  async function remove(who: string) {
    setBusy(true);
    setProblem(null);
    setSaid(null);
    try {
      const r = await api.unshare(id, who);
      setList(r.shared_with);
      setSaid(who + ' can no longer open it.');
    } catch (e) {
      setProblem(e instanceof Error ? e.message : 'That could not be changed.');
    } finally {
      setBusy(false);
    }
  }

  const people = list ?? [];
  return (
    <div className="share-panel" role="group" aria-labelledby={ids.head}>
      <p id={ids.head}>
        <b>Who can open it.</b>{' '}
        {people.length
          ? 'You and the people below. They can read it and ask for amendments. Only you can share it or publish it.'
          : 'Only you. You can share it with someone by their email. They sign in with that email to open it.'}
      </p>
      {people.length ? (
        <ul className="share-list">
          {people.map((p) => (
            <li key={p.email}>
              <span>{p.email}</span>{' '}
              <button type="button" className="link-btn" disabled={busy} onClick={() => void remove(p.email)}>
                Remove
              </button>
            </li>
          ))}
        </ul>
      ) : null}
      <div className="signin-row">
        <label htmlFor={ids.email} className="visually-hidden">
          Their email
        </label>
        <input
          id={ids.email}
          className="bill-input"
          type="email"
          autoComplete="off"
          placeholder="colleague@example.org"
          value={email}
          onChange={(e) => setEmail(e.target.value)}
          onKeyDown={(e: KeyboardEvent<HTMLInputElement>) => {
            if (e.key === 'Enter') {
              e.preventDefault();
              void add();
            }
          }}
        />
        <button type="button" className="btn" disabled={busy || !email.trim()} onClick={() => void add()}>
          Share
        </button>
      </div>
      {said ? (
        <p className="note" role="status">
          {said}
        </p>
      ) : null}
      {problem ? (
        <p className="problem" role="alert">
          {problem}
        </p>
      ) : null}
    </div>
  );
}

/** Shown instead of the sharing and publishing controls to someone a draft was shared with. */
export function SharedWithYou() {
  return (
    <div className="share-panel" role="note">
      <p>
        <b>Shared with you.</b> This is someone else's private draft. You can read it and ask for amendments. Only
        they can share it or publish it.
      </p>
    </div>
  );
}
