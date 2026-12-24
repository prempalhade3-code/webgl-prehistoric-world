# survival (src/survival)
Tables are generated from `items.js`, `recipes.js` and `lore.js`. Public API: `ctx.survival` (see the fields and methods in `index.js`).

## playthrough test
`index.html?auto=1&survivaltest=1&q=low` prints `[test] PASS/FAIL` and sets `window.__survivalTest`. Add `&only=survival` for stand-in animals (this also covers watching and naming a species).
It calls systems directly with player input off and the ecosystem brains paused: it does not cover key presses, swing timing, or being hunted.
`?give=flint:3,stick:5` starts with items. `gallery()` in `test.js` lays meshes on the ground.

## assets
`tools/blender/items_build.py tex|flame|mesh` (plain Python, no Blender) writes `assets/items/`.

## tuning (`TUNE` in body.js, `KIND` in fire.js)
- 1 game hour = 100 s. Needs run at 45% at the start and reach full rate after 10 minutes.
- Night takes 16 degrees off the felt temperature in the open. Shelter and fire cancel it.
- Scripted full-game night from dusk to dawn: by a fed fire, warmth 100 and health 100; with none, warmth 0 and health 68.
- Fire warmth does not raise thirst; hot air does.
- Weapon hits use `creatures.raycast`, damage goes to `ecosystem.damage`. Animals the ecosystem does not own use local hit points.

## objectives
| id | title | hint |
|---|---|---|
| water | Find water that moves | You can hear it. Kneel and drink where it runs, not where it stands. |
| hands | Fill your hands | Sticks, cobbles, a pull of long fibre. Look low, near the water and under the trees. |
| edge | Make an edge | Strike one stone with another until it bites. (Craft a hand axe.) |
| fire | Bring down a small sun | A ring of stones, dry tinder, a drill, and patience. Before the light goes. |
| night | Live through the first dark | Stay by the fire. Feed it. Do not go to look at the sound. |
| watch | Learn one creature well enough to name it | Hold still, stay downwind, hold Q and watch what it does. Not what it is. What it does. |
| hunt | Take a life, and use all of it | A thrown spear, a snare, a fish. Then the knife. |
| skin | Wear a second skin | Hide, scraped and laced with sinew. The high country is cold. |
| shelter | Sleep under something you built | Branches, fronds, cord. Any roof will do, if it is yours. |
| cairn | Someone was here | Stacked stones do not stack themselves. Look where the trees thin. |
| plains | Walk out into the open | East, past the lake, the trees stop. The small red hand went that way. |
| mesa | Reach the standing lands | Flat-topped, with water falling off them. She drew a door. |
| glass | Take black glass from the mountain | North of the plains the ground is black and warm. Go when it is quiet. Leave when it is not. |
| trail | Follow the red hands | Eight cairns, and walls that speak. Read five. |
| paint | Put what you know on the wall | Ochre, fat, ash. A painted cave. Choose something you understand. |
| king | Face the Grey King | With glass and nerve, or with fire, or from downwind for as long as it takes to see it whole. There is more than one way to stop being prey. |

## items
| group | ids |
|---|---|
| material | stick, branch, log, stone, flint, obsidian, fiber, tinder, bark, frond, thorn, resin, clay, ochre, charcoal, bone, longbone, hide, pelt, leather, sinew, fat, feather, claw, horn, plate, giant_tooth, cord, pigment, gourd_fruit |
| food | berries, duskberries, tuber, tuber_roast, shelfcap, palecap, conenut, bitterleaf, egg, egg_roast, meat_raw, meat_cooked, meat_dried, meat_spoiled, fish_raw, fish_cooked, poultice |
| water | gourd, gourd_raw, gourd_clean, clay_pot |
| tool | hand_axe, flint_knife, obsidian_knife, hafted_axe, digging_stick, torch, fire_drill |
| weapon | club, spear_wood, spear_hard, spear_flint, spear_obsidian, spear_tooth, fish_spear, sling, sling_stone, bow, arrow_wood, arrow_flint, arrow_obsidian, bolas |
| wear | hide_wrap, fur_mantle, wading_leggings, scent_mud |
| charm | charm_claw, charm_tooth, charm_bone |

## recipes
| id | group | needs | tool | at | knowledge | skill |
|---|---|---|---|---|---|---|
| cord | tools | 3 fiber |  |  |  | craft |
| hand_axe | tools | 2 flint or stone |  |  |  | knapping |
| digging_stick | tools | 2 stick, 1 cord | cut 1 |  |  | craft |
| flint_knife | tools | 1 flint, 1 stick, 1 cord or sinew | knap 1 |  |  | knapping |
| hafted_axe | tools | 2 flint, 2 stick, 2 cord or sinew, 1 resin | knap 1 |  |  | knapping |
| obsidian_knife | tools | 1 obsidian, 1 bone or stick, 1 sinew or cord | knap 1 |  |  | knapping |
| fire_drill | tools | 3 stick, 1 cord | cut 1 |  |  | craft |
| torch | tools | 1 stick, 2 bark or fiber, 1 resin or fat |  |  |  | firecraft |
| gourd | tools | 1 gourd_fruit, 1 cord | cut 1 |  | [gourd_fruit] | craft |
| clay_pot | tools | 2 clay |  | fire |  | craft |
| club | weapons | 1 branch | cut 1 |  |  | craft |
| spear_wood | weapons | 1 branch | cut 1 |  |  | craft |
| spear_hard | weapons | 1 spear_wood |  | fire |  | firecraft |
| spear_flint | weapons | 1 branch or spear_wood or spear_hard, 1 flint, 1 resin, 1 sinew or cord | knap 1 |  |  | knapping |
| spear_obsidian | weapons | 1 branch or spear_wood or spear_hard, 1 obsidian, 1 resin, 1 sinew | knap 1 |  |  | knapping |
| spear_tooth | weapons | 1 branch or spear_hard, 1 giant_tooth, 2 resin, 3 sinew, 1 leather | cut 2 |  |  | knapping |
| fish_spear | weapons | 1 branch, 2 bone, 1 cord or sinew | cut 1 |  |  | craft |
| sling | weapons | 2 cord, 1 hide or leather or bark |  |  | [cord] | craft |
| sling_stone | weapons | 1 stone |  |  |  | knapping |
| bow | weapons | 1 branch, 2 sinew, 1 leather or cord | cut 2 |  |  | craft |
| arrow_wood | weapons | 2 stick, 1 feather or frond | cut 1 |  | [stick,sinew] | craft |
| arrow_flint | weapons | 2 stick, 1 flint, 1 feather, 1 resin or sinew | cut 1 knap 1 |  |  | knapping |
| arrow_obsidian | weapons | 2 stick, 1 obsidian, 1 feather, 1 sinew or resin | cut 1 knap 1 |  |  | knapping |
| bolas | weapons | 3 stone, 3 cord, 1 hide or leather or bark |  |  | [cord,stone] | craft |
| meat_cooked | fire | 1 meat_raw |  | fire |  | firecraft |
| fish_cooked | fire | 1 fish_raw |  | fire |  | firecraft |
| tuber_roast | fire | 1 tuber |  | fire |  | firecraft |
| egg_roast | fire | 1 egg |  | fire |  | firecraft |
| gourd_clean | fire | 1 gourd_raw |  | fire | [gourd_raw,clay_pot] | firecraft |
| tinder | fire | 1 bark or fiber |  |  |  | firecraft |
| pigment | fire | 1 ochre, 1 fat or resin, 1 charcoal |  |  | [ochre,charcoal] | craft |
| poultice | body | 2 bitterleaf, 1 resin or fat, 1 bark or fiber |  |  | [bitterleaf] | foraging |
| leather | body | 1 hide | cut 1 | tanning |  | craft |
| hide_wrap | body | 2 leather or hide, 2 sinew or cord | cut 1 |  |  | craft |
| fur_mantle | body | 2 pelt, 1 leather, 2 sinew | cut 2 |  |  | craft |
| wading_leggings | body | 2 leather, 2 sinew, 1 fat | cut 2 |  |  | craft |
| scent_mud | body | 1 clay, 2 bitterleaf or frond |  |  | [clay] | stealth |
| charm_claw | body | 1 claw, 1 cord or sinew, 1 ochre |  |  |  | craft |
| charm_bone | body | 1 bone, 1 cord or sinew, 1 charcoal | cut 2 |  |  | craft |
| charm_tooth | body | 1 giant_tooth, 1 sinew, 1 ochre |  |  |  | craft |
| campfire | camp | 4 stone, 3 stick, 1 tinder |  |  |  | firecraft |
| lean_to | camp | 4 branch, 6 frond, 2 cord |  |  |  | building |
| thorn_barricade | camp | 3 thorn, 3 stick |  |  |  | building |
| drying_rack | camp | 6 stick, 2 cord |  |  |  | building |
| snare | camp | 2 cord, 2 stick |  |  |  | hunting |
| tanning_frame | camp | 4 branch, 3 cord |  |  | [hide,cord] | building |
| hide_tent | camp | 6 branch, 5 leather, 4 cord | cut 1 |  |  | building |
| signal_fire | camp | 4 log, 4 branch, 2 resin, 2 tinder |  |  |  | firecraft |
| raft | camp | 5 log, 5 cord | chop 1 |  |  | building |
