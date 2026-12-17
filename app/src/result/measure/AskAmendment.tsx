// "Ask for an amendment" on a finding card, in the full analysis and in step by step (D108). The
// reader may type their own fix. The drafted amendment is shown with its text, where its fix came
// from and its instructions, in the look of the demo's amendments (demo amHTML, the `.am` box); a
// held one is shown with its reasons. Drafted ones also join the Amendments tab of the
// professional view, where Include, the new bill and the rewrite work as for any amendment.
//
// The control exists only where the server can draft: a finished run opened by its run id. A
// library entry, opened by its entry id, and the development fixtures have none.

import { createContext, useContext, useEffect, useId, useState, type FormEvent, type ReactNode } from 'react';
import type { SavedOnAccount } from '../../api/client';
import type { Register, Section } from '../../api/types';
import {
  amendProblem,
  amendReplyFrom,
  fixProblem,
  instructionWords,
  MAX_FIX,
  SOURCE_TAG,
  sourceWords,
  type DraftedAmendment,
  type HeldAmendment,
} from '../amend';
import type { VFinding } from '../vm';
import { CopyButton } from './bits';

/** Sends the request: the finding's id and the reader's fix, or ''. Resolves to the server's reply. */
export type AmendFn = (findingId: string, fix: string) => Promise<unknown>;

export type AskOutcome = { kind: 'held'; reply: HeldAmendment } | { kind: 'error'; message: string };

export interface AmendControl {
  /** Every amendment drafted in this browser, by finding id, oldest first. */
  drafted: Record<string, DraftedAmendment[]>;
  busy: Record<string, boolean>;
  /** The last answer for a finding that drafted nothing: held, or refused. */
  last: Record<string, AskOutcome>;
  /** Resolves to what came of it, so the form can close once something is drafted. */
  ask: (findingId: string, fix: string) => Promise<'drafted' | 'held' | 'error'>;
  sections: Section[];
}

export const AmendContext = createContext<AmendControl | null>(null);

export function useAmendControl(): AmendControl | null {
  return useContext(AmendContext);
}

// ---- kept in this browser; a signed-in reader's are on their account too (saved.tsx)

const KEY = 'lrt-app.asked';

function readAll(): Record<string, Record<string, DraftedAmendment[]>> {
  try {
    const raw = window.localStorage.getItem(KEY);
    const v = raw ? (JSON.parse(raw) as unknown) : null;
    return v && typeof v === 'object' ? (v as Record<string, Record<string, DraftedAmendment[]>>) : {};
  } catch {
    return {};
  }
}

function keep(id: string, drafted: Record<string, DraftedAmendment[]>) {
  try {
    const all = readAll();
    all[id] = drafted;
    window.localStorage.setItem(KEY, JSON.stringify(all));
  } catch {
    // Without storage the amendments last until the page is closed.
  }
}

/**
 * Add the account's drafted amendments to the browser's, each once. One amendment is the same in
 * both when it has the same finding and time, which the server sets (amendReplyFrom). Returns the
 * same object when nothing is new.
 */
export function withAccountDrafts(
  here: Record<string, DraftedAmendment[]>,
  account: SavedOnAccount['drafted'],
): Record<string, DraftedAmendment[]> {
  let next = here;
  for (const x of account) {
    const reply = amendReplyFrom(x.reply, x.finding_id);
    if (reply.state !== 'drafted') continue;
    const have = next[reply.findingId] ?? [];
    if (have.some((d) => d.at === reply.at)) continue;
    if (next === here) next = { ...here };
    next[reply.findingId] = [...have, reply].sort((a, b) => a.at - b.at);
  }
  return next;
}

/** The state behind the control, for one measure. Null when there is no server to ask. */
export function useAmendments(
  id: string,
  amend: AmendFn | undefined,
  sections: Section[],
  loaded: SavedOnAccount | null = null,
): AmendControl | null {
  const [drafted, setDrafted] = useState<Record<string, DraftedAmendment[]>>(() => (amend ? readAll()[id] ?? {} : {}));
  const [busy, setBusy] = useState<Record<string, boolean>>({});
  const [last, setLast] = useState<Record<string, AskOutcome>>({});
  useEffect(() => {
    setDrafted(amend ? readAll()[id] ?? {} : {});
    setLast({});
  }, [id, !!amend]);
  // A signed-in reader's amendments from their account join what this browser holds (M2 step 7).
  useEffect(() => {
    if (!amend || !loaded || !loaded.drafted.length) return;
    setDrafted((d) => {
      const next = withAccountDrafts(d, loaded.drafted);
      if (next !== d) keep(id, next);
      return next;
    });
  }, [id, !!amend, loaded]);
  if (!amend) return null;

  const ask = async (findingId: string, fix: string) => {
    const tooLong = fixProblem(fix);
    if (tooLong) {
      setLast((l) => ({ ...l, [findingId]: { kind: 'error', message: tooLong } }));
      return 'error';
    }
    setBusy((b) => ({ ...b, [findingId]: true }));
    try {
      const reply = amendReplyFrom(await amend(findingId, fix.trim()), findingId);
      if (reply.state === 'drafted') {
        setDrafted((d) => {
          const next = { ...d, [findingId]: [...(d[findingId] ?? []), reply] };
          keep(id, next);
          return next;
        });
        setLast((l) => {
          const next = { ...l };
          delete next[findingId];
          return next;
        });
        return 'drafted';
      }
      setLast((l) => ({ ...l, [findingId]: { kind: 'held', reply } }));
      return 'held';
    } catch (err) {
      setLast((l) => ({ ...l, [findingId]: { kind: 'error', message: amendProblem(err) } }));
      return 'error';
    } finally {
      setBusy((b) => ({ ...b, [findingId]: false }));
    }
  };
  return { drafted, busy, last, ask, sections };
}

export function AmendProvider({ value, children }: { value: AmendControl | null; children: ReactNode }) {
  return <AmendContext.Provider value={value}>{children}</AmendContext.Provider>;
}

/** One drafted amendment, as the demo draws one (amHTML): its text, its source, its instructions. */
export function DraftedView({
  d,
  register,
  sections,
  onAmendments,
}: {
  d: DraftedAmendment;
  register: Register;
  sections: Section[];
  onAmendments?: () => void;
}) {
  const pl = register === 'plain';
  const n = d.instructions.length;
  return (
    <div className="am asked">
      <div className="row between">
        <b>{pl ? 'A suggested change' : 'Amendment drafted'}</b>
        <span className="chip">{SOURCE_TAG[d.source]}</span>
      </div>
      <div className="instr">{d.text}</div>
      <p className="small">
        <b>{pl ? 'Where the idea came from: ' : 'Basis: '}</b>
        {sourceWords(d)}
      </p>
      {d.source !== 'generated' && d.basis.fix && d.basis.from !== 'reader' ? (
        <p className="small">
          <b>The fix:</b> {'“' + d.basis.fix + '”'}
        </p>
      ) : null}
      {d.register && d.register !== register ? (
        <p className="small">
          Written in the {d.register === 'plain' ? 'plain language' : 'professional'} register, the analysis's own.
        </p>
      ) : null}
      {n ? (
        <details className="legal">
          <summary>
            {n === 1 ? 'The instruction' : 'The instructions (' + n + ')'}
          </summary>
          <ol className="wol">
            {d.instructions.map((i, k) => (
              <li key={k}>{instructionWords(i, sections)}</li>
            ))}
          </ol>
        </details>
      ) : null}
      {d.passedOver.length ? (
        <details className="legal">
          <summary>Fixes passed over ({d.passedOver.length})</summary>
          <ul className="wol">
            {d.passedOver.map((x, k) => (
              <li key={k}>{x.why}</li>
            ))}
          </ul>
        </details>
      ) : null}
      {d.style.advisory.length || d.style.problems.length ? (
        <p className="small">
          <b>Style notes:</b> {[...d.style.problems, ...d.style.advisory].join(' ')}
        </p>
      ) : null}
      <div className="row">
        <CopyButton text={d.text}>Copy amendment</CopyButton>
        {!pl && onAmendments ? (
          <button type="button" className="btn" onClick={onAmendments}>
            Include it in the Amendments tab {'›'}
          </button>
        ) : null}
      </div>
    </div>
  );
}

/** The control on a finding. Renders nothing when there is no server to ask. */
export function AskAmendment({
  f,
  register,
  onAmendments,
}: {
  f: Pick<VFinding, 'id' | 'title'>;
  register: Register;
  /** Opens the Amendments tab at this finding (professional view). */
  onAmendments?: () => void;
}) {
  const ctl = useAmendControl();
  const [open, setOpen] = useState(false);
  const [fix, setFix] = useState('');
  const ids = { fix: useId(), count: useId(), form: useId() };
  if (!ctl) return null;
  const busy = !!ctl.busy[f.id];
  const drafted = ctl.drafted[f.id] ?? [];
  const last = ctl.last[f.id];
  const length = fix.trim().length;
  const over = length > MAX_FIX;
  const pl = register === 'plain';

  const submit = (e: FormEvent) => {
    e.preventDefault();
    if (busy) return;
    void ctl.ask(f.id, fix).then((came) => {
      if (came === 'drafted') {
        setOpen(false);
        setFix('');
      }
    });
  };

  return (
    <div className="ask-am">
      {drafted
        .slice()
        .reverse()
        .map((d) => (
          <DraftedView key={d.at} d={d} register={register} sections={ctl.sections} onAmendments={onAmendments} />
        ))}
      {last?.kind === 'held' ? (
        <div className="am held" role="alert">
          <b>No amendment can be shown for this finding</b>
          <p className="small">
            {pl
              ? 'A change was drafted, but it did not pass the checks, so it is not shown. Why:'
              : 'An amendment was drafted but failed the checks, so it is not shown. The reasons:'}
          </p>
          <ul className="wol">
            {last.reply.reasons.map((r, k) => (
              <li key={k}>{r}</li>
            ))}
          </ul>
        </div>
      ) : null}
      {last?.kind === 'error' ? (
        <p className="problem" role="alert">
          {last.message}
        </p>
      ) : null}
      {open ? (
        <form className="am ask" id={ids.form} onSubmit={submit} noValidate>
          <label className="field-label" htmlFor={ids.fix}>
            {pl ? 'Your own idea for a fix (you can leave this empty)' : 'Your own fix (optional)'}
          </label>
          <textarea
            id={ids.fix}
            rows={3}
            value={fix}
            onChange={(e) => setFix(e.target.value)}
            aria-describedby={ids.count}
            aria-invalid={over ? true : undefined}
          />
          <p className={over ? 'problem' : 'small'} id={ids.count}>
            {length.toLocaleString('en-US')} of {MAX_FIX.toLocaleString('en-US')} characters.{' '}
            {over
              ? 'Shorten it to send it.'
              : "The source's own fix is tried first, then yours, then one the tool writes."}
          </p>
          <div className="row">
            <button type="submit" className="btn primary" disabled={busy || over}>
              {busy ? 'Drafting the amendment' : 'Draft the amendment'}
            </button>
            <button type="button" className="btn" onClick={() => setOpen(false)}>
              Close
            </button>
          </div>
          <p className="small" role="status" aria-live="polite">
            {busy ? 'Drafting. This takes a moment.' : ''}
          </p>
        </form>
      ) : (
        <div className="row">
          <button type="button" className="btn" onClick={() => setOpen(true)}>
            {drafted.length ? 'Ask for another amendment' : 'Ask for an amendment'}
          </button>
        </div>
      )}
    </div>
  );
}
