// Water system: lakes + ocean (one LOD sheet), rivers (spline ribbons), waterfalls, ripples, splashes, underwater. See docs/water.md.
import * as THREE from 'three';
import { clamp, damp } from '../core/util.js';
import { Bodies, Sheet, Rivers } from './surface.js';
import { Waves } from './waves.js';
import { Ripples } from './ripples.js';
import { Falls } from './falls.js';
import { Spray } from './spray.js';
import { Under } from './under.js';
import { SHEET_VERT, RIVER_VERT, WATER_FRAG } from './glsl.js';
export default class Water {
  constructor() { this.underwater = false; this.depth = 0; }
  async init(ctx) {
    this.ctx = ctx; const { renderer, scene, world, U, quality } = ctx, b = this.bodies = new Bodies(); await b.load(world); b.release(renderer);
    this.waves = new Waves(renderer); this.sim = new Ripples(renderer, world);
    this.amp = { value: new THREE.Vector4(.28, .03, .1, .06) }; this.drift = { value: new THREE.Vector4() }; this.flowT = { value: 0 };
    this.uniforms = { uLevelTex: { value: b.levelTex }, uWaterRange: { value: new THREE.Vector2(b.ws, b.wo) }, uFields: { value: b.fieldsTex }, uType: { value: b.typeTex }, uAmp: this.amp, uDrift: this.drift, uFlowT: this.flowT, uSub: this.sub = { value: 0 }, uSim: this.sim.tex, uSimXf: this.sim.xf, uMaps: { value: b.maps }, uCaustic: { value: b.caustic }, ...this.waves.uniforms, ...world.heightUniforms };
    const mat = (vert, river) => { const m = ctx.shaderMaterial({ name: river ? 'river' : 'water', vertexShader: vert, fragmentShader: WATER_FRAG, lights: true, transparent: true, depthWrite: true, side: THREE.DoubleSide, blending: THREE.CustomBlending, blendSrc: THREE.SrcAlphaFactor, blendDst: THREE.OneMinusSrcAlphaFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor, defines: river ? { RIVER: '' } : {}, uniforms: { ...THREE.UniformsUtils.clone(THREE.UniformsLib.lights), ...this.uniforms } }); return m; };
    this.mats = [mat(SHEET_VERT, false), mat(RIVER_VERT, true)]; this.setQuality(quality);
    this.sheet = new Sheet(b, this.mats[0], 1); this.rivers = new Rivers(world, b, this.mats[1]); scene.add(this.sheet.mesh, this.rivers.mesh);
    this.falls = new Falls(ctx, this); this.spray = new Spray(ctx, this); this.under = new Under(ctx, this); this.ownMedium = true;
    this._f = {}; this._r = {}; this._o = {}; this._p = new THREE.Vector3(); this.modT = 0;
    ctx.events.on('quality', () => this.setQuality(quality)); this.listen(ctx); this.update(ctx, 0);
  }
  setQuality(q) { const w = q.get('water.quality'); this.q = w; for (const m of this.mats) { m.defines.WQ = w; m.defines.SSR_STEPS = [7, 9, 11][w]; m.defines.PW_SHADOW_TAPS = 2; m.needsUpdate = true; } if (this.sheet) this.sheet.R0 = [26, 34, 40][w]; }
  listen(ctx) {
    const E = ctx.events;
    E.on('player:step', (p, surf, s = .5) => { if (surf === 'water') this.disturb(p.x, p.z, .32, .5 + .6 * s, p.y); }); E.on('player:splash', (a, b) => { const p = a?.isVector3 ? a : ctx.player?.pos, s = typeof a === 'number' ? a : typeof b === 'number' ? b : 1; if (p) this.splash(p.x, this.surfaceAt(p.x, p.z), p.z, s); });
    E.on('creature:step', (c, p, s = .5, surf) => { if (surf === 'water' && p) this.disturb(p.x, p.z, .3 + .7 * s, .6 + 1.6 * s, p.y); });
  }
  /** a foot, an oar, a fish: ring + a little spray, no event */
  disturb(x, z, r, s, y) { this.sim.add(x, z, r, s, s * .25); this.spray?.burst(x, this.surfaceAt(x, z), z, s * .22); }
  ripple(x, z, radius = .5, strength = 1) { this.sim.add(x, z, radius, strength); }
  splash(x, y, z, strength = 1) { const s = clamp(strength, .05, 6); if (!Number.isFinite(y)) { y = this.surfaceAt(x, z); if (!Number.isFinite(y)) return; } const t = this.ctx.time.t, L = this._ls ||= [0, 0, -9, 0]; if (t - L[2] < .12 && Math.hypot(x - L[0], z - L[1]) < .8 && s <= L[3] * 1.3) return; L[0] = x; L[1] = z; L[2] = t; L[3] = s;   // several systems report the same impact
    this.sim.add(x, z, .3 + .45 * Math.sqrt(s), -.7 - .8 * Math.min(s, 3), .5 + s * .5); this.spray?.burst(x, y, z, s); this.ctx.events.emit('splash', this._p.set(x, y, z), s); }
  /** amplitude of the big waves at a point (mirrors waAmp in GLSL) */
  _ampA(sea, f) { const A = this.amp.value, sm = (a, b, x) => { const t = clamp((x - a) / (b - a)); return t * t * (3 - 2 * t); }; return (sea ? A.x * sm(.12, .7, f.ex) : A.y * f.ex * f.ex) * sm(0, sea ? 80 : 16, f.sd); }
  /** still-water level: {level, river} or null */
  levelAt(x, z) { const o = this._o, r = this.rivers.at(x, z, this._r); if (r) { o.level = r.level; o.river = r; return o; } const f = this.bodies.at(x, z, this._f); if (f.cov < .3) return null; o.level = this.bodies.level(x, z); o.river = null; return o; }
  /** water surface height incl. waves, or -Infinity where there is no water */
  surfaceAt(x, z) { const l = this.levelAt(x, z); if (!l) return -Infinity; let y = l.level; if (!l.river) { const a = this._ampA(Math.abs(y) < .05, this._f); if (a > .004) y += this.waves.height(x, z, a) * a; } return y < this.ctx.world.heightAt(x, z) - .02 ? -Infinity : y; }
  /** bodies pushing through the water leave a wake (feet and falls arrive as events) */
  wake(ctx, dt) {
    if ((this._wt = (this._wt || 0) - dt) > 0) return; this._wt = .11; const c = ctx.camera.position;
    const body = (p, v, w) => { if (v < .35) return; const y = this.surfaceAt(p.x, p.z), g = ctx.world.heightAt(p.x, p.z); if (!Number.isFinite(y) || y - g < .12 || p.y > y - .1) return; const k = Math.min(1, v / 3.5); this.sim.add(p.x + (Math.random() - .5) * w * .4, p.z + (Math.random() - .5) * w * .4, w, -(.12 + .55 * k), .25 * k); };
    const pl = ctx.player; if (pl?.pos && pl.vel) body(pl.pos, Math.hypot(pl.vel.x, pl.vel.z), .34);
    let n = 0; for (const a of ctx.creatures?.list || []) { if (!(a.depth > .15) || !a.pos || n > 7) continue; const d = (a.pos.x - c.x) ** 2 + (a.pos.z - c.z) ** 2; if (d < 700) { n++; body(a.pos, a.speed || 0, clamp(.25 + (a.big || .3) * 1.1, .2, 1.6)); } }
  }
  update(ctx, dt) {
    const { U, camera, time } = ctx, W = U.uWind.value, w = W.z, A = this.amp.value, k = 1 - Math.exp(-dt * .15) || (time.frame < 5 ? 1 : 0), to = (i, v) => A.setComponent(i, A.getComponent(i) + (v - A.getComponent(i)) * k); to(0, .10 + .62 * w); to(1, .008 + .075 * w); to(2, .035 + .15 * w); to(3, .022 + .085 * w);
    const D = this.drift.value, a = .42, c = Math.cos(a), s = Math.sin(a), v = .22 + w * .75; D.x += (W.x * c - W.y * s) * v * dt; D.y += (W.x * s + W.y * c) * v * dt; D.z += (W.x * c + W.y * s) * v * 1.35 * dt; D.w += (-W.x * s + W.y * c) * v * 1.35 * dt; this.flowT.value = time.t % 48;
    this.waves.begin(time.t); this.sheet.update(camera); this.rivers.update(camera); const T = ctx.pipeline.timer, own = !T.cur; if (own) T.begin('waterSim'); const nr = this.sheet.count ? this.sheet.near : 1e9, ev = nr < 70 ? 1 : nr < 220 ? 2 : nr < 900 ? 4 : 0; if (time.frame < 4 || (ev && time.frame % ev === 0)) this.waves.render(time.t);   // distant water: slower swell updates, none in view: no pass
    const cp = camera.position, wet = this.bodies.any(cp.x - 30, cp.z - 30, 60) || !!this.rivers.at(cp.x, cp.z, this._r, 30); if (wet) { this.wake(ctx, dt); this.sim.update(cp, dt); } else if (this.sim.live > 0) { this.sim.live = 0; this.sim.update(cp, 0); } if (own) T.end();
    const y = this.surfaceAt(camera.position.x, camera.position.z), d = y - camera.position.y; const casc = Number.isFinite(d) && d > 0 && this.rivers.at(camera.position.x, camera.position.z, this._r) && (this._r.speed > 3 || d > 3.6);   // thin cascades and reaches that bridge a slot canyon do not drown the camera
    this.depth = casc || !Number.isFinite(d) ? -1e9 : d; this.underwater = this.depth > 0; this.sub.value = this.depth > -.6 ? 1 : 0; if (this.spray) this.spray.update(ctx, dt); if (this.falls) this.falls.update(ctx, dt); if (this.under) this.under.update(ctx, dt);
  }
}
