import { useCallback, useEffect, useMemo, useState } from 'react';
import { CannotOpen, CheckEmailPage, DraftsPage, SignInPage } from './account/AccountScreens';
import { PaidPage } from './checkout/PaidPage';
import { ApiError, httpSource, type AnalysisSource } from './api/client';
import { useSignedIn } from './account/session';
import { SharePanel, SharedWithYou } from './account/SharePanel';
import type { LibraryState, Register, RunReply } from './api/types';
import { comingRegister, LibraryConsent, RegisterNote } from './library/LibraryConsent';
import { LibraryEntryPage, LibraryPage } from './library/LibraryPage';
import { LiveScreen } from './live/LiveScreen';
import { resultFrom } from './result/model';
import { MeasureScreen, ResultScreen } from './result/ResultScreen';
import type { Measure } from './result/vm';
import { Footer, FrontPage, TopBar } from './front/FrontPage';
import { KnowledgePage, tabFrom } from './knowledge/KnowledgePage';
import { stepIndex, Tour } from './tour/Tour';
import { TOUR_ENTRY } from './tour/steps';
import { isFullFixture, type FullFixture } from './fixture/names';
import { matchRoute, navigate, useLocation, viewFrom, withParam, type View } from './router';
import { AnalyzeScreen } from './screens/AnalyzeScreen';
import { MatchNote, rememberedMatch } from './screens/matchNote';

type Fixture = AnalysisSource & { reset: () => void };

function rememberedRegister(id: string): Register | null {
  try {
    const v = window.sessionStorage.getItem('lrt-register-' + id);
    return v === 'plain' || v === 'professional' ? v : null;
  } catch {
    return null;
  }
}

/** How often a finished run whose second register is coming is read again, and for how long. */
export const REGISTER_POLL_MS = 15000;
export const REGISTER_POLL_TRIES = 40;

/** A finished run's result, read once per reply rather than on every render. */
function DoneResult({
  id,
  reply,
  register,
  view,
  onView,
  source,
  onLibrary,
}: {
  id: string;
  reply: RunReply;
  register: Register;
  view: View;
  onView: (v: View) => void;
  source: AnalysisSource;
  onLibrary: (lib: LibraryState) => void;
}) {
  const result = useMemo(() => resultFrom(reply.result, { register }), [reply, register]);
  // Amendments are asked for by run id (D108), which only this page has.
  const amend = useMemo(
    () => (source.amend ? (findingId: string, fix: string) => source.amend!(id, findingId, fix) : undefined),
    [source, id],
  );
  // A signed-in reader's amendments on this run, kept on their account (M2 step 7).
  const saved = useMemo(
    () =>
      source.saved
        ? {
            load: () => source.saved!.load(id),
            saveAccepted: (accepted: Record<string, true>) => source.saved!.saveAccepted(id, accepted),
          }
        : undefined,
    [source, id],
  );
  return (
    <>
      <RegisterNote states={reply.register_states} chosen={register} />
      {reply.yours === false ? (
        <SharedWithYou />
      ) : (
        <LibraryConsent
          id={id}
          source={source}
          library={reply.library}
          other={comingRegister(reply.register_states)}
          onChange={onLibrary}
          owned={reply.yours === true}
        />
      )}
      {reply.yours === true && source.account ? <SharePanel api={source.account} id={id} /> : null}
      <ResultScreen
        id={id}
        result={result}
        view={view}
        onView={onView}
        startIn={register}
        amend={amend}
        saved={saved}
      />
    </>
  );
}

/** A development fixture that opens a finished demo analysis in full (fixture/full.ts). */
function FullFixturePage({ name, search }: { name: FullFixture; search: string }) {
  const [m, setM] = useState<Measure | null>(null);
  const [problem, setProblem] = useState<string | null>(null);
  useEffect(() => {
    let alive = true;
    // Only the development server has the loader: in a build this is null and the demo files are left out.
    const load = import.meta.env.DEV ? () => import('./fixture/full') : null;
    if (!load) return;
    load()
      .then((f) => f.loadFullFixture(name))
      .then((x) => alive && setM(x))
      .catch((e: unknown) => alive && setProblem(e instanceof Error ? e.message : 'The fixture could not be read.'));
    return () => {
      alive = false;
    };
  }, [name]);
  const setView = useCallback(
    (v: View) => navigate(window.location.pathname + withParam(window.location.search, 'view', v), { replace: true }),
    [],
  );
  if (problem) return <p className="message" role="alert">{problem}</p>;
  if (!m) return <p className="message">Opening the fixture.</p>;
  return <MeasureScreen m={m} view={viewFrom(search)} onView={setView} />;
}

/** A run: live while it runs, the result once done, the error if it failed. */
export function RunPage({ id, source, search }: { id: string; source: AnalysisSource; search: string }) {
  const [reply, setReply] = useState<RunReply | null>(null);
  const [problem, setProblem] = useState<string | null>(null);
  const [notFound, setNotFound] = useState(false);
  const [attempt, setAttempt] = useState(0);
  const view = viewFrom(search);
  // Signing in on this page (D174) asks for the analysis again.
  const { email } = useSignedIn(source.account);

  useEffect(() => {
    let alive = true;
    setReply(null);
    setProblem(null);
    setNotFound(false);
    source
      .get(id)
      .then((r) => alive && setReply(r))
      .catch((e: unknown) => {
        if (!alive) return;
        if (e instanceof ApiError && e.status === 404) setNotFound(true);
        else setProblem(e instanceof Error ? e.message : 'The analysis could not be read.');
      });
    return () => {
      alive = false;
    };
  }, [id, source, attempt, email]);

  const setView = useCallback(
    (v: View) => navigate(window.location.pathname + withParam(window.location.search, 'view', v), { replace: true }),
    [],
  );

  // A finished run whose second register is still being written (D105) is read again now and
  // then, with no animation, so the plain and professional switch appears when it is ready.
  const coming = reply?.state === 'done' && comingRegister(reply.register_states) !== null;
  const [tries, setTries] = useState(0);
  useEffect(() => {
    if (!coming || tries >= REGISTER_POLL_TRIES) return;
    let alive = true;
    const timer = window.setTimeout(() => {
      source
        .get(id)
        .then((r) => alive && (setReply(r), setTries((t) => t + 1)))
        .catch(() => alive && setTries((t) => t + 1));
    }, REGISTER_POLL_MS);
    return () => {
      alive = false;
      window.clearTimeout(timer);
    };
  }, [coming, tries, id, source]);

  if (notFound) return <CannotOpen api={source.account} here={window.location.pathname + window.location.search} />;
  if (problem) {
    return (
      <div className="message" role="alert">
        <p>{problem}</p>
        <button type="button" className="btn" onClick={() => setAttempt((a) => a + 1)}>
          Try again
        </button>
      </div>
    );
  }
  if (!reply) return <p className="message">Opening the analysis.</p>;
  // The register this reader chose, when this browser remembers it: a request in the other register
  // for the same text is answered with the same analysis once it has both (D105).
  const register: Register = rememberedRegister(id) ?? reply.register ?? 'plain';
  // What this browser was told when it pasted the text, if it did (D167).
  const match = rememberedMatch(id);
  if (reply.state === 'running') {
    return (
      <>
        <MatchNote match={match} />
        <LiveScreen
          id={id}
          source={source}
          register={register}
          onGone={(r) => setReply(r)}
          onViewChosen={setView}
        />
      </>
    );
  }
  if (reply.state === 'done') {
    return (
      <>
        <MatchNote match={match} />
        <DoneResult
          id={id}
          reply={reply}
          register={register}
          view={view}
          onView={setView}
          source={source}
          onLibrary={(library) => setReply({ ...reply, library })}
        />
      </>
    );
  }
  return (
    <div className="message failed" role="alert">
      <p>
        <b>The analysis stopped.</b> {reply.error || 'No reason was given.'}
      </p>
      <p>
        <a href={'/analyze' + withParam(search, 'view', null)}>Start a new analysis</a>
      </p>
    </div>
  );
}

export function App() {
  const loc = useLocation();
  const params = new URLSearchParams(loc.search);
  const fixtureName = import.meta.env.DEV ? params.get('fixture') : null;
  const [fixture, setFixture] = useState<Fixture | null>(null);
  const http = useMemo(() => httpSource(), []);

  useEffect(() => {
    // import.meta.env.DEV is false in a build, so the fixture and the demo files it reads are
    // left out of what is deployed. The fixture is made once per page.
    if (import.meta.env.DEV && fixtureName === 'granite' && !fixture) {
      const speed = Number(params.get('speed')) || undefined;
      const register = params.get('register') === 'professional' ? 'professional' : 'plain';
      void import('./fixture/source').then((m) => setFixture(m.fixtureSource({ speed, register })));
    }
  }, [fixtureName]);

  // The fixture opens its one run straight away.
  useEffect(() => {
    if (fixture && matchRoute(loc.pathname).name !== 'analysis') {
      navigate('/analysis/fixture-granite' + loc.search, { replace: true });
    }
  }, [fixture, loc.pathname, loc.search]);

  if (fixtureName === 'granite' && !fixture) return null;
  const full = isFullFixture(fixtureName) ? fixtureName : null;
  const source: AnalysisSource = fixture ?? http;
  const route = matchRoute(loc.pathname);

  // The front page has its own top bar and footer (D177 to D182).
  if (route.name === 'front' && !full && !fixture) return <FrontPage source={source} />;
  // The Knowledge base sits inside the front page's top bar and footer (D188).
  if (route.name === 'knowledge') return <KnowledgePage source={source} tab={tabFrom(route.tab)} />;

  return (
    <>
      <a className="skip" href="#main">
        Skip to the analysis
      </a>
      {/* The front page's top bar on every page (D189). */}
      <div className="front fhead">
        <TopBar source={source} here={loc.pathname + loc.search} />
      </div>
      {full || fixture ? (
        <div className="fixture-line">
          {full ? (
            <span className="fixture-tag">
              <b>Fixture</b> A finished demo analysis ({full.replace(/-full$/, '')}), opened in full with no run.
            </span>
          ) : fixture ? (
            <span className="fixture-tag">
              <b>Fixture</b> Not a real run: the GRANITE Act played from recorded-style events.{' '}
              <button
                type="button"
                className="link-btn"
                onClick={() => {
                  fixture.reset();
                  window.location.reload();
                }}
              >
                Play the fixture again
              </button>
            </span>
          ) : null}
        </div>
      ) : null}
      <main id="main" className="wrap">
        {full ? (
          <FullFixturePage name={full} search={loc.search} />
        ) : route.name === 'analyze' || route.name === 'front' ? (
          <AnalyzeScreen source={source} search={loc.search} />
        ) : route.name === 'analysis' ? (
          <RunPage key={route.id} id={route.id} source={source} search={loc.search} />
        ) : route.name === 'library' ? (
          <LibraryPage source={source} />
        ) : route.name === 'entry' ? (
          <LibraryEntryPage key={route.id} id={route.id} source={source} search={loc.search} />
        ) : route.name === 'sign_in' ? (
          <SignInPage api={source.account} search={loc.search} />
        ) : route.name === 'check_email' ? (
          <CheckEmailPage api={source.account} />
        ) : route.name === 'drafts' ? (
          <DraftsPage api={source.account} />
        ) : route.name === 'paid' ? (
          <PaidPage source={source} search={loc.search} />
        ) : (
          <div className="message">
            <p>There is nothing at this address.</p>
            <p>
              <a href="/analyze">Analyze a bill</a>
            </p>
          </div>
        )}
      </main>
      {/* The front page's footer on every page (D189). */}
      <div className="front ffoot">
        <Footer source={source} here={loc.pathname + loc.search} />
      </div>
      {/* The guided tour runs over the demo's example in the library (D188, roadmap M2 step 8.1). */}
      {route.name === 'entry' && loc.pathname === TOUR_ENTRY && stepIndex(loc.search) >= 0 ? (
        <Tour index={stepIndex(loc.search)} />
      ) : null}
    </>
  );
}
