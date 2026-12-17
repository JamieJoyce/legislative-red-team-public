import { act, cleanup, fireEvent, render, screen } from '@testing-library/react';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { ApiError, type AnalysisSource } from '../api/client';
import type { CheckoutReply, CreatedReply, QuoteReply } from '../api/types';
import { matchRoute } from '../router';
import { AnalyzeScreen, paymentRequired, priceLine } from '../screens/AnalyzeScreen';
import { LATE_MS, PaidPage, POLL_MS } from './PaidPage';

afterEach(() => {
  cleanup();
  vi.useRealTimers();
  window.history.replaceState(null, '', '/');
});

const TERMS = 'This is the price for this analysis. It is a flat price: it does not change once you have been quoted it.';
const QUOTE: QuoteReply = {
  existing: false,
  checkout: 'c-1',
  price_cents: 944,
  price_text: '$9.44',
  terms: TERMS,
  estimated_seconds: 551,
  source: { citation: 'H.R. 4405', title: 'Epstein Files Transparency Act', version_name: 'Introduced in House' },
};

function paidFirst(quote: QuoteReply = QUOTE) {
  const src: AnalysisSource = {
    create: vi.fn(async (): Promise<CreatedReply> => {
      throw new ApiError(402, 'This analysis is paid for at checkout before it starts.', { reason: 'payment_required' });
    }),
    get: vi.fn(),
    subscribe: vi.fn(() => () => undefined),
    quote: vi.fn(async () => quote),
    pay: vi.fn(async () => ({ url: 'https://checkout.stripe.com/c/pay/cs_test_1' })),
  };
  return src;
}

async function ask(src: AnalysisSource, bill = 'H.R. 4405') {
  render(<AnalyzeScreen source={src} search="" />);
  fireEvent.change(screen.getByLabelText('A link to the bill, its number or its title'), { target: { value: bill } });
  await act(async () => {
    fireEvent.click(screen.getByRole('button', { name: 'Start the analysis' }));
  });
}

describe('The price and pay panel (D194, D195)', () => {
  it('shows the price, what is analysed, how long it takes and the approved price words', async () => {
    const src = paidFirst();
    await ask(src);
    expect(src.quote).toHaveBeenCalledWith({ bill: 'H.R. 4405', register: 'plain', research: 'deep' });
    const panel = screen.getByRole('region', { name: 'The price of this analysis' });
    expect(panel.textContent).toContain('$9.44');
    expect(panel.textContent).toContain(
      'H.R. 4405, Epstein Files Transparency Act, Introduced in House. It takes about 10 minutes.',
    );
    expect(panel.textContent).toContain(TERMS);
    expect(panel.textContent).toContain("You pay on Stripe's secure page. Your card details never reach this site.");
    expect(screen.queryByRole('button', { name: 'Start the analysis' })).toBeNull();
  });

  it('pay opens Stripe for that checkout', async () => {
    const src = paidFirst();
    const assign = vi.fn();
    const original = window.location;
    Object.defineProperty(window, 'location', { configurable: true, value: { ...original, assign } });
    try {
      await ask(src);
      await act(async () => {
        fireEvent.click(screen.getByRole('button', { name: 'Pay $9.44 and start' }));
      });
      expect(src.pay).toHaveBeenCalledWith('c-1');
      expect(assign).toHaveBeenCalledWith('https://checkout.stripe.com/c/pay/cs_test_1');
    } finally {
      Object.defineProperty(window, 'location', { configurable: true, value: original });
    }
  });

  it('change something takes the price away and brings the start button back', async () => {
    await ask(paidFirst());
    fireEvent.click(screen.getByRole('button', { name: 'Change something' }));
    expect(screen.queryByRole('region', { name: 'The price of this analysis' })).toBeNull();
    expect(screen.getByRole('button', { name: 'Start the analysis' })).toBeTruthy();
  });

  it('a price is for what was asked: changing the bill takes it away', async () => {
    await ask(paidFirst());
    fireEvent.change(screen.getByLabelText('A link to the bill, its number or its title'), { target: { value: 'S. 1' } });
    expect(screen.queryByRole('region', { name: 'The price of this analysis' })).toBeNull();
  });

  it('a bill already analysed opens that analysis, with no price', async () => {
    const src = paidFirst({ existing: true, id: 'run-9' });
    await ask(src);
    expect(window.location.pathname).toBe('/analysis/run-9');
    expect(src.pay).not.toHaveBeenCalled();
  });

  it('pasted text is named as your text', () => {
    expect(priceLine({ existing: false, estimated_seconds: 50 })).toBe('Your text. It takes about a minute.');
  });

  it('only a payment_required refusal asks for a price', () => {
    expect(paymentRequired(new ApiError(402, 'x', { reason: 'payment_required' }))).toBe(true);
    expect(paymentRequired(new ApiError(403, 'x', { reason: 'payment_required' }))).toBe(false);
    expect(paymentRequired(new Error('x'))).toBe(false);
  });
});

describe('Coming back from Stripe', () => {
  it('has its own address', () => {
    expect(matchRoute('/paid').name).toBe('paid');
  });

  it('waits for the paid analysis to start, then opens it', async () => {
    vi.useFakeTimers();
    const replies: CheckoutReply[] = [
      { checkout: 'c-1', state: 'paid' },
      { checkout: 'c-1', state: 'started', run: 'run-7' },
    ];
    const src = { checkout: vi.fn(async () => replies.shift()!) } as unknown as AnalysisSource;
    render(<PaidPage source={src} search="?checkout=c-1" />);
    await act(async () => {});
    expect(screen.getByRole('status').textContent).toBe('Payment received. Starting your analysis.');
    await act(async () => {
      await vi.advanceTimersByTimeAsync(2000);
    });
    expect(src.checkout).toHaveBeenCalledTimes(2);
    expect(window.location.pathname).toBe('/analysis/run-7');
  });

  it('says so when the paid analysis is late, and keeps checking', async () => {
    vi.useFakeTimers();
    const src = { checkout: vi.fn(async () => ({ checkout: 'c-1', state: 'paid' })) } as unknown as AnalysisSource;
    render(<PaidPage source={src} search="?checkout=c-1" />);
    await act(async () => {});
    expect(screen.getByRole('status').textContent).toBe('Payment received. Starting your analysis.');
    await act(async () => {
      await vi.advanceTimersByTimeAsync(LATE_MS + POLL_MS);
    });
    expect(screen.getByRole('status').textContent).toContain('has not started yet');
    expect(screen.getByRole('link', { name: 'Contact the Society Library' })).toBeTruthy();
    const calls = (src.checkout as ReturnType<typeof vi.fn>).mock.calls.length;
    await act(async () => {
      await vi.advanceTimersByTimeAsync(POLL_MS);
    });
    expect((src.checkout as ReturnType<typeof vi.fn>).mock.calls.length).toBe(calls + 1);
  });

  it('says plainly when the price expired unpaid', async () => {
    const src = { checkout: vi.fn(async () => ({ checkout: 'c-1', state: 'expired' })) } as unknown as AnalysisSource;
    render(<PaidPage source={src} search="?checkout=c-1" />);
    await act(async () => {});
    expect(screen.getByRole('status').textContent).toContain('Nothing was charged');
  });
});
