// Character movement: weighty ground motion, slopes, slides, jumps, mantling, wading, swimming and diving. Pure kinematics; animation reads the result.
import * as THREE from 'three';
import { Spring, clamp, lerp, smooth, damp, wrap, sin, cos, abs, min, max, PI, sqrt, atan2, hypot, exp } from './rig.js';
const V = THREE.Vector3, _f = new V(), _d = new V(), _o = new V(), _p = new V(), _g = {}, _g2 = {}, _fl = { x: 0, z: 0 };
export const SPEED = { walk: 1.55, jog: 3.3, sprint: 6.2, crouch: 1.3, swim: 1.6, dive: 1.7 };
export class Controller {
  constructor(p, ctx) {
    this.p = p; this.ctx = ctx; this.pos = p.pos; this.vel = p.vel; this.heading = PI; this.yawRate = 0; this.mode = 'ground'; this.grounded = true; this.coyote = 0; this.buffer = 0; this.air = 0; this.fallTop = 0; this.g = { y: 0, nx: 0, ny: 1, nz: 0, surface: 'grass' };
    this.accel = new V(); this.wish = new V(); this.speed = 0; this.depth = 0; this.water = -Infinity; this.crouch = 0; this.stepY = 0; this.sprint = false; this.walk = false; this.breath = 1; this.knock = new V(); this.stagger = 0; this.climb = null; this.slide = 0; this.landed = 0; this.jumped = 0; this.exert = 0; this.moveMul = 1; this.lock = 0; this.swimPitch = 0; this.crouchOn = false; this.bump = 0; this.steer = 0; this.steepT = 0; this.waterIn = 0; this.vertical = 0; this.lastV = new V();
  }
  get height() { return this.mode === 'swim' || this.mode === 'dive' ? .9 : lerp(1.74, 1.12, this.crouch); }
  place(x, z, y) { const w = this.ctx.world, g = this.ctx.physics.groundAt(x, z, y ?? Infinity, .6, this.g); this.pos.set(x, g.y, z); const wl = w.waterLevelAt(x, z); if (wl - g.y > 1.3) this.pos.y = wl - 1.45; this.vel.set(0, 0, 0); this.knock.set(0, 0, 0); this.mode = 'ground'; this.grounded = true; this.stepY = 0; this.climb = null; this.air = 0; this.fallTop = this.pos.y; }
  /** a = {x,y (stick), jump, jumpHeld, sprint, walk, crouchPress, crouchHeld, camYaw, camPitch, aim, face (bool: body follows camera)} */
  step(a, dt) {
    if (dt <= 0) return; const n = max(1, Math.ceil(dt / .0125)), h = dt / n; this.jumped = 0; this.landed = 0; if (a.jump) this.buffer = .13; if (a.crouchPress && this.mode === 'ground') this.crouchOn = !this.crouchOn; this.lastV.copy(this.vel); const y0 = this.pos.y;
    for (let i = 0; i < n; i++) this.sub(a, h, i === 0); this.accel.subVectors(this.vel, this.lastV).divideScalar(dt); this.speed = hypot(this.vel.x, this.vel.z); this.stepY *= exp(-dt * (6 + this.speed * 2.2)); if (abs(this.stepY) < .0005) this.stepY = 0; void y0;
  }
  sub(a, dt, first) {
    const { ctx, pos, vel } = this, ph = ctx.physics, w = ctx.world; this.coyote -= dt; this.buffer -= dt; this.stagger = max(0, this.stagger - dt); this.lock = max(0, this.lock - dt);
    const wl0 = w.waterLevelAt(pos.x, pos.z), inCave = this.g.collider?.override; this.water = inCave && this.g.water === undefined ? -Infinity : wl0; if (this.water > -1e8 && ctx.water?.surfaceAt && this.mode !== 'ground') { const s = ctx.water.surfaceAt(pos.x, pos.z); if (Number.isFinite(s) && abs(s - this.water) < 3) this.water = damp(this._wy ?? s, s, 9, dt); this._wy = this.water; } else this._wy = undefined;
    this.depth = max(0, this.water - pos.y); const cy = a.camYaw; _f.set(sin(cy), 0, -cos(cy)); const mag = min(1, hypot(a.x, a.y)); _d.set(_f.x * a.y - _f.z * a.x, 0, _f.z * a.y + _f.x * a.x); if (mag > .01) _d.normalize(); else _d.set(0, 0, 0); this.wish.copy(_d).multiplyScalar(mag);
    if (this.mode === 'climb') return this.climbStep(dt); if (this.p.state.dead) a = DEAD;
    if (this.mode !== 'swim' && this.mode !== 'dive') { const gd = this.water - this.g.y; if (this.depth > 1.32 && (gd > 1.32 || !this.grounded)) { const hard = vel.y < -4; this.enterWater(hard); } } if (this.mode === 'swim' || this.mode === 'dive') return this.swimStep(a, dt, mag);
    // --- crouch, with headroom check
    const roof = min(this.g.ceil ?? Infinity, ph.ceilingAt(pos.x, pos.z, pos.y + .9)), low = roof - pos.y < 1.78; const wantC = (this.crouchOn || low) && this.grounded; if (this.crouchOn && a.sprint && mag > .5 && !low) this.crouchOn = false; this.crouch = damp(this.crouch, wantC ? 1 : 0, 9, dt);
    const slopeN = this.g, up = slopeN.ny, st = this.p.ctx.survival?.stats, tired = this.p.exhausted, hurt = this.p.injury;
    this.sprint = a.sprint && mag > .5 && !this.crouchOn && !tired && !a.aim && this.grounded | (this.air < .8) && this.depth < .75 && hurt < .75; this.walk = !!a.walk;
    // --- target speed
    let sp = this.crouch > .5 ? SPEED.crouch : a.aim ? 1.75 : this.walk ? SPEED.walk : this.sprint ? SPEED.sprint : SPEED.jog; if (mag < .55 && !this.sprint) sp = min(sp, SPEED.walk); else if (mag < .98) sp *= mag;
    if (tired) sp = min(sp, 2.5); sp *= 1 - hurt * .5; const wade = smooth(.28, 1.25, this.depth); sp *= 1 - .68 * wade; sp *= this.moveMul; if (this.stagger > 0) sp *= .25; if (this.lock > 0) sp *= .12;
    const along = -(slopeN.nx * _d.x + slopeN.nz * _d.z) / max(up, .2); /* rise/run in move direction */ if (this.grounded) sp *= along > 0 ? 1 / (1 + along * 1.25 + along * along * .9) : 1 - min(.22, -along * .22); if (a.aim || a.face) { const b = _d.x * _f.x + _d.z * _f.z; if (b < -.2) sp *= .72; else if (b < .4) sp *= .88; }
    // --- horizontal velocity
    const vs = hypot(vel.x, vel.z);
    if (this.grounded) {
      if (this.slide > 0 || up < .7) { // too steep: gravity wins
        const s = clamp((.72 - up) / .12); this.steepT = up < .7 ? this.steepT + dt : max(0, this.steepT - dt * 3); if (this.steepT > .12) { this.slide = min(1, this.slide + dt * 4); const gx = slopeN.nx * up, gz = slopeN.nz * up, acc = ph.gravity * .62 * (.35 + s); vel.x += gx * acc * dt; vel.z += gz * acc * dt; const c = _d.x * -slopeN.nz + _d.z * slopeN.nx; vel.x += -slopeN.nz * c * 5 * dt; vel.z += slopeN.nx * c * 5 * dt; const f = exp(-.9 * dt); vel.x *= f; vel.z *= f; } if (up > .74 && vs < 3.6) { this.slide = max(0, this.slide - dt * 4); if (this.slide <= 0) this.steepT = 0; } else if (up > .74) { const f = exp(-2.4 * dt); vel.x *= f; vel.z *= f; }
      }
      if (this.slide < .3) {
        const tx = _d.x * sp, tz = _d.z * sp, dx = tx - vel.x, dz = tz - vel.z, dl = hypot(dx, dz); // responsive from rest, heavy at speed
        const brake = mag < .05 || (vel.x * tx + vel.z * tz) < 0; let ac = brake ? lerp(11, 9, clamp(vs / 6)) : lerp(12.5, 6.2, clamp(vs / 6.2)); if (vs > sp + .4 && !brake) ac = 5.5; ac *= lerp(1, .5, wade); if (this.g.surface === 'mud') ac *= .75; else if (this.g.surface === 'snow' || this.g.surface === 'ash') ac *= .82; if (this.stagger > 0) ac *= .4; const k = dl > 1e-5 ? min(1, ac * dt / dl) : 0; vel.x += dx * k; vel.z += dz * k;
      }
    } else { const k = 3.4 * dt; const tx = _d.x * max(vs, 2.6), tz = _d.z * max(vs, 2.6); if (mag > .05) { const dx = tx - vel.x, dz = tz - vel.z, l = hypot(dx, dz) || 1; vel.x += dx / l * min(k, l); vel.z += dz / l * min(k, l); } }
    if (this.depth > .45) { w.flowAt(pos.x, pos.z, _fl); const k = smooth(.45, 1.3, this.depth) * .8; this.knock.x = damp(this.knock.x, _fl.x * k, 2.5, dt); this.knock.z = damp(this.knock.z, _fl.z * k, 2.5, dt); } else { const f = exp(-(this.grounded ? 5.5 : .8) * dt); this.knock.x *= f; this.knock.z *= f; }
    // --- jump / mantle
    if (this.buffer > 0 && this.stagger <= 0 && this.lock <= 0 && !this.p.state.dead) { if (this.tryClimb(_d, mag)) return; if (this.coyote > 0 && this.slide < .5 && this.depth < 1.1 && !(roof - pos.y < 2)) { vel.y = 5.75 * (tired ? .86 : 1) * (1 - .3 * wade) * (1 - hurt * .3); if (this.slide > 0) { vel.x += slopeN.nx * 2.5; vel.z += slopeN.nz * 2.5; } this.grounded = false; this.coyote = 0; this.buffer = 0; this.air = 0; this.fallTop = pos.y; this.jumped = 1; this.crouchOn = false; this.ctx.events.emit('player:jump', this.g.surface); } }
    else if (!this.grounded && this.air > .12 && mag > .5 && vel.y < 2.5 && this.tryClimb(_d, mag, true)) return;
    // --- integrate
    if (!this.grounded) { vel.y -= ph.gravity * (vel.y > 0 && !a.jumpHeld ? 1.45 : 1) * dt; if (vel.y < -52) vel.y = -52; this.air += dt; if (pos.y > this.fallTop) this.fallTop = pos.y; } else vel.y = 0;
    const px = pos.x, pz = pos.z, py = pos.y; _p.set(vel.x + this.knock.x, this.grounded ? 0 : vel.y, vel.z + this.knock.z); _o.copy(_p); const hit = ph.sweep(pos, _p, dt, .3, this.height); if (hit) { vel.x = _p.x - this.knock.x; vel.z = _p.z - this.knock.z; const lost = hypot(_o.x - _p.x, _o.z - _p.z); if (lost > 3.6 && this.bump <= 0) { this.bump = .5; this.ctx.events.emit('player:bump', lost, hit.tag); } } this.bump -= dt;
    if (!this.grounded && vel.y > 0 && roof < pos.y + this.height) { vel.y = -1; pos.y = min(pos.y, roof - this.height); }
    // --- ground
    const reach = this.grounded ? .5 : .12, g = ph.groundAt(pos.x, pos.z, pos.y, reach, this.g);
    if (this.grounded) {
      const dy = g.y - py, run = hypot(pos.x - px, pos.z - pz), lim = max(.5, run * 2.2); // step up / snap down
      if (dy < -lim * .9 && dy < -.42) { this.leave(px, pz, dt); } else { if (g.collider !== this._gc || abs(dy) > run * 1.6 + .04) this.stepY = clamp(this.stepY + (py - g.y), -.55, .55); pos.y = g.y; this.coyote = .12; this.fallTop = pos.y; }
      // walls of the heightfield: refuse to walk up what we would only slide down
      if (this.grounded && g.ny < .66 && dy > 0 && this.slide < .3) { const l = hypot(g.nx, g.nz) || 1, q = (vel.x * g.nx + vel.z * g.nz) / l; if (q < 0) { vel.x -= g.nx / l * q; vel.z -= g.nz / l * q; } pos.x = px + g.nx / l * .002; pos.z = pz + g.nz / l * .002; const g2 = ph.groundAt(pos.x, pos.z, py, .5, _g2); pos.y = g2.y; }
      this._gc = g.collider;
    } else if (pos.y <= g.y) { const v = -vel.y; pos.y = g.y; if (v > 0) { this.land(v); } }
    this.turn(a, dt, mag);
  }
  leave() { this.grounded = false; this.air = 0; this.vel.y = 0; this.fallTop = this.pos.y; }
  land(v) { const vel = this.vel; this.grounded = true; this.coyote = .12; const soft = this.depth > .3 ? 1 - .75 * clamp(this.depth / 1.2) : 1, q = v * soft * (this.g.surface === 'snow' || this.g.surface === 'mud' ? .85 : 1); this.landed = max(this.landed, q); const slopeV = this.g.ny < .72 ? .6 : 0; vel.x += this.g.nx * v * slopeV; vel.z += this.g.nz * v * slopeV; const k = 1 - clamp((q - 5) / 16, 0, .75); vel.x *= k; vel.z *= k; vel.y = 0; if (q > 9) this.lock = min(.8, (q - 9) * .12); this.ctx.events.emit('player:land', q); this.p.onLand(q); this.air = 0; }
  turn(a, dt, mag) { // body heading
    const vel = this.vel, vs = hypot(vel.x, vel.z); let t = this.heading, rate = 0; if (a.face || a.aim) { t = PI - a.camYaw; rate = a.face && this.p.firstPerson ? 30 : 13; } else if (this.slide > .3) { t = atan2(vel.x, vel.z); rate = 5; } else if (mag > .05 && this.lock <= 0) { t = atan2(this.wish.x, this.wish.z); rate = lerp(10.5, 5.2, clamp(vs / 6.2)); if (this.stagger > 0) rate *= .3; if (!this.grounded) rate *= .35; }
    const d = wrap(t - this.heading), want = clamp(d * rate, -9.5, 9.5); this.yawRate = damp(this.yawRate, want, a.face ? 60 : 16, dt); this.heading = wrap(this.heading + this.yawRate * dt); this.steer = d;
  }
  enterWater(hard) { this.mode = 'swim'; this.grounded = false; this.slide = 0; this.crouchOn = false; this.crouch = 0; const v = -this.vel.y; this.waterIn = clamp(v / 9); this.ctx.events.emit('player:splash', clamp(.25 + v / 14)); this.ctx.events.emit('splash', new V(this.pos.x, this.water, this.pos.z), clamp(.25 + v / 12)); this.ctx.water?.splash?.(this.pos.x, this.water, this.pos.z, clamp(.3 + v / 10)); if (v > 24) this.p.damage((v - 24) * 5, { source: 'water', kind: 'fall' }); this.fallTop = this.pos.y; void hard; }
  swimStep(a, dt, mag) {
    const { pos, vel, ctx } = this, ph = ctx.physics, w = ctx.world, surf = this.water, floatY = surf - 1.47, g = ph.groundAt(pos.x, pos.z, pos.y + 1, .6, this.g), depth = surf - g.y; this.grounded = false; this.slide = 0;
    if (surf === -Infinity || depth < 1.18) { this.mode = 'ground'; if (pos.y <= g.y + .5) { this.stepY += pos.y - g.y; pos.y = g.y; this.grounded = true; } vel.y = 0; this.fallTop = pos.y; return; }
    if (this.mode === 'swim' && (a.crouchPress || (a.crouchHeld && this._diveT > .1) || (a.camPitch < -.75 && a.y > .5 && a.sprint))) { this.mode = 'dive'; vel.y = -1.8; ctx.events.emit('player:splash', .3); } this._diveT = (this._diveT || 0) + dt;
    const fast = a.sprint && !this.p.exhausted, sp = (this.mode === 'dive' ? SPEED.dive : SPEED.swim) * (fast ? 1.45 : 1) * (1 - this.p.injury * .4) * (this.p.exhausted ? .6 : 1); this.sprint = fast && mag > .3; w.flowAt(pos.x, pos.z, _fl);
    let ty = 0; const diving = this.mode === 'dive'; if (diving) { const cp = cos(a.camPitch), spn = sin(a.camPitch); _d.multiplyScalar(a.y > 0 ? cp : 1); ty = (a.y * spn) * sp + (a.jumpHeld ? 1.3 : 0) - (a.crouchHeld ? 1.3 : 0); if (mag < .05 && !a.jumpHeld && !a.crouchHeld) ty = .22; }
    const k = 1 - exp(-(diving ? 2.3 : 2.6) * dt); vel.x += (_d.x * sp * min(1, mag) + _fl.x * .9 - vel.x) * k; vel.z += (_d.z * sp * min(1, mag) + _fl.z * .9 - vel.z) * k;
    if (diving) { vel.y += (ty - vel.y) * k * 1.3; if (pos.y > floatY - .25 && vel.y > 0) { this.mode = 'swim'; this._diveT = 0; ctx.events.emit('player:splash', .25); } } else { const e = floatY - pos.y; vel.y += (e * 16 - vel.y * 5.2) * dt; vel.y = clamp(vel.y, -14, 3.2); if (this.buffer > 0 && e > -.2 && e < .3) { this.buffer = 0; if (this.tryClimb(_d, max(mag, .6), true)) return; vel.y = 2.4; } }
    const v2 = _p.copy(vel); ph.sweep(pos, v2, dt, .32, 1.5); vel.x = v2.x; vel.z = v2.z; if (pos.y < g.y + .02) { pos.y = g.y + .02; if (vel.y < 0) vel.y = 0; } if (pos.y > floatY + .5 && !diving) pos.y = max(floatY + .5, pos.y - 3 * dt);
    if (!diving && mag > .5) this.tryClimb(_d, mag, true, .9); this.swimPitch = damp(this.swimPitch, diving ? clamp(atan2(vel.y, max(.3, hypot(vel.x, vel.z))), -1.3, 1.3) : 0, 5, dt); this.turn({ ...a, face: false, aim: false }, dt * .6, mag); this.crouch = 0; this.air = 0;
  }
  /** look for a ledge ahead (terrain steps, boxes, rocks, banks) and start pulling up onto it */
  tryClimb(dir, mag, airborne = false, minH = airborne ? .35 : .58) {
    const { pos, ctx } = this, ph = ctx.physics; if (this.p.busyHands || (ctx.survival?.stats?.stamina ?? 50) < 3) return false; if (mag > .1) _o.copy(dir); else _o.set(sin(this.heading), 0, cos(this.heading)); const top = 2.08 + (airborne ? .1 : 0); let best = null;
    for (const r of [.42, .6, .8, 1.02]) { const x = pos.x + _o.x * r, z = pos.z + _o.z * r, g = ph.groundAt(x, z, pos.y + top, 0, _g), h = g.y - pos.y; if (h > minH && h < top && g.ny > .72) { best = { x, z, y: g.y, h, r, c: g.collider }; break; } } if (!best) return false;
    const wall = ph.groundAt(pos.x + _o.x * (best.r - .3), pos.z + _o.z * (best.r - .3), pos.y + top, 0, _g2).y - pos.y; if (!best.c && best.h - wall < .3 * best.h) return false; // a slope, not a ledge
    const sx = best.x + _o.x * .32, sz = best.z + _o.z * .32, s = ph.groundAt(sx, sz, best.y, .4, _g); if (abs(s.y - best.y) > .55) return false; if (ph.ceilingAt(sx, sz, s.y + .5) < s.y + 1.2 || ph.overlap(sx, s.y + .85, sz, .24, (c) => c === best.c)) return false;
    if (!best.c) for (let q = best.r; q > best.r - .4; q -= .04) { const y = ph.groundAt(pos.x + _o.x * q, pos.z + _o.z * q, pos.y + top, 0, _g).y; if (y > best.y - .12) { best.x = pos.x + _o.x * q; best.z = pos.z + _o.z * q; best.y = y; } else break; }
    this.climb = { t: 0, h: best.h, dur: lerp(.62, 1.35, clamp((best.h - .5) / 1.5)) * (this.p.exhausted ? 1.35 : 1), from: pos.clone(), edge: new V(best.x, best.y, best.z), to: new V(sx, s.y, sz), dir: _o.clone(), v0: this.speed }; this.mode = 'climb'; this.buffer = 0; this.vel.set(0, 0, 0); this.crouchOn = false; this.ctx.events.emit('player:climb', best.h); return true;
  }
  climbStep(dt) {
    const c = this.climb, { pos } = this; c.t = min(1, c.t + dt / c.dur); const t = c.t, low = c.h < 1; const u = low ? smooth(.05, .72, t) : smooth(.16, .74, t), f = smooth(low ? .3 : .52, 1, t); const near = .36; _p.copy(c.edge).addScaledVector(c.dir, -near); const kx = smooth(0, .22, t);
    pos.x = lerp(lerp(c.from.x, _p.x, kx), c.to.x, f); pos.z = lerp(lerp(c.from.z, _p.z, kx), c.to.z, f); pos.y = lerp(c.from.y, c.to.y, u); this.heading = wrap(this.heading + wrap(atan2(c.dir.x, c.dir.z) - this.heading) * (1 - exp(-12 * dt))); this.yawRate = 0;
    if (t >= 1) { this.climb = null; this.mode = 'ground'; this.grounded = true; this.coyote = .1; const k = min(c.v0, 2.2); this.vel.set(c.dir.x * k * min(1, this.wish.length()), 0, c.dir.z * k * min(1, this.wish.length())); this.ctx.physics.groundAt(pos.x, pos.z, pos.y, .5, this.g); this.pos.y = this.g.y; this.fallTop = pos.y; this.stepY = 0; }
  }
}
const DEAD = { x: 0, y: 0, camYaw: 0, camPitch: 0 };
