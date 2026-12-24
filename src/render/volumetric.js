// Sun shafts. pwAtmos already adds the un-shadowed sun in-scatter of haze + mist; this pass marches the same medium through the shadow cascades
// and returns the fraction that must be REMOVED where the air is in shade, plus light caught by humid forest air that the analytic fog does not contain.
// Output RG16F: r = signed scalar to multiply with uSunColor, g = fraction of the ambient fog that the canopy hides.
import * as THREE from 'three';
import { U } from '../core/globals.js';
import { FullPass, rt, GLSL_DEPTH, GLSL_NOISE } from './fullpass.js';
export const GLSL_FOG = `uniform vec4 uFog; uniform float uMistBase; float fogOD(float camY,float dy,float dist,float dens,float H,float base){ float a=exp(-clamp((camY-base)/H,-3.,40.)); float t=dy/H; float k=abs(t)>1e-3?(1.-exp(-clamp(t,-8.,60.)))/t:1.; return dens*a*k*dist; }`;
const FRAG = (N, clouds) => `
#define STEPS ${N}
${GLSL_DEPTH} ${GLSL_NOISE} ${GLSL_FOG}
uniform sampler2D tHZ,uCloudShadow,uMaskA; uniform sampler2DShadow tShadow; uniform mat4 uCsmMat[4],uView2W; uniform vec4 uCsmInfo,uCloudShadowXf; uniform vec3 uCam,uVol; uniform vec2 uFull; uniform ivec2 uOff; uniform float uPhase,uRange,uWorldSize; uniform vec3 uSunDir; uniform vec2 uFogSun; out vec4 o; float hg(float c,float g){ float g2=g*g; return (1.-g2)/(12.5663706*pow(max(1.+g2-2.*g*c,1e-4),1.5)); }
float vis(vec3 w){ int n=int(uCsmInfo.y); for(int i=0;i<n;i++){ vec3 p=(uCsmMat[i]*vec4(w,1.)).xyz; vec2 c=vec2(i==1||i==3?.5:0.,i>=2?.5:0.); if(all(greaterThan(p.xy,c+.003))&&all(lessThan(p.xy,c+.497))&&p.z>0.&&p.z<1.) return mix(1.,texture(tShadow,p),uCsmInfo.z); } return 1.; }
void main(){ ivec2 h=ivec2(gl_FragCoord.xy); float V=texelFetch(tHZ,h,0).r; vec3 q=viewPos((vec2(h*2+uOff)+.5)/uFull,V); float D=length(q); vec3 d=mat3(uView2W)*(q/D); float tm=min(D,uRange);
  float n=ign(gl_FragCoord.xy+5.588238*uPhase); float s=0.,wetS=0.,wetA=0.,hid=0.,wsum=0.; float t0=0.,T0=1.; float cs=1.;
  for(int i=0;i<STEPS;i++){ float f=float(i+1)/float(STEPS); float t1=tm*f*sqrt(f); float od=1.2*fogOD(uCam.y,d.y*t1,t1,uFog.x,uFog.y,0.)+.7*fogOD(uCam.y,d.y*t1,t1,uFog.z,uFog.w,uMistBase); float T1=exp(-od);
    vec3 w=uCam+d*mix(t0,t1,n); float v=vis(w);
#if ${clouds}
    v*=texture(uCloudShadow,w.xz*uCloudShadowXf.x+uCloudShadowXf.zw).r;
#endif
    float F=textureLod(uMaskA,w.xz/uWorldSize+.5,1.).r; float wet=(uVol.x+uVol.y*F*F)*(t1-t0)*T1; s+=(T0-T1)*(v-1.); wetS+=wet*v; wetA+=wet; float k=T0-T1; hid+=k*F*F*(1.-v*.35); wsum+=k; t0=t1; T0=T1; }
  float tail=0.; if(D>tm){ float od=1.2*fogOD(uCam.y,d.y*D,D,uFog.x,uFog.y,0.)+.7*fogOD(uCam.y,d.y*D,D,uFog.z,uFog.w,uMistBase); tail=max(T0-exp(-od),0.); }
  float mu=dot(d,uSunDir); wetS*=wetS/(wetS+.30*wetA+1e-5)*mix(.35,1.,smoothstep(.02,.32,uSunDir.y)); s=s*uFogSun.x*hg(mu,uFogSun.y)+wetS*(.95*hg(mu,.66)+.40*hg(mu,.15)); o=vec4(s*smoothstep(-.06,.12,uSunDir.y),hid/max(wsum+tail,1e-4),0.,1.); }`;
const FILTER = `${GLSL_DEPTH} uniform sampler2D tVol,tHZ,tHist; uniform mat4 uReproj; uniform vec2 uFull; uniform ivec2 uOff; uniform float uBlend; out vec4 o;
void main(){ ivec2 h=ivec2(gl_FragCoord.xy),M=textureSize(tHZ,0)-1; float z=texelFetch(tHZ,h,0).r; vec2 s=vec2(0.),m2=vec2(0.),mn=vec2(9.),mx=vec2(-9.); float w=0.,tol=z*.06+.4;
  for(int y=-1;y<=2;y++) for(int x=-1;x<=2;x++){ ivec2 q=clamp(h+ivec2(x,y),ivec2(0),M); vec2 c=texelFetch(tVol,q,0).rg; float k=max(0.,1.-abs(texelFetch(tHZ,q,0).r-z)/tol)+1e-3; s+=c*k; m2+=c*c*k; w+=k; }
  s/=w; vec2 sd=sqrt(max(m2/w-s*s,0.)); vec2 r=s; vec2 uv=(vec2(h*2+uOff)+.5)/uFull; vec4 p=uReproj*vec4(viewPos(uv,min(z,60.)),1.); vec2 pu=p.xy/p.w*.5+.5;
  if(uBlend<1.&&p.w>0.&&all(greaterThan(pu,vec2(0.)))&&all(lessThan(pu,vec2(1.)))){ vec2 hs=texture(tHist,pu).rg; hs=clamp(hs,s-sd*1.25-1e-4,s+sd*1.25+1e-4); r=mix(hs,s,uBlend); }
  o=vec4(r,0.,1.); }`;
export class Volumetric {
  constructor(S) {
    this.S = S; this.vol = new THREE.Vector3(.00005, .0032, 0); const u = this.u = { tHZ: { value: null }, tShadow: { value: null }, uOff: S.uOff, uFull: S.uFull, uLin: S.uLin, uInfo: S.uInfo, uView2W: S.uView2W, uCam: S.uCam, uPhase: U.uTaaPhase, uRange: { value: 260 }, uVol: { value: this.vol } };
    for (const k of ['uCloudShadow', 'uCloudShadowXf', 'uMaskA', 'uCsmMat', 'uCsmInfo', 'uFog', 'uMistBase', 'uWorldSize', 'uSunDir', 'uFogSun']) u[k] = U[k];
    this.lo = new FullPass(FRAG(6, 0), u); this.hi = new FullPass(FRAG(12, 1), u);
    this.filter = new FullPass(FILTER, { tVol: { value: null }, tHZ: { value: null }, tHist: { value: null }, uReproj: S.uReproj, uFull: S.uFull, uOff: S.uOff, uLin: S.uLin, uInfo: S.uInfo, uBlend: { value: 1 } }); this.i = 0; this.fresh = true;
  }
  resize(hw, hh) { for (const k of ['a', 'h0', 'h1']) this[k]?.dispose(); const o = { format: THREE.RGFormat }; this.a = rt(hw, hh, o); this.h0 = rt(hw, hh, o); this.h1 = rt(hw, hh, o); this.fresh = true; }
  render(r, hz, shadowTex, q, temporal) {
    this.u.tHZ.value = hz.texture; this.u.tShadow.value = shadowTex; if (q > 1 || this.fresh || !temporal || (this.n = (this.n || 0) + 1) & 1) (q > 1 ? this.hi : this.lo).render(r, this.a);   // Medium marches every second frame; the filter below still reprojects every frame
    const out = this.i ? this.h0 : this.h1, prev = this.i ? this.h1 : this.h0; this.i ^= 1; const f = this.filter.u; f.tVol.value = this.a.texture; f.tHZ.value = hz.texture; f.tHist.value = prev.texture; f.uBlend.value = this.fresh || !temporal ? 1 : .12; this.fresh = false; this.filter.render(r, out); return this.last = out;
  }
}
