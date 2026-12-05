/*
  Liquid: the list melts into a slab of thick glossy liquid, falls, pools, and rises into the next screen.

  A recreation in code of a generated clip (out/fx/liquid), and the hard kind: the clip is
  photorealistic fluid. There is no fluid simulation here. The liquid is one shape, a rounded slab
  whose edges wobble, shaded in a fragment shader as if it had a rippled surface: a height field
  gives normals, the normals give a soft reflection and sharp highlights. Where the slab is and how
  it ripples at each moment is read off the clip:

    0.0 - 0.9 s   the list wobbles and smears sideways (the real elements, through an SVG filter)
    0.5 - 1.0 s   the liquid takes its place: black, glossy, with wavy ridges where the rows were;
                  the blue icons become blue drops at its left end
    0.9 - 1.8 s   the slab sags and falls to the bottom of the screen, its edge heaving
    1.8 - 2.7 s   it lies there as a low pool and its surface calms to small dimples
    3.0 - 3.9 s   it rises to where the cards of the next screen will be and thins;
                  the headline appears above it
    3.9 - 4.5 s   it shrinks to a strand along the top of the cards and is gone; the cards are there

  Times are from the start of the effect; the page rests HOLD seconds before and after.
  window.anim = { duration, loop, seek(t), play(from), pause() }, seek(t) a pure function of t.
  Knobs, also from the address (?gloss=0.5&ripple=0.4&speed=1.5):
    GLOSS   how strong the reflections and highlights are (0 is matte black)
    RIPPLE  how much the edge heaves and the surface ripples
    SPEED   the whole effect faster or slower
*/
(() => {
const qs = new URLSearchParams(location.search);
const knob = (name, value) => qs.has(name) ? parseFloat(qs.get(name)) : value;
const HOLD = 0.6, LENGTH = 4.6, SPEED = knob('speed', 1);
const GLOSS = knob('gloss', 1), RIPPLE = knob('ripple', 1);

// ---- the page: this screen's list and title, the next screen's headline, text and cards ----------
const title = document.querySelector('#main h2'), list = document.querySelector('#main .list');
const next = document.getElementById('next');
const headline = next.querySelector('h1'), lead = next.querySelector('.lead'), cards = [...next.querySelectorAll('.card')];
for (const el of [headline, lead, ...cards]) el.style.transform = 'none';      // measure them where they will rest
const W = document.documentElement.clientWidth, H = document.documentElement.clientHeight;
const from = list.getBoundingClientRect();
const first = cards[0].getBoundingClientRect(), last = cards[cards.length - 1].getBoundingClientRect();
const to = { left: first.left, right: last.right, top: first.top, bottom: first.bottom };
const floor = H - 32;

// ---- helpers ------------------------------------------------------------------------------------
const clamp = x => Math.min(1, Math.max(0, x));
const between = (t, a, b) => clamp((t - a) / (b - a));
const inOut = x => x < 0.5 ? 2 * x * x : 1 - 2 * (1 - x) * (1 - x);
// a value that passes smoothly through [time, value] points
function track(points) {
  return t => {
    if (t <= points[0][0]) return points[0][1];
    for (let i = 1; i < points.length; i++) {
      if (t > points[i][0]) continue;
      const [t0, v0] = points[i - 1], [t1, v1] = points[i];
      const before = points[Math.max(0, i - 2)], after = points[Math.min(points.length - 1, i + 1)];
      const m0 = (v1 - before[1]) / (t1 - before[0] || 1), m1 = (after[1] - v0) / (after[0] - t0 || 1);
      const x = (t - t0) / (t1 - t0), d = t1 - t0, x2 = x * x, x3 = x2 * x;
      return (2 * x3 - 3 * x2 + 1) * v0 + (x3 - 2 * x2 + x) * d * m0 + (-2 * x3 + 3 * x2) * v1 + (x3 - x2) * d * m1;
    }
    return points[points.length - 1][1];
  };
}

// ---- where the slab is, read off the clip and tied to the page's own boxes ----------------------
const top = track([[0, from.top], [0.6, from.top + 20], [0.9, from.top + 50], [1.2, from.top + 120], [1.5, floor - 320],
  [1.8, floor - 244], [2.1, floor - 214], [2.4, floor - 205], [2.7, floor - 205], [3.0, floor - 244],
  [3.3, to.top + 25], [3.6, to.top - 12], [3.9, to.top - 30], [4.2, to.top - 34], [4.5, to.top - 30]]);
const bottom = track([[0, from.bottom], [0.6, from.bottom + 12], [0.9, from.bottom + 90], [1.2, from.bottom + 150], [1.5, floor],
  [2.7, floor], [3.0, floor - 30], [3.3, to.bottom + 90], [3.6, to.bottom + 45], [3.9, to.top + 100],
  [4.2, to.top + 8], [4.5, to.top - 26]]);
const left = track([[0, from.left], [3.9, from.left], [4.2, from.left + from.width * 0.3], [4.5, from.left + from.width * 0.7]]);
const heave = track([[0, 0], [0.6, 3], [0.9, 10], [1.2, 16], [1.5, 18], [1.8, 14], [2.1, 8], [2.4, 3], [2.7, 3],
  [3.0, 6], [3.3, 12], [3.6, 16], [3.9, 13], [4.2, 5], [4.5, 2]]);
const ridged = track([[0, 1], [1.1, 1], [1.5, 0.45], [1.8, 0], [2.7, 0], [3.0, 0.35], [3.3, 0.1], [4.5, 0]]);
const calm = track([[0, 0], [1.9, 0], [2.3, 1], [2.7, 1], [3.0, 0.25], [3.3, 0], [4.5, 0]]);
const ridges = track([[0, 5], [1.2, 6], [1.8, 5], [2.7, 3], [3.0, 3], [3.9, 2], [4.5, 1]]);

// ---- the list melting: the real elements, pushed about by a noise field --------------------------
const NS = 'http://www.w3.org/2000/svg';
const svg = document.createElementNS(NS, 'svg');
svg.setAttribute('width', 0); svg.setAttribute('height', 0); svg.style.position = 'absolute';
svg.innerHTML = `<filter id="melt" x="-10%" y="-30%" width="120%" height="170%">
  <feTurbulence type="fractalNoise" baseFrequency="0.004 0.035" numOctaves="2" seed="4" result="noise"/>
  <feDisplacementMap in="SourceGraphic" in2="noise" scale="0" xChannelSelector="R" yChannelSelector="G" result="moved"/>
  <feGaussianBlur in="moved" stdDeviation="0 0"/></filter>`;
document.body.appendChild(svg);
const push = svg.querySelector('feDisplacementMap'), smear = svg.querySelector('feGaussianBlur');

// ---- the liquid: one shape, shaded as a rippled glossy surface ----------------------------------
const scale = window.devicePixelRatio || 1;
const canvas = document.createElement('canvas');
canvas.width = W * scale; canvas.height = H * scale;
canvas.style.cssText = `position:fixed;left:0;top:0;width:${W}px;height:${H}px;pointer-events:none;z-index:50;filter:blur(0.7px)`;      // a little softness: a thick liquid has no hard glints
document.body.appendChild(canvas);
const gl = canvas.getContext('webgl', { premultipliedAlpha: true, preserveDrawingBuffer: true, antialias: false });

const FRAGMENT = `
precision highp float;
uniform vec2 uSize; uniform float uScale, uT, uTop, uBottom, uLeft, uRight, uHeave, uRidged, uRidges, uCalm, uAlpha, uDrops, uGloss;

float hash(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
float noise(vec2 p) {
  vec2 i = floor(p), f = fract(p); f = f * f * f * (f * (f * 6.0 - 15.0) + 10.0);      // smooth enough to light
  return mix(mix(hash(i), hash(i + vec2(1.0, 0.0)), f.x), mix(hash(i + vec2(0.0, 1.0)), hash(i + vec2(1.0, 1.0)), f.x), f.y);
}
float fbm(vec2 p) { float a = 0.5, s = 0.0; for (int i = 0; i < 3; i++) { s += a * noise(p); p = p * 2.03 + vec2(17.0, 9.0); a *= 0.5; } return s / 0.875; }

// distance to the edge of the slab, negative inside: a rounded box whose outline heaves
float edge(vec2 p) {
  vec2 c = vec2((uLeft + uRight) * 0.5, (uTop + uBottom) * 0.5), b = vec2((uRight - uLeft) * 0.5, (uBottom - uTop) * 0.5);
  float r = min(22.0, b.y);
  vec2 q = abs(p - c) - b + r;
  float box = length(max(q, 0.0)) + min(max(q.x, q.y), 0.0) - r;
  float wave = sin(p.x * 0.021 + uT * 2.3) * 0.55 + sin(p.x * 0.047 - uT * 3.1 + 1.7) * 0.3
             + (fbm(vec2(p.x * 0.012, uT * 0.6 + p.y * 0.004)) - 0.5) * 1.2;
  return box + uHeave * wave;
}
// the surface: ridges across it where the rows were, dimples when it lies still, rounded off at the rim
float height(vec2 p) {
  float v = (p.y - uTop) / max(uBottom - uTop, 1.0);
  // the ridges meander: each wanders up and down along its length, more as the slab loses its order
  float warp = sin(p.x * 0.013 + uT * 1.6) * 1.1 + sin(p.x * 0.031 - uT * 2.2 + v * 4.0) * 0.5
             + (fbm(p * 0.007 + vec2(0.0, uT * 0.3)) - 0.5) * 5.0 * (1.15 - uRidged);
  // three surfaces, one after another: ridges in rows, then tangled tubes as it falls and rises,
  // then small dimples while it lies still. A tube is round on top and sharp in the valleys.
  float rows = pow(abs(sin(3.1416 * uRidges * v + warp * 0.5)), 0.8);
  float field = fbm(p * vec2(0.0055, 0.0085) + vec2(uT * 0.12, -uT * 0.2));
  float tubes = pow(abs(sin(14.0 * field + p.y * 0.012)), 0.8);
  float dimples = 1.9 * noise(p * 0.021 + vec2(uT * 0.25, -uT * 0.12)) + 0.7 * noise(p * 0.043 - vec2(uT * 0.2, 0.0));
  return mix(mix(tubes, dimples, uCalm), rows, uRidged) * 1.5 - smoothstep(-30.0, 0.0, edge(p)) * 2.0;
}
void main() {
  vec2 p = vec2(gl_FragCoord.x, uSize.y - gl_FragCoord.y) / uScale;
  float d = edge(p);
  float a = smoothstep(1.0, -1.0, d) * uAlpha;
  if (a <= 0.002) { gl_FragColor = vec4(0.0); return; }
  float h = height(p), e = 2.0;
  vec3 n = normalize(vec3((h - height(p + vec2(e, 0.0))) * 4.5 / e, (h - height(p + vec2(0.0, e))) * 4.5 / e, 1.0));
  vec3 light = normalize(vec3(-0.25, -0.75, 0.6)), eye = vec3(0.0, 0.0, 1.0);
  float glint = pow(max(dot(n, normalize(light + eye)), 0.0), 60.0);
  float up = -n.y;                                          // slopes that face the light from above
  // a thick liquid is mostly black: it shows the light only as a narrow soft streak along each crest
  float sky = smoothstep(0.10, 0.42, up) * (1.0 - smoothstep(0.46, 0.85, up));
  float under = smoothstep(0.35, 0.6, n.y) * (1.0 - smoothstep(0.7, 0.9, n.y));      // a dim second light from below
  vec3 colour = vec3(0.016, 0.020, 0.028)
              + uGloss * (sky * vec3(0.40, 0.43, 0.48) + under * vec3(0.08, 0.10, 0.13) + glint * 0.45
                          + pow(1.0 - n.z, 3.0) * vec3(0.08, 0.10, 0.13))
              + smoothstep(-3.5, -0.8, d) * 0.16;
  // the blue icons, now drops at the left end
  float size = clamp((uBottom - uTop) / 11.0, 5.0, 14.0);
  for (int i = 0; i < 5; i++) {
    vec2 c = vec2(uLeft + 34.0, uTop + (float(i) + 0.5) / 5.0 * (uBottom - uTop));
    float drop = smoothstep(size, size - 3.0, length(p - c) + (fbm(p * 0.05 + uT) - 0.5) * 7.0) * uDrops;
    colour = mix(colour, vec3(0.16, 0.38, 1.0) * (0.55 + uGloss * sky * 0.9) + uGloss * glint, drop);
  }
  gl_FragColor = vec4(colour * a, a);
}`;

let uniform = null;
if (gl) {
  const program = gl.createProgram();
  for (const [kind, source] of [[gl.VERTEX_SHADER, 'attribute vec2 p; void main() { gl_Position = vec4(p, 0.0, 1.0); }'], [gl.FRAGMENT_SHADER, FRAGMENT]]) {
    const shader = gl.createShader(kind);
    gl.shaderSource(shader, source); gl.compileShader(shader);
    if (!gl.getShaderParameter(shader, gl.COMPILE_STATUS)) console.error(gl.getShaderInfoLog(shader));
    gl.attachShader(program, shader);
  }
  gl.linkProgram(program); gl.useProgram(program);
  gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer());
  gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW);      // one triangle over the screen
  gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0);
  gl.viewport(0, 0, canvas.width, canvas.height);
  uniform = name => gl.getUniformLocation(program, name);
  gl.uniform2f(uniform('uSize'), canvas.width, canvas.height);
  gl.uniform1f(uniform('uScale'), scale);
}

// ---- one frame ----------------------------------------------------------------------------------
function show(time) {
  const t = (time - HOLD) * SPEED;
  const on = t > 0 && t < LENGTH;
  const y0 = top(t), y1 = bottom(t);

  // this screen: the list smears and sinks with the liquid, then is gone; the title rides it and fades
  const melt = inOut(between(t, 0.05, 0.9));
  push.setAttribute('scale', (46 * melt * RIPPLE).toFixed(2));
  smear.setAttribute('stdDeviation', `${(5 * melt).toFixed(2)} 0`);
  list.style.filter = on && melt > 0 ? 'url(#melt)' : 'none';
  list.style.transformOrigin = '50% 0';
  list.style.transform = `translateY(${on ? y0 - from.top : 0}px) scaleY(${on ? 1 + 0.12 * melt : 1})`;
  list.style.opacity = 1 - between(t, 0.7, 1.05);
  title.style.transform = `translateY(${on ? (y0 - from.top) * 0.9 : 0}px) rotate(${on ? 5 * between(t, 0.6, 1.4) : 0}deg)`;
  title.style.transformOrigin = '0 50%';
  title.style.opacity = 1 - between(t, 1.1, 1.6);

  // the next screen: headline, then the line under it, then the cards as the liquid leaves them
  const rise = (el, a, b) => { const x = inOut(between(t, a, b)); el.style.opacity = x; el.style.transform = `translateY(${(1 - x) * 16}px)`; };
  rise(headline, 3.05, 3.7); rise(lead, 3.5, 4.0);
  for (const card of cards) { card.style.opacity = inOut(between(t, 3.75, 4.3)); card.style.transform = 'none'; }

  if (!gl) return;
  gl.clearColor(0, 0, 0, 0); gl.clear(gl.COLOR_BUFFER_BIT);
  if (!on) return;
  const set = (name, value) => gl.uniform1f(uniform(name), value);
  set('uT', t); set('uTop', y0); set('uBottom', Math.max(y1, y0 + 2)); set('uLeft', left(t)); set('uRight', from.right);
  set('uHeave', heave(t) * RIPPLE); set('uRidged', clamp(ridged(t))); set('uRidges', ridges(t)); set('uCalm', clamp(calm(t)));
  set('uAlpha', between(t, 0.6, 1.0) * (1 - between(t, 4.25, 4.5)));
  set('uDrops', 1 - between(t, 3.2, 3.9)); set('uGloss', GLOSS);
  gl.drawArrays(gl.TRIANGLES, 0, 3);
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
    let begun = null;
    const frame = now => {
      if (begun === null) begun = now - start * 1000;
      const t = (now - begun) / 1000;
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
