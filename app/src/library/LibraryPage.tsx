// The example library (D105): every analysis that entered it, and each one opened straight to its
// result. An entry is always finished, so it never shows the live screen (the play-once rule,
// docs/spec-live-analysis.md section 2): there is no stream to join and nothing to replay.
// The list's look is the approved mockup of D206: white strips on the site's navy.

import { useCallback, useEffect, useMemo, useState } from 'react';
import type { AnalysisSource } from '../api/client';
import type { LibraryEntry, LibraryEntrySummary } from '../api/types';
import { resultFrom } from '../result/model';
import { SEVERITY_WORDS } from '../result/model';
import { MeasureScreen, ResultScreen } from '../result/ResultScreen';
import { measureFrom } from '../fixture/demoMeasure';
import { navigate, viewFrom, withParam, type View } from '../router';
import { Marked, matching } from './search';

/** Where a library entry opens: its full analysis, not the step by step view (D207). */
export function entryHref(id: string): string {
  return '/library/' + encodeURIComponent(id) + '?view=full';
}

/** The tag that says where an entry came from (D206). */
function sourceTag(source: LibraryEntrySummary['source']): string {
  if (source === 'demo') return 'From the demo';
  return source === 'official' ? 'Official text' : 'Shared by the person who ran it';
}

/** What a demo example says about itself, where it opens and in the library page's note (D183, D206). Claude's wording. */
export const DEMO_WORDS = "From the demo: analyzed with the demo's earlier method, not a run of this tool";

/** What kind of text an entry is, read from its citation or title (D206). Null when neither names one. */
export function kindOf(e: Pick<LibraryEntrySummary, 'title' | 'citation'>): string | null {
  const c = e.citation ?? '';
  if (/Public Law/i.test(c)) return 'Law';
  if (/\bRes\./.test(c)) return 'Resolution';
  if (/^\s*(H\.\s?R\.|S\.)\s*\d/.test(c)) return 'Bill';
  if (/\bpledge\b/i.test(e.title)) return 'Pledge';
  if (/\bresolution\b/i.test(e.title)) return 'Resolution';
  return null;
}

const SEVERITIES = ['critical', 'significant', 'minor'] as const;

function Strip({ e, query, first }: { e: LibraryEntrySummary; query: string; first: boolean }) {
  const kind = kindOf(e);
  const cite = [kind, e.citation, e.version_name].filter(Boolean).join(' \u00b7 ');
  const total = SEVERITIES.reduce((n, s) => n + (e.counts[s] ?? 0), 0);
  return (
    <li className={first ? 'lib-strip lib-first' : 'lib-strip'}>
      <div className="lib-name">
        {cite ? (
          <p className="lib-cite">
            <Marked text={cite} query={query} />
          </p>
        ) : null}
        <h2 className="lib-title">
          <a className="lib-link" href={entryHref(e.id)}>
            <Marked text={e.title} query={query} />
          </a>
        </h2>
        <span className={'lib-tag lib-tag-' + e.source}>{sourceTag(e.source)}</span>
      </div>
      <span className="lib-rule" aria-hidden="true" />
      <div className="lib-found">
        <p className="lib-tally">
          <b>{e.findings}</b> {e.findings === 1 ? 'weak spot found' : 'weak spots found'}
        </p>
        {total > 0 ? (
          <span className="lib-spread" aria-hidden="true">
            {SEVERITIES.map((s) =>
              e.counts[s] ? <i key={s} className={'lib-' + s} style={{ flexGrow: e.counts[s] }} /> : null,
            )}
          </span>
        ) : null}
        <p className="lib-marks">
          {SEVERITIES.map((s) => (
            <span key={s}>
              <i className={'lib-wave lib-' + s} aria-hidden="true" />
              {e.counts[s] ?? 0} {SEVERITY_WORDS.plain[s].toLowerCase()}
            </span>
          ))}
        </p>
      </div>
      <div className="lib-go">
        <a className="lib-read" href={entryHref(e.id)} aria-hidden="true" tabIndex={-1}>
          Read the analysis <span aria-hidden="true">{'\u2192'}</span>
        </a>
        {e.source_url ? (
          <a className="lib-official" href={e.source_url} target="_blank" rel="noopener noreferrer">
            Official text<span aria-hidden="true"> {'\u2197'}</span>
          </a>
        ) : null}
      </div>
    </li>
  );
}

export function LibraryPage({ source }: { source: AnalysisSource }) {
  const [entries, setEntries] = useState<LibraryEntrySummary[] | null>(null);
  const [problem, setProblem] = useState<string | null>(null);
  const [query, setQuery] = useState('');

  useEffect(() => {
    let alive = true;
    if (!source.library) {
      setProblem('The example library is not available here.');
      return;
    }
    source
      .library()
      .then((e) => alive && setEntries(e))
      .catch((e: unknown) => alive && setProblem(e instanceof Error ? e.message : 'The library could not be read.'));
    return () => {
      alive = false;
    };
  }, [source]);

  const hits = useMemo(() => (entries ? matching(entries, query) : []), [entries, query]);
  const q = query.trim();
  const demo = entries?.some((e) => e.source === 'demo');

  return (
    <div className="library">
      <header className="lib-head">
        <p className="lib-eyebrow">Example library</p>
        <h1 className="lib-h1">Legislation, red-teamed.</h1>
        <p className="lib-lede">Finished analyses anyone can read, in plain language or professional language.</p>
        {entries && entries.length > 0 ? (
          <div className="lib-bar">
            <form className="lib-search" role="search" onSubmit={(e) => e.preventDefault()}>
              <input
                aria-label="Search the library"
                placeholder="Search by bill name, number, or topic"
                value={query}
                onChange={(e) => setQuery(e.target.value)}
              />
            </form>
            <p className="lib-count" aria-live="polite">
              {q
                ? hits.length + (hits.length === 1 ? ' match' : ' matches')
                : entries.length + (entries.length === 1 ? ' analysis' : ' analyses')}
              {' \u00b7 newest first'}
            </p>
          </div>
        ) : null}
      </header>
      {problem ? (
        <p className="problem" role="alert">
          {problem}
        </p>
      ) : entries === null ? (
        <p className="message">Opening the library.</p>
      ) : entries.length === 0 ? (
        <p className="message">
          There is nothing in the library yet. <a href="/analyze">Analyze a bill</a>
        </p>
      ) : hits.length === 0 ? (
        <p className="message">Nothing matches.</p>
      ) : (
        <ul className="lib-strips">
          {hits.map((e, i) => (
            <Strip key={e.id} e={e} query={q} first={i === 0} />
          ))}
        </ul>
      )}
      {entries && entries.length > 0 ? (
        <p className="lib-foot">
          {demo ? (
            <>
              <i aria-hidden="true" />
              Examples marked <b>From the demo</b> were analyzed with the demo's earlier method, not a run of this
              tool.{' '}
            </>
          ) : null}
          A bill whose official text came from congress.gov or govinfo.gov is added on its own; a pasted or uploaded
          text only when the person who ran it said it may be.
        </p>
      ) : null}
    </div>
  );
}

/** One entry, straight to its result in the reading mode in the address, with no animation. */
export function LibraryEntryPage({ id, source, search }: { id: string; source: AnalysisSource; search: string }) {
  const [entry, setEntry] = useState<LibraryEntry | null>(null);
  const [problem, setProblem] = useState<string | null>(null);
  const view = viewFrom(search);

  useEffect(() => {
    let alive = true;
    if (!source.libraryEntry) {
      setProblem('The example library is not available here.');
      return;
    }
    source
      .libraryEntry(id)
      .then((e) => alive && setEntry(e))
      .catch((e: unknown) => alive && setProblem(e instanceof Error ? e.message : 'The entry could not be read.'));
    return () => {
      alive = false;
    };
  }, [id, source]);

  const setView = useCallback(
    (v: View) => navigate(window.location.pathname + withParam(window.location.search, 'view', v), { replace: true }),
    [],
  );
  const result = useMemo(
    () => (entry?.result ? resultFrom(entry.result, { register: entry.register }) : null),
    [entry],
  );
  const demo = useMemo(
    () => (entry?.demo ? measureFrom(entry.id.replace(/^demo-/, ''), entry.demo, entry.demo.cues) : null),
    [entry],
  );

  if (problem)
    return (
      <div className="message" role="alert">
        <p>{problem}</p>
        <p>
          <a href="/library">Back to the library</a>
        </p>
      </div>
    );
  if (entry && demo)
    return (
      <>
        <p className="note library-back">
          <a href="/library">Example library</a>. {DEMO_WORDS}.
        </p>
        <MeasureScreen m={demo} view={view} onView={setView} />
      </>
    );
  if (!entry || !result) return <p className="message">Opening the analysis.</p>;
  return (
    <>
      <p className="note library-back">
        <a href="/library">Example library</a>
        {(entry.result?.held_for_review ?? []).includes('conflicts')
          ? '. Conflicts of interest name people, so they are held for review before they appear here.'
          : ''}
      </p>
      <ResultScreen id={'library-' + entry.id} result={result} view={view} onView={setView} />
    </>
  );
}
