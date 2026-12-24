# flora assets: how to use them
Built entirely by our own Python (numpy + numba, no Blender lock): `tools/flora/`. `assets/flora/flora.json` is the only file a consumer has to read; it is rewritten after every species build.

## deviations from the one-atlas contract (read this)
- **Three leaf atlases, eleven bark sets**, all the same size per kind, made to be loaded as two texture arrays. `textures.leaf[species.leafLayer]`, `textures.bark[species.barkLayer]` (`barkLayer` null = no wood). `textures.moss` = index of the moss layer in the bark list.
- **GLB materials carry no textures** (names `bark` / `leaf` only), otherwise GLTFLoader would load the atlases once per species.
- leaf: `_albedo` sRGB + coverage alpha, rgb dilated, 2048 · `_normal` 2048 · `_orm` 1024 = **AO, roughness, translucency**. bark: 1024, `_orm` = **AO, roughness, height**.
- Normal maps: green points to **+v (image down)**, so with `flipY=false` and derivative tangents use normalScale (1,1).
- Leaf vertex normals are **crown-volume normals: never flip them on back faces** (replace `normal_fragment_begin`; flip only the xy of the map normal). See `dev/flora.html` for a complete patch() material.
- `COLOR_0` r flex, g phase, b baked sky visibility of the crown (multiply ambient by it, and albedo by about mix(.72,1,b)), a leaf. `TEXCOORD_1` on bark only: x moss 0..1 (blend to the moss layer), y dead wood. Optional.
- Alpha: `alphaTest .4` and scale alpha by `1 + mip*.22` before the test, or thin leaves vanish with distance.
- `imp` in a species is null or `{albedo,normal,cols,rows,elev,size}`: 8 azimuths x 4 elevations per variant, variant v uses rows v*4..v*4+3; `size[v]=[w,h]` metres covered by a cell, centred on (0,h0,0). Object-space normals, normal.a = baked AO. The runtime may equally bake its own from lod0.
- Logs lie along x, rest on y=0. Lianas start at the ground and hang free up to `nominalHeight`. `density:0` species (`bracketfungi`, faces +z, origin on the trunk surface) are props to attach, not to scatter.
- Trunks and roots continue below y=0 (giants 2.2 m, trees 1.3 m) so they survive slopes.

- **Geometry changed on 23 Dec** (cached copies must be re-read): the lobed wood of logs, snags, stumps and the flared bases of six trees was wound inside-out; it now faces outwards everywhere, so `FrontSide` is right for bark. Flared bases are welded to the trunk (shared ring, continuous uv, matching moss).
- **LODs are coverage-matched**: the merged clusters of tree and giant LODs are scaled until the crown covers the same pixels as lod0 (within about 3 %, fig lod1 is 14 % over). Do not add a size compensation of your own.
- **`flatcrown` (Umbrella tree)** is the real open-country tree. It covers the same habitat as the stand-in `s_flatcrown`, so drop that stand-in (it is `keep: true`) when `flatcrown` loads. `s_snag` is likewise covered by `snag` apart from its `volcanic` key.
- **Silver leaves against the sun** come from Fresnel sky reflection on the volume normals. Suggested for the leaf material: `material.specularF90 = .3; material.specularColor *= .5` after `lights_physical_fragment`, both multiplied by the baked AO.

## rebuild
`.cache/venv/bin/python tools/flora/build.py --only kapok,fig` (no argument = all, about 20 s) · leaf cells `tools/flora/atlases.py trees --cells kapok_a` · bark `tools/flora/bark.py palm` · impostors `tools/flora/impostor.py --only kapok`. Set `PYTHONPYCACHEPREFIX=.cache/pyc NUMBA_CACHE_DIR=.cache/numba`.
Order matters: atlases first (card outlines are fitted to the alpha), then species, then impostors.
Check: `tools/flora/check.py` (inside-out wood, trunk gaps, NaN, budgets, LOD drift, folder size). Its leaf-area lines compare raw card area, not coverage, and are only a hint.
Look without the GPU lock: `tools/flora/preview.py main low close lod fix` -> `shots/flora/p_*.jpg`. In the engine: `dev/flora.html` then `show([{id,v,lod,x,z}],[cam],[target],{fov,sun,human:[x,z]})`; Blender contact sheet `tools/blender/flora_sheet.py -- --only kapok`.
