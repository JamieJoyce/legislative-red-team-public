// The API client, from docs/spec-live-analysis.md and api/web.py.
//
//   POST /analyses                start a run, from text, a link or a bill number
//   GET  /analyses/{id}           a running run, or its result once done
//   GET  /analyses/{id}/events    the live stream, while it runs (410 after)
//   POST /analyses/{id}/library   give or take back consent for the example library (D105)
//   POST /analyses/{id}/findings/{finding_id}/amendments
//                                 ask for an amendment on a finding of a finished analysis (D108)
//   GET  /library                 the example library
//   GET  /library/{id}            one entry, output only
//   GET  /figures                 the figures the front page states, counted from the data
//   GET  /knowledge               the Knowledge base page's material (api/knowledge_page.py)
//
// The stream is read with EventSource. When the connection drops, the browser reconnects
// by itself and sends Last-Event-ID, and the server sends only what was missed.

import {
  EVENT_TYPES,
  type CheckoutReply,
  type CreatedReply,
  type Figures,
  type Knowledge,
  type LibraryEntry,
  type LibraryEntrySummary,
  type LibraryState,
  type NewAnalysis,
  type QuoteReply,
  type RunReply,
  type RunState,
  type StreamEvent,
} from './types';

export const DEFAULT_API_BASE = 'http://127.0.0.1:8787';

export function apiBase(): string {
  const fromEnv = import.meta.env.VITE_API_BASE as string | undefined;
  return (fromEnv && fromEnv.trim()) || DEFAULT_API_BASE;
}

/** An error the API answered with, carrying its status and its own message. */
export class ApiError extends Error {
  status: number;
  body: unknown;
  constructor(status: number, message: string, body: unknown) {
    super(message);
    this.name = 'ApiError';
    this.status = status;
    this.body = body;
  }
}

export interface StreamHandlers {
  onEvent: (event: StreamEvent) => void;
  /** The stream has stopped for good without a done or failed event, for example a 410. */
  onClosed: () => void;
}

/** What the screens need from a server. The development fixture implements it too. */
export interface AnalysisSource {
  create(input: NewAnalysis): Promise<CreatedReply>;
  get(id: string): Promise<RunReply>;
  subscribe(id: string, handlers: StreamHandlers): () => void;
  /** Give (true) or take back (false) leave to put a run in the example library. */
  consent?(id: string, consent: boolean): Promise<{ library?: LibraryState }>;
  /**
   * Ask for an amendment on one finding of a finished analysis, with the reader's own fix or
   * none. Resolves to the server's reply, drafted or held (result/amend.ts reads it).
   */
  amend?(id: string, findingId: string, fix?: string): Promise<unknown>;
  /** The example library, newest first. */
  library?(): Promise<LibraryEntrySummary[]>;
  /** One entry of the example library. */
  libraryEntry?(id: string): Promise<LibraryEntry>;
  /** The front page's figures, counted by the server (api/figures.py). */
  figures?(): Promise<Figures>;
  /** The Knowledge base page's material, read from the tool's own files (api/knowledge_page.py). */
  knowledge?(): Promise<Knowledge>;
  /** The price of a new analysis, when paying at checkout is switched on (D194). */
  quote?(input: NewAnalysis): Promise<QuoteReply>;
  /** Stripe's payment page for one checkout: the address to send the reader to. */
  pay?(checkout: string): Promise<{ url: string }>;
  /** Where a checkout stands, after the reader comes back from Stripe. */
  checkout?(checkout: string): Promise<CheckoutReply>;
  /** Shown on screen when the source is not the real server. */
  label?: string;
  /** Accounts (roadmap M2 step 7, D167 to D169). The fixture has none. */
  account?: AccountApi;
  /** A signed-in reader's amendments on one analysis, kept on their account (M2 step 7). */
  saved?: SavedApi;
}

/** What one analysis has saved on the reader's account. */
export interface SavedOnAccount {
  /** Each amendment the server drafted for this reader, as the server answered it. */
  drafted: { finding_id: string; reply: unknown }[];
  /** The amendments this reader accepted; null when they have never saved a choice here. */
  accepted: Record<string, true> | null;
}

export interface SavedApi {
  /** What is saved, or null when no one is signed in on this browser. */
  load(id: string): Promise<SavedOnAccount | null>;
  /** Replace the accepted amendments kept on the account. */
  saveAccepted(id: string, accepted: Record<string, true>): Promise<void>;
}

/** A reader's own analysis, as "My drafts" lists it (D169). */
export interface Draft {
  id: string;
  title: string;
  state: RunState;
  /** Seconds since 1970, when it was started. */
  started: number;
  /** Seconds since 1970, when it finished; null while it runs. */
  finished?: number | null;
  library?: LibraryState;
}

/** Signing in with an emailed link. The browser keeps the session in a cookie scripts cannot read. */
export interface AccountApi {
  /** Who is signed in on this browser, or null. */
  whoami(): Promise<{ email: string } | null>;
  /** Email a sign-in link; `next` is where to return afterwards. */
  requestLink(email: string, next: string): Promise<{ email: string; minutes: number }>;
  /** Open an emailed link: signs this browser in. */
  verify(token: string): Promise<{ email: string; next: string }>;
  signOut(): Promise<void>;
  drafts(): Promise<Draft[]>;
  /** Drafts other people shared with this reader (D175). */
  sharedWithMe(): Promise<SharedDraft[]>;
  /** Who the reader's own private draft is shared with. */
  shares(id: string): Promise<ShareList>;
  /** Share it with one email; `told` is false when the email to them could not be sent. */
  share(id: string, email: string): Promise<ShareList & { told: boolean | null }>;
  /** Take one person's access back. */
  unshare(id: string, email: string): Promise<ShareList>;
}

/** A draft someone shared with this reader (D175). */
export interface SharedDraft {
  id: string;
  title: string;
  state: RunState;
  /** Seconds since 1970, when it was shared. */
  added: number;
}

export interface ShareList {
  shared_with: { email: string; added: number }[];
}

/** Turn an error reply into one plain sentence. The server sends {error: "..."}. */
export function messageFrom(status: number, body: unknown): string {
  if (body && typeof body === 'object') {
    const b = body as Record<string, unknown>;
    for (const key of ['error', 'message', 'detail']) {
      const v = b[key];
      if (typeof v === 'string' && v.trim()) return v;
    }
  }
  if (status === 404) return 'There is no analysis at this address.';
  if (status >= 500) return 'The server could not do this just now.';
  return 'The request was refused (status ' + status + ').';
}

async function readJson(response: Response): Promise<unknown> {
  const text = await response.text();
  if (!text) return null;
  try {
    return JSON.parse(text);
  } catch {
    return text;
  }
}

/** Parse one SSE data field into a stream event. Returns null when it is not JSON. */
export function parseEvent(type: string, raw: string): StreamEvent | null {
  try {
    return { type, data: JSON.parse(raw) as unknown };
  } catch {
    return null;
  }
}

/** The terminal events. After either one the stream is closed so the browser does not reconnect. */
export function isTerminal(type: string): boolean {
  return type === 'done' || type === 'failed';
}

type EventSourceLike = Pick<EventSource, 'addEventListener' | 'close' | 'readyState'> & {
  onerror: ((this: EventSource, ev: Event) => unknown) | null;
};

export interface HttpSourceOptions {
  base?: string;
  fetchImpl?: typeof fetch;
  makeEventSource?: (url: string) => EventSourceLike;
}

/** The JSON body of a new analysis, the same for starting one and for pricing it. */
function requestBody(input: NewAnalysis): Record<string, string | boolean> {
  const body: Record<string, string | boolean> = { register: input.register };
  if (input.research) body.research = input.research;
  if (input.text !== undefined) body.text = input.text;
  if (input.url !== undefined) body.url = input.url;
  if (input.bill !== undefined) body.bill = input.bill;
  if (input.library_consent) body.library_consent = true;
  return body;
}

export function httpSource(options: HttpSourceOptions = {}): AnalysisSource {
  const base = (options.base ?? apiBase()).replace(/\/+$/, '');
  const doFetch: typeof fetch = options.fetchImpl ?? ((...args) => fetch(...args));
  // The sign-in cookie goes with every request and stream: a draft is opened only by its owner.
  const makeEventSource =
    options.makeEventSource ?? ((url: string) => new EventSource(url, { withCredentials: true }) as EventSourceLike);

  async function call<T>(path: string, init?: RequestInit): Promise<T> {
    let response: Response;
    try {
      response = await doFetch(base + path, { credentials: 'include', ...init });
    } catch {
      throw new ApiError(0, 'The tool could not be reached. Check your internet connection and try again in a moment.', null);
    }
    const body = await readJson(response);
    if (!response.ok) throw new ApiError(response.status, messageFrom(response.status, body), body);
    return body as T;
  }

  return {
    create(input) {
      return call<CreatedReply>('/analyses', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(requestBody(input)),
      });
    },
    get(id) {
      return call<RunReply>('/analyses/' + encodeURIComponent(id));
    },
    quote(input) {
      return call<QuoteReply>('/quotes', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(requestBody(input)),
      });
    },
    pay(checkout) {
      return call<{ url: string }>('/quotes/' + encodeURIComponent(checkout) + '/pay', { method: 'POST' });
    },
    checkout(checkout) {
      return call<CheckoutReply>('/quotes/' + encodeURIComponent(checkout));
    },
    consent(id, consent) {
      return call<{ library?: LibraryState }>('/analyses/' + encodeURIComponent(id) + '/library', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ consent }),
      });
    },
    amend(id, findingId, fix = '') {
      // A finding id holds slashes (P04/sec2/a/1); the server takes them encoded as %2F.
      const path = '/analyses/' + encodeURIComponent(id) + '/findings/' + encodeURIComponent(findingId) + '/amendments';
      return call<unknown>(path, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(fix.trim() ? { fix: fix.trim() } : {}),
      });
    },
    async library() {
      const body = await call<{ entries?: LibraryEntrySummary[] }>('/library');
      return Array.isArray(body?.entries) ? body.entries : [];
    },
    libraryEntry(id) {
      return call<LibraryEntry>('/library/' + encodeURIComponent(id));
    },
    knowledge() {
      return call<Knowledge>('/knowledge');
    },
    figures() {
      return call<Figures>('/figures');
    },
    account: {
      async whoami() {
        try {
          return await call<{ email: string }>('/account');
        } catch (e) {
          if (e instanceof ApiError && e.status === 401) return null;
          throw e;
        }
      },
      requestLink(email, next) {
        return call<{ email: string; minutes: number }>('/account/sign-in', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ email, next }),
        });
      },
      verify(token) {
        return call<{ email: string; next: string }>('/account/verify', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ token }),
        });
      },
      async signOut() {
        await call<unknown>('/account/sign-out', { method: 'POST' });
      },
      async drafts() {
        const body = await call<{ drafts?: Draft[] }>('/account/drafts');
        return Array.isArray(body?.drafts) ? body.drafts : [];
      },
      async sharedWithMe() {
        const body = await call<{ shared?: SharedDraft[] }>('/account/drafts');
        return Array.isArray(body?.shared) ? body.shared : [];
      },
      shares(id) {
        return call<ShareList>('/analyses/' + encodeURIComponent(id) + '/shares');
      },
      share(id, email) {
        return call<ShareList & { told: boolean | null }>('/analyses/' + encodeURIComponent(id) + '/shares', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ email }),
        });
      },
      unshare(id, email) {
        return call<ShareList>('/analyses/' + encodeURIComponent(id) + '/shares/' + encodeURIComponent(email), {
          method: 'DELETE',
        });
      },
    },
    saved: {
      async load(id) {
        try {
          const body = await call<Partial<SavedOnAccount>>('/analyses/' + encodeURIComponent(id) + '/saved');
          let accepted: Record<string, true> | null = null;
          if (body?.accepted && typeof body.accepted === 'object') {
            accepted = {};
            for (const [k, v] of Object.entries(body.accepted)) if (v === true) accepted[k] = true;
          }
          return { drafted: Array.isArray(body?.drafted) ? body.drafted : [], accepted };
        } catch (e) {
          if (e instanceof ApiError && e.status === 401) return null;
          throw e;
        }
      },
      async saveAccepted(id, accepted) {
        await call<unknown>('/analyses/' + encodeURIComponent(id) + '/saved/accepted', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ accepted }),
        });
      },
    },
    subscribe(id, handlers) {
      const source = makeEventSource(base + '/analyses/' + encodeURIComponent(id) + '/events');
      let closed = false;
      const close = () => {
        if (closed) return;
        closed = true;
        source.close();
      };
      for (const type of EVENT_TYPES) {
        source.addEventListener(type, (e: Event) => {
          if (closed) return;
          const parsed = parseEvent(type, (e as MessageEvent<string>).data);
          if (!parsed) return;
          if (isTerminal(type)) close();
          handlers.onEvent(parsed);
        });
      }
      source.onerror = () => {
        // While the readyState is CONNECTING the browser is reconnecting by itself, with
        // Last-Event-ID. CLOSED means it gave up, which is what a 410 for a run that ended
        // while we were away looks like. The screen then asks for the run again.
        if (!closed && source.readyState === 2) {
          closed = true;
          handlers.onClosed();
        }
      };
      return close;
    },
  };
}
