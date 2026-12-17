// The live analysis screen (docs/spec-live-analysis.md sections 5 and 6).
//
// It exists only while a run is running. It subscribes to the run's events and folds them with
// liveReducer. On `done` it fetches the result, fills the ticks, shows the finish banner and
// unlocks the reading modes, all in place. That is the one time the animation ends: every later
// visit opens the result directly.

import { useEffect, useMemo, useReducer, useRef, useState } from 'react';
import type { AnalysisSource } from '../api/client';
import type { LibraryState, PartName, Register, RunReply } from '../api/types';
import { comingRegister, LibraryConsent } from '../library/LibraryConsent';
import { useReducedMotion } from '../hooks';
import { AnalysisTabs, TAB_NAMES, type TabId } from '../result/AnalysisTabs';
import { partsFrom, resultFrom, severityCounts, SEVERITY_WORDS, type Result } from '../result/model';
import { MeasureHeader } from '../result/ResultScreen';
import type { Mode } from '../result/ModeSwitch';
import type { DashTab } from '../result/measure/Dashboard';
import { MeasureBody } from '../result/measure/MeasureView';
import { measureFromResult } from '../result/vm';
import { sectionNamer } from '../result/views';
import type { View } from '../router';
import { TextPane } from '../text/TextPane';
import { phaseOf, sectionLabel, sourceLine } from './phase';
import { initialLiveState, liveReducer, readingProgress, timeLeft, type LiveState } from './reducer';
import { StripCanvas, type Tick } from './StripCanvas';

const PART_WORDS: Record<PartName, string> = {
  classification: 'The classification is ready in Summary.',
  purpose: 'The promises are ready in Summary.',
  questions: 'The questions are ready in Summary.',
  stakeholders: TAB_NAMES.affected + ' is ready.',
  bigger_picture: TAB_NAMES.bigger + ' is ready.',
  conflicts: TAB_NAMES.conflicts + ' is ready.',
};

/** The tab of the finished analysis that continues the tab the reader had open while it ran. */
const DASH_TAB_FOR: Record<TabId, DashTab> = {
  summary: 'findings',
  wording: 'findings',
  missing: 'missing',
  conflicts: 'roles',
  affected: 'stake',
  bigger: 'bigger',
  amendments: 'draft',
};

/** The ticks the strip draws: one per lead, filled only at the end and only if it passed. */
export function liveTicks(state: LiveState, result: Result | null): Tick[] {
  const sev = new Map(result ? result.findings.map((f) => [f.id, f.severity] as const) : []);
  return state.leads.map((l) => ({
    id: l.id,
    path: l.path,
    severity: l.status === 'cleared' ? sev.get(l.id) ?? null : null,
  }));
}

export interface LiveScreenProps {
  id: string;
  source: AnalysisSource;
  register: Register;
  /** The stream closed without an end event and the run is no longer running. */
  onGone: (reply: RunReply) => void;
  /** A reading mode was chosen after the finish. */
  onViewChosen: (v: View) => void;
}

export function LiveScreen({ id, source, register, onGone, onViewChosen }: LiveScreenProps) {
  const [state, dispatch] = useReducer(liveReducer, initialLiveState);
  // The countdown ticks from the browser's clock, anchored to the run's own
  // clock when the first event arrives, so it keeps moving between events (D131).
  const startedAt = useRef<number | null>(null);
  const [now, setNow] = useState(() => Date.now());
  if (startedAt.current === null && state.lastSeq > 0) startedAt.current = Date.now() - state.t * 1000;
  useEffect(() => {
    if (state.done || state.failed || !state.estimatedSeconds) return;
    const timer = window.setInterval(() => setNow(Date.now()), 1000);
    return () => window.clearInterval(timer);
  }, [state.done, state.failed, state.estimatedSeconds]);
  const elapsed = startedAt.current === null ? state.t : (now - startedAt.current) / 1000;
  const reduced = useReducedMotion();
  const [follow, setFollow] = useState(true);
  const [result, setResult] = useState<Result | null>(null);
  // Where the finished analysis stands with the example library (D105), from the same read.
  const [library, setLibrary] = useState<LibraryState | undefined>(undefined);
  const [states, setStates] = useState<RunReply['register_states']>(undefined);
  const [resultError, setResultError] = useState<string | null>(null);
  const [mode, setMode] = useState<Mode>('live');
  const [chosen, setChosen] = useState(false);
  const [tab, setTab] = useState<TabId>('summary');
  const [scrollTo, setScrollTo] = useState<{ path?: string; spanId?: string; nonce: number } | null>(null);
  const [announce, setAnnounce] = useState('');
  const [attempt, setAttempt] = useState(0);
  const onGoneRef = useRef(onGone);
  onGoneRef.current = onGone;

  // Subscribe. A viewer who joins late gets every event so far, then the rest.
  useEffect(() => {
    let alive = true;
    const stop = source.subscribe(id, {
      onEvent: (e) => alive && dispatch(e),
      onClosed: () => {
        source
          .get(id)
          .then((reply) => {
            if (!alive) return;
            if (reply.state === 'running') window.setTimeout(() => alive && setAttempt((a) => a + 1), 1500);
            else onGoneRef.current(reply);
          })
          .catch(() => alive && window.setTimeout(() => alive && setAttempt((a) => a + 1), 3000));
      },
    });
    return () => {
      alive = false;
      stop();
    };
  }, [id, source, attempt]);

  // At the end, fetch the result. The stream carried no finding's words; the result does.
  const isDone = state.done !== null;
  useEffect(() => {
    if (!isDone) return;
    let alive = true;
    source
      .get(id)
      .then((reply) => {
        if (!alive) return;
        if (reply.state === 'done') {
          setLibrary(reply.library);
          setStates(reply.register_states);
          setResult(
            resultFrom(reply.result, {
              text: state.text,
              sections: state.sections,
              register: reply.register ?? register,
              parts: state.parts,
            }),
          );
        } else setResultError('The result could not be read.');
      })
      .catch((e: unknown) => alive && setResultError(e instanceof Error ? e.message : 'The result could not be read.'));
    return () => {
      alive = false;
    };
  }, [isDone, id, source]);

  const phase = phaseOf(state, register);

  // Announce phase changes and parts that become final, politely.
  const lastWords = useRef('');
  const seenParts = useRef<Set<string>>(new Set());
  useEffect(() => {
    const said: string[] = [];
    if (phase.words !== lastWords.current) {
      lastWords.current = phase.words;
      said.push(phase.words + '.');
    }
    for (const k of Object.keys(state.parts) as PartName[]) {
      if (!seenParts.current.has(k)) {
        seenParts.current.add(k);
        said.push(PART_WORDS[k]);
      }
    }
    if (said.length) setAnnounce(said.join(' '));
  }, [phase.words, state.parts]);

  const ticks = useMemo(() => liveTicks(state, result), [state, result]);
  const parts = useMemo(
    () => (result ? result.parts : partsFrom(state.parts)),
    [result, state.parts],
  );
  const name = useMemo(() => sectionNamer(state.sections), [state.sections]);
  const measure = useMemo(() => (result ? measureFromResult(result, id) : null), [result, id]);
  const progress = readingProgress(state);
  const counts = result ? severityCounts(result.findings) : null;
  const words = SEVERITY_WORDS[result?.register ?? register];
  const setAside = state.leads.filter((l) => l.status !== 'cleared').length;
  // The whole measure is read by interaction (P05), adversarial review (P06) and the
  // whole-bill review (PW, D137).
  const measureRead = ['P05', 'P06', 'PW'].every((s) => state.steps[s]?.finished) || !!state.done;
  const shownCount = result ? result.findings.length : state.done ? state.done.cleared.length : 0;

  function choose(v: View) {
    if (!state.done) return;
    setMode(v);
    setChosen(true);
    onViewChosen(v);
  }

  const current = state.sections.find((s) => s.path === progress.current[0]);
  const eyebrow = state.done
    ? 'Analysis complete'
    : current
      ? 'Reading ' + sectionLabel(current)
      : phase.words;

  const classification = parts.classification;

  return (
    <div className="live-screen">
      <div className="vh" role="status" aria-live="polite">
        {announce}
      </div>
      <MeasureHeader
        result={result}
        short={classification?.short}
        force={classification?.force}
        mode={mode}
        locked={!state.done}
        unlocking={!!state.done && !chosen && !reduced}
        onChoose={choose}
      />

      {state.source ? (
        <p className="source-line">
          Official text: {sourceLine(state.source)}
          {state.source.retrieved_at ? ', retrieved ' + state.source.retrieved_at.slice(0, 10) : ''}
          {state.source.url ? (
            <>
              {' '}
              (<a href={state.source.url}>the file as published</a>)
            </>
          ) : null}
        </p>
      ) : null}

      {state.failed ? (
        <div className="failed" role="alert">
          <b>The analysis stopped.</b> {state.failed.error} What it finished is shown below.
        </div>
      ) : null}

      {state.done ? (
        <section className={'done' + (chosen ? ' slim' : '')} aria-label="Analysis complete">
          <p className="msg">
            {chosen ? 'Analysis complete' : 'Analysis complete. Nothing more is coming.'}
            <span>
              {shownCount === 0
                ? ' No finding passed the skeptic and the checks.'
                : ' ' +
                  shownCount +
                  (shownCount === 1 ? ' finding' : ' findings') +
                  (counts ? ', ' + counts.critical + ' ' + words.critical.toLowerCase() : '') +
                  (chosen ? ', every one checked.' : '. Every one passed the skeptic and the checks. Choose how to read it.')}
            </span>
          </p>
          {!chosen ? (
            <div className="done-actions">
              <button type="button" onClick={() => choose('step')}>
                Step by step
              </button>
              <button type="button" onClick={() => choose('summary')}>
                One-page summary
              </button>
              <button type="button" className="here" onClick={() => choose('full')}>
                Stay in the full analysis
              </button>
            </div>
          ) : null}
          {resultError ? <p className="msg-error">{resultError}</p> : null}
          <LibraryConsent id={id} source={source} library={library} other={comingRegister(states)} onChange={setLibrary} />
        </section>
      ) : null}

      <section className="strip" aria-label="Progress across the whole bill">
        <div className="strip-top">
          <span className="phase">
            {phase.words}
            {phase.detail ? <small>{phase.detail}</small> : null}
            {timeLeft(state, elapsed) ? <small className="time-left">{timeLeft(state, elapsed)}</small> : null}
          </span>
          <span className="tally">
            {state.done && counts ? (
              <>
                {(['critical', 'significant', 'minor'] as const).map((s) => (
                  <span key={s} className="c">
                    <i className={'dot dot-' + s} aria-hidden="true" />
                    <b>{counts[s]}</b> {words[s].toLowerCase()}
                  </span>
                ))}
                <span>
                  <b>{setAside}</b> set aside
                </span>
              </>
            ) : (
              <span>
                <b>{state.leads.length}</b> possible {state.leads.length === 1 ? 'problem' : 'problems'} found
              </span>
            )}
          </span>
        </div>
        <StripCanvas
          sections={state.sections}
          characters={state.characters}
          sectionStatus={state.sectionStatus}
          measureRead={measureRead}
          ticks={ticks}
          motion={phase.motion}
          complete={!!state.done}
          reducedMotion={reduced}
          label={
            'The whole bill as one bar. ' +
            progress.read +
            ' of ' +
            progress.total +
            ' sections reviewed. ' +
            state.leads.length +
            ' possible problems marked.'
          }
          onPick={(path) => setScrollTo({ path, nonce: Date.now() })}
        />
        <div className="strip-foot">
          <span>Start of the bill</span>
          {state.done ? (
            <span className="key">
              <i className="key-filled" aria-hidden="true" /> Filled: passed the checks{' '}
              <i className="key-hollow" aria-hidden="true" /> Hollow: checked and set aside
            </span>
          ) : null}
          <span>End of the bill, then across the whole bill</span>
        </div>
      </section>

      {result && measure ? (
        <MeasureBody
          m={measure}
          register={result.register}
          view={mode === 'live' ? 'full' : mode}
          onView={choose}
          initialTab={DASH_TAB_FOR[tab]}
        />
      ) : mode === 'step' || mode === 'summary' ? (
        <p className="note">{resultError ?? 'Loading the result.'}</p>
      ) : (
        <div className="room">
          {state.text !== null ? (
            <TextPane
              text={state.text}
              sections={state.sections}
              eyebrow={eyebrow}
              sectionStatus={state.done ? {} : state.sectionStatus}
              follow={state.done ? null : { on: follow, set: setFollow }}
              scrollTo={scrollTo}
              reducedMotion={reduced}
            />
          ) : (
            <div className="sheet doc">
              <p className="note-sheet">The text appears here as soon as the server has read it.</p>
            </div>
          )}
          <AnalysisTabs
            parts={parts}
            findings={null}
            leadCount={state.leads.length}
            leads={state.leads}
            register={register}
            amendments={null}
            sectionName={name}
            selected={tab}
            onSelect={setTab}
          />
        </div>
      )}
    </div>
  );
}

