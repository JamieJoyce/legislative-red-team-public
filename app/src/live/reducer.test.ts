import { describe, expect, it } from 'vitest';
import type { StreamEvent } from '../api/types';
import {
  initialLiveState,
  leadCount,
  liveReducer,
  readingProgress,
  replay,
  runningSteps,
  timeLeft,
  type LiveState,
} from './reducer';

const TEXT = 'A BILL\nSEC. 1. SHORT TITLE.\nThis Act may be cited.\nSEC. 2. RULE.\n(a) First.\n(b) Second.';
const SECTIONS = [
  { path: 'preamble', heading: '', char_start: 0, char_end: 6 },
  { path: 'sec1', heading: 'SHORT TITLE.', char_start: 7, char_end: 49 },
  { path: 'sec2', heading: 'RULE.', char_start: 50, char_end: 50 },
  { path: 'sec2/a', heading: 'First', char_start: 64, char_end: 74 },
  { path: 'sec2/b', heading: 'Second', char_start: 75, char_end: 86 },
];

/** A whole run, in order, with seq and t filled in the way api/live.py fills them. */
function run(): StreamEvent[] {
  const raw: [string, Record<string, unknown>][] = [
    ['intake', { characters: TEXT.length, text: TEXT, sections: SECTIONS }],
    ['step_started', { step: 'P01', name: 'Classify', units: 1 }],
    ['unit_started', { step: 'P01', unit: '' }],
    ['unit_finished', { step: 'P01', unit: '', status: 'complete' }],
    ['step_finished', { step: 'P01' }],
    ['part', { part: 'classification', data: { short: 'Test Act', force: 'binding-if-enacted' } }],
    ['step_started', { step: 'P04', name: 'Section review', units: 3 }],
    ['step_started', { step: 'P06', name: 'Adversarial review and conflicts', units: 1 }],
    ['unit_started', { step: 'P04', unit: 'sec1' }],
    ['unit_started', { step: 'P04', unit: 'sec2/a' }],
    ['unit_finished', { step: 'P04', unit: 'sec1', status: 'complete' }],
    ['leads', { step: 'P04', unit: 'sec1', leads: [{ id: 'P04/sec1/1', path: 'sec1' }] }],
    ['unit_finished', { step: 'P04', unit: 'sec2/a', status: 'complete' }],
    [
      'leads',
      {
        step: 'P04',
        unit: 'sec2/a',
        leads: [
          { id: 'P04/sec2/a/1', path: 'sec2/a' },
          { id: 'P04/sec2/a/2', path: 'sec2/a' },
        ],
      },
    ],
    ['unit_started', { step: 'P04', unit: 'sec2/b' }],
    ['unit_finished', { step: 'P04', unit: 'sec2/b', status: 'complete' }],
    ['step_finished', { step: 'P04' }],
    ['unit_started', { step: 'P06', unit: '' }],
    ['unit_finished', { step: 'P06', unit: '', status: 'complete' }],
    ['leads', { step: 'P06', unit: '', leads: [{ id: 'P06/measure/1', path: 'measure' }] }],
    ['step_finished', { step: 'P06' }],
    ['step_started', { step: 'P07', name: 'Skeptic review', units: 1 }],
    ['step_finished', { step: 'P07' }],
    ['step_started', { step: 'P09', name: 'Stakeholders and bigger picture', units: 1 }],
    ['step_finished', { step: 'P09' }],
    ['part', { part: 'stakeholders', data: [{ role: 'Courts', g: 'Law', want: 'Clarity' }] }],
    ['step_started', { step: 'P11', name: 'Writing', units: 1 }],
    ['step_finished', { step: 'P11' }],
    ['phase', { phase: 'checks' }],
    [
      'done',
      {
        cleared: ['P04/sec1/1', 'P06/measure/1'],
        set_aside: ['P04/sec2/a/1', 'P04/sec2/a/2'],
        result: '/analyses/abc',
      },
    ],
  ];
  return raw.map(([type, data], i) => ({ type, data: { ...data, seq: i + 1, t: i * 2 } }));
}

function live(events: StreamEvent[]): LiveState {
  let s = initialLiveState;
  for (const e of events) s = liveReducer(s, e);
  return s;
}

describe('liveReducer', () => {
  it('starts empty', () => {
    expect(initialLiveState.text).toBeNull();
    expect(initialLiveState.leads).toEqual([]);
    expect(initialLiveState.done).toBeNull();
  });

  it('records the official text a fetched bill came from, before intake', () => {
    const s = live([
      {
        type: 'source',
        data: {
          seq: 1,
          t: 0,
          citation: 'S. 5653',
          text_version_id: '119-s-5653-is',
          source: 'govinfo',
          public: true,
          sha256: 7,
        },
      },
    ]);
    expect(s.source).toEqual({ citation: 'S. 5653', text_version_id: '119-s-5653-is', source: 'govinfo', public: true });
    expect(s.text).toBeNull();
    expect(initialLiveState.source).toBeNull();
  });

  it('shows the text and every section at intake, before any model call', () => {
    const s = live(run().slice(0, 1));
    expect(s.text).toBe(TEXT);
    expect(s.characters).toBe(TEXT.length);
    expect(s.sections.map((x) => x.path)).toEqual(['preamble', 'sec1', 'sec2', 'sec2/a', 'sec2/b']);
    expect(Object.values(s.sectionStatus).every((v) => v === 'unread')).toBe(true);
  });

  it('marks a section as reading when section review starts it and read when it returns', () => {
    const events = run();
    const s1 = live(events.slice(0, 10));
    expect(s1.sectionStatus['sec1']).toBe('reading');
    expect(s1.sectionStatus['sec2/a']).toBe('reading');
    expect(readingProgress(s1)).toEqual({ read: 0, total: 3, current: ['sec1', 'sec2/a'] });
    const s2 = live(events.slice(0, 11));
    expect(s2.sectionStatus['sec1']).toBe('read');
    expect(readingProgress(s2).read).toBe(1);
  });

  it('does not mark sections from a step that is not section review', () => {
    const s = live([
      ...run().slice(0, 1),
      { type: 'unit_started', data: { seq: 2, t: 1, step: 'P05', unit: 'sec1' } },
    ]);
    expect(s.sectionStatus['sec1']).toBe('unread');
  });

  it('tracks steps: running, units and finished', () => {
    const events = run();
    const s = live(events.slice(0, 9));
    expect(runningSteps(s)).toEqual(['P04', 'P06']);
    expect(s.steps['P01']?.finished).toBe(true);
    expect(s.steps['P04']?.units).toBe(3);
    expect(s.steps['P04']?.unitsStarted).toBe(1);
  });

  it('adds one open lead per lead, with its path, and its words when sent (D137)', () => {
    const s = live(run().slice(0, 20));
    expect(leadCount(s)).toBe(4);
    expect(s.leads.map((l) => [l.id, l.path, l.status])).toEqual([
      ['P04/sec1/1', 'sec1', 'open'],
      ['P04/sec2/a/1', 'sec2/a', 'open'],
      ['P04/sec2/a/2', 'sec2/a', 'open'],
      ['P06/measure/1', 'measure', 'open'],
    ]);
    // The fixture's leads carry no words, so the title is empty; a lead that sends one keeps it.
    expect(s.leads[0]!.title).toBe('');
    const worded = liveReducer(s, {
      type: 'leads',
      data: { step: 'P06', unit: '', leads: [{ id: 'P06/measure/9', path: 'measure', title: 'Survivors may be named.', severity: 'critical' }], seq: 999, t: 1 },
    });
    expect(worded.leads.at(-1)).toMatchObject({ title: 'Survivors may be named.', severity: 'critical', status: 'open' });
  });

  it('updates a lead as the skeptic decides and consolidation merges (D137)', () => {
    let s = liveReducer(initialLiveState, {
      type: 'leads',
      data: { step: 'P04', unit: 'sec1', leads: [
        { id: 'A', path: 'sec1', title: 'a', severity: 'significant' },
        { id: 'B', path: 'sec1', title: 'b', severity: 'minor' },
        { id: 'C', path: 'sec1', title: 'c', severity: 'minor' },
      ], seq: 1, t: 1 },
    });
    s = liveReducer(s, { type: 'verdicts', data: { verdicts: [
      { id: 'A', verdict: 'raised', severity: 'critical' },
      { id: 'B', verdict: 'dropped', severity: null },
    ], seq: 2, t: 2 } });
    s = liveReducer(s, { type: 'merged', data: { groups: [{ keep: 'A', merge: ['C'] }], seq: 3, t: 3 } });
    expect(s.leads.map((l) => [l.id, l.status, l.severity])).toEqual([
      ['A', 'held', 'critical'],
      ['B', 'set_aside', 'minor'],
      ['C', 'merged', 'minor'],
    ]);
    expect(s.leads[2]!.mergedInto).toBe('A');
  });

  it('marks a lead moved to the bigger picture, or held while research checks a fact (D139)', () => {
    let s = liveReducer(initialLiveState, {
      type: 'leads',
      data: { step: 'P04', unit: 'sec1', leads: [
        { id: 'A', path: 'sec1', title: 'a', severity: 'significant' },
        { id: 'B', path: 'sec1', title: 'b', severity: 'significant' },
      ], seq: 1, t: 1 },
    });
    s = liveReducer(s, { type: 'verdicts', data: { verdicts: [
      { id: 'A', verdict: 'outside_scope', severity: null },
      { id: 'B', verdict: 'held', severity: null },
    ], seq: 2, t: 2 } });
    expect(s.leads.map((l) => [l.id, l.status])).toEqual([
      ['A', 'moved'],
      ['B', 'researching'],
    ]);
  });

  it('done fills cleared ticks and leaves set_aside hollow', () => {
    const s = live(run());
    const by = Object.fromEntries(s.leads.map((l) => [l.id, l.status]));
    expect(by).toEqual({
      'P04/sec1/1': 'cleared',
      'P04/sec2/a/1': 'set_aside',
      'P04/sec2/a/2': 'set_aside',
      'P06/measure/1': 'cleared',
    });
    expect(s.done).toEqual({
      cleared: ['P04/sec1/1', 'P06/measure/1'],
      setAside: ['P04/sec2/a/1', 'P04/sec2/a/2'],
      result: '/analyses/abc',
    });
    expect(runningSteps(s)).toEqual([]);
  });

  it('leaves a lead in neither list open at done', () => {
    const events = run();
    const last = events[events.length - 1]!;
    const done = { ...last, data: { ...(last.data as object), cleared: [], set_aside: [] } };
    const s = live([...events.slice(0, -1), done]);
    expect(s.leads.every((l) => l.status === 'open')).toBe(true);
  });

  it('catching up from a full replay gives the same state as watching live', () => {
    const events = run();
    expect(replay(events)).toEqual(live(events));
    // At every point in the run, not only at the end.
    for (let k = 0; k <= events.length; k++) {
      expect(replay(events.slice(0, k))).toEqual(live(events.slice(0, k)));
    }
  });

  it('a reconnect that resends events already seen changes nothing', () => {
    const events = run();
    const half = live(events.slice(0, 14));
    // The browser reconnects with Last-Event-ID; a server that sends a few too many is harmless.
    const caughtUp = replay(events.slice(10), half);
    expect(caughtUp).toEqual(live(events));
    // And a viewer who reloads gets every event from the start, then the rest.
    expect(replay(events, replay(events.slice(0, 5)))).toEqual(live(events));
  });

  it('ignores the same lead sent twice', () => {
    const s = live([
      ...run().slice(0, 1),
      { type: 'leads', data: { seq: 2, t: 1, step: 'P04', unit: 'sec1', leads: [{ id: 'x', path: 'sec1' }] } },
      { type: 'leads', data: { seq: 3, t: 2, step: 'P04', unit: 'sec1', leads: [{ id: 'x', path: 'sec1' }] } },
    ]);
    expect(s.leads).toHaveLength(1);
  });

  it('ignores unknown events', () => {
    const events = run();
    const noisy: StreamEvent[] = [];
    events.forEach((e, i) => {
      noisy.push(e);
      noisy.push({ type: 'heartbeat', data: { seq: 1000 + i, t: 0 } });
      noisy.push({ type: 'finding', data: { title: 'never shown', text: 'a finding before the checks' } });
    });
    expect(live(noisy)).toEqual(live(events));
    const s = initialLiveState;
    expect(liveReducer(s, { type: 'nonsense', data: null })).toBe(s);
  });

  it('a part arriving early fills only its tab', () => {
    const s = live([
      { type: 'part', data: { seq: 1, t: 0, part: 'stakeholders', data: [{ role: 'Courts' }] } },
    ]);
    expect(Object.keys(s.parts)).toEqual(['stakeholders']);
    expect(s.text).toBeNull();
    expect(s.leads).toEqual([]);
    const s2 = liveReducer(s, { type: 'part', data: { seq: 2, t: 1, part: 'classification', data: { short: 'X' } } });
    expect(Object.keys(s2.parts).sort()).toEqual(['classification', 'stakeholders']);
    expect(s2.parts.stakeholders).toEqual([{ role: 'Courts' }]);
  });

  it('ignores a part with a name it does not know', () => {
    const s = live([{ type: 'part', data: { seq: 1, t: 0, part: 'findings', data: [{ title: 'x' }] } }]);
    expect(s.parts).toEqual({});
  });

  it('records the phase after the pipeline', () => {
    const events = run();
    expect(live(events.slice(0, 29)).phase).toBe('checks');
  });

  it('hears nothing after done', () => {
    const s = live(run());
    const after = liveReducer(s, { type: 'leads', data: { seq: 999, t: 99, step: 'P04', unit: 'sec1', leads: [{ id: 'late', path: 'sec1' }] } });
    expect(after).toBe(s);
  });

  it('records a failure with its error, and keeps what it finished', () => {
    const events = run().slice(0, 12);
    const s = live([...events, { type: 'failed', data: { seq: 13, t: 30, error: 'RuntimeError: out of budget' } }]);
    expect(s.failed).toEqual({ error: 'RuntimeError: out of budget' });
    expect(s.leads).toHaveLength(1);
    expect(s.text).toBe(TEXT);
  });

  it('does not throw on missing or malformed fields', () => {
    const bad: StreamEvent[] = [
      { type: 'intake', data: { seq: 1 } },
      { type: 'intake', data: { seq: 2, sections: [{ heading: 'no path' }, null, 5] } },
      { type: 'step_started', data: { seq: 3 } },
      { type: 'leads', data: { seq: 4, leads: 'not a list' } },
      { type: 'leads', data: { seq: 5, leads: [{ path: 'no id' }, { id: 'ok' }] } },
      { type: 'done', data: { seq: 6, cleared: 'x' } },
    ];
    const s = live(bad);
    expect(s.text).toBe('');
    expect(s.sections).toEqual([]);
    expect(s.leads.map((l) => [l.id, l.path])).toEqual([['ok', 'measure']]);
    expect(s.done).toEqual({ cleared: [], setAside: [], result: null });
  });

  it('applies events with no seq in the order given', () => {
    const s = live([
      { type: 'intake', data: { text: 'abc', sections: [] } },
      { type: 'phase', data: { phase: 'checks' } },
    ]);
    expect(s.text).toBe('abc');
    expect(s.phase).toBe('checks');
  });

  it('keeps the latest time it has heard', () => {
    const s = live(run().slice(0, 6));
    expect(s.t).toBe(10);
  });
});

describe('timeLeft (M1 step 10, D130)', () => {
  const intakeWith = (estimated_seconds?: number) => ({
    type: 'intake',
    data: { text: 'x', sections: [], characters: 1, estimated_seconds, seq: 1, t: 0 },
  });
  const at = (t: number) => ({ type: 'phase', data: { phase: 'checks', seq: 2, t } });

  it('counts down in minutes from the estimate sent with the text', () => {
    const s = liveReducer(initialLiveState, intakeWith(540));
    expect(s.estimatedSeconds).toBe(540);
    expect(timeLeft(s)).toBe('About 9 minutes left');
    expect(timeLeft(liveReducer(s, at(480)))).toBe('About a minute left');
    expect(timeLeft(liveReducer(s, at(600)))).toBe('Taking a little longer than usual');
  });

  it('keeps counting down from the browser clock between events (D131)', () => {
    const s = liveReducer(initialLiveState, intakeWith(540));
    expect(timeLeft(s, 300)).toBe('About 4 minutes left');
    expect(timeLeft(s, 0)).toBe('About 9 minutes left');
  });

  it('says nothing without an estimate', () => {
    expect(timeLeft(liveReducer(initialLiveState, intakeWith()))).toBe('');
  });
});
