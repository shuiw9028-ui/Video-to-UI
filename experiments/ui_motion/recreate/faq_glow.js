/*
  "Lit up": the second question of the list opens with a line of light and a scatter of motes.

  A recreation in code of a generated clip (out/agent_model/deepseek-flash/faq). The clip was the
  design: its phases and their timing were read off its frames, and everything here is drawn by
  the page itself. Nothing of the clip is shipped.

    0.12 - 0.9 s  a green line leaves the middle of the row's left edge and runs along its top
                  and bottom edges at once, meeting at the right
    0.3 - 1.2 s   motes appear behind the head of the line, about sixty of them
    1.15 - 1.95 s the line is wiped away from the left
    1.5 - 2.0 s   the answer opens, pushing the rows below it down
    2.0 - 3.6 s   the motes drift a little and go out one by one

  Times are from the start of the effect; the page rests HOLD seconds before and after.
  window.anim = { duration, seek(t), play(from), pause() }, seek(t) a pure function of t.
  What to change: COUNT (how many motes), GLOW (how bright), SPREAD (how far they stray from the
  row), SPEED (the whole effect faster or slower). Each can also be tried from the address:
  ?count=14&glow=0.7&spread=0.3&speed=1.5
*/
(() => {
const qs = new URLSearchParams(location.search);
const knob = (name, value) => qs.has(name) ? parseFloat(qs.get(name)) : value;   // ?count=14&glow=0.7 to try a variant
const HOLD = 0.6, LENGTH = 3.9, SPEED = knob('speed', 1);
const COUNT = knob('count', 58), GLOW = knob('glow', 1), SPREAD = knob('spread', 1);
const GREEN = [61, 220, 151], PALE = [214, 255, 236];
const OPEN = 64;                                    // the answer's open height, as the page has it

const row = document.querySelectorAll('.faq .q')[1];
const answer = document.querySelectorAll('.faq .a')[1];
const chevron = row.querySelector('.chev');
const box = row.getBoundingClientRect();            // the question itself never moves
const RADIUS = parseFloat(getComputedStyle(row).borderRadius) || 12;

const W = document.documentElement.clientWidth, H = document.documentElement.clientHeight;
const scale = window.devicePixelRatio || 1;
const canvas = document.createElement('canvas');
canvas.width = W * scale; canvas.height = H * scale;
canvas.style.cssText = `position:fixed;left:0;top:0;width:${W}px;height:${H}px;pointer-events:none;z-index:50`;
document.body.appendChild(canvas);
const ctx = canvas.getContext('2d');

const clamp = x => Math.min(1, Math.max(0, x));
const between = (t, a, b) => clamp((t - a) / (b - a));
const inOut = x => x < 0.5 ? 2 * x * x : 1 - 2 * (1 - x) * (1 - x);
const rgba = (c, a) => `rgba(${c[0]},${c[1]},${c[2]},${a})`;

// a fixed scatter: the same motes every time, so that seek(t) always draws the same picture
function random(seed) {
  return () => { seed = (seed + 0x6D2B79F5) | 0; let x = Math.imul(seed ^ (seed >>> 15), 1 | seed);
    x = (x + Math.imul(x ^ (x >>> 7), 61 | x)) ^ x; return ((x ^ (x >>> 14)) >>> 0) / 4294967296; };
}
const rnd = random(7);
const motes = Array.from({ length: COUNT }, () => {
  const u = rnd();                                   // where along the row
  const stray = rnd() < 0.07 ? -(18 + rnd() * 34) : (rnd() < 0.45 ? rnd() * 72 : 0);   // a few above, many below
  return {
    x: box.left + 14 + u * (box.width - 28),
    y: box.top + 8 + rnd() * (box.height - 16) + stray * SPREAD,
    born: 0.22 + u * 0.72 + rnd() * 0.22,            // just behind the head of the line
    life: 1.5 + rnd() * 1.6,
    size: 2.6 + rnd() * rnd() * 3.4,
    fall: 3 + rnd() * 11, sway: 1 + rnd() * 3, pace: 0.6 + rnd() * 1.6, phase: rnd() * 6.28,
  };
});

// half of the row's outline: from the middle of the left edge, over the top, to the middle of the right
function half(sign) {
  const pts = [], { left: l, right: r, top, bottom, height } = box, mid = top + height / 2;
  const edge = sign < 0 ? top : bottom, R = RADIUS;
  for (let y = mid; sign * (y - (edge - sign * R)) < 0; y += sign * 2) pts.push([l, y]);
  for (let a = 0; a <= 1.0001; a += 0.125) pts.push([l + R - R * Math.cos(a * Math.PI / 2), edge - sign * R + sign * R * Math.sin(a * Math.PI / 2)]);
  for (let x = l + R; x < r - R; x += 3) pts.push([x, edge]);
  for (let a = 0; a <= 1.0001; a += 0.125) pts.push([r - R + R * Math.sin(a * Math.PI / 2), edge - sign * R + sign * R * Math.cos(a * Math.PI / 2)]);
  for (let y = edge - sign * R; sign * (y - mid) > 0; y -= sign * 2) pts.push([r, y]);
  pts.push([r, mid]);
  return pts;
}
const halves = [half(-1), half(1)];

function line(from, to) {                            // the part of the outline between two fractions of its length
  if (to <= from) return;
  for (const pts of halves) {
    const a = Math.floor(from * (pts.length - 1)), b = Math.ceil(to * (pts.length - 1));
    ctx.beginPath();
    ctx.moveTo(pts[a][0], pts[a][1]);
    for (let i = a + 1; i <= b; i++) ctx.lineTo(pts[i][0], pts[i][1]);
    ctx.lineCap = 'round'; ctx.lineJoin = 'round';
    ctx.shadowColor = rgba(GREEN, Math.min(1, GLOW)); ctx.shadowBlur = 26 * GLOW;
    ctx.strokeStyle = rgba(GREEN, Math.min(1, 0.75 * GLOW)); ctx.lineWidth = 7; ctx.stroke();
    ctx.stroke();                                    // twice: the glow builds up
    ctx.shadowBlur = 8;
    ctx.strokeStyle = rgba(PALE, 0.95); ctx.lineWidth = 3; ctx.stroke();
    ctx.shadowBlur = 0;
  }
}

function mote(m, t) {
  const age = t - m.born;
  if (age < 0 || age > m.life) return;
  const alpha = between(age, 0, 0.18) * (1 - between(age, m.life - 0.55, m.life)) * (0.78 + 0.22 * Math.sin(age * 7 * m.pace + m.phase));
  const x = m.x + Math.sin(age * m.pace + m.phase) * m.sway, y = m.y + age * m.fall;
  const halo = ctx.createRadialGradient(x, y, 0, x, y, m.size * 3.4);
  halo.addColorStop(0, rgba(GREEN, Math.min(1, 0.5 * alpha * GLOW))); halo.addColorStop(1, rgba(GREEN, 0));
  ctx.fillStyle = halo; ctx.beginPath(); ctx.arc(x, y, m.size * 3.4, 0, 6.2832); ctx.fill();
  ctx.fillStyle = rgba([255, 255, 255], alpha); ctx.beginPath(); ctx.arc(x, y, m.size, 0, 6.2832); ctx.fill();
}

const DUR = HOLD * 2 + LENGTH / SPEED;
let raf = 0;

function show(time) {
  const t = (time - HOLD) * SPEED;                   // seconds into the effect
  // the page's own part: the answer opens and the chevron turns
  const open = inOut(between(t, 1.5, 2.0));
  answer.style.height = OPEN * open + 'px';
  chevron.style.display = 'inline-block';
  chevron.style.transform = `rotate(${180 * open}deg)`;
  // the drawn part
  ctx.setTransform(scale, 0, 0, scale, 0, 0);
  ctx.clearRect(0, 0, W, H);
  if (t <= 0 || t >= LENGTH) return;
  line(between(t, 1.15, 1.95), between(t, 0.12, 0.9));
  for (const m of motes) mote(m, t);
}

window.anim = {
  duration: DUR,
  loop: false,                                       // it ends on a different picture than it starts on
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
