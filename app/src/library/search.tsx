// Searching the library, shared by the front page's library section and the library page (D206).

import type { LibraryEntrySummary } from '../api/types';

/** The library rows that match a search, in the order the server gave (newest first). */
export function matching(entries: LibraryEntrySummary[], query: string): LibraryEntrySummary[] {
  const q = query.trim().toLowerCase();
  if (!q) return entries;
  return entries.filter((e) =>
    [e.title, e.citation, e.version_name].filter(Boolean).join(' ').toLowerCase().includes(q),
  );
}

/** The text with the first match of the search marked. */
export function Marked({ text, query }: { text: string; query: string }) {
  const q = query.trim();
  const i = q ? text.toLowerCase().indexOf(q.toLowerCase()) : -1;
  if (i < 0) return <>{text}</>;
  return (
    <>
      {text.slice(0, i)}
      <mark>{text.slice(i, i + q.length)}</mark>
      {text.slice(i + q.length)}
    </>
  );
}
