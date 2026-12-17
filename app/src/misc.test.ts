import { describe, expect, it } from 'vitest';
import { matchRoute, viewFrom, withParam } from './router';
import { isBillLink, requestFor, SUPPORTED_NOTE } from './screens/analyzeInput';
import { fileProblem } from './screens/readFile';

describe('routes', () => {
  it('matches the two screens', () => {
    expect(matchRoute('/')).toEqual({ name: 'front' });
    expect(matchRoute('/analyze')).toEqual({ name: 'analyze' });
    expect(matchRoute('/analyze/')).toEqual({ name: 'analyze' });
    expect(matchRoute('/analysis/abc123')).toEqual({ name: 'analysis', id: 'abc123' });
    expect(matchRoute('/analysis/a%20b')).toEqual({ name: 'analysis', id: 'a b' });
    expect(matchRoute('/analysis/')).toEqual({ name: 'not_found', path: '/analysis' });
    expect(matchRoute('/analysis/a/b').name).toBe('not_found');
    expect(matchRoute('/analysis/%E0%A4%A').name).toBe('not_found');
  });

  it('reads the reading mode from the address, step by step by default', () => {
    expect(viewFrom('')).toBe('step');
    expect(viewFrom('?view=summary')).toBe('summary');
    expect(viewFrom('?view=full&fixture=granite')).toBe('full');
    expect(viewFrom('?view=live')).toBe('step');
  });

  it('sets one parameter and keeps the rest', () => {
    expect(withParam('?fixture=granite', 'view', 'full')).toBe('?fixture=granite&view=full');
    expect(withParam('?view=step', 'view', 'summary')).toBe('?view=summary');
    expect(withParam('?view=step', 'view', null)).toBe('');
  });
});

describe('what the Analyze screen accepts (spec section 3)', () => {
  it('says which formats it reads', () => {
    expect(SUPPORTED_NOTE).toContain('.txt');
    expect(SUPPORTED_NOTE).toMatch(/congress\.gov or govinfo\.gov/);
    expect(SUPPORTED_NOTE).toMatch(/PDF or Word \(\.docx\)/);
    expect(SUPPORTED_NOTE).toMatch(/scanned PDF has no text/);
    expect(SUPPORTED_NOTE).not.toMatch(/not supported yet, and neither/);
    expect(SUPPORTED_NOTE).toMatch(/searching by title shows you the bills that match/);
    expect(SUPPORTED_NOTE).toMatch(/Pub\. L\. 118-5, opens the bill that became that law/);
    expect(SUPPORTED_NOTE).toMatch(/5 U\.S\.C\. 552, shows you the laws that made or changed it/);
  });

  it('reads plain text, PDF and Word (.docx) files, and refuses the rest with a reason', () => {
    expect(fileProblem('bill.txt', 'text/plain')).toBeNull();
    expect(fileProblem('bill.TXT', '')).toBeNull();
    expect(fileProblem('bill.pdf', 'application/pdf')).toBeNull();
    expect(fileProblem('bill.docx', '')).toBeNull();
    expect(fileProblem('bill', 'application/msword')).toMatch(/Older Word files \(\.doc\)/);
    expect(fileProblem('bill.html', 'text/html')).toMatch(/cannot be read here/);
    expect(fileProblem('bill.pdf', 'application/pdf', 60 * 1024 * 1024)).toMatch(/larger than 50 MB/);
  });

  it('needs something, and only one thing', () => {
    expect(requestFor('  ', '   ', 'plain')).toEqual({ problem: expect.stringMatching(/link or a bill number/) });
    expect(requestFor('S. 5653', 'A BILL', 'plain')).toEqual({ problem: expect.stringMatching(/not both/) });
  });

  it('sends a link as url, a number as bill and text as text', () => {
    const link = 'https://www.congress.gov/bill/119th-congress/house-bill/10174';
    expect(requestFor(link, '', 'plain')).toEqual({ input: { url: link, register: 'plain' }, fetches: true });
    expect(requestFor(' S. 5653 ', '', 'professional')).toEqual({
      input: { bill: 'S. 5653', register: 'professional' },
      fetches: true,
    });
    expect(requestFor('', 'A BILL To do a thing.', 'plain')).toEqual({
      input: { text: 'A BILL To do a thing.', register: 'plain' },
      fetches: false,
    });
  });

  it('reads a lone link pasted as the text as a link', () => {
    const link = 'https://www.govinfo.gov/app/details/BILLS-119s5653is';
    expect(requestFor('', link, 'plain')).toEqual({ input: { url: link, register: 'plain' }, fetches: true });
  });

  it('sends a link to another site to the server, which reads house.gov and senate.gov pages and refuses the rest (M2 step 3.4, D162, D163)', () => {
    const link = 'https://www.example.com/news/s-5653';
    expect(requestFor(link, '', 'plain')).toEqual({ input: { url: link, register: 'plain' }, fetches: true });
    expect(SUPPORTED_NOTE).toMatch(/A link to a page on house.gov or senate.gov/);
    expect(SUPPORTED_NOTE).toMatch(/Links to news stories are not read/);
    expect(isBillLink('congress.gov/bill/119th-congress/senate-bill/5653')).toBe(true);
    expect(isBillLink('https://www.house.gov/x')).toBe(false);
  });
});
