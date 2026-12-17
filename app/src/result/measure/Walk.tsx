// Step by step (demo walkHTML, walkText, walkCard, walkGo): the measure's text in a window that
// moves to the words each finding is about, with the finding explained underneath. It opens with
// a start card and ends with an end card. The arrows, the dots and the arrow keys move through it.

import { useEffect, useMemo, useRef, useState } from 'react';
import type { Register } from '../../api/types';
import { VER, VERP, type Analysis, type Measure, type VFinding } from '../vm';
import { cut, marksByBlock, walkSteps, whereBlock, type Step, type WalkOrder } from '../vmText';
import { AskAmendment } from './AskAmendment';
import { Gloss, KindTag, Seg, SevTag } from './bits';

function Chevron({ d }: { d: string }) {
  return (
    <svg viewBox="0 0 24 24" aria-hidden="true">
      <path d={d} />
    </svg>
  );
}

const NEXT = 'M9 4l8 8-8 8';
const PREV = 'M15 4l-8 8 8 8';

export function Walk({
  m,
  A,
  register,
  step,
  setStep,
  how,
  setHow,
  onMode,
  onOpenFull,
  onAmendments,
  reducedMotion,
}: {
  m: Measure;
  A: Analysis;
  register: Register;
  step: number;
  setStep: (i: number) => void;
  how: WalkOrder;
  setHow: (o: WalkOrder) => void;
  onMode: (v: 'summary' | 'full') => void;
  onOpenFull: (f: VFinding) => void;
  /** Opens the full analysis at the Amendments tab, for an amendment drafted here. */
  onAmendments?: (f: VFinding) => void;
  reducedMotion: boolean;
}) {
  const pl = register === 'plain';
  const B = m.blocks;
  const steps = useMemo(() => walkSteps(B, A.findings, how), [B, A.findings, how]);
  const n = steps.length;
  const i = Math.max(0, Math.min(n - 1, step));
  const st = steps[i] as Step;
  const cur = st.t === 'f' ? st.f.id : null;
  const [more, setMore] = useState(false);
  const scroller = useRef<HTMLDivElement | null>(null);
  const first = useRef(true);
  const go = (k: number) => setStep(Math.max(0, Math.min(n - 1, k)));

  useEffect(() => setMore(false), [i]);

  // The arrow keys move through the steps, except while typing.
  useEffect(() => {
    const onKey = (e: globalThis.KeyboardEvent) => {
      const t = e.target as HTMLElement | null;
      if (t && /INPUT|TEXTAREA|SELECT/.test(t.tagName)) return;
      if (e.key === 'ArrowRight') {
        e.preventDefault();
        go(i + 1);
      } else if (e.key === 'ArrowLeft') {
        e.preventDefault();
        go(i - 1);
      }
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  });

  // Marks and the places of findings with no words (ghosts), drawn once per order.
  const { per, ghosts } = useMemo(() => {
    const per = marksByBlock(B, A.findings, true);
    const placed = new Set<string>();
    for (const list of Object.values(per)) for (const mk of list) if (mk.f) placed.add(mk.f.id);
    const ghosts: Record<number, VFinding[]> = {};
    for (const f of A.findings) {
      if (f.note || placed.has(f.id)) continue;
      (ghosts[whereBlock(B, f)] ??= []).push(f);
    }
    return { per, ghosts };
  }, [B, A.findings]);

  // Move the text to the current words, or to the place of a finding with no words.
  useEffect(() => {
    const sc = scroller.current;
    if (!sc) return;
    const instant = first.current || reducedMotion;
    first.current = false;
    const tgt: HTMLElement | null = cur
      ? sc.querySelector('mark.cur') ?? sc.querySelector('.ghost.on')
      : null;
    let top = 0;
    if (tgt) {
      const sr = sc.getBoundingClientRect();
      const tr = tgt.getBoundingClientRect();
      top = sc.scrollTop + (tr.top - sr.top) - (sr.height / 2 - Math.min(tr.height, sr.height * 0.5) / 2);
    } else if (st.t === 'end') top = sc.scrollHeight;
    top = Math.max(0, top);
    const H = sc.clientHeight;
    const d = top - sc.scrollTop;
    const to = (t: number, smooth: boolean) => {
      try {
        sc.scrollTo({ top: t, behavior: smooth ? 'smooth' : 'auto' });
      } catch {
        sc.scrollTop = t;
      }
    };
    if (instant) to(top, false);
    else if (Math.abs(d) > H * 1.2) {
      sc.classList.add('swap');
      const t = window.setTimeout(() => {
        to(Math.max(0, top - (d > 0 ? 1 : -1) * H * 0.35), false);
        sc.classList.remove('swap');
        to(top, true);
      }, 170);
      return () => window.clearTimeout(t);
    } else to(top, true);
  }, [i, how]);

  // Where the current step is, in words (demo wloc).
  let loc = pl ? 'The bill' : 'Text';
  if (st.t === 'f') {
    const f = st.f;
    const hit = (Object.entries(per) as [string, typeof per[number]][]).find(([, list]) => list.some((x) => x.f?.id === f.id));
    const bi = hit ? Number(hit[0]) : Math.min(whereBlock(B, f), B.length) - 1;
    for (let k = Math.min(bi, B.length - 1); k >= 0; k--) {
      if (B[k]!.heading) {
        loc = B[k]!.text;
        break;
      }
    }
    if (!hit) loc = (f.det === 'external' ? (pl ? 'Outside the bill' : 'Outside the text') : pl ? 'Not in the bill' : 'Absent') + ' · ' + loc;
  }
  if (loc.length > 70) loc = loc.slice(0, 68) + '…';
  const count = st.t === 'f' ? (pl ? 'Issue ' : 'Finding ') + i + ' of ' + (n - 2) : st.t === 'intro' ? 'Start' : 'End';

  const ghostRow = (list: VFinding[] | undefined) =>
    (list ?? []).map((f) => (
      <div key={f.id} className={'ghost k-' + f.kind + (f.id === cur ? ' on' : '')} data-g={f.id}>
        <b>{f.det === 'external' ? (pl ? 'Outside the bill' : 'Outside the text') : pl ? 'Missing here' : 'Absent here'}</b>
        <span>{f.title}</span>
      </div>
    ));

  const label = (s: Step, k: number) => (s.t === 'intro' ? 'Start' : s.t === 'end' ? 'End' : k + '. ' + s.f.title);
  const bare = st.t !== 'f';

  return (
    <div className="walk2">
      <div className={'wcol' + (bare ? ' bare' : '')}>
        <div className="wstage">
          <div className="whd">
            <span>{loc}</span>
            <span>{count}</span>
          </div>
          <button type="button" className="wbtn wprev" aria-label="Previous issue" disabled={i === 0} onClick={() => go(i - 1)}>
            <Chevron d={PREV} />
          </button>
          <div className="wtext" aria-label="Text of the measure">
            <div className="wscroll" ref={scroller} tabIndex={0}>
              {B.map((b, bi) => (
                <div key={b.index}>
                  {ghostRow(ghosts[bi])}
                  <div className={'blk' + (b.heading ? ' h' : '')} style={{ paddingLeft: b.indent * 18 }}>
                    <span className="n">{bi + 1}</span>
                    <span className="t">
                      {cut(b.text, per[bi] ?? []).map((piece, k) =>
                        piece.mark?.f ? (
                          <mark
                            key={k}
                            className={'wm k-' + piece.mark.f.kind + (piece.mark.f.id === cur ? ' cur' : '')}
                            data-wf={piece.mark.f.id}
                            title={piece.mark.f.title}
                            onClick={() => {
                              const id = piece.mark!.f!.id;
                              const k2 = steps.findIndex((s) => s.t === 'f' && s.f.id === id);
                              if (k2 >= 0) go(k2);
                            }}
                          >
                            {piece.text}
                          </mark>
                        ) : (
                          <span key={k}>{piece.text}</span>
                        ),
                      )}
                    </span>
                  </div>
                </div>
              ))}
              {ghostRow(ghosts[B.length])}
            </div>
          </div>
          <button type="button" className="wbtn wnext" aria-label="Next issue" disabled={i === n - 1} onClick={() => go(i + 1)}>
            <Chevron d={NEXT} />
          </button>
          <nav className="wdots" aria-label="Steps">
            {steps.map((s, k) => (
              <button
                key={k}
                type="button"
                title={label(s, k)}
                aria-label={label(s, k)}
                aria-current={k === i ? 'true' : undefined}
                className={k < i ? 'seen' : ''}
                onClick={() => go(k)}
              />
            ))}
          </nav>
        </div>
        <section className="wissue" aria-live="polite">
          <WalkCard
            st={st}
            A={A}
            register={register}
            steps={steps}
            how={how}
            setHow={setHow}
            go={go}
            more={more}
            setMore={setMore}
            onMode={onMode}
            onOpenFull={onOpenFull}
            onAmendments={onAmendments}
          />
        </section>
      </div>
    </div>
  );
}

function WalkCard({
  st,
  A,
  register,
  steps,
  how,
  setHow,
  go,
  more,
  setMore,
  onMode,
  onOpenFull,
  onAmendments,
}: {
  st: Step;
  A: Analysis;
  register: Register;
  steps: Step[];
  how: WalkOrder;
  setHow: (o: WalkOrder) => void;
  go: (k: number) => void;
  more: boolean;
  setMore: (on: boolean) => void;
  onMode: (v: 'summary' | 'full') => void;
  onOpenFull: (f: VFinding) => void;
  onAmendments?: (f: VFinding) => void;
}) {
  const pl = register === 'plain';
  if (st.t === 'intro') {
    const fs = steps.filter((s): s is { t: 'f'; f: VFinding } => s.t === 'f').map((s) => s.f);
    const c = { critical: 0, significant: 0, minor: 0 };
    for (const f of fs) c[f.sev] += 1;
    return (
      <>
        <h2 className="wt">{A.short || 'The measure'}</h2>
        {A.cls.banner ? (
          <p className="wl">
            <Gloss text={A.cls.banner} />
          </p>
        ) : null}
        <p className="wwhy">
          {fs.length
            ? (pl ? 'We found ' : '') +
              fs.length +
              ' ' +
              (pl ? 'issue' : 'finding') +
              (fs.length === 1 ? '' : 's') +
              ': ' +
              [
                c.critical + ' ' + (pl ? 'serious' : 'critical'),
                c.significant + ' ' + (pl ? 'important' : 'significant'),
                c.minor + ' minor',
              ].join(', ') +
              '. ' +
              (pl
                ? 'Go through them one at a time. Each step shows the words in the bill that the issue is about.'
                : 'Each step shows the passage at issue. The arrow keys also work.')
            : 'No finding passed the skeptic and the checks, so there is nothing to step through.'}
        </p>
        <div className="wrow">
          <Seg
            label="Order"
            value={how}
            options={[
              ['sev', 'Most serious first'],
              ['text', 'In the order of the bill'],
            ]}
            onChange={setHow}
          />
          <button type="button" className="wbtn" aria-label={pl ? 'Show the first issue' : 'First finding'} onClick={() => go(1)}>
            <Chevron d={NEXT} />
          </button>
        </div>
      </>
    );
  }
  if (st.t === 'end') {
    const vc: Record<string, number> = {};
    for (const p of A.promises) vc[p.v] = (vc[p.v] ?? 0) + 1;
    const parts = Object.keys(VER)
      .filter((k) => vc[k])
      .map((k) => vc[k] + ' of ' + A.promises.length + ' promises ' + (pl ? VERP[k]! : VER[k]!).toLowerCase());
    return (
      <>
        <h2 className="wt">{pl ? 'That is every issue we found' : 'End of findings'}</h2>
        {parts.length ? (
          <p className="wwhy">
            {(pl ? 'Does it do what it says? ' : 'Promise audit: ') + parts.join(', ') + '.'}
          </p>
        ) : null}
        <div className="wrow">
          <button type="button" className="btn primary" onClick={() => onMode('summary')}>
            Read the one-page summary
          </button>
          <button type="button" className="btn" onClick={() => onMode('full')}>
            Open the full analysis
          </button>
          <button type="button" className="btn" onClick={() => go(0)}>
            Start again
          </button>
        </div>
      </>
    );
  }
  const f = st.f;
  return (
    <>
      <div className="tags">
        <SevTag f={f} register={register} />
        <KindTag f={f} register={register} />
      </div>
      <h2 className="wt">{f.title}</h2>
      {f.plain ? (
        <p className="wl">
          <Gloss text={f.plain} />
        </p>
      ) : null}
      {pl && f.use ? <p className="wwhy">{f.use}</p> : null}
      <button type="button" className="wmorebtn" aria-expanded={more} aria-controls="wmore" onClick={() => setMore(!more)}>
        <span>{more ? 'Show less' : 'Show more'}</span>
        <span className="caret" aria-hidden="true" />
      </button>
      <div className="wmore" id="wmore" hidden={!more}>
        {f.inq ? (
          <div className="wsec">
            <h3>{pl ? 'What it leaves out, specifically' : 'Specifics'}</h3>
            <ol className="wol">
              {f.inq.items.map((it, k) => (
                <li key={k}>{it.h}</li>
              ))}
            </ol>
          </div>
        ) : null}
        <div className="wsec">
          <AskAmendment f={f} register={register} onAmendments={onAmendments ? () => onAmendments(f) : undefined} />
        </div>
        <div className="wsec">
          <button type="button" className="btn" onClick={() => onOpenFull(f)}>
            {pl ? 'See everything about this issue' : 'Open this finding in the full analysis'}
          </button>
        </div>
      </div>
    </>
  );
}
