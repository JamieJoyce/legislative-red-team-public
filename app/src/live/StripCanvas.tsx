// The strip, drawn on a canvas at the screen's pixel density.
//
// Sections not yet reviewed are dark, reviewed ones lighter, ones in review warm. Each tick is a
// stem and a head: hollow while running, filled with its severity color at the end when it
// passed, left hollow when it was set aside. New ticks land with a short ripple. The bar sweeps
// while the skeptic runs and shimmers while the writing step runs. With reduced motion there is
// no ripple, sweep or shimmer, and nothing animates.

import { useEffect, useMemo, useRef, useState } from 'react';
import type { Section, Severity } from '../api/types';
import type { SectionStatus } from './reducer';
import { tokens } from '../../design/tokens';
import { hashFraction, layoutStrip, leadX, pathAtX, xForChar, type StripLayout } from './stripLayout';

export interface Tick {
  id: string;
  /** Placed at its section's zone, or the last zone for `measure`. */
  path?: string;
  /** Or placed at a character of the text, for a finding in a stored result. */
  char?: number | null;
  /** Filled with this severity, or hollow when null. */
  severity: Severity | null;
}

export interface StripProps {
  sections: Section[];
  characters: number;
  sectionStatus: Record<string, SectionStatus>;
  /** Whether the whole-measure zone has been reviewed. */
  measureRead: boolean;
  ticks: Tick[];
  motion: 'none' | 'sweep' | 'shimmer' | 'search';
  complete: boolean;
  reducedMotion: boolean;
  label: string;
  onPick?: (path: string) => void;
}

const HEIGHT = 64;
const BAR_Y = 38;
const BAR_H = 14;
const RIPPLE_MS = 1400;

function cssVar(el: Element, name: string, fallback: string): string {
  try {
    const v = getComputedStyle(el).getPropertyValue(name).trim();
    return v || fallback;
  } catch {
    return fallback;
  }
}

// Fallbacks when a custom property cannot be read: the dark theme's own token values.
const DARK = tokens.themes.dark;

const SEVERITY_VAR: Record<Severity, string> = {
  critical: '--status-defect',
  significant: '--status-risk',
  minor: '--status-notice',
};

/** A token color with a new opacity, for gradients. Hex and rgb() or rgba() are understood. */
export function withAlpha(color: string, alpha: number): string {
  const c = color.trim();
  const hex = /^#([0-9a-f]{3}|[0-9a-f]{6})$/i.exec(c);
  if (hex && hex[1]) {
    let h = hex[1];
    if (h.length === 3) h = h.split('').map((x) => x + x).join('');
    const n = parseInt(h, 16);
    return 'rgba(' + ((n >> 16) & 255) + ',' + ((n >> 8) & 255) + ',' + (n & 255) + ',' + alpha + ')';
  }
  const rgb = /^rgba?\(\s*([\d.]+)\s*,\s*([\d.]+)\s*,\s*([\d.]+)/i.exec(c);
  if (rgb) return 'rgba(' + rgb[1] + ',' + rgb[2] + ',' + rgb[3] + ',' + alpha + ')';
  return c;
}

export function tickX(layout: StripLayout, tick: Tick): number {
  if (typeof tick.char === 'number') return xForChar(layout, tick.char);
  return leadX(layout, { id: tick.id, path: tick.path ?? 'measure' });
}

export function StripCanvas(props: StripProps) {
  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const [width, setWidth] = useState(0);
  const ripples = useRef<{ id: string; at: number }[]>([]);
  const seen = useRef<Set<string> | null>(null);
  const mountedAt = useRef<number>(typeof performance !== 'undefined' ? performance.now() : 0);
  const propsRef = useRef(props);
  propsRef.current = props;

  const layout = useMemo(
    () => layoutStrip(props.sections, props.characters, width),
    [props.sections, props.characters, width],
  );
  const layoutRef = useRef(layout);
  layoutRef.current = layout;

  // Follow the canvas's own width.
  useEffect(() => {
    const el = canvasRef.current;
    if (!el) return;
    const measure = () => setWidth(el.clientWidth);
    measure();
    if (typeof ResizeObserver === 'undefined') {
      window.addEventListener('resize', measure);
      return () => window.removeEventListener('resize', measure);
    }
    const ro = new ResizeObserver(measure);
    ro.observe(el);
    return () => ro.disconnect();
  }, []);

  // Ripples for ticks that are new since the last render, but not for the first batch: a viewer
  // who joins late receives every tick at once, and those did not just land.
  useEffect(() => {
    const ids = props.ticks.map((t) => t.id);
    if (seen.current === null) {
      seen.current = new Set(ids);
      return;
    }
    const now = performance.now();
    const settled = now - mountedAt.current > 400;
    for (const id of ids) {
      if (!seen.current.has(id)) {
        seen.current.add(id);
        if (settled && !props.reducedMotion) ripples.current.push({ id, at: now });
      }
    }
  }, [props.ticks, props.reducedMotion]);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas || !width) return;
    let ctx: CanvasRenderingContext2D | null = null;
    try {
      ctx = canvas.getContext('2d');
    } catch {
      ctx = null;
    }
    if (!ctx) return;
    const dpr = Math.min(2, window.devicePixelRatio || 1);
    canvas.width = Math.round(width * dpr);
    canvas.height = Math.round(HEIGHT * dpr);
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    const c = ctx;

    let frame = 0;
    const draw = (now: number) => {
      const p = propsRef.current;
      const L = layoutRef.current;
      const col = {
        unread: cssVar(canvas, '--ground-fill', DARK.ground.fill),
        read: cssVar(canvas, '--ground-fg2', DARK.ground.fg2),
        reading: cssVar(canvas, '--status-tag-bg', DARK['status-color']['tag-bg']),
        done: cssVar(canvas, '--ground-support', DARK.ground.support),
        fg: cssVar(canvas, '--ground-fg', DARK.ground.fg),
        rule: cssVar(canvas, '--ground-rule', DARK.ground.rule),
        bg: cssVar(canvas, '--ground-bg', DARK.ground.bg),
      };
      c.clearRect(0, 0, width, HEIGHT);

      // The bar: the whole text, then each section by its state.
      c.fillStyle = col.unread;
      c.fillRect(0, BAR_Y, L.textWidth, BAR_H);
      for (const z of L.sections) {
        const w = z.x1 - z.x0;
        if (w <= 0) continue;
        const st = p.sectionStatus[z.path] ?? 'unread';
        if (p.complete) {
          c.fillStyle = col.done;
        } else if (st === 'reading') {
          c.fillStyle = col.reading;
        } else if (st === 'read') {
          c.globalAlpha = 0.45;
          c.fillStyle = col.read;
        } else {
          continue;
        }
        c.fillRect(z.x0, BAR_Y, Math.max(1, w), BAR_H);
        c.globalAlpha = 1;
      }
      // Section boundaries.
      c.fillStyle = col.rule;
      for (const z of L.sections) {
        if (z.x1 > z.x0 && !z.path.includes('/')) c.fillRect(Math.round(z.x0), BAR_Y - 4, 1, BAR_H + 8);
      }
      // The last zone: across the whole bill.
      const mw = L.measure.x1 - L.measure.x0;
      if (mw > 0) {
        if (p.complete) c.fillStyle = col.done;
        else if (p.measureRead) {
          c.globalAlpha = 0.45;
          c.fillStyle = col.read;
        } else c.fillStyle = col.unread;
        c.fillRect(L.measure.x0, BAR_Y, mw, BAR_H);
        c.globalAlpha = 1;
      }

      const moving = !p.reducedMotion && !p.complete;
      if (moving && p.motion === 'sweep') {
        const sx = ((now % 2400) / 2400) * width;
        const g = c.createLinearGradient(sx - 60, 0, sx + 6, 0);
        g.addColorStop(0, withAlpha(col.fg, 0));
        g.addColorStop(1, withAlpha(col.fg, 0.85));
        c.fillStyle = g;
        c.fillRect(Math.max(0, sx - 60), BAR_Y - 3, 66, BAR_H + 6);
      }
      if (moving && p.motion === 'shimmer') {
        const q = ((now % 2400) / 2400) * width;
        const g = c.createLinearGradient(q - 120, 0, q + 120, 0);
        g.addColorStop(0, withAlpha(col.done, 0));
        g.addColorStop(0.5, withAlpha(col.done, 0.4));
        g.addColorStop(1, withAlpha(col.done, 0));
        c.fillStyle = g;
        c.fillRect(0, BAR_Y, width, BAR_H);
      }

      // Research: a soft light moving back and forth along the bar, as if looking things up (D131).
      if (moving && p.motion === 'search') {
        const phase = (now % 4000) / 4000;
        const q = (phase < 0.5 ? phase * 2 : 2 - phase * 2) * width;
        const g = c.createLinearGradient(q - 90, 0, q + 90, 0);
        g.addColorStop(0, withAlpha(col.fg, 0));
        g.addColorStop(0.5, withAlpha(col.fg, 0.5));
        g.addColorStop(1, withAlpha(col.fg, 0));
        c.fillStyle = g;
        c.fillRect(Math.max(0, q - 90), BAR_Y - 2, 180, BAR_H + 4);
      }

      // Ticks: hollow, or filled with severity at the end.
      for (const t of p.ticks) {
        const x = Math.round(tickX(L, t)) + 0.5;
        const y = 9 + hashFraction(t.id + '/lane') * 16;
        c.strokeStyle = col.rule;
        c.lineWidth = 1;
        c.beginPath();
        c.moveTo(x, BAR_Y - 1);
        c.lineTo(x, y + 4);
        c.stroke();
        c.beginPath();
        c.arc(x, y, 4, 0, Math.PI * 2);
        c.fillStyle = t.severity ? cssVar(canvas, SEVERITY_VAR[t.severity], col.fg) : col.bg;
        c.fill();
        c.strokeStyle = col.fg;
        c.lineWidth = 1.5;
        c.stroke();
      }

      // Ripples where ticks just landed.
      ripples.current = ripples.current.filter((r) => {
        const a = (now - r.at) / RIPPLE_MS;
        if (a > 1 || p.reducedMotion) return false;
        const t = p.ticks.find((k) => k.id === r.id);
        if (!t) return false;
        const x = tickX(L, t);
        const y = 9 + hashFraction(t.id + '/lane') * 16;
        c.beginPath();
        c.arc(x, y, 4 + a * 18, 0, Math.PI * 2);
        c.globalAlpha = 1 - a;
        c.strokeStyle = col.reading;
        c.lineWidth = 2;
        c.stroke();
        c.globalAlpha = 1;
        return true;
      });

      const keepGoing =
        !p.reducedMotion && (ripples.current.length > 0 || (!p.complete && p.motion !== 'none'));
      if (keepGoing) frame = requestAnimationFrame(draw);
      else frame = 0;
    };
    frame = requestAnimationFrame(draw);
    return () => {
      if (frame) cancelAnimationFrame(frame);
    };
  }, [
    width,
    props.ticks,
    props.sectionStatus,
    props.motion,
    props.complete,
    props.reducedMotion,
    props.measureRead,
    layout,
  ]);

  function onClick(e: React.MouseEvent<HTMLCanvasElement>) {
    if (!props.onPick || !canvasRef.current) return;
    const r = canvasRef.current.getBoundingClientRect();
    const path = pathAtX(layout, e.clientX - r.left);
    if (path) props.onPick(path);
  }

  return (
    <canvas
      ref={canvasRef}
      className="strip-canvas"
      style={{ height: HEIGHT }}
      role="img"
      aria-label={props.label}
      onClick={onClick}
    />
  );
}
