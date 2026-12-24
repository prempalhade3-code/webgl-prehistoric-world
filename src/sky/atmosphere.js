// Physically based clear-sky model (Rayleigh + Mie + ozone, multiple scattering after Hillaire 2020).
// GPU: transmittance LUT, multi-scatter LUT, sky-view LUT (upper hemisphere, horizon-dense). CPU: transmittance() for the key light, same constants.
import * as THREE from 'three';
import { Pass, rt } from './pass.js';
const RG = 6360, RT = 6460, bR = [5.802e-3, 13.558e-3, 33.1e-3], bMs = 3.996e-3, bMa = 4.4e-3, bO = [.65e-3, 1.881e-3, .085e-3];
/** extraterrestrial key-light irradiance in game units, chosen so that a noon sun reaches the ground as about (6.2, 5.4, 4.3) */
export const E0 = [6.62, 6.3, 5.95];
/** sunlight transmittance from altitude h (km) towards elevation sine mu, for aerosol multiplier mie */
export function transmittance(h, mu, mie, out) {
  const r = RG + h, disc = r * r * (mu * mu - 1) + RT * RT, L = -r * mu + Math.sqrt(Math.max(0, disc)), n = 40; let oR = 0, oM = 0, oO = 0, px = 0;
  for (let i = 1; i <= n; i++) { const q = i / n, x = L * q * q, dx = x - px, t = (x + px) * .5; px = x; const y = Math.sqrt(r * r + t * t + 2 * r * t * mu) - RG; if (y < -2) { oM += 40 * dx; continue; } const yy = Math.max(0, y); oR += Math.exp(-yy / 8) * dx; oM += Math.exp(-yy / 1.2) * dx; oO += Math.max(0, 1 - Math.abs(yy - 25) / 15) * dx; }
  for (let c = 0; c < 3; c++) out[c] = Math.exp(-(bR[c] * oR + (bMs + bMa) * mie * oM + bO[c] * oO)); return out;
}
const COMMON = /* glsl */`
const float RG=6360., RT=6460.; const vec3 bR=vec3(5.802,13.558,33.1)*1e-3, bO=vec3(.65,1.881,.085)*1e-3; const float bMs=3.996e-3, bMa=4.4e-3, PI=3.14159265;
uniform float uMie;
void medium(float h,out vec3 sR,out float sM,out vec3 ext){ h=max(h,0.); float dR=exp(-h/8.),dM=exp(-h/1.2)*uMie; sR=bR*dR; sM=bMs*dM; ext=sR+(bMs+bMa)*dM+bO*max(0.,1.-abs(h-25.)/15.); }
float topDist(float h,float mu){ float r=RG+h; return -r*mu+sqrt(max(0.,r*r*mu*mu+(RT-RG-h)*(RT+r))); }
float groundDist(float h,float mu){ float r=RG+h; float c=h*(2.*RG+h), b=r*mu, D=b*b-c; return (mu>=0.||D<0.)?-1.:c/(-b+sqrt(D)); }
float hAt(float h,float mu,float t){ float r=RG+h; float k=t*(t+2.*r*mu); return h+k/(sqrt(r*r+k)+r); }
vec2 trUv(float h,float mu){ float r=RG+h,H=sqrt(RT*RT-RG*RG),rho=sqrt(max(0.,h*(2.*RG+h))); float d=topDist(h,mu),a=RT-r,b=rho+H; return vec2(clamp((d-a)/(b-a),0.,1.),rho/H); }
`;
const TR_USE = /* glsl */`uniform sampler2D tTr; 
vec3 sunTr(float h,float mu){ float r=RG+h; float hz=-sqrt(max(0.,h*(2.*RG+h)))/r; vec3 t=texture(tTr,trUv(h,max(mu,hz))).rgb; return t*smoothstep(-.0048,.0048,mu-hz); }`;
const MS_USE = /* glsl */`uniform sampler2D tMs; vec3 msAt(float h,float mu){ return texture(tMs,vec2(mu*.5+.5,clamp(h/100.,0.,1.))*(23./24.)+.5/24.).rgb; }`;
/** shader access to the finished sky-view LUT. dir.y is clamped to the horizon. needs uSunPos */
export const SKYVIEW_GLSL = /* glsl */`
uniform sampler2D tSky0, tSky1; uniform vec3 uSunPos;
vec2 skyUv(vec3 d){ float el=asin(clamp(d.y,0.,1.)); return vec2(atan(d.z,d.x)*.15915494+.5, sqrt(el*.63661977)*(127./128.)+.5/128.); }
float mieHG(float c,float g){ float g2=g*g; return .0795775*(1.-g2)/pow(max(1.+g2-2.*g*c,1e-4),1.5); }
float miePhase(float c){ return mix(mieHG(c,.80),mieHG(c,.25),.38)*.90+mieHG(c,.965)*.05+mieHG(c,.988)*.05; }
vec3 clearSky(vec3 d){ vec2 u=skyUv(d); return texture(tSky0,u).rgb+texture(tSky1,u).rgb*miePhase(dot(normalize(vec3(d.x,max(d.y,0.),d.z)),uSunPos)); }
`;
export class Atmosphere {
  constructor(r) {
    this.r = r; const s = this.shared = { uMie: { value: 1 } };
    this.tr = rt(192, 48); this.ms = rt(24, 24); this.view = rt(192, 128, { count: 2 }); for (const t of this.view.textures) { t.wrapS = THREE.RepeatWrapping; }
    this.pTr = new Pass(COMMON + `out vec4 o; void main(){ vec2 uv=(vUv*vec2(192,48)-.5)/vec2(191,47); float H=sqrt(RT*RT-RG*RG),rho=H*uv.y,r=sqrt(rho*rho+RG*RG),h=r-RG; float a=RT-r,b=rho+H,d=a+uv.x*(b-a); float mu=d<=0.?1.:clamp((H*H-rho*rho-d*d)/(2.*r*d),-1.,1.);
      vec3 od=vec3(0); float px=0.; for(int i=1;i<=40;i++){ float q=float(i)/40.,x=d*q*q,t=(x+px)*.5; vec3 sR,e; float sM; medium(hAt(h,mu,t),sR,sM,e); od+=e*(x-px); px=x; } o=vec4(exp(-od),1.); }`, { ...s });
    this.pMs = new Pass(COMMON + TR_USE + `out vec4 o; void main(){ vec2 uv=(vUv*24.-.5)/23.; float mus=uv.x*2.-1.,h=max(uv.y*100.,.002); vec3 S=vec3(sqrt(max(0.,1.-mus*mus)),mus,0.); vec3 L=vec3(0),F=vec3(0);
      for(int i=0;i<32;i++){ float z=1.-(float(i)+.5)/16.,ph=float(i)*2.3999632; float sz=sqrt(1.-z*z); vec3 d=vec3(cos(ph)*sz,z,sin(ph)*sz); float gd=groundDist(h,d.y); float D=gd>0.?gd:topDist(h,d.y); vec3 T=vec3(1); float px=0.;
        for(int k=1;k<=14;k++){ float q=float(k)/14.,x=D*q*q,t=(x+px)*.5,dx=x-px; px=x; float y=hAt(h,d.y,t); vec3 sR,e; float sM; medium(y,sR,sM,e); vec3 st=exp(-e*dx); float r=RG+h; float mu=(r*mus+t*dot(d,S))/(RG+y); vec3 sc=sR+sM; vec3 in1=sc*sunTr(y,mu)*.0795775; L+=T*(in1-in1*st)/e; F+=T*(sc-sc*st)/e; T*=st; }
        if(gd>0.){ float r=RG+h; float mu=(r*mus+gd*dot(d,S))/RG; L+=T*.16/PI*max(mu,0.)*sunTr(0.,mu); } }
      L/=32.; F/=32.; o=vec4(L/(1.-F),1.); }`, { ...s, tTr: { value: this.tr.texture } });
    this.pView = new Pass(COMMON + TR_USE + MS_USE + `layout(location=0) out vec4 o0; layout(location=1) out vec4 o1; uniform vec3 uSunPos,uMoonPos,uSunE,uMoonE,uGlow; uniform float uCamH;
      void main(){ float v=max(0.,(vUv.y*128.-.5)/127.); float el=v*v*1.5707963,az=(vUv.x-.5)*6.2831853; vec3 d=vec3(cos(az)*cos(el),sin(el),sin(az)*cos(el)); float h=uCamH; float D=topDist(h,d.y); vec3 T=vec3(1),L=vec3(0),M=vec3(0); float px=0.,r=RG+h; float cs=dot(d,uSunPos),cm=dot(d,uMoonPos); float ps=.0596831*(1.+cs*cs),pm=.0596831*(1.+cm*cm);
        for(int k=1;k<=36;k++){ float q=float(k)/36.,x=D*q*q,t=(x+px)*.5,dx=x-px; px=x; float y=hAt(h,d.y,t); vec3 sR,e; float sM; medium(y,sR,sM,e); vec3 st=exp(-e*dx),w=T*(1.-st)/e; float ms=(r*uSunPos.y+t*cs)/(RG+y),mm=(r*uMoonPos.y+t*cm)/(RG+y); vec3 ts=sunTr(y,ms)*uSunE,tm=sunTr(y,mm)*uMoonE;
          L+=w*(sR*ps*ts+(sR+sM)*msAt(y,ms)*uSunE+sR*pm*tm+sM*tm*.12+(sR+sM)*msAt(y,mm)*uMoonE); M+=w*sM*ts; T*=st; }
        L+=uGlow*(1.+1.4*pow(1.-d.y,4.)); o0=vec4(L,1.); o1=vec4(M,1.); }`, { ...s, tTr: { value: this.tr.texture }, tMs: { value: this.ms.texture }, uSunPos: { value: new THREE.Vector3() }, uMoonPos: { value: new THREE.Vector3() }, uSunE: { value: new THREE.Vector3() }, uMoonE: { value: new THREE.Vector3() }, uGlow: { value: new THREE.Vector3() }, uCamH: { value: .1 } });
    this.lastMie = -1;
  }
  setMie(m) { this.shared.uMie.value = m; }
  updateLuts() { if (Math.abs(this.lastMie - this.shared.uMie.value) < .004) return; this.lastMie = this.shared.uMie.value; this.pTr.render(this.r, this.tr); this.pMs.render(this.r, this.ms); }
  updateView() { this.pView.render(this.r, this.view); }
}
