// Vegetation system: streaming, culling, gameplay API. See docs/vegetation.md.
import * as THREE from 'three';
import { U } from '../core/globals.js';
import { Placement, Field, LAYERS, STRIDE, trailAt, gladeAt, hash3 } from './placement.js';
import { Flora } from './flora.js';
import { Instancer } from './instancer.js';
import { Impostors } from './impostors.js';
import { FarCanopy } from './farcanopy.js';
import { Grass } from './grass.js';
import { Leaves } from './leaves.js';
/** mirrors vegGirth in glsl.js */
const girthOf = (v) => { const a = ((v % 1) * 5.77) % 1; return .78 + .6 * a * a; };
const now = () => performance.now(), clamp = (x, a = 0, b = 1) => x < a ? a : x > b ? b : x, ss = (a, b, x) => { const t = clamp((x - a) / (b - a)); return t * t * (3 - 2 * t); };
const CC = 32, REGROW = { fiber: 30, medicinal: 26, berry: 44, branch: 60, log: 400 };   // hours
export default class Vegetation {
  constructor(ctx) { this.ctx = ctx; this.pending = []; this.cur = null; this.stats = {}; this.live = new Map(); this.queue = []; this.taken = new Map(); this.nodes = new Map(); this.regions = new Map(); this.coll = new Map(); this.collT = 0; this.pn = 0; this.shakeI = 0; this.ready_ = false; }
  async init(ctx) {
    const w = ctx.world, f = new Field({ H: w.H, W: w.W, A: w.A, B: w.B, hs: w.hs, ho: w.ho, ws: w.ws, wo: w.wo }); f.exact = (x, z) => w.heightAt(x, z); let t0 = now(); const lap = (n) => { const t = now(); this.stats[n] = Math.round(t - t0); t0 = t; };
    this.flora = await new Flora(ctx).load(); lap('flora'); this.P = new Placement(f, this.flora.species, Math.min(1.25, ctx.quality.get('veg.density'))); this._spawnGlade(w); for (const e of this.pending) this.P.exclude(...e); this._sites();
    this.inst = new Instancer(ctx, this.flora); lap('instancer'); this.imp = new Impostors(ctx, this.flora, this.inst); this.imp.bake(); lap('impostors'); this.far = new FarCanopy(ctx, this.flora, this.imp, this.inst); this.grass = new Grass(ctx, this.inst); this.leaves = new Leaves(ctx, this.grass); lap('cover');
    this._quality(); ctx.events.on('quality', () => this._quality()); ctx.events.on('tree:shake', (x, z, s) => this.shake(x, z, s)); this._last = new THREE.Vector3(1e9, 0, 0); this.ready_ = true; console.log('[vegetation]', JSON.stringify(this.stats), this.flora.species.map((s) => s.id).join(' '));
  }
  ready() { this._sites(); }
  /** a small natural opening at the start point and a winding animal path toward the volcano (trees only; grass and flowers stay) */
  _spawnGlade(w) { const [x, , z] = w.spawn, v = w.volcano, l = Math.hypot(v.x - x, v.z - z), dx = (v.x - x) / l, dz = (v.z - z) / l; this.P.exclude(x, z, 8, true); let px = x, pz = z; for (let k = 1; k <= 16; k++) { const w_ = Math.sin(k * .8) * .55, cx = dx * Math.cos(w_) - dz * Math.sin(w_), cz = dz * Math.cos(w_) + dx * Math.sin(w_); px += cx * 5; pz += cz * 5; if (k > 1) this.P.exclude(px, pz, 2.4, true); } }
  _sites() { const s = this.ctx.landmarks?.sites; if (!s || !this.P) return; this._sn ||= new Set(); for (const q of s) if (q && !this._sn.has(q.id) && q.r > 0) { this._sn.add(q.id); this.exclude(q.x, q.z, Math.min(q.clear ?? q.r, 60)); } }
  _quality() { const q = this.ctx.quality; this.kd = q.get('veg.distance'); this.inst.kd = this.kd; const far = this.imp.uV.uFarOut.value; const a = 900 * Math.min(1.1, .5 + .5 * this.kd); far.set(a, a * 1.16, 3000 * this.kd, 3500 * this.kd); this.rad = { tree: a * 1.16 + 20, mid: 128 * this.kd, small: 88 * this.kd, far: Math.min(3500 * this.kd, 4200) }; this.grass.quality(); this._last?.set(1e9, 0, 0); }
  // ------------------------------------------------ streaming
  _plan(c) { const P = this.P, need = this._need ||= new Map(); need.clear(); const q = []; for (const layer of ['small', 'mid', 'tree', 'far']) { const S = LAYERS[layer].tile, R = this.rad[layer], i0 = Math.floor((c.x - R) / S), i1 = Math.floor((c.x + R) / S), j0 = Math.floor((c.z - R) / S), j1 = Math.floor((c.z + R) / S); for (let i = i0; i <= i1; i++) for (let j = j0; j <= j1; j++) { const dx = Math.max(i * S - c.x, 0, c.x - (i + 1) * S), dz = Math.max(j * S - c.z, 0, c.z - (j + 1) * S), d = Math.hypot(dx, dz); if (d > R) continue; const k = P.key(layer, i, j); need.set(k, 1); if (!this.live.has(k)) q.push({ k, layer, i, j, p: d * (layer === 'small' ? 3 : layer === 'mid' ? 1.6 : layer === 'far' ? .9 : 1) }); } }
    for (const [k, t] of this.live) if (!need.has(k)) { const d = Math.hypot(t.cx - c.x, t.cz - c.z) - t.size * .71; if (d > this.rad[t.layer] * 1.08 + 8) { this.inst.drop(t); this.live.delete(k); } } q.sort((a, b) => b.p - a.p); this.queue = q; }
  _stream(budget) { const t0 = now(), P = this.P; while (now() - t0 < budget) { if (!this.cur) { const q = this.queue.pop(); if (!q) break; const c = P.tiles.get(q.k); this.cur = { q, b: c ? { out: c, step: () => true } : P.build(q.layer, q.i, q.j), gen: P.gen }; } const { q, b, gen } = this.cur; if (gen !== P.gen) { this.cur = null; continue; } if (!b.step(Math.max(.2, budget - (now() - t0)), now)) break; if (!P.tiles.has(q.k)) P.store(q.k, b.out); this._live(q.k, P.tiles.get(q.k)); this.cur = null; } this.stats.stream = now() - t0; }
  _live(k, t) { if (this.live.has(k)) return; t.k = k; this._marks(t); if (t.row === undefined && !this.inst.add(t)) return; this.live.set(k, t); }
  /** apply harvested state to a tile */
  _marks(t) { t.hidden = null; if (!this.taken.size || (t.layer !== 'mid' && t.layer !== 'small')) return; for (let i = 0; i < t.n; i++) { const e = this.taken.get(this._id(t, i)); if (e?.gone) (t.hidden ||= new Set()).add(i); } }
  _id(t, i) { return t.layer === 'tree' ? `t${t.ix}_${t.iz}_${i}` : t.layer[0] + t.cell[i]; }
  update(ctx, dt) {
    const c = ctx.camera.position, L = this._last, mv = Math.hypot(c.x - L.x, c.z - L.z);
    if (mv > 7 || this._gen !== this.P.gen) { if (this._gen !== this.P.gen) { for (const t of this.live.values()) this.inst.drop(t); this.live.clear(); this._gen = this.P.gen; this.cur = null; this._clearColl(); } if (mv > 70) this.burst = 1; this._plan(c); L.copy(c); }
    if (this.queue.length || this.cur) this._stream(this.burst ? (ctx.time.frame < 6 ? 250 : 24) : 1.1); else this.burst = 0; if (this.burst && this.queue.length && this.queue[this.queue.length - 1].p > 420) this.burst = 0;
    U.uPushN.value = this.pn; this.pn = 0; for (const s of this.inst.uShake.value) if (s.z > 0 && ctx.time.t - s.w > 4) s.z = 0;
    const t0 = now(); this.inst.update(); this.imp.update(); this.far.update(); this.stats.cull = now() - t0; this.grass.update(ctx, dt); this.leaves.update(ctx); if ((this.collT -= ctx.time.real ?? dt) <= 0) { this.collT = .4; this._colliders(ctx.player?.pos || c); this._regrow(); } this.stats.total = now() - t0;
  }
  // ------------------------------------------------ gameplay API
  /** keep an area free of plants. soft = only trees are kept out */
  exclude(x, z, r, soft = false) { if (!this.P) this.pending.push([x, z, r, soft]); else this.P.exclude(x, z, r, soft); }
  /** bend plants around a sphere this frame */
  push(x, y, z, r) { const A = U.uPush.value; let i = this.pn; if (i >= 12) { const c = this.ctx.camera.position; let w = -1; i = -1; const d0 = (x - c.x) ** 2 + (z - c.z) ** 2; for (let k = 0; k < 12; k++) { const d = (A[k].x - c.x) ** 2 + (A[k].z - c.z) ** 2; if (d > w) { w = d; i = k; } } if (w < d0) return; } else this.pn++; A[i].set(x, y, z, r); }
  _objs(T) { if (T.objs) return T.objs; const o = T.objs = new Array(T.n), S = this.P.sp; for (let i = 0; i < T.n; i++) { const k = i * STRIDE, sp = S[T.sp[i]], s = T.d[k + 3], V = this.flora.variants[T.d[k + 5] | 0]; o[i] = { x: T.d[k], y: T.d[k + 1], z: T.d[k + 2], r: sp.trunkR * s * (V.hasImp ? girthOf(T.d[k + 5]) : 1), h: V.h * s, kind: sp.name, cls: sp.cls, id: sp.id, crown: V.rad * s, tile: T, i }; } return o; }
  /** trees with a trunk (canopy, emergents, understory thicker than 6 cm) within r of a point; works anywhere, deterministic. Returns shared objects: do not modify */
  treesNear(x, z, r, out = []) {
    out.length = 0; if (!this.P) return out; const S = 128; for (let i = Math.floor((x - r) / S); i <= Math.floor((x + r) / S); i++) for (let j = Math.floor((z - r) / S); j <= Math.floor((z + r) / S); j++) { const T = this.P.tile('tree', i, j), O = this._objs(T), a0 = Math.max(0, Math.floor((x - r - T.x) / 8)), a1 = Math.min(15, Math.floor((x + r - T.x) / 8)), b0 = Math.max(0, Math.floor((z - r - T.z) / 8)), b1 = Math.min(15, Math.floor((z + r - T.z) / 8)); for (let b = b0; b <= b1; b++) for (let a = a0; a <= a1; a++) for (let q = T.grid[b * 16 + a]; q >= 0; q = T.next[q]) { const o = O[q]; if (o.cls !== 'log' && (o.x - x) ** 2 + (o.z - z) ** 2 < (r + o.r) ** 2) out.push(o); } }
    if (r < 60) for (let i = Math.floor((x - r) / 64); i <= Math.floor((x + r) / 64); i++) for (let j = Math.floor((z - r) / 64); j <= Math.floor((z + r) / 64); j++) { const T = this.P.tile('mid', i, j); for (const o of this._trunks(T)) if ((o.x - x) ** 2 + (o.z - z) ** 2 < (r + o.r) ** 2) out.push(o); }
    return out;
  }
  _trunks(T) { return T.trunks ||= this._objs(T).filter((o) => o.cls === 'understory' && o.r > .06); }
  /** 0..1 crown cover overhead */
  canopyAt(x, z) { let o = 1; for (const t of this.treesNear(x, z, 15, this._ca ||= [])) { const R = t.crown * .92, d = Math.hypot(t.x - x, t.z - z); if (d < R) o *= 1 - .86 * (1 - ss(R * .55, R, d)); } return 1 - o; }
  /** 0..1 concealment of a crouched human by grass, ferns, shrubs and trunks */
  coverAt(x, z) {
    if (!this.P) return 0; const g = this.P.grassAt(x, z, this._ga ||= {}); let o = 1 - .8 * g.density * ss(.3, .72, g.tall);
    for (const [L, S, R] of [['mid', 64, 3], ['small', 32, 1.4]]) for (let i = Math.floor((x - R) / S); i <= Math.floor((x + R) / S); i++) for (let j = Math.floor((z - R) / S); j <= Math.floor((z + R) / S); j++) { const T = this.P.tile(L, i, j), d = T.d; for (let k = 0; k < T.n; k++) { const q = k * STRIDE, dx = d[q] - x, dz = d[q + 2] - z; if (dx > R || dx < -R || dz > R || dz < -R || T.hidden?.has(k)) continue; const V = this.flora.variants[d[q + 5] | 0], s = d[q + 3], h = V.h * s, w = Math.min(V.rad * s, 1.8) + .35, e = Math.hypot(dx, dz); if (e < w) o *= 1 - Math.min(.7, h * .42) * (1 - ss(w * .5, w, e)) * (V.cls === 'understory' ? .55 : 1); } }
    return 1 - o;
  }
  hours() { const s = this.ctx.sky; return s && s.hours !== undefined ? (s.day || 0) * 24 + s.hours : this.ctx.time.t / 100; }
  /** harvestable plants: [{id,kind,pos,label}] kind = fiber|branch|berry|medicinal|log */
  harvestNear(x, z, r) {
    const out = []; if (!this.P) return out; const nodes = this.nodes; if (nodes.size > 400) nodes.clear();
    for (const [L, S, pad] of [['mid', 64, 6], ['small', 32, .5], ['tree', 128, 14]]) for (let i = Math.floor((x - r - pad) / S); i <= Math.floor((x + r + pad) / S); i++) for (let j = Math.floor((z - r - pad) / S); j <= Math.floor((z + r + pad) / S); j++) { const T = this.P.tile(L, i, j), d = T.d; for (let k = 0; k < T.n; k++) { const sp = this.P.sp[T.sp[k]]; if (!sp.harvest || L === 'tree' && sp.cls !== 'log') continue; const q = k * STRIDE; let px = d[q], pz = d[q + 2]; if (sp.cls === 'log' && !sp.stump) { const a = d[q + 4] + (sp.logZ ? -Math.PI / 2 : 0), H = sp.logHalf * d[q + 3], ax = Math.cos(a), az = -Math.sin(a), t = clamp((x - px) * ax + (z - pz) * az, -H, H); px += ax * t; pz += az * t; } else if (hash3(T.sp[k], k, 77) < (sp.cls === 'ground' || sp.cls === 'fern' ? sp.harvest === 'fiber' ? .82 : .5 : .2)) continue; if ((px - x) ** 2 + (pz - z) ** 2 > r * r) continue; const id = this._id(T, k), e = this.taken.get(id); if (e && (e.gone || e.n <= 0)) continue; const w = this.ctx.world, n = { id, kind: sp.harvest, pos: new THREE.Vector3(px, sp.cls === 'log' ? w.heightAt(px, pz) + sp.logR * d[q + 3] : d[q + 1] + Math.min(1.1, this.flora.variants[d[q + 5] | 0].h * d[q + 3] * .6), pz), label: sp.label, species: sp.name }; nodes.set(id, { T, k, sp }); out.push(n); } }
    return out;
  }
  harvest(id) {
    const n = this.nodes.get(id); if (!n) return null; const { T, k, sp } = n, e0 = this.taken.get(id); if (e0 && (e0.gone || e0.n <= 0)) return null; const R = Math.random, kind = sp.harvest, q = k * STRIDE, big = sp.cls === 'log' ? Math.max(2, Math.round(T.d[q + 3] * 3)) : 1; const e = e0 || { n: big, t: 0 }; e.n--; e.t = this.hours() + (REGROW[kind] || 40) * (.8 + .4 * R()); const plant = sp.cls === 'ground' || sp.cls === 'fern' || sp.cls === 'aquatic' || kind === 'fiber' && sp.cls === 'shrub'; e.gone = e.n <= 0 && (plant || sp.cls === 'log'); this.taken.set(id, e);
    if (e.gone && T.layer !== 'tree') { (T.hidden ||= new Set()).add(k); this._dropColl(T.d[q], T.d[q + 2]); } else this.shake(T.d[q], T.d[q + 2], .35);
    const ri = (a, b) => a + Math.floor(R() * (b - a + 1)), items = kind === 'fiber' ? (sp.cls === 'understory' ? [['frond', ri(1, 3)], ['fiber', ri(1, 2)]] : [['fiber', ri(2, 4)]]) : kind === 'berry' ? [[hash3(T.sp[k], k, 5) > .22 ? 'berries' : 'duskberries', ri(3, 6)]] : kind === 'medicinal' ? [[/mushroom/.test(sp.id) ? 'palecap' : 'bitterleaf', ri(1, 3)]] : kind === 'log' ? [['log', 1], ['bark', ri(0, 1)], ['tinder', ri(1, 2)]].filter((i) => i[1]) : [['branch', 1], ['stick', ri(1, 2)]]; return { items };
  }
  _regrow() { if (!this.taken.size) return; const h = this.hours(); for (const [id, e] of this.taken) if (h > e.t) { this.taken.delete(id); if (e.gone) for (const t of this.live.values()) if (t.hidden && (t.layer[0] === id[0])) for (const i of t.hidden) if (this._id(t, i) === id) { t.hidden.delete(i); break; } } }
  /** save / restore harvested plants */
  serialize() { return [...this.taken].map(([k, e]) => [k, e.n, +e.t.toFixed(1), e.gone ? 1 : 0]); }
  deserialize(a) { this.taken.clear(); for (const [k, n, t, g] of a || []) this.taken.set(k, { n, t, gone: !!g }); for (const t of this.live.values()) this._marks(t); }
  shake(x, z, s = .5) { const A = this.inst.uShake.value; const v = A[this.shakeI = (this.shakeI + 1) % 4]; v.set(x, z, Math.min(1.6, s), U.uTime.value); if (s < .3) return; let t = null, b = 5; for (const o of this.treesNear(x, z, 5)) { const d = Math.hypot(o.x - x, o.z - z) - o.r; if (d < b && o.h > 5) { b = d; t = o; } } if (t) this.leaves.burst(t.x, t.y + t.h * .72, t.z, t.crown * .8, Math.round(20 + 50 * Math.min(1, s))); }
  // ------------------------------------------------ colliders
  /** keep trunk and log colliders registered around a point for a few seconds (call again to extend) */
  activate(x, z, r = 24, sec = 4) { this.regions.set(Math.round(x / 16) * 8192 + Math.round(z / 16), { x, z, r, t: this.ctx.time.t + sec }); }
  _clearColl() { for (const a of this.coll.values()) for (const id of a) this.ctx.physics.remove(id); this.coll.clear(); this.collT = 0; }
  _dropColl(x, z) { for (let i = -1; i <= 1; i++) for (let j = -1; j <= 1; j++) { const k = (Math.floor(x / CC) + i + 512) * 1024 + Math.floor(z / CC) + j + 512, a = this.coll.get(k); if (a) { for (const id of a) this.ctx.physics.remove(id); this.coll.delete(k); } } this.collT = 0; }
  _colliders(p) {
    const need = this._cn ||= new Set(), add = (x, z, r) => { for (let i = Math.floor((x - r) / CC); i <= Math.floor((x + r) / CC); i++) for (let j = Math.floor((z - r) / CC); j <= Math.floor((z + r) / CC); j++) need.add((i + 512) * 1024 + j + 512); }; need.clear(); add(p.x, p.z, 40); for (const [k, a] of this.regions) if (a.t < this.ctx.time.t) this.regions.delete(k); else add(a.x, a.z, a.r);
    for (const [k, a] of this.coll) if (!need.has(k)) { for (const id of a) this.ctx.physics.remove(id); this.coll.delete(k); } let n = 0; for (const k of need) { if (this.coll.has(k)) continue; if (n++ > 5) { this.collT = 0; break; } this.coll.set(k, this._cell(Math.floor(k / 1024) - 512, k % 1024 - 512)); }
  }
  _cell(i, j) {
    const x0 = i * CC, z0 = j * CC, ph = this.ctx.physics, ids = [], P = this.P, inn = (o) => o.x >= x0 && o.x < x0 + CC && o.z >= z0 && o.z < z0 + CC; const T = P.tile('tree', Math.floor(x0 / 128), Math.floor(z0 / 128)), M = P.tile('mid', Math.floor(x0 / 64), Math.floor(z0 / 64));
    for (const o of this._objs(T)) if (inn(o)) { if (o.cls === 'log') this._log(o, T, ids); else ids.push(ph.add({ type: 'cyl', x: o.x, y: o.y - 1, z: o.z, r: o.r * (o.cls === 'giant' ? 1.12 : 1), h: o.h * .92, tag: 'tree', ref: o, surface: 'wood' })); }
    for (const o of this._objs(M)) if (inn(o) && !M.hidden?.has(o.i)) { if (this.P.sp[M.sp[o.i]].stump) ids.push(ph.add({ type: 'cyl', x: o.x, y: o.y - .5, z: o.z, r: o.r, h: o.h + .3, tag: 'log', ref: o, surface: 'wood' })); else if (o.cls === 'log') this._log(o, M, ids); else if (o.cls === 'understory' && o.r > .06) ids.push(ph.add({ type: 'cyl', x: o.x, y: o.y - .5, z: o.z, r: o.r, h: o.h * .8, tag: 'tree', ref: o, surface: 'wood' })); } return ids;
  }
  /** a fallen trunk = a chain of walkable boxes that follows the ground */
  _log(o, T, ids) { const k = o.i * STRIDE, s = T.d[k + 3], sp = P_(this, T, o.i), a = T.d[k + 4] + (sp.logZ ? -Math.PI / 2 : 0), ax = Math.cos(a), az = -Math.sin(a), H = sp.logHalf * s * .96, r = sp.logR * s, n = Math.max(1, Math.round(H / 1.6)); for (let q = 0; q < n; q++) { const t = ((q + .5) / n * 2 - 1) * H, x = o.x + ax * t, z = o.z + az * t; ids.push(this.ctx.physics.add({ type: 'box', x, y: T.d[k + 1] + r * .72, z, hx: H / n, hy: r * .92, hz: r * .86, yaw: a, tag: 'log', ref: o, surface: 'wood', blocksSight: r > .55 })); } }
}
const P_ = (v, T, i) => v.P.sp[T.sp[i]];
