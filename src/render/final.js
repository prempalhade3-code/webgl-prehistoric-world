// Display pass: sharpening, lens effects, bloom, exposure, filmic tone curve, grade, grain, gameplay effects. Runs at canvas resolution.
import * as THREE from 'three';
import { U } from '../core/globals.js';
import { FullPass, rt, GLSL_COLOR, GLSL_NOISE, GLSL_DEPTH } from './fullpass.js';
const FRAG = `${GLSL_COLOR} ${GLSL_NOISE}
in vec2 vUv; out vec4 o; uniform sampler2D tColor,tBloom; uniform vec2 uOut; uniform float uExp,uTime,uGrainT,uSharp,uBloomK,uBloomN,uGrain,uVig,uNight; uniform vec4 uA,uB; uniform vec3 uDmgDir; // uA damage lowHealth cold sense | uB underwater drops fade focus
vec2 h22(vec2 p){ vec3 q=fract(vec3(p.xyx)*vec3(.1031,.1030,.0973)); q+=dot(q,q.yzx+33.33); return fract((q.xx+q.yz)*q.zy); }
float vn(vec2 p){ vec2 i=floor(p),f=fract(p); f=f*f*(3.-2.*f); return mix(mix(h12(i),h12(i+vec2(1,0)),f.x),mix(h12(i+vec2(0,1)),h12(i+1.),f.x),f.y); }
float fbm(vec2 p){ float a=.5,s=0.; for(int i=0;i<4;i++){ s+=a*vn(p); p=mat2(1.6,1.2,-1.2,1.6)*p; a*=.5; } return s; }
/** water on the lens: beads that swell and evaporate, and runs that slide down. xy = refraction offset, z = coverage */
vec3 drops(vec2 uv,float amt){ vec2 asp=vec2(uOut.x/uOut.y,1.); vec3 r=vec3(0.);
  for(int l=0;l<3;l++){ float sc=l==0?5.:l==1?10.:21.; vec2 p=uv*asp*sc+float(l)*7.3,id=floor(p); vec2 h=h22(id+float(l)*31.); float life=uTime*(.05+.07*h.x)+h.y*9.; vec2 h2=h22(id+floor(life)*3.7+float(l)); float ph=fract(life); if(h2.x>amt*(l==0?.35:.55)) continue;
    vec2 q=fract(p)-.5-(h2-.5)*.45; q.x*=1.+.18*sin(h.x*30.); q.y+=q.x*q.x*.6; float rad=mix(.10,.27,h2.y)*smoothstep(0.,.05,ph)*(1.-smoothstep(.55,1.,ph)*.8); float d=length(q)/max(rad,1e-3); if(d<1.){ float k=sqrt(1.-d*d); r.xy-=q/sc*(.55+1.1*d*d)*2.2*smoothstep(1.,.75,d); r.z=max(r.z,smoothstep(1.,.8,d)); } }
  { vec2 p=uv*asp*vec2(7.,1.); float cx=floor(p.x); vec2 h=h22(vec2(cx,3.)); float sp=.10+.22*h.x; float t=uTime*sp+h.y*7.; float cyc=floor(t); vec2 g=h22(vec2(cx,cyc)); if(g.x<amt*.55-.12){ float y=1.15-fract(t)*1.4-.03*sin(uTime*3.+h.y*20.); float wx=(fract(p.x)-.5-(g.y-.5)*.5)/7.+.004*sin(uv.y*34.+h.x*20.); vec2 q=vec2(wx,uv.y-y); float hd=length(q*vec2(1.,.75))/.016; if(hd<1.){ r.xy-=q*2.4; r.z=1.; } else if(q.y>0.&&q.y<.4){ float w=.0065*(1.-q.y*2.2); float e=abs(wx)/w; if(e<1.){ r.xy-=vec2(wx*1.6,0.); r.z=max(r.z,.6*(1.-e*e)); } } } }
  return r; }
// ---- filmic curve (AgX family: log encoding in a rotated, inset gamut, so bright colours desaturate towards white instead of clipping)
const mat3 AI=mat3(.842479062253094,.0423282422610123,.0423756549057051,.0784335999999992,.878468636469772,.0784336,.0792237451477643,.0791661274605434,.879142973793104),AO=mat3(1.19687900512017,-.0528968517574562,-.0529716355144438,-.0980208811401368,1.15190312990417,-.0980434501171241,-.0990297440797205,-.0989611768448433,1.15107367264116);
vec3 film(vec3 c){ c=AI*max(c,vec3(0.)); c=clamp((log2(max(c,1e-10))+12.47393)/16.5,0.,1.); vec3 x2=c*c,x4=x2*x2; c=15.5*x4*x2-40.14*x4*c+31.96*x4-6.868*x2*c+.4298*x2+.1191*c-.00232; return c; }
void main(){
  vec2 uv=vUv,ce=vUv-.5; float r2=dot(ce,ce); float uw=uB.x;
  if(uw>.001){ uv+=vec2(sin(uv.y*17.+uTime*1.7)+.6*sin(uv.y*39.-uTime*2.3),cos(uv.x*13.+uTime*1.3)+.5*sin(uv.x*31.+uTime*1.9))*.0016*uw*(.4+2.*r2); }
  vec3 dr=vec3(0.); if(uB.y>.003){ dr=drops(vUv,uB.y); uv+=dr.xy; }
  uv=clamp(uv,vec2(.0005),vec2(.9995)); vec2 px=1./uOut; vec3 raw=texture(tColor,uv).rgb; float ke=uExp;
  #define T(c) ((c)*ke/(1.+luma(c)*ke))
  vec3 c=T(raw),n=T(texture(tColor,uv+vec2(0.,px.y)).rgb),s=T(texture(tColor,uv-vec2(0.,px.y)).rgb),e=T(texture(tColor,uv+vec2(px.x,0.)).rgb),w=T(texture(tColor,uv-vec2(px.x,0.)).rgb);
  if(dr.z<.01&&uSharp>0.){ vec3 mn=min(min(n,s),min(e,w)),mx=max(max(n,s),max(e,w)); vec3 lo=min(mn,c)/(4.*mx+1e-4),hi=(1.-max(mx,c))/(4.*mn-4.); vec3 lb=max(-lo,hi); float lobe=max(-.1875,min(max(lb.r,max(lb.g,lb.b)),0.))*uSharp*(1.-uw*.8);
    float nz=abs(.25*luma(n+s+e+w)-luma(c)); nz=clamp(nz/max(luma(mx-mn),1e-3),0.,1.); lobe*=1.-.45*nz; c=max((lobe*(n+s+e+w)+c)/(4.*lobe+1.),vec3(0.)); c=mix(min(c,mx*1.06+.004),c,uNight); } // lone bright pixels (sky pinholes in foliage) are pulled down to their neighbours; stars are spared
  if(dr.z>.01||uw>.01){ vec3 b=(n+s+e+w)*.25; c=mix(c,b,.6*max(dr.z,uw*.7)); }
  if(r2>.14){ vec2 f=ce*smoothstep(.14,.5,r2)*.0026; vec3 a=T(texture(tColor,uv+f).rgb),b=T(texture(tColor,uv-f).rgb); c.r=max(c.r+(a.r-T(raw).r)*.8,0.); c.b=max(c.b+(b.b-T(raw).b)*.8,0.); } // lens fringing, corners only
  c=c/max(1.-luma(c),.002); vec3 bl=texture(tBloom,uv).rgb*uBloomN*ke; float bk=uBloomK*(1.+uw*2.+uB.w*.0); c=mix(c,bl,bk); c+=dr.z*bl*.03;
  float vg=1.-uVig*smoothstep(.06,.72,r2*1.35); c*=vg;
  // --- gameplay effects in scene light
  if(uA.y>.001){ float beat=.5+.5*pow(max(0.,sin(uTime*6.2)),6.); c=mix(c,vec3(luma(c)),uA.y*.62); c*=1.-uA.y*(.35+.35*beat)*smoothstep(.03,.42,r2); }
  if(uA.w>.001){ float l=luma(c); c=mix(c,l*vec3(.92,1.,1.04),uA.w*(.35+.5*smoothstep(.04,.35,r2))); c*=1.-uA.w*.55*smoothstep(.05,.45,r2); }
  if(uA.z>.001){ c*=mix(vec3(1.),vec3(.86,.97,1.10),uA.z); }
  vec3 d=film(c);
  // --- look: contrast around mid grey, soft toe, deep greens, warm highlights
  float l=dot(d,vec3(.2126,.7152,.0722)); d=max(d,0.); d=pow(d,vec3(1.36))*(1.05+.10*smoothstep(.35,.9,l)); d=mix(vec3(dot(d,vec3(.2126,.7152,.0722))),d,mix(1.24,.86,smoothstep(4.,15.,uExp))); /* colour fades as the eye reaches its limit */ d=max(AO*d,vec3(0.));
  l=dot(d,vec3(.2126,.7152,.0722)); float gr=clamp((d.g-max(d.r,d.b))*4.,0.,1.); d=mix(d,d*vec3(.90,.955,.90),gr); // foliage: deeper, less neon
  { float day=1.-uNight,gm=clamp((d.g-max(d.r,d.b))*5.,0.,1.); d=mix(d,mix(d*vec3(.88,.96,1.12),d*vec3(1.13,1.01,.80),smoothstep(.10,.50,l)),gm*day); d*=mix(vec3(.935,1.,1.03),vec3(1.055,1.005,.915),smoothstep(.07,.58,l)); } // cool shade, warm light; greens split into blue-green and gold d+=vec3(.0045,.006,.0075)*(1.-smoothstep(0.,.22,l));
  d=mix(d,vec3(dot(d,vec3(.25,.6,.15)))*vec3(.86,.98,1.16),uNight*.62*(1.-smoothstep(.20,.70,l))); // rod vision at night
  if(uA.x>.001){ float k=smoothstep(.02,.40,r2+.02*vn(vUv*9.+uTime))*uA.x; d=mix(d,d*vec3(.95,.22,.16)+vec3(.10,.004,.0)*k,k*.85); }
  if(uA.z>.001){ float a=atan(ce.y,ce.x); float f=fbm(ce*vec2(uOut.x/uOut.y,1.)*22.)+.55*abs(fbm(ce*61.)-.5)+.3*fbm(vec2(a*7.,r2*5.)); float k=smoothstep(.62-uA.z*.34,.98-uA.z*.2,sqrt(r2)*1.05+(f-.55)*.42)*uA.z; d=mix(d,vec3(.74,.84,.93)*(.45+.55*f),k*.62); }
  float g=h12(gl_FragCoord.xy+vec2(uGrainT*17.3,uGrainT*9.1))+h12(gl_FragCoord.yx+vec2(uGrainT*5.7,uGrainT*23.9))-1.; d+=g*uGrain*(.35+.65*(1.-smoothstep(.0,.8,l)))*(.4+.6*smoothstep(0.,.08,l)); d+=(ign(gl_FragCoord.xy+uGrainT)-.5)/255.;
  o=vec4(clamp(d,0.,1.)*(1.-uB.z),1.); }`;
const DOF = `${GLSL_COLOR} ${GLSL_NOISE} in vec2 vUv; out vec4 o; uniform sampler2D tColor,tZ; uniform vec2 uOut; uniform float uFocus,uK,uMax,uPhase; float coc(float z){ return clamp((z-uFocus)/z*uK,-uMax,uMax); }
void main(){ float z=texture(tZ,vUv).r; float c0=coc(z); vec3 s=texture(tColor,vUv).rgb; float w=1.; float a=ign(gl_FragCoord.xy)*6.2832; float R=uMax; for(int i=1;i<40;i++){ float r=sqrt(float(i)/40.)*R; float t=a+float(i)*2.39996; vec2 q=vUv+vec2(cos(t),sin(t))*r/uOut; float zi=texture(tZ,q).r,ci=coc(zi); float cc=zi>z?min(abs(ci),abs(c0)*1.5):abs(ci); float k=smoothstep(r-1.,r+1.,cc); vec3 v=texture(tColor,q).rgb; s+=min(v,vec3(200.))*k; w+=k; } o=vec4(s/w,1.); }`;
export class Final {
  constructor(S, exposure) {
    this.S = S; this.u = { tColor: { value: null }, tBloom: { value: null }, uOut: S.uOut, uExp: exposure, uTime: U.uTime, uGrainT: { value: 0 }, uSharp: { value: .8 }, uBloomK: { value: .055 }, uBloomN: { value: 1 }, uGrain: { value: .011 }, uVig: { value: .42 }, uNight: { value: 0 }, uA: { value: new THREE.Vector4() }, uB: { value: new THREE.Vector4() }, uDmgDir: { value: new THREE.Vector3() } };
    this.pass = new FullPass(FRAG, this.u); this.dof = new FullPass(DOF, { tColor: { value: null }, tZ: { value: null }, uOut: S.uOut, uFocus: { value: 5 }, uK: { value: 10 }, uMax: { value: 9 }, uPhase: U.uTaaPhase }); this.wet = 0; this.wasUnder = 0; this.fd = 6;
  }
  resize(ow, oh) { this.rtDof?.dispose(); this.rtDof = null; this.ow = ow; this.oh = oh; }
  focus(r, src, z, amount, dist, dt) { if (!this.rtDof) this.rtDof = rt(this.ow, this.oh); this.fd += (dist - this.fd) * (1 - Math.exp(-6 * dt)); const u = this.dof.u; u.tColor.value = src.texture; u.tZ.value = z; u.uFocus.value = this.fd; u.uK.value = 15 * amount * this.oh / 720; u.uMax.value = Math.max(.5, 11 * amount * this.oh / 720); this.dof.render(r, this.rtDof); return this.rtDof; }
  render(r, src, bloom, bn, fx, frame, dt, target = null) {
    const u = this.u; u.tColor.value = src.texture; u.tBloom.value = bloom; u.uBloomN.value = bn; u.uGrainT.value = frame % 61; const uw = fx.underwater; if (this.wasUnder > .5 && uw < .5) this.wet = 1; this.wasUnder = uw; this.wet = Math.max(0, this.wet - dt / 5); const rain = Math.max(0, Math.min(1, U.uRain.value) - .15) / .85 * (fx.shelter ? 1 - fx.shelter : 1) * .42; const want = uw > .5 ? 0 : Math.max(rain, this.wet * .95); this.dr = (this.dr || 0) + (want - (this.dr || 0)) * (1 - Math.exp(-3 * dt)); if (want < .03 && this.dr < .08) this.dr = 0;
    u.uA.value.set(fx.damage, fx.lowHealth, fx.cold, fx.sense); u.uB.value.set(uw, fx.lensWater === false ? 0 : this.dr, fx.fade, fx.focus); this.pass.render(r, target);
  }
}
