// A finding card (demo cardHTML): its tags and title as a button that shows or hides the body.
// The body has the quoted words, the explanation, why it matters, the specifics with their
// sources, the two sides where people have stated them, the sources, a way to the drafted
// amendments, and, on a finished run, the control to ask for one (AskAmendment.tsx).

import type { Register } from '../../api/types';
import { DET, POS, type Analysis, type TwoSided, type VFinding } from '../vm';
import { famLabel } from '../vmText';
import { AskAmendment } from './AskAmendment';
import { Gloss, KindTag, Links, SevTag } from './bits';

/** demo chipRow(). */
export function Chips({ f, register }: { f: VFinding; register: Register }) {
  const pro = register === 'professional';
  return (
    <span className="tags">
      <SevTag f={f} register={register} />
      <KindTag f={f} register={register} />
      {pro ? (
        <>
          <span className="chip">{DET[f.det] ?? f.det}</span>
          {f.fam ? <span className="chip">{famLabel(f.fam)}</span> : null}
          {f.conf ? <span className="chip">confidence {f.conf}</span> : null}
        </>
      ) : null}
      {f.two && f.kind !== 'tradeoff' && pro ? <span className="chip">two-sided</span> : null}
      {f.unverified ? <span className="chip">unverified</span> : null}
      {/* D143 (audit item C6): a tradeoff marked important to weigh, in the project lead's words. */}
      {f.weigh ? <span className="chip">important to weigh</span> : null}
    </span>
  );
}

/** demo twoHTML(): the reasons people have given on each side, and who said what. No verdict. */
export function TwoSides({ t, A, register }: { t: TwoSided; A: Analysis; register: Register }) {
  const pl = register === 'plain';
  const roles = new Map(A.stake.map((r) => [r.id, r.role]));
  const kc = t.keep.length || t.close.length;
  return (
    <div className="two">
      <h3>{pl ? 'What people on different sides have said' : 'Documented positions'}</h3>
      {kc ? (
        <div className="two-g">
          <div>
            <b>{pl ? 'Reasons given to leave it' : 'Reasons given for the wording'}</b>
            <ul>
              {t.keep.map((x, i) => (
                <li key={i}>{x}</li>
              ))}
            </ul>
          </div>
          <div>
            <b>{pl ? 'Reasons given to change it' : 'Reasons given against it'}</b>
            <ul>
              {t.close.map((x, i) => (
                <li key={i}>{x}</li>
              ))}
            </ul>
          </div>
        </div>
      ) : null}
      {t.dec ? (
        <p>
          <b>{pl ? 'The open question: ' : 'Deciding question: '}</b>
          {t.dec}
        </p>
      ) : null}
      {t.views.length ? (
        <ul className="plist vl">
          {t.views.map((v, i) => (
            <li key={i}>
              <div>
                <b className="pp">{roles.get(v.r) ?? v.r}</b> <span className={'v pos-' + v.pos}>{POS[v.pos]}</span>
              </div>
              <p>{v.why}</p>
              <Links s={v.s} />
            </li>
          ))}
        </ul>
      ) : null}
      <p className="small">
        {pl
          ? 'Only positions someone has actually stated are shown, each with its source. The tool takes no side.'
          : 'Only stated positions with a source are shown. The tool takes no position.'}
      </p>
    </div>
  );
}

export function Card({
  f,
  A,
  register,
  open,
  selected,
  onToggle,
  onAmendments,
}: {
  f: VFinding;
  A: Analysis;
  register: Register;
  open: boolean;
  selected: boolean;
  onToggle: () => void;
  onAmendments?: () => void;
}) {
  const pl = register === 'plain';
  const quotes = f.a.map((a) => a.q).filter(Boolean);
  const bodyId = 'body-' + f.id;
  return (
    <article className={'card k-' + f.kind + (selected ? ' sel' : '')} id={'card-' + f.id} data-card={f.id}>
      <h3 className="ch">
        <button type="button" className="head" aria-expanded={open} aria-controls={bodyId} onClick={onToggle}>
          <Chips f={f} register={register} />
          <span className="ttl">{f.title}</span>
          <span className="tog">
            <span>{open ? 'Hide' : 'Show'}</span>
            <span className={'caret' + (open ? ' up' : '')} aria-hidden="true" />
          </span>
        </button>
      </h3>
      {open ? (
        <div className="body" id={bodyId}>
          {quotes.length ? <div className="quote">{quotes.map((q) => '“' + q + '”').join(' · ')}</div> : null}
          {f.plain ? (
            <div className="plain">
              <Gloss text={f.plain} />
            </div>
          ) : null}
          {!pl && f.tech ? (
            <div className="plain">
              <Gloss text={f.tech} />
            </div>
          ) : null}
          {f.use ? <div className="why">{f.use}</div> : null}
          {/* D142 (audit item B2): a held finding research could not settle stays shown with its
              rating, labeled with the question it turns on, in the project lead's words. */}
          {/* D143 (audit item B7): where a missing provision would belong. */}
          {f.goes ? <div className="why">{(pl ? 'Where it would go: ' : 'Where the missing provision belongs: ') + f.goes}</div> : null}
          {/* D147 (audit item D4): the safeguards from the demo's list that would close a conflict. */}
          {f.sg.length ? (
            <div className="why">
              <strong>{pl ? 'What could prevent this:' : 'Safeguards that would close it:'}</strong> {f.sg.join(' ')}
            </div>
          ) : null}
          {/* D143 (audit item B3): shown, labeled as resting on a reading of law not checked. */}
          {f.unl.length ? (
            <div className="wc">
              <strong>{pl ? 'Rests on a reading of law we have not checked:' : 'Rests on statements of law the tool could not check:'}</strong>{' '}
              {f.unl.join(' ')}
            </div>
          ) : null}
          {f.wc ? (
            <div className="wc">
              <strong>Question worth considering:</strong> {f.wc}
            </div>
          ) : null}
          {/* Shown only with something in it (D134): an empty "The specifics (0)" told the
              reader nothing. The professional view still shows what research left open. */}
          {f.inq && (f.inq.items.length > 0 || (!pl && f.inq.open)) ? (
            <details className="legal">
              <summary>
                {pl ? 'The specifics' : 'Specifics'} ({f.inq.items.length})
              </summary>
              {f.inq.q ? <p className="iq">{f.inq.q}</p> : null}
              <ol className="wol">
                {f.inq.items.map((it, i) => (
                  <li key={i}>
                    <b>{it.h}</b> {it.d}
                    <Links s={it.s} />
                  </li>
                ))}
              </ol>
              {f.inq.open && !pl ? (
                <p className="small">
                  <b>Still unknown:</b> {f.inq.open}
                </p>
              ) : null}
            </details>
          ) : null}
          {f.two ? <TwoSides t={f.two} A={A} register={register} /> : null}
          <Links s={f.s} />
          {!pl && f.am.length && onAmendments ? (
            <div className="row">
              <button type="button" className="btn" onClick={onAmendments}>
                {f.am.length > 1 ? f.am.length + ' amendments drafted' : 'Amendment drafted'} {'›'}
              </button>
            </div>
          ) : null}
          <AskAmendment f={f} register={register} onAmendments={onAmendments} />
        </div>
      ) : null}
    </article>
  );
}
