// A development fixture: a run of the GRANITE Act, as a stream of events and a result, so the
// live screen can be seen without the server. It is not a recording of a real run.
//
// What is real: the measure's text (demo/texts/granite.txt) and every word of the result, which
// comes from the published GRANITE analysis (demo/analysis/granite.json). What is made up: the
// timing (shaped like the measured 246 second run, D101), which pipeline step raised each
// finding, and the extra possible problems that are set aside, which carry no words.

import graniteText from '../../../demo/texts/granite.txt?raw';
import granite from '../../../demo/analysis/granite.json';
import type { LeadRef, RawFinding, RawResult, Register, Section, StreamEvent } from '../api/types';
import { sectionsFrom } from './demoMeasure';

export { sectionsFrom } from './demoMeasure';

export const FIXTURE_ID = 'fixture-granite';

/** demo/texts/granite.txt holds one block per line as depth|kind|text. Keep the text. */
export function blocksFrom(raw: string): { depth: number; text: string }[] {
  return raw
    .split('\n')
    .filter((l) => l.trim())
    .map((l) => {
      const parts = l.split('|');
      const depth = Number(parts[0]) || 0;
      return { depth, text: parts.slice(2).join('|') };
    });
}

export const blocks = blocksFrom(graniteText);
export const text = blocks.map((b) => b.text).join('\n');

export const sections = sectionsFrom(blocks);

type DemoFinding = (typeof granite.findings)[number];

function quoteOf(f: DemoFinding): string {
  const a = (f as { a?: unknown }).a;
  if (a && typeof a === 'object' && !Array.isArray(a)) {
    const q = (a as { q?: unknown }).q;
    if (typeof q === 'string') return q;
  }
  return '';
}

function deepestAt(secs: Section[], char: number): Section | undefined {
  let best: Section | undefined;
  for (const s of secs) {
    if (char >= s.char_start && char < s.char_end && (!best || s.char_start >= best.char_start)) best = s;
  }
  return best;
}

export interface FixtureFinding {
  lead: LeadRef & { step: string };
  raw: RawFinding;
}

/** Each published finding becomes a lead with the id a real run would give it, and a result entry. */
export function findingsFor(register: Register): FixtureFinding[] {
  const counter: Record<string, number> = {};
  return granite.findings.map((f) => {
    const q = quoteOf(f);
    const at = q ? text.indexOf(q) : -1;
    const sec = at >= 0 ? deepestAt(sections, at) : undefined;
    const det = (f as { det?: string }).det;
    const step = sec ? 'P04' : det === 'external' ? 'P05' : 'P06';
    const unit = sec ? sec.path : 'measure';
    const key = step + '/' + unit;
    counter[key] = (counter[key] ?? 0) + 1;
    const id = key + '/' + counter[key];
    const body = register === 'professional' ? (f as { tech?: string }).tech : (f as { plain?: string }).plain;
    return {
      lead: { id, path: unit, step },
      raw: {
        claim_id: id,
        title: f.title,
        text: body ?? '',
        severity: f.sev,
        kind: f.kind,
        step,
        unit: sec ? sec.path : '',
        quotes:
          at >= 0 ? [{ section_id: 'measure', char_start: at, char_end: at + q.length, quoted_text: q }] : [],
        absence_scope: det === 'absence' ? 'in_this_measure' : det === 'external' ? 'beyond_this_measure' : null,
      },
    };
  });
}

/** Possible problems the skeptic sets aside in the fixture: one per reviewed section, two whole-measure. */
export function setAsideLeads(): (LeadRef & { step: string })[] {
  const out: (LeadRef & { step: string })[] = [];
  for (const s of sections) {
    if (s.char_end > s.char_start) out.push({ id: 'P04/' + s.path + '/9', path: s.path, step: 'P04' });
  }
  out.push({ id: 'P05/measure/9', path: 'measure', step: 'P05' });
  out.push({ id: 'P06/measure/9', path: 'measure', step: 'P06' });
  return out;
}

export function partsData() {
  const g = granite as unknown as Record<string, unknown>;
  const cls = (g.cls ?? {}) as Record<string, unknown>;
  const purpose = (g.purpose ?? {}) as Record<string, unknown>;
  return {
    classification: { ...cls, short: g.short },
    purpose: { stated: purpose.stated, marketed: purpose.marketed, promises: g.promises },
    questions: g.questions,
    stakeholders: g.stake,
    bigger_picture: g.bigger,
    conflicts: { conflicts: g.conflicts, conf_note: g.conf_note },
  };
}

/** The whole timed event list. `t` is seconds into the run, shaped like the measured GRANITE run. */
export function fixtureEvents(register: Register): StreamEvent[] {
  const findings = findingsFor(register);
  const extra = setAsideLeads();
  const parts = partsData();
  const raw: { t: number; type: string; data: Record<string, unknown> }[] = [];
  const at = (t: number, type: string, data: Record<string, unknown>) => raw.push({ t, type, data });

  at(0.3, 'intake', { characters: text.length, text, sections });
  at(0.5, 'step_started', { step: 'P01', name: 'Classify', units: 1 });
  at(0.6, 'unit_started', { step: 'P01', unit: '' });
  at(12, 'unit_finished', { step: 'P01', unit: '', status: 'complete' });
  at(12, 'step_finished', { step: 'P01' });
  at(12, 'part', { part: 'classification', data: parts.classification });

  const wave2: [string, string, number][] = [
    ['P02', 'Purpose and promises', 1],
    ['P03', 'Questions', 1],
    ['P04', 'Section review', sections.filter((s) => s.char_end > s.char_start).length],
    ['P05', 'Interaction and interpretation', 1],
    ['P06', 'Adversarial review and conflicts', 1],
  ];
  for (const [step, name, units] of wave2) at(12.2, 'step_started', { step, name, units });

  const leadsFor = (step: string, path: string) =>
    [...findings.map((f) => f.lead), ...extra].filter((l) => l.step === step && l.path === path);

  // Section review: two at a time, about twelve seconds each.
  const reviewed = sections.filter((s) => s.char_end > s.char_start);
  reviewed.forEach((s, i) => {
    const t0 = 12.5 + Math.floor(i / 2) * 12 + (i % 2) * 3;
    at(t0, 'unit_started', { step: 'P04', unit: s.path });
    at(t0 + 11, 'unit_finished', { step: 'P04', unit: s.path, status: 'complete' });
    const leads = leadsFor('P04', s.path);
    if (leads.length) at(t0 + 11, 'leads', { step: 'P04', unit: s.path, leads: leads.map(({ id, path }) => ({ id, path })) });
  });
  const p04End = 12.5 + Math.ceil(reviewed.length / 2) * 12 + 3;
  at(p04End, 'step_finished', { step: 'P04' });

  for (const [step, t] of [['P02', 60], ['P03', 75], ['P05', 95], ['P06', 105]] as [string, number][]) {
    at(12.4, 'unit_started', { step, unit: '' });
    at(t, 'unit_finished', { step, unit: '', status: 'complete' });
    const leads = leadsFor(step, 'measure');
    if (leads.length) at(t, 'leads', { step, unit: '', leads: leads.map(({ id, path }) => ({ id, path })) });
    at(t, 'step_finished', { step });
    if (step === 'P02') at(t, 'part', { part: 'purpose', data: parts.purpose });
    if (step === 'P03') at(t, 'part', { part: 'questions', data: parts.questions });
  }

  const step = (s: string, name: string, t0: number, t1: number) => {
    at(t0, 'step_started', { step: s, name, units: 1 });
    at(t0 + 0.1, 'unit_started', { step: s, unit: '' });
    at(t1, 'unit_finished', { step: s, unit: '', status: 'complete' });
    at(t1, 'step_finished', { step: s });
  };
  step('P07', 'Skeptic review', 105.5, 150);
  step('P08', 'Specific inquiry and research', 150.2, 152);
  step('P09', 'Stakeholders and bigger picture', 150.2, 200);
  at(200, 'part', { part: 'stakeholders', data: parts.stakeholders });
  step('P10', 'Check every claim of absence against the code', 200.2, 205);
  at(205, 'part', { part: 'bigger_picture', data: parts.bigger_picture });
  step('P11', 'Writing', 205.2, 240);
  at(240.5, 'phase', { phase: 'checks' });
  at(246, 'done', {
    cleared: findings.map((f) => f.lead.id),
    set_aside: extra.map((l) => l.id),
    result: '/analyses/' + FIXTURE_ID,
  });

  return raw
    .map((e, i) => ({ ...e, i }))
    .sort((a, b) => a.t - b.t || a.i - b.i)
    .map((e, k) => ({ type: e.type, data: { ...e.data, seq: k + 1, t: e.t } }));
}

export function fixtureResult(register: Register): RawResult {
  const parts = partsData();
  return {
    state: 'done',
    register,
    findings: findingsFor(register).map((f) => f.raw),
    parts,
    leads: [...findingsFor(register).map((f) => f.lead), ...setAsideLeads()].map(({ id, path }) => ({ id, path })),
  };
}
