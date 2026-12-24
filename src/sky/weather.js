// Weather state machine. Holds the current parameter set `p` (always a blend), the auto sequence, local effects (dawn mist, volcano ash, snow line).
import { clamp, lerp, smooth, damp, rng } from '../core/util.js';
//            cover type ext erode base thick cirrus deck dark haze(/m) hazeH mist(/m) mistH fogSun wind rain ash mie bolts aer
const K = ['cover', 'type', 'ext', 'erode', 'base', 'thick', 'cirrus', 'deck', 'dark', 'haze', 'hazeH', 'mist', 'mistH', 'fogSun', 'wind', 'rain', 'ash', 'mie', 'bolts', 'aer'];
const T = {
  clear:    [.13, 1.0, .042, .55, 1950, 1000, .30, 0.0, 1.0, 2.2e-5, 1200, .00012, 18, .03, .20, 0, 0, .75, 0, .022],
  fair:     [.40, 1.0, .042, .50, 1800, 1500, .42, 0.0, 1.0, 3.2e-5, 1100, .00030, 18, .04, .32, 0, 0, 1.0, 0, .027],
  overcast: [.93, .22, .030, .45, 1650, 1000, .30, .88, .60, 7.0e-5, 1000, .00080, 24, .04, .38, 0, 0, 2.0, 0, .050],
  mist:     [.30, .70, .032, .45, 1750, 900, .45, .10, 1.0, 1.1e-4, 700, .0085, 24, .12, .08, 0, 0, 2.2, 0, .050],
  rain:     [1.0, .35, .036, .40, 1500, 1700, .20, 1.0, .72, 2.4e-4, 1300, .0016, 40, .04, .55, .62, 0, 2.5, 0, .085],
  storm:    [1.0, 1.35, .042, .40, 1450, 3600, .20, 1.0, .34, 3.4e-4, 1500, .0014, 60, .03, 1.0, 1.0, 0, 2.5, 1, .10],
  ashfall:  [.92, .30, .040, .40, 1550, 1500, .10, .92, .40, 3.0e-4, 1500, .0008, 60, .10, .30, 0, 1.0, 5.0, 0, .12],
};
export const WEATHERS = Object.keys(T);
const NEXT = { clear: { fair: 6, overcast: 1, mist: 1.5 }, fair: { clear: 5, overcast: 3.5, mist: 1.5, rain: .7 }, overcast: { rain: 4, fair: 5, storm: 1 }, mist: { fair: 6, clear: 3, overcast: 1 }, rain: { storm: 1.3, overcast: 3, fair: 5 }, storm: { rain: 7, overcast: 3 }, ashfall: { overcast: 1 } };
const HOURS = { clear: [5, 11], fair: [5, 11], overcast: [2, 5], mist: [1.5, 3], rain: [1.2, 3], storm: [.8, 1.6], ashfall: [1, 2] };
const o3 = (a) => { const o = {}; K.forEach((k, i) => o[k] = a[i]); return o; };
export class Weather {
  constructor(ctx) { this.ctx = ctx; this.from = o3(T.fair); this.to = o3(T.fair); this.p = { ...o3(T.fair), cloudSpeed: 14, evolve: 4, shear: 260, windDir: { x: 1, z: 0 } }; this.name = 'fair'; this.k = 1; this.dur = 1; this.auto = true; this.left = 4; this.r = rng(4711 + (Date.now() % 9973)); this.wetness = 0; this.snow = 0; this.rain = 0; this.ash = 0; this.dawn = 0; this.base = null; this.act = .25; this.fx = {}; this.hum = .5; this.angle = .6; this.n = 0; this.ringMin = 0; }
  set(name, sec = 90) { if (!T[name]) return false; const was = this.name; this.name = name; if (sec <= 0) { this.from = o3(T[name]); this.to = this.from; this.k = 1; this.instant = true; } else { const c = {}; for (const k of K) c[k] = this.p[k + '_'] ?? this.p[k]; this.from = c; this.to = o3(T[name]); this.k = 0; this.dur = sec; } const h = HOURS[name]; this.left = h[0] + (h[1] - h[0]) * this.r(); if (was !== name || sec <= 0) this.ctx.events.emit('weather:change', name); return true; }
  /** forced: keep this weather until told otherwise */
  force(name, sec) { this.auto = false; return this.set(name, sec); }
  pickNext(h) { const w = { ...NEXT[this.name] }; if (w.mist) w.mist *= h > 2.5 && h < 7 ? 6 : 0; if (w.rain) w.rain *= h > 12 && h < 20 ? 1.6 : .8; if (w.storm) w.storm *= h > 13 && h < 22 ? 1.8 : .5; let s = 0; for (const k in w) s += w[k]; let x = this.r() * s; for (const k in w) if ((x -= w[k]) <= 0) return k; return 'fair'; }
  update(dt, dh, hours, cam) {
    const p = this.p, c = this.ctx, w = c.world, inst = this.instant; if (this.auto) { this.left -= dh; if (this.left <= 0) this.set(this.pickNext(hours), 70 + this.r() * 110); }
    if (this.k < 1) this.k = Math.min(1, this.k + dt / this.dur); const k = this.k * this.k * (3 - 2 * this.k), a = this.from, b = this.to;
    for (const q of K) p[q] = lerp(a[q], b[q], k); p.rain = lerp(a.rain, b.rain, b.rain > a.rain ? smooth(.45, 1, this.k) : smooth(0, .6, this.k)); p.bolts = lerp(a.bolts, b.bolts, smooth(.3, .9, this.k)); for (const q of K) p[q + '_'] = p[q];
    // slow surroundings probe: valley floor, humidity, distance to the volcano
    if (inst || this.n++ % 12 === 0) this.probe(cam, w); const vd = this.vd, near = smooth(2700, 900, vd); if (this.act > .25) this.act = Math.max(.25, this.act - dt / 240); const ashL = Math.max(p.ash, near * this.act * (.6 + .4 * Math.sin(c.time.t * .011))); this.ash = inst ? ashL : damp(this.ash, ashL, .3, dt); const extra = this.ash - p.ash; if (extra > .01) { p.dark *= 1 - .35 * extra; p.haze += extra * 2.5e-4; p.mie += extra * 2; p.ash = this.ash; }
    // dawn (and a little dusk) ground mist, strongest in calm humid lowland
    const dawn = smooth(3.6, 5.6, hours) * smooth(9.6, 7.0, hours) + .35 * smooth(18.6, 20.2, hours) * smooth(23.5, 21, hours); const calm = 1 - smooth(.25, .8, p.wind); this.dawn = dawn * calm * (.25 + .95 * this.hum); p.mist += .0034 * this.dawn * (1 - .75 * p.rain); p.haze += 2.6e-5 * dawn * this.hum * calm; p.mistH = lerp(p.mistH, 15, this.dawn * .5); p.fogSun += .02 * this.dawn;
    // inside a cloud deck on high peaks
    const inC = smooth(p.base - 160, p.base + 60, cam.y) * smooth(.7, .95, p.cover); if (inC > 0) { p.haze += inC * .012; p.hazeH = lerp(p.hazeH, 4000, inC); }
    if (this.base === null || inst) this.base = this.ringMin; else this.base = damp(this.base, this.ringMin, .35, dt);
    this.angle += dt * .004 * Math.sin(c.time.t * .0031 + this.name.length); p.windDir.x = Math.cos(this.angle); p.windDir.z = Math.sin(this.angle); p.cloudSpeed = 9 + 16 * p.wind; p.shear = 140 + 420 * p.wind; p.evolve = 2.5 + 5 * p.wind;
    const tc = c.sky.temperatureAt(cam.x, cam.z), cold = smooth(3, 0, tc); this.cold = cold; this.snow = p.rain * cold; this.rain = p.rain * (1 - cold);
    const soak = this.rain; if (inst) this.wetness = soak > .05 ? 1 : p.mist > .006 ? .12 : 0; else { const target = soak > .02 ? Math.min(1, .55 + soak) : Math.min(.22, p.mist * 22); this.wetness = target > this.wetness ? Math.min(target, this.wetness + dt * (.004 + soak * .028)) : Math.max(target, this.wetness - dt * (.0009 + .0022 * clamp(c.sky.sunElev / 40) * (1 - p.deck) + .001 * p.wind)); }
    this.instant = false;
  }
  probe(cam, w) { const x = cam.x, z = cam.z; let best = 1e9, m = 0, n = 0; for (const [r, k] of RINGS) for (let i = 0; i < k; i++) { const a = i / k * 6.2832 + r, px = x + Math.cos(a) * r, pz = z + Math.sin(a) * r, wl = w.waterLevelAt(px, pz), h = Math.max(w.heightAt(px, pz), wl === -Infinity ? -1e9 : wl), s = h + r * .055; if (s < best) best = s; if (r < 200) { const q = w.maskAt(px, pz, this._m ||= {}); m += clamp(q.moisture * .8 + q.swamp * .4 + (wl > -1e8 ? .5 : 0)); n++; } } this.ringMin = best + 1; this.hum = m / n; const v = w.volcano; this.vd = v ? Math.hypot(x - v.x, z - v.z) : 1e9; }
}
const RINGS = [[1, 1], [40, 6], [130, 8], [350, 10], [800, 12], [1500, 12]];
