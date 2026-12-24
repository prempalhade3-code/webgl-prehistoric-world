# ecosystem (src/ecosystem)
About 610 persistent animals in 115 groups. All are simulated abstractly; those near the player get a real Creature and a brain, and hand back to the abstract sim when far away.

| file | role |
|---|---|
| `index.js` | system, promotion/demotion, carcasses, public API |
| `population.js` `species.js` `nav.js` `clock.js` | groups, needs, births/deaths, hunts at a distance; tuning tables; 16 m path grid; time and weather |
| `brain.js` `plans.js` | senses, reactions, steering; per-act plans (generators) |
| `combat.js` | part multipliers, bleeding, limping, strikes on the player |
| `director.js` | safety near spawn, hunt permission, danger, spectacles |
| `far.js` | unpromoted land animals and skywings within 2.6 km, one instanced draw per species |
| `smalllife.js` | dragonflies, butterflies, flocks, fish shadows, fireflies, gnats, frogs/lizards |
| `debug.js` `test.js` `sim.html` `mock.js` | F4 overlay, in-game scenarios, headless sim |

## api (`ctx.ecosystem`)
`damage(creature, amount, {source, kind, point, part, dir})`, `noise`, `scent`, `shock`, `tangle`, `danger` (0..1), `threats[].pos`, `carcasses[]` (`take(kind, n)`, `yields`, `rotten`), `serialize/restore`, `fastForward(hours)`, `director.ambush/stampede/migration`.
The player is hurt only through `ctx.player.damage`, when a strike really reaches. `player.torchLit` keeps raptors off.

## tuning and testing
- URL `grace=1` forces full safety, `grace=0` none. Default: full at first, fading from 10 to 40 minutes near spawn.
- `T = await import('/src/ecosystem/test.js')`: `T.suite()`, `T.hunts(sp, n)`, `T.attack(sp, sec)`, `T.newcomer(sec)`, `T.watch(sec)`, `T.frame(sp, dist, height)`. These move the player and alter the world: never use them on a real save.
- `sim.html`: `runDays(d)`, `runNear(x, z, min)`, `report()`.
