// Time of day, weather and wind as the animals feel them. Follows ctx.sky / ctx.wind when they are live, otherwise keeps its own time.
import { smooth, clamp } from '../core/util.js';
import { HOUR } from './population.js';
export class Clock {
  constructor(ctx, h = 10) { this.ctx = ctx; this.h = h; this.dayN = 0; this.jump = 0; this.storm = 0; this.rain = 0; this.last = null; this.derive(); }
  live() { const s = this.ctx.sky; return !!s && typeof s.hours === 'number' && typeof s.day === 'number'; }
  update(dt) {
    this.jump = 0; if (this.live()) { const h = this.ctx.sky.hours; if (this.last !== null) { let d = h - this.last; if (d < -12) d += 24; if (d < 0) d = 0; if (d > dt / HOUR + .3) this.jump = d; this.dayN += d / 24; } this.last = h; this.h = h; } else { const p = this.ctx.params?.get?.('t'); if (p && !this._p) { this.h = +p; this._p = true; } this.h += dt / HOUR; this.dayN += dt / HOUR / 24; if (this.h >= 24) this.h -= 24; }
    const w = this.ctx.sky?.weather; this.storm = w && typeof w === 'object' ? clamp(w.storm || 0) : (this.fakeStorm || 0); this.rain = w && typeof w === 'object' ? clamp(w.rain || 0) : this.storm; this.derive();
  }
  derive() { const h = this.h; this.day = smooth(5.2, 6.9, h) * (1 - smooth(18, 19.7, h)); this.nightF = 1 - this.day; const c = (m) => Math.exp(-((h - m) ** 2) / 1.6); this.crep = Math.min(1, c(6.2) + c(18.7)); /** light level 0..1 for sight */ this.light = .12 + .88 * this.day * (1 - .3 * this.storm); }
  stamp() { const d = Math.floor(this.dayN), h = Math.floor(this.h), m = Math.floor((this.h - h) * 60); return `d${d} ${String(h).padStart(2, '0')}:${String(m).padStart(2, '0')}`; }
}
