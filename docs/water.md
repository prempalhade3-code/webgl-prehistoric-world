# water (src/water, assets/water)
Data: `tools/water_bake.py [fields|maps|caustics]` derives everything from `assets/world` (rerun it after `bake_world.py`; the game warns when it is stale). Files are gzip, decoded with DecompressionStream; CPU copies of GPU-only data are dropped after upload.

| file | role |
|---|---|
| surface.js | `Bodies` (baked fields on CPU: level, shore distance, type), `Sheet` (lakes + ocean: instanced 16x16 patches from a camera-centred quadtree, geomorphed, only where water exists), `Rivers` (spline ribbons 2 m x 9, levels tied into lakes, edges draped into the banks; the index is rebuilt after 10 m or 5 deg of turn from the chunks in the view cone, 3 LODs, ~5k triangles) |
| glsl.js | `WATER_COMMON` waves/surf/fields, `OPTICS` water types + in-water light, `WATER_FRAG` the one surface shader (define RIVER for ribbons) |
| waves.js | two spectral bands (180 m, 23 m tiles) by separable inverse DFT, 3 passes of 128^2; the 36 strongest modes are summed on the CPU for `surfaceAt` |
| ripples.js | 320^2 x 15 cm wave equation + drifting foam around the camera; sleeps 9 s after the last disturbance |
| falls.js | 3 veils per fall in fall-time coordinates, pushed out along the cliff (`_path`), view-culled with a far LOD, mist and rainbow for the 3 nearest |
| spray.js | GPU ballistic splash particles |
| under.js | per-pixel waterline, medium, caustics, shafts, motes |

Rivers use travel-time coordinates (tau = integral ds/v): textures move exactly with the current and never reset, so nothing pulses.
Draw order in layer 1: underwater medium, sheet, ribbons (tributaries first), falls. `ctx.water.ownMedium = true` tells the pipeline not to add its own underwater fog.

API: `surfaceAt(x,z)`, `levelAt(x,z)` -> {level, river|null}, `splash(x,y,z,strength)`, `ripple(x,z,radius,strength)`, `disturb(x,z,r,s)` (foot/fish, no event), `underwater`, `depth` (camera, m), `falls.list` [{x,y,z,bx,bottom,bz,H,w}]. Listens: player:step, player:splash, creature:step, quality. Emits: splash(pos,strength).
Quality: water.quality 0/1/2 sets SSR steps (7/9/11), caustics + land reflections (>=1), patch detail.

Wakes: `wake()` feeds the ripple field from the player and up to 8 nearby creatures moving in water; a second `splash` within 0.12 s and 0.8 m is dropped.
Cost (A/B with dev/render_bench.js, high, 1088x612; per-pass GPU timers are not usable): lake 3.3 ms, river 3.5, beach 3.7, fall 1.1; CPU 0.16 median (.cache/water/bench4.sh). Open water is above the 2 ms budget; before the last ray cut it split into reflection rays 1.9 ms, other shading 1.2, geometry 0.8, wave + ripple sim 0.3-0.7. Next lever: half-resolution reflections.

Simulation skip: the wave passes run every frame only when the nearest visible lake/sea patch is under 70 m, every 2nd under 220 m, every 4th under 900 m, never beyond; ripples and wakes run only with water within 30 m.
Tried and removed: half-resolution reflections against the previous frame. No measurable gain at 1377x892 (within +-1.5 ms noise) and 17 texture units (limit 16).
`tools/relief.py` (NOT applied; the live height.bin is the original bake, height0.bin is an identical copy): local height pass that turns the waterfall causeways and slots into headlands and open bowls, lowers needle peaks and adds cliff ledges. `relief.py preview` draws a hillshade only. Applying it needs `water_bake.py fields` afterwards and a check of falls, sites and saves; two falls report "no lip" and one is skipped for its cave.
