// Small pieces the result views share: source links, glossed text, tags, a copy button and the
// accepted amendments, kept in the browser and, for a signed-in reader, on their account.

import { useEffect, useRef, useState, type ReactNode } from 'react';
import type { Register } from '../../api/types';
import { KIND_WORDS, SEV_WORDS, type Source, type VFinding } from '../vm';
import { glossPieces, type Accepted } from '../vmText';
import type { Shelf } from './saved';

/** demo links(): each source a link when it has an address. */
export function Links({ s }: { s: Source[] }) {
  if (!s.length) return null;
  return (
    <div className="src">
      {s.map((x, i) =>
        x.u ? (
          <a key={i} href={x.u} target="_blank" rel="noopener noreferrer">
            {x.l || x.u}
          </a>
        ) : (
          <span key={i}>{x.l}</span>
        ),
      )}
    </div>
  );
}

/** demo gloss(): the first use of each glossary term is underlined and carries its meaning. */
export function Gloss({ text }: { text: string }) {
  return (
    <>
      {glossPieces(text).map((p, i) =>
        p.meaning ? (
          <abbr key={i} title={p.meaning}>
            {p.text}
          </abbr>
        ) : (
          <span key={i}>{p.text}</span>
        ),
      )}
    </>
  );
}

export function SevTag({ f, register }: { f: VFinding; register: Register }) {
  return <span className={'sevtag ' + f.sev}>{SEV_WORDS[register][f.sev]}</span>;
}

export function KindTag({ f, register }: { f: VFinding; register: Register }) {
  return <span className={'kindtag k-' + f.kind}>{KIND_WORDS[register][f.kind]}</span>;
}

/** A segmented control: one of a few choices, each a pressed or unpressed button. */
export function Seg<T extends string>({
  label,
  value,
  options,
  onChange,
  hidden,
}: {
  label: string;
  value: T;
  options: [T, string][];
  onChange: (v: T) => void;
  hidden?: boolean;
}) {
  return (
    <span className="seg" role="group" aria-label={label} hidden={hidden}>
      {options.map(([k, words]) => (
        <button key={k} type="button" aria-pressed={value === k} onClick={() => onChange(k)}>
          {words}
        </button>
      ))}
    </span>
  );
}

/** demo copyText(): copies, says "Copied" for a moment, and offers the text to select when it cannot. */
export function CopyButton({ text, children, primary }: { text: string; children: ReactNode; primary?: boolean }) {
  const [done, setDone] = useState(false);
  const [fallback, setFallback] = useState(false);
  const area = useRef<HTMLTextAreaElement | null>(null);
  useEffect(() => {
    if (!done) return;
    const t = window.setTimeout(() => setDone(false), 1400);
    return () => window.clearTimeout(t);
  }, [done]);
  useEffect(() => {
    if (fallback && area.current) {
      area.current.focus();
      area.current.select();
    }
  }, [fallback]);
  const copy = () => {
    try {
      const p = navigator.clipboard?.writeText(text);
      if (!p) throw new Error('no clipboard');
      p.then(
        () => setDone(true),
        () => setFallback(true),
      );
    } catch {
      setFallback(true);
    }
  };
  return (
    <>
      <button type="button" className={'btn' + (primary ? ' primary' : '')} onClick={copy}>
        {done ? 'Copied' : children}
      </button>
      {fallback ? (
        <label className="f copy-fallback">
          Select and copy
          <textarea ref={area} readOnly value={text} />
        </label>
      ) : null}
    </>
  );
}

// ---- accepted amendments, kept in this browser (demo: localStorage lrt.acc) and on a signed-in
// reader's account (saved.tsx)

const ACC_KEY = 'lrt-app.acc';

function readAll(): Record<string, Accepted> {
  try {
    const raw = window.localStorage.getItem(ACC_KEY);
    const v = raw ? (JSON.parse(raw) as unknown) : null;
    return v && typeof v === 'object' ? (v as Record<string, Accepted>) : {};
  } catch {
    return {};
  }
}

function keepHere(id: string, next: Accepted) {
  try {
    const all = readAll();
    all[id] = next;
    window.localStorage.setItem(ACC_KEY, JSON.stringify(all));
  } catch {
    // Without storage the choice lasts until the page is closed.
  }
}

/**
 * The accepted amendments of one analysis. With a signed-in reader (`shelf.loaded` set) they are
 * kept on the account too (M2 step 7): the account's choice wins, and a browser's earlier choice
 * is sent up only when the account has never held one for this analysis. The account's current
 * choice lives on the shelf, above the reading level's key, so changing the level keeps it.
 */
export function useAccepted(id: string, shelf?: Shelf): [Accepted, (next: Accepted) => void] {
  const [acc, setAcc] = useState<Accepted>(() => readAll()[id] ?? {});
  useEffect(() => setAcc(readAll()[id] ?? {}), [id]);
  const loaded = shelf?.loaded ?? null;
  const onAccount = shelf?.accepted ?? null;
  const save = shelf?.saveAccepted;
  useEffect(() => {
    if (!loaded) return;
    if (onAccount) {
      setAcc(onAccount);
      keepHere(id, onAccount);
      return;
    }
    const here = readAll()[id] ?? {};
    if (save && Object.keys(here).length) save(here);
    // `save` is a new function each render; the account's state decides when this runs.
  }, [id, loaded, onAccount]);
  const set = (next: Accepted) => {
    setAcc(next);
    keepHere(id, next);
    // Kept in this browser whatever happens; the shelf sends it to a signed-in reader's account.
    save?.(next);
  };
  return [acc, set];
}
