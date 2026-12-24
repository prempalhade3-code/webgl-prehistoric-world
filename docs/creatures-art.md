# creature kit: authoring a species

An animal is one Python file, `tools/blender/creatures/species/<id>.py`. You describe skeleton, anatomical volumes, clay strokes, skin regions and paint. The kit sculpts it as a signed distance field (SDF), makes a low mesh, UVs, skin weights, baked maps, LODs, GLB and json. Copy `species/tyrant.py` (biped) and replace the content function by function.

| file | what |
|---|---|
| `kit.py` | authoring API: `Skel`, `Sculpt`, `profile_loft`, `curve`, `spline`, `cone`, `eyeball`, `eyelid`, skinning, UV labels, GLB writer |
| `core.py` | numba kernels: primitives, sparse grid, surface nets, clay renderer |
| `bake.py` / `partmaps.py` | texel baking of skin / texture slots for eyes, teeth, claws, tongue |
| `bl_mesh.py` | the only Blender step: decimate, unwrap + pack, LODs |
| `build.py` | stage driver |
| `dev/creature.html?id=<id>` | viewer with the game's sun, shadows and sky, no world |

## commands (project root; py=`.cache/venv/bin/python`, b=`tools/blender/creatures`)
```
$PY $B/build.py ID clay --view head|body|foot --vox .024   # sculpt preview, 15-25 s, no GPU or Blender lock: iterate HERE
$PY $B/build.py ID blockout                                # contract-correct crude GLB + json for the animation side, 30 s
$PY $B/build.py ID mesh                                    # hi mesh at VOX, ~25 s
$PY tools/blend.py $B/bl_mesh.py --timeout 280 -- ID retopo   # ~35 s
$PY $B/build.py ID seam                                    # projection, weights, UV labels, ~10 s
$PY tools/blend.py $B/bl_mesh.py --timeout 280 -- ID uv       # ~50 s
$PY $B/build.py ID bake --part 0                           # texture region 0 (body), ~55 s;  --part 1 = head, ~40 s
$PY $B/build.py ID export --part 9                         # writes maps + lod input
$PY tools/blend.py $B/bl_mesh.py -- ID lod                    # 3 s
$PY $B/build.py ID export                                  # final GLB, webp, json
```
Times are tyrant, unqueued. What to rerun: sculpt change = everything from `mesh`; weights = `seam`, then `export` (UVs stay valid only while labels do not change, so rerun `uv` if faces or labels changed); paint or scales = `bake`, `export`; teeth, claws, eyes = `export`. Intermediates are in `.cache/creatures/ID_*`.

## space and units
Metres, y up, +Z forward, **+X is the animal's left**. Feet on y=0, root at the origin under the hips. `mirror=True` adds the right side; tags ending `_L` become `_R`. Head work is done in head space: `s.push(rotx(PITCH), HEAD)` ... `s.pop()`, z running forward from the occiput.

## step by step
1. **Skeleton** `skeleton()`: contract bone names only. Take joint positions from a real skeletal, not from the outline: the hip sits well inside the body. Call `s.mirror()` last. Run `blockout` now, so the animation side can start.
2. **Trunk, tail, neck**: `profile_loft` rows are `(y, z, half_width, up, down, n_top, n_bottom, widest_height)`. Get the side silhouette right first, then the front view.
3. **Muscles** `s.muscle(points, [(t, radius)...], flat, thin_direction, k=...)`: origin to insertion, following anatomy. `k` is the blend radius: .03-.06 keeps an edge, .10-.20 melts. Bony landmarks: `s.bump`, `s.ell` with small `k`.
4. **Layers**: parts that must not fuse (toes, jaws, arm against chest) go in their own `layer=`, then `s.merge(layer, k=small)`.
5. **Strokes** `s.stroke(points, radius, height, kind)`: folds (negative, kind 1), ribs and ridges (positive, kind 0). Curves snap on to the skin sculpted so far, so approximate points are fine; a printed `snap moved` warning means the guess was far off. Strokes must come after the volumes they sit on.
6. **Head**: define the lines first as `curve`s (`LIP`, `DOR`, `WID`, `CHIN`) and use the same curves for the loft, teeth, masks and lip scales, so everything stays registered. Sculpt the jaw open by `OPEN` degrees in its own frame; export closes it, and rotating `jaw` by `OPEN` reproduces the sculpt exactly.
   Close a snout or chin with `s.loft(..., cap=(0, L))`: a rounded end of length `L` past the last station. Let the profile level out just before it. Tapering a loft to zero radius instead gives nubs and rings.
7. **Tags and weights**: every volume has a `tag`; `SKIN = {tag: (bones, {bone: blend half width}, sigma)}`. For limb roots use `(half_width, offset_along_bone)`. Skin that belongs to two bones (cheek, breath, throat) goes in `skin_extra`.
8. **Resolution**: `s.warp(centre, r0, r1, scale)` gives head, feet and hands more grid and polygons. `VOX` .018 for 12 m; scale it with body length. Keep the grid under ~9000 blocks.
9. **UV**: `CUTS` (z values that split the trunk), `head_label`, `SOLE`, `DENSITY`, `ATLAS` (`rects[0]` body, optional `rects[1]` head, `slots` for parts). For one 2048 map use a single rect and a slot strip at the bottom.
10. **Skin**: `scale_field` returns seed radius, aspect, relief. Keep the radius above 3 texels (`bake` prints texel size). `feature_seeds` = placed rows (osteoderms), `feature_random` = scattered large scales, `wrinkles` = crease frames at joints.
11. **Paint** `paint(T)`: linear albedo, mostly .04-.2. `T` has P, N, detail (groove, id, keel), ao, curvature, masks. Return albedo, roughness, thin (0..1 translucency).
12. **Parts** `parts(sk, slot, lod)`: placed in the CLOSED rest pose. First joint of eye vertices must be the eye bone (the engine finds eyes that way).

## maps
`albedo` sRGB file, `normal` glTF green-up in three's derivative tangent frame (no tangents exported), `orm` = AO, roughness, **thin skin**, at half size. b is not metalness: `metallicFactor` is 0.
json extras: `jawOpenMax` (deg), `lid` (axes and closing angle), `eyeDir_L`, `axes`, `order`.

## pitfalls
- A volume without the right tag gets the wrong bone. Check `cv.mode('weights:<bone>')` in the viewer.
- Sealed pockets inside the mouth are removed automatically; tunnels are not. `seam` prints `handles:` with label and size. Small ones are sliced, large ones mean two volumes nearly touch: fix the sculpt.
- `CLOSE` (degrees) shuts the rest pose further than the sculpt when a closed mouth still shows a gap.
- `uv` prints `bad` islands. A piece still bad in the last round is planar-projected; fine when tiny, otherwise add a cut.
- `wrinkles` amplitude is depth in metres; above .012 it reads as plastic.
- Sausage look = muscles with equal radius and low `k`. Vary the radius, overlap bellies, let ends sink into the neighbour.
- One bump in clay is worth ten in the normal map: anything over ~3 cm belongs in the sculpt.
- Editing `kit.py` or `core.py` recompiles numba (+10-20 s once).

- Sculpt order matters: `stroke` snaps to what exists at that moment, `bump` and `stroke` edit one layer only, so work on a jaw in its layer before `merge`.
- Masks painted in head space (`mouth`, `gape`) also match skin outside the head. Bound them in x, y and z and by normal direction, or the throat turns pink.
- An open edge between two atlas regions is a seam: `cut -> bake both parts` after any label change, never only one.
- The grid cache key covers the sculpt program only. Changing `paint`, `parts` or `INFO` needs no `mesh`; changing `VOX` or any volume does, and then every later stage.

## the fast route: `species/base.py`
`duckbill`, `raptor`, `threehorn` and `longneck` are one `Beast(...)` call each (40-90 lines); `tyrant.py` is the hand-written original. For a new species copy the closest one:
1. Real metres: `spine, neck, tail` joints (y, z), `hind, fore` joints (hip/knee/ankle/ball/tip), `trunk` + `neckloft` stations, `hr`/`fr` limb radii, toes as (angle, length, radius) or `fingers`. `spine[-1]` must equal `neck[0]`. Start from the stand-in numbers in `src/creatures/species.js`.
2. `SCALE = length / 12`. Sculpting happens at tyrant size and is scaled back on export, so blend radii, scale sizes and bake settings carry over between a 3 m and a 24 m animal. `scale`, `head_scale`, `feat_r`, `VOX` are in these work units.
3. Head curves `lip, dor, wid, chin` in head units (z -.2 nape to 1.45 snout tip). Let them level out at z 1.34, where the rounded cap starts. `WALL` < 1 for narrow snouts, `corner` = z of the mouth corner (large for cheeked plant eaters), `lips=False` for beaks.
4. Hooks for what makes the animal distinct: `extra` (body), `head_extra`, `jaw_extra`, `more_parts` (feathers, spikes), `label_extra` (own UV islands), `keratin` (mask for beak, horn), `pattern`, `paint_extra`, `scale_extra`, `wrinkle_extra`. `limb_k` 2.6 gives pillar legs.
5. `tools/blender/creatures/run.sh ID all` runs every stage. It works from a snapshot in `.cache/creatures/snap/ID`, so you can keep editing; `run.sh ID snap bake export` refreshes paint only. Run ONE build at a time: two at once triple every stage.

## checks before you call it done
Clay body + head, then viewer: `cv.view('side'|'q'|'low'|'head'|'headq'|'roar'|'foot'|'skin'|'back')`, `cv.pose({jaw:[26,0,0], neck2:[0,20,0]})` (degrees, model axes), `cv.lod(1)`, `cv.mode('clay')`. Batch them in one `tools/shot.py` call. Budgets: lod0 20-35k tris (tyrant 40k), lod1 8k, lod2 2k.

## wings, fins and limbless animals
All of this lives in `species/base.py` parameters; `skywing.py` and `fish.py` are the worked examples.
- **Flyer**: `arm=('wing1','wing2','wing3','wing4')`, `wing=[5 joints in work units]` (the last is the tip), `fore=` the muscle path from shoulder to fingers. `build.py` writes `wingTip_L` to the json and `src/creatures/index.js` passes it to the rig; without it the outermost bone is never posed in flight.
- **Membrane** (`skywing.web`): drawn in the engine's *glide* pose, weighted there, then solved back through the skin weights to the folded rest pose. `glide()` copies the dihedral and sweep numbers of `poseWings` in `creature.js`; if those change, change them here and re-export. `b.err` is the glide error in metres (mean .005).
- **Fish**: `limbs=False`, dummy `hind`/`fore`, and `OFF` lifts the sculpt clear of the ground rules (mud, soles) and is removed at export, so the origin stays at the body centre.
- **Slender heads**: `soft` shrinks jaw muscles, `carve=(upper, lower)` stops the mouth cavity before a thin beak tip, `gular`/`gular_k` route the throat muscle down an upright neck.
- **Texture slots** `web` and `fin` (partmaps.py) draw rayed, veined, light-transmitting skin; `main=` shrinks the body atlas to make room for a large one.
- **Bright colour**: albedo of .35 to .55 with one large, high-contrast pattern survives distance and haze; the first five animals sit near .1 and read as brown.
