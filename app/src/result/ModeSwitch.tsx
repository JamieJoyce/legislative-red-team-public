// "How to read it": step by step, one-page summary, and the full analysis, which is called
// "Live analysis" while the run is going and the other two are not ready yet (spec section 5).
// A mode that is not ready stays focusable, says why, and does nothing.

import { useId } from 'react';
import type { View } from '../router';

export type Mode = View | 'live';

export function ModeSwitch({
  current,
  locked,
  unlocking,
  onChoose,
}: {
  current: Mode;
  locked: boolean;
  unlocking?: boolean;
  onChoose: (m: View) => void;
}) {
  const hint = useId();
  const btn = (m: View, label: string) => {
    const off = locked && m !== 'full';
    return (
      <button
        type="button"
        className={'mode' + (unlocking && m !== 'full' ? ' unlock' : '')}
        aria-pressed={current === m || (m === 'full' && current === 'live')}
        aria-disabled={off || undefined}
        aria-describedby={off ? hint : undefined}
        onClick={() => {
          if (!off) onChoose(m);
        }}
      >
        {label}
      </button>
    );
  };
  return (
    <div className="modes" role="group" aria-label="How to read it">
      <span className="lbl" aria-hidden="true">
        How to read it
      </span>
      {btn('step', 'Step by step')}
      {btn('summary', 'One-page summary')}
      {btn('full', locked ? 'Live analysis' : 'Full analysis')}
      {locked ? (
        <span id={hint} className="mode-hint" role="tooltip">
          Ready when the analysis finishes
        </span>
      ) : null}
    </div>
  );
}
