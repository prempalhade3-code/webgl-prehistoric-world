// Long-range terrain light, all on the GPU:
//  * farN  (2048^2, mips): normal.xz, curvature, sky visibility. Built once at load.
//  * sun   (1024^2 RG32F): "shadow height" S(x,z): a point is in terrain shadow when it lies below S. Found with log2 doubling sweeps towards the sun,
//    a couple of passes per frame while the sun moves; r = previous solution, g = newest, cross-faded with mixv. Nothing pops.
import * as THREE from 'three';
import { FullPass } from '../render/pipeline.js';
import { GLSL_HEIGHT } from '../world/worldmap.js';
const VS = 'in vec2 vUv; out vec4 o;\n';
const rt = (n, o) => { const t = new THREE.WebGLRenderTarget(n, n, { depthBuffer: false, stencilBuffer: false, generateMipmaps: false, minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter, ...o }); t.texture.wrapS = t.texture.wrapT = THREE.MirroredRepeatWrapping; return t; };
export class FarLight {
  constructor(ctx) {
    const r = this.r = ctx.renderer, H = ctx.world.heightUniforms, F = { type: THREE.FloatType, format: THREE.RedFormat }; this.N = 1024; r.getContext().getExtension('OES_texture_float_linear'); const keep = r.getRenderTarget();
    this.h8 = rt(1024, F); this.a = rt(1024, F); this.b = rt(1024, F); this.res = [rt(1024, { ...F, format: THREE.RGFormat }), rt(1024, { ...F, format: THREE.RGFormat })]; this.farN = rt(2048, { generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter }); this.farN.texture.anisotropy = 4;
    const G = 'precision highp int; precision highp usampler2D;\n' + GLSL_HEIGHT;
    new FullPass(VS + G + `void main(){ ivec2 p=ivec2(gl_FragCoord.xy)*4; float s=0.; for(int j=0;j<4;j++) for(int i=0;i<4;i++) s+=pwH_(p+ivec2(i,j)); o=vec4(s/16.*uHeightRange.x+uHeightRange.y); }`, { ...H }).render(r, this.h8);
    // sky visibility: horizon search in 16 directions out to 1.8 km, cosine weighted
    const vis = rt(1024, {}); new FullPass(VS + `uniform sampler2D tH; void main(){ float h=texture(tH,vUv).r+1.5, s=0.; for(int d=0;d<16;d++){ float a=(float(d)+.5)*.392699; vec2 v=vec2(cos(a),sin(a)); float m=0.; for(int k=1;k<=16;k++){ float t=9.*pow(1.39,float(k))-3.; m=max(m,(textureLod(tH,vUv+v*t/8192.,0.).r-h)/t); } s+=1.-m*m/(1.+m*m); } o=vec4(s/16.); }`, { tH: { value: this.h8.texture } }).render(r, vis);
    new FullPass(VS + G + `uniform sampler2D tV; void main(){ ivec2 p=ivec2(gl_FragCoord.xy)*2; float a=pwH_(p+ivec2(-1,0))+pwH_(p+ivec2(-1,1)),b=pwH_(p+ivec2(2,0))+pwH_(p+ivec2(2,1)),c=pwH_(p+ivec2(0,-1))+pwH_(p+ivec2(1,-1)),d=pwH_(p+ivec2(0,2))+pwH_(p+ivec2(1,2)); float k=uHeightRange.x*.5; vec3 n=normalize(vec3((a-b)*k,6.,(c-d)*k));
      float m=(pwH_(p)+pwH_(p+ivec2(1,1)))*.5,e=(pwH_(p+ivec2(-4,0))+pwH_(p+ivec2(5,0))+pwH_(p+ivec2(0,-4))+pwH_(p+ivec2(0,5)))*.25; float cv=clamp((m-e)*uHeightRange.x*.11,-1.,1.); cv=sign(cv)*sqrt(abs(cv)); o=vec4(n.xz*.5+.5,cv*.5+.5,texture(tV,vUv).r); }`, { ...H, tV: { value: vis.texture } }).render(r, this.farN);
    this.sweep = new FullPass(VS + `uniform sampler2D tS; uniform vec2 uD; uniform float uT; void main(){ float a=texture(tS,vUv).r,b=texture(tS,vUv+uD).r-uT; o=vec4(max(a,b)); }`, { tS: { value: null }, uD: { value: new THREE.Vector2() }, uT: { value: 0 } });
    this.first = new FullPass(VS + `uniform sampler2D tS; uniform vec2 uD; uniform float uT; void main(){ o=vec4(texture(tS,vUv+uD).r-uT); }`, this.sweep.u); this.resolve = new FullPass(VS + `uniform sampler2D tP,tS; uniform float uK; void main(){ float p=texture(tP,vUv).g,s=texture(tS,vUv).r; o=vec4(mix(p,s,uK),s,0.,0.); }`, { tP: { value: null }, tS: { value: null }, uK: { value: 0 } });
    r.setRenderTarget(keep); this.cur = 0; this.k = -1; this.dir = new THREE.Vector3(0, -2, 0); this.tan = 1; this.u = { uFarN: { value: this.farN.texture }, uFarSun: { value: this.res[0].texture }, uFarMix: { value: 1 } }; this.last = null; this._vis = vis;
  }
  _pass() { // k = 0 first step of 8 m, then doubling
    const u = this.sweep.u, st = 8 * 2 ** Math.max(0, this.k - 1); u.uD.value.set(this.hx * st / 8192, this.hz * st / 8192); u.uT.value = st * this.tan;
    if (this.k === 0) { u.tS.value = this.h8.texture; this.first.render(this.r, this.a); this.src = this.a; this.dst = this.b; } else { u.tS.value = this.src.texture; this.sweep.render(this.r, this.dst); const t = this.src; this.src = this.dst; this.dst = t; }
    this.k++;
  }
  _finish(jump) { const n = this.res[this.cur ^= 1], q = this.resolve.u; q.tP.value = this.res[this.cur ^ 1].texture; q.tS.value = this.src.texture; q.uK.value = jump ? 1 : 0; this.resolve.render(this.r, n); this.u.uFarSun.value = n.texture; this.u.uFarMix.value = jump ? 1 : 0; this.k = -1; }
  update(sun, dt) {
    const m = this.u.uFarMix; if (m.value < 1) m.value = Math.min(1, m.value + dt / .9 + 1e-3); const need = this.k >= 0 || (m.value >= 1 && this.dir.dot(sun) < .9999985); if (!need) return; const keep = this.r.getRenderTarget(); let jump = false;
    if (this.k < 0 || this.dir.dot(sun) < .9995) { jump = this.dir.dot(sun) < .9995; this.dir.copy(sun); const l = Math.hypot(sun.x, sun.z) || 1e-4; this.hx = sun.x / l; this.hz = sun.z / l; this.tan = Math.max(sun.y, .012) / l; this.k = 0; const far = 1900 / this.tan; this.nk = Math.max(2, Math.min(11, Math.ceil(Math.log2(far / 8)) + 1)); }
    for (let i = 0; i < (jump ? 99 : 2) && this.k < this.nk; i++) this._pass(); if (this.k >= this.nk) this._finish(jump); this.r.setRenderTarget(keep);
  }
}
