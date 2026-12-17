// Who is signed in on this browser, shared by the top bar and the screens (roadmap M2 step 7).
//
// The session itself is a cookie the page's scripts cannot read; this only remembers the email the
// server last said, so every screen shows the same thing, and tells listeners when it changes.

import { useEffect, useState } from 'react';
import type { AccountApi } from '../api/client';

let current: string | null = null;
let known = false;
let asking = false;
// Counts every change, so an answer to a question asked before a change does not undo it.
let changes = 0;
const listeners = new Set<() => void>();

export function setSignedIn(email: string | null): void {
  current = email;
  known = true;
  changes += 1;
  listeners.forEach((l) => l());
}

/** The signed-in email, or null; asks the server once per page load. */
export function useSignedIn(api: AccountApi | undefined): { email: string | null; known: boolean } {
  const [, tick] = useState(0);
  useEffect(() => {
    const l = () => tick((t) => t + 1);
    listeners.add(l);
    if (!known && !asking && api) {
      // The page an emailed link opens asks this while the link is being redeemed. If the sign-in lands
      // first, the server's older "nobody" answer is dropped rather than signing the reader out on screen.
      asking = true;
      const asked = changes;
      const answer = (email: string | null) => {
        asking = false;
        if (changes === asked) setSignedIn(email);
      };
      api
        .whoami()
        .then((who) => answer(who ? who.email : null))
        .catch(() => answer(null));
    }
    return () => {
      listeners.delete(l);
    };
  }, [api]);
  return { email: current, known: known || !api };
}

/** For tests. */
export function resetSignedIn(): void {
  current = null;
  known = false;
  asking = false;
  changes = 0;
}

// What the reader had on the analyze screen when they went to sign in, so they come back to it
// as they left it (D169: "After signing in the reader returns to the analyze screen with their
// text and choices as they left them"). The emailed link opens a new tab, so this is kept in
// localStorage, which every tab of this browser shares; sessionStorage belongs to one tab. The
// draft is private text (D167), so it is removed as soon as it is restored, and dropped unread
// once it is older than FORM_HOURS.
const FORM_KEY = 'lrt-analyze-form';
// Claude's engineering number: a link lasts 15 minutes, and an hour leaves room to ask for
// another one or two before the saved draft is thrown away.
const FORM_HOURS = 1;

export interface SavedForm {
  bill: string;
  text: string;
  fileName: string;
  register: string;
  research: string;
}

export function saveForm(form: SavedForm): void {
  try {
    window.localStorage.setItem(FORM_KEY, JSON.stringify({ ...form, savedAt: Date.now() }));
  } catch {
    // Storage can be unavailable; the reader then pastes again.
  }
}

export function savedForm(): SavedForm | null {
  try {
    const raw = window.localStorage.getItem(FORM_KEY);
    if (!raw) return null;
    const { savedAt, ...form } = JSON.parse(raw) as SavedForm & { savedAt?: number };
    if (typeof savedAt !== 'number' || Date.now() - savedAt > FORM_HOURS * 3600 * 1000) return null;
    return form;
  } catch {
    return null;
  }
}

export function clearForm(): void {
  try {
    window.localStorage.removeItem(FORM_KEY);
  } catch {
    // Nothing to clear.
  }
}

// The address the last link was sent to, for "send another link" on the check-email page.
const SENT_KEY = 'lrt-sign-in-sent';

export function rememberSent(email: string, next: string): void {
  try {
    window.sessionStorage.setItem(SENT_KEY, JSON.stringify({ email, next }));
  } catch {
    // The page then asks for the address again.
  }
}

export function lastSent(): { email: string; next: string } | null {
  try {
    const raw = window.sessionStorage.getItem(SENT_KEY);
    return raw ? (JSON.parse(raw) as { email: string; next: string }) : null;
  } catch {
    return null;
  }
}
