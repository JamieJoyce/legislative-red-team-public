// The uploader's consent to the example library, at the finish and on every later visit (D105).
//
// docs/spec-live-analysis.md section 10. A bill whose official text was fetched from congress.gov
// or govinfo.gov goes into the library on its own. An upload or pasted text goes in only if the
// person who started the analysis says it may, and stays private otherwise. An analysis enters
// only once both registers are written, and an entry is permanent, so consent can be taken back
// only until then.

import { useState } from 'react';
import type { AnalysisSource } from '../api/client';
import type { LibraryState, Register } from '../api/types';

const REGISTER_WORDS: Record<Register, string> = { plain: 'plain', professional: 'professional' };

/** One sentence saying where this analysis stands with the library. */
export function libraryWords(lib: LibraryState, other: Register | null, owned = false): string {
  const version = other ? 'the ' + REGISTER_WORDS[other] + ' version' : 'the second version';
  if (lib.state === 'entered') return 'This analysis is in the public example library.';
  if (lib.state === 'blocked')
    return 'The second version could not be written, so this analysis cannot go into the example library yet.';
  if (lib.source === 'official')
    return "The bill's official text is public, so this analysis goes into the public example library once " + version + ' is written.';
  if (lib.state === 'waiting')
    return 'You said it may go into the public example library. It goes in once ' + version + ' is written, and stays there for good.';
  // A signed-in reader's own draft opens only for them and the people they share it with (D175).
  if (owned) return 'This draft is private.';
  return 'This analysis is private: only someone with this page\'s address can open it.';
}

export function LibraryConsent({
  id,
  source,
  library,
  other,
  onChange,
  owned = false,
}: {
  id: string;
  source: AnalysisSource;
  library: LibraryState | undefined;
  /** The register still being written, if one is. */
  other: Register | null;
  onChange: (lib: LibraryState) => void;
  /** The reader's own private draft (D175): who can open it is said by the sharing panel. */
  owned?: boolean;
}) {
  const [sending, setSending] = useState(false);
  const [problem, setProblem] = useState<string | null>(null);
  if (!library) return null;
  const canAsk = !!source.consent && library.source === 'upload' && library.state !== 'entered';

  async function send(consent: boolean) {
    if (!source.consent) return;
    setSending(true);
    setProblem(null);
    try {
      const reply = await source.consent(id, consent);
      if (reply.library) onChange(reply.library);
    } catch (e) {
      setProblem(e instanceof Error ? e.message : 'That could not be saved.');
    } finally {
      setSending(false);
    }
  }

  return (
    <div className="library-consent" role="group" aria-label="The example library">
      <p>
        {libraryWords(library, other, owned)}{' '}
        {library.state === 'entered' && library.entry ? <a href={library.entry}>Open it in the library</a> : null}
      </p>
      {canAsk && library.state === 'private' ? (
        <>
          <p className="note">
            If this is a public bill or a draft you are happy to share, you can add the analysis to the public example
            library, where anyone can read it. It stays there for good.
          </p>
          <button type="button" className="btn" disabled={sending} onClick={() => void send(true)}>
            Add it to the public example library
          </button>
        </>
      ) : null}
      {canAsk && library.state === 'waiting' ? (
        <button type="button" className="btn" disabled={sending} onClick={() => void send(false)}>
          Keep it private instead
        </button>
      ) : null}
      {problem ? (
        <p className="problem" role="alert">
          {problem}
        </p>
      ) : null}
    </div>
  );
}

/** One line for a finished analysis whose other register is still being written, or could not be. */
export function RegisterNote({ states, chosen }: { states: Partial<Record<Register, string>> | undefined; chosen: Register }) {
  if (!states) return null;
  const other: Register = chosen === 'plain' ? 'professional' : 'plain';
  if (states[other] === 'coming')
    return (
      <p className="note register-note" role="status">
        The {REGISTER_WORDS[other]} version is being written in the background. The switch between plain and
        professional appears here when it is ready.
      </p>
    );
  if (states[other] === 'failed')
    return (
      <p className="note register-note">The {REGISTER_WORDS[other]} version could not be written.</p>
    );
  return null;
}

/** The register still on its way, if any. */
export function comingRegister(states: Partial<Record<Register, string>> | undefined): Register | null {
  if (!states) return null;
  if (states.plain === 'coming') return 'plain';
  if (states.professional === 'coming') return 'professional';
  return null;
}
