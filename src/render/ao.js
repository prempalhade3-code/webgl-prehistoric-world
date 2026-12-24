// Half-resolution ground-truth ambient occlusion + short contact shadows towards the sun. Output RG8: r = ambient visibility, g = sun visibility.
import * as THREE from 'three';
import { U } from '../core/globals.js';
import { FullPass, rt, GLSL_DEPTH, GLSL_NOISE, FLOAT } from './fullpass.js';

/** point-samples full-res depth to half-res linear depth. The sampled corner of each 2x2 quad rotates per frame, so temporal AA sees all of them. */
export class DepthHalf {
  constructor(S) { this.pass = new FullPass(`${GLSL_DEPTH} uniform sampler2D tDepth; uniform ivec2 uOff; out float o; void main(){ ivec2 p=min(ivec2(gl_FragCoord.xy)*2+uOff,textureSize(tDepth,0)-1); o=min(linZ(texelFetch(tDepth,p,0).r),60000.); }`, { tDepth: { value: null }, uOff: S.uOff, uLin: S.uLin, uInfo: S.uInfo }); }
  render(r, depth, target) { this.pass.u.tDepth.value = depth; this.pass.render(r, target); }
}
const AO_FRAG = (sl, st, cs) => `
#define SLICES ${sl}
#define STEPS ${st}
#define CSTEPS ${cs}
${GLSL_DEPTH} ${GLSL_NOISE}
uniform sampler2D tHZ; uniform ivec2 uOff; uniform vec2 uFull,uProj,uPJ; uniform float uPx,uPhase; uniform vec3 uSunV; out vec4 o; ivec2 M;
float Z(ivec2 h){ return texelFetch(tHZ,clamp(h,ivec2(0),M),0).r; }
vec3 P(ivec2 h){ h=clamp(h,ivec2(0),M); return viewPos((vec2(h*2+uOff)+.5)/uFull,texelFetch(tHZ,h,0).r); }
float facos(float x){ float a=abs(x); float r=(-.156583*a+1.570796)*sqrt(max(0.,1.-a)); return x>=0.?r:3.141593-r; }
void main(){
  M=textureSize(tHZ,0)-1; ivec2 h=ivec2(gl_FragCoord.xy); vec3 p=P(h); float V=-p.z; if(V>900.){ o=vec4(1.); return; }
  // normal from the flatter neighbour on each axis (keeps silhouettes clean)
  vec3 l=P(h-ivec2(1,0)),r=P(h+ivec2(1,0)),d=P(h-ivec2(0,1)),u=P(h+ivec2(0,1)); vec3 dx=abs(l.z-p.z)<abs(r.z-p.z)?p-l:r-p, dy=abs(d.z-p.z)<abs(u.z-p.z)?p-d:u-p; vec3 N=normalize(cross(dx,dy));
  vec3 E=normalize(-p); if(dot(N,E)<.02) N=normalize(N+E*(.02-dot(N,E)));
  float n0=ign(gl_FragCoord.xy+5.588238*uPhase),n1=fract(ign(gl_FragCoord.yx*1.31+17.+3.7*uPhase)+uPhase*.61803);
  float R=1.15+V*.035,px=R*uPx/V; float mx=float(M.y)*.16; if(px>mx){ R*=mx/px; px=mx; }
  float vis=0.; float fo=R*.5;
  for(int s=0;s<SLICES;s++){
    float phi=(float(s)+n0)*3.141593/float(SLICES); vec2 w=vec2(cos(phi),sin(phi)); vec3 D=vec3(w,0.),O=D-dot(D,E)*E,A=normalize(cross(O,E)),PN=N-A*dot(N,A);
    float pl=length(PN)+1e-5,cn=clamp(dot(PN,E)/pl,0.,1.),n=sign(dot(O,PN))*facos(cn); float lo0=cos(n+1.570796),lo1=cos(n-1.570796),h0=lo0,h1=lo1;
    for(int j=0;j<STEPS;j++){
      float t=(float(j)+fract(n1+float(s)*.37))/float(STEPS); t=t*t*px+1.; ivec2 of=ivec2(round(w*t)); vec3 a=P(h+of)-p,b=P(h-of)-p;
      float la=length(a),lb=length(b); // samples far in front of the surface are thin things (leaves, stems): let them occlude less
      float wa=clamp((R-length(vec3(a.xy,a.z*1.6)))/fo,0.,1.),wb=clamp((R-length(vec3(b.xy,b.z*1.6)))/fo,0.,1.);
      h0=max(h0,mix(lo0,dot(a/la,E),wa)); h1=max(h1,mix(lo1,dot(b/lb,E),wb)); }
    float a0=-facos(h1),a1=facos(h0),sn=sin(n); vis+=pl*((cn+2.*a0*sn-cos(2.*a0-n))+(cn+2.*a1*sn-cos(2.*a1-n)))*.25; }
  vis=clamp(vis/float(SLICES),0.,1.); vis=mix(vis,1.,smoothstep(400.,900.,V));
  // contact shadow: a short ray towards the sun through the depth buffer
  float c=1.;
#if CSTEPS > 0
  if(V<60.){ float L=min(.24+V*.03,1.2),bias=.004+V*.0035,th=.10+V*.012; vec3 q0=p+N*bias*1.2,sv=uSunV*L;
    for(int i=0;i<CSTEPS;i++){ float t=(float(i)+n1)/float(CSTEPS); t=t*t*.85+t*.15; vec3 q=q0+sv*t; float qz=-q.z; if(qz<.1) break; vec2 uv=((q.xy/qz)*uProj-uPJ)*.5+.5; if(any(lessThan(uv,vec2(0.)))||any(greaterThan(uv,vec2(1.)))) break;
      float dz=qz-Z(ivec2((uv*uFull-vec2(uOff))*.5)); if(dz>bias*.8&&dz<th){ c=smoothstep(.55,1.,t); break; } }
    c=mix(c,1.,smoothstep(35.,60.,V)); }
#endif
  o=vec4(vis,c,0.,1.); }`;
const BLUR = `uniform sampler2D tAO,tHZ; out vec4 o;
void main(){ ivec2 h=ivec2(gl_FragCoord.xy),M=textureSize(tHZ,0)-1; float z=texelFetch(tHZ,h,0).r; float zx=min(abs(texelFetch(tHZ,min(h+ivec2(1,0),M),0).r-z),abs(texelFetch(tHZ,max(h-ivec2(1,0),ivec2(0)),0).r-z)),zy=min(abs(texelFetch(tHZ,min(h+ivec2(0,1),M),0).r-z),abs(texelFetch(tHZ,max(h-ivec2(0,1),ivec2(0)),0).r-z)); float tol=z*.012+(zx+zy)*1.5; vec2 s=vec2(0.); float w=0.;
  for(int y=-1;y<=2;y++) for(int x=-1;x<=2;x++){ ivec2 q=clamp(h+ivec2(x,y),ivec2(0),M); float k=max(0.,1.-abs(texelFetch(tHZ,q,0).r-z)/tol); k*=(x==0&&y==0)?1.6:1.; s+=texelFetch(tAO,q,0).rg*k; w+=k; } o=vec4(s/max(w,1e-4),0.,1.); }`;
export class AO {
  constructor(S) {
    this.S = S; const u = { tHZ: { value: null }, uOff: S.uOff, uFull: S.uFull, uLin: S.uLin, uInfo: S.uInfo, uProj: S.uProj, uPJ: S.uPJ, uPx: { value: 1 }, uPhase: U.uTaaPhase, uSunV: { value: new THREE.Vector3() } };
    this.pass = new FullPass(AO_FRAG(2, 3, 7), u); this.blur = new FullPass(BLUR, { tAO: { value: null }, tHZ: { value: null } });
  }
  resize(hw, hh) { this.a?.dispose(); this.b?.dispose(); const o = { type: THREE.UnsignedByteType, format: THREE.RGFormat, minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter }; this.a = rt(hw, hh, o); this.b = rt(hw, hh, o); this.hh = hh; }
  render(r, camera, hz) {
    const u = this.pass.u; u.tHZ.value = hz.texture; u.uPx.value = .5 * this.hh * camera.projectionMatrix.elements[5]; u.uSunV.value.copy(U.uSunDir.value).transformDirection(camera.matrixWorldInverse); this.pass.render(r, this.a);
    this.blur.u.tAO.value = this.a.texture; this.blur.u.tHZ.value = hz.texture; this.blur.render(r, this.b); return this.b;
  }
}
