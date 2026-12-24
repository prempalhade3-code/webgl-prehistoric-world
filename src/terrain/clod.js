// CDLOD quadtree over the mirrored height field. One 16x16 grid patch is instanced for every visible quarter-node: one draw for the camera, one per shadow cascade.
// LOD distance is measured in the ground plane plus the camera's height above ground, so neighbours always agree and morphing is crack-free (see tVert in material.js).
import * as THREE from 'three';
export const GRID = 16, LEVELS = 10, ORG = -4095;   // vertices of 2 m+ cells sit exactly on height texels (texel k is at ORG + 2k)
const MAXP = 2600;
export function patchGeometry() {
  const n = GRID, p = [], ix = [], g = new THREE.InstancedBufferGeometry(); for (let j = 0; j <= n; j++) for (let i = 0; i <= n; i++) p.push(i, 0, j);
  for (let j = 0; j < n; j++) for (let i = 0; i < n; i++) { const a = j * (n + 1) + i; ix.push(a, a + n + 1, a + 1, a + 1, a + n + 1, a + n + 2); }
  g.setAttribute('position', new THREE.Float32BufferAttribute(p, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(p.map((_, i) => i % 3 === 1 ? 1 : 0), 3)); g.setIndex(ix);
  const a = new THREE.InstancedBufferAttribute(new Float32Array(MAXP * 4), 4); a.setUsage(THREE.DynamicDrawUsage); g.setAttribute('aPatch', a); g.instanceCount = 0; g.userData.a = a; return g;
}
export class Selector {
  constructor(world) { // min/max height pyramid: level 0 nodes are 16 m (8x8 texels), one texel of padding all round
    const H = world.H, N = 4096, n = 512, lo = new Float32Array(n * n), hi = new Float32Array(n * n), s = world.hs, o = world.ho;
    for (let j = 0; j < n; j++) for (let i = 0; i < n; i++) { let a = 65535, b = 0; const i0 = Math.max(0, i * 8 - 1), i1 = Math.min(N - 1, i * 8 + 8), j0 = Math.max(0, j * 8 - 1), j1 = Math.min(N - 1, j * 8 + 8); for (let y = j0; y <= j1; y++) for (let x = i0 + y * N, e = i1 + y * N; x <= e; x++) { const h = H[x]; if (h < a) a = h; if (h > b) b = h; } lo[j * n + i] = a * s + o - 1; hi[j * n + i] = b * s + o + 1; }
    this.lo = [lo]; this.hi = [hi]; for (let l = 1; l < LEVELS; l++) { const m = n >> l, pl = this.lo[l - 1], ph = this.hi[l - 1], q = m * 2, a = new Float32Array(m * m), b = new Float32Array(m * m); for (let j = 0; j < m; j++) for (let i = 0; i < m; i++) { const k = j * 2 * q + i * 2; a[j * m + i] = Math.min(pl[k], pl[k + 1], pl[k + q], pl[k + q + 1]); b[j * m + i] = Math.max(ph[k], ph[k + 1], ph[k + q], ph[k + q + 1]); } this.lo.push(a); this.hi.push(b); }
    this.pl = new Float32Array(24); this.np = 0; this.K = 3.2; this.holes = null; this.frustum = new THREE.Frustum(); this.m = new THREE.Matrix4();
  }
  /** cx,cz,agl: LOD centre. planes are loaded by frustumOf / slabOf first */
  begin(cx, cz, agl, bx, bz, out, outHole) { this.cx = cx; this.cz = cz; this.agl2 = agl * agl; this.bx = bx; this.bz = bz; this.d = out.array; this.n = 0; this.dh = outHole ? outHole.array : null; this.nh = 0; }
  frustumOf(camera) { this.m.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse); this.frustum.setFromProjectionMatrix(this.m, camera.coordinateSystem, camera.reversedDepth); this._planes(this.frustum); }
  _planes(f) { let k = 0; for (const p of f.planes) { this.pl[k++] = p.normal.x; this.pl[k++] = p.normal.y; this.pl[k++] = p.normal.z; this.pl[k++] = p.constant; } this.np = 6; }
  /** shadow volume of an ortho light camera, grown by `grow` metres because the cascade is re-placed after selection */
  slabOf(cam, grow) {
    const e = cam.matrixWorld.elements, P = this.pl, r = cam.right + grow, px = e[12], py = e[13], pz = e[14]; let k = 0;
    for (let a = 0; a < 2; a++) { const x = e[a * 4], y = e[a * 4 + 1], z = e[a * 4 + 2], c = x * px + y * py + z * pz; P[k++] = x; P[k++] = y; P[k++] = z; P[k++] = r - c; P[k++] = -x; P[k++] = -y; P[k++] = -z; P[k++] = r + c; }
    const x = e[8], y = e[9], z = e[10], c = x * px + y * py + z * pz; P[k++] = -x; P[k++] = -y; P[k++] = -z; P[k++] = c + grow; P[k++] = x; P[k++] = y; P[k++] = z; P[k++] = cam.far + grow - c; this.np = 6;
  }
  _bounds(l, i, j) { const m = 512 >> l; i = ((i % (2 * m)) + 2 * m) % (2 * m); if (i >= m) i = 2 * m - 1 - i; j = ((j % (2 * m)) + 2 * m) % (2 * m); if (j >= m) j = 2 * m - 1 - j; const k = j * m + i; this.y0 = this.lo[l][k]; this.y1 = this.hi[l][k]; }
  /** 0 = outside, 1 = crosses, 2 = inside */
  _test(x0, y0, z0, x1, y1, z1) { const P = this.pl; let r = 2; for (let k = 0, e = this.np * 4; k < e; k += 4) { const a = P[k], b = P[k + 1], c = P[k + 2], d = P[k + 3]; if (a * (a > 0 ? x1 : x0) + b * (b > 0 ? y1 : y0) + c * (c > 0 ? z1 : z0) + d < 0) return 0; if (a * (a > 0 ? x0 : x1) + b * (b > 0 ? y0 : y1) + c * (c > 0 ? z0 : z1) + d < 0) r = 1; } return r; }
  _d2(x, z, s) { const dx = Math.max(x - this.cx, 0, this.cx - x - s), dz = Math.max(z - this.cz, 0, this.cz - z - s); return dx * dx + dz * dz + this.agl2; }
  _emit(l, x, z) {
    const c = .5 * (1 << l), s = c * GRID; let D = this.d, k = this.n;
    if (this.dh && this.holes) for (const h of this.holes) if (h.x + h.r > x && h.x - h.r < x + s && h.z + h.r > z && h.z - h.r < z + s) { if (this.nh >= MAXP) return; const q = this.nh++ * 4; this.dh[q] = x - this.bx; this.dh[q + 1] = z - this.bz; this.dh[q + 2] = c; this.dh[q + 3] = l; return; }
    if (k >= MAXP) return; this.n++; k *= 4; D[k] = x - this.bx; D[k + 1] = z - this.bz; D[k + 2] = c; D[k + 3] = l;
  }
  /** visit node (l,i,j). quarter-nodes outside the finer range are emitted at this level */
  visit(l, i, j, inside) {
    const s = 16 * (1 << l), x = ORG + i * s, z = ORG + j * s; this._bounds(l, i, j); if (inside < 2) { inside = this._test(x, this.y0, z, x + s, this.y1, z + s); if (!inside) return; }
    const h = s / 2, r = l ? this.K * h : 0, r2 = r * r, fine = l > 0 && this._d2(x, z, s) < r2, f = (this.cx > x + h ? 1 : 0) | (this.cz > z + h ? 2 : 0);   // nearest child first: front-to-back
    for (let q = 0; q < 4; q++) { const c = q ^ f, a = c & 1, b = c >> 1, X = x + a * h, Z = z + b * h; if (fine && this._d2(X, Z, h) < r2) { this.visit(l - 1, i * 2 + a, j * 2 + b, inside); continue; } if (inside < 2 && l > 0) { this._bounds(l - 1, i * 2 + a, j * 2 + b); if (!this._test(X, this.y0, Z, X + h, this.y1, Z + h)) continue; } this._emit(l, X, Z); }
  }
  run(reach) { const L = LEVELS - 1, S = 16 << L, i0 = Math.floor((this.cx - reach - ORG) / S), i1 = Math.floor((this.cx + reach - ORG) / S), j0 = Math.floor((this.cz - reach - ORG) / S), j1 = Math.floor((this.cz + reach - ORG) / S); for (let j = j0; j <= j1; j++) for (let i = i0; i <= i1; i++) this.visit(L, i, j, 1); return this.n; }
}
