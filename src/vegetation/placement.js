// Deterministic ecological placement. PURE: no imports, no three, no DOM, no state but caches. The same cell coordinates always give the same plants,
// so treesNear() works anywhere on the map and the module can run in a Worker (new Placement(fieldArrays, speciesTable, exclusions)).
// Layers: 'giant' cells (30 m) decide emergents, fallen giants and their light gaps; 'tree' cells (7.2 m) the canopy; 'mid' (3.4 m) understory, shrubs, logs,
// lianas; 'small' (1.5 m) ferns, herbs, aquatics. Each layer is a jittered grid thinned by rank (parallel Poisson-disc), then by an ecological acceptance.
const HALF = 4096, N = 4096, WN = 2048, MN = 1024;
const mir = (i, n) => { i = ((i % (2 * n)) + 2 * n) % (2 * n); return i >= n ? 2 * n - 1 - i : i; };
export const hash3 = (x, y, s) => { let h = (Math.imul(x | 0, 374761393) + Math.imul(y | 0, 668265263) + Math.imul(s | 0, 1440662683)) | 0; h = Math.imul(h ^ (h >>> 13), 1274126177); h = Math.imul(h ^ (h >>> 16), 1540483477); return ((h ^ (h >>> 15)) >>> 0) / 4294967296; };
const sat = (x) => x < 0 ? 0 : x > 1 ? 1 : x, ss = (a, b, x) => { const t = sat((x - a) / (b - a)); return t * t * (3 - 2 * t); }, fract = (x) => x - Math.floor(x);
/** cheap CPU value noise */
export const vnoise = (x, y, s) => { const i = Math.floor(x), j = Math.floor(y); let f = x - i, g = y - j; f = f * f * (3 - 2 * f); g = g * g * (3 - 2 * g); const a = hash3(i, j, s), b = hash3(i + 1, j, s), c = hash3(i, j + 1, s), d = hash3(i + 1, j + 1, s); return (a + (b - a) * f) * (1 - g) + (c + (d - c) * f) * g; };
// these two mirror GLSL pwHash12/pwNoise, for fields the GPU evaluates too (trails, grass density)
const h12 = (x, y) => { let a = fract(x * .1031), b = fract(y * .1031), c = a; const d = a * (b + 33.33) + b * (c + 33.33) + c * (a + 33.33); a += d; b += d; c += d; return fract((a + b) * c); };
export const gnoise = (x, y) => { const i = Math.floor(x), j = Math.floor(y); let f = x - i, g = y - j; f = f * f * (3 - 2 * f); g = g * g * (3 - 2 * g); const a = h12(i, j), b = h12(i + 1, j), c = h12(i, j + 1), d = h12(i + 1, j + 1); return (a + (b - a) * f) * (1 - g) + (c + (d - c) * f) * g; };
/** GLSL twin of trailAt / glade: vegTrail(xz) = distance to the nearest game trail in m (clamped 0..20) */
export const GLSL_PLACEMENT = /* glsl */`
float vegTn(vec2 p){ return .78*pwNoise(p*.0061+40.7)+.22*pwNoise(p*.0191+9.3); }
float vegTrail(vec2 p){ float n=vegTn(p),a=vegTn(p+vec2(2.,0.))-n,b=vegTn(p+vec2(0.,2.))-n; return min(20.,abs(n-.5)*2./max(length(vec2(a,b)),2e-4)); }
float vegGlade(vec2 p){ return smoothstep(.70,.80,pwNoise(p*.0113+71.3)*.75+.25*pwNoise(p*.041+3.1)); }
`;
const tn = (x, y) => .78 * gnoise(x * .0061 + 40.7, y * .0061 + 40.7) + .22 * gnoise(x * .0191 + 9.3, y * .0191 + 9.3);
export const trailAt = (x, z) => { const n = tn(x, z), q = Math.abs(n - .5); if (q > .16) return 20; const a = tn(x + 2, z) - n, b = tn(x, z + 2) - n; return Math.min(20, q * 2 / Math.max(Math.hypot(a, b), 2e-4)); };
export const gladeAt = (x, z) => ss(.70, .80, gnoise(x * .0113 + 71.3, z * .0113 + 71.3) * .75 + .25 * gnoise(x * .041 + 3.1, z * .041 + 3.1));

export const LAYERS = { giant: { g: 30, tile: 128 }, tree: { g: 7.2, tile: 128 }, mid: { g: 3.4, tile: 64 }, small: { g: 1.5, tile: 32 }, far: { g: 7.2, tile: 512 } };
export const LAYER_NAMES = ['giant', 'tree', 'mid', 'small', 'far'];
const SALT = { giant: 11, tree: 101, mid: 211, small: 307 };

/** land queries on the raw arrays, identical to WorldMap (kept here so a Worker can use it) */
export class Field {
  constructor(d) { Object.assign(this, d); this.m = new Float64Array(8); this._dist(); }
  heightAt(x, z) {
    const u = (x + HALF) * .5 - .5, v = (z + HALF) * .5 - .5, i = Math.floor(u), j = Math.floor(v), t = u - i, s = v - j, H = this.H, i1 = i + 1;
    if (i < 1 || j < 1 || i > N - 3 || j > N - 3) { const a = H[mir(j, N) * N + mir(i, N)], b = H[mir(j, N) * N + mir(i1, N)], c = H[mir(j + 1, N) * N + mir(i, N)], d = H[mir(j + 1, N) * N + mir(i1, N)]; return ((a + (b - a) * t) * (1 - s) + (c + (d - c) * t) * s) * this.hs + this.ho; }
    const r = j * N + i, a = H[r], b = H[r + 1], c = H[r + N], d = H[r + N + 1]; return ((a + (b - a) * t) * (1 - s) + (c + (d - c) * t) * s) * this.hs + this.ho;
  }
  waterLevelAt(x, z) { const u = (x + HALF) * .25 - .5, v = (z + HALF) * .25 - .5, i = Math.floor(u), j = Math.floor(v), t = u - i, s = v - j; let a = 0, w = 0; for (let q = 0; q < 4; q++) { const r = this.W[mir(j + (q >> 1), WN) * WN + mir(i + (q & 1), WN)]; if (r) { const k = ((q & 1) ? t : 1 - t) * ((q >> 1) ? s : 1 - s); a += ((r - 1) * this.ws + this.wo) * k; w += k; } } return w > .02 ? a / w : -Infinity; }
  /** fills this.m = forest moisture rock sand volcanic swamp grass snow */
  masks(x, z, m = this.m) { const u = (x + HALF) / 8 - .5, v = (z + HALF) / 8 - .5, i = Math.floor(u), j = Math.floor(v), t = u - i, s = v - j, A = this.A, B = this.B; const j0 = mir(j, MN) * MN, j1 = mir(j + 1, MN) * MN, i0 = mir(i, MN), i1 = mir(i + 1, MN), a = (j0 + i0) * 4, b = (j0 + i1) * 4, c = (j1 + i0) * 4, d = (j1 + i1) * 4, wa = (1 - t) * (1 - s) / 255, wb = t * (1 - s) / 255, wc = (1 - t) * s / 255, wd = t * s / 255; for (let e = 0; e < 4; e++) { m[e] = A[a + e] * wa + A[b + e] * wb + A[c + e] * wc + A[d + e] * wd; m[e + 4] = B[a + e] * wa + B[b + e] * wb + B[c + e] * wc + B[d + e] * wd; } return m; }
  /** metres to the nearest water column (8 m grid chamfer, saturates at 250) */
  waterDist(x, z) { const i = mir(Math.floor((x + HALF) / 8), MN), j = mir(Math.floor((z + HALF) / 8), MN); return this.D[j * MN + i]; }
  _dist() { const D = this.D = new Uint8Array(MN * MN).fill(250), W = this.W; for (let j = 0; j < MN; j++) for (let i = 0; i < MN; i++) { const k = (j * 2) * WN + i * 2; if (W[k] || W[k + 1] || W[k + WN] || W[k + WN + 1]) { const h = this.heightAt(i * 8 + 4 - HALF, j * 8 + 4 - HALF), l = (Math.max(W[k], W[k + 1], W[k + WN], W[k + WN + 1]) - 1) * this.ws + this.wo; if (l > h - .3) D[j * MN + i] = 0; } }
    for (let j = 1; j < MN; j++) for (let i = 1; i < MN - 1; i++) { const k = j * MN + i, v = Math.min(D[k - 1] + 8, D[k - MN] + 8, D[k - MN - 1] + 11, D[k - MN + 1] + 11); if (v < D[k]) D[k] = v; } for (let j = MN - 2; j >= 0; j--) for (let i = MN - 2; i > 0; i--) { const k = j * MN + i, v = Math.min(D[k + 1] + 8, D[k + MN] + 8, D[k + MN + 1] + 11, D[k + MN - 1] + 11); if (v < D[k]) D[k] = v; } }
}
const band = (v, a, b, w) => v < a ? sat(1 - (a - v) / w) : v > b ? sat(1 - (v - b) / w) : 1;
export const STRIDE = 8; // x y z scale | yaw variant+seed nx nz

export class Placement {
  /** species: [{id,cls,index (first global variant),variants,hMin,hMax,trunkR,density,habitat,hNom}] ; density = quality multiplier for mid/small layers (never trees: gameplay) */
  constructor(field, species, density = 1) {
    this.f = field; this.sp = species; this.density = density; this.excl = []; this.exGrid = new Map(); this.tiles = new Map(); this.maxTiles = 700; this.gc = new Map(); this.by = {}; this.w = new Float64Array(64); this.gen = 0;
    for (const s of species) (this.by[s.cls] ||= []).push(s); const site = () => ({ h: 0, slope: 0, gx: 0, gz: 0, m: new Float64Array(8), wd: 0, wl: 0 }); this.site = site(); this.siteG = site(); this.siteT = site(); this._gd = this._gl = 99; this.pickW = 0;
  }
  /** landmark clearings: nothing (trees..herbs) grows inside r; trees keep an extra crown margin */
  exclude(x, z, r, soft = false) { const e = { x, z, r, soft }; this.excl.push(e); const R = r + 8; for (let i = Math.floor((x - R) / 64); i <= Math.floor((x + R) / 64); i++) for (let j = Math.floor((z - R) / 64); j <= Math.floor((z + R) / 64); j++) { const k = i * 65536 + j; (this.exGrid.get(k) || this.exGrid.set(k, []).get(k)).push(e); } this.gc.clear(); this.tiles.clear(); this.gen++; }
  excluded(x, z, pad, trees = true) { const a = this.exGrid.get(Math.floor(x / 64) * 65536 + Math.floor(z / 64)); if (a) for (const e of a) if ((trees || !e.soft) && (x - e.x) ** 2 + (z - e.z) ** 2 < (e.r + (e.soft ? Math.max(pad, 0) * .5 : pad)) ** 2) return true; return false; }
  /** habitat weight of a species at the current site (this.site), including clump-forming association noise */
  weight(s, x, z) {
    const h = s.habitat, t = this.site, m = t.m; let w = s.density; if (h.forest) w *= band(m[0], h.forest[0], h.forest[1], .14); if (w <= 0) return 0; if (h.moisture) w *= band(m[1], h.moisture[0], h.moisture[1], .14); if (h.height) w *= band(t.h, h.height[0], h.height[1], h.height[1] > 60 ? 60 : 4); if (h.slope) w *= band(t.slope, h.slope[0], h.slope[1], .2); if (w <= 0) return 0;
    if (h.grass) w *= band(m[6], h.grass[0], h.grass[1], .15); if (h.swamp) w *= band(m[5], h.swamp[0], h.swamp[1], .15); if (h.volcanic) w *= band(m[4], h.volcanic[0], h.volcanic[1], .15); if (h.water) w *= band(t.wd, h.water[0], h.water[1], 10); if (w <= 0) return 0;
    const c = vnoise(x / s.clump + s.seed * 7.3, z / s.clump - s.seed * 3.1, 900 + s.seed); return w * (.06 + 3.4 * c * c * c);
  }
  pick(list, x, z, r) { if (!list) return null; const w = this.w; let t = 0; for (let i = 0; i < list.length; i++) t += w[i] = this.weight(list[i], x, z); if (t <= 1e-5) return null; this.pickW = t; r *= t; for (let i = 0; i < list.length; i++) if ((r -= w[i]) <= 0) return list[i]; return list[list.length - 1]; }
  /** loads this.site for a position; returns false when nothing woody can grow */
  sample(x, z) { const f = this.f, t = this.site; f.masks(x, z, t.m); t.h = f.heightAt(x, z); const e = 2, dx = f.heightAt(x + e, z) - f.heightAt(x - e, z), dz = f.heightAt(x, z + e) - f.heightAt(x, z - e); t.gx = dx / (2 * e); t.gz = dz / (2 * e); t.slope = Math.hypot(t.gx, t.gz); t.wl = f.waterLevelAt(x, z); t.wd = f.waterDist(x, z); return t; }
  // ---- emergent layer: one candidate per 30 m cell -> null | {x,z,y,s,yaw,sp,v,fallen,dx,dz,len,r}
  giant(i, j) {
    const k = (i + 4096) * 16384 + j + 4096; let g = this.gc.get(k); if (g !== undefined) return g; g = null; const S = SALT.giant, G = 30, x = (i + .15 + .7 * hash3(i, j, S)) * G, z = (j + .15 + .7 * hash3(i, j, S + 1)) * G, r = hash3(i, j, S + 2);
    const keep = this.site; this.site = this.siteG; const t = this.sample(x, z), m = t.m;
    if (m[0] > .5 && t.slope < .75 && t.wl < t.h - .5 && t.wd > 9 && m[2] < .4 && !this.excluded(x, z, 7) && gladeAt(x, z) < .4 && trailAt(x, z) > 3.4) {
      const sp = this.pick(this.by.giant, x, z, hash3(i, j, S + 3)); const p = sp ? Math.min(.8, .95 * this.pickW) : 0;
      if (sp && r < p) { const u = hash3(i, j, S + 4), s = (.8 + .42 * hash3(i, j, S + 5)) * (hash3(i, j, S + 9) < .24 ? 1.38 : 1); g = { x, z, y: t.h, s, yaw: hash3(i, j, S + 6) * 6.2832, sp, v: Math.floor(hash3(i, j, S + 7) * sp.variants), fallen: false, seed: hash3(i, j, S + 8), dx: 0, dz: 0, len: 0, r: sp.trunkR * s, i, j };
        if (u < .13 && this.by.log) { const a = g.yaw; g.fallen = true; g.dx = Math.cos(a); g.dz = Math.sin(a); g.len = 24; } }
    }
    this.site = keep; if (this.gc.size > 6000) this.gc.clear(); this.gc.set(k, g); return g;
  }
  /** 0..1 light gap (1 = open sky) from fallen giants and glades around a point; also distance to giant trunks in this._gd and to the fallen trunk in this._gl */
  gap(x, z) { const G = 30, i = Math.floor(x / G), j = Math.floor(z / G); let o = 0; this._gd = 99; this._gl = 99; for (let a = i - 1; a <= i + 1; a++) for (let b = j - 1; b <= j + 1; b++) { const g = this.giant(a, b); if (!g) continue; const dx = x - g.x, dz = z - g.z; if (!g.fallen) { const d = Math.hypot(dx, dz) - g.r; if (d < this._gd) this._gd = d; } else { const q = Math.max(-2, Math.min(g.len + 4, dx * g.dx + dz * g.dz)), d = Math.hypot(dx - g.dx * q, dz - g.dz * q); if (d < this._gl) this._gl = d; const R = 7 + 6 * q / 24; o = Math.max(o, 1 - ss(R * .6, R, d)); } } return Math.max(o, gladeAt(x, z)); }
  // ---- canopy layer candidate survival (rank thinning is purely hash based)
  jx(i, j, g, S) { return (i + .12 + .76 * hash3(i, j, S)) * g; } jz(i, j, g, S) { return (j + .12 + .76 * hash3(i, j, S + 1)) * g; }
  survives(i, j, g, S, x, z, R) { const r = hash3(i, j, S + 2), R2 = R * R; for (let a = -1; a <= 1; a++) for (let b = -1; b <= 1; b++) { if (!a && !b) continue; if (hash3(i + a, j + b, S + 2) <= r) continue; const dx = this.jx(i + a, j + b, g, S) - x, dz = this.jz(i + a, j + b, g, S) - z; if (dx * dx + dz * dz < R2) return false; } return true; }
  /** s: size rank, ~0.6 small .. ~1.4 big, mapped onto the species' height range */
  put(o, x, y, z, s, yaw, sp, v, seed, nx, nz, cell) { s = sp.cls === 'log' ? s : (sp.height[0] + (sp.height[1] - sp.height[0]) * sat((s - .58) / .8)) / sp.hNoms[v]; const k = o.n * STRIDE, d = o.d; if (o.n >= 512) return; if (this.f.exact) y += this.f.exact(x, z) - this.f.heightAt(x, z); d[k] = x; d[k + 1] = y; d[k + 2] = z; d[k + 3] = s; d[k + 4] = yaw; d[k + 5] = sp.index + v + Math.min(.998, seed * .998); d[k + 6] = nx; d[k + 7] = nz; o.sp[o.n] = sp.i; o.cell[o.n] = cell; o.n++; }
  treeCell(i, j, o, far) {
    const S = SALT.tree, g = 7.2, x = this.jx(i, j, g, S), z = this.jz(i, j, g, S), f = this.f, m = f.masks(x, z), F = m[0]; const r = hash3(i, j, S + 3);
    let p = F > .3 ? .28 + .72 * ss(.3, .62, F) : .034 + .25 * ss(.04, .3, F); p *= 1 - ss(.35, .7, m[2]); p *= 1 - ss(.2, .55, m[4]) * .94; p *= 1 - ss(.15, .5, m[7]); p *= 1 - ss(.4, .8, m[3]); if (far) { if (F > .34) return; p = Math.min(p, .1); }   // the canopy shell stands in for closed forest far away
    if (r > p || p < .004) return; const t = this.sample(x, z); if (t.wl > t.h - .28 || t.slope > 1.25) return; p *= 1 - ss(.7, 1.2, t.slope); p *= 1 - ss(660, 900, t.h + 110 * vnoise(x / 47, z / 47, 71)); if (F < .3) p *= .12 + 2.6 * ss(.52, .8, vnoise(x / 60, z / 60, 72));   // savanna trees gather in groves
    if (F < .55 && t.wd < 26) p = Math.min(1, p + .42 * (1 - ss(8, 26, t.wd)) * ss(.12, .3, m[1]) * (1 - ss(.5, .8, m[3])));   // riparian corridor
    const age = vnoise(x / 38, z / 38, 73), dense = ss(.35, .62, F); if (r > p || !this.survives(i, j, g, S, x, z, 3.5 + 2.1 * age * dense)) return;
    const gp = F > .3 ? this.gap(x, z) : (this._gd = this._gl = 99, 0); if (gp > .5 || this._gd < 3 || this._gl < 3.2 || trailAt(x, z) < 1.5 || this.excluded(x, z, 3.5)) return;
    const sp = this.pick(this.by.tree, x, z, hash3(i, j, S + 4)); if (!sp) return; if (this.pickW < .1 && hash3(i, j, S + 9) > this.pickW * 10) return;
    const q = hash3(i, j, S + 5), tl = ss(560, 860, t.h), s = (.66 + .5 * age * dense + .34 * q + (F < .3 ? .12 : 0)) * (1 - .5 * tl) * (gp > .1 ? .75 : 1);
    this.put(o, x, t.h - .12 - t.slope * sp.trunkR * .9, z, s, hash3(i, j, S + 6) * 6.2832, sp, Math.floor(hash3(i, j, S + 7) * sp.variants), hash3(i, j, S + 8), t.gx * .06, t.gz * .06, far ? (((i + 32768) << 16) | (j + 32768)) >>> 0 : 0);
  }
  /** nearest canopy trunk distance (uses the cached tree tile) */
  trunkDist(x, z) { const T = this.tile('tree', Math.floor(x / 128), Math.floor(z / 128)), g = T.grid, i = Math.floor((x - T.x) / 8), j = Math.floor((z - T.z) / 8); let b = 99; for (let a = Math.max(0, i - 1); a <= Math.min(15, i + 1); a++) for (let c = Math.max(0, j - 1); c <= Math.min(15, j + 1); c++) { let q = g[c * 16 + a]; while (q >= 0) { const k = q * STRIDE, d = Math.hypot(T.d[k] - x, T.d[k + 2] - z) - this.sp[T.sp[q]].trunkR * T.d[k + 3]; if (d < b) b = d; q = T.next[q]; } } return b; }
  midCell(i, j, o) {
    const S = SALT.mid, g = 3.4, x = this.jx(i, j, g, S), z = this.jz(i, j, g, S), m = this.f.masks(x, z), F = m[0], r = hash3(i, j, S + 3), kind = hash3(i, j, S + 4);
    if (F > .4 && this.by.thicket) {   // walls of green: thick patches everywhere under the canopy except on trails and in clearings
      const q = hash3(i, j, S + 12), d = ss(.4, .6, F) * (.5 + .42 * ss(.34, .6, vnoise(x / 12, z / 12, 83))) * (1 - ss(.35, .7, m[2])) * (1 - ss(.25, .6, m[4]));
      if (q < d * Math.max(.75, this.density) && !(this.by.log && kind > .925)) { const t = this.sample(x, z); if (t.wl < t.h + .3 && t.slope < 1.1 && t.h < 760 && trailAt(x, z) > 2.4 && !this.excluded(x, z, 2.2) && this.trunkDist(x, z) > .3) { this.gap(x, z); if (this._gl > 1.2) { const sp = this.pick(this.by.thicket, x, z, hash3(i, j, S + 6)); if (sp) { this.put(o, x, t.h - .1, z, .6 + .75 * hash3(i, j, S + 5), hash3(i, j, S + 7) * 6.2832, sp, Math.floor(hash3(i, j, S + 8) * sp.variants), hash3(i, j, S + 9), t.gx * .4, t.gz * .4, (((i + 32768) << 16) | (j + 32768)) >>> 0); return; } } } }
    }
    const edge = 1 - Math.min(1, Math.abs(F - .42) / .24); let p = .1 + .5 * ss(.2, .6, F) + .42 * edge; p *= 1 - ss(.3, .6, m[2]); p *= 1 - ss(.25, .6, m[4]); p *= 1 - ss(.1, .4, m[7]); p *= 1 - ss(.35, .7, m[3]); if (r > Math.min(1, p * 1.7)) return;
    const t = this.sample(x, z); if (t.wl > t.h - .12 || t.slope > 1.15) return; const bank = 1 - ss(8, 22, t.wd); p += .35 * bank * ss(.2, .45, m[1]); p *= 1 - ss(.6, 1.1, t.slope); p *= 1 - .75 * ss(700, 960, t.h); const thick = ss(.42, .7, vnoise(x / 17, z / 17, 81)); p *= .42 + 1.05 * thick; if (F < .3) p *= .35 + ss(.5, .7, vnoise(x / 40, z / 40, 82));
    const gp = F > .3 ? this.gap(x, z) : (this._gd = this._gl = 99, 0); p *= 1 + gp * .9; const log = this.by.log && kind > .925 && F > .4; if ((r > p * this.density && !log) || (!log && !this.survives(i, j, g, S, x, z, 1.7))) return;
    const tr = trailAt(x, z); if (tr < 1.5 || this._gd < 1.2 || this._gl < 1.7 || this.excluded(x, z, 1.5, false) || this.trunkDist(x, z) < .55) return;
    const cl = this.excluded(x, z, 1.5); if (cl && (log || hash3(i, j, S + 10) > .22)) return; let sp, s; const q = hash3(i, j, S + 5); if (log) { if (tr < 3.2 || t.slope > .5) return; sp = this.pick(this.by.log, x, z, hash3(i, j, S + 6)); s = (.6 + .65 * q) * Math.min(1, 6.5 / (sp?.logHalf || 5)); } else if (!cl && kind < .26 * (1 - gp * .3) + .12 * ss(.6, .9, F)) { sp = this.pick(this.by.understory, x, z, hash3(i, j, S + 6)); s = .55 + .7 * q * q + .15 * thick; } else if (!cl && this.by.liana && F > .55 && kind > .8 && gp < .3) { const L = this.pick(this.by.liana, x, z, hash3(i, j, S + 6)); if (!L || this.trunkDist(x, z) > 3.4) return; sp = L; s = .8 + .4 * q; }
    else { sp = this.pick(this.by.shrub, x, z, hash3(i, j, S + 6)); s = .6 + .65 * q; } if (!sp) return;
    this.put(o, x, t.h - (sp.cls === 'log' ? 0 : .05), z, s, hash3(i, j, S + 7) * 6.2832, sp, Math.floor(hash3(i, j, S + 8) * sp.variants), hash3(i, j, S + 9), t.gx * .25, t.gz * .25, (((i + 32768) << 16) | (j + 32768)) >>> 0);
  }
  smallCell(i, j, o) {
    const S = SALT.small, g = 1.5, x = this.jx(i, j, g, S), z = this.jz(i, j, g, S), m = this.f.masks(x, z), F = m[0], r = hash3(i, j, S + 3); if (m[4] > .5 || m[7] > .4 || m[2] > .6) return;
    const t = this.sample(x, z), dep = t.wl - t.h; if (dep > -.02) { if (dep > 1.6 || !this.by.aquatic) return; const c = ss(.45, .65, vnoise(x / 13, z / 13, 91)); if (r > c * .85 * this.density) return; const pad = dep > .3 && dep < 1.6 && vnoise(x / 19, z / 19, 97) > .56; let sp = null; if (this.pad === undefined) this.pad = this.by.aquatic.find((q) => /lily/.test(q.id)) || null; if (pad && this.pad) { if (hash3(i, j, S + 5) < .3 && !this.excluded(x, z, 0, false)) this.put(o, x, t.h + dep + .02, z, .6 + .7 * hash3(i, j, S + 6), hash3(i, j, S + 7) * 6.2832, this.pad, Math.floor(hash3(i, j, S + 8) * this.pad.variants), hash3(i, j, S + 9), 0, 0, (((i + 32768) << 16) | (j + 32768)) >>> 0); return; } if (dep < .85) sp = this.pick(this.wet ||= this.by.aquatic.filter((q) => q !== this.pad), x, z, hash3(i, j, S + 5)); if (sp && !this.excluded(x, z, 0, false)) this.put(o, x, t.h - .05, z, .7 + .6 * hash3(i, j, S + 6), hash3(i, j, S + 7) * 6.2832, sp, Math.floor(hash3(i, j, S + 8) * sp.variants), hash3(i, j, S + 9), 0, 0, (((i + 32768) << 16) | (j + 32768)) >>> 0); return; }
    if (t.slope > 1.1) return; const bed = ss(.36, .62, vnoise(x / 9, z / 9, 92) * .7 + .3 * vnoise(x / 3.1, z / 3.1, 93)), damp_ = 1 - ss(4, 20, t.wd); let p = (.10 + .9 * ss(.25, .6, F)) * (.98 + .45 * bed) + .35 * damp_ * bed * ss(.2, .5, m[1]); p = Math.max(p, .8 * ss(.12, .45, m[6]) * ss(.3, .58, vnoise(x / 6, z / 6, 95)) * (.35 + .75 * ss(.3, .55, vnoise(x / 40, z / 40, 96)))); p *= 1 - .8 * ss(720, 950, t.h); if (r > p * this.density) return;
    const gp = F > .3 ? this.gap(x, z) : (this._gd = this._gl = 99, 0); if (trailAt(x, z) < .8 + .5 * hash3(i, j, S + 4) || this._gd < .3 || this._gl < 1.1 || this.excluded(x, z, .3, false) || this.trunkDist(x, z) < .15) return;
    const fern = hash3(i, j, S + 4) < .5 + .35 * ss(.4, .65, vnoise(x / 21, z / 21, 94)); let sp = this.pick(fern ? this.by.fern : this.by.ground, x, z, hash3(i, j, S + 5)); if (!sp) sp = this.pick(fern ? this.by.ground : this.by.fern, x, z, hash3(i, j, S + 5)); if (!sp) return;
    this.put(o, x, t.h - .03, z, (.65 + .85 * hash3(i, j, S + 6)) * (1 + .2 * gp), hash3(i, j, S + 7) * 6.2832, sp, Math.floor(hash3(i, j, S + 8) * sp.variants), hash3(i, j, S + 9), t.gx * .7, t.gz * .7, (((i + 32768) << 16) | (j + 32768)) >>> 0);
  }
  /** incremental tile builder: call step(ms, now) until it returns true, then .out is the finished tile */
  build(layer, ix, iz) {
    const T = LAYERS[layer], L = T.tile, x0 = ix * L, z0 = iz * L, o = { layer, ix, iz, x: x0, z: z0, size: L, n: 0, d: new Float32Array(512 * STRIDE), sp: new Uint8Array(512), cell: new Uint32Array(512) }, g = T.g, self = this; const i0 = Math.floor((x0) / g) - 1, i1 = Math.ceil((x0 + L) / g), j0 = Math.floor(z0 / g) - 1, j1 = Math.ceil((z0 + L) / g), S = SALT[layer === 'far' ? 'tree' : layer]; let i = i0, j = j0, stage = 0; const inT = (x, z) => x >= x0 && x < x0 + L && z >= z0 && z < z0 + L;
    const giants = () => { for (let a = Math.floor(x0 / 30) - 1; a <= Math.ceil((x0 + L) / 30); a++) for (let b = Math.floor(z0 / 30) - 1; b <= Math.ceil((z0 + L) / 30); b++) { const q = self.giant(a, b); if (!q || !inT(q.x, q.z)) continue; if (q.fallen) { if (layer === 'far') continue; const sp = self.by.log.find((q) => !q.stump) || self.by.log[0], h = self.f.heightAt(q.x + q.dx * 10, q.z + q.dz * 10); self.put(o, q.x + q.dx * 10, h - .25, q.z + q.dz * 10, Math.max(1, Math.min(2.4, 12.5 / (sp.logHalf || 5))) * (.9 + .25 * q.seed), -q.yaw + (sp.logZ ? Math.PI / 2 : 0), sp, q.v % sp.variants, q.seed, 0, 0, 1); } else self.put(o, q.x, q.y - .3, q.z, q.s, q.yaw, q.sp, q.v, q.seed, 0, 0, 0); } };
    return { out: o, step(budget, now) { const t0 = now ? now() : 0; if (!stage) { if (layer === 'tree' || layer === 'far') giants(); stage = 1; if (now && now() - t0 > budget) return false; }
      for (; j <= j1; j++, i = i0) { for (; i <= i1; i++) { const x = self.jx(i, j, g, S), z = self.jz(i, j, g, S); if (!inT(x, z)) continue; if (layer === 'tree') self.treeCell(i, j, o, false); else if (layer === 'far') self.treeCell(i, j, o, true); else if (layer === 'mid') self.midCell(i, j, o); else self.smallCell(i, j, o); } if (now && now() - t0 > budget) { j++; i = i0; return false; } }
      if (layer === 'tree') { o.grid = new Int16Array(256).fill(-1); o.next = new Int16Array(o.n).fill(-1); for (let q = 0; q < o.n; q++) { const k = Math.min(15, Math.floor((o.d[q * STRIDE + 2] - z0) / 8)) * 16 + Math.min(15, Math.floor((o.d[q * STRIDE] - x0) / 8)); o.next[q] = o.grid[k]; o.grid[k] = q; } }
      o.d = o.d.slice(0, o.n * STRIDE); o.sp = o.sp.slice(0, o.n); o.cell = o.cell.slice(0, o.n); return true; } };
  }
  key(layer, ix, iz) { return LAYER_NAMES.indexOf(layer) * 1048576 * 4 + (ix + 1024) * 2048 + iz + 1024; }
  /** finished tile, synchronously (cached) */
  tile(layer, ix, iz) { const k = this.key(layer, ix, iz); let t = this.tiles.get(k); if (!t) { const a = this.site, gd = this._gd, gl = this._gl, pw = this.pickW; this.site = this.siteT; const b = this.build(layer, ix, iz); b.step(); t = b.out; this.store(k, t); this.site = a; this._gd = gd; this._gl = gl; this.pickW = pw; } return t; }
  store(k, t) { if (this.tiles.size >= this.maxTiles) { let n = this.maxTiles >> 2; for (const q of this.tiles.keys()) { this.tiles.delete(q); if (--n <= 0) break; } } this.tiles.set(k, t); }
  /** CPU twin of the ground-cache shader in grass.js (density 0..1, tall 0..1) for coverAt and foley */
  grassAt(x, z, o = {}) { const f = this.f, m = f.masks(x, z), F = m[0], h = f.heightAt(x, z), dep = f.waterLevelAt(x, z) - h, n1 = gnoise(x * .055, z * .055), n2 = gnoise(x * .19 + 7, z * .19 + 7), n3 = gnoise(x * .62 + 3, z * .62 + 3), tr = trailAt(x, z), gl = gladeAt(x, z); const open = Math.max(1 - ss(.25, .62, F), gl * .9); let d = open * (.42 + .58 * ss(.25, .6, n1 * .6 + n2 * .4)) * (.75 + .25 * m[6]); d = Math.max(d, ss(.45, .85, F) * (1 - gl) * .24 * ss(.42, .68, n2 * .55 + n3 * .45)); const bank = ss(-.75, -.15, dep) * (1 - ss(.02, .35, dep)); d = Math.max(d, bank * .95 * ss(.3, .5, n2 * .5 + n3 * .5) * ss(.15, .35, m[1])); let t = .40 + .38 * m[6] + .36 * (n1 - .5) + .3 * (n2 - .5); const u = ss(.45, .7, F) * (1 - gl); t += (.16 + .1 * n2 - t) * u; t += (.62 - t) * bank * .8; const alp = ss(560, 800, h); t += (.1 + .1 * n2 - t) * alp; d *= (1 - .35 * alp) * (1 - ss(.35, .62, m[2])) * (1 - ss(.3, .65, m[3]) * (1 - bank * .7)) * (1 - ss(.15, .45, m[4])) * (1 - ss(.1, .35, m[7])); if (dep > .32) d = 0; d *= .12 + .88 * ss(.35, 1.5, tr); t *= .35 + .65 * ss(.4, 2.4, tr); o.density = sat(d); o.tall = sat(t); return o; }
}
