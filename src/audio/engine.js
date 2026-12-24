// WebAudio core: buses, lazy bank loading with a memory cap, spatial voices, reverb by space. No game knowledge in here.
import { clamp } from '../core/util.js';
const CAP = 100e6, MAXV = 38, MAX_HRTF = 8, SOS = 343;
const PIN = new Set(['s_ui', 's_foot', 's_foley', 's_beast', 's_water', 'v_tyrant']);   // must answer at once, never evicted
const live = (p, v, t, k = .08) => { p.setTargetAtTime(v, t, k); };
/** procedural impulse responses: [seconds, bright Hz at start, dark Hz at end, predelay, build-up s, wet, echoes [[t, gain]...]] */
const SPACES = {
  open: [.7, 5200, 1100, .02, .02, .16, []], forest: [1.5, 4200, 600, .014, .03, .34, []], valley: [3.4, 2600, 320, .09, .25, .34, [[.42, .6], [.71, .42], [1.13, .34], [1.62, .22], [2.2, .14]]],
  canyon: [2.8, 4200, 480, .04, .05, .5, [[.11, .7], [.19, .6], [.31, .5], [.47, .4], [.66, .3], [.93, .22]]], cave: [3.9, 5200, 420, .012, .02, .75, [[.031, .5], [.052, .45], [.087, .35]]], under: [1.6, 900, 180, .004, .01, .55, []], hall: [3.6, 3400, 500, .03, .08, .5, []],
};
export class Engine {
  constructor() { this.ac = null; this.man = null; this.banks = new Map(); this.voices = []; this.bytes = 0; this.vol = { master: .8, music: .7, effects: .9, ambience: .8 }; this.L = { x: 0, y: 0, z: 0, fx: 0, fz: -1 }; this.last = {}; this.queue = []; this.loading = 0; this.occ = null; this.space = 'open'; this.under = 0; this.tick = 0; this.wantAll = new Set(); }
  async manifest() { const r = await fetch('assets/audio/audio.json'); if (!r.ok) throw new Error('missing assets/audio/audio.json'); this.man = await r.json(); this.index = new Map(); for (const [b, m] of Object.entries(this.man.banks)) for (const k in m.cues) { const p = b + '/' + k.replace(/\d+$/, ''); (this.index.get(p) || this.index.set(p, []).get(p)).push(k); } }
  start(ac) {
    if (this.ac) return; const AC = window.AudioContext || window.webkitAudioContext; if (!AC && !ac) return; const a = this.ac = ac || new AC({ latencyHint: 'interactive' }), G = (v, to) => { const g = a.createGain(); g.gain.value = v; if (to) g.connect(to); return g; };
    const lim = this.lim = a.createDynamicsCompressor(); lim.threshold.value = -7; lim.knee.value = 5; lim.ratio.value = 14; lim.attack.value = .002; lim.release.value = .16; lim.connect(a.destination);
    this.master = G(this.vol.master, lim); const B = this.bus = {}; B.ui = G(this.vol.effects, this.master); B.music = G(this.vol.music, this.master);
    this.water = a.createBiquadFilter(); this.water.type = 'lowpass'; this.water.frequency.value = 20000; this.water.Q.value = .5; this.focus = G(1, this.master); this.water.connect(this.focus);   // everything in the world passes here: underwater, pause
    B.effects = G(this.vol.effects, this.water); B.ambience = G(this.vol.ambience, this.water); this.duck = G(1, B.ambience); B.beds = this.duck;
    this.send = G(1); this.slots = [0, 1].map(() => { const c = a.createConvolver(), g = G(0, B.effects); c.connect(g); return { c, g, s: null }; }); this.cur = 0; this.irs = {}; this.setSpace('open', true);
    this.hall = null; this.G = G;
  }
  get t() { return this.ac.currentTime; }
  ir(name) {
    if (this.irs[name]) return this.irs[name]; const a = this.ac, [sec, hi, lo, pre, bu, , ec] = SPACES[name], sr = a.sampleRate, n = Math.floor(sec * sr), b = a.createBuffer(2, n, sr);
    for (let c = 0; c < 2; c++) { const d = b.getChannelData(c); let z = 0, z2 = 0, kk = .5; const p = Math.floor((pre + c * .0013) * sr); for (let i = p; i < n; i++) { const u = (i - p) / (n - p); if (((i - p) & 63) === 0) kk = 1 - Math.exp(-6.283 * hi * Math.pow(lo / hi, u) / sr); const e = Math.exp(-6.9 * u) * Math.min(1, (i - p) / sr / bu); z += kk * ((Math.random() * 2 - 1) - z); z2 += kk * (z - z2); d[i] = z2 * e; }
      for (const [t, g] of ec) { const o = Math.floor(t * sr * (1 + c * .013)), w = Math.floor(sr * .03), rel = g * .55; for (let i = Math.min(n - 1, o + w * 3); i >= o; i--) d[i] += rel * d[p + Math.floor(bu * sr * .6) + i - o] * Math.exp(-(i - o) / w) * 3; } }
    return this.irs[name] = b;
  }
  setSpace(s, now) { if (s === this.space && !now) return; this.space = s; const o = this.slots[this.cur]; this.cur ^= 1; const n = this.slots[this.cur], t = this.t; if (n.s !== s) { n.c.buffer = this.ir(s); n.s = s; } if (!now) { live(o.g.gain, 0, t, .7); setTimeout(() => { if (this.slots[this.cur] !== o) try { this.send.disconnect(o.c); } catch { } }, 6000); } try { this.send.disconnect(n.c); } catch { } this.send.connect(n.c); live(n.g.gain, SPACES[s][5], t, now ? .01 : .7); }
  setUnder(u) { u = u ? 1 : 0; if (u === this.under) return; this.under = u; live(this.water.frequency, u ? 520 : 20000, this.t, u ? .04 : .09); }
  // ---------- banks ----------
  load(name) {
    let b = this.banks.get(name); if (b) return b.p; const m = this.man?.banks[name]; if (!m || !this.ac) return Promise.resolve(null); b = { name, m, buf: null, used: performance.now(), n: 0 }; this.banks.set(name, b);
    b.p = new Promise((res) => this.queue.push(async () => { try { const r = await fetch(`assets/audio/${name}.m4a`); if (!r.ok) throw new Error('HTTP ' + r.status); const raw = await r.arrayBuffer(); let buf; try { buf = await new OfflineAudioContext(m.ch, 1, m.sr).decodeAudioData(raw.slice(0)); } catch { buf = await this.ac.decodeAudioData(raw); }
      const d = buf.getChannelData(0), n = Math.floor(.22 * buf.sampleRate); let k = 0, v = 0; for (let i = 0; i < n; i++) if (Math.abs(d[i]) > v) { v = Math.abs(d[i]); k = i; } b.off = k / buf.sampleRate - this.man.syncAt; b.buf = buf; b.bytes = buf.length * buf.numberOfChannels * 4; this.bytes += b.bytes; this.evict(); res(b); } catch (e) { console.warn('[audio] ' + name, e.message); b.dead = true; res(null); } })); this.pump(); return b.p;
  }
  pump() { while (this.loading < 2 && this.queue.length) { this.loading++; this.queue.shift()().finally(() => { this.loading--; this.pump(); }); } }
  evict() { if (this.bytes < CAP) return; const L = [...this.banks.values()].filter((b) => b.buf && !b.n && !PIN.has(b.name) && performance.now() - b.used > 8000).sort((a, b) => a.used - b.used); for (const b of L) { if (this.bytes < CAP * .85) break; this.banks.delete(b.name); this.bytes -= b.bytes; } }
  ready(name) { const b = this.banks.get(name); if (b?.buf) { b.used = performance.now(); return b; } if (!b) this.load(name); return null; }
  has(bank, pre) { return !!this.index?.has(bank + '/' + pre); }
  cue(bank, pre) { const L = this.index?.get(bank + '/' + pre); if (!L) return null; let i = Math.floor(Math.random() * L.length); const k = bank + pre; if (L.length > 1 && i === this.last[k]) i = (i + 1 + Math.floor(Math.random() * (L.length - 1))) % L.length; this.last[k] = i; return L[i]; }
  // ---------- voices ----------
  /** o: pos {x,y,z} (kept by reference: moving sources just move), gain, rate, ref (m where level is nominal), loop, bus, prio, wet, delay, fade, offset, dur, sos (speed-of-sound delay), near (never HRTF when false) */
  play(bank, pre, o = {}) {
    if (!this.ac || !this.man || this.ac.state !== 'running') return null; const h = { o, dead: false, g: o.gain ?? 1, stop: (f = .15) => this.stop(h, f), setGain: (v) => { h.g = v; if (!h.o.pos && h.gn) live(h.gn.gain, v, this.t, .08); } }; const b = this.ready(bank);
    if (!b) { if (!this.man.banks[bank]) return null; const t0 = performance.now(); this.load(bank).then((q) => { if (q && !h.dead && (o.loop || performance.now() - t0 < ((o.prio ?? 1) >= 4 ? 1500 : 450))) this.fire(q, pre, o, h); else h.dead = true; }); return h; }
    return this.fire(b, pre, o, h);
  }
  dist(p) { const L = this.L; return Math.hypot(p.x - L.x, (p.y ?? L.y) - L.y, p.z - L.z); }
  level(d, ref) { return ref / Math.max(ref, d); }
  fire(b, pre, o, h) {
    const k = this.cue(b.name, pre); if (!k) return null; const a = this.ac, [cs, cd] = b.m.cues[k], pos = o.pos, d = pos ? this.dist(pos) : 0, ref = o.ref || 3; let lv = h.g * (pos ? this.level(d, ref) : 1); if (pos && !o.loop && lv < .004) return null;
    const pr = (o.prio ?? 1) * (.05 + lv); if (this.voices.length >= MAXV) { let w = null; for (const v of this.voices) if (!v.o.loop && (!w || v.pr < w.pr)) w = v; if (!w || w.pr > pr) return null; this.stop(w, .03); }
    const s = a.createBufferSource(), g = a.createGain(), t = this.t + (o.delay || 0) + (o.sos !== false && d > 60 ? d / SOS : 0); s.buffer = b.buf; s.playbackRate.value = o.rate || 1; g.gain.value = 0; let tail = s;
    if (pos) { const f = h.f = a.createBiquadFilter(); f.type = 'lowpass'; f.Q.value = .3; s.connect(f); tail = f; } else if (o.lp) { const f = a.createBiquadFilter(); f.type = 'lowpass'; f.frequency.value = o.lp; s.connect(f); tail = f; } tail.connect(g); let out = g;
    if (pos) { const p = h.p = a.createPanner(); let n = 0; for (const v of this.voices) if (v.hrtf) n++; h.hrtf = o.near !== false && d < 32 && n < MAX_HRTF; p.panningModel = h.hrtf ? 'HRTF' : 'equalpower'; p.distanceModel = 'linear'; p.rolloffFactor = 0; g.connect(p); out = p; } else if (o.pan) { const p = a.createStereoPanner(); p.pan.value = o.pan; g.connect(p); out = p; }
    out.connect(this.bus[o.bus || 'effects']); const wet = o.wet ?? (pos ? 1 : 0); if (wet) { h.sd = a.createGain(); h.sd.gain.value = 0; g.connect(h.sd); h.sd.connect(o.bus === 'music' ? this.musicHall() : this.send); }
    Object.assign(h, { s, gn: g, b, wet, pr, oc: 0, ocT: 0, t0: t, d }); const st = Math.max(0, cs + b.off), off = o.offset ? Math.random() * cd : 0; if (o.loop) { s.loop = true; s.loopStart = st; s.loopEnd = st + cd; s.start(t, st + off); } else s.start(t, st, o.dur || cd);
    b.n++; s.onended = () => { this.drop(h); }; this.voices.push(h); if (pos) { this.occlude(h, true); this.place(h, true); } else { g.gain.setValueAtTime(o.fade ? 0 : h.g, t); if (o.fade) g.gain.linearRampToValueAtTime(h.g, t + o.fade); if (h.sd) h.sd.gain.value = wet; } h.dur = cd; h.end = t + cd; return h;
  }
  musicHall() { if (!this.hall) { const c = this.ac.createConvolver(); c.buffer = this.ir('hall'); const g = this.G(.55, this.bus.music); c.connect(g); this.hall = c; } return this.hall; }
  occlude(h, first) { const p = h.o.pos; h.oc = h.o.occ === false || !this.occ ? 0 : this.occ(p, h.d); h.ocT = this.t + .35 + Math.random() * .3; }
  place(h, first) {
    const p = h.o.pos, t = this.t, k = first ? .001 : .07; if (!Number.isFinite(p.x + p.z)) return; const d = h.d = this.dist(p), o = h.oc, L = this.L; const py = p.y ?? L.y; const q = h.p; if (q.positionX) { if (first) { q.positionX.value = p.x; q.positionY.value = py; q.positionZ.value = p.z; } else { live(q.positionX, p.x, t, .05); live(q.positionY, py, t, .05); live(q.positionZ, p.z, t, .05); } } else q.setPosition(p.x, py, p.z);
    const lv = h.g * this.level(d, h.o.ref || 3) * (1 - .6 * o), fc = clamp(21000 / (1 + d / 110) * (1 - .8 * o), 140, 20000); h.pr = (h.o.prio ?? 1) * (.05 + lv); if (first) { h.f.frequency.value = fc; if (h.o.fade) { h.gn.gain.setValueAtTime(0, t); live(h.gn.gain, lv, Math.max(t, h.t0), h.o.fade / 3); } else h.gn.gain.value = lv; } else { live(h.f.frequency, fc, t, .1); live(h.gn.gain, lv, t, k); } if (h.sd) { const w = h.wet * clamp(.22 + d / 60, 0, 2.4); if (first) h.sd.gain.value = w; else live(h.sd.gain, w, t, .1); }
  }
  stop(h, f = .15) { if (h.dead) return; h.dead = true; if (!h.s) return; const t = this.t; h.gn.gain.cancelScheduledValues(t); live(h.gn.gain, 0, t, f / 4); try { h.s.stop(t + f + .05); } catch { } }
  drop(h) { h.dead = true; h.b.n--; h.b.used = performance.now(); const i = this.voices.indexOf(h); if (i >= 0) this.voices.splice(i, 1); for (const n of [h.s, h.f, h.gn, h.p, h.sd]) try { n?.disconnect(); } catch { } h.o.onEnd?.(); }
  listener(cam) {
    const e = cam.matrixWorld.elements, l = this.ac.listener, L = this.L, t = this.t; L.x = e[12]; L.y = e[13]; L.z = e[14]; L.fx = -e[8]; L.fz = -e[10];
    if (l.positionX) { l.positionX.value = L.x; l.positionY.value = L.y; l.positionZ.value = L.z; l.forwardX.value = -e[8]; l.forwardY.value = -e[9]; l.forwardZ.value = -e[10]; l.upX.value = e[4]; l.upY.value = e[5]; l.upZ.value = e[6]; } else { l.setPosition(L.x, L.y, L.z); l.setOrientation(-e[8], -e[9], -e[10], e[4], e[5], e[6]); }
  }
  update() { const V = this.voices; this.tick++; let rays = 0; const t = this.t; for (let i = 0; i < V.length; i++) { const h = V[i]; if (!h.p || h.dead || (this.tick + i) % 4) continue; if (t > h.ocT && rays < 2) { rays++; this.occlude(h); } this.place(h); } }
  duckFor(a, sec) { const t = this.t, g = this.duck.gain; g.cancelScheduledValues(t); live(g, 1 - a, t, .06); live(g, 1, t + sec, .9); }
  setMaster(v) { this.vol.master = clamp(v); if (this.ac) live(this.master.gain, this.vol.master, this.t, .04); }
  setBus(b, v) { if (b === 'master') return this.setMaster(v); if (!(b in this.vol)) return; v = this.vol[b] = clamp(v); if (!this.ac) return; live(this.bus[b].gain, v, this.t, .04); if (b === 'effects') live(this.bus.ui.gain, v, this.t, .04); }
}
