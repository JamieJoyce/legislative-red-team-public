// The guided tour, in the tool (roadmap M2 step 8.1; D188). It runs over the tool's own bill
// screen for the demo's Epstein Files Transparency Act example, pressing the page's own buttons
// before each step as a reader would, and lighting up what the step is about, as the demo's tour
// did. The step is kept in the address (?tour=n), so a reload resumes it. Finishing or skipping
// returns to the front page (D182).
//
// Keys, as on the demo: the right arrow is Next, the left arrow is Back, Escape skips.

import { useCallback, useEffect, useLayoutEffect, useRef, useState } from 'react';
import { navigate } from '../router';
import { STEPS, TOTAL, TOUR_ENTRY, type Press } from './steps';
import './tour.css';

/** The address that starts the tour at its first step. */
export const TOUR_START = `${TOUR_ENTRY}?view=full&tour=2`;

/** The step a ?tour= value names, as an index into STEPS, or -1 for none. */
export function stepIndex(search: string): number {
  const n = Number(new URLSearchParams(search).get('tour'));
  return STEPS.findIndex((s) => s.n === n);
}

function find(p: Press): HTMLElement | null {
  if ('id' in p) return document.getElementById(p.id);
  const group = document.querySelector(`[role="group"][aria-label="${p.group}"]`);
  if (!group) return null;
  return (
    Array.from(group.querySelectorAll<HTMLElement>('button')).find((b) =>
      (b.textContent ?? '').trim().startsWith(p.button),
    ) ?? null
  );
}

const frame = () => new Promise<void>((r) => requestAnimationFrame(() => r()));

/** Press each control in turn, waiting for the page to draw it (up to about a second each). */
async function pressAll(presses: Press[], live: () => boolean): Promise<void> {
  for (const p of presses) {
    let el: HTMLElement | null = null;
    for (let i = 0; i < 60 && live(); i++) {
      el = find(p);
      if (el) break;
      await frame();
    }
    if (!live()) return;
    // A control the page does not draw at this size (the Text and Analysis switch is for small
    // screens) is skipped, as the demo's tour skipped what was not on screen.
    if (el && el.getAttribute('aria-pressed') !== 'true' && el.getAttribute('aria-selected') !== 'true') el.click();
    await frame();
  }
}

interface Box {
  top: number;
  left: number;
  width: number;
  height: number;
}

function place(sel: string | null): Box | null {
  const t = sel ? document.querySelector(sel) : null;
  if (!t) return null;
  const r = t.getBoundingClientRect();
  if (!r.width) return null;
  const W = window.innerWidth;
  const H = window.innerHeight;
  const p = 6;
  const top = Math.max(4, r.top - p);
  const left = Math.max(4, r.left - p);
  return { top, left, width: Math.min(W - 8, r.width + 2 * p), height: Math.min(H - 8 - top, r.height + 2 * p) };
}

export function Tour({ index }: { index: number }) {
  const step = STEPS[index];
  const [box, setBox] = useState<Box | null>(null);
  const [ready, setReady] = useState(false);
  // Until the first stop is placed, nothing slides: the card and the light appear where they
  // belong instead of gliding in from the middle of the screen. Between stops they glide.
  const [placed, setPlaced] = useState(false);
  const card = useRef<HTMLDivElement>(null);
  const [cardAt, setCardAt] = useState<{ top: number; left: number }>({ top: 16, left: 12 });

  const go = useCallback((i: number) => {
    if (i < 0) return;
    if (i >= STEPS.length) {
      navigate('/');
      return;
    }
    const p = new URLSearchParams(window.location.search);
    p.set('tour', String(STEPS[i]!.n));
    navigate(`${window.location.pathname}?${p.toString()}`, { replace: true });
  }, []);
  const end = useCallback(() => navigate('/'), []);

  // Press what the step needs, then point at it.
  useEffect(() => {
    let alive = true;
    setReady(false);
    void pressAll(step?.press ?? [], () => alive).then(async () => {
      if (!alive || !step) return;
      const t = step.at ? document.querySelector(step.at) : null;
      t?.scrollIntoView?.({ block: 'nearest', inline: 'center' });
      await frame();
      if (!alive) return;
      setBox(place(step.at));
      setReady(true);
      await frame();
      await frame();
      if (alive) setPlaced(true);
    });
    return () => {
      alive = false;
    };
  }, [step]);

  // Keep the light on the target as the window changes.
  useEffect(() => {
    const again = () => setBox(place(step?.at ?? null));
    window.addEventListener('resize', again);
    window.addEventListener('scroll', again, true);
    return () => {
      window.removeEventListener('resize', again);
      window.removeEventListener('scroll', again, true);
    };
  }, [step]);

  // Put the card below what is lit, or above it, or in the middle when nothing is.
  useLayoutEffect(() => {
    const W = window.innerWidth;
    const H = window.innerHeight;
    const ch = card.current?.offsetHeight || 190;
    const cw = Math.min(340, W - 24);
    if (!box) {
      setCardAt({ top: Math.max(16, H / 2 - ch / 2), left: Math.max(12, W / 2 - cw / 2) });
      return;
    }
    const below = box.top + box.height + 14;
    const top = below + ch < H - 8 ? below : box.top - ch - 14 > 8 ? box.top - ch - 14 : Math.max(8, H - ch - 12);
    setCardAt({ top, left: Math.max(12, Math.min(W - cw - 12, box.left + box.width / 2 - cw / 2)) });
  }, [box, ready]);

  useEffect(() => {
    if (ready) card.current?.querySelector<HTMLButtonElement>('[data-next]')?.focus({ preventScroll: true });
  }, [ready, index]);

  useEffect(() => {
    const key = (e: KeyboardEvent) => {
      if (e.key === 'Escape') end();
      else if (e.key === 'ArrowRight') {
        e.preventDefault();
        e.stopPropagation();
        go(index + 1);
      } else if (e.key === 'ArrowLeft') {
        e.preventDefault();
        e.stopPropagation();
        go(index - 1);
      }
    };
    document.addEventListener('keydown', key, true);
    return () => document.removeEventListener('keydown', key, true);
  }, [index, go, end]);

  if (!step) return null;
  const last = index === STEPS.length - 1;
  return (
    <div className={placed ? 'tour' : 'tour still'}>
      <div className="tblock" />
      <div
        className="thole"
        style={box ? { ...box, opacity: 1 } : { top: '50%', left: '50%', width: 0, height: 0, opacity: 0 }}
      />
      <div className="tcard" ref={card} role="dialog" aria-modal="true" aria-label="Guided tour"
        style={ready || placed ? cardAt : { ...cardAt, visibility: 'hidden' }}
      >
        <p className="tk">
          {step.n} of {TOTAL}
        </p>
        <h2 aria-live="polite">{step.title}</h2>
        <p>{step.text}</p>
        <div className="trow">
          <button type="button" className="tbtn" onClick={end}>
            {last ? 'Close' : 'Skip the tour'}
          </button>
          <span className="tsp" />
          {index > 0 ? (
            <button type="button" className="tbtn" onClick={() => go(index - 1)}>
              Back
            </button>
          ) : null}
          <button type="button" className="tbtn pri" data-next onClick={() => go(index + 1)}>
            {last ? 'Finish' : 'Next'}
          </button>
        </div>
      </div>
    </div>
  );
}
