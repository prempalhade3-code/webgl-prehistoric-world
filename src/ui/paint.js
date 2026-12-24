// Pigment engine: everything painted in the interface (lettering, animals, tools, marks) goes through these brushes.
// Works on the main thread and in workers. Coordinates are canvas pixels unless stated otherwise.
import { rng } from '../core/util.js';
export const PIG = { ochre: '#b8622c', red: '#93381f', deep: '#6b2616', yellow: '#cf9a45', char: '#1b1511', soot: '#0e0b09', clay: '#e9dec6', bone: '#d8c9a6', umber: '#5d3b22', ash: '#8d8272', tan: '#a57a4a' };
export const mk = (w, h) => { w = Math.max(1, Math.ceil(w)); h = Math.max(1, Math.ceil(h)); if (typeof document === 'undefined') return new OffscreenCanvas(w, h); const c = document.createElement('canvas'); c.width = w; c.height = h; return c; };
export const rgba = (hex, a) => { const n = parseInt(hex.slice(1), 16); return `rgba(${n >> 16},${n >> 8 & 255},${n & 255},${a})`; };
/** Catmull-Rom through points; a third element of 1 marks a hard corner. Returns a flat [x0,y0,x1,y1,...] polyline. */
export function curve(p, closed = false, seg = 7) {
  const n = p.length, o = []; if (n < 3 && !closed) { for (const q of p) o.push(q[0], q[1]); return o; }
  const last = closed ? n : n - 1;
  for (let i = 0; i < last; i++) {
    const b = p[i], c = p[(i + 1) % n], a = b[2] ? b : (closed ? p[(i - 1 + n) % n] : p[Math.max(0, i - 1)]), d = c[2] ? c : (closed ? p[(i + 2) % n] : p[Math.min(n - 1, i + 2)]);
    for (let k = 0; k < seg; k++) { const t = k / seg, t2 = t * t, t3 = t2 * t; for (let e = 0; e < 2; e++) o.push(.5 * (2 * b[e] + (c[e] - a[e]) * t + (2 * a[e] - 5 * b[e] + 4 * c[e] - d[e]) * t2 + (3 * b[e] - a[e] - 3 * c[e] + d[e]) * t3)); }
  }
  if (!closed) o.push(p[n - 1][0], p[n - 1][1]); return o;
}
export const trace = (g, o, closed) => { g.beginPath(); g.moveTo(o[0], o[1]); for (let i = 2; i < o.length; i += 2) g.lineTo(o[i], o[i + 1]); if (closed) g.closePath(); };
const len = (o) => { let l = 0; for (let i = 2; i < o.length; i += 2) l += Math.hypot(o[i] - o[i - 2], o[i + 1] - o[i - 1]); return l; };
/** resample a polyline at an even step: Float32Array of x,y,nx,ny */
function even(o, step) {
  const L = len(o), n = Math.max(2, Math.round(L / step) + 1), r = new Float32Array(n * 4); let i = 2, acc = 0, sl = Math.hypot(o[2] - o[0], o[3] - o[1]);
  for (let k = 0; k < n; k++) { const s = L * k / (n - 1); while (acc + sl < s && i + 2 < o.length) { acc += sl; i += 2; sl = Math.hypot(o[i] - o[i - 2], o[i + 1] - o[i - 1]); } const t = sl > 1e-6 ? Math.min(1, (s - acc) / sl) : 0; r[k * 4] = o[i - 2] + (o[i] - o[i - 2]) * t; r[k * 4 + 1] = o[i - 1] + (o[i + 1] - o[i - 1]) * t; }
  for (let k = 0; k < n; k++) { const a = Math.max(0, k - 1) * 4, b = Math.min(n - 1, k + 1) * 4; const dx = r[b] - r[a], dy = r[b + 1] - r[a + 1], l = Math.hypot(dx, dy) || 1; r[k * 4 + 2] = -dy / l; r[k * 4 + 3] = dx / l; }
  r.L = L; r.n = n; return r;
}
/** One loaded-brush stroke. o: {w, color, alpha, dry 0..1, seed, taper:[start,end], load, from, to} */
export function brush(g, poly, o = {}) {
  const { w = 10, color = PIG.ochre, alpha = 1, dry = .35, seed = 1, taper = [.35, .25], wobble = .06, from = 0, to = 1 } = o, R = rng(seed + 17), step = Math.max(1.5, Math.min(5, w * .28)), e = even(poly, step), n = e.n, nb = Math.max(4, Math.min(44, Math.round(w * 1.15 + 3)));
  g.save(); g.strokeStyle = color; g.lineCap = 'round'; g.lineJoin = 'round'; const lw = w / nb * 1.9, ph = R() * 50, tl = Math.min(.45, taper[0] * w * 2 / (e.L + 1)), tr = Math.min(.45, taper[1] * w * 2.6 / (e.L + 1));
  for (let b = 0; b < nb; b++) {
    const u = (b + .5) / nb * 2 - 1, off0 = u + (R() - .5) * .16, edge = Math.abs(u), a0 = R() * 6.28, f0 = .5 + R(), s0 = R() * .06 * (1 + edge * 2) * Math.min(1, w * 5 / e.L), s1 = 1 - R() * (.05 + edge * .1 + dry * .12) * Math.min(1, w * 9 / e.L), hair = .55 + .45 * R(), soak = R(); let on = false, ca = 0;
    for (let k = 0; k < n; k++) {
      const t = k / (n - 1); if (t < from || t > to || t < s0 || t > s1) { if (on) { g.stroke(); on = false; } continue; }
      const wd = Math.min(1, .4 + .6 * Math.sqrt(tl ? t / tl : 1)) * Math.min(1, .16 + .84 * (tr ? (1 - t) / tr : 1)) * (1 + .13 * Math.sin(t * 7 + ph) + .06 * Math.sin(t * 23 + ph * 2)), off = (off0 * wd + wobble * Math.sin(t * 9 * f0 + a0)) * w * .5, x = e[k * 4] + e[k * 4 + 2] * off, y = e[k * 4 + 1] + e[k * 4 + 3] * off;
      const dr = dry * (.2 + .95 * t) + edge * .16, gap = Math.sin(k * .37 * f0 + a0 * 3) * .5 + .5 + (R() - .5) * .25; const skip = gap * .62 + soak * .5 < dr * .92, a = skip ? 0 : alpha * hair * (1 - .35 * dr);
      if (k % 6 === 0 || !on || skip) { if (on) { g.lineTo(x, y); g.stroke(); on = false; } if (skip) continue; ca = a; g.globalAlpha = Math.max(0, Math.min(1, ca)); g.lineWidth = lw * (.75 + .5 * R()); g.beginPath(); g.moveTo(x, y); on = true; } else g.lineTo(x, y);
    }
    if (on) g.stroke();
  }
  g.restore();
}
// ---- shared tiles
let _pores, _mott;
const vnoise = (s, N) => { const R = rng(s), a = new Float32Array(N * N); for (let i = 0; i < a.length; i++) a[i] = R(); return (x, y) => { const i = Math.floor(x), j = Math.floor(y); let f = x - i, h = y - j; f = f * f * (3 - 2 * f); h = h * h * (3 - 2 * h); const A = ((i % N) + N) % N, B = (A + 1) % N, C = (((j % N) + N) % N) * N, D = ((((j + 1) % N) + N) % N) * N; return (a[C + A] * (1 - f) + a[C + B] * f) * (1 - h) + (a[D + A] * (1 - f) + a[D + B] * f) * h; }; };
export { vnoise };
/** alpha tile: where rock pores leave the pigment missing */
export function pores() {
  if (_pores) return _pores; const S = 256, c = mk(S, S), g = c.getContext('2d'), d = g.createImageData(S, S), a = vnoise(3, 64), b = vnoise(5, 128), e = vnoise(9, 16), R = rng(11);
  for (let y = 0; y < S; y++) for (let x = 0; x < S; x++) { const v = a(x / 4, y / 4) * .4 + b(x / 2, y / 2) * .35 + e(x / 16, y / 16) * .45 + (R() - .5) * .22; let m = (v - .66) * 4.2; m = m < 0 ? 0 : m > 1 ? 1 : m; d.data[(y * S + x) * 4 + 3] = m * 235; }
  g.putImageData(d, 0, 0); return _pores = c;
}
/** grey mottling tile for uneven pigment load */
export function mottle() {
  if (_mott) return _mott; const S = 256, c = mk(S, S), g = c.getContext('2d'), d = g.createImageData(S, S), a = vnoise(21, 8), b = vnoise(22, 32), e = vnoise(23, 128), R = rng(12);
  for (let y = 0; y < S; y++) for (let x = 0; x < S; x++) { const v = a(x / 32, y / 32) * .5 + b(x / 8, y / 8) * .3 + e(x / 2, y / 2) * .2 + (R() - .5) * .12, k = (y * S + x) * 4, l = v > .5 ? 255 : 0; d.data[k] = d.data[k + 1] = d.data[k + 2] = l; d.data[k + 3] = Math.min(1, Math.abs(v - .5) * 2.2) * 150; }
  g.putImageData(d, 0, 0); return _mott = c;
}
/** settle pigment into the wall: mottling inside, pores knocked out */
export function weather(g, { wear = .7, mott = .5, scale = 1, ox = 0, oy = 0 } = {}) {
  const w = g.canvas.width, h = g.canvas.height; g.save(); g.setTransform(1, 0, 0, 1, 0, 0); const fill = (tile, op, a, s) => { g.globalCompositeOperation = op; g.globalAlpha = a; const p = g.createPattern(tile, 'repeat'); p.setTransform?.(new DOMMatrix([s, 0, 0, s, ox, oy])); g.fillStyle = p; g.fillRect(0, 0, w, h); };
  if (mott) fill(mottle(), 'source-atop', mott, scale * 1.3); if (wear) fill(pores(), 'destination-out', wear, scale); g.restore();
}
/** solid shape with a breathing, uneven edge */
export function blob(g, poly, { color = PIG.ochre, alpha = 1, rough = 1.2, seed = 1 } = {}) {
  const R = rng(seed + 5); g.save(); g.fillStyle = color; for (let k = 0; k < 4; k++) { g.globalAlpha = alpha * (k ? .42 : .8); const a = R() * 9, b = R() * 9, f = .5 + R() * .8; g.beginPath(); for (let i = 0; i < poly.length; i += 2) { const s = i * .5 * f, x = poly[i] + Math.sin(s * .61 + a) * rough * (k ? 1 : .3), y = poly[i + 1] + Math.cos(s * .47 + b) * rough * (k ? 1 : .3); i ? g.lineTo(x, y) : g.moveTo(x, y); } g.closePath(); g.fill(); } g.restore();
}
/** blown pigment: gaussian spatter */
export function spray(g, x, y, r, { color = PIG.ochre, n = 200, alpha = .5, size = 1.4, seed = 1, ring = 0 } = {}) {
  const R = rng(seed + 31); g.save(); g.fillStyle = color; for (let i = 0; i < n; i++) { const a = R() * 6.2832, d = ring ? r * (ring + Math.abs(R.gauss()) * (1 - ring) * .6) : Math.abs(R.gauss()) * r * .5, s = size * (.35 + R() * R() * 1.6); g.globalAlpha = alpha * (.25 + .75 * R()); g.beginPath(); g.arc(x + Math.cos(a) * d, y + Math.sin(a) * d, s, 0, 6.2832); g.fill(); } g.restore();
}
/** The survivor's hand (fingers up), unit box about 100x120. Kept as a point list so every hand in the game is the same hand. */
export const HAND = [[33, 118], [28, 100], [22, 84], [12, 70], [3, 58], [-1, 49], [4, 44], [11, 47], [20, 57], [28, 63], [29, 52], [25, 34], [21, 17], [22, 8], [28, 6], [32, 13], [37, 32], [41, 46], [43, 46], [42, 28], [41, 10], [43, 1], [49, 0], [53, 8], [54, 28], [56, 46], [58, 46], [61, 30], [64, 12], [68, 5], [74, 7], [75, 16], [72, 34], [70, 51], [72, 53], [78, 41], [84, 29], [89, 25], [94, 29], [92, 39], [86, 53], [82, 68], [80, 84], [75, 100], [72, 118]];
export const placed = (pts, x, y, s, rot = 0, flip = 1) => { const c = Math.cos(rot), n = Math.sin(rot); return pts.map((p) => { const a = p[0] * s * flip, b = p[1] * s; return p[2] ? [x + a * c - b * n, y + a * n + b * c, 1] : [x + a * c - b * n, y + a * n + b * c]; }); };
/** negative hand: pigment blown around a hand held to the rock */
export function stencil(g, x, y, s, { color = PIG.red, n = 2600, seed = 4, rot = -.12, alpha = .55, flip = 1 } = {}) {
  const R = rng(seed), h = curve(placed(HAND.map((p) => [p[0] - 47, p[1] - 62]), x, y, s, rot, flip), true, 5), c = mk(g.canvas.width, g.canvas.height), q = c.getContext('2d'); q.fillStyle = color;
  for (let i = 0; i < n; i++) { const a = R() * 6.2832, d = (.35 + Math.abs(R.gauss()) * .3) * 95 * s, px = x + Math.cos(a) * d * .92, py = y + Math.sin(a) * d * 1.05 - 6 * s, z = s * (.5 + R() * R() * 2.2); q.globalAlpha = alpha * (.2 + .8 * R()); q.beginPath(); q.arc(px, py, z, 0, 6.2832); q.fill(); }
  for (let i = 0; i < 26; i++) { const a = R() * 6.2832, d = (30 + R() * 34) * s; const G = q.createRadialGradient(x + Math.cos(a) * d, y + Math.sin(a) * d, 0, x + Math.cos(a) * d, y + Math.sin(a) * d, 34 * s); G.addColorStop(0, rgba(color, .3)); G.addColorStop(1, rgba(color, 0)); q.globalAlpha = 1; q.fillStyle = G; q.fillRect(0, 0, c.width, c.height); }
  q.globalCompositeOperation = 'destination-out'; q.globalAlpha = 1; q.lineJoin = 'round'; trace(q, h, true); q.fill(); q.globalAlpha = .35; q.lineWidth = 3 * s; q.stroke(); weather(q, { wear: .8, mott: .35, scale: Math.max(.5, s * .6) }); g.drawImage(c, 0, 0); return h;
}
/** soft charcoal smear used behind text so it stays legible on snow and on night forest alike */
export function smear(w, h, { color = PIG.soot, alpha = .72, seed = 2, n = 5 } = {}) { const c = mk(w, h), g = c.getContext('2d'), R = rng(seed); for (let i = 0; i < n; i++) { const y = h * (.3 + .4 * (i + .5) / n), o = curve([[w * (.06 + R() * .06), y + (R() - .5) * h * .1], [w * .35, y + (R() - .5) * h * .16], [w * .65, y + (R() - .5) * h * .16], [w * (.9 + R() * .05), y + (R() - .5) * h * .1]]); brush(g, o, { w: h * .42, color, alpha: alpha * .5, dry: .5, seed: seed + i, taper: [.6, .8] }); } return c; }
export const url = (c, type = 'image/png', q) => new Promise((r) => c.toBlob ? c.toBlob((b) => r(URL.createObjectURL(b)), type, q) : c.convertToBlob({ type, quality: q }).then((b) => r(URL.createObjectURL(b))));
