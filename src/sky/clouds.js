// Volumetric clouds. Noise is generated on the GPU at start-up. The field is raymarched tile by tile into a hemi-octahedral dome texture (one
// generation = TILES frames); the dome cross-fades between the two last finished generations, advected with the wind, so motion is smooth and noise free.
// The texture stores lighting terms, not colour: r = sunlight scattered (per unit irradiance), g = ambient, b = transmittance, a = mean distance (km).
import * as THREE from 'three';
import { Pass, rt } from './pass.js';
export const PERIOD = 20480;   // metres; the whole cloud field and its shadow map tile with this period
const HASH = /* glsl */`
uvec3 pcg(uvec3 v){ v=v*1664525u+1013904223u; v.x+=v.y*v.z; v.y+=v.z*v.x; v.z+=v.x*v.y; v^=v>>16u; v.x+=v.y*v.z; v.y+=v.z*v.x; v.z+=v.x*v.y; return v; }
vec3 h3(ivec3 p,int n,uint s){ p=((p%n)+n)%n; return vec3(pcg(uvec3(p)+uvec3(s,s*7u,s*13u)))/4294967295.; }
float worley(vec3 u,int n,uint s){ vec3 p=u*float(n); ivec3 i=ivec3(floor(p)); vec3 f=p-vec3(i); float m=9.; for(int z=-1;z<=1;z++)for(int y=-1;y<=1;y++)for(int x=-1;x<=1;x++){ ivec3 o=ivec3(x,y,z); vec3 d=vec3(o)+h3(i+o,n,s)-f; m=min(m,dot(d,d)); } return 1.-min(sqrt(m),1.); }
float gr(ivec3 i,vec3 f,int n,uint s){ return dot(normalize(h3(i,n,s)*2.-1.+1e-4),f); }
float perlin(vec3 u,int n,uint s){ vec3 p=u*float(n); ivec3 i=ivec3(floor(p)); vec3 f=p-vec3(i),w=f*f*f*(f*(f*6.-15.)+10.); ivec2 e=ivec2(0,1); return mix(mix(mix(gr(i,f,n,s),gr(i+e.yxx,f-vec3(1,0,0),n,s),w.x),mix(gr(i+e.xyx,f-vec3(0,1,0),n,s),gr(i+e.yyx,f-vec3(1,1,0),n,s),w.x),w.y),mix(mix(gr(i+e.xxy,f-vec3(0,0,1),n,s),gr(i+e.yxy,f-vec3(1,0,1),n,s),w.x),mix(gr(i+e.xyy,f-vec3(0,1,1),n,s),gr(i+1,f-1.,n,s),w.x),w.y),w.z)*1.5; }
float pfbm(vec3 u,int n,int oct,uint s){ float a=.5,r=0.,k=0.; for(int i=0;i<oct;i++){ r+=a*perlin(u,n,s+uint(i)); k+=a; n*=2; a*=.55; } return r/k; }
float wfbm(vec3 u,int n,uint s){ return worley(u,n,s)*.625+worley(u,n*2,s+1u)*.25+worley(u,n*4,s+2u)*.125; }
float rm(float x,float a,float b,float c,float d){ return c+(x-a)/(b-a)*(d-c); }
`;
export const HEMI = /* glsl */`
vec2 hemiEnc(vec3 d){ d.y=max(d.y,0.); vec2 p=d.xz/(abs(d.x)+abs(d.z)+d.y); return vec2(p.x+p.y,p.x-p.y)*.5+.5; }
vec3 hemiDec(vec2 u){ vec2 e=clamp(u,0.,1.)*2.-1.,p=vec2(e.x+e.y,e.x-e.y)*.5; return normalize(vec3(p.x,max(0.,1.-abs(p.x)-abs(p.y)),p.y)); }
`;
const FIELD = /* glsl */`
uniform sampler3D tNoise; uniform sampler2D tWeather; uniform vec4 uCl0,uCl1,uCW; const float P=${PERIOD}.;
// uCl0 = coverage, type (0 sheet .. 1 cumulus .. 2 cumulonimbus), extinction /m, erosion | uCl1 = base m, thickness m, evolution offset, cirrus | uCW = wind offset xz, top shear xz
float field(vec3 p,float h,float lod,out float edge){
  edge=0.; vec2 q=p.xz-uCW.xy-uCW.zw*h; vec4 w=textureLod(tWeather,q/P,max(0.,lod-1.)); float cov=uCl0.x; float c=clamp((w.r-(1.-cov*1.45))/max(cov*1.45,.10),0.,1.); c=mix(c,1.,smoothstep(.75,1.,cov)*.8); if(c<=0.) return 0.;
  float cu=clamp(uCl0.y,0.,1.), cb=clamp(uCl0.y-1.,0.,1.);
  float topC=(.30+.70*w.g)*mix(min(1.,.25+1.1*c),1.,cb*.6), topS=.42+.42*w.g, top=mix(topS,topC,cu); float hb=h-.07*(w.b-.5)*(1.-cu*.6);
  float grad=smoothstep(0.,mix(.14,.045,cu),hb)*(1.-smoothstep(top*mix(.40,.22,cu),top*1.08,hb)); if(grad<=0.) return 0.;
  float E=grad*mix(min(1.,.45+c*1.4),.10+.92*c*(1.25-.25*c),cu);
  float b=textureLod(tNoise,vec3(q.x,p.y*1.15+uCl1.z,q.y)/5120.,lod).r;
  edge=max(E,.16); return max(0.,b-(1.-E));
}
// boundary displacement by fine billows (tops) / wisps (bases), then a density ramp: soft at the rim, saturated inside
float ramp(float r,float E){ return clamp(r/E*mix(1.3,2.0,clamp(uCl0.y,0.,1.)),0.,1.); }
float detail(float r,float E,vec3 p,float h,float lod){ vec2 q=p.xz-uCW.xy-uCW.zw*h; vec3 u=vec3(q.x+uCl1.z*.8,p.y+uCl1.z*1.7,q.y)/5120.; float e=textureLod(tNoise,u*5.,lod).g*.62+textureLod(tNoise,u.zxy*13.,lod+1.4).g*.38; e=mix(1.-e,e,clamp(h*6.,0.,1.)); return ramp(r-(1.-e)*uCl0.w*mix(.62,.52,h)*min(1.,E*1.6),E); }
`;
const MARCH = HEMI + FIELD + /* glsl */`
uniform sampler2D tPrev,tCirrus; uniform vec3 uCam,uL,uHist; uniform float uSize,uSeed,uBlend; uniform int uSteps; out vec4 o; const float RE=6.36e6;
float hg(float c,float g){ float g2=g*g; return .0795775*(1.-g2)/pow(max(1.+g2-2.*g*c,1e-4),1.5); }
float shell(float dH,float mu){ return dH<=0.?0.:dH*(2.*RE+dH)/(RE*mu+sqrt(RE*RE*mu*mu+dH*(2.*RE+dH))); }
float ign(vec2 p){ return fract(52.9829189*fract(dot(p,vec2(.06711056,.00583715)))); }
float sunOD(vec3 p,float lod){ float s=0.,st=70.,t=0.; for(int i=0;i<4;i++){ vec3 q=p+uL*(t+st*.5); float h=(q.y-uCl1.x)/uCl1.y; if(h>1.) break; float e; if(h>0.){ float r=field(q,h,lod+.3+.45*float(i),e); s+=ramp(r-.24*uCl0.w*e,e)*st; } t+=st; st*=2.3; } return s*uCl0.z; }
void main(){
  vec2 px=gl_FragCoord.xy; float j=ign(px+uSeed*5.588238); vec2 jj=vec2(ign(px.yx+uSeed*3.17+11.),ign(px+uSeed*7.13+37.))-.5; vec3 rd=hemiDec((px+jj*.8)/uSize); float mu=max(rd.y,.0005);
  float base=uCl1.x,thick=uCl1.y; float camH=min(uCam.y,base-20.); float t0=shell(base-camH,mu),t1=shell(base+thick-camH,mu); t1=min(t1,t0+30000.); float S=0.,A=0.,T=1.,D=0.,W=0.;
  float c=dot(rd,uL); float ph0=hg(c,.78)*.62+hg(c,-.18)*.38, ph1=hg(c,.45)*.6+.0795775*.4; float lit=smoothstep(-.12,.05,uL.y); float cone=mix(.0016,.0016,1.);
  if(t0<62000.&&uCl0.x>.004){
    float t=t0,ds=max(42.,t0*.0075); bool fine=false; int miss=0; t+=ds*3.*j;
    for(int i=0;i<uSteps;i++){
      if(t>t1||T<.012) break; ds=max(38.,t*.0075); vec3 p=vec3(uCam.x+rd.x*t,camH+rd.y*t+t*t*(1.-mu*mu)/(2.*RE),uCam.z+rd.z*t); float h=(p.y-base)/thick; float lod=max(0.,log2(t*cone/40.)); float e; float d=h>=0.&&h<=1.?field(p,h,lod,e):0.;
      if(d>0.){ if(!fine){ fine=true; miss=0; t-=ds*2.*(.5+.5*j); if(t<t0) t=t0; continue; }
        d=detail(d,e,p,h,max(0.,log2(t*cone/8.))); 
        if(d>.002){ float sg=d*uCl0.z*mix(.55,1.15,h); float od=sunOD(p,lod); float tr=exp(-sg*ds);
          float thickUp=max(0.,(1.-h))*thick*uCl0.z*.35*uCl0.x;
          float dif=.225/(1.+.30*od); float pw=mix(1.,1.-exp(-(sg*110.+od*.55)),.62*(1.-.75*smoothstep(-.2,.9,c)));
          float J=lit*(dif*pw+ph0*exp(-od)*.62+ph1*exp(-od*.32)*.36);
          float am=(.30+.70*h*h)*mix(1.,1.-exp(-sg*90.-.55),.6)/(1.+.10*thickUp);
          float w=T*(1.-tr); S+=w*J; A+=w*am; D+=w*t; W+=w; T*=tr; }
        t+=ds; miss=0; }
      else { if(fine){ if(++miss>3) fine=false; t+=ds; } else t+=ds*3.; }
    } }
  // cirrus sheet near 9 km, thin forward scattering ice
  if(uCl1.w>.003){ float tc=shell(9200.-camH,mu); if(tc<150000.){ vec2 q=uCam.xz+rd.xz*tc-uCW.xy*1.35; float lo=log2(max(1.,tc*cone/50.)); vec2 a=textureLod(tCirrus,q/33000.,lo).rg; vec2 b=textureLod(tCirrus,q.yx/71000.+.37,max(0.,lo-1.5)).rg; float cv=smoothstep(.62-.55*uCl1.w,1.05-.35*uCl1.w,b.g*.55+a.g*.5);
      float od=(a.r*.8+.2*a.g*a.g)*cv*uCl1.w*1.25/max(.35,sqrt(mu)); od=min(od,1.6); float tr=exp(-od); float J=lit*(hg(c,.72)*.55+hg(c,.05)*.8+.045); float w=T*(1.-tr); S+=w*J*1.3; A+=w*.75; D+=w*min(tc,60000.)*.8; W+=w; T*=tr; } }
  D=W>1e-4?D/W:22000.; vec4 n=vec4(S,A,T,D*.001);
  if(uBlend<1.){ vec3 v=rd*D+uHist; vec4 hs=textureLod(tPrev,hemiEnc(v),0.); n=mix(hs,n,uBlend); }
  o=n;
}`;
/** display side: cross-fade of two generations with wind + camera reprojection, and compositing over a sky colour */
export const CLOUD_GLSL = HEMI + /* glsl */`
uniform sampler2D tClA,tClB,tAmb; uniform vec3 uOffA,uOffB,uCloudSun; uniform vec4 uDeck; uniform float uClMix; uniform vec4 uFlash[3];
vec4 cloudAt(vec3 d){ vec3 e=vec3(d.x,max(d.y,.0004),d.z); float D=max(texture(tClB,hemiEnc(e)).a*1000.,800.); return mix(texture(tClA,hemiEnc(e*D+uOffA)),texture(tClB,hemiEnc(e*D+uOffB)),uClMix); }
// uDeck: x = overcast 0..1, y = haze extinction per km, z = cloud darkness, w = ash tint
vec3 airUnderDeck(vec3 sky){ vec3 dk=texelFetch(tAmb,ivec2(2,0),0).rgb; return mix(sky,dk*mix(vec3(1.),vec3(1.12,.94,.76),uDeck.w),uDeck.x*.94); }
vec3 cloudCol(vec4 c,vec3 d){ vec3 up=texelFetch(tAmb,ivec2(0,0),0).rgb, lo=texelFetch(tAmb,ivec2(1,0),0).rgb; vec3 r=c.x*uCloudSun+c.y*mix(lo,up,.6)*1.05+(1.-c.z)*lo*.10; r*=uDeck.z; r=mix(r,dot(r,vec3(.3,.5,.2))*vec3(1.,.86,.72)*.72,uDeck.w);
  for(int i=0;i<3;i++) if(uFlash[i].w>0.){ float k=max(0.,dot(d,uFlash[i].xyz)); r+=vec3(.78,.84,1.)*uFlash[i].w*(1.-c.z)*(pow(k,60.)*2.2+pow(k,9.)*.55+.05)*(.35+c.y); } return r; }
vec3 addClouds(vec3 sky,vec4 c,vec3 d){ float a=exp(-max(0.,c.w-1.)*uDeck.y); vec3 air=airUnderDeck(sky); return mix(sky,air,uDeck.x)*c.z+mix(air*(1.-c.z),cloudCol(c,d),a); }
`;
export class Clouds {
  constructor(r, quality) { this.r = r; this.q = quality; this.wind = new THREE.Vector2(); this.evo = 0; this.gen = []; this.tile = 0; this.seed = 1; this.first = true; }
  async init(tick) {
    const r = this.r, N = 128; this.noise = new THREE.WebGL3DRenderTarget(N, N, N, { format: THREE.RGFormat, type: THREE.UnsignedByteType, minFilter: THREE.LinearMipmapLinearFilter, magFilter: THREE.LinearFilter, wrapS: THREE.RepeatWrapping, wrapT: THREE.RepeatWrapping, depthBuffer: false, generateMipmaps: false }); const nt = this.noise.texture; nt.wrapR = THREE.RepeatWrapping;
    const pn = new Pass(HASH + `uniform float uZ; uniform vec2 uN; out vec4 o; void main(){ vec3 u=vec3(vUv,uZ); float pf=pfbm(u,4,5,3u)*.5+.5; pf=mix(1.,pf,.55); pf=abs(pf*2.-1.); float w=wfbm(u,4,21u); float pw=rm(pf,0.,1.,w,1.); float wf=worley(u,8,41u)*.5+worley(u,16,42u)*.3+worley(u,32,43u)*.2; float b=pw*.42+wf*.58; b=clamp((b-uN.x)/uN.y,0.,1.);
      float det=worley(u,8,61u)*.52+worley(u,16,62u)*.30+worley(u,32,63u)*.18; det=clamp((det-.18)/.62,0.,1.); o=vec4(b,det,0.,1.); }`, { uZ: { value: 0 }, uN: { value: new THREE.Vector2(.40, .36) } });
    for (let z = 0; z < N; z++) { pn.u.uZ.value = (z + .5) / N; if (z === N - 1) nt.generateMipmaps = true; pn.render(r, this.noise, z); if (z % 32 === 31) await tick(); } nt.generateMipmaps = false;
    // weather map: r = coverage rank (histogram equalised so that coverage == covered area), g = tower height, b = base undulation, a = spare
    const M = 512, wt = rt(M, M, { type: THREE.UnsignedByteType }); const pw = new Pass(HASH + `out vec4 o;
      float blobs(vec2 u,int n,uint s){ vec2 p=u*float(n); ivec2 i=ivec2(floor(p)); vec2 f=p-vec2(i); float a=0.; for(int y=-2;y<=2;y++)for(int x=-2;x<=2;x++){ vec3 h=h3(ivec3(i+ivec2(x,y),0),n,s); vec2 d=vec2(x,y)+h.xy-f; float r=.35+1.05*h.z*h.z; float k=max(0.,1.-dot(d,d)/(r*r)); a+=k*k*(.45+.55*h.z)*(1.-a*.35); } return a; }
      void main(){ vec3 u=vec3(vUv,.5); vec2 wp=vec2(pfbm(vec3(vUv,.13),6,4,5u),pfbm(vec3(vUv,.71),6,4,9u)); vec2 q=vUv+wp*.034+vec2(pfbm(vec3(vUv,.44),26,3,6u),pfbm(vec3(vUv,.88),26,3,8u))*.010; float cl=pfbm(vec3(vUv,.31),3,3,15u); float b=blobs(q,9,31u)*.56+blobs(q+.013,21,33u)*.46*(1.+1.3*cl); float fb=pfbm(vec3(q,.5),18,5,55u);
      float c=b*(.75+.9*cl)+fb*.24+cl*.22; o=vec4(clamp(c*.55+.28,0.,1.),clamp(.5+.75*pfbm(vec3(vUv,.21),7,3,71u)+.35*cl,0.,1.),clamp(.5+.8*pfbm(vec3(vUv,.57),20,4,77u),0.,1.),clamp(.5+pfbm(vec3(vUv,.9),4,3,79u),0.,1.)); }`); pw.render(r, wt);
    const px = new Uint8Array(M * M * 4); r.readRenderTargetPixels(wt, 0, 0, M, M, px); const H = new Uint32Array(256); for (let i = 0; i < px.length; i += 4) H[px[i]]++; let s = 0; const lut = H.map((v) => { const a = s + v * .5; s += v; return Math.round(a / (M * M) * 255); }); for (let i = 0; i < px.length; i += 4) px[i] = lut[px[i]]; wt.dispose();
    const w = this.weather = new THREE.DataTexture(px, M, M, THREE.RGBAFormat, THREE.UnsignedByteType); w.wrapS = w.wrapT = THREE.RepeatWrapping; w.magFilter = THREE.LinearFilter; w.minFilter = THREE.LinearMipmapLinearFilter; w.generateMipmaps = true; w.needsUpdate = true; await tick();
    this.cirrus = rt(1024, 1024, { type: THREE.UnsignedByteType, format: THREE.RGFormat, generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter, wrapS: THREE.RepeatWrapping, wrapT: THREE.RepeatWrapping });
    new Pass(HASH + `out vec4 o; float an(vec2 u,int nx,int ny,uint s){ vec2 p=u*vec2(nx,ny); ivec2 i=ivec2(floor(p)); vec2 f=p-vec2(i); f=f*f*(3.-2.*f); 
      #define HH(a,b) h3(ivec3(((i.x+a)%nx+nx)%nx,((i.y+b)%ny+ny)%ny,3),100000,s).x
      return mix(mix(HH(0,0),HH(1,0),f.x),mix(HH(0,1),HH(1,1),f.x),f.y); }
      void main(){ vec2 w1=vec2(pfbm(vec3(vUv,.2),3,4,7u),pfbm(vec3(vUv,.6),3,4,8u)); vec2 w2=vec2(pfbm(vec3(vUv+w1*.05,.33),9,3,17u),pfbm(vec3(vUv,.83),9,3,18u)); vec2 q=vUv+w1*vec2(.14,.045)+w2*vec2(.016,.005);
      float f=an(q,6,38,1u)*.36+an(q+.03,9,86,2u)*.27+an(q,17,190,3u)*.2+an(q+.01,34,380,4u)*.17; float body=pfbm(vec3(q*vec2(1.),.4),6,4,28u)*.5+.5; float fil=smoothstep(.34,.80,f*.72+body*.42-.02); fil*=fil*.75+.25; float mask=pfbm(vec3(vUv,.77),4,4,38u)*.5+.5; o=vec4(fil,clamp((mask-.22)*1.75,0.,1.),0.,1.); }`).render(r, this.cirrus);
    this.sh = rt(512, 512, { type: THREE.HalfFloatType, format: THREE.RedFormat, wrapS: THREE.RepeatWrapping, wrapT: THREE.RepeatWrapping, generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter });
    const F = this.fu = { tNoise: { value: nt }, tWeather: { value: w }, uCl0: { value: new THREE.Vector4(.3, 1, .04, .4) }, uCl1: { value: new THREE.Vector4(1700, 1300, 0, .3) }, uCW: { value: new THREE.Vector4() } }, L = { value: new THREE.Vector3(0, 1, 0) };
    this.pMarch = new Pass(MARCH, { ...F, tPrev: { value: null }, tCirrus: { value: this.cirrus.texture }, uCam: { value: new THREE.Vector3() }, uL: L, uHist: { value: new THREE.Vector3() }, uSize: { value: 1024 }, uSeed: { value: 0 }, uBlend: { value: 1 }, uSteps: { value: 64 } });
    this.pShadow = new Pass(FIELD + `uniform vec3 uL; uniform float uFlat; out vec4 o; void main(){ vec3 L=normalize(vec3(uL.x,max(uL.y,.14),uL.z)); vec2 g=vUv*P+uCW.xy; float s=0.,e; for(int i=0;i<8;i++){ float h=(float(i)+.5)/8.; float y=uCl1.x+h*uCl1.y; vec3 p=vec3(g.x+L.x*(y-120.)/L.y,y,g.y+L.z*(y-120.)/L.y); float r=field(p,h,.6,e); s+=ramp(r-.24*uCl0.w*e,e); } float od=s*uCl1.y/8./L.y*uCl0.z; float t=.15+.85*exp(-od*.30); o=vec4(mix(t,1.,uFlat)); }`, { ...F, uL: L, uFlat: { value: 0 } });
    this.disp = { tClA: { value: null }, tClB: { value: null }, uOffA: { value: new THREE.Vector3() }, uOffB: { value: new THREE.Vector3() }, uClMix: { value: 1 } }; this.resize();
  }
  resize() { const s = { low: 512, medium: 768, high: 1280, ultra: 1536 }[this.q.name] || 1280; if (this.size === s) return; this.size = s; for (const g of this.gen) g.t.dispose(); this.gen = [0, 1, 2].map(() => ({ t: rt(s, s), wx: 0, wz: 0, cam: new THREE.Vector3() })); this.gx = 8; this.gy = 4; this.nt = 32; this.first = true; }
  /** p = weather parameters. L = key light direction. returns nothing; call once per frame before the dome is drawn */
  update(p, L, cam, dt, wind) {
    this.wind.x += wind.x * p.cloudSpeed * dt; this.wind.y += wind.z * p.cloudSpeed * dt; this.evo += dt * p.evolve; const u = this.fu; u.uCl0.value.set(p.cover, p.type, p.ext, p.erode); u.uCl1.value.set(p.base, p.thick, this.evo, p.cirrus);
    const m = this.pMarch, G = this.gen; if (this.first || this.jump) { const k = this.first || this.jump === 2 ? 3 : 2; this.first = false; this.jump = 0; for (let i = 0; i < k; i++) { this.begin(p, L, cam, i > 0); while (this.tile < this.nt) this.step(); this.finish(); } this.begin(p, L, cam, true); this.shadow(p, L, cam); }
    if (this.odd = !this.odd) this.step(); if (this.tile >= this.nt) { this.finish(); this.begin(p, L, cam, true); this.shadowDue = true; } else if (this.shadowDue && this.tile === 5) { this.shadowDue = false; this.shadow(p, L, cam); }
    const d = this.disp, off = (g, o) => o.set(cam.x - g.cam.x - (this.wind.x - g.wx), cam.y - g.cam.y, cam.z - g.cam.z - (this.wind.y - g.wz)); d.tClA.value = G[0].t.texture; d.tClB.value = G[1].t.texture; off(G[0], d.uOffA.value); off(G[1], d.uOffB.value); d.uClMix.value = Math.max(0, this.tile - (this.odd ? .5 : 0)) / this.nt;
    if (off(G[1], this._o ||= new THREE.Vector3()).length() > 900) this.jump = 1;
    this.shOff = { x: -((this.wind.x / PERIOD) % 1), z: -((this.wind.y / PERIOD) % 1) };
  }
  begin(p, L, cam, hist) { const g = this.gen[2], h = this.gen[1], u = this.pMarch.u; g.wx = this.wind.x; g.wz = this.wind.y; g.cam.copy(cam); u.uCW.value.set(this.wind.x, this.wind.y, p.windDir.x * p.shear, p.windDir.z * p.shear); this.cw = u.uCW.value.clone(); this.cl1 = u.uCl1.value.clone(); this.cl0 = u.uCl0.value.clone(); u.uL.value.copy(L); u.uCam.value.copy(cam); u.uSize.value = this.size; u.uSeed.value = this.seed = (this.seed + 1) % 61; u.uSteps.value = this.q.get('cloud.steps') * 2 + 8; u.uBlend.value = hist ? .42 : 1; u.tPrev.value = h.t.texture; u.uHist.value.set(cam.x - h.cam.x - (g.wx - h.wx), cam.y - h.cam.y, cam.z - h.cam.z - (g.wz - h.wz)); this.tile = 0; }
  step() { const g = this.gen[2], k = this.tile++, sx = this.size / this.gx, sy = this.size / this.gy, u = this.fu; u.uCW.value.copy(this.cw); u.uCl0.value.copy(this.cl0); u.uCl1.value.copy(this.cl1); const order = (k * 13) % this.nt; g.t.scissorTest = true; g.t.scissor.set((order % this.gx) * sx, Math.floor(order / this.gx) * sy, sx, sy); this.pMarch.render(this.r, g.t); }
  finish() { const G = this.gen, a = G[0]; G[0] = G[1]; G[1] = G[2]; G[2] = a; }
  shadow(p, L) { const u = this.pShadow.u; u.uFlat.value = p.deck; this.pShadow.render(this.r, this.sh); }
}
