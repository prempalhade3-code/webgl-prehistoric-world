// Fullscreen pass helper + GLSL shared by the post chain.
import * as THREE from 'three';
export const FS_VERT = `out vec2 vUv; void main(){ vUv=vec2((gl_VertexID<<1)&2,gl_VertexID&2); gl_Position=vec4(vUv*2.-1.,0.,1.); }`;
const tri = new THREE.BufferGeometry(); tri.setAttribute('position', new THREE.BufferAttribute(new Float32Array(9), 3)); tri.setDrawRange(0, 3);
const cam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1); cam.matrixWorldAutoUpdate = false;
export class FullPass {
  constructor(frag, uniforms = {}, o = {}) {
    this.mat = new THREE.RawShaderMaterial({ glslVersion: THREE.GLSL3, vertexShader: 'precision highp float;\n' + FS_VERT, fragmentShader: 'precision highp float; precision highp int; precision highp sampler2D; precision highp sampler2DShadow; precision highp sampler2DArray; precision highp sampler3D;\n' + frag, uniforms, depthTest: false, depthWrite: false, blending: THREE.NoBlending, ...o });
    this.mesh = new THREE.Mesh(tri, this.mat); this.mesh.frustumCulled = false; this.scene = new THREE.Scene(); this.scene.add(this.mesh); this.scene.matrixWorldAutoUpdate = false; this.cam = cam; this.u = uniforms;
  }
  render(r, target) { r.setRenderTarget(target); r.render(this.scene, this.cam); }
}
export const HALF = THREE.HalfFloatType, FLOAT = THREE.FloatType;
export const rt = (w, h, o = {}) => new THREE.WebGLRenderTarget(Math.max(1, w | 0), Math.max(1, h | 0), { type: HALF, format: THREE.RGBAFormat, minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter, generateMipmaps: false, depthBuffer: false, ...o });
/** linear view depth from a depth sample: V = uLin.x/(d+uLin.y) (works for reversed and standard depth). view.xy = (uv*uInfo.xy+uInfo.zw)*V */
export const GLSL_DEPTH = `uniform vec2 uLin; uniform vec4 uInfo; float linZ(float d){ return uLin.x/(d+uLin.y); } vec3 viewPos(vec2 uv,float V){ return vec3((uv*uInfo.xy+uInfo.zw)*V,-V); }`;
export const GLSL_NOISE = `float ign(vec2 p){ return fract(52.9829189*fract(dot(p,vec2(.06711056,.00583715)))); } float h12(vec2 p){ vec3 q=fract(vec3(p.xyx)*.1031); q+=dot(q,q.yzx+33.33); return fract((q.x+q.y)*q.z); }`;
export const GLSL_COLOR = `float luma(vec3 c){ return dot(c,vec3(.2126,.7152,.0722)); } vec3 toYCC(vec3 c){ return vec3(.25*c.r+.5*c.g+.25*c.b,.5*c.r-.5*c.b,-.25*c.r+.5*c.g-.25*c.b); } vec3 fromYCC(vec3 c){ float t=c.x-c.z; return vec3(t+c.y,c.x+c.z,t-c.y); }`;
