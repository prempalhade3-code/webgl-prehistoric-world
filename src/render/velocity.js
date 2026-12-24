// Screen-space velocity of moving meshes (skinned creatures, the player, thrown things). Everything else is reprojected from depth.
// SkinnedMeshes are found automatically; other moving meshes opt in with mesh.userData.motion = true (or pipeline.trackMotion(root)).
import * as THREE from 'three';
import { rt } from './fullpass.js';
const _s = new THREE.Sphere(), _v = new THREE.Vector3();
const VERT = `#include <common>
#include <skinning_pars_vertex>
uniform mat4 uCurVP,uPrevVP,uPrevM; varying vec4 vC,vP;
#ifdef USE_SKINNING
uniform highp sampler2D uPrevBones;
mat4 pvBone(const in float i){ int s=textureSize(uPrevBones,0).x,j=int(i)*4,x=j%s,y=j/s; return mat4(texelFetch(uPrevBones,ivec2(x,y),0),texelFetch(uPrevBones,ivec2(x+1,y),0),texelFetch(uPrevBones,ivec2(x+2,y),0),texelFetch(uPrevBones,ivec2(x+3,y),0)); }
#endif
#ifdef BONE_ATLAS
mat4 atl(highp sampler2D t,const in float i){ int s=textureSize(t,0).x,k=int(i+bindMatrix[0][0]+.5)*3; ivec2 p=ivec2(k%s,k/s); return transpose(mat4(texelFetch(t,p,0),texelFetch(t,p+ivec2(1,0),0),texelFetch(t,p+ivec2(2,0),0),vec4(0.,0.,0.,1.))); }
vec4 atlSkin(highp sampler2D t,vec4 p){ vec3 r=(atl(t,skinIndex.x)*p).xyz*skinWeight.x; if(skinWeight.y>0.) r+=(atl(t,skinIndex.y)*p).xyz*skinWeight.y; if(skinWeight.z>0.) r+=(atl(t,skinIndex.z)*p).xyz*skinWeight.z; if(skinWeight.w>0.) r+=(atl(t,skinIndex.w)*p).xyz*skinWeight.w; return vec4(r/max(dot(skinWeight,vec4(1.)),.001),1.); }
#endif
void main(){ vec4 p=vec4(position,1.),q=p;
#ifdef BONE_ATLAS
  q=atlSkin(uPrevBones,p); p=atlSkin(boneTexture,p);
#elif defined( USE_SKINNING )
  vec4 b=bindMatrix*p; p=bindMatrixInverse*(getBoneMatrix(skinIndex.x)*b*skinWeight.x+getBoneMatrix(skinIndex.y)*b*skinWeight.y+getBoneMatrix(skinIndex.z)*b*skinWeight.z+getBoneMatrix(skinIndex.w)*b*skinWeight.w);
  q=bindMatrixInverse*(pvBone(skinIndex.x)*b*skinWeight.x+pvBone(skinIndex.y)*b*skinWeight.y+pvBone(skinIndex.z)*b*skinWeight.z+pvBone(skinIndex.w)*b*skinWeight.w); p.w=q.w=1.;
#endif
  gl_Position=projectionMatrix*(modelViewMatrix*p); vC=uCurVP*(modelMatrix*p); vP=uPrevVP*(uPrevM*q); }`;
const FRAG = `varying vec4 vC,vP; void main(){ vec2 v=(vP.xy/vP.w-vC.xy/vC.w)*.5; gl_FragColor=vec4(v,0.,1.); }`;
export class Velocity {
  constructor(S) { this.S = S; this.items = new Map(); this.scene = new THREE.Scene(); this.scene.matrixWorldAutoUpdate = false; this.bones = new Map(); this.roots = new Set(); this.t = 0; this.proto = {}; this.count = 0; }
  resize(w, h, depthTexture) { if (this.rt) { this.rt.depthTexture = null; this.rt.dispose(); } this.rt = rt(w, h, { format: THREE.RGFormat, minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter, depthBuffer: true }); this.rt.depthTexture = depthTexture; }
  track(root) { this.roots.add(root); } untrack(root) { this.roots.delete(root); }
  scan(scene) { // discover movers now and then; cheap compared to a per-frame traverse
    const seen = this._seen ||= new Set(); seen.clear(); const add = (o) => { if (o.isMesh && !o.isInstancedMesh && (o.isSkinnedMesh || o.userData.motion || o._pwMotion) && !(o.layers.mask & 6)) { seen.add(o); if (!this.items.has(o)) this.add(o); } };
    for (const r of this.roots) r.traverse((o) => { if (o.isMesh) o._pwMotion = true; }); scene.traverse(add); for (const [o, it] of this.items) if (!seen.has(o)) { this.scene.children.splice(this.scene.children.indexOf(it.proxy), 1); this.items.delete(o); }
  }
  add(o) {
    const u = { uCurVP: this.S.uCurVP, uPrevVP: this.S.uPrevVP, uPrevM: { value: new THREE.Matrix4().copy(o.matrixWorld) }, uPrevBones: { value: null } };
    const m = new THREE.ShaderMaterial({ vertexShader: VERT, fragmentShader: FRAG, uniforms: u, blending: THREE.NoBlending, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -1.5, polygonOffsetUnits: -8, side: THREE.DoubleSide }); let p; const atlas = o.isSkinnedMesh && !o.skeleton.boneMatrices && !!o.skeleton.boneTexture && !o.skeleton.bones.length; if (atlas) m.defines = { BONE_ATLAS: '' };   // src/creatures shares one bone atlas: 3 texels per bone, base index in bindMatrix[0][0]
    if (o.isSkinnedMesh) { p = new THREE.SkinnedMesh(o.geometry, m); p.bindMode = o.bindMode; p.skeleton = o.skeleton; p.bindMatrix = o.bindMatrix; p.bindMatrixInverse = o.bindMatrixInverse; p.boundingSphere = new THREE.Sphere(new THREE.Vector3(), 1e6); } else p = new THREE.Mesh(o.geometry, m);
    p.matrixAutoUpdate = false; p.matrixWorldAutoUpdate = false; p.frustumCulled = false; p.matrixWorld = o.matrixWorld; this.scene.children.push(p); this.items.set(o, { proxy: p, u, seen: -9 });
  }
  render(r, ctx, camera) {
    if (this.t++ % 20 === 0) this.scan(ctx.scene); let n = 0; const f = this.t, cp = camera.matrixWorld.elements, k = camera.projectionMatrix.elements[5];
    for (const [o, it] of this.items) {
      const p = it.proxy; let vis = o.visible; for (let q = o.parent; vis && q; q = q.parent) vis = q.visible; if (vis) { if (p.geometry !== o.geometry) p.geometry = o.geometry; const bs = o.geometry.boundingSphere || (o.geometry.computeBoundingSphere(), o.geometry.boundingSphere); _s.copy(bs).applyMatrix4(o.matrixWorld); const d = Math.hypot(_s.center.x - cp[12], _s.center.y - cp[13], _s.center.z - cp[14]); if (_s.radius * k / Math.max(d - _s.radius, .1) < .02 || d > 220) vis = false; }
      if (vis && it.seen !== f - 1) { it.u.uPrevM.value.copy(o.matrixWorld); } let sk = null;
      if (vis && o.isSkinnedMesh) { p.skeleton = o.skeleton; const key = o.skeleton.boneMatrices ? o.skeleton : o.skeleton.boneTexture; sk = this.bones.get(key); if (!sk && o.skeleton.boneTexture) { const bt = o.skeleton.boneTexture, d = new Float32Array(bt.image.data), t = new THREE.DataTexture(d, bt.image.width, bt.image.height, bt.format, bt.type); t.needsUpdate = true; this.bones.set(key, sk = { t, d, f }); } if (!sk) vis = false; else { if (sk.f !== f && sk.f !== f - 1) { sk.d.set(o.skeleton.boneMatrices || o.skeleton.boneTexture.image.data); sk.t.needsUpdate = true; } sk.f = f; it.u.uPrevBones.value = sk.t; } }
      p.visible = vis; if (vis) { it.seen = f; n++; }
    }
    this.count = n; if (!n) return null; r.setRenderTarget(this.rt); r.setClearColor(0xffffff, 1); const gl = r.getContext(); gl.clearBufferfv(gl.COLOR, 0, this._c ||= new Float32Array([99, 99, 0, 0])); r.render(this.scene, camera); return this.rt.texture;
  }
  /** after the frame: remember transforms */
  end() { const f = this.t; for (const [o, it] of this.items) if (it.seen === f) it.u.uPrevM.value.copy(o.matrixWorld); for (const [s, k] of this.bones) { if (k.f === f) { k.d.set(s.boneMatrices || s.image.data); k.t.needsUpdate = true; } else if (f - k.f > 600) { k.t.dispose(); this.bones.delete(s); } } }
}
