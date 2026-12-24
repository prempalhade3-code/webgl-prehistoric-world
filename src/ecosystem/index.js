// The living world: see docs/ecosystem.md. This file wires the modules together, moves animals between the abstract simulation
// and full Creatures (promotion), and is the public API (ctx.ecosystem).
import * as THREE from 'three';
import { U } from '../core/globals.js';
import { clamp, rng } from '../core/util.js';
import { Nav } from './nav.js';
import { Clock } from './clock.js';
import { Population, HOUR } from './population.js';
import { SP, YIELD, ACTI } from './species.js';
import { Brain } from './brain.js';
import { applyDamage, onHit } from './combat.js';
import { Director } from './director.js';
import { MockCreatures } from './mock.js';
import { Overlay } from './debug.js';
const RIN = { longneck: 500, tyrant: 500, threehorn: 410, duckbill: 420, plateback: 380, clubtail: 330, raptor: 380, runner: 270, skywing: 460, riverjaw: 240, fish: 55 };
const CAP = 34, FISH_CAP = 9;
export default class Ecosystem {
  constructor(ctx) { this.ctx = ctx; this.t = 0; this.focus = new THREE.Vector3(1e6, 0, 1e6); this.brains = []; this.scents = []; this.carcasses = []; this.threats = []; this.danger = 0; this.wind = { x: 1, z: 0, strength: .3 }; this.stats = { population: {}, groups: 0, promoted: 0, brains: 0 }; this.rng = rng(4242); this.opts = {}; this.rr = 0; this.cd = 0; this.freeze = false; }
  async init(ctx) {
    this.world = ctx.world; this.phys = ctx.physics; const t0 = performance.now(); this.nav = new Nav(ctx.world).build(); const t1 = performance.now(); this.clock = new Clock(ctx, ctx.sky?.hours ?? 10); this.director = new Director(this); this.pop = new Population(this); this.pop.seed(); this.nests = this.pop.nests; this.carcasses = this.pop.carcasses; this.log = this.pop.log; const t2 = performance.now(); if (!this.opts.quiet) console.log(`[ecosystem] nav ${(t1 - t0).toFixed(0)}ms, ${this.pop.inds.length} animals in ${this.pop.groups.length} groups ${(t2 - t1).toFixed(0)}ms`);
    this.player = { isPlayer: true, id: 0, sp: 'human', S: { id: 'human', r: .35, hip: .9, eye: 1.6, hp: 100, mass: 75, def: 'flee', hearing: 1 }, x: 1e6, z: 1e6, y: 0, vx: 0, vz: 0, r: .35, size: 1, hp: 100, maxHp: 100, dead: true, present: false, speed: 0, eye: new THREE.Vector3(), limp: 0, wet: 0, young: false, attackers: 0 };
    if (!ctx.creatures) { this.mock = ctx.creatures = new MockCreatures(ctx); this.ownMock = true; }
    const E = ctx.events; E.on('creature:hit', (c, p, act) => onHit(this, c, p, act)); E.on('creature:death', (c) => { const i = c.brain?.ind; if (i && !i.dead) this.pop.kill(i, 'wounds'); });
    E.on('thunder', (d) => this.thunder(typeof d === 'number' ? d : 900)); E.on('lightning', (p, d) => { if (p && p.x !== undefined) this.shock(p.x, p.z, 260, .75); }); E.on('eruption', (s = 1) => this.eruption(s)); E.on('quake', (s = .5) => this.quake(s));
    E.on('player:step', (p, surf, s) => { if (p) this.noise(p.x, p.z, clamp((s || .3) * .22 * (surf === 'leaves' || surf === 'gravel' ? 1.5 : surf === 'water' ? 1.4 : surf === 'sand' || surf === 'grass' ? .7 : 1), 0, .5), 'player'); }); E.on('player:hurt', () => { this.scentAdd(this.player.x, this.player.z, 'blood', .5); }); E.on('tree:shake', (x, z, s) => { this.lastShake = this.t; });
    E.on('game:start', () => this.director.reset()); E.on('player:death', () => this.director.onPlayerDeath());
    if (!this.opts.headless) { this.overlay = new Overlay(this); try { const { SmallLife } = await import('./smalllife.js'), s = new SmallLife(this); await s.init(ctx); this.small = s; } catch (e) { console.error('[ecosystem] small life off', e.stack || e); } try { const { FarHerds } = await import('./far.js'); this.far = new FarHerds(this); } catch (e) { console.error('[ecosystem] far herds off', e.stack || e); } }
  }
  ready() { this.far?.ready?.(); if (this.ownMock) return; const sp = this.ctx.creatures?.species; if (sp) for (const id in sp) { const S = SP[id], s = sp[id]; if (!S || !s) continue; if (s.walkSpeed) S.walk = s.walkSpeed; if (s.trotSpeed) S.trot = s.trotSpeed; if (s.runSpeed) S.run = s.runSpeed; if (s.flySpeed) S.fly = s.flySpeed; } }
  /** how many others are already biting/holding T */
  attackersOn(T, me) { let n = 0; for (const b of this.brains) if (b !== me && b.name === 'chase' && b.atk?.T === T) n++; return n; }
  /** only one (two for big herds) defender charges a given threat at a time */
  claimCharge(b, T) { let n = 0; for (const o of b.ind.g.inds) if (o.b && o.b !== b && (o.b.name === 'charge' || o.b.name === 'stomp')) n++; if (n >= (b.ind.g.inds.length > 7 ? 2 : 1)) return false; return !T.isPlayer || this.director.allowDefence(b); }
  /** panic jumps to neighbouring herds */
  contagion(g, T) { for (const o of this.pop.groups) if (o !== g && o.alarmT <= 0 && o.S.role === 'herb' && Math.hypot(o.x - g.x, o.z - g.z) < 75 + g.rad && this.rng() < .3 + o.S.shy * .5) this.pop.alarm(o, T.x, T.z, 12 + this.rng() * 10); }
  /** bound by a thrown bola: cannot run for sec seconds */
  tangle(c, sec = 6) { const i = c?.brain?.ind; if (!i) return; i.tangled = this.t + sec; c.brain.hurt(this.player, 1, .02, {}); }
  // ------------------------------------------------------------------ frame
  update(ctx, dt) {
    if (!dt || this.freeze) return; this.t += dt; this.readWorld(ctx, dt); this.clock.update(dt); if (this.clock.jump) this.fastForward(this.clock.jump);
    this.nav.run(260); this.pop.update(dt); this.promotion(dt); this.runBrains(dt); if ((this.cd += dt) > 1) { this.carcassTick(this.cd); this.scentTick(this.cd); this.cd = 0; this.count(); } this.director.update(dt); if (this.ownMock) this.mock.update(ctx, dt); this.small?.update(ctx, dt);
  }
  lateUpdate(ctx, dt) { this.far?.update(ctx, dt); this.overlay?.update(ctx, dt); }
  readWorld(ctx, dt) {
    const p = this.player, P = ctx.player, w = ctx.wind; if (w && w.x !== undefined) { this.wind.x = w.x; this.wind.z = w.z; this.wind.strength = w.strength ?? .3; } else { const u = U.uWind.value; this.wind.x = u.x; this.wind.z = u.y; this.wind.strength = u.z; } const l = Math.hypot(this.wind.x, this.wind.z) || 1; this.wind.x /= l; this.wind.z /= l;
    if (P?.pos) { const nx = P.pos.x, nz = P.pos.z, j = Math.hypot(nx - p.x, nz - p.z); if (P.vel && P.vel.x !== undefined) { p.vx = P.vel.x; p.vz = P.vel.z; } else if (j < 5) { p.vx = (nx - p.x) / dt; p.vz = (nz - p.z) / dt; } p.x = nx; p.z = nz; p.y = P.pos.y; p.present = !this.opts.ghost && (!ctx.ui?.state || ctx.ui.state === 'playing' || ctx.ui.state === 'paused') && !(ctx.debug?.fly && ctx.ui); p.dead = !!P.state?.dead || !p.present; const S = P.state || {}; p.crouch = !!S.crouching; p.swim = !!(S.swimming || S.diving); p.aim = !!S.aiming; p.climb = !!S.climbing; p.speed = Math.hypot(p.vx, p.vz); p.noise = P.noise ?? clamp(p.speed / 7); p.wet = P.wet || 0; if (P.eye) p.eye.copy(P.eye); else p.eye.set(nx, P.pos.y + 1.6, nz); p.visible = P.visibility; p.hp = ctx.survival?.stats?.health ?? 100; this.focus.set(nx, P.pos.y, nz); }
    else { p.present = false; p.dead = true; const c = this.opts.focus || ctx.camera?.position; if (c) this.focus.set(c.x, c.y || 0, c.z); }
    this.playerSafe(ctx); if (p.present && p.speed > .5 && this.t - (p.trail || 0) > 7) { p.trail = this.t; this.scentAdd(p.x, p.z, 'human', .5 * (1 - p.wet * .7)); if ((ctx.survival?.stats?.bleeding || 0) > 5) this.scentAdd(p.x, p.z, 'blood', .5); }
  }
  /** what protects the player right now: fire, torch, cave, water, dense trees */
  playerSafe(ctx) {
    const p = this.player, s = ctx.survival; if (!p.present) return; const e = s?.equipped, eid = typeof e === 'string' ? e : e?.id; p.torch = ctx.player.torchLit ?? s?.torchFire?.lit ?? (typeof eid === 'string' && /torch|brand/.test(eid)); if ((this._sf = (this._sf || 0) + 1) % 12) return;
    p.cave = !!ctx.landmarks?.insideAt?.(ctx.player.pos); p.shelter = ctx.landmarks?.shelterAt?.(ctx.player.pos) || 0; p.depth = this.world.depthAt(p.x, p.z); const m = this._mk ||= {}; this.world.maskAt(p.x, p.z, m); p.forest = m.forest; p.cover = ctx.vegetation?.coverAt?.(p.x, p.z) ?? m.forest * .5; p.canopy = ctx.vegetation?.canopyAt?.(p.x, p.z) ?? m.forest; p.fire = this.fireNear(p.x, p.z, 12);
  }
  /** distance to the nearest burning fire within r, or Infinity */
  fireNear(x, z, r) { const F = this.ctx.survival?.fires; let b = Infinity; if (F) for (const f of F) { if (f.lit === false || f.out || f.fuel === 0) continue; const q = f.pos || f, d = Math.hypot(q.x - x, q.z - z); if (d < b) b = d; } return b < r ? b : Infinity; }
  runBrains(dt) {
    const B = this.brains, fx = this.focus.x, fz = this.focus.z; this.player.attackers = 0; for (let q = B.length - 1; q >= 0; q--) if (B[q].c.gone) { const b = B[q], i = b.ind; b.stop(); B.splice(q, 1); i.b = null; i.c = null; if (!i.dead) { i.g.full--; } } for (const b of B) if (b.engaged) this.player.attackers++;
    for (let q = B.length - 1; q >= 0; q--) { const b = B[q]; b.acc += dt; const d2 = (b.ind.x - fx) ** 2 + (b.ind.z - fz) ** 2; b.d2 = d2; const iv = b.hot ? .07 : d2 < 3600 ? .1 : d2 < 28900 ? .16 : .3; if (b.acc >= iv) { const d = Math.min(b.acc, .5); b.acc = 0; try { b.tick(d); } catch (e) { b.err = (b.err || 0) + 1; if (b.err < 3) console.error('[brain ' + b.ind.sp + ' ' + b.name + ']', e.stack || e); b.set('idle'); } } }
  }
  // ------------------------------------------------------------------ promotion
  radius(id) { return RIN[id] * clamp(this.ctx.quality?.get?.('creature.lod') ?? 1, .75, 1.2); }
  promotion(dt) {
    const f = this.focus, ql = this.ctx.quality?.get?.('creature.lod') ?? 1, cap = this.opts.cap ?? Math.round(CAP * clamp(ql, .6, 1.3)); const jumped = Math.hypot(f.x - (this._px ?? 1e9), f.z - (this._pz ?? 1e9)) > 120; if (jumped) this.burst = 1.2; this._px = f.x; this._pz = f.z; if (this.burst > 0) this.burst -= dt; let budget = this.burst > 0 ? 8 : 1;
    // demote
    const B = this.brains; let nf = 0, na = 0, far = null, fd = 0; for (let q = B.length - 1; q >= 0; q--) { const b = B[q], i = b.ind, d = Math.sqrt((i.x - f.x) ** 2 + (i.z - f.z) ** 2), R = this.radius(i.sp) * (b.partner ? 1.45 : 1.14) + 25; if (d > R || (i.gone)) { this.demote(b); continue; } if (i.sp === 'fish') nf++; else { na++; if (d > fd && !b.engaged && !b.hot) { fd = d; far = b; } } }
    for (const c of this.carcasses) if (c.c) { if (Math.hypot(c.x - f.x, c.z - f.z) > 480) this.dropCarcassBody(c); else na += .3; } else if (Math.hypot(c.x - f.x, c.z - f.z) < 400 && budget > 0) { this.spawnCarcassBody(c); budget--; }
    // promote the nearest candidates
    while (budget-- > 0) { let best = null, bd = 1e9; for (const g of this.pop.groups) { const R = this.radius(g.sp), P = g.hunt && g.hunt.prey?.c ? 1.3 : 1; if ((g.x - f.x) ** 2 + (g.z - f.z) ** 2 > (R * P + 160) ** 2) continue; if (g.sp === 'fish' && nf >= FISH_CAP) continue; for (const i of g.inds) { if (i.c) continue; const d = Math.sqrt((i.x - f.x) ** 2 + (i.z - f.z) ** 2); if (d > R * P) continue; const s = d * (i.S.role === 'pred' ? .6 : 1) + (i.sp === 'fish' ? 100 : 0); if (s < bd) { bd = s; best = i; } } } if (!best) break; if (best.sp !== 'fish' && na >= cap) { if (far && fd > bd + 45) { this.demote(far); far = null; na--; } else break; } this.promote(best); if (best.sp === 'fish') nf++; else na++; }
  }
  promote(i) {
    const C = this.ctx.creatures; if (!C?.spawn) return; const S = i.S, p = this._tp ||= new THREE.Vector3(); p.set(i.x, 0, i.z); if (!S.flyer && !S.aquatic) { p.y = this.world.heightAt(i.x, i.z); this.phys.depenetrate(p, Math.min(1.6, i.r * .7), 2); } const c = C.spawn(i.sp, { x: p.x, z: p.z, yaw: i.yaw, scale: i.size, seed: i.seed, sex: i.sex, young: i.young, alt: i.alt, y: S.flyer ? i.y : undefined, flying: i.alt > 3 }); if (!c) return;
    i.c = c; i.x = p.x; i.z = p.z; i.g.full++; const b = i.b = new Brain(this, i, c); c.brain = b; b.start(); this.brains.push(b); this.far?.swap(i, false); return b;
  }
  demote(b) { const i = b.ind, q = this.brains.indexOf(b); if (q >= 0) { this.brains[q] = this.brains[this.brains.length - 1]; this.brains.pop(); } b.stop(); if (!i.dead) { i.x = b.c.pos.x; i.z = b.c.pos.z; i.y = b.c.pos.y; i.yaw = b.c.yaw; i.vx = i.vz = 0; i.g.full--; this.ctx.creatures.despawn(b.c); this.far?.swap(i, true); i.c = null; } i.b = null; }
  /** the player slept or time was skipped: run the abstract world forward */
  fastForward(h) { h = Math.min(h, 14); for (const b of this.brains.slice()) this.demote(b); const n = Math.ceil(h * HOUR / 2.5), h1 = this.clock.h; for (let q = 0; q < n; q++) { this.clock.h = (h1 - h * (1 - q / n) + 24) % 24; this.clock.derive(); this.t += 2.5; this.nav.run(4000); this.pop.tickAll(2.5); if (q % 8 === 0) this.carcassTick(20); } this.clock.h = h1; this.clock.derive(); this.burst = 1.5; }
  // ------------------------------------------------------------------ carcasses
  makeCarcass(i, byG) {
    const w = this.world, y0 = YIELD[i.sp], k = Math.max(.2, i.size * i.size), y = w.heightAt(i.x, i.z); const eco = this; const c = { id: i.id, uid: i.c?.uid ?? null, sp: i.sp, species: i.sp, ind: i, c: i.c, x: i.x, z: i.z, y, pos: new THREE.Vector3(i.x, y, i.z), radius: Math.max(.8, i.r * 1.5), size: i.size, young: i.young, meat0: i.S.mass * i.size ** 3 * .42, meat: 0, age: 0, fresh: 1, owner: byG && byG.S?.role === 'pred' ? byG : null, yaw: i.yaw, cause: i.cause, taken: 0, yields: { meat: Math.ceil(y0[0] * k), hide: Math.ceil(y0[1] * k), bone: Math.ceil(y0[2] * k), tooth: i.young ? 0 : y0[3], sinew: Math.ceil(y0[4] * k) }, label: `${i.young ? 'young ' : ''}${i.sp} carcass`,
      /** player butchering: take up to n of a kind, returns what was obtained */ take(kind, n = 1) { const a = Math.min(n, this.yields[kind] || 0); this.yields[kind] -= a; if (kind === 'meat' && a) { this.meat -= this.meat0 / Math.max(1, this.my0) * a; this.taken += a; } if (a) eco.scentAdd(this.x, this.z, 'blood', .3); return a; } }; c.meat = c.meat0; c.my0 = c.yields.meat; this.carcasses.push(c); if (c.owner) { const g = c.owner; g.carcass = c; g.hunt = null; g.phase = 'do'; g.act = 'feed'; g.actT = 120; g.path = null; g.ax = c.x; g.az = c.z; g.huntCd = 5; this.pop.hunts.won += g.full ? 1 : 0; }
    if (i.b) { const b = i.b; b.stop(); const q = this.brains.indexOf(b); if (q >= 0) { this.brains[q] = this.brains[this.brains.length - 1]; this.brains.pop(); } i.b = null; if (i.c) { i.c.setPose?.('stand'); i.c.lookAt?.(null); i.c.act('die'); } } if (this.carcasses.length > 26) this.removeCarcass(this.carcasses.reduce((a, q) => (q.c ? 0 : q.age) > (a.c ? 0 : a.age) ? q : a)); this.ctx.events.emit('ecosystem:carcass', c); return c;
  }
  spawnCarcassBody(c) { const b = this.ctx.creatures?.spawn?.(c.sp, { x: c.x, z: c.z, yaw: c.yaw, scale: c.size, seed: c.ind.seed, dead: true }); if (!b) { c.noBody = true; return; } c.c = b; c.uid = b.uid; b.carcass = c; b.act?.('die', { instant: true }); }
  dropCarcassBody(c) { if (c.c) { this.ctx.creatures?.despawn?.(c.c); c.c = null; } }
  removeCarcass(c) { this.dropCarcassBody(c); c.meat = 0; c.gone = true; const k = this.carcasses.indexOf(c); if (k >= 0) this.carcasses.splice(k, 1); }
  carcassTick(dt) {
    const H = dt / HOUR; for (let q = this.carcasses.length - 1; q >= 0; q--) { const c = this.carcasses[q]; if (c.c?.gone) { c.c = null; if (Math.hypot(c.x - this.focus.x, c.z - this.focus.z) < 400) { this.removeCarcass(c); continue; } } c.age += H; c.fresh = clamp(1 - (c.age - 4) / 26); if (c.c?.pos) { c.x = c.c.pos.x; c.z = c.c.pos.z; c.pos.copy(c.c.pos); } if (c.age > 8) c.meat -= c.meat0 * H * .022; const m = Math.max(0, Math.ceil(c.my0 * c.meat / c.meat0)); if (c.yields.meat > m) c.yields.meat = m; if (c.age > 6) c.rotten = true;
      const life = c.meat > c.meat0 * .02 ? 46 : Math.min(46, (c.emptyT = c.emptyT ?? c.age) + 14); if (c.age > life && (!c.c || Math.hypot(c.x - this.focus.x, c.z - this.focus.z) > 90 || c.age > life + 24)) this.removeCarcass(c); }
    for (const g of this.pop.groups) if (g.act === 'feed' && g.carcass && !g.full && g.phase === 'do') this.eat(g, g.carcass, H); }
  /** a group (abstract) or one animal (brain) eats from a carcass for H game hours */
  eat(g, c, H, one = null) { if (c.gone) { g.carcass = null; return; } for (const i of one ? [one] : g.inds) { if (i.hunger <= 0 || c.meat <= 0) continue; const meal = i.S.meal * i.size ** 2, a = Math.min(i.hunger, H * i.S.eat); i.hunger -= a; c.meat -= a * meal; } if (c.meat <= 0) { c.meat = 0; if (g.carcass === c) g.carcass = null; } }
  // ------------------------------------------------------------------ public API
  /** damage any animal. info {source:'player'|creature, kind, point:Vector3, dir:Vector3, part}. returns {dealt, part, killed} */
  damage(c, amount, info = {}) { return applyDamage(this, c, amount, info); }
  /** loudness: 0.1 = twig, 0.5 = running, 1 = shout/felled tree (about 130 m), 3 = tyrant roar */
  noise(x, z, loudness = .5, source = null) { if (loudness <= .01) return; if (source && source === this.ctx.player) source = 'player'; const R = 130 * loudness; for (const b of this.brains) { const d2 = (b.ind.x - x) ** 2 + (b.ind.z - z) ** 2; if (d2 < (R * b.S.hear * 1.2) ** 2 && b.c !== source) b.hear(x, z, loudness, Math.sqrt(d2), source); } }
  scent(x, z, kind, strength = 1) { this.scentAdd(x, z, kind, strength); }
  scentAdd(x, z, kind, s) { const L = this.scents; for (const o of L) if (o.kind === kind && (o.x - x) ** 2 + (o.z - z) ** 2 < 9) { o.s = Math.min(1.5, o.s + s * .5); return; } if (L.length > 90) L.shift(); L.push({ x, z, kind, s }); }
  scentTick(dt) { const L = this.scents, r = this.clock.rain; for (let q = L.length - 1; q >= 0; q--) { const o = L[q]; o.s -= dt * (o.kind === 'human' ? .0035 : .0011) * (1 + r * 3); if (o.s <= .02) L.splice(q, 1); } }
  /** strength 0..1 at which an animal at (x,z) smells a source at (sx,sz): scent travels downwind */
  smell(x, z, sx, sz, range) { const dx = x - sx, dz = z - sz, d = Math.hypot(dx, dz), a = d > .5 ? (dx * this.wind.x + dz * this.wind.z) / d : 1, R = range * (.28 + Math.max(0, a) ** 2 * (.7 + this.wind.strength * .9)); return d < R ? 1 - d / R : 0; }
  /** compact state for save games */ serialize() { return this.pop.serialize(); }
  restore(o) { for (const b of this.brains.slice()) this.demote(b); for (const c of this.carcasses.slice()) this.removeCarcass(c); return this.pop.restore(o); }
  count() { const s = this.stats; s.population = this.pop.recount(); s.total = this.pop.inds.length; s.groups = this.pop.groups.length; s.promoted = this.brains.length; s.carcasses = this.carcasses.length; s.births = this.pop.births; s.deaths = this.pop.deaths; s.kills = this.pop.kills; }
  // ------------------------------------------------------------------ world events
  shock(x, z, R, p) { for (const g of this.pop.groups) { if (g.sp === 'fish') continue; const d = Math.hypot(g.x - x, g.z - z); if (d < R && this.rng() < p * (1 - d / R) * (.35 + g.S.shy)) { g.panic = true; this.pop.alarm(g, x, z, 14 + this.rng() * 14); } } for (const b of this.brains) if (Math.hypot(b.ind.x - x, b.ind.z - z) < R * 1.6) b.startle(x, z, .8); }
  thunder(d) { const a = this.rng() * 6.283; this.shock(this.focus.x + Math.sin(a) * Math.min(d, 500), this.focus.z + Math.cos(a) * Math.min(d, 500), 420, .35); }
  eruption(s) { const v = this.world.volcano; if (!v) return; const R = 1100 + s * 1500; for (const g of this.pop.groups) { const d = Math.hypot(g.x - v.x, g.z - v.z); if (g.sp !== 'fish' && d < R) { g.panic = true; this.pop.alarm(g, v.x, v.z, 40 + this.rng() * 50); } } for (const b of this.brains) b.startle(v.x, v.z, 1); }
  quake(s) { for (const g of this.pop.groups) if (g.sp !== 'fish' && (g.x - this.focus.x) ** 2 + (g.z - this.focus.z) ** 2 < 1.4e6 && this.rng() < s * (.2 + g.S.shy * .8)) { g.panic = true; this.pop.alarm(g, g.x + this.rng() - .5, g.z + this.rng() - .5, 8 + this.rng() * 12); } for (const b of this.brains) b.startle(b.ind.x + (this.rng() - .5) * 9, b.ind.z + (this.rng() - .5) * 9, .6 + s * .4); }
}
