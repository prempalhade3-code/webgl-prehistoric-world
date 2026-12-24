// Ecology + behaviour parameters per species. Everything tunable lives here.
// Units: metres, seconds, game hours (1 h = 100 s at a 40 minute day), damage in hp (player has 100).
// hab(c) scores a 16 m cell {forest,moisture,rock,sand,volcanic,swamp,grass,snow (0..1), h, sl (rise/run), dw (m to fresh water)}.
const near = (x, a, b) => x < a ? x / Math.max(a, 1e-3) : x > b ? Math.max(0, 1 - (x - b) / Math.max(b, .15)) : 1;
export const PLAYER = { id: 'human', r: .35, h: 1.8 };
export const SP = {
  longneck: { cls: 0, role: 'herb', color: '#8fb0c8', groups: 4, size: [5, 8], range: 700, water: 650, diet: 'tree', hp: 2600, mass: 24000, walk: 1.5, trot: 2.6, run: 5.2, turn: .35, r: 2.3, len: 24, hip: 4.8, eye: 9, reach: 9, turnR: 7,
    hab: (c) => c.sl > .3 ? 0 : near(c.forest, .18, .6) * (.4 + .6 * near(c.dw, 0, 450)) * (1 - c.volcanic) * (c.h < 260 ? 1 : .25), spread: 24, sight: 170, fov: 300, hear: .8, smell: .8,
    hunger: .055, eat: .125, thirst: .04, night: .15, crep: .1, def: 'stomp', notice: 60, warn: 22, charge: 11, fid: 0, nerve: .95, births: .010, life: 160, shy: .1,
    atk: { stomp: { act: 'stomp', reach: 4.2, fwd: 3.5, dmg: 420, pdmg: 92, cd: 5, kind: 'stomp', arc: 0 }, tail: { act: 'tailswipe', reach: 6, fwd: -10, dmg: 140, pdmg: 48, cd: 4, kind: 'tail', arc: 3.14 } } },
  threehorn: { cls: 0, role: 'herb', color: '#d8a35c', groups: 6, size: [6, 11], range: 620, water: 560, diet: 'graze', hp: 900, mass: 7000, walk: 1.35, trot: 3.4, run: 9, turn: .8, r: 1.45, len: 7.5, hip: 2.3, eye: 2.1, reach: 1.8, turnR: 3,
    hab: (c) => c.sl > .34 ? 0 : (c.grass * 1.1 + near(c.forest, .1, .35) * .35) * (.4 + .6 * near(c.dw, 0, 420)) * (1 - c.volcanic) * (1 - c.sand * .6), spread: 17, sight: 95, fov: 250, hear: .9, smell: 1.1,
    hunger: .06, eat: .13, thirst: .05, night: .1, crep: .15, def: 'circle', notice: 48, warn: 26, charge: 15, fid: 0, nerve: .85, births: .016, life: 120, shy: .3,
    atk: { gore: { act: 'charge', reach: 2.6, fwd: 3.4, dmg: 300, pdmg: 68, cd: 7, kind: 'gore', arc: 0, dash: 9 } } },
  duckbill: { cls: 0, role: 'herb', color: '#7fbf7a', groups: 7, size: [8, 14], range: 680, water: 420, diet: 'both', hp: 420, mass: 3600, walk: 1.5, trot: 4, run: 11.2, turn: 1.1, r: 1.25, len: 9, hip: 2.7, eye: 3.3, reach: 4, turnR: 3,
    hab: (c) => c.sl > .36 ? 0 : (.35 + .65 * near(c.dw, 0, 260)) * near(c.forest, .1, .62) * (1 - c.volcanic) * (c.h < 420 ? 1 : .4), spread: 18, sight: 175, fov: 320, hear: 1.25, smell: 1.1,
    hunger: .065, eat: .14, thirst: .055, night: .1, crep: .35, def: 'flee', notice: 85, warn: 0, charge: 0, fid: 34, nerve: .35, births: .026, life: 80, shy: .5,
    atk: { tail: { act: 'tailswipe', reach: 2.6, fwd: -4, dmg: 45, pdmg: 24, cd: 4, kind: 'tail', arc: 3.14 } } },
  plateback: { cls: 0, role: 'herb', color: '#c77f5a', groups: 8, size: [2, 4], range: 430, water: 480, diet: 'both', hp: 600, mass: 4500, walk: 1.05, trot: 2, run: 5.4, turn: .9, r: 1.35, len: 7.5, hip: 2.6, eye: 1.4, reach: 1.4, turnR: 2.6,
    hab: (c) => c.sl > .36 ? 0 : near(c.forest, .3, .8) * (.5 + .5 * near(c.dw, 0, 380)) * (1 - c.volcanic) * (c.h < 420 ? 1 : .5), spread: 12, sight: 70, fov: 270, hear: .8, smell: 1,
    hunger: .055, eat: .125, thirst: .045, night: .12, crep: .2, def: 'tail', notice: 36, warn: 17, charge: 9, fid: 0, nerve: .75, births: .02, life: 110, shy: .35,
    atk: { spikes: { act: 'tailswipe', reach: 2.9, fwd: -4.3, dmg: 260, pdmg: 58, cd: 3.4, kind: 'spikes', arc: 3.14 } } },
  clubtail: { cls: 1, role: 'herb', color: '#a99c86', groups: 11, size: [1, 2], range: 360, water: 520, diet: 'graze', hp: 560, mass: 5200, walk: .95, trot: 1.8, run: 4.6, turn: .8, r: 1.3, len: 6.5, hip: 1.5, eye: 1.1, reach: 1, turnR: 2.4,
    hab: (c) => c.sl > .45 ? 0 : (near(c.forest, .15, .55) * .8 + c.grass * .3) * (.55 + .45 * near(c.dw, 0, 420)) * (1 - c.volcanic * .7) * (c.h < 700 ? 1 : .4), spread: 9, sight: 55, fov: 240, hear: .75, smell: 1.2,
    hunger: .05, eat: .12, thirst: .04, night: .35, crep: .4, def: 'club', notice: 30, warn: 15, charge: 7.5, fid: 0, nerve: .92, births: .016, life: 130, shy: .25,
    atk: { club: { act: 'tailswipe', reach: 2.7, fwd: -3.6, dmg: 340, pdmg: 74, cd: 3, kind: 'club', arc: 3.14 } } },
  runner: { cls: 1, role: 'herb', color: '#d9d27a', groups: 10, size: [6, 11], range: 460, water: 460, diet: 'graze', hp: 32, mass: 25, walk: 1.5, trot: 4.5, run: 14, turn: 3.6, r: .3, len: 2.2, hip: .8, eye: 1.15, reach: .6, turnR: .8,
    hab: (c) => c.sl > .5 ? 0 : (c.grass * .8 + near(c.forest, .1, .5) * .55 + c.sand * .25) * (.5 + .5 * near(c.dw, 0, 350)) * (1 - c.volcanic * .8), spread: 10, sight: 110, fov: 330, hear: 1.3, smell: .8,
    hunger: .085, eat: .2, thirst: .06, night: .05, crep: .4, def: 'flee', notice: 60, warn: 0, charge: 0, fid: 24, nerve: .15, births: .06, life: 35, shy: .7, atk: {} },
  raptor: { cls: 1, role: 'pred', color: '#e2604a', groups: 7, size: [3, 6], range: 900, water: 700, diet: 'meat', hp: 95, mass: 70, walk: 1.7, trot: 4.6, run: 12.2, turn: 3, r: .42, len: 3.4, hip: 1.05, eye: 1.55, reach: 1, turnR: 1,
    hab: (c) => c.sl > .55 ? 0 : near(c.forest, .25, .8) * (.5 + .5 * near(c.dw, 0, 500)) * (1 - c.volcanic * .6) * (c.h < 700 ? 1 : .3), spread: 8, sight: 125, fov: 230, hear: 1.3, smell: 1.4,
    hunger: .042, eat: 1.5, meal: 14, thirst: .035, night: .45, crep: 1, def: 'flee', notice: 70, warn: 0, charge: 0, fid: 9, nerve: .55, births: .02, life: 60, shy: .4, wade: 1.0, stamina: 17, fireFear: 1, pack: true,
    prey: { runner: 1, duckbill: .75, threehorn: .28, plateback: .3, longneck: .12, clubtail: .1, human: .55 }, success: .32,
    atk: { bite: { act: 'bite', reach: 1.35, fwd: 1.3, dmg: 16, pdmg: 11, cd: 1.7, kind: 'bite', arc: 0, bleed: 1.6 }, lunge: { act: 'lunge', reach: 1.7, fwd: 1.5, dmg: 26, pdmg: 17, cd: 4, kind: 'claw', arc: 0, bleed: 3, min: 2.4, max: 5.5, dash: 9 } } },
  tyrant: { cls: 0, role: 'pred', color: '#ff2f2f', groups: 5, size: [1, 2], range: 1300, water: 900, diet: 'meat', hp: 1300, mass: 8200, walk: 1.9, trot: 4, run: 8.4, turn: .75, r: 1.5, len: 12.5, hip: 3.6, eye: 5, reach: 2.6, turnR: 4,
    hab: (c) => c.sl > .4 ? 0 : (near(c.forest, .15, .6) * .7 + c.grass * .6) * (1 - c.volcanic * .7) * (c.h < 500 ? 1 : .3), spread: 14, sight: 210, fov: 200, hear: 1.1, smell: 1.8,
    hunger: .03, eat: .9, meal: 330, thirst: .03, night: .3, crep: .9, def: 'fight', notice: 110, warn: 55, charge: 30, fid: 0, nerve: 1, births: .008, life: 150, shy: .2, wade: 2.6, stamina: 32, fireFear: .7,
    prey: { duckbill: 1, threehorn: .5, plateback: .55, longneck: .22, runner: .1, clubtail: .16, raptor: .05, human: .4 }, success: .34,
    atk: { bite: { act: 'bite', reach: 2.5, fwd: 4.6, dmg: 190, pdmg: 62, cd: 2.6, kind: 'bite', arc: 0, bleed: 5 } } },
  riverjaw: { cls: 1, role: 'pred', color: '#4f8f7a', groups: 17, size: [1, 2], range: 160, water: 60, diet: 'meat', hp: 460, mass: 1600, walk: .7, trot: 1.4, run: 4.8, swim: 1.1, burst: 9, turn: 1.6, r: .75, len: 8, hip: .55, eye: .7, reach: 1, turnR: 2, aquatic: true,
    hab: (c) => c.sl > .4 || c.dw > 40 || c.h > 330 ? 0 : (.4 + c.moisture * .4 + c.swamp * .6), spread: 14, sight: 45, fov: 280, hear: 1, smell: 1.2,
    hunger: .02, eat: 1.1, meal: 90, thirst: 0, night: .7, crep: 1, def: 'fight', notice: 24, warn: 9, charge: 5, fid: 0, nerve: .85, births: .01, life: 160, shy: .1, stamina: 5, fireFear: .8,
    prey: { duckbill: .8, runner: .9, threehorn: .35, raptor: .5, plateback: .3, human: .9, clubtail: .1 }, success: .22,
    atk: { bite: { act: 'lunge', reach: 2.2, fwd: 3.2, dmg: 180, pdmg: 52, cd: 3, kind: 'jaws', arc: 0, bleed: 4, min: 0, max: 7, dash: 10 } } },
  skywing: { cls: 1, role: 'scav', color: '#e8e4d8', groups: 7, size: [3, 6], range: 1500, water: 1e9, diet: 'meat', hp: 110, mass: 60, walk: .9, trot: 1.6, run: 3, fly: 13, turn: .9, r: .7, len: 4, hip: 1.1, eye: 2.4, reach: 1.6, turnR: 1.5, flyer: true,
    hab: (c) => c.dw > 700 ? 0 : (c.rock * .8 + c.sand * .5 + Math.min(c.sl, 1.2) * .6) * (c.h < 700 ? 1 : .4), spread: 14, sight: 700, fov: 320, hear: .8, smell: .7,
    hunger: .05, eat: 1.6, meal: 9, thirst: .01, night: .02, crep: .5, def: 'flee', notice: 45, warn: 0, charge: 0, fid: 22, nerve: .3, births: .018, life: 90, shy: .5,
    prey: { fish: 1 }, atk: { peck: { act: 'bite', reach: 1.6, fwd: 1.8, dmg: 14, pdmg: 9, cd: 2.5, kind: 'peck', arc: 0 } } },
  fish: { cls: 1, role: 'fish', color: '#5a86c8', groups: 34, size: [5, 9], range: 60, water: 20, diet: 'none', hp: 5, mass: 4, walk: .5, trot: 1.2, run: 4, turn: 4, r: .12, len: .7, hip: .1, eye: 0, reach: 0, turnR: .3, aquatic: true,
    hab: (c) => c.dw > 24 || c.h > 460 ? 0 : 1, spread: 3.2, sight: 9, fov: 330, hear: .6, smell: 0, hunger: .02, eat: .1, thirst: 0, night: .5, crep: 1, def: 'flee', notice: 7, warn: 0, charge: 0, fid: 4.5, nerve: .1, births: .12, life: 30, shy: 1, atk: {} },
};
export const IDS = Object.keys(SP); IDS.forEach((k, i) => { SP[k].id = k; SP[k].index = i; });
// carcass yields for a full-grown animal, in item units
export const YIELD = { longneck: [40, 14, 16, 4, 12], threehorn: [18, 7, 9, 5, 5], duckbill: [14, 6, 7, 2, 4], plateback: [13, 6, 9, 4, 4], clubtail: [11, 4, 10, 2, 4], runner: [2, 1, 1, 0, 1], raptor: [3, 2, 2, 6, 2], tyrant: [22, 9, 11, 14, 7], riverjaw: [8, 5, 4, 10, 3], skywing: [2, 2, 3, 1, 2], fish: [1, 0, 0, 0, 0] };
// damage multipliers by body part [head, body, leg, tail]; armour of clubtail/threehorn etc. is expressed here
export const PART = { longneck: [2.2, .6, .7, .4], threehorn: [.45, 1, .8, .6], duckbill: [2, 1, .8, .5], plateback: [2.4, .7, .8, .4], clubtail: [1.6, .28, .7, .25], runner: [2, 1.3, 1, .7], raptor: [2, 1, .8, .6], tyrant: [1.35, .85, .8, .45], riverjaw: [1.3, .7, .8, .5], skywing: [2, 1.2, 1, .8], fish: [1, 1, 1, 1] };
export const partIndex = { head: 0, body: 1, leg: 2, tail: 3 };
/** adult size factor by age (days) and sex; hatchlings are small and grow visibly over ~10 days */
export const growth = (sp, age) => { const t = Math.min(1, age / (sp.life * .12 + 2)); return .28 + .72 * Math.sqrt(t) * (1.6 - .6 * Math.sqrt(t)); };
// every behaviour that is measured by the time-budget statistics
export const ACTS = ['graze', 'browse', 'drink', 'bathe', 'rest', 'sleep', 'social', 'play', 'sentinel', 'travel', 'alert', 'flee', 'defend', 'patrol', 'stalk', 'chase', 'attack', 'feed', 'guard', 'soar', 'lurk', 'shelter', 'nest', 'swim'];
export const ACTI = Object.fromEntries(ACTS.map((a, i) => [a, i]));
