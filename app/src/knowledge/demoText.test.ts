// The Knowledge base's demo labels and tables are the demo's, word for word (D188).
import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { describe, expect, it } from 'vitest';
import * as text from './demoText';

const template = readFileSync(resolve(__dirname, '../../../demo/template.html'), 'utf8');

/** The literal assigned to a name in the demo's script, read as data. */
function grab(name: string): unknown {
  let i = template.indexOf('var ' + name + '=');
  if (i < 0) i = template.indexOf(',' + name + '=');
  let j = template.indexOf('=', i) + 1;
  const start = j;
  let depth = 0;
  for (; j < template.length; j++) {
    const c = template[j];
    if (c === '[' || c === '{') depth++;
    else if (c === ']' || c === '}') {
      depth--;
      if (depth === 0) {
        j++;
        break;
      }
    }
  }
  return new Function('return (' + template.slice(start, j) + ')')();
}

describe('the demo text in the Knowledge base', () => {
  for (const name of ['FAM', 'DET', 'VEH', 'FUNC', 'QTYPES', 'GLOSS'] as const) {
    it(name + ' is the demo\'s, word for word', () => {
      expect(text[name]).toEqual(grab(name));
    });
  }
});
