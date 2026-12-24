// Terrain: CDLOD height field, layered ground material, cascade casters, long-range sun/sky occlusion, holes for caves. See docs/terrain.md
//   ctx.terrain.digHole(x, z, r, y?)      cut a cave mouth (sphere around the surface point; also recorded in world.holes)
//   ctx.terrain.materialGlsl              GLSL: vec3 pwGroundAlbedo(vec2 xz, float h, float ny, float wat, float dist). fragment stage of a lit material as is; elsewhere declare `uniform sampler2D uMaskA;` first
//   ctx.terrain.materialUniforms          spread into the material's uniforms (uMaskB, uGroundMacro)
//   ctx.terrain.setCanopyRange(a, b)      distances over which ground under dense forest turns into a tree-crown texture
import * as THREE from 'three';
import { Selector, patchGeometry } from './clod.js';
import { FarLight } from './farlight.js';
import { LAYERS, groundUniforms, materialGlsl, makeMaterials } from './material.js';
const DIR = 'assets/ground/', SNAP = 64, _v = new THREE.Vector3();
export default class Terrain {
  constructor() { this.holes = []; this.materialGlsl = ''; this.materialUniforms = {}; }
  async init(ctx) {
    const { world, scene, quality: q } = ctx, J = await ctx.assets.json(DIR + 'ground.json'); this.ctx = ctx; this.J = J; const G = this.G = groundUniforms(J);
    const macro = await ctx.assets.tex(DIR + 'macro.webp', { aniso: 2 }); const U = this.U = { ...G, ...world.heightUniforms, ...world.waterUniforms, uMaskB: ctx.U.uMaskB, uGroundMacro: { value: macro }, uGA: { value: null }, uGN: { value: null }, uTBase: { value: new THREE.Vector4() }, uTLod: { value: new THREE.Vector2(3.2, 0) }, uCanopyR: { value: new THREE.Vector2(260, 780) }, uFracB: { value: LAYERS.map(() => new THREE.Vector2()) }, uHoles: { value: Array.from({ length: 16 }, () => new THREE.Vector4(0, -9999, 0, 0)) }, uHoleN: { value: 0 } };
    this.materialGlsl = materialGlsl(); this.materialUniforms = { ...G, uMaskB: U.uMaskB, uGroundMacro: U.uGroundMacro };
    this.far = new FarLight(ctx); Object.assign(U, this.far.u); this.far.update(ctx.U.uSunDir.value, 0); this.sel = new Selector(world); this.sel.holes = this.holes;
    await this._textures(q.name === 'low' ? 512 : 1024);
    const mesh = (layer) => { const g = patchGeometry(), o = new THREE.Mesh(g); o.frustumCulled = false; o.matrixAutoUpdate = true; o.layers.set(layer); scene.add(o); return o; };
    this.main = mesh(0); this.holed = mesh(0); this.main.receiveShadow = this.holed.receiveShadow = true; this.main.renderOrder = this.holed.renderOrder = 5; this.main.name = 'terrain'; this.holed.name = 'terrain-holes'; this.holed.visible = false; this._materials();
    // one caster per cascade: drawn only while the shadow pass renders (the main camera sees layers 8-11 too)
    const none = new THREE.MeshBasicMaterial({ colorWrite: false, depthWrite: false }); this.cast = [0, 1, 2, 3].map((c) => { const o = mesh(8 + c); o.material = none; o.castShadow = true; o.customDepthMaterial = this.mat.depth; o.userData.n = 0; o.onBeforeRender = () => { o.geometry.instanceCount = 0; }; o.onBeforeShadow = () => { o.geometry.instanceCount = o.userData.n; }; o.name = 'terrain-cast' + c; return o; });
    ctx.events.on('quality', () => { this._materials(); for (const o of this.cast) o.customDepthMaterial = this.mat.depth; });
    this.update(ctx, 0);
  }
  /** profiling: median synced frame time per shader variant [name, detail, defines, K], interleaved to cancel clock drift. see docs/terrain.md */
  async profile(sets, rounds = 3) {
    const g = this.ctx, gl = g.renderer.getContext(), px = new Uint8Array(4), m0 = this.main.material, L = [['hidden'], ['full'], ...sets].map((s) => ({ n: s[0], m: s.length > 1 ? makeMaterials(g, this.U, s[1], s[2] || {}).main : m0, K: s[3] || this.sel.K, t: [] })), K0 = this.sel.K; g.debug.frozen = true;
    for (let r = -1; r < rounds; r++) for (const v of L) { this.main.visible = v.n !== 'hidden'; this.main.material = v.m; this.sel.K = v.K; for (let i = 0; i < 14; i++) { const s = performance.now(); g.step(performance.now(), 1 / 60); gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, px); if (r >= 0 && i > 3) v.t.push(performance.now() - s); } }
    this.main.visible = true; this.main.material = m0; this.sel.K = K0; g.debug.frozen = false; return Object.fromEntries(L.map((v) => { v.t.sort((a, b) => a - b); return [v.n, +v.t[v.t.length * .4 | 0].toFixed(2)]; }));
  }
  _materials() { const d = this.ctx.quality.get('terrain.detail'); if (d === this.detail) return; this.detail = d; const old = this.mat; this.mat = makeMaterials(this.ctx, this.U, d); this.main.material = this.mat.main; this.holed.material = this.mat.holed; if (old) for (const m of Object.values(old)) m.dispose(); }
  /** two RGBA8 arrays (13 layers + mips): albedo.rgb sRGB + height, normal.xy + roughness + ao. 1024: 145 MB, 512: 36 MB */
  async _textures(size) {
    const r = this.ctx.renderer, arr = (srgb) => { const t = new THREE.DataArrayTexture(null, size, size, LAYERS.length); t.format = THREE.RGBAFormat; t.type = THREE.UnsignedByteType; t.colorSpace = srgb ? THREE.SRGBColorSpace : THREE.NoColorSpace; t.wrapS = t.wrapT = THREE.RepeatWrapping; t.magFilter = THREE.LinearFilter; t.minFilter = THREE.LinearMipmapLinearFilter; t.generateMipmaps = true; t.anisotropy = this._aniso(srgb); t.source.dataReady = false; t.needsUpdate = true; r.initTexture(t); t.generateMipmaps = false; return t; };
    const A = arr(true), N = arr(false), jobs = LAYERS.flatMap((n, i) => [[A, `${n}_a`, i], [N, `${n}_n`, i]]), pos = new THREE.Vector3(); this.U.uGA.value = A; this.U.uGN.value = N;
    const run = async () => { for (let j; (j = jobs.shift());) { const bmp = await this.ctx.assets.bitmap(`${DIR}${j[1]}.webp`, size === 1024 ? {} : { size }), s = new THREE.Texture(bmp); s.colorSpace = j[0].colorSpace; r.copyTextureToTexture(s, j[0], null, pos.set(0, 0, j[2])); bmp.close(); s.dispose(); } }; await Promise.all([run(), run(), run(), run(), run()]);
    const gl = r.getContext(); for (const t of [A, N]) { t.generateMipmaps = true; r.state.activeTexture(gl.TEXTURE0); r.state.bindTexture(gl.TEXTURE_2D_ARRAY, r.properties.get(t).__webglTexture); gl.generateMipmap(gl.TEXTURE_2D_ARRAY); r.state.unbindTexture(); }
  }
  _aniso(srgb) { return Math.max(1, Math.min(this.ctx.quality.get('tex.aniso') / (srgb ? 2 : 4), srgb ? 6 : 3)); }   // detail comes from temporal AA + mip bias; high anisotropy on 8-12 fetches is the dominant cost
  setCanopyRange(a, b) { this.U.uCanopyR.value.set(a, b); }
  /** cut the ground open. y defaults to the surface; returns the hole record {x,y,z,r} */
  digHole(x, z, r, y = this.ctx.world.heightAt(x, z)) { const h = { x, y, z, r }; if (this.holes.length >= 16) { console.warn('[terrain] 16 holes at most'); return null; } this.holes.push(h); this.ctx.world.holes.push(h); this.U.uHoles.value[this.holes.length - 1].set(x, y, z, r); this.U.uHoleN.value = this.holes.length; return h; }
  update(ctx, dt) {
    const c = ctx.camera.position, U = this.U, S = this.sel, bx = Math.round(c.x / SNAP) * SNAP, bz = Math.round(c.z / SNAP) * SNAP, agl = Math.max(0, c.y - ctx.world.heightAt(c.x, c.z) - 3);
    this.far.update(ctx.U.uSunDir.value, ctx.time.real ?? dt); U.uTBase.value.set(bx, bz, c.x - bx, c.z - bz); U.uTLod.value.set(S.K, agl); LAYERS.forEach((n, i) => { const s = this.J[n].size; U.uFracB.value[i].set((bx / s) % 1, (bz / s) % 1); });
    const up = (o, n) => { const a = o.geometry.userData.a; a.clearUpdateRanges(); if (n) { a.addUpdateRange(0, n * 4); a.needsUpdate = true; } o.position.set(bx, 0, bz); };
    ctx.camera.updateMatrixWorld(); S.frustumOf(ctx.camera); S.begin(c.x, c.z, agl, bx, bz, this.main.geometry.userData.a, this.holed.geometry.userData.a); this.main.geometry.instanceCount = S.run(16500); up(this.main, S.n); this.holed.geometry.instanceCount = S.nh; this.holed.visible = S.nh > 0; up(this.holed, S.nh); this.patches = S.n;
    const csm = ctx.pipeline.csm; if (!csm) return; ctx.camera.getWorldDirection(_v); for (let k = 0; k < 4; k++) { const o = this.cast[k], cam = csm.cams[k]; o.visible = k < csm.count; if (!o.visible || !cam.radius) { o.userData.n = 0; continue; } S.slabOf(cam, 1.5 + cam.radius * .06); S.begin(c.x, c.z, agl, bx, bz, o.geometry.userData.a, null); o.userData.n = S.run(cam.radius * 2.5 + 420); up(o, S.n); }
  }
}
