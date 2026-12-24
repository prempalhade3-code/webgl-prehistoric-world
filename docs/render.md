# rendering pipeline (src/render, src/core/globals.js, src/core/quality.js)

**Frame** (internal resolution) shadows → opaque (layer 0) → half-res depth → AO + contact shadows → resolve A → copy to `uSceneColor` (rgb HDR, a = view depth) → water (layer 1) → fx (layer 2) → half-res depth → sun shafts → resolve B (shafts, underwater) → velocity; (canvas resolution) temporal AA/upsampling → depth of field → bloom → exposure meter → display.

| file | job |
|---|---|
| pipeline.js | frame graph, resolves, debug views, shake, dynamic resolution hook |
| csm.js | 4 cascades in one atlas; near every frame, far ones staggered; `csm.active`, `csm.cams`, `csm.frusta`, `csm.depthTexture` |
| ao.js | GTAO (2 slices × 3 steps, half res) + 7-step contact shadow to the sun |
| volumetric.js | 6/12-step march through the cascades; see "fog" |
| taa.js, velocity.js | jitter, reprojection, variance clipping, disocclusion, reactive mask; per-object motion |
| bloom.js, exposure.js, final.js | bloom, metering + eye adaptation + DynRes, display pass |

## rules for other systems
- **Opaque alpha** carries the light split. Built-in lit materials write it. AO darkens only the ambient share, contact shadows only the sun share. A custom opaque shader writing alpha 1 simply gets no screen-space AO; write `gl_FragColor.a = pwPackLight(ambient, sun)` to opt in.
- **Fx layer alpha** is the reactive mask: coverage accumulated by normal/additive blending makes TAA follow particles quickly. Nothing to do, but do not write alpha 1 with additive blending.
- **Dither** with `pwDither(gl_FragCoord.xy)` (animated, resolved by TAA) for LOD fades and hashed alpha. Static patterns stay visible.
- **Texture LOD**: use `texture(t, uv, uMipBias)` in custom sampling; built-in maps already do.
- **Motion**: SkinnedMeshes are found automatically. Moving rigid meshes: `mesh.userData.motion = true` or `pipeline.trackMotion(root)`. Creature herds that share one bone atlas texture are recognised (`BONE_ATLAS` in velocity.js). Procedural vertex motion (wind) relies on clipping; fine up to a few px/frame.
- **Forest light**: `pwCanopyLight()` replaces sky wherever sky visibility is low inside the forest mask. Keep `pwSkyVis` honest (1 = open sky) and it does the rest.
- `uResolution` changes with dynamic resolution. Event `resize(w,h)` = canvas/quality change, `renderscale(w,h)` = dynamic step only (reallocate only if you own internal-size targets).
- camera.projectionMatrix is jittered only inside `pipeline.render`; culling in `update()` and shadows see the clean matrix.

## fog
`pwAtmos` adds un-shadowed in-scatter analytically. The volumetric pass integrates the same optical depth and only *removes* the part whose air is in shade, so nothing is counted twice; humid forest air (`pipeline.vol.vol.y`, per metre) is the one extra medium. Hidden sky light in fog under the canopy is swapped for canopy light.

## light under trees
Ambient under the canopy is dark (`pwAO` .32) and is lifted near sun pools by `pwSunOpen()`: two wide taps in cascade 2 tell how much ground within a few metres is sunlit. Materials with `PW_SHADOW_TAPS` < 4 (foliage, grass) use their own sun visibility instead (free) and skip the penumbra probes. In resolve B distance under trees gets darker and cooler; humid-air glow is squared towards lit rays (volumetric.js), so shafts stand out without a veil. Wet reflections inside a forest mirror leaves, not blue sky. Day-only terms are gated by `uSunColor.g`, so moonlit nights keep their look.
Grade (final.js): cool shade, warm light, greens split into blue-green and gold.
Far cascades (2, 3) redraw only when `csm.due()` says so: 1.5 degrees, 1.5 % of reach, or 12 frames.

## translucency hooks
- Leaves: define `PW_TRANSLUCENT`, declare `vec3 pwTransColor`.
- Skin: define `PW_SKIN`, declare `vec3 pwSkinTint` (about .60,.20,.10) and `float pwThin` (0 solid .. 1 ear, nostril) in fMap or fAO. Adds a wrapped red terminator and light through thin parts. Not used by any material when this was written.

## forest floor (src/terrain/material.js)
`tFl` = forest floor share. Dark soil between leaves by height, decay tint, damp patches, puddles in low noise (`tFl*.29`), stronger relief near the camera, one-tap relief on detail 1, darkening at the player's feet. Sand and gravel turn to mud under trees.

## dark hours
`pwNightFloor()` (globals.js) is the least ambient light at any hour or weather; with `ae.max` (52) and the metering slope in exposure.js it keeps ground, player and near shapes readable. Colour fades at high exposure (final.js). Darker nights: lower `ae.max` first, then the floor. Check with `shots/render/hours.sh` (6 to 0 h, clear and storm).

## controls
`pipeline.fx = {underwater, damage, lowHealth, cold, sense, focus, fade, shelter, focusDist, lensWater}` (0..1; focusDist metres, 0 = auto) · `pipeline.exposure.value` · `pipeline.ae.{bias,min,max,auto}` (stops / limits) · `pipeline.sunShafts` · `pipeline.shake(a)`.
URL: `view=ao|normal|shadow|volumetric|history|luma|light|velocity|bloom|none`, `dynres=0|1`, `taa=0`, `scale=.85`, `noclip=1` (standard depth buffer, tests browsers without EXT_clip_control). Dynamic resolution is off with only/auto/cam.
Tests: `dev/render_bench.js` (true cost by A/B), `dev/render_cpu.js` (CPU per pass), `dev/render_stability.js` (flicker, ghosting), `dev/render_fixed.js` (cost of an empty frame by pass). `shots/render/ab3.sh` compares current code with the baseline tag in one session. Do not cut the 3x3 colour taps in taa.js: it doubled flicker.

## measuring
`timer.ms.frame` spans overlapping frames when the GPU is saturated and then reads up to 2× too high; per-pass numbers are only indicative on tile-based GPUs. Trust `render_bench.js`.
