# architecture

shared contract between the systems: conventions, rendering rules, apis, events and budgets.

## stack
Native ES modules, no build step, three.js r188 WebGL2 (`import * as THREE from 'three'`), custom frame graph, reversed-Z. x=east, y=up, z=south, metres, seconds.
`index.html?only=terrain,sky&cam=x,y,z,yaw,pitch&t=15.5&weather=clear&q=high` isolates systems. `cam` y is above ground/water; yaw 0=north(-z) 90=east.
`window.game` = ctx. `game.debug.cam(...)`, `.look(x,y,z, tx,ty,tz)`, `.bench(sec)`, `.advance(sec)`, `.info()`.
Test: `.cache/venv/bin/python tools/shot.py "index.html?only=terrain,sky&cam=..." --out shots/me/a.png --do "game.debug.cam(...)" --out shots/me/b.png --eval "return await game.debug.bench(2)"`. Then LOOK at the image with Read. Text-only verification is not acceptable for visual work.
Interesting places: spawn (-468,124) between river and lake; central lake (-196,764) level 25; volcano (2350,-1350); tepui mesas (3050,750),(2350,1150); plains (1516,2820),(932,652),(2116,2572); deep rainforest (-1200,1300),(-900,1900); mountain valley lake (-3036,-2468); coast (-700,3050); 470 m waterfall (-268,-3563); mesa falls (3084,1253),(3110,1500). `assets/world/world.json` has rivers, lakes, waterfalls, cliffs, plains. `shots/world_map.png` is the map (4 m/px).

## system shape
`src/<name>/index.js` default-exports a class: `constructor(ctx)`, `async init(ctx)`, `update(ctx, dt)`, optional `ready(ctx)` (all systems exist), `lateUpdate(ctx, dt)`. Order: terrain sky landmarks vegetation water creatures ecosystem player survival ui audio. Missing systems must not break you: always `ctx.audio?.play?.(…)`. Use `ctx.events.on/emit`. No per-frame allocations in hot paths.

## rendering rules
- Never add lights (use `ctx.claimLight()` for up to 4 point lights), never set `scene.environment`, `renderer.*` state, or tone mapping. Outputs are linear HDR. Sun radiance about (6.2,5.4,4.3) at noon, sky about 0.3..0.9. Albedos must be physically plausible in LINEAR: foliage .03-.12, soil .05-.15, rock .12-.3, sand .3-.4, snow .8. Dark, desaturated and detailed beats bright and flat.
- Built-in lit materials automatically get cascaded sun shadow, cloud shadow, sky ambient + canopy AO, wetness and aerial perspective. Customise with `ctx.patch(material,{key,...})`, see `src/core/globals.js` (read it). Fully custom: `ctx.shaderMaterial({...})` + `#include <pw_common>` and call `pwAtmos(cameraPosition, worldPos)` yourself.
  Defines: `PW_TRANSLUCENT` (declare `vec3 pwTransColor`), `PW_NO_CANOPY` (tall things above the canopy, creatures in the open), `PW_SKY_VIS` (declare float pwSkyVis), `PW_WETNESS` (declare float pwWetness), `PW_NO_WET`, `PW_NO_ATMOS`, `PW_SHADOW_TAPS n`.
- Max 16 fragment texture units; the globals use 5 (shadow atlas, sky, maskA, cloud shadow, dfg LUT). Use array textures/atlases, pack channels.
- Layers: 0 opaque (default); 1 water/refractive (may sample `uSceneColor`: rgb opaque HDR, a = view depth m, at gl_FragCoord.xy/uResolution); 2 transparent fx/particles. Layers 8+c = opaque that casts only into shadow cascade c (0..3); combine e.g. {8,9} instead of 0 for things too small for far cascades.
- Custom vertex deformation needs a matching `customDepthMaterial` (patched MeshDepthMaterial, RGBADepthPacking not required). Alpha-tested foliage: alphaTest with mip-correct coverage; TAA is on, so hashed/dithered alpha and dithered LOD cross-fades resolve well.
- Shader compile stalls: keep material variants few; compile up front in init.
- Wind: GLSL `pwGust(xz)`; vegetation bends for `uPush[uPushN]` spheres (player/creatures fill via `ctx.vegetation.push(x,y,z,r)`, reset each frame).

## budgets (high, 1280x720 window, m2 gpu ms / cpu ms)
terrain 2.5/0.5 · vegetation incl. shadows 8/2 · water 2/0.3 · sky+clouds 1.5/0.2 · creatures (12 near) 2.5/2 · player .5/.4 · post (TAA, AO, volumetrics, bloom, grade) 4.5/.3 · others small. Total ≤ 22 GPU / 9 CPU; draw calls ≤ 700; GPU memory ≤ 900 MB total. Respect every relevant `quality.get(...)` key and the live 'quality' event. Load time for your system ≤ 3 s; long work goes in chunks or a Worker (module workers OK).

## ownership and apis (names are binding)
| system | files | exposes on ctx |
|---|---|---|
| terrain | src/terrain, assets/ground, tools/blender/ground* | `ctx.terrain`: `materialGlsl` (ground albedo function others can blend to), `digHole(x,z,r)` |
| sky | src/sky | `ctx.sky` {hours, day, setTime(h), setWeather(name,sec), weather:{name,cloud,rain,fog,storm,snow}, sunElevation(deg), isNight, temperatureAt(x,z) °C}; `ctx.wind` {x,z,strength,gustAt(x,z)}; writes all sun/sky/fog/wind/wet/cloud uniforms in U. Weathers: clear, fair, overcast, mist, rain, storm, ashfall. Day = 40 real minutes |
| render | src/render, src/core/globals.js | `ctx.pipeline` {fx:{underwater,damage,lowHealth,cold,sense,focus,fade}, exposure, sunShafts, shake(a)} |
| flora | assets/flora, tools/blender/flora* | GLB + manifest (below) |
| vegetation | src/vegetation | `ctx.vegetation` {treesNear(x,z,r)->[{x,y,z,r,h,kind}] (deterministic, works anywhere), canopyAt(x,z) 0..1, coverAt(x,z) 0..1 concealment for a crouched human, harvestNear(x,z,r)->[{id,kind,pos,label}], harvest(id)->{items:[[itemId,n]]}|null, push(x,y,z,r)}; registers trunk colliders near the player |
| landmarks | src/landmarks, assets/rocks, tools/blender/rocks* | `ctx.landmarks` {sites:[{id,type,name,x,y,z,r}], harvestNear, harvest, insideAt(pos)->siteId|null, shelterAt(pos) 0..1} types: cave, arch, spire, boneyard, hotspring, geyser, obsidian, painted_cave, nest, standing_stones(natural) |
| water | src/water | `ctx.water` {surfaceAt(x,z)->y incl. waves or -Infinity, splash(x,y,z,strength), ripple(x,z,radius,strength), underwater:boolean (camera)} |
| creature-art | tools/blender/creatures, assets/creatures | GLB + json per species (below) |
| creatures | src/creatures | `ctx.creatures` {species, list, spawn(id,{x,z,yaw,scale,seed}), despawn(c), nearest(x,z,r,filter)}; Creature below |
| ecosystem | src/ecosystem | `ctx.ecosystem` {damage(c,amount,{source,kind,point,dir}), noise(x,z,loudness,source), scent(x,z,kind,strength), carcasses, danger 0..1 (threat near player), threats[], stats} |
| player | src/player, assets/human, tools/blender/human*, src/world/physics.js | `ctx.player` below |
| survival | src/survival, assets/items, tools/blender/items* | `ctx.survival` below |
| ui | src/ui, index.html | `ctx.ui` {state:'menu'|'playing'|'paused'|'dead', toast(text,kind), openPanel(name), closePanel()} |
| audio | src/audio, assets/audio, tools/audio* | `ctx.audio` {play(name,{pos,gain,rate,ref,loop})->handle|null, vocal(creature,type), setMaster(v)}; listens to events |

### flora manifest `assets/flora/flora.json`
`{ "species":[{ "id":"kapok","class":"giant|tree|understory|shrub|fern|ground|liana|log|aquatic","glb":"kapok.glb","variants":2,"height":[38,55],"trunkR":1.6,"habitat":{"forest":[.5,1],"moisture":[.5,1],"height":[2,500],"slope":[0,.6],"grass":[0,.5],"swamp":[0,1]},"density":.9,"spacing":14,"harvest":"branch|fiber|berry|medicinal|log|null" }] }`
Each GLB: nodes `v0_lod0,v0_lod1,v0_lod2,v0_imp` (v1_…); origin at ground, y up, 1 unit = 1 m at nominal height. Two materials per LOD at most: `bark` (tileable maps) and `leaf` (atlas, alpha). Attributes: position, normal, uv, color (r = wind flex 0 root..1 tip, g = per-branch phase, b = baked AO/inner-canopy darkening, a = 1 leaf / 0 wood). Tri budgets lod0/1/2: giant 18k/6k/1.2k, tree 9k/3k/700, understory 4k/1.2k/250, shrub/fern 1.2k/400/60, ground 200/60. `imp`: octahedral or 8-view atlas quad set in `<id>_imp_albedo.webp` + `_imp_normal.webp` (grid stated in manifest). Textures are shared atlases in assets/flora (albedo+alpha, normal, ORM/translucency), webp ≤ 2048.

### creature assets `assets/creatures/<id>.glb` + `<id>.json`
One skinned mesh `body` (+ `body_lod1`, `body_lod2`) sharing one skeleton, material maps `<id>_albedo/normal/orm.webp` (orm: r AO, g roughness, b = height/cavity or thin-skin translucency) baked from a high-poly sculpt; eyes, teeth, tongue, claws included in the mesh. Rest pose = natural standing pose, facing +Z, feet on y=0, real scale. Max 4 weights. lod0 20-35k tris (tyrant ≤ 40k), lod1 8k, lod2 2k.
Bones (exact names, any count for N): `root, pelvis, spine1..N, neck1..N, head, jaw, tongue1..2, eye_L/R, lid_L/R (upper), tail1..N, thigh_L/R, shin_L/R, foot_L/R (metatarsus), toe_L/R, upperarm_L/R, forearm_L/R, hand_L/R, finger_L/R; breath (chest expander), throat; pterosaur: wing1..4_L/R (1=humerus,2=forearm,3-4=wing finger)`. Quadruped forelegs use upperarm/forearm/hand. Bone Y axis points to the child.
json: `{id,length,hipHeight,shoulderHeight,mass,biped,legs:[{name:"hind_L",bones:["thigh_L","shin_L","foot_L","toe_L"],ankleRest:[x,y,z]}…],walkSpeed,trotSpeed,runSpeed,turnRate,hit:[{bone,r,part:"head|body|leg|tail"}],eyeHeight,mouth:[x,y,z],bodyRadius}`
Species (id: field name, role): `tyrant` 12.5 m apex theropod, hip 3.6 · `raptor` 3.4 m feathered pack hunter, hip 1.05 · `longneck` 24 m sauropod, hip 4.8 · `threehorn` 7.5 m horned grazer, hip 2.3 · `duckbill` 9 m crested herd browser, hip 2.7 · `plateback` 7.5 m plated browser, hip 2.6 · `clubtail` 6.5 m armoured, hip 1.5 · `skywing` pterosaur, 8 m span · `runner` 2.2 m fast small biped prey, hip .8 · `riverjaw` 8 m crocodilian ambusher · `fish` 0.7 m lobe-fin shoaler. Tiny ambient life (dragonflies, butterflies, fireflies, frogs, small birds-like flyers) is procedural in src/ecosystem.

### creature object
`{id, uid, spec, pos:Vector3(feet), yaw, speed, scale, root:Object3D, alive, headPos(out), mouthPos(out), lod, setMove(heading, speed), stop(), lookAt(Vector3|null), act(name,opts)->Promise, busy, setPose('stand'|'alert'|'graze'|'drink'|'rest'|'sleep'|'crouch'), brain:any}` acts: roar call bite tailswipe stomp charge eat drink sniff threat flinch shake die takeoff land lunge. Locomotion is procedural: planted feet via IK on `physics.groundAt`, weight shift, spine/tail/neck dynamics with springs, breathing, blinking. Emits events `creature:step(c,footPos,strength,surface)`, `creature:vocal(c,type)`, `creature:hit(c,headPos,act)` at the contact frame of attacks, `creature:death(c)`.

### player
`{pos (feet), vel, yaw, pitch, eye:Vector3, height, radius, state:{grounded,moving,sprinting,crouching,swimming,diving,climbing,aiming,dead,resting}, noise 0..1, visibility 0..1, wet 0..1, damage(amount,{source,kind,dir}), kill(reason), teleport(x,z), respawn(), setControl(bool), attach(object3d,'handR'|'handL'|'back')->detachFn, act(name,{onHit,onEnd})->bool, firstPerson:boolean, model}` acts: gather swing thrust throw draw release drink eat craft place butcher ignite hurt point paint. Third person over the shoulder by default, V toggles first person. Speeds: walk 1.9 (default jog 3.4), sprint 6.2, crouch 1.3, swim 1.6. Emits `player:step(pos,surface,strength)`, `player:land(speed)`, `player:hurt(amount,info)`, `player:death(reason)`, `player:splash`.

### survival
`{stats:{health,stamina,hunger,thirst,warmth,energy,wet,bleeding,poison} (0..100, 100 good except wet/bleeding/poison), inventory:[{id,n,dur?}], items (db), recipes, canCraft(id), craft(id), equipped, equip(slot|id), hotbar[6], prompt:{key,text,progress}|null, knowledge:{species:{},places:{},plants:{},skills:{}}, objectives:[], fires[], structures[], placing:null|{…}, save(), load(), hasSave(), newGame()}` emits `item:add(id,n)`, `item:use`, `craft:done(id)`, `fire:lit(pos)`, `fire:out`, `discover(kind,id,name)`, `skill:up`, `objective:done`, `structure:built`, `sleep:start/end`.

### other events
`weather:change(name)`, `lightning(pos,dist)`, `thunder`, `day:phase('dawn'|'day'|'dusk'|'night')`, `eruption(strength)`, `quake(strength,sec)`, `splash(pos,strength)`, `tree:shake(x,z,strength)`, `game:start`, `game:pause(bool)`, `ui:open(name)`, `quality`, `resize(w,h)`.

## quality bar
