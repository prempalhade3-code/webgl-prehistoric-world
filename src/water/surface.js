// Geometry: (1) lakes + ocean as one instanced, camera-centred quadtree of 16x16 patches that only exists where there is water; (2) rivers as spline ribbons with a distance-based index.
import * as THREE from 'three';
import { clamp, smooth } from '../core/util.js';
const HALF = 4096, B = 1024; const mir = (i, n) => { i = ((i % (2 * n)) + 2 * n) % (2 * n); return i >= n ? 2 * n - 1 - i : i; };
const _box = new THREE.Box3(), _fr = new THREE.Frustum(), _m = new THREE.Matrix4();

/** the baked water-body fields, on the CPU */
export class Bodies {
  async load(world) {
    const g = async (n) => { const gz = !n.endsWith('json'), r = await fetch('assets/water/' + n + (gz ? '.gz' : '')); if (!r.ok) throw new Error('missing assets/water/' + n + ' (run tools/water_bake.py)'); return gz ? new Response(r.body.pipeThrough(new DecompressionStream('gzip'))).arrayBuffer() : r.json(); }; const [f, l, t, m, c, meta] = await Promise.all(['fields.bin', 'level.bin', 'type.bin', 'maps.bin', 'caustics.bin', 'water.json'].map(g));
    if (meta.heightMax !== world.meta.heightMax || meta.rivers !== world.rivers.reduce((a, r) => a + r.length, 0)) console.warn('[water] assets/water is older than assets/world: rerun tools/water_bake.py');
    const F = new Uint16Array(f); this.l = new Uint16Array(l); this.t = new Uint8Array(t); this.ws = world.ws; this.wo = world.wo;
    const tx = (T, d, w, h, fmt, type, int, filt, wrap, n) => { const x = n ? new T(d, w, h, n) : new T(d, w, h, fmt, type); x.format = fmt; x.type = type; if (int) x.internalFormat = int; x.magFilter = filt === THREE.NearestFilter ? filt : THREE.LinearFilter; x.minFilter = filt; x.wrapS = x.wrapT = wrap; x.generateMipmaps = filt === THREE.LinearMipmapLinearFilter; x.unpackAlignment = 1; x.needsUpdate = true; return x; };
    this.fieldsTex = tx(THREE.DataTexture, F, B, B, THREE.RGBAFormat, THREE.HalfFloatType, null, THREE.LinearFilter, THREE.MirroredRepeatWrapping); this.levelTex = tx(THREE.DataTexture, this.l, B, B, THREE.RedIntegerFormat, THREE.UnsignedShortType, 'R16UI', THREE.NearestFilter, THREE.ClampToEdgeWrapping); this.typeTex = tx(THREE.DataTexture, this.t, B, B, THREE.RGBAFormat, THREE.UnsignedByteType, null, THREE.LinearFilter, THREE.MirroredRepeatWrapping);
    this.maps = tx(THREE.DataArrayTexture, new Uint8Array(m), 512, 512, THREE.RGBAFormat, THREE.UnsignedByteType, null, THREE.LinearMipmapLinearFilter, THREE.RepeatWrapping, 4); this.maps.anisotropy = 4; this.caustic = tx(THREE.DataArrayTexture, new Uint8Array(c), 256, 256, THREE.RGBAFormat, THREE.UnsignedByteType, null, THREE.LinearMipmapLinearFilter, THREE.RepeatWrapping, 8);
    // the CPU keeps level, type and a 16-bit shore distance; everything else lives on the GPU only (see release())
    const S = this.sat = new Int32Array((B + 1) * (B + 1)), h = THREE.DataUtils.fromHalfFloat, lut = new Float32Array(65536); for (let i = 0; i < 65536; i++) lut[i] = h(i); this.sd = new Int16Array(B * B);
    for (let j = 0; j < B; j++) { let r = 0; for (let i = 0; i < B; i++) { const k = (j * B + i) * 4; this.sd[j * B + i] = lut[F[k]] * 16; if (lut[F[k + 3]] > .02) r++; S[(j + 1) * (B + 1) + i + 1] = S[j * (B + 1) + i + 1] + r; } }
  }
  /** upload now, then drop the CPU copies the GPU no longer needs */
  release(renderer) { for (const t of [this.fieldsTex, this.levelTex, this.typeTex, this.maps, this.caustic]) renderer.initTexture(t); for (const t of [this.fieldsTex, this.maps, this.caustic]) t.source.data = { data: null, width: t.image.width, height: t.image.height, depth: t.image.depth }; }
  level(x, z) { return (this.l[mir(Math.floor((z + HALF) / 8), B) * B + mir(Math.floor((x + HALF) / 8), B)] - 1) * this.ws + this.wo; }
  /** bilinear: out = {sd (m to shore, + in water), cov 0..1, tannin, silt, algae, ex} */
  at(x, z, o) { const u = (x + HALF) / 8 - .5, v = (z + HALF) / 8 - .5, i = Math.floor(u), j = Math.floor(v), t = u - i, s = v - j, T = this.t; o.sd = o.tannin = o.silt = o.algae = o.ex = 0; for (let q = 0; q < 4; q++) { const k0 = mir(j + (q >> 1), B) * B + mir(i + (q & 1), B), k = k0 * 4, w = ((q & 1) ? t : 1 - t) * ((q >> 1) ? s : 1 - s), y = w / 255; o.sd += this.sd[k0] / 16 * w; o.tannin += T[k] * y; o.silt += T[k + 1] * y; o.algae += T[k + 2] * y; o.ex += T[k + 3] * y; } o.cov = smooth(-13, -6, o.sd); return o; }
  /** any sheet water inside the square? squares are aligned to the map, so mirroring keeps them whole */
  any(x, z, s) { let i0 = Math.floor((x + HALF) / 8 + .01), j0 = Math.floor((z + HALF) / 8 + .01), n = Math.max(1, Math.round(s / 8)); i0 = Math.min(mir(i0, B), mir(i0 + n - 1, B)); j0 = Math.min(mir(j0, B), mir(j0 + n - 1, B)); const S = this.sat, W = B + 1, i1 = Math.min(B, i0 + n), j1 = Math.min(B, j0 + n); return S[j1 * W + i1] - S[j0 * W + i1] - S[j1 * W + i0] + S[j0 * W + i0] > 0; }
}

export class Sheet {
  constructor(bodies, material, detail) {
    this.b = bodies; const n = 16, p = [], ix = []; for (let j = 0; j <= n; j++) for (let i = 0; i <= n; i++) p.push(i / n, 0, j / n); for (let j = 0; j < n; j++) for (let i = 0; i < n; i++) { const a = j * (n + 1) + i, c = a + n + 1; if ((i + j) & 1) ix.push(a, c, a + 1, a + 1, c, c + 1); else ix.push(a, c, c + 1, a, c + 1, a + 1); }
    const g = this.g = new THREE.InstancedBufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(p, 3)); g.setIndex(ix); this.max = 900; this.a = new THREE.InstancedBufferAttribute(new Float32Array(this.max * 4), 4); this.a.setUsage(THREE.DynamicDrawUsage); g.setAttribute('iNode', this.a); g.instanceCount = 0; this.mesh = new THREE.Mesh(g, material); this.mesh.frustumCulled = false; this.mesh.layers.set(1); this.mesh.receiveShadow = true; this.mesh.renderOrder = 0; this.R0 = 40 * detail; this.count = 0;
  }
  update(cam) {
    _fr.setFromProjectionMatrix(_m.multiplyMatrices(cam.projectionMatrix, cam.matrixWorldInverse), THREE.WebGLCoordinateSystem, false); const c = cam.position; this.count = 0; this.near = 1e9; const A = this.a.array, R0 = this.R0, b = this.b;
    // frustum from the camera directly (projection may be reversed-z): use side planes only
    const rec = (x, z, s, l) => {
      const dx = Math.max(x - c.x, 0, c.x - x - s), dz = Math.max(z - c.z, 0, c.z - z - s); if (dx * dx + dz * dz > 15500 * 15500) return; if (!b.any(x, z, s)) return; const lv = b.level(x + s / 2, z + s / 2), lo = s > 32 ? -4 : lv - 4, hi = s > 32 ? 450 : lv + 4;
      _box.min.set(x - 3, lo, z - 3); _box.max.set(x + s + 3, hi, z + s + 3); for (let i = 0; i < 4; i++) { const p = _fr.planes[i], X = p.normal.x > 0 ? _box.max.x : _box.min.x, Y = p.normal.y > 0 ? _box.max.y : _box.min.y, Z = p.normal.z > 0 ? _box.max.z : _box.min.z; if (p.normal.x * X + p.normal.y * Y + p.normal.z * Z + p.constant < 0) return; }
      const dy = s > 32 ? Math.max(lo - c.y, 0, c.y - hi) : c.y - lv, d = Math.sqrt(dx * dx + dz * dz + dy * dy);
      if (l > 0 && d < R0 * 2 ** (l - 1)) { const h = s / 2; rec(x, z, h, l - 1); rec(x + h, z, h, l - 1); rec(x, z + h, h, l - 1); rec(x + h, z + h, h, l - 1); return; }
      if (d < this.near) this.near = d; if (this.count < this.max) { const k = this.count++ * 4; A[k] = x; A[k + 1] = z; A[k + 2] = s; A[k + 3] = R0 * 2 ** l; }
    };
    const i0 = Math.floor((c.x + HALF) / 8192), j0 = Math.floor((c.z + HALF) / 8192); for (let j = -2; j <= 2; j++) for (let i = -2; i <= 2; i++) rec((i0 + i) * 8192 - HALF, (j0 + j) * 8192 - HALF, 8192, 10);
    this.g.instanceCount = this.count; this.mesh.visible = this.count > 0; this.a.clearUpdateRanges(); this.a.addUpdateRange(0, this.count * 4); this.a.needsUpdate = true;
  }
}

const SUB = 4, CROSS = 9, U_ = [-1, -.78, -.52, -.26, 0, .26, .52, .78, 1];
export class Rivers {
  constructor(world, bodies, material) {
    const f = {}, heightAt = (x, z) => world.heightAt(x, z); let nv = 0; this.seg = []; this.hash = new Map(); this.strips = []; const src = world.rivers, falls = world.waterfalls;
    // 1. cross-sections: refined centreline, levels tied into lakes
    for (let r = src.length - 1; r >= 0; r--) {           // tributaries first: the receiving river is painted over them
      const R = this._join(src, r), n = R.length, lv = new Float64Array(n), fd = new Float64Array(n), cut = new Uint8Array(n); for (let i = 0; i < n; i++) { const p = R[i]; bodies.at(p[0], p[1], f); const L = bodies.level(p[0], p[1]); let l = p[2]; if (f.cov > .5 && Math.abs(L - l) < 3.5) { l = Math.max(l, L + .035); fd[i] = smooth(2, 26, f.sd); } lv[i] = l; }
      for (let i = 1; i < n; i++) if (lv[i - 1] - lv[i] > 9 && falls.some((w) => Math.hypot(w.x - R[i - 1][0], w.z - R[i - 1][1]) < 14)) cut[i] = 1;
      for (let i = 1; i < n; i++) if (!cut[i] && fd[i] < .02) lv[i] = Math.max(lv[i], Math.min(lv[i - 1], R[i][2] + Math.max(0, lv[i - 1] - R[i - 1][2] - .4)));   // below an outlet the lake level fades into the river's own
      let a = 0; for (let i = 1; i <= n; i++) if (i === n || cut[i]) { if (i - a > 1) this._strip(R, lv, fd, a, i - 1, cut[a], i < n, heightAt, i === n ? src[r].length - 1 - a : 1e9); a = i; }
    }
    for (const s of this.strips) nv += s.rows * CROSS;
    const P = new Float32Array(nv * 3), S = new Float32Array(nv * 4), T = new Float32Array(nv * 4), W = new Float32Array(nv * 3); let v = 0; this.chunks = [];
    for (const s of this.strips) { s.v0 = v; for (let i = 0; i < s.rows; i++) { const q = s.d, k = i * 12, x = q[k], z = q[k + 1], y = q[k + 2], hw = q[k + 3], tx = q[k + 4], tz = q[k + 5], he = hw + 2.6; for (let j = 0; j < CROSS; j++) { const c = U_[j] * he, px = x - tz * c, pz = z + tx * c; let py = y; if (j === 0 || j === CROSS - 1) py = Math.min(y, heightAt(px, pz) - .15); else if (j === 1 || j === CROSS - 2) { const h = heightAt(px, pz); if (h < y - .5) py = Math.max(y - .12, h); } P[v * 3] = px; P[v * 3 + 1] = Math.max(py, y - 3); P[v * 3 + 2] = pz; S[v * 4] = q[k + 6]; S[v * 4 + 1] = c; S[v * 4 + 2] = q[k + 7]; S[v * 4 + 3] = q[k + 8]; T[v * 4] = tx; T[v * 4 + 1] = tz; T[v * 4 + 2] = q[k + 9]; T[v * 4 + 3] = q[k + 10]; W[v * 3] = hw; W[v * 3 + 1] = Math.abs(U_[j]); W[v * 3 + 2] = s.startsAtFall ? Math.max(0, 1 - q[k + 6] / 46) : 0; v++; } }
      for (let i = 0; i < s.rows - 1; i += 32) { const e = Math.min(s.rows - 1, i + 32), k = ((i + e) >> 1) * 12; this.chunks.push([s, i, e, s.d[k], s.d[k + 2], s.d[k + 1]]); } }
    const g = this.g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(P, 3)); g.setAttribute('aS', new THREE.BufferAttribute(S, 4)); g.setAttribute('aT', new THREE.BufferAttribute(T, 4)); g.setAttribute('aW', new THREE.BufferAttribute(W, 3));
    this.ix = new THREE.BufferAttribute(new Uint32Array(150000), 1); this.ix.setUsage(THREE.DynamicDrawUsage); g.setIndex(this.ix); this.mesh = new THREE.Mesh(g, material); this.mesh.frustumCulled = false; this.mesh.layers.set(1); this.mesh.receiveShadow = true; this.mesh.renderOrder = 1; this.last = new THREE.Vector3(1e9, 0, 0); for (const s of this.strips) delete s.d; this.verts = nv;
  }
  /** the bake smooths each path on its own, so a tributary can stop short of the river it joins: carry it on to that centreline */
  _join(src, r) { const R = src[r], e = R[R.length - 1]; if (e[5] > .5 || e[2] < .4) return R; let b = null, bd = 48; for (let q = 0; q < src.length; q++) if (q !== r) for (const p of src[q]) { const d = Math.hypot(p[0] - e[0], p[1] - e[1]); if (d < bd && Math.abs(p[2] - e[2]) < 4) { bd = d; b = p; } } if (!b || bd < 1) return R; const m = Math.max(1, Math.round(bd / 8)), o = R.slice(); for (let i = 1; i <= m; i++) { const t = i / m; o.push([e[0] + (b[0] - e[0]) * t, e[1] + (b[1] - e[1]) * t, e[2] + (Math.min(b[2], e[2]) - e[2]) * t - .03, e[3], e[4], 0]); } return o; }
  _strip(R, lv, fd, a, b, startsAtFall, endsAtFall, heightAt, joinAt) {
    const rows = (b - a) * SUB + 1, d = new Float64Array(rows * 12), G = (i, k) => R[clamp(i, a, b)][k], cr = (p0, p1, p2, p3, t) => .5 * (2 * p1 + (p2 - p0) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (3 * p1 - p0 - 3 * p2 + p3) * t * t * t); let s = 0, tau = 0;
    for (let q = 0; q < rows; q++) { const i = Math.min(a + ((q / SUB) | 0), b - 1), t = q / SUB - (i - a), k = q * 12; d[k] = cr(G(i - 1, 0), G(i, 0), G(i + 1, 0), G(i + 2, 0), t); d[k + 1] = cr(G(i - 1, 1), G(i, 1), G(i + 1, 1), G(i + 2, 1), t); const l0 = lv[clamp(i - 1, a, b)], l1 = lv[i], l2 = lv[i + 1], l3 = lv[clamp(i + 2, a, b)]; d[k + 2] = clamp(cr(l0, l1, l2, l3, t), Math.min(l1, l2), Math.max(l1, l2)); d[k + 3] = (R[i][3] + (R[i + 1][3] - R[i][3]) * t) * .5; d[k + 10] = fd[i] + (fd[i + 1] - fd[i]) * t; }
    if (joinAt < 1e8) { const j = Math.max(1, joinAt * SUB - 1), y0 = d[j * 12 + 2]; for (let q = j; q < rows - 2; q++) { const k = q * 12, h = heightAt(d[k], d[k + 1]) + .09; if (h > d[k + 2] && h < y0 + 1.1) d[k + 2] = h; } for (let it = 0; it < 2; it++) for (let q = j; q < rows - 1; q++) { const k = q * 12; d[k + 2] = Math.max(d[k + 2], .5 * (d[k - 10] + d[k + 14])); } }   // shallow riffle over the gravel bar
    for (let q = 0; q < rows; q++) { const p = Math.max(0, q - 1) * 12, n = Math.min(rows - 1, q + 1) * 12, k = q * 12; let tx = d[n] - d[p], tz = d[n + 1] - d[p + 1]; const L = Math.hypot(tx, tz) || 1; d[k + 4] = tx / L; d[k + 5] = tz / L; d[k + 9] = (d[n + 2] - d[p + 2]) / L; const w = d[k + 3] * 2; d[k + 8] = clamp((.55 + 6.2 * Math.sqrt(Math.max(-d[k + 9], .0004))) * (w > 12 ? 1.15 : 1), .5, 5.2) * (1 - .75 * d[k + 10]); }
    for (let it = 0; it < 3; it++) for (let q = 1; q < rows - 1; q++) { const k = q * 12; d[k + 8] = .25 * d[k - 4] + .5 * d[k + 8] + .25 * d[k + 20]; }
    for (let q = 0; q < rows; q++) { const k = q * 12; if (q) { const L = Math.hypot(d[k] - d[k - 12], d[k + 1] - d[k - 11]); s += L; tau += L / d[k + 8]; } d[k + 6] = s; d[k + 7] = tau; }
    const st = { rows, d, startsAtFall, endsAtFall }; if (endsAtFall) { const k = (rows - 1) * 12; st.lip = [d[k], d[k + 2], d[k + 1], d[k + 4], d[k + 5]]; } this.strips.push(st);
    for (let q = 0; q + 2 < rows; q += 2) { const k = q * 12, m = k + 24, g = [d[k], d[k + 1], d[k + 2], d[m], d[m + 1], d[m + 2], d[k + 3], d[k + 8], d[k + 10]]; this.seg.push(g); const x0 = Math.floor((Math.min(g[0], g[3]) - g[6] - 3) / 32), x1 = Math.floor((Math.max(g[0], g[3]) + g[6] + 3) / 32), z0 = Math.floor((Math.min(g[1], g[4]) - g[6] - 3) / 32), z1 = Math.floor((Math.max(g[1], g[4]) + g[6] + 3) / 32); for (let i = x0; i <= x1; i++) for (let j = z0; j <= z1; j++) { const h = (i + 2048) * 4096 + j + 2048; let c = this.hash.get(h); if (!c) this.hash.set(h, c = []); c.push(g); } }
  }
  /** nearest river at (x,z): fills o {level, dist (from the water's edge, <0 inside), speed, dx, dz, hw} and returns it, or null */
  at(x, z, o, reach = 1.5) { const c = this.hash.get((Math.floor(x / 32) + 2048) * 4096 + Math.floor(z / 32) + 2048); if (!c) return null; let best = reach, hit = false; for (const g of c) { const dx = g[3] - g[0], dz = g[4] - g[1], L2 = dx * dx + dz * dz, t = clamp(((x - g[0]) * dx + (z - g[1]) * dz) / L2), d = Math.hypot(x - g[0] - dx * t, z - g[1] - dz * t) - g[6]; if (d < best && g[8] < .6) { best = d; hit = true; const L = Math.sqrt(L2); o.level = g[2] + (g[5] - g[2]) * t; o.dist = d; o.speed = g[7]; o.dx = dx / L; o.dz = dz / L; o.hw = g[6]; } } return hit ? o : null; }
  update(cam) {
    const c = cam.position; const e = cam.matrixWorld.elements, dir = this.dir ||= new THREE.Vector3(), pm = cam.projectionMatrix.elements; if (this.last.distanceToSquared(c) < 100 && -(dir.x * e[8] + dir.y * e[9] + dir.z * e[10]) > .9962 && Math.abs(pm[0] - this.p0) < .02) return; this.last.copy(c); dir.set(-e[8], -e[9], -e[10]); this.p0 = pm[0];
    const half = Math.min(1.5, Math.atan(Math.hypot(1 / pm[0], 1 / pm[5])) + .1), ch = Math.cos(half), sh = Math.sin(half);   /* view cone + 5 deg of slack: rebuilt only after a turn or 10 m */ const X = this.ix.array; let k = 0; const quad = (a, b, d, e) => { X[k++] = a; X[k++] = b; X[k++] = d; X[k++] = b; X[k++] = e; X[k++] = d; };
    for (const [s, i0, i1, x, y, z] of this.chunks) { const D = Math.max(0, Math.hypot(x - c.x, y - c.y, z - c.z) - 40); if (D > 9000 || k > X.length - 32 * 8 * 6) continue; { const rx = x - c.x, ry = y - c.y, rz = z - c.z, along = rx * dir.x + ry * dir.y + rz * dir.z, off = Math.sqrt(Math.max(0, rx * rx + ry * ry + rz * rz - along * along)); if (off * ch - along * sh > 75) continue; } const v = s.v0; if (D < 80) for (let i = i0; i < i1; i++) for (let j = 0; j < CROSS - 1; j++) { const a = v + i * CROSS + j; quad(a, a + 1, a + CROSS, a + CROSS + 1); } else if (D < 900) for (let i = i0; i < i1; i += 4) { const n = Math.min(i1, i + 4); for (let j = 0; j < CROSS - 1; j += 2) quad(v + i * CROSS + j, v + i * CROSS + j + 2, v + n * CROSS + j, v + n * CROSS + j + 2); } else for (let i = i0; i < i1; i += 8) { const n = Math.min(i1, i + 8); quad(v + i * CROSS + 1, v + i * CROSS + 7, v + n * CROSS + 1, v + n * CROSS + 7); } }
    this.g.setDrawRange(0, k); this.ix.clearUpdateRanges(); this.ix.addUpdateRange(0, k); this.ix.needsUpdate = true; this.tris = k / 3;
  }
}
