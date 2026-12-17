// The guided tour in the tool (D188): its words are the demo's, it starts at step 2, and Next,
// Back, the keys and Finish behave as on the demo, with Finish and Skip returning to the front page.

import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { act, cleanup, fireEvent, render, screen } from '@testing-library/react';
import { afterEach, describe, expect, it } from 'vitest';
import { STEPS, TOTAL } from './steps';
import { stepIndex, Tour, TOUR_START } from './Tour';

afterEach(() => {
  cleanup();
  window.history.replaceState(null, '', '/');
});

const template = readFileSync(resolve(__dirname, '../../../demo/template.html'), 'utf8');

/** The demo's TOUR, as titles and texts. */
function demoTour(): { t: string; x: string }[] {
  const at = template.indexOf('var TOUR=');
  const end = template.indexOf('}];', at) + 2;
  return new Function('S', 'cur', 'return (' + template.slice(at + 'var TOUR='.length, end) + ')')({}, () => null);
}

describe('the tour steps', () => {
  it("are the demo's, from its step 2, word for word, but the last (D182, D184)", () => {
    const demo = demoTour();
    expect(demo).toHaveLength(TOTAL);
    expect(STEPS.map((s) => s.n)).toEqual(demo.slice(1).map((_, i) => i + 2));
    for (const s of STEPS.slice(0, -1)) {
      expect(s.title).toBe(demo[s.n - 1]!.t);
      expect(s.text).toBe(demo[s.n - 1]!.x);
    }
    const last = STEPS[STEPS.length - 1]!;
    expect(last.title).toBe(demo[TOTAL - 1]!.t);
    expect(last.text).toBe('Analyze a bill of your own, or open a finished analysis from the library.');
  });

  it('starts at step 2 over the demo example', () => {
    expect(TOUR_START).toBe('/library/demo-efta?view=full&tour=2');
    expect(stepIndex('?view=full&tour=2')).toBe(0);
    expect(stepIndex('?tour=13')).toBe(STEPS.length - 1);
    expect(stepIndex('?tour=1')).toBe(-1);
    expect(stepIndex('')).toBe(-1);
  });
});

describe('the tour card', () => {
  it('shows the step, and Next moves to the next one in the address', async () => {
    window.history.replaceState(null, '', '/library/demo-efta?view=full&tour=2');
    render(<Tour index={0} />);
    // The card shows once its stop is placed (after the page's controls are looked for).
    expect(await screen.findByRole('dialog', { name: 'Guided tour' }, { timeout: 8000 })).toBeTruthy();
    expect(screen.getByText('2 of 13')).toBeTruthy();
    expect(screen.getByText('Pick your reading level')).toBeTruthy();
    expect(screen.queryByRole('button', { name: 'Back' })).toBeNull();
    fireEvent.click(screen.getByRole('button', { name: 'Next' }));
    expect(window.location.search).toBe('?view=full&tour=3');
  });

  it('opens on its first stop without sliding in from elsewhere', () => {
    window.history.replaceState(null, '', '/library/demo-efta?view=full&tour=2');
    const { container } = render(<Tour index={0} />);
    // Before the first stop is placed the card is hidden and nothing is animated, so it cannot
    // be seen gliding from the middle of the screen to the reading level control.
    expect(container.querySelector('.tour')!.classList.contains('still')).toBe(true);
    expect((container.querySelector('.tcard') as HTMLElement).style.visibility).toBe('hidden');
  });

  it('goes back with the left arrow, and Escape returns to the front page', async () => {
    window.history.replaceState(null, '', '/library/demo-efta?view=full&tour=5');
    render(<Tour index={3} />);
    await act(async () => {});
    fireEvent.keyDown(document, { key: 'ArrowLeft' });
    expect(window.location.search).toBe('?view=full&tour=4');
    fireEvent.keyDown(document, { key: 'Escape' });
    expect(window.location.pathname).toBe('/');
  });

  it('ends on the last step with Finish, back at the front page', async () => {
    window.history.replaceState(null, '', '/library/demo-efta?view=full&tour=13');
    render(<Tour index={STEPS.length - 1} />);
    expect(await screen.findByRole('button', { name: 'Close' }, { timeout: 8000 })).toBeTruthy();
    expect(screen.getByText('Your turn')).toBeTruthy();
    fireEvent.click(screen.getByRole('button', { name: 'Finish' }));
    expect(window.location.pathname).toBe('/');
  });
});
