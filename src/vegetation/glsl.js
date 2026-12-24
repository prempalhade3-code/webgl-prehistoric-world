// Shared vertex code: instance fetch, hierarchical wind, push bending, shake. Used identically by colour, depth and impostor passes.
export const MAXDRAW = 288, MAXV = 96;
export const VEG_FETCH = /* glsl */`
uniform highp sampler2D uInst; uniform highp usampler2D uList; uniform highp sampler2D uMeta; uniform ivec4 uBase[${MAXDRAW / 4}];
#ifndef GL_ANGLE_multi_draw
uniform int uDrawId;
#define VEG_DRAW uDrawId
#else
#define VEG_DRAW gl_DrawID
#endif
vec4 gI0,gI1,gM0,gM1,gM2; float gSeed,gFade; int gVar; vec2 gCS;
int vegBase(){ int d=VEG_DRAW; return uBase[d>>2][d&3]; }
void vegSlot(int slot){ ivec2 t=ivec2((slot&511)*2,slot>>9); gI0=texelFetch(uInst,t,0); gI1=texelFetch(uInst,t+ivec2(1,0),0); gVar=int(gI1.y); gSeed=fract(gI1.y); gM0=texelFetch(uMeta,ivec2(gVar,0),0); gM1=texelFetch(uMeta,ivec2(gVar,1),0); gM2=texelFetch(uMeta,ivec2(gVar,2),0); gCS=vec2(cos(gI1.x),sin(gI1.x)); }
void vegFetch(){ int k=vegBase()+gl_InstanceID; uint e=texelFetch(uList,ivec2(k&1023,k>>10),0).r; vegSlot(int(e&0x3FFFFu)); float f=float((e>>18)&127u)/127.; uint m=(e>>25)&3u; gFade=m==0u?2.:(m==1u?f:-f-.0001); }
/** trees only (gM2.w = trunk radius): individual girth, tapering to 1 away from the bole, and lean per metre of height. girthOf in index.js mirrors vegGirth */
float vegGirth(){ float a=fract(gSeed*5.77); return .78+.6*a*a; }
vec2 vegLean(){ vec2 a=fract(gSeed*vec2(17.31,31.77))*2.-1.; return a*abs(a)*.085/(1.+gM2.w); }
vec3 vegRot(vec3 p){ return vec3(gCS.x*p.x+gCS.y*p.z,p.y,-gCS.y*p.x+gCS.x*p.z); }
`;
export const VEG_WIND = /* glsl */`
uniform vec4 uShake[4]; uniform vec4 uPush[12]; uniform int uPushN;
/** p: rotated, scaled offset from the plant base; c: vertex colour (flex, phase, ao, leaf) */
vec3 vegWind(vec3 p,vec3 base,vec4 c,float H,float flex,float small){
  float h=clamp(p.y/H,0.,1.15), g=pwGust(base.xz), gl=pwGust(base.xz+p.xz*2.+p.y*.6), sd=gSeed*6.2832; vec2 dir=uWind.xy, side=vec2(-dir.y,dir.x);
  float w0=1.9/sqrt(max(H,.6)*.32+.4);                                                             // natural frequency falls with height
  float trunk=h*h*H*.045*flex*(g*(.55+.45*sin(uTime*w0+sd))+.05*sin(uTime*w0*.7+sd*3.)*uWind.z);
  float cross_=h*h*H*.016*flex*g*sin(uTime*w0*1.27+sd*2.);
  float bp=c.g*6.2832+sd, L=c.r*(small>.5?min(H,1.6)*.16:.42)*flex;
  float br=L*gl*(.5+.5*sin(uTime*(2.2+c.g*1.4)+bp)), bu=L*gl*.55*sin(uTime*(2.9+c.g*1.9)+bp*1.7);
  float fl=c.a*c.r*(.012+.035*gl)*(small>.5?.6:1.)*sin(uTime*(9.+6.*c.g)+dot(p,vec3(5.1,3.7,4.3))+bp);
  vec3 o=vec3(dir.x*(trunk+br)+side.x*(cross_+fl),bu+fl*.8,dir.y*(trunk+br)+side.y*(cross_+fl));
  for(int i=0;i<4;i++){ if(uShake[i].z>0.){ float a=uTime-uShake[i].w, d=distance(base.xz,uShake[i].xy); float k=uShake[i].z*exp(-d*.22)*exp(-a*1.5)*step(d,14.); o.xz+=k*h*vec2(sin(a*23.+sd),cos(a*19.+sd))*(.05*H*h*.35+.12*c.r); o.y+=k*c.r*.12*sin(a*31.+bp); } }
  o.y-=dot(o.xz,o.xz)/(2.*max(p.y,.4))*.8;
  if(small>.5){ for(int i=0;i<uPushN;i++){ vec3 q=base+p-uPush[i].xyz; float R=uPush[i].w+.35*min(H,1.5), d=length(q.xz); if(d<R&&abs(q.y)<R+1.2){ float k=1.-d/R; k=k*k*(3.-2.*k)*smoothstep(0.,.35,h+c.r*.3); vec2 a=d>.01?q.xz/d:dir; o.xz+=a*k*R*.7*min(1.,H); o.y-=k*min(p.y,1.2)*.62; } } }
  return p+o;
}
`;
export const VEG_VARY = /* glsl */`varying vec4 vVeg; varying vec4 vVg2; varying vec3 vVg3; flat varying vec4 vVgT;`;
