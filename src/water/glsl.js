// Shared GLSL of the water system. WATER_COMMON: fields, optics, waves (vertex + fragment). SHEET_VERT / RIVER_VERT + WATER_FRAG: the surface material.
import { GLSL_HEIGHT } from '../world/worldmap.js';
import { LA, LB, CHOP } from './waves.js';
export const SIM_N = 320, SIM_CELL = .15;
export const WATER_COMMON = /* glsl */`
uniform highp usampler2D uLevelTex; uniform vec2 uWaterRange; uniform sampler2D uFields, uType; uniform vec4 uAmp, uDrift; uniform sampler2D uSim; uniform vec4 uSimXf; uniform float uFlowT;
#define LA ${LA}.
#define LB ${LB}.
#define CHOP ${CHOP}
float waLevel(vec2 xz){ ivec2 p=ivec2(mod(floor((xz+4096.)/8.),2048.)); p=ivec2(p.x>=1024?2047-p.x:p.x,p.y>=1024?2047-p.y:p.y); return (float(texelFetch(uLevelTex,p,0).r)-1.)*uWaterRange.x+uWaterRange.y; }
/** wave amplitudes at a point: x band A rms height (m), y band B rms slope, z ripple rms slope */
vec3 waAmp(float sea,float ex,float sd){ float a=mix(uAmp.y*ex*ex,uAmp.x*smoothstep(.12,.7,ex),sea)*smoothstep(0.,mix(16.,80.,sea),sd); return vec3(a,uAmp.z*(.22+.78*ex)*mix(.25,1.,smoothstep(0.,14.,sd)),uAmp.w*(.35+.65*ex)); }
float waSea(float lv){ return 1.-smoothstep(.03,.4,abs(lv)); }
/** breaking waves driven by distance to shore: x height, y foam, z water-line lift */
vec3 waSurf(vec2 xz,float sd,float ex){
  if(sd>95.||sd<-16.) return vec3(0); float d=max(sd,-14.); float e=smoothstep(.10,.55,ex)*(.55+.45*uAmp.x/.3);
  float ph=log(1.+d/50.)/.105+uTime/6.2+1.5*pwNoise(xz*.011)+.40*pwNoise(xz*.047+9.); float id=floor(ph),s=ph-id;
  float a=.35+.65*pwNoise(xz*.017+id*17.31); float fr=mix(.34,.10,smoothstep(46.,9.,d));
  float pr=smoothstep(.5-fr,.5,s)*(1.-smoothstep(.5,1.,s)); float am=smoothstep(92.,34.,d)*mix(.30,1.,smoothstep(0.,20.,d))*smoothstep(-9.,-1.,d)*.95;
  float br=smoothstep(26.,14.,d+9.*(1.-a)); float ft=smoothstep(.5-fr*.85,.5-fr*.25,s)*pow(1.-smoothstep(.47,1.02,s),1.6);
  float lift=(.10+.42*a*pow(.5+.5*sin(6.2831853*(ph-.32)),1.7))*smoothstep(16.,0.,d);
  return vec3(pr*a*am,br*ft*(.55+.6*a),lift)*e; }
float waSimMask(vec2 u){ vec2 q=abs(u-.5); return smoothstep(.5,.44,max(q.x,q.y)); }
float waSimH(vec2 xz){ vec2 u=(xz-uSimXf.xy)*uSimXf.z; if(any(lessThan(u,vec2(0)))||any(greaterThan(u,vec2(1)))) return 0.; return textureLod(uSim,u,0.).r*waSimMask(u); }
/** standing riffles of a stream in stream coordinates: s along, c across */
float waRiff(vec2 q,float t){ float a=pwNoise(q*vec2(.62,.9)+vec2(.06*sin(t*1.9),.05*sin(t*1.3+2.))); float b=pwNoise(q*vec2(1.7,1.35)+vec2(.10*sin(t*3.1+q.y),.09*sin(t*2.3))+7.); float c=pwNoise(vec2(q.x*.8-t*1.1,q.y*1.1)+31.); return (a-.5)*1.1+(b-.5)*.55+(c-.5)*.45; }
`;
const VOUT = `varying vec3 vW, vUp; varying vec4 vA; varying float vZ, vGu;`;   // vUp: zenith sky light, vGu: gust (both vary slowly, so per vertex)
export const SHEET_VERT = /* glsl */`
precision highp usampler2D;
#include <pw_common>
${WATER_COMMON}
uniform sampler2D uDispA, uDispB; attribute vec4 iNode; ${VOUT} varying vec4 vB;
void main(){
  vec2 g=position.xz*16.; float cell=iNode.z/16.; vec2 p=iNode.xy+position.xz*iNode.z; float lv=waLevel(p); float d=length(vec3(p.x-cameraPosition.x,cameraPosition.y-lv,p.y-cameraPosition.z)); float k=clamp((d/iNode.w-.8)*5.,0.,1.);
  p-=mod(g,2.)*cell*k; lv=waLevel(p); vec4 f=textureLod(uFields,p/8192.+.5,0.); float ex=textureLod(uType,p/8192.+.5,0.).a, sea=waSea(lv); vec3 am=waAmp(sea,ex,f.x); float e=cell*(1.+k); vec3 q=vec3(p.x,lv,p.y);
  if(am.x>.002){ vec3 D=textureLod(uDispA,p/LA,log2(max(e*128./LA,1.))).xyz*am.x; q+=vec3(D.y*CHOP,D.x,D.z*CHOP); }
  if(e<4.){ vec3 D=textureLod(uDispB,p/LB,log2(max(e*128./LB,1.))).xyz*am.y*smoothstep(4.,1.,e); q+=vec3(D.y*CHOP,D.x,D.z*CHOP); q.y+=waSimH(p)*smoothstep(3.,.8,e); }
  vec3 su=sea>.5?waSurf(p,f.x,ex):vec3(0); q.y+=su.x+su.z; q.xz+=f.yz*su.x*1.6;
  vW=q; vA=vec4(p,lv,f.x); vB=vec4(su,q.y-lv); vec4 mv=viewMatrix*vec4(q,1.); vZ=-mv.z; vUp=pwSky(vec3(0.,1.,0.),5.); vGu=clamp(pwGust(vA.xy)*1.15,0.,1.3); gl_Position=projectionMatrix*mv; }`;
export const RIVER_VERT = /* glsl */`
precision highp usampler2D;
#include <pw_common>
${WATER_COMMON}
attribute vec4 aS, aT; attribute vec3 aW; ${VOUT} varying vec4 vS, vT; varying vec4 vR;
void main(){ // aS: along m, across m, travel time s, speed | aT: tangent xz, grade, lake fade | aW: half width, edge 0..1, plunge-pool foam
  vec3 q=position; float near=1.-smoothstep(60.,140.,distance(cameraPosition,q)); vec2 sl=vec2(0); float r=0.; float rapid=smoothstep(1.1,4.2,aS.w), mid=1.-pow(min(abs(aS.y)/max(aW.x,.5),1.),2.);
  if(near>0.){ float a=(.012+.13*rapid+.22*smoothstep(.12,.5,-aT.z))*mid*near*(1.-aT.w); vec2 u=vec2(aS.x,aS.y+aS.x*.13); r=waRiff(u,uTime)*a; sl=vec2(waRiff(u+vec2(.25,0.),uTime)*a-r,waRiff(u+vec2(0.,.25),uTime)*a-r)*4.; q.y+=r+waSimH(q.xz)*near; }
  vW=q; vA=vec4(q.xz,position.y,aW.z); vS=aS; vT=aT; vR=vec4(sl,aW.xy); vec4 mv=viewMatrix*vec4(q,1.); vZ=-mv.z; vUp=pwSky(vec3(0.,1.,0.),5.); vGu=clamp(pwGust(vA.xy)*1.15,0.,1.3); gl_Position=projectionMatrix*mv; }`;

/** light transport shared by the surface, underwater fog and falls */
export const OPTICS = /* glsl */`
/** ty = tannin, silt, algae ; returns extinction /m and the diffuse reflectance of an infinitely deep body */
void waMedium(vec4 ty,float sea,out vec3 sig,out vec3 rinf){
  sig=vec3(.36,.072,.046); rinf=vec3(.0045,.026,.036);
  rinf=mix(rinf,vec3(.0022,.0165,.040),sea*.9); sig=mix(sig,vec3(.42,.085,.052),sea);
  sig=mix(sig,vec3(.10,.10,.10),ty.r*.8)+ty.r*vec3(.16,.62,1.75); rinf=mix(rinf,vec3(.0135,.0072,.0020),min(1.,ty.r*1.25));
  sig+=ty.g*vec3(.95,1.25,1.95); rinf=mix(rinf,vec3(.098,.071,.040),min(1.,ty.g*1.1));
  sig+=ty.b*vec3(1.35,1.0,2.1); rinf=mix(rinf,vec3(.021,.030,.0085),min(1.,ty.b)); }
float waMu(float c){ return sqrt(1.-(1.-c*c)*.5654); }            // cosine after refraction into water
vec3 waSkyUp(){ return pwSky(vec3(0.,1.,0.),5.); }
/** radiance scattered towards an eye inside the water, looking along d */
vec3 waFog(vec3 d,vec3 rinf,vec3 Ed){ vec3 L=-refract(-uSunDir,vec3(0.,1.,0.),.7502); float mu=max(dot(d,L),0.); return rinf*Ed*(.34+.62*smoothstep(-.8,.95,d.y)+1.5*pow(mu,5.)*step(0.,uSunDir.y)); }
`;
const SHADOW = `#ifndef PW_SHADOW_TAPS\n#define PW_SHADOW_TAPS 4\n#endif\n`;
export const WATER_FRAG = /* glsl */`
precision highp usampler2D; precision highp sampler2DArray;
#include <common>
#include <pw_common>
${SHADOW}#include <shadowmap_pars_fragment>
${WATER_COMMON}${OPTICS}
${GLSL_HEIGHT}
uniform sampler2D uSceneColor, uSlopeA, uSlopeB; uniform vec2 uResolution; uniform mat4 projectionMatrix; uniform sampler2DArray uMaps, uCaustic; uniform float uSub; ${VOUT}
#ifdef RIVER
varying vec4 vS, vT, vR;
#else
varying vec4 vB;
#endif
vec3 toWorld(vec2 uv,float z){ vec2 n=uv*2.-1.; vec3 v=vec3((n.x+projectionMatrix[2][0])/projectionMatrix[0][0],(n.y+projectionMatrix[2][1])/projectionMatrix[1][1],-1.)*z; return cameraPosition+(vec4(v,0.)*viewMatrix).xyz; }
float caustic(vec2 p,float t,float lod){ float f=mod(t*6.15,32.); float a=floor(f),w=f-a; int i=int(a),j=(i+1)&31; vec4 x=textureLod(uCaustic,vec3(p,float(i>>2)),lod),y=textureLod(uCaustic,vec3(p,float(j>>2)),lod); float u=mix(x[i&3],y[j&3],w); return u*u*8.; }
/** screen-space reflection. rgb, confidence */
vec4 waSSR(vec3 P,vec3 R,float jit){
  vec3 p=(viewMatrix*vec4(P,1.)).xyz,r=mat3(viewMatrix)*R; float len=max(80.,-p.z*8.); if(r.z>0.) len=min(len,(-p.z-.15)/r.z); vec4 h0=projectionMatrix*vec4(p,1.),h1=projectionMatrix*vec4(p+r*len,1.); vec3 a=vec3(h0.xy/h0.w,1./-p.z),b=vec3(h1.xy/h1.w,1./-(p.z+r.z*len)); vec2 dl=b.xy-a.xy; vec2 tt=(sign(dl)*1.0-a.xy)/(dl+vec2(1e-6)); float t1=clamp(min(tt.x,tt.y),0.,1.);
  float pt=0.,t=0.,pz=-p.z; bool hit=false; const int S=SSR_STEPS;
  for(int i=0;i<S;i++){ float u=(float(i)+.35+jit*.65)/float(S); t=t1*u*(.35+.65*u); vec2 q=a.xy+dl*t; float z=1./mix(a.z,b.z,t); float sz=textureLod(uSceneColor,q*.5+.5,0.).a; float df=z-sz; if(df>0.&&df<max((z-pz)*1.8,.25+.02*z)){ hit=true; break; } pt=t; pz=z; }
  if(!hit) return vec4(0); float lo=pt,hi=t; for(int i=0;i<4;i++){ float m=.5*(lo+hi); vec2 q=a.xy+dl*m; float z=1./mix(a.z,b.z,m); if(z>textureLod(uSceneColor,q*.5+.5,0.).a) hi=m; else lo=m; }
  vec2 q=a.xy+dl*hi; vec2 e=smoothstep(vec2(1.),vec2(.86),abs(q)); return vec4(min(textureLod(uSceneColor,q*.5+.5,0.).rgb,vec3(24.)),e.x*mix(1.,e.y,step(0.,q.y))); }
/** what a reflected ray sees when the screen has no answer: sky, but occluded by a coarse march over the terrain + canopy */
vec3 waEnv(vec3 P,vec3 R,float lod,float jit,float k){
  vec3 sky=pwSky(normalize(vec3(R.x,max(R.y,.004),R.z)),lod);
  #if WQ > 0
  if(R.y<.62&&k>0.){ float t=5.*(1.+.9*jit),oc=0.,th=0.; vec2 qh=P.xz; float fh=0.; for(int i=0;i<6;i++){ vec2 q=P.xz+R.xz*t; float fo=textureLod(uMaskA,q/uWorldSize+.5,1.).r; float g=pwH_(ivec2(floor((q+4096.)*.5)))*uHeightRange.x+uHeightRange.y; float c=smoothstep(-.03*t-.2,.05*t+.4,g+19.*fo*fo-(P.y+R.y*t)); if(c>oc){ oc=c; th=t; qh=q; fh=fo; } t*=2.75; }
    if(oc>0.){ vec4 m=textureLod(uMaskA,qh/uWorldSize+.5,2.); vec3 al=mix(mix(vec3(.10,.095,.045),vec3(.17,.155,.135),m.b),vec3(.030,.043,.014),fh); vec3 l=al*(vUp*.7+uSunColor*max(uSunDir.y,0.)*.16*(1.-.55*fh)); vec4 A=pwAtmos(P,P+R*th); sky=mix(sky,l*A.a+A.rgb,oc*k*smoothstep(.62,.5,R.y)); } }
  #endif
  return sky; }
vec2 waRain(vec2 p){ vec2 s=vec2(0); for(int k=0;k<2;k++){ vec2 q=p*(k==0?2.7:4.3)+float(k)*17.3; vec2 c=floor(q),f=q-c-.5; float h=pwHash12(c+float(k)*5.); float ph=uTime/(.7+h*.45)+h*9.; float i=floor(ph),a=ph-i; if(pwHash12(c+i*3.17+2.)<uRain*.95){ vec2 d=f-(pwHash22(c+i*1.71)-.5)*.5; float r=length(d),w=(r-a*.40)*40.; s+=d/max(r,.01)*cos(w)*exp(-w*w*.16)*(1.-a)*(1.-a)*smoothstep(.5,.4,r); } } return s*.75; }
float ggx(float nh,float a2){ float d=nh*nh*(a2-1.)+1.; return a2/(3.14159265*d*d); }
void main(){
  vec3 V=cameraPosition-vW; float dist=length(V); V/=dist; vec2 suv=gl_FragCoord.xy/uResolution; float jit=pwDither(gl_FragCoord.xy); vec2 P=vA.xy;
  #ifdef RIVER
  float cov=(1.-smoothstep(vR.z+.5,vR.z+2.4,abs(vS.y)))*(1.-vT.w), sea=0.; if(cov<.01) discard; vec4 ty=texture(uType,P/8192.+.5); ty.b*=.35*(1.-smoothstep(.6,1.3,vS.w));
  #else
  vec4 fld=texture(uFields,P/8192.+.5); float cov=smoothstep(.05,.6,fld.w); if(cov<.01) discard; vec4 ty=texture(uType,P/8192.+.5); float sea=waSea(vA.z);
  #endif
  vec4 s0=texture(uSceneColor,suv); float dz=dist/vZ; float th0=max(s0.a-vZ,0.)*dz; float dep0=max(vW.y-(cameraPosition.y-V.y*(dist+th0)),0.); bool under=!gl_FrontFacing; if(under&&uSub<.5) discard;
  // ---- surface slope from all wave bands + the variance that falls below a pixel
  vec2 sl=vec2(0); float var=0.; float foam=0., foamFine=0.; float gust=vGu, rip=uAmp.w; vec2 dP=fwidth(P); float fp=max(dP.x,dP.y); float duck=0.;
  #ifdef RIVER
  float sp=vS.w, rapid=smoothstep(1.1,4.2,sp), steep=smoothstep(.12,.55,-vT.z); { vec2 T=vT.xy,B=vec2(-T.y,T.x); float lg=log2(max(sp,.3)); float k0=floor(lg),w=lg-k0; float e0=exp2(k0),e1=e0*2.; float tau=vS.z-uFlowT; float c=vS.y;
    // travel-time coordinates: the pattern moves exactly with the current and never has to be reset; octaves keep its length sane at any speed
    vec4 a=texture(uMaps,vec3(tau*e0/3.,c/3.6+k0*.37,1.)),b=texture(uMaps,vec3(tau*e1/3.,c/3.6+(k0+1.)*.37,1.)); vec4 m=mix(a,b,w); vec4 fi=texture(uMaps,vec3(vec2(tau*mix(e0,e1,w>.5?1.:0.)*2./3.,c/1.5+.3),1.));
    vec4 st=texture(uMaps,vec3(vS.x/4.3+.05*sin(uTime*1.7+c),c/3.1+.04*sin(uTime*1.3+vS.x),1.)), st2=texture(uMaps,vec3(vS.x/4.3+.5+.05*cos(uTime*1.9+c),c/3.1+.5,1.)); float ph=.5+.5*sin(uTime*2.6+vS.x*.7+c*1.3); vec4 stn=mix(st,st2,ph);
    float am=(.10+.95*rapid+.5*steep)*(.55+.45*smoothstep(1.,.3,abs(c)/max(vR.z,.5))), af=.10+.35*rapid, as=(.10+1.25*smoothstep(.7,3.2,sp)); vec2 l=(m.xy*2.-1.)*am+(fi.xy*2.-1.)*af+(stn.xy*2.-1.)*as; var+=max(m.z*am*am+fi.z*af*af+stn.z*as*as-dot(l,l)*.6,0.)*.8; l+=vR.xy; l.x+=vT.z; sl=T*l.x+B*l.y;
    float ln=length(vR.xy); vec4 fs=mix(texture(uMaps,vec3(tau*e0/2.4,c/1.9,2.)),texture(uMaps,vec3(tau*e1/2.4,c/1.9+.4,2.)),w); float edge=1.-smoothstep(.0,.22,dep0);
    float cf=smoothstep(1.5,4.6,sp)*.55+steep*.75+rapid*smoothstep(.05,.45,ln)*.5+rapid*edge*.5; cf=min(cf,.84)*(.52+.75*smoothstep(.22,.72,pwNoise(vec2(vS.x*.33,vS.y*.62)+3.)*.65+pwNoise(vec2(vS.x*1.1,vS.y*1.5)+19.)*.35)); cf+=vA.w*vA.w*1.1; cf+=.16*smoothstep(.75,1.4,sp)*(edge+.3); float tx=max(m.w*.9,fs.g); foam=smoothstep(1.02-cf,1.28-cf*.7,tx*.75+.35*fi.w)*min(cf*2.4,1.); foamFine=fs.g; rip*=.55; }
  #else
  vec3 am=waAmp(sea,ty.a,vA.w); { vec4 a=texture(uSlopeA,P/LA); if(dist>150.){ float nb=smoothstep(.35,.65,pwNoise(P*.004+3.)); vec4 a2=texture(uSlopeA,mat2(.8,.6,-.6,.8)*P/(LA*1.618)); a2.xy=mat2(.8,-.6,.6,.8)*a2.xy; a=mix(a,a2,nb*smoothstep(150.,500.,dist)); } sl+=a.xy*am.x; var+=max(a.z+a.w-dot(a.xy,a.xy),0.)*am.x*am.x; }
  { vec4 b=texture(uSlopeB,P/LB); float g=am.y*(.45+.75*gust); sl+=b.xy*g; var+=max(b.z+b.w-dot(b.xy,b.xy),0.)*g*g; rip=am.z*(.35+.9*gust); }
  #endif
  { vec2 w=abs(uWind.xy); vec4 a=texture(uMaps,vec3((P-uDrift.xy)/2.3,0.)),b=texture(uMaps,vec3((P-uDrift.zw).yx/3.1+.3,0.)),c=texture(uMaps,vec3((P-uDrift.xy*1.7+uDrift.wz*.4)/7.9,0.)); vec2 x=a.xy*2.-1.,y=(b.xy*2.-1.).yx,z=c.xy*2.-1.; float r=rip*3.6; vec2 l=(x*(.45+.55*w.x)+y*(.45+.55*w.y)+z*.9)*r; sl+=l; var+=max((a.z+b.z)*.6+c.z*.8-dot(l,l)/(r*r+1e-6),0.)*r*r; }
  if(uRain>.01&&dist<60.) sl+=waRain(P)*smoothstep(60.,25.,dist); var+=uRain*.012*smoothstep(15.,60.,dist);
  { vec2 u=(P-uSimXf.xy)*uSimXf.z; if(all(greaterThan(u,vec2(0)))&&all(lessThan(u,vec2(1)))){ float e=uSimXf.w,m=waSimMask(u); vec2 q=vec2(texture(uSim,u+vec2(e,0.)).r-texture(uSim,u-vec2(e,0.)).r,texture(uSim,u+vec2(0.,e)).r-texture(uSim,u-vec2(0.,e)).r)/(2.*${SIM_CELL}); sl+=clamp(q,-1.2,1.2)*m; float sf=texture(uSim,u).b*m; if(sf>.02){ foamFine=max(foamFine,sf); foam=max(foam,smoothstep(1.-sf,1.35-sf*.7,textureLod(uMaps,vec3(P/1.7,1.),log2(max(fp*300.,1.))).w*.6+textureLod(uMaps,vec3(P/.9,0.),log2(max(fp*560.,1.))).w*.6)*min(1.,sf*2.)); } } }
  #ifndef RIVER
  { // whitecaps, surf, lapping line
    float b=texture(uMaps,vec3(P/3.7-uDrift.xy*.05,0.)).w, l=texture(uMaps,vec3(P/5.3+.2*sl,1.)).w; float cf=0.; if(sea>.3){ cf+=vB.y*1.25; float cr=smoothstep(.0,1.,vB.w/(uAmp.x*3.2+.05)); cf+=smoothstep(.55,1.5,cr*uAmp.x*4.5*gust)*.9; float back=smoothstep(34.,6.,vA.w)*smoothstep(-4.,2.,vA.w); cf+=back*.42*smoothstep(.1,.5,ty.a); }
    cf+=(1.-smoothstep(.0,.10+.25*sea,dep0))*smoothstep(.25,.8,ty.a)*(.25+.35*gust)*(.3+.7*pwNoise(P*.35+uTime*.1)); foam=max(foam,smoothstep(1.05-cf,1.4-cf*.75,l*.72+b*.62)*min(1.,cf*1.8)); foamFine=max(foamFine,b*cf);
    if(ty.b>.12&&dist<900.){ vec2 q=P+3.*vec2(pwNoise(P*.09),pwNoise(P*.09+7.)); float n=pwFbm(q*.040+4.)*.62+pwNoise(q*vec2(.21,.34))*.24+pwNoise(q*1.1)*.14; float c0=smoothstep(.72-.27*ty.b,.90-.27*ty.b,n+.16*(1.-smoothstep(2.,26.,vA.w))-.05*rip/.06); vec4 dk=texture(uMaps,vec3((P+sl*.02)/.62,2.)); float cv=mix(dk.w,.78,smoothstep(12.,40.,dist)); duck=c0*smoothstep(.98-c0,1.02-.62*c0,cv+.02)*smoothstep(.01,.05,dep0); } }
  #endif
  float slm=length(sl); sl*=min(1.,1.1/max(slm,1e-4)); vec3 N=normalize(vec3(-sl.x,1.,-sl.y));
  vec3 sig,rinf; waMedium(ty,sea,sig,rinf); float shw=pwCloudShadow(vW); if(uSunDir.y>-.05) shw*=pwSunShadow(vW,vec3(0.,1.,0.),vZ); vec3 sun=uSunColor*shw, up=vUp; float cs=max(uSunDir.y,0.), muS=waMu(cs); vec3 Ed=(sun*cs*.94+up*2.7);
  if(under){ // ---- seen from below: Snell window + total internal reflection
    vec3 I=-V, Nd=-normalize(vec3(-sl.x*.8,1.,-sl.y*.8)); vec3 T=refract(I,Nd,1.333); vec3 dim=exp(-sig*max(vW.y-cameraPosition.y,0.)*.75); vec3 fog=waFog(I,rinf,Ed)*dim; vec3 R=reflect(I,Nd); vec3 tir=waFog(R,rinf,Ed); vec4 h=waSSR(vW,R,jit); tir=mix(tir,h.rgb*exp(-sig*2.5)+fog*.4,h.a*.85); vec3 c=tir;
    if(dot(T,T)>.01){ float ci=max(dot(I,-Nd),0.),ct=max(dot(T,-Nd),0.); float rs=(1.333*ci-ct)/(1.333*ci+ct),rp=(ci-1.333*ct)/(ci+1.333*ct); float F=clamp(.5*(rs*rs+rp*rp),0.,1.); vec3 e=waEnv(vW,T,0.,jit,1.); vec4 q=projectionMatrix*viewMatrix*vec4(vW+T*30.,1.); vec2 u=q.xy/q.w*.5+.5; if(q.w>0.&&all(greaterThan(u,vec2(.01)))&&all(lessThan(u,vec2(.99)))){ vec4 z=texture(uSceneColor,u); if(z.a>vZ&&z.a<5000.) e=mix(e,z.rgb,.9); } e+=sun*smoothstep(.9975,.9995,dot(T,uSunDir))*22.+sun*pow(max(dot(T,uSunDir),0.),60.)*.25; c=mix(e*.98,tir,F); }
    c=mix(c,Ed*.16*vec3(.8,.95,.9),foam*.8); vec3 tr=exp(-sig*dist); float al=max(max(tr.r,max(tr.g,tr.b)),1e-3); gl_FragColor=vec4((c*tr+fog*(al-tr))/al,cov*al); return; }   // the medium pass (fog + shafts) stays visible in front of the surface
  // ---- refraction with depth-correct rejection
  vec3 Rf=refract(-V,N,.7502),R0=refract(-V,vec3(0.,1.,0.),.7502); vec2 uv1=suv; { vec4 q=projectionMatrix*viewMatrix*vec4(vW+(Rf-R0)*min(dep0,3.)/max(-Rf.y,.35),1.); vec2 o=q.xy/q.w*.5+.5-suv; vec2 e=min(suv,1.-suv); o*=smoothstep(0.,.05,min(e.x,e.y)); uv1=suv+clamp(o,-.12,.12); }
  vec4 s1=texture(uSceneColor,uv1); if(s1.a<vZ+.01){ uv1=mix(suv,uv1,.35); s1=texture(uSceneColor,uv1); if(s1.a<vZ+.01){ s1=s0; uv1=suv; } }
  vec3 bed=toWorld(uv1,min(s1.a,vZ+600.)); float D=max(vW.y-bed.y,0.); float muV=max(-R0.y,.62); vec4 At=pwAtmos(cameraPosition,vW);
  vec3 bL=max(s1.rgb-At.rgb,vec3(0.)); 
  float NV=max(dot(N,V),.02);
  #if WQ > 0
  if(D<14.&&D>.02&&cs>.05&&dist<130.){ vec3 L=refract(-uSunDir,vec3(0.,1.,0.),.7502); vec2 c0=(bed.xz-L.xz/L.y*(-D)); 
    float lod=log2(max(fp*98.,1.))+smoothstep(2.5,10.,D)*3.; vec2 fl=vec2(0);
    #ifdef RIVER
    c0-=vT.xy*uTime*min(vS.w,1.6)*.35; 
    #endif
    float a=caustic(c0/2.9,uTime,lod),b=caustic(mat2(.76,.65,-.65,.76)*c0/4.3+.37,uTime*.83+2.,lod); float c=min(a,b)*.8+sqrt(a*b)*.55; float k=smoothstep(.04,.45,D)*(1.-smoothstep(5.,14.,D))*(1.-smoothstep(70.,130.,dist))*clamp(shw*1.1-.05,0.,1.)*smoothstep(.05,.35,cs); bL*=mix(vec3(1.),vec3(.62)+c*vec3(.92,1.,.97),k*.85); }
  #endif
  vec3 Tb=exp(-sig*D*(1./muV+.95)); vec3 Lin=rinf*Ed*.55*(1.-exp(-sig*D*(1./muV+1./muS)));
  #ifndef RIVER
  { float c=pow(max(dot(-V,normalize(vec3(uSunDir.x,.15,uSunDir.z))),0.),4.); float hh=clamp(vB.w*1.3+slm*.35-.1,0.,1.); Lin+=sun*vec3(.012,.115,.095)*c*hh*mix(.25,1.,sea)*(1.-ty.b)*max(0.,1.-ty.r*2.); } // light through wave crests
  #endif
  // ---- reflection
  float sg=sqrt(var*.5); float F=.02+.98*pow(1.-NV,5.*exp(-2.69*sg))/(1.+22.7*pow(sg,1.5)); vec3 R=reflect(-V,N); R.y=abs(R.y)+sg*.55*(1.-abs(V.y)); R=normalize(R); float rl=clamp(log2(1.+sg*28.)*1.25,0.,5.);
  vec3 rc; { float k=smoothstep(.034,.058,F); vec4 h=k>0.&&dist<2500.?waSSR(vW+vec3(0.,.02,0.),R,jit):vec4(0); h.a*=k; rc=h.a>.99?h.rgb:mix(waEnv(vW,R,rl,jit,k),h.rgb,h.a); }   // below ~3.5 % reflectance only the sky matters
  float soft=smoothstep(0.,.05,dep0); vec3 H=normalize(V+uSunDir); float a2=clamp(.00055+var*1.05,.0005,.25), nl=max(dot(N,uSunDir),0.); float vis=.25/mix(max(NV*nl,.02),1.,a2); float Fh=.02+.98*pow(1.-max(dot(V,H),0.),5.); vec3 spec=min(sun*Fh*ggx(max(dot(N,H),0.),a2)*vis*nl,vec3(60.))*step(0.,uSunDir.y);
  float Fe=F*mix(.25,1.,soft); vec3 lit=Lin*(1.-Fe)+rc*Fe+spec*soft; vec3 tb=Tb*(1.-Fe);
  // ---- things floating on it
  if(duck>.003){ float sh=texture(uMaps,vec3(P/.62,3.)).r; sh=mix(sh,.42,smoothstep(12.,40.,dist)); vec3 al=mix(vec3(.022,.036,.008),vec3(.080,.112,.024),sh)*(.55+.9*pwNoise(P*1.7)*pwNoise(P*.31+5.)+.2*pwNoise(P*7.)); al=mix(al,al.ggb*vec3(1.05,.72,.55),smoothstep(.45,.8,pwFbm(P*.13+11.))*.7); vec3 c=al*(sun*(.25+.75*cs)*.32+up)+rc*.025+spec*.02; lit=mix(lit,c,duck); tb*=1.-duck; }
  foam=clamp(foam,0.,1.); if(foam>.003){ float tx=.72+.4*foamFine; vec3 c=vec3(.70,.74,.75)*tx*(sun*(.30+.70*nl)*.30+up*.95); c*=mix(.8,1.,foam); c=mix(c,c*vec3(1.04,.97,.84),min(1.,ty.r+ty.g)); float fa=foam*.93*mix(.5,1.,soft); lit=mix(lit,c,fa); tb*=1.-fa; }
  vec3 col=bL*tb+lit*At.a+At.rgb; float al=cov*smoothstep(0.,.012+dist*.0004,dep0);
  gl_FragColor=vec4(col,al); }`;
