// A finished analysis, read three ways (demo render, bannerHTML): step by step, the one-page
// summary and the full analysis. The banner says what the measure is and whether it has force,
// and offers the reading modes and, when the analysis exists in both, the two reading levels.
//
// The tab of the full analysis and the step of the step by step view are kept in the address
// (?tab= and ?step=), as the demo keeps them in its own addresses, so a link opens the same place.

import { useMemo, useState } from 'react';
import type { Register } from '../../api/types';
import { useReducedMotion } from '../../hooks';
import { navigate, withParam, type View } from '../../router';
import { ModeSwitch } from '../ModeSwitch';
import { withAsked } from '../amend';
import { analysisIn, FORCE, type Measure, type VFinding } from '../vm';
import { toggleAccepted, walkSteps, type WalkOrder } from '../vmText';
import { AmendProvider, useAmendControl, useAmendments, type AmendFn } from './AskAmendment';
import { Brief } from './Brief';
import { Dashboard, initialDash, selectFinding, TAB_ADDRESS, tabFromAddress, type DashState, type DashTab } from './Dashboard';
import { Gloss, Seg, useAccepted } from './bits';
import { ShelfProvider, useLoadShelf, useShelf, type SavedFns } from './saved';
import { Walk } from './Walk';

function param(name: string): string | null {
  try {
    return new URLSearchParams(window.location.search).get(name);
  } catch {
    return null;
  }
}

function writeParam(name: string, value: string | null) {
  const next = window.location.pathname + withParam(window.location.search, name, value);
  if (next !== window.location.pathname + window.location.search) navigate(next, { replace: true });
}

export function LevelSwitch({ value, onChange }: { value: Register; onChange: (r: Register) => void }) {
  return (
    <Seg
      label="Reading level"
      value={value}
      options={[
        ['plain', 'Plain language'],
        ['professional', 'Professional'],
      ]}
      onChange={onChange}
    />
  );
}

/** The banner (demo bannerHTML). Compact, without the description, outside the full analysis. */
export function Banner({
  m,
  register,
  setRegister,
  view,
  onView,
}: {
  m: Measure;
  register: Register;
  setRegister: (r: Register) => void;
  view: View;
  onView: (v: View) => void;
}) {
  const A = analysisIn(m, register);
  const pro = register === 'professional';
  const both = !!m.registers.plain && !!m.registers.professional;
  return (
    <section className={'mbanner' + (view !== 'full' ? ' compact' : '')}>
      <div className="brow">
        <div className="meta">
          {A.cls.force ? <span className={'force ' + A.cls.force}>{FORCE[A.cls.force] ?? A.cls.force}</span> : null}
          {pro ? (
            <>
              {A.cls.vehicle ? (
                <span>
                  <b>{A.cls.vehicle}</b>
                </span>
              ) : null}
              {A.cls.function ? (
                <span>
                  <Gloss text={A.cls.function} />
                </span>
              ) : null}
              {A.cls.stage ? <span>{A.cls.stage}</span> : null}
            </>
          ) : A.cite ? (
            <span>{A.cite}</span>
          ) : null}
        </div>
        {both ? <LevelSwitch value={register} onChange={setRegister} /> : null}
      </div>
      <div className="brow">
        <h1 className="nm">{A.short || 'Your measure'}</h1>
        <ModeSwitch current={view} locked={false} onChoose={onView} />
      </div>
      {A.cls.banner ? (
        <p className="what">
          <Gloss text={A.cls.banner} />
        </p>
      ) : null}
      {A.sponsor || A.status ? (
        <div className="meta small-meta">
          {A.sponsor ? <span>{A.sponsor}</span> : null}
          {A.status ? <span>{A.status}</span> : null}
        </div>
      ) : null}
    </section>
  );
}

/** The body of a reading mode, with the state the three modes share. */
export function MeasureBody({
  m,
  register,
  view,
  onView,
  initialTab,
}: {
  m: Measure;
  register: Register;
  view: View;
  onView: (v: View) => void;
  initialTab?: DashTab;
}) {
  const ctl = useAmendControl();
  // Amendments asked for in this browser join their findings, so every view and the Amendments tab
  // treat them as the demo treats a drafted amendment.
  const A = useMemo(() => withAsked(analysisIn(m, register), ctl?.drafted ?? {}, m.blocks), [m, register, ctl?.drafted]);
  const reduced = useReducedMotion();
  const [acc, setAcc] = useAccepted(m.id, useShelf());
  const [dash, setDash] = useState<DashState>(() => initialDash(tabFromAddress(param('tab')) ?? initialTab ?? 'overview'));
  const [reveal, setReveal] = useState<{ id: string; card: boolean; text: boolean; n: number } | null>(null);
  const [step, setStepState] = useState(() => {
    const s = Number(param('step'));
    return Number.isInteger(s) && s > 0 ? s : 0;
  });
  const [how, setHow] = useState<WalkOrder>('sev');

  const setStep = (i: number) => {
    setStepState(i);
    writeParam('step', i > 0 ? String(i) : null);
  };
  const set = (next: DashState, r?: { card: boolean; text: boolean }) => {
    if (next.tab !== dash.tab) writeParam('tab', TAB_ADDRESS[next.tab]);
    setDash(next);
    if (r && next.sel) setReveal({ id: next.sel, ...r, n: Date.now() });
  };
  const accept = (f: VFinding, amId: string) => setAcc(toggleAccepted(acc, f, amId));
  const openFull = (f: VFinding) => {
    set(selectFinding(dash, f, 'goto'), { card: true, text: true });
    onView('full');
  };

  if (view === 'step') {
    return (
      <Walk
        m={m}
        A={A}
        register={register}
        step={step}
        setStep={setStep}
        how={how}
        setHow={(o) => {
          // Keep the same finding in view when the order changes (demo: the "word" action).
          const now = walkSteps(m.blocks, A.findings, how)[step];
          const id = now && now.t === 'f' ? now.f.id : null;
          const k = id ? walkSteps(m.blocks, A.findings, o).findIndex((s) => s.t === 'f' && s.f.id === id) : step;
          setHow(o);
          setStep(Math.max(0, k));
        }}
        onMode={onView}
        onOpenFull={openFull}
        onAmendments={() => {
          set({ ...dash, tab: 'draft', mob: 'panel' });
          onView('full');
        }}
        reducedMotion={reduced}
      />
    );
  }
  if (view === 'summary') {
    return (
      <Brief
        m={m}
        A={A}
        register={register}
        how={how}
        onStep={(k) => {
          setStep(Math.max(0, k));
          onView('step');
        }}
        onMode={onView}
      />
    );
  }
  return (
    <Dashboard
      m={m}
      A={A}
      register={register}
      acc={acc}
      accept={accept}
      st={dash}
      set={set}
      reveal={reveal}
      reducedMotion={reduced}
    />
  );
}

/** A finished analysis with its banner. The reading level starts at the result's own register. */
export function MeasureView({
  m,
  view,
  onView,
  amend,
  saved,
}: {
  m: Measure;
  view: View;
  onView: (v: View) => void;
  /** Asks the server for an amendment on a finding. Given only for a finished run (D108). */
  amend?: AmendFn;
  /** The signed-in reader's amendments kept on their account (M2 step 7). Given with `amend`. */
  saved?: SavedFns;
}) {
  const [register, setRegister] = useState<Register>(m.register);
  const [key, setKey] = useState(0);
  const shelf = useLoadShelf(saved);
  // Above the reading level's key, so what was drafted stays when the level changes.
  const amendments = useAmendments(m.id, amend, m.sections, shelf.loaded);
  return (
    <ShelfProvider value={shelf}>
      <AmendProvider value={amendments}>
        <div className="result-screen">
          <Banner
            m={m}
            register={register}
            setRegister={(r) => {
              setRegister(r);
              // A new level starts with nothing selected, as on the demo site.
              setKey((k) => k + 1);
            }}
            view={view}
            onView={onView}
          />
            <MeasureBody key={key} m={m} register={register} view={view} onView={onView} />
        </div>
      </AmendProvider>
    </ShelfProvider>
  );
}
