// Shared shader state. Every lit material in the game automatically gets: cascaded sun shadows, sky-driven ambient,
// aerial perspective + ground mist, global wetness, canopy ambient occlusion and (opt-in) foliage translucency.
// This works by rewriting three's ShaderChunks once, and by attaching the shared uniforms in Material.onBeforeCompile.
import * as THREE from 'three';

const v2 = (x = 0, y = 0) => new THREE.Vector2(x, y), v3 = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z), v4 = (x = 0, y = 0, z = 0, w = 0) => new THREE.Vector4(x, y, z, w);
const black = new THREE.DataTexture(new Uint8Array([0, 0, 0, 255]), 1, 1); black.needsUpdate = true;
const white = new THREE.DataTexture(new Uint8Array([255, 255, 255, 255]), 1, 1); white.needsUpdate = true;
const skyDefault = (() => { // gradient until the sky system provides the real one
  const w = 64, h = 32, d = new Float32Array(w * h * 4);
  for (let j = 0; j < h; j++) for (let i = 0; i < w; i++) { const e = j / (h - 1) * 2 - 1, k = (j * w + i) * 4, t = Math.max(0, e); const g = e < 0; d[k] = g ? .16 : .55 - .38 * t; d[k + 1] = g ? .17 : .68 - .33 * t; d[k + 2] = g ? .12 : .85 - .12 * t; d[k + 3] = 1; }
  const t = new THREE.DataTexture(Uint16Array.from(d, THREE.DataUtils.toHalfFloat), w, h, THREE.RGBAFormat, THREE.HalfFloatType); t.wrapS = THREE.RepeatWrapping; t.magFilter = THREE.LinearFilter; t.minFilter = THREE.LinearMipmapLinearFilter; t.generateMipmaps = true; t.needsUpdate = true; return t;
})();

/** The single shared uniform table. Systems write `.value`; every shader reads the same object. */
export const U = {
  uTime: { value: 0 }, uDt: { value: 0.016 }, uFrame: { value: 0 },
  uSunDir: { value: v3(.45, .62, .35).normalize() },   // direction TOWARDS the active key light (sun by day, moon by night)
  uSunColor: { value: v3(6.2, 5.4, 4.3) },             // linear radiance of the key light (already includes atmosphere extinction and clouds cover)
  uSkyTex: { value: skyDefault },                      // equirect sky radiance, no sun disc, mipmapped, RepeatWrapping S. v=1 is zenith. lower half = ground bounce
  uSkyIntensity: { value: 1 },                         // multiplies ambient from uSkyTex
  uFog: { value: v4(.000045, 1100, .0025, 22) },       // haze density /m, haze scale height m, mist density /m, mist scale height m
  uMistBase: { value: 40 },                            // world y at which mist density is maximal
  uFogSun: { value: v2(.55, .76) },                    // sun in-scatter strength, Mie g
  uWind: { value: v4(1, 0, .35, 0) },                  // dir.xz (unit), strength 0..1 (storm = 1), gust phase
  uGustOff: { value: v2() },                           // integrated gust travel (written by sky); keeps pwGust continuous when wind changes
  uWet: { value: 0 },                                  // 0 dry .. 1 soaked
  uRain: { value: 0 },
  uSnowLine: { value: 1080 },
  uMaskA: { value: black }, uMaskB: { value: black },  // world masks: A = forest, moisture, rock, sand | B = volcanic, swamp, grassland, snow
  uCloudShadow: { value: white }, uCloudShadowXf: { value: v4(1 / 6000, 0, 0, 0) }, // r = sun transmittance; uv = world.xz * xf.x + xf.zw
  uCsmMat: { value: [0, 1, 2, 3].map(() => new THREE.Matrix4()) },
  uCsmSplit: { value: v4(14, 48, 170, 620) },          // cascade far distances (view depth)
  uCsmTexel: { value: v4() },                          // world size of a shadow texel per cascade
  uCsmInfo: { value: v4(1 / 3072, 4, 1, 0) },          // 1/atlas size, cascade count, strength, 0
  uPush: { value: Array.from({ length: 12 }, () => v4(0, -9999, 0, 0)) }, // things that bend vegetation: xyz centre, w radius
  uPushN: { value: 0 },
  uPlayerPos: { value: v3() },
  uSceneColor: { value: black }, /* rgb = opaque HDR scene, a = view depth in metres */ uResolution: { value: v2(1, 1) }, uCamNearFar: { value: v2(.12, 16000) }, // opaque scene copy, valid in layer 1 (water) and 2 (fx)
  uUnderwater: { value: 0 },
  uWorldSize: { value: 8192 },
  uTaaPhase: { value: 0 },                             // frame index 0..63 while temporal AA runs (0 otherwise): add it to screen-space dither so noise resolves over time, see pwDither()
  uMipBias: { value: 0 },                              // texture LOD bias that compensates for upsampling; maps in built-in materials get it automatically. custom: texture(t,uv,uMipBias)
};

export const GLSL_COMMON = /* glsl */`
#ifndef PW_COMMON
#define PW_COMMON
uniform float uTime, uWet, uRain, uSkyIntensity, uMistBase, uUnderwater, uWorldSize, uSnowLine; uniform vec3 uSunDir, uSunColor, uPlayerPos; uniform vec4 uFog, uWind; uniform vec2 uFogSun, uGustOff;
uniform sampler2D uSkyTex; uniform float uTaaPhase;
#ifndef PW_MIPBIAS
#define PW_MIPBIAS
uniform float uMipBias;
#endif
float pwHash12(vec2 p){ vec3 q=fract(vec3(p.xyx)*.1031); q+=dot(q,q.yzx+33.33); return fract((q.x+q.y)*q.z); }
vec2 pwHash22(vec2 p){ vec3 q=fract(vec3(p.xyx)*vec3(.1031,.1030,.0973)); q+=dot(q,q.yzx+33.33); return fract((q.xx+q.yz)*q.zy); }
float pwHash13(vec3 p){ p=fract(p*.1031); p+=dot(p,p.zyx+31.32); return fract((p.x+p.y)*p.z); }
float pwNoise(vec2 p){ vec2 i=floor(p),f=fract(p); f=f*f*(3.-2.*f); return mix(mix(pwHash12(i),pwHash12(i+vec2(1,0)),f.x),mix(pwHash12(i+vec2(0,1)),pwHash12(i+1.),f.x),f.y); }
float pwNoise3(vec3 p){ vec3 i=floor(p),f=fract(p); f=f*f*(3.-2.*f); return mix(mix(mix(pwHash13(i),pwHash13(i+vec3(1,0,0)),f.x),mix(pwHash13(i+vec3(0,1,0)),pwHash13(i+vec3(1,1,0)),f.x),f.y),mix(mix(pwHash13(i+vec3(0,0,1)),pwHash13(i+vec3(1,0,1)),f.x),mix(pwHash13(i+vec3(0,1,1)),pwHash13(i+1.),f.x),f.y),f.z); }
float pwFbm(vec2 p){ float a=.5,s=0.; for(int i=0;i<4;i++){ s+=a*pwNoise(p); p=mat2(1.6,1.2,-1.2,1.6)*p; a*=.5; } return s; }
float pwIGN(vec2 p){ return fract(52.9829189*fract(dot(p,vec2(.06711056,.00583715)))); }
/** 0..1 screen dither that temporal AA resolves: use for LOD cross-fades, hashed alpha, ray offsets. pass gl_FragCoord.xy */
float pwDither(vec2 p){ return pwIGN(p+5.588238*uTaaPhase); }
/** opaque alpha channel = how much of the pixel is ambient light and how much is direct sun (0..1 each). Screen-space AO only darkens the ambient part, contact shadows only the sun part. Built-in lit materials write this; custom opaque shaders may: gl_FragColor.a = pwPackLight(ambientFraction, sunFraction) */
float pwPackLight(float amb,float sun){ return floor(clamp(amb,0.,1.)*31.+.5)+clamp(sun,0.,1.)*.96; }
vec2 pwSkyUv(vec3 d){ return vec2(atan(d.z,d.x)*.15915494+.5, asin(clamp(d.y,-1.,1.))*.31830989+.5); }
vec3 pwSky(vec3 d,float lod){ return textureLod(uSkyTex,pwSkyUv(d),lod).rgb*uSkyIntensity; }
float pwHG(float c,float g){ float g2=g*g; return (1.-g2)/(12.5663706*pow(max(1.+g2-2.*g*c,1e-4),1.5)); }
/** gust field: 0..~1.4, travels with the wind. Same function exists on the CPU as wind.gustAt(x,z). */
float pwGust(vec2 xz){ vec2 q=xz*.018-uGustOff; return uWind.z*(.35+1.05*pwNoise(q)*pwNoise(q*2.7+9.)*2.); }
/** radiance of sunlit foliage seen from below: what replaces the blue sky inside a forest. Filtered sun + a little sky, green-gold */
vec3 pwCanopyLight(){ return (uSunColor*.020*smoothstep(-.04,.25,uSunDir.y)+pwSky(vec3(0.,1.,0.),5.)*mix(.42,.15,smoothstep(.5,2.,uSunColor.g)))*vec3(.90,1.03,.62); }
/** least ambient radiance at any hour and weather (adapted eyes): keeps the ground, the player and near shapes readable, still far below firelight */
vec3 pwNightFloor(float ny,float ao){ return vec3(.0320,.0368,.0410)*(.62+.38*ny)*(.55+.45*ao); }
/** optical depth between camera and point for exponential height fog */
float pwFogOD(float camY,float dy,float dist,float dens,float H,float base){ float a=exp(-clamp((camY-base)/H,-3.,40.)); float t=dy/H; float k=abs(t)>1e-3?(1.-exp(-clamp(t,-8.,60.)))/t:1.; return dens*a*k*dist; }
/** aerial perspective. returns rgb = in-scatter, a = transmittance */
vec4 pwAtmos(vec3 cam,vec3 wp){
  vec3 dv=wp-cam; float dist=length(dv); vec3 d=dv/max(dist,1e-3);
  float haze=pwFogOD(cam.y,dv.y,dist,uFog.x,uFog.y,0.);
  float mist=pwFogOD(cam.y,dv.y,dist,uFog.z,uFog.w,uMistBase);
  float T=exp(-haze-mist); float mu=dot(d,uSunDir);
  vec3 hz=normalize(vec3(d.x,max(d.y,.02)*.6+.03,d.z)); vec3 sky=pwSky(hz,3.);
  vec3 ins=sky*(1.-T); float sunUp=smoothstep(-.06,.12,uSunDir.y);
  ins+=uSunColor*uFogSun.x*pwHG(mu,uFogSun.y)*(1.-exp(-haze*1.2-mist*.7))*sunUp;
  return vec4(ins,T);
}
#endif
`;
const CSM_PARS = /* glsl */`
uniform mat4 uCsmMat[4]; uniform vec4 uCsmSplit, uCsmTexel, uCsmInfo, uCloudShadowXf; uniform sampler2D uCloudShadow;
float pwCloudShadow(vec3 wp){ return texture(uCloudShadow,wp.xz*uCloudShadowXf.x+uCloudShadowXf.zw).r; }
#if defined( USE_SHADOWMAP ) && NUM_DIR_LIGHT_SHADOWS > 0
float pwCsmTap(vec3 c,float rad,float phi,vec4 lim){ float s=0.; for(int i=0;i<PW_SHADOW_TAPS;i++){ vec2 o=vogelDiskSample(i,PW_SHADOW_TAPS,phi)*rad*uCsmInfo.x; s+=texture(directionalShadowMap[0],vec3(clamp(c.xy+o,lim.xy,lim.zw),c.z)); } return s/float(PW_SHADOW_TAPS); }
/** sun visibility 0..1. Penumbra widens with the distance to the occluder in the near cascades (contact = crisp, high canopy = soft). */
float pwSunShadow(vec3 wp,vec3 wn,float viewZ){
  float ign=pwIGN(gl_FragCoord.xy+5.588238*uTaaPhase),phi=ign*PI2; int n=int(uCsmInfo.y); int c=n;
  // first cascade that contains the point (robust to staggered cascade updates); dithered border dissolves the seam
  float jb=.09*fract(ign*7.31+.37); float sl=1.-clamp(dot(wn,uSunDir),0.,1.); vec4 p,lim; float tx=1.; bool hit=false;
  for(int i=0;i<n;i++){ tx=i==0?uCsmTexel.x:i==1?uCsmTexel.y:i==2?uCsmTexel.z:uCsmTexel.w;
    p=uCsmMat[i]*vec4(wp+wn*tx*(.7+1.9*sl)+uSunDir*tx*.7,1.); vec2 o=vec2(i==1||i==3?.5:0.,i>=2?.5:0.); lim=vec4(o+uCsmInfo.x*3.,o+.5-uCsmInfo.x*3.);
    if(all(greaterThan(p.xy,lim.xy+jb*.5))&&all(lessThan(p.xy,lim.zw-jb*.5))&&p.z<1.&&p.z>0.){ c=i; hit=true; break; } }
  if(!hit) return 1.;
  float rad=1.35;
  if(c<2&&PW_SHADOW_TAPS<4) rad=max(1.2,.045/tx); // thin foliage: fixed penumbra, no probes
  else if(c<2){ // two probe taps lifted towards the sun: still blocked 1.2 m / 8 m up means a distant occluder, so a wide penumbra
    float dz=dot(vec3(uCsmMat[c][0].z,uCsmMat[c][1].z,uCsmMat[c][2].z),uSunDir); vec2 q=vec2(cos(phi),sin(phi))*uCsmInfo.x/tx;
    float o1=1.-texture(directionalShadowMap[0],vec3(clamp(p.xy+q*.05,lim.xy,lim.zw),p.z+dz*1.2)),o2=1.-texture(directionalShadowMap[0],vec3(clamp(p.xy-q*.13,lim.xy,lim.zw),p.z+dz*8.));
    rad=max(c==0?1.15:1.3,(.014+.026*o1+.1*o2)/tx); }
  float s=pwCsmTap(p.xyz,rad,phi,lim);
  if(c==n-1){ vec2 e=min(p.xy-lim.xy,lim.zw-p.xy); s=mix(1.,s,smoothstep(0.,.05,min(e.x,e.y))); }
  return mix(1.,s,uCsmInfo.z);
}
/** share of the ground within a few metres that the sun reaches, 0..1: drives the soft bounce around sun pools under trees */
float pwSunOpen(vec3 wp){ int n=int(uCsmInfo.y),i=min(2,n-1); vec4 p=uCsmMat[i]*vec4(wp+uSunDir*.9,1.); vec2 o=vec2(i==1?.5:0.,i>=2?.5:0.); vec4 lim=vec4(o+uCsmInfo.x*2.,o+.5-uCsmInfo.x*2.); if(any(lessThan(p.xy,lim.xy))||any(greaterThan(p.xy,lim.zw))||p.z>1.||p.z<0.) return .3;
  float ph=pwIGN(gl_FragCoord.xy+5.588238*uTaaPhase)*PI2,s=0.; float k=uCsmInfo.x/(i==2?uCsmTexel.z:uCsmTexel.y); const int NO=2; for(int j=0;j<NO;j++){ float r=1.+2.6*float(j),a=ph+float(j)*2.4; s+=texture(directionalShadowMap[0],vec3(clamp(p.xy+vec2(cos(a),sin(a))*r*k,lim.xy,lim.zw),p.z)); } return s/float(NO)*uCsmInfo.z; }
#else
float pwSunOpen(vec3 wp){ return .3; }
float pwSunShadow(vec3 wp,vec3 wn,float viewZ){ return 1.; }
#endif
`;

const C = THREE.ShaderChunk; let installed = false;
function install() {
  if (installed) return; installed = true;
  C.pw_common = GLSL_COMMON;
  C.fog_pars_vertex = `#ifdef USE_FOG\n varying vec3 vPwView;\n#endif`;
  C.fog_vertex = `#ifdef USE_FOG\n vPwView = mvPosition.xyz;\n#endif`;
  C.fog_pars_fragment = `#ifdef USE_FOG\n varying vec3 vPwView;\n#endif\n#include <pw_common>\n`;
  C.fog_fragment = `float pwFogT = 1.0;\n#if defined( USE_FOG ) && !defined( PW_NO_ATMOS )\n { vec3 pwWp = cameraPosition + ( vec4( vPwView, 0.0 ) * viewMatrix ).xyz; vec4 pwA = pwAtmos( cameraPosition, pwWp ); pwFogT = pwA.a;\n #ifdef PW_PREMULT\n gl_FragColor.rgb = gl_FragColor.rgb * pwA.a + pwA.rgb * gl_FragColor.a;\n #else\n gl_FragColor.rgb = gl_FragColor.rgb * pwA.a + pwA.rgb;\n #endif\n }\n#endif
#if defined( OPAQUE ) && defined( USE_FOG ) && ( defined( STANDARD ) || defined( LAMBERT ) || defined( PHONG ) )
 { const vec3 pwLw = vec3( .2126, .7152, .0722 ); float pwTot = max( dot( gl_FragColor.rgb, pwLw ), 1e-6 ); gl_FragColor.a = pwPackLight( dot( reflectedLight.indirectDiffuse + reflectedLight.indirectSpecular, pwLw ) * pwFogT / pwTot, dot( pwSunLit, pwLw ) * pwFogT / pwTot ); }
#endif`;
  // --- texture LOD bias for upsampled rendering
  const MB = '#ifndef PW_MIPBIAS\n#define PW_MIPBIAS\nuniform float uMipBias;\n#endif\n';
  for (const k of ['map', 'normalmap', 'roughnessmap', 'aomap']) C[k + '_pars_fragment'] = MB + C[k + '_pars_fragment'];
  C.map_fragment = C.map_fragment.replace('texture2D( map, vMapUv )', 'texture2D( map, vMapUv, uMipBias )'); C.normal_fragment_maps = C.normal_fragment_maps.replaceAll('texture2D( normalMap, vNormalMapUv )', 'texture2D( normalMap, vNormalMapUv, uMipBias )'); C.roughnessmap_fragment = C.roughnessmap_fragment.replace('texture2D( roughnessMap, vRoughnessMapUv )', 'texture2D( roughnessMap, vRoughnessMapUv, uMipBias )');
  C.shadowmap_pars_fragment = `#ifndef PW_SHADOW_TAPS\n#define PW_SHADOW_TAPS 6\n#endif\n` + C.shadowmap_pars_fragment + '\nuniform sampler2D uMaskA;\n' + CSM_PARS;

  // --- direct light: one sun via the cascade atlas + optional translucency
  let L = C.lights_fragment_begin; const a = L.indexOf('#if ( NUM_DIR_LIGHTS > 0 ) && defined( RE_Direct )'), b = L.indexOf('#if ( NUM_RECT_AREA_LIGHTS > 0 )');
  if (a < 0 || b < 0) throw new Error('three chunk layout changed');
  const sun = /* glsl */`
vec3 pwWorldPos = cameraPosition + ( vec4( - vViewPosition, 0.0 ) * viewMatrix ).xyz;
vec3 pwWorldN = normalize( ( vec4( geometryNormal, 0.0 ) * viewMatrix ).xyz );
float pwSunVis = 1.0; vec3 pwSunLit = vec3( 0.0 );
#if ( NUM_DIR_LIGHTS > 0 ) && defined( RE_Direct )
  pwSunVis = pwCloudShadow( pwWorldPos );
  if ( receiveShadow ) pwSunVis *= pwSunShadow( pwWorldPos, pwWorldN, vViewPosition.z );
  #ifdef PW_SELF_SHADOW
  pwSunVis *= pwSelfShadow;
  #endif
  directLight.direction = normalize( ( viewMatrix * vec4( uSunDir, 0.0 ) ).xyz ); directLight.color = uSunColor * pwSunVis; directLight.visible = true;
  pwSunLit = - reflectedLight.directDiffuse - reflectedLight.directSpecular;
  RE_Direct( directLight, geometryPosition, geometryNormal, geometryViewDir, geometryClearcoatNormal, material, reflectedLight );
  #ifdef PW_TRANSLUCENT
  { // light passing through leaves / thin skin: wrap diffuse from the back + forward scatter lobe
    float pwBack = saturate( - dot( geometryNormal, directLight.direction ) * .75 + .25 ); float pwFwd = pow( saturate( dot( - geometryViewDir, directLight.direction ) ), 5.0 );
    reflectedLight.directDiffuse += directLight.color * pwTransColor * ( pwBack * .42 + pwFwd * .58 );
  }
  #endif
  #ifdef PW_SKIN
  { // skin hook: declare vec3 pwSkinTint (scatter colour, about vec3(.60,.20,.10)) and float pwThin (0 = solid, 1 = ear, nostril, web of the hand) in fMap or fAO
    float pwNL = dot( geometryNormal, directLight.direction ); float pwWrap = saturate( ( pwNL + .45 ) / 1.45 ) - saturate( pwNL );
    reflectedLight.directDiffuse += directLight.color * material.diffuseContribution * pwSkinTint * ( pwWrap * .34 + pwThin * ( saturate( - pwNL ) * .45 + .6 * pow( saturate( dot( - geometryViewDir, directLight.direction ) ), 4.0 ) ) );
  }
  #endif
  pwSunLit += reflectedLight.directDiffuse + reflectedLight.directSpecular;
#endif
`;
  L = L.slice(0, a) + sun + L.slice(b);
  // --- ambient from the sky texture, replaces three's environment map path
  L = L.replace('vec3 irradiance = getAmbientLightIrradiance( ambientLightColor );', /* glsl */`
  float pwAO = 1.0; float pwF = texture( uMaskA, pwWorldPos.xz / uWorldSize + .5 ).r;
  #if !defined( PW_NO_CANOPY )
    pwAO = mix( 1.0, .32, pwF * pwF );
  #endif
  #ifdef PW_SKY_VIS
    pwAO *= pwSkyVis;
  #endif
  // directions that do not see sky see leaves (in forest) and receive their filtered light instead
  float pwEnc = ( 1.0 - clamp( pwAO, 0., 1. ) ) * smoothstep( .04, .5, pwF ); vec3 pwGreen = vec3( 0.0 );
  if ( pwEnc > .01 ) { 
  #if PW_SHADOW_TAPS < 4
  float pwOp = .16 + .42 * pwSunVis; // foliage: its own light says enough, no extra shadow reads
  #else
  float pwOp = pwSunOpen( pwWorldPos );
  #endif
   pwGreen = pwCanopyLight() * pwEnc * ( vec3( .50 ) + vec3( 2.5, 2.1, 1.35 ) * pwOp * pwOp ); }
  #ifdef PW_CAVE
    pwGreen *= pwSkyVis;
  #endif
  vec3 irradiance = getAmbientLightIrradiance( ambientLightColor );
  { vec3 pwUp = pwSky( normalize( pwWorldN + vec3( 0., .35, 0. ) ), 5.0 ); float pwUl = dot( pwUp, vec3( .2126, .7152, .0722 ) ); pwUp = mix( vec3( pwUl ), pwUp, .35 + .65 * smoothstep( .004, .07, pwUl ) ); irradiance += ( pwUp * pwAO + pwGreen * ( .92 + .55 * pwWorldN.y ) + pwNightFloor( pwWorldN.y, pwAO ) ) * PI; }`);
  const r0 = L.indexOf('vec3 radiance = getIndirectLightRadiance('), r1 = L.indexOf('#ifdef USE_RETROREFLECTION', r0);
  if (r0 < 0 || r1 < 0) throw new Error('three chunk layout changed (radiance)');
  L = L.slice(0, r0) + /* glsl */`
  vec3 pwR = normalize( ( vec4( reflect( - geometryViewDir, radianceNormal ), 0.0 ) * viewMatrix ).xyz );
  vec3 pwRs = pwSky( pwR, material.roughness * 6.0 ); { float pwRf = smoothstep( .1, .6, pwF ); pwRs = mix( pwRs, vec3( dot( pwRs, vec3( .2126, .7152, .0722 ) ) ) * vec3( .74, .84, .66 ), pwRf * .85 ); } // under trees a wet surface mirrors leaves with sky in the gaps
  vec3 radiance = pwRs * pwAO * mix( 1.0, pwAO * smoothstep( .05, .85, pwR.y ), smoothstep( .04, .5, pwF ) ) * smoothstep( -.35, .15, pwR.y + pwWorldN.y * .3 ) + pwGreen * ( .7 + .5 * pwR.y );
  #ifdef PW_TRANSLUCENT
  radiance *= .55; // neighbouring leaves hide most of the sky a leaf would mirror
  #endif\n` + L.slice(r1);
  // the clearcoat path must not call three's envmap function either
  L = L.replace(/clearcoatRadiance \+= getIndirectLightRadiance\([\s\S]*?\);/, `clearcoatRadiance += pwSky( normalize( ( vec4( reflect( - geometryViewDir, geometryClearcoatNormal ), 0.0 ) * viewMatrix ).xyz ), material.clearcoatRoughness * 6.0 ) * pwAO;`)
    .replace(/radiance = mix\( radiance, getIndirectLightRadiance\([\s\S]*?\) \);/, '');
  C.lights_fragment_begin = L;
  // --- global wetness
  C.lights_physical_fragment = C.lights_physical_fragment + /* glsl */`
  #ifndef PW_NO_WET
  { float pwUpf = smoothstep( -.2, .8, ( vec4( normal, 0.0 ) * viewMatrix ).y ); float pwW = uWet * ( .45 + .55 * pwUpf );
    #ifdef PW_WETNESS
    pwW = max( pwW, pwWetness );
    #endif
    material.diffuseColor *= mix( 1.0, .58, pwW ); material.diffuseContribution *= mix( 1.0, .58, pwW ); material.roughness = mix( material.roughness, max( .12, material.roughness * .38 ), pwW ); }
  #endif\n`;
}
install();

/** Attach shared uniforms to a compiled shader object. Call this first in any custom onBeforeCompile. */
export function attach(shader) { for (const k in U) shader.uniforms[k] = U[k]; return shader; }
THREE.Material.prototype.onBeforeCompile = function (s) { if (this.isShaderMaterial || this.isRawShaderMaterial) return; attach(s); };

/**
 * Patch a built-in material. Each entry replaces/extends a chunk:
 *   patch(mat, { key:'leaf', defines:{PW_TRANSLUCENT:''}, uniforms:{uFoo:{value:1}},
 *     vPars:'glsl', vBegin:'glsl run after begin_vertex (edit `transformed`)', vNormal:'after beginnormal_vertex (edit objectNormal)', vEnd:'end of main',
 *     fPars:'glsl', fMap:'after map_fragment (edit diffuseColor)', fRough:'after roughnessmap_fragment (edit roughnessFactor)', fNormal:'after normal_fragment_maps (edit normal, view space)', fAlpha:'before alphatest_fragment',
 *     fEmissive:'after emissivemap_fragment (edit totalEmissiveRadiance)', fAO:'before lights_physical_fragment', fEnd:'before opaque_fragment (edit outgoingLight)', replace:[[from,to,'v'|'f'],...] })
 * For PW_TRANSLUCENT declare `vec3 pwTransColor` in fMap/fAO. `key` must be unique per distinct source.
 */
export function patch(mat, o) {
  if (o.defines) mat.defines = Object.assign(mat.defines || {}, o.defines);
  mat.onBeforeCompile = (s) => {
    attach(s); if (o.uniforms) Object.assign(s.uniforms, o.uniforms);
    const aft = (src, chunk, code) => { const t = `#include <${chunk}>`; if (!src.includes(t)) throw new Error(`patch ${o.key}: no ${chunk}`); return src.replace(t, t + '\n' + code + '\n'); }, bef = (src, chunk, code) => { const t = `#include <${chunk}>`; if (!src.includes(t)) throw new Error(`patch ${o.key}: no ${chunk}`); return src.replace(t, code + '\n' + t); };
    let v = s.vertexShader, f = s.fragmentShader;
    if (o.vPars !== undefined || o.vBegin || o.vNormal) v = aft(v, 'common', '#include <pw_common>\n' + (o.vPars || ''));
    if (o.vNormal) v = aft(v, 'beginnormal_vertex', o.vNormal); if (o.vBegin) v = aft(v, 'begin_vertex', o.vBegin); if (o.vEnd) v = v.replace(/}\s*$/, o.vEnd + '\n}');
    if (o.fPars) f = bef(f, 'clipping_planes_pars_fragment', o.fPars);   // after shadow/fog pars so pw* functions are visible
    if (o.fMap) f = aft(f, 'map_fragment', o.fMap); if (o.fAlpha) f = bef(f, 'alphatest_fragment', o.fAlpha); if (o.fRough) f = aft(f, 'roughnessmap_fragment', o.fRough); if (o.fNormal) f = aft(f, 'normal_fragment_maps', o.fNormal);
    if (o.fEmissive) f = aft(f, 'emissivemap_fragment', o.fEmissive); if (o.fAO) f = bef(f, 'lights_physical_fragment', o.fAO); if (o.fEnd) f = bef(f, 'opaque_fragment', o.fEnd);
    for (const [x, y, w] of o.replace || []) { if (w === 'v') { if (!v.includes(x)) throw new Error(`patch ${o.key}: missing ${x}`); v = v.replace(x, y); } else { if (!f.includes(x)) throw new Error(`patch ${o.key}: missing ${x}`); f = f.replace(x, y); } }
    s.vertexShader = v; s.fragmentShader = f; mat.userData.shader = s;
  };
  mat.customProgramCacheKey = () => 'pw:' + o.key; return mat;
}
/** ShaderMaterial with the shared uniforms attached; include <pw_common> yourself (fragment and/or vertex). */
export function shaderMaterial(p) { const m = new THREE.ShaderMaterial(p); for (const k in U) if (!(k in m.uniforms)) m.uniforms[k] = U[k]; return m; }
