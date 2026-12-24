# creature runtime (src/creatures)
Signatures below are **frozen**; `docs/architecture.md` has the contract, this adds the detail.

**Heading**: `yaw`/`heading` are three.js `rotation.y`: forward = `(sin h, 0, cos h)`, towards a point = `atan2(dx, dz)`.

## `ctx.creatures`
| call | notes |
|---|---|
| `species[id]` | spec (json merged over `species.js`) |
| `list` | live array, carcasses included; do not mutate |
| `spawn(id, {x, z, y?, yaw?, scale?, seed?, alt?, dead?, sex?, young?})` | returns Creature, or null (unknown id / bone atlas full). `alt > 3` starts a flyer airborne; `dead: true` starts as a settled carcass |
| `despawn(c)` | sets `c.gone` |
| `nearest(x, z, r, filter?)` | |
| `raycast(origin, unitDir, max, pad = 0)` | null or `{creature, part, bone, point, t}` |

## creature
Fields: `id uid spec pos yaw speed vel scale height root alive lod depth swimming flying altitude busy acting poseName brain`.
- `setMove(heading, speed, alt?)`, `stop()`, `setAltitude(m above ground)`, `teleport(x, z)`, `lookAt(Vector3|null)` (kept by reference).
- `setPose('stand'|'alert'|'graze'|'drink'|'crouch'|'rest'|'sleep')`; rest and sleep block walking.
- `act(name, opts) -> Promise<boolean>`: true = finished, false = refused or interrupted. A new act replaces the current one; `flinch` layers on top. Acts: roar call bite tailswipe stomp charge eat drink sniff threat flinch shake lunge toss gulp takeoff land die.
  Options: `target` (Vector3 or object with `pos`), `point`, `side` (1 left, -1 right), `time` (eat, drink, threat, charge), `land {x, z}`, `lunge {jump, speed, up}`, `die {dir, instant}`.
- `headPos(out)`, `mouthPos(out)`, `bonePos(name, out)`, `attach(object3d, bone, worldPoint?) -> detach`.

Events: `creature:step`, `creature:vocal`, `creature:hit(c, pos, act)` at contact (pos = mouth, tail tip or foot), `creature:death`. The animal does not check whether anything was hit; the listener does, except `charge` with a `target`, which hits on contact.

## inside
`creature.js` steering, footfalls, pose solver · `actions.js` keyed layers · `ragdoll.js` collapse · `rig.js` math and rest analysis · `material.js` shader and shared bone atlas · `species.js` tuning and stand-in anatomy · `standin.js` fallback bodies. A new `assets/creatures/<id>.glb` + `.json` replaces its stand-in automatically.
Colliders tagged `creature` (with `ref`) follow animals near the player; ignore that tag in your own obstacle queries.
Viewer: load `index.html?only=terrain,sky,creatures`, then `(await import('/src/creatures/dev.js')).strip({sp, speed, act, pose, turn, view, every, n})` draws a contact sheet and returns foot slide.

## surface, weight, tools (wave 2)
- `COAT` in `species.js`: painted over the sculpted maps in rest space by `material.js` (back, flank, belly, mark, pattern type, scars, moss). `k: 0` or a missing palette keeps the sculptor's colours. No asset was changed.
- Eyes: bright iris, lid shadow, wet cornea with sky and sun glint. Eyeball centre and radius are measured from the mesh. Mouth and tongue are found by redness near the head and made wet.
- Feet: `solveLeg` returns how far the hips must sink; the pose re-solves in the same frame, so a planted foot never gives. `move.stance` caps step length per leg length (long legs stay columnar).
- Footfalls: camera shake by distance and mass, flesh ripple (`bindMatrix[3].y`), dust through `ctx.survival.fx.burst` (dry ground only), splash, plants bent through `ctx.vegetation.push`.
- `skywing.py` `glide()` still assumes the old flight attitude; `poseWings` cancels the new body pitch so exported membranes stay valid.
- Audits, no rendering: `dev.js` `audit({ids, modes, x, z})` (foot slip, hip drop, stride rate), `deaths()` (trunk tilt, settle time). In the real game with the player for scale: `devscene.js` `scene({sp, d, side, cam, act, headCam})`.
