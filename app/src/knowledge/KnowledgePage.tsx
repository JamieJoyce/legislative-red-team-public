// The Knowledge base (roadmap M2 step 8.7; D180, D185, D186, D187, D188): the demo's Knowledge
// base page, rebuilt in the tool, with the demo's layout and text but the tool's own material,
// read from the server (GET /knowledge, api/knowledge_page.py). It sits inside the front page's
// top bar and footer, unchanged.
//
// Its tabs are the demo's, less two-sided patterns, which the tool does not use yet (D185):
//   patterns, standards, method, follow-up questions, conflicts of interest, source index,
//   measure types, question types, glossary.
// Each tab has its own address, /knowledge/<tab>, so a link or a reload opens the same tab.
//
// What differs from the demo, and why:
//   - Weakness patterns lists all of the tool's patterns with no vetting or "proposed" label (D185).
//   - Method lists the tool's own steps and the checks every result passes, not the demo's.
//   - Follow-up questions says what the tool's research step does; the tool writes its own
//     question for each serious finding rather than reading the demo's table (D185).
//   - Conflicts of interest is the guide the conflicts step reads (D186), with D187's sentence.
//   - Source index lists the publications the knowledge index was built from.

import { useEffect, useMemo, useState } from 'react';
import type { AnalysisSource } from '../api/client';
import type { Knowledge, KnowledgePattern } from '../api/types';
import { Footer, TopBar } from '../front/FrontPage';
import { navigate } from '../router';
import { DET, FAM, FUNC, GLOSS, QTYPES, VEH } from './demoText';
import '../front/front.css';
import './knowledge.css';

export const TABS = [
  ['patterns', 'Weakness patterns'],
  ['standards', 'Official standards'],
  ['method', 'Method'],
  ['rules', 'Follow-up questions'],
  ['coi', 'Conflicts of interest'],
  ['sources', 'Source index'],
  ['types', 'Measure types'],
  ['questions', 'Question types'],
  ['glossary', 'Glossary'],
] as const;
export type Tab = (typeof TABS)[number][0];

export function tabFrom(given: string | undefined): Tab {
  return (TABS.find((t) => t[0] === given)?.[0] ?? 'patterns') as Tab;
}

/** The patterns that match a search and a detection kind, as the demo filters them. */
export function filterPatterns(all: KnowledgePattern[], query: string, detect: string): KnowledgePattern[] {
  const q = query.trim().toLowerCase();
  return all.filter(
    (p) =>
      (!detect || p.detect === detect) &&
      (!q || [p.name, p.plain, ...p.headings].join(' ').toLowerCase().includes(q)),
  );
}

const SUBJECT: Record<string, string> = { 'pack-ai': 'AI subject pack' };

function Ext({ href, children }: { href?: string; children: React.ReactNode }) {
  return href ? (
    <a href={href} target="_blank" rel="noopener">
      {children}
    </a>
  ) : (
    <>{children}</>
  );
}

function Patterns({ k }: { k: Knowledge }) {
  const [q, setQ] = useState('');
  const [det, setDet] = useState('');
  const shown = useMemo(() => filterPatterns(k.patterns, q, det), [k.patterns, q, det]);
  const groups = [
    ...Object.keys(FAM),
    ...Array.from(new Set(k.patterns.map((p) => p.family))).filter((f) => !(f in FAM)),
  ];
  return (
    <>
      <div className="row">
        <input
          type="search"
          placeholder="Search patterns"
          aria-label="Search patterns"
          value={q}
          onChange={(e) => setQ(e.target.value)}
        />
        <select aria-label="How it can be detected" value={det} onChange={(e) => setDet(e.target.value)}>
          <option value="">Any detection</option>
          {Object.entries(DET).map(([key, label]) => (
            <option key={key} value={key}>
              {label}
            </option>
          ))}
        </select>
        <span className="small" aria-live="polite">
          {shown.length} shown
        </span>
      </div>
      {groups.map((f) => {
        const g = shown.filter((p) => p.family === f);
        if (!g.length) return null;
        return (
          <section className="kgroup" key={f}>
            <h2>
              {(FAM as Record<string, string>)[f] ?? f} · {g.length}
            </h2>
            <div className="grid2">
              {g.map((p) => (
                <div className="pat" key={p.id}>
                  <b>{p.name}</b>
                  <div className="chips">
                    <span className="chip">{(DET as Record<string, string>)[p.detect] ?? p.detect}</span>
                    <span className="chip">{SUBJECT[p.origin] ?? 'any subject'}</span>
                  </div>
                  <div>{p.plain}</div>
                  {p.check ? (
                    <div className="small">
                      <b>What to check:</b> {p.check}
                    </div>
                  ) : null}
                  {p.fix ? (
                    <div className="small">
                      <b>Standard fix:</b> {p.fix}
                    </div>
                  ) : null}
                  {p.records ? (
                    <div className="small">
                      Drawn from {p.records} record{p.records === 1 ? '' : 's'} in the knowledge index
                    </div>
                  ) : null}
                </div>
              ))}
            </div>
          </section>
        );
      })}
      <p className="small">
        Every pattern is written to apply to a bill on any subject, with an instruction for what to check. A small
        number that only make sense for one subject are kept in a subject pack and used only when a bill is about that
        subject.
      </p>
      <p className="small">
        Each pattern is drawn from records in the knowledge index: drafting manuals, court decisions, oversight reports
        and legal scholarship, every one checked against its source.
      </p>
    </>
  );
}

function Standards({ k }: { k: Knowledge }) {
  return (
    <>
      <p className="lead">
        Congress and the executive branch publish standards for how legislation should be written. None of them is
        binding, and none addresses enforcement design, preemption or penalties.
      </p>
      <div className="sheet scroll-x">
        <table className="tbl">
          <thead>
            <tr>
              <th>Standard</th>
              <th>Issued by</th>
              <th>What it says</th>
            </tr>
          </thead>
          <tbody>
            {k.standards.map((x) => (
              <tr key={x.n}>
                <td>
                  <Ext href={x.u}>
                    <b>{x.n}</b>
                  </Ext>
                  {x.public === false ? <div className="small">Not officially published</div> : null}
                </td>
                <td>{x.who}</td>
                <td>{x.says}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      {k.tensions.length ? (
        <div className="sheet">
          <h2>Where the library's advice is in tension with the manuals or current law</h2>
          <div className="scroll-x">
            <table className="tbl">
              <thead>
                <tr>
                  <th>Topic</th>
                  <th>The library advises</th>
                  <th>The manual or current law says</th>
                </tr>
              </thead>
              <tbody>
                {k.tensions.map((x) => (
                  <tr key={x.topic}>
                    <td>
                      <b>{x.topic}</b>
                    </td>
                    <td>{x.says}</td>
                    <td>
                      {x.but}
                      {x.src ? (
                        <div className="small">
                          <Ext href={x.url}>{x.src}</Ext>
                        </div>
                      ) : null}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      ) : null}
    </>
  );
}

/**
 * The five stages the Method tab sorts the steps into (D208), grouped by what the steps do, in a
 * rough order. The real order is the waits in api/pipeline.py DEPENDS_ON: some steps in a stage
 * wait for others, and Stakeholders and bigger picture (P09) waits only for Classify (P01), so it
 * starts before stages 3 and 4. Stage names and lines are Claude's words, approved in the D208
 * mockup. A step no stage names goes in "Other steps", so a new step is never hidden.
 */
export const STAGES: readonly { name: string; line: string; ids: readonly string[] }[] = [
  { name: 'Understand the measure', line: 'Comes first. Most later steps read what these find.', ids: ['P01', 'P02'] },
  {
    name: 'Look for weak spots',
    line: 'Seven readings, each from a different angle.',
    ids: ['P03', 'P04', 'P05', 'P06', 'PC', 'PW', 'PR'],
  },
  { name: 'Test every finding', line: 'Findings are argued against, merged, and the serious ones researched when deep research is on.', ids: ['P07', 'P08', 'PK'] },
  {
    name: 'Check against the law',
    line: 'Every claim about other laws is checked against their official text.',
    ids: ['P10', 'PL'],
  },
  { name: 'Explain it', line: 'Who is affected, and every finding in two kinds of language.', ids: ['P09', 'P11'] },
];

/** The steps the server sends, grouped by stage; empty stages are left out, unknown steps kept. */
export function stagesOf(steps: Knowledge['method']['steps']) {
  const byId = new Map(steps.map((x) => [x.id, x]));
  const named = new Set(STAGES.flatMap((st) => st.ids));
  const out = STAGES.map((st) => ({
    name: st.name,
    line: st.line,
    steps: st.ids.flatMap((id) => (byId.has(id) ? [byId.get(id)!] : [])),
  }));
  const other = steps.filter((x) => !named.has(x.id));
  if (other.length) out.push({ name: 'Other steps', line: 'Steps not yet placed in a stage.', steps: other });
  return out.filter((st) => st.steps.length > 0);
}

/** Short titles for the nine checks, in Claude's words (D208), matched by the check's opening words. */
const CHECK_TITLES: readonly [string, string][] = [
  ['Every quoted passage', 'Quotes are real'],
  ['A finding that cites a knowledge-index record', 'Pattern labels are traceable'],
  ['Every factual claim', 'Facts carry a source and date'],
  ['Every generated string', 'Writing passes the style check'],
  ['Every amendment', 'Amendments apply cleanly'],
  ['Every statement of law carries', 'Law is quoted from its source'],
  ['A separate checker', 'A second checker confirms the quote'],
  ['Statements of law come only', 'Only current law'],
  ['Every claim that the law requires', 'Claims that a law says nothing were searched'],
];

export function checkTitle(check: string): string | null {
  return CHECK_TITLES.find(([start]) => check.startsWith(start))?.[1] ?? null;
}

const METHOD_PARTS = [
  ['method-steps', 'How a measure is red-teamed'],
  ['method-checks', 'What a finding must pass'],
  ['method-writing', 'How the tool writes'],
] as const;

function Rules({ title, rules }: { title: string; rules: string[] }) {
  return (
    <div className="sheet">
      <h3 className="mrules-h">
        {title} <span>{rules.length}</span>
      </h3>
      <ul>
        {rules.map((x) => (
          <li key={x}>{x}</li>
        ))}
      </ul>
    </div>
  );
}

function Method({ k }: { k: Knowledge }) {
  const s = k.style;
  const [at, setAt] = useState<string>(METHOD_PARTS[0][0]);
  const stages = stagesOf(k.method.steps);
  return (
    <div className="method">
      <nav className="msub" aria-label="Method sections">
        {METHOD_PARTS.map(([id, name]) => (
          <a key={id} href={'#' + id} aria-current={at === id ? 'true' : undefined} onClick={() => setAt(id)}>
            {name}
          </a>
        ))}
      </nav>
      <section id="method-steps" className="mblk">
        <h2 className="mh">How a measure is red-teamed</h2>
        <p className="ml">
          {k.method.steps.length} steps in {stages.length} stages. Stages are grouped by what the steps do, in a rough order. Some steps wait for others. Click a step to read
          what it does.
        </p>
        <ol className="mflow">
          {stages.map((st, i) => (
            <li key={st.name} className="mstage">
              <p className="mstage-n">Stage {i + 1}</p>
              <h3>{st.name}</h3>
              <p className="mstage-l">{st.line}</p>
              {st.steps.map((x) => (
                <details key={x.id} className="mstep">
                  <summary>{x.name}</summary>
                  <p>{x.does}</p>
                </details>
              ))}
            </li>
          ))}
        </ol>
      </section>
      <section id="method-checks" className="mblk">
        <h2 className="mh">What a finding must pass before it is shown</h2>
        <p className="ml">A finding is shown only if it passes every check below. One that fails is held back, not shown with a warning.</p>
        {/* Numbered, because a check's own text can name another by number ("Gates 6 and 7"). */}
        <ol className="mchecks">
          {k.method.checks.map((x, i) => {
            const t = checkTitle(x);
            return (
              <li key={x} className="mcheck">
                <span className="mtick" aria-hidden="true">
                  ✓
                </span>
                <span className="mnum">Check {i + 1}</span>
                {t ? <b>{t}</b> : null}
                <p>{x}</p>
              </li>
            );
          })}
        </ol>
      </section>
      <section id="method-writing" className="mblk">
        <h2 className="mh">How the tool writes</h2>
        <p className="ml">
          Every stored analysis, every knowledge base entry and every new analysis is written to this guide and checked
          against it before it is shown.
        </p>
        <blockquote className="mtest">{s.test}</blockquote>
        <div className="mrules">
          <Rules title="Rules for all text" rules={s.all} />
          <Rules title="Plain language" rules={s.plain} />
          <Rules title="Professional" rules={s.pro} />
        </div>
        <h3 className="mex-h">Examples</h3>
        <ul className="mexs">
          {s.examples.map((e) => (
            <li key={e.bad} className="mex">
              <div className="mex-bad">
                <span className="mlab">Fails the guide</span>
                <p className="mex-said">
                  <del>{e.bad}</del>
                </p>
                <p className="mex-why">{e.why}</p>
              </div>
              <div className="mex-good">
                <div>
                  <span className="mlab ok">Plain language</span>
                  <p>{e.plain}</p>
                </div>
                <div>
                  <span className="mlab ok">Professional</span>
                  <p>{e.pro}</p>
                </div>
              </div>
            </li>
          ))}
        </ul>
      </section>
    </div>
  );
}

function FollowUp() {
  return (
    <>
      <p className="lead">
        A serious finding is not finished when it names a general weakness. When the reader chooses deep research, the
        tool asks a specific follow-up question about each serious finding: exactly which people, agencies, records or
        conduct the weakness leaves uncovered.
      </p>
      <div className="sheet">
        <h2>How each question is answered</h2>
        <ol className="steps">
          <li>The question is written for that finding and that measure, not taken from a fixed list.</li>
          <li>The tool searches the web and reads each page it relies on in full.</li>
          <li>
            An answer is kept only when the passage it rests on is found on that page word for word, and each source
            shows its address and date.
          </li>
          <li>What cannot be confirmed is listed as still open, never dropped.</li>
          <li>Regular research leaves this step out, so it is cheaper; the findings are still shown.</li>
        </ol>
      </div>
    </>
  );
}

function Conflicts({ k }: { k: Knowledge }) {
  const c = k.coi;
  return (
    <>
      <p className="lead">{c.intro}</p>
      <p>
        The tool searches the web for who holds each office now, with the date, and for their documented ties. Every
        tie it sources rests on a page it read, with the passage quoted word for word; a tie it could not source is
        still shown, carefully worded and marked as not confirmed. It follows the appointment chain two links deep: the
        official to whoever appointed them, and that person to someone the measure affects.
      </p>
      <p className="small">{c.neutral}</p>
      <div className="sheet">
        <h2>Step 1. Work in this order</h2>
        {c.levels.map((x) => (
          <p key={x[0]}>
            <b>{x[0]}.</b> {x[1]}
          </p>
        ))}
      </div>
      <div className="sheet">
        <h2>Step 2. Find every deciding job in the text, and who holds it</h2>
        <ul>
          {c.jobs.map((x) => (
            <li key={x}>{x}</li>
          ))}
        </ul>
        <h2>Ties to look for</h2>
        <ul>
          {c.ties.map((x) => (
            <li key={x}>{x}</li>
          ))}
        </ul>
      </div>
      <section className="kgroup">
        <h2>Step 3. Match the tie to a type of conflict</h2>
        <div className="grid2">
          {c.types.map((t) => (
            <div className="pat" key={t.id}>
              <b>{t.name}</b>
              <p>{t.plain}</p>
              <p className="small">
                <b>What to check:</b> {t.check}
              </p>
              <p className="small">
                <b>Safeguards to look for:</b> {t.guard}
              </p>
              {t.ex ? (
                <>
                  <p className="small">
                    <b>Documented example:</b> {t.ex}
                  </p>
                  <div className="src">
                    {[t.src, t.src2].filter(Boolean).map((s) => (
                      <Ext key={s!.l} href={s!.u}>
                        {s!.l}
                      </Ext>
                    ))}
                  </div>
                </>
              ) : null}
            </div>
          ))}
        </div>
      </section>
      <div className="sheet">
        <h2>Step 4. Look for safeguards</h2>
        <ul>
          {c.guards.map((x) => (
            <li key={x}>{x}</li>
          ))}
        </ul>
        <p className="small">
          A conflict with no safeguard becomes a finding when it lets the holder do something that defeats the purpose
          of the measure. Giving a job to the body that holds the records or the expertise also has benefits, so these
          findings show both sides and how different stakeholders would likely see them.
        </p>
      </div>
    </>
  );
}

function Sources({ k }: { k: Knowledge }) {
  const cats = new Map<string, Knowledge['sources']>();
  for (const s of [...k.sources].sort((a, b) => a.title.localeCompare(b.title))) {
    cats.set(s.category, [...(cats.get(s.category) ?? []), s]);
  }
  const records = k.sources.reduce((n, s) => n + s.records, 0);
  return (
    <>
      <p className="lead">
        The sources the knowledge index was built from: {k.sources.length} publications, {records.toLocaleString('en-US')}{' '}
        records. Every record was checked against its source word for word.
      </p>
      {[...cats.entries()]
        .sort((a, b) => a[0].localeCompare(b[0]))
        .map(([cat, rows]) => (
          <div className="sheet" key={cat}>
            <h2>
              {cat} · {rows.length}
            </h2>
            <div className="scroll-x">
              <table className="tbl">
                <thead>
                  <tr>
                    <th>Source</th>
                    <th>Jurisdiction</th>
                    <th>Records</th>
                  </tr>
                </thead>
                <tbody>
                  {rows.map((x) => (
                    <tr key={x.title}>
                      <td>
                        <Ext href={x.url}>
                          <b>{x.title}</b>
                        </Ext>
                      </td>
                      <td>{x.jurisdiction}</td>
                      <td>{x.records}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        ))}
    </>
  );
}

function Types() {
  return (
    <>
      <div className="sheet">
        <h2>Formal vehicles</h2>
        <div className="scroll-x">
          <table className="tbl">
            <thead>
              <tr>
                <th>Vehicle</th>
                <th>Designation</th>
                <th>Who must approve</th>
                <th>Becomes law?</th>
                <th>Typical uses</th>
              </tr>
            </thead>
            <tbody>
              {VEH.map((r) => (
                <tr key={r[0]}>
                  {r.map((c, i) => (
                    <td key={i}>{i ? c : <b>{c}</b>}</td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
      <div className="sheet">
        <h2>Functional types</h2>
        <div className="scroll-x">
          <table className="tbl">
            <thead>
              <tr>
                <th>Function</th>
                <th>Vehicle</th>
                <th>What to watch</th>
              </tr>
            </thead>
            <tbody>
              {FUNC.map((r) => (
                <tr key={r[0]}>
                  <td>
                    <b>{r[0]}</b>
                  </td>
                  <td>{r[1]}</td>
                  <td>{r[2]}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </>
  );
}

function Questions() {
  return (
    <>
      <p className="small">
        The tool writes its own questions for each measure from these types, and from an open round with no categories,
        then answers them by reading and research.
      </p>
      <div className="sheet scroll-x">
        <table className="tbl">
          <tbody>
            {QTYPES.map((r) => (
              <tr key={r[0]}>
                <td>
                  <b>{r[0]}</b>
                </td>
                <td>{r[1]}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </>
  );
}

function Glossary() {
  return (
    <div className="sheet scroll-x">
      <table className="tbl">
        <tbody>
          {Object.entries(GLOSS).map(([term, says]) => (
            <tr key={term}>
              <td>
                <b>{term}</b>
              </td>
              <td>{says}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function Body({ tab, k }: { tab: Tab; k: Knowledge }) {
  switch (tab) {
    case 'patterns':
      return <Patterns k={k} />;
    case 'standards':
      return <Standards k={k} />;
    case 'method':
      return <Method k={k} />;
    case 'rules':
      return <FollowUp />;
    case 'coi':
      return <Conflicts k={k} />;
    case 'sources':
      return <Sources k={k} />;
    case 'types':
      return <Types />;
    case 'questions':
      return <Questions />;
    default:
      return <Glossary />;
  }
}

export function KnowledgePage({ source, tab }: { source: AnalysisSource; tab: Tab }) {
  const [k, setK] = useState<Knowledge | null>(null);
  const [failed, setFailed] = useState(false);
  useEffect(() => {
    let live = true;
    if (!source.knowledge) {
      setFailed(true);
      return;
    }
    source.knowledge().then(
      (got) => live && setK(got),
      () => live && setFailed(true),
    );
    return () => {
      live = false;
    };
  }, [source]);
  useEffect(() => {
    document.title = 'Knowledge base: Legislative Red Team';
  }, []);
  const label = (t: Tab, name: string) =>
    k && t === 'patterns'
      ? `${name} (${k.patterns.length})`
      : k && t === 'coi'
        ? `${name} (${k.coi.types.length})`
        : k && t === 'sources'
          ? `${name} (${k.sources.length})`
          : name;
  const here = `/knowledge${tab === 'patterns' ? '' : '/' + tab}`;
  return (
    <div className="front kb">
      <a className="skip" href="#kb-main">
        Skip to the page
      </a>
      <TopBar source={source} here={here} />
      <main id="kb-main" className="kin">
        <h1>Knowledge base</h1>
        <p className="lead">
          The reference material the analysis draws on. The pattern library is a vocabulary and a coverage check, not
          the detector: the analysis reads each measure openly first, then names what it found.
        </p>
        <nav className="row" aria-label="Knowledge base sections">
          {TABS.map(([t, name]) => {
            const href = `/knowledge${t === 'patterns' ? '' : '/' + t}`;
            return (
              <a
                key={t}
                className="ktab"
                href={href}
                aria-current={t === tab ? 'page' : undefined}
                onClick={(e) => {
                  if (e.metaKey || e.ctrlKey || e.shiftKey || e.button !== 0) return;
                  e.preventDefault();
                  navigate(href);
                }}
              >
                {label(t, name)}
              </a>
            );
          })}
        </nav>
        {k ? (
          <Body tab={tab} k={k} />
        ) : failed ? (
          <p className="lead">The Knowledge base could not be loaded. Please try again in a moment.</p>
        ) : (
          <p className="small" aria-live="polite">
            Loading the Knowledge base
          </p>
        )}
      </main>
      <Footer source={source} here={here} />
    </div>
  );
}
