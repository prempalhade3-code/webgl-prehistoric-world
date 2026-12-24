// Boot + frame loop. Systems live in src/<name>/index.js and default-export a class with init(ctx), update(ctx,dt), optional lateUpdate(ctx,dt).
// URL params (testing): only=a,b  skip=a,b  q=low|medium|high|ultra  cam=x,y,z,yaw,pitch (y is above ground)  t=hours  weather=name  fly=1  auto=1 (skip menu)  w=seed
import * as THREE from 'three';
import { U, patch, shaderMaterial, attach } from './core/globals.js';
import { Events, rng } from './core/util.js';
import { Quality } from './core/quality.js';
import { Input } from './core/input.js';
import { WorldMap } from './world/worldmap.js';
import { Physics } from './world/physics.js';
import { Pipeline } from './render/pipeline.js';
import { Assets } from './core/assets.js';
import { makeDebug } from './core/debug.js';
const SYSTEMS = ['terrain', 'sky', 'landmarks', 'vegetation', 'water', 'creatures', 'ecosystem', 'player', 'survival', 'ui', 'audio'];   // init order = update order
const LATE_CAMERA_SYSTEMS = new Set(['terrain', 'sky', 'landmarks', 'vegetation', 'water', 'audio', 'ui']);   // these update after the player has placed the camera
const P = new URLSearchParams(location.search), list = (k) => P.get(k)?.split(',').filter(Boolean);
const bar = document.querySelector('#boot i'), msg = document.querySelector('#boot .m');
async function boot() {
  const canvas = document.getElementById('c'), events = new Events(), quality = new Quality(P.get('q') || localStorage?.getItem?.('pw.quality') || 'medium', events);
  const renderer = new THREE.WebGLRenderer({ canvas, antialias: false, alpha: false, stencil: false, depth: false, powerPreference: 'high-performance', reversedDepthBuffer: !P.has('noclip') }); renderer.outputColorSpace = THREE.LinearSRGBColorSpace; renderer.toneMapping = THREE.NoToneMapping; renderer.debug.checkShaderErrors = P.has('dev') || P.has('only') || P.has('fly') || P.has('auto');
  const scene = new THREE.Scene(); scene.fog = new THREE.Fog(0xffffff, 1, 2);   // only switches USE_FOG on; the real atmosphere is in core/globals.js
  const camera = new THREE.PerspectiveCamera(62, innerWidth / innerHeight, .12, 16000); camera.rotation.order = 'YXZ'; scene.add(camera);
  const ctx = window.game = { THREE, renderer, scene, camera, canvas, events, quality, params: P, U, patch, shaderMaterial, attach, rng, input: new Input(canvas), world: new WorldMap(), assets: new Assets(quality), time: { t: 0, dt: .016, frame: 0, scale: 1, paused: false }, systems: {}, state: 'loading',
    progress(t, f) { if (msg && t) msg.textContent = t; if (bar && f !== undefined) bar.style.width = (f * 100).toFixed(0) + '%'; events.emit('progress', t, f); } };
  ctx.lights = Array.from({ length: 4 }, () => { const l = new THREE.PointLight(0xff9a4a, 0, 26, 2); l.layers.enableAll(); l.position.set(0, -999, 0); scene.add(l); return l; });   // fixed pool: claim with ctx.claimLight(); never add lights elsewhere (recompiles every shader)
  ctx.claimLight = () => ctx.lights.find((l) => !l.userData.used && (l.userData.used = true)) || null; ctx.releaseLight = (l) => { if (l) { l.userData.used = false; l.intensity = 0; l.position.set(0, -999, 0); } };
  ctx.progress('Raising the mountains', .05); await ctx.world.load('assets/world/', (f) => ctx.progress(null, .05 + f * .2)); ctx.physics = new Physics(ctx.world);
  ctx.pipeline = new Pipeline(); await ctx.pipeline.init(ctx); addEventListener('resize', () => ctx.pipeline.resize());
  const only = list('only'), skip = list('skip') || []; const names = SYSTEMS.filter((n) => (!only || only.includes(n)) && !skip.includes(n)); let k = 0; const s = ctx.world.spawn; camera.position.set(s[0], ctx.world.heightAt(s[0], s[2]) + 2, s[2]); ctx.debug = makeDebug(ctx);
  for (const n of names) {
    ctx.progress(null, .25 + .7 * k++ / names.length); let mod; try { mod = await import(`./${n}/index.js`); } catch (e) { if (/Failed to fetch/.test(e.message) && !(await fetch(`src/${n}/index.js`, { method: 'HEAD' })).ok) { console.warn(`[boot] system "${n}" not built yet`); continue; } console.error(`[boot] ${n} failed to load`, e); continue; }
    try { const sys = new mod.default(ctx); ctx[n] = ctx.systems[n] = sys; const t0 = performance.now(); await sys.init?.(ctx); console.log(`[boot] ${n} ${(performance.now() - t0).toFixed(0)}ms`); } catch (e) { console.error(`[boot] ${n} init failed`, e.stack || e); delete ctx.systems[n]; delete ctx[n]; }
  }
  for (const n of names) try { await ctx.systems[n]?.ready?.(ctx); } catch (e) { console.error(`[boot] ${n} ready failed`, e.stack || e); }
  ctx.debug.fromParams(); ctx.state = 'running'; let last = performance.now(), acc = 0; const cpu = ctx.cpu = {}; const errs = {};
  const run = (n, fn, dt) => { const sy = ctx.systems[n]; if (!sy || !sy[fn]) return; const t0 = performance.now(); try { sy[fn](ctx, dt); } catch (e) { errs[n] = (errs[n] || 0) + 1; if (errs[n] < 4) console.error(`[${n}.${fn}]`, e.stack || e); } const d = performance.now() - t0; cpu[n] = cpu[n] === undefined ? d : cpu[n] * .95 + d * .05; };
  const frame = ctx.step = (now, forced) => {
    const t0 = performance.now(); let dt = forced ?? Math.max(0, Math.min((now - last) / 1000, .1)); last = now; const T = ctx.time; T.real = dt; if (T.paused) dt = 0; dt *= T.scale; T.dt = dt; T.t += dt; T.frame++; U.uTime.value = T.t; U.uDt.value = dt; U.uFrame.value = T.frame;
    if (!forced) ctx.debug.update(T.real); for (const n of SYSTEMS) if (!LATE_CAMERA_SYSTEMS.has(n)) run(n, 'update', dt); camera.updateMatrixWorld(); for (const n of SYSTEMS) if (LATE_CAMERA_SYSTEMS.has(n)) run(n, 'update', dt); for (const n of SYSTEMS) run(n, 'lateUpdate', dt);
    const t1 = performance.now(); try { ctx.pipeline.render(ctx); } catch (e) { errs.render = (errs.render || 0) + 1; if (errs.render < 4) console.error('[render]', e.stack || e); } ctx.input.endFrame(); const t2 = performance.now(); cpu.render = (cpu.render ?? 0) * .95 + (t2 - t1) * .05; cpu.total = (cpu.total ?? 0) * .95 + (t2 - t0) * .05;
  };
  ctx.progress('', 1); for (let i = 0; i < 3; i++) frame(performance.now(), .016);
  // Frame pacing: never let the GPU fall more than one frame behind. Without this a saturated GPU queues frames and shows them in bursts (170-260 ms hitches).
  const gl = renderer.getContext(), fences = [], pace = P.get('pace') !== '0'; let waited = 0; const depth = P.has('queue') ? +P.get('queue') : 1;   // frames allowed in flight
  const loop = (now) => {
    requestAnimationFrame(loop); if (ctx.debug.frozen) return;
    if (pace) { while (fences.length) { const st = gl.clientWaitSync(fences[0], 0, 0); if (st === gl.TIMEOUT_EXPIRED) break; gl.deleteSync(fences.shift()); } if (fences.length > depth && waited++ < 30) return; waited = 0; }
    frame(now); if (pace && !gl.isContextLost()) { const f = gl.fenceSync(gl.SYNC_GPU_COMMANDS_COMPLETE, 0); if (f) fences.push(f); gl.flush(); if (fences.length > 4) gl.deleteSync(fences.shift()); }
  }; requestAnimationFrame(loop);
  const b = document.getElementById('boot'); setTimeout(() => { b.style.opacity = 0; setTimeout(() => b.remove(), 1300); }, 60); if (P.has('only') || P.has('auto') || P.has('fly') || P.has('cam')) b.style.transition = 'none'; events.emit('ready'); setTimeout(() => { window.__ready = true; }, 400);
}
boot().catch((e) => { console.error('[boot] fatal', e.stack || e); window.__failed = String(e); if (msg) msg.textContent = 'This browser could not start the world: ' + e.message; });
