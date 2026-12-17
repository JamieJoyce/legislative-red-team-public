// The checks on the Analyze screen, kept apart from the screen so they are tested on their own.
// Spec section 3: text is read in the browser and sent as text, whether pasted or read from a
// plain text, PDF or Word file (readFile.ts). A link to congress.gov or govinfo.gov is sent as
// `url`, and a bill number as `bill`; the server resolves either one and fetches the official text
// (roadmap M2 steps 3 and 4), and says why when it cannot. A title is sent as `bill` too: the
// server searches the official titles and answers with the matches to choose from (step 3.2).
// A public law number or a U.S. Code citation is sent as `bill` as well (step 3.3).

import type { NewAnalysis, Register } from '../api/types';

export const SUPPORTED_NOTE =
  'Give a link to the bill on congress.gov or govinfo.gov, or its number, such as S. 5653 or H.R. 9694, and the official text is fetched for you. A link to a page on house.gov or senate.gov, such as a press release or a vote record, shows you the bills that page names by number or by name, and you choose one. Links to news stories are not read. You can also give its title: searching by title shows you the bills that match, and you choose one. A public law number, such as Pub. L. 118-5, opens the bill that became that law. A section of the U.S. Code, such as 5 U.S.C. 552, shows you the laws that made or changed it, and you choose one. Or paste the text, or choose a file: plain text (.txt), PDF or Word (.docx). A file is read in your browser and only its text is sent. A scanned PDF has no text to read.';

const LINK = /^(https?:\/\/)?(www\.)?(congress|govinfo)\.gov\//i;
const ANY_LINK = /^https?:\/\/\S+$/i;

/** Whether a line is a link the server reads by its address alone: congress.gov or govinfo.gov. */
export function isBillLink(value: string): boolean {
  return LINK.test(value.trim());
}

/**
 * What to send, or why nothing can be sent yet.
 *
 * `bill` is the link-or-number field, `text` the pasted text. Exactly one is used. A lone link
 * pasted into the text box is read as a link, since that is what it is. Whether a number names a
 * real measure is the server's to say: it asks Congress.gov, and never guesses.
 */
export function requestFor(
  bill: string,
  text: string,
  register: Register,
): { input: NewAnalysis; fetches: boolean } | { problem: string } {
  const b = bill.trim();
  const t = text.trim();
  if (b && t) {
    return { problem: 'Give a link or a number, or paste the text, but not both.' };
  }
  const one = b || t;
  if (!one) {
    return { problem: 'Give a link or a bill number, or paste the text of the measure.' };
  }
  // Any web link goes to the server: a congress.gov or govinfo.gov link is read by its address, and
  // a house.gov or senate.gov page is read for the bills it names, for the reader to choose
  // (step 3.4, D163); the server refuses a link to any other site with its reason (D162).
  if (isBillLink(one) || ANY_LINK.test(one)) return { input: { url: one, register }, fetches: true };
  if (b) return { input: { bill: b, register }, fetches: true };
  return { input: { text, register }, fetches: false };
}
