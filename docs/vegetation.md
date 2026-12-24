# vegetation

| file | role |
|---|---|
| `placement.js` | pure, import-free ecology: `Field` (land queries on the raw arrays), `Placement` (cells, tiles, exclusions). Usable in a Worker |
| `flora.js` | species bank: manifest + GLBs, stand-ins for anything missing, merged geometry, texture arrays, per-variant constants |
| `glb.js` | GLB and shared-atlas loaders |
| `dress.js` | adds buttresses, surface roots, vines, epiphytes and low boughs to the tree GLBs at load (`KIT` per species) |
| `standins.js` | procedural plants that use the flora atlases |
| `instancer.js` | slot + index-list textures, culling, LOD, cascade lists, leaf / bark / depth materials, raw multi-draw |
| `impostors.js` | bakes 8 azimuths x 3 elevations per tree variant at load, draws them per tile, sun-facing quads for far shadows |
| `farcanopy.js` | displaced crown-shaded shell from ~900 m to the horizon, coloured from the impostor atlas; 384 m cells without forest are skipped |
| `grass.js` | ground cache (height, density, biome, terrain colour from `ctx.terrain.materialGlsl`), three blade rings (bucketed by density), trample map |
| `leaves.js` | falling leaves and shake bursts |
| `glsl.js` | instance fetch, wind, push and shake code shared by colour and depth passes |

## how it draws
Every streamed plant is one row entry in `uInst` (RGBA32F, 2 texels: xyz scale / yaw variant+seed slope). A tile is one 512-entry row. Each frame the CPU
culls, picks LODs and writes 32-bit entries (slot, fade, fade mode) into `uList`; one `multiDrawElementsInstancedWEBGL` draws all leaves and one all wood.
Cascade lists are built once per frame in the first `onBeforeShadow`. The draws are issued in `onAfterRender` / `onAfterShadow`, right after three has bound
program and VAO, so the meshes themselves have an empty draw range. `uBase` and `uDrawId` are set with raw GL and must not be added to the material uniforms.

Leaves are drawn twice: `leafPre` (depth only, alpha test, all dithers) then `leafMat` with depth EQUAL and no discard. Both must compute the same
`gl_Position` (`invariant`, same `vegPos`): change one, change both.
Leaf coverage: hard-ish threshold near, stochastic threshold from mip ~3 on, resolved by TAA. The impostor bake is 4x4 supersampled with the same rule.

## cost controls
- LOD ranges: `DIST` in `flora.js` (metres for lod0, lod1, impostor), scaled by `veg.distance` and plant size.
- Grass: blades are sorted by rank and each patch is drawn from one of six buckets (`LV`), chosen from its distance and the CPU density twin `grassAt`.
  If the ground-cache shader changes density, change `grassAt` too or grass gets cut off.
- Shadows: grass, ferns, ground plants and shrubs cast in cascade 0 at most. Trees beyond `SHN` (cascades 0-1) or `SHD` (cascade 2), and all trees in cascade 3,
  cast as one sun-facing impostor quad. Lowering `SHN` to 20 saves about 1 ms but visibly brightens the forest at 20-40 m.
- Leaf specular is lowered in the material (`specularF90`, `specularColor`), not by editing `outgoingLight`: the pipeline packs light ratios from `reflectedLight`.

## placement
Layers: `giant` 30 m cells (emergents, fallen giants, light gaps), `tree` 7.2 m, `mid` 3.4 m (understory, shrub, log, liana), `small` 1.5 m (fern, ground, aquatic),
`far` (open-country trees beyond the shell start). Jittered grid, rank thinning, ecological acceptance, then a species pick weighted by habitat x clump noise.
`TUNE` in `flora.js` adjusts manifest habitats, densities and tints without editing the generated manifest.
Adding or removing a species changes which plant grows in a cell. Changing `SALT` or a cell size moves every plant.
Trails and glades use `gnoise`, which mirrors GLSL `pwNoise`; edit `GLSL_PLACEMENT` and the JS twins together. `grassAt` mirrors the ground-cache shader.

Class `thicket` (built in code in `standins.js`: `thicket`, `frondThicket`) is the wall of green under the canopy. It is placed first in each `mid` cell where forest > .4, off trails and clearings; tune the probability in `midCell` and the mix with species `density`. It is built from separate bent stems with leaf plumes, some bare below, so gaps show. All LODs use the big-leaf atlas cells: the bough cells melt into green fog beyond 15 m.
The spawn clearing is 8 m with a winding 2.4 m path (`_spawnGlade`).
`vegClump` in `instancer.js` adds leaf-sized clutter to the tree leaf atlas when its mips would blur boughs into blobs.

Cards seen almost edge-on are cut in `leafPre` (`gAn`, the anisotropy of the uv footprint), because they only add smears.
Trees get an individual girth and lean in the vertex shader (`vegGirth`, `vegLean` in `glsl.js`; `gM2.w` = trunk radius, 0 for other plants). Impostors use the same lean, and `girthOf` in `index.js` mirrors the girth for colliders.
Bark on the lower 7-10 m of trees is projected in world space (x or z side, dithered) so flares and roots are not stretched; a finer octave is added close up.
`tools/flora/weather.py --write` ages the big leaves of the fern atlas (holes, brown edges, veins, uneven gloss) from the pristine copies in `.cache/leaf0`.
About a quarter of the emergents are 1.38 times larger.

## api (`ctx.vegetation`)
`treesNear(x,z,r[,out])`, `canopyAt`, `coverAt`, `harvestNear`, `harvest(id)`, `push(x,y,z,r)` as in the contract. Also `exclude(x,z,r,soft)` (soft = only trees
are kept out), `activate(x,z,r,sec)` (colliders around a point), `shake(x,z,s)` (same as the `tree:shake` event), `serialize()` / `deserialize()` for harvested plants.
`treesNear` returns shared objects: read only.

## debug
`?standins=1` ignores the GLBs. `game.vegetation.stats` has load, cull and stream times.
