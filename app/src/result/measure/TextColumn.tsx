// The measure's text beside the analysis (demo textHTML). Each finding's words are highlighted in
// the color of its kind; choosing a highlight opens its card. The cue phrases can be shown too.
// In the professional view a second view shows the text with the accepted amendments written in:
// struck words, inserted words and new lines.

import type { KeyboardEvent } from 'react';
import type { Register } from '../../api/types';
import { KIND_WORDS, KINDS, type Analysis, type Block, type Cue } from '../vm';
import { acceptedAms, buildHard, cut, cueSpans, marksByBlock, type Accepted, type Mark } from '../vmText';
import { Seg } from './bits';

function NewLines({ w, indent }: { w: string; indent: number }) {
  return (
    <>
      {String(w)
        .split('\n')
        .map((line, i) => {
          const h = /^SEC\./.test(line);
          return (
            <div key={i} className={'blk new' + (h ? ' h' : '')} style={{ paddingLeft: (h ? 0 : indent) * 18 }}>
              <span className="n">+</span>
              <span className="t">{line}</span>
            </div>
          );
        })}
    </>
  );
}

export function TextColumn({
  A,
  blocks,
  cues,
  register,
  acc,
  hard,
  setHard,
  showCues,
  sel,
  onPick,
}: {
  A: Analysis;
  blocks: Block[];
  cues: Cue[];
  register: Register;
  acc: Accepted;
  hard: boolean;
  setHard: (on: boolean) => void;
  showCues: boolean;
  sel: string | null;
  onPick: (id: string) => void;
}) {
  const pl = register === 'plain';
  const n = acceptedAms(A, acc).length;
  const H = hard ? buildHard(blocks, A, acc) : null;
  const per = hard ? {} : marksByBlock(blocks, A.findings);
  if (!hard && showCues) {
    for (const c of cueSpans(blocks, A.findings, cues)) (per[c.bi] ??= []).push({ s: c.s, e: c.e, cue: c });
  }
  const kinds = KINDS.filter((k) => A.findings.some((f) => f.kind === k && f.a.length));
  const onKey = (e: KeyboardEvent<HTMLElement>, id: string) => {
    if (e.key === 'Enter' || e.key === ' ') {
      e.preventDefault();
      onPick(id);
    }
  };

  const mark = (m: Mark, text: string, k: number) => {
    if (m.cue) {
      return (
        <mark key={k} className="hl cand k-notice" tabIndex={0} title={m.cue.name}>
          {text}
        </mark>
      );
    }
    const f = m.f!;
    return (
      <mark
        key={k}
        className={'hl k-' + f.kind + (sel === f.id ? ' sel' : '')}
        data-f={f.id}
        tabIndex={0}
        role="button"
        aria-label={f.title}
        onClick={() => onPick(f.id)}
        onKeyDown={(e) => onKey(e, f.id)}
      >
        {text}
      </mark>
    );
  };

  const rows = blocks.map((b, i) => {
    let inner;
    if (H) {
      const ed = (H.edits[i] ?? []).slice().sort((x, y) => x.s - y.s);
      const parts = [];
      let p = 0;
      for (const [k, e] of ed.entries()) {
        if (e.s < p) continue;
        parts.push(<span key={'a' + k}>{b.text.slice(p, e.s)}</span>);
        parts.push(<del key={'d' + k}>{b.text.slice(e.s, e.e)}</del>);
        if (e.w) parts.push(<ins key={'i' + k}>{e.w}</ins>);
        p = e.e;
      }
      parts.push(<span key="z">{b.text.slice(p)}</span>);
      inner = parts;
    } else {
      inner = cut(b.text, per[i] ?? []).map((piece, k) =>
        piece.mark ? mark(piece.mark, piece.text, k) : <span key={k}>{piece.text}</span>,
      );
    }
    return (
      <div key={b.index}>
        {H ? (H.before[i] ?? []).map((w, k) => <NewLines key={k} w={w} indent={b.indent} />) : null}
        <div className={'blk' + (b.heading ? ' h' : '')} id={'blk-' + i} style={{ paddingLeft: b.indent * 18 }}>
          <span className="n">{i + 1}</span>
          <span className="t">{inner}</span>
        </div>
        {H ? (H.after[i] ?? []).map((w, k) => <NewLines key={k} w={w} indent={b.indent} />) : null}
      </div>
    );
  });

  return (
    <div className="mdoc sheet" aria-label="Text of the measure">
      <div className="doc-h">
        <span>
          {A.cite}
          {A.sourceUrl ? (
            <>
              {A.cite ? ' · ' : ''}
              <a href={A.sourceUrl} target="_blank" rel="noopener noreferrer">
                official text
              </a>
            </>
          ) : null}
        </span>
        <Seg
          label="Text view"
          hidden={pl}
          value={hard ? 'hard' : 'flag'}
          options={[
            ['flag', 'Flagged text'],
            ['hard', 'With amendments (' + n + ')'],
          ]}
          onChange={(v) => setHard(v === 'hard')}
        />
      </div>
      {!hard && A.findings.length ? (
        <div className="legend">
          <span>
            <b>{pl ? 'Highlighted words have a problem.' : 'Highlighted passages are findings.'}</b>{' '}
            {pl ? 'Tap one to read about it.' : 'Select one to read it.'}
          </span>
          {kinds.map((k) => (
            <mark key={k} className={'hl k-' + k}>
              {KIND_WORDS[register][k]}
            </mark>
          ))}
        </div>
      ) : null}
      {hard && !n ? (
        <p className="note">
          No amendments accepted yet. Open a finding and choose "Accept" on a suggested amendment to see it applied here.
        </p>
      ) : null}
      {rows}
      {H ? H.tail.map((w, k) => <NewLines key={'t' + k} w={w} indent={1} />) : null}
    </div>
  );
}
