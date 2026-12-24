// Creature surfaces. All animals share one bone atlas texture (3 texels per bone, one upload per frame); per-instance data rides in the built-in per-object `bindMatrix` uniform:
//   [0] = bone base, body wetness, mud line height (rest metres), seed   [1] = tint rgb, waterline height (root space)   [2] = eyeL bone, eyeR bone, flush, dust   [3] = hip height, 0, 0, 0
import * as THREE from 'three';
export const ATLAS_W = 384, ATLAS_H = 48; // 128 bones per row, 6144 bones
export class BoneAtlas {
  constructor() { this.data = new Float32Array(ATLAS_W * ATLAS_H * 4); this.tex = new THREE.DataTexture(this.data, ATLAS_W, ATLAS_H, THREE.RGBAFormat, THREE.FloatType); this.tex.minFilter = this.tex.magFilter = THREE.NearestFilter; this.tex.generateMipmaps = false; this.tex.needsUpdate = true; this.used = new Uint8Array(ATLAS_W * ATLAS_H / 3 / 8); this.dirty = true; }
  alloc(n) { const k = Math.ceil(n / 8); let run = 0; for (let i = 0; i < this.used.length; i++) { run = this.used[i] ? 0 : run + 1; if (run === k) { const s = i - k + 1; this.used.fill(1, s, i + 1); return s * 8; } } return -1; }
  free(base, n) { const k = Math.ceil(n / 8); this.used.fill(0, base / 8, base / 8 + k); }
  /** object with the parts of THREE.Skeleton the renderer touches */
  skeleton() { const tex = this.tex; return { boneTexture: tex, frame: -1, bones: [], update() { }, computeBoneTexture() { return this; }, dispose() { }, pose() { } }; }
  flush() { if (this.dirty) { this.tex.needsUpdate = true; this.dirty = false; } }
}
const SKIN_PARS = `#ifdef USE_SKINNING
uniform mat4 bindMatrix; uniform highp sampler2D boneTexture;
mat4 getBoneMatrix(const in float i){ int k=int(i+bindMatrix[0][0]+.5)*3; ivec2 p=ivec2(k%${ATLAS_W},k/${ATLAS_W}); return transpose(mat4(texelFetch(boneTexture,p,0),texelFetch(boneTexture,p+ivec2(1,0),0),texelFetch(boneTexture,p+ivec2(2,0),0),vec4(0.,0.,0.,1.))); }
#endif`;
const SKIN_V = `#ifdef USE_SKINNING
{ mat4 pwM=skinWeight.x*boneMatX; if(skinWeight.y>0.) pwM+=skinWeight.y*boneMatY; if(skinWeight.z>0.) pwM+=skinWeight.z*boneMatZ; if(skinWeight.w>0.) pwM+=skinWeight.w*boneMatW; transformed=(pwM*vec4(transformed,1.)).xyz/max(skinWeight.x+skinWeight.y+skinWeight.z+skinWeight.w,.001); }
#endif`;
const SKIN_N = `#ifdef USE_SKINNING
{ mat3 pwM=mat3(boneMatX)*skinWeight.x+mat3(boneMatY)*skinWeight.y+mat3(boneMatZ)*skinWeight.z+mat3(boneMatW)*skinWeight.w; objectNormal=pwM*objectNormal;
#ifdef USE_TANGENT
objectTangent=pwM*objectTangent;
#endif
}
#endif`;
const REP = [['#include <skinning_pars_vertex>', SKIN_PARS, 'v'], ['#include <skinning_vertex>', SKIN_V, 'v']];
export function depthMaterial(ctx) { const m = new THREE.MeshDepthMaterial(); ctx.patch(m, { key: 'creature-depth', replace: REP }); return m; }
/** tileable skin relief: rg = slope, b = height, a = wrinkle field */
export function detailTexture() {
  const N = 256, C = 15, h = new Float32Array(N * N), wr = new Float32Array(N * N), px = new Float32Array(C * C), py = new Float32Array(C * C), sz = new Float32Array(C * C); let s = 7; const R = () => (s = (s * 16807) % 2147483647) / 2147483647; for (let i = 0; i < C * C; i++) { px[i] = .18 + .64 * R(); py[i] = .18 + .64 * R(); sz[i] = .75 + .5 * R(); }
  const W = Array.from({ length: 9 }, () => { const a = Math.floor(R() * 7) - 3, b = Math.floor(R() * 7) - 3; return [a || 1, b, R() * 6.28, .5 + R() * .5]; });
  for (let j = 0; j < N; j++) for (let i = 0; i < N; i++) {
    const u = i / N, v = j / N, x = u * C, y = v * C, ci = Math.floor(x), cj = Math.floor(y); let a = 9, b = 9; for (let q = -1; q <= 1; q++) for (let p = -1; p <= 1; p++) { const k = ((cj + q + C) % C) * C + ((ci + p + C) % C), dx = ci + p + px[k] - x, dy = cj + q + py[k] - y, d = Math.sqrt(dx * dx + dy * dy) / sz[k]; if (d < a) { b = a; a = d; } else if (d < b) b = d; }
    const e = Math.min(1, (b - a) * 2.6); h[j * N + i] = (e * e * (3 - 2 * e)) * .8 + .2 * Math.max(0, 1 - a * 1.6); let w = 0, t = 0; for (const [p, q, f, m] of W) { w += m * Math.sin(6.28319 * (p * u + q * v) + f + 1.1 * Math.sin(6.28319 * (q * u - p * v) + f * 2)); t += m; } wr[j * N + i] = 1 - Math.abs(w / t) * 2.2;
  }
  const d = new Uint8Array(N * N * 4), at = (i, j) => h[((j + N) % N) * N + ((i + N) % N)]; for (let j = 0; j < N; j++) for (let i = 0; i < N; i++) { const k = (j * N + i) * 4, sx = (at(i + 1, j) - at(i - 1, j)) * N / 2 / C, sy = (at(i, j + 1) - at(i, j - 1)) * N / 2 / C; d[k] = Math.max(0, Math.min(255, 127.5 + sx * 42)); d[k + 1] = Math.max(0, Math.min(255, 127.5 + sy * 42)); d[k + 2] = h[j * N + i] * 255; d[k + 3] = Math.max(0, Math.min(255, wr[j * N + i] * 255)); }
  const t = new THREE.DataTexture(d, N, N, THREE.RGBAFormat); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.magFilter = THREE.LinearFilter; t.minFilter = THREE.LinearMipmapLinearFilter; t.generateMipmaps = true; t.anisotropy = 4; t.needsUpdate = true; return t;
}
/** maps = {map, normalMap, orm} or null for vertex-coloured stand-ins. o = {tile (m), detail, thin} */
const V4 = (a, w) => new THREE.Vector4(a?.[0] || 0, a?.[1] || 0, a?.[2] || 0, w || 0);
export function skinMaterial(ctx, detail, maps, far, o) {
  const mat = new THREE.MeshStandardMaterial({ roughness: .78, metalness: 0, map: maps?.map || null, normalMap: maps?.normalMap || null, vertexColors: !maps }); if (maps?.normalScale) mat.normalScale.copy(maps.normalScale);
  const def = { PW_TRANSLUCENT: '', PW_SKY_VIS: '', PW_WETNESS: '', PW_SHADOW_TAPS: far ? 4 : 8 }; if (!far) def.PW_DETAIL = ''; if (maps?.orm) def.PW_ORM = '';
  ctx.patch(mat, {
    key: 'creature-' + (maps ? 'g' : 's') + (maps?.orm ? 'o' : '') + (far ? 'f' : 'n'), defines: def, uniforms: { uDetail: { value: detail }, uOrm: { value: maps?.orm || null }, uCoA: { value: V4(o.coat?.back, o.coat?.k) }, uCoB: { value: V4(o.coat?.flank, o.coat?.type) }, uCoC: { value: V4(o.coat?.belly, (o.coat?.f || 1) * 12 / o.len) }, uCoD: { value: V4(o.coat?.mark, o.coat?.moss) }, uEyeC: { value: V4(o.eye, o.eyeR) }, uEyeD: { value: V4(o.eyeDir, o.coat?.scar) }, uHeadZ: { value: new THREE.Vector4(o.headZ, 12 / o.len, o.predator ? 1 : 0, 0) }, uSkin: { value: new THREE.Vector4(1 / o.tile, o.detail ?? .4, o.rough ?? 0, o.thin ?? 1) } },
    vPars: 'uniform vec4 uHeadZ; varying vec3 vRest; varying vec3 vRestN; varying float vEyeW;',
    vNormal: 'vRestN=objectNormal;',
    vBegin: `vRest=position; vEyeW=0.;
{ float h=bindMatrix[3].x, y=position.y/h; float m=smoothstep(.45,.75,y)*smoothstep(1.35,.8,y)*smoothstep(.02,.22,abs(position.x)/h)*step(position.z,uHeadZ.x); transformed+=normalize(objectNormal+1e-5)*m*h*bindMatrix[3].y*(.6+.4*sin(position.z/h*7.+position.y/h*5.)); } // flesh travels after each footfall
#ifdef USE_SKINNING
{ vec2 e=bindMatrix[2].xy; vEyeW=(abs(skinIndex.x-e.x)<.5||abs(skinIndex.x-e.y)<.5)?skinWeight.x:0.; }
#endif`,
    replace: [...REP, ['#include <skinnormal_vertex>', SKIN_N, 'v']],
    fPars: `varying vec3 vRest; varying vec3 vRestN; varying float vEyeW; uniform mat4 bindMatrix; uniform sampler2D uDetail; uniform vec4 uSkin,uCoA,uCoB,uCoC,uCoD,uEyeC,uEyeD,uHeadZ;
#ifdef PW_ORM
uniform sampler2D uOrm;
#endif`,
    fMap: `
vec4 pI0=bindMatrix[0],pI1=bindMatrix[1],pI2=bindMatrix[2]; float pEye=smoothstep(.45,.55,vEyeW); vec3 pdx=dFdx(vRest),pdy=dFdy(vRest); vec3 pGrad=vec3(0.); float pHt=.62,pWr=.5,pBig=.6;
vec3 pOrm=vec3(1.,.74,.25); float pThin=0.;
#ifdef PW_ORM
pOrm=texture(uOrm,vMapUv).rgb; pThin=pOrm.b*uSkin.w;
#endif
float pN1=pwNoise3(vRest*uSkin.x*.09+pI0.w*7.),pN2=pwNoise3(vRest*uSkin.x*.9+pI0.w*3.);
#ifdef PW_DETAIL
{ vec3 w=abs(normalize(vRestN)); w*=w; w*=w; w/=w.x+w.y+w.z; vec3 q=vRest*uSkin.x; float fade=(1.-pEye)*smoothstep(.028,.007,max(length(pdx),length(pdy))*uSkin.x);
  vec4 a=texture(uDetail,q.zy),b=texture(uDetail,q.xz),c=texture(uDetail,q.xy); vec4 r=w.x>w.y&&w.x>w.z?texture(uDetail,q.zy*.23):w.y>w.z?texture(uDetail,q.xz*.23):texture(uDetail,q.xy*.23);
  float fad2=(1.-pEye)*smoothstep(.045,.012,max(length(pdx),length(pdy))*uSkin.x*.23); vec2 rg=r.rg-.5; vec3 g2=w.x>w.y&&w.x>w.z?vec3(0.,rg.y,rg.x):w.y>w.z?vec3(rg.x,0.,rg.y):vec3(rg.x,rg.y,0.); pBig=mix(.6,r.b,fad2);
  pHt=mix(.62,a.b*w.x+b.b*w.y+c.b*w.z,fade); pWr=mix(.5,r.a,fade); pGrad=g2*uSkin.y*2.4*fad2*(.3+.9*pN1)+(w.x*vec3(0.,a.g-.5,a.r-.5)+w.y*vec3(b.r-.5,0.,b.g-.5)+w.z*vec3(c.r-.5,c.g-.5,0.))*uSkin.y*3.*fade*(.55+.7*pWr); }
#endif`,
    fRough: `
#ifndef PW_ORM
pThin=vColor.a*uSkin.w; diffuseColor.rgb*=.78+.44*pN1;
#else
roughnessFactor=pOrm.g+uSkin.z;
#endif
float pMouth=0.,pTeeth=0.;
{ vec3 t=diffuseColor.rgb; float lum=dot(t,vec3(.21,.72,.07)), hd=smoothstep(uHeadZ.x-.02/uHeadZ.y,uHeadZ.x+.3/uHeadZ.y,vRest.z), red=smoothstep(1.9,2.6,t.r/max(t.g,.004))*smoothstep(.05,.1,t.r); pMouth=red*hd*(1.-pEye); pTeeth=hd*uHeadZ.z*smoothstep(.2,.32,lum)*(1.-pEye)*(1.-red);
  if(uCoA.w>.01){ vec3 n=normalize(vRestN), P=vRest*uHeadZ.y; float hgt=vRest.y/bindMatrix[3].x; float a=pwNoise3(P*.9+pI0.w*11.), b=pwNoise3(P*3.1+pI0.w*5.), up=n.y+(a-.5)*.55+(b-.5)*.22+(hgt-.85)*.35;
    vec3 c=mix(uCoC.rgb,uCoB.rgb,smoothstep(-.85,-.2,up)); c=mix(c,uCoA.rgb,smoothstep(.12,.85,up)); c=mix(c,uCoA.rgb*1.15,smoothstep(.42,.1,hgt)*.55); // dark back, warm flank, pale belly, dark shins
    vec3 Q=vRest*uCoC.w; float m, ty=uCoB.w; if(ty<1.5) m=smoothstep(.18,.62,sin(Q.z*4.4+(a-.5)*5.+Q.y*1.1)*.5+.5-.2+(b-.5)*.75)*smoothstep(-.45,.35,up); else if(ty<2.5) m=smoothstep(.35,.8,sin(Q.z*5.2+(a-.5)*2.6)*.5+.5+(b-.5)*.35)*smoothstep(-.3,.5,up); else if(ty<3.5) m=smoothstep(.5,.66,pwNoise3(Q*2.1+3.)*.7+b*.3)*smoothstep(-.4,.4,up); else m=smoothstep(.09,.02,abs(pwNoise3(Q*1.7+7.)-.5)*abs(pwNoise3(Q*1.7+31.)-.5)*4.+.02*b)*smoothstep(-.5,.2,up)*.8;
    c=mix(c,uCoD.rgb,m*.88); c*=clamp(pow(lum/.07,.72),.38,1.9); float w=uCoA.w*(1.-pEye)*(1.-red)*(1.-pTeeth)*mix(1.,.5,hd)*(1.-smoothstep(.2,.34,lum)*.7); diffuseColor.rgb=mix(t,c,w); } }
#ifdef PW_DETAIL
{ vec3 P=vRest*uHeadZ.y; float s1=abs(pwNoise3(vec3(P.x*.6,P.y*1.1+P.z*.9,P.z*.35)*2.3+pI0.w*53.)-.5), s2=pwNoise3(P*.8+pI0.w*29.); float sc=uEyeD.w*smoothstep(.012,.003,s1)*smoothstep(.66,.74,s2)*(1.-pEye); diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.36,.24,.17),sc*.55); pHt=mix(pHt,.75,sc); }
#endif
{ float ms=uCoD.w*smoothstep(.35,.95,vRestN.y)*smoothstep(.45,.7,pwNoise3(vRest*uHeadZ.y*2.6+pI0.w*17.)+.25*(pN2-.5)); diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.075,.105,.03)*(.6+.8*pN2),ms*(1.-pEye)*.8); }
if(pEye>.01){ vec3 q=vRest-uEyeC.xyz*vec3(sign(vRest.x),1.,1.); q/=max(uEyeC.w,1e-4); float lat=dot(q,normalize(uEyeD.xyz*vec3(sign(vRest.x),1.,1.))); diffuseColor.rgb*=mix(1.,mix(1.9,1.,smoothstep(.93,.97,lat)),smoothstep(.6,.75,lat)*pEye); diffuseColor.rgb*=mix(1.,.28,smoothstep(.05,.62,q.y)*pEye); } // bright iris, lid shadow
diffuseColor.rgb*=mix(1.,.86+.22*pBig,1.-pEye);
diffuseColor.rgb*=mix(pI1.rgb,vec3(1.),pEye)*mix(1.,.86+.26*pN2,1.-pEye);
{ float cav=mix(1.,.62+.5*pHt,1.-pEye); diffuseColor.rgb*=cav*mix(1.,.86+.22*pWr,1.-pEye); roughnessFactor=clamp(roughnessFactor+(.5-pHt)*.22+(.5-pWr)*.12+(pN2-.5)*.14,.22,1.);
  float dust=pI2.w*smoothstep(-.1,.9,vRestN.y)*(.4+.8*pN1); diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.19,.155,.11),dust*.5*(1.-pEye));
  float mudH=pI0.z*(.7+.7*pN1)+(pN2-.5)*.12*pI0.z; float mud=(1.-pEye)*step(.001,pI0.z)*smoothstep(mudH,mudH*.72,vRest.y)*(.55+.45*smoothstep(.3,.6,pN2+.25*(1.-pHt))); diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.07,.052,.035)*(.75+.5*pN2),mud*.85); roughnessFactor=mix(roughnessFactor,.62,mud*.8);
  roughnessFactor=mix(roughnessFactor,.16,max(pMouth*.9,pTeeth*.6)); roughnessFactor=mix(roughnessFactor,.045,pEye); }
float pwWetness=(1.-pEye)*max(pI0.y,smoothstep(.12,-.02,vRest.y-pI1.w)*step(.001,pI1.w)); float pwSkyVis=mix(1.,pOrm.r,.85)*mix(mix(.5,1.,smoothstep(0.,.95*bindMatrix[3].x,vRest.y)),1.,smoothstep(-.5,.45,vRestN.y)); vec3 pwTransColor=diffuseColor.rgb*vec3(1.5,.62,.42)*pThin*(1.-pEye)+vec3(.12,.02,.012)*pMouth;`,
    fEnd: `if(pEye>.3){ vec3 wn=normalize((vec4(normal,0.)*viewMatrix).xyz), vd=normalize(cameraPosition-(cameraPosition+(vec4(-vViewPosition,0.)*viewMatrix).xyz)); float f=.05+.95*pow(1.-max(dot(wn,vd),0.),5.); vec3 hv=normalize(vd+normalize(uSunDir+vec3(0.,.35,0.))); outgoingLight+=pEye*(pwSky(reflect(-vd,wn),1.)*f*.7+pwSky(vec3(0.,1.,0.),5.)*2.2*pow(max(dot(wn,hv),0.),420.)+uSunColor*pwSunVis*.25*pow(max(dot(wn,hv),0.),900.)); }`,
    fNormal: `#ifdef PW_DETAIL
{ vec3 sx=dFdx(-vViewPosition),sy=dFdy(-vViewPosition); vec3 r1=cross(sy,normal),r2=cross(normal,sx); float det=dot(sx,r1)*faceDirection; normal=normalize(abs(det)*normal-sign(det)*(dot(pGrad,pdx)*r1+dot(pGrad,pdy)*r2)); }
#endif`,
  });
  mat.userData.far = far; return mat;
}
