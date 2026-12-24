// Mind of one promoted animal: senses -> awareness -> reaction (interrupts) -> plan (plans.js generators) -> steering.
// Ticks at 3..14 Hz depending on distance and urgency. Calm behaviour follows the group plan from population.js.
import * as THREE from 'three';
import { clamp, angDiff, rng } from '../core/util.js';
import { SP, ACTI } from './species.js';
import { PLANS, SHOWN, key } from './plans.js';
import { gap } from './combat.js';
const _o = new THREE.Vector3(), _d = new THREE.Vector3(), SIGHT = { sight: true }, PRIO = { flee: 5, chase: 4, strike: 5, charge: 4, defend: 4, retreat: 4, circle: 3, tailguard: 4, stomp: 4, warn: 3, mock: 3, hunted: 3, alert: 1, observe: 2, besiege: 3, wary: 3, takeoff: 5 };
const OFF = [0, .32, -.32, .66, -.66, 1.05, -1.05, 1.5, -1.5, 2.1, -2.1];
export class Brain {
  constructor(eco, ind, c) {
    this.eco = eco; this.ind = ind; this.c = c; this.S = ind.S; this.g0 = ind.g; this.r = rng(ind.seed + 17); this.acc = this.r() * .1; this.t = 0; this.name = 'idle'; this.plan = null; this.wait = 0; this.aw = 0; this.pa = 0; this.threat = null; this.agg = null; this.aggT = 0; this.hot = false; this.engaged = false; this.partner = false; this.hab = 0; this.senseT = this.r() * .4; this.seen = false; this.lastX = 0; this.lastZ = 0; this.lostT = 99;
    const s = c.spec || {}, k = Math.min(1.1, Math.sqrt(ind.size) * (ind.young ? 1.16 : 1)); this.vw = (s.walkSpeed || this.S.walk) * k; this.vt = (s.trotSpeed || this.S.trot) * k; this.vr = (s.runSpeed || this.S.run) * (ind.young ? .6 + .32 * ind.size : k) * (ind.age > this.S.life * .82 ? .87 : 1) * (.95 + (ind.seed % 11) / 110); this.vf = s.flySpeed || this.S.fly || 0; this.turnR = this.vw / Math.max(.2, s.turnRate || this.S.turn);
    this.mv = { k: 0, x: 0, z: 0, hd: ind.yaw, v: 0, arr: 1, alt: 0 }; this.stam = this.S.stamina || 14; this.lookV = new THREE.Vector3(); this.lookT = 0; this.pose = ''; this.obs = []; this.obsT = 0; this.stuck = 0; this.side = 0; this.sideT = 0; this.offI = 0; this.sx = ind.x; this.sz = ind.z; this.flying = ind.alt > 3; this.cds = {}; this.mocked = -99; this.warned = 0; this.key = ''; this.d2 = 1e6; this.playerD = 1e6; this.curio = this.r();
  }
  start() { const c = this.c; this.setPose('stand'); if (this.S.flyer && this.flying) this.fly(true); this.set('idle'); }
  stop() { this.plan = null; this.atk = null; this.engaged = this.hot = false; }
  // ---------------------------------------------------------------- body adapter
  setPose(p) { if (this.pose !== p) { this.pose = p; this.c.setPose?.(p); } }
  act(name, o) { this.c.act?.(name, o || {})?.catch?.(() => { }); this.actT = this.t; }
  get busy() { return !!this.c.busy; }
  look(x, y, z, sec = 2) { this.lookV.set(x, y, z); this.lookT = sec; this.c.lookAt?.(this.lookV); }
  lookOff() { this.lookT = 0; this.c.lookAt?.(null); }
  fly(on, alt = 45) { this.flying = on; const c = this.c; if (on) { if (c.flying !== undefined || c.setAltitude) { c.setAltitude?.(alt); } } this.mv.alt = alt; }
  call(name = 'call', loud = .6) { this.act(name); this.eco.noise(this.ind.x, this.ind.z, loud, this.c); }
  // ---------------------------------------------------------------- plan control
  set(name, ...a) { if (this.name === name && this.plan && name !== 'idle') return false; this.name = name; this.wait = 0; this.atk = null; this.hot = (PRIO[name] || 0) >= 4 || name === 'stalk'; this.engaged = false; this.mv.k = 0; const f = PLANS[name] || PLANS.idle; this.plan = f(this, ...a); return true; }
  prio() { return PRIO[this.name] || 0; }
  tick(dt) {
    const i = this.ind, c = this.c, p = c.pos, eco = this.eco; if (i.dead) return; if (!Number.isFinite(p.x)) { p.set(i.x, this.eco.world.heightAt(i.x, i.z), i.z); } i.vx = (p.x - i.x) / dt; i.vz = (p.z - i.z) / dt; i.x = p.x; i.z = p.z; i.y = p.y; i.yaw = c.yaw; this.t += dt; if (this.S.flyer) i.alt = Math.max(0, p.y - Math.max(eco.world.heightAt(p.x, p.z), eco.world.waterLevelAt(p.x, p.z)));
    const spd = Math.hypot(i.vx, i.vz); if (spd > this.vt * 1.15 && !this.S.flyer) this.stam = Math.max(0, this.stam - dt); else this.stam = Math.min(this.S.stamina || 14, this.stam + dt * .3); if (this.lookT > 0 && (this.lookT -= dt) <= 0) c.lookAt?.(null);
    if ((this.senseT -= dt) <= 0) { const iv = this.hot ? .2 : this.d2 < 6400 ? .28 : .6; this.senseT = iv; this.sense(iv); this.react(); }
    if (this.wait > 0) this.wait -= dt; if (this.wait <= 0) { const pl = this.plan, n = pl ? pl.next(dt) : null; if (pl !== this.plan) { /* the plan replaced itself */ } else if (!n || n.done) { if (this.name !== 'idle') this.set('idle'); } else this.wait = n.value || 0; }
    if (this.prio() === 0 && this.name !== 'idle' && this.S.id !== 'fish' && this.key !== key(i.g)) { this.keyT = (this.keyT ?? this.r() * 3) - dt; if (this.keyT <= 0) { this.keyT = undefined; this.set('idle'); } } const sh = SHOWN[this.name] || (this.mv.k && this.mv.v > .3 ? 'travel' : 'rest'); i.act = ACTI[sh] ?? 0; this.steer(dt);
  }
  // ---------------------------------------------------------------- senses
  /** 0..1 how well this animal can see a target right now, before line of sight */
  vis(T, d) {
    const S = this.S, eco = this.eco, i = this.ind, att = this.name === 'sleep' ? .12 : this.pose === 'graze' || this.pose === 'drink' ? .6 : this.pose === 'rest' ? .65 : this.name === 'sentinel' || this.name === 'alert' ? 1.4 : 1; let k = att * (T.isPlayer ? this._pvis(T) : T.b?.pose === 'crouch' ? .34 : Math.min(1.7, .65 + T.r * .45)); k *= .35 + .65 * eco.clock.light; if (S.night > .3 || S.crep > .8) k = Math.max(k, att * .5 * (T.isPlayer ? this._pvis(T) : .8)); const R = S.sight * k; if (d > R) return 0;
    const a = Math.abs(angDiff(i.yaw, Math.atan2(T.x - i.x, T.z - i.z))) * 57.3, half = S.fov / 2; if (a > half && d > 4 + i.r) return 0; return (1 - d / R) * (a > half * .7 ? .6 : 1);
  }
  _pvis(p) { const mv = clamp(.45 + p.speed * .16, .45, 1.25); if (p.visible !== undefined && p.visible !== null) return clamp(p.visible, .02, 1) * mv * (p.torch && this.eco.clock.nightF > .5 ? 1.8 : 1); return (p.crouch ? .5 * (1 - .75 * (p.cover || 0)) : 1 - .3 * (p.cover || 0)) * mv * (p.torch && this.eco.clock.nightF > .5 ? 1.8 : 1); }
  los(T, d) { const i = this.ind, h = this._hp ||= new THREE.Vector3(); if (this.c.headPos) this.c.headPos(h); if (!this.c.headPos || !Number.isFinite(h.x)) h.set(i.x, i.y + this.S.eye * i.size, i.z); _o.copy(h); const ty = T.isPlayer ? (T.crouch ? T.y + .8 : T.y + 1.35) : T.y + T.S.hip * T.size; _d.set(T.x - _o.x, ty - _o.y, T.z - _o.z); const l = _d.length(); if (l < 1.5) return true; _d.multiplyScalar(1 / l); const hit = this.eco.phys.raycast(_o, _d, l - .6, SIGHT); return !hit; }
  sense(dt) {
    const eco = this.eco, p = eco.player, i = this.ind, S = this.S; this.aggT -= dt; this.lostT += dt; if (i.fear > 0) i.fear = Math.max(0, i.fear - dt * .02);
    // --- the player
    if (p.present && !p.dead) {
      const dx = p.x - i.x, dz = p.z - i.z, d = this.playerD = Math.hypot(dx, dz); this.closing = this.prevD !== undefined ? (this.prevD - d) / dt : 0; this.prevD = d; let gain = 0; this.seen = false;
      if (d < S.sight * 1.7) { const v = this.vis(p, d); if (v > 0 && (this.aw > .15 || (this.losT = (this.losT || 0) - dt) <= 0)) { this.losT = .5; if (this.los(p, d)) { this.seen = true; gain += v * 1.5 + .12; } } const R = 95 * S.hear * (p.noise || 0) * (this.name === 'sleep' ? .6 : 1); if (d < R) gain += (1 - d / R) * .7; const sm = eco.smell(i.x, i.z, p.x, p.z, 62 * S.smell * (1 - .6 * p.wet)); if (sm > 0 && (this.aw < .62 || S.role === 'pred')) gain += sm * .45; }
      if (this.seen || d < 4) { this.lastX = p.x; this.lastZ = p.z; this.lostT = 0; this.gdx = p.vx; this.gdz = p.vz; } this.aw = clamp(this.aw + (gain > 0 ? gain * dt * 2.2 : -dt * (this.S.role === 'pred' ? .05 : .035)), 0, 1.25);
      if (this.seen && this.aw > .6 && this.closing < 1.4 && p.speed < 3 && d > 6) this.hab = Math.min(1, this.hab + dt * .014); else if (p.speed > 5 && d < 40) this.hab = Math.max(0, this.hab - dt * .1);
    } else { this.aw = Math.max(0, this.aw - dt * .1); this.playerD = 1e6; this.seen = false; }
    // --- predators, for everything that can be eaten; for predators: bigger rivals
    let best = null, bl = 0; for (const b of eco.brains) { const o = b.ind; if (o.S.role !== 'pred' || o.g === i.g || o.dead) continue; const fear = S.role === 'pred' ? (o.S.hp * o.size > S.hp * i.size * 2.2 ? .8 : 0) : (o.S.prey[i.sp] || 0) * (o.sp === 'tyrant' ? 1.3 : 1) + (i.young ? .35 : 0); if (!fear) continue; const d = Math.hypot(o.x - i.x, o.z - i.z), R = Math.min(S.sight, 60 + 80 * fear); if (d > R) continue; if (o.S.aquatic && d > 9 && !b.atk) continue; let v = this.vis(o, d); const mode = b.name === 'chase' || b.atk ? 1.6 : b.name === 'stalk' ? .8 : b.name === 'sleep' || b.name === 'rest' ? .35 : .75; const sm = eco.smell(i.x, i.z, o.x, o.z, 55 * S.smell) * .5; if (v > .02 && d > 18 && this.r() < .5 && !this.los(o, d)) v = 0; const l = (v * mode + sm) * (.4 + fear) + (b.name === 'chase' && d < 45 ? .7 : 0); if (l > bl) { bl = l; best = o; } }
    if (best) { this.pa = clamp(this.pa + bl * dt * 2.4, 0, 1.25); this.threat = best; } else this.pa = Math.max(0, this.pa - dt * .05); if (this.threat?.dead || (this.pa <= 0 && this.threat)) this.threat = null;
  }
  hear(x, z, loud, d, src) {
    const S = this.S, k = clamp(1.25 - d / (130 * loud * S.hear)); if (k <= 0) return; const sleepy = this.name === 'sleep' ? .5 : 1; const sb = src?.brain; if (src === 'player') { this.aw = clamp(this.aw + k * .4 * sleepy, 0, this.seen ? 1.25 : .75); if (this.aw > .25 && this.prio() < 2) { this.lastX = x; this.lastZ = z; if (this.r() < .5) this.look(x, this.ind.y + 1, z, 2.5); } return; }
    if (sb && sb.S.role === 'pred' && S.role !== 'pred' && loud > 1.5) { this.pa = clamp(this.pa + k * .5 * sleepy, 0, .8); this.threat ||= sb.ind; if (this.prio() < 1) this.set('alert', sb.ind, 5 + this.r() * 8); } else if (sb && sb.ind.g === this.ind.g && sb.name === 'alert') { this.aw = Math.max(this.aw, sb.aw * .8); this.pa = Math.max(this.pa, sb.pa * .8); this.threat ||= sb.threat; } else if (loud > .7 && this.prio() < 1 && !sb) this.startle(x, z, k * .6);
  }
  startle(x, z, k) { if (this.prio() >= 2) return; this.ind.fear = clamp(this.ind.fear + k * .4); if (this.S.role === 'fish') return this.set('swim', true); this.set('alert', { x, z, y: this.ind.y, S: { hip: 1, eye: 1 }, size: 1 }, 3 + this.r() * 7); }
  /** this animal was wounded */
  hurt(by, n, f) {
    if (!by) { this.startle(this.ind.x + 1, this.ind.z, 1); return; } this.agg = by; this.aggT = 25 + f * 60; this.hab = 0; if (by.isPlayer) { this.aw = 1.25; this.lastX = by.x; this.lastZ = by.z; this.lostT = 0; } else { this.pa = 1.2; this.threat = by; } const i = this.ind, g = i.g, S = this.S; if (!this.busy && f > .03) this.act('flinch'); if (f > .06 && !this.cds.pain) { this.cds.pain = 1; this.eco.noise(i.x, i.z, .8, this.c); }
    if (S.role === 'pred') { const low = i.hp < i.maxHp * (S.id === 'raptor' ? .45 : .28); if (low && S.id !== 'riverjaw') { if (g.hunt) this.eco.pop.endHunt(g, false, 1.5); if (this.set('retreat', by, 22)) return; } if (S.id === 'skywing') return void this.set('takeoff'); if (!g.hunt && this.canFight(by)) { g.hunt = { prey: by, pg: by.g || null, phase: 'chase', t: 0, re: 0, total: 0, angry: true }; this.set('chase', by); } return; }
    if (S.def === 'flee' || i.young) this.eco.pop.alarm(g, by.x, by.z, 26); else if (this.name !== 'charge' && this.name !== 'strike') this.set(S.def === 'stomp' || S.def === 'circle' ? 'charge' : 'tailguard', by); this.spread(by, .75);
  }
  witness(by, dead) { this.aw = 1.2; this.agg = by; this.aggT = 20; const S = this.S, i = this.ind; if (S.role === 'pred') { if (this.r() < .55) { if (i.g.hunt) this.eco.pop.endHunt(i.g, false, 2); this.set('retreat', by, 24); } } else if (S.def === 'flee') this.eco.pop.alarm(i.g, by.x, by.z, 30); else if (this.r() < .4) this.set('charge', by); }
  canFight(T) { const i = this.ind; return T.isPlayer || T.S.hp * T.size * (T.g?.inds.length > 3 && T.S.def !== 'flee' ? 1.6 : 1) < this.S.hp * i.size * (this.S.pack ? i.g.inds.length * 2.2 : 1.7); }
  /** warn the group; k = awareness passed on */
  spread(T, k) { const eco = this.eco; for (const o of this.ind.g.inds) { const b = o.b; if (!b || b === this) continue; if (T.isPlayer) { b.aw = Math.max(b.aw, k); b.lastX = T.x; b.lastZ = T.z; } else { b.pa = Math.max(b.pa, k); b.threat ||= T; } } }
  // ---------------------------------------------------------------- reactions
  react() {
    const i = this.ind, g = i.g, S = this.S, eco = this.eco, p = eco.player, pr = this.prio(); if (this.atk || S.id === 'fish') { if (S.id === 'fish') this.fishReact(); return; }
    if (S.role === 'pred') return this.predReact(pr); if (S.id === 'skywing') { const T = this.pa > .5 && this.threat ? this.threat : p; const d = T === p ? this.playerD : gap(i, T); if (!this.flying && pr < 5 && ((T === p && this.aw > .45 && d < S.fid * (1 + (p.speed > 4 ? .7 : 0) - this.hab * .4)) || (T !== p && d < 26))) { this.set('takeoff'); this.scareMates(); } return; }
    if (g.act === 'flee' && (g.phase === 'go' || g.alarmT > 0)) { if (pr < 5 && (S.def === 'flee' || i.young || g.panic || S.def !== 'flee')) this.set('flee'); return; } if (pr >= 4) return;
    let T = null, d = 1e9, a = 0; if (this.aw > .2 && p.present && !p.dead) { T = p; d = this.playerD - i.r; a = this.aw; } if (this.threat && this.pa > .3) { const q = gap(i, this.threat); if (!T || q < d * 1.6 || this.pa > a + .3) { T = this.threat; d = q; a = this.pa; } } if (!T) return;
    const pl = T.isPlayer, hostile = this.agg === T && this.aggT > 0; let k = pl ? 1 + (p.speed > 4.6 ? .55 : 0) + (p.aim ? .25 : 0) - (p.crouch ? .3 : 0) + (hostile ? .8 : 0) : T.b?.name === 'chase' ? 1.7 : T.b?.name === 'stalk' ? .8 : T.g?.hunt ? 1.05 : .75; if (pl) k *= 1 - this.hab * .45; if (g.nest && Math.hypot(g.nest.x - i.x, g.nest.z - i.z) < 30) k *= 1.25; if (pl) k *= .55 + .45 * Math.min(1, eco.director.boldness());
    if (S.def === 'flee' || i.young) { const fd = pl ? S.fid * k : (T.sp === 'tyrant' ? 42 : 27) * k * Math.min(1.2, .4 + (T.S.prey[i.sp] || .2)); if (S.def === 'flee' && a > .55 && d < fd) { eco.pop.alarm(g, T.x, T.z, 16 + this.r() * 10); eco.contagion(g, T); this.set('flee'); if (S.id === 'duckbill') this.call('call', .9); return; } if (i.young && S.def !== 'flee' && d < 40 * k && a > .6) { if (pr < 3) this.set('hide', T); return; } if (a > .42 && d < (pl ? S.notice * k : 130) && pr < 1) this.toAlert(T, a); return; }
    const near = pl ? S.warn * k : T.sp === 'tyrant' ? 40 : 24; if (a > .6 && d < (pl ? S.charge * k : 13) && pr < 4) { if (pl && this.t - this.mocked > 30 && !hostile && d > 3 && this.closing < 4) { if (pr < 3 || this.name === 'warn') this.set('mock', T); } else if (eco.claimCharge(this, T)) this.set(S.def === 'stomp' ? 'stomp' : S.def === 'circle' ? 'charge' : 'tailguard', T); return; }
    if (a > .55 && d < near && pr < 3) { if (S.def === 'circle' && !pl && g.inds.length > 4) { for (const o of g.inds) if (o.b && !o.young) o.b.pa = Math.max(o.b.pa, .7), o.b.threat ||= T; this.set('circle', T); } else this.set('warn', T); return; } if (a > .42 && d < (pl ? S.notice * k : 110) && pr < 1) this.toAlert(T, a);
  }
  toAlert(T, a) { if (this.t < (this.alertCd || 0)) return; this.alertCd = this.t + 9 + this.hab * 40 + this.r() * 8; this.set('alert', T, 3 + this.r() * 5); if (this.r() < .3 && a > .6) { this.spread(T, .5); if (this.S.id === 'duckbill' || this.S.id === 'threehorn') this.call('call', .5); } }
  scareMates() { for (const o of this.ind.g.inds) if (o.b && !o.b.flying && o.b.prio() < 5 && this.r() < .8) o.b.wait = Math.min(o.b.wait, .1), o.b.set('takeoff'); }
  fishReact() { const p = this.eco.player; if (p.present && this.playerD < (p.swim ? 5 : 3.6) && (p.speed > .8 || this.playerD < 1.6)) this.set('swim', true); }
  predReact(pr) {
    const i = this.ind, g = i.g, S = this.S, eco = this.eco, p = eco.player, d = this.playerD - i.r; if (this.threat && this.pa > .5 && pr < 4) { const q = gap(i, this.threat); if (q < 34 && S.id === 'raptor') { g.carcass = null; if (g.hunt) eco.pop.endHunt(g, false, .6); this.set('retreat', this.threat, 16); return; } }
    if (pr >= 3 || !p.present || p.dead) return; const h = g.hunt; if (h && !h.prey.isPlayer && this.aw < 1.1) return; if (this.aw < .35) return; const D = eco.director, scared = S.fireFear && (p.torch || p.fire < 9) && d < 40, k = 1 - this.hab * .3;
    if (S.id === 'riverjaw') { if (this.aw > .5 && d < S.warn * k && this.name !== 'lurk' && pr < 3) this.set('warn', p); return; }
    if (h?.prey.isPlayer) return; if (S.id === 'tyrant') { if (this.aw > .6 && d < S.charge * k && !scared && p.speed > 0 && D.allowDefence(this)) { if (this.t - this.mocked > 40 && d > 9 && this.closing < 3) this.set('mock', p); else if (D.allowHunt(this, true)) this.beginHunt(p); else if (pr < 3) this.set('warn', p); return; } if (this.aw > .6 && d < 130 && !scared && D.allowHunt(this)) { this.beginHunt(p); return; } if (this.aw > .6 && d < S.warn * k && pr < 3 && this.t > (this.warnCd || 0)) { this.warnCd = this.t + 30; this.set('warn', p); return; } if (d < S.notice && pr < 1 && this.t > (this.alertCd || 0)) { this.alertCd = this.t + 25 + this.r() * 25; this.set('observe', p, 6 + this.r() * 6); } return; }
    if (S.id === 'raptor') { const n = g.inds.length, hurt = i.hp < i.maxHp * .5; if ((scared || n < 2 || hurt || D.boldness() < .3) && d < (hurt ? 30 : 15) * (scared ? 1.2 : 1) && pr < 4) { this.set('retreat', p, 9); return; } if (this.aw > .6 && d < 95 && !scared && !hurt && n > 1 && D.allowHunt(this)) { this.beginHunt(p); return; } if (d < 75 && pr < 1 && this.t > (this.alertCd || 0)) { this.alertCd = this.t + 20 + this.r() * 30; this.set('observe', p, 8 + this.r() * 14); } }
  }
  beginHunt(T) { const g = this.ind.g; g.hunt = { prey: T, pg: T.g || null, phase: 'stalk', t: 0, re: 0, total: 0 }; g.phase = 'do'; g.path = null; for (const o of g.inds) if (o.b && o.b.prio() < 4) { o.b.aw = Math.max(o.b.aw, .7); o.b.lastX = T.x; o.b.lastZ = T.z; o.b.lostT = 0; o.b.set('stalk', T); } if (T.isPlayer) this.eco.director.onHuntPlayer(this); }
  // ---------------------------------------------------------------- steering
  obstacles() {
    const i = this.ind, eco = this.eco, L = this.obs, R = 7 + i.r + Math.min(8, this.mv.v * 1.2); L.length = 0; const N = eco.phys.near(i.x, i.z, R, this._n ||= []); for (const o of N) { if (o.type === 'ground' || o.soft || o.tag === 'creature') continue; const r = o.type === 'box' ? Math.min(o.hx, o.hz) + .3 : o.r; if (o.type === 'cyl' && r < .1 + i.r * .07) continue; if (o.y !== undefined && o.type === 'cyl' && (o.y > i.y + this.S.hip * i.size * 2 || o.y + o.h < i.y + .3)) continue; if (o.type === 'sph' && o.y + o.r < i.y + this.S.hip * i.size * .35) continue; L.push(o.x, o.z, r); }
    if (!L.length && this.d2 < 48400 && eco.ctx.vegetation?.treesNear) { const T = eco.ctx.vegetation.treesNear(i.x, i.z, R); for (const o of T) if (o.r > .1 + i.r * .07) L.push(o.x, o.z, o.r); }
  }
  blocked(hd, v) { // 0 free .. >1 blocked
    const i = this.ind, w = this.eco.world, S = this.S, s = Math.sin(hd), k = Math.cos(hd), look = 2.2 + i.r * 1.6 + v * 1.1, L = this.obs; let pen = 0;
    for (let q = 0; q < L.length; q += 3) { const dx = L[q] - i.x, dz = L[q + 1] - i.z, al = dx * s + dz * k; if (al < 0 || al > look + L[q + 2]) continue; const la = Math.abs(dx * k - dz * s), cl = L[q + 2] + i.r * .8 + .25; if (la < cl) pen += (1.25 - .8 * al / (look + L[q + 2])) * (1 - .45 * la / cl); }
    for (const b of this.eco.brains) { if (b === this) continue; const o = b.ind, dx = o.x - i.x, dz = o.z - i.z; if (dx * dx + dz * dz > (look + o.r) ** 2) continue; const al = dx * s + dz * k; if (al < 0 || (this.atk && this.atk.T === o) || (this.goalInd === o)) continue; const la = Math.abs(dx * k - dz * s), cl = o.r + i.r + .3; if (la < cl) pen += (.75 - .5 * al / (look + o.r)) * (o.r > i.r * 1.5 ? 1.2 : .7); }
    if (S.flyer && this.flying) return 0; const t = Math.max(2.5, look * .8), h0 = i.y, x = i.x + s * t, z = i.z + k * t, dh = Math.abs(w.heightAt(x, z) - w.heightAt(i.x, i.z)) / t, lim = S.cls ? 1.05 : .72; if (dh > lim) pen += 1 + (dh - lim); const dep = w.depthAt(x, z), wade = S.aquatic ? 99 : (S.wade ?? S.hip * .8) * Math.max(.6, i.size); if (dep > wade && dep > w.depthAt(i.x, i.z)) pen += !this.goalInd?.isPlayer && this.eco.nav.pass(S.cls, x, z) ? .3 : 1.6; if (S.aquatic && dep < (S.id === 'fish' ? .35 : 0)) pen += 1.5; if (Math.abs(x) > 4000 || Math.abs(z) > 4000) pen += 2; return pen;
  }
  steer(dt) {
    const m = this.mv, i = this.ind, c = this.c; if (!m.k) { if (!this.stopped) { c.stop?.(); this.stopped = true; } return; } if (m.k === 3) { this.stopped = false; c.setMove?.(m.hd, 0); return; }
    let hd = m.hd, v = m.v; if (m.k === 1) { const dx = m.x - i.x, dz = m.z - i.z, d = Math.hypot(dx, dz); if (d < m.arr) { m.k = 0; m.done = true; c.stop?.(); this.stopped = true; return; } hd = Math.atan2(dx, dz); if (!m.fast) v = Math.min(v, Math.max(.35 * this.vw, (d - m.arr * .5) * .9)); }
    v *= 1 - i.limp * .55; if (i.tangled > this.eco.t) v *= .12; this.stopped = false; if (this.S.flyer && this.flying) { this.c.setMove?.(hd, v, m.alt); if (this.c.setAltitude) this.c.setAltitude(m.alt); else this.c.altitude = m.alt; return; }
    if (this.sideT > 0) { this.sideT -= dt; hd += this.side; } if ((this.obsT -= dt) <= 0) { this.obsT = v > 4 ? .25 : .6; if (this.d2 < 48400) this.obstacles(); else this.obs.length = 0; }
    let b0 = this.blocked(hd, v), off = 0, pen = b0; if (b0 > .02) { let bs = 1.15 - b0 + (this.offI === 0 ? .1 : 0), bi = 0; for (let q = 1; q < OFF.length; q++) { const p = this.blocked(hd + OFF[q], v), s = Math.cos(OFF[q] * .8) * 1.15 - p + (q === this.offI ? .16 : Math.sign(OFF[q]) === Math.sign(OFF[this.offI] || 0) ? .07 : 0); if (s > bs) { bs = s; bi = q; pen = p; } } this.offI = bi; off = OFF[bi]; } else this.offI = 0;
    if (pen > .6) v = Math.min(v, Math.max(this.vw * .7, v * (1.25 - Math.min(1, pen)))); const turn = Math.abs(angDiff(c.yaw, hd + off)); if (turn > 1.1 && v > this.vw && this.S.turn < 1.6) v = Math.max(this.vw, v * .45); c.setMove?.(hd + off, v);
    // stuck: wanted to move but did not
    this.stT = (this.stT || 0) + dt; if (this.stT > 2.2) { const mv = Math.hypot(i.x - this.sx, i.z - this.sz); if (mv < .22 * Math.min(v, this.vw) * this.stT && !this.busy && turn < .6) { this.stuck++; this.side = (this.r() < .5 ? -1 : 1) * (1 + this.r()); this.sideT = 1.4 + this.r(); if (this.stuck === 4) { this.eco.pop.anom.stuck++; this.eco.stuckAt = [Math.round(i.x), Math.round(i.z), i.sp, this.name]; } if (this.stuck > 6) { this.stuck = 0; this.unstick(); } } else if (mv > .5 * v * this.stT) this.stuck = 0; this.stT = 0; this.sx = i.x; this.sz = i.z; }
  }
  /** last resort for an animal wedged somewhere: step to the nearest open cell when nobody can see it, otherwise give up the goal */
  unstick() { this.set('idle'); this.mv.k = 0; if (this.d2 > 14400) { const n = this.eco.nav, k = n.nearest(this.S.cls, this.ind.x, this.ind.z, 8, 60); if (k >= 0) { const x = n.cx(k), z = n.cz(k), w = this.eco.world; this.c.pos.set(x, w.heightAt(x, z), z); this.c.teleport?.(x, z); } } }
  /** walk to a far point: straight when open, else along a private path (re-solved at most every 9 s) */
  toFar(x, z, v, arr) {
    const i = this.ind, n = this.eco.nav, d = Math.hypot(x - i.x, z - i.z), R = Math.min(d, 150); if (d < 34 || n.runway(this.S.cls, i.x, i.z, Math.atan2(x - i.x, z - i.z), R) > R - 16) { this.way = null; return this.to(x, z, v, arr, true); }
    if (!(this.t < this.wayT)) { this.way = n.solve(this.S.cls, i.x, i.z, x, z); this.wayT = this.t + 9; this.wi = 0; } const p = this.way; if (!p) return this.to(x, z, v, arr, true); while (this.wi < p.length - 2 && Math.hypot(p[this.wi] - i.x, p[this.wi + 1] - i.z) < 9) this.wi += 2; this.to(p[this.wi], p[this.wi + 1], v, 1, true);
  }
  // ---------------------------------------------------------------- movement commands used by plans
  to(x, z, v, arr = 1.2, fast = false) { const m = this.mv; m.k = 1; m.x = x; m.z = z; m.v = v; m.arr = Math.max(arr, .35); m.done = false; m.fast = fast; }
  dir(hd, v) { const m = this.mv; m.k = 2; m.hd = hd; m.v = v; m.done = false; }
  face(hd) { this.mv.k = 3; this.mv.hd = hd; } hold() { this.mv.k = 0; }
}
