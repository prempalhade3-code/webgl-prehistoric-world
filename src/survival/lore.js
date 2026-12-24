// Words of the world: what creatures are before and after they are understood, what places are called, what the ancestors left. Pure data.
/** per species: before = what you call it while you do not know it; name = default given name; alts = other names offered; weak = body part that takes extra damage once understood;
 *  insights[k] unlocks at stage k+2 (stage 2 noticed, 3 named, 4 understood). watch = seconds of attentive watching for full understanding. */
export const SPECIES = {
  tyrant: { before: 'The one that shakes the ground', name: 'the Grey King', alts: ['Old Hunger', 'Treebreaker'], watch: 170, weak: 'tail', weakMul: 1.7, art: 'tyrant',
    seen: 'The birds stopped first. Then the water in the footprint moved.', insights: ['It hunts by the wind. Stay where the wind comes from it to you, and you are only grass.', 'It cannot turn quickly. The big hips swing wide. Circle it, never run straight.', 'Noise and burning resin hurt it more than stone. It has scars where fire touched it. The root of the tail is soft.'] },
  raptor: { before: 'Feathered things that move together', name: 'Sicklefoot', alts: ['the Quarrel', 'Knife-dancers'], watch: 110, weak: 'head', weakMul: 1.8, art: 'raptor',
    seen: 'One looked at you. You did not see the others. That was the point.', insights: ['They will not cross firelight. Not one of them, not even hungry.', 'One shows itself so the others need not. Look behind you.', 'Kill or cripple one and the rest will remember an appointment elsewhere.'] },
  longneck: { before: 'Moving hills', name: 'Hillwalker', alts: ['Skyneck', 'the Slow Thunder'], watch: 90, weak: 'leg', weakMul: 1.2, art: 'longneck',
    seen: 'You had taken the legs for trees.', insights: ['They keep to the edges of the forest and they know where the water is. Follow them down at midday.', 'They do not see you as anything. Stay clear of the tail and the feet and you may walk among them.', 'Where they feed, hunters do not. Sleeping near a herd is safer than sleeping behind thorns.'] },
  threehorn: { before: 'Horned boulders', name: 'Thornbrow', alts: ['Threespear', 'the Stubborn'], watch: 100, weak: 'body', weakMul: 1.5, art: 'threehorn',
    seen: 'It turned its whole face at you like a wall.', insights: ['When it lowers its head and paws, it has already decided. Get beside a tree.', 'It cannot see behind the frill. Come from the tail.', 'Behind the foreleg the hide is thin. A spear there finds something.'] },
  duckbill: { before: 'The singing herd', name: 'Hornsong', alts: ['Reedcaller', 'the Choir'], watch: 90, weak: 'head', weakMul: 1.6, art: 'duckbill',
    seen: 'They speak to each other through their skulls. You felt it in your ribs.', insights: ['They drink at dawn and at dusk, always from the same shore.', 'A long low note means: nothing is wrong. A short high one means run.', 'One always stands with its head up. While it feeds, you can move.'] },
  plateback: { before: 'The one with a ridge of leaves', name: 'Sunsail', alts: ['Ridgewalker', 'Leafback'], watch: 95, weak: 'head', weakMul: 1.7, art: 'plateback',
    seen: 'The plates flushed red when it saw you, then went slowly grey again.', insights: ['When the plates go dark with blood it is warning you. It means it.', 'The tail reaches further than it looks. The head is slow and low.', 'It warms itself broadside to the sun each morning, and is too stiff to fight until it has.'] },
  clubtail: { before: 'A stone that walks', name: 'Stonehide', alts: ['Knucklebone', 'the Shut Door'], watch: 95, weak: 'leg', weakMul: 1.6, art: 'clubtail',
    seen: 'You nearly sat on it.', insights: ['Points will not enter its back. Do not waste them.', 'The tail breaks legs. Stay at the shoulder.', 'Even the Grey King walks around this one. It will not mind you sheltering near it.'] },
  skywing: { before: 'A shadow with no owner', name: 'Windsplitter', alts: ['Cliffghost', 'the Leaning Shadow'], watch: 80, weak: 'head', weakMul: 2, art: 'skywing',
    seen: 'It crossed the whole valley without moving its wings once.', insights: ['When they circle low and tight, something has died beneath them.', 'They nest on the standing lands. The eggs are as heavy as stones.', 'They come down before a storm, every one. Watch them and never be wet again.'] },
  runner: { before: 'Something quick in the grass', name: 'Skitter', alts: ['Reedflicker', 'Little Panic'], watch: 60, weak: 'body', weakMul: 1.5, art: 'runner',
    seen: 'Gone before you had finished seeing it.', insights: ['It always bolts toward the thickest cover. Put a snare there.', 'It freezes before it runs. Count two. That is when you throw.', 'If the skitters are feeding, nothing is hunting here.'] },
  riverjaw: { before: 'A log that blinked', name: 'Stillwater', alts: ['Patient Mouth', 'the Bank That Bites'], watch: 90, weak: 'body', weakMul: 1.6, art: 'riverjaw',
    seen: 'The log had been closer each time you looked.', insights: ['It strikes where animals always drink. Drink where they do not.', 'It is quick for the length of its own body, then finished. Get that far from the water.', 'It never leaves the shallows at night cold. Cross at dawn.'] },
  fish: { before: 'Silver under the surface', name: 'Lobefin', alts: ['Fingerfish', 'Old Swimmer'], watch: 40, weak: 'body', weakMul: 1, art: 'fish',
    seen: 'It has almost got hands.', insights: ['They hold in the slack water behind stones.', 'Aim under them. The water lies about where they are.', 'They rise at dusk when the insects do.'] },
};
export const STAGE_NAMES = ['unseen', 'glimpsed', 'noticed', 'named', 'understood'];
/** plants learned by eating or using them */
export const PLANTS = {
  berries: 'Safe. Sour before the rains, sweet after.', duskberries: 'Numbs the mouth, stops the breath. A smear on a spearpoint would not be kind.', tuber: 'Safe if roasted. Hard on the stomach if not.', shelfcap: 'Safe. Grows on the wet side of trunks.',
  palecap: 'Never again. White cap, white gills, white dreams.', conenut: 'Safe and rich. Keeps for a season.', bitterleaf: 'Quiets poison in the gut. Closes cuts.', gourd_fruit: 'Not food. A vessel that grows on a vine.', resin: 'Burns like anger, sticks like grief.', fiber: 'Twist it. Everything after this is held together by it.', thorn: 'Even the hungry go around it.', frond: 'Sheds rain if you lay it like feathers.',
};
/** region name parts by biome: chosen deterministically per region cell. */
export const PLACE = {
  rainforest: [['Greenmother', 'The Drowned Light', 'Mothdark', 'The Breathing', 'Vinehold', 'Wetleaf Deep', 'The Hundred Drips', 'Ferncradle'], 'The canopy closes. The day becomes a rumour.'],
  forest: [['Longtrunk', 'The Listening Wood', 'Barkfather Stand', 'Mosshush', 'Tallquiet', 'Rootstair', 'The Leaning Trees', 'Needlefall'], 'Old trees, and room between them to be seen.'],
  woodland: [['Halfshade', 'The Scatter', 'Browsers\' Edge', 'Lightspill', 'Thinwood', 'The Between'], 'Neither forest nor field. Everything passes through.'],
  grassland: [['The Open', 'Windcomb', 'Goldback', 'The Long Yellow', 'Herdwater Plain', 'Nothing-to-Hide', 'The Trampled Sea'], 'You can see everything. So can everything.'],
  swamp: [['The Soft Ground', 'Blackreed', 'Stillrot', 'Mudmouth', 'The Slow Water', 'Sinkfoot'], 'The ground is only an opinion here.'],
  mesa: [['The Standing Lands', 'Cloudtable', 'Skyfloor', 'The Unclimbed', 'Birthrock', 'Above-the-Rest'], 'A country lifted out of the country.'],
  volcanic: [['The Burnt Shoulder', 'Ashwalk', 'Glassfield', 'The Mountain\'s Breath', 'Blackslope', 'Cinderlap'], 'Nothing grows. The ground is warm in the wrong way.'],
  alpine: [['Thinair', 'The Cold Shelf', 'Stonegarden', 'Lastgrass', 'The High Silence'], 'The trees gave up below you.'],
  snow: [['White Teeth', 'The Unmelted', 'Blindcrest', 'Silence-on-Stone'], 'Your footprints are the only ones.'],
  beach: [['The Edge', 'Bonewash', 'Saltline', 'Driftland', 'The Returning'], 'The world stops here, and breathes.'],
  cliff: [['The Broken Face', 'Handhold', 'Echo Wall', 'Dropstone', 'The Split'], 'The land shows its bones.'],
  lake: [['Skyfallen', 'The Quiet Eye', 'Mirror of the Herd', 'Deepcold', 'Still Mother', 'Greybowl', 'Drinkers\' Lake', 'Reedcup', 'The Unblinking', 'Coldhands', 'The Held Breath', 'Longwater', 'Last Light Water', 'Moonbasin'], 'Water with no hurry in it.'],
  waterfall: [['The White Shout', 'Longfall', 'The Thread', 'Skyspill', 'Thunder\'s Hair', 'The Ever-Falling', 'Mistmaker', 'Ropewater', 'The Pour', 'Two Voices', 'The Stair', 'Low Drum', 'Last Step'], 'You heard it for an hour before you believed it.'],
  river: [['The Brown Road', 'Swiftmother', 'Bendwater', 'The Carrier', 'Coldrunner', 'The Old Argument', 'Gravelsong'], 'It is going to the sea, and does not mind company.'],
  volcano: [['The Sleeping Father', 'Smokehorn', 'The Red Throat'], 'It is not a mountain. It is a mouth.'],
  cave: [['Hollow Hand', 'Dripdark', 'The Dry Mouth', 'Keepwarm', 'Echo\'s House', 'Batless Hall'], 'The dark in here is older than the night.'],
  painted_cave: [['Hall of Hands', 'The First Fire', 'Those Before', 'The Speaking Wall', 'The Red Room'], 'Someone stood here, and wanted you to know it.'],
  arch: [['The Open Door', 'Stoneskip', 'Windgate', 'Eye of the Hill'], 'Stone that forgot to fall.'], spire: [['The Finger', 'Lone Tooth', 'Needlestone', 'The Watcher'], 'It has been looking at you since morning.'],
  boneyard: [['The Last Meal', 'Ribfield', 'Where Hills Lie Down', 'The White Ribs'], 'They came here to finish.'], hotspring: [['Warmhands', 'The Kind Water', 'Steambed'], 'The mountain\'s only gentle thought.'], geyser: [['Groundspit', 'The Waiting Breath', 'Old Temper'], 'Count, and it will answer.'],
  obsidian: [['The Black Mirror', 'Glasswound', 'Night-made-Stone'], 'The mountain bled, and it froze.'], nest: [['The Warm Ring', 'Cradle Ground', 'Eggstead'], 'Leave quietly.'], standing_stones: [['The Seven Elders', 'Stoneherd', 'The Circle Nobody Made'], 'Not made. Only waiting.'],
};
/** cairns: what earlier wanderers left, in the order of the painted trail. pos resolved to dry walkable ground near [x,z]. */
export const CAIRNS = [
  { id: 'c0', x: -520, z: 60, title: 'A hand, in red', text: 'Stones stacked by someone. On the top one, a hand in red earth, smaller than yours. Under it: fibre, twisted the way you twist it.', gift: [['cord', 2], ['ochre', 1]] },
  { id: 'c1', x: -330, z: 350, title: 'Fire, drawn', text: 'Scratched on slate: a spiral, and small figures inside it, and long shapes outside it. The long shapes have no eyes drawn. The fire kept them blind.', gift: [['resin', 2], ['tinder', 3]] },
  { id: 'c2', x: 330, z: 640, title: 'The broken spear', text: 'A spear, snapped at the binding. Whoever carried it walked on without it. The footprints under the overhang are set in old mud: two went east. One was very small.', gift: [['flint', 2], ['sinew', 2]] },
  { id: 'c3', x: 1050, z: 940, title: 'The counting stone', text: 'Forty-one scratches. Beside the last, the horned ones, drawn walking toward the flat-topped lands. They were following the herds. Then they were following something else.', gift: [['meat_dried', 3], ['flint', 1]] },
  { id: 'c4', x: 2080, z: 720, title: 'Under the standing lands', text: 'The small hand again, but it has grown. It is almost your size. She drew the standing lands with a door in them.', gift: [['ochre', 2], ['leather', 1]] },
  { id: 'c5', x: 1850, z: -560, title: 'The edge of ash', text: 'A row of black flakes laid out by size, as if to teach. The mountain is drawn with its mouth shut. Next to it, open. Next to it, running figures.', gift: [['obsidian', 1], ['charcoal', 3]] },
  { id: 'c6', x: 1180, z: -260, title: 'The Grey King, first drawing', text: 'It fills the stone, and she has drawn it lame: one leg thinner, a line through the tail. She had watched it a long time. Beneath, seven figures. Beneath that, six.', gift: [['pigment', 1]] },
  { id: 'c7', x: 420, z: -760, title: 'The last cairn', text: 'Only a place cleared for a stone, and a stone beside it, unplaced. She meant someone to finish this. The paint pot is still sealed.', gift: [['pigment', 2], ['charm_bone', 1]] },
];
/** loose arc. test(s) receives the Survival instance. where(s) -> {x,z}|null for an optional marker */
export const OBJECTIVES = [
  { id: 'water', title: 'Find water that moves', hint: 'You can hear it. Kneel and drink where it runs, not where it stands.', done: 'Cold, and it tastes of stone. You will live until tomorrow.' },
  { id: 'hands', title: 'Fill your hands', hint: 'Sticks, cobbles, a pull of long fibre. Look low, near the water and under the trees.', done: 'Your hands are never quite empty again.' },
  { id: 'edge', title: 'Make an edge', hint: 'Strike one stone with another until it bites. (Craft a hand axe.)', done: 'You have a tooth now. You made it.' },
  { id: 'fire', title: 'Bring down a small sun', hint: 'A ring of stones, dry tinder, a drill, and patience. Before the light goes.', done: 'Everything out there just took one step back.' },
  { id: 'night', title: 'Live through the first dark', hint: 'Stay by the fire. Feed it. Do not go to look at the sound.', done: 'The sky is grey, then pink. You did not know it would come back.' },
  { id: 'watch', title: 'Learn one creature well enough to name it', hint: 'Hold still, stay downwind, hold Q and watch what it does. Not what it is. What it does.', done: 'You gave it a name, and it is a little less able to frighten you.' },
  { id: 'hunt', title: 'Take a life, and use all of it', hint: 'A thrown spear, a snare, a fish. Then the knife.', done: 'Red to the elbows. You eat. You are sorry, and you eat.' },
  { id: 'skin', title: 'Wear a second skin', hint: 'Hide, scraped and laced with sinew. The high country is cold.', done: 'The wind has to ask, now.' },
  { id: 'shelter', title: 'Sleep under something you built', hint: 'Branches, fronds, cord. Any roof will do, if it is yours.', done: 'You dreamed of walls.' },
  { id: 'cairn', title: 'Someone was here', hint: 'Stacked stones do not stack themselves. Look where the trees thin.', done: 'You are not the first. You are only the latest.' },
  { id: 'plains', title: 'Walk out into the open', hint: 'East, past the lake, the trees stop. The small red hand went that way.', done: 'So much sky. So many of them.', where: () => ({ x: 960, z: 800 }) },
  { id: 'mesa', title: 'Reach the standing lands', hint: 'Flat-topped, with water falling off them. She drew a door.', done: 'Up here the wind is a different animal.', where: () => ({ x: 2350, z: 1000 }) },
  { id: 'glass', title: 'Take black glass from the mountain', hint: 'North of the plains the ground is black and warm. Go when it is quiet. Leave when it is not.', done: 'The edge of it is finer than your sight.', where: (s) => ({ x: s.ctx.world.volcano.x - 700, z: s.ctx.world.volcano.z + 500 }) },
  { id: 'trail', title: 'Follow the red hands', hint: 'Eight cairns, and walls that speak. Read five.', done: 'She grew up out here. She learned all of it, and she wrote it down for you.' },
  { id: 'paint', title: 'Put what you know on the wall', hint: 'Ochre, fat, ash. A painted cave. Choose something you understand.', done: 'Now it is known, even if you are not here to know it.' },
  { id: 'king', title: 'Face the Grey King', hint: 'With glass and nerve, or with fire, or from downwind for as long as it takes to see it whole. There is more than one way to stop being prey.', done: 'It looked at you for a long moment. Then the world was large again, and you were in it.' },
];
export const EPILOGUE = 'You place the last stone. On it you press your hand, red, beside a smaller one. Then you go down to the water, because it is morning, and there is a great deal here with no name yet.';
export const DREAMS = {
  first: ['You are walking behind someone small. She does not turn round. Her hand is red.', 'The fire is talking to the dark, and the dark is losing.'],
  hungry: ['You are eating and eating. It is only wind.'], cold: ['You are a stone at the bottom of a river, and it is not so bad.'], hurt: ['Something is counting your ribs, quite gently.'],
  any: ['The hills stand up and walk to the water. You are on the back of one. It has always been like this.', 'A name comes to you, for the thing that sleeps under the names. When you wake it is gone.', 'You are very tall. You are eating the top of the world, leaf by leaf.', 'Rain, and every drop has an eye in it, and every eye is curious.', 'You find your own footprints ahead of you.', 'A herd passes through the camp, all night, without a sound, and in the morning there are no tracks.', 'The mountain leans down and asks what you are called. You do not have anything to tell it.', 'She holds up a flat black stone. Your face is in it. It is her face.'],
  tyrant: ['It stands at the edge of the light with its head on one side. It is not hunting. It is trying to remember where it has seen you.'], painted: ['The painted ones come down off the wall, and warm their hands, and are glad of the company.'],
};
export const OMENS = {
  storm: ['The skywings are coming down, all of them. Something is building in the west.', 'The air has gone thick and yellow. Find a roof.'], stampede: ['The ground is humming. Not the mountain. Feet.', 'Every bird went up at once. Get behind something that will not move.'],
  eruption: ['The animals are walking away from the mountain. In a line. Not feeding.', 'A sound under hearing. The water in the gourd shivers.'], migration: ['They have begun to move, all of them, one way. They do not look at you.'], rednight: ['The moon has come up the wrong colour. The hunters have noticed too.'], fog: ['The mist came up out of the ground and closed the door.'], calm: ['Nothing is hunting tonight. You can hear the difference.'],
};
export const SKILLS = {
  foraging: ['Foraging', 'You see what others step on.'], knapping: ['Knapping', 'The stone tells you where to hit it.'], firecraft: ['Firecraft', 'Fire is an animal. You know what it eats.'], craft: ['Handcraft', 'Your fingers have stopped asking.'], hunting: ['Hunting', 'You throw at where it will be.'],
  stealth: ['Stillness', 'You are a kind of weather.'], tracking: ['Tracking', 'The ground remembers, and tells you.'], building: ['Shelter-making', 'You know which branch wants to be a roof.'], butchery: ['Butchery', 'Nothing left for the flies.'], endurance: ['Endurance', 'The next hill is only a hill.'],
};
export const BOONS = { // painting a subject on a cave wall makes its lesson permanent
  tyrant: ['The King\'s Stillness', 'Predators need longer to notice you.', { stealth: .2 }], raptor: ['Sickle Step', 'Sprinting costs less.', { sprint: .25 }], longneck: ['Hill\'s Patience', 'Hunger comes slowly.', { hunger: .25 }], threehorn: ['Thornbrow\'s Shoulder', 'Blows land softer.', { armour: .15 }], duckbill: ['The Low Note', 'You sense further.', { sense: .5 }],
  plateback: ['Sunsail\'s Morning', 'You hold warmth.', { cold: .3 }], clubtail: ['Shut Door', 'Wounds close faster.', { clot: .6 }], skywing: ['Long Glide', 'Falls hurt less, and the wind chills you less.', { fall: .4, wind: .4 }], runner: ['Little Panic', 'Breath returns quickly.', { stamina: .3 }], riverjaw: ['Stillwater', 'You can stay under, and stay warm in water.', { swim: .5 }], fish: ['Fingerfish', 'Thirst comes slowly.', { thirst: .25 }],
  hand: ['The Hand', 'You were here.', { health: .15 }],
};
