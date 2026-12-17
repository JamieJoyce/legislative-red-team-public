// The styled text overlay, as demo/build.py applies it (function `measure`), using the path keys
// of demo/style/flatten.py. A port of `flatten` and `setpath`, so the fixtures show exactly the
// words the demo site shows in each reading level.

type Json = unknown;
type Obj = Record<string, Json>;

const KEYS = new Set([
  'title', 'plain', 'tech', 'use', 'cost', 'label', 'h', 'd', 'open', 'dec', 'why', 'want', 'role', 'lead',
  'note', 'part', 'issue', 'banner', 'card', 'checks', 'p', 'function', 'stage', 'vehicle', 'skeptic', 'm_note',
  'job', 'holder', 'over', 'guard', 'roles_note', 'claim', 'detail', 'who', 'conf_note',
]);

/** demo/style/flatten.py `flatten`: every reader-facing prose string, by its path. */
export function flatten(A: Json): Record<string, string> {
  const out: Record<string, string> = {};
  const idx = (parentKey: string, i: number, v: Json): string => {
    if (v && typeof v === 'object' && !Array.isArray(v) && 'id' in (v as Obj) && ['findings', 'am', 'stake'].includes(parentKey)) {
      return String((v as Obj).id);
    }
    return String(i);
  };
  const walk = (o: Json, path: string[], key: string, anc: string[]) => {
    if (Array.isArray(o)) {
      o.forEach((v, i) => walk(v, [...path, idx(key, i, v)], key, anc));
    } else if (o && typeof o === 'object') {
      for (const [k, v] of Object.entries(o as Obj)) {
        if (['a', 'ops', 's', 'stated', 'marketed'].includes(k) && !(k === 'a' && typeof v === 'string')) continue;
        walk(v, [...path, k], k, [...anc, k]);
      }
    } else if (typeof o === 'string' && o.trim()) {
      let ok =
        KEYS.has(key) ||
        anc.includes('ladder') ||
        key === 'keep' ||
        key === 'close' ||
        (key === 'q' && (anc.includes('inq') || anc.includes('questions'))) ||
        (key === 'a' && anc.includes('questions'));
      if (key === 'vehicle' || key === 'stage') ok = false;
      if (ok) out[path.join('.')] = o;
    }
  };
  walk(A, [], '', []);
  return out;
}

/** demo/style/flatten.py `setpath`: a list step is an item's id first, then its index. */
export function setPath(A: Json, path: string, val: string): void {
  let o: Json = A;
  const parts = path.split('.');
  parts.forEach((p, j) => {
    const last = j === parts.length - 1;
    let k: string | number = p;
    if (Array.isArray(o)) {
      const at = o.findIndex((v) => v && typeof v === 'object' && String((v as Obj).id) === p);
      k = at >= 0 ? at : Number(p);
    }
    const holder = o as Record<string | number, Json>;
    if (last) {
      if (typeof holder[k] !== 'string') throw new Error('Not a string at ' + path);
      holder[k] = val;
    } else o = holder[k];
  });
}

/**
 * demo/build.py `measure`: the professional copy is the analysis with the professional lines; the
 * plain copy is the original analysis with the plain lines, without the findings marked for the
 * professional reader.
 */
export function overlay(analysis: Json, pro: Record<string, string>, plain: Record<string, string>): { pro: Json; plain: Json } {
  const proCopy = JSON.parse(JSON.stringify(analysis)) as Obj;
  const plainCopy = JSON.parse(JSON.stringify(analysis)) as Obj;
  for (const path of Object.keys(flatten(analysis))) {
    if (path in pro) setPath(proCopy, path, pro[path]!);
    if (path in plain) setPath(plainCopy, path, plain[path]!);
  }
  if (Array.isArray(plainCopy.findings)) {
    plainCopy.findings = (plainCopy.findings as Obj[]).filter((f) => f.aud !== 'pro');
  }
  return { pro: proCopy, plain: plainCopy };
}
