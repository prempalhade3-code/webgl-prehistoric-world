// Cached loaders. ctx.assets.glb(url) -> gltf ; .tex(url,{srgb,repeat,flipY,aniso}) ; .texArray([urls],{srgb,size}) -> DataArrayTexture ; .json(url) ; .audio handled by the audio system
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';
export class Assets {
  constructor(quality) { this.q = quality; this.c = new Map(); this.gl = new GLTFLoader(); this.gl.setMeshoptDecoder(MeshoptDecoder); }
  _m(k, f) { if (!this.c.has(k)) this.c.set(k, f()); return this.c.get(k); }
  json(u) { return this._m('j' + u, async () => { const r = await fetch(u); if (!r.ok) throw new Error('missing ' + u); return r.json(); }); }
  exists(u) { return this._m('e' + u, async () => (await fetch(u, { method: 'HEAD' })).ok); }
  glb(u) { return this._m('g' + u, () => this.gl.loadAsync(u)); }
  async bitmap(u, o = {}) { const r = await fetch(u); if (!r.ok) throw new Error('missing ' + u); return createImageBitmap(await r.blob(), { premultiplyAlpha: 'none', colorSpaceConversion: 'none', imageOrientation: o.flipY ? 'flipY' : 'from-image', ...(o.size ? { resizeWidth: o.size, resizeHeight: o.size } : {}) }); }
  tex(u, o = {}) { return this._m('t' + u + JSON.stringify(o), async () => { const t = new THREE.Texture(await this.bitmap(u, o)); t.flipY = false; t.colorSpace = o.srgb ? THREE.SRGBColorSpace : THREE.NoColorSpace; if (o.repeat !== false) t.wrapS = t.wrapT = THREE.RepeatWrapping; t.anisotropy = o.aniso ?? this.q.get('tex.aniso'); t.needsUpdate = true; return t; }); }
  texArray(us, o = {}) { return this._m('a' + us.join() + JSON.stringify(o), async () => { const b = await Promise.all(us.map((u) => this.bitmap(u, o))), n = o.size || b[0].width, h = o.size || b[0].height, d = new Uint8Array(n * h * 4 * us.length), c = new OffscreenCanvas(n, h), x = c.getContext('2d', { willReadFrequently: true }); b.forEach((m, i) => { x.clearRect(0, 0, n, h); x.drawImage(m, 0, 0, n, h); d.set(x.getImageData(0, 0, n, h).data, i * n * h * 4); m.close(); }); const t = new THREE.DataArrayTexture(d, n, h, us.length); t.colorSpace = o.srgb ? THREE.SRGBColorSpace : THREE.NoColorSpace; t.wrapS = t.wrapT = THREE.RepeatWrapping; t.magFilter = THREE.LinearFilter; t.minFilter = THREE.LinearMipmapLinearFilter; t.generateMipmaps = true; t.anisotropy = o.aniso ?? this.q.get('tex.aniso'); t.needsUpdate = true; return t; }); }
}
