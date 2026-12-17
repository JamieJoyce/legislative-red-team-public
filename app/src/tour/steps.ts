// The guided tour's steps (roadmap M2 step 8.1; D87, D181, D182, D184, D188), ported from the
// demo's TOUR (demo/template.html) into the tool's own bill screen.
//
// The words are the demo's, word for word, held to it by steps.test.ts. As D182 decided, the tour
// starts at the demo's step 2, "Pick your reading level", and keeps the demo's numbering ("2 of
// 13"), and the last step reads as the approved mockup's did (D184). The tour runs over the demo's
// Epstein Files Transparency Act example, which the tool's library holds (D183), as the demo's
// tour ran over its own copy.
//
// Each step says what to press on the page before it is shown (`press`), as a reader would, and
// what to point at (`at`). Selectors name the tool's own controls.

/** The example the tour runs over: the demo's Epstein Files Transparency Act, in the library (D183). */
export const TOUR_ENTRY = '/library/demo-efta';

/** One press on the page: a button in a group, by the group's label and the button's first words. */
export type Press =
  | { group: string; button: string }
  | { id: string };

export interface TourStep {
  /** The demo's step number, shown as "n of TOTAL". */
  n: number;
  title: string;
  text: string;
  press: Press[];
  /** What the step points at, or null for a card in the middle of the screen. */
  at: string | null;
}

/** The demo's tour has thirteen steps; the tool shows the last twelve (D182). */
export const TOTAL = 13;

const LEVEL = 'Reading level';
const MODES = 'How to read it';
const SHOW = 'Show';

// Every step presses everything it needs, not only what changed since the step before, so Back
// and a reload land on the same screen as Next.
const PLAIN: Press = { group: LEVEL, button: 'Plain' };
const PRO: Press = { group: LEVEL, button: 'Professional' };
const FULL: Press = { group: MODES, button: 'Full analysis' };
const TEXT: Press = { group: SHOW, button: 'Text' };
const PANEL: Press = { group: SHOW, button: 'Analysis' };
const tab = (id: string): Press[] => [PLAIN, FULL, PANEL, { id }];

export const STEPS: TourStep[] = [
  {
    n: 2,
    title: 'Pick your reading level',
    text: 'Plain language is for everyone. Professional adds the legal detail and the tools for drafting amendments.',
    press: [PLAIN, FULL, PANEL, { id: 'dtab-overview' }],
    at: '[role="group"][aria-label="Reading level"]',
  },
  {
    n: 3,
    title: 'Three ways to read',
    text: 'Step by step shows one problem at a time. The one-page summary is the short version. Full analysis shows everything.',
    press: [PLAIN, FULL],
    at: '.modes',
  },
  {
    n: 4,
    title: 'The bill itself',
    text: 'This is the actual text. Highlighted words have a problem. Tap any highlight to read about it.',
    press: [PLAIN, FULL, TEXT],
    at: '.col.text',
  },
  {
    n: 5,
    title: 'Problems in the wording',
    text: 'Each card points to exact words in the bill and says what those words allow.',
    press: tab('dtab-findings'),
    at: '#dtab-findings',
  },
  {
    n: 6,
    title: 'What is missing',
    text: 'Things a law like this usually has, and this one does not.',
    press: tab('dtab-missing'),
    at: '#dtab-missing',
  },
  {
    n: 7,
    title: 'Conflicts of interest',
    text: 'Who is in charge, and what ties they have to the people the bill is about. Each tie has a source.',
    press: tab('dtab-roles'),
    at: '#dtab-roles',
  },
  {
    n: 8,
    title: 'Who is affected',
    text: 'What the people involved have actually said, with a link to where they said it.',
    press: tab('dtab-stake'),
    at: '#dtab-stake',
  },
  {
    n: 9,
    title: 'The bigger picture',
    text: 'What the bill leaves untouched, even if it works exactly as written.',
    press: tab('dtab-bigger'),
    at: '#dtab-bigger',
  },
  {
    n: 10,
    title: 'Amendments, for professionals',
    text: 'Choose the fixes you want. The tool writes them up as a new bill or as a marked-up rewrite.',
    press: [PRO, FULL, PANEL, { id: 'dtab-draft' }],
    at: '#dtab-draft',
  },
  {
    n: 11,
    title: 'Step by step',
    text: 'Press the arrows. The page moves to the words each problem is about, and the problem is explained underneath.',
    press: [PLAIN, { group: MODES, button: 'Step by step' }],
    at: '.wstage',
  },
  {
    n: 12,
    title: 'One-page summary',
    text: 'The short version on a single page: what the bill is, whether it does what it says, its biggest problems and any conflicts of interest.',
    press: [PLAIN, { group: MODES, button: 'One-page summary' }],
    at: '.bsheet',
  },
  {
    n: 13,
    title: 'Your turn',
    // D182 and D184: the approved mockup's wording, in place of "Your own measure is not live yet".
    text: 'Analyze a bill of your own, or open a finished analysis from the library.',
    press: [PLAIN, FULL],
    at: null,
  },
];
