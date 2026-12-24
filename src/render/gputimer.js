// GPU timings via EXT_disjoint_timer_query_webgl2 (queries cannot nest). Every 4th frame is split into passes, the others measure the whole frame,
// so the breakdown costs nothing most of the time. results: timer.ms[name] (smoothed), timer.last[name], timer.hist[name]
export class GpuTimer {
  constructor(gl) { this.gl = gl; this.ext = gl.getExtension('EXT_disjoint_timer_query_webgl2'); this.pend = []; this.free = []; this.ms = {}; this.last = {}; this.cur = null; this.hist = {}; this.n = 0; this.detail = false; this.every = 4; this.names = ['shadows']; this.want = null; }
  begin(n) { if (!this.ext || this.cur || this.pend.length > 90) return; const q = this.free.pop() || this.gl.createQuery(); this.gl.beginQuery(this.ext.TIME_ELAPSED_EXT, q); this.cur = { n, q }; }
  end() { if (this.cur) { this.gl.endQuery(this.ext.TIME_ELAPSED_EXT); this.pend.push(this.cur); this.cur = null; } if (!this.managed) this.poll(); }
  frameStart() { this.managed = true; this.poll(); const k = this.n++; this.detail = k % this.every === 0; if (this.detail) { this.want = this.names[Math.floor(k / this.every) % this.names.length]; } else this.begin('frame'); }
  /** start a named section (ends the previous one). Only one section is timed per frame: adjacent queries overlap on tile-based GPUs */
  pass(n) { if (!this.names.includes(n)) this.names.push(n); if (this.detail) { this.end(); if (n === this.want) this.begin(n); } }
  frameEnd() { this.end(); }
  poll() {
    const g = this.gl; while (this.pend.length) { const p = this.pend[0]; if (!g.getQueryParameter(p.q, g.QUERY_RESULT_AVAILABLE)) break; const v = g.getQueryParameter(p.q, g.QUERY_RESULT) / 1e6; this.pend.shift(); this.free.push(p.q); if (g.getParameter(this.ext.GPU_DISJOINT_EXT) || v > 1000) continue; this.last[p.n] = v; this.ms[p.n] = this.ms[p.n] === undefined ? v : this.ms[p.n] * .9 + v * .1; const h = this.hist[p.n] ||= []; h.push(v); if (h.length > 240) h.shift(); }
  }
}
