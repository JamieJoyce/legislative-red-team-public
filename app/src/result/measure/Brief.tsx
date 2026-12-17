// The one-page summary (demo briefHTML): what the measure is, whether it does what it says, its
// biggest problems, any conflicts of interest and the bigger picture, on one sheet.

import type { Register } from '../../api/types';
import { VER, VERP, type Analysis, type Measure } from '../vm';
import { order, walkSteps, type WalkOrder } from '../vmText';
import { Gloss, SevTag } from './bits';
import { ConflictList } from './Panes';

export function Brief({
  m,
  A,
  register,
  how,
  onStep,
  onMode,
}: {
  m: Measure;
  A: Analysis;
  register: Register;
  how: WalkOrder;
  onStep: (i: number) => void;
  onMode: (v: 'step' | 'full') => void;
}) {
  const pl = register === 'plain';
  const top = order(A.findings)
    .filter((f) => f.sev !== 'minor' && !f.two)
    .slice(0, 5);
  const steps = walkSteps(m.blocks, A.findings, how);
  const B = A.bigger;
  const untouched = B ? B.map.filter((r) => r.reach === 'untouched') : [];
  return (
    <div className="brief">
      <article className="bsheet">
        <span className="eyebrow">One-page summary</span>
        {A.cite ? <p className="bk">{A.cite}</p> : null}
        <h2 className="bt">{A.short || 'The measure'}</h2>
        <section>
          <h3>{pl ? 'What this is' : 'Classification'}</h3>
          {A.cls.banner ? (
            <p className="bl">
              <Gloss text={A.cls.banner} />
            </p>
          ) : null}
        </section>
        <section>
          <h3>{pl ? 'Does it do what it says?' : 'Promise audit'}</h3>
          {A.promises.length ? (
            <ul className="bprom">
              {A.promises.map((p, i) => (
                <li key={i}>
                  <span className={'v v-' + p.v}>{(pl ? VERP : VER)[p.v] ?? p.v}</span>
                  <div>
                    <b>{p.p}</b>
                    {p.why ? <p>{p.why}</p> : null}
                  </div>
                </li>
              ))}
            </ul>
          ) : (
            <p className="small">No specific promise was found to check.</p>
          )}
        </section>
        {top.length ? (
          <section>
            <h3>{pl ? 'The biggest problems' : 'Principal findings'}</h3>
            {top.map((f) => {
              const k = steps.findIndex((s) => s.t === 'f' && s.f.id === f.id);
              return (
                <div className="bitem" key={f.id}>
                  <div className="tags">
                    <SevTag f={f} register={register} />
                  </div>
                  <h4>{f.title}</h4>
                  {f.plain ? (
                    <p>
                      <Gloss text={f.plain} />
                    </p>
                  ) : null}
                  {pl && f.use ? <p className="bwhy">{f.use}</p> : null}
                  <button type="button" className="btn lk" onClick={() => onStep(k)}>
                    {pl ? 'See it in the bill' : 'Show in text'} {'›'}
                  </button>
                </div>
              );
            })}
          </section>
        ) : null}
        {A.conflicts.length ? (
          <section>
            <h3>Conflicts of interest</h3>
            <ConflictList A={A} full={false} />
          </section>
        ) : null}
        {B ? (
          <section>
            <h3>The bigger picture</h3>
            {B.lead ? <p className="bl">{B.lead}</p> : null}
            {untouched.length ? (
              <>
                <p>
                  <b>{pl ? 'Not touched by this bill:' : 'Untouched:'}</b>
                </p>
                <ul>
                  {untouched.map((r, i) => (
                    <li key={i}>{r.part}</li>
                  ))}
                </ul>
              </>
            ) : null}
          </section>
        ) : null}
        <section className="bfoot">
          <p className="small">
            {pl
              ? 'This summary describes what the wording allows. It does not take a side on the policy. Some points rest on research that should be checked against the sources linked in the full analysis.'
              : 'Describes what the wording permits; takes no position on the policy. Sources and confidence levels are in the full analysis.'}
          </p>
          <div className="row">
            <button type="button" className="btn primary" onClick={() => onMode('step')}>
              Step through it
            </button>
            <button type="button" className="btn" onClick={() => onMode('full')}>
              Open the full analysis
            </button>
          </div>
        </section>
      </article>
    </div>
  );
}
