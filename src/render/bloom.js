// Physically based bloom: progressive 13-tap downsample, 3x3 tent upsample. Also provides the small mip that drives auto exposure.
import * as THREE from 'three';
import { FullPass, rt, GLSL_COLOR } from './fullpass.js';
const DOWN = `${GLSL_COLOR} in vec2 vUv; out vec4 o; uniform sampler2D tSrc; uniform vec2 uT; uniform float uFirst; vec3 S(float x,float y){ return min(texture(tSrc,vUv+uT*vec2(x,y)).rgb,vec3(600.)); } float K(vec3 c){ return uFirst>.5?1./(1.+luma(c)*.35):1.; }
void main(){ vec3 a=S(-2.,2.),b=S(0.,2.),c=S(2.,2.),d=S(-2.,0.),e=S(0.,0.),f=S(2.,0.),g=S(-2.,-2.),h=S(0.,-2.),i=S(2.,-2.),j=S(-1.,1.),k=S(1.,1.),l=S(-1.,-1.),m=S(1.,-1.);
  vec3 q0=(j+k+l+m)*.25,q1=(a+b+d+e)*.25,q2=(b+c+e+f)*.25,q3=(d+e+g+h)*.25,q4=(e+f+h+i)*.25; float w0=.5*K(q0),w1=.125*K(q1),w2=.125*K(q2),w3=.125*K(q3),w4=.125*K(q4); o=vec4((q0*w0+q1*w1+q2*w2+q3*w3+q4*w4)/(w0+w1+w2+w3+w4),1.); if(any(isnan(o))||any(isinf(o))) o=vec4(0.); }`;
const UP = `in vec2 vUv; out vec4 o; uniform sampler2D tSrc; uniform vec2 uT; uniform float uK; vec3 S(float x,float y){ return texture(tSrc,vUv+uT*vec2(x,y)).rgb; }
void main(){ vec3 c=S(0.,0.)*4.+(S(-1.,0.)+S(1.,0.)+S(0.,-1.)+S(0.,1.))*2.+S(-1.,-1.)+S(1.,-1.)+S(-1.,1.)+S(1.,1.); o=vec4(c*(uK/16.),1.); }`;
export class Bloom {
  constructor() { this.down = new FullPass(DOWN, { tSrc: { value: null }, uT: { value: new THREE.Vector2() }, uFirst: { value: 1 } }); this.up = new FullPass(UP, { tSrc: { value: null }, uT: { value: new THREE.Vector2() }, uK: { value: 1 } }, { blending: THREE.CustomBlending, blendEquation: THREE.AddEquation, blendSrc: THREE.OneFactor, blendDst: THREE.OneFactor, transparent: true }); this.m = []; }
  resize(ow, oh, levels = 6) { for (const t of this.m) t.dispose(); this.m = []; let w = ow, h = oh; for (let i = 0; i < levels; i++) { w = Math.max(2, w >> 1); h = Math.max(2, h >> 1); this.m.push(rt(w, h, { format: THREE.RGBFormat, type: THREE.UnsignedInt101111Type })); if (h < 12) break; } }
  downsample(r, src, n = this.m.length) { let s = src; const u = this.down.u; for (let i = 0; i < n; i++) { u.tSrc.value = s.texture; u.uT.value.set(1 / s.width, 1 / s.height); u.uFirst.value = i ? 0 : 1; this.down.render(r, this.m[i]); s = this.m[i]; } }
  upsample(r) { const u = this.up.u; for (let i = this.m.length - 1; i > 0; i--) { const s = this.m[i]; u.tSrc.value = s.texture; u.uT.value.set(1 / s.width, 1 / s.height); u.uK.value = i === this.m.length - 1 ? 1 : .92; this.up.render(r, this.m[i - 1]); } return this.m[0]; }
  get gain() { let s = 0, k = 1; for (let i = 0; i < this.m.length; i++) { s += k; k *= .92; } return 1 / s; }   // normalises the sum of all levels to unit energy
}
