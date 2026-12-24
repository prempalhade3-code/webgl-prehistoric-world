// Pacing. Never spawns anything: it decides when predators may turn on the player, measures danger for music/UI, and nudges
// the plans of real groups so that something worth watching happens during quiet stretches.
import * as THREE from 'three';
import { clamp, angDiff } from '../core/util.js';
const _f = new THREE.Vector3(), LEVEL = { chase: .95, charge: .9, strike: 1, stomp: .85, tailguard: .7, mock: .75, stalk: .6, besiege: .6, wary: .55, search: .6, warn: .55, circle: .4, observe: .35, retreat: .15 };
export class Director {
  constructor(eco) { this.eco = eco; this.t = 0; this.play = 0; this.fresh = true; this.quiet = 60; this.next = 150; this.tension = 0; this.events = []; this.acc = 0; this.counts = {}; this.spect = null; const p = eco.ctx.params?.get?.('grace'); this.force = p === null || p === undefined ? null : +p; }
  reset() { this.play = 0; this.quiet = 90; this.tension = 0; this.next = 120; for (const g of this.eco.pop.groups) if (g.hunt?.prey.isPlayer) this.eco.pop.endHunt(g, false, 2); }
  /** 1 = fully protected beginner near the first clearing, 0 = the world is honest */
  grace() {
    if (this.force !== null) return this.force; const s = this.eco.world.spawn, p = this.eco.player, t = Math.max(this.play, this.eco.ctx.survival?.playTime || 0), d = Math.hypot(p.x - s[0], p.z - s[2]);
    const time = 1 - clamp((t - 600) / 1800), near = 1 - clamp((d - 550) / 600); return Math.max(t < 200 ? 1 : 0, time * near);
  }
  boldness() { return 1 - this.grace(); }
  mercy() { return 1 - .45 * this.grace() - (this.eco.player.hp < 30 ? .15 : 0); }
  shielded(o) { const s = this.eco.world.spawn; return this.grace() > .6 && Math.hypot(o.x - s[0], o.z - s[2]) < 320; }
  hunters() { let n = 0; for (const g of this.eco.pop.groups) if (g.hunt?.prey.isPlayer) n++; return n; }
  allowHunt(b, provoked = false) {
    const i = b.ind, p = this.eco.player, night = this.eco.clock.nightF; if (!p.present || p.dead || this.hunters()) return false; if (provoked) return this.grace() < .5 || p.speed > 4; if (this.grace() > .35 || this.quiet > 0 || i.g.huntCd > 0) return false;
    if (b.askT > this.t) return false; b.askT = this.t + 6; const want = (i.hunger - .22) * 1.1 + night * .15 + (p.hp < 50 ? .12 : 0) + (p.crouch ? -.1 : 0); return this.eco.rng() < clamp(want, .02, .8);
  }
  keepHunt(b) { const g = b.ind.g; return !!g.hunt && (this.grace() < .5 || !!g.hunt.angry) && g.hunt.total < 240; }
  allowDefence(b) { return this.grace() < .85 || b.playerD < 9; }
  allowAmbush(b) { return this.grace() < .55 && b.ind.hunger > .12 && this.quiet < 60; }
  playerLooksAt(i) { const p = this.eco.player; this.eco.ctx.camera?.getWorldDirection(_f); const l = Math.hypot(_f.x, _f.z) || 1, dx = i.x - p.x, dz = i.z - p.z, d = Math.hypot(dx, dz) || 1; return (_f.x * dx + _f.z * dz) / l / d; }
  note(kind, i, T) { this.counts[kind] = (this.counts[kind] || 0) + 1; const e = { kind, sp: i.sp, target: T?.sp || null, player: !!T?.isPlayer, t: this.eco.t }; this.events.push(e); if (this.events.length > 40) this.events.shift(); if (T?.isPlayer) this.eco.ctx.events.emit('ecosystem:encounter', kind, i.sp, i.c); }
  onHuntPlayer(b) { this.note('hunt', b.ind, this.eco.player); this.hunt0 = this.t; }
  onEscape(i, how) { this.quiet = Math.max(this.quiet, 260); this.eco.ctx.events.emit('ecosystem:escape', i.sp, how); }
  onPlayerHurt(n) { this.tension = clamp(this.tension + n / 80); this.quiet = Math.max(this.quiet, 45); }
  onPlayerKill() { this.quiet = Math.max(this.quiet, 90); }
  onPlayerDeath() { this.quiet = 300; for (const g of this.eco.pop.groups) if (g.hunt?.prey.isPlayer) this.eco.pop.endHunt(g, false, 3); }
  // ------------------------------------------------------------------ story hooks (survival/story.js)
  ambush(x, z) { if (this.force === null && this.grace() > .5) return false; const b = this.nearGroup((g) => (g.sp === 'raptor' || g.sp === 'tyrant'), x, z, 700); if (!b || !b.inds.length) return false; b.hunger = 1; b.huntCd = 0; for (const i of b.inds) i.hunger = Math.max(i.hunger, .8); this.quiet = 0; b.act = 'patrol'; b.actT = 30; this.eco.pop.go(b, x, z, 'trot'); return true; }
  stampede(x, z) { const g = this.nearGroup((g) => g.S.def === 'flee' && g.S.role === 'herb' && g.inds.length > 3, x, z, 600) || this.nearGroup((g) => g.sp === 'threehorn', x, z, 600); if (!g) return false; const a = Math.atan2(g.x - x, g.z - z); g.panic = true; this.eco.pop.alarm(g, g.x + Math.sin(a) * 40, g.z + Math.cos(a) * 40, 24); return true; }
  migration() { const f = this.eco.focus, n = this.eco.nav; let k = 0; for (const g of this.eco.pop.groups) if (g.S.role === 'herb' && !g.hunt && g.alarmT <= 0 && Math.hypot(g.x - f.x, g.z - f.z) < 1600 && g.waters.length && k < 3) { const w = g.waters[g.waters.length - 1]; g.director = { water: w }; for (const i of g.inds) i.thirst = Math.max(i.thirst, .75); this.eco.pop.begin(g, 'drink'); k++; } return k; }
  nearGroup(f, x, z, R) { let b = null, bd = R; for (const g of this.eco.pop.groups) { if (!g.inds.length || !f(g)) continue; const d = Math.hypot(g.x - x, g.z - z); if (d < bd) { bd = d; b = g; } } return b; }
  /** steer real groups into something visible from here */
  spectacle() {
    const f = this.eco.focus, P = this.eco.pop, r = this.eco.rng(), day = this.eco.clock.day > .3; if (r < .4) { const h = this.nearGroup((g) => g.sp === 'tyrant' && !g.hunt && g.act !== 'sleep' && g.act !== 'feed', f.x, f.z, 1800), pg = h && P.groups.filter((g) => (g.sp === 'duckbill' || g.sp === 'threehorn' || g.sp === 'plateback') && !this.shielded(g) && Math.hypot(g.x - f.x, g.z - f.z) > 130 && Math.hypot(g.x - f.x, g.z - f.z) < 800 && Math.hypot(g.x - h.x, g.z - h.z) < 1450)[0]; if (pg) { h.director = { pg }; h.huntCd = 0; if (P.startHunt(h)) return this.spect = 'tyrant hunt'; h.director = null; } }
    if (day && r < .75) { const c = this.eco.carcasses.find((c) => c.meat > 0 && Math.hypot(c.x - f.x, c.z - f.z) < 1500), s = this.nearGroup((g) => g.sp === 'skywing' && !g.hunt, f.x, f.z, 3000); if (s && c) { s.carcass = c; for (const i of s.inds) i.hunger = Math.max(i.hunger, .5); P.begin(s, 'feed'); return this.spect = 'skywings over carcass'; } if (s) { s.director = { x: f.x + (this.eco.rng() - .5) * 300, z: f.z + (this.eco.rng() - .5) * 300 }; P.begin(s, 'soar'); return this.spect = 'skywings overhead'; } }
    const g = this.nearGroup((g) => g.S.role === 'herb' && g.waters.length && g.alarmT <= 0 && !g.full, f.x, f.z, 1100); if (g) { for (const i of g.inds) i.thirst = Math.max(i.thirst, .6); P.begin(g, 'drink'); return this.spect = g.sp + ' herd to water'; } return this.spect = null;
  }
  update(dt) {
    this.t += dt; const eco = this.eco, p = eco.player; if (p.present && !p.dead) this.play += dt; this.quiet = Math.max(0, this.quiet - dt); if ((this.acc += dt) < .3) return; const h = this.acc; this.acc = 0; let max = 0; const T = this._t ||= []; T.length = 0;
    if (p.present && !p.dead) for (const b of eco.brains) { let l = LEVEL[b.name] || 0; const i = b.ind, pred = i.S.role === 'pred', at = b.engaged || i.g.hunt?.prey.isPlayer || (l && b.aw > .5 && !(b.threat && b.pa > b.aw)); if (!at) l = pred && i.sp !== 'riverjaw' ? .22 : 0; if (!l) continue; const R = i.sp === 'tyrant' ? 170 : 90, d = b.playerD, v = l * clamp(1.25 - d / R); if (v < .05) continue; T.push({ c: b.c, id: i.sp, uid: b.c.uid, pos: b.c.pos, x: i.x, z: i.z, dist: d, level: v, state: !at ? 'near' : b.name === 'stalk' || b.name === 'besiege' || b.name === 'wary' || b.name === 'search' ? 'stalking' : l > .84 ? 'attacking' : b.name === 'observe' ? 'watching' : 'warning' }); if (v > max) max = v; }
    T.sort((a, b) => b.level - a.level); eco.threats = T; eco.danger += (max - eco.danger) * (1 - Math.exp(-h * (max > eco.danger ? 3 : .35))); if (eco.danger < .005) eco.danger = 0; this.tension = clamp(this.tension + (eco.danger > .5 ? h * .02 : -h * .004)); if (this.tension > .8) this.quiet = Math.max(this.quiet, 200);
    if ((this.next -= h) <= 0) { this.next = 200 + eco.rng() * 260; if (eco.danger < .3) this.spectacle(); }
  }
}
