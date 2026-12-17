// Where things go on the strip: the whole measure as one bar, each section as wide as its share
// of the characters, then a last zone for what is about the whole bill (spec section 5).
// Pure arithmetic, so it is tested without a canvas.

import type { Section } from '../api/types';
import { MEASURE_PATH } from './reducer';

export interface Zone {
  path: string;
  x0: number;
  x1: number;
}

export interface StripLayout {
  width: number;
  /** Where the measure's text ends on the strip. */
  textWidth: number;
  /** Characters the text part of the strip stands for. */
  total: number;
  sections: Zone[];
  /** The last zone: "across the whole bill". */
  measure: Zone;
}

export interface LayoutOptions {
  /** The share of the width given to the last zone. */
  measureShare?: number;
  /** The gap in pixels between the text and the last zone. */
  gap?: number;
}

export function layoutStrip(
  sections: Section[],
  characters: number,
  width: number,
  options: LayoutOptions = {},
): StripLayout {
  const share = options.measureShare ?? 0.06;
  const gap = options.gap ?? 4;
  const w = Math.max(0, width);
  const lastEnd = sections.reduce((m, s) => Math.max(m, s.char_end), 0);
  const total = Math.max(1, characters, lastEnd);
  const textWidth = w * (1 - share);
  const at = (c: number) => (Math.min(Math.max(c, 0), total) / total) * textWidth;
  return {
    width: w,
    textWidth,
    total,
    sections: sections.map((s) => ({ path: s.path, x0: at(s.char_start), x1: at(s.char_end) })),
    measure: { path: MEASURE_PATH, x0: Math.min(w, textWidth + gap), x1: w },
  };
}

/** The x position of a character of the normalized text. */
export function xForChar(layout: StripLayout, char: number): number {
  const c = Math.min(Math.max(char, 0), layout.total);
  return (c / layout.total) * layout.textWidth;
}

/**
 * The section a lead's path names. An exact match first; then the deepest section the path sits
 * inside (sec2/a/1 inside sec2/a); then the first section inside the path (sec2 holding sec2/a).
 */
export function zoneForPath(layout: StripLayout, path: string): Zone {
  if (!path || path === MEASURE_PATH) return layout.measure;
  const exact = layout.sections.find((z) => z.path === path);
  if (exact) return exact;
  let best: Zone | undefined;
  for (const z of layout.sections) {
    if (path.startsWith(z.path + '/') && (!best || z.path.length > best.path.length)) best = z;
  }
  if (best) return best;
  const child = layout.sections.find((z) => z.path.startsWith(path + '/'));
  return child ?? layout.measure;
}

/** A stable number in [0, 1) from an id, so a tick never moves once drawn. */
export function hashFraction(id: string): number {
  let h = 2166136261;
  for (let i = 0; i < id.length; i++) {
    h ^= id.charCodeAt(i);
    h = Math.imul(h, 16777619);
  }
  return ((h >>> 0) % 10007) / 10007;
}

/** The x position of a lead's tick: inside its zone, away from the edges, the same every time. */
export function leadX(layout: StripLayout, lead: { id: string; path: string }): number {
  const z = zoneForPath(layout, lead.path);
  return z.x0 + (z.x1 - z.x0) * (0.15 + 0.7 * hashFraction(lead.id));
}

/** Which section, or the last zone, is under an x position. Null for a gap. */
export function pathAtX(layout: StripLayout, x: number): string | null {
  if (x >= layout.measure.x0 && x <= layout.measure.x1) return MEASURE_PATH;
  for (const z of layout.sections) {
    if (x >= z.x0 && x < z.x1) return z.path;
  }
  return null;
}
