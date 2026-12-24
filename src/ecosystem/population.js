// World-scale population. Every animal on the map is a persistent individual (Ind) in a group (Group). Groups own the plan
// (what the herd/pack is doing, where, along which path); individuals follow it cheaply while abstract, or through a Brain
// (brain.js) once promoted to a full Creature. The same group object drives both, so nothing resets at the promotion border.
import { clamp, smooth, rng, angDiff } from '../core/util.js';
import { SP, IDS, growth, ACTI, ACTS, YIELD } from './species.js';
import { NCELL, L } from './nav.js';
export const HOUR = 100;   // seconds of simulation per game hour (40 minute day)
let _id = 1;
export class Ind {
  constructor(id, sex, age, seed) { const S = SP[id]; this.id = _id++; this.sp = id; this.S = S; this.sex = sex; this.age = age; this.seed = seed; this.vari = .93 + (seed % 97) / 97 * .14; this.grow(); this.hp = this.maxHp; this.hunger = .3; this.thirst = .3; this.fatigue = .3; this.bleed = 0; this.limp = 0; this.fear = 0; this.x = this.z = this.y = 0; this.yaw = 0; this.vx = this.vz = 0; this.alt = 0; this.sx = 0; this.sz = 0; this.slotT = 0; this.g = null; this.c = null; this.b = null; this.dead = false; this.act = 0; this.seenPlayer = 0; }
  grow() { this.size = growth(this.S, this.age) * this.vari * (this.sex && this.sp !== 'tyrant' && this.sp !== 'raptor' ? 1 : .95); this.young = this.age < this.S.life * .1; const m = this.S.hp * Math.pow(this.size, 2.2); if (this.maxHp) this.hp += m - this.maxHp; this.maxHp = m; this.r = this.S.r * this.size; }
}
export class Group {
  constructor(id) { this.id = _id++; this.sp = id; this.S = SP[id]; this.inds = []; this.hx = this.hz = 0; this.grounds = []; this.waters = []; this.x = this.z = this.ax = this.az = 0; this.hd = 0; this.act = 'rest'; this.phase = 'do'; this.actT = 0; this.path = null; this.pi = 0; this.pending = 0; this.pace = 'walk'; this.hunger = this.thirst = this.fatigue = .3; this.alarmT = 0; this.alarmX = this.alarmZ = 0; this.fleeHd = 0; this.hunt = null; this.huntCd = 0; this.full = 0; this.acc = 0; this.nest = null; this.carcass = null; this.pts = null; this.site = null; this.socialCd = 0; this.rng = rng(this.id * 7 + 3); this.comp = 0; this.patchT = 0; this.d2 = 1e12; this.calm = 0; this.director = null; this.rad = 0; }
}
const SPREAD = { graze: 1, browse: 1.15, travel: .62, rest: .7, sleep: .5, social: .6, bathe: .8, drink: .8, shelter: .5, soar: 5, alert: .5, flee: .8, patrol: .5, hunt: .6 };
export class Population {
  constructor(eco) { this.eco = eco; this.groups = []; this.inds = []; this.carcasses = []; this.nests = []; this.K = {}; this.rng = rng(90210); this.deaths = { predation: 0, player: 0, age: 0, starvation: 0, thirst: 0, wounds: 0, eruption: 0 }; this.births = 0; this.kills = {}; this.log = []; this.rr = 0; this.anom = { stuck: 0, drowned: 0, offmap: 0, lost: 0, steep: 0 }; this.budget = {}; for (const k of IDS) this.budget[k] = new Float64Array(ACTS.length); this.hunts = { tried: 0, won: 0 }; this.day = 0; this._c = {}; this.dem = 0; }
  say(s) { this.log.push(this.eco.clock.stamp() + ' ' + s); if (this.log.length > 60) this.log.shift(); }
  // ---------------------------------------------------------------- seeding
  cellInfo(k, c = this._c) { const n = this.eco.nav, M = n.M; c.forest = M.forest[k] / 255; c.moisture = M.moisture[k] / 255; c.rock = M.rock[k] / 255; c.sand = M.sand[k] / 255; c.volcanic = M.volcanic[k] / 255; c.swamp = M.swamp[k] / 255; c.grass = M.grass[k] / 255; c.snow = M.snow[k] / 255; c.h = n.h[k]; c.sl = n.sl[k] / 100; c.dw = n.dw[k]; return c; }
  habitat(S, k) { const n = this.eco.nav; if (!S.flyer && !n.cost[S.cls][k]) return 0; if (!S.flyer && n.comp[S.cls].size[n.comp[S.cls].id[k]] < (S.aquatic ? 60 : 1200)) return 0; const c = this.cellInfo(k); if (c.snow > .4) return 0; return S.hab(c); }
  findHome(S, tries, gap, bias) {   // best of `tries` random cells, spaced from groups of the same species
    const n = this.eco.nav, sp = this.eco.world.spawn; let best = -1, bs = 0; const same = this.groups.filter((g) => g.sp === S.id), pred = this.groups.filter((g) => g.S.role === 'pred' && g.S !== S);
    for (let i = 0; i < tries; i++) {
      const k = S.aquatic ? n.shore[this.rng.int(n.shore.length)] : this.rng.int(NCELL); let s = this.habitat(S, k); if (s <= .02) continue; const x = n.cx(k), z = n.cz(k); if (n.dw[k] > S.water) continue; let q = 1e9; for (const g of same) q = Math.min(q, Math.hypot(g.hx - x, g.hz - z)); s *= Math.min(1, q / gap) * (.75 + .25 * this.rng());
      if (S.role === 'pred' && S.id !== 'fish') { const d = Math.hypot(x - sp[0], z - sp[2]), safe = S.id === 'tyrant' ? 1500 : S.id === 'raptor' ? 950 : 420; if (d < safe) continue; } if (S.id === 'raptor') for (const g of pred) if (g.sp === 'tyrant' && Math.hypot(g.hx - x, g.hz - z) < 500) s *= .6; if (bias) s *= bias(x, z); if (s > bs) { bs = s; best = k; }
    } return best;
  }
  seed() {
    const near = { duckbill: [[-520, 330, 260], [-1080, 700, 300]], longneck: [[60, 250, 420], [900, 700, 500]], threehorn: [[1000, 750, 420]], plateback: [[-760, 120, 260]], runner: [[-330, 60, 200], [1100, 1300, 500]], clubtail: [[-640, -200, 300]], tyrant: [[1500, 1750, 500], [-1300, 1700, 450]], raptor: [[-1300, -350, 350]], skywing: [[-330, 1180, 500]], riverjaw: [[-30, 1230, 260], [-140, 1650, 300]], fish: [[-380, 260, 160], [-560, 520, 200], [-300, 420, 200]] };
    for (const id of IDS) { const S = SP[id]; for (let i = 0; i < S.groups; i++) { const b = near[id]?.[i]; const k = this.findHome(S, b ? 900 : id === 'fish' ? 30 : 260, id === 'fish' ? 260 : S.range * 1.6, b ? (x, z) => Math.max(0, 1.4 - Math.hypot(x - b[0], z - b[1]) / b[2]) : null); if (k < 0) continue; this.found(id, k, S.size[0] + this.rng.int(S.size[1] - S.size[0] + 1)); } }
    for (const id of IDS) this.K[id] = this.inds.filter((i) => i.sp === id).length; this.recount();
  }
  /** create a group with n members at cell k */
  found(id, k, n, inds = null) {
    const nav = this.eco.nav, S = SP[id], g = new Group(id), r = this.rng; g.hx = nav.cx(k); g.hz = nav.cz(k); g.comp = nav.comp[S.cls].id[k]; g.ax = g.x = g.hx; g.az = g.z = g.hz; g.hd = r() * 6.28; this.groups.push(g);
    if (inds) for (const i of inds) this.join(i, g); else for (let q = 0; q < n; q++) { const young = q > 1 && r() < .24, i = new Ind(id, q === 0 ? 1 : r() < .42 ? 1 : 0, young ? r() * S.life * .1 : S.life * (.12 + r() * .7), 1 + r.int(1e6)); i.hunger = r() * .5; i.thirst = r() * .4; i.fatigue = r() * .5; this.inds.push(i); this.join(i, g); }
    this.plan(g); for (const i of g.inds) if (!inds) { i.x = g.x + (r() - .5) * S.spread * 1.6; i.z = g.z + (r() - .5) * S.spread * 1.6; if (S.aquatic || (!S.flyer && !nav.pass(S.cls, i.x, i.z))) { i.x = g.x; i.z = g.z; } i.yaw = r() * 6.28; }
    if (S.aquatic) this.aquaPlace(g, true); return g;
  }
  join(i, g) { if (i.g) { const a = i.g.inds, q = a.indexOf(i); if (q >= 0) a.splice(q, 1); if (i.c) i.g.full--; } i.g = g; g.inds.push(i); if (i.c) g.full++; this.slot(i); }
  slot(i) { const g = i.g, S = g.S, n = Math.max(1, g.inds.length), a = this.rng() * 6.283, d = Math.sqrt(this.rng()) * S.spread * Math.sqrt(n / 7 + .2); i.sx = Math.cos(a) * d; i.sz = Math.sin(a) * d * 1.3; if (i === g.inds[0]) { i.sx *= .3; i.sz = Math.abs(i.sz) * .5 + S.spread * .3; } }
  /** range layout: feeding grounds, watering places, nest */
  plan(g) {
    const nav = this.eco.nav, S = g.S, r = this.rng; g.waters.length = 0; g.grounds.length = 0; if (S.id === 'fish') { g.site = nav.ws[nav.cell(g.hx, g.hz)]; return; }
    const cand = []; if (S.water < 1e6) for (const k of nav.shore) { const d = Math.hypot(nav.cx(k) - g.hx, nav.cz(k) - g.hz); if (d < S.water * 1.25 && nav.comp[S.cls].id[k] === g.comp) cand.push([d * (.8 + .4 * r()), k]); }
    cand.sort((a, b) => a[0] - b[0]); for (const [, k] of cand) { if (g.waters.every((q) => Math.hypot(nav.cx(q) - nav.cx(k), nav.cz(q) - nav.cz(k)) > 140)) g.waters.push(k); if (g.waters.length >= 3) break; }
    if (!S.aquatic) for (let i = 0; i < 3; i++) { let b = -1, bs = 0; for (let t = 0; t < 26; t++) { const a = r() * 6.283, d = Math.sqrt(r()) * S.range * .45, k = nav.cell(g.hx + Math.cos(a) * d, g.hz + Math.sin(a) * d); if (!S.flyer && nav.comp[S.cls].id[k] !== g.comp) continue; let s = this.habitat(S, k); for (const q of g.grounds) s *= Math.min(1, Math.hypot(nav.cx(q) - nav.cx(k), nav.cz(q) - nav.cz(k)) / 220 + .1); if (s > bs) { bs = s; b = k; } } if (b >= 0) g.grounds.push(b); } if (!g.grounds.length) g.grounds.push(nav.cell(g.hx, g.hz));
    if (!S.aquatic && !g.nest && g.inds.some((i) => i.age < S.life * .05)) this.makeNest(g);
  }
  makeNest(g) { const w = this.eco.world, x = g.hx + (g.rng() - .5) * 30, z = g.hz + (g.rng() - .5) * 30; if (w.slopeAt(x, z) > .5 || w.depthAt(x, z) > 0) return; g.nest = { id: _id++, sp: g.sp, x, z, y: w.heightAt(x, z), eggs: 3 + g.rng.int(5), t: 0, hatch: 14 + g.rng() * 16, g, seed: g.id }; this.nests.push(g.nest); }
  aquaPlace(g, snap) { // riverjaw + fish live along a shoreline
    const nav = this.eco.nav, S = g.S; if (S.id === 'riverjaw') { if (!g.pts || snap) { const k = nav.ws[nav.cell(g.hx, g.hz)]; g.pts = k >= 0 ? nav.shoreLine(k, 9, 11) : []; } if (snap) for (const i of g.inds) { const p = g.pts[g.rng.int(g.pts.length)]; if (p) { i.x = p.x + p.nx * 3; i.z = p.z + p.nz * 3; } } } else { const p = this.deepNear(g.hx, g.hz, 40, .7); if (p) { g.ax = g.x = p.x; g.az = g.z = p.z; if (snap) for (const i of g.inds) { i.x = p.x; i.z = p.z; } } }
  }
  deepNear(x, z, r, dmin) { const w = this.eco.world; for (let t = 0; t < 14; t++) { const a = this.rng() * 6.283, d = 4 + this.rng() * r, X = x + Math.cos(a) * d, Z = z + Math.sin(a) * d; if (w.depthAt(X, Z) > dmin && w.depthAt(X + 3, Z) > dmin * .7 && w.depthAt(X - 3, Z) > dmin * .7) return { x: X, z: Z }; } return null; }
  recount() { const p = this.pop = {}; for (const id of IDS) p[id] = 0; for (const i of this.inds) p[i.sp]++; return p; }
  // ---------------------------------------------------------------- tick
  /** round-robin: every group ticks at 4 Hz near the player, 1 Hz elsewhere; cost is spread over frames */
  update(dt) {
    const G = this.groups, fx = this.eco.focus.x, fz = this.eco.focus.z, n = Math.min(G.length, Math.max(6, Math.ceil(G.length * dt * 5))); for (const g of G) g.acc += dt;
    for (let q = 0; q < n; q++) { const g = G[this.rr = (this.rr + 1) % G.length]; if (!g) continue; g.d2 = (g.x - fx) ** 2 + (g.z - fz) ** 2; const iv = g.d2 < 1.44e6 || g.full ? .25 : 1; if (g.acc < iv) continue; const d = Math.min(g.acc, 3); g.acc = 0; this.tick(g, d); }
    this.dem += dt; if (this.dem > 5) { this.demography(this.dem / HOUR); this.dem = 0; }
  }
  tickAll(dt) { for (const g of this.groups.slice()) { g.d2 = (g.x - this.eco.focus.x) ** 2 + (g.z - this.eco.focus.z) ** 2; this.tick(g, dt); } this.dem += dt; if (this.dem > 5) { this.demography(this.dem / HOUR); this.dem = 0; } }
  activity(S) { const c = this.eco.clock; return clamp(c.day + c.nightF * S.night + c.crep * S.crep, .04, 1.2); }
  tick(g, dt) {
    const H = dt / HOUR, S = g.S; if (!g.inds.length) { this.dissolve(g); return; }
    this.needs(g, H); if (g.huntCd > 0) g.huntCd -= H; if (g.socialCd > 0) g.socialCd -= H; g.calm += dt;
    if (S.id === 'fish') { this.fish(g, dt); return; }
    if (g.alarmT > 0) { g.alarmT -= dt; if (g.act !== 'flee') this.startFlee(g); if (g.alarmT <= 0) { g.act = 'alert'; g.phase = 'do'; g.actT = 8 + g.rng() * 14; g.path = null; g.pace = 'walk'; } }
    else if (g.hunt) this.tickHunt(g, dt); else { if (g.phase === 'do') g.actT -= dt; if (g.actT <= 0 || (g.phase === 'do' && this.interrupt(g))) this.choose(g); }
    this.anchor(g, dt); this.members(g, dt);
  }
  needs(g, H) {
    const S = g.S, act = g.act, go = g.phase === 'go'; let h = 0, t = 0, f = 0; const eat = !go && (act === 'graze' || act === 'browse'), dr = !go && act === 'drink', sl = !go && act === 'sleep', re = !go && (act === 'rest' || act === 'bathe' || act === 'shelter'), hot = this.eco.clock.day * .5 + .7;
    for (const i of g.inds) {
      if (i.age < 1e9) i.age += H / 24; i.hunger = clamp(i.hunger + H * S.hunger * (sl ? .5 : 1) - (eat ? H * S.eat : 0)); if (S.id === 'skywing' && (act === 'soar') && !go) i.hunger = clamp(i.hunger - H * .11);
      if (S.id === 'riverjaw' && act === 'lurk') i.hunger = clamp(i.hunger - H * (i.hunger > .55 ? .024 : .008)); /* fish */ if (S.thirst) i.thirst = clamp(i.thirst + H * S.thirst * hot - (dr ? H * 1.9 : 0)); i.fatigue = clamp(i.fatigue + H * (sl ? -.14 : re ? -.06 : i.act === ACTI.flee || i.act === ACTI.chase ? .6 : .05));
      if (i.bleed > 0) { i.hp -= i.bleed * H * HOUR; i.bleed = Math.max(0, i.bleed - H * HOUR * .045 * (i.b ? 1 : 1.5) * (1 + i.S.mass / 9000)); if (i.hp <= 0 && !i.dead) { this.kill(i, i.lastHit === 'player' ? 'player' : 'wounds', i.lastHitG); continue; } } else if (i.hp < i.maxHp) { i.hp = Math.min(i.maxHp, i.hp + i.maxHp * H * .02); if (i.limp > 0) i.limp = Math.max(0, i.limp - H * .03); }
      if (i.hunger >= 1 && S.id !== 'fish') { i.starve = (i.starve || 0) + H; if (i.starve > 60) { this.kill(i, 'starvation'); continue; } } else i.starve = 0; if (i.thirst >= 1) { i.dry = (i.dry || 0) + H; if (i.dry > 40) { this.kill(i, 'thirst'); continue; } } else i.dry = 0;
      h += i.hunger; t += i.thirst; f += i.fatigue; if (!i.b) this.budget[g.sp][ACTI[this.shown(g)]] += H; else this.budget[g.sp][i.act] += H;
    } const n = Math.max(1, g.inds.length); g.hunger = h / n; g.thirst = t / n; g.fatigue = f / n;
  }
  shown(g) { if (g.act === 'flee') return 'flee'; if (g.hunt) return g.hunt.phase === 'approach' ? 'patrol' : g.hunt.phase; if (g.phase === 'go') return g.S.flyer ? 'soar' : g.S.role === 'pred' ? 'patrol' : 'travel'; return g.act in ACTI ? g.act : 'rest'; }
  interrupt(g) { // needs that end the present activity early
    const S = g.S, c = this.eco.clock; if (g.act === 'drink' && g.thirst < .06) return true; if ((g.act === 'graze' || g.act === 'browse') && g.hunger < .04) return true; if (g.act === 'sleep' && g.fatigue < .04) return true; if (g.act === 'feed') return !g.carcass || g.carcass.meat <= 0 || g.hunger < .02; if (c.storm > .6 && g.act !== 'shelter' && g.act !== 'sleep' && S.shy > .2 && g.rng() < .02) return true; return false;
  }
  // ---------------------------------------------------------------- choosing what to do
  choose(g) {
    if (g.phase === 'go' && g.path) return; const S = g.S, c = this.eco.clock, r = g.rng, act = this.activity(S), h = g.hunger, t = g.thirst, f = g.fatigue, U = {}, N = () => r() * .09; g.path = null; g.pts = S.aquatic ? g.pts : null; g.pace = 'walk'; const midday = smooth(10.5, 12.5, c.h) * (1 - smooth(14, 15.5, c.h));
    if (S.role === 'herb') {
      U.feed = Math.pow(h, 1.05) * (.2 + 1.15 * act) + N(); U.drink = g.waters.length && t > .28 ? (t - .12) * 1.5 + c.crep * .12 + N() : 0; U.sleep = f * (1.35 * c.nightF * (1 - S.night) + .06) + (c.nightF > .8 ? .1 : 0) + N(); U.rest = f * .5 + (1 - h) * .42 * (.45 + midday) + (g.act === 'graze' || g.act === 'browse' ? .08 : -.12) + N(); U.social = g.inds.length > 1 && g.socialCd <= 0 ? (1 - h) * .34 * (.35 + c.crep) * act + N() : 0;
      if ((S.id === 'duckbill' || S.id === 'longneck' || S.id === 'threehorn') && g.waters.length && g.act === 'drink') U.bathe = .3 * midday + .24 * r() * c.day; if (c.storm > .4) U.shelter = c.storm * .8 * (S.shy + .3); if (g.nest && c.day > .3) U.nest = .16 * r() + .08;
    } else if (S.id === 'riverjaw') { U.lurk = .28 + h * .5 + c.crep * .25 + N(); U.rest = .3 + c.day * .22 * (1 - h) + (c.h > 8 && c.h < 16 ? .12 : 0) + N(); U.sleep = f * .5 + N(); if (g.carcass?.meat > 0 && h > .15) U.feed = 1.2; }
    else if (S.id === 'skywing') { if (c.storm < .5) U.soar = (.3 + h * .5) * c.day + N(); U.rest = .22 + f * .4 + N() + c.storm * .4; U.sleep = c.nightF * 1.2; const q = c.day > .3 && c.storm < .5 && h > .16 && this.nearCarcass(g, 1900); if (q) { U.feed = .5 + h; g.carcass = q; } }
    else {
      U.rest = .24 + (1 - h) * .3 + f * .35 + midday * .1 + N(); U.sleep = f * (.25 + (1 - act) * .9) + N(); U.patrol = act * (.32 + .1 * h) + N(); U.drink = g.waters.length && t > .35 ? (t - .15) * 1.4 + N() : 0;
      if (h > .3 && g.huntCd <= 0) U.hunt = (h - .12) * 1.25 * (.25 + act) + N(); if (g.carcass && g.carcass.meat > 0 && h > .16) U.feed = .4 + h * 1.4; else { g.carcass = null; const q = h > .22 && this.nearCarcass(g, S.id === 'tyrant' ? 1100 : 750); if (q) { U.feed = .35 + h; g.cand = q; } } if (U.rest && g.carcass && h < .4) U.guard = .4 + (1 - h) * .3;
    }
    let b = 'rest', bs = -1; for (const k in U) if (U[k] > bs) { bs = U[k]; b = k; } this.begin(g, b);
  }
  begin(g, a) {
    const S = g.S, nav = this.eco.nav, r = g.rng, c = this.eco.clock; g.phase = 'do'; const go = (k, jit = 14) => { const x = nav.cx(k) + (r() - .5) * jit, z = nav.cz(k) + (r() - .5) * jit; this.go(g, x, z); };
    if (a === 'feed' && S.role === 'herb') {
      g.act = S.diet === 'tree' ? 'browse' : S.diet === 'both' ? (r() < .5 ? 'browse' : 'graze') : 'graze'; g.actT = 110 + r() * 150; g.patchT += g.actT; if (c.dayN - (g.rangeDay || 0) > 1.5 + (g.id % 5) * .35) { g.rangeDay = c.dayN; this.plan(g); }
      const G = g.grounds[(c.h < 12.5 ? 0 : 1) % g.grounds.length] ?? g.grounds[0], gx = nav.cx(G), gz = nav.cz(G), d = Math.hypot(gx - g.ax, gz - g.az); if (d > 150) go(G, 60); else if (r() < .55) { const an = r() * 6.283, x = g.ax + Math.sin(an) * 16, z = g.az + Math.cos(an) * 16; if (nav.pass(S.cls, x, z)) { g.ax = x; g.az = z; } } else { let b = -1, bs = 0; for (let t = 0; t < 9; t++) { const an = r() * 6.283, q = 25 + r() * 60, k = nav.cell(g.ax + Math.cos(an) * q, g.az + Math.sin(an) * q); if (nav.comp[S.cls].id[k] !== g.comp) continue; const s = this.habitat(S, k) * (1.3 - Math.hypot(nav.cx(k) - gx, nav.cz(k) - gz) / 400) * (.6 + .4 * r()); if (s > bs) { bs = s; b = k; } } if (b >= 0) go(b, 10); }
    } else if (a === 'drink' || a === 'bathe') { g.act = a; g.actT = a === 'drink' ? 75 + r() * 35 : 60 + r() * 70; if (a === 'drink') { let b = g.waters[0], bs = 1e9; for (const k of g.waters) { const d = Math.hypot(nav.cx(k) - g.ax, nav.cz(k) - g.az) * (.7 + r() * .6); if (d < bs) { bs = d; b = k; } } if (g.director?.water >= 0) { b = g.director.water; g.director = null; } g.site = b; } const s = g.site >= 0 && nav.shoreAt(g.site); if (s) this.go(g, s.x - s.nx * (4 + S.r * 2), s.z - s.nz * (4 + S.r * 2)); else go(g.site ?? g.waters[0]); }
    else if (a === 'sleep') { g.act = 'sleep'; g.actT = 260 + r() * 260; if (S.flyer || (Math.hypot(g.hx - g.ax, g.hz - g.az) > 60 && S.role === 'pred')) this.go(g, g.hx + (r() - .5) * 20, g.hz + (r() - .5) * 20); }
    else if (a === 'rest') { g.act = 'rest'; g.actT = 110 + r() * 150; if (S.flyer) this.go(g, g.hx + (r() - .5) * 20, g.hz + (r() - .5) * 20); else if (!S.aquatic && c.day > .5) { let b = -1, bs = nav.M.forest[nav.cell(g.ax, g.az)] / 255 + .12; for (let t = 0; t < 6; t++) { const an = r() * 6.283, k = nav.cell(g.ax + Math.cos(an) * 60, g.az + Math.sin(an) * 60); const s = nav.M.forest[k] / 255; if (s > bs && nav.comp[S.cls].id[k] === g.comp) { bs = s; b = k; } } if (b >= 0) go(b); } }
    else if (a === 'shelter') { g.act = 'shelter'; g.actT = 160 + r() * 120; let b = -1, bs = 0; for (let t = 0; t < 16; t++) { const an = r() * 6.283, k = nav.cell(g.ax + Math.cos(an) * r() * 200, g.az + Math.sin(an) * r() * 200), s = nav.M.forest[k] / 255; if (s > bs && nav.comp[S.cls].id[k] === g.comp) { bs = s; b = k; } } if (b >= 0) go(b); }
    else if (a === 'social') { g.act = 'social'; g.actT = 45 + r() * 60; g.socialCd = 2.5 + r() * 3; } else if (a === 'nest') { g.act = 'nest'; g.actT = 60 + r() * 60; this.go(g, g.nest.x + 6, g.nest.z + 5); }
    else if (a === 'patrol') { g.act = 'patrol'; g.actT = 20 + r() * 35; const an = Math.atan2(g.ax - g.hx, g.az - g.hz) + (.7 + r() * .9) * (g.id % 2 ? 1 : -1), d = S.range * (.25 + .4 * r()); let k = nav.nearest(S.cls, g.hx + Math.sin(an) * d, g.hz + Math.cos(an) * d, 10, 1, g.comp); if (g.director?.x !== undefined) { k = nav.nearest(S.cls, g.director.x, g.director.z, 12, 1, g.comp); g.director = null; } if (k >= 0) go(k); }
    else if (a === 'hunt') { if (!this.startHunt(g)) { g.huntCd = .8 + r() * .8; this.begin(g, 'patrol'); } } else if (a === 'guard') { g.act = 'guard'; g.actT = 90 + r() * 90; this.go(g, g.carcass.x + 9, g.carcass.z + 7); }
    else if (a === 'feed') { if (g.cand) { g.carcass = g.cand; g.cand = null; } const q = g.carcass; g.act = 'feed'; g.actT = 60 + r() * 60; const d = Math.hypot(q.x - g.ax, q.z - g.az); if (d > 14) this.go(g, q.x, q.z, d > 250 && S.pack ? 'trot' : 'walk'); }
    else if (a === 'soar') { g.act = 'soar'; g.actT = 90 + r() * 120; const an = r() * 6.283, d = 200 + r() * S.range * .6; this.go(g, g.hx + Math.sin(an) * d, g.hz + Math.cos(an) * d); if (g.director?.x !== undefined) { this.go(g, g.director.x, g.director.z); g.director = null; } }
    else if (a === 'lurk') { g.act = 'lurk'; g.actT = 150 + r() * 200; } else { g.act = 'rest'; g.actT = 60; }
  }
  go(g, x, z, pace = 'walk') { g.phase = 'go'; g.pace = pace; g.tx = x; g.tz = z; if (g.S.flyer) { g.path = [x, z]; g.pi = 0; return; } if (g.S.aquatic) { g.phase = 'do'; return; } const tok = ++g.pending; g.path = null; g.wait = 0; this.eco.nav.request(g.S.cls, g.ax, g.az, x, z, (p) => { if (g.pending !== tok || g.phase !== 'go') return; if (!p) { g.phase = 'do'; g.lost = (g.lost || 0) + 1; if (g.lost > 4) { this.anom.lost++; g.lost = 0; this.rescue(g); } return; } g.lost = 0; g.path = p; g.pi = 0; }); }
  rescue(g) { const k = this.eco.nav.nearest(g.S.cls, g.x, g.z, 40, 1200); if (k >= 0) { g.ax = this.eco.nav.cx(k); g.az = this.eco.nav.cz(k); g.comp = this.eco.nav.comp[g.S.cls].id[k]; if (Math.hypot(g.ax - g.hx, g.az - g.hz) > g.S.range) { g.hx = g.ax; g.hz = g.az; } this.plan(g); } }
  paceV(g) { const S = g.S; return S.flyer ? S.fly : g.pace === 'run' ? S.run * .85 : g.pace === 'trot' ? S.trot : S.walk; }
  anchor(g, dt) {
    if (g.phase !== 'go') { if (g.act === 'graze' && !g.full) { const x = g.ax + Math.sin(g.hd) * .1 * dt, z = g.az + Math.cos(g.hd) * .1 * dt; if (this.eco.nav.pass(g.S.cls, x, z)) { g.ax = x; g.az = z; } } return; }
    const p = g.path; if (!p) { g.wait = (g.wait || 0) + dt; if (g.wait > 20) { g.phase = 'do'; g.wait = 0; } return; } let v = this.paceV(g) * (g.S.flyer ? 1 : .92), m = v * dt;
    if (g.full) { const lead = 9 + g.S.spread * .6 + v * 2.5, d = Math.hypot(g.ax - g.x, g.az - g.z); if (d > lead) m *= Math.max(0, 1 - (d - lead) / 8); }
    while (m > 0) { const dx = p[g.pi] - g.ax, dz = p[g.pi + 1] - g.az, d = Math.hypot(dx, dz); if (d > .1) { const h = Math.atan2(dx, dz); g.hd += clamp(angDiff(g.hd, h), -dt * 1.2, dt * 1.2); } if (d <= m) { g.ax = p[g.pi]; g.az = p[g.pi + 1]; m -= d; g.pi += 2; if (g.pi >= p.length) { g.path = null; g.phase = 'do'; this.arrived(g); break; } } else { g.ax += dx / d * m; g.az += dz / d * m; break; } }
  }
  arrived(g) { const S = g.S; g.pace = 'walk'; if (g.act === 'drink' && g.site >= 0) g.pts = this.eco.nav.shoreLine(g.site, Math.min(16, g.inds.length + 2), Math.max(1.4, S.r * 2.5)); if (g.act === 'flee') g.alarmT = Math.min(g.alarmT, 2); if (g.act === 'feed') this.dispute(g); }
  members(g, dt) {
    const S = g.S, nav = this.eco.nav, moving = g.phase === 'go', k = (SPREAD[moving && !g.hunt ? (g.act === 'flee' ? 'flee' : 'travel') : g.act] || .7), sh = Math.sin(g.hd), ch = Math.cos(g.hd), n = g.inds.length; let X = 0, Z = 0, m = 0, R = 0, pi = 0; if (S.id === 'riverjaw') return this.jaws(g, dt);
    const vmax = moving ? this.paceV(g) * 1.3 : S.flyer ? S.fly : S.walk * .85;
    for (let q = 0; q < n; q++) {
      const i = g.inds[q]; X += i.x; Z += i.z; m++; R = Math.max(R, (i.x - g.x) ** 2 + (i.z - g.z) ** 2); if (i.b) continue; i.slotT -= dt; if (i.slotT < 0) { i.slotT = 18 + this.rng() * 45; if (!moving && g.act !== 'sleep' && g.act !== 'rest') this.slot(i); }
      let tx = g.ax + (i.sx * ch + i.sz * sh) * k, tz = g.az + (-i.sx * sh + i.sz * ch) * k; if (g.act === 'drink' && !moving && g.pts?.length) { const p = g.pts[pi++ % g.pts.length]; tx = p.x - p.nx * S.len * .2; tz = p.z - p.nz * S.len * .2; } if (g.act === 'feed' && !moving && g.carcass) { const a = q * 2.4; tx = g.carcass.x + Math.sin(a) * (S.r + 1.2); tz = g.carcass.z + Math.cos(a) * (S.r + 1.2); }
      if (S.flyer) { this.flyMember(g, i, q, tx, tz, dt); continue; }
      const dx = tx - i.x, dz = tz - i.z, d = Math.hypot(dx, dz), v = Math.min(d > 1.2 ? Math.max(d / 4, .3) : 0, vmax * (i.limp ? 1 - i.limp * .5 : 1)) ; if (v > .05) { let nx = i.x + dx / d * v * dt, nz = i.z + dz / d * v * dt; if (d < v * dt) { nx = tx; nz = tz; } if (!nav.pass(S.cls, nx, nz)) { const ax = g.ax - i.x, az = g.az - i.z, l = Math.hypot(ax, az) || 1; nx = i.x + ax / l * v * dt; nz = i.z + az / l * v * dt; this.slot(i); if (!nav.pass(S.cls, nx, nz) && l > 60) { nx = g.ax; nz = g.az; } } i.vx = (nx - i.x) / dt; i.vz = (nz - i.z) / dt; i.x = nx; i.z = nz; if (v > .25) i.yaw += clamp(angDiff(i.yaw, Math.atan2(i.vx, i.vz)), -dt * 1.5, dt * 1.5); } else { i.vx = i.vz = 0; if (g.act === 'drink' && g.pts?.length) { const p = g.pts[(pi - 1) % g.pts.length]; i.yaw = Math.atan2(p.nx, p.nz); } }
    }
    if (m) { g.x = X / m; g.z = Z / m; g.rad = Math.sqrt(R); if (g.full && !moving && !S.flyer && Math.hypot(g.ax - g.x, g.az - g.z) > 60) { g.ax = g.x; g.az = g.z; } }
  }
  flyMember(g, i, q, tx, tz, dt) {
    const w = this.eco.world, fly = g.phase === 'go' || g.act === 'soar'; let gy = Math.max(w.heightAt(i.x, i.z), w.waterLevelAt(i.x, i.z)); if (fly) { const t = this.eco.t * .11 + q * 1.7 + g.id, R = 38 + q * 9; tx = g.ax + Math.sin(t) * R; tz = g.az + Math.cos(t) * R; }
    const dx = tx - i.x, dz = tz - i.z, d = Math.hypot(dx, dz), v = Math.min(fly ? i.S.fly * 1.25 : Math.max(2, d), d / Math.max(dt, .3)); if (d > .8) { i.vx = dx / d * v; i.vz = dz / d * v; i.x += i.vx * dt; i.z += i.vz * dt; i.yaw += clamp(angDiff(i.yaw, Math.atan2(dx, dz)), -dt * 1.6, dt * 1.6); } else i.vx = i.vz = 0; const want = fly ? 55 + (q % 5) * 9 + (g.id % 7) * 5 : d > 25 ? 20 : 0; i.alt += clamp(want - i.alt, -9 * dt, 4.5 * dt); i.y = gy + i.alt;
  }
  jaws(g, dt) { // riverjaws hold a stretch of bank: lurking spots in the shallows, basking spots on the bank
    if (!g.pts) this.aquaPlace(g); const P = g.pts, w = this.eco.world; let X = 0, Z = 0; for (let q = 0; q < g.inds.length; q++) { const i = g.inds[q]; if (!i.b && P.length) { i.slotT -= dt; if (i.slotT < 0) { i.slotT = 120 + this.rng() * 260; i.spot = this.rng.int(P.length); } const p = P[(i.spot || 0) % P.length], bask = g.act === 'rest' || g.act === 'sleep', o = bask ? -4.5 : 3.6; let tx = p.x + p.nx * o, tz = p.z + p.nz * o; if (g.act === 'feed' && g.carcass) { tx = g.carcass.x + 2; tz = g.carcass.z + 2; } const dx = tx - i.x, dz = tz - i.z, d = Math.hypot(dx, dz), v = Math.min(d / 3, .9); if (d > .6) { i.x += dx / d * v * dt; i.z += dz / d * v * dt; i.vx = dx / d * v; i.vz = dz / d * v; i.yaw = Math.atan2(dx, dz); } else { i.vx = i.vz = 0; i.yaw += clamp(angDiff(i.yaw, Math.atan2(bask ? -p.nx : -p.nx, bask ? -p.nz : -p.nz)), -dt * .4, dt * .4); } } X += i.x; Z += i.z; } g.x = X / g.inds.length; g.z = Z / g.inds.length; g.ax = g.x; g.az = g.z;
    // abstract ambush: a herd drinking within reach
    if (!g.full && g.hunger > .3 && g.huntCd <= 0 && g.act !== 'sleep') for (const o of this.groups) if (o.act === 'drink' && o.phase === 'do' && g.S.prey[o.sp] && !o.full && (o.x - g.x) ** 2 + (o.z - g.z) ** 2 < 70 * 70) { g.huntCd = 1.5 + this.rng() * 2; this.hunts.tried++; const v = this.victim(g, o); if (v && this.rng() < g.S.success * g.S.prey[o.sp] * this.vuln(v)) { this.hunts.won++; g.carcass = this.kill(v, 'predation', g); if (g.carcass) { const p = P[(g.inds[0].spot || 0) % P.length]; if (p) { g.carcass.x = p.x; g.carcass.z = p.z; } } g.act = 'feed'; g.actT = 90; } this.alarm(o, g.x, g.z, 30); break; }
  }
  fish(g, dt) { const w = this.eco.world; g.actT -= dt; if (g.actT <= 0 || g.tx === undefined) { g.actT = 12 + this.rng() * 30; const p = this.deepNear(g.hx, g.hz, 46, .55); if (p) { g.tx = p.x; g.tz = p.z; } else { g.tx = g.ax; g.tz = g.az; } } const dx = g.tx - g.ax, dz = g.tz - g.az, d = Math.hypot(dx, dz), v = Math.min(.55, d) * dt; if (d > .5 && w.depthAt(g.ax + dx / d * 2, g.az + dz / d * 2) > .4) { g.ax += dx / d * v; g.az += dz / d * v; g.hd = Math.atan2(dx, dz); } else g.actT = Math.min(g.actT, 4); g.act = 'swim'; g.phase = 'do'; for (const i of g.inds) if (!i.b) { i.x = g.ax + i.sx * .8; i.z = g.az + i.sz * .8; i.yaw = g.hd; i.vx = Math.sin(g.hd) * .5; i.vz = Math.cos(g.hd) * .5; } g.x = g.ax; g.z = g.az; }
  // ---------------------------------------------------------------- fear
  alarm(g, x, z, sec = 25, heading) { if (g.S.role !== 'herb' && g.S.role !== 'scav' && g.S.id !== 'fish') return; g.alarmT = Math.max(g.alarmT, sec); g.alarmX = x; g.alarmZ = z; g.wantHd = heading; if (g.hunt) g.hunt = null; }
  startFlee(g) {
    const nav = this.eco.nav, S = g.S, away = g.wantHd ?? Math.atan2(g.x - g.alarmX, g.z - g.alarmZ); g.act = 'flee'; g.calm = 0; g.path = null; if (S.def !== 'flee' && g.S.nerve > .7 && !g.panic) { g.pace = 'walk'; g.phase = 'do'; g.act = 'alert'; g.actT = Math.min(g.alarmT, 25); g.alarmT = 0; return; } g.panic = false;
    const h = g.fleeHd = this.fleeHeading(g, away, 220), run = S.flyer ? 260 : Math.max(60, Math.min(230, nav.runway(S.cls, g.x, g.z, h, 230))); g.ax = g.x; g.az = g.z; if (!S.flyer && !nav.pass(S.cls, g.ax, g.az)) { const k = nav.nearest(S.cls, g.ax, g.az, 6, 1); if (k >= 0) { g.ax = nav.cx(k); g.az = nav.cz(k); } } g.phase = 'go'; g.pace = 'run'; g.path = [g.ax + Math.sin(h) * run, g.az + Math.cos(h) * run]; g.pi = 0; g.pending++; if (!g.full && this.rng() < .3) this.slot(g.inds[0]);
  }
  /** best escape direction: away from the threat, long clear runway, prefers cover for small animals and open ground for large ones, never into the herd's enemies */
  fleeHeading(g, away, max) { const nav = this.eco.nav, S = g.S; if (S.flyer) return away; let bh = away, bs = -1e9; for (let q = 0; q < 16; q++) { const a = away + (q % 2 ? 1 : -1) * Math.ceil(q / 2) * .3927, r = nav.runway(S.cls, g.x, g.z, a, max), s = Math.cos(a - away) * 1.1 + Math.min(1, r / max) * 1.5 + (r < 40 ? -1.5 : 0); if (s > bs) { bs = s; bh = a; } } return bh; }
  // ---------------------------------------------------------------- predation (abstract resolution; brains take over when promoted)
  vuln(v) { const hp = v.hp / v.maxHp; return (v.young ? 1.7 : 1) * (v.age > v.S.life * .85 ? 1.5 : 1) * (1.6 - .6 * hp) * (1 + v.limp * .6) * (v.g.inds.length < 3 ? 1.25 : 1); }
  victim(g, o) { let b = null, bs = 0; for (const i of o.inds) { if (i.dead) continue; const s = this.vuln(i) * (.6 + this.rng() * .8) * (g.sp === 'raptor' && i.S.mass * i.size ** 3 > 2500 ? .4 : 1); if (s > bs) { bs = s; b = i; } } return b; }
  startHunt(g) {
    const S = g.S, R = S.id === 'tyrant' ? 1500 : 1000; let b = null, bs = 0; for (const o of this.groups) { const p = S.prey[o.sp]; if (!p || !o.inds.length || o.alarmT > 0) continue; const d = Math.hypot(o.x - g.x, o.z - g.z); if (d > R || !this.eco.nav.same(S.cls, this.eco.nav.nearest(S.cls, o.x, o.z, 3, 1), this.eco.nav.nearest(S.cls, g.ax, g.az, 3, 1)) || this.eco.director.shielded(o, g)) continue; const s = p * (1.15 - d / R) * (.6 + .6 * g.rng()) * (g.director?.pg === o ? 5 : 1) * (S.pack ? clamp(g.inds.length / 4, .3, 1.3) : 1); if (s > bs) { bs = s; b = o; } }
    if (g.director?.pg) g.director = null; if (!b) return false; const v = this.victim(g, b); if (!v) return false; g.hunt = { prey: v, pg: b, phase: 'approach', t: 0, re: 0, total: 0 }; g.act = 'patrol'; this.hunts.tried++; return true;
  }
  tickHunt(g, dt) {
    const h = g.hunt, v = h.prey, S = g.S; if (v.isPlayer && (!g.full || v.dead || !v.present)) { this.endHunt(g, false, 1.5); return; } h.t += dt; h.total += dt; h.re -= dt; if (v.dead || h.total > 520 || (v.x - g.x) ** 2 + (v.z - g.z) ** 2 > 1700 ** 2) { this.endHunt(g, v.dead && h.won, .5); return; }
    const d = Math.hypot(v.x - g.x, v.z - g.z); if (g.full && d < 170) { if (h.phase === 'approach') { h.phase = 'stalk'; h.t = 0; } g.phase = 'do'; g.path = null; g.ax = g.x; g.az = g.z; if (h.t > 260) this.endHunt(g, false, 1); return; } // brains execute it
    if (h.phase === 'approach') { if (h.re <= 0) { h.re = 22; const w = this.eco.wind, a = Math.atan2(w.x, w.z); this.go(g, v.x + Math.sin(a) * 55, v.z + Math.cos(a) * 55, d > 420 && S.pack ? 'trot' : 'walk'); g.act = 'patrol'; } if (d < 95) { h.phase = 'stalk'; h.t = 0; h.lim = 15 + g.rng() * 30; g.path = null; g.phase = 'do'; } }
    else if (h.phase === 'stalk') { if (h.t > h.lim) { h.phase = 'chase'; h.t = 0; h.lim = 10 + g.rng() * 14; this.alarm(h.pg, g.x, g.z, 28); } }
    else if (h.phase === 'chase') { const k = Math.min(1, dt * .35); if (!v.b) { g.ax += (v.x - g.ax) * k; g.az += (v.z - g.az) * k; } if (h.t > h.lim) { const p = clamp(S.success * (.45 + S.prey[v.sp] * .75) * this.vuln(v) * (S.pack ? clamp(g.inds.length / 4, .4, 1.4) : 1), .02, .85); if (g.rng() < p) { h.won = true; this.hunts.won++; g.carcass = this.kill(v, 'predation', g); g.hunt = null; g.ax = v.x; g.az = v.z; g.act = 'feed'; g.phase = 'do'; g.actT = 90 + g.rng() * 60; g.huntCd = 5 + g.rng() * 6; this.arrived(g); } else { if (v.S.def !== 'flee' && g.rng() < .16) { const w = g.inds[g.rng.int(g.inds.length)]; this.hurt(w, w.maxHp * (.2 + g.rng() * .6), v.g); } else if (g.rng() < .35) { v.bleed += 1; v.hp -= v.maxHp * .12; } this.endHunt(g, false, 1.1); } } }
  }
  endHunt(g, won, cd) { g.hunt = null; g.phase = 'do'; g.path = null; g.act = 'rest'; g.actT = won ? 1 : 25 + g.rng() * 40; g.huntCd = won ? 5 : cd * (1.2 + g.rng() * 1.6); g.pace = 'walk'; }
  hurt(i, n, byG) { i.hp -= n; i.lastHit = null; i.lastHitG = byG; if (i.hp <= 0) this.kill(i, 'wounds', byG); }
  nearCarcass(g, R) { let b = null, bd = R; const S = g.S; for (const c of this.carcasses) { if (c.meat < c.meat0 * .06) continue; const d = Math.hypot(c.x - g.x, c.z - g.z); if (d > bd) continue; if (c.owner && c.owner !== g && c.owner.inds.length && this.might(c.owner) > this.might(g) * .8 && Math.hypot(c.owner.x - c.x, c.owner.z - c.z) < 60 && !S.flyer) continue; if (!S.flyer && !this.eco.nav.same(S.cls, this.eco.nav.nearest(S.cls, c.x, c.z, 3, 1), this.eco.nav.nearest(S.cls, g.ax, g.az, 3, 1))) continue; bd = d; b = c; } return b; }
  might(g) { let m = 0; for (const i of g.inds) m += i.S.hp * Math.pow(i.size, 2) * (i.S.role === 'pred' ? 1 : .2); return m; }
  dispute(g) { const c = g.carcass; if (!c) return; const o = c.owner; if (!o || o === g || !o.inds.length || g.S.flyer) { if (!g.S.flyer) c.owner = g; return; } if (Math.hypot(o.x - c.x, o.z - c.z) > 80) { c.owner = g; return; } if (this.might(g) > this.might(o)) { c.owner = g; o.carcass = null; o.act = 'patrol'; o.actT = 0; o.phase = 'do'; if (!o.full) this.begin(o, 'patrol'); this.say(`${g.sp} drove ${o.sp} off a ${c.sp} carcass`); this.stolen = (this.stolen || 0) + 1; } else { g.carcass = null; g.actT = 0; } }
  // ---------------------------------------------------------------- life and death
  kill(i, cause, byG) {
    if (i.dead) return i.carcass || null; i.dead = true; i.hp = 0; i.cause = cause; const g = i.g; this.deaths[cause] = (this.deaths[cause] || 0) + 1; if (cause === 'predation' && byG) { const k = byG.sp + '>' + i.sp; this.kills[k] = (this.kills[k] || 0) + 1; } if (i.sp !== 'fish') this.say(`${i.young ? 'young ' : ''}${i.sp} died: ${cause}${byG ? ' (' + byG.sp + ')' : ''}`);
    const a = g.inds, q = a.indexOf(i); if (q >= 0) a.splice(q, 1); if (i.c) g.full--; const e = this.inds.indexOf(i); if (e >= 0) { this.inds[e] = this.inds[this.inds.length - 1]; this.inds.pop(); } if (i.sp === 'fish' && !i.c) return null; const c = this.eco.makeCarcass(i, byG); i.carcass = c; this.eco.scentAdd(i.x, i.z, 'blood', 1); return c;
  }
  dissolve(g) { const k = this.groups.indexOf(g); if (k >= 0) this.groups.splice(k, 1); if (g.nest) { g.nest.g = null; } for (const o of this.groups) if (o.hunt?.pg === g && !o.hunt.prey) o.hunt = null; }
  demography(H) {
    const D = H / 24, r = this.rng, P = this.recount(); for (const id of IDS) if (P[id] < this.K[id] * .55 && r() < D * 1.2) this.immigrate(id);
    for (const i of this.inds) { i.grow(); if (i.age > i.S.life * (.88 + (i.seed % 25) / 100)) { this.kill(i, 'age'); break; } }
    for (const g of this.groups) {
      const S = g.S, K = this.K[g.sp] || 1, n = g.inds.length; const rate = S.births * clamp(1 + 6 * (K - P[g.sp]) / K, 0, 5) * n * D; if (n > 1 && n < S.size[1] * 1.7 && r() < rate) { this.birth(g); P[g.sp]++; }
      const N = g.nest; if (N) { N.t += H; if (N.t > N.hatch) { N.eggs = 0; if (N.t > N.hatch + 30) { this.nests.splice(this.nests.indexOf(N), 1); g.nest = null; } } }
      if (!S.aquatic && !S.flyer && n > S.size[1] * 1.45 && !g.full && r() < D * 3) { const k = this.findHome(S, 60, S.range, (x, z) => Math.max(.05, 1 - Math.hypot(x - g.hx, z - g.hz) / 2500)); if (k >= 0) { const m = g.inds.slice(-(n >> 1)), o = this.found(g.sp, k, 0, m); o.ax = g.ax; o.az = g.az; o.x = g.x; o.z = g.z; o.comp = g.comp; this.say(`${g.sp} herd split (${n - m.length}/${m.length})`); break; } }
      if (n === 1 && S.size[0] > 2 && !g.full) { const o = this.groups.find((q) => q !== g && q.sp === g.sp && q.inds.length < S.size[1] * 1.3 && Math.hypot(q.x - g.x, q.z - g.z) < 2600 && q.comp === g.comp && !q.full); if (o) { const i = g.inds[0]; if (Math.hypot(o.x - g.x, o.z - g.z) < 90) { this.join(i, o); break; } else if (!g.path) { g.act = 'patrol'; this.go(g, o.x, o.z, 'walk'); } } }
    }
  }
  birth(g) { const m = g.inds.find((i) => !i.sex && !i.young) || g.inds[0], i = new Ind(g.sp, this.rng() < .5 ? 1 : 0, .1, 1 + this.rng.int(1e6)); i.mother = m; i.x = m.x + 1; i.z = m.z + 1; i.y = m.y; i.yaw = m.yaw; this.inds.push(i); this.join(i, g); this.births++; if (!g.nest && !g.S.aquatic && !g.full && this.rng() < .5) this.makeNest(g); return i; }
  immigrate(id) { const S = SP[id], f = this.eco.focus, k = this.findHome(S, 120, S.range, (x, z) => Math.hypot(x - f.x, z - f.z) > 1200 ? 1 : 0); if (k < 0) return; this.found(id, k, S.size[0]); this.say(`${id} group wandered in`); this.immigrants = (this.immigrants || 0) + S.size[0]; }
  // ---------------------------------------------------------------- persistence (survival.save may store this)
  serialize() { return { v: 1, g: this.groups.map((g) => [g.sp, Math.round(g.hx), Math.round(g.hz), Math.round(g.ax), Math.round(g.az), g.inds.map((i) => [i.sex, +i.age.toFixed(2), i.seed, Math.round(i.x), Math.round(i.z), +i.hp.toFixed(1), +i.hunger.toFixed(2), +i.thirst.toFixed(2), +i.fatigue.toFixed(2)])]) }; }
  restore(o) { if (!o || o.v !== 1) return false; this.groups.length = 0; this.inds.length = 0; this.nests.length = 0; for (const [sp, hx, hz, ax, az, m] of o.g) { if (!SP[sp]) continue; const inds = m.map((a) => { const i = new Ind(sp, a[0], a[1], a[2]); i.x = a[3]; i.z = a[4]; i.hp = Math.min(i.maxHp, a[5]); i.hunger = a[6]; i.thirst = a[7]; i.fatigue = a[8]; this.inds.push(i); return i; }); const g = this.found(sp, this.eco.nav.cell(hx, hz), 0, inds); g.ax = g.x = ax; g.az = g.z = az; } this.recount(); return true; }
}
