# terrain
`src/terrain/index.js` system · `clod.js` LOD selection · `material.js` shading · `farlight.js` long-range sun/sky occlusion · `tools/ground_bake.py` + `ground_lib.py` texture bakes.

## api (`ctx.terrain`)
- `digHole(x, z, r, y?)` cuts a sphere of radius r out of the surface (y defaults to the ground), in the view and in the shadow maps; recorded in `world.holes`. Max 16. Only patches touching a hole use the `discard` variant.
- `materialGlsl` + `materialUniforms`: `vec3 pwGroundAlbedo(vec2 xz, float h, float ny, float wat, float dist)` = average ground colour here (same layer weights, tint and wetness as the terrain). `h` ground height, `ny` normal.y, `wat` metres above water (pass 50. when unknown), `dist` metres from the camera. All lookups use explicit LOD except the two masks, so it is happiest in a vertex shader (one call per clump). In a lit fragment shader include it as is; anywhere else declare `uniform sampler2D uMaskA;` first. Spread `materialUniforms` into the material (2 samplers uMaskB, uGroundMacro + the per-layer uniform arrays: always spread the whole object).
- `setCanopyRange(a, b)` distances over which ground under dense forest becomes a tree-crown texture (default 260..780 m).
- `far.u.uFarSun` (RG32F, uv = xz/8192+.5, mix r→g by `uFarMix`): terrain shadow height. A point is in mountain shadow when y < S.

## geometry
CDLOD quadtree, 16×16-cell patches, cells 0.5 m … 256 m, LOD k reaches 3.2 × 32 cells. Vertices of cells ≥ 2 m sit exactly on height texels (1 fetch); finer ones use Catmull-Rom = `world.heightAt`. LOD distance is planar + camera height above ground, so neighbours agree on cliffs and odd vertices slide onto the coarse edge: no cracks, no skirts. One instanced draw for the view + one per cascade (layers 8..11, instance count forced to 0 outside the shadow pass).

## shading
13 layers in two RGBA8 arrays (sRGB albedo + height; normal.xy + roughness + AO), 145 MB with mips at 1024 (512 px = 36 MB on `low`). `pwGroundWeights` paints them from snow (top) down to grass (bottom) with masks, slope, altitude, water height and `macro.webp` noise. The three strongest are sampled, two-tap stochastic tiling, height blended. Cliffs: triplanar at 1×, 1/7× and 1/43× scale plus gullies. `terrain.detail`: 0 = one tap, two layers; 1 = three layers, two taps; 2 = + parallax and micro shadows (13 m ground, 46 m rock).
Colour calibration lives in `TINT` / `FAR` in material.js: change those before rebaking.

## long-range light
`farN` (2048², mips): normal, curvature, sky visibility, built at load. `sun` (1024²): 8 m shadow heights solved by log₂ doubling sweeps, two passes per frame while the sun moves, cross-faded.

## rebake
`.cache/venv/bin/python tools/ground_bake.py litter cliff …` (3-60 s each, previews in `shots/terrain/g_*.jpg`). Scenes are thousands of modelled leaves, twigs, stones and blades z-buffered on a torus at 2048 px, so they tile exactly.
Views used for review: `shots/terrain/views.sh <tag>`.

## profiling
`await game.terrain.profile([[name, detail, defines, K], …])` returns synced (readPixels) median frame times; `hidden` is the frame without terrain, so cost = full - hidden. Defines: P_GRAD (anisotropic textureGrad), P_NOPOM, P_ONE, P_NOUND, P_FLAT. `shots/terrain/prof.sh` runs a set. Per-pass GPU timer queries overlap on Metal and are not usable for this.

## wet ground (12:30, 23 dec)
Damp ground (moisture mask > .34...56) now takes mud instead of gravel and sand, except at the sea; mud and litter tints darkened in `TINT`/`FAR`.
Stones (`src/landmarks/scatter.js`): no boulders within 26 m of the spawn clearing (-470,126); forest rocks are darker, mossy and sunk by a third; fewer cliff blocks; `dressFall` adds wet ledges beside tall falls and boulders round their pools.
