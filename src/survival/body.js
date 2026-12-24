// The body: slow needs, heat balance, wounds and sickness. All rates are per real second; one game hour is 100 s (a day is 40 minutes).
import { clamp, damp, smooth } from '../core/util.js';
export const TUNE = {
  hourSec: 100, graceSec: 600, graceMul: .45,
  hunger: 100 / 30, thirst: 100 / 17, energy: 100 / 27,           // points per game hour at rest
  sprintDrain: 4.6, swimDrain: 1.5, climbDrain: 4.5, regen: 13,    // stamina per second
  neutral: 17, coldRate: .0125, warmRate: .055,                    // °C felt, warmth per degree per second
  dmgHunger: .1, dmgThirst: .24, dmgCold: .17, dmgBleed: .9, dmgPoison: .7, heal: .13,
};
export class Body {
  constructor(s) { this.s = s; this.felt = 22; this.air = 22; this.fire = 0; this.shelter = 0; this.exhausted = false; this.mask = 0; this.visions = 0; this.blink = 0; this.lastHurt = ''; this.effects = []; this.t = 0; this.armour = 0; this.wade = 0; this._eT = 0; }
  reset() { Object.assign(this.s.stats, { health: 100, stamina: 100, hunger: 82, thirst: 62, warmth: 88, energy: 90, wet: 12, bleeding: 0, poison: 0 }); this.mask = this.visions = 0; this.exhausted = false; }
  /** worn items: insulation etc. */
  gear() { let insul = 0, wind = 1, dry = 1, armour = 0, wade = 0; for (const k in this.s.worn) { const w = this.s.items[this.s.worn[k]]?.wear; if (!w) continue; insul += w.insul; wind *= 1 - w.wind; dry *= 1 - w.dry; armour += w.armour || 0; wade ||= w.wade || 0; } this.armour = armour; this.wade = wade; return { insul, wind, dry }; }
  /** what the air feels like here, °C. Also fills this.air/.fire/.shelter */
  feels(pos, dt = 0) {
    const s = this.s, { ctx, stats } = s, sky = ctx.sky, g = this.gear(), w = sky?.weather || {}, night = s.isNight();
    let air = sky?.temperatureAt?.(pos.x, pos.z); if (!(air > -80 && air < 90)) { const h = s.hours(), d = Math.cos((h - 14.5) / 24 * 6.2832); air = 22 + 6 * d - Math.max(0, pos.y) * .0062 - (w.rain || 0) * 4; }
    this.shelter = s.shelterAt(pos); const wind = clamp(ctx.wind?.strength ?? .2) * (1 - this.shelter * .85) * g.wind * (1 - s.boon('wind')); this.fire = s.fire.warmthAt(pos); const wet = stats.wet / 100, swim = s.P.state?.swimming;
    let f = air - wind * 8 - wet * (6 + wind * 6) + g.insul * (1 - wet * .55) + this.fire + this.shelter * (night ? 4 : 1.5); if (swim) f -= 9 * (1 - s.boon('swim')); if (s.P.state?.sprinting) f += 5; if (night) f -= 16 * (1 - this.shelter * .8) * (1 - Math.min(1, this.fire / 12)); /* clear skies drink heat */
    if (!night && !this.shelter && (w.cloud ?? .3) < .6) f += 3 * (1 - (w.cloud ?? .3)); this.air = air; return f;
  }
  update(dt) {
    const s = this.s, S = s.stats, st = s.P.state || {}, p = s.P.pos, T = TUNE, h = dt / T.hourSec; this.t += dt; const grace = T.graceMul + (1 - T.graceMul) * smooth(0, T.graceSec, s.playTime), moving = st.moving, spr = st.sprinting && moving;
    this.felt = damp(this.felt, this.feels(p, dt), .6, dt); const hot = clamp((this.felt - this.fire * .85 - 32) / 10), wx = s.ctx.sky?.weather || {}, load = s.inv.load;
    // --- wetness
    const rain = (wx.rain || s.ctx.U.uRain.value || 0) * (1 - this.shelter), gear = this.gear(); if (st.swimming || st.diving) S.wet = Math.min(100, S.wet + 60 * dt); else { S.wet += rain * 2.6 * gear.dry * dt; const d = this.world().depthAt(p.x, p.z); if (d > .35 && !this.wade) S.wet = Math.min(100, Math.max(S.wet, Math.min(55, d * 55))); S.wet -= (.12 + clamp((this.felt - 14) / 20) * .35 + this.fire * .09) * (1 - Math.min(1, rain * 2)) * dt; } if (s.P.wet > .02) S.wet = Math.max(S.wet, Math.min(100, s.P.wet * 100 * gear.dry)); S.wet = clamp(S.wet, 0, 100);
    // --- needs
    S.hunger -= T.hunger * h * grace * (1 + (spr ? 1 : 0) + (S.warmth < 40 ? .4 : 0) + (st.swimming ? .6 : 0)) * (1 - s.boon('hunger')); S.thirst -= T.thirst * h * grace * (1 + (spr ? .9 : 0) + hot * .9) * (1 - s.boon('thirst')); S.energy -= T.energy * h * grace * (1 + (spr ? .5 : 0) + (S.poison > 10 ? .4 : 0)) * (st.resting ? .3 : 1);
    // --- warmth
    const df = this.felt - T.neutral; S.warmth += df < 0 ? df * T.coldRate * (.6 + .4 * grace) * (1 - s.boon('cold')) * dt : Math.min(.7, (df + 1) * T.warmRate) * dt;
    // --- stamina
    const cap = 100 * (.55 + .45 * smooth(0, 30, S.energy)) * (S.hunger < 8 ? .75 : 1), drain = (spr ? T.sprintDrain * (1 - s.boon('sprint')) * (1 - .05 * s.skill('endurance')) * (1 + Math.max(0, load - .7)) : 0) + (st.swimming ? T.swimDrain * (1 - s.boon('swim')) : 0) + (st.climbing ? T.climbDrain : 0);
    if (drain) { S.stamina -= drain * dt; if (spr) s.practise('endurance', dt * .05); } else S.stamina += T.regen * (1 + s.boon('stamina')) * (moving ? .6 : 1) * (S.warmth < 25 ? .5 : 1) * (S.thirst < 10 ? .5 : 1) * dt; S.stamina = clamp(S.stamina, 0, cap); if (S.stamina <= .5) this.exhausted = true; else if (S.stamina > 24) this.exhausted = false;
    // --- wounds and sickness
    if (S.bleeding > 0) { S.bleeding -= (S.bleeding > 45 ? .12 : .5) * (1 + s.boon('clot')) * (spr ? .3 : st.resting ? 1.6 : 1) * dt; } if (S.poison > 0) S.poison -= .36 * (S.thirst > 50 ? 1.25 : 1) * dt; this.visions = Math.max(0, this.visions - dt); this.mask = Math.max(0, this.mask - dt * (st.swimming ? 12 : 1 + rain * 3));
    let d = 0, why = this.lastHurt; const hurt = (v, r) => { if (v > 0) { d += v; why = r; } }; hurt(S.hunger <= 0 ? T.dmgHunger : 0, 'hunger'); hurt(S.thirst <= 0 ? T.dmgThirst : 0, 'thirst'); hurt(S.warmth <= 3 ? T.dmgCold : 0, 'cold'); hurt(S.bleeding / 100 * T.dmgBleed, 'bled'); hurt(S.poison > 3 ? S.poison / 100 * T.dmgPoison : 0, 'poison');
    if (d) S.health -= d * dt; else if (S.hunger > 30 && S.thirst > 25 && S.warmth > 30) S.health += T.heal * (S.hunger > 70 ? 1.5 : 1) * (st.resting || (this.fire > 5 && !moving) ? 3 : 1) * dt;
    for (const k in S) S[k] = clamp(S[k], 0, 100); S.health = Math.min(S.health, 100); if (S.health <= 0 && !s.dead) s.die(why || 'wounds');
    // --- falling asleep on your feet
    if (S.energy < 6 && !s.sleeping) { this._eT -= dt; if (this._eT < 0) { this._eT = 9 + Math.random() * 12; this.blink = 1; } } this.blink = Math.max(0, this.blink - dt * .8);
    if ((this._k = (this._k || 0) + 1) % 15 === 0) this.status();
  }
  world() { return this.s.ctx.world; }
  /** plain-language status list for the UI: [{id,name,text,good,level 0..1}] */
  status() {
    const S = this.s.stats, E = this.effects; E.length = 0; const a = (id, name, text, good, level = .5) => E.push({ id, name, text, good, level });
    if (S.bleeding > 2) a('bleeding', S.bleeding > 45 ? 'Deep wound' : 'Bleeding', S.bleeding > 45 ? 'It will not close by itself. Bind it.' : 'It is slowing.', false, S.bleeding / 100); if (S.poison > 3) a('poison', 'Sick', 'Your gut has turned to water. Bitterleaf helps. So does clean water.', false, S.poison / 100); if (this.visions > 0) a('visions', 'White dreams', 'The trees are leaning in to listen.', false, .5);
    if (S.warmth < 12) a('freezing', 'Freezing', 'Your hands do not close. Fire, now.', false, 1); else if (S.warmth < 35) a('cold', 'Shivering', 'Find a fire, a roof, or a skin.', false, .6); if (S.wet > 45) a('wet', 'Soaked', 'Wet skin loses heat fast.', false, S.wet / 100); if (this.felt > 34) a('hot', 'Parched air', 'You are drinking your own water.', false, .4);
    if (S.hunger < 12) a('starving', 'Starving', 'Your strength is eating itself.', false, 1); if (S.thirst < 12) a('parched', 'Parched', 'Your tongue is a piece of bark.', false, 1); if (S.energy < 15) a('tired', 'Failing', 'Sleep will take you standing up if you do not lie down.', false, .8); if (this.s.inv.load > 1) a('heavy', 'Overburdened', 'You cannot run like this.', false, .5);
    if (this.fire > 3) a('fire', 'By the fire', 'Warming, drying, mending.', true, .7); if (this.shelter > .4) a('shelter', 'Under cover', 'Out of wind and rain.', true, this.shelter); if (S.hunger > 78 && S.thirst > 60) a('fed', 'Well fed', 'Wounds mend faster.', true, .6); if (this.mask > 0) a('mask', 'Masked scent', 'You smell like riverbank.', true, clamp(this.mask / 300)); return E;
  }
  /** apply food / medicine from an item definition. returns a short line */
  consume(d) {
    const S = this.s.stats, e = d.eat, m = d.heal; let line = ''; if (e) { for (const k of ['hunger', 'thirst', 'energy', 'warmth', 'health']) if (e[k]) S[k] = clamp(S[k] + e[k], 0, 100); if (e.poison) { S.poison = clamp(S.poison + e.poison, 0, 100); line = 'Something is wrong with it.'; } if (e.sick && Math.random() < e.sick[0] * (1 - .08 * this.s.skill('foraging'))) { S.poison = clamp(S.poison + e.sick[1], 0, 100); line = 'It sits badly.'; } if (e.effect === 'visions') this.visions = 60; }
    if (m) { if (m.bleed) S.bleeding = Math.max(0, S.bleeding - m.bleed); if (m.poison) S.poison = Math.max(0, S.poison - m.poison); if (m.health) S.health = clamp(S.health + m.health, 0, 100); } return line;
  }
  /** a blow arrives. kind: bite|claw|blunt|fall|burn|... */
  hit(amount, info = {}) {
    const S = this.s.stats, k = info.kind || 'blunt'; let a = amount * (1 - Math.min(.6, (k === 'fall' ? this.s.boon('fall') : this.armour + this.s.boon('armour')))); S.health -= a; this.lastHurt = info.source?.id || info.source || k; if (/bite|claw|cut|pierce|horn|slash/.test(k)) S.bleeding = clamp(S.bleeding + a * 1.1, 0, 100); if (k === 'fall' && a > 25) S.stamina = 0; S.health = clamp(S.health, 0, 100); if (S.health <= 0 && !this.s.dead) this.s.die(this.lastHurt); return a;
  }
}
