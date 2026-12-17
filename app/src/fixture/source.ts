// The fixture as an AnalysisSource: it plays the GRANITE events on a clock, like a server would.
//
// It keeps the play-once rule the way the server does. A viewer who reloads while the fixture is
// running joins it: every event so far at once, then the rest on time. Once it has ended, the run
// reads as done and the result opens directly, with no animation. "Play the fixture again" in the
// fixture's tag starts a new run.

import type { AnalysisSource, StreamHandlers } from '../api/client';
import type { CreatedReply, NewAnalysis, Register, RunReply, StreamEvent } from '../api/types';
import { FIXTURE_ID, fixtureEvents, fixtureResult } from './granite';

const KEY = 'lrt-fixture-granite';

interface Stored {
  startedAt: number;
  register: Register;
}

function load(): Stored | null {
  try {
    const raw = window.sessionStorage.getItem(KEY);
    return raw ? (JSON.parse(raw) as Stored) : null;
  } catch {
    return null;
  }
}

function save(s: Stored | null): void {
  try {
    if (s) window.sessionStorage.setItem(KEY, JSON.stringify(s));
    else window.sessionStorage.removeItem(KEY);
  } catch {
    // Without storage the fixture still plays; a reload simply starts it again.
  }
}

export interface FixtureOptions {
  /** How many times faster than the real run's clock. The default plays 246 seconds in about 50. */
  speed?: number;
  register?: Register;
  now?: () => number;
}

export function fixtureSource(options: FixtureOptions = {}): AnalysisSource & { reset: () => void } {
  const speed = options.speed && options.speed > 0 ? options.speed : 5;
  const now = options.now ?? (() => Date.now());
  let memory: Stored | null = load();

  function run(): Stored {
    if (!memory) {
      memory = { startedAt: now(), register: options.register ?? 'plain' };
      save(memory);
    }
    return memory;
  }

  function events(): StreamEvent[] {
    return fixtureEvents(run().register);
  }

  function elapsedRunSeconds(): number {
    return ((now() - run().startedAt) / 1000) * speed;
  }

  function endT(): number {
    const all = events();
    const last = all[all.length - 1];
    return last ? (last.data as { t: number }).t : 0;
  }

  return {
    label: 'Fixture: GRANITE Act',
    reset() {
      memory = null;
      save(null);
    },
    async create(input: NewAnalysis): Promise<CreatedReply> {
      memory = { startedAt: now(), register: input.register };
      save(memory);
      return { id: FIXTURE_ID, state: 'running', register: input.register };
    },
    async get(id: string): Promise<RunReply> {
      if (id !== FIXTURE_ID) return Promise.reject(new Error('The fixture has only one run.'));
      const r = run();
      if (elapsedRunSeconds() >= endT()) {
        return { id, state: 'done', register: r.register, result: fixtureResult(r.register) };
      }
      return { id, state: 'running', register: r.register };
    },
    subscribe(_id: string, handlers: StreamHandlers): () => void {
      const all = events();
      const timers: number[] = [];
      const elapsed = elapsedRunSeconds();
      if (elapsed >= endT()) {
        // Like the server's 410: a finished run has no stream.
        timers.push(window.setTimeout(() => handlers.onClosed(), 0));
      } else {
        for (const e of all) {
          const t = (e.data as { t: number }).t;
          const wait = t <= elapsed ? 0 : ((t - elapsed) / speed) * 1000;
          timers.push(window.setTimeout(() => handlers.onEvent(e), wait));
        }
      }
      return () => timers.forEach((t) => window.clearTimeout(t));
    },
  };
}
