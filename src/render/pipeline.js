// Frame graph. Internal resolution: shadows > opaque (layer 0) > half depth > AO + contact shadows > resolve A > scene copy (uSceneColor) > water (layer 1) > fx (layer 2)
// > half depth > sun shafts > resolve B (shafts, underwater) > velocity | canvas resolution: temporal AA/upsample > depth of field > bloom > exposure meter > display.
// See docs/render.md. Debug: ?view=ao|normal|shadow|volumetric|history|luma|light|velocity|bloom|none  ?dynres=0  ?taa=0  ?scale=.85
import * as THREE from 'three';
import { U } from '../core/globals.js';
import { CascadedSun, CSM_LAYER } from './csm.js';
import { GpuTimer } from './gputimer.js';
import { FullPass, FS_VERT, rt, GLSL_DEPTH, GLSL_NOISE, GLSL_COLOR, FLOAT } from './fullpass.js';
import { AO, DepthHalf } from './ao.js';
import { Volumetric } from './volumetric.js';
import { TAA } from './taa.js';
import { Velocity } from './velocity.js';
import { Bloom } from './bloom.js';
import { AutoExposure, DynRes } from './exposure.js';
import { Final } from './final.js';
export { FullPass, FS_VERT };
const OPAQUE = 1 | (15 << CSM_LAYER), WATER = 2, FX = 4;
const V2 = () => ({ value: new THREE.Vector2(1, 1) }), V4 = () => ({ value: new THREE.Vector4() }), M4 = () => ({ value: new THREE.Matrix4() });
/** joint bilateral lookup of the 4 half-res texels around a full-res pixel */
const GATHER = `uniform sampler2D tHZ; uniform ivec2 uOff; vec4 bw(ivec2 p,float V,out ivec2 b){ ivec2 M=textureSize(tHZ,0)-1; vec2 h=(vec2(p)-vec2(uOff))*.5,fl=floor(h),f=h-fl; b=ivec2(fl); vec4 z=vec4(texelFetch(tHZ,clamp(b,ivec2(0),M),0).r,texelFetch(tHZ,clamp(b+ivec2(1,0),ivec2(0),M),0).r,texelFetch(tHZ,clamp(b+ivec2(0,1),ivec2(0),M),0).r,texelFetch(tHZ,clamp(b+ivec2(1,1),ivec2(0),M),0).r); vec4 w=vec4((1.-f.x)*(1.-f.y),f.x*(1.-f.y),(1.-f.x)*f.y,f.x*f.y)+.02; w*=1./(.008+abs(z-V)/V); return w/dot(w,vec4(1.)); }
vec2 up2(sampler2D t,ivec2 b,vec4 w){ ivec2 M=textureSize(t,0)-1; return texelFetch(t,clamp(b,ivec2(0),M),0).rg*w.x+texelFetch(t,clamp(b+ivec2(1,0),ivec2(0),M),0).rg*w.y+texelFetch(t,clamp(b+ivec2(0,1),ivec2(0),M),0).rg*w.z+texelFetch(t,clamp(b+ivec2(1,1),ivec2(0),M),0).rg*w.w; }`;
export class Pipeline {
  async init(ctx) {
    this.ctx = ctx; const { renderer: r, scene, camera, params: P } = ctx, gl = r.getContext(); this.reversed = r.state.buffers.depth.getReversed(); if (!gl.getExtension('EXT_color_buffer_float') && !gl.getExtension('EXT_color_buffer_half_float')) throw new Error('floating point render targets are not available'); gl.getExtension('OES_texture_float_linear');
    if (!this.reversed) { camera.near = .3; camera.updateProjectionMatrix(); }   // without EXT_clip_control depth precision is much worse: trade near range for less z-fighting
    this.fx = { underwater: 0, damage: 0, lowHealth: 0, cold: 0, sense: 0, focus: 0, fade: 0, shelter: 0, focusDist: 0 }; this.exposure = { value: 1 }; this.sunShafts = 1; this.view = P.get('view') || ''; this.taaOn = P.get('taa') !== '0'; this.fixedScale = P.has('scale') ? +P.get('scale') : 0;
    const S = this.S = { uLin: V2(), uInfo: V4(), uFull: V2(), uOut: V2(), uOff: { value: new THREE.Vector2() }, uProj: V2(), uPJ: V2(), uView2W: M4(), uCam: { value: new THREE.Vector3() }, uReproj: M4(), uCurVP: M4(), uPrevVP: M4() };
    this.csm = new CascadedSun(r, scene, ctx.quality); this.timer = new GpuTimer(gl); r.shadowMap.enabled = true; r.shadowMap.type = THREE.PCFShadowMap; r.shadowMap.autoUpdate = false; r.autoClear = false; r.info.autoReset = false;
    const sm = r.shadowMap, smr = sm.render; sm.render = (l, s, c) => { if (!sm.needsUpdate || !l.length) return smr.call(sm, l, s, c); this.timer.pass('shadows'); smr.call(sm, l, s, c); this.timer.pass('opaque'); };
    this.dh = new DepthHalf(S); this.ao = new AO(S); this.vol = new Volumetric(S); this.taa = new TAA(S, this.exposure); this.vel = new Velocity(S); this.bloom = new Bloom(); this.ae = new AutoExposure(); this.dyn = new DynRes(); this.final = new Final(S, this.exposure);
    this.dyn.on = P.get('dynres') !== '0' && (P.has('dynres') || !(P.has('only') || P.has('auto') || P.has('cam'))) && !this.fixedScale;
    // resolve A: AO on the ambient part, contact shadow on the sun part of every opaque pixel; also stores view depth for water and fx
    this.resA = new FullPass(`${GLSL_DEPTH} ${GATHER} uniform sampler2D tColor,tDepth,tAO; uniform float uAO; out vec4 o;
void main(){ ivec2 p=ivec2(gl_FragCoord.xy); vec4 c=texelFetch(tColor,p,0); float V=min(linZ(texelFetch(tDepth,p,0).r),60000.); if(uAO>0.&&V<900.){ float amb=floor(c.a)/31.,sun=min(fract(c.a)/.96,1.); ivec2 g; vec4 w=bw(p,V,g); vec2 a=up2(tAO,g,w); float ao=a.x,cs=a.y; ao=mix(1.,ao*sqrt(ao),uAO); c.rgb*=max(0.,1.-min(amb,1.)*(1.-ao)-sun*(1.-cs)); } o=vec4(c.rgb,V); }`, { tColor: { value: null }, tDepth: { value: null }, tAO: { value: null }, tHZ: { value: null }, uOff: S.uOff, uAO: { value: 1 }, uLin: S.uLin, uInfo: S.uInfo });
    this.blit = new FullPass(`uniform sampler2D tColor; out vec4 o; void main(){ o=vec4(texelFetch(tColor,ivec2(gl_FragCoord.xy),0).rgb,0.); }`, { tColor: { value: null } });
    // resolve B: sun shafts, underwater medium, reactive mask in alpha
    const ub = { tColor: { value: null }, tCopy: { value: null }, tDepth: { value: null }, tVol: { value: null }, tHZ: { value: null }, uOff: S.uOff, uVolK: { value: 1 }, uUW: { value: 0 }, uLin: S.uLin, uInfo: S.uInfo, uFull: S.uFull, uView2W: S.uView2W, uCam: S.uCam }; for (const k of ['uSunDir', 'uSunColor', 'uFogSun', 'uSkyTex', 'uSkyIntensity', 'uFog', 'uMistBase']) ub[k] = U[k];
    this.resB = new FullPass(`${GLSL_DEPTH} ${GATHER} uniform sampler2D tColor,tCopy,tDepth,tVol,uSkyTex; uniform float uVolK,uUW,uSkyIntensity,uMistBase; uniform mat4 uView2W; uniform vec3 uSunDir,uSunColor,uCam; uniform vec2 uFogSun,uFull; uniform vec4 uFog; out vec4 o;
vec3 sky(vec3 d,float l){ return textureLod(uSkyTex,vec2(atan(d.z,d.x)*.15915494+.5,asin(clamp(d.y,-1.,1.))*.31830989+.5),l).rgb*uSkyIntensity; }
float od(float dy,float dist,float dens,float H,float base){ float a=exp(-clamp((uCam.y-base)/H,-3.,40.)),t=dy/H; float k=abs(t)>1e-3?(1.-exp(-clamp(t,-8.,60.)))/t:1.; return dens*a*k*dist; }
void main(){ ivec2 p=ivec2(gl_FragCoord.xy); vec4 c=texelFetch(tColor,p,0); float V=min(linZ(texelFetch(tDepth,p,0).r),60000.); vec3 q=viewPos(gl_FragCoord.xy/uFull,V); float D=length(q); vec3 d=mat3(uView2W)*(q/D); float react=c.a; float Vo=texelFetch(tCopy,p,0).a; if(V<Vo*.995-.01) react=.16;
  if(uVolK>0.){ ivec2 g; vec4 w=bw(p,V,g); vec2 a=up2(tVol,g,w); float s=a.x,hid=a.y;
    // the canopy also hides part of the sky-lit fog behind it: take that share of the analytic ambient in-scatter away
    float T=exp(-od(d.y*D,D,uFog.x,uFog.y,0.)-od(d.y*D,D,uFog.z,uFog.w,uMistBase)); vec3 hz=normalize(vec3(d.x,max(d.y,.02)*.6+.03,d.z));
    vec3 leaf=(uSunColor*.020*smoothstep(-.04,.25,uSunDir.y)+sky(vec3(0.,1.,0.),5.)*.15)*vec3(.90,1.03,.62); leaf=mix(vec3(dot(leaf,vec3(.2126,.7152,.0722))),leaf,.5);
    if(V<2000.) c.rgb*=mix(vec3(1.),vec3(.30,.43,.44),(1.-exp(-max(D-8.,0.)*.021))*min(hid*1.35,1.)*smoothstep(.02,.2,uSunDir.y)*smoothstep(.5,2.,uSunColor.g)); // under trees distance goes darker and cooler, not paler
    c.rgb=max(c.rgb+uVolK*(uSunColor*s+(leaf*.55-sky(hz,3.)*.85)*(1.-T)*hid),c.rgb*.08); }
  if(uUW>.001){ float dd=min(D,140.); vec3 k=vec3(.34,.085,.062); vec3 up=sky(vec3(0.,1.,0.),4.)+uSunColor*.12*max(uSunDir.y,0.); vec3 deep=up*vec3(.045,.17,.16); float mu=max(dot(d,uSunDir),0.); deep*=.35+.9*smoothstep(-.7,.8,d.y)+.9*pow(mu,6.); vec3 u=c.rgb*exp(-k*dd)*vec3(.82,.97,1.)+deep*(1.-exp(-(k*.55+.05)*dd)); c.rgb=mix(c.rgb,u,uUW); }
  o=vec4(c.rgb,react); }`, ub);
    this.dbg = new FullPass(`${GLSL_DEPTH} ${GLSL_COLOR} in vec2 vUv; out vec4 o; uniform sampler2D tA,tZ,tC; uniform sampler2DShadow tShadow; uniform int uMode; uniform float uExp; uniform vec2 uFull; uniform mat4 uView2W,uCsmMat[4]; uniform vec4 uCsmInfo; uniform vec3 uCam;
vec3 heat(float x){ x=clamp(x,0.,1.); return clamp(vec3(1.5-abs(4.*x-3.),1.5-abs(4.*x-2.),1.5-abs(4.*x-1.)),0.,1.); }
void main(){ ivec2 p=ivec2(vUv*uFull); vec4 a=texture(tA,vUv); vec3 c=vec3(0.); if(uMode==1) c=vec3(a.r,a.r*.5+a.g*.5,a.g); else if(uMode==2||uMode==3){ vec3 P=viewPos(vUv,linZ(texture(tZ,vUv).r)); vec3 w=(uView2W*vec4(P,1.)).xyz; vec3 N=normalize(cross(dFdx(w),dFdy(w))); if(uMode==2) c=N*.5+.5; else { c=vec3(.5); for(int i=0;i<int(uCsmInfo.y);i++){ vec3 s=(uCsmMat[i]*vec4(w+N*.05,1.)).xyz; vec2 b=vec2(i==1||i==3?.5:0.,i>=2?.5:0.); if(all(greaterThan(s.xy,b+.003))&&all(lessThan(s.xy,b+.497))){ c=(i==0?vec3(1.,.5,.4):i==1?vec3(.5,1.,.5):i==2?vec3(.4,.6,1.):vec3(1.,1.,.5))*(.15+.85*texture(tShadow,s)); break; } } } }
  else if(uMode==4) c=vec3(max(a.r,0.)*3.,max(-a.r,0.)*3.,a.g); else if(uMode==5) c=heat(a.a/18.); else if(uMode==6) c=heat((log2(max(luma(a.rgb)*uExp,1e-5))+8.)/12.); else if(uMode==7){ float v=texelFetch(tC,p,0).a; c=vec3(floor(v)/31.,fract(v)/.96,0.); } else if(uMode==8) c=a.x>50.?vec3(.1):vec3(abs(a.xy)*30.,.5); else c=a.rgb*uExp; o=vec4(c,1.); }`, { tA: { value: null }, tZ: { value: null }, tC: { value: null }, tShadow: { value: null }, uMode: { value: 0 }, uExp: this.exposure, uFull: S.uFull, uLin: S.uLin, uInfo: S.uInfo, uView2W: S.uView2W, uCam: S.uCam, uCsmMat: U.uCsmMat, uCsmInfo: U.uCsmInfo });
    this._shake = 0; this._q = new THREE.Quaternion(); this._e = new THREE.Euler(); this._cp = new THREE.Vector3(1e9, 0, 0); this._vp = new THREE.Matrix4(); this._pj = new THREE.Matrix4(); this._pji = new THREE.Matrix4(); this.hzi = 0; this._warm = 0;
    this.applyQuality(); this.resize(); ctx.events.on('quality', () => { this.csm.setQuality(ctx.quality); this.applyQuality(); this.dyn.s = 1; this.resize(); }); this.contextLoss(ctx);
  }
  applyQuality() { const q = this.ctx.quality; this.q = { ao: q.get('post.ao'), vol: q.get('post.volumetric'), bloom: q.get('post.bloom'), taa: q.get('render.taa') && this.taaOn, target: q.get('render.targetMs') }; }
  contextLoss(ctx) {
    ctx.canvas.addEventListener('webglcontextlost', (e) => { e.preventDefault(); if (this.lostEl) return; const d = this.lostEl = document.createElement('div'); d.style.cssText = 'position:fixed;inset:0;display:grid;place-items:center;background:#070a08e8;color:#e8e2d2;font:15px/1.6 ui-serif,Georgia,serif;text-align:center;z-index:1000'; d.innerHTML = '<div>The graphics device was reset by the system.<br>Your last save is safe.<br><br><button style="font:inherit;color:inherit;background:none;border:1px solid #cdb67c88;padding:8px 22px;cursor:pointer">Return to the world</button></div>'; d.querySelector('button').onclick = () => location.reload(); document.body.append(d); }, false);
  }
  /** register a root whose meshes move (props without a skeleton). skinned meshes are found automatically */
  trackMotion(root) { this.vel.track(root); } untrackMotion(root) { this.vel.untrack(root); }
  /** camera shake, a = 0..1 trauma that decays by itself */
  shake(a) { this._shake = Math.min(1, Math.max(this._shake, a)); }
  resize(fromDyn = false) {
    const { renderer: r, quality, camera } = this.ctx, w = innerWidth, h = innerHeight, d = Math.min(devicePixelRatio, 1.5, Math.sqrt(quality.get('render.outMP') * 1e6 / (w * h))), ow = Math.max(2, Math.round(w * d)), oh = Math.max(2, Math.round(h * d)); let s = this.fixedScale || Math.min(quality.get('render.scale') * d, Math.sqrt(quality.get('render.maxMP') * 1e6 / (w * h))); if (!this.q.taa) s = Math.min(s, d); s = Math.max(.34, s * (this.dyn.on ? this.dyn.s : 1));
    if (!fromDyn) { r.setPixelRatio(1); r.setSize(ow, oh, false); camera.aspect = w / h; camera.updateProjectionMatrix(); this.S.uOut.value.set(ow, oh); this.ow = ow; this.oh = oh; this.taa.resize(ow, oh); this.bloom.resize(ow, oh); this.final.resize(ow, oh); }
    const iw = Math.max(2, Math.round(w * s)), ih = Math.max(2, Math.round(h * s)); if (fromDyn && iw === this.w && ih === this.h) return; this.w = iw; this.h = ih; for (const k of ['rtMain', 'rtCopy', 'rtScene', 'hzA', 'hz0', 'hz1']) this[k]?.dispose();
    this.rtMain = rt(iw, ih, { depthBuffer: true }); this.rtMain.depthTexture = new THREE.DepthTexture(iw, ih, FLOAT); this.rtCopy = rt(iw, ih); this.rtScene = rt(iw, ih); const hw = Math.ceil(iw / 2), hh = Math.ceil(ih / 2), o = { type: FLOAT, format: THREE.RedFormat, minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter }; this.hzA = rt(hw, hh, o); this.hz0 = rt(hw, hh, o); this.hz1 = rt(hw, hh, o); this.ao.resize(hw, hh); this.vol.resize(hw, hh); this.vel.resize(iw, ih, this.rtMain.depthTexture);
    this.S.uFull.value.set(iw, ih); U.uResolution.value.set(iw, ih); U.uMipBias.value = this.q.taa ? Math.max(-1.2, Math.log2(iw / ow) - .35) : 0; this.newZ = true; this.ctx.events.emit(fromDyn ? 'renderscale' : 'resize', iw, ih);
  }
  render(ctx) {
    const { renderer: r, scene, camera, time } = ctx, T = this.timer, S = this.S, q = this.q, fx = this.fx, dt = Math.max(0, time.real ?? time.dt); r.info.reset(); T.frameStart(); T.pass('setup');
    const pn = performance.now(); if (this._fn === undefined) { this._fn = 0; this._f0 = pn; } else if (++this._fn >= 24) { const m = (pn - this._f0) / this._fn; if (m < 400) this._ft = m; this._fn = 0; this._f0 = pn; } this._ft ??= 16;   // mean frame interval over 24 frames: queued frames arrive in bursts, so single intervals mislead
    // saturated GPUs report overlapping frames twice, so the real frame interval caps the timer value
    // cannot hold the frame rate even at the smallest scale: step the preset down once per 6 s, unless the player chose one
    if (this.dyn.on && dt > 0) { const Q = this.ctx.quality, slow = this.dyn.s <= this.dyn.min + .01 && this._ft > 27; this._slow = slow ? (this._slow || 0) + Math.min(dt, .1) : 0; let own = null; try { own = localStorage.getItem('pw.quality'); } catch { } if (this._slow > 6 && !own && !this.ctx.params.has('q')) { this._slow = 0; const i = Q.names.indexOf(Q.name); if (i > 0) Q.set(Q.names[i - 1]); } }
    if (this.dyn.on && this.dyn.update(T.ext && T.ms.frame ? Math.min(T.ms.frame, this._ft * 1.02) : this._ft * .9, q.target, !!T.ext, dt)) this.resize(true);
    // --- camera: shake, matrices, jitter
    let shook = false; if (this._shake > .002) { shook = true; this._q.copy(camera.quaternion); const a = this._shake * this._shake, t = time.t * 1; const n = (k) => Math.sin(t * 31 + k * 1.7) * .5 + Math.sin(t * 47.3 + k * 4.1) * .33 + Math.sin(t * 71.7 + k * 9.2) * .17; this._e.set(n(1) * a * .03, n(2) * a * .024, n(3) * a * .035); camera.quaternion.multiply(this._qs ||= new THREE.Quaternion().setFromEuler(this._e)); this._qs.setFromEuler(this._e); this._shake = Math.max(0, this._shake - dt * 1.3); }
    scene.updateMatrixWorld(); camera.updateMatrixWorld(); this.csm.update(camera); U.uCamNearFar.value.set(camera.near, camera.far);
    const P = camera.projectionMatrix, e = P.elements, cut = this._cp.distanceToSquared(camera.position) > 400; this._cp.copy(camera.position); if (cut) { this.taa.reset = true; this.vol.fresh = true; this.ae.snap = Math.max(this.ae.snap, 6); }
    if (this.reversed && camera.reversedDepth !== true) { camera._reversedDepth = true; camera.updateProjectionMatrix(); }
    this._pj.copy(P); this._pji.copy(camera.projectionMatrixInverse); this._vp.multiplyMatrices(P, camera.matrixWorldInverse); S.uPrevVP.value.copy(cut || !this._hasVP ? this._vp : S.uCurVP.value); S.uCurVP.value.copy(this._vp); this._hasVP = true;
    S.uReproj.value.multiplyMatrices(S.uPrevVP.value, camera.matrixWorld); S.uView2W.value.copy(camera.matrixWorld); S.uCam.value.setFromMatrixPosition(camera.matrixWorld);
    const j = this.taa.jitter; if (q.taa) { this.taa.next(this.ow / this.w); e[8] = -2 * j.x / this.w; e[9] = -2 * j.y / this.h; camera.projectionMatrixInverse.copy(P).invert(); } else j.set(0, 0); U.uTaaPhase.value = q.taa ? time.frame % 64 : 0;
    S.uLin.value.set(this.reversed ? e[14] : e[14] / 2, this.reversed ? e[10] : (e[10] - 1) / 2); S.uProj.value.set(e[0], e[5]); S.uPJ.value.set(e[8], e[9]); S.uInfo.value.set(2 / e[0], 2 / e[5], (e[8] - 1) / e[0], (e[9] - 1) / e[5]); S.uOff.value.set(time.frame & 1, (time.frame >> 1) & 1);
    const mask = camera.layers.mask, D = this.rtMain.depthTexture; scene.matrixWorldAutoUpdate = false;
    // --- opaque (shadows render inside, before the first draw)
    r.shadowMap.needsUpdate = true; camera.layers.mask = OPAQUE; r.setRenderTarget(this.rtMain); r.setClearColor(0x000000, 1); r.clear(); r.render(scene, camera);
    let aoT = null; if (q.ao) { T.pass('ao'); this.dh.render(r, D, this.hzA); aoT = this.ao.render(r, camera, this.hzA); }
    T.pass('resolve'); { const u = this.resA.u; u.tColor.value = this.rtMain.texture; u.tDepth.value = D; u.tAO.value = aoT?.texture ?? null; u.tHZ.value = this.hzA.texture; u.uAO.value = aoT ? (this.aoStrength ?? 1) : 0; if (this.view === 'light') { this.dbg.u.tC.value = null; } this.resA.render(r, this.rtCopy); U.uSceneColor.value = this.rtCopy.texture; if (this.view !== 'light') { this.blit.u.tColor.value = this.rtCopy.texture; this.blit.render(r, this.rtMain); } }
    if (this.view === 'light') { camera.layers.mask = mask; scene.matrixWorldAutoUpdate = true; P.copy(this._pj); camera.projectionMatrixInverse.copy(this._pji); this.debugView(r, 7, this.rtMain.texture, this.rtMain.texture); T.frameEnd(); return; }
    T.pass('water'); camera.layers.mask = WATER; r.setRenderTarget(this.rtMain); r.render(scene, camera); T.pass('fx'); camera.layers.mask = FX; r.setRenderTarget(this.rtMain); r.render(scene, camera); camera.layers.mask = mask;
    // --- air
    const hz = this.hzi ? this.hz0 : this.hz1, pz = this.hzi ? this.hz1 : this.hz0; this.hzi ^= 1; T.pass('volumetric'); this.dh.render(r, D, hz); if (this.newZ) { this.dh.render(r, D, pz); this.newZ = false; }
    const uw = Math.max(fx.underwater, U.uUnderwater.value), sh = this.csm.depthTexture, volOn = q.vol > 0 && sh && uw < .5 && this.sunShafts > 0; const vt = volOn ? this.vol.render(r, hz, sh, q.vol, q.taa) : null; this._uw = (this._uw ?? uw) + (uw - (this._uw ?? uw)) * (1 - Math.exp(-14 * dt)); if (this._uw < .002) this._uw = 0;
    { const u = this.resB.u; u.tColor.value = this.rtMain.texture; u.tCopy.value = this.rtCopy.texture; u.tDepth.value = D; u.tVol.value = vt?.texture ?? null; u.tHZ.value = hz.texture; u.uVolK.value = vt ? this.sunShafts : 0; u.uUW.value = uw > .5 && !ctx.water?.ownMedium ? 1 : 0; this.resB.render(r, this.rtScene); }
    // --- time
    let out = this.rtScene, vel = null; if (q.taa) { T.pass('velocity'); vel = this.vel.render(r, ctx, camera); T.pass('taa'); out = this.taa.render(r, this.rtScene.texture, D, pz.texture, vel); this.vel.end(); }
    P.copy(this._pj); camera.projectionMatrixInverse.copy(this._pji); scene.matrixWorldAutoUpdate = true; if (shook) { camera.quaternion.copy(this._q); camera.updateMatrixWorld(); }
    // --- lens
    if (fx.focus > .01) { T.pass('dof'); out = this.final.focus(r, out, hz.texture, Math.min(1, fx.focus), fx.focusDist || this.centerDist(ctx), dt); }
    T.pass('bloom'); this.bloom.downsample(r, out, q.bloom ? undefined : 3); this.ae.meter(r, this.bloom.m[Math.min(2, this.bloom.m.length - 1)]); const bl = q.bloom ? this.bloom.upsample(r) : this.bloom.m[2]; { const S = this.ctx?.sky, L = U.uSunColor?.value, g = L ? (L.g ?? L.y) : 0, m = S && S.sunElev < -6 && g > 0 ? Math.min(1, g / .25) : 0; this.ae.max = 30 - 18 * m; } /* clear moonlight must still read as night; storms keep the higher cap */ this.ae.update(dt, this.exposure);
    this.final.u.uBloomK.value = q.bloom ? .055 : 0; const sunY = U.uSunColor.value; this.final.u.uNight.value = Math.max(0, Math.min(1, 1.15 - Math.max(sunY.x, sunY.y) * 1.4 - 2 ** this.ae.avg * 6));
    T.pass('display'); if (this.view && this.view !== 'none') this.showView(r, aoT, vt, out, vel, bl); else this.final.render(r, out, bl.texture, q.bloom ? this.bloom.gain : 1, Object.assign(this._fxo ||= {}, fx, { underwater: this._uw }), time.frame, dt); T.frameEnd();
  }
  centerDist(ctx) { const c = ctx.camera, d = this._fd ||= new THREE.Vector3(); c.getWorldDirection(d); const t = ctx.world.raycastTerrain(c.position, d, 160); return Math.min(t, 160); }
  debugView(r, mode, a, c = null) { const u = this.dbg.u; u.tA.value = a; u.tZ.value = this.rtMain.depthTexture; u.tC.value = c; u.tShadow.value = this.csm.depthTexture; u.uMode.value = mode; this.dbg.render(r, null); }
  showView(r, ao, vol, out, vel, bl) { const v = this.view; if (v === 'ao') this.debugView(r, 1, ao?.texture); else if (v === 'normal') this.debugView(r, 2, out.texture); else if (v === 'shadow') this.debugView(r, 3, out.texture); else if (v === 'volumetric') this.debugView(r, 4, vol?.texture); else if (v === 'history') this.debugView(r, 5, out.texture); else if (v === 'luma') this.debugView(r, 6, out.texture); else if (v === 'velocity') this.debugView(r, 8, vel ?? this.vel.rt.texture); else if (v === 'bloom') this.debugView(r, 9, bl.texture); else this.debugView(r, 9, out.texture); }
}
