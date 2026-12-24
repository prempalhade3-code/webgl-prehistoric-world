// Lightweight physics: spatial-hashed static colliders + ground providers + swept capsule + ray/sphere casts + projectiles.
// Player movement, creature feet, cameras, thrown spears and dropped items all go through this object.
import * as THREE from 'three';
const CELL = 8, key = (i, j) => (i + 32768) * 65536 + (j + 32768), _n = new THREE.Vector3(), { min, max, abs, hypot, floor, ceil, sqrt, sin, cos } = Math;
export class Physics {
  constructor(world) { this.world = world; this.cells = new Map(); this.items = new Map(); this.id = 1; this.gravity = 19; this.projectiles = []; this._stamp = 0; this.ctx = null; }
  _span(c, f) { const r = c.br, i0 = floor((c.x - r) / CELL), i1 = floor((c.x + r) / CELL), j0 = floor((c.z - r) / CELL), j1 = floor((c.z + r) / CELL); for (let i = i0; i <= i1; i++) for (let j = j0; j <= j1; j++) f(key(i, j)); }
  /** static collider. types: {type:'cyl',x,y,z,r,h} (y = base) | {type:'sph',x,y,z,r} | {type:'box',x,y,z,hx,hy,hz,yaw} (y = centre) |
   *  {type:'ground',x,z,r,fn(x,z,y)->null|{y,nx?,ny?,nz?,surface?,ceil?},override?} walkable surface (override = replaces terrain, e.g. cave floors; ceil = y of the roof above, blocks heads, jumps and the camera).
   *  Optional: tag ('tree','rock',...), ref (anything), soft (true = blocks nothing, ray only), blocksSight, noTop (box top not walkable), walk (true/false: is the top of a sph/cyl walkable; default: sph tagged 'rock', cyl lower than 2.2 m). Returns id. */
  add(c) { c.id = this.id++; c._m = 0; c.br = c.type === 'box' ? hypot(c.hx, c.hz) : c.r; c._w = c.type === 'sph' ? (c.walk ?? c.tag === 'rock') : c.type === 'cyl' ? (c.walk ?? c.h < 2.2) : false; this.items.set(c.id, c); this._span(c, (k) => { let a = this.cells.get(k); if (!a) this.cells.set(k, a = []); a.push(c); }); return c.id; }
  remove(id) { const c = this.items.get(id); if (!c) return; this.items.delete(id); this._span(c, (k) => { const a = this.cells.get(k); if (a) { const i = a.indexOf(c); if (i >= 0) { a[i] = a[a.length - 1]; a.pop(); } if (!a.length) this.cells.delete(k); } }); }
  near(x, z, r, out = []) { out.length = 0; const s = ++this._stamp, i0 = floor((x - r) / CELL), i1 = floor((x + r) / CELL), j0 = floor((z - r) / CELL), j1 = floor((z + r) / CELL); for (let i = i0; i <= i1; i++) for (let j = j0; j <= j1; j++) { const a = this.cells.get(key(i, j)); if (a) for (const c of a) if (c._m !== s) { c._m = s; out.push(c); } } return out; }
  /** highest walkable surface at or below y+step (y defaults to +inf). returns {y,nx,ny,nz,surface,collider,ceil} (reused object unless out given) */
  groundAt(x, z, y = Infinity, step = .55, out = this._g ||= {}) {
    let best = this.world.heightAt(x, z), src = null, over = null, roof = Infinity; const a = this.cells.get(key(floor(x / CELL), floor(z / CELL)));
    if (a) for (const c of a) {
      if (c.soft) continue; const t = c.type;
      if (t === 'ground') { if ((x - c.x) ** 2 + (z - c.z) ** 2 > c.r * c.r) continue; const g = c.fn(x, z, y); if (!g || g.y > y + step) continue; if (c.override) { if (!over || g.y > over.y) { over = g; src = c; best = g.y; if (g.ceil !== undefined) roof = g.ceil; } } else if (!over && g.y > best) { best = g.y; src = c; c._g = g; if (g.ceil !== undefined) roof = g.ceil; } }
      else if (t === 'box') { if (c.noTop) continue; const s = sin(c.yaw || 0), k = cos(c.yaw || 0), dx = x - c.x, dz = z - c.z, lx = dx * k - dz * s, lz = dx * s + dz * k; if (abs(lx) < c.hx && abs(lz) < c.hz && c.y + c.hy <= y + step && c.y + c.hy > best) { best = c.y + c.hy; src = c; } }
      else if (c._w) { const dx = x - c.x, dz = z - c.z, d2 = dx * dx + dz * dz; if (t === 'sph') { if (d2 > c.r * c.r * .72) continue; const h = c.y + sqrt(c.r * c.r - d2); if (h <= y + step && h > best) { best = h; src = c; } } else if (d2 < c.r * c.r) { const h = c.y + c.h; if (h <= y + step && h > best) { best = h; src = c; } } }
    }
    out.y = best; out.collider = src; out.ceil = roof; const g = over || (src && src.type === 'ground' && src._g);
    if (g && g.ny !== undefined) { out.nx = g.nx; out.ny = g.ny; out.nz = g.nz; } else if (src && src.type === 'sph') { out.nx = (x - src.x) / src.r; out.ny = (best - src.y) / src.r; out.nz = (z - src.z) / src.r; } else if (src && src.type !== 'ground') { out.nx = 0; out.ny = 1; out.nz = 0; } else { this.world.normalAt(x, z, _n); out.nx = _n.x; out.ny = _n.y; out.nz = _n.z; }
    out.surface = (g && g.surface) || (src ? src.surface || (src.tag === 'tree' ? 'wood' : 'rock') : null) || this.world.surfaceAt(x, z); return out;
  }
  /** lowest solid thing above y in the column (cave roofs, arches, box undersides) or Infinity */
  ceilingAt(x, z, y, r = .2) {
    let best = Infinity; const a = this.cells.get(key(floor(x / CELL), floor(z / CELL))); if (!a) return best;
    for (const c of a) {
      if (c.soft) continue; if (c.type === 'ground') { if ((x - c.x) ** 2 + (z - c.z) ** 2 > c.r * c.r) continue; const g = c.fn(x, z, y); if (g && g.ceil !== undefined && g.ceil > y) best = min(best, g.ceil); }
      else if (c.type === 'sph') { const d2 = (x - c.x) ** 2 + (z - c.z) ** 2, R = c.r + r * .5; if (d2 < R * R) { const h = c.y - sqrt(R * R - d2); if (h > y) best = min(best, h); } }
      else if (c.type === 'box') { const s = sin(c.yaw || 0), k = cos(c.yaw || 0), dx = x - c.x, dz = z - c.z; if (abs(dx * k - dz * s) < c.hx + r * .5 && abs(dx * s + dz * k) < c.hz + r * .5 && c.y - c.hy > y) best = min(best, c.y - c.hy); }
    } return best;
  }
  /** push a vertical capsule (feet at p.y) out of solid colliders. mutates p (and v if given). returns the last collider touched or null */
  depenetrate(p, r, h, v = null, L = this.near(p.x, p.z, r + 1, this._l ||= [])) {
    let hit = null;
    for (let it = 0; it < 3; it++) {
      let any = false;
      for (const c of L) {
        if (c.type === 'ground' || c.soft) continue; let nx = 0, nz = 0, pen = 0;
        if (c.type === 'cyl') { if (p.y > c.y + c.h - (c._w ? .45 : .1) || p.y + h < c.y) continue; const dx = p.x - c.x, dz = p.z - c.z, d = hypot(dx, dz); pen = r + c.r - d; if (pen <= 0) continue; if (d > 1e-4) { nx = dx / d; nz = dz / d; } else nx = 1; }
        else if (c.type === 'sph') { const cy = max(p.y + r, min(c.y, p.y + h - r)), dy = cy - c.y, q = (r + c.r) ** 2 - dy * dy; if (q <= 0) continue; const R = sqrt(q), dx = p.x - c.x, dz = p.z - c.z, d = hypot(dx, dz); pen = R - d; if (pen <= 0 || p.y > c.y + c.r * .8) continue; if (c._w && d < c.r * .845 && p.y > c.y + sqrt(c.r * c.r - d * d) - .35) continue; if (d > 1e-4) { nx = dx / d; nz = dz / d; } else nx = 1; }
        else if (c.type === 'box') { if (p.y > c.y + c.hy - (c.noTop ? .05 : .45) || p.y + h < c.y - c.hy) continue; const s = sin(c.yaw || 0), k = cos(c.yaw || 0), dx = p.x - c.x, dz = p.z - c.z, lx = dx * k - dz * s, lz = dx * s + dz * k, qx = max(-c.hx, min(c.hx, lx)), qz = max(-c.hz, min(c.hz, lz)); let ex = lx - qx, ez = lz - qz; const d = hypot(ex, ez); if (d > r) continue; if (d > 1e-4) { ex /= d; ez /= d; pen = r - d; } else { const px = c.hx - abs(lx), pz = c.hz - abs(lz); if (px < pz) { ex = Math.sign(lx) || 1; ez = 0; pen = px + r; } else { ex = 0; ez = Math.sign(lz) || 1; pen = pz + r; } } nx = ex * k + ez * s; nz = -ex * s + ez * k; }
        if (pen < 1e-5) continue; p.x += nx * pen; p.z += nz * pen; hit = c; any = true; this.hitN ||= { x: 0, z: 0 }; this.hitN.x = nx; this.hitN.z = nz; if (v) { const q = v.x * nx + v.z * nz; if (q < 0) { v.x -= q * nx; v.z -= q * nz; } }
      }
      if (!any) break;
    }
    return hit;
  }
  /** swept capsule: moves p by v*dt in steps no longer than half the radius, sliding along walls and never tunnelling. returns last collider touched */
  sweep(p, v, dt, r, h) { const d = hypot(v.x, v.z) * dt, n = max(1, ceil(d / (r * .5))), q = dt / n, L = this.near(p.x, p.z, r + d + 1, this._l ||= []); let hit = null; for (let i = 0; i < n; i++) { p.x += v.x * q; p.y += v.y * q; p.z += v.z * q; hit = this.depenetrate(p, r, h, v, L) || hit; } return hit; }
  /** is there any solid collider within r of a point? returns it or null */
  overlap(x, y, z, r, ignore) { for (const c of this.near(x, z, r, this._ov ||= [])) { if (c.type === 'ground' || c.soft || ignore?.(c)) continue; if (c.type === 'sph') { if ((x - c.x) ** 2 + (y - c.y) ** 2 + (z - c.z) ** 2 < (r + c.r) ** 2) return c; } else if (c.type === 'cyl') { if (hypot(x - c.x, z - c.z) < r + c.r && y + r > c.y && y - r < c.y + c.h) return c; } else { const s = sin(c.yaw || 0), k = cos(c.yaw || 0), dx = x - c.x, dz = z - c.z, a = max(0, abs(dx * k - dz * s) - c.hx), b = max(0, abs(y - c.y) - c.hy), e = max(0, abs(dx * s + dz * k) - c.hz); if (a * a + b * b + e * e < r * r) return c; } } return null; }
  _floor(x, z, y) { // terrain height, unless an override ground (cave) contains this height
    const a = this.cells.get(key(floor(x / CELL), floor(z / CELL))); let h = this.world.heightAt(x, z); this._roof = Infinity;
    if (a) for (const c of a) if (c.type === 'ground' && !c.soft && (x - c.x) ** 2 + (z - c.z) ** 2 < c.r * c.r) { const g = c.fn(x, z, y); if (!g) continue; if (c.override) { if (y > g.y - .6) { h = g.y; this._roof = g.ceil ?? Infinity; } } else if (g.y > h && g.y < y + .4) h = g.y; } return h;
  }
  /** march against ground (terrain, caves, ground providers), inflated by r. distance or Infinity */
  _march(o, d, mx, r) { let t = 0, pt = 0; const f = (t) => { const y = o.y + d.y * t, h = this._floor(o.x + d.x * t, o.z + d.z * t, y); return min(y - r - h, this._roof - y - r); }; if (f(0) < 0) return 0; while (t < mx) { const y = f(t); if (y < 0) { let a = pt, b = t; for (let i = 0; i < 9; i++) { const m = (a + b) / 2; if (f(m) < 0) b = m; else a = m; } return b; } pt = t; t += max(.12, min(y * .5, 12), t * .004); } return f(mx) < 0 ? mx : Infinity; }
  /** ray vs terrain + colliders. opts: {terrain=true, ignore=Set(ids)|fn(c)->bool, sight=false (only blocksSight), radius=0} -> null | {t,point,collider} */
  raycast(o, d, mx = 100, opts = {}) {
    const R = opts.radius || 0; let t = opts.terrain === false ? Infinity : mx > 60 && !R ? this.world.raycastTerrain(o, d, mx) : this._march(o, d, mx, R), hit = null; if (t > mx) t = Infinity; const seen = ++this._stamp, dh = hypot(d.x, d.z), steps = ceil(min(mx, t) * dh / CELL) + 1, st = dh > 1e-5 ? CELL / dh : 1e9;
    for (let s = 0; s <= steps; s++) { const q = min(s * st, mx), i = floor((o.x + d.x * q) / CELL), j = floor((o.z + d.z * q) / CELL); if (q > t + st) break; for (let a = -1; a <= 1; a++) for (let b = -1; b <= 1; b++) { const L = this.cells.get(key(i + a, j + b)); if (!L) continue; for (const c of L) { if (c._m === seen || c.type === 'ground') continue; c._m = seen; if (opts.sight && !c.blocksSight && c.tag !== 'tree' && c.tag !== 'rock') continue; if (typeof opts.ignore === 'function' ? opts.ignore(c) : opts.ignore?.has(c.id)) continue; const h = this._ray(o, d, c, R); if (h >= 0 && h < t && h <= mx) { t = h; hit = c; } } } if (dh < 1e-5) break; }
    return t < Infinity ? { t, point: new THREE.Vector3(o.x + d.x * t, o.y + d.y * t, o.z + d.z * t), collider: hit } : null;
  }
  /** cast a sphere of radius r. same result as raycast (point = sphere centre at contact) */
  sphereCast(o, d, r, mx = 10, opts = {}) { opts.radius = r; return this.raycast(o, d, mx, opts); }
  /** outward surface normal of a raycast hit */
  normalOf(hit, out = new THREE.Vector3()) {
    const c = hit.collider, p = hit.point; if (!c) { const g = this.groundAt(p.x, p.z, p.y, .4, this._gn ||= {}); return out.set(g.nx, g.ny, g.nz); }
    if (c.type === 'sph') return out.set(p.x - c.x, p.y - c.y, p.z - c.z).normalize(); if (c.type === 'cyl') return p.y > c.y + c.h - .03 ? out.set(0, 1, 0) : out.set(p.x - c.x, 0, p.z - c.z).normalize();
    const s = sin(c.yaw || 0), k = cos(c.yaw || 0), dx = p.x - c.x, dz = p.z - c.z, x = (dx * k - dz * s) / c.hx, y = (p.y - c.y) / c.hy, z = (dx * s + dz * k) / c.hz, a = abs(x), b = abs(y), e = abs(z); if (b > a && b > e) return out.set(0, Math.sign(y), 0); return a > e ? out.set(Math.sign(x) * k, 0, -Math.sign(x) * s) : out.set(Math.sign(z) * s, 0, Math.sign(z) * k);
  }
  _ray(o, d, c, R = 0) {
    if (c.type === 'sph') { const x = o.x - c.x, y = o.y - c.y, z = o.z - c.z, r = c.r + R, b = x * d.x + y * d.y + z * d.z, w = x * x + y * y + z * z - r * r, q = b * b - w; if (q < 0) return -1; const t = -b - sqrt(q); return t < 0 && w < 0 ? 0 : t; }
    if (c.type === 'cyl') { const x = o.x - c.x, z = o.z - c.z, r = c.r + R, lo = c.y - R, hi = c.y + c.h + R, a = d.x * d.x + d.z * d.z, w = x * x + z * z - r * r; if (w < 0 && o.y > lo && o.y < hi) return 0; let best = -1; if (a > 1e-8) { const b = x * d.x + z * d.z, q = b * b - a * w; if (q >= 0) { const t = (-b - sqrt(q)) / a, y = o.y + d.y * t; if (t >= 0 && y > lo && y < hi) best = t; } } if (d.y < -1e-6 && o.y > hi) { const t = (hi - o.y) / d.y, px = x + d.x * t, pz = z + d.z * t; if (px * px + pz * pz < r * r && (best < 0 || t < best)) best = t; } return best; }
    const s = sin(c.yaw || 0), k = cos(c.yaw || 0), dx = o.x - c.x, dz = o.z - c.z; let a = 0, b = Infinity;
    for (let i = 0; i < 3; i++) { const O = i === 0 ? dx * k - dz * s : i === 1 ? o.y - c.y : dx * s + dz * k, D = i === 0 ? d.x * k - d.z * s : i === 1 ? d.y : d.x * s + d.z * k, E = (i === 0 ? c.hx : i === 1 ? c.hy : c.hz) + R; if (abs(D) < 1e-8) { if (abs(O) > E) return -1; continue; } let p = (-E - O) / D, q = (E - O) / D; if (p > q) { const z = p; p = q; q = z; } a = max(a, p); b = min(b, q); if (a > b) return -1; } return a;
  }
  /** Fly something. {pos, vel, radius=.03, gravity=9.8, drag=.012 (per m), mesh (its +Y is the direction of flight), align=true, spin (rad/s, tumbling stones), stick (stays in what it hits), penetrate=.12 m, life=12 s,
   *  ignore(creature|collider)->bool, onHit({point,normal,dir,vel,speed,collider,creature,part,bone,surface,water}), onStep(p), onEnd()} -> projectile {pos,vel,alive,stuck,mesh,remove()} */
  launch(o) {
    const p = { radius: .03, gravity: 9.8, drag: .012, align: true, penetrate: .12, life: 12, ...o, pos: new THREE.Vector3().copy(o.pos), vel: new THREE.Vector3().copy(o.vel), alive: true, stuck: false, t: 0, wet: false, q: 0, dir: new THREE.Vector3() };
    p.dir.copy(p.vel).normalize(); p.remove = () => { p.alive = false; p.mesh?.removeFromParent(); const i = this.projectiles.indexOf(p); if (i >= 0) this.projectiles.splice(i, 1); }; if (p.mesh) { if (!p.mesh.parent) this.ctx?.scene.add(p.mesh); p.mesh.position.copy(p.pos); p.mesh.quaternion.setFromUnitVectors(_up, p.dir); } this.projectiles.push(p); return p;
  }
  /** stepped by the player system once per frame */
  update(ctx, dt) {
    if (dt <= 0) return; for (let i = this.projectiles.length - 1; i >= 0; i--) {
      const p = this.projectiles[i]; p.t += dt;
      if (p.stuck) { if (p.mesh && p.q < 1.2) { p.q += dt; const a = Math.exp(-p.q * 6) * .055 * sin(p.q * 62); _q.setFromAxisAngle(p.qa, a); p.mesh.quaternion.copy(p.q0).multiply(_q); } if (p.t > p.life + (p.stick === true ? 1e9 : 0)) { p.onEnd?.(); p.remove(); } continue; }
      const n = max(1, ceil(dt / .009)), h = dt / n; for (let k = 0; k < n && p.alive && !p.stuck; k++) this._fly(ctx, p, h); if (!p.alive || p.stuck) continue;
      if (p.mesh) { p.mesh.position.copy(p.pos); if (p.spin) { p.mesh.rotateX(p.spin * dt); p.mesh.rotateZ(p.spin * .37 * dt); } else if (p.align && p.vel.lengthSq() > .5) { p.dir.copy(p.vel).normalize(); _q.setFromUnitVectors(_up, p.dir); p.mesh.quaternion.slerp(_q, 1 - Math.exp(-14 * dt)); } } p.onStep?.(p); if (p.t > p.life) { p.onEnd?.(); p.remove(); }
    }
  }
  _fly(ctx, p, h) {
    const sp = p.vel.length(), k = Math.exp(-(p.wet ? 1.6 : p.drag) * max(sp, p.wet ? 1.5 : 0) * h); p.vel.multiplyScalar(k); p.vel.y -= p.gravity * (p.wet ? .25 : 1) * h; const L = p.vel.length() * h; if (L < 1e-6) return; _d.copy(p.vel).normalize(); _o.copy(p.pos); const ig = p.ignore;
    let hit = this.raycast(_o, _d, L + p.radius, ig ? { ignore: ig } : _none), cr = ctx.creatures?.raycast?.(_o, _d, L + p.radius); if (cr && ig?.(cr.creature)) cr = null; if (cr && (!hit || cr.t <= hit.t)) hit = { t: cr.t, point: cr.point || _o.clone().addScaledVector(_d, cr.t), creature: cr.creature || cr.c, part: cr.part, bone: cr.bone, collider: null, normal: cr.normal };
    const wl = this.world.waterLevelAt(p.pos.x, p.pos.z); if (!p.wet && wl > -1e8 && p.pos.y + p.vel.y * h < wl && p.pos.y >= wl && this.world.heightAt(p.pos.x, p.pos.z) < wl) { p.wet = true; ctx.events.emit('splash', new THREE.Vector3(p.pos.x, wl, p.pos.z), min(1, .15 + p.vel.length() * .015)); ctx.water?.splash?.(p.pos.x, wl, p.pos.z, .3); }
    if (!hit) { p.pos.addScaledVector(p.vel, h); return; }
    const nrm = hit.normal || (hit.creature ? _d.clone().negate() : this.normalOf(hit)), speed = p.vel.length(), info = { point: hit.point, normal: nrm, dir: _d.clone(), vel: p.vel.clone(), speed, collider: hit.collider, creature: hit.creature || null, part: hit.part, bone: hit.bone, surface: hit.creature ? 'flesh' : hit.collider ? (hit.collider.tag === 'tree' ? 'wood' : hit.collider.surface || 'rock') : this.world.surfaceAt(hit.point.x, hit.point.z), water: p.wet, projectile: p };
    const hard = info.surface === 'rock', graze = -_d.dot(nrm), stick = p.stick && !hard && (hit.creature || graze > .22); let r; try { r = p.onHit?.(info); } catch (e) { console.error('[projectile]', e); } if (!p.alive) return;
    if (stick && r !== false) { p.stuck = true; p.pos.copy(hit.point).addScaledVector(_d, p.penetrate); p.vel.set(0, 0, 0); if (p.mesh) { p.mesh.position.copy(p.pos); p.mesh.quaternion.setFromUnitVectors(_up, _d); const host = hit.bone || hit.creature?.root; if (host) { host.updateWorldMatrix(true, false); host.attach(p.mesh); } p.q0 = p.mesh.quaternion.clone(); p.qa = new THREE.Vector3(1, 0, .4).normalize(); p.q = 0; } return; }
    const vn = p.vel.dot(nrm); p.pos.copy(hit.point).addScaledVector(nrm, p.radius + .01); p.vel.addScaledVector(nrm, -vn * (1 + (hard ? .38 : .18))); p.vel.multiplyScalar(hard ? .62 : .4); p.bounces = (p.bounces || 0) + 1; if (p.vel.length() < .8 || p.bounces > 9) { p.stuck = true; p.pos.y -= p.radius; if (p.mesh) { p.mesh.position.copy(p.pos); if (p.align) { _d.copy(p.dir); _d.addScaledVector(nrm, -_d.dot(nrm)).normalize(); p.mesh.quaternion.setFromUnitVectors(_up, _d); } p.q0 = p.mesh.quaternion.clone(); p.q = 9; } }
  }
}
const _q = new THREE.Quaternion(), _up = new THREE.Vector3(0, 1, 0), _o = new THREE.Vector3(), _d = new THREE.Vector3(), _none = {};
