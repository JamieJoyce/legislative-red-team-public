// A small history router, no dependency.
//
//   /                 the front page (D177 to D182)
//   /analyze          paste or choose a text, choose a register, start
//   /analysis/:id     a run: live while it runs, the result once it is done
//   /library          the example library (D105)
//   /library/:id      one entry, straight to its result with no animation
//   /sign-in?token=   what an emailed sign-in link opens (M2 step 7, D169)
//   /check-email      after a sign-in link is sent
//   /drafts           the signed-in reader's own analyses
//   /paid?checkout=   where Stripe sends a reader back after paying (D194)
//   /knowledge/:tab   the Knowledge base, one tab per address; /knowledge opens its patterns (D188)
//
// The reading mode chosen is kept in the address as ?view=step|summary|full, so a reload or a
// shared link opens the same mode (spec section 2, item 5).

import { useEffect, useState } from 'react';

export type Route =
  | { name: 'front' }
  | { name: 'analyze' }
  | { name: 'analysis'; id: string }
  | { name: 'library' }
  | { name: 'entry'; id: string }
  | { name: 'sign_in' }
  | { name: 'check_email' }
  | { name: 'drafts' }
  | { name: 'paid' }
  | { name: 'knowledge'; tab?: string }
  | { name: 'not_found'; path: string };

export function matchRoute(pathname: string): Route {
  const path = pathname.replace(/\/+$/, '') || '/';
  if (path === '/') return { name: 'front' };
  if (path === '/analyze') return { name: 'analyze' };
  if (path === '/library') return { name: 'library' };
  if (path === '/sign-in') return { name: 'sign_in' };
  if (path === '/check-email') return { name: 'check_email' };
  if (path === '/drafts') return { name: 'drafts' };
  if (path === '/paid') return { name: 'paid' };
  if (path === '/knowledge') return { name: 'knowledge' };
  const kb = /^\/knowledge\/([a-z]+)$/.exec(path);
  if (kb) return { name: 'knowledge', tab: kb[1] };
  const m = /^\/(analysis|library)\/([^/]+)$/.exec(path);
  if (m && m[2]) {
    try {
      const id = decodeURIComponent(m[2]);
      return m[1] === 'analysis' ? { name: 'analysis', id } : { name: 'entry', id };
    } catch {
      return { name: 'not_found', path };
    }
  }
  return { name: 'not_found', path };
}

export type View = 'step' | 'summary' | 'full';
export const VIEWS: readonly View[] = ['step', 'summary', 'full'];

/** The reading mode in an address. Step by step is the default for a returning visitor (M2 step 8.2). */
export function viewFrom(search: string): View {
  const v = new URLSearchParams(search).get('view');
  return VIEWS.includes(v as View) ? (v as View) : 'step';
}

/** The same search string with one parameter set, keeping the others (such as ?fixture=). */
export function withParam(search: string, key: string, value: string | null): string {
  const p = new URLSearchParams(search);
  if (value === null) p.delete(key);
  else p.set(key, value);
  const s = p.toString();
  return s ? '?' + s : '';
}

const listeners = new Set<() => void>();

export function navigate(to: string, options: { replace?: boolean } = {}): void {
  if (options.replace) window.history.replaceState(null, '', to);
  else window.history.pushState(null, '', to);
  listeners.forEach((l) => l());
}

export interface Location {
  pathname: string;
  search: string;
}

function current(): Location {
  return { pathname: window.location.pathname, search: window.location.search };
}

export function useLocation(): Location {
  const [loc, setLoc] = useState<Location>(current);
  useEffect(() => {
    const update = () => setLoc(current());
    listeners.add(update);
    window.addEventListener('popstate', update);
    return () => {
      listeners.delete(update);
      window.removeEventListener('popstate', update);
    };
  }, []);
  return loc;
}
