// Auto exposure: log-luminance thumbnail -> asynchronous readback -> CPU histogram -> slow eye adaptation. Never stalls the GPU.
import * as THREE from 'three';
import { FullPass, rt, GLSL_COLOR, FLOAT } from './fullpass.js';
const W = 32, H = 18, NB = 96, LO = -14, HI = 6;
export class AutoExposure {
  constructor() {
    this.pass = new FullPass(`${GLSL_COLOR} in vec2 vUv; out vec4 o; uniform sampler2D tSrc; float L(float x,float y){ return log2(max(luma(texture(tSrc,vUv+vec2(x,y)/vec2(${W}.,${H}.)).rgb),6e-5)); } void main(){ o=vec4((L(-.25,-.25)+L(.25,-.25)+L(-.25,.25)+L(.25,.25))*.25,0.,0.,1.); }`, { tSrc: { value: null } });
    this.rt = rt(W, H, { type: FLOAT, minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter }); this.buf = new Float32Array(W * H * 4); this.hist = new Float32Array(NB); this.busy = false; this.t = 0; this.avg = -3; this.ev = 0; this.snap = 24; this.auto = true; this.min = .42; this.max = 30; this.bias = 0;
    this.wgt = new Float32Array(W * H); for (let j = 0; j < H; j++) for (let i = 0; i < W; i++) { const x = (i + .5) / W * 2 - 1, y = (j + .5) / H * 2 - 1; this.wgt[j * W + i] = .25 + Math.exp(-(x * x * 1.6 + (y + .1) * (y + .1) * 2.2)); }   // the eye adapts to what it looks at
  }
  meter(r, src) {
    if (this.busy || this.t++ % 5) return; this.busy = true; this.pass.u.tSrc.value = src.texture; this.pass.render(r, this.rt);
    r.readRenderTargetPixelsAsync(this.rt, 0, 0, W, H, this.buf).then(() => { this.busy = false; this.analyse(); }, () => { this.busy = false; });
  }
  analyse() {
    const h = this.hist.fill(0), b = this.buf; let tot = 0; for (let i = 0; i < W * H; i++) { const l = b[i * 4], w = this.wgt[i]; if (!(l > -99)) continue; const k = Math.max(0, Math.min(NB - 1, Math.floor((l - LO) / (HI - LO) * NB))); h[k] += w; tot += w; }
    if (!tot) return; let acc = 0, s = 0, n = 0; const a = tot * .12, z = tot * .93; for (let k = 0; k < NB; k++) { const c0 = acc, c1 = acc += h[k], w = Math.max(0, Math.min(c1, z) - Math.max(c0, a)); s += w * (LO + (k + .5) / NB * (HI - LO)); n += w; } if (n > 0) { this.avg = s / n; this.fresh = true; }
  }
  /** middle grey is lower in dark scenes: shade stays shade, night stays night */
  target() { const L = this.avg, key = Math.log2(.185) + .26 * Math.max(-4.7, Math.min(1.5, L + 2.7)); return Math.max(Math.log2(this.min), Math.min(Math.log2(this.max), key - L)) + this.bias; }
  update(dt, out) {
    if (!this.auto) return; const t = this.target(); if (this.snap > 0) { if (this.fresh) { this.ev = t; this.fresh = false; this.snap--; } } else { const d = t - this.ev; this.ev += d * (1 - Math.exp(-Math.min(dt, .1) * (d < 0 ? 1.6 : .55))); } out.value = 2 ** this.ev;
  }
}
/** Holds a GPU frame-time target by moving the internal resolution in small steps. The history is output-sized, so steps are invisible. */
export class DynRes {
  constructor() { this.on = true; this.s = 1; this.min = .78; this.max = 1; this.hot = 0; this.cool = 0; this.wait = 90; this.ceil = 1; this.ceilT = 0; }
  /** ms: smoothed GPU ms (or frame interval when no timer), returns true when the scale changed */
  update(ms, target, hasTimer, dt) {
    if (!this.on || !(ms > 0)) return false; if (this.wait > 0) { this.wait--; return false; } this.ceilT -= dt; if (this.ceilT <= 0) this.ceil = this.max;
    const over = ms / target; this.hot = over > 1.04 ? this.hot + dt : 0; this.cool = over < (hasTimer ? .84 : 1.02) ? this.cool + dt : 0;
    if (this.hot > (over > 1.35 ? .15 : .5) && this.s > this.min) { const o = this.s; this.s = Math.max(this.min, this.s * Math.max(.88, Math.min(.96, 1 / Math.sqrt(over)))); this.s = Math.round(this.s * 50) / 50; if (this.s === o) this.s -= .02; this.ceil = Math.max(this.min, o - .02); this.ceilT = 12; this.hot = 0; this.wait = 24; return true; }
    if (this.cool > (hasTimer ? 1.5 : 5) && this.s < this.ceil) { this.s = Math.min(this.ceil, Math.round((this.s + .04) * 50) / 50); this.cool = 0; this.wait = 30; return true; }
    return false;
  }
}
