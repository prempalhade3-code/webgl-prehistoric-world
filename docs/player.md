# player (src/player, src/world/physics.js, assets/human)
API as in `ARCHITECTURE.md`; additions and conventions here.

**Angles**: `player.yaw` / `heading` are compass radians (0 = north/-z, +90° = east). The body's three.js `rotation.y` is `ctl.heading = PI - compass`.
**Sockets** (`attach(obj, 'handR'|'handL'|'back') -> detach`): origin = centre of the grip, **+Y along the shaft to the tip/head**, **+Z the edge / knuckle side**.
**Carry pose** follows `survival.equipped` (id): spear*/digging_stick, bow, sling/bolas, torch, anything else = tool. Override with `player.setCarry(kind|null)`. `player.torchLit = true` raises the left hand.
**Acts** `act(name, {onHit, onEnd, time|speed}) -> bool`: swing thrust throw draw release gather place drink eat craft butcher ignite point paint hurt; aliases chop cut stab pickup harvest dig build use bandage light. `onHit` fires at the contact frame. False = busy, dead, climbing, or a kneeling act while swimming. Kneeling acts stop walking.
**Health**: `damage()` emits `player:hurt` and reacts physically; survival subtracts health. Without survival the player keeps its own `hp`. `breath` 0..1 (42 s), then drowning damage.
Extra events: `player:jump(surface)`, `player:climb(height)`, `player:bump(speed, tag)`. Extra state: `sliding`. `player.auto = (axes, dt) => {}` drives the character in tests; `?p=x,z,headingDeg` places it.

## physics
Existing calls unchanged. New: `sweep(p, v, dt, r, h)`, `sphereCast(o, d, r, max, opts)`, `overlap(x, y, z, r, ignore)`, `ceilingAt(x, z, y)`, `normalOf(hit)`, `launch({pos, vel, radius, gravity, drag, mesh (+Y = flight), spin, stick, penetrate, life, ignore, onHit, onStep, onEnd})`.
`onHit` gets `{point, normal, dir, vel, speed, collider, creature, part, bone, surface, water}`; return false to refuse sticking. Ground providers may return `ceil` (roof height) so caves block heads, jumps and the camera. Rocks (`sph` tagged `rock`) and low `cyl` are walkable on top; override with `walk`.

## rebuilding the body (numpy only, no blender program)
The first version is kept in `assets/human/orig/`; `?human=assets/human/orig/` loads it for comparison.
Scripts are in `tools/blender/` (the folder name is historical), run with `.cache/venv/bin/python`:
1. `human_glb.py extract` recovers `low_*` meshes from the original GLB (copy them to `low0_*` in `.cache/human`).
2. `human_parts.py` holds the sculpt, hairline (`AZ`, `HY`) and beard area (`beardmask`). `preview out.png parts x,y,z,yaw,pitch,size` renders clay on the CPU.
3. `human_groom.py` fits the meshes to the sculpt and splits face triangles; the UV layout is kept.
4. `human_bake.py glb` (weights, hair, beard, brows, lashes), `cards` (strand atlas), `skin cloth` (2048 maps, about 4 minutes on an idle Mac). Redo `skin cloth` after any sculpt change.

## look
Skin uses the shared `PW_SKIN` hook (`?skin=0` = local fallback). Hair is dithered by strand alpha and resolved by TAA. The upper lids blink in the vertex shader (`uBlink`); the eyes lead the head and make small jumps.

## gait
Stance feet are locked to the ground. Swing legs follow thigh and knee angle curves (`SW` in `anim.js`) for walk, jog and sprint, bent to start at toe-off and end on the landing spot. Speeds: walk 1.55, jog 3.3, sprint 6.2 m/s.
`src/player/dev.js` has `side()` and `strip()` for contact sheets.
