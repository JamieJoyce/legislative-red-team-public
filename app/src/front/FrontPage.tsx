// The front page (D177 to D182), built from the mockup the project lead approved on December 12,
// 2026 (twenty-seventh round). It replaces only the demo's home page (D178). Its sections:
//
//   1. the opening: what the tool does, the Analyze box, "Take the tour", and the sample bill
//      whose weak spots are found and healed (hero.ts)
//   2. "Every kind of weak spot.": the net (net.ts) and the figures, counted by the server (GET /figures)
//   3. how it works, in three steps
//   4. the library: every finished analysis, newest first, with a search bar (D177)
//   5. the Society Library footer
//
// The Knowledge base is the tool's own page (app/src/knowledge/, D188); Methodology opens its Method
// tab until the methodology page is built. "Take the tour" starts the tool's own guided tour
// (app/src/tour/) at step 2, over the demo's example in the library; it returns here when it ends.

import { useEffect, useMemo, useRef, useState, type FormEvent } from 'react';
import type { AnalysisSource } from '../api/client';
import type { Figures, LibraryEntrySummary } from '../api/types';
import { saveForm, useSignedIn } from '../account/session';
import { DEMO_WORDS, entryHref } from '../library/LibraryPage';
import { Marked, matching } from '../library/search';
import { navigate } from '../router';
import { startHero } from './hero';
import { startNet } from './net';
import { TOUR_START } from '../tour/Tour';
import logo from './sl-logo.png';
import './front.css';

/**
 * Where the top bar and footer send a reader. The Knowledge base is the tool's own page (D188), and
 * Methodology opens its Method tab until the methodology page of its own is built (roadmap M2 step 13).
 * The tour runs in the tool, over the demo's example in the library (D188, app/src/tour/).
 */
export const DEMO_LINKS = {
  knowledge: '/knowledge',
  method: '/knowledge/method',
  tour: TOUR_START,
};

/**
 * Claude's engineering number: what is typed into the front page's one box goes to the analyze
 * screen's link-or-number field, unless it is longer than any bill number, link or title would be,
 * when it goes to the pasted-text field. The longest official title in the test data is under 400
 * characters.
 */
export const TEXT_OVER = 400;

/** What the analyze screen should open with, for what was typed into the front page's box. */
export function formFor(given: string): { bill: string; text: string } {
  const v = given.trim();
  return v.length > TEXT_OVER ? { bill: '', text: v } : { bill: v, text: '' };
}

function when(at: string | number | null): string {
  if (at === null || at === undefined) return '';
  const d = typeof at === 'number' ? new Date(at * (at < 1e12 ? 1000 : 1)) : new Date(at);
  if (Number.isNaN(d.getTime())) return '';
  return d.toLocaleDateString('en-US', { month: 'long', day: 'numeric', year: 'numeric' });
}

/** The site's top bar. `here` is the page it sits on: a sign-in returns there, and its link is marked. */
export function TopBar({ source, here = '/' }: { source: AnalysisSource; here?: string }) {
  const [open, setOpen] = useState(false);
  const { email } = useSignedIn(source.account);
  const on = (href: string) => (here === href || (href !== '/' && here.startsWith(href + '/')) ? 'page' : undefined);
  const account = email ? (
    <a href="/drafts">My drafts</a>
  ) : source.account ? (
    <a href={`/sign-in?next=${encodeURIComponent(here)}`}>Sign in</a>
  ) : null;
  const links = (
    <>
      <a href="/library" aria-current={on('/library')}>
        Library
      </a>
      <a href={DEMO_LINKS.knowledge} aria-current={on(DEMO_LINKS.knowledge) && here !== DEMO_LINKS.method ? 'page' : undefined}>
        Knowledge base
      </a>
      <a href={DEMO_LINKS.method} aria-current={here === DEMO_LINKS.method ? 'page' : undefined}>
        Methodology
      </a>
      <a href={DEMO_LINKS.tour}>
        Take the tour
      </a>
      {account}
    </>
  );
  return (
    <header className="top">
      <div className="fwrap">
        <a className="fbrand" href="/">
          <img src={logo} alt="The Society Library" />
          <span>Legislative Red Team</span>
        </a>
        <nav aria-label="Pages">
          {links}
          <a className="btn" href="/analyze">
            Analyze a bill
          </a>
          <button
            className="menu"
            type="button"
            aria-expanded={open}
            aria-controls="menupanel"
            onClick={() => setOpen((o) => !o)}
          >
            Menu
          </button>
        </nav>
        <div className="menupanel" id="menupanel" hidden={!open} onClick={() => setOpen(false)}>
          {links}
        </div>
      </div>
    </header>
  );
}

function Hero() {
  const bill = useRef<HTMLDivElement>(null);
  const [given, setGiven] = useState('');
  useEffect(() => (bill.current ? startHero(bill.current) : undefined), []);
  const submit = (e: FormEvent) => {
    e.preventDefault();
    const form = formFor(given);
    if (form.bill || form.text) saveForm({ ...form, fileName: '', register: 'plain', research: 'deep' });
    navigate('/analyze');
  };
  return (
    <section>
      <div className="fwrap hero">
        <div>
          <p className="feyebrow">AI red-teaming for legislation</p>
          <h1>Find the weak spots in a bill, and how to fix them.</h1>
          <p className="lede">
            It reads a bill the way an opponent would. Then it shows each weak spot, who could benefit, and how to fix
            it.
          </p>
          <form className="fask" onSubmit={submit}>
            <input
              aria-label="A bill to analyze"
              placeholder="Bill number, link, or text"
              value={given}
              onChange={(e) => setGiven(e.target.value)}
            />
            <button type="submit">Analyze</button>
          </form>
          <a className="tourbtn" href={DEMO_LINKS.tour}>
            <span className="play" aria-hidden="true" />
            Take the tour<span className="tsub">See a full analysis, step by step</span>
          </a>
          <p className="browse">
            or <a href="#library">browse the library of red-teamed legislation</a>
          </p>
        </div>
        <div className="bill" ref={bill} aria-label="An example: a sample bill with its weak spots found and fixed">
          <div className="caption" aria-hidden="true">
            <i />
            <span>Scanning the bill</span>
          </div>
          <div className="fdoc">
            <p>
              <span className="fn">(a)</span>The Secretary{' '}
              <span className="flag risk">
                <span className="word" data-to="shall">
                  may
                </span>{' '}
                review
              </span>{' '}
              each application within{' '}
              <span className="flag notice">
                <span className="word" data-to="90 days">
                  a reasonable time
                </span>
              </span>
              .
            </p>
            <p>
              <span className="fn">(b)</span>A covered entity shall report each incident{' '}
              <span className="flag defect">
                <span className="word" data-to="within 24 hours, or 72 if that is not practicable">
                  except where reporting is not practicable
                </span>
              </span>
              .
            </p>
            <p>
              <span className="fn">(c)</span>Covered entities{' '}
              <span className="flag notice">
                <span className="word" data-to="are all financial institutions under 31 U.S.C. 5312(a)(2)">
                  include banks, credit unions, and other financial institutions
                </span>
              </span>
              .
            </p>
            <p>
              <span className="fn">(d)</span>
              <span className="flag defect">
                This section takes effect on enactment.
                <span
                  className="word add"
                  data-to=" A violation is subject to a civil penalty, enforced by the Attorney General in a civil action."
                />
              </span>
            </p>
            <div className="beam" />
          </div>
          <div className="ftags">
            <Card k="risk" out="ok" name={'"May" where it means "must"'} fam="Obligation strength" result="Fixed: now the Secretary must review" />
            <Card k="notice" out="ok" name="No deadline" fam="Timing and triggers" result="Fixed: a firm 90-day deadline" />
            <Card k="defect" out="ok" name="An easy way out" fam="Obligation strength" result="Fixed: 24 hours, 72 at the latest" />
            <Card
              k="notice"
              out="ok"
              name="A list that could be read narrowly"
              fam="Definitions and scope"
              result="Fixed: uses the full legal definition"
            />
            <Card
              k="defect"
              out="ok"
              name="No penalty"
              fam="Enforcement and remedies"
              result="Fixed: added a fine, and someone to enforce it"
            />
          </div>
        </div>
      </div>
    </section>
  );
}

function Card({ k, out, name, fam, result }: { k: string; out: string; name: string; fam: string; result: string }) {
  return (
    <div className="fcard" data-k={k} data-out={out}>
      <b>
        <i />
        {name}
      </b>
      <span className="ftwo">
        <span className="fam">{fam}</span>
        <span className="fout">{result}</span>
      </span>
    </div>
  );
}

function Looks({ source }: { source: AnalysisSource }) {
  const box = useRef<HTMLDivElement>(null);
  const cv = useRef<HTMLCanvasElement>(null);
  const [figures, setFigures] = useState<Figures | null>(null);
  useEffect(() => (box.current && cv.current ? startNet(box.current, cv.current) : undefined), []);
  useEffect(() => {
    let alive = true;
    source
      .figures?.()
      .then((f) => alive && setFigures(f))
      .catch(() => {
        // With no figures the page shows none rather than a number with nothing behind it.
      });
    return () => {
      alive = false;
    };
  }, [source]);
  const stats: [number | null | undefined, string][] = [
    [figures?.index_records, 'records in the knowledge index'],
    [figures?.patterns, 'weakness patterns'],
    [figures?.law_sections, 'sections of current U.S. federal law'],
  ];
  const shown = stats.filter((s): s is [number, string] => typeof s[0] === 'number');
  return (
    <section className="looks" id="looks">
      <div className="fwrap grid">
        <div className="netbox" ref={box}>
          <canvas ref={cv} role="img" aria-label="A net standing for a law, with holes labeled by kinds of weak spot." />
        </div>
        <div className="words">
          <h2>Every kind of weak spot.</h2>
          <p className="lead2">
            Some weak spots are mistakes, and some are intentional. This tool finds them all and shows who could benefit
            if they stay.
          </p>
          <p>
            Optional duties, vague words, exceptions that swallow the rule, missing penalties, conflicts of interest. Each
            bill is checked against a knowledge base built from drafting manuals and legal scholarship, and against the
            full text of current U.S. federal law.
          </p>
          {shown.length ? (
            <div className="stats">
              {shown.map(([n, label]) => (
                <div key={label}>
                  <b>{n.toLocaleString('en-US')}</b>
                  <span>{label}</span>
                </div>
              ))}
            </div>
          ) : null}
          <p className="coverage">Covers U.S. federal law today. More countries later.</p>
        </div>
      </div>
    </section>
  );
}

function How() {
  return (
    <section className="how" id="how">
      <div className="fwrap">
        <h2>How it works</h2>
        <div className="steps">
          <div className="step">
            <div className="k">1</div>
            <h3>Reads the exact words</h3>
            <p>A bill number, link, PDF or text. Every section, not a summary.</p>
          </div>
          <div className="step">
            <div className="k">2</div>
            <h3>Tests them, in layers</h3>
            <p>
              Sixteen steps read it: section by section against the patterns, an open AI reading with no checklist, an
              adversarial review, a conflicts check and web research. A skeptic then challenges every finding, and every
              statement of law is checked against current law.
            </p>
          </div>
          <div className="step">
            <div className="k">3</div>
            <h3>Shows you, and helps fix it</h3>
            <p>
              Each weak spot points at its words and names its source. If a weakness was not intended, ask and it drafts
              an amendment.
            </p>
          </div>
        </div>
      </div>
    </section>
  );
}

function Library({ source }: { source: AnalysisSource }) {
  const [entries, setEntries] = useState<LibraryEntrySummary[] | null>(null);
  const [problem, setProblem] = useState<string | null>(null);
  const [query, setQuery] = useState('');
  useEffect(() => {
    let alive = true;
    if (!source.library) {
      setProblem('The library is not available here.');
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
  return (
    <section className="lib" id="library">
      <div className="fwrap">
        <div className="fhead">
          <h2>Library</h2>
          <p aria-live="polite">
            {q && entries ? hits.length + (hits.length === 1 ? ' match' : ' matches') + ', newest first' : 'Newest first'}
          </p>
        </div>
        <form className="search" role="search" onSubmit={(e) => e.preventDefault()}>
          <input
            aria-label="Search the library"
            placeholder="Search by bill name, number, or topic"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
          />
        </form>
        {problem ? (
          <p className="libnote" role="alert">
            {problem}
          </p>
        ) : entries === null ? (
          <p className="libnote">Opening the library.</p>
        ) : entries.length === 0 ? (
          <p className="libnote">
            There is nothing in the library yet. <a href="/analyze">Analyze a bill</a>
          </p>
        ) : (
          <ul className="rows">
            {hits.length === 0 ? (
              <li>
                <span className="fmeta">Nothing matches.</span>
              </li>
            ) : (
              hits.map((e) => (
                <li key={e.id}>
                  <div>
                    <a className="title" href={entryHref(e.id)}>
                      <Marked text={e.title} query={q} />
                    </a>
                    <span className="fmeta">
                      {e.citation ? (
                        <>
                          <Marked text={[e.citation, e.version_name].filter(Boolean).join(', ')} query={q} />
                          {' · '}
                        </>
                      ) : null}
                      {e.findings} {e.findings === 1 ? 'finding' : 'findings'}
                    </span>
                    {e.source === 'demo' ? <span className="fmeta fdemo">{DEMO_WORDS}</span> : null}
                  </div>
                  <span className="when">{when(e.entered_at)}</span>
                </li>
              ))
            )}
          </ul>
        )}
      </div>
    </section>
  );
}

/** The Society Library footer. `here` is the page it sits on, where a sign-in returns. */
export function Footer({ source, here = '/' }: { source: AnalysisSource; here?: string }) {
  const { email } = useSignedIn(source.account);
  return (
    <footer className="site-foot">
      <div className="fwrap">
        <div className="cols">
          <div className="fwho">
            <img src={logo} alt="The Society Library" />
            <p>
              Legislative Red Team is developed by the <a href="https://www.societylibrary.org/">Society Library</a>, a
              501(c)(3) nonprofit organization.
            </p>
            <a className="seal" href="https://www.guidestar.org/profile/46-0928860">
              <b>Platinum</b> Seal of Transparency on GuideStar
            </a>
          </div>
          <div>
            <h2>The tool</h2>
            <ul>
              <li>
                <a href="/analyze">Analyze a bill</a>
              </li>
              <li>
                <a href="/library">Library</a>
              </li>
              <li>
                <a href={DEMO_LINKS.knowledge}>
                  Knowledge base
                </a>
              </li>
              <li>
                <a href={DEMO_LINKS.method}>
                  Methodology
                </a>
              </li>
              <li>
                <a href={DEMO_LINKS.tour}>
                  Take the tour
                </a>
              </li>
              {email ? (
                <li>
                  <a href="/drafts">My drafts</a>
                </li>
              ) : source.account ? (
                <li>
                  <a href={`/sign-in?next=${encodeURIComponent(here)}`}>Sign in</a>
                </li>
              ) : null}
            </ul>
          </div>
          <div>
            <h2>Society Library</h2>
            <ul>
              <li>
                <a href="https://www.societylibrary.org/">Main website</a>
              </li>
              <li>
                <a href="https://www.societylibrary.org/mission-vision">Mission and vision</a>
              </li>
              <li>
                <a href="https://www.societylibrary.org/team">The team</a>
              </li>
              <li>
                <a href="https://www.societylibrary.org/methodologies">Methodologies</a>
              </li>
              <li>
                <a href="https://www.societylibrary.org/see-our-financials">Our financials</a>
              </li>
              <li>
                <a href="https://www.societylibrary.org/support">Donate</a>
              </li>
              <li>
                <a href="https://www.societylibrary.org/contact">Contact</a>
              </li>
            </ul>
          </div>
          <div>
            <h2>Follow</h2>
            <ul>
              <li>
                <a href="https://www.youtube.com/channel/UCiQfPf6s8zV6JBhrmsgN8CA">YouTube</a>
              </li>
              <li>
                <a href="https://www.facebook.com/SocietyLibrary/">Facebook</a>
              </li>
              <li>
                <a href="https://societylibrary.medium.com/">Medium</a>
              </li>
              <li>
                <a href="https://www.twitch.tv/societylibrary">Twitch</a>
              </li>
              <li>
                <a href="https://x.com/societylibrary">X</a>
              </li>
              <li>
                <a href="https://www.instagram.com/societylibrary">Instagram</a>
              </li>
            </ul>
          </div>
        </div>
        <div className="flegal">
          <span>
            The Society Library's full legal name is the Benjamin Franklin Society Library. EIN 46-0928860.
          </span>
          <span>All rights reserved, 2013 and onward.</span>
        </div>
      </div>
    </footer>
  );
}

export function FrontPage({ source }: { source: AnalysisSource }) {
  return (
    <div className="front">
      <a className="skip" href="#front-main">
        Skip to the page
      </a>
      <TopBar source={source} />
      <main id="front-main">
        <Hero />
        <Looks source={source} />
        <How />
        <Library source={source} />
      </main>
      <Footer source={source} />
    </div>
  );
}
