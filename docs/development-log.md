# development log

22 to 23 december 2026. about six hours of active work on the game over a 13 hour span, then the video.

## timeline

| time (ist) | work |
|---|---|
| 22 dec 23:37 | gpu probe, renderer core, world bake, shared contract |
| 23 dec 00:05 | parallel work on 14 systems against the contract |
| 01:21 | terrain runtime, water, sky, render pipeline and flora integrated |
| 06:21 | ui, creatures, ecosystem, survival, player, audio, landmarks integrated |
| 08:40 | first play test: too slow, forest too sparse, survivor unconvincing |
| 11:20 | upgrade pass: forest, light, creatures, survivor, water |
| 12:45 | frame pacing fixed, game complete |
| 12:50 | capture rig, first video |
| 14:20 | second video: five new shots, new score |
| 15:15 | web build published |

## problems and fixes

**mountains 5.5 km high.** the first erosion run had no uplift limit. rescaled to 1.8 km and closed the map border with a ridge.

**streams floating in trenches.** lake ids were bilinearly interpolated, which invented lakes between lakes. nearest lookup fixed it.

**500k triangles behind the camera.** every gatherable item within 46 m was drawn in full. culling by view and distance took the item geometry from 501k to 76k triangles and the frame from about 2.7m to 1.8m.

**output resolution.** tests ran at 1088 x 612 while a retina screen asked for 2565 x 1661. output pixels are now capped per quality tier. high went from 51 to 40 ms and the default tier (medium) runs at 25 ms at that size.

**stutter with a good average.** a saturated gpu queued frames and released them in bursts: mean 20 ms, 95th percentile 164 to 189 ms. `fencesync` now limits frames in flight, 95th percentile 28 ms.

**benchmarks skewed by the test rig.** killed test runs left two game pages open in the headless browser, using the gpu for hours. timings taken before 12:45 are inflated. `tools/shot.py` now closes orphaned pages before each run.

**low power mode.** macos low power mode and a low battery roughly halved gpu throughput. compare timings only within one session.

## measurements

apple m2, visible window of 637 x 802 css px at 2x, after all fixes:

| tier | mean | worst frame |
|---|---|---|
| medium, walking | 17.8 ms | 75 ms |
| high, standing | 16.8 ms | 35 ms |

gpu timer queries overlap on a saturated tile-based gpu and overstate each pass. frame intervals are the reliable figure.

## rejected

- half-resolution water reflections: no measurable gain, and a 17th texture unit
- volcano eruption close-up in the video: lava clips to white
- face close-up in the video: eyes look fixed at that distance

## open

- replace the straight waterfall slots (`tools/relief.py` has an unreviewed pass)
- idle animation, eyebrows, first-person hands
- shoreline, storm sea and rain rings
- single-tick cpu peaks of 4.8 ms in the ecosystem update
