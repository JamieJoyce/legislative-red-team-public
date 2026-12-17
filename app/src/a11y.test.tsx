// Roadmap M2 step 11: "Every view has keyboard access, screen reader labels and reduced-motion support,
// checked in automated tests." Each screen is rendered and checked with axe-core, the accessibility
// engine browsers' own audit tools use. Color contrast is not checked here, because jsdom draws
// nothing; the design tokens check (tools/check.py) holds the contrast floors instead.
import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { useState } from 'react';
import { act, cleanup, fireEvent, render, screen } from '@testing-library/react';
import axe from 'axe-core';
import { afterEach, beforeAll, describe, expect, it, vi } from 'vitest';
import { CheckEmailPage, DraftsPage, SignedInTag, SignInPage } from './account/AccountScreens';
import { resetSignedIn } from './account/session';
import { ApiError, type AccountApi, type AnalysisSource } from './api/client';
import { loadFullFixture } from './fixture/full';
import { LibraryPage } from './library/LibraryPage';
import { KnowledgePage, TABS } from './knowledge/KnowledgePage';
import { Tour } from './tour/Tour';
import { SAMPLE as KNOWLEDGE_SAMPLE } from './knowledge/sample';
import { MeasureView } from './result/measure/MeasureView';
import type { Measure } from './result/vm';
import type { View } from './router';
import { AnalyzeScreen } from './screens/AnalyzeScreen';
import { App } from './App';

let granite: Measure;
beforeAll(async () => {
  granite = await loadFullFixture('granite-full');
});
afterEach(() => {
  cleanup();
  window.sessionStorage.clear();
  window.localStorage.clear();
  window.history.replaceState(null, '', '/');
  resetSignedIn();
});

/**
 * Every axe rule that can be judged without drawing the page. A screen rendered alone sits outside the
 * page's header and main area, so the landmark rule is checked once, on the whole app, instead.
 */
async function problems(wholePage = false): Promise<string[]> {
  const result = await axe.run(document.body, {
    rules: { 'color-contrast': { enabled: false }, region: { enabled: wholePage } },
    resultTypes: ['violations'],
  });
  return result.violations.map(
    (v) => v.id + ': ' + v.help + ' (' + v.nodes.map((n) => n.target.join(' ')).join(', ') + ')',
  );
}

function account(over: Partial<AccountApi> = {}): AccountApi {
  return {
    whoami: vi.fn(async () => ({ email: 'a@example.org' })),
    requestLink: vi.fn(async (email: string) => ({ email, minutes: 15 })),
    verify: vi.fn(async () => {
      throw new ApiError(400, 'That sign-in link has been used.', {});
    }),
    signOut: vi.fn(async () => undefined),
    drafts: vi.fn(async () => [
      { id: 'r1', title: 'Plain Rules Act', state: 'done' as const, started: 1765400000, finished: 1765400500 },
    ]),
    sharedWithMe: vi.fn(async () => []),
    shares: vi.fn(async () => ({ shared_with: [] })),
    share: vi.fn(async (_id: string, email: string) => ({ shared_with: [{ email, added: 1765400000 }], told: true })),
    unshare: vi.fn(async () => ({ shared_with: [] })),
    ...over,
  };
}

function source(extra: Partial<AnalysisSource> = {}): AnalysisSource {
  return {
    create: vi.fn(async () => {
      throw new ApiError(401, 'Private drafts need an account. Enter your email.', { reason: 'sign_in_needed' });
    }),
    get: vi.fn(),
    subscribe: vi.fn(() => () => undefined),
    library: vi.fn(async () => []),
    account: account(),
    ...extra,
  } as unknown as AnalysisSource;
}

function Host({ start }: { start: View }) {
  const [view, setView] = useState<View>(start);
  return <MeasureView m={granite} view={view} onView={setView} />;
}

describe('accessibility (M2 step 11)', () => {
  it('the analyze screen, and the sign-in box it offers', async () => {
    render(<AnalyzeScreen source={source()} search="" />);
    expect(await problems()).toEqual([]);
    fireEvent.change(screen.getByLabelText('Or the text of the measure'), { target: { value: 'My draft.' } });
    await act(async () => {
      fireEvent.click(screen.getByRole('button', { name: 'Start the analysis' }));
    });
    expect(document.querySelector('.signin-box')).not.toBeNull();
    expect(await problems()).toEqual([]);
  });

  it('check your email, a failed sign-in link, my drafts and the signed-in tag', async () => {
    window.sessionStorage.setItem('lrt-sign-in-sent', JSON.stringify({ email: 'a@example.org', next: '/analyze' }));
    const api = account();
    render(
      <>
        <SignedInTag api={api} />
        <CheckEmailPage api={api} />
        <DraftsPage api={api} />
      </>,
    );
    await screen.findByText('Plain Rules Act');
    expect(await problems()).toEqual([]);
    cleanup();
    render(<SignInPage api={api} search="?token=x" />);
    await screen.findByRole('alert');
    expect(await problems()).toEqual([]);
  });

  it('the whole page: every part of it sits in a landmark (header, main)', async () => {
    const fetchImpl = vi.fn(async () => new Response(JSON.stringify({ reason: 'not_signed_in' }), { status: 401 }));
    vi.stubGlobal('fetch', fetchImpl);
    try {
      window.history.replaceState(null, '', '/analyze');
      render(<App />);
      await act(async () => {});
      expect(await problems(true)).toEqual([]);
    } finally {
      vi.unstubAllGlobals();
    }
  });

  it('the front page, whole: top bar, sections, library and footer', async () => {
    const fetchImpl = vi.fn(async (url: string) =>
      String(url).endsWith('/figures')
        ? new Response(JSON.stringify({ index_records: 3, patterns: 2, law_sections: 1 }), { status: 200 })
        : String(url).endsWith('/library')
          ? new Response(JSON.stringify({ entries: [] }), { status: 200 })
          : new Response(JSON.stringify({ reason: 'not_signed_in' }), { status: 401 }),
    );
    vi.stubGlobal('fetch', fetchImpl);
    try {
      window.history.replaceState(null, '', '/');
      render(<App />);
      await act(async () => {});
      expect(await problems(true)).toEqual([]);
    } finally {
      vi.unstubAllGlobals();
    }
  });

  it('the Knowledge base, whole, on each tab', async () => {
    for (const [tab] of TABS) {
      render(<KnowledgePage source={source({ knowledge: async () => KNOWLEDGE_SAMPLE })} tab={tab} />);
      await act(async () => {});
      expect(await problems(true), tab).toEqual([]);
      cleanup();
    }
  });

  it('the guided tour card', async () => {
    window.history.replaceState(null, '', '/library/demo-efta?view=full&tour=5');
    render(<Tour index={3} />);
    await act(async () => {});
    expect(await problems()).toEqual([]);
    window.history.replaceState(null, '', '/');
  });

  it('the example library', async () => {
    render(<LibraryPage source={source()} />);
    await act(async () => {});
    expect(await problems()).toEqual([]);
  });

  for (const view of ['step', 'summary', 'full'] as const) {
    it('a finished analysis, ' + view + ' view', async () => {
      render(<Host start={view} />);
      expect(await problems()).toEqual([]);
    });
  }

  it('turns off every animation and transition for a reader who asks for reduced motion', () => {
    const css = readFileSync(resolve(process.cwd(), 'src/styles/app.css'), 'utf8');
    const block = /@media \(prefers-reduced-motion: reduce\)\s*\{\s*\*,\s*\*::before,\s*\*::after\s*\{([^}]*)\}/.exec(css);
    expect(block, 'the universal reduced-motion rule in app.css').not.toBeNull();
    expect(block![1]).toContain('animation: none !important');
    expect(block![1]).toContain('transition: none !important');
    expect(block![1]).toContain('scroll-behavior: auto !important');
  });
});
