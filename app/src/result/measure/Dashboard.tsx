// The full analysis (demo: the "dash" mode): the measure's text in one column and the tabs of the
// analysis in the other. Choosing a highlight opens its card, and opening a card shows its words.

import { useEffect, useRef, useState, type KeyboardEvent, type ReactNode } from 'react';
import type { Register } from '../../api/types';
import type { Analysis, Measure, VFinding } from '../vm';
import { acceptedAms, isOutside, type Accepted } from '../vmText';
import { Card } from './Card';
import { BiggerPane, Draft, Findings, Missing, Overview, Roles, Stake, type PaneProps } from './Panes';
import { TextColumn } from './TextColumn';
import { Seg } from './bits';

export type DashTab = 'overview' | 'findings' | 'missing' | 'roles' | 'stake' | 'bigger' | 'draft';

export const DASH_TABS: DashTab[] = ['overview', 'findings', 'missing', 'roles', 'stake', 'bigger', 'draft'];

/** demo TABS (professional) and TABSP (plain language). */
export const TAB_WORDS: Record<Register, Record<DashTab, string>> = {
  professional: {
    overview: 'Overview',
    findings: 'In the text',
    missing: 'Missing and outside',
    roles: 'Conflicts of interest',
    stake: 'Stakeholders',
    bigger: 'Bigger picture',
    draft: 'Amendments',
  },
  plain: {
    overview: 'Summary',
    findings: 'Problems in the wording',
    missing: "What's missing",
    roles: 'Conflicts of interest',
    stake: 'Who is affected',
    bigger: 'Bigger picture',
    draft: 'Amendments',
  },
};

/** The word each tab has in the address (demo ADDR_TAB). */
export const TAB_ADDRESS: Record<DashTab, string> = {
  overview: 'overview',
  findings: 'wording',
  missing: 'missing',
  roles: 'conflicts',
  stake: 'stakeholders',
  bigger: 'bigger-picture',
  draft: 'amendments',
};

export function tabFromAddress(word: string | null): DashTab | null {
  const hit = DASH_TABS.find((t) => TAB_ADDRESS[t] === word);
  return hit ?? null;
}

/** The tabs a reading level has: Amendments in the professional view only. */
export function tabsFor(register: Register): DashTab[] {
  return register === 'plain' ? DASH_TABS.filter((t) => t !== 'draft') : DASH_TABS;
}

export interface DashState {
  tab: DashTab;
  sel: string | null;
  hard: boolean;
  showMinor: boolean;
  kind: string;
  fam: string;
  mob: 'text' | 'panel';
  cues: boolean;
  out: 'bill' | 'rewrite';
}

export function initialDash(tab: DashTab = 'overview'): DashState {
  return { tab, sel: null, hard: false, showMinor: false, kind: '', fam: '', mob: 'text', cues: false, out: 'bill' };
}

/** demo select(): open a finding's card on its tab, and show both the card and its words. */
export function selectFinding(st: DashState, f: VFinding, from: 'card' | 'text' | 'goto'): DashState {
  return {
    ...st,
    sel: st.sel === f.id && from === 'card' ? null : f.id,
    hard: false,
    tab: isOutside(f) ? 'missing' : 'findings',
    kind: '',
    fam: '',
    mob: from === 'text' || from === 'goto' ? 'panel' : st.mob,
  };
}

function reveal(root: HTMLElement | null, sel: string, which: 'card' | 'text', smooth: boolean) {
  if (!root) return;
  const esc = typeof CSS !== 'undefined' && CSS.escape ? CSS.escape(sel) : sel.replace(/["\\]/g, '\\$&');
  const el = which === 'card' ? root.querySelector('[data-card="' + esc + '"]') : root.querySelector('mark[data-f="' + esc + '"]');
  if (el && 'scrollIntoView' in el && typeof el.scrollIntoView === 'function') {
    el.scrollIntoView({ block: 'center', behavior: smooth ? 'smooth' : 'auto' });
  }
}

export function Dashboard({
  m,
  A,
  register,
  acc,
  accept,
  st,
  set,
  reveal: want,
  reducedMotion,
}: {
  m: Measure;
  A: Analysis;
  register: Register;
  acc: Accepted;
  accept: (f: VFinding, amId: string) => void;
  st: DashState;
  set: (next: DashState, reveal?: { card: boolean; text: boolean }) => void;
  reveal: { id: string; card: boolean; text: boolean; n: number } | null;
  reducedMotion: boolean;
}) {
  const root = useRef<HTMLDivElement | null>(null);
  const tabRefs = useRef<Partial<Record<DashTab, HTMLButtonElement | null>>>({});
  const [scrollAm, setScrollAm] = useState<{ id: string; n: number } | null>(null);
  const tabs = tabsFor(register);
  const tab = tabs.includes(st.tab) ? st.tab : 'overview';

  useEffect(() => {
    if (!want) return;
    const t = window.setTimeout(() => {
      if (want.card) reveal(root.current, want.id, 'card', !reducedMotion);
      if (want.text) reveal(root.current, want.id, 'text', !reducedMotion);
    }, 30);
    return () => window.clearTimeout(t);
  }, [want?.n]);

  // The tabs are one row that scrolls sideways, as in the demo. The chosen tab (picked by
  // a link, the tour or the keyboard) is slid into view within the row only, never by
  // scrolling the page.
  useEffect(() => {
    const b = tabRefs.current[tab];
    const row = b?.parentElement;
    if (!b || !row) return;
    if (b.offsetLeft < row.scrollLeft) row.scrollLeft = b.offsetLeft;
    else if (b.offsetLeft + b.offsetWidth > row.scrollLeft + row.clientWidth)
      row.scrollLeft = b.offsetLeft + b.offsetWidth - row.clientWidth;
  }, [tab]);

  useEffect(() => {
    if (!scrollAm) return;
    const el = root.current?.querySelector('#amg-' + (typeof CSS !== 'undefined' && CSS.escape ? CSS.escape(scrollAm.id) : scrollAm.id));
    if (el && typeof (el as HTMLElement).scrollIntoView === 'function') (el as HTMLElement).scrollIntoView({ block: 'start' });
  }, [scrollAm?.n]);

  const pick = (f: VFinding, from: 'card' | 'text') => {
    const next = selectFinding(st, f, from);
    set(next, next.sel ? { card: from !== 'card', text: from !== 'text' } : undefined);
  };

  const card = (f: VFinding): ReactNode => (
    <Card
      key={f.id}
      f={f}
      A={A}
      register={register}
      open={st.sel === f.id}
      selected={st.sel === f.id}
      onToggle={() => pick(f, 'card')}
      onAmendments={() => {
        set({ ...st, tab: 'draft', mob: 'panel' });
        setScrollAm({ id: f.id, n: Date.now() });
      }}
    />
  );

  const nT = A.findings.filter((f) => !isOutside(f) && !f.note).length;
  const nM = A.findings.filter(isOutside).length;
  const counts: Partial<Record<DashTab, number>> = { findings: nT, missing: nM, draft: acceptedAms(A, acc).length };
  if (A.conflicts.length) counts.roles = A.conflicts.length;

  const pp: PaneProps = { m, A, register, acc, card };
  let body: ReactNode;
  switch (tab) {
    case 'overview':
      body = <Overview {...pp} />;
      break;
    case 'findings':
      body = (
        <Findings
          {...pp}
          sel={st.sel}
          kind={st.kind}
          fam={st.fam}
          setKind={(kind) => set({ ...st, kind })}
          setFam={(fam) => set({ ...st, fam })}
          showMinor={st.showMinor}
          setShowMinor={(showMinor) => set({ ...st, showMinor })}
          showCues={st.cues}
          setShowCues={(cues) => set({ ...st, cues })}
          accept={accept}
        />
      );
      break;
    case 'missing':
      body = <Missing {...pp} kind={st.kind} fam={st.fam} />;
      break;
    case 'roles':
      body = <Roles {...pp} />;
      break;
    case 'stake':
      body = <Stake {...pp} />;
      break;
    case 'bigger':
      body = <BiggerPane {...pp} />;
      break;
    case 'draft':
      body = (
        <Draft
          {...pp}
          out={st.out}
          setOut={(out) => set({ ...st, out })}
          accept={accept}
          showMarked={() => set({ ...st, hard: true, mob: 'text' })}
        />
      );
      break;
  }

  const onKey = (e: KeyboardEvent<HTMLDivElement>) => {
    const i = tabs.indexOf(tab);
    let k = -1;
    if (e.key === 'ArrowRight') k = (i + 1) % tabs.length;
    else if (e.key === 'ArrowLeft') k = (i - 1 + tabs.length) % tabs.length;
    else if (e.key === 'Home') k = 0;
    else if (e.key === 'End') k = tabs.length - 1;
    if (k < 0) return;
    e.preventDefault();
    const t = tabs[k]!;
    set({ ...st, tab: t });
    tabRefs.current[t]?.focus();
  };

  return (
    <div className="desk" data-m={st.mob} ref={root}>
      <div className="mobtabs">
        <Seg
          label="Show"
          value={st.mob}
          options={[
            ['text', 'Text'],
            ['panel', 'Analysis'],
          ]}
          onChange={(mob) => set({ ...st, mob })}
        />
      </div>
      <div className="col text">
        {m.blocks.length ? (
          <TextColumn
            A={A}
            blocks={m.blocks}
            cues={m.cues}
            register={register}
            acc={acc}
            hard={st.hard}
            setHard={(hard) => set({ ...st, hard, mob: 'text' })}
            showCues={st.cues}
            sel={st.sel}
            onPick={(id) => {
              const f = A.findings.find((x) => x.id === id);
              if (f) pick(f, 'text');
            }}
          />
        ) : (
          <p className="note">The text of the measure is not part of the stored result, so the passages are quoted in each finding.</p>
        )}
      </div>
      <div className="col panel">
        <div className="tabs" role="tablist" aria-label="Parts of the analysis" onKeyDown={onKey}>
          {tabs.map((t) => (
            <button
              key={t}
              ref={(el) => {
                tabRefs.current[t] = el;
              }}
              type="button"
              role="tab"
              id={'dtab-' + t}
              aria-controls="dpane"
              aria-selected={t === tab}
              tabIndex={t === tab ? 0 : -1}
              className="tab"
              onClick={() => set({ ...st, tab: t })}
            >
              {TAB_WORDS[register][t]}
              {counts[t] != null ? <span className="ct">{counts[t]}</span> : null}
            </button>
          ))}
        </div>
        <div className="pane2" role="tabpanel" id="dpane" aria-labelledby={'dtab-' + tab} tabIndex={0}>
          {body}
        </div>
      </div>
    </div>
  );
}
