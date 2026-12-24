// Reliable GPU+CPU cost of render configurations: renders n frames back to back, forces completion with a 1px read, alternates configs to cancel machine noise.
// usage: import('/dev/render_bench.js').then(m=>m.default(game,{base:()=>{}, noao:g=>{g.pipeline.q.ao=false}}))
export default async function (g, cfg, rounds = 5, n = 12) {
  const gl = g.renderer.getContext(), px = new Uint8Array(4), p = g.pipeline, q0 = { ...p.q }, res = {}; g.debug.frozen = true; await new Promise((r) => setTimeout(r, 200));
  const sync = () => { g.renderer.setRenderTarget(null); gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, px); };
  for (let k = 0; k < rounds; k++) for (const [name, f] of Object.entries(cfg)) { Object.assign(p.q, q0); p.sunShafts = 1; const undo = f(g); for (let i = 0; i < 3; i++) g.step(performance.now(), .016); sync(); const t = performance.now(); for (let i = 0; i < n; i++) g.step(performance.now(), .016); sync(); (res[name] ||= []).push((performance.now() - t) / n); if (typeof undo === 'function') undo(); await new Promise((r) => setTimeout(r, 5)); }
  Object.assign(p.q, q0); g.debug.frozen = false; return Object.fromEntries(Object.entries(res).map(([k, v]) => [k, +v.sort((a, b) => a - b)[Math.floor(v.length * .3)].toFixed(2)]));
}
