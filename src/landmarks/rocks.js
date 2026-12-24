// Rock library, the shared stone material, and the streamed instancer (LOD, cross-fade, culling, triangle cap).
import * as THREE from 'three';
export const BASE = 'assets/rocks/';
export const LAYER = { granite: 7, sandstone: 8, basalt: 9, limestone: 7, obsidian: 9, travertine: 7, bone: 10, egg: 10, wood: 0 };
export const LOOK = { // tint on top of the terrain texture, roughness, detail normal strength
  granite: [1, .99, .97, .86, 1], sandstone: [1.02, 1, .98, .9, .9], basalt: [1, 1, 1, .84, 1], limestone: [1.42, 1.42, 1.36, .88, .9], obsidian: [.26, .27, .31, .13, .12], travertine: [1.95, 1.84, 1.6, .6, .7], bone: [3.6, 3.35, 2.9, .74, .35], egg: [3.3, 3.0, 2.5, .5, .12], wood: [.62, .5, .42, .95, .8],
};
export function unpackVerts(buf, off, n) { // 20-byte records -> separate arrays
  const f = new Float32Array(buf, off, n * 5), b = new Uint8Array(buf, off, n * 20), sb = new Int8Array(buf, off, n * 20), P = new Float32Array(n * 3), N = new Int8Array(n * 4), A = new Uint8Array(n * 4); for (let i = 0; i < n; i++) { P[i * 3] = f[i * 5]; P[i * 3 + 1] = f[i * 5 + 1]; P[i * 3 + 2] = f[i * 5 + 2]; for (let k = 0; k < 4; k++) { N[i * 4 + k] = sb[i * 20 + 12 + k]; A[i * 4 + k] = b[i * 20 + 16 + k]; } }
  return { P, N, A };
}
export function geometry(buf, off, n, ioff, ni) { const { P, N, A } = unpackVerts(buf, off, n), g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(P, 3)); const nn = new Int8Array(n * 4); nn.set(N); g.setAttribute('normal', new THREE.BufferAttribute(nn, 4, true)); g.setAttribute('aA', new THREE.BufferAttribute(A, 4, true)); g.setIndex(new THREE.BufferAttribute(new Uint16Array(buf, ioff, ni), 1)); g.computeBoundingSphere(); return g; }
const VP = 'attribute vec4 aA,iA,iB,iC; attribute float aM; varying vec4 vA; varying vec3 vWP,vWN; varying float vM; flat varying vec4 fA,fB,fC;';
const FP = /* glsl */`
varying vec4 vA; varying vec3 vWP,vWN; varying float vM; flat varying vec4 fA,fB,fC; uniform mediump sampler2DArray uGA,uGN; uniform vec4 uGS[13],uGT[13];
vec3 rN; float rR,rWet,rVis,rSun;
void rTap(vec3 p,vec3 gx,vec3 gy,int ax,vec3 sg,float L,float inv,out vec4 a,out vec3 dn,out vec2 ro){ vec2 u,x,y; if(ax==0){u=p.zy;x=gx.zy;y=gy.zy;} else if(ax==1){u=p.xz;x=gx.xz;y=gy.xz;} else {u=p.xy;x=gx.xy;y=gy.xy;} a=textureGrad(uGA,vec3(u*inv,L),x*inv,y*inv); vec4 n=textureGrad(uGN,vec3(u*inv,L),x*inv,y*inv); vec2 t=n.xy*2.-1.; dn=ax==0?vec3(0.,t.y,t.x):ax==1?vec3(t.x,0.,t.y):vec3(t.x,t.y,0.); ro=n.zw; }
`;
const FM = /* glsl */`
{ float ff=fB.z; if(abs(ff)<.999){ float dz=pwDither(gl_FragCoord.xy); if(ff>=0.?dz>ff:dz<1.+ff) discard; }
  vec3 gN=normalize(vWN); int L=int(fA.w+.5); float inv=1./uGS[L].x; vec3 gx=dFdx(vWP),gy=dFdy(vWP),an=abs(gN); int m0=an.x>an.y&&an.x>an.z?0:an.y>an.z?1:2; an[m0]-=2.; int m1=an.x>an.y&&an.x>an.z?0:an.y>an.z?1:2; an[m0]+=2.; float w1=max(0.,an[m1]-.45)/max(1e-4,max(0.,an[m1]-.45)+max(0.,an[m0]-.45));
  vec3 q=vWP; vec4 a,b; vec3 dn,d2; vec2 ro,r2; rTap(q,gx,gy,m0,gN,float(L),inv,a,dn,ro); if(w1>.02){ rTap(q,gx,gy,m1,gN,float(L),inv,b,d2,r2); float k=clamp((w1-.5)*2.5+.5+(b.a-a.a)*1.2,0.,1.)*step(.02,w1); a=mix(a,b,k); dn=mix(dn,d2,k); ro=mix(ro,r2,k); }
  vec4 c; vec3 d3; vec2 r3; rTap(q+vec3(3.7,1.3,8.1),gx,gy,m0,gN,float(L),inv*.19,c,d3,r3);
  vec3 alb=a.rgb*uGT[L].rgb*fA.rgb; float big=dot(c.rgb,vec3(.333))/max(dot(textureLod(uGA,vec3(.5,.5,float(L)),12.).rgb,vec3(.333)),.01); alb*=mix(1.,clamp(big,.5,1.6),.55); float cav=vA.y; alb*=(.62+.72*cav)*(.80+.42*vA.z); alb*=mix(vec3(1.),vec3(1.10,1.0,.86),smoothstep(.55,.2,vA.z)*.6);
  float ns=fC.y; rN=normalize(gN+(dn*1.0+d3*.7)*ns); float mv=clamp(vA.w*vA.w,0.,1.);
  // lichen on dry faces, moss where it is damp and level
  float li=smoothstep(.60,.78,c.a+(a.a-.5)*.35)*fC.z*mv; alb=mix(alb,alb*.55+vec3(.115,.12,.092),li*.6);
  float mo=smoothstep(.0,.30,rN.y*.62+gN.y*.25+(.5-cav)*.8+(c.a-.5)*.9+(a.a-.5)*.4-1.02+fB.x*.95)*step(.01,fB.x)*smoothstep(.12,.6,mv); if(mo>.01){ vec4 ma=texture(uGA,vec3(vWP.xz*.62,2.)); alb=mix(alb,ma.rgb*uGT[2].rgb*vec3(.95,1.05,.9)*(.7+.6*vA.x),mo); rN=normalize(mix(rN,gN+(ma.a-.5)*.25,mo*.6)); }
  rR=mix(clamp(fB.y*(.75+.45*ro.x),.06,1.),.95,mo);
  float wl=vWP.y-fB.w; rWet=smoothstep(.38,.02,wl+(a.a-.5)*.25); alb=mix(alb,alb*vec3(.62,.70,.45),smoothstep(.55,.0,wl)*smoothstep(-.6,.1,wl)*.7);
  if(vM>.75){ alb=mix(vec3(.10,.34,.36),vec3(.30,.38,.28),smoothstep(.45,.6,c.a)); rN=normalize(vec3(sin(vWP.x*5.+uTime)*.02+sin(vWP.z*9.-uTime*1.3)*.015,1.,cos(vWP.z*6.+uTime*1.1)*.02)); rR=.05; rWet=0.; }
  else if(vM>.25){ alb=mix(vec3(.052,.036,.024),vec3(.10,.078,.055),a.a)*(.7+.6*cav); alb=mix(alb,vec3(.045,.055,.018),mo*.8); rR=.9; }
  #ifndef PW_DECAL
  rWet=max(rWet,fC.x*(1.-mv)*smoothstep(.25,.75,c.a+.12)); 
  #endif
  diffuseColor.rgb=alb*(.72+.28*vA.x)*ro.y; rVis=vA.x*mv*mix(.45,1.,mv); rSun=smoothstep(.02,.16,mv); }
float pwSkyVis=rVis; float pwWetness=rWet; float pwSelfShadow=rSun;`;
export function rockMaterial(ctx, cave = false) {
  const T = ctx.terrain?.U; if (!T?.uGA) return null;
  return ctx.patch(new THREE.MeshStandardMaterial({ roughness: 1, metalness: 0, side: THREE.DoubleSide }), { key: cave ? 'rock-cave' : 'rock', defines: { ...(cave ? { PW_NO_CANOPY: '', PW_CAVE: '' } : {}), PW_SKY_VIS: '', PW_WETNESS: '', PW_SELF_SHADOW: '' }, uniforms: { uGA: T.uGA, uGN: T.uGN, uGS: T.uGS, uGT: T.uGT }, vPars: VP, vBegin: 'vA=aA; vM=aM; fA=iA; fB=iB; fC=iC; vWP=(modelMatrix*instanceMatrix*vec4(transformed,1.)).xyz; vWN=mat3(modelMatrix)*mat3(instanceMatrix)*normal;', fPars: FP, fMap: FM, fRough: 'roughnessFactor=rR;', fNormal: 'normal=normalize((viewMatrix*vec4(rN,0.)).xyz);' });
}
const _m = new THREE.Matrix4(), _s = new THREE.Sphere(), _v = new THREE.Vector3(), _f = new THREE.Frustum(), _pm = new THREE.Matrix4(), _cam = new THREE.PerspectiveCamera();
/** item = {t:type, m:Float32Array(16), x,y,z, r(world radius), far, a:[r,g,b,layer], b:[moss,rough,-,waterY], c:[wetInCave, normal, lichen, 0], vis} */
export class RockSet {
  constructor(ctx) { this.ctx = ctx; this.k = 1; this.meshes = []; this.tris = 0; }
  async load() {
    const { assets, scene } = this.ctx, [J, bin] = await Promise.all([assets.json(BASE + 'rocks.json'), fetch(BASE + 'rocks.bin').then((r) => { if (!r.ok) throw new Error('missing rocks.bin'); return r.arrayBuffer(); })]); this.J = J; this.mat = rockMaterial(this.ctx); if (!this.mat) throw new Error('terrain textures not available'); this.T = {};
    for (const id in J) { const j = J[id]; const e = this.T[id] = { id, j, lods: [], R: 0 }; for (let l = 0; l < 3; l++) { const [o, n, io, ni] = j.lods[l], g = geometry(bin, o, n, io, ni); this._mask(g, bin, o, n); if (!l) e.R = g.boundingSphere.radius; e.lods.push(this._mesh(g, l, l === 2 ? 128 : 24, id)); } e.c = [(j.lo[0] + j.hi[0]) / 2, (j.lo[1] + j.hi[1]) / 2, (j.lo[2] + j.hi[2]) / 2]; }
  }
  _mask(g, bin, o, n) { const s = new Int8Array(bin, o, n * 20), M = new Uint8Array(n); for (let i = 0; i < n; i++) M[i] = Math.min(255, s[i * 20 + 15] * 2); g.setAttribute('aM', new THREE.BufferAttribute(M, 1, true)); }
  _mesh(g, l, cap, id) { const m = new THREE.InstancedMesh(g, this.mat, cap); m.name = `rock-${id}-${l}`; m.count = 0; m.frustumCulled = false; m.visible = false; m.receiveShadow = true; m.castShadow = l < 2; if (l < 2) { m.layers.disableAll(); m.layers.enable(l ? 9 : 8); if (!l) m.layers.enable(9); } this._attrs(m, cap); this.ctx.scene.add(m); m.userData.tri = g.index.count / 3; m.matrixAutoUpdate = false; this.meshes.push(m); return m; }
  _attrs(m, cap) { for (const n of ['iA', 'iB', 'iC']) { const a = new THREE.InstancedBufferAttribute(new Float32Array(cap * 4), 4); a.setUsage(THREE.DynamicDrawUsage); m.geometry.setAttribute(n, a); } m.instanceMatrix.setUsage(THREE.DynamicDrawUsage); m.userData.cap = cap; }
  _put(m, it, fade) { const i = m.count; if (i >= m.userData.cap) { if (m.userData.cap >= 1024) return; const c = m.userData.cap * 2, om = m.instanceMatrix.array, old = ['iA', 'iB', 'iC'].map((n) => m.geometry.attributes[n].array); m.instanceMatrix = new THREE.InstancedBufferAttribute(new Float32Array(c * 16), 16); m.instanceMatrix.array.set(om); m.geometry.dispose(); this._attrs(m, c); ['iA', 'iB', 'iC'].forEach((n, k) => m.geometry.attributes[n].array.set(old[k])); }
    m.instanceMatrix.array.set(it.m, i * 16); const A = m.geometry.attributes, k = i * 4; A.iA.array.set(it.a, k); A.iB.array.set(it.b, k); A.iB.array[k + 2] = fade; A.iC.array.set(it.c, k); m.count = i + 1; this.tris += m.userData.tri; }
  /** lists: arrays of items. rebuilds all instance buffers for this view */
  build(lists, cam) {
    _cam.copy(cam, false); _cam.fov = cam.fov * 1.16; _cam.aspect = cam.aspect * 1.05; _cam.updateProjectionMatrix(); _cam.updateMatrixWorld(); _pm.multiplyMatrices(_cam.projectionMatrix, _cam.matrixWorldInverse.copy(cam.matrixWorld).invert()); _f.setFromProjectionMatrix(_pm, _cam.coordinateSystem, _cam.reversedDepth); for (const m of this.meshes) m.count = 0; this.tris = 0; const K = this.k * this.ctx.quality.get('veg.distance'), p = cam.position; let n = 0;
    for (const L of lists) for (const it of L) {
      const dx = it.x - p.x, dy = it.y - p.y, dz = it.z - p.z, d = Math.sqrt(dx * dx + dy * dy + dz * dz), far = Math.min(it.far, it.r * 210) * (it.far > 900 ? 1 : K); if (d > far) continue; if (d > 26 + it.r) { _s.center.set(it.x, it.y, it.z); _s.radius = it.r; if (!_f.intersectsSphere(_s)) continue; }
      n++; const e = this.T[it.t].lods, a = (it.r * 8 + 3) * K, b = (it.r * 26 + 8) * K, u = d / a, v = d / b, end = Math.min(1, (far - d) / (far * .12)); // two cross-fade bands and a far fade
      if (u < .88) this._put(e[0], it, 1); else if (u < 1) { const f = (1 - u) / .12; this._put(e[0], it, Math.min(f, .998)); this._put(e[1], it, -Math.min(1 - f, .998) || -.002); } else if (v < .88) this._put(e[1], it, end); else if (v < 1) { const f = (1 - v) / .12; this._put(e[1], it, Math.min(f, .998)); this._put(e[2], it, -Math.min(1 - f, .998) || -.002); } else this._put(e[2], it, end);
    }
    for (const m of this.meshes) { m.visible = m.count > 0; if (!m.visible) continue; const A = m.geometry.attributes; for (const a of [m.instanceMatrix, A.iA, A.iB, A.iC]) { a.clearUpdateRanges(); a.addUpdateRange(0, m.count * a.itemSize); a.needsUpdate = true; } } this.n = n;
    const cap = this.cap || 95000; if (this.tris > cap) this.k = Math.max(.35, this.k * .93); else if (this.tris < cap * .8 && this.k < 1) this.k = Math.min(1, this.k * 1.03);
  }
}
