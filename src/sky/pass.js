// Minimal fullscreen pass used by the sky's own render targets (independent of the post chain).
import * as THREE from 'three';
const tri = new THREE.BufferGeometry(); tri.setAttribute('position', new THREE.BufferAttribute(new Float32Array(9), 3)); tri.setDrawRange(0, 3);
const cam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1);
const VERT = `precision highp float; out vec2 vUv; void main(){ vUv=vec2((gl_VertexID<<1)&2,gl_VertexID&2); gl_Position=vec4(vUv*2.-1.,0.,1.); }`;
export class Pass {
  constructor(frag, uniforms = {}, o = {}) {
    this.u = uniforms; this.mat = new THREE.RawShaderMaterial({ glslVersion: THREE.GLSL3, vertexShader: VERT, fragmentShader: 'precision highp float; precision highp int; precision highp sampler2D; precision highp sampler3D;\nin vec2 vUv;\n' + frag, uniforms, depthTest: false, depthWrite: false, blending: THREE.NoBlending, ...o });
    this.mesh = new THREE.Mesh(tri, this.mat); this.mesh.frustumCulled = false; this.scene = new THREE.Scene(); this.scene.add(this.mesh); this.scene.matrixWorldAutoUpdate = false;
  }
  render(r, target, layer = 0, mip = 0) { r.setRenderTarget(target, layer, mip); r.render(this.scene, cam); }
}
export const rt = (w, h, o = {}) => { const t = new THREE.WebGLRenderTarget(w, h, { type: THREE.HalfFloatType, format: THREE.RGBAFormat, minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter, depthBuffer: false, generateMipmaps: false, ...o }); return t; };
