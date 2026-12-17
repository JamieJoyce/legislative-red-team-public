// The live screen's state, built from the event stream by one pure function.
//
// liveReducer(state, event) never reads the clock, the network or the page. That is what
// makes joining a run late the same as watching it from the start (spec section 2, item 4):
// the server sends every event so far, then continues, and folding the same events gives the
// same state. Events are applied in sequence order and an event already applied (same or lower
// seq, as after a reconnect) is skipped. An event type the screen does not know is ignored.

import type { LeadRef, PartName, Section, SourceInfo, StreamEvent } from '../api/types';
import { PART_NAMES } from '../api/types';

/** The pipeline step that reviews the measure one section at a time (roadmap M1 step 6.4). */
export const SECTION_REVIEW_STEP = 'P04';
/** The skeptic, during which the strip sweeps. */
export const SKEPTIC_STEP = 'P07';
/** The writing step, during which the strip shimmers. */
export const WRITING_STEP = 'P11';
/** Where a whole-measure lead goes: the last zone of the strip. */
export const MEASURE_PATH = 'measure';

export type SectionStatus = 'unread' | 'reading' | 'read';

export interface StepState {
  step: string;
  name: string;
  units: number;
  unitsStarted: number;
  unitsFinished: number;
  running: boolean;
  finished: boolean;
}

/**
 * open: found, being checked. held: the skeptic kept it, still being checked (D137).
 * merged: consolidation folded it into another finding (D137). cleared and set_aside: final.
 */
/**
 * Since D139 two more: `researching`, kept while research settles a fact the skeptic said it turns on, and
 * `moved`, accurate but outside what the measure deliberately reaches, so it goes to the bigger picture.
 */
export type LeadStatus = 'open' | 'held' | 'researching' | 'moved' | 'merged' | 'cleared' | 'set_aside';

export interface Lead {
  id: string;
  path: string;
  step: string;
  /** Arrival order, from 0. */
  order: number;
  status: LeadStatus;
  /** The finding step's own words and rating, shown while it is checked (D137). */
  title: string;
  severity: string;
  kind: string;
  harm: string;
  absence: string;
  /** For a merged lead, the finding it was folded into. */
  mergedInto?: string;
}

export interface LiveState {
  lastSeq: number;
  /** The official text the run is on, when the measure was given as a link or a number. */
  source: SourceInfo | null;
  /** Seconds since the run started, from the latest event. */
  t: number;
  text: string | null;
  characters: number;
  sections: Section[];
  sectionStatus: Record<string, SectionStatus>;
  steps: Record<string, StepState>;
  stepOrder: string[];
  leads: Lead[];
  parts: Partial<Record<PartName, unknown>>;
  /** The phase after the pipeline (anchoring, gates and so on), when one has been sent. */
  phase: string | null;
  done: null | { cleared: string[]; setAside: string[]; result: string | null };
  failed: null | { error: string };
  /** Expected length of the run in seconds, from measured runs (D130); 0 when not sent. */
  estimatedSeconds: number;
}

export const initialLiveState: LiveState = {
  lastSeq: 0,
  source: null,
  t: 0,
  text: null,
  characters: 0,
  sections: [],
  sectionStatus: {},
  steps: {},
  stepOrder: [],
  leads: [],
  parts: {},
  phase: null,
  done: null,
  failed: null,
  estimatedSeconds: 0,
};

// ---- reading fields defensively. The stream is the server's, and a missing field must not
// throw inside a reducer.

type Obj = Record<string, unknown>;
const asObj = (v: unknown): Obj => (v && typeof v === 'object' && !Array.isArray(v) ? (v as Obj) : {});
const str = (v: unknown, d = ''): string => (typeof v === 'string' ? v : d);
const num = (v: unknown, d = 0): number => (typeof v === 'number' && Number.isFinite(v) ? v : d);
const strList = (v: unknown): string[] =>
  Array.isArray(v) ? v.filter((x): x is string => typeof x === 'string') : [];

function sectionsFrom(v: unknown): Section[] {
  if (!Array.isArray(v)) return [];
  const out: Section[] = [];
  for (const raw of v) {
    const s = asObj(raw);
    const path = str(s.path);
    if (!path) continue;
    const start = num(s.char_start);
    out.push({
      path,
      heading: str(s.heading),
      char_start: start,
      char_end: Math.max(start, num(s.char_end, start)),
    });
  }
  return out;
}

function leadRefs(v: unknown): LeadRef[] {
  if (!Array.isArray(v)) return [];
  const out: LeadRef[] = [];
  for (const raw of v) {
    const l = asObj(raw);
    const id = str(l.id);
    if (id)
      out.push({
        id,
        path: str(l.path) || MEASURE_PATH,
        title: str(l.title),
        severity: str(l.severity),
        kind: str(l.kind),
        harm: str(l.harm),
        absence: str(l.absence),
      });
  }
  return out;
}

function stepOf(state: LiveState, step: string): StepState {
  return (
    state.steps[step] ?? {
      step,
      name: step,
      units: 0,
      unitsStarted: 0,
      unitsFinished: 0,
      running: false,
      finished: false,
    }
  );
}

function withStep(state: LiveState, next: StepState): LiveState {
  const known = state.stepOrder.includes(next.step);
  return {
    ...state,
    steps: { ...state.steps, [next.step]: next },
    stepOrder: known ? state.stepOrder : [...state.stepOrder, next.step],
  };
}

const KNOWN = new Set([
  'source',
  'intake',
  'step_started',
  'unit_started',
  'unit_finished',
  'leads',
  'verdicts',
  'merged',
  'step_finished',
  'part',
  'phase',
  'done',
  'failed',
]);

export function liveReducer(state: LiveState, event: StreamEvent): LiveState {
  if (!event || typeof event.type !== 'string' || !KNOWN.has(event.type)) return state;
  // A run that has ended hears nothing more.
  if (state.done || state.failed) return state;
  const d = asObj(event.data);
  const seq = num(d.seq, -1);
  if (seq >= 0 && seq <= state.lastSeq) return state;
  const s: LiveState = {
    ...state,
    lastSeq: seq >= 0 ? seq : state.lastSeq,
    t: Math.max(state.t, num(d.t, state.t)),
  };

  switch (event.type) {
    case 'source': {
      const source: SourceInfo = {};
      for (const key of [
        'measure_id',
        'text_version_id',
        'citation',
        'title',
        'version',
        'version_name',
        'source',
        'source_id',
        'url',
        'format',
        'retrieved_at',
        'sha256',
      ] as const) {
        const v = str(d[key]);
        if (v) source[key] = v;
      }
      if (typeof d.public === 'boolean') source.public = d.public;
      return { ...s, source };
    }
    case 'intake': {
      const text = str(d.text);
      const sections = sectionsFrom(d.sections);
      const sectionStatus: Record<string, SectionStatus> = {};
      for (const sec of sections) sectionStatus[sec.path] = s.sectionStatus[sec.path] ?? 'unread';
      return {
        ...s,
        text,
        characters: num(d.characters, text.length),
        sections,
        sectionStatus,
        estimatedSeconds: Math.max(0, num(d.estimated_seconds)),
      };
    }
    case 'step_started': {
      const step = str(d.step);
      if (!step) return s;
      const prev = stepOf(s, step);
      return withStep(s, {
        ...prev,
        name: str(d.name, prev.name) || step,
        units: num(d.units, prev.units),
        running: true,
        finished: false,
      });
    }
    case 'unit_started':
    case 'unit_finished': {
      const step = str(d.step);
      if (!step) return s;
      const started = event.type === 'unit_started';
      const prev = stepOf(s, step);
      let next = withStep(s, {
        ...prev,
        running: prev.finished ? false : true,
        unitsStarted: prev.unitsStarted + (started ? 1 : 0),
        unitsFinished: prev.unitsFinished + (started ? 0 : 1),
      });
      const unit = str(d.unit);
      if (step === SECTION_REVIEW_STEP && unit && unit in next.sectionStatus) {
        next = {
          ...next,
          sectionStatus: { ...next.sectionStatus, [unit]: started ? 'reading' : 'read' },
        };
      } else if (step === SECTION_REVIEW_STEP && !unit) {
        // A short measure is read closely in one call over the whole text (D136).
        const all: Record<string, SectionStatus> = {};
        for (const sec of next.sections) all[sec.path] = started ? 'reading' : 'read';
        next = { ...next, sectionStatus: all };
      }
      return next;
    }
    case 'leads': {
      const step = str(d.step);
      const seen = new Set(s.leads.map((l) => l.id));
      const added: Lead[] = [];
      for (const ref of leadRefs(d.leads)) {
        if (seen.has(ref.id)) continue;
        seen.add(ref.id);
        added.push({
          id: ref.id,
          path: ref.path,
          step,
          order: s.leads.length + added.length,
          status: 'open',
          title: ref.title ?? '',
          severity: ref.severity ?? '',
          kind: ref.kind ?? '',
          harm: ref.harm ?? '',
          absence: ref.absence ?? '',
        });
      }
      return added.length ? { ...s, leads: [...s.leads, ...added] } : s;
    }
    case 'verdicts': {
      // The skeptic's first-pass verdicts as it gives them (D137). Provisional: the finished
      // result is what decides, and it replaces all of this.
      const by = new Map<string, { verdict: string; severity: string }>();
      for (const raw of Array.isArray(d.verdicts) ? d.verdicts : []) {
        const v = asObj(raw);
        if (str(v.id)) by.set(str(v.id), { verdict: str(v.verdict), severity: str(v.severity) });
      }
      if (!by.size) return s;
      const leads = s.leads.map((l): Lead => {
        const v = by.get(l.id);
        if (!v || l.status === 'merged') return l;
        if (v.verdict === 'dropped') return { ...l, status: 'set_aside' };
        if (v.verdict === 'outside_scope') return { ...l, status: 'moved' };
        if (v.verdict === 'held') return { ...l, status: 'researching' };
        return { ...l, status: 'held', severity: v.severity || l.severity };
      });
      return { ...s, leads };
    }
    case 'merged': {
      // Consolidation folded these findings into another (D137).
      const into = new Map<string, string>();
      for (const raw of Array.isArray(d.groups) ? d.groups : []) {
        const g = asObj(raw);
        for (const m of strList(g.merge)) into.set(m, str(g.keep));
      }
      if (!into.size) return s;
      const leads = s.leads.map((l): Lead =>
        into.has(l.id) ? { ...l, status: 'merged', mergedInto: into.get(l.id) } : l,
      );
      return { ...s, leads };
    }
    case 'step_finished': {
      const step = str(d.step);
      if (!step) return s;
      const prev = stepOf(s, step);
      return withStep(s, { ...prev, running: false, finished: true });
    }
    case 'part': {
      const part = str(d.part) as PartName;
      if (!PART_NAMES.includes(part)) return s;
      return { ...s, parts: { ...s.parts, [part]: d.data ?? null } };
    }
    case 'phase': {
      const phase = str(d.phase);
      return phase ? { ...s, phase } : s;
    }
    case 'done': {
      const cleared = strList(d.cleared);
      const setAside = strList(d.set_aside);
      const c = new Set(cleared);
      const a = new Set(setAside);
      const leads = s.leads.map((l): Lead =>
        c.has(l.id) ? { ...l, status: 'cleared' } : a.has(l.id) ? { ...l, status: 'set_aside' } : l,
      );
      const steps: Record<string, StepState> = {};
      for (const [k, v] of Object.entries(s.steps)) steps[k] = { ...v, running: false };
      return {
        ...s,
        steps,
        leads,
        done: { cleared, setAside, result: typeof d.result === 'string' ? d.result : null },
      };
    }
    case 'failed':
      return { ...s, failed: { error: str(d.error) || 'The analysis stopped.' } };
  }
  return s;
}

/** Fold a list of events, as a viewer who joins late receives them all at once. */
export function replay(events: StreamEvent[], from: LiveState = initialLiveState): LiveState {
  return events.reduce(liveReducer, from);
}

// ---- selectors

export interface ReadingProgress {
  /** Sections whose review has finished. */
  read: number;
  /** Sections the review covers: the step's unit count once it has started. */
  total: number;
  /** Paths being reviewed right now. */
  current: string[];
}

export function readingProgress(state: LiveState): ReadingProgress {
  const step = state.steps[SECTION_REVIEW_STEP];
  const statuses = Object.entries(state.sectionStatus);
  const read = statuses.filter(([, v]) => v === 'read').length;
  const current = state.sections
    .filter((sec) => state.sectionStatus[sec.path] === 'reading')
    .map((sec) => sec.path);
  const reviewable = state.sections.filter((sec) => sec.char_end > sec.char_start).length;
  return { read, total: step && step.units > 0 ? step.units : reviewable, current };
}

export function runningSteps(state: LiveState): string[] {
  return state.stepOrder.filter((k) => state.steps[k]?.running);
}

/** How many possible problems the run has spotted so far. */
export function leadCount(state: LiveState): number {
  return state.leads.length;
}

/**
 * How much longer the run is expected to take, in words, from the estimate the
 * server sent with the text and the time elapsed (M1 step 10, D130). `elapsed`
 * is the browser's own clock since the run began (D131): the run's clock moves
 * only when an event arrives, and research sends none for minutes at a time, so
 * a countdown read from it froze. Empty when there is no estimate or the run
 * has ended.
 */
export function timeLeft(state: LiveState, elapsed: number = state.t): string {
  if (!state.estimatedSeconds || state.done || state.failed) return '';
  const left = state.estimatedSeconds - Math.max(state.t, elapsed);
  if (left > 90) return 'About ' + Math.ceil(left / 60) + ' minutes left';
  if (left > 0) return 'About a minute left';
  return 'Taking a little longer than usual';
}
