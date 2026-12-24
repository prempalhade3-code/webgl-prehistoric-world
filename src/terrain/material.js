// Terrain shading. Layer weights from the world masks, three strongest layers per pixel, height-blended, two-tap stochastic tiling, triplanar cliffs with two scales,
// parallax + micro shadows near the camera, wet banks, puddles, snow, far canopy, terrain sun shadow and sky visibility.
import * as THREE from 'three';
import { patch, shaderMaterial } from '../core/globals.js';
import { GLSL_HEIGHT } from '../world/worldmap.js';
export const LAYERS = ['litter', 'mud', 'moss', 'grass', 'savanna', 'gravel', 'sand', 'cliff', 'strata', 'basalt', 'talus', 'snow', 'canopy'];
// what each layer looks like beyond the reach of real grass and ground plants (linear albedo), and how strongly it takes over
// colour calibration on top of the baked albedo (kept separate so the bakes stay reusable)
const TINT = { mud: [.31, .255, .20], litter: [.56, .52, .46], moss: [.84, .74, .92], grass: [.92, .97, .95], cliff: [.74, .755, .78], strata: [.92, .87, .84], savanna: [1.02, 1.06, 1.03], talus: [.8, .81, .83], basalt: [.60, .575, .57] };
const FAR = { litter: [.038, .042, .017, .8], mud: [.030, .026, .017, .6], moss: [.040, .048, .017, .5], grass: [.062, .068, .024, .8], savanna: [.236, .172, .078, .8], canopy: [.031, .047, .013, 0] };
/** per layer constants live in uniform arrays: ANGLE/Metal copies GLSL const arrays to the stack for every fragment, which is very slow */
export function groundUniforms(J) {
  const V = (f) => ({ value: LAYERS.map((n) => new THREE.Vector4(...f(J[n], n))) }), t = (n, i) => TINT[n]?.[i] ?? 1;
  return { uGS: V((j) => [j.size, j.relief, j.hmean, 0]), uGA_: V((j, n) => [...j.albedo.map((v, i) => v * t(n, i)), 0]), uGT: V((j, n) => [t(n, 0), t(n, 1), t(n, 2), 0]), uGF: V((j, n) => FAR[n] || [...j.albedo.map((v, i) => v * t(n, i)), 0]) };
}
const PARS = 'uniform vec4 uGS[13],uGA_[13],uGT[13],uGF[13];\n';
/** weights shared by the terrain and by anything that wants to match its colour. Needs uMaskA, uMaskB, uGroundMacro */
const WEIGHTS = /* glsl */`
struct PwG { vec4 A,B,m0,m1,m2; };
PwG pwGroundMasks(vec2 xz,float lod){ PwG g; g.m0=textureLod(uGroundMacro,xz/613.,max(lod-2.6,0.)); g.m1=textureLod(uGroundMacro,xz/97.+.37,lod); g.m2=textureLod(uGroundMacro,xz/13.1+.71,lod+2.9); vec2 w=(vec2(g.m1.g,g.m1.r)-.5)*30.; g.A=texture(uMaskA,(xz+w)/8192.+.5); g.B=texture(uMaskB,(xz+w)/8192.+.5); return g; }
struct PwW { vec4 a,b,c; }; // litter mud moss grass | savanna gravel sand cliff | strata basalt talus snow
/** xz, ground height, normal.y, metres above water (50 = none). w sums to 1 (layer 12, far canopy, is added by the terrain itself) */
void pwGroundWeights(PwG g,vec2 xz,float h,float ny,float wat,out PwW w){
  float n0=g.m0.r-.5,n1=g.m1.r-.5,n1f=g.m1.g-.5,n2=g.m2.g-.5,e=n1f*.9+n2*.7; float r=1.,a; w.a=w.b=w.c=vec4(0.);
  float volc=smoothstep(.30,.62,g.B.r+e*.5);
  // snow
  a=max(smoothstep(.30,.62,g.B.a+e*.5),smoothstep(-40.,190.,h-uSnowLine+n0*420.+n1*160.)); a*=smoothstep(.50,.78,ny+n2*.16+n1*.12)*(1.-volc*.8); w.c.w=a; r-=a;
  // beds and banks
  float sea=smoothstep(7.,2.5,h+n1*4.),swp=smoothstep(.28,.6,g.B.g+e*.5); a=smoothstep(1.05,.18,wat+(n1f+n2)*.9)*smoothstep(.45,.7,ny); float shade=smoothstep(.16,.45,g.A.r+n1f*.2); { float gr=(1.-swp)*smoothstep(-.10,.12,g.A.a*.55-.22+n1*.9+n2*.5)*(1.-.9*max(shade,smoothstep(.34,.56,g.A.g))); w.a.y+=r*a*sea*shade*.8; w.b.z+=r*a*sea*(1.-shade*.8); w.b.y+=r*a*(1.-sea)*gr; w.a.y+=r*a*(1.-sea)*(1.-gr); r*=1.-a; }
  // rock where it is steep
  float sst=smoothstep(950.,1450.,xz.x+n0*500.)*smoothstep(-450.,-150.,xz.y+n0*300.); a=smoothstep(0.,.42,(.80-ny)*3.6+g.A.b*.95-.52+(n1f*1.1+n2*.55)); w.c.x+=r*a*sst*(1.-volc); w.b.w+=r*a*(1.-sst*(1.-volc)); r*=1.-a;
  // ash and scree
  w.c.y+=r*volc; r*=1.-volc; a=max(smoothstep(.36,.75,g.A.b+(.86-ny)*1.3+e*.55),smoothstep(700.,980.,h+n0*500.+n1*260.)*.75*smoothstep(-.2,.22,n1f+n2*.6)); a*=smoothstep(140.,330.,h+n1*120.); w.c.z+=r*a; r*=1.-a;
  // beach, river bars
  a=smoothstep(.40,.78,g.A.a+e*.75)*(1.-.92*max(shade,smoothstep(.34,.56,g.A.g)*(1.-sea))); w.b.z+=r*a*sea; w.b.y+=r*a*(1.-sea)*.85; r*=1.-a*mix(.85,1.,sea);
  w.a.y+=r*swp*.8; r*=1.-swp*.8;
  // forest floor, moss in the damp
  a=smoothstep(.26,.52,g.A.r+e*.42); float mo=smoothstep(.52,.86,g.A.g+n1*.65+n2*.5+(.92-ny)*.9)*smoothstep(-.10,.13,n1f*1.0+n2*.45)*.85; float ba=smoothstep(.60,.76,g.m1.b+n2*.25+g.m0.a*.2-.1)*.8*(1.-mo),gp=smoothstep(.62,.40,g.A.r+n1*.5)*smoothstep(-.02,.14,n1f+n2*.4)*(1.-ba); w.a.z+=r*a*mo; w.a.y+=r*a*ba*g.A.g; w.a.w+=r*a*(ba*(1.-g.A.g)+(1.-mo)*gp*.9); w.a.x+=r*a*(1.-mo)*(1.-ba)*(1.-gp*.9); r*=1.-a;
  // open ground
  a=smoothstep(.30,.62,g.B.b-(g.A.g-.42)*.75+e*.45); { float gs=smoothstep(.05,.26,n1*.9+n2*.4+(g.A.g-.35)*.8); w.a.w+=r*a*gs*.7; w.b.x+=r*a*(1.-gs*.7); } r*=1.-a; a=smoothstep(.02,.24,n1f+n2*.35+g.A.r*.25-.05)*.55; w.a.x+=r*a*.55; w.a.z+=r*a*.25*g.A.g; r*=1.-a*(.55+.25*g.A.g); w.a.w+=r;
}
/** slow colour drift that breaks up large areas */
vec3 pwGroundTint(PwG g,float cv){ float a=(g.m0.g-.5)*.55+(g.m1.r-.5)*.85+(g.m1.g-.5)*.5+(g.m2.r-.5)*.35; float warm=(g.m0.a-.5)*.4+(g.m1.b-.5)*.32; return max(vec3(.35),(1.+a+cv*.24)*(1.+vec3(.55,.05,-.6)*warm)); }
`;
/** public: vec3 pwGroundAlbedo(vec2 xz,float h,float ny,float wat,float dist). Average ground colour for blending grass roots */
export const materialGlsl = () => `#ifndef PW_GROUND\n#define PW_GROUND\nuniform sampler2D uMaskB,uGroundMacro;\n${PARS}${WEIGHTS}
vec3 pwGroundAlbedo(vec2 xz,float h,float ny,float wat,float dist){ PwG g=pwGroundMasks(xz,clamp(log2(dist/60.),0.,5.)); PwW w; pwGroundWeights(g,xz,h,ny,wat,w); float k=smoothstep(45.,170.,dist); vec3 c=vec3(0.); for(int i=0;i<12;i++) c+=(i<4?w.a[i]:i<8?w.b[i-4]:w.c[i-8])*mix(uGA_[i].rgb,uGF[i].rgb,uGF[i].a*k); float wet=max(uWet*.8,smoothstep(.75,.05,wat)); return c*pwGroundTint(g,0.)*mix(1.,.55,wet); }\n#endif\n`;

const VERT = /* glsl */`
attribute vec4 aPatch; uniform vec4 uTBase; uniform vec2 uTLod; varying vec3 vRel; varying float vWat; varying vec3 vTN;
vec4 tCRd_(float t){ float t2=t*t; return .5*vec4(-3.*t2+4.*t-1.,9.*t2-10.*t,-9.*t2+8.*t+1.,3.*t2-2.*t); }
vec3 tNormal(vec2 xz){ vec2 u=(xz+4096.)*.5-.5,f=floor(u+1e-3),t=u-f; ivec2 i=ivec2(f); vec4 a=pwCR_(t.x),b=pwCR_(t.y),da=tCRd_(t.x),db=tCRd_(t.y); vec2 g=vec2(0.); for(int y=0;y<4;y++){ vec4 r=vec4(pwH_(i+ivec2(-1,y-1)),pwH_(i+ivec2(0,y-1)),pwH_(i+ivec2(1,y-1)),pwH_(i+ivec2(2,y-1))); g+=vec2(b[y]*dot(da,r),db[y]*dot(a,r)); } g*=uHeightRange.x*.5; return vec3(-g.x,1.,-g.y); }
float tHt(vec2 w,float c){ if(c<1.5) return pwHeight(w); return pwH_(ivec2(floor((w+4095.)*.5+.5)))*uHeightRange.x+uHeightRange.y; }
/** xz relative to uTBase.xy, y absolute. odd vertices slide onto the edge of the coarser triangle: exact, crack-free */
vec3 tVert(vec3 p){ float c=aPatch.z; vec2 l=aPatch.xy+p.xz*c,w=l+uTBase.xy; float h=tHt(w,c); vec2 o=mod(p.xz,2.); if(o.x+o.y>0.){ float d=length(vec3(l-uTBase.zw,uTLod.y)),r=uTLod.x*32.*c,k=smoothstep(.77,.965,d/r); if(k>0.){ vec2 s=vec2(o.x,o.x>0.?-o.y:o.y)*c; h=mix(h,.5*(tHt(w+s,c)+tHt(w-s,c)),k); } } return vec3(l.x,h,l.y); }
`;
const WATER = /* glsl */`
uniform highp usampler2D uWaterTex; uniform vec2 uWaterRange;
float tWat(vec2 w,float h){ vec2 u=(w+4096.)*.25-.5,f=fract(u); ivec2 i=ivec2(floor(u)); float a=0.,s=0.; for(int q=0;q<4;q++){ ivec2 o=ivec2(q&1,q>>1),p=i+o; p=ivec2(mod(vec2(p),4096.)); p=ivec2(p.x>=2048?4095-p.x:p.x,p.y>=2048?4095-p.y:p.y); float r=float(texelFetch(uWaterTex,p,0).r); if(r>0.){ float k=(o.x==1?f.x:1.-f.x)*(o.y==1?f.y:1.-f.y); a+=((r-1.)*uWaterRange.x+uWaterRange.y)*k; s+=k; } } return s>.02?min(h-a/s,50.):50.; }
`;
const HOLES = `uniform vec4 uHoles[16]; uniform int uHoleN; void tHole(vec3 p){ for(int i=0;i<uHoleN;i++){ vec3 d=p-uHoles[i].xyz; float a=atan(d.z+d.y*.7,d.x); if(length(d)<uHoles[i].w*(1.+.07*sin(a*3.+uHoles[i].x)+.05*sin(a*7.+uHoles[i].z))) discard; } }\n`;

const FRAG = /* glsl */`
varying vec3 vRel; varying float vWat; varying vec3 vTN; uniform vec4 uTBase; uniform mediump sampler2DArray uGA,uGN; uniform sampler2D uFarN; uniform highp sampler2D uFarSun; uniform float uFarMix; uniform vec2 uCanopyR; uniform vec2 uFracB[13];
vec3 tRk=vec3(1.),tRkG=vec3(0.);
struct TL { vec3 a; float h; vec3 g; float r,o; };
vec3 tdx,tdy; float tLod;
#ifdef P_GRAD
#define TX(t,u,l,dx,dy,k) textureGrad(t,vec3(u,l),dx,dy)
#else
#define TX(t,u,l,dx,dy,k) textureLod(t,vec3(u,l),k)
#endif
 float tK,tKf,tDist_; vec2 tOA,tOB; int tIA;
vec3 tGr(vec4 n){ vec2 q=n.xy*2.-1.; return vec3(-q/sqrt(max(1.-dot(q,q),.06)),0.); }
vec3 tB; ivec3 tI;
void tPut(int i,float w){ if(w>tB.x){ tB=vec3(w,tB.xy); tI=ivec3(i,tI.xy); } else if(w>tB.y){ tB=vec3(tB.x,w,tB.y); tI=ivec3(tI.x,i,tI.y); } else if(w>tB.z){ tB.z=w; tI.z=i; } }
vec2 tOff(float i,int id){ return fract(sin(vec2(i*127.1+float(id)*3.7,i*311.7+float(id)*9.1))*vec2(437.585,914.37)); }
/** plane: 0 = xz, 1 = zy (faces +-x), 2 = xy (faces +-z) */
vec2 tUv(int id,vec3 P,int pl){ float s=uGS[id].x; vec2 b=uFracB[id]; return pl==0?P.xz/s+b:pl==1?vec2(P.z/s+b.y,P.y/s):vec2(P.x/s+b.x,P.y/s); }
vec2 tD(vec3 d,int pl){ return pl==0?d.xz:pl==1?d.zy:d.xy; }
vec3 tUn(vec2 g,int pl){ return pl==0?vec3(g.x,0.,g.y):pl==1?vec3(0.,g.y,g.x):vec3(g.x,g.y,0.); }
TL tGround(int id,vec3 P){
  float s=uGS[id].x; vec2 uv=tUv(id,P,0),dx=tdx.xz/s,dy=tdy.xz/s; vec4 a,n; TL t; float L=tLod-log2(s); bool nf=tDist_<170.||id==12; vec2 oa=tOff(floor(tK),id),ob=tOff(floor(tK)+1.,id); float l=float(id);
  a=TX(uGA,uv+oa,l,dx,dy,L); n=nf?TX(uGN,uv+oa,l,dx,dy,L):vec4(.5,.5,.88,.82);
  #if T_DETAIL > 0
  if(tKf>.52){ vec4 a2=TX(uGA,uv+ob,l,dx,dy,L),n2=nf?TX(uGN,uv+ob,l,dx,dy,L):n; float k=smoothstep(.62,.88,tKf+.3*(a2.a-a.a)); a=mix(a,a2,k); n=mix(n,n2,k); }
  #endif
  t.a=a.rgb*uGT[id].rgb; t.h=a.a; vec3 g=tGr(n); t.g=vec3(g.x,0.,g.y); t.r=n.z; t.o=n.w; return t; }
TL tRockP(int id,vec3 P,int pl,float far){
  float s=uGS[id].x,l=float(id); vec2 uv=tUv(id,P,pl),dx=tD(tdx,pl)/s,dy=tD(tdy,pl)/s; float L=tLod-log2(s); const float C=.137; float cs=id==8?.171:C;
  vec4 a=vec4(uGA_[id].rgb/uGT[id].rgb,.5),n=vec4(.5,.5,.85,.8); if(far<.995){ a=mix(TX(uGA,uv,l,dx,dy,L),a,far*far); n=mix(TX(uGN,uv,l,dx,dy,L),n,far*far*.5); } vec4 A=TX(uGA,uv*cs+.31,l,dx*cs,dy*cs,L+log2(cs)),N=TX(uGN,uv*cs+.31,l,dx*cs,dy*cs,L+log2(cs)); TL t; vec3 m=uGA_[id].rgb/uGT[id].rgb;
  vec3 c=A.rgb/m; t.a=mix(a.rgb*mix(vec3(1.),c,.8),A.rgb,far*.4); t.h=a.a*.62+A.a*.38; vec2 g=tGr(n).xy*(1.+far*.9)+tGr(N).xy*(1.05+far*.7); t.g=tUn(g,pl); t.r=mix(n.z,N.z,.3); t.o=n.w*mix(1.,N.w,.8);
  #if T_DETAIL > 0
  if(far>.02){ float q=.0235; vec4 F=TX(uGA,uv*q+.63,l,dx*q,dy*q,L+log2(q)),G=TX(uGN,uv*q+.63,l,dx*q,dy*q,L+log2(q)); t.a*=mix(vec3(1.),F.rgb/m,.8*far); t.g+=tUn(tGr(G).xy,pl)*1.5*far; t.o*=mix(1.,G.w,.75*far); }
  #endif
  return t; }
TL tRock(int id,vec3 P,vec3 N,float far){ vec3 w=pow(abs(N),vec3(5.)); w.y*=.6; w=max(w/(w.x+w.y+w.z)-.2,0.); w/=w.x+w.y+w.z; TL r; r.a=vec3(0.); r.h=0.; r.g=vec3(0.); r.r=0.; r.o=0.; for(int k=0;k<3;k++){ float q=k==0?w.y:k==1?w.x:w.z; if(q>.01){ TL t=tRockP(id,P,k,far); r.a+=t.a*q; r.h+=t.h*q; r.g+=t.g*q; r.r+=t.r*q; r.o+=t.o*q; } } r.a*=(id==7?tRk:mix(vec3(1.),tRk,.7))*uGT[id].rgb; r.g+=tRkG; return r; }
bool tIsRock(int id){ return id==7||id==8; }
/** height of the dominant layer only, for parallax */
float tHgt(int id,vec3 P,int pl,vec2 o,float lod){ return textureLod(uGA,vec3(tUv(id,P,pl)+o,float(id)),lod).a; }
`;
const F_MAP = /* glsl */`
vec3 tP=vRel; vec2 tW=vRel.xz+uTBase.xy; vec3 tV=vec3(uTBase.z,cameraPosition.y,uTBase.w)-vRel; float tDist=length(tV); tV/=tDist; tDist_=tDist;
#ifdef T_HOLES
tHole(vec3(tW.x,vRel.y,tW.y));
#endif
tdx=dFdx(vRel); tdy=dFdy(vRel); float tPix=max(length(tdx),length(tdy)); { float b=exp2(uMipBias); tdx*=b; tdy*=b; vec3 q=cross(tdx,tdy); float ar=length(q),mj=max(dot(tdx,tdx),dot(tdy,tdy)); tLod=.5*log2(max(mix(ar,mj,.22),1e-12))+log2(float(textureSize(uGA,0).x)); } // between minor and major axis: sharp at grazing angles, temporal AA takes the rest
// --- shape
vec4 tFn=texture(uFarN,tW/8192.+.5); vec2 tMs=1.-2.*mod(floor(tW/8192.+.5),2.); vec3 tN=vec3((tFn.xy*2.-1.)*tMs,0.); tN=vec3(tN.x,sqrt(max(1.-dot(tN.xy,tN.xy),.01)),tN.y); float tCv=tFn.z*2.-1.; tCv*=abs(tCv);
tN=normalize(mix(tN,normalize(vTN),1.-smoothstep(120.,200.,tDist))); vec3 tN0=tN;
// --- which layers
PwG tM=pwGroundMasks(tW,clamp(log2(tPix*5.3),0.,8.)); PwW tw_; pwGroundWeights(tM,tW,vRel.y,tN.y,vWat,tw_);
float tCan=smoothstep(uCanopyR.x,uCanopyR.y,tDist+(tM.m1.g-.5)*160.)*smoothstep(.22,.55,tM.A.r+(tM.m1.g-.5)*.4)*(1.-tw_.c.w)*smoothstep(-.5,.5,vWat); if(tCan>0.){ float q=1.-tCan; tw_.a*=q; tw_.b*=q; tw_.c.xyz*=q; }
tB=vec3(0.); tI=ivec3(3); tPut(0,tw_.a.x); tPut(1,tw_.a.y); tPut(2,tw_.a.z); tPut(3,tw_.a.w); tPut(4,tw_.b.x); tPut(5,tw_.b.y); tPut(6,tw_.b.z); tPut(7,tw_.b.w); tPut(8,tw_.c.x); tPut(9,tw_.c.y); tPut(10,tw_.c.z); tPut(11,tw_.c.w); tPut(12,tCan);
{ float k=textureLod(uGroundMacro,tW/97.,3.6).r*13.+textureLod(uGroundMacro,tW/31.,4.6).g*3.; tK=k; tKf=fract(k); }
float tMicro=1.;
#if T_DETAIL == 1
if(tDist<11.&&!tIsRock(tI.x)&&tI.x<11){ float s=uGS[tI.x].x; vec2 o=tOff(floor(tK)+(tKf>.75?1.:0.),tI.x); float h=tHgt(tI.x,tP,0,o,max(0.,tLod-log2(s)+.6)); tP+=(tV-tN*dot(tV,tN))/max(dot(tV,tN),.35)*(h-uGS[tI.x].z)*uGS[tI.x].y*(1.-smoothstep(5.,11.,tDist)); } // one-tap relief
#endif
#if T_DETAIL > 1 && !defined( P_NOPOM )
{ // parallax on the strongest layer: the camera ray slides through its height field, starting from the mean level so feet stay on the ground
  int id=tI.x; bool rk=tIsRock(id); float rng=rk?34.:10.,fd=1.-smoothstep(.45,1.,tDist/rng); if(fd>.01&&id<11){
    vec3 an=abs(tN); int pl=!rk||an.y>max(an.x,an.z)?0:an.x>an.z?1:2; vec2 o=rk?vec2(0.):tOff(floor(tK)+(tKf>.75?1.:0.),id); float s=uGS[id].x,lod=max(0.,tLod-log2(s)+.2),c=max(dot(tV,tN),.16); float rel=uGS[id].y*fd*(rk?.55:1.15);
    vec3 D=-(tV-tN*dot(tV,tN))/c*rel; float hm=uGS[id].z; float j=pwDither(gl_FragCoord.xy); const float NS=7.; vec3 Q=tP-D*(1.-hm); float t=0.,ph=0.,pt=0.; bool hit=false; for(float i=0.;i<NS;i++){ t=(i+j*.9)/NS; float hh=tHgt(id,Q+D*t,pl,o,lod); float df=hh-(1.-t); if(df>0.){ float a=df/max(df-ph,1e-4); t=mix(t,pt,clamp(a,0.,1.)); hit=true; break; } ph=df; pt=t; } if(!hit) t=1.; tP=Q+D*t;
    // short march towards the sun in the same height field
    float nl=dot(tN,uSunDir); if(nl>.02){ float h0=tHgt(id,tP,pl,o,lod); vec3 L=(uSunDir-tN*nl)/max(nl,.14)*rel; float oc=0.; for(float i=1.;i<4.;i++){ float q=(i-.6*j)*.22; oc=max(oc,(tHgt(id,tP+L*q,pl,o,lod)-h0-q)*(1.4-q)); } tMicro=1.-.88*fd*smoothstep(.015,.16,oc); } }
}
#endif
// --- rock at landscape scale: gullies and buttresses down the fall line, broken bedding, dark lava on the volcano
float tFar=smoothstep(40.,340.,tDist);
if(tw_.b.w+tw_.c.x>.02){ float sx=smoothstep(.35,.65,abs(tN0.x)/max(abs(tN0.x)+abs(tN0.z),1e-3)); vec2 hz=vec2(tW.y,tW.x); float wv=(tM.m1.r-.5)*.5+(tM.m0.r-.5)*.5; float ls=clamp(log2(tPix*8.),0.,7.); float st=0.; vec2 dg=vec2(0.);
  for(int k=0;k<2;k++){ float q=k==0?1.-sx:sx; if(q<.02) continue; float u=(k==0?tW.x:tW.y); vec2 uv=vec2(u/118.+wv*.22,vRel.y/760.+wv); float e=.012; float c0=textureLod(uGroundMacro,uv,ls).b,c1=textureLod(uGroundMacro,uv+vec2(e,0.),ls).b; float uB=textureLod(uGroundMacro,uv*vec2(3.7,2.3)+.4,ls+1.6).b; st+=q*(c0*.65+uB*.35); float d=(c1-c0)/(e*118.)*30.; if(k==0) dg.x+=d*q; else dg.y+=d*q; }
  float vo=smoothstep(.25,.6,tM.B.r),slp=smoothstep(.85,.6,tN0.y); float bd=textureLod(uGroundMacro,vec2(vRel.y/211.+(tM.m0.r-.5)*.8+(tM.m1.r-.5)*.25,tW.x/1700.+tW.y/2300.),2.).g-.5; float kB=mix(.45,1.1,tw_.c.x/max(tw_.b.w+tw_.c.x,.01));
  tRk=mix(vec3(1.),vec3(.17,.155,.155),vo); tRk*=(1.+bd*1.7*kB)*mix(1.,mix(1.18,.66,smoothstep(.34,.68,st)),slp*mix(.6,1.,tFar))*(1.+tCv*.5); tRk*=mix(vec3(1.),vec3(1.12,1.,.86),clamp((tM.m0.b-.5)*2.6+(tM.m1.g-.5)*1.4,-1.,1.)); tRkG=vec3(-dg.x,0.,-dg.y)*slp*mix(.10,.8,tFar)*-1.; }
// --- sample and blend by height
TL t0; if(tIsRock(tI.x)) t0=tRock(tI.x,tP,tN,tFar); else t0=tGround(tI.x,tP); vec3 tA=t0.a,tG=t0.g; float tH=t0.h,tR=t0.r,tO=t0.o; vec3 tFc=uGF[tI.x].rgb/uGA_[tI.x].rgb; float tFw=uGF[tI.x].a; vec3 tFm=mix(vec3(1.),tFc,tFw);
float tWn=tB.x/(tB.x+tB.y+tB.z);
#ifdef P_ONE
tWn=1.;
#endif
if(tWn<.94){ TL t1,t2; float b0=tB.x+tH*.5,b1=-1.,b2=-1.; if(tIsRock(tI.y)) t1=tRock(tI.y,tP,tN,tFar); else t1=tGround(tI.y,tP); b1=tB.y+t1.h*.5*smoothstep(0.,.12,tB.y);
  #if T_DETAIL > 0
  if(tB.z>.09){ if(tIsRock(tI.z)) t2=tRock(tI.z,tP,tN,tFar); else t2=tGround(tI.z,tP); b2=tB.z+t2.h*.5*smoothstep(0.,.12,tB.z); }
  #endif
  float bm=max(b0,max(b1,b2))-mix(.16,.85,smoothstep(18.,160.,tDist)); b0=max(b0-bm,0.); b1=max(b1-bm,0.); b2=max(b2-bm,0.); float bs=1./(b0+b1+b2); b0*=bs; b1*=bs; b2*=bs;
  tA=tA*b0+t1.a*b1; tG=tG*b0+t1.g*b1; tH=tH*b0+t1.h*b1; tR=tR*b0+t1.r*b1; tO=tO*b0+t1.o*b1; tFm=tFm*b0+mix(vec3(1.),uGF[tI.y].rgb/uGA_[tI.y].rgb,uGF[tI.y].a)*b1;
  if(b2>0.){ tA+=t2.a*b2; tG+=t2.g*b2; tH+=t2.h*b2; tR+=t2.r*b2; tO+=t2.o*b2; tFm+=mix(vec3(1.),uGF[tI.z].rgb/uGA_[tI.z].rgb,uGF[tI.z].a)*b2; } }
float tRockW=tw_.b.w+tw_.c.x,tSnowW=tw_.c.w;
tA*=mix(vec3(1.),tFm,smoothstep(45.,170.,tDist)); tA*=mix(pwGroundTint(tM,tCv),vec3(1.),tSnowW*.92);
// --- forest floor: black soil in the gaps, leaves in every state of decay, damp hollows
float tFl=smoothstep(.22,.55,tM.A.r)*(1.-clamp(tRockW+tSnowW,0.,1.))*(1.-tCan),tNear=1.-smoothstep(25.,110.,tDist);
{ float gap=smoothstep(.10,.55,tH+(tM.m2.g-.5)*.35); tA*=mix(vec3(1.),mix(vec3(.24,.23,.24),vec3(1.06),gap),tFl*(.35+.65*tNear)); tA*=mix(vec3(1.),mix(vec3(.98,.86,.70),vec3(.56,.62,.57),smoothstep(.34,.66,tM.m2.r*.6+tM.m1.g*.4)),tFl); tG*=1.+.55*tFl*(1.-smoothstep(4.,26.,tDist)); }
// --- water: soaked banks, standing water
float tPor=mix(1.,.45,clamp(tRockW+tw_.b.y*.6,0.,1.))*(1.-tSnowW); float tBank=smoothstep(.85,.06,vWat+(tM.m2.g-.5)*.7+tH*.12)*(1.-smoothstep(500.,1100.,tDist)); float tWet=max(uWet*(.55+.45*smoothstep(-.1,.6,tN.y)),tBank)*(1.-tSnowW); tWet=max(tWet,tFl*(.22+.62*smoothstep(.40,.66,tM.m1.r*.55+tM.m2.g*.45)));
float tPud=0.; { float lv=max((uWet-.42)*1.15,max(tw_.a.y*.52,tFl*.29)-.12*uWet)+min(tCv,0.)*-.35; float fl=smoothstep(.955,.992,tN.y)*(1.-tSnowW)*(1.-smoothstep(120.,380.,tDist))*(1.-tCan)*step(.02,vWat); if(fl*lv>0.) tPud=smoothstep(0.,.07,lv*fl-(tH*.42+tM.m1.g*.42+tM.m2.r*.30-.12)); }
tWet=max(tWet,smoothstep(0.,.5,tPud)); tA*=mix(vec3(1.),mix(vec3(.42,.40,.37),vec3(.66),1.-tPor),tWet); tR=mix(tR,max(.16,tR*mix(.62,.40,tPor)),tWet); tR=mix(tR,.05,tPud); tA*=mix(1.,.62,tPud);
// --- normal
float tNs=mix(1.,.12,tPud); vec3 tGs=tG-tN*dot(tN,tG); tN=normalize(tN-tGs*tNs);
#ifndef P_NOUND
{ float u=(1.-smoothstep(60.,260.,tDist))*(1.-tRockW)*(1.-tPud); if(u>.01){ vec2 q=tW/9.7; float e=.021,c0=textureLod(uGroundMacro,q,3.).r; vec2 d=vec2(textureLod(uGroundMacro,q+vec2(e,0.),3.).r-c0,textureLod(uGroundMacro,q+vec2(0.,e),3.).r-c0); tN=normalize(tN-vec3(d.x,0.,d.y)*u*1.1); } }
#endif
tO=mix(tO,1.,tPud);
// --- light that three does not know about: far terrain shadow, horizon, canopy
float pwSelfShadow=tMicro; { vec2 q=texture(uFarSun,tW/8192.+.5).rg; float S=mix(q.x,q.y,uFarMix); pwSelfShadow*=smoothstep(-2.5,2.5+tDist*.0015,vRel.y+4.5-S); }
float tF=tM.A.r; pwSelfShadow*=1.-.72*smoothstep(450.,760.,tDist)*smoothstep(.3,.7,tF)*(1.-tCan); float pwSkyVis=tFn.w*mix(1.,tO,.92)*mix(1.,.36,tF*tF*(1.-tCan)); { vec3 q=vec3(tW.x,vRel.y,tW.y)-uPlayerPos; pwSkyVis*=1.-.62*exp(-dot(q,q)*5.5); }
diffuseColor.rgb=clamp(tA,.004,.92);
#ifdef P_FLAT
diffuseColor.rgb=vec3(.1); tN=tN0; tR=.9; pwSelfShadow=1.; pwSkyVis=1.;
#endif
`;
export const dirt = { value: 0 };
/** builds {main, holed, depth} materials for one detail level */
export function makeMaterials(ctx, U_, detail, extra = {}) {
  const vPars = GLSL_HEIGHT + WATER + VERT, vBegin = 'transformed=tVert(position); vRel=transformed; vWat=aPatch.z>9.?50.:tWat(transformed.xz+uTBase.xy,transformed.y); vTN=aPatch.z>3.?vec3(0.,1.,0.):tNormal(transformed.xz+uTBase.xy);';
  const mk = (holes) => patch(new THREE.MeshStandardMaterial({ roughness: 1, metalness: 0 }), { key: `terrain-${detail}-${holes ? 1 : 0}${Object.keys(extra).join()}`, uniforms: U_, defines: { T_DETAIL: detail, PW_NO_WET: '', PW_NO_CANOPY: '', PW_SKY_VIS: '', PW_SELF_SHADOW: '', ...(holes ? { T_HOLES: '' } : {}), ...extra }, vPars, vBegin, fPars: '#define PW_GROUND\nuniform sampler2D uMaskB,uGroundMacro;\n' + PARS + WEIGHTS + FRAG + (holes ? HOLES : ''), fMap: F_MAP, fRough: 'roughnessFactor=clamp(tR+min(tPix*.02,.1)*(1.-tWet),.045,1.);', fNormal: 'normal=normalize((viewMatrix*vec4(tN,0.)).xyz);' });
  const depth = shaderMaterial({ uniforms: { ...U_ }, vertexShader: `#include <pw_common>\n${GLSL_HEIGHT}${VERT}void main(){ vRel=tVert(position); vWat=0.; vTN=vec3(0.); gl_Position=projectionMatrix*modelViewMatrix*vec4(vRel,1.); }`, fragmentShader: `varying vec3 vRel; uniform vec4 uTBase;\n${HOLES}void main(){ if(uHoleN>0) tHole(vec3(vRel.x+uTBase.x,vRel.y,vRel.z+uTBase.y)); gl_FragColor=vec4(1.); }` });
  return { main: mk(false), holed: mk(true), depth };
}
