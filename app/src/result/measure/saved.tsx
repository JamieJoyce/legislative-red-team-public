// Amendments kept on the reader's account (roadmap M2 step 7: "Accepted amendments and notes are
// saved to the user's account, not the browser"). When a reader is signed in, the amendments the
// server drafted for them and the ones they accepted come from their account, so they follow the
// reader to another browser. A reader who is not signed in keeps both in this browser, as before.
// The server keeps a drafted amendment when it drafts it (api/web.py, api/saved.py); the app
// sends only which ones the reader accepted.

import { createContext, useContext, useEffect, useRef, useState, type ReactNode } from 'react';
import type { SavedOnAccount } from '../../api/client';
import type { Accepted } from '../vmText';

/** The account's copy of one analysis's amendments, bound to that analysis. */
export interface SavedFns {
  load(): Promise<SavedOnAccount | null>;
  saveAccepted(accepted: Accepted): Promise<void>;
}

export interface Shelf {
  /** What the account holds; null until it is read, or when no one is signed in. */
  loaded: SavedOnAccount | null;
  /**
   * The account's accepted amendments as they stand now, kept above the reading level's key so a
   * new level shows the latest choice; null until read, or when the account has never held one.
   */
  accepted: Accepted | null;
  saved?: SavedFns;
  /** Keep a choice on the account. A choice made before the account is read is sent once it is. */
  saveAccepted?(next: Accepted): void;
}

const ShelfContext = createContext<Shelf>({ loaded: null, accepted: null });

export function useShelf(): Shelf {
  return useContext(ShelfContext);
}

/** Read the account's copy once per analysis. A failed read leaves the browser's copy in use. */
export function useLoadShelf(saved?: SavedFns): Shelf {
  const [loaded, setLoaded] = useState<SavedOnAccount | null>(null);
  const [accepted, setAccepted] = useState<Accepted | null>(null);
  // Whether the account has been read, and the reader's choice made before it was.
  const read = useRef(false);
  const early = useRef<Accepted | undefined>(undefined);
  // Saves go one at a time and only the latest waiting choice is sent, so an older choice never
  // reaches the server after a newer one.
  const waiting = useRef<Accepted | undefined>(undefined);
  const sending = useRef(false);
  const send = (fns: SavedFns, next: Accepted) => {
    waiting.current = next;
    if (sending.current) return;
    sending.current = true;
    void (async () => {
      while (waiting.current !== undefined) {
        const n = waiting.current;
        waiting.current = undefined;
        // A failed save leaves this browser's copy; the next choice sends the whole set again.
        await fns.saveAccepted(n).catch(() => undefined);
      }
      sending.current = false;
    })();
  };
  useEffect(() => {
    setLoaded(null);
    setAccepted(null);
    read.current = false;
    early.current = undefined;
    if (!saved) return;
    let alive = true;
    saved.load().then(
      (v) => {
        if (!alive) return;
        read.current = true;
        const chosen = early.current;
        early.current = undefined;
        if (v && chosen !== undefined) {
          // The reader chose while the account was being read: their choice is the newest.
          setAccepted(chosen);
          send(saved, chosen);
        } else {
          setAccepted(v?.accepted ?? null);
        }
        setLoaded(v);
      },
      () => {
        // Unreachable server: what this browser holds stays in use.
      },
    );
    return () => {
      alive = false;
    };
  }, [saved]);
  const saveAccepted = (next: Accepted) => {
    if (!saved) return;
    if (!read.current) {
      early.current = next;
      return;
    }
    if (!loaded) return;
    setAccepted(next);
    send(saved, next);
  };
  return { loaded, accepted, saved, saveAccepted };
}

export function ShelfProvider({ value, children }: { value: Shelf; children: ReactNode }) {
  return <ShelfContext.Provider value={value}>{children}</ShelfContext.Provider>;
}
