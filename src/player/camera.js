// Over-the-shoulder spring arm. Yaw is a compass angle (0 = north/-z, +90deg = east), pitch + looks up.
import * as THREE from 'three';
import { Spring, clamp, lerp, smooth, damp, wrap, sin, cos, abs, min, max, PI, RAD, sqrt, exp } from './rig.js';
const V = THREE.Vector3, _o = new V(), _d = new V(), _t = new V(), _r = new V(), _w = new V(), _e = new THREE.Euler(0, 0, 0, 'YXZ'), _q = new THREE.Quaternion();
const n1 = (t, s) => sin(t * 1.0 + s * 1.7) * .5 + sin(t * 2.13 + s * 4.1) * .3 + sin(t * 4.37 + s * 2.3) * .2;   // band-limited handheld noise
export class CameraRig {
  constructor(p, ctx) {
    this.p = p; this.ctx = ctx; this.yaw = 0; this.pitch = -.08; this.dist = 3.6; this.arm = 3.6; this.side = .46; this.sideS = 1; this.pivot = new V(); this.py = new Spring(2.6, .9); this.fov = 52; this.dip = new Spring(2.4, .55); this.kick = new Spring(5, .5); this.roll = new Spring(1.6, .8); this.t = 0; this.fp = 0; this.aim = 0; this.blend = 1; this.sway = 0; this.zoom = 1; this.lastFly = false; this.boom = new V(); this.inv = false; this.baseFov = 52;
    ctx.events.on('player:land', (v) => { this.dip.v -= min(v, 16) * .085; if (v > 8) ctx.pipeline.shake?.(min(.8, (v - 7) * .06)); }); this.fixed = null;
  }
  snap() { this.pivot.copy(this.p.pos); this.py.set(this.p.pos.y); this.arm = this.dist; this.dip.set(0); }
  look(dx, dy) { const s = .0021 * (this.ctx.input.sens || 1) * lerp(1, .55, this.aim); this.yaw = wrap(this.yaw + dx * s); this.pitch = clamp(this.pitch - dy * s * (this.inv ? -1 : 1), -1.42, 1.35); }
  update(dt) {
    const { p, ctx } = this, c = p.ctl, cam = ctx.camera, ph = ctx.physics; if (dt > 0) this.t += dt; const st = p.state, sp = c.speed;
    this.aim = damp(this.aim, st.aiming ? 1 : 0, 11, dt); this.fp = p.firstPerson ? 1 : 0; const swim = c.mode === 'swim', dive = c.mode === 'dive', dead = st.dead;
    // pivot follows the body; vertical motion is filtered so steps and gait never shake the horizon
    const ty = p.pos.y + c.stepY; if (abs(ty - this.py.x) > 6) this.py.set(ty); this.py.f = c.grounded ? 2.6 : 6; this.py.to(ty, dt); this.dip.to(0, dt); const lag = 1 - exp(-(c.grounded ? 16 : 20) * dt); this.pivot.x += (p.pos.x - this.pivot.x) * lag; this.pivot.z += (p.pos.z - this.pivot.z) * lag; if (Math.hypot(p.pos.x - this.pivot.x, p.pos.z - this.pivot.z) > 5) { this.pivot.x = p.pos.x; this.pivot.z = p.pos.z; } this.pivot.y = this.py.x;
    let hgt = lerp(1.53, 1.02, c.crouch); if (swim) hgt = 1.62; if (dive) hgt = 1.05; if (dead) hgt = .5; if (st.resting) hgt = .8; this.h = damp(this.h ?? hgt, hgt, 6, dt); const sprint = smooth(4, 6.2, sp) * (c.sprint ? 1 : .4);
    const want = (p.camDist || 3.35) * this.zoom * lerp(1, .9, c.crouch) * lerp(1, 1.1, sprint) * (swim || dive ? 1.18 : 1) * (dead ? 1.25 : 1); this.dist = damp(this.dist, lerp(want, 1.55, this.aim), 7, dt); this.side = damp(this.side, lerp(.44, .56, this.aim) * this.sideS * (swim || dive || dead ? .3 : 1), 7, dt);
    const fovT = lerp(this.baseFov + 7 * sprint, p.aimFov || 40, this.aim) + (this.fp ? 12 * (1 - this.aim) : 0); this.fov = damp(this.fov, fovT, 6, dt);
    // handheld life
    const amp = lerp(.0022, .0055, clamp(sp / 6)) * (st.resting ? .5 : 1) * (1 + p.exhaustion * .8) * lerp(1, .55, this.aim), t = this.t; const hy = n1(t * .9, 1) * amp, hp = n1(t * 1.05, 5) * amp; this.roll.to(-c.yawRate * .006 * clamp(sp / 5), dt); const gait = p.anim ? sin(p.anim.phase * 4 * PI) * .0016 * clamp(sp / 5) * (c.grounded ? 1 : 0) : 0;
    const yaw = this.yaw + hy, pitch = clamp(this.pitch + hp + this.dip.x * .02 + gait, -1.5, 1.5); _e.set(pitch, -yaw, this.roll.x + n1(t * .7, 9) * amp * .6); _q.setFromEuler(_e); _d.set(0, 0, 1).applyQuaternion(_q); _r.set(1, 0, 0).applyQuaternion(_q);
    if (this.fixed) { this.fixed(cam, dt); this.finish(cam, dt); return; }
    if (this.fp && !dead) { // eyes: follow the animated head, softened
      p.headWorld(_t); const k = 1 - exp(-26 * dt); if (this._fpInit !== true || this._fpv.distanceToSquared(_t) > 1) { (this._fpv ||= new V()).copy(_t); this._fpInit = true; } else { this._fpv.x = _t.x; this._fpv.z = _t.z; this._fpv.y += (_t.y - this._fpv.y) * k; } cam.position.copy(this._fpv).addScaledVector(_d, -.055 - .03 * max(0, -pitch)); cam.position.y += this.dip.x * .15; const rf = ph.ceilingAt(cam.position.x, cam.position.z, cam.position.y - .6); if (cam.position.y > rf - .14) cam.position.y = rf - .14; cam.quaternion.copy(_q); this.near(cam, .05); this.finish(cam, dt); this.arm = this.dist; return; }
    this._fpInit = false; this.near(cam, .12);
    // spring arm. first find a clear shoulder point, then cast backwards
    const up = this.h + this.dip.x * .5 + lerp(0, .1, this.aim); _o.set(this.pivot.x, this.pivot.y + up, this.pivot.z); const roof = ph.ceilingAt(_o.x, _o.z, p.pos.y + .7); if (_o.y > roof - .3) _o.y = roof - .3;
    _w.set(_r.x, 0, _r.z).normalize().multiplyScalar(Math.sign(this.side)); const sl = abs(this.side); let h = ph.sphereCast(_o, _w, .19, sl, SOFT); const s2 = h ? max(0, h.t - .02) : sl; this.sc = this.sc === undefined ? s2 : s2 < this.sc ? damp(this.sc, s2, 30, dt) : damp(this.sc, s2, 5, dt); _o.addScaledVector(_w, this.sc);
    _t.copy(_d); const lift = pitch < 0 ? 0 : -.0; void lift; const L = this.dist; h = ph.sphereCast(_o, _t, .2, L, SOFT); let free = h ? max(.35, h.t - .04) : L;
    // whiskers: start closing in before a trunk crosses the view
    if (!this.aim || this.aim < .5) for (let i = -1; i <= 1; i += 2) { _w.copy(_t).addScaledVector(_r, i * .24).normalize(); const q = ph.sphereCast(_o, _w, .1, L, SOFT); if (q) free = min(free, max(q.t + .5, lerp(L, q.t, .35))); }
    this.arm = free < this.arm ? damp(this.arm, free, 26, dt) : damp(this.arm, free, 3.2, dt); if (h && this.arm > h.t) this.arm = max(.3, h.t - .02); cam.position.copy(_o).addScaledVector(_t, this.arm);
    const g = ph._floor(cam.position.x, cam.position.z, cam.position.y); if (cam.position.y < g + .22) cam.position.y = g + .22; const wl = ctx.world.waterLevelAt(cam.position.x, cam.position.z); if (wl > -1e8 && wl > ctx.world.heightAt(cam.position.x, cam.position.z)) { const wy = ctx.water?.surfaceAt?.(cam.position.x, cam.position.z) ?? wl, s = Number.isFinite(wy) ? wy : wl; if (!dive) { if (cam.position.y < s + .24) cam.position.y = s + .24; } else if (abs(cam.position.y - s) < .2) cam.position.y = s - .2; }
    cam.quaternion.copy(_q); this.finish(cam, dt); p.fade = clamp((this.arm - .42) / .5);
  }
  near(cam, n) { if (cam.near !== n) { cam.near = n; cam.updateProjectionMatrix(); } }
  finish(cam) { if (abs(cam.fov - this.fov) > .01) { cam.fov = this.fov; cam.updateProjectionMatrix(); } cam.updateMatrixWorld(); }
}
const SOFT = { ignore: (c) => c.noCam || (c.type === 'cyl' && c.r < .09) };
