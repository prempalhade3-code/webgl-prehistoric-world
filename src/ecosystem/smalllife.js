// Ambient small life around the player. Motion lives in one vertex shader; the CPU only re-seeds anchors as the player moves.
// kinds: 0 dragonfly, 1 butterfly, 2 small flyer (flocks), 3 fish under the surface. Plus fireflies/gnats (points) and frogs/lizards that scatter.
import * as THREE from 'three';
import { clamp, smooth } from '../core/util.js';
const TAU = 6.28318;
class Geo {
  constructor() { this.p = []; this.c = []; this.w = []; this.i = []; } v(x, y, z, c, w = 0) { this.p.push(x, y, z); this.c.push(...c); this.w.push(w); return this.p.length / 3 - 1; }
  tube(S, n, col) { let prev = null; for (const [y, z, r, rx = r] of S) { const cur = []; for (let a = 0; a < n; a++) { const t = a / n * TAU, sh = Math.sin(t) > 0 ? 0 : 1; cur.push(this.v(Math.cos(t) * rx, y + Math.sin(t) * r, z, col[sh] || col[0])); } if (prev) for (let a = 0; a < n; a++) { const b = (a + 1) % n; this.i.push(prev[a], cur[a], prev[b], prev[b], cur[a], cur[b]); } prev = cur; } return this; }
  tri(...a) { this.i.push(...a); return this; }
  build() { const g = new THREE.InstancedBufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(this.p, 3)); g.setAttribute('color', new THREE.Float32BufferAttribute(this.c, 3)); g.setAttribute('aW', new THREE.Float32BufferAttribute(this.w, 1)); g.setIndex(this.i); g.computeVertexNormals(); return g; }
}
function dragonfly() { const g = new Geo(), b = [.02, .09, .085], m = [.2, .22, .2]; g.tube([[0, .13, .012], [0, .1, .03], [0, .04, .03], [0, -.03, .014], [0, -.3, .009], [0, -.33, .002]], 5, [b, [.01, .03, .03]]); for (const s of [1, -1]) for (const z of [.075, .02]) { const a = g.v(0, .02, z, m, 0), c = g.v(s * .12, .025, z + .025, m, s * .5), d = g.v(s * .27, .03, z + .005, m, s), e = g.v(s * .24, .03, z - .035, m, s * .9), f = g.v(s * .08, .025, z - .035, m, s * .3); g.tri(a, c, f, c, d, e, c, e, f); } return g.build(); }
function butterfly() { const g = new Geo(), b = [.02, .015, .012], o = [.42, .13, .02], k = [.03, .018, .012]; g.tube([[0, .035, .002], [0, .02, .005], [0, -.03, .004], [0, -.04, .001]], 4, [b]); for (const s of [1, -1]) { const a = g.v(0, 0, .015, k, 0), c = g.v(s * .05, 0, .05, k, s * .8), d = g.v(s * .062, 0, .03, o, s), e = g.v(s * .03, 0, -.002, o, s * .5), f = g.v(s * .045, 0, -.03, k, s * .75), h = g.v(s * .02, 0, -.045, o, s * .3), i = g.v(0, 0, -.015, o, 0); g.tri(a, c, d, a, d, e, a, e, i, i, e, f, i, f, h); } return g.build(); }
function flyer() { const g = new Geo(), d = [.05, .042, .035], m = [.16, .13, .1]; g.tube([[.02, .3, .004], [.02, .17, .03], [0, .08, .05], [0, -.1, .035], [0, -.24, .006]], 5, [d, m]); for (const s of [1, -1]) { const a = g.v(s * .03, .02, .09, d, 0), b = g.v(s * .24, .03, .13, d, s * .45), c = g.v(s * .58, .03, -.04, d, s), e = g.v(s * .22, .02, -.05, m, s * .4), f = g.v(s * .03, .01, -.09, m, 0); g.tri(a, b, e, a, e, f, b, c, e); } return g.build(); }
function fish() { const g = new Geo(), d = [.045, .05, .038], m = [.2, .19, .15]; g.tube([[0, .3, .01], [0, .22, .05, .03], [0, .05, .075, .045], [0, -.12, .05, .025], [0, -.24, .018, .01]], 6, [d, m]); const a = g.v(0, 0, -.22, d), b = g.v(0, .08, -.36, d), c = g.v(0, -.08, -.36, d); g.tri(a, b, c); return g.build(); }
const VP = /* glsl */`
attribute vec4 iP; attribute vec4 iQ; attribute float aW; uniform vec3 uFocus; uniform float uKind, uRange, uShow;
vec3 eH3(float n){ return fract(sin(vec3(n,n+1.7,n+4.3)*vec3(12.9898,78.233,37.719))*43758.5453)-.5; }
vec3 ePath(float t){ float s=iQ.x;
 if(uKind<.5){ float q=t*.55+s*7.; float k=floor(q),f=smoothstep(.0,.3,fract(q)); return mix(eH3(k+s*31.),eH3(k+1.+s*31.),f)*vec3(6.,1.1,6.)+vec3(0,sin(t*3.+s*9.)*.04,0); }
 if(uKind<1.5) return vec3(sin(t*.5+s*20.)*1.8+sin(t*1.3+s*9.)*.5, sin(t*.9+s*7.)*.35+abs(sin(t*4.+s*5.))*.12, cos(t*.43+s*13.)*1.8+sin(t*1.7+s)*.4);
 if(uKind<2.5){ float a=t*iQ.z+s*.9; return vec3(cos(a)*iQ.y,0.,sin(a)*iQ.y)+eH3(s*91.)*vec3(17.,7.,17.)+vec3(sin(t*.7+s*30.),sin(t*.9+s*17.),cos(t*.6+s*11.))*1.6; }
 float a=t*iQ.z+s*.7; return vec3(cos(a)*iQ.y,sin(t*.4+s*9.)*.08,sin(a)*iQ.y)+eH3(s*57.)*vec3(2.6,.3,2.6); }
`;
const VN = /* glsl */`
vec3 q0=ePath(uTime),q1=ePath(uTime+.06); vec3 fw=q1-q0; fw.y*=uKind<.5?.2:.6; float fl=length(fw.xz); fw=fl<1e-4?vec3(sin(iQ.x*50.),0.,cos(iQ.x*50.)):normalize(fw); vec3 rt=normalize(cross(vec3(0,1,0),fw)),up=cross(fw,rt); mat3 eR=mat3(rt,up,fw); vec3 lp=position; float wa=abs(aW);
if(uKind<.5) lp.y+=wa*sin(uTime*170.+position.z*40.)*.05; else if(uKind<1.5){ float a=sin(uTime*(17.+iQ.x*6.)+iQ.x*40.)*1.15+.25; lp.y+=wa*.055*sin(a)*1.1; lp.x*=mix(1.,cos(a),step(.001,wa)); } else if(uKind<2.5){ float g=smoothstep(-.3,.4,sin(uTime*.8+iQ.x*20.)); lp.y+=wa*wa*.3*sin(uTime*13.+iQ.x*50.)*g; } else lp.x+=sin(uTime*7.+iQ.x*30.-position.z*7.)*.05*(.4-position.z);
vec3 wc=iP.xyz+q0; float eF=1.-smoothstep(uRange*.8,uRange,distance(wc.xz,uFocus.xz)); objectNormal=eR*objectNormal;`;
export class SmallLife {
  constructor(eco) { this.eco = eco; this.t = 0; this.rr = 0; this.r = eco.rng; this.uF = { value: new THREE.Vector3(1e6, 0, 1e6) }; }
  async init(ctx) {
    const pk = ctx.quality.get('fx.particles'), N = (n) => Math.max(4, Math.round(n * Math.min(1.2, pk)));
    this.dragon = this.swarm(dragonfly(), 0, N(34), 55, .35); this.butter = this.swarm(butterfly(), 1, N(44), 45, .7); this.birds = this.swarm(flyer(), 2, N(80), 900, .8); this.fishes = this.swarm(fish(), 3, N(30), 50, .5);
    this.points(ctx, N(260)); this.critters(ctx); this.flocks = [0, 1].map(() => ({ x: 0, z: 0, y: 0, tx: 0, tz: 0, t: 0, set: false })); this.jumpT = 6;
  }
  swarm(g, kind, n, range, rough) {
    const P = new THREE.InstancedBufferAttribute(new Float32Array(n * 4), 4), Q = new THREE.InstancedBufferAttribute(new Float32Array(n * 4), 4); for (let i = 0; i < n; i++) { P.setXYZW(i, 1e6, -900, 1e6, 0); Q.setXYZW(i, this.r(), kind === 2 ? 14 + this.r() * 12 : 1 + this.r() * 2.2, (kind === 2 ? .42 : .35) * (kind === 3 && this.r() < .5 ? -1 : 1), 0); } g.setAttribute('iP', P); g.setAttribute('iQ', Q); g.instanceCount = n;
    const m = new THREE.MeshStandardMaterial({ vertexColors: true, roughness: rough, side: THREE.DoubleSide }), u = { uKind: { value: kind }, uRange: { value: range }, uShow: { value: 1 }, uFocus: this.uF }; this.eco.ctx.patch(m, { key: 'eco-small', uniforms: u, vPars: VP, vNormal: VN, vBegin: 'transformed=wc+eR*lp*iP.w*eF*uShow;' });
    const o = new THREE.Mesh(g, m); o.frustumCulled = false; o.receiveShadow = true; this.eco.ctx.scene.add(o); return { o, P, n, u, range, k: 0 };
  }
  points(ctx, n) {
    const g = new THREE.BufferGeometry(), p = this.pA = new THREE.BufferAttribute(new Float32Array(n * 3).fill(1e6), 3), s = new Float32Array(n * 2); this.pn = n; this.gn = Math.round(n * .45); for (let i = 0; i < n; i++) { s[i * 2] = this.r(); s[i * 2 + 1] = i < this.gn ? 1 : 0; } g.setAttribute('position', p); g.setAttribute('aS', new THREE.BufferAttribute(s, 2)); this.pu = { uNight: { value: 0 }, uDayK: { value: 1 } };
    const m = ctx.shaderMaterial({ transparent: true, depthWrite: false, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneMinusSrcAlphaFactor, uniforms: this.pu,
      vertexShader: `#include <pw_common>\nattribute vec2 aS; uniform float uNight,uDayK; uniform vec2 uResolution; varying vec4 vC; void main(){ float s=aS.x,t=uTime; vec3 p=position,c; float a=0.,sz;
 if(aS.y>.5){ p+=vec3(sin(t*2.3+s*91.)*.35+sin(t*5.1+s*33.)*.12,sin(t*2.9+s*57.)*.3,cos(t*2.1+s*71.)*.35); c=uSunColor*.05+pwSky(vec3(0,1,0),5.)*.25; a=.75*uDayK; sz=.006; }
 else { p+=vec3(sin(t*.31+s*61.)*1.6,sin(t*.43+s*37.)*.5,cos(t*.27+s*83.)*1.6); c=vec3(1.6,2.1,.35)*pow(max(0.,sin(t*(.9+s*.5)+s*90.)),3.)*uNight; sz=.035; }
 vec4 v=viewMatrix*vec4(p,1.); gl_Position=projectionMatrix*v; float px=sz*projectionMatrix[1][1]*uResolution.y*.5/max(-v.z,.3),k=min(1.,px/1.4); gl_PointSize=clamp(max(px,1.4)*(aS.y>.5?1.:3.),0.,36.); float fd=1.-smoothstep(26.,38.,-v.z); vC=vec4(c*(aS.y>.5?a:1.)*k*fd,a*k*fd); if(aS.y>.5?uDayK<.02:uNight<.02) gl_Position=vec4(2.,2.,2.,1.); }`,
      fragmentShader: `varying vec4 vC; void main(){ vec2 q=gl_PointCoord*2.-1.; float r=dot(q,q); if(r>1.) discard; float f=(1.-r)*(1.-r); gl_FragColor=vC.a>0.?vC*smoothstep(1.,.4,r):vec4(vC.rgb*(f*f*1.6+f*.12),0.); }` });
    const o = this.pts = new THREE.Points(g, m); o.layers.set(2); o.frustumCulled = false; ctx.scene.add(o);
  }
  critters(ctx) { // frogs by water, lizards elsewhere
    const g = new Geo(); g.tube([[.05, .15, .004], [.055, .11, .03, .035], [.05, .04, .04, .05], [.035, -.06, .03, .04], [.02, -.15, .012], [.012, -.3, .003]], 6, [[.07, .075, .03], [.16, .15, .09]]); for (const s of [1, -1]) for (const z of [.07, -.06]) { const a = g.v(s * .035, .045, z + .015, [.06, .06, .03]), b = g.v(s * .1, .05, z - .02, [.06, .06, .03]), c = g.v(s * .11, .002, z + .035, [.05, .05, .03]), d = g.v(s * .03, .03, z - .02, [.05, .05, .03]); g.tri(a, b, d, b, c, a, b, d, c); }
    const G = g.build(), q = new THREE.BufferGeometry(); for (const k of ['position', 'normal', 'color']) q.setAttribute(k, G.attributes[k]); q.setIndex(G.index); const n = 10, o = this.crit = new THREE.InstancedMesh(q, new THREE.MeshStandardMaterial({ vertexColors: true, roughness: .55, side: THREE.DoubleSide }), n); o.frustumCulled = false; o.receiveShadow = true; ctx.scene.add(o); this.C = Array.from({ length: n }, () => ({ x: 1e6, z: 1e6, hd: 0, run: 0, hop: 0, frog: false, vis: false })); this.d = new THREE.Object3D();
  }
  /** move out-of-range anchors of a swarm to a suitable place near the focus */
  reseed(S, test) { const f = this.uF.value, r = this.r; for (let q = 0; q < 2; q++) { const i = S.k = (S.k + 1) % S.n, dx = S.P.getX(i) - f.x, dz = S.P.getZ(i) - f.z; if (S.P.getW(i) > 0 && dx * dx + dz * dz < S.range * S.range) continue; const a = r() * TAU, d = S.range * (.2 + .75 * Math.sqrt(r())), x = f.x + Math.cos(a) * d, z = f.z + Math.sin(a) * d, y = test(x, z); S.P.setXYZW(i, x, y ?? -900, z, y === null ? 0 : .8 + r() * .5); S.P.needsUpdate = true; } }
  update(ctx, dt) {
    const e = this.eco, w = e.world, c = e.clock, f = this.uF.value, r = this.r, fair = 1 - clamp(c.rain * 1.6), cam = ctx.camera.position; f.copy(e.player.present ? e.focus : cam); const day = c.day * fair, temp = clamp(((ctx.sky?.temperatureAt?.(f.x, f.z) ?? 22) - 6) / 10);
    const D = this.dragon, B = this.butter; D.u.uShow.value = smooth(.1, .5, day * temp); B.u.uShow.value = smooth(.2, .6, day * temp); D.o.visible = D.u.uShow.value > .01; B.o.visible = B.u.uShow.value > .01; const k = (this.rr++) % 4;
    if (k === 0) this.reseed(D, (x, z) => { const l = w.waterLevelAt(x, z), h = w.heightAt(x, z); return l > .4 && l > h - .5 ? Math.max(l, h) + .7 + r() * 1.3 : null; });
    else if (k === 1) this.reseed(B, (x, z) => { if (w.depthAt(x, z) > 0) return null; const m = w.maskAt(x, z, this._m ||= {}); return m.rock + m.sand + m.volcanic + m.snow < .5 && (m.forest < .75 || r() < .4) ? w.heightAt(x, z) + .7 + r() * 1.1 : null; });
    else if (k === 2) this.reseed(this.fishes, (x, z) => { const q = w.depthAt(x, z); return q > .6 && w.depthAt(x + 3, z) > .45 && w.depthAt(x, z + 3) > .45 ? w.waterLevelAt(x, z) - Math.min(.45 + r() * .5, q * .6) : null; });
    const U = this.pu; U.uNight.value = smooth(.55, .95, c.nightF) * fair * temp; U.uDayK.value = smooth(.4, .8, day) * temp;
    for (let q = 0; q < 3; q++) { const i = this.pi = ((this.pi || 0) + 1) % this.pn, p = this.pA, gn = i < this.gn; if ((p.getX(i) - cam.x) ** 2 + (p.getZ(i) - cam.z) ** 2 < 1300) continue; let x, z; if (gn && i % 14) { const b = i - i % 14; x = p.getX(b) + (r() - .5) * .8; z = p.getZ(b) + (r() - .5) * .8; if (Math.abs(x) > 5e5) continue; p.setXYZ(i, x, p.getY(b) + (r() - .5) * 1.3, z); } else { const a = r() * TAU, d = 5 + r() * 29; x = cam.x + Math.cos(a) * d; z = cam.z + Math.sin(a) * d; if (w.depthAt(x, z) > .5) continue; p.setXYZ(i, x, Math.max(w.heightAt(x, z), w.waterLevelAt(x, z)) + (gn ? 1.6 + r() * .8 : .5 + r() * 1.5), z); } p.needsUpdate = true; }
    const S = this.birds; S.o.visible = c.day > .15 && c.storm < .6; if (S.o.visible) { // two loose flocks wander between lake and canopy
      for (let q = 0; q < 2; q++) { const F = this.flocks[q]; if (!F.set || Math.hypot(F.x - cam.x, F.z - cam.z) > 700) { const a = r() * TAU; F.x = cam.x + Math.cos(a) * 420; F.z = cam.z + Math.sin(a) * 420; F.y = Math.max(w.heightAt(F.x, F.z), 0) + 60; F.set = true; F.t = 0; } if ((F.t -= dt) <= 0) { F.t = 14 + r() * 20; const a = r() * TAU, d = 60 + r() * 260; F.tx = cam.x + Math.cos(a) * d; F.tz = cam.z + Math.sin(a) * d; } const dx = F.tx - F.x, dz = F.tz - F.z, d = Math.hypot(dx, dz) || 1, v = Math.min(9, d) * dt; F.x += dx / d * v; F.z += dz / d * v; F.y += (Math.max(w.heightAt(F.x, F.z), w.waterLevelAt(F.x, F.z)) + 38 + q * 14 - F.y) * Math.min(1, dt * .5); }
      const A = S.P.array; for (let i = 0; i < S.n; i++) { const F = this.flocks[i < S.n * .62 ? 0 : 1]; A[i * 4] = F.x; A[i * 4 + 1] = F.y; A[i * 4 + 2] = F.z; A[i * 4 + 3] = 1; } S.P.needsUpdate = true; }
    this.scatter(dt, temp); if ((this.jumpT -= dt) <= 0) { this.jumpT = 5 + r() * 16; const a = r() * TAU, d = 8 + r() * 40, x = f.x + Math.cos(a) * d, z = f.z + Math.sin(a) * d; if (w.depthAt(x, z) > .8) { ctx.water?.splash?.(x, w.waterLevelAt(x, z), z, .25); ctx.water?.ripple?.(x, z, 1.2, .5); } }
  }
  scatter(dt, temp) {
    const f = this.uF.value, w = this.eco.world, r = this.r, o = this.crit, d = this.d, pl = this.eco.player; for (let i = 0; i < this.C.length; i++) {
      const c = this.C[i], dx = c.x - f.x, dz = c.z - f.z, q = Math.hypot(dx, dz); if (q > 24 && r() < .05) { const a = r() * TAU, R = 11 + r() * 11, x = f.x + Math.cos(a) * R, z = f.z + Math.sin(a) * R; if (w.depthAt(x, z) <= 0 && w.slopeAt(x, z) < .8) { c.x = x; c.z = z; c.hd = r() * TAU; c.hop = 0; c.run = 0; c.frog = w.waterLevelAt(x + 6, z) > -1e9 || w.waterLevelAt(x - 6, z) > -1e9; c.vis = temp > .3; } }
      if (q < 3.2 + (pl.speed || 0) * .35 && c.run <= 0 && c.vis) { c.run = .9 + r() * .8; c.hd = Math.atan2(dx, dz) + (r() - .5) * 1.1; c.hop = 0; } let h = 0; if (c.run > 0) { c.run -= dt; const v = c.frog ? 2.6 : 4.2; c.x += Math.sin(c.hd) * v * dt; c.z += Math.cos(c.hd) * v * dt; c.hop += dt * 3.2; h = c.frog ? Math.abs(Math.sin(c.hop * Math.PI)) * .3 : 0; if (w.depthAt(c.x, c.z) > .1) { this.eco.ctx.water?.splash?.(c.x, w.waterLevelAt(c.x, c.z), c.z, .12); c.x = 1e6; c.run = 0; } }
      d.position.set(c.x, c.x > 1e5 ? -900 : w.heightAt(c.x, c.z) + h, c.z); d.rotation.set(0, c.hd, 0); if (c.vis) d.scale.set(c.frog ? 1 : .7, c.frog ? 1.1 : .7, c.frog ? .55 : 1.1); else d.scale.setScalar(.0001); d.updateMatrix(); o.setMatrixAt(i, d.matrix);
    } o.instanceMatrix.needsUpdate = true;
  }
}
