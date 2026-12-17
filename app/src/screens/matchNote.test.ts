import { describe, expect, it } from 'vitest';
import { listed, matchWords } from './matchNote';

describe('matchWords (D167, the mockup approved December 10, 2026)', () => {
  it('says the text is an official version, public, and names versions with the same words', () => {
    const got = matchWords({
      outcome: 'same',
      citation: 'H.R. 4405',
      version_name: 'Enrolled Bill',
      also: [{ version_name: 'Introduced in House' }, { version_name: 'Engrossed in House' }],
    });
    expect(got.heading).toBe('Matches an official version');
    expect(got.words).toBe(
      "Your text has the same words, section by section, as H.R. 4405 (Enrolled Bill). This is the analysis of that " +
        "official text, and like every official bill's analysis, it is public. The Introduced in House and Engrossed " +
        'in House versions have the same words.',
    );
  });

  it('names the sections that differ, are missing or were added', () => {
    const got = matchWords({
      outcome: 'differs',
      citation: 'S. 5653',
      differ: ['section 2', 'section 4'],
      missing: ['section 7'],
      added: ['section 9'],
      matching: 5,
      sections: 8,
    });
    expect(got.words).toBe(
      'Your text is closest to S. 5653. 5 of its 8 sections match; section 2 and section 4 differ. The official ' +
        'version also has section 7, which your text does not. Your text has section 9, which the official version ' +
        'does not. It is analyzed as you gave it, as your own text, and it is private.',
    );
  });

  it('says when nothing matched, and when the comparison could not be made', () => {
    expect(matchWords({ outcome: 'none' }).words).toBe(
      'Your text does not match any official version we could find. It is analyzed as your own text, and it is private.',
    );
    expect(matchWords({ outcome: 'unchecked', reason: 'Congress.gov is not answering.' }).words).toBe(
      'Your text could not be compared with official versions (Congress.gov is not answering). It is analyzed as ' +
        'your own text, and it is private.',
    );
  });

  it('lists in plain English', () => {
    expect(listed(['a'])).toBe('a');
    expect(listed(['a', 'b', 'c'])).toBe('a, b and c');
  });
});
