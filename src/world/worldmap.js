// Authoritative world queries. Everything that needs to know about the land asks this object.
// x = east, z = south, y = up, metres; the playable map is [-4096, 4096]^2 and mirrors beyond its edges.
import * as THREE from 'three';
import { U } from '../core/globals.js';
import { clamp, smooth } from '../core/util.js';
const N = 4096, WN = 2048, MN = 1024, HALF = 4096;
const mir = (i, n) => { i = ((i % (2 * n)) + 2 * n) % (2 * n); return i >= n ? 2 * n - 1 - i : i; };
/** GLSL: float pwHeight(vec2 xz) (Catmull-Rom, matches heightAt), pwHeightL (bilinear, cheaper), vec3 pwHeightN(vec2 xz, float e) normal */
export const GLSL_HEIGHT = /* glsl */`
uniform highp usampler2D uHeightTex; uniform vec2 uHeightRange;
float pwH_(ivec2 p){ p=ivec2(mod(vec2(p),8192.)); p=ivec2(p.x>=4096?8191-p.x:p.x,p.y>=4096?8191-p.y:p.y); return float(texelFetch(uHeightTex,p,0).r); }
vec4 pwCR_(float t){ float t2=t*t,t3=t2*t; return .5*vec4(-t3+2.*t2-t,3.*t3-5.*t2+2.,-3.*t3+4.*t2+t,t3-t2); }
float pwHeight(vec2 xz){ vec2 u=(xz+4096.)*.5-.5; vec2 f=floor(u); vec2 t=u-f; ivec2 i=ivec2(f); vec4 a=pwCR_(t.x),b=pwCR_(t.y); float s=0.; for(int y=0;y<4;y++){ s+=b[y]*(a.x*pwH_(i+ivec2(-1,y-1))+a.y*pwH_(i+ivec2(0,y-1))+a.z*pwH_(i+ivec2(1,y-1))+a.w*pwH_(i+ivec2(2,y-1))); } return s*uHeightRange.x+uHeightRange.y; }
float pwHeightL(vec2 xz){ vec2 u=(xz+4096.)*.5-.5; vec2 f=floor(u); vec2 t=u-f; ivec2 i=ivec2(f); return mix(mix(pwH_(i),pwH_(i+ivec2(1,0)),t.x),mix(pwH_(i+ivec2(0,1)),pwH_(i+ivec2(1,1)),t.x),t.y)*uHeightRange.x+uHeightRange.y; }
vec3 pwHeightN(vec2 xz,float e){ return normalize(vec3(pwHeightL(xz-vec2(e,0))-pwHeightL(xz+vec2(e,0)),2.*e,pwHeightL(xz-vec2(0,e))-pwHeightL(xz+vec2(0,e)))); }
`;
export class WorldMap {
  constructor() { this.size = 8192; this.half = HALF; this.seaLevel = 0; this.holes = []; }
  async load(base = 'assets/world/', onP = () => { }) {
    const get = async (n) => { const r = await fetch(base + n); if (!r.ok) throw new Error('missing ' + n); return n.endsWith('.json') ? r.json() : r.arrayBuffer(); }; let k = 0; const g = (n) => get(n).then((b) => { onP(++k / 6); return b; });
    const [m, h, w, a, b, f] = await Promise.all(['world.json', 'height.bin', 'water.bin', 'maskA.bin', 'maskB.bin', 'flow.bin'].map(g));
    this.meta = m; this.H = new Uint16Array(h); this.W = new Uint16Array(w); this.A = new Uint8Array(a); this.B = new Uint8Array(b); this.F = new Uint8Array(f); this.hs = (m.heightMax - m.heightMin) / 65535; this.ho = m.heightMin; this.ws = (m.waterMax - m.waterMin) / 65534; this.wo = m.waterMin;
    this.rivers = m.rivers; /* [[x,z,level,width,speed,inLake],...] upstream->downstream, 8 m apart */ this.lakes = m.lakes; this.waterfalls = m.waterfalls; this.spawn = m.spawn; this.volcano = m.volcano;
    const it = (d, n, fmt, type, int, filt) => { const t = new THREE.DataTexture(d, n, n, fmt, type); if (int) t.internalFormat = int; t.magFilter = filt; t.minFilter = filt; t.wrapS = t.wrapT = THREE.MirroredRepeatWrapping; t.generateMipmaps = false; t.unpackAlignment = 1; t.needsUpdate = true; return t; };
    this.heightTex = it(this.H, N, THREE.RedIntegerFormat, THREE.UnsignedShortType, 'R16UI', THREE.NearestFilter); this.waterTex = it(this.W, WN, THREE.RedIntegerFormat, THREE.UnsignedShortType, 'R16UI', THREE.NearestFilter);
    const mip = (t) => { t.minFilter = THREE.LinearMipmapLinearFilter; t.generateMipmaps = true; return t; };
    this.maskATex = mip(it(this.A, MN, THREE.RGBAFormat, THREE.UnsignedByteType, null, THREE.LinearFilter)); this.maskBTex = mip(it(this.B, MN, THREE.RGBAFormat, THREE.UnsignedByteType, null, THREE.LinearFilter)); this.flowTex = it(this.F, MN, THREE.RGFormat, THREE.UnsignedByteType, null, THREE.LinearFilter);
    U.uMaskA.value = this.maskATex; U.uMaskB.value = this.maskBTex; this.heightUniforms = { uHeightTex: { value: this.heightTex }, uHeightRange: { value: new THREE.Vector2(this.hs, this.ho) } };
    this.waterUniforms = { uWaterTex: { value: this.waterTex }, uWaterRange: { value: new THREE.Vector2(this.ws, this.wo) } }; // raw 0 = no water, else level = (raw-1)*x+y
    return this;
  }
  /** terrain height (Catmull-Rom over the 2 m grid). The rendered ground matches this. */
  heightAt(x, z) {
    const u = (x + HALF) * .5 - .5, v = (z + HALF) * .5 - .5, i = Math.floor(u), j = Math.floor(v), t = u - i, s = v - j, H = this.H, t2 = t * t, t3 = t2 * t, s2 = s * s, s3 = s2 * s;
    const a0 = .5 * (-t3 + 2 * t2 - t), a1 = .5 * (3 * t3 - 5 * t2 + 2), a2 = .5 * (-3 * t3 + 4 * t2 + t), a3 = .5 * (t3 - t2), b0 = .5 * (-s3 + 2 * s2 - s), b1 = .5 * (3 * s3 - 5 * s2 + 2), b2 = .5 * (-3 * s3 + 4 * s2 + s), b3 = .5 * (s3 - s2);
    let r0, r1, r2, r3, c0, c1, c2, c3; if (i > 0 && j > 0 && i < N - 2 && j < N - 2) { c0 = i - 1; c1 = i; c2 = i + 1; c3 = i + 2; r0 = (j - 1) * N; r1 = j * N; r2 = r1 + N; r3 = r2 + N; } else { c0 = mir(i - 1, N); c1 = mir(i, N); c2 = mir(i + 1, N); c3 = mir(i + 2, N); r0 = mir(j - 1, N) * N; r1 = mir(j, N) * N; r2 = mir(j + 1, N) * N; r3 = mir(j + 2, N) * N; }
    return (b0 * (a0 * H[r0 + c0] + a1 * H[r0 + c1] + a2 * H[r0 + c2] + a3 * H[r0 + c3]) + b1 * (a0 * H[r1 + c0] + a1 * H[r1 + c1] + a2 * H[r1 + c2] + a3 * H[r1 + c3]) + b2 * (a0 * H[r2 + c0] + a1 * H[r2 + c1] + a2 * H[r2 + c2] + a3 * H[r2 + c3]) + b3 * (a0 * H[r3 + c0] + a1 * H[r3 + c1] + a2 * H[r3 + c2] + a3 * H[r3 + c3])) * this.hs + this.ho;
  }
  normalAt(x, z, out = new THREE.Vector3(), e = 1) { return out.set(this.heightAt(x - e, z) - this.heightAt(x + e, z), 2 * e, this.heightAt(x, z - e) - this.heightAt(x, z + e)).normalize(); }
  slopeAt(x, z, e = 1.5) { return Math.hypot(this.heightAt(x + e, z) - this.heightAt(x - e, z), this.heightAt(x, z + e) - this.heightAt(x, z - e)) / (2 * e); } // rise/run
  /** water surface height at a column, or -Infinity. Water is present where waterLevelAt > heightAt. */
  waterLevelAt(x, z) {
    const u = (x + HALF) * .25 - .5, v = (z + HALF) * .25 - .5, i = Math.floor(u), j = Math.floor(v), t = u - i, s = v - j; let a = 0, w = 0;
    for (let q = 0; q < 4; q++) { const r = this.W[mir(j + (q >> 1), WN) * WN + mir(i + (q & 1), WN)]; if (r) { const k = ((q & 1) ? t : 1 - t) * ((q >> 1) ? s : 1 - s); a += ((r - 1) * this.ws + this.wo) * k; w += k; } }
    if (w > .02) return a / w; return -Infinity;
  }
  depthAt(x, z) { const l = this.waterLevelAt(x, z); return l === -Infinity ? 0 : Math.max(0, l - this.heightAt(x, z)); }
  /** {forest,moisture,rock,sand,volcanic,swamp,grass,snow} each 0..1 */
  maskAt(x, z, o = {}) {
    const u = (x + HALF) / 8 - .5, v = (z + HALF) / 8 - .5, i = Math.floor(u), j = Math.floor(v), t = u - i, s = v - j, w = [(1 - t) * (1 - s), t * (1 - s), (1 - t) * s, t * s], c = [0, 0, 0, 0, 0, 0, 0, 0];
    for (let q = 0; q < 4; q++) { const k = (mir(j + (q >> 1), MN) * MN + mir(i + (q & 1), MN)) * 4, m = w[q] / 255; for (let e = 0; e < 4; e++) { c[e] += this.A[k + e] * m; c[e + 4] += this.B[k + e] * m; } }
    o.forest = c[0]; o.moisture = c[1]; o.rock = c[2]; o.sand = c[3]; o.volcanic = c[4]; o.swamp = c[5]; o.grass = c[6]; o.snow = c[7]; return o;
  }
  biomeAt(x, z) { const h = this.heightAt(x, z), wl = this.waterLevelAt(x, z), m = this.maskAt(x, z, this._m ||= {}); if (wl > h + .3) return wl < .3 ? 'ocean' : 'water'; if (m.snow > .45) return 'snow'; if (m.volcanic > .45) return 'volcanic'; if (m.swamp > .4) return 'swamp'; if (h < 5 && m.sand > .5) return 'beach'; if (m.rock > .6) return 'cliff'; if (h > 760) return 'alpine'; if (this.isMesa(x, z)) return 'mesa'; if (m.forest > .42) return m.moisture > .62 ? 'rainforest' : 'forest'; if (m.grass > .4) return 'grassland'; return 'woodland'; }
  isMesa(x, z) { for (const [a, b, r] of this.meta.mesas) if ((x - a) ** 2 + (z - b) ** 2 < r * r * 1.1 && this.heightAt(x, z) > 170) return true; return false; }
  /** footstep / particle surface */
  surfaceAt(x, z) { const h = this.heightAt(x, z), d = this.waterLevelAt(x, z) - h; if (d > .08) return 'water'; const m = this.maskAt(x, z, this._m ||= {}); if (m.snow > .4) return 'snow'; if (m.volcanic > .5) return 'ash'; if (m.rock > .55 || this.slopeAt(x, z) > .95) return 'rock'; if (m.sand > .55) return h < 6 ? 'sand' : 'gravel'; if (m.swamp > .35 || d > -.35) return 'mud'; if (m.forest > .5) return 'leaves'; return 'grass'; }
  /** river current as (vx, vz) in m/s */
  flowAt(x, z, out = { x: 0, z: 0 }) { const i = mir(Math.floor((x + HALF) / 8), MN), j = mir(Math.floor((z + HALF) / 8), MN), k = (j * MN + i) * 2; out.x = (this.F[k] / 255 - .5) * 10; out.z = (this.F[k + 1] / 255 - .5) * 10; if (Math.hypot(out.x, out.z) < .08) out.x = out.z = 0; return out; }
  /** march a ray against the heightfield. returns distance or Infinity */
  raycastTerrain(o, d, max = 500) { let t = 0, pt = 0, py = o.y - this.heightAt(o.x, o.z); if (py < 0) return 0; while (t < max) { const y = o.y + d.y * t - this.heightAt(o.x + d.x * t, o.z + d.z * t); if (y < 0) { let a = pt, b = t; for (let i = 0; i < 8; i++) { const m = (a + b) / 2; if (o.y + d.y * m < this.heightAt(o.x + d.x * m, o.z + d.z * m)) b = m; else a = m; } return b; } pt = t; t += Math.max(.25, Math.min(y * .5, 12), t * .004); } return Infinity; }
}
