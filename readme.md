# webgl prehistoric world

open-world prehistoric survival game that runs in the browser. three.js r188, webgl2, native es modules, no build step. every model, texture and sound is produced by scripts in this repository.

**play:** https://before-names.pages.dev (desktop chrome or edge, 79 mb first load)
**video:** [releases](https://github.com/prempalhade3-code/webgl-prehistoric-world/releases)

![predator under lightning](media/storm.jpg)

| | |
|---|---|
| ![jungle](media/jungle.jpg) | ![giants in the lake](media/lake-giants.jpg) |
| ![herd](media/herd.jpg) | ![stone arch](media/stone-arch.jpg) |
| ![threehorn](media/threehorn.jpg) | ![chase](media/chase.jpg) |

## contents

| | |
|---|---|
| world | 8192 x 8192 m, 4096² height field, 39 rivers, 22 lakes, 13 waterfalls, one volcano |
| animals | 11 species, 610 persistent individuals in 115 groups |
| plants | 36 modelled species, 66 variants, 3 lods, plus procedural thickets and grass |
| sites | 7 walkable caves, 16 landmarks |
| audio | 47 synthesised banks, no samples |

## run

```sh
python3 tools/serve.py        # http://localhost:8420
```

no install is needed to play. the asset tools need python 3.13 and `pip install -r requirements.txt`. baking creatures and items also needs blender 5.3.

## controls

| action | key |
|---|---|
| move / run / jump / crouch | wasd / shift / space / c |
| gather, use | hold e |
| strike / aim | left / right mouse |
| inventory / crafting | tab / b |
| journal / map | j / m |
| torch / first person | f / v |
| quality / profiler | f2 / f3 |

## layout

```
index.html      entry point and import map
src/core        boot helpers, shared shader chunks, quality tiers, input
src/render      frame graph, cascaded shadows, taa upsampling, ao, sun shafts, exposure
src/<system>    terrain, sky, water, vegetation, landmarks, creatures, ecosystem, player, survival, ui, audio
assets          generated data, one folder per system
tools           world bake, texture, flora, rock, water and audio generators, capture harness
tools/blender   creature, human and item sculpting scripts
tools/video     frame-by-frame capture, score and edit
dev             profiling and capture modules
docs            one page per system
media           stills
```

## techniques

- **terrain:** stream-power fluvial erosion plus droplet erosion, baked in numpy and numba, drawn as continuous-lod patches
- **rendering:** reversed-z, hdr frame graph, four shadow cascades in one atlas, temporal upsampling, half-resolution ao and volumetric sun shafts
- **vegetation:** instanced lods, octahedral impostors, impostor shadow casters, bucketed grass
- **water:** wave spectrum, flow maps, local ripple simulation, refraction, depth absorption, caustics
- **creatures:** signed-distance sculpting, baked maps, procedural gait with planted feet, ragdoll deaths
- **audio:** glottal source and vocal-tract models for animal voices, modal and granular synthesis for the rest

## documentation

- [architecture](docs/architecture.md): conventions, apis, events
- [development log](docs/development-log.md): timeline, failed approaches, measurements
- [video](docs/video.md): how the footage and score were made
- systems: [render](docs/render.md), [terrain](docs/terrain.md), [sky](docs/sky.md), [water](docs/water.md), [vegetation](docs/vegetation.md), [flora assets](docs/flora.md), [landmarks](docs/landmarks.md), [creatures](docs/creatures.md), [creature modelling](docs/creatures-art.md), [ecosystem](docs/ecosystem.md), [player](docs/player.md), [survival](docs/survival.md), [ui](docs/ui.md), [audio](docs/audio.md)

## known limits

- desktop only. phones get a notice instead of the download
- developed and measured on one machine (apple m2, 8 gb). other gpus are untested
- the tallest waterfalls run down unnaturally straight slots
- pointer lock, gamepad and key remapping have had little testing

## credits

written with claude opus 5.6, directed by [@prempalhade3-code](https://github.com/prempalhade3-code). rendering uses [three.js](https://threejs.org) (mit, vendored in `vendor/three`).
