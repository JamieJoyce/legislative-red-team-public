// Reading a chosen file in the browser, so only its text is sent (spec section 3). Plain text is
// read as it is. A PDF is read with pdf.js and a Word file (.docx) with mammoth, as the demo did
// (demo/template.html, readFile), but from pinned npm packages loaded with a dynamic import, so
// neither is in the main bundle and neither is fetched until such a file is chosen.
//
// The text keeps the line breaks of the original and marks a paragraph break with a blank line,
// which is what the intake reads (api/intake.py splits on sections and keeps the lines).

/** What a chosen file is, by its name and its type. */
export type FileKind = 'text' | 'pdf' | 'word' | 'old-word' | 'unsupported';

/** A file over this size is refused before it is read: a bill is far smaller. */
export const MAX_UPLOAD_BYTES = 50 * 1024 * 1024;

/** Fewer letters than this in a whole PDF means it has no text layer: it is a scan or a picture. */
export const MIN_PDF_LETTERS = 25;

export const SCANNED_PDF =
  'This PDF has no text in it that can be read: it looks like a scan or a picture of the pages. Open the bill on congress.gov or govinfo.gov and give its link or number, or paste the text.';

export const UNSUPPORTED_FILE =
  'This kind of file cannot be read here. Choose a plain text (.txt), PDF or Word (.docx) file, or paste the text.';

export const OLD_WORD =
  'Older Word files (.doc) cannot be read here. Save it as .docx or as a PDF in Word, or paste the text.';

/** A reason a file could not be read, in words for the page. */
export class ReadProblem extends Error {
  constructor(message: string) {
    super(message);
    this.name = 'ReadProblem';
  }
}

export function fileKind(name: string, type: string): FileKind {
  const n = name.toLowerCase();
  if (/\.pdf$/.test(n) || type === 'application/pdf') return 'pdf';
  if (/\.docx$/.test(n) || type === 'application/vnd.openxmlformats-officedocument.wordprocessingml.document') {
    return 'word';
  }
  if (/\.doc$/.test(n) || type === 'application/msword') return 'old-word';
  if (/\.txt$/.test(n) || type === 'text/plain') return 'text';
  return 'unsupported';
}

/** Why a chosen file cannot be read at all, before reading it, or null when it can be tried. */
export function fileProblem(name: string, type: string, size = 0): string | null {
  const kind = fileKind(name, type);
  if (kind === 'unsupported') return UNSUPPORTED_FILE;
  if (kind === 'old-word') return OLD_WORD;
  if (size > MAX_UPLOAD_BYTES) return 'This file is larger than 50 MB, which is far more than a bill. Paste the text instead.';
  return null;
}

/** What the page says while a file is read. */
export function readingWords(kind: FileKind): string {
  if (kind === 'pdf') return 'Reading the PDF';
  if (kind === 'word') return 'Reading the Word file';
  return 'Reading the file';
}

// ---- the libraries, as far as this file uses them

export interface PdfTextItem {
  str?: string;
  /** [a, b, c, d, x, y]: x and y place the item on the page; d is about its height. */
  transform?: number[];
  width?: number;
  height?: number;
  hasEOL?: boolean;
}

export interface PdfLib {
  getDocument(src: { data: ArrayBuffer | Uint8Array }): {
    promise: Promise<{
      numPages: number;
      getPage(n: number): Promise<{ getTextContent(): Promise<{ items: unknown[] }> }>;
    }>;
  };
}

export interface WordLib {
  extractRawText(input: { arrayBuffer: ArrayBuffer }): Promise<{ value: string }>;
}

export interface Libraries {
  pdf: () => Promise<PdfLib>;
  word: () => Promise<WordLib>;
}

/** The real libraries, each loaded the first time it is needed and not before. */
export const LIBRARIES: Libraries = {
  async pdf() {
    const [pdfjs, worker] = await Promise.all([
      import('pdfjs-dist'),
      import('pdfjs-dist/build/pdf.worker.min.mjs?url'),
    ]);
    pdfjs.GlobalWorkerOptions.workerSrc = worker.default;
    return pdfjs as unknown as PdfLib;
  },
  async word() {
    const m = (await import('mammoth')) as unknown as WordLib & { default?: WordLib };
    return m.default ?? m;
  },
};

// ---- turning a page's text items into lines and paragraphs

export interface Line {
  text: string;
  y: number;
  size: number;
  /** The x of the line's first item, and whether that item is only a number of one or two digits. */
  x: number;
  number: boolean;
  /** The first item's words, and what follows them on the line. */
  first: string;
  rest: string;
}

function itemOf(raw: unknown): PdfTextItem {
  return raw && typeof raw === 'object' ? (raw as PdfTextItem) : {};
}

/** A page's items as lines, top to bottom as pdf.js gives them. */
export function linesOf(items: unknown[]): Line[] {
  const lines: Line[] = [];
  let cur: Line | null = null;
  let lastEnd = 0;
  let breakNext = false;
  for (const raw of items) {
    const it = itemOf(raw);
    const s = typeof it.str === 'string' ? it.str : '';
    const t = it.transform ?? [];
    const x = typeof t[4] === 'number' ? t[4] : 0;
    const y: number = typeof t[5] === 'number' ? t[5] : cur ? cur.y : 0;
    const size = Math.abs(typeof t[3] === 'number' && t[3] ? t[3] : it.height || 10);
    if (!cur || breakNext || Math.abs(y - cur.y) > Math.max(2, size * 0.3)) {
      if (s || !breakNext) {
        cur = { text: '', y, size, x, number: false, first: '', rest: '' };
        lines.push(cur);
        lastEnd = x;
      }
    }
    breakNext = !!it.hasEOL;
    if (!cur || !s) continue;
    if (!cur.text) {
      cur.x = x;
      cur.number = /^\s*\d{1,2}\s*$/.test(s);
      cur.first = s;
    } else if (!/\s$/.test(cur.text) && !/^\s/.test(s) && x - lastEnd > size * 0.15) {
      // Items that sit apart on the line are separate words.
      cur.text += ' ';
    }
    cur.text += s;
    lastEnd = x + (it.width ?? 0);
  }
  for (const l of lines) {
    l.text = l.text.replace(/\s+$/, '');
    l.rest = l.number ? l.text.slice(l.first.length).trim() : '';
  }
  return lines.filter((l) => l.text.trim());
}

/**
 * Printed bills number their lines 1 to 25 in the margin. When most lines of a page begin with
 * such a number in the same column, those numbers are dropped. A number inside the text, as in
 * "30 days after", is not in that column and stays.
 */
export function dropLineNumbers(lines: Line[]): Line[] {
  const numbered = lines.filter((l) => l.number);
  if (numbered.length < 5 || numbered.length < lines.length * 0.4) return lines;
  const xs = numbered.map((l) => l.x).sort((a, b) => a - b);
  const column = xs[Math.floor(xs.length / 2)]!;
  return lines
    .filter((l) => !(l.number && !l.rest && Math.abs(l.x - column) <= 3))
    .map((l) => (l.number && l.rest && Math.abs(l.x - column) <= 3 ? { ...l, text: l.rest } : l));
}

/** A page's lines as text: one line each, and a blank line where the gap above is a paragraph's. */
export function pageText(lines: Line[]): string {
  if (!lines.length) return '';
  const gaps: number[] = [];
  for (let i = 1; i < lines.length; i++) {
    const g = lines[i - 1]!.y - lines[i]!.y;
    if (g > 0) gaps.push(g);
  }
  const sorted = gaps.slice().sort((a, b) => a - b);
  const usual = sorted.length ? sorted[Math.floor(sorted.length / 2)]! : 0;
  let out = lines[0]!.text;
  for (let i = 1; i < lines.length; i++) {
    const g = lines[i - 1]!.y - lines[i]!.y;
    const paragraph = usual > 0 && g > usual * 1.6;
    out += (paragraph ? '\n\n' : '\n') + lines[i]!.text;
  }
  return out;
}

function edgeKey(text: string): string {
  return text.replace(/\d+/g, '#').replace(/\s+/g, ' ').trim();
}

/**
 * Running heads and feet: a line at the top or bottom of the page that recurs, numbers aside, on
 * at least half of three or more pages. GPO's "VerDate" print line is one.
 */
export function dropRunningLines(pages: Line[][]): Line[][] {
  if (pages.length < 3) return pages;
  const seen = new Map<string, number>();
  for (const p of pages) {
    const edge = new Set([...p.slice(0, 2), ...p.slice(-2)].map((l) => edgeKey(l.text)));
    for (const k of edge) seen.set(k, (seen.get(k) ?? 0) + 1);
  }
  const running = new Set([...seen].filter(([, n]) => n >= Math.max(3, pages.length / 2)).map(([k]) => k));
  return pages.map((p) =>
    p.filter((l, i) => {
      const atEdge = i < 2 || i >= p.length - 2;
      return !(atEdge && running.has(edgeKey(l.text)));
    }),
  );
}

/** Line endings made plain, spaces at the ends of lines dropped, no more than one blank line in a row. */
export function tidy(text: string): string {
  return text
    .replace(/\r\n?/g, '\n')
    .replace(/[ \t]+\n/g, '\n')
    .replace(/\n{3,}/g, '\n\n')
    .trim();
}

function letters(text: string): number {
  return (text.match(/\p{L}/gu) ?? []).length;
}

export async function readPdf(data: ArrayBuffer, lib: PdfLib): Promise<string> {
  let pdf;
  try {
    pdf = await lib.getDocument({ data: new Uint8Array(data) }).promise;
  } catch (e) {
    const name = e && typeof e === 'object' ? (e as { name?: string }).name : '';
    if (name === 'PasswordException') {
      throw new ReadProblem('This PDF is locked with a password, so it cannot be read. Paste the text instead.');
    }
    throw new ReadProblem('This file could not be read as a PDF. Paste the text instead.');
  }
  const pages: Line[][] = [];
  for (let n = 1; n <= pdf.numPages; n++) {
    const page = await pdf.getPage(n);
    const content = await page.getTextContent();
    pages.push(dropLineNumbers(linesOf(content.items)));
  }
  const text = tidy(dropRunningLines(pages).map(pageText).filter(Boolean).join('\n'));
  if (letters(text) < MIN_PDF_LETTERS) throw new ReadProblem(SCANNED_PDF);
  return text;
}

export async function readWord(data: ArrayBuffer, lib: WordLib): Promise<string> {
  let value: string;
  try {
    value = (await lib.extractRawText({ arrayBuffer: data })).value ?? '';
  } catch {
    throw new ReadProblem('This file could not be read as a Word file. Paste the text instead.');
  }
  // mammoth ends each paragraph with a blank line already.
  const text = tidy(value);
  if (!text) throw new ReadProblem('This Word file has no text in it. Paste the text instead.');
  return text;
}

/** A file's bytes or text: Blob.arrayBuffer and Blob.text where the browser has them, FileReader where not. */
function readBlob(file: Blob, as: 'text'): Promise<string>;
function readBlob(file: Blob, as: 'bytes'): Promise<ArrayBuffer>;
function readBlob(file: Blob, as: 'text' | 'bytes'): Promise<string | ArrayBuffer> {
  if (as === 'text' && typeof file.text === 'function') return file.text();
  if (as === 'bytes' && typeof file.arrayBuffer === 'function') return file.arrayBuffer();
  return new Promise((resolve, reject) => {
    const r = new FileReader();
    r.onload = () => resolve(r.result as string | ArrayBuffer);
    r.onerror = () => reject(r.error);
    if (as === 'text') r.readAsText(file);
    else r.readAsArrayBuffer(file);
  });
}

/** The text of a chosen file, or a ReadProblem saying in words why not. */
export async function readUpload(file: File, libs: Libraries = LIBRARIES): Promise<string> {
  const why = fileProblem(file.name, file.type, file.size);
  if (why) throw new ReadProblem(why);
  const kind = fileKind(file.name, file.type);
  if (kind === 'text') {
    let text: string;
    try {
      text = await readBlob(file, 'text');
    } catch {
      throw new ReadProblem('That file could not be read.');
    }
    if (!text.trim()) throw new ReadProblem('That file is empty.');
    return text;
  }
  let lib: PdfLib | WordLib;
  try {
    lib = kind === 'pdf' ? await libs.pdf() : await libs.word();
  } catch {
    throw new ReadProblem('The reader for this kind of file could not be loaded. Check the connection and try again, or paste the text.');
  }
  let data: ArrayBuffer;
  try {
    data = await readBlob(file, 'bytes');
  } catch {
    throw new ReadProblem('That file could not be read.');
  }
  return kind === 'pdf' ? readPdf(data, lib as PdfLib) : readWord(data, lib as WordLib);
}
