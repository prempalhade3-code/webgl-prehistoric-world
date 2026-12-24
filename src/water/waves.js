// Spectral sea state: two wave bands synthesised every frame on the GPU by a separable inverse DFT (128^2, no butterflies: 3 small passes).
// band A = swell + wind sea (180 m tile, 2.8..180 m waves), band B = chop (23 m tile, 0.36..2.8 m). The strongest A modes are also summed on the CPU for swimming and floating.
import * as THREE from 'three';
import { rng } from '../core/util.js';
export const LA = 180, LB = 23, N = 128, CHOP = .85;
const tri = new THREE.BufferGeometry(); tri.setAttribute('position', new THREE.BufferAttribute(new Float32Array(9), 3)); tri.setDrawRange(0, 3);
/** minimal fullscreen pass (GLSL3) that leaves no renderer state behind except the bound target */
export class Pass {
  constructor(frag, uniforms, o = {}) { this.mat = new THREE.RawShaderMaterial({ glslVersion: THREE.GLSL3, uniforms, vertexShader: 'precision highp float; void main(){ gl_Position=vec4(vec2((gl_VertexID<<1)&2,gl_VertexID&2)*2.-1.,0.,1.); }', fragmentShader: 'precision highp float; precision highp int; precision highp sampler2D; precision highp usampler2D; precision highp sampler2DArray;\n' + frag, depthTest: false, depthWrite: false, blending: THREE.NoBlending, ...o }); const m = new THREE.Mesh(tri, this.mat); m.frustumCulled = false; this.scene = new THREE.Scene(); this.scene.add(m); this.scene.matrixWorldAutoUpdate = false; this.cam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1); this.u = uniforms; }
  render(r, rt) { r.setRenderTarget(rt); r.render(this.scene, this.cam); }
}
function spectrum(L, seed, S, kmin) {   // complex h0 per mode, S(k,cosDir) = variance density
  const r = rng(seed), h = new Float64Array(N * N * 2); for (let n = 0; n < N; n++) for (let m = 0; m < N; m++) { const a = r.gauss(), b = r.gauss(), kx = 2 * Math.PI * (m - 64) / L, kz = 2 * Math.PI * (n - 64) / L, k = Math.hypot(kx, kz), i = (n * N + m) * 2; if (k < kmin || m === 0 || n === 0) continue; const s = Math.sqrt(S(k, kx / k, kz / k) * .5); h[i] = a * s; h[i + 1] = b * s; } return h;
}
export class Waves {
  constructor(renderer) {
    this.r = renderer; const g = 9.81;
    // swell runs to the north (all coasts face south), wind sea spreads around it
    const dir = (x, z, dx, dz, p) => { const c = Math.max(0, x * dx + z * dz); return c ** p; };
    const A = spectrum(LA, 5, (k, x, z) => { const kp = 2 * Math.PI / 62, w = Math.sqrt(k / kp); const swell = Math.exp(-((w - 1) ** 2) / .012) * dir(x, z, .22, -.975, 26) * 34; const kw = 2 * Math.PI / 21, sea = k ** -4 * Math.exp(-1.25 * (kw / k) ** 2) * (dir(x, z, .45, -.89, 3) + .06) * kw ** 4 * 1.1; return swell + sea; }, .03);
    const B = spectrum(LB, 6, (k, x, z) => k ** -3.7 * Math.exp(-((k / 16.5) ** 4)) * (dir(x, z, .55, -.83, 2) + .30 + .25 * dir(x, z, -.8, -.6, 2)), 2 * Math.PI / 2.8);
    const norm = (h, L, slope) => { let s = 0; for (let n = 0; n < N; n++) for (let m = 0; m < N; m++) { const i = (n * N + m) * 2, k2 = ((2 * Math.PI / L) ** 2) * ((m - 64) ** 2 + (n - 64) ** 2); s += 2 * (h[i] ** 2 + h[i + 1] ** 2) * (slope ? k2 : 1); } s = 1 / Math.sqrt(s); for (let i = 0; i < h.length; i++) h[i] *= s; return h; };
    norm(A, LA, false); norm(B, LB, true);   // A: 1 m rms height, B: rms slope 1
    const d = new Float32Array(2 * N * N * 4), put = (h, ox) => { for (let n = 0; n < N; n++) for (let m = 0; m < N; m++) { const i = (n * N + m) * 2, q = (n * 2 * N + ox + m) * 4, mm = (N - m) % N, nn = (N - n) % N, j = (nn * N + mm) * 2; d[q] = h[i]; d[q + 1] = h[i + 1]; d[q + 2] = h[j]; d[q + 3] = -h[j + 1]; } }; put(A, 0); put(B, N);
    const h0 = new THREE.DataTexture(d, 2 * N, N, THREE.RGBAFormat, THREE.FloatType); h0.needsUpdate = true;
    const list = []; for (let n = 1; n < N; n++) for (let m = 1; m < N; m++) { const i = (n * N + m) * 2, e = A[i] ** 2 + A[i + 1] ** 2; if (e > 1e-7) list.push([e, m - 64, n - 64, A[i], A[i + 1]]); } list.sort((a, b) => b[0] - a[0]); const K = Math.min(36, list.length); this.modes = new Float64Array(K * 5); let e = 0; for (let j = 0; j < K; j++) { const [q, m, n, a, b] = list[j], kx = 2 * Math.PI * m / LA, kz = 2 * Math.PI * n / LA; e += 2 * q; this.modes.set([kx, kz, Math.sqrt(g * Math.hypot(kx, kz)), 2 * a, 2 * b], j * 5); } this.cpuVariance = e; this.ph = new Float64Array(K * 2);
    const rt = (count, mip) => { const t = new THREE.WebGLRenderTarget(N, N, { count, type: THREE.HalfFloatType, format: THREE.RGBAFormat, depthBuffer: false, minFilter: mip ? THREE.LinearMipmapLinearFilter : THREE.NearestFilter, magFilter: mip ? THREE.LinearFilter : THREE.NearestFilter, wrapS: THREE.RepeatWrapping, wrapT: THREE.RepeatWrapping, generateMipmaps: !!mip }); for (const x of t.textures) { x.generateMipmaps = !!mip; if (mip) x.anisotropy = 4; if (!mip) x.type = THREE.FloatType; } return t; };
    this.f0 = rt(3); this.f1 = rt(3); this.out = rt(4, true); this.uT = { value: 0 };
    this.p0 = new Pass(`layout(location=0) out vec4 a; layout(location=1) out vec4 b; layout(location=2) out vec4 c; uniform sampler2D h0; uniform float t; vec2 mul(vec2 x,vec2 y){ return vec2(x.x*y.x-x.y*y.y,x.x*y.y+x.y*y.x); }
void fld(ivec2 p,float L,int ox,out vec2 f1,out vec2 f2,out vec2 f3){ vec4 h=texelFetch(h0,p+ivec2(ox,0),0); vec2 k=6.28318530718*(vec2(p)-64.)/L; float m=max(length(k),1e-5); float w=sqrt(9.81*m*(1.+m*m/137000.))*t; vec2 e=vec2(cos(w),-sin(w)); vec2 H=mul(h.xy,e)+mul(h.zw,vec2(e.x,-e.y)); vec2 iH=vec2(-H.y,H.x);
 vec2 dx=iH*k.x/m,dz=iH*k.y/m,sx=iH*k.x,sz=iH*k.y,dv=-H*m; f1=H+vec2(-dx.y,dx.x); f2=dz+vec2(-sx.y,sx.x); f3=sz+vec2(-dv.y,dv.x); }
void main(){ ivec2 p=ivec2(gl_FragCoord.xy); vec2 x,y,z,u,v,w; fld(p,${LA}.,0,x,y,z); fld(p,${LB}.,${N},u,v,w); a=vec4(x,y); b=vec4(z,w); c=vec4(u,v); }`, { h0: { value: h0 }, t: this.uT });
    const dft = (axis, mainEnd, outs) => `${outs} uniform sampler2D A,B,C; void main(){ ivec2 p=ivec2(gl_FragCoord.xy); int x=p.${axis}; float an=6.28318530718*float(x)/128.; vec2 w1=vec2(cos(an),sin(an)); vec2 w=vec2((x&1)==0?1.:-1.,0.); vec4 a=vec4(0),b=vec4(0),c=vec4(0);
 for(int i=0;i<128;i++){ ivec2 q=${axis === 'x' ? 'ivec2(i,p.y)' : 'ivec2(p.x,i)'}; vec4 s=texelFetch(A,q,0); a+=vec4(s.x*w.x-s.y*w.y,s.x*w.y+s.y*w.x,s.z*w.x-s.w*w.y,s.z*w.y+s.w*w.x); s=texelFetch(B,q,0); b+=vec4(s.x*w.x-s.y*w.y,s.x*w.y+s.y*w.x,s.z*w.x-s.w*w.y,s.z*w.y+s.w*w.x); s=texelFetch(C,q,0); c+=vec4(s.x*w.x-s.y*w.y,s.x*w.y+s.y*w.x,s.z*w.x-s.w*w.y,s.z*w.y+s.w*w.x); w=vec2(w.x*w1.x-w.y*w1.y,w.x*w1.y+w.y*w1.x); } ${mainEnd} }`;
    const un = (t) => ({ A: { value: t.textures[0] }, B: { value: t.textures[1] }, C: { value: t.textures[2] } });
    this.p1 = new Pass(dft('x', 'oa=a; ob=b; oc=c;', 'layout(location=0) out vec4 oa; layout(location=1) out vec4 ob; layout(location=2) out vec4 oc;'), un(this.f0));
    // a = hA,DxA,DzA,SxA  b = SzA,divA,SzB,divB  c = hB,DxB,DzB,SxB
    this.p2 = new Pass(dft('y', 'o0=vec4(a.xyz,b.y); vec2 s=vec2(a.w,b.x); o1=vec4(s,s*s); o2=vec4(c.xyz,b.w); s=vec2(c.w,b.z); o3=vec4(s,s*s);', 'layout(location=0) out vec4 o0; layout(location=1) out vec4 o1; layout(location=2) out vec4 o2; layout(location=3) out vec4 o3;'), un(this.f1));
    const [dA, sA, dB, sB] = this.out.textures; this.uniforms = { uDispA: { value: dA }, uSlopeA: { value: sA }, uDispB: { value: dB }, uSlopeB: { value: sB } };
  }
  render(t) { this.uT.value = t; const r = this.r, old = r.getRenderTarget(); this.p0.render(r, this.f0); this.p1.render(r, this.f1); this.p2.render(r, this.out); r.setRenderTarget(old); }
  /** once per frame before height() */
  begin(t) { const M = this.modes, P = this.ph; for (let j = 0, i = 0; i < M.length; i += 5, j += 2) { const w = -M[i + 2] * t, c = Math.cos(w), s = Math.sin(w); P[j] = M[i + 3] * c - M[i + 4] * s; P[j + 1] = M[i + 3] * s + M[i + 4] * c; } }
  /** unit-amplitude band A height at world (x,z), chop included */
  height(x, z, amp) {
    const M = this.modes, P = this.ph; let px = x, pz = z, h = 0;
    for (let it = 0; it < 2; it++) { let dx = 0, dz = 0; h = 0; for (let j = 0, i = 0; i < M.length; i += 5, j += 2) { const a = M[i] * px + M[i + 1] * pz, c = Math.cos(a), s = Math.sin(a), re = P[j] * c - P[j + 1] * s, im = P[j] * s + P[j + 1] * c, k = 1 / Math.hypot(M[i], M[i + 1]); h += re; dx -= im * M[i] * k; dz -= im * M[i + 1] * k; } if (!it) { px = x - dx * amp * CHOP; pz = z - dz * amp * CHOP; } }
    return h;
  }
  dispose() { this.f0.dispose(); this.f1.dispose(); this.out.dispose(); }
}
