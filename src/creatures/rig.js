// Skeleton math on flat arrays. All rotations are deltas from the rest pose expressed in MODEL axes (x = left, y = up, z = forward), carried by the parent:
//   A[i] = A[parent] * D[i],  P[i] = P[parent] + A[parent] * (rest[i] - rest[parent] + T[i]),  skin[i] = [A[i] * S[i] | P[i] - A[i] * S[i] * rest[i]]
// so bone roll in the source file never matters and "pitch down" is always +x.
export const qset = (o, i, x, y, z, w) => { o[i] = x; o[i + 1] = y; o[i + 2] = z; o[i + 3] = w; };
/** q = Ry(yaw) Rx(pitch) Rz(roll). +pitch = nose down, +yaw = turn left, +roll = lean right */
export function qypr(o, i, y, x, z) {
  const cx = Math.cos(x * .5), sx = Math.sin(x * .5), cy = Math.cos(y * .5), sy = Math.sin(y * .5), cz = Math.cos(z * .5), sz = Math.sin(z * .5);
  o[i] = sx * cy * cz + cx * sy * sz; o[i + 1] = cx * sy * cz - sx * cy * sz; o[i + 2] = cx * cy * sz - sx * sy * cz; o[i + 3] = cx * cy * cz + sx * sy * sz;
}
export function qmul(o, i, a, j, b, k) {
  const ax = a[j], ay = a[j + 1], az = a[j + 2], aw = a[j + 3], bx = b[k], by = b[k + 1], bz = b[k + 2], bw = b[k + 3];
  o[i] = aw * bx + ax * bw + ay * bz - az * by; o[i + 1] = aw * by - ax * bz + ay * bw + az * bx; o[i + 2] = aw * bz + ax * by - ay * bx + az * bw; o[i + 3] = aw * bw - ax * bx - ay * by - az * bz;
}
/** o = a * conj(b) */
export function qmulc(o, i, a, j, b, k) {
  const ax = a[j], ay = a[j + 1], az = a[j + 2], aw = a[j + 3], bx = -b[k], by = -b[k + 1], bz = -b[k + 2], bw = b[k + 3];
  o[i] = aw * bx + ax * bw + ay * bz - az * by; o[i + 1] = aw * by - ax * bz + ay * bw + az * bx; o[i + 2] = aw * bz + ax * by - ay * bx + az * bw; o[i + 3] = aw * bw - ax * bx - ay * by - az * bz;
}
/** o = conj(a) * b */
export function qcmul(o, i, a, j, b, k) {
  const ax = -a[j], ay = -a[j + 1], az = -a[j + 2], aw = a[j + 3], bx = b[k], by = b[k + 1], bz = b[k + 2], bw = b[k + 3];
  o[i] = aw * bx + ax * bw + ay * bz - az * by; o[i + 1] = aw * by - ax * bz + ay * bw + az * bx; o[i + 2] = aw * bz + ax * by - ay * bx + az * bw; o[i + 3] = aw * bw - ax * bx - ay * by - az * bz;
}
/** v (o at i) = q * (x,y,z) */
export function qrot(o, i, q, j, x, y, z) {
  const qx = q[j], qy = q[j + 1], qz = q[j + 2], qw = q[j + 3], tx = 2 * (qy * z - qz * y), ty = 2 * (qz * x - qx * z), tz = 2 * (qx * y - qy * x);
  o[i] = x + qw * tx + qy * tz - qz * ty; o[i + 1] = y + qw * ty + qz * tx - qx * tz; o[i + 2] = z + qw * tz + qx * ty - qy * tx;
}
/** quaternion of the frame whose first column is unit d and whose second column is n made perpendicular to d */
export function qframe(o, i, dx, dy, dz, nx, ny, nz) {
  const k = nx * dx + ny * dy + nz * dz; nx -= k * dx; ny -= k * dy; nz -= k * dz; const l = 1 / (Math.sqrt(nx * nx + ny * ny + nz * nz) || 1); nx *= l; ny *= l; nz *= l;
  const cx = dy * nz - dz * ny, cy = dz * nx - dx * nz, cz = dx * ny - dy * nx, tr = dx + ny + cz; let s;
  if (tr > 0) { s = .5 / Math.sqrt(tr + 1); o[i + 3] = .25 / s; o[i] = (nz - cy) * s; o[i + 1] = (cx - dz) * s; o[i + 2] = (dy - nx) * s; }
  else if (dx > ny && dx > cz) { s = 2 * Math.sqrt(1 + dx - ny - cz); o[i + 3] = (nz - cy) / s; o[i] = .25 * s; o[i + 1] = (nx + dy) / s; o[i + 2] = (cx + dz) / s; }
  else if (ny > cz) { s = 2 * Math.sqrt(1 + ny - dx - cz); o[i + 3] = (cx - dz) / s; o[i] = (nx + dy) / s; o[i + 1] = .25 * s; o[i + 2] = (cy + nz) / s; }
  else { s = 2 * Math.sqrt(1 + cz - dx - ny); o[i + 3] = (dy - nx) / s; o[i] = (cx + dz) / s; o[i + 1] = (cy + nz) / s; o[i + 2] = .25 * s; }
}
/** nlerp o = mix(a, b, t) with shortest path */
export function qlerp(o, i, a, j, b, k, t) { const d = a[j] * b[k] + a[j + 1] * b[k + 1] + a[j + 2] * b[k + 2] + a[j + 3] * b[k + 3], s = d < 0 ? -t : t, r = 1 - t; const x = a[j] * r + b[k] * s, y = a[j + 1] * r + b[k + 1] * s, z = a[j + 2] * r + b[k + 2] * s, w = a[j + 3] * r + b[k + 3] * s, l = 1 / Math.sqrt(x * x + y * y + z * z + w * w); o[i] = x * l; o[i + 1] = y * l; o[i + 2] = z * l; o[i + 3] = w * l; }

const num = (s) => +(s.match(/(\d+)/)?.[1] || 0);
/** Immutable per-species skeleton description. */
export class Rig {
  constructor(names, parents, rest, spec, tips = {}) {
    const n = this.n = names.length; this.names = names; this.par = Int16Array.from(parents); this.rest = Float64Array.from(rest); this.spec = spec; this.idx = {}; names.forEach((s, i) => { this.idx[s] = i; });
    for (let i = 0; i < n; i++) if (this.par[i] >= i) throw new Error('rig: bones must be parent-first: ' + names[i]);
    const seq = (p) => names.map((s, i) => [s, i]).filter(([s]) => new RegExp(`^${p}\\d+$`).test(s)).sort((a, b) => num(a[0]) - num(b[0])).map((a) => a[1]);
    this.spine = seq('spine'); this.neck = seq('neck'); this.tail = seq('tail'); this.tongue = seq('tongue'); const g = (s) => this.idx[s] ?? -1; this.g = g;
    this.root = g('root'); this.pelvis = g('pelvis'); this.head = g('head'); this.jaw = g('jaw'); this.breath = g('breath'); this.throat = g('throat'); this.eye = [g('eye_L'), g('eye_R')]; this.lid = [g('lid_L'), g('lid_R')];
    this.chest = this.spine.length ? this.spine[this.spine.length - 1] : this.pelvis; this.tips = tips;
    const R = (i, k) => this.rest[i * 3 + k], P = (i) => [R(i, 0), R(i, 1), R(i, 2)];
    // --- chain lengths and derived sizes
    this.mouth = tips.mouth || spec.mouth || P(this.head); this.neckLen = Math.hypot(R(this.head, 1) - R(this.chest, 1), R(this.head, 2) - R(this.chest, 2)) || .1; this.headLen = Math.hypot(this.mouth[1] - R(this.head, 1), this.mouth[2] - R(this.head, 2)) || .1; this.tailTip = tips.tail || (this.tail.length ? P(this.tail[this.tail.length - 1]) : P(this.pelvis));
    // --- legs
    this.legs = []; const mk = (name, side, fore, b, tip) => {
      if (b[0] < 0 || b[1] < 0 || b[2] < 0) return; const wing = b[3] < 0; const H = P(b[0]), K = P(b[1]), A = P(b[2]), M = wing ? A.slice() : P(b[3]), T = tip || [M[0], Math.min(M[1], .02), M[2] + Math.max(.12 * spec.hipHeight, M[1])];
      const L0 = Math.hypot(K[0] - H[0], K[1] - H[1], K[2] - H[2]), L1 = Math.hypot(A[0] - K[0], A[1] - K[1], A[2] - K[2]), L2 = Math.hypot(M[0] - A[0], M[1] - A[1], M[2] - A[2]);
      const l = { name, side, fore, b, wing, H, K, A, M, T, L0, L1, L2, q0: new Float64Array(16), parent: this.par[b[0]] };
      // rest swivel of the knee around the hip-ankle axis: 0 = straight forward, pi = straight back, sprawlers in between
      let ax = A[0] - H[0], ay = A[1] - H[1], az = A[2] - H[2]; const d = Math.hypot(ax, ay, az); ax /= d; ay /= d; az /= d; let hx = 1 - ax * ax, hy = -ax * ay, hz = -ax * az; const hl = Math.hypot(hx, hy, hz); hx /= hl; hy /= hl; hz /= hl; const fx = ay * hz - az * hy, fy = az * hx - ax * hz, fz = ax * hy - ay * hx;
      const kx = K[0] - H[0], ky = K[1] - H[1], kz = K[2] - H[2], ks = kx * ax + ky * ay + kz * az, px = kx - ks * ax, py = ky - ks * ay, pz = kz - ks * az, pl = Math.hypot(px, py, pz); l.psi = pl < .03 * L0 ? (fore ? Math.PI : 0) : Math.atan2(px * hx + py * hy + pz * hz, px * fx + py * fy + pz * fz); l.fwd = Math.abs(l.psi) < Math.PI / 2 ? 1 : -1;
      const cs = Math.cos(l.psi), sn = Math.sin(l.psi), k0 = [cs * fx + sn * hx, cs * fy + sn * hy, cs * fz + sn * hz], nx = ay * k0[2] - az * k0[1], ny = az * k0[0] - ax * k0[2], nz = ax * k0[1] - ay * k0[0]; // plane normal
      l.n = [nx, ny, nz]; qframe(l.q0, 0, (K[0] - H[0]) / L0, (K[1] - H[1]) / L0, (K[2] - H[2]) / L0, nx, ny, nz); qframe(l.q0, 4, (A[0] - K[0]) / L1, (A[1] - K[1]) / L1, (A[2] - K[2]) / L1, nx, ny, nz);
      if (L2 > 1e-4) qframe(l.q0, 8, (M[0] - A[0]) / L2, (M[1] - A[1]) / L2, (M[2] - A[2]) / L2, 1, 0, 0);
      l.mx = L2 > 1e-4 ? (M[0] - A[0]) / L2 : 0; l.ms = Math.sqrt(1 - l.mx * l.mx); l.alpha0 = L2 > 1e-4 ? Math.atan2(M[2] - A[2], A[1] - M[1]) : 0; l.legAng0 = Math.atan2(M[2] - H[2], H[1] - M[1]); l.hM = M[1]; l.toe = [T[0] - M[0], T[1] - M[1], T[2] - M[2]]; l.reach = L0 + L1; l.standLen = Math.hypot(M[1] - H[1], M[2] - H[2], M[0] - H[0]); this.legs.push(l);
    };
    const side = [['L', 1], ['R', -1]]; for (const [s, k] of side) mk('hind_' + s, k, false, [g('thigh_' + s), g('shin_' + s), g('foot_' + s), g('toe_' + s)], tips['toe_' + s]);
    if (spec.flyer) for (const [s, k] of side) mk('fore_' + s, k, true, [g('wing1_' + s), g('wing2_' + s), g('wing3_' + s), -1], null); else if (!spec.biped) for (const [s, k] of side) mk('fore_' + s, k, true, [g('upperarm_' + s), g('forearm_' + s), g('hand_' + s), g('finger_' + s)], tips['finger_' + s]);
    this.arms = spec.biped ? side.map(([s, k]) => ({ side: k, b: [g('upperarm_' + s), g('forearm_' + s), g('hand_' + s), g('finger_' + s)] })).filter((a) => a.b[0] >= 0) : [];
    this.wings = spec.flyer ? side.map(([s, k]) => ({ side: k, b: [1, 2, 3, 4].map((j) => g(`wing${j}_${s}`)), tip: tips['wing_' + s] })) : [];
    // --- evaluation groups
    const inLeg = new Uint8Array(n); for (const l of this.legs) for (const b of l.b) if (b >= 0) inLeg[b] = 1; const tail = new Set(this.tail), torso = new Set([this.root, this.pelvis, ...this.spine]);
    this.gTorso = []; this.gTail = []; this.gRest = []; for (let i = 0; i < n; i++) { if (inLeg[i]) continue; if (torso.has(i)) this.gTorso.push(i); else if (tail.has(i)) this.gTail.push(i); else this.gRest.push(i); }
    this.hipZ = this.legs.length ? this.legs[0].H[2] : 0; const f = this.legs.find((l) => l.fore); this.shZ = f ? f.H[2] : 0; this.eyeDir = spec.eyeDir || (spec.predator ? [.82, .06, .57] : [.97, .05, .22]);
    let r = 0; const c = [0, spec.hipHeight * .5, 0]; let z0 = this.tailTip[2], z1 = this.mouth[2]; for (let i = 0; i < n; i++) { z0 = Math.min(z0, R(i, 2)); z1 = Math.max(z1, R(i, 2)); } c[2] = (z0 + z1) / 2; const top = Math.max(spec.hipHeight, this.mouth[1], R(this.head, 1)); r = Math.hypot((z1 - z0) / 2, top * .6) * 1.12; this.bound = { c, r };
  }
}
/** Mutable evaluated pose. */
export class Pose {
  constructor(rig) { const n = rig.n; this.rig = rig; this.D = new Float64Array(n * 4); this.A = new Float64Array(n * 4); this.P = new Float64Array(rig.rest); this.T = new Float64Array(n * 3); this.S = new Float64Array(n * 3).fill(1); this.sc = new Uint8Array(n); for (let i = 0; i < n; i++) this.D[i * 4 + 3] = this.A[i * 4 + 3] = 1; }
  fkPos(i) { const p = this.rig.par[i], r = this.rig.rest, T = this.T, P = this.P, a = i * 3; if (p < 0) { P[a] = r[a] + T[a]; P[a + 1] = r[a + 1] + T[a + 1]; P[a + 2] = r[a + 2] + T[a + 2]; return; } const b = p * 3; qrot(P, a, this.A, p * 4, r[a] - r[b] + T[a], r[a + 1] - r[b + 1] + T[a + 1], r[a + 2] - r[b + 2] + T[a + 2]); P[a] += P[b]; P[a + 1] += P[b + 1]; P[a + 2] += P[b + 2]; }
  fk(i) { const p = this.rig.par[i]; this.fkPos(i); if (p < 0) { for (let k = 0; k < 4; k++) this.A[i * 4 + k] = this.D[i * 4 + k]; } else qmul(this.A, i * 4, this.A, p * 4, this.D, i * 4); }
  fkList(L) { for (let k = 0; k < L.length; k++) this.fk(L[k]); }
  /** root-space position of a rest-space point rigidly attached to bone i */
  at(o, j, i, x, y, z) { const r = this.rig.rest, a = i * 3; qrot(o, j, this.A, i * 4, x - r[a], y - r[a + 1], z - r[a + 2]); o[j] += this.P[a]; o[j + 1] += this.P[a + 1]; o[j + 2] += this.P[a + 2]; }
  /** write 3x4 skin matrices (3 texels per bone) */
  write(out, off) {
    const { A, P, S, sc } = this, r = this.rig.rest, n = this.rig.n; for (let i = 0, o = off; i < n; i++, o += 12) {
      const q = i * 4, t = i * 3, x = A[q], y = A[q + 1], z = A[q + 2], w = A[q + 3], x2 = x + x, y2 = y + y, z2 = z + z, xx = x * x2, xy = x * y2, xz = x * z2, yy = y * y2, yz = y * z2, zz = z * z2, wx = w * x2, wy = w * y2, wz = w * z2;
      let a = 1 - yy - zz, b = xy - wz, c = xz + wy, d = xy + wz, e = 1 - xx - zz, f = yz - wx, g = xz - wy, h = yz + wx, k = 1 - xx - yy; if (sc[i]) { const u = S[t], v = S[t + 1], s = S[t + 2]; a *= u; d *= u; g *= u; b *= v; e *= v; h *= v; c *= s; f *= s; k *= s; }
      const X = r[t], Y = r[t + 1], Z = r[t + 2]; out[o] = a; out[o + 1] = b; out[o + 2] = c; out[o + 3] = P[t] - a * X - b * Y - c * Z; out[o + 4] = d; out[o + 5] = e; out[o + 6] = f; out[o + 7] = P[t + 1] - d * X - e * Y - f * Z; out[o + 8] = g; out[o + 9] = h; out[o + 10] = k; out[o + 11] = P[t + 2] - g * X - h * Y - k * Z;
    }
  }
}
