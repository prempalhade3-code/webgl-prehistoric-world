// The survivor: owns movement, camera, body, actions and small contact effects. API in docs/architecture.md and docs/player.md.
import * as THREE from 'three';
import { Rig, clamp, smooth, damp, PI, sin, cos, hypot, min, max, exp } from './rig.js';
import { Controller } from './controller.js';
import { CameraRig } from './camera.js';
import { Anim } from './anim.js';
import { Actions } from './actions.js';
import { Fx } from './fx.js';
import { buildBody } from './body.js';
const V = THREE.Vector3, v0 = new V();
export default class Player {
  constructor(ctx) {
    this.ctx = ctx; this.pos = new V(); this.vel = new V(); this.eye = new V(); this.height = 1.74; this.radius = .3; this.state = { grounded: true, moving: false, sprinting: false, crouching: false, swimming: false, diving: false, climbing: false, aiming: false, dead: false, resting: false, sliding: false };
    this.noise = 0; this.visibility = 1; this.wet = 0; this.firstPerson = false; this.control = true; this.exhausted = false; this.exhaustion = 0; this.injury = 0; this.cold = 0; this.actionW = 0; this.actPel = new V(); this.busyHands = false; this.lookTarget = null; this.camDist = 3.35; this.aimFov = 40; this.fade = 1; this.breath = 1; this.hp = 100; this.impulse = 0; this.lastSafe = new V(); this.auto = null; this._steps = 0; this.walkMode = false; this._ruin = 0;
  }
  async init(ctx) {
    ctx.physics.ctx = ctx; ctx.input.map.walk ||= ['AltLeft', 'CapsLock']; this.rig = new Rig(await ctx.assets.json('assets/human/skeleton.json')); this.ctl = new Controller(this, ctx); this.cam = new CameraRig(this, ctx); this.fx = new Fx(this, ctx); this.actions = new Actions(this, ctx); this.model = new THREE.Group(); this.model.name = 'survivor'; this.model.add(this.rig.root); ctx.scene.add(this.model); this.body = await buildBody(this, ctx); this.anim = new Anim(this, this.rig, ctx);
    const s = ctx.world.spawn; this.spawn = new V(s[0], 0, s[2]); this.teleport(s[0], s[2]); const P = ctx.params; if (P.has('p')) { const [x, z, h] = P.get('p').split(',').map(Number); this.teleport(x, z); if (h !== undefined) this.face(h * PI / 180); } ctx.events.on('game:pause', (b) => this.paused = b);
  }
  get yaw() { return this.cam.yaw; } set yaw(v) { this.cam.yaw = v; } get pitch() { return this.cam.pitch; } set pitch(v) { this.cam.pitch = v; } get speed() { return this.ctl.speed; } /** body heading (compass, rad) */ get heading() { return PI - this.ctl.heading; }
  /** turn body and camera to a compass angle in radians */
  face(yaw) { this.cam.yaw = yaw; this.ctl.heading = PI - yaw; this.anim && (this.anim.placed = false); }
  setControl(b) { this.control = b; }
  teleport(x, z, y) { this.ctl.place(x, z, y); this.cam.snap(); if (this.anim) this.anim.placed = false; this.lastSafe.copy(this.pos); this.body?.springs?.reset(); }
  damage(amount, info = {}) {
    if (this.state.dead || amount <= 0) return; const ctx = this.ctx; if (ctx.debug?.god) return; ctx.events.emit('player:hurt', amount, info); if (info.dir && info.kind !== 'cold') { const k = clamp(amount / 30, .15, 1.4) * (info.knock ?? 1); this.ctl.knock.x += info.dir.x * 6.5 * k; this.ctl.knock.z += info.dir.z * 6.5 * k; if (amount > 14) this.ctl.stagger = clamp(amount / 50, .25, .9); if (amount > 34 && this.ctl.grounded) { this.ctl.vel.y = 2.6; this.ctl.leave(); this.ctl.vel.y = 2.6; } }
    this.actions.hurt(amount, info); ctx.pipeline.shake?.(clamp(amount / 60, .05, .8)); if (!ctx.survival) { this.hp -= amount; if (this.hp <= 0) this.kill(info.kind || 'wounds'); } else if (ctx.survival.stats?.health <= 0) this.kill(info.kind || info.source || 'wounds');
  }
  kill(reason) { if (this.state.dead) return; this.state.dead = true; this.actions.clear(); this.state.aiming = false; this.anim.die(reason); this.ctx.events.emit('player:death', reason); }
  respawn(x, z) { this.state.dead = false; this.hp = 100; this.injury = 0; this.exhaustion = 0; this.cold = 0; this.breath = 1; this.state.resting = false; this.anim.revive(); this.teleport(x ?? this.spawn.x, z ?? this.spawn.z); }
  /** attach an Object3D to 'handR' | 'handL' | 'back'. Socket axes: +Y along the shaft towards tip/head (thumb side), +Z the cutting edge / knuckle side, origin = centre of the grip. returns detach() */
  attach(o, where = 'handR') { return this.body.attach(o, where); }
  /** play an upper-body action. returns false if the hands are busy. opts: {onHit, onEnd, speed=1, target:Vector3} */
  act(name, opts) { return this.actions.play(name, opts); }
  /** force the carry pose: 'none'|'spear'|'torch'|'bow'|'sling'|'tool'|null (null = follow survival.equipped) */
  setCarry(k) { this.actions.force = k; }
  headWorld(o) { return this.body.eyeWorld(o); }
  onStep(p, surface, strength, side) { this.ctx.events.emit('player:step', p, surface, strength); this.fx.step(p, surface, strength, side); this.impulse = max(this.impulse, strength * (surface === 'leaves' || surface === 'gravel' || surface === 'water' ? .85 : surface === 'mud' || surface === 'sand' || surface === 'snow' ? .45 : .62)); }
  onLand(v) { const g = this.ctl.g; if (v > 2) this.fx.land(this.pos, g.surface, clamp(v / 12)); this.impulse = max(this.impulse, clamp(v / 14)); if (v > 11.5) this.damage((v - 11.5) ** 1.25 * 7.5, { source: 'fall', kind: 'fall' }); }
  update(ctx, dt) {
    const c = this.ctl, I = ctx.input, st = this.state, S = ctx.survival?.stats, playing = this.control && !ctx.debug.fly && (!ctx.ui || !ctx.ui.state || ctx.ui.state === 'playing') && !st.dead; ctx.physics.update(ctx, dt); if (dt <= 0) { if (!ctx.debug.fly) this.cam.update(0); return; }
    if (playing) { if (I.locked || I.pad) this.cam.look(I.locked || I.dx || I.dy ? I.dx : 0, I.locked || I.dx || I.dy ? I.dy : 0); if (I.pressed('view')) { this.firstPerson = !this.firstPerson; this.body.setFirstPerson(this.firstPerson); } if (!ctx.ui && !I.locked && I.pressed('attack')) I.lock(); if (I.wheel && !ctx.ui) this.camDist = clamp(this.camDist + I.wheel * .3, 1.6, 6); }
    if (S) { const t = S.stamina; this.exhausted = this.exhausted ? t < 22 : t < 3; this.exhaustion = damp(this.exhaustion, smooth(45, 5, t), 1.5, dt); this.injury = damp(this.injury, max(smooth(42, 8, S.health), smooth(20, 90, S.bleeding || 0) * .5), 1.2, dt); this.cold = damp(this.cold, smooth(32, 8, S.warmth), .8, dt); } else { this._st = clamp((this._st ?? 100) + (st.sprinting ? -6 : 11) * dt, 0, 100); if (!this.testBody) this.exhaustion = damp(this.exhaustion, smooth(45, 5, this._st) * .8, 1.5, dt); }
    const [x, y] = playing ? I.axis() : [0, 0], a = this._a ||= {}; a.x = x; a.y = y; a.jump = playing && I.pressed('jump'); a.jumpHeld = playing && I.held('jump'); a.sprint = playing && I.held('sprint'); a.walk = playing && I.held('walk'); a.crouchPress = playing && I.pressed('crouch'); a.crouchHeld = playing && I.held('crouch'); a.camYaw = this.cam.yaw; a.camPitch = this.cam.pitch; if (this.auto) this.auto(a, dt); if (st.resting && (hypot(a.x, a.y) > .3 || a.jump)) st.resting = false; if (st.resting || this.actions.rooted) { a.x = a.y = 0; a.jump = false; }
    this.actions.input(playing, I, dt); a.aim = st.aiming; a.face = this.firstPerson || this.actions.facing; c.moveMul = this.actions.moveMul; c.step(a, dt); this.breathe(dt, S);
    st.grounded = c.grounded; st.moving = c.speed > .25; st.sprinting = c.sprint && c.speed > 4.2; st.crouching = c.crouch > .5; st.swimming = c.mode === 'swim' || c.mode === 'dive'; st.diving = c.mode === 'dive'; st.climbing = c.mode === 'climb'; st.sliding = c.slide > .4; this.height = c.height;
    // --- body
    this.actions.update(dt); this.anim.update(dt); const R = this.anim.R; this.model.position.copy(R); this.model.rotation.y = c.heading; this.model.updateMatrixWorld(true); this.body.update(dt); this.headWorld(this.eye); this.sense(ctx, dt);
    const veg = ctx.vegetation; if (veg?.push && !st.climbing) { veg.push(this.pos.x, this.pos.y + .35, this.pos.z, .62); if (c.speed > 2.5) veg.push(this.pos.x + this.vel.x * .09, this.pos.y + .55, this.pos.z + this.vel.z * .09, .55); } ctx.U.uPlayerPos.value.copy(this.pos);
    if (!ctx.debug.fly) this.cam.update(dt); this.body.visibility(this.cam, ctx.camera); this.fx.update(dt);
    if (c.grounded && c.depth < .4 && !st.dead && c.g.ny > .8 && (this._ruin += dt) > 1) { this._ruin = 0; this.lastSafe.copy(this.pos); } if (this.pos.y < -300 || !Number.isFinite(this.pos.x)) this.teleport(this.lastSafe.x, this.lastSafe.z);
  }
  breathe(dt, S) { const c = this.ctl, under = c.mode === 'dive' && c.water - (this.pos.y + 1.0) > .15; if (under) { this.breath = max(0, this.breath - dt / 42); if (this.breath <= 0 && (this._dr = (this._dr || 0) + dt) > 1) { this._dr = 0; this.damage(9, { source: 'water', kind: 'drown' }); } } else this.breath = min(1, this.breath + dt / 3.5); void S; }
  sense(ctx, dt) { // noise, visibility and wetness as the animals perceive them
    const c = this.ctl, st = this.state; const base = c.grounded && c.speed > .3 ? clamp((c.speed - .8) / 6.2) * (st.crouching ? .3 : 1) * .55 : st.swimming ? .12 + c.speed * .12 : 0; this.impulse *= exp(-5 * dt); this.noise = clamp(max(base, this.impulse, this.actions.noise || 0)); this._cov = this._cov === undefined || ctx.time.frame % 12 === 0 ? ctx.vegetation?.coverAt?.(this.pos.x, this.pos.z) ?? 0 : this._cov;
    const night = ctx.sky?.isNight ? .45 : 1; const v = clamp((st.crouching ? .55 : 1) * (1 - this._cov * (st.crouching ? .85 : .35)) * night * (c.speed < .3 ? .75 : 1) + (this.torchLit ? .5 : 0) + (st.sprinting ? .15 : 0)); this.visibility = damp(this.visibility, st.diving ? .1 : v, 4, dt); if (ctx.ecosystem?.noise && this.noise > .3 && (this._nt = (this._nt || 0) - dt) <= 0) { this._nt = .4; ctx.ecosystem.noise(this.pos.x, this.pos.z, this.noise, this); }
    const sub = clamp(c.depth / 1.4), rain = (ctx.U.uRain.value || 0) * (1 - (ctx.vegetation?.canopyAt?.(this.pos.x, this.pos.z) ?? 0) * .6) * (1 - (ctx.landmarks?.shelterAt?.(this.pos) ?? 0)); if (sub > .05) this.wet = max(this.wet, min(1, this.wet + dt * 3), Math.min(1, sub * 1.1)); else this.wet = clamp(this.wet + dt * (rain * .03 - (rain > .05 ? 0 : .006))); this.wetLine = max(sub * 1.74, (this.wetLine || 0) - dt * .012); this.body.setWet(this.wet, this.wetLine);
  }
}
