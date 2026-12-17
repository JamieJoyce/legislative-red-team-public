import { describe, expect, it, vi } from 'vitest';
import {
  dropLineNumbers,
  dropRunningLines,
  fileKind,
  linesOf,
  OLD_WORD,
  pageText,
  readPdf,
  readUpload,
  readWord,
  ReadProblem,
  SCANNED_PDF,
  tidy,
  UNSUPPORTED_FILE,
  type Libraries,
  type PdfLib,
  type PdfTextItem,
  type WordLib,
} from './readFile';

/** A text item as pdf.js gives it: the words, where they start, how wide and how tall. */
function item(str: string, x: number, y: number, width = str.length * 5, h = 10): PdfTextItem {
  return { str, transform: [h, 0, 0, h, x, y], width, height: h };
}

/** A fake pdf.js holding pages of items. */
function pdfLib(pages: unknown[][], fail?: { name: string }): PdfLib & { calls: number } {
  const lib = {
    calls: 0,
    getDocument: vi.fn(() => {
      lib.calls++;
      return {
        promise: fail
          ? Promise.reject(Object.assign(new Error('x'), fail))
          : Promise.resolve({
              numPages: pages.length,
              getPage: async (n: number) => ({ getTextContent: async () => ({ items: pages[n - 1]! }) }),
            }),
      };
    }),
  };
  return lib;
}

function wordLib(value: string | Error): WordLib {
  return {
    extractRawText: vi.fn(async () => {
      if (value instanceof Error) throw value;
      return { value };
    }),
  };
}

function libs(pdf: PdfLib, word: WordLib): Libraries & { pdf: ReturnType<typeof vi.fn>; word: ReturnType<typeof vi.fn> } {
  return { pdf: vi.fn(async () => pdf), word: vi.fn(async () => word) };
}

describe('what kind of file was chosen', () => {
  it('knows text, PDF, Word and old Word by name or type', () => {
    expect(fileKind('a.txt', '')).toBe('text');
    expect(fileKind('a', 'text/plain')).toBe('text');
    expect(fileKind('A.PDF', '')).toBe('pdf');
    expect(fileKind('a', 'application/pdf')).toBe('pdf');
    expect(fileKind('a.docx', '')).toBe('word');
    expect(fileKind('a', 'application/vnd.openxmlformats-officedocument.wordprocessingml.document')).toBe('word');
    expect(fileKind('a.doc', '')).toBe('old-word');
    expect(fileKind('a.rtf', 'application/rtf')).toBe('unsupported');
    expect(fileKind('a.png', 'image/png')).toBe('unsupported');
  });
});

describe('reading a PDF page', () => {
  it('puts items on the same line together, with a space between words that sit apart', () => {
    const lines = linesOf([item('SEC. 2.', 72, 700, 35), item('DEFINITIONS.', 112, 700), item('In this Act:', 72, 686)]);
    expect(lines.map((l) => l.text)).toEqual(['SEC. 2. DEFINITIONS.', 'In this Act:']);
  });

  it('breaks a line where pdf.js marks an end of line, even at the same height', () => {
    const lines = linesOf([{ ...item('first', 72, 700), hasEOL: true }, item('second', 72, 700)]);
    expect(lines.map((l) => l.text)).toEqual(['first', 'second']);
  });

  it('keeps line breaks, and marks a paragraph with a blank line where the gap is wider than usual', () => {
    const lines = linesOf([
      item('(a) In general.--The Secretary', 72, 700),
      item('shall issue rules.', 72, 686),
      item('(b) Deadline.--Not later than', 72, 662),
      item('90 days after enactment.', 72, 648),
    ]);
    expect(pageText(lines)).toBe(
      '(a) In general.--The Secretary\nshall issue rules.\n\n(b) Deadline.--Not later than\n90 days after enactment.',
    );
  });

  it('drops the printed line numbers in the margin, and keeps a number that begins a line of text', () => {
    const items: PdfTextItem[] = [];
    const words = ['Be it enacted', 'by the Senate', 'and House', '30 days after', 'the date of', 'enactment.'];
    words.forEach((w, i) => {
      items.push(item(String(i + 1), 40, 700 - i * 14, 6));
      items.push(item(w, 72, 700 - i * 14));
    });
    const lines = dropLineNumbers(linesOf(items));
    expect(lines.map((l) => l.text)).toEqual(words);
  });

  it('leaves a page alone when it has no column of line numbers', () => {
    const lines = linesOf([item('1', 72, 700, 5), item('apple', 80, 700), item('Some text', 72, 686)]);
    expect(dropLineNumbers(lines).map((l) => l.text)).toEqual(['1 apple', 'Some text']);
  });

  it('drops a running head or foot that recurs on most pages', () => {
    const page = (n: number, body: string) =>
      linesOf([item('VerDate Sep 11 2014 0' + n + ':12 Nov 18, 2026', 72, 780), item(body, 72, 700), item('S 5653 IS', 72, 40)]);
    const pages = dropRunningLines([page(1, 'one'), page(2, 'two'), page(3, 'three')]);
    expect(pages.map((p) => p.map((l) => l.text))).toEqual([['one'], ['two'], ['three']]);
  });

  it('tidies line endings and runs of blank lines', () => {
    expect(tidy('a  \r\nb\r\n\r\n\r\n\nc  ')).toBe('a\nb\n\nc');
  });
});

describe('reading a whole PDF', () => {
  it('joins the pages as text', async () => {
    const lib = pdfLib([[item('A BILL', 72, 700)], [item('To do a thing, and for other purposes.', 72, 700)]]);
    expect(await readPdf(new ArrayBuffer(4), lib)).toBe('A BILL\nTo do a thing, and for other purposes.');
  });

  it('says a PDF with no text layer looks like a scan', async () => {
    const lib = pdfLib([[], [item(' ', 72, 700)], []]);
    await expect(readPdf(new ArrayBuffer(4), lib)).rejects.toThrow(SCANNED_PDF);
  });

  it('says a PDF locked with a password cannot be read, and a broken one is not a PDF', async () => {
    await expect(readPdf(new ArrayBuffer(4), pdfLib([], { name: 'PasswordException' }))).rejects.toThrow(/locked with a password/);
    await expect(readPdf(new ArrayBuffer(4), pdfLib([], { name: 'InvalidPDFException' }))).rejects.toThrow(/could not be read as a PDF/);
  });
});

describe('reading a Word file', () => {
  it("keeps mammoth's paragraphs, a blank line apart", async () => {
    expect(await readWord(new ArrayBuffer(4), wordLib('SECTION 1. SHORT TITLE.\n\nThis Act may be cited as the Act.\n\n\n\n'))).toBe(
      'SECTION 1. SHORT TITLE.\n\nThis Act may be cited as the Act.',
    );
  });

  it('says when the file has no text, or is not a Word file', async () => {
    await expect(readWord(new ArrayBuffer(4), wordLib('  \n\n'))).rejects.toThrow(/has no text/);
    await expect(readWord(new ArrayBuffer(4), wordLib(new Error('zip')))).rejects.toThrow(/could not be read as a Word file/);
  });
});

describe('readUpload', () => {
  it('reads a text file itself and loads no library', async () => {
    const l = libs(pdfLib([]), wordLib(''));
    expect(await readUpload(new File(['A BILL'], 'bill.txt', { type: 'text/plain' }), l)).toBe('A BILL');
    expect(l.pdf).not.toHaveBeenCalled();
    expect(l.word).not.toHaveBeenCalled();
  });

  it('loads only the reader the file needs', async () => {
    const pdf = pdfLib([[item('A BILL to do a thing and another thing', 72, 700)]]);
    const l = libs(pdf, wordLib('A BILL'));
    expect(await readUpload(new File(['%PDF'], 'bill.pdf', { type: 'application/pdf' }), l)).toMatch(/^A BILL/);
    expect(l.pdf).toHaveBeenCalledTimes(1);
    expect(l.word).not.toHaveBeenCalled();
    expect(await readUpload(new File(['PK'], 'bill.docx'), l)).toBe('A BILL');
    expect(l.word).toHaveBeenCalledTimes(1);
  });

  it('refuses old Word and other kinds before loading anything', async () => {
    const l = libs(pdfLib([]), wordLib(''));
    await expect(readUpload(new File(['x'], 'bill.doc'), l)).rejects.toThrow(OLD_WORD);
    await expect(readUpload(new File(['x'], 'bill.rtf'), l)).rejects.toThrow(UNSUPPORTED_FILE);
    expect(l.pdf).not.toHaveBeenCalled();
    expect(l.word).not.toHaveBeenCalled();
  });

  it('says so when a reader cannot be loaded', async () => {
    const l: Libraries = { pdf: async () => Promise.reject(new Error('offline')), word: async () => wordLib('') };
    const err = await readUpload(new File(['%PDF'], 'bill.pdf'), l).catch((e: unknown) => e);
    expect(err).toBeInstanceOf(ReadProblem);
    expect((err as Error).message).toMatch(/could not be loaded/);
  });

  it('says an empty text file is empty', async () => {
    await expect(readUpload(new File(['  '], 'bill.txt'), libs(pdfLib([]), wordLib('')))).rejects.toThrow(/empty/);
  });
});
