// Temporal anti-aliasing with upsampling: jittered internal-resolution frames are accumulated into an output-resolution history.
import * as THREE from 'three';
import { U } from '../core/globals.js';
import { FullPass, rt, GLSL_DEPTH, GLSL_COLOR } from './fullpass.js';
export function halton(i, b) { let f = 1, r = 0; while (i > 0) { f /= b; r += f * (i % b); i = Math.floor(i / b); } return r; }
const FRAG = `${GLSL_DEPTH} ${GLSL_COLOR}
in vec2 vUv; out vec4 o; uniform sampler2D tScene,tDepth,tHist,tPrevZ,tVel; uniform vec2 uFull,uOut,uJit; uniform mat4 uReproj; uniform float uExp,uReset,uHasVel,uStill;
vec3 tm(vec3 c){ c*=uExp; return c/(1.+luma(c)); } vec3 itm(vec3 c){ return c/(max(1.-luma(c),1e-3)*uExp); } // weights at display exposure, so sky gaps in dark foliage do not win
vec4 hist(vec2 uv){ // 5-tap Catmull-Rom
  vec2 p=uv*uOut,c=floor(p-.5)+.5,f=p-c,f2=f*f,f3=f2*f; vec2 w0=-.5*f3+f2-.5*f,w1=1.5*f3-2.5*f2+1.,w3=.5*f3-.5*f2,w2=1.-w0-w1-w3,w12=w1+w2; vec2 t0=(c-1.)/uOut,t3=(c+2.)/uOut,t12=(c+w2/w12)/uOut;
  vec4 a=texture(tHist,t12); vec3 s=a.rgb*(w12.x*w12.y); float w=w12.x*w12.y; float k; k=w12.x*w0.y; s+=texture(tHist,vec2(t12.x,t0.y)).rgb*k; w+=k; k=w0.x*w12.y; s+=texture(tHist,vec2(t0.x,t12.y)).rgb*k; w+=k; k=w3.x*w12.y; s+=texture(tHist,vec2(t3.x,t12.y)).rgb*k; w+=k; k=w12.x*w3.y; s+=texture(tHist,vec2(t12.x,t3.y)).rgb*k; w+=k;
  return vec4(max(s/w,vec3(0.)),a.a); }
void main(){
  vec2 jp=vUv*uFull+uJit; ivec2 M=ivec2(uFull)-1,c=clamp(ivec2(floor(jp)),ivec2(0),M); vec2 d0=vec2(c)+.5-jp;
  float up=uOut.x/uFull.x; // >1 when upsampling: sharper reconstruction kernel
  vec3 m1=vec3(0.),m2=vec3(0.),cur=vec3(0.),mn=vec3(1e9),mx=vec3(-1e9); float wc=0.,wm=0.,react=0.,best=0.; float near=1e9,far=0.; ivec2 nq=c;
  for(int y=-1;y<=1;y++) for(int x=-1;x<=1;x++){ ivec2 q=clamp(c+ivec2(x,y),ivec2(0),M);
    if((x==0)==(y==0)){ float z=linZ(texelFetch(tDepth,q,0).r); if(z<near){ near=z; nq=q; } far=max(far,z); }
    vec4 s=texelFetch(tScene,q,0); vec3 k=toYCC(tm(max(s.rgb,vec3(0.)))); vec2 e=d0+vec2(x,y); float d2=dot(e,e); float w=exp(-d2*(1.9+.9*(up-1.))); cur+=k*w; wc+=w; best=max(best,exp(-d2*2.2*up*up));
    float wv=1.; m1+=k*wv; m2+=k*k*wv; wm+=wv; mn=min(mn,k); mx=max(mx,k); react=max(react,s.a*(1.-.35*step(.5,d2))); }
  cur/=wc; m1/=wm; vec3 sd=sqrt(max(m2/wm-m1*m1,vec3(0.)));
  // motion of the closest surface in the neighbourhood
  vec2 quv=(vec2(nq)+.5)/uFull; vec4 pc=uReproj*vec4(viewPos(quv,min(near,60000.)),1.); vec2 mv=pc.xy/pc.w*.5+.5-(vec2(nq)+.5-uJit)/uFull; float moving=0.;
  if(uHasVel>.5){ vec2 v=texelFetch(tVel,nq,0).xy; if(v.x<50.){ mv=v; moving=1.; } }
  vec2 hu=vUv+mv; float px=length(mv*uOut);
  if(uReset>.5||pc.w<=0.||any(lessThan(hu,vec2(0.)))||any(greaterThan(hu,vec2(1.)))){ o=vec4(itm(fromYCC(cur)),best); return; }
  vec4 hs=hist(hu); vec3 h=toYCC(tm(hs.rgb)); float n=hs.a;
  // was this surface visible last frame? compare with last frame's depth
  float e=pc.w; ivec2 PM=textureSize(tPrevZ,0)-1,pb=ivec2(floor(hu*vec2(textureSize(tPrevZ,0))-.5)); vec4 pz=vec4(texelFetch(tPrevZ,clamp(pb,ivec2(0),PM),0).r,texelFetch(tPrevZ,clamp(pb+ivec2(1,0),ivec2(0),PM),0).r,texelFetch(tPrevZ,clamp(pb+ivec2(0,1),ivec2(0),PM),0).r,texelFetch(tPrevZ,clamp(pb+1,ivec2(0),PM),0).r); vec4 dz=abs(pz-e); float er=min(min(dz.x,dz.y),min(dz.z,dz.w)); float tol=e*.03+(far-near)*.7+.03; float dis=moving>.5?0.:smoothstep(tol,tol*3.,er);
  float motion=clamp(px*.25,0.,1.); float g=mix(mix(1.55,1.05,motion),.8,max(dis,react*.6)); 
  vec3 lo=max(m1-sd*g,mn-sd*.25),hi=min(m1+sd*g,mx+sd*.25); // clip the history towards the mean of the neighbourhood box
  vec3 ce=.5*(lo+hi),ex=.5*(hi-lo)+1e-4,dv=h-ce,a=abs(dv/ex); float mxa=max(a.x,max(a.y,a.z)); float clipd=0.; if(mxa>1.){ h=ce+dv/mxa; clipd=1.-1./mxa; }
  n*=1.-.75*max(dis,.0); n*=1.-.55*clipd*motion; float nmax=mix(mix(18.,9.,motion),2.5,max(react,dis)); n=min(n,nmax);
  float wcur=max(best,.06); // a sample far from this output pixel says little about it
  // keep thin bright/dark details from flickering: distrust samples whose luminance jumps against a history that survived clipping
  float lu=abs(cur.x-h.x)/max(max(cur.x,h.x),.04); wcur*=mix(1.,mix(.35,1.,(1.-lu)*(1.-lu)),(1.-motion)*(1.-react)*(1.-dis)*.8);
  float b=wcur/(n+wcur); vec3 r=mix(h,cur,b); o=vec4(itm(fromYCC(r)),n+wcur); if(any(isnan(o))||any(isinf(o))) o=vec4(0.,0.,0.,0.); }`;
export class TAA {
  constructor(S, exposure = { value: 1 }) {
    this.S = S; this.i = 0; this.reset = true; this.phase = 0; this.jitter = new THREE.Vector2();
    this.pass = new FullPass(FRAG, { tScene: { value: null }, tDepth: { value: null }, tHist: { value: null }, tPrevZ: { value: null }, tVel: { value: null }, uFull: S.uFull, uOut: S.uOut, uJit: { value: this.jitter }, uReproj: S.uReproj, uLin: S.uLin, uInfo: S.uInfo, uExp: exposure, uReset: { value: 1 }, uHasVel: { value: 0 }, uStill: { value: 0 } });
  }
  resize(ow, oh) { this.h0?.dispose(); this.h1?.dispose(); this.h0 = rt(ow, oh); this.h1 = rt(ow, oh); this.reset = true; }
  /** sub-pixel offset in internal pixels for this frame */
  next(ratio) { const len = Math.min(48, Math.ceil(8 * ratio * ratio)); this.phase = (this.phase + 1) % len; this.jitter.set(halton(this.phase + 1, 2) - .5, halton(this.phase + 1, 3) - .5); return this.jitter; }
  render(r, scene, depth, prevZ, vel) {
    const u = this.pass.u, out = this.i ? this.h0 : this.h1, prev = this.i ? this.h1 : this.h0; this.i ^= 1; u.tScene.value = scene; u.tDepth.value = depth; u.tHist.value = prev.texture; u.tPrevZ.value = prevZ; u.tVel.value = vel; u.uHasVel.value = vel ? 1 : 0; u.uReset.value = this.reset ? 1 : 0; this.reset = false; this.pass.render(r, out); return this.last = out;
  }
}
