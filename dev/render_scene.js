// Where the scene's GPU time goes: hides one group at a time (layer mask 0) and measures with render_bench. usage: import('/dev/render_scene.js').then(m=>m.default(game))
import bench from './render_bench.js';
export default async function (g, rounds = 4, n = 8) {
  const objs = []; g.scene.traverse((o) => { if (o.isMesh || o.isPoints) objs.push(o); });
  const hide = (re) => () => { const s = objs.filter((o) => re.test(o.name)).map((o) => [o, o.layers.mask]); for (const [o] of s) o.layers.mask = 0; return () => { for (const [o, m] of s) o.layers.mask = m; }; };
  const sh = () => { const c = g.pipeline.csm, u = c.update; c.update = function (cam) { u.call(c, cam); c.active.length = 0; }; return () => { delete c.update; }; };
  return bench(g, { all: () => {}, noshadow: sh, noleaves: hide(/^veg-(leaf|leaf-z)$/), nograss: hide(/^veg-grass/), nofar: hide(/^veg-(far|impostors)/), noveg: hide(/^veg/), noterrain: hide(/^terrain/), nosky: hide(/^sky/) }, rounds, n);
}
