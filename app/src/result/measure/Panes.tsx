// The panes of the full analysis, one per tab (demo paneOverview, paneFindings, paneMissing,
// paneRoles, paneStake, paneBigger, paneDraft).

import type { ReactNode } from 'react';
import type { Register } from '../../api/types';
import { FAM, KIND_WORDS, KINDS, REACH, VER, VERP, type Analysis, type Measure, type VFinding } from '../vm';
import {
  acceptedAms,
  billText,
  cueGroups,
  cueSpans,
  hardText,
  isOutside,
  listFindings,
  memoText,
  sevCounts,
  type Accepted,
} from '../vmText';
import { useAmendControl } from './AskAmendment';
import { CopyButton, Links, Seg } from './bits';

export interface PaneProps {
  m: Measure;
  A: Analysis;
  register: Register;
  acc: Accepted;
  card: (f: VFinding) => ReactNode;
}

function Head({ title, children }: { title: string; children: ReactNode }) {
  return (
    <div className="stack hd">
      <h2>{title}</h2>
      <p className="small">{children}</p>
    </div>
  );
}

// ---- Overview

export function Overview({ m, A, register, acc }: PaneProps) {
  const pl = register === 'plain';
  const c = sevCounts(A.findings);
  const am = A.findings.reduce((n, f) => n + f.am.length, 0);
  const L = A.purpose.ladder;
  return (
    <>
      <div className="stack">
        <h2>{A.short || 'The measure'}</h2>
        <div className="tallyb">
          <div>
            <b>{c.critical}</b>
            <span>{pl ? 'serious' : 'critical'}</span>
          </div>
          <div>
            <b>{c.significant}</b>
            <span>{pl ? 'important' : 'significant'}</span>
          </div>
          <div>
            <b>{c.minor}</b>
            <span>minor</span>
          </div>
          {pl ? null : (
            <div>
              <b>{am}</b>
              <span>amendments drafted</span>
            </div>
          )}
        </div>
        {!pl && A.cls.checks ? (
          <p className="small">
            <b>Checks applied:</b> {A.cls.checks}
          </p>
        ) : null}
        {A.live ? (
          <div className="warn">
            This analysis was produced from the text alone. Claims about outside facts were not researched and are
            marked unverified.
          </div>
        ) : null}
      </div>
      {A.purpose.stated.length ? (
        <div className="stack">
          <h3>What it says it is for</h3>
          {A.purpose.stated.map((s, i) => (
            <div className="quote" key={i}>
              {s.t} {s.w ? <span className="small">({s.w})</span> : null}
            </div>
          ))}
        </div>
      ) : null}
      {A.purpose.marketed.length ? (
        <div className="stack">
          <h3>How it has been described</h3>
          {A.purpose.marketed.map((s, i) => (
            <div className="quote" key={i}>
              {s.t}{' '}
              {s.u ? (
                <a className="small" href={s.u} target="_blank" rel="noopener noreferrer">
                  {s.l || s.u}
                </a>
              ) : (
                <span className="small">{s.l}</span>
              )}
            </div>
          ))}
        </div>
      ) : null}
      {L && !pl ? (
        <div className="stack">
          <h3>Three levels of purpose</h3>
          <dl className="kv">
            <dt>Mechanism</dt>
            <dd>{L.mechanism}</dd>
            <dt>Outcome</dt>
            <dd>{L.outcome}</dd>
            <dt>Larger aim</dt>
            <dd>{L.aim}</dd>
          </dl>
        </div>
      ) : null}
      <div className="stack">
        <h3>{pl ? 'Does it do what it says?' : 'Promise audit'}</h3>
        <p className="small">
          {pl
            ? 'Each thing the bill or its supporters say it will do, checked against what the words would actually do.'
            : 'Each promise in the title, text and public descriptions, traced to the words that would deliver it.'}
        </p>
        {A.promises.length ? (
          <ul className="plist">
            {A.promises.map((p, i) => (
              <li key={i}>
                <span className={'v v-' + p.v}>{(pl ? VERP : VER)[p.v] ?? p.v}</span>
                <b className="pp">{p.p}</b>
                {!pl && (p.src || p.prov) ? (
                  <div className="small">
                    {p.src}
                    {p.prov ? ' · ' + p.prov : ''}
                  </div>
                ) : null}
                {p.why ? <p>{p.why}</p> : null}
              </li>
            ))}
          </ul>
        ) : (
          <p className="small">No specific promise was found to check.</p>
        )}
      </div>
      {A.questions.length ? (
        <div className="stack">
          <h3>{pl ? 'Questions a careful reader would ask' : 'Reasoning trail'}</h3>
          <p className="small">
            The questions the tool wrote from this text and asked itself, with what it found.
          </p>
          {A.questions.map((q, i) => (
            <div className="q2" key={i}>
              {q.ty ? (
                <div className="chips">
                  <span className="chip">{q.ty}</span>
                </div>
              ) : null}
              <div className="qq">{q.q}</div>
              {q.a ? <div className="qa">{q.a}</div> : null}
              {q.unverified ? <div className="small">Rests on outside facts not checked here.</div> : null}
              <Links s={q.s} />
            </div>
          ))}
        </div>
      ) : null}
      <div className="stack">
        <h3>Test against your own goal</h3>
        <p className="small">
          The tool measured the text against its stated purpose. Testing it against a goal of your own needs the analysis
          service, which this version does not offer yet.
        </p>
      </div>
      {!pl ? (
        <div className="stack">
          <h3>Memo</h3>
          <p className="small">The promise audit, every finding with its words and sources, and any accepted amendments, as plain text.</p>
          <div className="row">
            <CopyButton text={memoText(m, A, acc)}>Copy the memo</CopyButton>
          </div>
        </div>
      ) : null}
    </>
  );
}

// ---- In the text

function Filters({
  A,
  kind,
  fam,
  setKind,
  setFam,
}: {
  A: Analysis;
  kind: string;
  fam: string;
  setKind: (k: string) => void;
  setFam: (k: string) => void;
}) {
  const fams = Array.from(new Set(A.findings.map((f) => f.fam).filter(Boolean)));
  return (
    <div className="row">
      <select aria-label="Filter by kind" value={kind} onChange={(e) => setKind(e.target.value)}>
        <option value="">All kinds</option>
        {KINDS.map((k) => (
          <option key={k} value={k}>
            {KIND_WORDS.professional[k]}
          </option>
        ))}
      </select>
      <select aria-label="Filter by category" value={fam} onChange={(e) => setFam(e.target.value)}>
        <option value="">All categories</option>
        {fams.map((k) => (
          <option key={k} value={k}>
            {FAM[k] ?? k}
          </option>
        ))}
      </select>
    </div>
  );
}

export function Findings(
  p: PaneProps & {
    sel: string | null;
    kind: string;
    fam: string;
    setKind: (k: string) => void;
    setFam: (k: string) => void;
    showMinor: boolean;
    setShowMinor: (on: boolean) => void;
    showCues: boolean;
    setShowCues: (on: boolean) => void;
    accept: (f: VFinding, amId: string) => void;
  },
) {
  const { A, register, sel } = p;
  const pl = register === 'plain';
  const fs = listFindings(A.findings, (f) => !isOutside(f) && !f.note, p.kind, p.fam);
  const notes = A.findings.filter((f) => f.note);
  const top = fs.filter((f) => f.sev !== 'minor' || f.id === sel);
  const minor = fs.filter((f) => f.sev === 'minor' && f.id !== sel);
  const groups = cueGroups(cueSpans(p.m.blocks, A.findings, p.m.cues));
  return (
    <>
      {pl ? (
        <Head title="Problems in the wording">
          Each one points to the exact words in the bill. Tap a highlighted passage in the bill, or a card here.
        </Head>
      ) : (
        <div className="stack hd">
          <h2>What the words do</h2>
          <p className="small">Each flag is tied to exact words in the text. Select a highlight or a card.</p>
          <Filters A={A} kind={p.kind} fam={p.fam} setKind={p.setKind} setFam={p.setFam} />
        </div>
      )}
      {top.map((f) => p.card(f))}
      {minor.length ? (
        <button type="button" className="btn" onClick={() => p.setShowMinor(!p.showMinor)}>
          {(p.showMinor ? 'Hide' : 'Show') + ' ' + minor.length + ' minor ' + (pl ? 'issue' : 'finding') + (minor.length > 1 ? 's' : '')}
        </button>
      ) : null}
      {minor.length && p.showMinor ? minor.map((f) => p.card(f)) : null}
      {!fs.length ? <p className="small">{A.findings.length ? 'No findings match these filters.' : 'No finding passed the checks.'}</p> : null}
      {notes.length ? (
        <div className="stack">
          <h3>Drafting notes</h3>
          <p className="small">Errors with no practical consequence that were found along the way. They are not counted as findings.</p>
          {notes.map((f) => {
            const am = f.am[0];
            const on = !!am && !!p.acc[am.id];
            return (
              <div className="dnote" id={'card-' + f.id} key={f.id}>
                <b>{f.title}</b>
                <span>{f.plain}</span>
                {am ? (
                  <div className="row">
                    <button type="button" className={'btn' + (on ? ' on' : '')} onClick={() => p.accept(f, am.id)}>
                      {on ? 'Fix accepted' : 'Accept the fix'}
                    </button>
                  </div>
                ) : null}
              </div>
            );
          })}
        </div>
      ) : null}
      {groups.length ? (
        <div className="stack cues">
          <h3>{pl ? 'Worth a look' : 'Phrases the library watches for'}</h3>
          <p className="small">
            {pl
              ? 'Words in this bill that have caused trouble in other laws. That is all this is. No one has checked whether they matter here.'
              : 'Cue phrases from the pattern library matched against this text. A match is not a finding: it carries no severity, no confidence and no claim about this measure. None has been reviewed and none of the questions below has been answered here.'}
          </p>
          <button type="button" className={'btn' + (p.showCues ? ' on' : '')} aria-pressed={p.showCues} onClick={() => p.setShowCues(!p.showCues)}>
            {p.showCues ? 'Hide them in the text' : 'Show them in the text'}
          </button>
          <ul className="plist cuel">
            {groups.map((g) => {
              const where = g.n + (g.n > 1 ? ' places' : ' place');
              const words = g.words.map((w, i) => (
                <span key={i}>
                  {i ? ', ' : ''}
                  <q>{w}</q>
                </span>
              ));
              return pl ? (
                <li key={g.pid}>
                  <span className="cq">
                    {words} ({where})
                  </span>
                  <div className="small">Watched for because of: {g.pname}. No one has checked this one.</div>
                </li>
              ) : (
                <li key={g.pid}>
                  <span className="cq">{g.check}</span>
                  <div className="small">
                    Matched on {words} ({where}). Library pattern: {g.pname}. Not reviewed, not answered.
                  </div>
                </li>
              );
            })}
          </ul>
        </div>
      ) : null}
    </>
  );
}

// ---- Missing and outside

export function Missing(p: PaneProps & { kind: string; fam: string }) {
  const pl = p.register === 'plain';
  const ab = listFindings(p.A.findings, (f) => f.det === 'absence', p.kind, p.fam);
  const ex = listFindings(p.A.findings, (f) => f.det === 'external', p.kind, p.fam);
  return (
    <>
      <Head title={pl ? 'What the bill leaves out' : 'What is missing'}>
        {pl
          ? 'Things a law like this would usually need, and this one does not have. There are no words to highlight, because the words are not there.'
          : 'Provisions a measure with this purpose would need and does not have. There are no words to highlight, so each is pinned to where it would belong.'}
      </Head>
      {ab.length ? ab.map((f) => p.card(f)) : <p className="small">None found.</p>}
      <Head title={pl ? 'What you can only see from outside the bill' : 'Outside the text'}>
        {pl
          ? 'Things you would not know from reading the bill alone, such as who else is involved and what has happened before.'
          : 'What only research beyond the measure can show: other actors, existing law, past behavior.'}
      </Head>
      {ex.length ? ex.map((f) => p.card(f)) : <p className="small">None recorded.</p>}
    </>
  );
}

// ---- Conflicts of interest

export function ConflictList({ A, full }: { A: Analysis; full: boolean }) {
  return (
    <ul className="plist rl">
      {A.conflicts.map((r, i) => (
        <li key={i}>
          <b className="pp">{r.claim || r.who}</b>
          {r.support === 'unconfirmed' ? (
            <span className="small"> (not confirmed by a source the tool read; worth checking)</span>
          ) : r.support === 'partly' ? (
            <span className="small"> (partly confirmed by sources; some links are not)</span>
          ) : null}
          {full ? (
            <>
              {r.detail ? <p>{r.detail}</p> : null}
              {r.chain.length ? (
                <ol className="small">
                  {r.chain.map((l, j) => (
                    <li key={j}>
                      {l.tie}
                      {l.date === 'date unknown' ? ' (date unknown)' : ''}
                      {l.support === 'unconfirmed' ? ' (' + (l.note || 'not confirmed by a source the tool read') + ')' : ''}
                      <Links s={l.s} />
                    </li>
                  ))}
                </ol>
              ) : null}
              <Links s={r.s} />
              {r.unverified ? <div className="small">From general knowledge, not checked against a source.</div> : null}
            </>
          ) : null}
        </li>
      ))}
    </ul>
  );
}

export function Roles({ A, register }: PaneProps) {
  const pl = register === 'plain';
  const rs = A.conflicts;
  return (
    <>
      <Head title="Conflicts of interest">
        {pl
          ? 'People first, then offices, then institutions. Each tie is stated as its source reports it. Nothing here says anyone acted wrongly.'
          : 'Individuals first, then offices, then institutions. Each tie is stated as its source reports it. No misconduct is alleged.'}
      </Head>
      {rs.length ? (
        <div className="stack">
          <ConflictList A={A} full={true} />
        </div>
      ) : null}
      {A.conf_note && !rs.length ? (
        <div className="stack">
          <p className="lead">{A.conf_note}</p>
        </div>
      ) : A.conf_note && !rs.some((r) => r.level === 'person') ? (
        <p className="small">{A.conf_note}</p>
      ) : null}
      {!rs.length && !A.conf_note ? <p className="small">No conflict of interest was found.</p> : null}
      {A.live && rs.length ? (
        <div className="warn">
          {pl
            ? 'The people named here come from general knowledge and were not checked against sources. Confirm who holds each job today.'
            : 'Named individuals and ties are drawn from general knowledge and were not verified against sources. Confirm the current officeholders.'}
        </div>
      ) : null}
    </>
  );
}

// ---- Stakeholders

export function Stake({ A, register }: PaneProps) {
  const pl = register === 'plain';
  const by = new Map<string, { f: VFinding; why: string; s: Analysis['stake'][number]['s'] }[]>();
  for (const f of A.findings) for (const v of f.two?.views ?? []) by.set(v.r, [...(by.get(v.r) ?? []), { f, why: v.why, s: v.s }]);
  const st = A.stake.filter((r) => r.s.length || by.has(r.id) || r.unconfirmed.length);
  const inferred = A.stake.filter((r) => !r.s.length && !by.has(r.id) && !r.unconfirmed.length);
  return (
    <>
      <Head title={pl ? 'Who is affected, and what they have said' : 'Stakeholders and documented positions'}>
        {pl
          ? 'Only what each group has actually said or done is shown, with its source.'
          : 'Only stated or documented positions are shown, each with a source.'}
      </Head>
      {st.length ? (
        <div className="stack">
          <ul className="plist">
            {st.map((r) => (
              <li key={r.id}>
                <b className="pp">{r.role}</b>
                {r.s.length ? (
                  <>
                    <p>{r.want}</p>
                    <Links s={r.s} />
                  </>
                ) : null}
                {/* D143 (audit item B11): a position whose source did not pass is a suggestion, shown without it. */}
                {r.unconfirmed.map((u, i) => (
                  <p key={'u' + i} className="small">
                    {(pl ? 'Reported, but we could not confirm the source: ' : 'Reported position, source not confirmed: ') + (u.who ? u.who + ': ' : '') + u.said}
                  </p>
                ))}
                {(by.get(r.id) ?? []).map((x, i) => (
                  <div key={i}>
                    <p>{x.why}</p>
                    <Links s={x.s} />
                  </div>
                ))}
              </li>
            ))}
          </ul>
        </div>
      ) : (
        <div className="stack">
          <p>No documented positions have been recorded for this measure.</p>
        </div>
      )}
      {inferred.length ? (
        <div className="stack">
          <h3>{pl ? 'Others with something at stake' : 'Other roles with a stake'}</h3>
          <p className="small">
            {pl
              ? 'Groups the analysis expects to care about this bill. What each one wants is a suggestion, not something they have said.'
              : 'Roles the analysis infers have a stake. Each interest is a suggestion, not a documented position.'}
          </p>
          <ul className="plist">
            {inferred.map((r) => (
              <li key={r.id}>
                <b className="pp">{r.role}</b>
                {r.g ? <span className="small"> {r.g}</span> : null}
                {r.want ? <p>{r.want}</p> : null}
              </li>
            ))}
          </ul>
        </div>
      ) : null}
    </>
  );
}

// ---- Bigger picture

export function BiggerPane({ A, register }: PaneProps) {
  const B = A.bigger;
  if (!B) return A.pcues.length ? <Cues A={A} register={register} /> : <p className="small">Not available.</p>;
  return (
    <>
      <div className="stack hd">
        <h2>The bigger picture{B.issue ? ': ' + B.issue : ''}</h2>
        {B.lead ? <p className="lead">{B.lead}</p> : null}
        <p className="small">These are context notes, not defects. A measure is not flawed for being narrow.</p>
      </div>
      {B.map.length ? (
        <div className="scroll-x">
          <table className="tbl">
            <thead>
              <tr>
                <th>Part of the issue</th>
                <th>Reach</th>
                <th>Note</th>
              </tr>
            </thead>
            <tbody>
              {B.map.map((r, i) => (
                <tr key={i}>
                  <td>
                    <b>{r.part}</b>
                  </td>
                  <td>
                    <span className={'reach r-' + r.reach}>{REACH[r.reach] ?? r.reach}</span>
                  </td>
                  <td>
                    {r.note}
                    {r.checked ? <span className="small"> {r.checked}</span> : null}
                    <Links s={r.s} />
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : null}
      {B.binding.length ? (
        <div className="stack">
          <h3>What a binding version would need</h3>
          <div className="scroll-x">
            <table className="tbl">
              <thead>
                <tr>
                  <th>Goal</th>
                  <th>Needed in a bill</th>
                </tr>
              </thead>
              <tbody>
                {B.binding.map((r, i) => (
                  <tr key={i}>
                    <td>
                      <b>{r.goal}</b>
                    </td>
                    <td>{r.need}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      ) : null}
      {B.others.length ? (
        <div className="stack">
          <h3>How others have approached the untouched parts</h3>
          {B.others.map((o, i) => (
            <div key={i}>
              {o.u ? (
                <a href={o.u} target="_blank" rel="noopener noreferrer">
                  {o.l}
                </a>
              ) : (
                <b>{o.l}</b>
              )}
              <div className="small">{o.n}</div>
            </div>
          ))}
        </div>
      ) : null}
      <Cues A={A} register={register} />
      {/* D143 (audit item B8): findings dropped because current law already covers them, for professional readers. */}
      {register === 'professional' && A.covered.length ? (
        <div className="stack">
          <h3>Checked and covered by current law</h3>
          <ul className="plist">
            {A.covered.map((d, i) => (
              <li key={i}>
                {d.t}
                {d.c.length ? <span className="small"> ({d.c.join(', ')})</span> : null}
              </li>
            ))}
          </ul>
        </div>
      ) : null}
    </>
  );
}

/** D142 (audit item A4): cues under their own heading. Each is a procedural fact, where it came
 * from and the question to ask, with no severity: it says nothing about whether the measure fails. */
function Cues({ A, register }: { A: Analysis; register: Register }) {
  if (!A.pcues.length) return null;
  const pl = register === 'plain';
  return (
    <div className="stack cues">
      <h3>{pl ? 'Worth a look' : 'Cues'}</h3>
      <p className="small">
        {pl
          ? 'Facts about how this bill was handled, and a question to ask about each. They are not problems found in the bill.'
          : 'Procedural facts, where each was recorded, and the question each raises. A cue carries no severity and makes no claim about the measure.'}
      </p>
      <ul className="plist cuel">
        {A.pcues.map((c, i) => (
          <li key={i}>
            <div>{pl ? c.fact.plain : c.fact.professional}</div>
            {c.prov ? <div className="small">{c.prov}</div> : null}
            <div className="cq">{pl ? c.q.plain : c.q.professional}</div>
          </li>
        ))}
      </ul>
    </div>
  );
}

// ---- Amendments

export function Draft(
  p: PaneProps & {
    out: 'bill' | 'rewrite';
    setOut: (o: 'bill' | 'rewrite') => void;
    accept: (f: VFinding, amId: string) => void;
    showMarked: () => void;
  },
) {
  const { A, m, acc } = p;
  const asking = useAmendControl() !== null;
  const ac = acceptedAms(A, acc);
  const enacted = A.cls.force === 'binding';
  const fs = A.findings.filter((f) => f.am.length);
  const head = (
    <Head title="Amendments">Choose the amendments to include. Then produce them as a new bill or as a rewrite of this text.</Head>
  );
  if (A.cls.force === 'none') {
    return (
      <>
        {head}
        <div className="stack">
          <p>
            This measure has no force of law, so there is no text to amend into force. The Bigger picture tab shows what a
            binding bill would need.
          </p>
        </div>
      </>
    );
  }
  if (!fs.length) {
    return (
      <>
        {head}
        <div className="stack">
          <p>No amendments have been drafted for this measure.</p>
          {asking ? (
            <p className="small">
              Ask for one on any finding: open its card and choose Ask for an amendment. What is drafted appears here.
            </p>
          ) : null}
        </div>
      </>
    );
  }
  const bill = billText(m.blocks, A, acc);
  return (
    <>
      {head}
      <div className="stack">
        {fs.map((f) => (
          <div className="amg" id={'amg-' + f.id} key={f.id}>
            <p className="small">{f.title}</p>
            {f.am.map((am) => {
              const on = !!acc[am.id];
              return (
                <div className={'am' + (on ? ' acc' : '')} key={am.id}>
                  <div className="row between">
                    <b>{am.label}</b>
                    <button type="button" className={'btn' + (on ? ' on' : '')} aria-pressed={on} onClick={() => p.accept(f, am.id)}>
                      {on ? 'Included' : 'Include'}
                    </button>
                  </div>
                  <div className="instr">{am.instr}</div>
                  {am.cost ? <p className="small">{am.cost}</p> : null}
                </div>
              );
            })}
          </div>
        ))}
      </div>
      <div className="stack">
        <h3>Output ({ac.length} included)</h3>
        <Seg
          label="Output"
          value={p.out}
          options={[
            ['bill', 'New bill'],
            ['rewrite', 'Rewrite of this text'],
          ]}
          onChange={p.setOut}
        />
        {!ac.length ? (
          <p className="small">Include at least one amendment to produce an output.</p>
        ) : p.out === 'bill' ? (
          <>
            <p className="small">
              {enacted
                ? 'This law is already enacted, so the changes are written as a new bill that amends it.'
                : 'This bill is not yet law, so the new bill is its full text with the included changes written in.'}
            </p>
            <pre className="out bill">{bill}</pre>
            <div className="row">
              <CopyButton text={bill} primary>
                Copy the bill
              </CopyButton>
            </div>
          </>
        ) : (
          <>
            <p className="small">The text column shows this measure with the included changes marked.</p>
            <div className="row">
              <button type="button" className="btn primary" onClick={p.showMarked}>
                Show the marked-up text
              </button>
              <CopyButton text={hardText(m.blocks, A, acc)}>Copy the rewritten text</CopyButton>
            </div>
          </>
        )}
        {ac.length ? (
          <>
            <div className="row">
              <button type="button" className="btn" disabled aria-describedby="retest-why">
                Re-test with these changes
              </button>
            </div>
            <p className="small" id="retest-why">
              Re-testing the amended text needs the analysis service, which this version does not offer yet.
            </p>
          </>
        ) : null}
      </div>
    </>
  );
}
