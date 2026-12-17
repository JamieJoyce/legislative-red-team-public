// A finished analysis. Every visit after the end of a run lands here, in the reading mode in the
// address, with no animation (spec section 2, item 5). The result is read into the view model
// (vm.ts) and drawn by the views in measure/, which show everything the demo site shows whenever
// the data for it is present (docs/demo-parity.md).

import { useMemo } from 'react';
import type { Register } from '../api/types';
import type { View } from '../router';
import { FORCE_WORDS, type Result } from './model';
import type { AmendFn } from './measure/AskAmendment';
import { MeasureView } from './measure/MeasureView';
import type { SavedFns } from './measure/saved';
import { ModeSwitch, type Mode } from './ModeSwitch';
import { measureFromResult, type Measure } from './vm';

export function MeasureHeader({
  result,
  short,
  force,
  mode,
  locked,
  unlocking,
  onChoose,
}: {
  result?: Result | null;
  short?: string;
  force?: string;
  mode: Mode;
  locked: boolean;
  unlocking?: boolean;
  onChoose: (v: View) => void;
}) {
  const c = result?.parts.classification;
  const name = c?.short || short || 'Your measure';
  const f = c?.force || force || '';
  return (
    <div className="mhead">
      {f ? <span className="force">{FORCE_WORDS[f] ?? f}</span> : null}
      <h1 className="nm">{name}</h1>
      <ModeSwitch current={mode} locked={locked} unlocking={unlocking} onChoose={onChoose} />
    </div>
  );
}

/**
 * A measure in the three reading modes. The strip of findings across the bill is drawn only while
 * an analysis runs (the live screen); a finished analysis has none (D176).
 */
export function MeasureScreen({
  m,
  view,
  onView,
  amend,
  saved,
}: {
  m: Measure;
  view: View;
  onView: (v: View) => void;
  amend?: AmendFn;
  saved?: SavedFns;
}) {
  return <MeasureView m={m} view={view} onView={onView} amend={amend} saved={saved} />;
}

export function ResultScreen({
  result,
  view,
  onView,
  id = 'result',
  startIn,
  amend,
  saved,
}: {
  result: Result;
  view: View;
  onView: (v: View) => void;
  id?: string;
  /** The register to open in, when the result has it: the one the reader chose (D105). */
  startIn?: Register;
  /**
   * Asks for an amendment on a finding (D108). Only a finished run opened by its run id has one:
   * the server reads the run id, and a library entry is opened by its entry id.
   */
  amend?: AmendFn;
  /** The signed-in reader's amendments on this run, kept on their account (M2 step 7). */
  saved?: SavedFns;
}) {
  const m = useMemo(() => {
    const made = measureFromResult(result, id);
    return startIn && made.registers[startIn] ? { ...made, register: startIn } : made;
  }, [result, id, startIn]);
  return <MeasureScreen m={m} view={view} onView={onView} amend={amend} saved={saved} />;
}
