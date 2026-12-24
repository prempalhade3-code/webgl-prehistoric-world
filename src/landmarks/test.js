// walk(ctx): sends a capsule along the passage of every cave with the real physics; used by the checks in docs/landmarks.md
export function walk(ctx) {
  const ph = ctx.physics, out = []; for (const c of ctx.landmarks.caves) {
    const N = c.nodes, p = { x: c.mouth[0], y: 0, z: c.mouth[2] }, a = c.mouth[3] * Math.PI / 180; const g0 = N[0]; p.x = g0[0]; p.z = g0[2]; p.y = ctx.world.heightAt(p.x, p.z) + .1; const v = { x: 0, y: 0, z: 0 }; let far = 0, stuck = '', minC = 9;
    for (let i = 1; i < N.length; i++) { let ok = false, tr = []; for (let s = 0; s < 900; s++) { const dx = N[i][0] - p.x, dz = N[i][2] - p.z, d = Math.hypot(dx, dz); if (d < 1.1) { ok = true; break; } p.x += dx / d * .06; p.z += dz / d * .06; ph.depenetrate(p, .35, 1.8, v); const g = ph.groundAt(p.x, p.z, p.y + .5); if (g && g.y - p.y > .62) { p.x -= dx / d * .06; p.z -= dz / d * .06; } else if (g) p.y = Math.max(g.y, p.y - .25); minC = Math.min(minC, ph.ceilingAt(p.x, p.z, p.y + 1) - p.y); } if (!ok) { stuck = `node ${i}/${N.length} dist ${Math.hypot(N[i][0] - p.x, N[i][2] - p.z).toFixed(1)} at y ${p.y.toFixed(1)} want ${(N[i][1] - N[i][4]).toFixed(1)}`; break; } far = i; }
    out.push(`${c.id}: ${stuck || 'walked'} inside=${ctx.landmarks.insideAt(p)} head ${minC.toFixed(2)}`); } return out;
}
