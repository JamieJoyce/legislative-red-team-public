// What the run is doing now, in words, and which motion the strip shows for it.
// Pure: it reads only the reducer's state.

import type { Register, Section, SourceInfo } from '../api/types';
import {
  readingProgress,
  runningSteps,
  SECTION_REVIEW_STEP,
  SKEPTIC_STEP,
  WRITING_STEP,
  type LiveState,
} from './reducer';

export type PhaseKey =
  | 'fetching'
  | 'starting'
  | 'classifying'
  | 'reading'
  | 'whole'
  | 'skeptic'
  | 'mapping'
  | 'conflicts'
  | 'writing'
  | 'checks'
  | 'done'
  | 'failed';

export interface Phase {
  key: PhaseKey;
  /** The phase in words, announced to screen readers when it changes. */
  words: string;
  /** A quieter second line. */
  detail: string;
  /** Which motion the strip shows. 'search' is the research stretch after the skeptic (D131). */
  motion: 'none' | 'sweep' | 'shimmer' | 'search';
}

/**
 * The steps after the skeptic that research and check, in the words the phase line uses for
 * their progress (D131). On the second real run this stretch lasted minutes with nothing
 * moving and a line that never changed.
 */
const CHECKING_STEPS: [string, string][] = [
  ['P08', 'Researching'],
  ['PL', 'Checking statements of law'],
  ['P10', 'Checking current law'],
  ['P09', 'Mapping who is affected'],
];

/** "Researching 2 of 5 · Checking statements of law 1 of 4", for the steps running now. */
export function checkingProgress(state: LiveState): string {
  const running = new Set(runningSteps(state));
  return CHECKING_STEPS.filter(([step]) => running.has(step))
    .map(([step, words]) => {
      const s = state.steps[step];
      return s && s.units > 1 ? words + ' ' + s.unitsFinished + ' of ' + s.units : words;
    })
    .join(' · ');
}

/** The conflicts of interest step (api/pipeline.py CONFLICTS, D121). It runs beside the others. */
export const CONFLICTS_STEP = 'PC';

/** The phases sent after the pipeline. Unknown ones are shown by their own name. */
const AFTER_PIPELINE: Record<string, string> = {
  checks: 'Running the final checks',
  anchoring: 'Tying each finding to its exact words',
  gates: 'Running the final checks',
  record: 'Writing the record',
};

export function sectionLabel(section: Section | undefined): string {
  if (!section) return '';
  if (section.path === 'preamble') return 'The opening';
  const top = section.path.split('/');
  const name = top
    .map((p, i) => (i === 0 ? p.replace(/^sec/, 'Section ') : '(' + p + ')'))
    .join('');
  const heading = section.heading.replace(/\.$/, '');
  return heading ? name + ', ' + sentenceCase(heading) : name;
}

function sentenceCase(s: string): string {
  if (s !== s.toUpperCase()) return s;
  const lower = s.toLowerCase();
  return lower.charAt(0).toUpperCase() + lower.slice(1);
}

export function phaseOf(state: LiveState, register: Register = 'plain'): Phase {
  if (state.failed) {
    return { key: 'failed', words: 'The analysis stopped', detail: state.failed.error, motion: 'none' };
  }
  if (state.done) {
    return { key: 'done', words: 'Analysis complete', detail: 'Nothing more is coming', motion: 'none' };
  }
  if (state.phase) {
    const words = AFTER_PIPELINE[state.phase] ?? 'Finishing: ' + state.phase;
    return { key: 'checks', words, detail: 'every possible problem is checked before it is shown', motion: 'none' };
  }
  const running = new Set(runningSteps(state));
  if (running.has(WRITING_STEP)) {
    return {
      key: 'writing',
      words:
        register === 'professional'
          ? 'Writing the findings for a professional reader'
          : 'Writing the findings in plain language',
      detail: '',
      motion: 'shimmer',
    };
  }
  if (running.has(SKEPTIC_STEP)) {
    return {
      key: 'skeptic',
      words: 'The skeptic is checking every possible problem',
      detail: 'anything that does not hold up is set aside, never shown',
      motion: 'sweep',
    };
  }
  if (running.has(SECTION_REVIEW_STEP) && state.steps[SECTION_REVIEW_STEP]?.units === 1) {
    // One close reading of the whole text, beside the whole-bill review (D136).
    return {
      key: 'reading',
      words: 'Reading the whole bill, closely and as a whole',
      detail: 'the main problems are ranked against each other, then checked',
      motion: 'none',
    };
  }
  if (running.has(SECTION_REVIEW_STEP)) {
    const p = readingProgress(state);
    const now = state.sections.find((s) => s.path === p.current[0]);
    return {
      key: 'reading',
      words: 'Reviewing section by section: ' + p.read + ' of ' + p.total + ' done',
      detail: now ? 'Now: ' + sectionLabel(now) : '',
      motion: 'none',
    };
  }
  // Research and the checks of the law, after the skeptic (D127, D131). Stakeholders (P09)
  // start early since D131 and usually finish while sections are still being read.
  if (running.has('P08') || running.has('P10') || running.has('PL')) {
    return {
      key: 'mapping',
      words: 'Researching the findings and checking them against the law',
      detail: checkingProgress(state),
      motion: 'search',
    };
  }
  if (running.has(CONFLICTS_STEP) && running.size === 1) {
    // Everything else has finished and the conflicts step is still searching and reading.
    return {
      key: 'conflicts',
      words: 'Looking up who holds each office and their documented ties',
      detail: 'each tie is shown only if a page read in full confirms it',
      motion: 'none',
    };
  }
  if (running.has('P01')) {
    return { key: 'classifying', words: 'Classifying the measure', detail: 'the text is already on the page', motion: 'none' };
  }
  if (running.size > 0) {
    return { key: 'whole', words: 'Reading the measure as a whole', detail: '', motion: 'none' };
  }
  if (state.stepOrder.length > 0) {
    return { key: 'whole', words: 'Starting the next step', detail: '', motion: 'none' };
  }
  if (state.text !== null) {
    return { key: 'starting', words: 'Starting the review', detail: 'the text is already on the page', motion: 'none' };
  }
  if (state.source) {
    // Spec section 3: "Getting the official text" is the first phase. The server has it by
    // the time the run exists, so the screen says what it got while the text is laid out.
    return { key: 'fetching', words: 'Got the official text', detail: sourceLine(state.source), motion: 'none' };
  }
  return { key: 'starting', words: 'Starting the analysis', detail: '', motion: 'none' };
}

/** The phase the Analyze screen shows while a link or a number is being fetched. */
export const FETCHING_WORDS = 'Getting the official text';

const SOURCE_NAMES: Record<string, string> = { govinfo: 'GovInfo', 'congress.gov': 'Congress.gov' };

/** "S. 5653, Introduced in Senate, from GovInfo": which official text, and from where. */
export function sourceLine(source: SourceInfo): string {
  const parts: string[] = [];
  if (source.citation) parts.push(source.citation);
  if (source.version_name) parts.push(source.version_name);
  else if (source.version) parts.push('version ' + source.version.toUpperCase());
  const from = source.source ? SOURCE_NAMES[source.source] ?? source.source : '';
  const line = parts.join(', ');
  return from ? (line ? line + ', from ' + from : 'from ' + from) : line;
}
