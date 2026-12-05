/*
  Vortex: the list breaks into small glowing squares that are drawn into a whirl, and the next
  screen appears out of it.

  Written from a generated clip (out/fx/vortex), which was the design. Its phases, read off its frames:

    0.0 - 0.7 s   the list lights up: its text and icons brighten and glow
    0.7 - 1.0 s   the card breaks into a few thousand small bright squares, where it stood:
                  blue where the icons were, brightest where the text was
    1.0 - 1.6 s   the squares loosen and drift, and dim to a grey blue
    1.5 - 2.2 s   they are pulled toward the middle of the screen and start to turn;
                  thin green arcs of light appear, curved like the arms of a spiral
    2.2 - 3.4 s   a tight whirl, the arcs turning with it
    3.4 - 4.0 s   the headline and the line under it come up over the whirl; the squares fade
    4.0 - 4.6 s   the three cards come in one after another from the left; the arcs are gone

  Times are from the start of the effect; the page rests HOLD seconds before and after.
  window.anim = { duration, loop, seek(t), play(from), pause() }, seek(t) a pure function of t.
  Knobs, also from the address (?count=600&arcs=5&glow=0.6&spread=0.7&speed=1.5):
    COUNT   how many squares (7000 fills the card; a few hundred reads as a light dusting)
    ARCS    how many arcs of light
    GLOW    how bright the squares and the arcs are
    SPREAD  how wide the whirl is
    SPEED   the whole effect faster or slower
*/
(() => {
const qs = new URLSearchParams(location.search);
const knob = (name, value) => qs.has(name) ? parseFloat(qs.get(name)) : value;
const HOLD = 0.6, LENGTH = 4.6, SPEED = knob('speed', 1);
const COUNT = knob('count', 7000), ARCS = knob('arcs', 18), GLOW = knob('glow', 1), SPREAD = knob('spread', 1);
const ACCENT = [61, 220, 151], ARC = [128, 236, 196], DUST = [150, 170, 196], BRIGHT = [232, 240, 255], ICON = [58, 120, 255];

// ---- the page: this screen's title and list, the next screen's headline, text and cards ----------
const title = document.querySelector('#main h2'), list = document.querySelector('#main .list');
const next = document.getElementById('next');
const headline = next.querySelector('h1'), lead = next.querySelector('.lead'), cards = [...next.querySelectorAll('.card')];
const W = document.documentElement.clientWidth, H = document.documentElement.clientHeight;
const card = list.getBoundingClientRect();
const boxes = selector => [...list.querySelectorAll(selector)].map(el => el.getBoundingClientRect());
const icons = boxes('.item i'), words = [...boxes('.item span'), ...boxes('.item em'), title.getBoundingClientRect()];
const glowing = [title, ...list.querySelectorAll('.item i, .item span, .item em')];      // what lights up: the content, not the card
const centre = { x: W / 2, y: card.top + (H - card.top) * 0.42 };       // the middle of the space below the bar

// ---- helpers ------------------------------------------------------------------------------------
const clamp = x => Math.min(1, Math.max(0, x));
const between = (t, a, b) => clamp((t - a) / (b - a));
const easeOut = x => 1 - (1 - x) ** 3;
const inOut = x => x < 0.5 ? 2 * x * x : 1 - 2 * (1 - x) * (1 - x);
const mix = (a, b, x) => a + (b - a) * x;
const rgba = (c, a) => `rgba(${c[0]},${c[1]},${c[2]},${clamp(a)})`;
function random(seed) {
  return () => { seed = (seed + 0x6D2B79F5) | 0; let x = Math.imul(seed ^ (seed >>> 15), 1 | seed);
    x = (x + Math.imul(x ^ (x >>> 7), 61 | x)) ^ x; return ((x ^ (x >>> 14)) >>> 0) / 4294967296; };
}
const rnd = random(11);
const within = box => ({ x: box.left + rnd() * box.width, y: box.top + rnd() * box.height });

// ---- a canvas over the page ---------------------------------------------------------------------
const scale = window.devicePixelRatio || 1;
const canvas = document.createElement('canvas');
canvas.width = W * scale; canvas.height = H * scale;
canvas.style.cssText = `position:fixed;left:0;top:0;width:${W}px;height:${H}px;pointer-events:none;z-index:50`;
document.body.appendChild(canvas);
const ctx = canvas.getContext('2d');

// ---- decided once: where each square starts, and the orbit it ends up on --------------------------
const squares = Array.from({ length: COUNT }, () => {
  const pick = rnd();
  const kind = pick < 0.10 ? 'icon' : pick < 0.26 ? 'word' : 'card';
  const start = kind === 'icon' ? within(icons[Math.floor(rnd() * icons.length)])
              : kind === 'word' ? within(words[Math.floor(rnd() * words.length)]) : within(card);
  const radius = (14 + 215 * Math.pow(rnd(), 0.62) + (rnd() < 0.14 ? rnd() * 130 : 0)) * SPREAD;
  return {
    start, kind, radius,
    angle: rnd() * 6.2832,
    turn: 2.6 * Math.pow(60 / (radius / SPREAD + 30), 0.6) + rnd() * 0.3,     // the inner ones turn faster
    leave: rnd() * 0.5,                                                      // when it lets go of its place
    drift: { x: (rnd() - 0.5) * 34, y: (rnd() - 0.5) * 26 },
    size: 2.6 + rnd() * rnd() * 3.4,
    gone: rnd() * 0.5,
    blink: rnd() * 6.2832,
  };
});
const arcs = Array.from({ length: ARCS }, (_, i) => ({
  angle: i / ARCS * 6.2832 + rnd() * 0.5,
  from: (36 + rnd() * 130) * SPREAD, to: (240 + rnd() * 150) * SPREAD,
  wind: 2.3 + rnd() * 1.2,                                                   // how far it curls from end to end
  born: 1.45 + rnd() * 0.6, gone: 3.5 + rnd() * 0.9,
  width: 1.3 + rnd() * 1.4,
}));

// ---- one frame ----------------------------------------------------------------------------------
function show(time) {
  const t = (time - HOLD) * SPEED;
  const on = t > 0 && t < LENGTH;

  // this screen: it lights up, then gives way to the squares
  const lit = on ? inOut(between(t, 0.05, 0.7)) : 0;
  for (const el of glowing)
    el.style.filter = lit > 0 ? `brightness(${1 + 0.8 * lit}) drop-shadow(0 0 ${7 * lit * GLOW}px rgba(150,190,255,${0.75 * lit}))` : 'none';
  for (const el of [list, title]) el.style.opacity = 1 - between(t, 0.72, 0.95);
  // the next screen: the headline, tracked out and closing up; the line under it; then the cards, left first
  const up = inOut(between(t, 3.35, 4.0));
  headline.style.opacity = up; headline.style.transform = 'none'; headline.style.letterSpacing = `${mix(4, -1, up)}px`;
  lead.style.opacity = inOut(between(t, 3.6, 4.15)); lead.style.transform = 'none';
  cards.forEach((el, i) => {
    const x = easeOut(between(t, 3.95 + i * 0.16, 4.4 + i * 0.16));
    el.style.opacity = x; el.style.transform = `translateY(${(1 - x) * 14 * (i + 1)}px)`;
  });

  ctx.setTransform(scale, 0, 0, scale, 0, 0);
  ctx.clearRect(0, 0, W, H);
  if (!on) return;
  ctx.globalCompositeOperation = 'lighter';

  // the arcs: each a piece of a spiral, turning with the whirl, bright at its outer end
  const spin = (t - 1.5) * 1.5;
  ctx.lineCap = 'round';
  for (const arc of arcs) {
    const alpha = between(t, arc.born, arc.born + 0.5) * (1 - between(t, arc.gone - 0.6, arc.gone)) * GLOW;
    if (alpha <= 0) continue;
    const pulled = mix(1.25, 1, easeOut(between(t, arc.born, arc.born + 0.9))) * mix(1, 0.72, between(t, 3.4, 4.5));
    ctx.shadowColor = rgba(ACCENT, 0.9); ctx.shadowBlur = 14;
    const steps = 40;
    for (let i = 0; i < steps; i++) {
      const a = i / steps, b = (i + 1) / steps;
      const point = k => {
        const r = mix(arc.from, arc.to, k) * pulled, angle = arc.angle + spin - arc.wind * k;
        return [centre.x + Math.cos(angle) * r, centre.y + Math.sin(angle) * r * 0.9];
      };
      const [x0, y0] = point(a), [x1, y1] = point(b);
      ctx.strokeStyle = rgba(ARC, alpha * (0.1 + 0.9 * Math.sin(Math.PI * Math.pow(b, 0.7))));
      ctx.lineWidth = arc.width;
      ctx.beginPath(); ctx.moveTo(x0, y0); ctx.lineTo(x1, y1); ctx.stroke();
    }
  }
  ctx.shadowBlur = 0;

  // the squares: from their place on the card, onto their orbit, and out
  const born = between(t, 0.7, 0.95), dim = between(t, 0.95, 1.7);
  for (const s of squares) {
    const alpha = born * (1 - between(t, 3.3 + s.gone, 3.9 + s.gone));
    if (alpha <= 0) continue;
    const loose = easeOut(between(t, 0.9, 1.7));
    const caught = inOut(between(t, 1.35 + s.leave, 2.25 + s.leave));
    const angle = s.angle + (t - 1.5) * s.turn;
    const r = s.radius * mix(1.5, 1, caught) * mix(1, 0.8, between(t, 2.4, 4.0));
    const x = mix(s.start.x + s.drift.x * loose, centre.x + Math.cos(angle) * r, caught);
    const y = mix(s.start.y + s.drift.y * loose, centre.y + Math.sin(angle) * r * 0.9, caught);
    const colour = s.kind === 'icon' ? ICON : s.kind === 'word' ? BRIGHT : DUST;
    const strength = (s.kind === 'card' ? mix(0.8, 0.5, dim) : mix(1, 0.7, dim)) * (0.75 + 0.25 * Math.sin(t * 5 + s.blink));
    ctx.fillStyle = rgba(s.kind === 'icon' && dim > 0.9 ? DUST : colour, alpha * strength * GLOW);
    ctx.fillRect(x - s.size / 2, y - s.size / 2, s.size, s.size);
  }
  ctx.globalCompositeOperation = 'source-over';
}

// ---- the page contract --------------------------------------------------------------------------
const DUR = HOLD * 2 + LENGTH / SPEED;
let raf = 0;
window.anim = {
  duration: DUR,
  loop: false,
  seek(t) { cancelAnimationFrame(raf); show(Math.min(DUR, Math.max(0, t))); },
  play(start = 0) {
    cancelAnimationFrame(raf);
    let first = null;
    const frame = now => {
      if (first === null) first = now - start * 1000;
      const t = (now - first) / 1000;
      show(Math.min(DUR, t));
      if (t < DUR) raf = requestAnimationFrame(frame);
    };
    raf = requestAnimationFrame(frame);
  },
  pause() { cancelAnimationFrame(raf); },
};
show(0);
if (qs.has('t')) show(parseFloat(qs.get('t')));
else if (!qs.has('external')) anim.play(0);
document.documentElement.dataset.ready = '1';
})();
