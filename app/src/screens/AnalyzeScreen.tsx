import { useEffect, useId, useState, type ChangeEvent, type FormEvent } from 'react';
import { SignInBox } from '../account/AccountScreens';
import { clearForm, saveForm, savedForm } from '../account/session';
import { ApiError, type AnalysisSource } from '../api/client';
import type { NewAnalysis, QuoteReply, Register, Research } from '../api/types';
import { navigate } from '../router';
import { FETCHING_WORDS } from '../live/phase';
import { requestFor, SUPPORTED_NOTE } from './analyzeInput';
import { rememberMatch } from './matchNote';
import { fileKind, LIBRARIES, readingWords, readUpload, ReadProblem, type Libraries } from './readFile';

/** What the file chooser offers. Anything else chosen is refused with a reason. */
export const ACCEPT_FILES =
  '.txt,.pdf,.docx,text/plain,application/pdf,application/vnd.openxmlformats-officedocument.wordprocessingml.document';

/**
 * One choice the server offers: a measure whose official title has every word given (roadmap M2
 * step 3.2), or a public law in a U.S. Code section's source credit (step 3.3), whose `measure_id`
 * is the law's identifier (pl-114-185) and whose `title` names the parts of it the credit cites.
 */
export interface TitleMatch {
  measure_id: string;
  congress: number;
  citation: string;
  title: string;
  date: string | null;
  /** What the source says about this choice, such as "Listed first in the section's source credit." */
  note?: string;
}

/** The matches in a server refusal that asks the reader to choose, or null. */
export function matchesIn(err: unknown): TitleMatch[] | null {
  if (!(err instanceof ApiError)) return null;
  const body = err.body as { reason?: string; matches?: TitleMatch[] } | null;
  if (!body || body.reason !== 'choose' || !Array.isArray(body.matches)) return null;
  return body.matches;
}

/** The server's words when a draft needs the reader to sign in (D167), or null. */
export function signInNeeded(err: unknown): string | null {
  if (!(err instanceof ApiError)) return null;
  const body = err.body as { reason?: string } | null;
  return body && body.reason === 'sign_in_needed' ? err.message : null;
}

/** True when the server asks for the analysis to be paid for at checkout first (D194). */
export function paymentRequired(err: unknown): boolean {
  if (!(err instanceof ApiError) || err.status !== 402) return false;
  const body = err.body as { reason?: string } | null;
  return !!body && body.reason === 'payment_required';
}

/** The line under the price: what is analysed and how long it takes (the approved mockup, D195). */
export function priceLine(quote: QuoteReply): string {
  const s = quote.source;
  let what = 'Your text.';
  if (s && (s.citation || s.label)) {
    what = [s.citation || s.label, s.title, s.version_name].filter(Boolean).join(', ') + '.';
  }
  const seconds = quote.estimated_seconds ?? 0;
  if (seconds <= 0) return what;
  const minutes = Math.max(1, Math.ceil(seconds / 60));
  return what + ' It takes about ' + (minutes === 1 ? 'a minute' : minutes + ' minutes') + '.';
}

function ordinal(n: number): string {
  const tens = n % 100;
  if (tens >= 11 && tens <= 13) return n + 'th';
  return n + (['th', 'st', 'nd', 'rd'][n % 10] ?? 'th');
}

/**
 * What the analyze screen says about who can see an analysis (D166, D167). It replaces the library
 * checkbox of D105: pasted text is private, with the offer to publish after the analysis.
 */
export const PRIVATE_NOTE =
  'Text you paste or upload is analyzed privately, and a private draft needs you to be ' +
  'signed in to an account. When the analysis is finished, you can choose to publish it to the public library. ' +
  'If your text has the same words as an official bill, section by section, it is analyzed as that bill, and ' +
  'like a bill given by its number or link, its analysis is public.';

export function rememberRegister(id: string, register: Register): void {
  try {
    window.sessionStorage.setItem('lrt-register-' + id, register);
  } catch {
    // Storage can be unavailable. The server also sends the register with the run.
  }
}

export function AnalyzeScreen({
  source,
  search,
  libraries = LIBRARIES,
}: {
  source: AnalysisSource;
  search: string;
  /** The PDF and Word readers; tests pass stand-ins. */
  libraries?: Libraries;
}) {
  // What the reader had here before going to sign in comes back as they left it (D169), once. It is read
  // here and removed after the screen is shown: React runs this setup twice in development, and removing it
  // here would leave the second run, the one React keeps, with nothing.
  const [saved] = useState(savedForm);
  useEffect(() => clearForm(), []);
  const [bill, setBill] = useState(saved?.bill ?? '');
  const [text, setText] = useState(saved?.text ?? '');
  const [fileName, setFileName] = useState(saved?.fileName ?? '');
  const [register, setRegister] = useState<Register>(saved?.register === 'professional' ? 'professional' : 'plain');
  // Deep unless the person picks quick (D139): the project lead's priority is the quality of the outside context.
  const [research, setResearch] = useState<Research>(saved?.research === 'quick' ? 'quick' : 'deep');
  // A draft from a reader who is not signed in: the server's words, shown with the sign-in box (D167, D169).
  const [signIn, setSignIn] = useState<string | null>(null);
  const [problem, setProblem] = useState<string | null>(null);
  // A title given: the measures it could name, for the reader to choose from. Never a guess.
  const [matches, setMatches] = useState<TitleMatch[] | null>(null);
  // While a chosen file is read: what the page says.
  const [reading, setReading] = useState<string | null>(null);
  // 'fetching' while the server resolves a link or a number and gets the official text, the
  // first phase of the live screen (spec section 3); 'starting' while pasted text is sent.
  const [sending, setSending] = useState<null | 'fetching' | 'starting'>(null);
  // The price of the analysis asked for, when it is paid for at checkout first (D194, D195).
  const [price, setPrice] = useState<QuoteReply | null>(null);
  const [paying, setPaying] = useState(false);
  // A price is for exactly what was asked: any change to the request takes it away.
  useEffect(() => setPrice(null), [bill, text, register, research]);
  const ids = { bill: useId(), text: useId(), file: useId(), note: useId(), problem: useId() };

  async function onFile(e: ChangeEvent<HTMLInputElement>) {
    const input = e.target;
    const file = input.files?.[0];
    if (!file) return;
    setProblem(null);
    setReading(readingWords(fileKind(file.name, file.type)));
    try {
      const read = await readUpload(file, libraries);
      setText(read);
      setFileName(file.name);
    } catch (err) {
      setProblem(err instanceof ReadProblem ? err.message : 'That file could not be read. Paste the text instead.');
      setFileName('');
    } finally {
      setReading(null);
      // The same file can be chosen again after a change.
      input.value = '';
    }
  }

  async function onSubmit(e: FormEvent) {
    e.preventDefault();
    await start(bill);
  }

  async function choose(match: TitleMatch) {
    setBill(match.measure_id);
    await start(match.measure_id);
  }

  async function start(given: string) {
    setMatches(null);
    setSignIn(null);
    const request = requestFor(given, text, register);
    if ('problem' in request) {
      setProblem(request.problem);
      return;
    }
    setSending(request.fetches ? 'fetching' : 'starting');
    setProblem(null);
    try {
      // No library choice before the analysis (D166): pasted or uploaded text that is not an official
      // version is private, and is offered to the library only once the analysis is finished.
      const reply = await source.create({ ...request.input, research });
      rememberRegister(reply.id, register);
      rememberMatch(reply.id, reply.match);
      navigate('/analysis/' + encodeURIComponent(reply.id) + search);
    } catch (err) {
      if (paymentRequired(err) && source.quote) {
        await priceFor({ ...request.input, research });
        return;
      }
      // The server's own words: which bill it could not find, or which service is not answering.
      const needsAccount = source.account ? signInNeeded(err) : null;
      setSignIn(needsAccount);
      setProblem(needsAccount ? null : err instanceof Error ? err.message : 'The analysis could not be started.');
      setMatches(matchesIn(err));
      setSending(null);
    }
  }

  async function priceFor(input: NewAnalysis) {
    try {
      const quote = await source.quote!(input);
      if (quote.existing && quote.id) {
        // Already analysed: that analysis, at no new cost.
        rememberRegister(quote.id, register);
        navigate('/analysis/' + encodeURIComponent(quote.id) + search);
        return;
      }
      setPrice(quote);
    } catch (err) {
      setProblem(err instanceof Error ? err.message : 'The price could not be worked out.');
      setMatches(matchesIn(err));
    } finally {
      setSending(null);
    }
  }

  async function pay() {
    if (!price?.checkout || !source.pay) return;
    setPaying(true);
    setProblem(null);
    try {
      const { url } = await source.pay(price.checkout);
      window.location.assign(url);
    } catch (err) {
      setProblem(err instanceof Error ? err.message : 'The payment page could not be opened.');
      setPaying(false);
    }
  }

  return (
    <div className="analyze">
      <h1 className="page-title">Analyze a bill</h1>
      <p className="lead">
        Give a federal bill or resolution by its link or number, or paste its text. You will watch the
        analysis happen, and when it finishes you can read it step by step, as a one-page summary or in
        full.
      </p>
      <p className="note" id={ids.note}>
        {SUPPORTED_NOTE}
      </p>
      <form className="sheet analyze-form" onSubmit={onSubmit} noValidate>
        <label htmlFor={ids.bill} className="field-label">
          A link to the bill, its number or its title
        </label>
        <input
          id={ids.bill}
          className="bill-input"
          type="text"
          value={bill}
          onChange={(e) => setBill(e.target.value)}
          placeholder="S. 5653, a title, Pub. L. 118-5, 5 U.S.C. 552, or a congress.gov link"
          autoComplete="off"
          spellCheck={false}
          aria-describedby={ids.note + (problem ? ' ' + ids.problem : '')}
          aria-invalid={problem ? true : undefined}
        />
        <label htmlFor={ids.text} className="field-label">
          Or the text of the measure
        </label>
        <textarea
          id={ids.text}
          value={text}
          onChange={(e) => {
            setText(e.target.value);
            setFileName('');
          }}
          rows={12}
          spellCheck={false}
          aria-describedby={ids.note + (problem ? ' ' + ids.problem : '')}
          aria-invalid={problem ? true : undefined}
        />
        <div className="file-row">
          {/* The input stays focusable but is drawn by its label, which shows its focus ring. */}
          <input
            id={ids.file}
            className="visually-hidden-file"
            type="file"
            accept={ACCEPT_FILES}
            onChange={onFile}
            disabled={reading !== null}
          />
          <label htmlFor={ids.file} className="btn">
            Choose a file (.txt, PDF or Word)
          </label>
          <span className="file-name" aria-live="polite">
            {reading
              ? reading
              : fileName
                ? 'Read from ' + fileName + ' (' + text.length.toLocaleString('en-US') + ' characters). Check the text, then start.'
                : ''}
          </span>
        </div>
        <fieldset className="register">
          <legend className="field-label">How should it be written?</legend>
          <label>
            <input
              type="radio"
              name="register"
              value="plain"
              checked={register === 'plain'}
              onChange={() => setRegister('plain')}
            />{' '}
            <span>
              <b>Plain</b> for anyone: short sentences and everyday words
            </span>
          </label>
          <label>
            <input
              type="radio"
              name="register"
              value="professional"
              checked={register === 'professional'}
              onChange={() => setRegister('professional')}
            />{' '}
            <span>
              <b>Professional</b> for staff, lawyers and advocates: legal terms kept
            </span>
          </label>
        </fieldset>
        <fieldset className="register">
          <legend className="field-label">How much research?</legend>
          <label>
            <input
              type="radio"
              name="research"
              value="deep"
              checked={research === 'deep'}
              onChange={() => setResearch('deep')}
            />{' '}
            <span>
              {/* D144: the project lead's names, "regular and deeper dive" (F5). */}
              <b>Deeper dive</b>: also studies the industry or system the bill acts on, how earlier laws were gotten around, and
              what has happened since, to find loopholes the words alone do not show
            </span>
          </label>
          <label>
            <input
              type="radio"
              name="research"
              value="quick"
              checked={research === 'quick'}
              onChange={() => setResearch('quick')}
            />{' '}
            <span>
              <b>Regular</b>: researches only the facts a finding cannot stand without. Cheaper, and findings still appear as
              soon as they are found
            </span>
          </label>
        </fieldset>
        <div className="register share">
          <p className="field-label">Who can see it</p>
          <p className="note private-note">
            <b>Private by default.</b> {PRIVATE_NOTE}
          </p>
        </div>
        {problem ? (
          <p className="problem" id={ids.problem} role="alert">
            {problem}
          </p>
        ) : null}
        {signIn && source.account ? (
          <SignInBox
            api={source.account}
            message={signIn}
            next={'/analyze' + search}
            beforeLeaving={() => saveForm({ bill, text, fileName, register, research })}
          />
        ) : null}
        {matches && matches.length ? (
          <ul className="title-matches" aria-label="Choose one">
            {matches.map((m) => (
              <li key={m.measure_id}>
                <button
                  type="button"
                  className="btn"
                  disabled={sending !== null}
                  onClick={() => void choose(m)}
                >
                  {m.citation}, {ordinal(m.congress)} Congress
                </button>{' '}
                <span className="title-match-title">
                  {m.title}
                  {m.date ? ' (' + m.date + ')' : ''}
                  {m.note ? ' ' + m.note : ''}
                </span>
              </li>
            ))}
          </ul>
        ) : null}
        <p className="fetching" role="status" aria-live="polite">
          {sending === 'fetching' ? FETCHING_WORDS : ''}
        </p>
        {price ? (
          <section className="price-panel" aria-label="The price of this analysis">
            <p className="field-label">The price of this analysis</p>
            <p className="price">{price.price_text}</p>
            <p className="note">{priceLine(price)}</p>
            {price.terms ? <p className="note price-terms">{price.terms}</p> : null}
            <div className="price-actions">
              <button type="button" className="btn primary" disabled={paying} onClick={() => void pay()}>
                {paying ? 'Opening the payment page' : 'Pay ' + price.price_text + ' and start'}
              </button>
              <button type="button" className="btn" disabled={paying} onClick={() => setPrice(null)}>
                Change something
              </button>
            </div>
            <p className="note">You pay on Stripe's secure page. Your card details never reach this site.</p>
          </section>
        ) : (
          <button type="submit" className="btn primary" disabled={sending !== null || reading !== null}>
            {sending === 'fetching' ? FETCHING_WORDS : sending ? 'Starting' : 'Start the analysis'}
          </button>
        )}
      </form>
    </div>
  );
}
