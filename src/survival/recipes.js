// Recipes. needs: [[id | 'a|b' (either), n], ...]; tool: {cut|chop|knap: min strength} any carried item will do; at: null | 'fire' | 'tanning' ; time = seconds of work.
// know: ids that must have been handled once before the idea occurs to you (defaults to all needs). out: {id,n} or place: structure id.
export const CATS = [['tools', 'Edges and handles'], ['weapons', 'Reach'], ['fire', 'Fire and food'], ['body', 'Skin and medicine'], ['camp', 'A place to be']];
const R = (id, cat, needs, o = {}) => ({ id, cat, needs, time: 2.5, out: o.place ? null : { id: o.id || id, n: o.n || 1 }, ...o });
const L = [
  // tools
  R('cord', 'tools', [['fiber', 3]], { time: 1.4, skill: 'craft', say: 'Roll it on the thigh, twist it back on itself.' }),
  R('hand_axe', 'tools', [['flint|stone', 2]], { time: 4, skill: 'knapping', sound: 'knap', say: 'One stone teaches the other its shape.' }),
  R('digging_stick', 'tools', [['stick', 2], ['cord', 1]], { time: 2.5, tool: { cut: 1 }, skill: 'craft' }),
  R('flint_knife', 'tools', [['flint', 1], ['stick', 1], ['cord|sinew', 1]], { time: 4, tool: { knap: 1 }, skill: 'knapping', sound: 'knap' }),
  R('hafted_axe', 'tools', [['flint', 2], ['stick', 2], ['cord|sinew', 2], ['resin', 1]], { time: 6, tool: { knap: 1 }, skill: 'knapping', sound: 'knap', say: 'Split the handle, seat the stone, let the resin set.' }),
  R('obsidian_knife', 'tools', [['obsidian', 1], ['bone|stick', 1], ['sinew|cord', 1]], { time: 4, tool: { knap: 1 }, skill: 'knapping', sound: 'knap' }),
  R('fire_drill', 'tools', [['stick', 3], ['cord', 1]], { time: 3, tool: { cut: 1 }, skill: 'craft', say: 'Spindle, bow, board. The rest is stubbornness.' }),
  R('torch', 'tools', [['stick', 1], ['bark|fiber', 2], ['resin|fat', 1]], { time: 2, skill: 'firecraft' }),
  R('gourd', 'tools', [['gourd_fruit', 1], ['cord', 1]], { time: 2.5, tool: { cut: 1 }, skill: 'craft', know: ['gourd_fruit'] }),
  R('clay_pot', 'tools', [['clay', 2]], { time: 8, at: 'fire', skill: 'craft', say: 'Coil it, smooth it, bake it slowly. It rings when it is done.' }),
  // weapons
  R('club', 'weapons', [['branch', 1]], { time: 3, tool: { cut: 1 }, skill: 'craft' }),
  R('spear_wood', 'weapons', [['branch', 1]], { time: 3.5, tool: { cut: 1 }, skill: 'craft' }),
  R('spear_hard', 'weapons', [['spear_wood', 1]], { time: 6, at: 'fire', skill: 'firecraft', say: 'In the coals, not the flame. Turn it. Turn it.' }),
  R('spear_flint', 'weapons', [['branch|spear_wood|spear_hard', 1], ['flint', 1], ['resin', 1], ['sinew|cord', 1]], { time: 6, tool: { knap: 1 }, skill: 'knapping', sound: 'knap' }),
  R('spear_obsidian', 'weapons', [['branch|spear_wood|spear_hard', 1], ['obsidian', 1], ['resin', 1], ['sinew', 1]], { time: 6, tool: { knap: 1 }, skill: 'knapping', sound: 'knap' }),
  R('spear_tooth', 'weapons', [['branch|spear_hard', 1], ['giant_tooth', 1], ['resin', 2], ['sinew', 3], ['leather', 1]], { time: 9, tool: { cut: 2 }, skill: 'knapping' }),
  R('fish_spear', 'weapons', [['branch', 1], ['bone', 2], ['cord|sinew', 1]], { time: 4, tool: { cut: 1 }, skill: 'craft' }),
  R('sling', 'weapons', [['cord', 2], ['hide|leather|bark', 1]], { time: 2.5, skill: 'craft', know: ['cord'] }),
  R('sling_stone', 'weapons', [['stone', 1]], { n: 4, time: 1.5, skill: 'knapping', sound: 'knap' }),
  R('bow', 'weapons', [['branch', 1], ['sinew', 2], ['leather|cord', 1]], { time: 8, tool: { cut: 2 }, skill: 'craft', say: 'Shave the belly, never the back.' }),
  R('arrow_wood', 'weapons', [['stick', 2], ['feather|frond', 1]], { n: 4, time: 3, tool: { cut: 1 }, skill: 'craft', know: ['stick', 'sinew'] }),
  R('arrow_flint', 'weapons', [['stick', 2], ['flint', 1], ['feather', 1], ['resin|sinew', 1]], { n: 4, time: 4, tool: { cut: 1, knap: 1 }, skill: 'knapping', sound: 'knap' }),
  R('arrow_obsidian', 'weapons', [['stick', 2], ['obsidian', 1], ['feather', 1], ['sinew|resin', 1]], { n: 4, time: 4, tool: { cut: 1, knap: 1 }, skill: 'knapping', sound: 'knap' }),
  R('bolas', 'weapons', [['stone', 3], ['cord', 3], ['hide|leather|bark', 1]], { time: 4, skill: 'craft', know: ['cord', 'stone'] }),
  // fire and food (cooking on a fire is also available directly at the fire)
  R('meat_cooked', 'fire', [['meat_raw', 1]], { time: 5, at: 'fire', skill: 'firecraft' }),
  R('fish_cooked', 'fire', [['fish_raw', 1]], { time: 4, at: 'fire', skill: 'firecraft' }),
  R('tuber_roast', 'fire', [['tuber', 1]], { time: 5, at: 'fire', skill: 'firecraft' }),
  R('egg_roast', 'fire', [['egg', 1]], { time: 5, at: 'fire', skill: 'firecraft' }),
  R('gourd_clean', 'fire', [['gourd_raw', 1]], { time: 6, at: 'fire', keep: 'clay_pot', skill: 'firecraft', know: ['gourd_raw', 'clay_pot'], say: 'Bring the river to the fire until it argues.' }),
  R('tinder', 'fire', [['bark|fiber', 1]], { n: 2, time: 1.2, skill: 'firecraft' }),
  R('pigment', 'fire', [['ochre', 1], ['fat|resin', 1], ['charcoal', 1]], { time: 3, skill: 'craft', know: ['ochre', 'charcoal'] }),
  // body
  R('poultice', 'body', [['bitterleaf', 2], ['resin|fat', 1], ['bark|fiber', 1]], { time: 2, skill: 'foraging', know: ['bitterleaf'] }),
  R('leather', 'body', [['hide', 1]], { time: 7, at: 'tanning', tool: { cut: 1 }, skill: 'craft', say: 'Scrape, stretch, smoke. Do not hurry a skin.' }),
  R('hide_wrap', 'body', [['leather|hide', 2], ['sinew|cord', 2]], { time: 6, tool: { cut: 1 }, skill: 'craft' }),
  R('fur_mantle', 'body', [['pelt', 2], ['leather', 1], ['sinew', 2]], { time: 8, tool: { cut: 2 }, skill: 'craft' }),
  R('wading_leggings', 'body', [['leather', 2], ['sinew', 2], ['fat', 1]], { time: 6, tool: { cut: 2 }, skill: 'craft' }),
  R('scent_mud', 'body', [['clay', 1], ['bitterleaf|frond', 2]], { time: 2, skill: 'stealth', know: ['clay'] }),
  R('charm_claw', 'body', [['claw', 1], ['cord|sinew', 1], ['ochre', 1]], { time: 4, skill: 'craft' }),
  R('charm_bone', 'body', [['bone', 1], ['cord|sinew', 1], ['charcoal', 1]], { time: 4, tool: { cut: 2 }, skill: 'craft' }),
  R('charm_tooth', 'body', [['giant_tooth', 1], ['sinew', 1], ['ochre', 1]], { time: 4, skill: 'craft' }),
  // camp (placed in the world; see structures.js)
  R('campfire', 'camp', [['stone', 4], ['stick', 3], ['tinder', 1]], { place: 'campfire', time: 3, skill: 'firecraft', say: 'Stones first, then air, then wood.' }),
  R('lean_to', 'camp', [['branch', 4], ['frond', 6], ['cord', 2]], { place: 'lean_to', time: 7, skill: 'building' }),
  R('thorn_barricade', 'camp', [['thorn', 3], ['stick', 3]], { place: 'thorn_barricade', time: 4, skill: 'building' }),
  R('drying_rack', 'camp', [['stick', 6], ['cord', 2]], { place: 'drying_rack', time: 5, skill: 'building' }),
  R('snare', 'camp', [['cord', 2], ['stick', 2]], { place: 'snare', time: 3, skill: 'hunting' }),
  R('tanning_frame', 'camp', [['branch', 4], ['cord', 3]], { place: 'tanning_frame', time: 5, skill: 'building', know: ['hide', 'cord'] }),
  R('hide_tent', 'camp', [['branch', 6], ['leather', 5], ['cord', 4]], { place: 'hide_tent', time: 11, tool: { cut: 1 }, skill: 'building' }),
  R('signal_fire', 'camp', [['log', 4], ['branch', 4], ['resin', 2], ['tinder', 2]], { place: 'signal_fire', time: 8, skill: 'firecraft' }),
  R('raft', 'camp', [['log', 5], ['cord', 5]], { place: 'raft', time: 11, tool: { chop: 1 }, skill: 'building', say: 'It does not need to be good. It needs to be on top.' }),
];
export const RECIPES = Object.fromEntries(L.map((r) => [r.id, r]));
