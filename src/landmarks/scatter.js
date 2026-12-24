// Deterministic stone placement in three cell sizes. Pure functions of the world maps; no state besides the caches.
import * as THREE from 'three';
import { rng, clamp, smooth } from '../core/util.js';
import { LAYER, LOOK } from './rocks.js';
const _q = new THREE.Quaternion(), _q2 = new THREE.Quaternion(), _e = new THREE.Euler(), _p = new THREE.Vector3(), _s = new THREE.Vector3(), _M = new THREE.Matrix4(), _n = new THREE.Vector3(), UP = new THREE.Vector3(0, 1, 0);
export const CELLS = [{ size: 16, rad: 58, n: 9 }, { size: 40, rad: 175, n: 11 }, { size: 112, rad: 700, n: 26 }];
const look = (kind) => LOOK[kind] || LOOK.granite;
export class Scatter {
  constructor(ctx, set) { this.ctx = ctx; this.w = ctx.world; this.set = set; this.cells = CELLS.map(() => new Map()); this.lists = []; this.clear = []; this.riv = new Map(); for (const r of this.w.rivers) r.forEach((q, i) => { const k = Math.floor(q[0] / 40) + ',' + Math.floor(q[1] / 40); (this.riv.get(k) || this.riv.set(k, []).get(k)).push([q, r[Math.min(i + 1, r.length - 1)]]); }); this.mk = {}; }
  /** an instanced stone. o: {s scale, yaw, tilt, sink(m), align 0..1 to the slope, kind, moss, wy waterline, far, vis} */
  item(t, x, y, z, o = {}) {
    const T = this.set.T[t]; if (!T) return null; const kind = o.kind || T.j.mat, L = look(kind), s = o.s || 1, sy = o.sy || s, v = o.v ?? 1; _q.setFromAxisAngle(UP, o.yaw || 0); if (o.align) { this.w.normalAt(x, z, _n, 1.5); _q2.setFromUnitVectors(UP, _n); _q2.slerp(new THREE.Quaternion(), 1 - o.align); _q.premultiply(_q2); } if (o.q) _q.copy(o.q); if (o.tilt) _q.multiply(_q2.setFromEuler(_e.set(o.tilt, 0, (o.roll || 0)))); _p.set(x, y - (o.sink || 0), z); _M.compose(_p, _q, _s.set(s, sy, s));
    const c = _p.set(...T.c).applyMatrix4(_M); return { t, m: new Float32Array(_M.elements), x: c.x, y: c.y, z: c.z, bx: x, by: y - (o.sink || 0), bz: z, s, r: T.R * Math.max(s, sy), far: o.far || 1e9, a: [L[0] * v, L[1] * v, L[2] * v, LAYER[kind]], b: [o.moss || 0, L[3], 1, o.wy ?? -9999], c: [o.wet || 0, L[4], o.lichen ?? (kind === 'granite' || kind === 'limestone' ? .8 : .25), 0], yaw: o.yaw || 0, solid: o.solid ?? true, kind };
  }
  rockAt(x, z, m) { if (m.volcanic > .35) return 'basalt'; const sst = smooth(950, 1450, x) * smooth(-450, -150, z); return sst > .5 ? 'sandstone' : x < -250 && z > 600 ? 'limestone' : 'granite'; }
  blocked(x, z, r) { for (const c of this.clear) if ((x - c[0]) ** 2 + (z - c[1]) ** 2 < (c[2] + r) ** 2) return true; return false; }
  build(c, i, j) {
    const { size, n } = CELLS[c], w = this.w, R = rng((i * 73856093 ^ j * 19349663 ^ (c + 1) * 83492791) >>> 0), out = [], m = this.mk; const add = (t, x, y, z, o) => { const it = this.item(t, x, y, z, o); if (it) out.push(it); };
    for (let k = 0; k < n; k++) {
      const x = (i + R()) * size, z = (j + R()) * size, a = R(), yaw = R() * 6.283, sr = R(), pick = R(), v = .86 + .28 * R(); if (Math.abs(x) > 4090 || Math.abs(z) > 4090 || (c > 0 && (x + 470) ** 2 + (z - 126) ** 2 < 676) || this.blocked(x, z, c === 2 ? 9 : 2)) continue; const h = w.heightAt(x, z), wl = w.waterLevelAt(x, z); if (wl > h + (c === 2 ? 2 : 1.1)) continue; w.maskAt(x, z, m); const e = c === 2 ? 5 : 2.5, gx = (w.heightAt(x + e, z) - w.heightAt(x - e, z)) / (2 * e), gz = (w.heightAt(x, z + e) - w.heightAt(x, z - e)) / (2 * e), sl = Math.hypot(gx, gz), kind = this.rockAt(x, z, m), moss = clamp(m.moisture * 1.5 - .45 + m.forest * .35) * (1 - m.volcanic) * (1 - m.snow) * (kind === 'sandstone' ? .5 : 1), shore = wl > -500 && h - wl < 1.6;
      const o = { yaw, v, kind, moss, wy: wl > -500 ? wl : -9999 };
      if (c === 0) { // small ground dressing
        if (shore && sl < .6) { if (a < .55) add('pebbles', x, h, z, { ...o, kind: pick < .6 ? kind : 'granite', s: .55 + sr * .6, align: 1, moss: 0 }); }
        else if (m.volcanic > .4) { if (a < .30) add(pick < .5 ? 'bomb' : pick < .8 ? 'clinker' : 'scree', x, h, z, { ...o, s: .25 + sr * sr * .5, align: .8 }); }
        else if (sl > .32 && sl < 1 || m.rock > .3) { if (a < .5) add('scree', x, h, z, { ...o, s: .5 + sr * .7, align: 1 }); }
        else if (a < .05 + m.rock * .3) add(pick < .5 ? 'scree' : 'granite_c', x, h, z, { ...o, s: pick < .5 ? .5 + sr * .3 : .18 + sr * .22, align: .9, sink: .04 });
      } else if (c === 1) {
        const up = sl > .01 ? w.heightAt(x + gx / sl * 20, z + gz / sl * 20) - h : 0, talus = up > 13 && sl < .95, T = m.volcanic > .4 ? ['clinker', 'clinker', 'bomb', 'columns'] : kind === 'sandstone' ? ['ledge', 'slab_b', 'granite_c', 'granite_a', 'slab_b'] : ['granite_a', 'granite_b', 'granite_c', 'slab_a', 'granite_a'], t = T[Math.floor(pick * T.length)];
        const p = talus ? .85 : shore ? .10 : m.volcanic > .4 ? .22 : h > 620 || m.rock > .45 ? .32 : m.forest > .4 ? .085 : .018; if (a > p) continue; const sc = (talus ? .4 + sr * sr * 1.5 : .45 + sr * sr * 1.1) * (t === 'columns' ? .8 : t === 'ledge' ? .7 : 1), forest = m.forest > .4 && !talus && m.volcanic < .3;
        if (forest && pick < .5) add(pick < .28 ? 'rootrock' : 'erratic', x, h, z, { ...o, s: .6 + sr * .6, align: .5, sink: .34 * (.6 + sr * .6), lichen: .15, v: v * .58, moss: Math.max(moss, .92) }); else if (!talus && p < .02) add(pick < .6 ? 'erratic' : 'slab_a', x, h, z, { ...o, kind: pick < .6 ? 'granite' : kind, s: .7 + sr * 1.1, align: .4 }); else add(t, x, h, z, { ...o, s: sc, align: .75, tilt: (sr - .5) * .5, roll: (pick - .5) * .5, sink: .16 * sc });
      } else {
        const up = sl > .01 ? w.heightAt(x + gx / sl * 9, z + gz / sl * 9) - h : 0; if (sl > 1.25 && up > 10) { const face = Math.atan2(-gx, -gz), t = m.volcanic > .4 ? 'cliff_c' : kind === 'sandstone' ? 'cliff_b' : pick < .7 ? 'cliff_a' : 'cliff_b', s = 1 + sr * 1.1; if (a < .30) add(t, x, h, z, { ...o, v: v * .74, yaw: face + (sr - .5) * .7, roll: (pick - .5) * .5, tilt: (sr - .5) * .3, s: s * (.8 + pick * .9), sink: 4.2 * s, far: 1500, solid: true, moss: moss * .7 }); }
        else if (sl > .3 && (m.rock > .3 || h > 560) && a < .32) add(m.volcanic > .4 ? 'columns' : kind === 'sandstone' ? (pick < .5 ? 'fin' : 'ledge') : pick < .45 ? 'granite_b' : pick < .7 ? 'granite_a' : 'cliff_a', x, h, z, { ...o, s: (pick >= .7 && kind !== 'sandstone' && m.volcanic <= .4 ? .5 : 1.3) + sr * 1.3, align: .35, sink: .5, yaw, far: 900 });
        else if (kind === 'limestone' && m.forest > .5 && a < .035) { const s = 1.2 + sr * 1.6; add(pick < .5 ? 'karst_a' : 'karst_b', x, h, z, { ...o, s, sink: .15 * s, far: 700 }); }
      }
    }
    if (c === 1) for (const [q, q2] of this.riv.get(i + ',' + j) || []) { // boulders in and beside running water
      if (q[5] || R() > (q[4] > 1.2 ? .75 : .42)) continue; const dx = q2[0] - q[0], dz = q2[1] - q[1], l = Math.hypot(dx, dz) || 1, side = R() < .5 ? -1 : 1, off = side * q[3] * (.22 + R() * .5), x = q[0] - dz / l * off, z = q[1] + dx / l * off; if (this.blocked(x, z, 1)) continue; const h = w.heightAt(x, z), s = .5 + R() * R() * 1.3, wl = q[2]; w.maskAt(x, z, m); if (wl - h > .8 * s + .3) continue; const t = ['river_a', 'river_b', 'river_a', 'granite_c', 'erratic'][Math.floor(R() * 5)], ss = t === 'erratic' ? s * .6 : s; add(t, x, h, z, { yaw: R() * 6.28, s: ss, sink: .1 * ss, align: .5, wy: wl, moss: clamp(m.moisture * .9), v: .75 + R() * .4, kind: R() < .7 ? this.rockAt(x, z, m) : 'basalt', lichen: .2 }); }
    return out;
  }
  /** wet, mossy ledges down both sides of a tall waterfall's slot, a broken lip and boulders round the plunge pool. f = entry of water.falls.list */
  dressFall(f) {
    const R = rng(Math.abs(Math.round(f.x * 13 + f.z * 7)) >>> 0), out = [], w = this.w, sx = -f.dz, sz = f.dx, sand = f.x > 1200, face = Math.atan2(f.dx, f.dz), put = (t, x, y, z, o) => { const it = this.item(t, x, y, z, { solid: false, far: 1500, lichen: .1, ...o }); if (it) out.push(it); };
    const off = (h) => { const q = Math.pow(Math.min(1, Math.max(0, h / f.H)), 1 / 1.8) * (f.off.length - 1), i = Math.floor(q), a = f.off[i], b = f.off[Math.min(i + 1, f.off.length - 1)]; return a + (b - a) * (q - i); };
    const step = Math.max(6, f.H / 40); for (const sd of [-1, 1]) for (let h = 3 + R() * step; h < f.H - 4; h += step * (.55 + R() * .9)) { // side ledges: walk outwards until rock is met
      const o = off(h) - 1 + (R() - .5) * 5, y = f.y - h; let s = 3; while (s < 34 && w.heightAt(f.x + f.dx * o + sx * sd * s, f.z + f.dz * o + sz * sd * s) < y - 1) s += 1; if (s >= 34) continue; const S = 1.9 + R() * 2.7, x = f.x + f.dx * o + sx * sd * (s + S * 1.5), z = f.z + f.dz * o + sz * sd * (s + S * 1.5), p = R();
      put(sand ? (p < .55 ? 'ledge' : 'cliff_b') : p < .35 ? 'cliff_a' : p < .6 ? 'cliff_b' : p < .8 ? 'granite_a' : 'ledge', x, y, z, { s: S, sy: S * (.6 + R() * .5), yaw: Math.atan2(-sx * sd, -sz * sd) + (R() - .5) * 1.1, tilt: (R() - .5) * .5, roll: (R() - .5) * .5, v: .36 + R() * .22, moss: R() < .5 ? .45 + R() * .2 : .15, wy: R() < .5 ? y + .5 : -9999 }); }
    for (let i = 0; i < 26; i++) { const a = R() * 6.283, r = 3.5 + f.S * (2 + R() * 11), x = f.bx + Math.cos(a) * r, z = f.bz + Math.sin(a) * r, y = w.heightAt(x, z); if (y > f.bottom + 9) continue; const S = .5 + R() * R() * 1.9; put(['river_a', 'river_b', 'granite_a', 'granite_c'][Math.floor(R() * 4)], x, y, z, { s: S, sink: S * .3, yaw: R() * 6.283, align: .4, v: .42 + R() * .25, moss: .55 + R() * .45, wy: f.bottom + .3, solid: true, far: 500 }); }
    return out;
  }
  /** keep the cells around p alive; builds at most `ms` worth. true when the set of lists changed */
  stream(p, ms) {
    const t0 = performance.now(); let ch = false, more = false;
    for (let c = 0; c < 3; c++) {
      const { size, rad } = CELLS[c], M = this.cells[c], i0 = Math.floor((p.x - rad) / size), i1 = Math.floor((p.x + rad) / size), j0 = Math.floor((p.z - rad) / size), j1 = Math.floor((p.z + rad) / size), pi = Math.floor(p.x / size), pj = Math.floor(p.z / size), key = pi + ',' + pj; if (this['k' + c] === key) continue; const need = [];
      for (let i = i0; i <= i1; i++) for (let j = j0; j <= j1; j++) { const k = i * 65536 + j; if (!M.has(k)) need.push([Math.hypot(i - pi, j - pj), i, j, k]); } need.sort((a, b) => a[0] - b[0]); let done = true; for (const [, i, j, k] of need) { if (performance.now() - t0 > ms) { done = false; more = true; break; } const L = this.build(c, i, j); L.ci = i; L.cj = j; M.set(k, L); ch = true; }
      if (done) { this['k' + c] = key; for (const [k, L] of M) if (Math.hypot((L.ci + .5) * size - p.x, (L.cj + .5) * size - p.z) > rad + size * 2) { M.delete(k); ch = true; } }
    }
    if (ch) { this.lists.length = 0; for (const M of this.cells) for (const L of M.values()) if (L.length) this.lists.push(L); } this.more = more; return ch;
  }
}
