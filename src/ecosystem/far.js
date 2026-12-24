// Animals beyond the promotion radius: one instanced draw per species, using the runtime's lowest LOD with a cheap leg swing.
// They are the same individuals the brains take over, so a herd seen across the valley is still there when you arrive.
import * as THREE from 'three';
import { IDS } from './species.js';
const MAX = 72, FAR = 2600; const _m = new THREE.Matrix4(), _q = new THREE.Quaternion(), _e = new THREE.Euler(0, 0, 0, 'YXZ'), _p = new THREE.Vector3(), _s = new THREE.Vector3();
function glider() { // skywing in the air: thin membrane wings, body, beak and crest
  const P = [], C = [], I = [], L = [], v = (x, y, z, c, w = 0) => { P.push(x, y, z); C.push(...c); L.push(w, 0); return P.length / 3 - 1; }, d = [.1, .085, .065], m = [.24, .19, .14];
  for (const s of [1, -1]) { const a = v(.12 * s, 0, .55, d), b = v(1.5 * s, .1, .75, d, s * .35), c = v(4 * s, .18, -.15, d, s), e = v(1.4 * s, .06, -.35, m, s * .35), f = v(.1 * s, 0, -.6, m); I.push(...(s > 0 ? [a, b, e, a, e, f, b, c, e] : [a, e, b, a, f, e, b, e, c])); }
  const n = v(0, .1, .6, d), t = v(0, -.12, .5, m), h = v(0, .12, 1.25, d), k = v(0, .05, 2.25, [.2, .16, .1]), r = v(0, .42, .9, [.22, .07, .04]), g = v(0, 0, -.95, d), x = v(.13, 0, .1, m), y = v(-.13, 0, .1, m); I.push(n, h, x, n, y, h, h, k, x, h, y, k, t, x, k, t, k, y, h, r, k, n, x, g, n, g, y, t, g, x, t, y, g);
  const G = new THREE.BufferGeometry(); G.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); G.setAttribute('color', new THREE.Float32BufferAttribute(C, 3)); G.setAttribute('aLimb', new THREE.Float32BufferAttribute(L, 2)); G.setIndex(I); G.computeVertexNormals(); return G;
}
export class FarHerds {
  constructor(eco) { this.eco = eco; this.sets = {}; this.drawn = 0; }
  swap() { }
  ready() {
    const K = this.eco.ctx.creatures?.kinds; if (!K) return; this.add('glide', glider(), null, 2);
    for (const id of IDS) {
      if (id === 'fish' || id === 'riverjaw') continue; const k = K[id]; if (!k) continue; const src = k.geos[2], g = new THREE.BufferGeometry(); g.setAttribute('position', src.attributes.position); g.setAttribute('normal', src.attributes.normal); if (src.attributes.uv) g.setAttribute('uv', src.attributes.uv); g.setIndex(src.index);
      const n = src.attributes.position.count, L = new Float32Array(n * 2), ji = src.attributes.skinIndex, jw = src.attributes.skinWeight; const ph = k.rig.names.map((s) => { const m = /^(thigh|shin|foot|toe|upperarm|forearm|hand|finger)_([LR])$/.exec(s); if (!m) return null; const hind = /thigh|shin|foot|toe/.test(m[1]); if (!hind && k.spec.biped) return null; return (hind ? 0 : 1.57) + (m[2] === 'L' ? 0 : 3.1416); });
      for (let i = 0; i < n; i++) { let b = 0, bw = 0; for (let c = 0; c < 4; c++) { const p = ph[ji.getComponent(i, c)]; if (p !== null && p !== undefined) { const w = jw.getComponent(i, c); bw += w; if (w > 0) b = p; } } L[i * 2] = b; L[i * 2 + 1] = bw; }
      g.setAttribute('aLimb', new THREE.BufferAttribute(L, 2)); const map = k.mats[1].map || null, vc = !map && !!src.attributes.color; if (vc) { const a = src.attributes.color, c = new Float32Array(n * 3); for (let i = 0; i < n; i++) { c[i * 3] = a.getX(i); c[i * 3 + 1] = a.getY(i); c[i * 3 + 2] = a.getZ(i); } g.setAttribute('color', new THREE.BufferAttribute(c, 3)); } this.add(id, g, map, k.spec.hipHeight, vc);
    }
  }
  add(id, g, map, hip, vc = true) {
    const fly = id === 'glide', mat = new THREE.MeshStandardMaterial({ roughness: .85, map, vertexColors: vc, side: fly ? THREE.DoubleSide : THREE.FrontSide }); g.computeBoundingSphere?.();
    this.eco.ctx.patch(mat, { key: 'eco-far' + (map ? 'm' : '') + (vc ? 'c' : '') + (fly ? 'g' : ''), defines: { PW_NO_CANOPY: '' }, uniforms: { uHip: { value: hip } }, vPars: 'attribute vec2 aLimb; attribute vec2 iGait; uniform float uHip;', vBegin: fly ? 'transformed.y+=aLimb.x*aLimb.x*sin(iGait.x)*1.1*iGait.y;' : 'float lK=iGait.y*aLimb.y*clamp(1.-position.y/uHip,0.,1.); transformed.z+=sin(iGait.x+aLimb.x)*lK*uHip*.42; transformed.y+=max(0.,cos(iGait.x+aLimb.x))*lK*uHip*.12;' });
    const o = new THREE.InstancedMesh(g, mat, MAX), a = new THREE.InstancedBufferAttribute(new Float32Array(MAX * 2), 2); a.setUsage(THREE.DynamicDrawUsage); g.setAttribute('iGait', a); o.count = 0; o.frustumCulled = false; o.visible = false; this.eco.ctx.scene.add(o); this.sets[id] = { o, a, n: 0 };
  }
  update(ctx) {
    const S = this.sets, f = ctx.camera.position, w = this.eco.world, t = this.eco.t; for (const k in S) S[k].n = 0; this.drawn = 0;
    for (const g of this.eco.pop.groups) {
      if (g.sp === 'fish' || g.sp === 'riverjaw') continue; const gx = g.x - f.x, gz = g.z - f.z; if (gx * gx + gz * gz > FAR * FAR) continue;
      for (const i of g.inds) {
        if (i.c) continue; const e = Math.min(g.acc, 1), x = i.x + i.vx * e, z = i.z + i.vz * e, up = i.alt > 3, s = S[up ? 'glide' : i.sp]; if (!s || s.n >= MAX) continue; const y = up ? i.y : w.heightAt(x, z), v = Math.hypot(i.vx, i.vz); if (!up && Math.hypot(x - f.x, z - f.z) < 25) continue;
        if (up) _e.set(0, i.yaw, Math.sin(t * .4 + i.seed) * .2); else { const c = Math.cos(i.yaw), q = Math.sin(i.yaw), L = i.S.len * .3; _e.set(Math.atan2(w.heightAt(x - q * L, z - c * L) - w.heightAt(x + q * L, z + c * L), 2 * L), i.yaw, 0); }
        _m.compose(_p.set(x, y, z), _q.setFromEuler(_e), _s.setScalar(i.size)); s.o.setMatrixAt(s.n, _m); s.a.setXY(s.n, (up ? t * 5 : t * (1.2 + v * 1.5 / Math.sqrt(i.S.hip))) % 6.28318 + i.seed % 6, up ? .35 + .65 * Math.max(0, Math.sin(t * .35 + i.seed)) : Math.min(1, v * .7)); s.n++; this.drawn++;
      }
    }
    for (const k in S) { const s = S[k]; s.o.visible = s.n > 0; s.o.count = s.n; if (s.n) { s.o.instanceMatrix.needsUpdate = true; s.a.needsUpdate = true; } }
  }
}
