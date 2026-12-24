// Skeleton in model space with identity rest rotations, plus the FK/IK used by the procedural animation. No per-frame allocation.
import * as THREE from 'three';
const V = THREE.Vector3, Q = THREE.Quaternion; const _a = new V(), _b = new V(), _c = new V(), _d = new V(), _e = new V(), _m = new THREE.Matrix4(), _q = new Q(), _q2 = new Q(), _x = new V(), _y = new V(), _z = new V();
export const { sin, cos, abs, min, max, PI, sqrt, acos, atan2, hypot, exp, sign, floor } = Math; export const RAD = PI / 180;
export const X = new V(1, 0, 0), Y = new V(0, 1, 0), Z = new V(0, 0, 1);
/** rotation that maps the rest frame (r = bone direction, h = hinge) onto (u, k). r,u need not be perpendicular to h,k */
function frame(u, k, out) { _x.copy(u).normalize(); _y.copy(k).addScaledVector(_x, -k.dot(_x)).normalize(); _z.crossVectors(_x, _y); _m.makeBasis(_x, _y, _z); return out.setFromRotationMatrix(_m); }
export class Rig {
  constructor(json) {
    const J = json.joints, n = this.n = J.length; this.json = json; this.names = J.map((j) => j.n); this.parent = J.map((j) => j.p); this.I = {}; J.forEach((j, i) => this.I[j.n] = i);
    this.rest = J.map((j) => new V(...j.x)); this.off = J.map((j, i) => j.p < 0 ? this.rest[i].clone() : this.rest[i].clone().sub(this.rest[j.p]));
    this.q = J.map(() => new Q()); this.t = this.off.map((v) => v.clone()); this.MQ = J.map(() => new Q()); this.MP = this.rest.map((v) => v.clone()); this.desc = J.map((_, i) => { const L = []; for (let k = i + 1; k < n; k++) { let p = k; while (p > i) p = this.parent[p]; if (p === i) L.push(k); } return L; });
    this.bones = J.map((j, i) => { const b = new THREE.Bone(); b.name = j.n; b.position.copy(this.off[i]); return b; }); J.forEach((j, i) => { if (j.p >= 0) this.bones[j.p].add(this.bones[i]); }); this.root = this.bones[0];
    this.inv = this.rest.map((v) => new THREE.Matrix4().makeTranslation(-v.x, -v.y, -v.z)); this.skeleton = new THREE.Skeleton(this.bones, this.inv);
    const I = this.I, len = (a, b) => this.rest[I[a]].distanceTo(this.rest[I[b]]); this.limbs = {};
    for (const S of ['L', 'R']) for (const [nm, a, b, c] of [['leg', 'thigh_', 'shin_', 'foot_'], ['arm', 'upperarm_', 'forearm_', 'hand_']]) {
      const A = a + S, B = b + S, C = c + S, r1 = new V().subVectors(this.rest[I[B]], this.rest[I[A]]), r2 = new V().subVectors(this.rest[I[C]], this.rest[I[B]]), h = nm === 'leg' ? X.clone() : new V().crossVectors(r1, Z).normalize(), f1 = new Q(), f2 = new Q(); frame(r1, h, f1); frame(r2, h, f2);
      this.limbs[nm + S] = { a: I[A], b: I[B], c: I[C], l1: len(A, B), l2: len(B, C), f1: f1.clone().invert(), f2: f2.clone().invert(), r1: r1.normalize(), r2: r2.normalize(), h, flex: 0, reach: len(A, B) + len(B, C) };
    }
    // base pose: arms hanging straight down, forearm collinear, palms facing the thighs. animation angles are measured from here.
    this.base = J.map(() => new Q()); for (const S of ['L', 'R']) { const l = this.limbs['arm' + S]; this.base[l.a].setFromUnitVectors(l.r1, new V(0, -1, 0)); _q.copy(this.base[l.a]).invert(); _a.set(0, -1, 0).applyQuaternion(_q); this.base[l.b].setFromUnitVectors(l.r2, _a); }
    this.hand = {}; for (const S of ['L', 'R']) { const h = json.hand[S], u = new V(...h.u), t = new V(...h.t), nn = new V(...h.n); _m.makeBasis(u, t, _c.crossVectors(u, t)); this.hand[S] = { u, t, n: nn, hf: S === 'L' ? 1 : -1, inv: new Q().setFromRotationMatrix(_m).invert(), curl: new V().crossVectors(u, nn).normalize(), sock: I['handSocket_' + S], f: ['index', 'middle', 'ring', 'pinky'].map((f) => [1, 2, 3].map((k) => I[f + k + '_' + S])), th: [1, 2, 3].map((k) => I['thumb' + k + '_' + S]) }; }
  }
  reset() { for (let i = 0; i < this.n; i++) { this.q[i].copy(this.base[i]); this.t[i].copy(this.off[i]); } }
  one(i) { const p = this.parent[i]; if (p < 0) { this.MQ[i].copy(this.q[i]); this.MP[i].copy(this.t[i]); return; } this.MQ[i].multiplyQuaternions(this.MQ[p], this.q[i]); this.MP[i].copy(this.t[i]).applyQuaternion(this.MQ[p]).add(this.MP[p]); }
  fk(i = 0) { this.one(i); for (const k of this.desc[i]) this.one(k); }
  /** set local rotation from a wanted model-space rotation */
  model(i, qm) { this.q[i].copy(this.MQ[this.parent[i]]).invert().multiply(qm); }
  /** two-bone IK in model space. pole = direction the knee/elbow should point. returns 0..1+ extension ratio before clamping */
  limb(name, target, pole, soft = .995) {
    const l = this.limbs[name], A = this.MP[l.a]; _a.subVectors(target, A); let L = _a.length(); const ratio = L / l.reach, mx = l.reach * soft; if (L > mx) L = mx; L = max(L, abs(l.l1 - l.l2) + .02); _a.normalize();
    _b.copy(pole).addScaledVector(_a, -pole.dot(_a)); if (_b.lengthSq() < 1e-6) _b.set(0, 0, 1).addScaledVector(_a, -_a.z); _b.normalize(); const ca = min(1, max(-1, (l.l1 * l.l1 + L * L - l.l2 * l.l2) / (2 * l.l1 * L))), sa = sqrt(1 - ca * ca);
    _c.copy(_a).multiplyScalar(ca).addScaledVector(_b, sa); /* upper dir */ _d.copy(A).addScaledVector(_c, l.l1); _e.copy(A).addScaledVector(_a, L).sub(_d); _b.cross(_a); /* hinge = pole x dir */ _a.copy(_b);
    frame(_c, _a, _q2).multiply(l.f1); this.model(l.a, _q2); this.one(l.a); frame(_e, _a, _q2).multiply(l.f2); this.model(l.b, _q2); this.one(l.b); this.one(l.c); return ratio;
  }
  /** quaternion (model space) for a hand whose fingers point along `dir` and whose thumb side points along `thumb` */
  handRot(S, dir, thumb, out) { const h = this.hand[S]; _x.copy(dir).normalize(); _y.copy(thumb).addScaledVector(_x, -thumb.dot(_x)).normalize(); _z.crossVectors(_x, _y); _m.makeBasis(_x, _y, _z); return out.setFromRotationMatrix(_m).multiply(h.inv); }
  /** finger curl: c = 0 open .. 1 fist, per finger array or number; thumb 0..1 opposes; spread in rad */
  fingers(S, c, thumb = 0, spread = 0) { const h = this.hand[S]; for (let f = 0; f < 4; f++) { const k = typeof c === 'number' ? c : c[f]; _q.setFromAxisAngle(h.curl, k * 1.35 - .12); const a = this.q[h.f[f][0]]; a.copy(_q); if (spread) { _q.setFromAxisAngle(h.n, (1.4 - f) * spread * h.hf); a.premultiply(_q); } this.q[h.f[f][1]].setFromAxisAngle(h.curl, k * 1.6 - .1); this.q[h.f[f][2]].setFromAxisAngle(h.curl, k * 1.0 - .05); }
    _a.copy(h.u).multiplyScalar(.75).addScaledVector(h.t, -.25).addScaledVector(h.n, .2).normalize(); this.q[h.th[0]].setFromAxisAngle(_a, thumb * .75 * h.hf); _q.setFromAxisAngle(h.n, thumb * .22 * h.hf); this.q[h.th[0]].multiply(_q); this.q[h.th[1]].setFromAxisAngle(_b.crossVectors(h.u, _c.copy(h.n).multiplyScalar(.6).addScaledVector(h.t, -.8).normalize()).normalize(), thumb * .5); this.q[h.th[2]].setFromAxisAngle(_b, thumb * .7); }
  /** share hand roll along the forearm so the wrist does not collapse */
  twist() { for (const S of ['L', 'R']) { const l = this.limbs['arm' + S], q = this.q[l.c], a = l.r2, p = q.x * a.x + q.y * a.y + q.z * a.z; _q.set(a.x * p, a.y * p, a.z * p, q.w); if (_q.lengthSq() < 1e-8) continue; _q.normalize(); if (_q.w < 0) _q.set(-_q.x, -_q.y, -_q.z, -_q.w); this.q[this.I['forearmtwist_' + S]].identity().slerp(_q, .55); } }
  write() { for (let i = 1; i < this.n; i++) { this.bones[i].quaternion.copy(this.q[i]); this.bones[i].position.copy(this.t[i]); } }
}
/** second-order spring, unconditionally stable (semi-implicit). x,v scalars */
export class Spring { constructor(f = 3, z = .6, x = 0) { this.f = f; this.z = z; this.x = x; this.v = 0; } to(g, dt) { if (dt <= 0) return this.x; const w = this.f * 2 * PI, d = 1 + 2 * dt * this.z * w, k = dt * w * w, det = 1 / (d + dt * k); this.x = (d * this.x + dt * this.v + dt * k * g) * det; this.v = (this.v + k * (g - this.x)) / d; if (!Number.isFinite(this.x)) { this.x = g; this.v = 0; } return this.x; } set(x) { this.x = x; this.v = 0; } }
export class Spring3 { constructor(f, z) { this.a = new Spring(f, z); this.b = new Spring(f, z); this.c = new Spring(f, z); this.x = new V(); } to(g, dt) { return this.x.set(this.a.to(g.x, dt), this.b.to(g.y, dt), this.c.to(g.z, dt)); } set(v) { this.a.set(v.x); this.b.set(v.y); this.c.set(v.z); this.x.copy(v); } }
export const damp = (a, b, l, dt) => a + (b - a) * (1 - exp(-l * dt)), lerp = (a, b, t) => a + (b - a) * t, clamp = (x, a = 0, b = 1) => x < a ? a : x > b ? b : x, smooth = (a, b, x) => { const t = clamp((x - a) / (b - a)); return t * t * (3 - 2 * t); }, wrap = (a) => { a = (a + PI) % (2 * PI); return a < 0 ? a + PI : a - PI; }, fract = (x) => x - floor(x);
