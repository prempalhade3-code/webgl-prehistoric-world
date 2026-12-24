// Landmarks: stones everywhere, caves you can walk into, and the places with stories. See docs/landmarks.md
import * as THREE from 'three';
import { clamp, damp, rng, smooth } from '../core/util.js';
import { RockSet, rockMaterial } from './rocks.js';
import { Scatter } from './scatter.js';
import { loadCaves, caveMesh, paintings } from './caves.js';
import { steam, plume, lavaLake, fungi, embers } from './fx.js';
import { build } from './sites.js';
const hyp = Math.hypot, _l = new THREE.Vector3(1e9, 0, 0), _d = new THREE.Vector3(), _d0 = new THREE.Vector3();
const REGROW = { obsidian: 72, stone: 24, flint: 48, clay: 24, ochre: 72, egg: 96, bone: 120, longbone: 1e9, shelfcap: 48, palecap: 48 };
export default class Landmarks {
  constructor(ctx) { this.ctx = ctx; this.sites = []; this.nodes = []; this.taken = new Map(); this.statics = []; this.cols = new Map(); this.colT = 0; this.caves = []; this.pow = 0; this.gey = 0; this.lightT = 0; }
  async init(ctx) {
    this.set = new RockSet(ctx); const [, caves] = await Promise.all([this.set.load(), loadCaves(ctx)]); this.caves = caves; this.sc = new Scatter(ctx, this.set); this._physics(); const cm = rockMaterial(ctx, true);
    for (const c of caves) { c.mesh = caveMesh(ctx, c, cm); for (const h of c.holes) ctx.terrain?.digHole?.(h[0], h[2], h[3], h[1]); this.sc.clear.push([c.mouth[0], c.mouth[2], 13]); const [x, y, z, r] = c.chamber; this.sites.push({ id: c.id, type: c.type, name: c.name, x, y, z, r: r + 7, clear: .1, mouth: { x: c.mouth[0], y: c.mouth[1], z: c.mouth[2] } }); this._caveLife(c); ctx.physics.add({ type: 'ground', x: (c.o[0] + c.hi[0]) / 2, z: (c.o[2] + c.hi[2]) / 2, r: hyp(c.hi[0] - c.o[0], c.hi[2] - c.o[2]) / 2, override: true, tag: 'cave', ref: c, fn: (x, z, y) => c.ground(ctx.world, x, z, y) }); }
    const B = build(ctx, this.sc, this); this.em = B.steam; this.geyser = B.geyser; for (const s of B.sites) { this.sites.push(s); this.sc.clear.push([s.x, s.z, Math.min(s.r, 30)]); } this.statics = B.items; this.nodes.push(...B.nodes); for (const c of B.colliders) ctx.physics.add(c);
    const v = ctx.world.volcano; let ly = 1e9; for (let i = 0; i < 60; i++) ly = Math.min(ly, ctx.world.heightAt(v.x + Math.cos(i * 2.4) * i * 1.6, v.z + Math.sin(i * 2.4) * i * 1.6)); this.lava = lavaLake(ctx, v.x, ly + 9, v.z, 175); this.plume = plume(ctx, v.x, ly + 25, v.z); this.steam = steam(ctx, B.steam); this.embers = embers(ctx, v.x, ly + 15, v.z, this.plume.material.uniforms.uPow); this.lavaY = ly + 9;
    ctx.events.on('eruption', (s = .8) => { this.pow = Math.max(this.pow, s); ctx.pipeline?.shake?.(clamp(s * .5)); }); ctx.events.on('quality', () => _l.set(1e9, 0, 0));
    this.sc.stream(ctx.camera.position, 250);
  }
  ready(ctx) { for (const c of this.caves) for (const h of c.holes) ctx.vegetation?.exclude?.(h[0], h[2], h[3] + 3.5); _l.set(1e9, 0, 0); }
  _physics() { // caves have walls: extend the capsule push-out with the baked distance grids
    const ph = this.ctx.physics, w = this.ctx.world, dp = ph.depenetrate.bind(ph), caves = this.caves; const active = () => caves; ph.depenetrate = (p, r, h, v = null, L) => { const hit = L ? dp(p, r, h, v, L) : dp(p, r, h, v); for (const c of active()) if (p.x > c.o[0] && p.x < c.hi[0] && p.z > c.o[2] && p.z < c.hi[2]) { if (c.push(w, p, r, h, v)) return c.col ||= { type: 'cave', tag: 'rock', ref: c }; } return hit; };
  }
  _caveLife(c) { // fungi against the chamber walls, and things to gather
    const R = rng(c.id.length * 97 + c.mode), F = [], w = this.ctx.world; for (const n of c.nodes) { if (!n[5]) continue; for (let k = 0; k < 16; k++) { const a = R() * 6.283; let x = n[0], z = n[2]; const y0 = n[1] - n[4] * .72 + 1.2; let t = 0; while (t < 10) { const d = c.d(x, y0, z); if (d < .35) break; t += Math.max(.12, d * .7); x = n[0] + Math.cos(a) * t; z = n[2] + Math.sin(a) * t; } if (t > 9.9) continue; const g = c.ground(w, x, z, y0); if (!g || Math.abs(g.y - (y0 - 1.2)) > .9) continue; const y = g.y;
      if (c.mode === 0 || c.id === 'falldoor') for (let q = 0; q < 5; q++) { const s = .025 + R() * .05; F.push([x + (R() - .5) * .5, y + .03 + s * .6, z + (R() - .5) * .5, (R() - .5) * .5, 1, (R() - .5) * .5, s]); }
      if (k < 3) { const it = c.mode === 2 ? ['obsidian', 2, 'Black glass'] : k === 0 && c.type === 'painted_cave' ? ['ochre', 2, 'Seam of red ochre'] : k === 1 && c.mode === 0 ? ['palecap', 2, 'Pale caps'] : k === 2 ? ['flint', 1, 'Flint nodule'] : ['ochre', 1, 'Red earth']; this.nodes.push({ id: `${c.id}_${n[0] | 0}_${k}`, kind: it[0] === 'palecap' ? 'medicinal' : it[0], item: it[0], n: it[1], label: it[2], x, y, z }); } } }
    c.fungi = F.length ? fungi(this.ctx, F) : null;
  }
  // ------------------------------------------------------------------ gameplay API
  insideAt(p) { for (const c of this.caves) if (p.x > c.o[0] && p.x < c.hi[0] && p.z > c.o[2] && p.z < c.hi[2] && c.inside(this.ctx.world, p)) return c.id; return null; }
  shelterAt(p) { if (this.insideAt(p)) return 1; for (const s of this.sites) if (s.type === 'arch' && hyp(p.x - s.x, p.z - s.z) < 5) return .55; const g = this.ctx.physics.ceilingAt(p.x, p.z, p.y + 1); return g - p.y < 9 ? .7 : 0; }
  now() { const s = this.ctx.sky; return (s?.day || 0) * 24 + (s?.hours || 0); }
  _free(id, item) { const t = this.taken.get(id); if (t === undefined) return true; if (this.now() - t > (REGROW[item] ?? 48)) { this.taken.delete(id); return true; } return false; }
  harvestNear(x, z, r = 3) {
    const o = []; for (const n of this.nodes) if ((n.x - x) ** 2 + (n.z - z) ** 2 < r * r && this._free(n.id, n.item)) o.push(n.v ||= { id: n.id, kind: n.kind, pos: new THREE.Vector3(n.x, n.y, n.z), label: n.label });
    for (const L of this.sc.lists) for (const it of L) if ((it.t === 'scree' || it.t === 'bomb') && (it.x - x) ** 2 + (it.z - z) ** 2 < r * r) { const id = `s${Math.round(it.x * 10)}_${Math.round(it.z * 10)}`, item = it.kind === 'basalt' ? 'stone' : it.yaw < 2.2 ? 'flint' : 'stone'; if (this._free(id, item)) { this._dyn ||= new Map(); this._dyn.set(id, item); o.push(it.v ||= { id, kind: 'stone', pos: new THREE.Vector3(it.x, it.y, it.z), label: item === 'flint' ? 'Flint in the rubble' : 'Loose stone' }); } } return o;
  }
  harvest(id) { const n = this.nodes.find((q) => q.id === id), item = n?.item || this._dyn?.get(id); if (!item || !this._free(id, item)) return null; this.taken.set(id, this.now()); if (item === 'egg') this.ctx.ecosystem?.noise?.(n.x, n.z, .7, 'nest'); return { items: [[item, n?.n || 1]] }; }
  save() { return [...this.taken]; }
  load(o) { this.taken = new Map(o || []); }
  // ------------------------------------------------------------------ frame
  _colliders(p) {
    const ph = this.ctx.physics, want = this._w ||= new Set(); want.clear(); const f = (it) => { const h = it.r; if (!it.solid || it.r < .55 || it.t === 'scree' || it.t === 'pebbles') return; if ((it.x - p.x) ** 2 + (it.z - p.z) ** 2 > (32 + h) ** 2) return; want.add(it); if (this.cols.has(it)) return; const ids = [], T = this.set.T[it.t].j, s = it.s, c = Math.cos(it.yaw), n = Math.sin(it.yaw), hx = (T.hi[0] - T.lo[0]) / 2 * s, hz = (T.hi[2] - T.lo[2]) / 2 * s, top = T.hi[1] * s, long = hx > hz, a = Math.max(hx, hz), b = Math.min(hx, hz), k = a > b * 1.45 ? 3 : 1, y = it.by;
      if (top > .5) for (let i = 0; i < k; i++) { const o = k === 1 ? 0 : (i - 1) * (a - b) * .85, lx = (long ? o : 0) + it.lc[0], lz = (long ? 0 : o) + it.lc[2]; ids.push(ph.add({ type: 'cyl', x: it.bx + lx * c + lz * n, y: y - .5, z: it.bz - lx * n + lz * c, r: b * .74, h: top * .72 + .5, tag: 'rock', ref: it, walk: false, blocksSight: top > 1.2 })); }
      if (T.top && it.flat !== false) { const G = T.top, g0 = T.glo, g1 = T.ghi, m = 19, r = { y: 0, surface: 'rock' }; ids.push(ph.add({ type: 'ground', x: it.bx, z: it.bz, r: hyp(hx, hz) * 1.05, tag: 'rock', fn: (x, z, yy) => { const dx = (x - it.bx) / s, dz = (z - it.bz) / s, u = (dx * c - dz * n - g0[0]) / (g1[0] - g0[0]) * m, v = (dx * n + dz * c - g0[2]) / (g1[2] - g0[2]) * m; if (u < 0 || v < 0 || u >= m || v >= m) return null; const i = u | 0, j = v | 0, fu = u - i, fv = v - j, A = G[i * 20 + j], B = G[i * 20 + 20 + j], C = G[i * 20 + j + 1], D = G[i * 20 + j + 21]; if (A < -5 || B < -5 || C < -5 || D < -5) return null; r.y = y + ((A * (1 - fu) + B * fu) * (1 - fv) + (C * (1 - fu) + D * fu) * fv) * s; return r; } })); }
      this.cols.set(it, ids); };
    for (const L of this.sc.lists) for (const it of L) { it.lc ||= this._lc(it); f(it); } for (const it of this.statics) { it.lc ||= this._lc(it); f(it); } for (const [it, ids] of this.cols) if (!want.has(it)) { for (const i of ids) ph.remove(i); this.cols.delete(it); }
  }
  _lc(it) { const j = this.set.T[it.t].j; return [(j.lo[0] + j.hi[0]) / 2 * it.s, 0, (j.lo[2] + j.hi[2]) / 2 * it.s]; }
  update(ctx, dt) {
    if (!this.fallsDone && ctx.water?.falls?.list) { this.fallsDone = true; for (const f of ctx.water.falls.list) if (f.H > 40) this.statics.push(...this.sc.dressFall(f)); _l.set(1e9, 0, 0); }
    const cam = ctx.camera, p = cam.position, ch = this.sc.stream(p, 1.6); cam.getWorldDirection(_d); if (p.distanceToSquared(_l) > 400) this.colT = 0; if (ch || p.distanceToSquared(_l) > 4 || _d.dot(_d0) < .9965) { _l.copy(p); _d0.copy(_d); this.lists ||= []; this.lists.length = 0; this.lists.push(...this.sc.lists, this.statics); this.set.build(this.lists, cam); }
    if ((this.colT -= dt) < 0) { this.colT = .35; const q = ctx.player?.pos || p; this._colliders(q); let near = null, nd = 1e9;
      for (const c of this.caves) { const d = hyp(p.x - clamp(p.x, c.o[0], c.hi[0]), p.z - clamp(p.z, c.o[2], c.hi[2])); c.mesh.visible = d < 650; c.mesh.castShadow = d < 60; if (c.fungi) c.fungi.visible = d < 25; if (d < 90 && c.paint === undefined) { c.paint = null; paintings(ctx, c).then((m) => { c.paint = m; }).catch((e) => console.warn('[landmarks] paintings', e.message)); } if (c.paint) c.paint.visible = d < 60; if (d < nd) { nd = d; near = c; } }
      this.steam.visible = this.em.some((e) => hyp(e.x - p.x, e.z - p.z) < 520); const vd = hyp(p.x - this.lava.position.x, p.z - this.lava.position.z); this.lava.visible = p.y > this.lavaY - 5 && vd < 5000;
      const lit = nd < 18 && near && (near.fungi || near.mode === 2); if (lit && !this.light) this.light = ctx.claimLight?.(); if (this.light && !lit) { ctx.releaseLight(this.light); this.light = null; } if (this.light) { let b = null, bd = 1e9; for (const n of near.nodes) if (n[5]) { const d = hyp(n[0] - p.x, n[2] - p.z); if (d < bd) { bd = d; b = n; } } this.light.position.set(b[0], b[1] + (near.mode === 2 ? -.6 : .2), b[2]); this.light.color.setHex(near.mode === 2 ? 0xff5a1c : 0x7fc4d8); this.lightI = near.mode === 2 ? 7 : .6; this.light.distance = 17; } }
    if (this.light) this.light.intensity = this.lightI * (this.lightI > 20 ? .85 + .15 * Math.sin(ctx.time.t * 2.3) * Math.sin(ctx.time.t * 3.7) : 1);
    this.pow = damp(this.pow, 0, .012, dt); this.plume.material.uniforms.uPow.value = damp(this.plume.material.uniforms.uPow.value, this.pow, .5, dt); this.lava.material.uniforms.uPow.value = this.pow; this.embers.visible = this.pow > .1;
    const T = ctx.time.t % 210, g = T < 9 ? smooth(0, 1.4, T) * (.75 + .25 * Math.sin(T * 5)) * smooth(9, 6, T) : T > 200 ? .10 * Math.abs(Math.sin(T * 4)) : 0; if (g > .3 && this.gey <= .3 && this.geyser) { ctx.events.emit('geyser', this.geyser); ctx.events.emit('splash', this.geyser, 1); ctx.ecosystem?.noise?.(this.geyser.x, this.geyser.z, .8, 'geyser'); } this.gey = g; this.steam.material.uniforms.uGey.value = this.gey; if (this.geyser && g > .5 && ctx.player && hyp(ctx.player.pos.x - this.geyser.x, ctx.player.pos.z - this.geyser.z) < 2.6) ctx.player.damage?.(dt * 14, { source: 'geyser', kind: 'burn' });
  }
}
