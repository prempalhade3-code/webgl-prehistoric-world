// Four-cascade sun shadows in one atlas (one texture unit). Near cascades refresh every frame, far ones take turns.
import * as THREE from 'three';
import { U } from '../core/globals.js';
const noop = () => { };
const _c = new THREE.Vector3(), _f = new THREE.Vector3(), _r = new THREE.Vector3(), _u = new THREE.Vector3(), _p = new THREE.Vector3(), _v = new THREE.Vector4();
/** Objects that should only cast into cascade c put themselves on layer CSM_LAYER+c (and leave layer 0). The main camera sees those layers too. */
export const CSM_LAYER = 8;
export class CascadedSun {
  constructor(renderer, scene, quality) {
    this.renderer = renderer; this.light = new THREE.DirectionalLight(0xffffff, 1); this.light.layers.enableAll(); this.light.castShadow = true; scene.add(this.light, this.light.target);
    this.last = [0, 1, 2, 3].map(() => ({ f: -99, p: new THREE.Vector3(1e9, 0, 0), d: new THREE.Vector3() })); this.count = 4; this.splits = [14, 48, 170, 620]; this.casterDepth = 420; this.active = [0]; this.current = 0; this.frame = 0; this.frames = [0, 0, 0, 0];
    const sh = this.sh = this.light.shadow, self = this; this.cams = []; this.frusta = [];
    for (let i = 0; i < 4; i++) { const c = new THREE.OrthographicCamera(-1, 1, 1, -1, .5, 1000); this.cams.push(c); this.frusta.push(new THREE.Frustum()); }
    sh._frameExtents.set(2, 2); sh.bias = 0; sh.normalBias = 0; sh.autoUpdate = true;
    // three clears the whole atlas before the first tile, which would wipe the cascades that are not refreshed this frame: mute that one clear
    let clear0 = null; const unmute = this._unmute = () => { if (clear0) { renderer.clear = clear0; clear0 = null; } };
    sh.getViewportCount = () => { if (!clear0) { clear0 = renderer.clear; renderer.clear = noop; } return self.active.length; }; sh.getViewport = (i) => { unmute(); const c = self.active[i]; return _v.set(c & 1, c >> 1, 1, 1).clone(); };
    sh.getCamera = (i) => { const c = self.current = self.active[i]; sh.camera.layers.mask = 1 | (1 << (CSM_LAYER + c)); return self.cams[c]; };
    sh.getFrustum = (i) => { // called right before drawing a cascade: clear only its tile
      const c = self.active[i], n = sh.mapSize.x, st = renderer.state; st.scissor(_v.set((c & 1) * n, (c >> 1) * n, n, n)); st.setScissorTest(true); renderer.clear(true, true, false); st.setScissorTest(false); return self.frusta[c]; };
    sh.updateMatrices = () => { }; this.setQuality(quality);
  }
  setQuality(q) { const n = q.get('shadow.size'); this.count = q.get('shadow.cascades'); this.splits = q.get('shadow.splits').slice(); this.sh.mapSize.set(n, n); if (this.sh.map) { this.sh.map.dispose(); this.sh.map = null; } this.dirty = 4; }
  /** a far cascade is redrawn when the view turned about 1.5 degrees, moved 1.5 % of its reach, or after 12 frames */
  due(c, f, camera) { const l = this.last[c]; camera.getWorldDirection(_f); return f - l.f >= 12 || l.d.dot(_f) < .99966 || l.p.distanceTo(camera.position) > this.splits[c] * .015; }
  /** choose + place cascades for this frame. camera must be final. */
  update(camera) {
    this._unmute(); const f = this.frame++, a = this.active; a.length = 0;
    if (this._sd && (this._sd.distanceToSquared(U.uSunDir.value) > 1e-4 || this._cp.distanceToSquared(camera.position) > 100)) this.dirty = Math.max(this.dirty, 1);   // sun jumped or camera teleported: refresh everything
    if (this.dirty > 0 || f < 3) { for (let i = 0; i < this.count; i++) a.push(i); this.dirty--; }
    else { a.push(0); if (this.count > 1 && (f & 1) === 0) a.push(1); else if (this.count > 2 && (f & 3) === 1 && this.due(2, f, camera)) a.push(2); else if (this.count > 3 && (f & 3) === 3 && this.due(3, f, camera)) a.push(3); }
    for (const c of a) if (c > 1) { const l = this.last[c]; l.f = f; l.p.copy(camera.position); camera.getWorldDirection(l.d); }
    (this._sd ||= new THREE.Vector3()).copy(U.uSunDir.value); (this._cp ||= new THREE.Vector3()).copy(camera.position);
    const S = U.uSunDir.value; this.light.position.copy(camera.position).addScaledVector(S, 100); this.light.target.position.copy(camera.position); this.light.updateMatrixWorld(); this.light.target.updateMatrixWorld();
    const tanV = Math.tan(camera.fov * Math.PI / 360), tanH = tanV * camera.aspect, k2 = tanV * tanV + tanH * tanH; camera.getWorldDirection(_f); const n = this.sh.mapSize.x, rev = this.renderer.state.buffers.depth.getReversed();
    for (const c of a) {
      const zn = c ? this.splits[c - 1] * .85 : .1, zf = this.splits[c]; let cz = Math.min(zf, .5 * (zn + zf) * (1 + k2)); const r = Math.ceil(Math.sqrt(Math.max((zf - cz) ** 2 + zf * zf * k2, (zn - cz) ** 2 + zn * zn * k2)) * 1.06 * 4) / 4;
      _c.copy(camera.position).addScaledVector(_f, cz); const cam = this.cams[c]; cam.up.set(0, Math.abs(S.y) > .995 ? 0 : 1, Math.abs(S.y) > .995 ? 1 : 0);
      cam.position.set(0, 0, 0); cam.lookAt(_p.copy(S).negate()); cam.updateMatrixWorld(); cam.matrixWorld.extractBasis(_r, _u, _p); const tx = 2 * r / n; const x = Math.round(_c.dot(_r) / tx) * tx, y = Math.round(_c.dot(_u) / tx) * tx, z = _c.dot(_p);
      _c.set(0, 0, 0).addScaledVector(_r, x).addScaledVector(_u, y).addScaledVector(_p, z); const back = r + this.casterDepth * (c < 2 ? .5 : 1); cam.position.copy(_c).addScaledVector(S, back); cam.updateMatrixWorld(); cam.matrixWorldInverse.copy(cam.matrixWorld).invert();
      cam.left = -r; cam.right = r; cam.top = r; cam.bottom = -r; cam.near = .5; cam.far = back + r * 1.5 + 40; cam._reversedDepth = rev; cam.updateProjectionMatrix(); cam.radius = r;
      this.sh._updateMatrix(cam, U.uCsmMat.value[c], this.frusta[c], _v.set(c & 1, c >> 1, 1, 1)); U.uCsmTexel.value.setComponent(c, tx);
    }
    U.uCsmSplit.value.fromArray(this.splits); U.uCsmInfo.value.set(1 / (n * 2), this.count, U.uCsmInfo.value.z, 0);
  }
  /** depth atlas for custom passes; bind as sampler2DShadow (compare function is set) */
  get depthTexture() { return this.sh.map ? this.sh.map.depthTexture : null; }
}
