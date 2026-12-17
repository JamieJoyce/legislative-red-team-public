// The analysis tabs, shared by the live screen and the full analysis. Each tab shows a quiet
// "still working" state until its part is final, then fills (spec section 5). Findings appear
// only from the final result.

import { useId, useRef, useState, type KeyboardEvent, type ReactNode } from 'react';
import type { Register } from '../api/types';
import type { Lead } from '../live/reducer';
import {
  byReadingOrder,
  FORCE_WORDS,
  isMissing,
  REACH_WORDS,
  SEVERITY_WORDS,
  VERDICT_WORDS,
  type Finding,
  type Parts,
} from './model';

export type TabId = 'summary' | 'wording' | 'missing' | 'conflicts' | 'affected' | 'bigger' | 'amendments';

export const TAB_NAMES: Record<TabId, string> = {
  summary: 'Summary',
  wording: 'Problems in the wording',
  missing: "What's missing",
  conflicts: 'Conflicts of interest',
  affected: 'Who is affected',
  bigger: 'Bigger picture',
  amendments: 'Amendments',
};

/** The tabs for a register. Amendments only in the professional register. */
export function tabsFor(register: Register): TabId[] {
  const base: TabId[] = ['summary', 'wording', 'missing', 'conflicts', 'affected', 'bigger'];
  return register === 'professional' ? [...base, 'amendments'] : base;
}

export interface TabsProps {
  parts: Parts;
  /** Null until the result is in: findings are never shown before it. */
  findings: Finding[] | null;
  /** Possible problems spotted so far, while running. */
  leadCount: number;
  /** The possible problems themselves, while running, shown as still being checked (D137). */
  leads?: Lead[];
  register: Register;
  amendments: unknown[] | null;
  sectionName: (unit: string) => string;
  onPickFinding?: (f: Finding) => void;
  selected?: TabId;
  onSelect?: (t: TabId) => void;
}

export function Quiet({ children }: { children: ReactNode }) {
  return (
    <div className="quiet">
      <span className="dots" aria-hidden="true">
        <span />
        <span />
        <span />
      </span>
      <span>{children}</span>
    </div>
  );
}

function SeverityTag({ f, register }: { f: Finding; register: Register }) {
  return <span className={'sev sev-' + f.severity}>{SEVERITY_WORDS[register][f.severity]}</span>;
}

export function FindingItem({
  f,
  register,
  sectionName,
  onPick,
}: {
  f: Finding;
  register: Register;
  sectionName: (unit: string) => string;
  onPick?: (f: Finding) => void;
}) {
  const where = f.unit ? sectionName(f.unit) : isMissing(f) ? 'About the whole bill' : '';
  const quote = f.quotes.find((q) => q.text);
  return (
    <article className="item">
      <div className="m">
        <SeverityTag f={f} register={register} />
        {where ? <span>{where}</span> : null}
      </div>
      <h4 className="t">{f.title}</h4>
      {f.text ? <p className="ft">{f.text}</p> : null}
      {quote ? <blockquote className="q">{quote.text}</blockquote> : null}
      {onPick && quote && quote.start !== null ? (
        <button type="button" className="link-btn" onClick={() => onPick(f)}>
          Show it in the text
        </button>
      ) : null}
    </article>
  );
}

function waiting(tab: TabId, p: TabsProps): boolean {
  switch (tab) {
    case 'summary':
      return !p.parts.classification || !p.parts.purpose || !p.parts.questions;
    case 'wording':
    case 'missing':
      return p.findings === null;
    case 'conflicts':
      return !p.parts.conflicts;
    case 'affected':
      return !p.parts.stakeholders;
    case 'bigger':
      return !p.parts.bigger_picture;
    case 'amendments':
      return p.amendments === null;
  }
}

/** A lead still on its way to the result: not set aside, merged or moved to the bigger picture (D139). */
const STILL_CHECKED = new Set<Lead['status']>(['open', 'held', 'researching']);

/** This tab's kind of lead: what is wrong in the words, or what is missing (D138). */
function ofKind(leads: Lead[], missing: boolean): Lead[] {
  return leads.filter((l) => !!l.absence === missing);
}

/** While running, each tab counts its own leads still being checked, as its list shows them. */
export function pendingCount(p: TabsProps, missing: boolean): string {
  if (!p.leads) return String(p.leadCount);
  return String(ofKind(p.leads, missing).filter((l) => STILL_CHECKED.has(l.status) && l.title).length);
}

function count(tab: TabId, p: TabsProps): string | null {
  const f = p.findings;
  switch (tab) {
    case 'summary': {
      const n = [p.parts.classification, p.parts.purpose, p.parts.questions].filter(Boolean).length;
      return n < 3 ? n + ' of 3' : null;
    }
    case 'wording':
      return f ? String(f.filter((x) => !isMissing(x)).length) : pendingCount(p, false);
    case 'missing':
      return f ? String(f.filter(isMissing).length) : pendingCount(p, true);
    case 'conflicts':
      return p.parts.conflicts ? String(p.parts.conflicts.list.length) : null;
    case 'affected':
      return p.parts.stakeholders ? String(p.parts.stakeholders.length) : null;
    case 'bigger':
      return p.parts.bigger_picture ? String(p.parts.bigger_picture.map.length) : null;
    case 'amendments':
      return p.amendments ? String(p.amendments.length) : null;
  }
}

const SEV_ORDER: Record<string, number> = { critical: 0, significant: 1, minor: 2 };

/**
 * While the run goes on: each possible problem as its lens found it, marked as still being
 * checked, updated as the skeptic decides and consolidation merges (D137). The project lead
 * chose to show findings early and let them change, rather than show nothing for minutes.
 * The finished result replaces all of it.
 */
function Pending({ n: total, leads: all, missing, register }: { n: number; leads: Lead[]; missing: boolean; register: Register }) {
  const leads = all.length ? ofKind(all, missing) : all;
  const live = leads
    .filter((l) => STILL_CHECKED.has(l.status) && l.title)
    .sort((a, b) => (SEV_ORDER[a.severity] ?? 3) - (SEV_ORDER[b.severity] ?? 3) || a.order - b.order);
  const n = all.length ? live.length : total;
  const aside = leads.filter((l) => l.status === 'set_aside').length;
  const merged = leads.filter((l) => l.status === 'merged').length;
  const moved = leads.filter((l) => l.status === 'moved').length;
  const words = SEVERITY_WORDS[register] as Record<string, string>;
  return (
    <>
      <div className="pending-count">
        <b>{n}</b>
        <span>
          possible {n === 1 ? 'problem' : 'problems'} found so far. Each is shown as soon as it is found and
          is still being checked: the skeptic may set it aside or change its rating, and repeats are merged.
          {aside ? ' ' + aside + ' set aside so far.' : ''}
          {merged ? ' ' + merged + ' merged into others.' : ''}
          {moved ? ' ' + moved + ' moved to the bigger picture, as outside what this measure reaches.' : ''}
        </span>
      </div>
      {live.length ? (
        live.map((l) => (
          <div className="item provisional" key={l.id} aria-label="Still being checked">
            <div className="m">
              {words[l.severity] ?? l.severity} ·{' '}
              {l.status === 'held'
                ? 'The skeptic kept it, still being checked'
                : l.status === 'researching'
                  ? 'Research is checking a fact it depends on'
                  : 'Being checked'}
            </div>
            <div className="t">{l.title}</div>
            {l.harm ? <p className="ft">{l.harm}</p> : null}
          </div>
        ))
      ) : (
        <Quiet>Possible problems appear here as soon as each review finds them.</Quiet>
      )}
    </>
  );
}

function SummaryPanel({ p }: { p: TabsProps }) {
  const c = p.parts.classification;
  const u = p.parts.purpose;
  const q = p.parts.questions;
  const words = VERDICT_WORDS[p.register];
  return (
    <>
      {c ? (
        <section>
          {c.force ? <span className="eyebrow">{FORCE_WORDS[c.force] ?? c.force}</span> : null}
          <h3>{c.short || 'The measure'}</h3>
          {c.banner ? <p>{c.banner}</p> : null}
          <dl className="kv">
            {c.vehicle ? (
              <>
                <dt>Vehicle</dt>
                <dd>{c.vehicle}</dd>
              </>
            ) : null}
            {c.function ? (
              <>
                <dt>What it does</dt>
                <dd>{c.function}</dd>
              </>
            ) : null}
            {c.money ? (
              <>
                <dt>Money</dt>
                <dd>{c.money}</dd>
              </>
            ) : null}
            {c.amends.length ? (
              <>
                <dt>Changes</dt>
                <dd>{c.amends.join('; ')}</dd>
              </>
            ) : null}
          </dl>
        </section>
      ) : (
        <Quiet>Classifying the measure. Its text is already readable on the left.</Quiet>
      )}
      <h4 className="eyebrow sub">What it promises, and whether the words deliver it</h4>
      {u ? (
        u.promises.length ? (
          u.promises.map((x, i) => (
            <div className="item" key={i}>
              <div className="m">
                <span className={'v v-' + x.verdict}>{words[x.verdict] ?? x.verdict}</span>
                {x.source ? <span>{x.source}</span> : null}
              </div>
              <div className="t">{x.promise}</div>
              {x.why ? <p className="ft">{x.why}</p> : null}
            </div>
          ))
        ) : (
          <p className="ft">No specific promise was found to check.</p>
        )
      ) : (
        <Quiet>Checking each promise against the words that would deliver it.</Quiet>
      )}
      <h4 className="eyebrow sub">Questions a careful reader would ask</h4>
      {q ? (
        q.length ? (
          q.map((x, i) => (
            <div className="item" key={i}>
              {x.type ? <div className="m">{x.type}</div> : null}
              <div className="t">{x.question}</div>
              {x.answer ? <p className="ft">{x.answer}</p> : null}
            </div>
          ))
        ) : (
          <p className="ft">No questions were written.</p>
        )
      ) : (
        <Quiet>Writing the questions a careful reader would ask.</Quiet>
      )}
    </>
  );
}

function FindingsPanel({ p, missing }: { p: TabsProps; missing: boolean }) {
  if (p.findings === null)
    return <Pending n={p.leadCount} leads={p.leads ?? []} missing={missing} register={p.register} />;
  const list = p.findings.filter((f) => isMissing(f) === missing).sort(byReadingOrder);
  if (!list.length) return <p className="ft">Nothing of this kind passed the checks.</p>;
  return (
    <>
      {list.map((f) => (
        <FindingItem key={f.id} f={f} register={p.register} sectionName={p.sectionName} onPick={p.onPickFinding} />
      ))}
    </>
  );
}

function panel(tab: TabId, p: TabsProps): ReactNode {
  switch (tab) {
    case 'summary':
      return <SummaryPanel p={p} />;
    case 'wording':
      return <FindingsPanel p={p} missing={false} />;
    case 'missing':
      return <FindingsPanel p={p} missing={true} />;
    case 'conflicts': {
      const c = p.parts.conflicts;
      if (!c)
        return (
          <Quiet>
            Checking who is put in charge of each decision, and whether they have a stake in it. These claims name
            people, so they are held until the analysis is complete.
          </Quiet>
        );
      if (!c.list.length) return <p className="ft">{c.note || 'No conflict of interest was found.'}</p>;
      return c.list.map((x, i) => (
        <div className="item" key={i}>
          <div className="m">
            {x.level ? <span className="v">{x.level}</span> : null}
            <span>{x.who}</span>
          </div>
          <div className="t">{x.claim}</div>
          {x.detail ? <p className="ft">{x.detail}</p> : null}
          {x.chain.length ? (
            <ol className="ft">
              {x.chain.map((l, j) => (
                <li key={j}>{l.tie}</li>
              ))}
            </ol>
          ) : null}
          {x.sources.length ? (
            <p className="ft note-small">
              {x.sources.map((s, j) => (
                <span key={j}>
                  {j ? ', ' : ''}
                  <a href={s.url} target="_blank" rel="noopener noreferrer">
                    {s.title || s.url}
                  </a>
                  {s.published ? ' (' + s.published + ')' : ''}
                </span>
              ))}
            </p>
          ) : null}
          {x.unverified ? <p className="ft note-small">Not confirmed from the text.</p> : null}
        </div>
      ));
    }
    case 'affected': {
      const s = p.parts.stakeholders;
      if (!s) return <Quiet>Mapping who the bill touches. This runs after the skeptic.</Quiet>;
      if (!s.length) return <p className="ft">No one was mapped.</p>;
      return s.map((x, i) => (
        <div className="item" key={i}>
          {x.group ? <div className="m">{x.group}</div> : null}
          <div className="t">{x.role}</div>
          {x.want ? <p className="ft">{x.want}</p> : null}
        </div>
      ));
    }
    case 'bigger': {
      const b = p.parts.bigger_picture;
      if (!b)
        return (
          <Quiet>
            Placing the bill in its wider issue. What it leaves untouched is checked against current law first.
          </Quiet>
        );
      return (
        <>
          {b.issue ? <span className="eyebrow">{b.issue}</span> : null}
          {b.lead ? <p className="lead-text">{b.lead}</p> : null}
          {b.map.map((m, i) => (
            <div className="item" key={i}>
              <div className="m">
                <span className={'v reach-' + m.reach}>{REACH_WORDS[m.reach] ?? m.reach}</span>
                <span>{m.part}</span>
              </div>
              <div className="ft">{m.note}</div>
            </div>
          ))}
        </>
      );
    }
    case 'amendments':
      if (p.amendments === null) return <Quiet>Amendments come with the finished analysis.</Quiet>;
      if (!p.amendments.length) return <p className="ft">Drafted amendments are not part of this version yet.</p>;
      return <p className="ft">{p.amendments.length} drafted amendments are in this result.</p>;
  }
}

export function AnalysisTabs(p: TabsProps) {
  const tabs = tabsFor(p.register);
  const [own, setOwn] = useState<TabId>('summary');
  const selected = p.selected && tabs.includes(p.selected) ? p.selected : own;
  const select = (t: TabId) => {
    setOwn(t);
    p.onSelect?.(t);
  };
  const base = useId();
  const refs = useRef<Record<string, HTMLButtonElement | null>>({});

  function onKey(e: KeyboardEvent<HTMLDivElement>) {
    const i = tabs.indexOf(selected);
    let next = -1;
    if (e.key === 'ArrowRight') next = (i + 1) % tabs.length;
    else if (e.key === 'ArrowLeft') next = (i - 1 + tabs.length) % tabs.length;
    else if (e.key === 'Home') next = 0;
    else if (e.key === 'End') next = tabs.length - 1;
    if (next < 0) return;
    e.preventDefault();
    const t = tabs[next];
    if (!t) return;
    select(t);
    refs.current[t]?.focus();
  }

  return (
    <div className="panel">
      <div className="tabs" role="tablist" aria-label="Parts of the analysis" onKeyDown={onKey}>
        {tabs.map((t) => {
          const w = waiting(t, p);
          const n = count(t, p);
          return (
            <button
              key={t}
              ref={(el) => {
                refs.current[t] = el;
              }}
              type="button"
              role="tab"
              id={base + '-tab-' + t}
              aria-controls={base + '-panel'}
              aria-selected={t === selected}
              tabIndex={t === selected ? 0 : -1}
              className="tab"
              onClick={() => select(t)}
            >
              {TAB_NAMES[t]}
              {w ? (
                <>
                  <span className="wait" aria-hidden="true" />
                  <span className="vh">, still working</span>
                </>
              ) : null}
              {n !== null ? <span className="ct">{n}</span> : null}
            </button>
          );
        })}
      </div>
      <div
        className="sheet pane"
        role="tabpanel"
        id={base + '-panel'}
        aria-labelledby={base + '-tab-' + selected}
        tabIndex={0}
      >
        {panel(selected, p)}
      </div>
    </div>
  );
}
