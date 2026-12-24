// Sky, atmosphere, weather. Owns the sun/sky/fog/wind/wet/cloud uniforms in U. See docs/sky.md.
import * as THREE from 'three';
import { pwNoise, clamp, lerp, smooth } from '../core/util.js';
import { Atmosphere, transmittance, E0 } from './atmosphere.js';
import { Clouds, PERIOD } from './clouds.js';
import { Dome } from './dome.js';
import { Weather } from './weather.js';
import { Precip } from './precip.js';
import { Lightning } from './lightning.js';
const LAT = 35 * Math.PI / 180, DEC = 12 * Math.PI / 180, DAY = 2400, LUNAR = 12, D2R = Math.PI / 180, V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z);
const celest = (ha, dec, o) => { const sd = Math.sin(dec), cd = Math.cos(dec), s = Math.sin(LAT), c = Math.cos(LAT), ch = Math.cos(ha); return o.set(-cd * Math.sin(ha), s * sd + c * cd * ch, -(c * sd - s * cd * ch)); };
export default class Sky {
  constructor(ctx) {
    this.ctx = ctx; this.hours = 7.2; this.day = 1; this.rate = 1; this.sun = V(0, 1, 0); this.moon = V(0, -1, 0); this.sunElev = 45; this.phase = ''; this.isNight = false; this.moonLight = 1; this.frame = 0; this.tmp = [0, 0, 0]; this.key = V(0, 1, 0); this.flash = 0;
    this.weather = { name: 'fair', cloud: .4, rain: 0, fog: 0, storm: 0, snow: 0, ash: 0, wet: 0 }; this.wind = ctx.wind = { x: 1, z: 0, strength: .3, gustAt: (x, z) => this.gust(x, z) }; this.gx = 0; this.gz = 0;
  }
  async init(ctx) {
    const tick = () => new Promise((r) => setTimeout(r, 0)), P = ctx.params, U = ctx.U; this.W = new Weather(ctx); ctx.sky = this; this.atm = new Atmosphere(ctx.renderer); this.clouds = new Clouds(ctx.renderer, ctx.quality); await this.clouds.init(tick); this.dome = new Dome(ctx, this.atm, this.clouds); await tick();
    this.precip = new Precip(ctx, this); this.bolts = new Lightning(ctx, this); this.precip.compile(); U.uSkyTex.value = this.dome.sky.texture; U.uCloudShadow.value = this.clouds.sh.texture;
    if (P.has('t')) this.hours = ((+P.get('t') || 0) % 24 + 24) % 24; const w = P.get('weather'); if (w) this.W.force(w, 0); else this.W.set('fair', 0);
    ctx.events.on('quality', () => { this.clouds.resize(); this.precip.resize(); this.force = true; }); ctx.events.on('eruption', (s) => { this.W.act = clamp(.4 + s, 0, 1.2); }); ctx.events.on('game:new', () => this.newGame()); this.force = true; this.update(ctx, 0);
  }
  newGame() { this.hours = 7.2; this.day = 1; this.W.auto = true; this.W.set('fair', 0); this.force = true; }
  /** small steps (sleep, time-lapse) are cheap; a jump rebuilds sky and clouds at once */
  setTime(h) { h = ((h % 24) + 24) % 24; const d = Math.abs(h - this.hours); this.hours = h; if (d > .35 && d < 23.65) { this.force = true; this.update(this.ctx, 0); } }
  /** blend to a weather over sec seconds; the automatic sequence goes on from there. sec = 0: at once, and held until autoWeather() (tests) */
  setWeather(name, sec = 90) { if (sec > 0) return this.W.set(name, sec); const ok = this.W.force(name, 0); this.force = true; this.update(this.ctx, 0); return ok; }
  autoWeather() { this.W.auto = true; }
  save() { return { hours: this.hours, day: this.day, weather: this.W.name, left: this.W.left, wet: this.W.wetness }; }
  load(o) { if (!o) return; this.hours = o.hours ?? 7.2; this.day = o.day ?? 1; this.W.auto = true; this.W.set(o.weather || 'fair', 0); this.W.left = o.left ?? 3; this.force = true; this.update(this.ctx, 0); if (o.wet !== undefined) this.W.wetness = o.wet; }
  sunElevation() { return this.sunElev; }
  gust(x, z) { const s = this.wind.strength, a = x * .018 - this.gx, b = z * .018 - this.gz; return s * (.35 + 1.05 * pwNoise(a, b) * pwNoise(a * 2.7 + 9, b * 2.7 + 9) * 2); }
  temperatureAt(x, z) {
    const w = this.ctx.world, h = Math.max(0, w.heightAt(x, z)), m = w.maskAt(x, z, this._tm ||= {}), p = this.W.p, diurnal = Math.cos((this.hours - 14.5) / 24 * 6.2832); const amp = (3.2 + 2.6 * (1 - p.deck)) * (1 - .4 * m.forest) + m.sand * 2;
    return 25.5 - h * .0215 + diurnal * amp - p.rain * 3.5 - p.wind * 1.2 - p.ash * 1.5 + m.volcanic * 4 + m.swamp * 1 - m.snow * 3 - (m.forest * 1.2) * clamp(diurnal);
  }
  /** the eye adapts to a low sun: pull its colour part of the way back to neutral, energy kept */
  warm(c, e) { const l = c.x * .3 + c.y * .6 + c.z * .1, k = .26 * smooth(16, 1, e); c.set(lerp(c.x, l, k), lerp(c.y, l, k), lerp(c.z, l, k)); }
  astro() {
    const ha = (this.hours - 12) / 24 * 6.283185, age = ((this.day - 1 + this.hours / 24) / LUNAR + .40) % 1; celest(ha, DEC, this.sun); celest(ha - age * 6.283185, .10 - DEC * .6 * Math.cos(age * 6.283185), this.moon); this.moonAge = age; this.sunElev = Math.asin(clamp(this.sun.y, -1, 1)) / D2R; this.moonFrac = (1 - this.sun.dot(this.moon)) / 2;
    const s = this.dome.star.value, q = (this._q ||= new THREE.Quaternion()).setFromAxisAngle(this._pole ||= V(0, Math.sin(LAT), -Math.cos(LAT)), ha + this.day / 60), m4 = (this._m4 ||= new THREE.Matrix4()), q2 = this._q2 ||= new THREE.Quaternion().setFromEuler(new THREE.Euler(1.12, .4, 2.05)); m4.makeRotationFromQuaternion(q2.clone().multiply(q)); s.setFromMatrix4(m4); this.dome.starInv.value.copy(s).transpose();
  }
  update(ctx, dt) {
    const U = ctx.U, W = this.W, cam = ctx.camera.position, D = this.dome, A = this.atm, r = ctx.renderer, force = this.force; if (force) { this.frame = 0; this.force = false; }
    const dh = dt / DAY * 24 * this.rate; this.hours += dh; if (this.hours >= 24) { this.hours -= 24; this.day++; } this.astro(); if (force) W.instant = W.instant || this.frame === 0; W.update(dt, dh, this.hours, cam); const p = W.p, e = this.sunElev, t = this.tmp;
    // --- key light: sun, then moon. Each fades to zero before the direction changes hands at -6 deg
    const camKm = clamp(cam.y / 1000, .02, 3), moonUp = this.moon.y, night = smooth(-5, -13, e), useMoon = e < -6; this.moonLight = Math.pow(this.moonFrac, 1.5); const L = this.key.copy(useMoon ? this.moon : this.sun); const deckT = lerp(1, useMoon ? .10 : .035, p.deck), col = U.uSunColor.value;
    if (!useMoon) { transmittance(camKm, this.sun.y, p.mie, t); const v = smooth(-1.2, .5, e) * deckT; col.set(E0[0] * t[0] * v, E0[1] * t[1] * v, E0[2] * t[2] * v); this.warm(col, e); } else { transmittance(camKm, moonUp, p.mie, t); const v = smooth(-6, -11, e) * smooth(-.01, .12, moonUp) * this.moonLight * deckT; col.set(.42 * t[0] * v, .50 * t[1] * v, .64 * t[2] * v); }
    const sd = U.uSunDir.value.copy(L), my = .035; if (sd.y < my) { const h = Math.hypot(sd.x, sd.z) || 1, k = Math.sqrt(1 - my * my) / h; sd.set(sd.x * k, my, sd.z * k); }
    // --- atmosphere drivers
    const AV = A.pView.u; AV.uSunPos.value.copy(this.sun); AV.uMoonPos.value.copy(this.moon); const g = 2.0 * Math.exp(.60 * clamp(.5 - e, 0, 9)) * smooth(-17, -11, e); /* sky gain; twilight is stretched because the night here is far brighter than a real one */ const tw = smooth(-1, -6, e); AV.uSunE.value.set(E0[0] * g * (1 - .22 * tw), E0[1] * g * (1 + .16 * tw), E0[2] * g * (1 + .38 * tw)); const me = this.moonLight * night * 1.3; AV.uMoonE.value.set(.17 * me, .20 * me, .26 * me); AV.uCamH.value = camKm; A.setMie(Math.round(p.mie * 12) / 12);
    D.u.uSunPos.value.copy(this.sun); D.nu.uMoonPos.value.copy(this.moon); D.nu.uMoonE.value.set(1, 1, moonUp > -.03 ? 1 : 0); D.nu.uNight.value = smooth(-5.5, -15, e); const na = smooth(2, -12, e) * lerp(1, .8, p.deck); D.nu.uNightAmb.value.set(.0050 * na, .0082 * na, .0152 * na);
    transmittance(3.2, this.sun.y, Math.min(p.mie, 1.6), t); const cs = D.u.uCloudSun.value; if (!useMoon) { const v = smooth(-3.6, -.6, e); cs.set(E0[0] * t[0] * v, E0[1] * t[1] * v, E0[2] * t[2] * v); this.warm(cs, e); } else { const v = smooth(-6, -11, e) * smooth(-.04, .10, moonUp) * this.moonLight; cs.set(.21 * v, .25 * v, .32 * v); }
    { const l = (cs.x * .3 + cs.y * .5 + cs.z * .2), k = p.deck * .9; cs.set(lerp(cs.x, l * .97, k), lerp(cs.y, l, k), lerp(cs.z, l * 1.05, k)); }
    D.pSky.u.uMistW.value = clamp((p.mist - .0004) * 150) * .85;
    transmittance(camKm, Math.max(this.sun.y, -.012), p.mie, t); D.nu.uSunDisc.value.set(E0[0] * t[0] * 34, E0[1] * t[1] * 34, E0[2] * t[2] * 34); D.u.uDeck.value.set(p.deck, p.aer, p.dark, W.ash);
    D.pAmb.u.uSunUp.value.copy(col).multiplyScalar(Math.max(0, sd.y) * lerp(1 - p.cover * .55, 1, p.deck));
    // --- fog, wind, wetness
    U.uFog.value.set(p.haze, p.hazeH, p.mist, p.mistH); U.uMistBase.value = W.base; U.uFogSun.value.set(p.fogSun, .76); U.uWind.value.set(p.windDir.x, p.windDir.z, p.wind, ctx.time.t); this.wind.x = p.windDir.x; this.wind.z = p.windDir.z; this.wind.strength = p.wind; const gs = dt * .16 * (1 + p.wind * 2); this.gx += p.windDir.x * gs; this.gz += p.windDir.z * gs; if (U.uGustOff) U.uGustOff.value.set(this.gx, this.gz); U.uWet.value = W.wetness; U.uRain.value = W.rain;
    // --- GPU work, spread over 8 frames
    const T = this.timed ? ctx.pipeline.timer : null; T?.begin('sky');  /* a query here overlaps the previous frame on tile-based GPUs and reads far too high, so it is opt-in: measure with sky.hold instead */ if (!this.hold || force) { if (force) { A.updateLuts(); A.updateView(); if (W.jump !== false) this.clouds.jump = 1; }
    this.clouds.update(p, L, cam, dt, p.windDir); if (force) { D.pAmb.render(r, D.amb); D.updateTex(false); D.updateTex(true); } else switch (this.frame % 20) { case 1: A.updateLuts(); break; case 3: A.updateView(); break; case 6: D.updateTex(false); break; case 9: D.mip(0); D.mip(3); break; case 11: D.mip(1); break; case 13: D.mip(2); break; case 15: D.mip(4); D.mip(5); break; case 17: for (let i = 6; i < 9; i++) D.mip(i); break; } } /* hold = dev switch to measure a frame without sky work */
    r.setRenderTarget(null); T?.end(); const so = this.clouds.shOff; U.uCloudShadowXf.value.set(1 / PERIOD, 0, so.x, so.z); D.stars.visible = D.nu.uNight.value > .01;
    this.precip.update(dt, cam, W); this.bolts.update(dt, cam, p.bolts); this.frame++;
    const y = this.weather; y.name = this.W.name === 'ashfall' || W.ash > .5 ? 'ashfall' : W.name; y.cloud = p.cover; y.rain = W.rain; y.snow = W.snow; y.ash = W.ash; y.storm = p.bolts; y.fog = clamp(p.mist * 90 + p.haze * 900); y.wet = W.wetness; this.isNight = e < -4;
    const ph = e > 9 ? 'day' : e < -7 ? 'night' : this.hours < 12 ? 'dawn' : 'dusk'; if (ph !== this.phase) { this.phase = ph; ctx.events.emit('day:phase', ph); }
  }
  lateUpdate(ctx, dt) { this.precip.late(ctx); }
}
