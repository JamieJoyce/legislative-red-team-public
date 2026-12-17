// What a reader who pasted or uploaded text is told about it (roadmap M2 step 5; D165, D166, D167).
//
// The server compares pasted text with official versions before the run starts and answers with
// `match`. The answer belongs to that request, not to the run: a later reader of the same official
// analysis did not paste anything. So it is kept in this browser's session storage, by run id, the
// way the chosen register is, and shown at the top of the analysis. Wording approved by the project
// lead as a mockup on December 10, 2026 (D167).

import type { MatchReply, MatchVersion } from '../api/types';

const KEY = 'lrt-match-';

export function rememberMatch(id: string, match: MatchReply | undefined): void {
  if (!match) return;
  try {
    window.sessionStorage.setItem(KEY + id, JSON.stringify(match));
  } catch {
    // Storage can be unavailable. The note is then not shown; the analysis is the same.
  }
}

export function rememberedMatch(id: string): MatchReply | null {
  try {
    const raw = window.sessionStorage.getItem(KEY + id);
    if (!raw) return null;
    const m = JSON.parse(raw) as MatchReply;
    return m && typeof m.outcome === 'string' ? m : null;
  } catch {
    return null;
  }
}

/** "section 3", "section 3 and section 5", "section 3, section 5 and section 7". */
export function listed(items: string[]): string {
  if (items.length <= 1) return items.join('');
  return items.slice(0, -1).join(', ') + ' and ' + items[items.length - 1];
}

/** "H.R. 4405 (Enrolled Bill)". */
export function versionWords(v: MatchVersion): string {
  const name = v.citation || v.measure_id || 'an official bill';
  return v.version_name ? name + ' (' + v.version_name + ')' : name;
}

export interface MatchWords {
  kind: MatchReply['outcome'];
  heading: string;
  words: string;
}

/** The note's heading and words. */
export function matchWords(m: MatchReply): MatchWords {
  if (m.outcome === 'same') {
    let words =
      'Your text has the same words, section by section, as ' +
      versionWords(m) +
      ". This is the analysis of that official text, and like every official bill's analysis, it is public.";
    const also = (m.also || []).map((v) => v.version_name).filter((n): n is string => !!n);
    if (also.length) {
      words += ' The ' + listed(also) + (also.length > 1 ? ' versions have' : ' version has') + ' the same words.';
    }
    return { kind: 'same', heading: 'Matches an official version', words };
  }
  if (m.outcome === 'differs') {
    const parts: string[] = [];
    const differ = m.differ || [];
    const missing = m.missing || [];
    const added = m.added || [];
    if (typeof m.matching === 'number' && typeof m.sections === 'number') {
      parts.push(m.matching + ' of its ' + m.sections + (m.sections === 1 ? ' section matches' : ' sections match'));
    }
    if (differ.length) parts.push(listed(differ) + (differ.length > 1 ? ' differ' : ' differs'));
    let words = 'Your text is closest to ' + versionWords(m) + '.';
    const said = parts.join('; ');
    if (said) words += ' ' + said.charAt(0).toUpperCase() + said.slice(1) + '.';
    if (missing.length) words += ' The official version also has ' + listed(missing) + ', which your text does not.';
    if (added.length) words += ' Your text has ' + listed(added) + ', which the official version does not.';
    words += ' It is analyzed as you gave it, as your own text, and it is private.';
    return { kind: 'differs', heading: 'Differs from an official version', words };
  }
  if (m.outcome === 'none') {
    return {
      kind: 'none',
      heading: 'Matches nothing',
      words:
        'Your text does not match any official version we could find. It is analyzed as your own text, and it is private.',
    };
  }
  return {
    kind: 'unchecked',
    heading: 'Not compared',
    words:
      'Your text could not be compared with official versions' +
      (m.reason ? ' (' + m.reason.replace(/\.$/, '') + ')' : '') +
      '. It is analyzed as your own text, and it is private.',
  };
}

export function MatchNote({ match }: { match: MatchReply | null }) {
  if (!match) return null;
  const said = matchWords(match);
  return (
    <div className={'match-note match-' + said.kind} role="note" aria-label="Your text and the official versions">
      <b>{said.heading}</b>
      <p>{said.words}</p>
    </div>
  );
}
