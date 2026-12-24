// Fixed cost of a frame: every mesh and shadow hidden, then one pass switched off at a time. usage: import('/dev/render_fixed.js').then(m=>m.default(game))
import bench from './render_bench.js';
export default async function (g, rounds = 5, n = 10) {
  const p = g.pipeline, objs = []; g.scene.traverse((o) => { if (o.isMesh || o.isPoints || o.isLine || o.isSprite) objs.push(o); });
  const empty = (extra) => () => { const s = objs.map((o) => [o, o.layers.mask]); for (const [o] of s) if (!(extra?.keep?.test(o.name))) o.layers.mask = 0; const c = p.csm, u = c.update; if (!extra?.shadow) c.update = function (cam) { u.call(c, cam); c.active.length = 0; }; const un = extra?.f?.(); return () => { for (const [o, m] of s) o.layers.mask = m; delete c.update; un?.(); }; };
  const q = (o) => ({ f: () => { Object.assign(p.q, o); } }), hold = { f: () => { g.sky.hold = true; return () => { g.sky.hold = false; }; } }, sys = (k) => ({ f: () => { const s = g.systems[k]; if (!s) return; const a = s.update, b = s.lateUpdate; s.update = () => {}; s.lateUpdate = () => {}; return () => { delete s.update; delete s.lateUpdate; if (s.update !== a) s.update = a; if (s.lateUpdate !== b) s.lateUpdate = b; }; } });
  return bench(g, { full: () => {}, empty: empty(), shadowclear: empty({ shadow: true }), dome: empty({ keep: /^sky/ }), nosky: empty(hold), nowater: empty(sys('water')), noveg: empty(sys('vegetation')), noao: empty(q({ ao: false })), novol: empty(q({ vol: 0 })), notaa: empty(q({ taa: false })), nobloom: empty(q({ bloom: false })) }, rounds, n);
}
