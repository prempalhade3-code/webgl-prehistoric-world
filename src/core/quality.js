// Quality presets. Read with quality.get('group.key'). Systems react to the 'quality' event for live changes.
const P = {
  low:    { 'render.outMP': .75, 'render.scale': .6, 'render.maxMP': .62, 'render.taa': true, 'render.targetMs': 14.5, 'post.ao': false, 'post.volumetric': 0, 'post.bloom': true, 'shadow.size': 1024, 'shadow.cascades': 3, 'shadow.splits': [16, 60, 260, 700], 'veg.density': .45, 'veg.distance': .6, 'grass.distance': 38, 'grass.density': .45, 'terrain.detail': 0, 'water.quality': 0, 'cloud.steps': 14, 'creature.lod': .6, 'fx.particles': .4, 'tex.aniso': 2 },
  medium: { 'render.outMP': 1.02, 'render.scale': .72, 'render.maxMP': .95, 'render.taa': true, 'render.targetMs': 21, 'post.ao': true, 'post.volumetric': 1, 'post.bloom': true, 'shadow.size': 1024, 'shadow.cascades': 4, 'shadow.splits': [14, 46, 160, 560], 'veg.density': .7, 'veg.distance': .8, 'grass.distance': 60, 'grass.density': .7, 'terrain.detail': 1, 'water.quality': 1, 'cloud.steps': 22, 'creature.lod': .8, 'fx.particles': .7, 'tex.aniso': 4 },
  high:   { 'render.outMP': 1.7, 'render.scale': .85, 'render.maxMP': 1.3, 'render.taa': true, 'render.targetMs': 21, 'post.ao': true, 'post.volumetric': 2, 'post.bloom': true, 'shadow.size': 1536, 'shadow.cascades': 4, 'shadow.splits': [14, 48, 170, 620], 'veg.density': 1, 'veg.distance': 1, 'grass.distance': 85, 'grass.density': 1, 'terrain.detail': 2, 'water.quality': 2, 'cloud.steps': 32, 'creature.lod': 1, 'fx.particles': 1, 'tex.aniso': 8 },
  ultra:  { 'render.outMP': 4.5, 'render.scale': 1, 'render.maxMP': 2.4, 'render.taa': true, 'render.targetMs': 20, 'post.ao': true, 'post.volumetric': 2, 'post.bloom': true, 'shadow.size': 2048, 'shadow.cascades': 4, 'shadow.splits': [16, 56, 200, 800], 'veg.density': 1.25, 'veg.distance': 1.35, 'grass.distance': 120, 'grass.density': 1.25, 'terrain.detail': 2, 'water.quality': 2, 'cloud.steps': 48, 'creature.lod': 1.4, 'fx.particles': 1.3, 'tex.aniso': 16 },
};
export class Quality {
  constructor(name, events) { this.events = events; this.over = {}; this.name = P[name] ? name : 'medium'; this.names = Object.keys(P); }
  get(k) { const v = k in this.over ? this.over[k] : P[this.name][k]; if (v === undefined) throw new Error('unknown quality key ' + k); return v; }
  set(name) { if (!P[name]) return; this.name = name; this.over = {}; this.events.emit('quality', this); }
  override(k, v) { this.over[k] = v; this.events.emit('quality', this); }
}
