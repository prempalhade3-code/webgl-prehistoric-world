# sky, atmosphere, weather (`src/sky`)
| file | what |
|---|---|
| `index.js` | clock, sun/moon path, key light, writes every sky uniform in `U`, spreads GPU work over frames, public API |
| `atmosphere.js` | Rayleigh + Mie + ozone. Transmittance and multi-scatter LUTs (only when haze changes), sky-view LUT 192x128. `transmittance()` is the CPU twin used for the key light |
| `clouds.js` | GPU-generated 128³ Perlin-Worley + weather map + cirrus. Raymarch into a hemi-octahedral dome texture, 1/32 of it every second frame. Two finished generations cross-fade, advected by wind. Stores light terms, not colour (r sun, g ambient, b transmittance, a distance km), so sunset colour and lightning stay smooth. Shadow map tiles every 20480 m |
| `dome.js` | `uSkyTex` (256x128, prefiltered mips: 1-4 widening lobes, 5+ cosine irradiance), visible dome, sun, moon (real phase), stars, milky way |
| `weather.js` | parameter table per weather, auto sequence, dawn mist, volcano ash, snow line, wetness |
| `precip.js` | rain, splashes, canopy drips, snow/ash flakes, motes (sample the sun shadow map), mist wisps. Layer 2 |
| `lightning.js` | branched bolts, multi-stroke flicker, `lightning(pos,dist)`, `thunder(dist,strength)` after dist/343 s |

## api
`ctx.sky`: `hours, day, rate` (time multiplier, 1 = 40 real minutes per day), `setTime(h)`, `setWeather(name,sec)` (blend, then the automatic sequence continues; sec 0 = at once and held), `autoWeather()` (resume), `save()`/`load(o)`, `weather {name,cloud,rain,fog,storm,snow,ash,wet}`, `sunElev`, `sunElevation()`, `isNight`, `moonFrac`, `temperatureAt(x,z)` °C, `bolts.strike(x,z,ground)`.
`ctx.wind`: `x,z,strength,gustAt(x,z)`. Events: `day:phase`, `weather:change(name)`, `lightning`, `thunder`. Listens to `eruption(strength)` (more ash near the volcano), `game:new` (07:12, fair, light mist), `quality`.
URL: `t=hours`, `weather=name`. `sky.hold=true` stops all sky GPU work (for A/B cost measurement; `sky.timed=true` adds a `sky` timer section, which overlaps other work and over-reads).

## tuning notes
- Sun path: latitude 35, sunrise about 5.4 h, sunset 18.6 h, noon elevation 67 deg. Key light hands over from sun to moon at -6 deg, when both are at zero.
- Lunar cycle 12 days, starts nearly full so the first nights are bright.
- `E0` (atmosphere.js) sets key light energy; `g` in index.js is the sky gain that lifts ambient against the key light.
- Fog colour is `uSkyTex` mip 3 at the horizon. The dome applies the same haze and mist for an infinite distance, so terrain and sky meet without a seam.
- `dev/sky/probe.js`: `stats`, `energy`, `cost`, `view(game,mode)`.
