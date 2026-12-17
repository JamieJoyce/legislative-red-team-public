// The measure's own text on a sheet. While a run is live, the sections under review are marked
// and the pane follows the reading unless the reader scrolls away. With a result, the quoted
// passages of findings are marked in their severity.

import { useEffect, useId, useMemo, useRef, type ReactNode } from 'react';
import type { Section } from '../api/types';
import type { SectionStatus } from '../live/reducer';
import { paragraphs, segments, type Span } from './paragraphs';

export interface TextPaneProps {
  text: string;
  sections: Section[];
  eyebrow: ReactNode;
  sectionStatus?: Record<string, SectionStatus>;
  spans?: Span[];
  /** Shown while live: the "Follow the reading" switch. */
  follow?: { on: boolean; set: (on: boolean) => void } | null;
  /** A request to scroll to a section (from the strip) or a mark (from a finding). */
  scrollTo?: { path?: string; spanId?: string; nonce: number } | null;
  reducedMotion: boolean;
}

export function TextPane(props: TextPaneProps) {
  const paneRef = useRef<HTMLDivElement | null>(null);
  const followId = useId();
  const paras = useMemo(() => paragraphs(props.text, props.sections), [props.text, props.sections]);
  const spans = props.spans ?? [];
  const status = props.sectionStatus ?? {};
  const reading = props.sections.filter((s) => status[s.path] === 'reading').map((s) => s.path);
  const readingKey = reading.join('|');

  function scrollToEl(el: Element | null, smooth: boolean) {
    const pane = paneRef.current;
    if (!pane || !el || !(el instanceof HTMLElement)) return;
    const top = el.offsetTop - pane.clientHeight * 0.35;
    try {
      pane.scrollTo({ top: Math.max(0, top), behavior: smooth && !props.reducedMotion ? 'smooth' : 'auto' });
    } catch {
      pane.scrollTop = Math.max(0, top);
    }
  }

  // Follow the reading.
  useEffect(() => {
    if (!props.follow?.on || !reading.length || !paneRef.current) return;
    const first = paneRef.current.querySelector('[data-section="' + cssEscape(reading[0] ?? '') + '"]');
    scrollToEl(first, true);
  }, [readingKey, props.follow?.on]);

  // Scroll on request.
  useEffect(() => {
    const req = props.scrollTo;
    if (!req || !paneRef.current) return;
    let el: Element | null = null;
    if (req.spanId) el = paneRef.current.querySelector('[data-span="' + cssEscape(req.spanId) + '"]');
    if (!el && req.path) {
      el =
        paneRef.current.querySelector('[data-section="' + cssEscape(req.path) + '"]') ??
        paneRef.current.querySelector('[data-section^="' + cssEscape(req.path) + '/"]');
    }
    if (el) {
      props.follow?.set(false);
      scrollToEl(el, true);
      if (el instanceof HTMLElement) {
        el.classList.add('flash');
        window.setTimeout(() => el instanceof HTMLElement && el.classList.remove('flash'), 1600);
      }
    }
  }, [props.scrollTo?.nonce]);

  // The reader scrolling on their own stops the following.
  const stopFollowing = () => {
    if (props.follow?.on) props.follow.set(false);
  };

  return (
    <div
      className="sheet doc"
      ref={paneRef}
      tabIndex={0}
      aria-label="Text of the measure"
      onWheel={stopFollowing}
      onTouchMove={stopFollowing}
      onKeyDown={(e) => {
        if (['ArrowUp', 'ArrowDown', 'PageUp', 'PageDown', 'Home', 'End', ' '].includes(e.key)) stopFollowing();
      }}
    >
      <div className="doc-head">
        <span className="eyebrow">{props.eyebrow}</span>
        {props.follow ? (
          <label className="follow" htmlFor={followId}>
            <input
              id={followId}
              type="checkbox"
              checked={props.follow.on}
              onChange={(e) => props.follow?.set(e.target.checked)}
            />{' '}
            Follow the reading
          </label>
        ) : null}
      </div>
      <div className="doc-text">
        {paras.map((p) => {
          const st = p.section ? status[p.section] : undefined;
          const cls = ['para', p.heading ? 'heading' : '', st === 'reading' ? 'reading' : ''].filter(Boolean).join(' ');
          return (
            <p
              key={p.index}
              className={cls}
              data-section={p.section ?? undefined}
              style={{ paddingLeft: 'calc(var(--space-6) + ' + p.depth * 14 + 'px)' }}
            >
              {segments(p, spans).map((seg, i) =>
                seg.span ? (
                  <mark
                    key={i}
                    className={'finding sev-' + (seg.span.severity ?? 'minor')}
                    data-span={seg.span.id}
                    title={seg.span.title}
                  >
                    {seg.text}
                  </mark>
                ) : (
                  <span key={i}>{seg.text}</span>
                ),
              )}
            </p>
          );
        })}
      </div>
    </div>
  );
}

function cssEscape(s: string): string {
  if (typeof CSS !== 'undefined' && typeof CSS.escape === 'function') return CSS.escape(s);
  return s.replace(/["\\]/g, '\\$&');
}
