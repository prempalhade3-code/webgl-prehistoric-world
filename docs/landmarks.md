# landmarks, rocks, caves
Files: `src/landmarks/` index (system, API, colliders), rocks (material, instancing), scatter (stones by place), caves (mesh, collision grid, paintings), sites (placement), fx (steam, plume, lava, embers, fungi), test (`walk(game)` sends a capsule through every cave).

## bake (numpy/numba, no blender)
`export NUMBA_CACHE_DIR=$PWD/.cache/numba PYTHONPYCACHEPREFIX=$PWD/.cache/pyc`, then `tools/rocks_bake.py all` (~70 s) and `rocks_bake.py pack`; `tools/rocks_caves.py all` and `rocks_caves.py pack`. Look-dev: `tools/rocks_preview.py id,id out.png`. 42 pieces × 3 LODs, 7 caves of 24k triangles with an int8 distance grid for collision.

## api
`sites[{id,type,name,x,y,z,r,clear,mouth?}]`, `harvestNear(x,z,r)`, `harvest(id)`, `insideAt(pos)`, `shelterAt(pos)`, `save()/load()`.
Events: listens to `eruption(strength 0..1)`; emits `geyser(pos)` and `splash` at each geyser burst (every 210 s).
Cave materials define `PW_CAVE` (globals.js): leaf bounce light is multiplied by the baked sky visibility.
Caves extend `physics.depenetrate` with wall push-out and register an overriding `ground` provider.

## sites (x, z)
| id | type | name | x | z |
|---|---|---|---|---|
| firstdark | cave | The First Dark (mouth -451,-151) | -439 | -179 |
| falldoor | cave | The Door Behind the Water (mouth 3085,1265) | 3068 | 1275 |
| standingdoor | painted_cave | The Drawn Door (mouth 1578,532) | 1598 | 528 |
| redthroat | cave | The Red Throat, lava tube (mouth 1639,-941) | 1692 | -939 |
| motherwall | painted_cave | The Wall That Remembers (mouth -1215,1427) | -1192 | 1451 |
| saltmouth | cave | Saltmouth, sea cave (mouth -792,3343) | -798 | 3323 |
| coldlung | cave | The Cold Lung (mouth -2860,-2698) | -2839 | -2705 |
| boneyard | boneyard | Where the Tall Ones Lie Down | 1495 | 2777 |
| tracks | boneyard | The Walk Before Walking | 1393 | 491 |
| arch | arch | The Sky's Rib | 1258 | 680 |
| spires | spire | The Green Needles | -902 | 1891 |
| springs | hotspring | The Warm Stairs | 944 | -894 |
| geyser | geyser | Old Thunderthroat | 987 | -882 |
| glass | obsidian | The Black Mirror | 1850 | -626 |
| stones | standing_stones | The Council That Never Spoke | 465 | -736 |
| nest0..2 | nest | The Warm Ring, Hornmother Cradle, The Hundred Shells | 1924, 2526, 812 | 2317, 2532, 1906 |
| camp0..4 | camp | Cold Hearth, The Snapped Spear, Forty-One Nights, Ashfoot Rest, Six Sleepers | -501, 485, 1080, 1859, 1247 | 102, 595, 900, -575, -218 |

Crater lava lake: 2350,-1350. Exact positions: `game.landmarks.sites`.
