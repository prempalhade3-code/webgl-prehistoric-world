// Interactive height field around the camera: wave equation + foam that drifts with the river, 320^2 cells of 15 cm (48 m).
import * as THREE from 'three';
import { GLSL_HEIGHT } from '../world/worldmap.js';
import { Pass } from './waves.js';
import { SIM_N as N, SIM_CELL as C } from './glsl.js';
const MAXD = 24;
export class Ripples {
  constructor(renderer, world) {
    this.r = renderer; const mk = () => new THREE.WebGLRenderTarget(N, N, { type: THREE.HalfFloatType, format: THREE.RGBAFormat, depthBuffer: false, minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter, wrapS: THREE.ClampToEdgeWrapping, wrapT: THREE.ClampToEdgeWrapping }); this.a = mk(); this.b = mk(); this.org = new THREE.Vector2(1e9, 0); this.drops = Array.from({ length: MAXD }, () => new THREE.Vector4()); this.kind = Array.from({ length: MAXD }, () => new THREE.Vector4()); this.n = 0; this.acc = 0; this.live = 0; this.xf = { value: new THREE.Vector4(0, 0, 1 / (N * C), 1 / N) }; this.tex = { value: this.a.texture };
    this.u = { S: { value: null }, uShift: { value: new THREE.Vector2() }, uOrg: { value: new THREE.Vector2() }, uDrop: { value: this.drops }, uKind: { value: this.kind }, uN: { value: 0 }, uDtS: { value: 1 / 60 }, uFlow: { value: world.flowTex }, ...world.heightUniforms, ...world.waterUniforms };
    this.pass = new Pass(`${GLSL_HEIGHT} out vec4 o; uniform sampler2D S,uFlow; uniform highp usampler2D uWaterTex; uniform vec2 uShift,uOrg,uWaterRange; uniform vec4 uDrop[${MAXD}],uKind[${MAXD}]; uniform int uN; uniform float uDtS; const float C=${C}, I=1./${N}.;
void main(){ vec2 g=gl_FragCoord.xy; vec2 wp=uOrg+g*C; vec2 fl=(texture(uFlow,wp/8192.+.5).rg-.5)*10.; if(dot(fl,fl)<.03) fl=vec2(0); vec2 uv=(g+uShift-fl*uDtS/C)*I; if(any(lessThan(uv,vec2(0)))||any(greaterThan(uv,vec2(1)))){ o=vec4(0); return; }
 vec4 c=texture(S,uv); vec4 l=texture(S,uv-vec2(I,0)),r=texture(S,uv+vec2(I,0)),d=texture(S,uv-vec2(0,I)),u=texture(S,uv+vec2(0,I)); float h=c.r; float lap=mix(h,l.r,l.a)+mix(h,r.r,r.a)+mix(h,d.r,d.a)+mix(h,u.r,u.a)-4.*h; float hv=mix(0.,(l.g+r.g+d.g+u.g)*.25-c.g,.06);
 float v=(c.g+lap*.040+hv)*.9945; h=(h+v)*.9985; float f=c.b*(1.-uDtS*.42)+((l.b+r.b+d.b+u.b)*.25-c.b)*.10; f=max(0.,f-uDtS*.015);
 for(int i=0;i<uN;i++){ vec4 q=uDrop[i]; vec2 e=wp-q.xy; float R=max(q.z,C*1.3); float x=dot(e,e)/(R*R); if(x<6.){ float k=exp(-x); v+=q.w*(1.-x)*k*.055; f+=uKind[i].x*k*uDtS*4.; } }
 uint w=texelFetch(uWaterTex,ivec2(clamp((wp+4096.)*.25,vec2(0),vec2(2047))),0).r; float lv=w>0u?float(w-1u)*uWaterRange.x+uWaterRange.y:-999.; float wet=smoothstep(-.05,.1,lv-pwHeightL(wp)); vec2 b=min(g,${N}.-g); float ed=smoothstep(0.,14.,min(b.x,b.y)); o=vec4(clamp(h,-1.,1.)*mix(.9,1.,wet)*mix(.93,1.,ed),v*mix(.9,1.,ed),min(f,1.4),wet); }`, this.u);
  }
  add(x, z, r, s, foam = 0) { if (Math.abs(x - this.org.x - N * C / 2) > N * C || Math.abs(z - this.org.y - N * C / 2) > N * C) { if (this.org.x < 1e8) return; } this.live = 9; if (this.n >= MAXD) { const i = (Math.random() * MAXD) | 0; if (Math.abs(this.drops[i].w) > Math.abs(s)) return; this.drops[i].set(x, z, r, s); this.kind[i].x = foam; return; } this.drops[this.n].set(x, z, r, s); this.kind[this.n++].x = foam; }
  update(cam, dt) {
    if (this.live <= 0) { this.xf.value.x = 1e9; this.n = 0; this.org.x = 1e9; return false; } this.live -= dt; if (dt <= 0) return false; this.acc = Math.min(this.acc + dt, 1 / 28); let first = true; const old = this.r.getRenderTarget();
    while (this.acc >= 1 / 62) { this.acc -= 1 / 60; const ox = Math.round((cam.x - N * C / 2) / C) * C, oz = Math.round((cam.z - N * C / 2) / C) * C, U = this.u; if (Math.abs(ox - this.org.x) > 40 || Math.abs(oz - this.org.y) > 40) { U.uShift.value.set(1e6, 0); } else U.uShift.value.set(Math.round((ox - this.org.x) / C), Math.round((oz - this.org.y) / C)); this.org.set(ox, oz); U.uOrg.value.set(ox, oz); U.S.value = this.a.texture; U.uN.value = first ? this.n : 0; first = false; this.pass.render(this.r, this.b); const t = this.a; this.a = this.b; this.b = t; }
    if (!first) this.n = 0; this.r.setRenderTarget(old); this.xf.value.x = this.org.x; this.xf.value.y = this.org.y; this.tex.value = this.a.texture; return !first;
  }
}
