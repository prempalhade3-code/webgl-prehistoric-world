// Item database. Pure data, safe to import anywhere (UI reads it through ctx.survival.items).
// Fields: name, cat (material|food|water|tool|weapon|wear|charm|kit), w = kg each, stack, desc, mesh (id in assets/items/items.json; defaults to the item id)
//  unknown: name shown until the plant has been learned by use           spoil: [hours, becomes]
//  eat: {hunger,thirst,energy,health,warmth,poison,sick:[chance,amount], effect}   heal: {bleed,health,poison}
//  dur: uses before it breaks     tool: {cut,chop,dig,knap,pry} strength 0..3     arm: {dmg,type,reach,arc,time,stam,mode:'swing'|'thrust',throw:{dmg,speed,drag},noise}
//  shoot: {ammo:[ids],dmg,speed,draw,noise}   wear: {slot,insul °C,wind 0..1,dry 0..1,hide,arm}   hand: 'R'|'L'  grip: metres from the mesh origin (centre of the grip)
const M = 'material', F = 'food', T = 'tool', W = 'weapon';
export const ITEMS = {
  // --- gathered
  stick: { name: 'Stick', cat: M, w: .3, stack: 20, desc: 'Dry, straight enough. Nearly everything begins with one of these.', fuel: 45, hand: 'R' },
  branch: { name: 'Long branch', cat: M, w: 1.3, stack: 10, desc: 'Taller than you. It wants to be a spear, or a roof.', fuel: 130 },
  log: { name: 'Log', cat: M, w: 6, stack: 4, desc: 'Heavy, slow to catch and slow to die. Feeds a fire most of a night.', fuel: 420 },
  stone: { name: 'River cobble', cat: M, w: .55, stack: 12, desc: 'Round and close-grained. Sits in the palm as if it was meant to.', hand: 'R', arm: { dmg: 7, type: 'blunt', reach: 1.5, arc: 60, time: .55, stam: 5, mode: 'swing', throw: { dmg: 11, speed: 19, drag: .004 }, noise: .3 } },
  flint: { name: 'Flint nodule', cat: M, w: .5, stack: 10, desc: 'Grey glass in a white rind. Strike it right and it becomes an edge.' },
  obsidian: { name: 'Black glass', cat: M, w: .45, stack: 10, desc: 'The mountain bled this and it froze. Sharper than anything alive.' },
  fiber: { name: 'Plant fibre', cat: M, w: .04, stack: 40, desc: 'Long tough strands stripped from a stem.' },
  tinder: { name: 'Dry tinder', cat: M, w: .04, stack: 20, desc: 'Shredded bark and seed-down. Keep it out of the rain or it is only litter.', fuel: 8 },
  bark: { name: 'Bark sheet', cat: M, w: .25, stack: 12, desc: 'Peeled in one piece. Sheds water, holds coals, burns well.', fuel: 35 },
  frond: { name: 'Broad fronds', cat: M, w: .2, stack: 20, desc: 'Overlap them from the bottom up and rain forgets how to get in.', fuel: 12 },
  thorn: { name: 'Thorn brush', cat: M, w: .4, stack: 12, desc: 'Nothing that walks likes to put its face in this.', fuel: 25 },
  resin: { name: 'Resin', cat: M, w: .1, stack: 12, desc: 'Amber blood of a wounded tree. Sticks to everything. Burns hot and long.', fuel: 60 },
  clay: { name: 'River clay', cat: M, w: 1, stack: 6, desc: 'Takes the shape of your hand and keeps it.' },
  ochre: { name: 'Red ochre', cat: M, w: .3, stack: 10, desc: 'Earth the colour of the inside of things. The old ones carried it a long way.' },
  charcoal: { name: 'Charcoal', cat: M, w: .08, stack: 20, desc: 'What a fire leaves for you. Draws a clean black line.', fuel: 50 },
  bone: { name: 'Bone', cat: M, w: .4, stack: 10, desc: 'Light, hard, and it remembers its owner.' },
  longbone: { name: 'Great long bone', cat: M, w: 1.6, stack: 4, desc: 'The leg of something that never had to run from you.' },
  hide: { name: 'Raw hide', cat: M, w: 2.4, stack: 6, desc: 'Heavy, wet and already beginning to smell. Scrape it, stretch it, or lose it.', spoil: [60, null] },
  pelt: { name: 'Downy pelt', cat: M, w: 1.1, stack: 6, desc: 'Skin of a feathered hunter, still thick with down.' },
  leather: { name: 'Cured hide', cat: M, w: 1.5, stack: 8, desc: 'Stretched, scraped and smoked. It will not rot now.' },
  sinew: { name: 'Sinew', cat: M, w: .05, stack: 20, desc: 'Shrinks as it dries. A lashing that tightens itself.' },
  fat: { name: 'Fat', cat: M, w: .3, stack: 10, desc: 'Keeps water off skin, feeds a flame, binds a paint.', fuel: 90, eat: { hunger: 9, energy: 4, sick: [.2, 14] } },
  feather: { name: 'Quill feather', cat: M, w: .01, stack: 30, desc: 'Steers an arrow, or a memory.' },
  claw: { name: 'Sickle claw', cat: M, w: .15, stack: 10, desc: 'It carried this folded up, so it would never touch the ground.' },
  horn: { name: 'Horn', cat: M, w: 1.4, stack: 4, desc: 'Grown for one argument a year.' },
  plate: { name: 'Bone plate', cat: M, w: 1.6, stack: 4, desc: 'A living shield, warm on one side.' },
  giant_tooth: { name: 'Tooth of the Grey King', cat: M, w: .7, stack: 3, desc: 'As long as your forearm. The edge is saw-cut, finer than anything you can knap.' },
  cord: { name: 'Cord', cat: M, w: .08, stack: 20, desc: 'Fibre twisted against itself. Two weak things made one strong thing.' },
  pigment: { name: 'Ochre paint', cat: M, w: .3, stack: 6, desc: 'Ochre, fat and ash. What you put on stone with this stays when you go.' },
  // --- food and medicine
  berries: { name: 'Ember berries', unknown: 'Orange berries', cat: F, w: .06, stack: 30, desc: 'Sour, then sweet.', eat: { hunger: 5, thirst: 3 }, spoil: [96, null] },
  duskberries: { name: 'Dusk berries', unknown: 'Dark berries', cat: F, w: .06, stack: 30, desc: 'Pretty. Your mouth went numb. Something useful, perhaps, on the tip of a spear.', eat: { hunger: 2, poison: 34 }, spoil: [96, null] },
  tuber: { name: 'Hearth-root', unknown: 'Knotted root', cat: F, w: .3, stack: 12, desc: 'Bitter and hard raw. A fire turns it to something like bread.', eat: { hunger: 7, sick: [.35, 12] } },
  tuber_roast: { name: 'Roasted hearth-root', cat: F, w: .25, stack: 12, desc: 'Black outside, gold inside.', eat: { hunger: 22, energy: 5, warmth: 4 }, spoil: [120, null] },
  shelfcap: { name: 'Shelfcap', unknown: 'Bracket mushroom', cat: F, w: .12, stack: 15, desc: 'Tastes of rain and wood. Safe.', eat: { hunger: 7, thirst: 1 }, spoil: [72, null] },
  palecap: { name: 'Palecap', unknown: 'White mushroom', cat: F, w: .08, stack: 15, desc: 'The dream it gave you was not a kind one.', eat: { hunger: 3, poison: 48, effect: 'visions' }, spoil: [72, null] },
  conenut: { name: 'Cone nuts', unknown: 'Seed cone', cat: F, w: .1, stack: 20, desc: 'Oily. Keeps for a season.', eat: { hunger: 9, energy: 3 } },
  bitterleaf: { name: 'Bitterleaf', unknown: 'Grey-green leaf', cat: F, w: .03, stack: 20, desc: 'Chewed, it quiets the gut. Pressed on a cut, it closes it.', eat: { hunger: 1, thirst: -2 }, heal: { poison: 26, bleed: 12 } },
  egg: { name: 'Egg', cat: F, w: 1.1, stack: 3, desc: 'Warm. Something is coming back for it.', eat: { hunger: 16, thirst: 6, sick: [.15, 10] }, spoil: [120, null] },
  egg_roast: { name: 'Roasted egg', cat: F, w: 1, stack: 3, desc: 'Cracked and steaming. A whole day in one shell.', eat: { hunger: 34, energy: 6, warmth: 5 }, spoil: [72, null] },
  meat_raw: { name: 'Raw meat', cat: F, w: .5, stack: 12, desc: 'It is easy to be sick from this, and easy to be followed.', scent: 1, eat: { hunger: 12, sick: [.55, 26] }, spoil: [22, 'meat_spoiled'] },
  meat_cooked: { name: 'Cooked meat', cat: F, w: .4, stack: 12, desc: 'The reason to sit down at the end of a day.', scent: .5, eat: { hunger: 32, energy: 6, warmth: 6 }, spoil: [54, 'meat_spoiled'] },
  meat_dried: { name: 'Dried meat', cat: F, w: .2, stack: 20, desc: 'Leather you can eat. It will still be food when the moon is new.', eat: { hunger: 24, thirst: -5 } },
  meat_spoiled: { name: 'Rotten meat', cat: F, w: .5, stack: 12, desc: 'No. But something will want it.', scent: 2, eat: { hunger: 6, sick: [.95, 42] } },
  fish_raw: { name: 'River fish', cat: F, w: .7, stack: 8, desc: 'Armoured cheeks, fins like stubby arms.', scent: .6, eat: { hunger: 11, thirst: 2, sick: [.3, 16] }, spoil: [16, 'meat_spoiled'] },
  fish_cooked: { name: 'Roasted fish', cat: F, w: .5, stack: 8, desc: 'White flesh, falling off its own bones.', eat: { hunger: 27, energy: 4, warmth: 5 }, spoil: [40, 'meat_spoiled'] },
  poultice: { name: 'Bitterleaf poultice', cat: F, w: .1, stack: 8, desc: 'Leaf, resin and a strip of bark. Bind it on and it stays shut.', heal: { bleed: 100, health: 22, poison: 6 } },
  // --- water
  gourd_fruit: { name: 'Green gourd', unknown: 'Hard green fruit', cat: M, w: 1, stack: 4, desc: 'Too bitter to eat, too useful to leave. Hollow it.' },
  gourd: { name: 'Hollow gourd', cat: 'water', w: .3, stack: 4, desc: 'Scraped out and corded. Empty, it knocks like a skull.' },
  gourd_raw: { name: 'Gourd of river water', cat: 'water', w: 1.5, stack: 4, desc: 'Three deep drinks. Clear is not the same as clean.', eat: { thirst: 48, sick: [.22, 20], leaves: 'gourd' } },
  gourd_clean: { name: 'Gourd of boiled water', cat: 'water', w: 1.5, stack: 4, desc: 'It tastes of clay and smoke, and it will not hurt you.', eat: { thirst: 56, warmth: 3, leaves: 'gourd' } },
  clay_pot: { name: 'Fired pot', cat: 'water', w: 1.4, stack: 2, desc: 'You put a river on a fire. Nobody has done that before.' },
  // --- tools
  hand_axe: { name: 'Hand axe', cat: T, w: .7, stack: 1, dur: 70, desc: 'A stone with two faces and one idea.', hand: 'R', tool: { cut: 1, chop: 1, dig: .5, knap: 1 }, arm: { dmg: 15, type: 'cut', reach: 1.6, arc: 70, time: .6, stam: 7, mode: 'swing', noise: .3 } },
  flint_knife: { name: 'Flint knife', cat: T, w: .25, stack: 1, dur: 60, desc: 'One long flake, a wrapped grip. Opens what teeth cannot.', hand: 'R', tool: { cut: 2 }, arm: { dmg: 14, type: 'cut', reach: 1.5, arc: 50, time: .42, stam: 4, mode: 'swing', noise: .15 } },
  obsidian_knife: { name: 'Black glass knife', cat: T, w: .25, stack: 1, dur: 34, desc: 'It cuts before you feel it touch. It also breaks if you look at it wrong.', hand: 'R', tool: { cut: 3 }, arm: { dmg: 24, type: 'cut', reach: 1.5, arc: 50, time: .4, stam: 4, mode: 'swing', noise: .15 } },
  hafted_axe: { name: 'Hafted axe', cat: T, w: 1.3, stack: 1, dur: 130, desc: 'The stone has an arm now, longer than yours.', hand: 'R', tool: { cut: 1, chop: 2.4, dig: .5 }, arm: { dmg: 27, type: 'cut', reach: 1.95, arc: 85, time: .8, stam: 12, mode: 'swing', noise: .5 } },
  digging_stick: { name: 'Digging stick', cat: T, w: .7, stack: 1, dur: 70, desc: 'Fire-blunted at one end. The ground keeps better food than the trees.', hand: 'R', tool: { dig: 2, pry: 1 }, arm: { dmg: 9, type: 'blunt', reach: 1.9, arc: 40, time: .6, stam: 6, mode: 'thrust', noise: .3 } },
  torch: { name: 'Torch', cat: T, w: .6, stack: 1, dur: 420, desc: 'Resin and bark on a stick. Seven minutes of being the biggest thing in the dark.', hand: 'L', burn: true, arm: { dmg: 9, type: 'fire', reach: 1.7, arc: 80, time: .6, stam: 6, mode: 'swing', noise: .3 } },
  fire_drill: { name: 'Fire drill', cat: T, w: .5, stack: 1, dur: 14, desc: 'Spindle, bow and hearth-board. Patience, made of wood.', hand: 'R' },
  // --- weapons
  club: { name: 'Knot club', cat: W, w: 1.5, stack: 1, dur: 80, desc: 'A root burl on a long handle. Not subtle.', hand: 'R', arm: { dmg: 22, type: 'blunt', reach: 1.9, arc: 90, time: .75, stam: 11, mode: 'swing', noise: .5, stagger: 1 } },
  spear_wood: { name: 'Pointed spear', cat: W, w: 1.4, stack: 1, dur: 24, desc: 'A sharp stick. The distance between you and it is the whole invention.', hand: 'R', grip: .95, arm: { dmg: 19, type: 'pierce', reach: 2.9, arc: 22, time: .7, stam: 9, mode: 'thrust', throw: { dmg: 26, speed: 22, drag: .0016 }, noise: .3 } },
  spear_hard: { name: 'Fire-hardened spear', cat: W, w: 1.4, stack: 1, dur: 42, desc: 'Turned in the coals until the point rang.', hand: 'R', grip: .95, arm: { dmg: 26, type: 'pierce', reach: 2.9, arc: 22, time: .7, stam: 9, mode: 'thrust', throw: { dmg: 34, speed: 23, drag: .0016 }, noise: .3 } },
  spear_flint: { name: 'Flint spear', cat: W, w: 1.6, stack: 1, dur: 46, desc: 'A leaf of stone set in resin and bound with sinew.', hand: 'R', grip: .95, arm: { dmg: 37, type: 'pierce', reach: 3, arc: 22, time: .7, stam: 9, mode: 'thrust', throw: { dmg: 50, speed: 23.5, drag: .0015 }, noise: .3, bleed: 1 } },
  spear_obsidian: { name: 'Black glass spear', cat: W, w: 1.6, stack: 1, dur: 24, desc: 'The mountain, on a stick. It leaves pieces of itself behind.', hand: 'R', grip: .95, arm: { dmg: 52, type: 'pierce', reach: 3, arc: 22, time: .7, stam: 9, mode: 'thrust', throw: { dmg: 72, speed: 23.5, drag: .0015 }, noise: .3, bleed: 1.8 } },
  spear_tooth: { name: 'King-tooth spear', cat: W, w: 2.1, stack: 1, dur: 160, desc: 'It has done this before, without you.', hand: 'R', grip: .95, arm: { dmg: 68, type: 'pierce', reach: 3.1, arc: 26, time: .78, stam: 11, mode: 'thrust', throw: { dmg: 88, speed: 22, drag: .0016 }, noise: .3, bleed: 1.5 } },
  fish_spear: { name: 'Fish spear', cat: W, w: 1.1, stack: 1, dur: 45, desc: 'Two barbed bone prongs. Aim below where the fish appears to be.', hand: 'R', grip: .95, arm: { dmg: 13, type: 'pierce', reach: 3.1, arc: 24, time: .5, stam: 5, mode: 'thrust', throw: { dmg: 16, speed: 21, drag: .0018 }, noise: .2, fish: 3 } },
  sling: { name: 'Sling', cat: W, w: .12, stack: 1, dur: 120, desc: 'Two cords and a pouch. It makes a pebble angry.', hand: 'R', shoot: { ammo: ['sling_stone', 'stone'], dmg: 19, speed: 38, drag: .004, draw: .55, noise: .25, type: 'blunt', anim: 'throw' } },
  sling_stone: { name: 'Sling stone', cat: W, w: .12, stack: 30, desc: 'Chosen for roundness. You have become particular about pebbles.' },
  bow: { name: 'Bow', cat: W, w: .8, stack: 1, dur: 140, desc: 'You bent a tree until it agreed to help.', hand: 'L', shoot: { ammo: ['arrow_obsidian', 'arrow_flint', 'arrow_wood'], dmg: 1, speed: 47, drag: .0022, draw: .95, noise: .08, type: 'pierce', anim: 'draw' } },
  arrow_wood: { name: 'Wooden arrow', cat: W, w: .06, stack: 24, dmg: 18, desc: 'Straight shaft, hardened tip, three feathers.' },
  arrow_flint: { name: 'Flint arrow', cat: W, w: .08, stack: 24, dmg: 31, bleed: 1, desc: 'Flies true and stays in.' },
  arrow_obsidian: { name: 'Black glass arrow', cat: W, w: .08, stack: 24, dmg: 44, bleed: 1.8, desc: 'One of these, well placed, is an ending.' },
  bolas: { name: 'Bolas', cat: W, w: 1.2, stack: 3, desc: 'Three stones that argue about which way to go. Legs lose the argument.', hand: 'R', arm: { dmg: 4, type: 'blunt', reach: 1.4, arc: 40, time: .6, stam: 7, mode: 'swing', throw: { dmg: 7, speed: 24, drag: .003, tangle: 1 }, noise: .3 } },
  // --- worn
  hide_wrap: { name: 'Hide wrap', cat: 'wear', w: 2, stack: 1, desc: 'Laced at the side with sinew. The wind has to ask now.', wear: { slot: 'body', insul: 7, wind: .5, dry: .35, armour: .1 } },
  fur_mantle: { name: 'Down mantle', cat: 'wear', w: 2.6, stack: 1, desc: 'Its owner was never cold. Now you are not.', wear: { slot: 'shoulders', insul: 11, wind: .8, dry: .5, armour: .08 } },
  wading_leggings: { name: 'Wading leggings', cat: 'wear', w: 1.2, stack: 1, desc: 'Fat-rubbed hide to the thigh. Reeds, leeches and cold water stay outside.', wear: { slot: 'legs', insul: 4, wind: .3, dry: .6, armour: .06, wade: 1 } },
  scent_mud: { name: 'Masking mud', cat: 'wear', w: .5, stack: 4, desc: 'Clay and crushed leaf. For a while you smell like nowhere in particular.', use: 'mask' },
  // --- charms (carried; each does its work from the pack)
  charm_claw: { name: 'Claw charm', cat: 'charm', w: .1, stack: 1, desc: 'You step a little lighter with it knocking at your chest.', boon: { stealth: .15 } },
  charm_tooth: { name: 'Tooth charm', cat: 'charm', w: .4, stack: 1, desc: 'Small things leave. Large things look twice.', boon: { fearless: .2 } },
  charm_bone: { name: 'Bone charm', cat: 'charm', w: .1, stack: 1, desc: 'A river, scratched in bone. Your breath comes back sooner.', boon: { stamina: .2 } },
};
for (const id in ITEMS) { ITEMS[id].id = id; ITEMS[id].mesh ??= id; ITEMS[id].stack ??= 1; }
/** items that can be lit or thrown on a fire, by how long they burn (seconds) */
export const FUELS = Object.values(ITEMS).filter((i) => i.fuel && i.id !== 'fat').map((i) => i.id);
export const HEAD_UNKNOWN = Object.values(ITEMS).filter((i) => i.unknown).map((i) => i.id);
