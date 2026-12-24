// The loose arc: objectives, the wanderers' cairns, cave painting, and a director for large events.
import * as THREE from 'three';
import { clamp, rng } from '../core/util.js';
import { OBJECTIVES, CAIRNS, OMENS, EPILOGUE, BOONS, SPECIES } from './lore.js';
const _d = new THREE.Vector3(), _v = new THREE.Vector3();
export class Story {
  constructor(s) { this.s = s; this.cairns = []; this.f = {}; this.murals = []; this.next = 520; this.event = null; this.t = 0; }
  init(ctx) {
    this.ctx = ctx; const w = ctx.world; for (const c of CAIRNS) { // nearest dry, gentle, open ground to the intended place
      let b = null, bs = 1e9; for (let r = 0; r < 130; r += 9) for (let i = 0; i < 12; i++) { const a = i * .5236 + r, x = c.x + Math.cos(a) * r, z = c.z + Math.sin(a) * r, h = w.heightAt(x, z), wl = w.waterLevelAt(x, z); if (wl > h - .8) continue; const sc = r * .02 + w.slopeAt(x, z, 2) * 8; if (sc < bs) { bs = sc; b = [x, h, z]; } } if (!b) b = [c.x, w.heightAt(c.x, c.z), c.z];
      const m = this.s.crafted.mesh('s_cairn'); m.position.set(b[0], b[1] - .04, b[2]); m.rotation.y = c.x * 1.7; ctx.scene.add(m); m.visible = false; const e = { ...c, pos: m.position, mesh: m, read: false }; this.cairns.push(e); ctx.physics.add({ type: 'cyl', x: b[0], y: b[1] - .2, z: b[2], r: .5, h: 1.3, tag: 'rock', ref: e }); }
    const E = ctx.events; E.on('fire:lit', (p, k) => k !== 'torch' && this.finish('fire')); E.on('craft:done', (id) => id === 'hand_axe' && this.finish('edge')); E.on('hunt:kill', () => this.finish('hunt')); E.on('insight', (id, st) => { if (st >= 3) this.finish('watch'); if (id === 'tyrant' && st >= 4) this.king('watched'); }); E.on('drink', () => this.finish('water')); E.on('night:survived', () => this.finish('night')); E.on('wear', () => this.finish('skin'));
  }
  // ------------------------------------------------------------------ objectives
  list() { const out = this._l ||= OBJECTIVES.map((o) => ({ id: o.id, title: o.title, hint: o.hint, text: o.done, done: false, state: 'locked', where: null })); let open = 0; OBJECTIVES.forEach((o, i) => { const e = out[i]; e.done = !!this.f[o.id]; if (e.done) e.state = 'done'; else if (open < 3) { e.state = 'active'; open++; } else e.state = 'locked'; e.where = e.state === 'active' && o.where ? o.where(this.s) : null; }); return out; }
  done(id) { return !!this.f[id]; }
  finish(id) { if (this.f[id] || !this.s.active()) return; const o = OBJECTIVES.find((q) => q.id === id); this.f[id] = this.s.time || 1; this.list(); this.s.emit('objective:done', id, o.title, o.done); this.s.toast(o.done, 'objective'); this.s.sfx('objective'); }
  king(how) { if (this.f.king) return; this.f.kingHow = how; this.finish('king'); }
  check() {
    const s = this.s, p = s.P.pos, w = this.ctx.world, I = s.inv; if (!this.f.hands && I.count('stick') >= 3 && I.count('stone') + I.count('flint') >= 2 && I.count('fiber') + I.count('cord') >= 1) this.finish('hands');
    if (!this.f.plains && p.x > 520 && w.biomeAt(p.x, p.z) === 'grassland') this.finish('plains'); if (!this.f.mesa && w.isMesa(p.x, p.z)) this.finish('mesa'); if (!this.f.glass && s.know.data.items.obsidian) this.finish('glass'); if (!this.f.king && s.know.data.flags.kingKilled) this.king('killed');
    for (const c of this.cairns) c.mesh.visible = Math.hypot(c.pos.x - p.x, c.pos.z - p.z) < 260;
  }
  readCairn(c) { const s = this.s, D = s.know.data; if (!c.read) { c.read = true; D.cairns.push(c.id); for (const [id, n] of c.gift) s.give(id, n); s.practise('tracking', 6); } const i = CAIRNS.findIndex((q) => q.id === c.id), n = this.cairns[i + 1]; this.finish('cairn'); if (D.cairns.length >= 5) this.finish('trail'); s.emit('story', { kind: 'cairn', id: c.id, title: c.title, text: c.text, next: n && !n.read ? { x: n.pos.x, z: n.pos.z, dir: s.compass(n.pos.x - c.pos.x, n.pos.z - c.pos.z) } : null }); s.sfx('discover'); }
  epilogue() { this.f.final = 1; this.s.emit('story', { kind: 'epilogue', title: 'Names', text: EPILOGUE }); this.s.save(); }
  // ------------------------------------------------------------------ painting
  /** the wall the player is facing inside a painted cave (or any cave) */
  paintSite(p) { const L = this.ctx.landmarks?.sites; if (!L) return null; for (const s of L) { if (s.type !== 'painted_cave' && s.type !== 'cave') continue; if (Math.hypot(p.x - s.x, p.z - s.z) > (s.r || 8) + 2) continue; const c = this.ctx.camera; c.getWorldDirection(_d); const h = this.ctx.physics.raycast(_v.set(p.x, p.y + 1.4, p.z), _d, 4.2); const o = this._ps ||= {}; o.id = s.id; const t = h ? h.t : 1.6; o.x = p.x + _d.x * t; o.y = p.y + 1.4 + _d.y * t; o.z = p.z + _d.z * t; o.nx = -_d.x; o.nz = -_d.z; return o; } return null; }
  async paint(e, site) { const s = this.s, D = s.know.data; if (D.paintings.includes(e.id)) return; s.inv.remove('pigment', 1); D.paintings.push(e.id); const b = BOONS[e.id]; const rec = { id: e.id, p: [site.x, site.y, site.z], n: [site.nx, site.nz] }; (D.murals ||= []).push(rec); s.emit('paint:done', e.id, b[0], b[1]); s.toast(`${b[0]}. ${b[1]}`, 'insight'); s.sfx('discover'); this.finish('paint'); if (e.id === 'tyrant') this.king('painted'); await this.mural(rec, true); s.save(); }
  async mural(rec, grow) { try { const { paintBeast } = await import('../ui/beasts.js'), P = await import('../ui/paint.js'); let c; if (rec.id === 'hand') { c = P.mk(512, 512); P.stencil(c.getContext('2d'), 256, 256, 3); } else c = paintBeast(rec.id, 768, 512, { spatter: true }); if (c?.canvas) c = c.canvas; if (!c?.getContext) return; const m = this.s.fx.mural(c, _v.set(...rec.p), _d.set(rec.n[0], 0, rec.n[1]).normalize(), rec.id === 'hand' ? .8 : 2.1, rec.id === 'hand' ? .8 : 1.4); if (grow) { m.material.uniforms.uGrow.value = 0; m.userData.grow = 1; } this.murals.push(m); } catch (e) { console.warn('[survival] mural', e.message); } }
  // ------------------------------------------------------------------ director of large events
  start(name) {
    const { ctx, s } = this, E = ctx.events, sky = ctx.sky, p = s.P.pos, say = (k) => { const L = OMENS[k]; const t = L[Math.floor(Math.random() * L.length)]; s.emit('omen', k, t); s.toast(t, 'omen'); }; this.event = { name, t: 0, step: 0 }; say(name);
    if (name === 'storm') this.event.steps = [[30, () => sky?.setWeather?.('rain', 40)], [90, () => sky?.setWeather?.('storm', 40)], [320, () => sky?.setWeather?.('rain', 50)], [420, () => sky?.setWeather?.('fair', 90)]]; else if (name === 'fog') this.event.steps = [[4, () => sky?.setWeather?.('mist', 50)], [260, () => sky?.setWeather?.('fair', 80)]];
    else if (name === 'stampede') this.event.steps = [[5, () => { E.emit('quake', .25, 7); ctx.ecosystem?.director?.stampede?.(p.x, p.z); ctx.ecosystem?.shock?.(p.x, p.z, 420, .9); }], [30, () => { }]]; else if (name === 'migration') this.event.steps = [[4, () => ctx.ecosystem?.director?.migration?.()], [200, () => { }]];
    else if (name === 'eruption') { const v = ctx.world.volcano, d = Math.hypot(p.x - v.x, p.z - v.z); this.event.steps = [[25, () => E.emit('quake', .35, 5)], [70, () => { E.emit('quake', .6, 8); E.emit('eruption', .8); }], [85, () => d < 3200 && sky?.setWeather?.('ashfall', 40)], [330, () => sky?.setWeather?.('overcast', 90)], [430, () => sky?.setWeather?.('fair', 90)]]; }
    else if (name === 'rednight') this.event.steps = [[1, () => { s.redNight = true; E.emit('rednight', true); }], [900, () => { s.redNight = false; E.emit('rednight', false); }]]; else this.event.steps = [];
  }
  update(dt) {
    this.t += dt; for (const m of this.murals) if (m.userData.grow) { const u = m.material.uniforms.uGrow; u.value = Math.min(1, u.value + dt / 5); if (u.value >= 1) m.userData.grow = 0; } if (this.t > .7) { this.t = 0; this.check(); }
    const s = this.s, e = this.event; if (e) { e.t += dt; while (e.steps[e.step] && e.t > e.steps[e.step][0]) e.steps[e.step++][1](); if (e.step >= e.steps.length) this.event = null; return; } if (!s.active() || s.sleeping) return; this.next -= dt; if (this.next > 0) return;
    this.next = 420 + Math.random() * 420; const night = s.isNight(), p = s.P.pos, v = this.ctx.world.volcano, dv = Math.hypot(p.x - v.x, p.z - v.z), c = [['storm', 1.2], ['fog', .6], ['migration', .7], ['stampede', this.ctx.world.biomeAt(p.x, p.z) === 'grassland' ? 1.2 : .3], ['eruption', dv < 2200 ? .9 : .15], ['rednight', night && s.day() >= 3 ? 1 : 0]]; let r = Math.random() * c.reduce((a, q) => a + q[1], 0); for (const [n, k] of c) { if ((r -= k) < 0) { this.start(n); break; } }
  }
  save() { return { f: this.f, next: Math.round(this.next) }; }
  load(o) { this.f = { ...(o?.f || {}) }; this.next = o?.next ?? 520; this.event = null; const D = this.s.know.data; for (const c of this.cairns) c.read = D.cairns.includes(c.id); for (const m of this.murals) this.ctx.scene.remove(m); this.murals.length = 0; for (const r of D.murals || []) this.mural(r); this.list(); }
}
