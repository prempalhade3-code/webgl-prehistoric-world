// Things lying about: deterministic pickups with real meshes (cobbles, flint, sticks, clay, roots, mushrooms, gourds, resin on trunks...).
// Complements ctx.vegetation / ctx.landmarks harvest nodes. A node = {id, kind, x,y,z, item, n, label, need?, time}
import * as THREE from 'three';
import { hash2, clamp } from '../core/util.js';
/** mesh = id in assets/items ; give [[item,min,max]] ; need tool kind ; back = game days until it grows back */
export const KINDS = {
  stone: { mesh: 'stone', give: [['stone', 1, 2]], label: 'Pick up cobble', sink: .035, back: 3, s: [.8, 1.35] },
  flint: { mesh: 'flint', give: [['flint', 1, 1]], label: 'Pick up flint', sink: .03, back: 4, s: [.85, 1.2] },
  stick: { mesh: 'stick', give: [['stick', 1, 2]], label: 'Gather sticks', sink: -.012, back: 1, s: [.8, 1.25], lay: true },
  branch: { mesh: 'branch', give: [['branch', 1, 1]], label: 'Take the long branch', sink: -.02, back: 2, s: [.85, 1.1], lay: true },
  bark: { mesh: 'bark', give: [['bark', 1, 2], ['tinder', 1, 1]], label: 'Gather bark', sink: 0, back: 2, s: [.8, 1.2] },
  clay: { mesh: 'clay_bank', give: [['clay', 1, 2]], label: 'Dig clay', time: 1.6, act: 'gather', sink: .05, back: 2, s: [.8, 1.3], skill: 'foraging' },
  ochre: { mesh: 'ochre', give: [['ochre', 1, 2]], label: 'Break off red earth', time: 1.2, sink: .05, back: 6, s: [1, 1.7] },
  obsidian: { mesh: 'obsidian', give: [['obsidian', 1, 1]], label: 'Pry out black glass', time: 1.6, sink: .06, back: 8, s: [1, 1.8] },
  charcoal: { mesh: 'charcoal', give: [['charcoal', 1, 2]], label: 'Pick up charred wood', sink: .01, back: 4, s: [.9, 1.3] },
  fiber: { mesh: 'fiber_plant', give: [['fiber', 2, 4]], label: 'Strip fibre', time: 1, sink: .01, back: 1, s: [.75, 1.25], plant: true },
  frond: { mesh: 'frond', give: [['frond', 2, 3]], label: 'Gather broad fronds', time: .8, sink: -.03, back: 1, s: [.9, 1.3], lay: true },
  thorn: { mesh: 'thorn_plant', give: [['thorn', 1, 3]], label: 'Cut thorn brush', time: 1.4, need: 'cut', sink: .02, back: 2, s: [.8, 1.3], plant: true, prick: 1.5 },
  tuber: { mesh: 'tuber_plant', give: [['tuber', 1, 2]], label: 'Dig up the root', time: 2.6, dig: true, sink: .02, back: 3, s: [.8, 1.25], plant: true },
  bitterleaf: { mesh: 'bitterleaf_plant', give: [['bitterleaf', 1, 3]], label: 'Pick grey-green leaves', time: .8, sink: .01, back: 2, s: [.8, 1.3], plant: true },
  palecap: { mesh: 'palecap', give: [['palecap', 1, 3]], label: 'Pick white mushrooms', time: .5, sink: .01, back: 2, s: [.9, 1.5] },
  duskberries: { mesh: 'dusk_plant', give: [['duskberries', 2, 5]], label: 'Pick dark berries', time: .9, sink: .01, back: 2, s: [.8, 1.2], plant: true },
  berries: { mesh: 'berry_plant', give: [['berries', 3, 6]], label: 'Pick orange berries', time: .9, sink: .01, back: 1.5, s: [.8, 1.25], plant: true },
  gourd_fruit: { mesh: 'gourd_plant', give: [['gourd_fruit', 1, 2]], label: 'Twist off a gourd', time: .8, sink: .01, back: 4, s: [.85, 1.2], plant: true },
  conenut: { mesh: 'conenut', give: [['conenut', 1, 3]], label: 'Gather seed cones', sink: .02, back: 2, s: [.9, 1.3] },
  feather: { mesh: 'feather', give: [['feather', 1, 2]], label: 'Pick up a feather', sink: -.01, back: 2, s: [.9, 1.3], lay: true },
  bone: { mesh: 'bone', give: [['bone', 1, 2]], label: 'Pick up bone', sink: 0, back: 5, s: [.9, 1.3], lay: true },
  // on trunks
  shelfcap: { mesh: 'shelfcap', give: [['shelfcap', 1, 3]], label: 'Pull off bracket mushrooms', time: .7, trunk: true, back: 2, s: [.9, 1.5] },
  resin: { mesh: 'resin', give: [['resin', 1, 2]], label: 'Scrape off resin', time: 1.2, trunk: true, back: 2, s: [.9, 1.5] },
};
const C = 7, R = 46, CAP = 80, _m = new THREE.Matrix4(), _q = new THREE.Quaternion(), _q2 = new THREE.Quaternion(), _s = new THREE.Vector3(), _p = new THREE.Vector3(), _n = new THREE.Vector3(), UP = new THREE.Vector3(0, 1, 0), E = new THREE.Euler(), ZERO = new THREE.Matrix4().makeScale(0, 0, 0);
export class Forage {
  constructor(s) { this.s = s; this.taken = new Map(); this.nodes = []; this.cx = 1e9; this.cz = 1e9; this.inst = {}; this.dirtyT = 0; }
  init(ctx) {
    this.ctx = ctx; for (const k in KINDS) { const K = KINDS[k], g = this.s.crafted.geometry(K.mesh); if (!g) continue; const m = this.inst[k] = new THREE.InstancedMesh(g, K.plant ? this.s.crafted.plantMat : this.s.crafted.mat, CAP); if (K.plant) m.customDepthMaterial = this.s.crafted.plantDepth; m.instanceMatrix.setUsage(THREE.DynamicDrawUsage); m.count = 0; m.castShadow = true; m.receiveShadow = true; m.frustumCulled = false; m.layers.set(8); m.visible = false; ctx.scene.add(m); }
  }
  weights(x, z, y, m, w) {
    const wl = w.waterLevelAt(x, z), above = y - wl, shore = above < 1.6 && above > .05 ? 1 : 0, sl = w.slopeAt(x, z), f = m.forest, g = m.grass, o = this._w ||= {}; for (const k in KINDS) o[k] = 0; if (wl > y - .03 || sl > 1.1) return null; const live = (1 - m.volcanic) * (1 - m.snow) * (y < 760 ? 1 : .2);
    o.stone = .035 + shore * .34 + m.rock * .3 + m.sand * .08; o.flint = .012 + m.rock * .16 + shore * .07 + g * .018; o.stick = live * (.03 + f * .24 + shore * .05); o.branch = live * f * .075; o.bark = live * f * .055; o.clay = shore * .13 * (1 - m.rock) + m.swamp * .1; o.ochre = (sl > .45 ? .05 : .004) + m.rock * .05; o.obsidian = m.volcanic * .11; o.charcoal = m.volcanic * .06;
    o.fiber = live * (.06 + g * .1 + shore * .1); o.frond = live * f * .07 * (.4 + m.moisture); o.thorn = live * (g * .06 + (1 - f) * .02); o.tuber = live * (.02 + g * .035 + f * .035); o.bitterleaf = live * f * m.moisture * .06; o.palecap = live * f * m.moisture * .055; o.duskberries = live * f * .03; o.berries = live * (.022 + (f > .2 && f < .75 ? .05 : .01)); o.gourd_fruit = live * (shore * .05 + g * .016 + .006); o.conenut = live * f * (y > 90 ? .06 : .02); o.feather = live * .012 + shore * .01; o.bone = .006 + g * .016; return o;
  }
  rebuild(cx, cz) {
    const { ctx } = this, w = ctx.world, N = this.nodes; N.length = 0; const r = Math.ceil(R / C), day = this.s.dayf(), m = this._m || (this._m = {}), sp = w.spawn; for (const [k, d] of this.taken) if (day > d) this.taken.delete(k);
    for (let j = -r; j <= r; j++) for (let i = -r; i <= r; i++) for (let q = 0; q < 2; q++) {
      const a = cx + i, b = cz + j; if (i * i + j * j > r * r) continue; const s0 = a * 2 + q * 4099, h1 = hash2(s0, b), x = (a + hash2(s0 + 17, b * 3 + 1)) * C, z = (b + hash2(s0 + 71, b * 5 + 2)) * C, y = w.heightAt(x, z), W = this.weights(x, z, y, w.maskAt(x, z, m), w); if (!W) continue; const ds = Math.hypot(x - sp[0], z - sp[2]), boost = ds < 170 ? 1.7 : 1; let t = h1, kind = null; if (ds < 120) { W.flint += .05; W.stone += .06; W.fiber += .05; W.resin = 0; }
      for (const k in W) { const p = W[k] * boost * .8; if (t < p) { kind = k; break; } t -= p; } if (!kind) continue; const id = `f${a}_${b}_${q}`; if (this.taken.has(id)) continue; const K = KINDS[kind], hs = hash2(s0 + 5, b * 7 + 3); if (ctx.landmarks?.insideAt?.(_p.set(x, y, z))) continue; N.push({ id, kind, x, y: y - K.sink, z, yaw: hs * 6.283, sc: K.s[0] + (K.s[1] - K.s[0]) * hash2(s0 + 9, b * 11), rnd: hs, r: .35, own: true });
    }
    const T = ctx.vegetation?.treesNear?.(cx * C + C / 2, cz * C + C / 2, R); if (T) for (const t of T) { if (t.r < .12 || !(t.h > 5)) continue; const h = hash2(Math.round(t.x * 13), Math.round(t.z * 13)), kind = h < .085 ? 'resin' : h < .17 ? 'shelfcap' : null; if (!kind) continue; const id = `t${Math.round(t.x * 4)}_${Math.round(t.z * 4)}`; if (this.taken.has(id)) continue; const K = KINDS[kind], a = hash2(Math.round(t.x * 7), Math.round(t.z * 9)) * 6.283, hy = .7 + hash2(Math.round(t.z * 7), Math.round(t.x * 9)) * .8, tr = t.r * (1 - .02 * hy) * .98; N.push({ id, kind, x: t.x + Math.sin(a) * tr, y: t.y + hy, z: t.z + Math.cos(a) * tr, yaw: a, sc: K.s[0] + (K.s[1] - K.s[0]) * (h * 97 % 1), rnd: h, r: .4, trunk: true, own: true }); }
    this.fill();
  }
  /** Uploads only nodes that can be seen: small things up to 24 m, plants to 36 m, and nothing behind the view beyond 9 m (kept near for shadows). */
  fill() {
    for (const k in this.inst) this.inst[k].count = 0; const w = this.ctx.world, cam = this.ctx.camera, f = cam.getWorldDirection(this.fwd ||= new THREE.Vector3()), c = cam.position;
    for (const n of this.nodes) {
      const I = this.inst[n.kind], K = KINDS[n.kind]; n.slot = undefined; if (!I || n.gone || I.count >= CAP) continue;
      if (!this.noCull) { const dx = n.x - c.x, dy = n.y - c.y, dz = n.z - c.z, d = Math.hypot(dx, dy, dz); if (d > (K.plant ? 36 : 24) || (d > 9 && (dx * f.x + dy * f.y + dz * f.z) < d * .45)) continue; }
      if (!n.mat) { _p.set(n.x, n.y, n.z); if (n.trunk) _q.setFromEuler(E.set(0, n.yaw, 0)); else { w.normalAt(n.x, n.z, _n, .5); if (K.plant) _n.lerp(UP, .7).normalize(); _q.setFromUnitVectors(UP, _n).multiply(_q2.setFromAxisAngle(UP, n.yaw)); if (K.mesh === 'stone' || K.mesh === 'flint' || K.mesh === 'conenut') _q.multiply(_q2.setFromEuler(E.set(n.rnd * 9, 0, n.rnd * 5))); } n.mat = new THREE.Matrix4().compose(_p, _q, _s.setScalar(n.sc)); }
      n.slot = I.count; I.setMatrixAt(I.count++, n.mat);
    }
    for (const k in this.inst) { const I = this.inst[k]; I.visible = I.count > 0; I.instanceMatrix.needsUpdate = true; } this.seen = (this.seen ||= new THREE.Vector3()).copy(c);
  }
  /** refill after the view turned about 7 degrees or moved 1.5 m */
  view() { const cam = this.ctx.camera; if (this.fwd && this.seen && cam.getWorldDirection(_n).dot(this.fwd) > .9925 && cam.position.distanceToSquared(this.seen) < 2.25) return; this.fill(); }
  update(dt) { const p = this.s.P.pos, a = Math.floor(p.x / C), b = Math.floor(p.z / C); this.dirtyT += dt; if (Math.abs(a - this.cx) + Math.abs(b - this.cz) > 1 || this.dirtyT > 40) { this.dirtyT = 0; this.cx = a; this.cz = b; this.rebuild(a, b); } else this.view(); }
  near(x, z, y, r, out) { for (const n of this.nodes) if (!n.gone && (n.x - x) ** 2 + (n.z - z) ** 2 < r * r && Math.abs(n.y - y) < 2.6) out.push(n); return out; }
  take(n) { const K = KINDS[n.kind], s = this.s, r = hash2(Math.round(n.x * 31), Math.round(n.z * 37)), sk = s.skill('foraging'); n.gone = true; this.taken.set(n.id, s.dayf() + K.back); const I = this.inst[n.kind]; if (I && n.slot !== undefined) { I.setMatrixAt(n.slot, ZERO); I.instanceMatrix.needsUpdate = true; } return K.give.map(([id, a, b]) => [id, clamp(a + Math.floor(r * (b - a + 1)) + (sk >= 3 && r > .5 ? 1 : 0), a, b + 1)]); }
  save() { return [...this.taken].slice(-400); } load(a) { this.taken = new Map(a || []); this.cx = 1e9; }
}
