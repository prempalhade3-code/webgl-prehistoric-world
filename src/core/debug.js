// Test + inspection helpers on window.game.debug. Used by tools/shot.py and by the F3 overlay.
import * as THREE from 'three';
export function makeDebug(ctx) {
  const { camera, world, params: P } = ctx; const d = { frozen: false, fly: false, keys: null };
  /** place the camera. y is metres above the ground (or water surface if higher). yaw deg: 0 looks north (-z), 90 east. pitch deg: + up */
  d.cam = (x, y, z, yaw = 0, pitch = 0) => { d.fly = true; const w = world.waterLevelAt(x, z), g = Math.max(world.heightAt(x, z), w === -Infinity ? -1e9 : w); camera.position.set(x, (P.has('abs') ? 0 : g) + y, z); camera.rotation.set(pitch * Math.PI / 180, -yaw * Math.PI / 180, 0, 'YXZ'); camera.updateMatrixWorld(); return camera.position.toArray(); };
  /** look from (x,yAboveGround,z) at a world point */
  d.look = (x, y, z, tx, ty, tz) => { d.cam(x, y, z); camera.lookAt(tx, ty, tz); camera.updateMatrixWorld(); };
  d.fromParams = () => { if (P.has('cam')) d.cam(...P.get('cam').split(',').map(Number)); if (P.has('fly')) d.fly = true; if (!ctx.systems.player) d.fly = true; };
  /** GPU + CPU cost over n seconds: {gpu:{pass:ms}, cpu:{system:ms}, calls, tris, tex, geo} */
  d.bench = async (sec = 3) => { ctx.pipeline.timer.hist = {}; await new Promise((r) => setTimeout(r, sec * 1000)); const g = {}; for (const [k, v] of Object.entries(ctx.pipeline.timer.hist)) { const s = [...v].sort((a, b) => a - b); g[k] = +s[s.length >> 1].toFixed(2); } const i = ctx.renderer.info; return { gpuMedianMs: g, cpuMs: Object.fromEntries(Object.entries(ctx.cpu).map(([k, v]) => [k, +v.toFixed(2)])), calls: i.render.calls, tris: i.render.triangles, textures: i.memory.textures, geometries: i.memory.geometries, programs: i.programs.length, res: [ctx.pipeline.w, ctx.pipeline.h], heapMB: Math.round((performance.memory?.usedJSHeapSize || 0) / 1e6) }; };
  /** advance the simulation deterministically: n steps of dt seconds */
  d.advance = (sec, dt = 1 / 30) => { for (let t = 0; t < sec; t += dt) ctx.step(performance.now(), dt); };
  d.info = () => ({ pos: camera.position.toArray().map((v) => +v.toFixed(1)), ground: +world.heightAt(camera.position.x, camera.position.z).toFixed(1), biome: world.biomeAt(camera.position.x, camera.position.z) });
  let el = null; d.update = (dt) => {
    const I = ctx.input; if (I.pressed('perf', true)) { if (el) { el.remove(); el = null; } else { el = document.createElement('pre'); el.style.cssText = 'position:fixed;left:8px;top:8px;margin:0;padding:8px 10px;background:#000a;color:#bfe3c0;font:11px/1.35 ui-monospace,monospace;z-index:99;pointer-events:none'; document.body.append(el); } }
    if (el && ctx.time.frame % 20 === 0) { const i = ctx.renderer.info, g = ctx.pipeline.timer.ms; el.textContent = `fps ${(1 / Math.max(ctx.time.real, .001)).toFixed(0)}  ${ctx.pipeline.w}x${ctx.pipeline.h} ${ctx.quality.name}\ncalls ${i.render.calls} tris ${(i.render.triangles / 1e6).toFixed(2)}M tex ${i.memory.textures}\ngpu ${Object.entries(g).map(([k, v]) => k + ' ' + v.toFixed(1)).join('  ')}\ncpu ${Object.entries(ctx.cpu).filter(([, v]) => v > .05).map(([k, v]) => k + ' ' + v.toFixed(1)).join('  ')}\n${JSON.stringify(d.info())}`; }
    if (!d.fly) return; const [x, y] = I.axis(), sp = (I.held('sprint') ? 120 : 14) * dt, f = new THREE.Vector3(), r = new THREE.Vector3(); camera.getWorldDirection(f); r.crossVectors(f, camera.up).normalize(); camera.position.addScaledVector(f, y * sp).addScaledVector(r, x * sp); if (I.held('jump')) camera.position.y += sp; if (I.held('crouch')) camera.position.y -= sp; if (I.locked) { camera.rotation.y -= I.dx * .0022; camera.rotation.x = Math.max(-1.55, Math.min(1.55, camera.rotation.x - I.dy * .0022)); } else if (I.pressed('attack') && !ctx.systems.ui) I.lock();
  };
  return d;
}
