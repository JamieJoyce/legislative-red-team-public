import { useEffect, useState } from 'react';
import type { AnalysisSource } from '../api/client';
import { navigate } from '../router';

/** How often the page asks whether the paid analysis has started. Claude's number: Stripe usually confirms within seconds. */
export const POLL_MS = 2000;
/** How long before the page says the analysis is late. Claude's number: well past Stripe's usual few seconds. */
export const LATE_MS = 120000;
export const LATE_WORDS =
  'Your analysis has not started yet. This is taking longer than it should. This page keeps checking, ' +
  'and you can come back to this address later. If it still has not started, contact us through the ' +
  'Society Library and give this address.';

/**
 * Where Stripe sends the reader back after paying (D194). Stripe confirms the payment to the server
 * separately; this page waits for that, then opens the analysis the payment started.
 */
export function PaidPage({ source, search }: { source: AnalysisSource; search: string }) {
  const checkout = new URLSearchParams(search).get('checkout') ?? '';
  const [words, setWords] = useState('Payment received. Starting your analysis.');

  useEffect(() => {
    if (!checkout || !source.checkout) {
      setWords('There is no payment to look up at this address.');
      return;
    }
    let stopped = false;
    let timer: ReturnType<typeof setTimeout> | undefined;
    const late = Date.now() + LATE_MS;
    async function look() {
      try {
        const reply = await source.checkout!(checkout);
        if (stopped) return;
        if (reply.state === 'started' && reply.run) {
          navigate('/analysis/' + encodeURIComponent(reply.run));
          return;
        }
        if (reply.state === 'expired') {
          setWords('This price expired before it was paid. Nothing was charged. Ask for the analysis again.');
          return;
        }
      } catch {
        // A moment without the server is not a reason to stop waiting.
      }
      if (!stopped && Date.now() >= late) setWords(LATE_WORDS);
      if (!stopped) timer = setTimeout(() => void look(), POLL_MS);
    }
    void look();
    return () => {
      stopped = true;
      if (timer) clearTimeout(timer);
    };
  }, [checkout, source]);

  return (
    <div className="message" role="status" aria-live="polite">
      <p>{words}</p>
      {words === LATE_WORDS && (
        <p>
          <a href="https://www.societylibrary.org/contact">Contact the Society Library</a>
        </p>
      )}
    </div>
  );
}
