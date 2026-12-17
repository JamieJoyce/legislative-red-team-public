import { describe, expect, it, vi } from 'vitest';
import { ApiError, DEFAULT_API_BASE, httpSource, isTerminal, messageFrom, parseEvent } from './client';
import type { StreamEvent } from './types';

function reply(status: number, body: unknown): Response {
  return new Response(body === undefined ? '' : JSON.stringify(body), {
    status,
    headers: { 'Content-Type': 'application/json' },
  });
}

class FakeEventSource {
  static last: FakeEventSource | null = null;
  url: string;
  readyState = 1;
  onerror: ((ev: Event) => unknown) | null = null;
  closed = false;
  listeners: Record<string, ((e: Event) => void)[]> = {};
  constructor(url: string) {
    this.url = url;
    FakeEventSource.last = this;
  }
  addEventListener(type: string, fn: (e: Event) => void) {
    (this.listeners[type] ??= []).push(fn);
  }
  close() {
    this.closed = true;
    this.readyState = 2;
  }
  emit(type: string, data: string) {
    for (const fn of this.listeners[type] ?? []) fn(new MessageEvent(type, { data }));
  }
}

function source(fetchImpl: typeof fetch) {
  return httpSource({
    base: 'http://api.test/',
    fetchImpl,
    makeEventSource: (url) => new FakeEventSource(url) as unknown as EventSource,
  });
}

describe('the API client', () => {
  it('defaults to the local API server', () => {
    expect(DEFAULT_API_BASE).toBe('http://127.0.0.1:8787');
  });

  it('starts an analysis with text and a register', async () => {
    const f = vi.fn(async () => reply(202, { id: 'abc', state: 'running', events: '/analyses/abc/events' }));
    const r = await source(f as unknown as typeof fetch).create({ text: 'A BILL', register: 'plain' });
    expect(r.id).toBe('abc');
    const [url, init] = f.mock.calls[0] as unknown as [string, RequestInit];
    expect(url).toBe('http://api.test/analyses');
    expect(init.method).toBe('POST');
    expect(JSON.parse(init.body as string)).toEqual({ register: 'plain', text: 'A BILL' });
  });

  it('starts an analysis from a bill number or a link', async () => {
    const f = vi.fn(async () => reply(202, { id: 'abc', state: 'running' }));
    await source(f as unknown as typeof fetch).create({ bill: 'S. 5653', register: 'plain' });
    await source(f as unknown as typeof fetch).create({ url: 'https://www.congress.gov/x', register: 'plain' });
    const bodies = (f.mock.calls as unknown as [string, RequestInit][]).map(([, init]) => JSON.parse(init.body as string));
    expect(bodies).toEqual([
      { register: 'plain', bill: 'S. 5653' },
      { register: 'plain', url: 'https://www.congress.gov/x' },
    ]);
  });

  it('carries the server own message when it refuses, such as 422 for a bill it cannot find', async () => {
    const f = vi.fn(async () =>
      reply(422, { error: 'Congress.gov has no S. 99999 in the 119th Congress.', reason: 'not_found' }),
    );
    const err = await source(f as unknown as typeof fetch)
      .create({ bill: 'S. 99999', register: 'plain' })
      .catch((e: unknown) => e);
    expect(err).toBeInstanceOf(ApiError);
    expect((err as ApiError).status).toBe(422);
    expect((err as ApiError).message).toBe('Congress.gov has no S. 99999 in the 119th Congress.');
  });

  it('asks for an amendment on a finding, with its slashes encoded, and the reader fix only when given', async () => {
    const f = vi.fn(async () => reply(200, { state: 'held', finding_id: 'P04/sec2/a/1', reasons: ['x'] }));
    const src = source(f as unknown as typeof fetch);
    const body = await src.amend!('run 1', 'P04/sec2/a/1', '  Say shall.  ');
    expect(body).toEqual({ state: 'held', finding_id: 'P04/sec2/a/1', reasons: ['x'] });
    const [url, init] = f.mock.calls[0] as unknown as [string, RequestInit];
    expect(url).toBe('http://api.test/analyses/run%201/findings/P04%2Fsec2%2Fa%2F1/amendments');
    expect(init.method).toBe('POST');
    expect(JSON.parse(init.body as string)).toEqual({ fix: 'Say shall.' });
    await src.amend!('run1', 'F1');
    expect(JSON.parse((f.mock.calls[1] as unknown as [string, RequestInit])[1].body as string)).toEqual({});
  });

  it('carries the status and body of a refused amendment', async () => {
    const f = vi.fn(async () => reply(409, { error: 'that finding was withheld', reason: 'withheld' }));
    const err = (await source(f as unknown as typeof fetch).amend!('a', 'F1').catch((e: unknown) => e)) as ApiError;
    expect(err).toBeInstanceOf(ApiError);
    expect(err.status).toBe(409);
    expect(err.body).toEqual({ error: 'that finding was withheld', reason: 'withheld' });
  });

  it('says plainly when the server cannot be reached', async () => {
    const f = vi.fn(async () => {
      throw new TypeError('Failed to fetch');
    });
    const err = (await source(f as unknown as typeof fetch).get('abc').catch((e: unknown) => e)) as ApiError;
    expect(err.status).toBe(0);
    expect(err.message).toContain('could not be reached');
  });

  it('reads a run', async () => {
    const f = vi.fn(async () => reply(200, { id: 'a b', state: 'done', result: { findings: [] } }));
    const r = await source(f as unknown as typeof fetch).get('a b');
    expect(r.state).toBe('done');
    expect((f.mock.calls[0] as unknown as [string])[0]).toBe('http://api.test/analyses/a%20b');
  });

  it('writes a message for each kind of failure', () => {
    expect(messageFrom(400, { error: 'choose a register' })).toBe('choose a register');
    expect(messageFrom(422, { detail: 'bad' })).toBe('bad');
    expect(messageFrom(404, null)).toContain('no analysis');
    expect(messageFrom(503, 'oops')).toContain('server');
    expect(messageFrom(418, {})).toContain('418');
  });

  it('subscribes to every event type, passes them on, and closes after done', () => {
    const got: StreamEvent[] = [];
    const onClosed = vi.fn();
    source(fetch).subscribe('abc', { onEvent: (e) => got.push(e), onClosed });
    const es = FakeEventSource.last!;
    expect(es.url).toBe('http://api.test/analyses/abc/events');
    for (const t of ['intake', 'leads', 'part', 'phase', 'done', 'failed']) expect(es.listeners[t]).toBeDefined();
    es.emit('intake', JSON.stringify({ seq: 1, t: 0, text: 'x', sections: [] }));
    es.emit('leads', 'not json');
    es.emit('done', JSON.stringify({ seq: 2, t: 1, cleared: [], set_aside: [] }));
    es.emit('phase', JSON.stringify({ seq: 3, t: 2, phase: 'late' }));
    expect(got.map((e) => e.type)).toEqual(['intake', 'done']);
    expect(es.closed).toBe(true);
    expect(onClosed).not.toHaveBeenCalled();
  });

  it('lets the browser reconnect by itself, and reports a stream that has closed for good', () => {
    const onClosed = vi.fn();
    source(fetch).subscribe('abc', { onEvent: () => {}, onClosed });
    const es = FakeEventSource.last!;
    es.readyState = 0; // reconnecting, with Last-Event-ID
    es.onerror?.(new Event('error'));
    expect(onClosed).not.toHaveBeenCalled();
    es.readyState = 2; // gave up, as after a 410 for a run that ended
    es.onerror?.(new Event('error'));
    expect(onClosed).toHaveBeenCalledTimes(1);
  });

  it('stops listening when unsubscribed', () => {
    const got: StreamEvent[] = [];
    const stop = source(fetch).subscribe('abc', { onEvent: (e) => got.push(e), onClosed: () => {} });
    const es = FakeEventSource.last!;
    stop();
    es.emit('intake', JSON.stringify({ seq: 1 }));
    expect(got).toEqual([]);
    expect(es.closed).toBe(true);
  });

  it('parses events and knows which ones end the stream', () => {
    expect(parseEvent('phase', '{"phase":"checks"}')).toEqual({ type: 'phase', data: { phase: 'checks' } });
    expect(parseEvent('phase', '{')).toBeNull();
    expect(isTerminal('done')).toBe(true);
    expect(isTerminal('failed')).toBe(true);
    expect(isTerminal('leads')).toBe(false);
  });
});
