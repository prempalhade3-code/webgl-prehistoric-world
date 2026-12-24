// CPU cost of pipeline.render without GPU back-pressure: drain the GPU before each frame, then time only our submission. Wraps passes to show where it goes.
export default async function (g, n = 40) {
  const r = g.renderer, gl = r.getContext(), px = new Uint8Array(4), p = g.pipeline; g.debug.frozen = true; await new Promise((q) => setTimeout(q, 200)); const acc = {}, T = p.timer, op = T.pass; let cur = null, t0 = 0; T.pass = (k) => { const t = performance.now(); if (cur) acc[cur] = (acc[cur] || 0) + t - t0; cur = k; t0 = t; };
  const um = g.scene.updateMatrixWorld; let mt = 0; g.scene.updateMatrixWorld = function (f) { const t = performance.now(); um.call(this, f); mt += performance.now() - t; }; let tot = 0; const pr = p.render; p.render = function (c) { const t = performance.now(); cur = null; pr.call(p, c); const e = performance.now(); acc[cur] = (acc[cur] || 0) + e - t0; tot += e - t; };
  for (let i = 0; i < n; i++) { r.setRenderTarget(null); gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, px); g.step(performance.now(), .016); }
  T.pass = op; delete p.render; delete g.scene.updateMatrixWorld; g.debug.frozen = false; let objs = 0; g.scene.traverse(() => objs++); const o = { total: +(tot / n).toFixed(2), matrices: +(mt / n).toFixed(2), objects: objs }; for (const k in acc) o[k] = +(acc[k] / n).toFixed(2); return o;
}
