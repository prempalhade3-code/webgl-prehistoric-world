// Coarse navigation + habitat grid (512^2 cells of 16 m) built once from the raw world rasters.
// Gives every other ecosystem module: passability per body class, connected regions, fresh-water distance, shoreline points and
// a time-sliced A*. Fine obstacle avoidance (trunks, rocks, other animals) is done in steer.js.
import { clamp } from '../core/util.js';
export const NG = 512, CELL = 16, HALF = 4096, NCELL = NG * NG;
export const L = 0, S = 1;   // body classes: large (hip > 1.6 m) and small/agile
const D8 = [[1, 0, 1], [-1, 0, 1], [0, 1, 1], [0, -1, 1], [1, 1, 1.4142], [1, -1, 1.4142], [-1, 1, 1.4142], [-1, -1, 1.4142]];
export class Nav {
  constructor(world) { this.world = world; this.jobs = []; this.shoreCache = new Map(); this.stats = { paths: 0, failed: 0, expansions: 0 }; }
  build() {
    const w = this.world, H = w.H, W = w.W, A = w.A, B = w.B, n = NCELL, u8 = () => new Uint8Array(n);
    const sl = this.sl = u8(), dep = this.dep = u8(), wf = this.wf = u8(), fresh = this.fresh = u8(), h = this.h = new Float32Array(n);
    const M = this.M = { forest: u8(), moisture: u8(), rock: u8(), sand: u8(), volcanic: u8(), swamp: u8(), grass: u8(), snow: u8() }, ma = [M.forest, M.moisture, M.rock, M.sand], mb = [M.volcanic, M.swamp, M.grass, M.snow];
    for (let j = 0; j < NG; j++) for (let i = 0; i < NG; i++) {
      const k = j * NG + i; let s = 0, hs = 0;
      for (let b = 1; b < 8; b += 2) for (let a = 1; a < 8; a += 2) { const y = Math.min(j * 8 + b, 4093), x = Math.min(i * 8 + a, 4093), q = y * 4096 + x, h0 = H[q], dx = H[q + 2] - h0, dz = H[q + 8192] - h0; hs += h0; s += Math.sqrt(dx * dx + dz * dz); }
      h[k] = hs / 16 * w.hs + w.ho; sl[k] = Math.min(255, s / 16 * w.hs / 4 * 100);
      let wet = 0, dd = 0, lv = 0; for (let b = 0; b < 4; b++) for (let a = 0; a < 4; a++) { const r = W[(j * 4 + b) * 2048 + i * 4 + a]; if (!r) continue; const l = (r - 1) * w.ws + w.wo, g = H[(j * 8 + b * 2 + 1) * 4096 + i * 8 + a * 2 + 1] * w.hs + w.ho; if (l - g > .05) { wet++; dd += l - g; lv = l; } }
      wf[k] = wet; dep[k] = wet ? Math.min(255, dd / wet * 10) : 0; fresh[k] = wet && lv > .6 ? 1 : 0;
      const m0 = (j * 2 * 1024 + i * 2) * 4, m1 = m0 + 4096; for (let c = 0; c < 4; c++) { ma[c][k] = (A[m0 + c] + A[m0 + 4 + c] + A[m1 + c] + A[m1 + 4 + c]) >> 2; mb[c][k] = (B[m0 + c] + B[m0 + 4 + c] + B[m1 + c] + B[m1 + 4 + c]) >> 2; }
    }
    // traversal cost x10 per class, 0 = blocked
    const cL = u8(), cS = u8(); this.cost = [cL, cS];
    for (let k = 0; k < n; k++) {
      const i = k % NG, j = (k / NG) | 0, edge = i < 6 || j < 6 || i > NG - 7 || j > NG - 7, s = sl[k], f = M.forest[k] / 255, v = M.volcanic[k] / 255, high = h[k] > 820 ? 12 : 0; if (edge) continue;
      const river = wf[k] >= 7, d = dep[k], deep = river && (d > 27 || (!fresh[k] && d > 10)), wc = river ? 26 + d * 1.2 : wf[k] ? 4 : 0;
      if (s <= 60 && !deep) cL[k] = Math.min(250, 10 + s * .28 + f * 4 + v * 10 + wc + high);
      if (s <= 84 && !deep) cS[k] = Math.min(250, 10 + s * .16 + f + v * 9 + wc * 1.2 + high);
    }
    this.comp = [this._label(cL), this._label(cS)]; this._water(); return this;
  }
  _label(c) {
    const id = new Uint16Array(NCELL), size = [0], st = new Int32Array(NCELL); let n = 0;
    for (let k = 0; k < NCELL; k++) { if (!c[k] || id[k]) continue; n++; let q = 0, a = 0; st[q++] = k; id[k] = n; while (a < q) { const p = st[a++], x = p % NG, y = (p / NG) | 0; for (let e = 0; e < 4; e++) { const X = x + D8[e][0], Y = y + D8[e][1]; if (X < 0 || Y < 0 || X >= NG || Y >= NG) continue; const m = Y * NG + X; if (c[m] && !id[m]) { id[m] = n; st[q++] = m; } } } size.push(q); if (n > 65000) break; }
    return { id, size };
  }
  _water() {   // distance (m) to the nearest reachable fresh shoreline cell + which cell
    const d = this.dw = new Float32Array(NCELL).fill(1e9), s = this.ws = new Int32Array(NCELL).fill(-1); this.shore = u32();
    function u32() { return []; }
    for (let j = 1; j < NG - 1; j++) for (let i = 1; i < NG - 1; i++) { const k = j * NG + i; if (this.wf[k] >= 7 || this.sl[k] > 42 || !this.cost[S][k]) continue; let ok = false; for (const [a, b] of D8) { const m = (j + b) * NG + i + a; if (this.fresh[m] && this.wf[m] >= 4 && this.dep[m] >= 2) { ok = true; break; } } if (this.wf[k] >= 2 && this.fresh[k] && this.dep[k] >= 2) ok = true; if (ok) { d[k] = 0; s[k] = k; this.shore.push(k); } }
    const rel = (k, m, c) => { const v = d[m] + c * CELL; if (v < d[k]) { d[k] = v; s[k] = s[m]; } };
    for (let j = 1; j < NG - 1; j++) for (let i = 1; i < NG - 1; i++) { const k = j * NG + i; rel(k, k - 1, 1); rel(k, k - NG, 1); rel(k, k - NG - 1, 1.4142); rel(k, k - NG + 1, 1.4142); }
    for (let j = NG - 2; j > 0; j--) for (let i = NG - 2; i > 0; i--) { const k = j * NG + i; rel(k, k + 1, 1); rel(k, k + NG, 1); rel(k, k + NG + 1, 1.4142); rel(k, k + NG - 1, 1.4142); }
  }
  ci(x) { return clamp(((x + HALF) / CELL) | 0, 0, NG - 1); }
  cell(x, z) { return this.ci(z) * NG + this.ci(x); }
  cx(k) { return (k % NG + .5) * CELL - HALF; } cz(k) { return (((k / NG) | 0) + .5) * CELL - HALF; }
  pass(cls, x, z) { return this.cost[cls][this.cell(x, z)] > 0; }
  same(cls, a, b) { const c = this.comp[cls].id; return c[a] && c[a] === c[b]; }
  /** nearest passable cell belonging to a region of at least `min` cells (or to region `comp`), spiral search. -1 if none */
  nearest(cls, x, z, r = 12, min = 900, comp = 0) {
    const i0 = this.ci(x), j0 = this.ci(z), C = this.comp[cls]; const ok = (i, j) => { if (i < 0 || j < 0 || i >= NG || j >= NG) return false; const id = C.id[j * NG + i]; return id && (comp ? id === comp : C.size[id] >= min); };
    if (ok(i0, j0)) return j0 * NG + i0; for (let q = 1; q <= r; q++) { let best = -1, bd = 1e9; for (let a = -q; a <= q; a++) for (const [i, j] of [[i0 + a, j0 - q], [i0 + a, j0 + q], [i0 - q, j0 + a], [i0 + q, j0 + a]]) if (ok(i, j)) { const e = (i - i0) ** 2 + (j - j0) ** 2; if (e < bd) { bd = e; best = j * NG + i; } } if (best >= 0) return best; } return -1;
  }
  /** how far (m) an animal can run from (x,z) along heading before the ground is impassable; also stops at deep water */
  runway(cls, x, z, hd, max = 160) { const c = this.cost[cls], s = Math.sin(hd), k = Math.cos(hd); let r = 0, soft = 0; for (let t = 12; t <= max; t += 12) { const v = c[this.cell(x + s * t, z + k * t)]; if (!v) return r; r = t; if (v > 34) soft += 12; } return r - soft * .5; }
  /** exact shoreline point for a shore cell: {x,z,nx,nz,level} with n pointing into the water. cached */
  shoreAt(k) {
    let s = this.shoreCache.get(k); if (s !== undefined) return s; s = null; const x = this.cx(k), z = this.cz(k), w = this.world; let best = 1e9, bx = 0, bz = 0, by = 0;
    const wet = (a, b) => { const l = w.waterLevelAt(a, b); return l > .5 && l - w.heightAt(a, b) > .12; };
    const ox = [0, -5, 5, 0, 0], oz = [0, 0, 0, -5, 5];
    for (let o = 0; o < 5; o++) { const X = x + ox[o], Z = z + oz[o]; if (wet(X, Z)) continue; for (let a = 0; a < 16; a++) { const s1 = Math.sin(a * .3927), c1 = Math.cos(a * .3927); for (let t = 2; t < Math.min(26, best); t += 2) if (wet(X + s1 * t, Z + c1 * t)) { let lo = t - 2, hi = t; for (let i = 0; i < 5; i++) { const m = (lo + hi) / 2; if (wet(X + s1 * m, Z + c1 * m)) hi = m; else lo = m; } if (hi < best) { best = hi; bx = X + s1 * hi; bz = Z + c1 * hi; by = a; } break; } } if (best < 1e8) break; }
    if (best < 1e8) { let nx = 0, nz = 0; for (let a = 0; a < 16; a++) { const s1 = Math.sin(a * .3927), c1 = Math.cos(a * .3927); if (wet(bx + s1 * 3, bz + c1 * 3)) { nx += s1; nz += c1; } } const l = Math.hypot(nx, nz); if (l > .5) { nx /= l; nz /= l; } else { nx = Math.sin(by * .3927); nz = Math.cos(by * .3927); } s = { x: bx, z: bz, nx, nz, level: w.waterLevelAt(bx + nx, bz + nz), k }; }
    this.shoreCache.set(k, s); return s;
  }
  // ---- A* (time sliced; one search runs at a time) ----
  _alloc() { this.gs = new Float32Array(NCELL); this.stamp = new Uint32Array(NCELL); this.closed = new Uint32Array(NCELL); this.from = new Int32Array(NCELL); this.hn = new Int32Array(90000); this.hf = new Float32Array(90000); this.gen = 0; }
  /** cb(path|null) path = flat [x,z,x,z,...] */
  request(cls, x0, z0, x1, z1, cb) { this.jobs.push({ cls, x0, z0, x1, z1, cb, state: 0 }); }
  run(budget) { while (budget > 0 && this.jobs.length) { const j = this.jobs[0]; budget = this._step(j, budget); if (j.done) { this.jobs.shift(); this.stats.paths++; if (!j.path) this.stats.failed++; j.cb(j.path); } } }
  solve(cls, x0, z0, x1, z1) { let out = null; const j = { cls, x0, z0, x1, z1, state: 0 }; while (!j.done) this._step(j, 4000); out = j.path; return out; }
  _push(k, f) { const N = this.hn, F = this.hf; let i = this.n++; while (i > 0) { const p = (i - 1) >> 1; if (F[p] <= f) break; N[i] = N[p]; F[i] = F[p]; i = p; } N[i] = k; F[i] = f; }
  _pop() { const N = this.hn, F = this.hf, r = N[0], k = N[--this.n], f = F[this.n]; let i = 0; for (; ;) { let c = 2 * i + 1; if (c >= this.n) break; if (c + 1 < this.n && F[c + 1] < F[c]) c++; if (F[c] >= f) break; N[i] = N[c]; F[i] = F[c]; i = c; } N[i] = k; F[i] = f; return r; }
  _step(j, budget) {
    if (!this.gs) this._alloc(); const C = this.cost[j.cls], G = this.gs, st = this.stamp;
    if (!j.state) { j.a = this.nearest(j.cls, j.x0, j.z0, 6, 1); j.b = j.a < 0 ? -1 : this.nearest(j.cls, j.x1, j.z1, 10, 1, this.comp[j.cls].id[j.a]); if (j.a < 0 || j.b < 0) { j.done = true; j.path = null; return budget - 20; } j.state = 1; this.gen++; this.n = 0; G[j.a] = 0; st[j.a] = this.gen; this.from[j.a] = -1; j.best = j.a; j.bh = 1e9; j.exp = 0; this._push(j.a, 0); }
    const g = this.gen, bx = j.b % NG, by = (j.b / NG) | 0;
    while (budget-- > 0) {
      if (!this.n || j.exp > 26000 || this.n > 89000) { j.done = true; break; } const k = this._pop(); if (this.closed[k] === g) continue; this.closed[k] = g; j.exp++; this.stats.expansions++; if (k === j.b) { j.best = k; j.done = true; break; }
      const x = k % NG, y = (k / NG) | 0; for (let e = 0; e < 8; e++) { const X = x + D8[e][0], Y = y + D8[e][1]; if (X < 0 || Y < 0 || X >= NG || Y >= NG) continue; const m = Y * NG + X, c = C[m]; if (!c || this.closed[m] === g) continue; if (e > 3 && (!C[y * NG + X] || !C[Y * NG + x])) continue; const v = G[k] + D8[e][2] * (c + C[k]) * .05; if (st[m] === g && G[m] <= v) continue; st[m] = g; G[m] = v; this.from[m] = k; const dx = Math.abs(X - bx), dy = Math.abs(Y - by), hh = Math.max(dx, dy) + .4142 * Math.min(dx, dy); if (hh < j.bh) { j.bh = hh; j.best = m; } this._push(m, v + hh * 1.25); }
    }
    if (j.done) { const c = []; for (let k = j.best; k >= 0; k = this.from[k]) c.push(k); c.reverse(); j.reached = j.best === j.b; j.path = this._smooth(j.cls, c, j); } return budget;
  }
  _clear(cls, a, b) { const C = this.cost[cls]; let x0 = a % NG, y0 = (a / NG) | 0; const x1 = b % NG, y1 = (b / NG) | 0, n = Math.max(Math.abs(x1 - x0), Math.abs(y1 - y0)), lim = Math.max(C[a], C[b]) + 5; for (let i = 1; i < n * 2; i++) { const t = i / (n * 2), v = C[Math.round(y0 + (y1 - y0) * t) * NG + Math.round(x0 + (x1 - x0) * t)]; if (!v || v > lim) return false; } return true; }
  _smooth(cls, c, j) { const p = []; let i = 0; while (i < c.length - 1) { let n = Math.min(c.length - 1, i + 9); while (n > i + 1 && !this._clear(cls, c[i], c[n])) n--; i = n; p.push(this.cx(c[i]), this.cz(c[i])); } if (j.reached && p.length && this.pass(cls, j.x1, j.z1)) { p[p.length - 2] = j.x1; p[p.length - 1] = j.z1; } if (!p.length) p.push(j.x1, j.z1); return p; }
}
/** n drinking places along a shoreline, starting at shore cell k and walking both ways. [{x,z,nx,nz,level}] */
Nav.prototype.shoreLine = function (k, n, gap) {
  const s = this.shoreAt(k); if (!s) return []; const out = [s], w = this.world; const wet = (a, b) => { const l = w.waterLevelAt(a, b); return l > .5 && l - w.heightAt(a, b) > .12; };
  for (const dir of [1, -1]) { let p = s; for (let i = 0; i < (dir > 0 ? n >> 1 : n - out.length); i++) { const tx = -p.nz * dir, tz = p.nx * dir, x = p.x + tx * gap, z = p.z + tz * gap; let e = null, was = wet(x - p.nx * 8, z - p.nz * 8); if (was) break; for (let t = -6; t <= 9; t += 1.5) if (wet(x + p.nx * t, z + p.nz * t)) { e = t - .7; break; } if (e === null) break; const X = x + p.nx * e, Z = z + p.nz * e; if (w.slopeAt(X - p.nx * 2, Z - p.nz * 2) > .6) break; let nx = (Z - p.z) * dir, nz = -(X - p.x) * dir; const l = Math.hypot(nx, nz) || 1; nx = nx / l * .6 + p.nx * .4; nz = nz / l * .6 + p.nz * .4; const q = Math.hypot(nx, nz) || 1; p = { x: X, z: Z, nx: nx / q, nz: nz / q, level: s.level, k: this.cell(X, Z) }; out.push(p); } }
  return out;
};
