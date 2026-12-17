// The front page's opening animation (D177, the "underline heals" option the project lead chose on
// December 12, 2026). A line scans down the sample bill and flags each weak spot with a wavy
// underline and a card naming it. When the scan ends the caption says how many were found; a
// moment later every spot changes at once: the wavy underline flattens into a straight green line
// (dashed where the change is a question for the drafter), a changed word blurs out and its
// replacement blurs in, and each card's second line turns from the family to the outcome. Then
// the bill rests, fades, resets with no transitions while hidden, and loops.
//
// Ported from the approved mockup (twenty-seventh round). Timings are the mockup's, in
// milliseconds. A reader who asks for reduced motion sees the finished state, still.

const DOTS: Record<string, string> = {
  risk: '#e3aa46',
  notice: '#9cc2ff',
  defect: '#f29aa5',
  ok: '#86e0b0',
  option: '#86e0b0',
};

export const TIMING = { SCAN: 4400, HOLD: 1400, CHANGE: 1600, REST: 3200, FADE: 600 };

/** Starts the animation on the hero's bill. Returns a function that stops it. */
export function startHero(bill: HTMLElement): () => void {
  const doc = bill.querySelector<HTMLElement>('.fdoc');
  const beam = bill.querySelector<HTMLElement>('.beam');
  const tags = bill.querySelector<HTMLElement>('.ftags');
  const cap = bill.querySelector<HTMLElement>('.caption');
  const capText = cap?.querySelector<HTMLElement>('span');
  if (!doc || !beam || !tags || !cap || !capText) return () => {};
  const flags = Array.from(doc.querySelectorAll<HTMLElement>('.flag'));
  const cards = Array.from(tags.querySelectorAll<HTMLElement>('.fcard'));
  const words = flags.map((f) => f.querySelector<HTMLElement>('.word'));
  const orig = words.map((w) => (w ? w.textContent ?? '' : null));
  const reduce = window.matchMedia?.('(prefers-reduced-motion: reduce)').matches ?? false;
  const { SCAN, HOLD, CHANGE, REST, FADE } = TIMING;

  const dot = (c: HTMLElement) => c.querySelector<HTMLElement>('i');
  cards.forEach((c, i) => {
    const d = dot(c);
    if (d) d.style.background = DOTS[c.dataset.k ?? ''] ?? '';
    if (c.dataset.out === 'option') flags[i]?.classList.add('fq');
  });

  let raf = 0;
  let timers: number[] = [];
  let stopped = false;
  const later = (fn: () => void, ms: number) => {
    timers.push(window.setTimeout(() => !stopped && fn(), ms));
  };

  const wide = () => window.innerWidth > 960;
  function place() {
    if (!wide()) {
      cards.forEach((c) => (c.style.top = ''));
      return;
    }
    const b = bill.getBoundingClientRect();
    let last = -99;
    cards.forEach((c, i) => {
      const f = flags[i];
      if (!f) return;
      const y = Math.max(f.getBoundingClientRect().top - b.top - 6, last + 8);
      c.style.top = y + 'px';
      last = y + c.offsetHeight;
    });
  }
  // The bill keeps the height of its amended version, so nothing below it moves when words change.
  function sizeDoc() {
    doc!.style.minHeight = '';
    const now = words.map((w) => (w ? w.textContent : null));
    words.forEach((w) => w && (w.textContent = w.dataset.to ?? ''));
    const h = doc!.offsetHeight;
    words.forEach((w, i) => w && (w.textContent = now[i] ?? ''));
    doc!.style.minHeight = h + 'px';
  }
  const onResize = () => {
    sizeDoc();
    place();
  };
  window.addEventListener('resize', onResize);

  function say(text: string, cls: string) {
    capText!.classList.add('fout');
    later(() => {
      capText!.textContent = text;
      cap!.className = 'caption ' + cls;
      capText!.classList.remove('fout');
    }, 350);
  }
  function reset() {
    cancelAnimationFrame(raf);
    timers.forEach(clearTimeout);
    timers = [];
    flags.forEach((f) => f.classList.remove('fon', 'healed'));
    cards.forEach((c) => {
      c.classList.remove('fon', 'fdone', 'ok', 'option');
      const d = dot(c);
      if (d) d.style.background = DOTS[c.dataset.k ?? ''] ?? '';
    });
    words.forEach((w, i) => {
      if (w) {
        w.textContent = orig[i] ?? '';
        w.classList.remove('blur', 'fnew');
      }
    });
    capText!.textContent = 'Scanning the bill';
    capText!.classList.remove('fout');
    cap!.className = 'caption';
    beam!.style.transition = 'none';
    beam!.style.top = '-80px';
    beam!.style.opacity = '1';
    void beam!.offsetHeight;
    beam!.style.transition = '';
  }
  function flagOne(i: number) {
    flags[i]?.classList.add('fon');
    cards[i]?.classList.add('fon');
  }
  function cardDone(i: number) {
    const c = cards[i];
    if (!c) return;
    const kind = c.dataset.out ?? 'ok';
    c.classList.add('fdone', kind);
    const d = dot(c);
    if (d) d.style.background = DOTS[kind] ?? '';
  }
  function change() {
    say('Suggested changes', 'fixes');
    flags.forEach((f, i) => {
      cardDone(i);
      f.classList.add('healed');
      const w = words[i];
      if (w) {
        w.classList.add('blur');
        later(() => {
          w.textContent = w.dataset.to ?? '';
          w.classList.add('fnew');
          void w.offsetHeight;
          w.classList.remove('blur');
        }, 450);
      }
    });
  }
  function cycle() {
    let start: number | null = null;
    const H = doc!.clientHeight;
    function frame(ts: number) {
      if (stopped) return;
      if (start === null) start = ts;
      const k = Math.min(1, (ts - start) / SCAN);
      const y = -10 + k * (H + 20);
      const top = doc!.getBoundingClientRect().top;
      beam!.style.top = y - 80 + 'px';
      flags.forEach((f, i) => {
        if (!f.classList.contains('fon') && f.getBoundingClientRect().top - top <= y) flagOne(i);
      });
      if (k < 1) {
        raf = requestAnimationFrame(frame);
        return;
      }
      beam!.style.opacity = '0';
      say(flags.length + ' weak spots found', 'found');
      later(change, HOLD);
      later(() => {
        doc!.classList.add('fading');
        tags!.classList.add('fading');
        later(() => {
          doc!.classList.add('instant');
          tags!.classList.add('instant');
          reset();
          void doc!.offsetHeight;
          doc!.classList.remove('instant');
          tags!.classList.remove('instant');
          later(() => {
            doc!.classList.remove('fading');
            tags!.classList.remove('fading');
            later(cycle, FADE);
          }, 60);
        }, FADE + 50);
      }, HOLD + CHANGE + REST);
    }
    raf = requestAnimationFrame(frame);
  }
  function play() {
    reset();
    sizeDoc();
    place();
    if (reduce) {
      flags.forEach((f, i) => {
        flagOne(i);
        cardDone(i);
        const w = words[i];
        if (w) {
          w.textContent = w.dataset.to ?? '';
          w.classList.add('fnew');
        }
        f.classList.add('healed');
      });
      beam!.style.opacity = '0';
      capText!.textContent = 'Suggested changes';
      cap!.className = 'caption fixes';
      return;
    }
    later(cycle, 500);
  }

  // Start once the fonts are in, so the cards line up with the words they name.
  let started = false;
  const go = () => {
    if (!started && !stopped) {
      started = true;
      play();
    }
  };
  if (document.fonts?.ready) void document.fonts.ready.then(go);
  const fallback = window.setTimeout(go, 1500);

  return () => {
    stopped = true;
    cancelAnimationFrame(raf);
    timers.forEach(clearTimeout);
    clearTimeout(fallback);
    window.removeEventListener('resize', onResize);
  };
}
