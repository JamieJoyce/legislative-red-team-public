// The net in the front page's second section, "Every kind of weak spot." (D177). A net stands for
// a law; cases fall onto it and are caught (it sags where they land) or drop through one of six
// holes, each labeled with a kind of weak spot. It is seen from slightly above, turns a little on
// its own, and follows the pointer. It is scaled to fit its box at every angle the reader can
// turn it to, so nothing is cut off. Ported from the approved mockup (twenty-seventh round).

const DOTS: Record<string, string> = { risk: '#e3aa46', notice: '#9cc2ff', defect: '#f29aa5' };

interface Hole {
  c: [number, number];
  t: string;
  k: string;
  up: number;
  el?: HTMLSpanElement;
}

interface Drop {
  x: number;
  z: number;
  y: number;
  v: number;
  s: 'fall' | 'through' | 'caught';
  life: number;
  dent: number;
  age: number;
  tr: [number, number, number][];
}

/** Starts the net in its box. Returns a function that stops it. */
export function startNet(box: HTMLElement, cv: HTMLCanvasElement): () => void {
  const ctx = cv.getContext('2d');
  if (!ctx) return () => {};
  const g = ctx;
  const reduce = window.matchMedia?.('(prefers-reduced-motion: reduce)').matches ?? false;
  let W = 0;
  let H = 0;
  let S = 1;
  let CX = 0;
  let CY = 0;
  const NX = 22;
  const NZ = 14;
  const ZR = 0.75;
  const Y_TOP = 0.62;
  const Y_BOT = -0.5;
  const YAW0 = 0.28;
  let PITCH0 = 0.52;
  let YAW_RANGE = 0.34;
  const PITCH_RANGE = 0.1;
  const narrow = () => box.clientWidth < 520;

  const holes: Hole[] = [
    { c: [1, 2], t: 'Obligation', k: 'risk', up: 0 },
    { c: [8, 1], t: 'Definitions', k: 'notice', up: 1 },
    { c: [16, 2], t: 'Exceptions', k: 'defect', up: 0 },
    { c: [4, 10], t: 'Enforcement', k: 'defect', up: -1 },
    { c: [11, 9], t: 'Conflicts of interest', k: 'notice', up: 1 },
    { c: [18, 10], t: 'Timing', k: 'risk', up: 0 },
  ];
  const gaps: Record<string, 1> = {};
  holes.forEach((h) => {
    for (let a = 0; a < 2; a++) for (let b = 0; b < 2; b++) gaps[h.c[0] + a + ',' + (h.c[1] + b)] = 1;
    const el = document.createElement('span');
    el.className = 'pill';
    el.setAttribute('aria-hidden', 'true');
    box.appendChild(el);
    h.el = el;
  });
  function labels() {
    holes.forEach((h) => {
      if (!h.el) return;
      h.el.textContent = '';
      const i = document.createElement('i');
      i.style.background = DOTS[h.k] ?? '';
      h.el.append(i, W < 500 && h.t === 'Conflicts of interest' ? 'Conflicts' : h.t);
    });
  }
  function cam(x: number, y: number, z: number, yaw: number, pitch: number): [number, number, number] {
    const cx = Math.cos(yaw);
    const sx = Math.sin(yaw);
    const x1 = x * cx - z * sx;
    const z1 = x * sx + z * cx;
    const cp = Math.cos(pitch);
    const sp = Math.sin(pitch);
    const y1 = y * cp - z1 * sp;
    const z2 = y * sp + z1 * cp;
    const f = 1 / (2.8 + z2);
    return [x1 * f, y1 * f, z2];
  }
  // The largest scale at which the whole space the cases move through stays in the box at every reachable angle.
  function fit() {
    const d = Math.min(2, window.devicePixelRatio || 1);
    W = box.clientWidth;
    H = box.clientHeight;
    cv.width = W * d;
    cv.height = H * d;
    g.setTransform(d, 0, 0, d, 0, 0);
    let minx = 1e9;
    let maxx = -1e9;
    let miny = 1e9;
    let maxy = -1e9;
    YAW_RANGE = narrow() ? 0.1 : 0.34;
    PITCH0 = narrow() ? 0.62 : 0.52;
    for (let a = -1; a <= 1; a += 0.25)
      for (let b = -1; b <= 1; b += 0.5)
        for (const x of [-1, 1])
          for (const z of [-ZR, ZR])
            for (const y of [Y_TOP, Y_BOT]) {
              const c = cam(x, y, z, YAW0 + a * YAW_RANGE, PITCH0 + b * PITCH_RANGE);
              minx = Math.min(minx, c[0]);
              maxx = Math.max(maxx, c[0]);
              miny = Math.min(miny, c[1]);
              maxy = Math.max(maxy, c[1]);
            }
    const padX = W < 500 ? 20 : 40;
    const padTop = 64;
    const padBot = 34;
    S = Math.min((W - 2 * padX) / (maxx - minx), (H - padTop - padBot) / (maxy - miny));
    CX = W / 2 - (S * (minx + maxx)) / 2;
    CY = padTop + S * maxy;
    labels();
  }
  fit();
  window.addEventListener('resize', fit);

  let yaw = YAW0;
  let pitch = PITCH0;
  let tyaw = YAW0;
  let tpitch = pitch;
  let over = false;
  let vis = true;
  let stopped = false;
  const onMove = (e: PointerEvent) => {
    const r = box.getBoundingClientRect();
    over = true;
    tyaw = YAW0 + ((e.clientX - r.left) / r.width - 0.5) * 2 * YAW_RANGE;
    tpitch = PITCH0 + ((e.clientY - r.top) / r.height - 0.5) * 2 * PITCH_RANGE;
  };
  const onLeave = () => {
    over = false;
  };
  box.addEventListener('pointermove', onMove);
  box.addEventListener('pointerleave', onLeave);
  const io =
    typeof IntersectionObserver === 'undefined'
      ? null
      : new IntersectionObserver((es) => {
          const was = vis;
          vis = !!es[0]?.isIntersecting;
          if (vis && !was && !stopped) requestAnimationFrame(draw);
        });
  io?.observe(box);

  const proj = (x: number, y: number, z: number): [number, number, number] => {
    const c = cam(x, y, z, yaw, pitch);
    return [CX + c[0] * S, CY - c[1] * S, c[2]];
  };
  let drops: Drop[] = [];
  let acc = 0;
  const t0 = performance.now();
  let last = t0;
  // The net's height at a point: a gentle swell, plus a dip under each case resting in it.
  function surf(x: number, z: number, t: number) {
    let y = Math.sin(x * 2.2 + t * 0.6) * 0.025 + Math.cos(z * 3 + t * 0.4) * 0.02;
    for (const d of drops) {
      if (d.s !== 'caught') continue;
      const dx = x - d.x;
      const dz = z - d.z;
      y -= d.dent * Math.exp(-(dx * dx + dz * dz) / 0.045);
    }
    return y;
  }
  function spawn() {
    let x = (Math.random() * 2 - 1) * 0.92;
    let z = (Math.random() * 2 - 1) * ZR * 0.9;
    if (Math.random() < 0.35) {
      const h = holes[Math.floor(Math.random() * holes.length)]!;
      x = -1 + ((h.c[0] + 0.5 + Math.random()) * 2) / NX;
      z = -ZR + ((h.c[1] + 0.5 + Math.random()) * 2 * ZR) / NZ;
    }
    drops.push({ x, z, y: Y_TOP, v: 0, s: 'fall', life: 1, dent: 0, age: 0, tr: [] });
  }
  const cell = (x: number, z: number) =>
    Math.floor(((x + 1) / 2) * NX) + ',' + Math.floor(((z + ZR) / (2 * ZR)) * NZ);

  function draw(now: number) {
    if (!vis || stopped) return;
    const t = (now - t0) / 1000;
    const dt = Math.min(0.05, (now - last) / 1000);
    last = now;
    if (!over && !reduce) {
      tyaw = YAW0 + Math.sin(t * 0.18) * YAW_RANGE * 0.6;
      tpitch = PITCH0;
    }
    yaw += (tyaw - yaw) * 0.05;
    pitch += (tpitch - pitch) * 0.05;
    g.clearRect(0, 0, W, H);
    // Strands.
    const P: [number, number, number][][] = [];
    for (let i = 0; i <= NX; i++) {
      P[i] = [];
      for (let j = 0; j <= NZ; j++) {
        const x = -1 + (i * 2) / NX;
        const z = -ZR + (j * 2 * ZR) / NZ;
        P[i]![j] = proj(x, surf(x, z, t), z);
      }
    }
    g.lineWidth = 1;
    for (let i = 0; i <= NX; i++)
      for (let j = 0; j <= NZ; j++) {
        const p = P[i]![j]!;
        g.strokeStyle = 'rgba(195,215,255,' + Math.max(0.16, Math.min(0.6, 0.62 - p[2] * 0.3)) + ')';
        if (i < NX && !(gaps[i + ',' + j] || gaps[i + ',' + (j - 1)])) {
          g.beginPath();
          g.moveTo(p[0], p[1]);
          g.lineTo(P[i + 1]![j]![0], P[i + 1]![j]![1]);
          g.stroke();
        }
        if (j < NZ && !(gaps[i + ',' + j] || gaps[i - 1 + ',' + j])) {
          g.beginPath();
          g.moveTo(p[0], p[1]);
          g.lineTo(P[i]![j + 1]![0], P[i]![j + 1]![1]);
          g.stroke();
        }
      }
    holes.forEach((h) => {
      const c = P[h.c[0] + 1]![h.c[1] + 1]!;
      const gr = g.createRadialGradient(c[0], c[1], 0, c[0], c[1], 22);
      gr.addColorStop(0, 'rgba(255,210,122,.4)');
      gr.addColorStop(1, 'rgba(255,210,122,0)');
      g.fillStyle = gr;
      g.beginPath();
      g.arc(c[0], c[1], 22, 0, 7);
      g.fill();
      if (h.el)
        h.el.style.transform =
          h.up < 0
            ? 'translate(' + Math.round(c[0]) + 'px,' + Math.round(c[1] + 12) + 'px) translate(-50%,0)'
            : 'translate(' + Math.round(c[0]) + 'px,' + Math.round(c[1] - 12 - h.up * 30) + 'px) translate(-50%,-100%)';
    });
    // Cases.
    if (!reduce) {
      acc += dt;
      while (acc > 0.3) {
        acc -= 0.3;
        spawn();
      }
    }
    drops = drops.filter((d) => {
      if (d.s === 'fall' || d.s === 'through') {
        d.v += dt * 1.6;
        d.y -= d.v * dt;
      }
      if (d.s === 'fall') {
        const sv = surf(d.x, d.z, t);
        if (d.y <= sv) {
          if (gaps[cell(d.x, d.z)]) d.s = 'through';
          else {
            d.s = 'caught';
            d.age = 0;
          }
        }
      }
      if (d.s === 'caught') {
        d.age += dt;
        d.dent = Math.min(0.09, d.age * 0.6) * (d.age > 2.2 ? Math.max(0, 1 - (d.age - 2.2) / 0.8) : 1);
        d.y = surf(d.x, d.z, t) + 0.012;
        if (d.age > 3) d.life = 0;
      }
      if (d.s === 'through' && d.y < Y_BOT) d.life = 0;
      const p = proj(d.x, d.y, d.z);
      d.tr.push(p);
      if (d.tr.length > (d.s === 'through' ? 12 : 6)) d.tr.shift();
      const gold = d.s === 'through';
      const col = gold ? '255,210,122' : '195,215,255';
      const a = d.s === 'caught' ? Math.min(1, 3.2 - d.age) : 1;
      if (d.s !== 'caught') {
        g.strokeStyle = 'rgba(' + col + ',' + 0.35 * a + ')';
        g.lineWidth = 2;
        g.beginPath();
        d.tr.forEach((q, k) => (k ? g.lineTo(q[0], q[1]) : g.moveTo(q[0], q[1])));
        g.stroke();
        g.lineWidth = 1;
      }
      g.fillStyle = 'rgba(' + col + ',' + a + ')';
      g.beginPath();
      g.arc(p[0], p[1], gold ? 3.4 : 2.8, 0, 7);
      g.fill();
      return d.life > 0;
    });
    if (!reduce) requestAnimationFrame(draw);
  }
  if (reduce) {
    for (let k = 0; k < 14; k++) {
      spawn();
      const d = drops[k]!;
      d.s = 'caught';
      d.age = 1;
      d.dent = 0.06;
      d.y = 0;
    }
  }
  requestAnimationFrame(draw);

  return () => {
    stopped = true;
    window.removeEventListener('resize', fit);
    box.removeEventListener('pointermove', onMove);
    box.removeEventListener('pointerleave', onLeave);
    io?.disconnect();
    holes.forEach((h) => h.el?.remove());
  };
}
