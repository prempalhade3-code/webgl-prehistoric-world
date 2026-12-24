// Everything that turns the LUTs + cloud texture into what you see: uSkyTex (scratch + prefiltered mips), the visible dome, sun, moon, stars, milky way.
import * as THREE from 'three';
import { Pass, rt } from './pass.js';
import { SKYVIEW_GLSL } from './atmosphere.js';
import { CLOUD_GLSL } from './clouds.js';
import { rng } from '../core/util.js';
const W = 256, H = 128, LV = 9;
const N3 = /* glsl */`
float hs(vec3 p){ p=fract(p*.1031); p+=dot(p,p.zyx+31.32); return fract((p.x+p.y)*p.z); }
float vn(vec3 p){ vec3 i=floor(p),f=fract(p); f=f*f*(3.-2.*f); return mix(mix(mix(hs(i),hs(i+vec3(1,0,0)),f.x),mix(hs(i+vec3(0,1,0)),hs(i+vec3(1,1,0)),f.x),f.y),mix(mix(hs(i+vec3(0,0,1)),hs(i+vec3(1,0,1)),f.x),mix(hs(i+vec3(0,1,1)),hs(i+1.),f.x),f.y),f.z); }
float fb(vec3 p,int n){ float a=.5,s=0.,k=0.; for(int i=0;i<n;i++){ s+=a*vn(p); k+=a; p=p*2.03+17.1; a*=.52; } return s/k; }`;
export class Dome {
  constructor(ctx, atm, clouds) {
    this.ctx = ctx; this.atm = atm; this.cl = clouds; const r = this.r = ctx.renderer;
    this.amb = rt(4, 1, { minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter }); this.scratch = rt(W, H, { generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter, wrapS: THREE.RepeatWrapping }); this.sky = rt(W, H, { minFilter: THREE.LinearMipmapLinearFilter, wrapS: THREE.RepeatWrapping }); this.sky.texture.mipmaps = Array.from({ length: LV }, (_, i) => ({ width: Math.max(1, W >> i), height: Math.max(1, H >> i) }));
    this.u = { tSky0: { value: atm.view.textures[0] }, tSky1: { value: atm.view.textures[1] }, uSunPos: { value: new THREE.Vector3(0, 1, 0) }, ...clouds.disp, tAmb: { value: this.amb.texture }, uCloudSun: { value: new THREE.Vector3() }, uDeck: { value: new THREE.Vector4(0, .03, 1, 0) }, uFlash: { value: [new THREE.Vector4(), new THREE.Vector4(), new THREE.Vector4()] } };
    const S = this.u;
    this.pAmb = new Pass(SKYVIEW_GLSL + CLOUD_GLSL.replace('uniform sampler2D tClA,tClB,tAmb;', 'uniform sampler2D tClA,tClB,tAmb,tScr;') + `out vec4 o; uniform vec3 uSunUp,uNightAmb; void main(){ int k=int(gl_FragCoord.x); vec3 s=vec3(0); float w=0.;
      if(k==0){ for(int i=0;i<32;i++){ float y=(float(i)+.5)/32.,a=float(i)*2.39996; vec3 d=vec3(cos(a)*sqrt(1.-y*y),y,sin(a)*sqrt(1.-y*y)); s+=min(clearSky(d),vec3(3.))*(.3+y); w+=.3+y; } o=vec4(s/w+uNightAmb*.9,1.); }
      else if(k==1){ for(int i=0;i<16;i++){ float a=float(i)*.392699; s+=min(clearSky(vec3(cos(a),.12,sin(a))),vec3(3.)); } o=vec4(s/16.*.55+.075*uSunUp*.31831,1.); }
      else if(k==2){ vec3 up=vec3(0),lo=up; for(int i=0;i<16;i++){ float y=.12+.8*(float(i)+.5)/16.,a=float(i)*2.39996; vec3 d=vec3(cos(a)*sqrt(1.-y*y),y,sin(a)*sqrt(1.-y*y)); vec4 c=cloudAt(d); vec3 q=c.x*uCloudSun; float am=c.y+(1.-c.z)*.08; s+=q; w+=1.-c.z; up+=vec3(am); }
        vec3 a0=vec3(0); for(int i=0;i<8;i++){ float a=float(i)*.785; a0+=clearSky(vec3(cos(a)*.7,.7,sin(a)*.7)); } a0/=8.; vec3 q=(s+up*a0)/max(w,1.); q*=uDeck.z; o=vec4(q*.92,1.); }
      else { o=vec4(textureLod(tScr,vec2(.5,.80),6.).rgb,1.); } }`, { ...S, tScr: { value: this.scratch.texture }, uSunUp: { value: new THREE.Vector3() }, uNightAmb: { value: new THREE.Vector3() } });
    this.pSky = new Pass(SKYVIEW_GLSL + CLOUD_GLSL + `uniform vec3 uGround,uSunUp,uNightAmb; uniform float uMistW; out vec4 o; void main(){ float az=(vUv.x-.5)*6.2831853,el=(vUv.y-.5)*3.14159265; float ue=max(el,.004); vec3 d=vec3(cos(az)*cos(ue),sin(ue),sin(az)*cos(ue)); vec3 sky=clearSky(d); sky=min(sky,vec3(6.)); vec4 c=vec4(0);
      for(int i=0;i<4;i++){ float a2=az+(float(i&1)-.5)*.0125,e2=ue+(float(i>>1)-.5)*.0125; c+=cloudAt(vec3(cos(a2)*cos(e2),sin(max(e2,.002)),sin(a2)*cos(e2))); } c*=.25; vec3 col=addClouds(sky,c,d)+uNightAmb; vec3 av=texelFetch(tAmb,ivec2(3,0),0).rgb;
      { vec3 fw=(uSunUp*.31831+av)*.62; col=mix(col,fw*(.6+.4*dot(col,vec3(.33))/max(dot(fw,vec3(.33)),1e-4)),uMistW*(1.-smoothstep(.10,.40,abs(el)))); } // droplets scatter white: mist colour near the horizon
      if(el<0.){ vec3 g=uGround*(uSunUp*.31831+av); col=mix(col,mix(g,col,.10),smoothstep(-.09,-.62,el)); } o=vec4(max(col,0.),1.); }`, { ...S, uGround: { value: new THREE.Vector3(.075, .078, .045) }, uSunUp: this.pAmb.u.uSunUp, uNightAmb: this.pAmb.u.uNightAmb, uMistW: { value: 0 } });
    this.pMip = new Pass(`uniform sampler2D tScr; uniform float uLevel; uniform vec4 uPar; out vec4 o; vec2 uvOf(vec3 d){ return vec2(atan(d.z,d.x)*.15915494+.5,asin(clamp(d.y,-1.,1.))*.31830989+.5); }
      void main(){ if(uLevel<.5){ o=textureLod(tScr,vUv,0.); return; } float az=(vUv.x-.5)*6.2831853,el=(vUv.y-.5)*3.14159265; vec3 d=vec3(cos(az)*cos(el),sin(el),sin(az)*cos(el)); vec3 t=normalize(cross(abs(d.y)<.99?vec3(0,1,0):vec3(1,0,0),d)),b=cross(d,t); vec3 s=vec3(0); float w=0.; int n=int(uPar.y);
      for(int i=0;i<n;i++){ float q=(float(i)+.5)/float(n),ph=float(i)*2.3999632; float c=pow(1.-q,1./(uPar.x+1.)),sn=sqrt(max(0.,1.-c*c)); vec3 v=d*c+(t*cos(ph)+b*sin(ph))*sn; if(uLevel<4.5) v.y=d.y>=0.?abs(v.y):-abs(v.y); s+=min(textureLod(tScr,uvOf(v),uPar.z).rgb,vec3(8.)); w+=1.; } o=vec4(s/w,1.); }`, { tScr: { value: this.scratch.texture }, uLevel: { value: 0 }, uPar: { value: new THREE.Vector4() } });
    this.mipPar = [[0, 1, 0], [220, 16, 1], [60, 20, 1.6], [22, 24, 2.4], [8, 32, 3], [1, 48, 3.2], [1, 48, 3.2], [1, 48, 3.5], [1, 48, 4]];
    this.buildMoon(); this.buildMilky(); this.buildDome(); this.buildStars();
  }
  buildMoon() {
    this.moonTex = rt(512, 512, { type: THREE.HalfFloatType, generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter });
    new Pass(N3 + `out vec4 o; const int N=3; float crater(vec3 p,float f,float seed){ vec3 q=p*f,i=floor(q); float h=0.; for(int z=-1;z<=1;z++)for(int y=-1;y<=1;y++)for(int x=-1;x<=1;x++){ vec3 c=i+vec3(x,y,z); float r0=hs(c+seed); if(r0<.45) continue; vec3 o2=vec3(hs(c+seed+3.1),hs(c+seed+7.7),hs(c+seed+11.3)); vec3 cc=normalize((c+o2)/f)*f; float r=.14+.42*pow(fract(r0*37.7),2.6); float d=length(q-cc)/r; if(d<1.7){ float bowl=d<1.?(d*d-1.)*.9+.35*smoothstep(.22,.0,d)*step(.3,r):0.; float rim=exp(-pow((d-1.)*4.2,2.))*.42; h+=(bowl+rim+.12*smoothstep(1.7,1.,d)*step(1.,d))*r/f; } } return h; }
      float height(vec3 p){ return crater(p,3.,1.)*.9+crater(p,7.,5.)+crater(p,15.,9.)+crater(p,31.,13.)*.9+(fb(p*6.,5)-.5)*.02; }
      float mare(vec3 p){ return smoothstep(.50,.60,fb(p*1.55+vec3(4.3,1.2,7.9),4)+.10*p.x+.03*fb(p*9.,3)); }
      void main(){ vec2 e=(vUv*2.-1.)*1.02; float r2=dot(e,e); vec3 n=vec3(e,sqrt(max(0.,1.-r2))); vec3 t=normalize(vec3(n.z+.0001,0.,-n.x)),b=cross(n,t); float ep=.004; float h=height(n); float m=mare(n); float k=mix(5.2,2.6,m); vec3 g=n-(t*(height(normalize(n+t*ep))-h)+b*(height(normalize(n+b*ep))-h))/ep*k*.2; g=normalize(g);
        float ray=0.; for(int i=0;i<N;i++){ vec3 c=normalize(vec3(sin(float(i)*2.4+.5)*.55,-.55+float(i)*.5,.75)); float d=acos(clamp(dot(n,c),-1.,1.)); vec3 q=normalize(cross(c,n)); float a=atan(dot(q,vec3(0,1,0)),dot(q,vec3(1,0,0))); ray+=pow(.5+.5*sin(a*11.+4.*sin(a*3.+float(i))),5.)*exp(-d*3.6)*.5+exp(-pow(d*20.,2.))*.7; }
        float al=mix(.34,.155,m)*(.80+.4*fb(n*11.,5))*(1.+ray*.7); o=vec4(g.xy,al,smoothstep(1.,.985,sqrt(r2)*1.0)); }`).render(this.r, this.moonTex);
  }
  buildMilky() {
    this.milky = rt(2048, 1024, { type: THREE.UnsignedByteType, generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter, wrapS: THREE.RepeatWrapping });
    new Pass(N3 + `out vec4 o; void main(){ float l=(vUv.x-.5)*6.2831853,bb=(vUv.y-.5)*3.14159265; vec3 d=vec3(cos(l)*cos(bb),sin(bb),sin(l)*cos(bb)); float w=(fb(d*3.1,4)-.5)*.16; float y=bb+w; float bulge=exp(-l*l*1.6); float band=exp(-pow(abs(y)/(.13+.17*bulge),1.6)); float cloud=.32+1.25*pow(fb(d*7.+3.,6),1.5); float disc=band*cloud*(.34+.50*bulge+.40*fb(d*2.2,3));
      float lane=fb(vec3(d.x*5.,d.y*13.+w*14.,d.z*5.)+9.,6); float fine=fb(d*31.+w*9.,5); float dust=smoothstep(.36,.62,lane+.24*exp(-pow((y-.012)/.050,2.))-.06+(fine-.5)*.30)*exp(-pow(y/.17,2.)); disc*=1.-.93*dust; disc*=.55+.9*fine; float grain=pow(vn(d*620.),8.)*.9; vec3 c=mix(vec3(.62,.74,1.),vec3(1.,.80,.58),clamp(bulge*.9+dust*.35,0.,1.))*disc*(.85+grain*1.3); float neb=pow(fb(d*13.+31.,4),5.)*band*2.; c+=vec3(1.,.28,.34)*neb*.45; o=vec4(sqrt(clamp(c*.62,0.,1.)),1.); }`).render(this.r, this.milky);
  }
  buildDome() {
    const { ctx } = this, S = this.u; this.star = { value: new THREE.Matrix3() }; this.nu = { uNight: { value: 0 }, uMoonPos: { value: new THREE.Vector3() }, uMoonE: { value: new THREE.Vector3() }, uSunDisc: { value: new THREE.Vector3() }, tMoon: { value: this.moonTex.texture }, tMilky: { value: this.milky.texture }, uStar: this.star, uMoonR: { value: .0098 }, uFlashSky: { value: 0 }, uNightAmb: this.pSky.u.uNightAmb };
    const mat = this.mat = ctx.shaderMaterial({ glslVersion: THREE.GLSL3, side: THREE.DoubleSide, depthWrite: false, depthTest: true, uniforms: { ...S, ...this.nu }, vertexShader: `out vec3 vD; uniform float uFar; void main(){ vec4 p=vec4(position.xy,FARZ,1.); vec4 v=inverse(projectionMatrix)*vec4(position.xy,.5,1.); vD=(vec4(v.xyz/v.w,0.)*viewMatrix).xyz; gl_Position=p; }`.replace('FARZ', ctx.pipeline.reversed ? '0.' : '1.').replace('uniform float uFar;', ''), fragmentShader: `out highp vec4 fc; in vec3 vD;
#include <pw_common>
${SKYVIEW_GLSL}${CLOUD_GLSL}
uniform float uNight,uMoonR,uFlashSky; uniform vec3 uMoonPos,uMoonE,uSunDisc,uNightAmb; uniform sampler2D tMoon,tMilky; uniform mat3 uStar;
void main(){ vec3 v=normalize(vD); vec3 d=normalize(vec3(v.x,max(v.y,0.),v.z)); vec3 sky=clearSky(d)+uNightAmb; vec4 c=cloudAt(d); vec3 beyond=vec3(0); float Tc=c.z; float hz=smoothstep(0.,.10,v.y);
  if(uNight>.002&&v.y>-.02){ vec3 g=uStar*v; vec3 mw=texture(tMilky,vec2(atan(g.z,g.x)*.15915494+.5,asin(clamp(g.y,-1.,1.))*.31830989+.5)).rgb; mw*=mw; beyond+=mw*(.30+1.2*dot(mw,vec3(.4)))*.17*uNight*hz; }
  float cm=dot(v,uMoonPos); if(cm>.9985&&uMoonE.z>0.){ vec3 X=normalize(cross(vec3(0,1,0),uMoonPos)),Y=cross(uMoonPos,X); vec2 e=vec2(dot(v,X),dot(v,Y))/uMoonR; float r=length(e); if(r<1.){ vec4 m=textureLod(tMoon,vec2(e.x,e.y)/1.02*.5+.5,max(0.,log2(512.*fwidth(e.x)*.5))); vec3 n=vec3(m.xy,-sqrt(max(0.,1.-dot(m.xy,m.xy)))); vec3 wn=normalize(X*n.x+Y*n.y+uMoonPos*n.z); float a=smoothstep(1.,1.-min(.5,3.*fwidth(r)),r);
      float nl=max(dot(wn,uSunPos),0.),nv=max(-n.z,.05); float ls=nl/(nl+nv)*1.6; vec3 mc=(m.z*(ls*vec3(1.,.96,.88)*2.6+vec3(.010,.013,.018)))*mix(.30,1.,uNight); float ex=smoothstep(-.01,.10,uMoonPos.y); mc*=mix(vec3(1.,.42,.16)*.5,vec3(1.),ex); beyond*=1.-a; beyond+=mc*a*smoothstep(-.012,.004,v.y); } }
  float cs=dot(v,uSunPos); float sr=.0070; if(cs>.9996){ float an=acos(min(cs,1.))/sr; float k=1.-smoothstep(1.-fwidth(an)*.8,1.+fwidth(an)*.8,an); float mu=sqrt(max(0.,1.-an*an)); vec3 ld=pow(vec3(mu),vec3(.30,.42,.62)); beyond+=uSunDisc*ld*k*smoothstep(-.012,-.002,v.y)*pow(Tc,1.5); }
  vec3 col=addClouds(sky+beyond,c,d); col*=1.+uFlashSky*.35; col+=vec3(.62,.70,1.)*uFlashSky*.10;
  { // the same haze + mist the terrain gets, for an infinitely distant point
    float dy=max(v.y,2e-4); float hzO=uFog.x*exp(-clamp(cameraPosition.y/uFog.y,-3.,40.))*min(uFog.y/dy,1.2e5)*smoothstep(.35,-.02,v.y); float mi=uFog.z*exp(-clamp((cameraPosition.y-uMistBase)/uFog.w,-3.,40.))*min(uFog.w/dy,1.2e5); float T=v.y<0.?0.:exp(-hzO-mi);
    vec3 hd=normalize(vec3(d.x,max(d.y,.02)*.6+.03,d.z)); vec3 f=pwSky(hd,3.); col=mix(f,col,T)+uSunColor*uFogSun.x*pwHG(dot(v,uSunDir),uFogSun.y)*(1.-exp(-hzO*1.2-mi*.7))*smoothstep(-.06,.12,uSunDir.y); }
  fc=vec4(max(col,0.),1.); }` });
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(new Float32Array([-1, -1, 0, 3, -1, 0, -1, 3, 0]), 3)); const o = this.mesh = new THREE.Mesh(g, mat); o.frustumCulled = false; o.renderOrder = 1e4; o.name = 'sky-dome'; ctx.scene.add(o);
  }
  buildStars() {
    const { ctx } = this, n = 9000, R = rng(977), pos = new Float32Array(n * 3), dat = new Float32Array(n * 4), pole = new THREE.Vector3(.0, 1, 0), v = new THREE.Vector3(); let k = 0;
    while (k < n) { v.set(R.gauss(), R.gauss(), R.gauss()).normalize(); const band = Math.exp(-((Math.asin(v.dot(pole)) / .24) ** 2)); if (R() > .42 + .58 * band) continue; pos.set([v.x, v.y, v.z], k * 3); const m = -1.2 + Math.log10(1 + R() * (10 ** (.46 * 7.4) - 1)) / .46, flux = Math.pow(10, -.4 * m), t = R(); /* 0 blue .. 1 orange */ dat.set([flux, t * t, R() * 6.283, 5 + R() * 9], k * 4); k++; }
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(pos, 3)); g.setAttribute('aD', new THREE.BufferAttribute(dat, 4)); this.starInv = { value: new THREE.Matrix3() };
    const m = ctx.shaderMaterial({ glslVersion: THREE.GLSL3, transparent: true, depthWrite: false, depthTest: true, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor, uniforms: { ...this.u, uNight: this.nu.uNight, uStarInv: this.starInv, uMoonPos: this.nu.uMoonPos, uMoonR: this.nu.uMoonR },
      vertexShader: `in vec4 aD; out vec3 vC; out float vS; uniform mat3 uStarInv; uniform vec2 uResolution; uniform float uNight,uMoonR; uniform vec3 uMoonPos;\n#include <pw_common>\n${CLOUD_GLSL}
void main(){ vec3 d=uStarInv*position; vec4 p=projectionMatrix*vec4(mat3(viewMatrix)*d,1.); gl_Position=vec4(p.xy,FARZ*p.w,p.w); float am=1./max(d.y+.03,.03); float ext=exp(-.11*am); float f=aD.x*ext; float tw=1.+min(.65,.10*am)*(sin(uTime*aD.w+aD.z)*.6+sin(uTime*aD.w*2.3+aD.z*3.)*.4);
  float T=cloudAt(d).z; T*=T; float mist=exp(-uFog.z*exp(-clamp((cameraPosition.y-uMistBase)/uFog.w,-3.,40.))*uFog.w/max(d.y,.01)); float px=uResolution.y/720.; float s=clamp(1.9+1.5*pow(f,.28),1.9,5.)*px; vS=s; vec3 col=mix(mix(vec3(.66,.78,1.),vec3(1.,.97,.92),clamp(aD.y*2.5,0.,1.)),vec3(1.,.70,.42),clamp(aD.y*1.7-.7,0.,1.)); col.b*=mix(1.,.7,smoothstep(6.,25.,am));
  float E=.62*pow(f,.70)*tw*uNight*T*mist*step(uMoonR,length(d-uMoonPos)); vC=col*E; gl_PointSize=s+1.; if(d.y<-.01||E<.0008) gl_Position=vec4(2.,2.,2.,1.); }`.replace('FARZ', ctx.pipeline.reversed ? '0.' : '.999999'),
      fragmentShader: `out highp vec4 fc; in vec3 vC; in float vS; void main(){ vec2 q=(gl_PointCoord-.5)*(vS+1.); float k=exp(-dot(q,q)*1.35)+.022*exp(-dot(q,q)*.22); fc=vec4(vC*k,0.); }` });
    const o = this.stars = new THREE.Points(g, m); o.frustumCulled = false; o.renderOrder = 1e4 + 1; o.visible = false; ctx.scene.add(o);
  }
  updateTex(full) { const r = this.r; this.pAmb.render(r, this.amb); this.pSky.render(r, this.scratch); if (full) for (let i = 0; i < LV; i++) this.mip(i); }
  mip(i) { const t = this.sky, p = this.pMip.u, w = Math.max(1, W >> i), h = Math.max(1, H >> i); t.viewport.set(0, 0, w, h); t.scissor.set(0, 0, w, h); p.uLevel.value = i; p.uPar.value.set(this.mipPar[i][0], this.mipPar[i][1], this.mipPar[i][2], 0); this.pMip.render(this.r, t, 0, i); }
}
