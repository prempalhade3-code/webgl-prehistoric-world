// Roster: proportions of the stand-in bodies (metres, y up, facing +Z, left = +X) and motion character of every species.
// Stations are [y, z, halfWidth, halfHeight]. Legs are [x, y, z, radius] at hip, knee, ankle, toe joint, toe tip. When assets/creatures/<id>.json exists its fields
// override `spec`; the `move` tuning below always applies.
// move: walk/trot/run speeds m/s; accel m/s2; turn rad/s; stride = coefficient k in lambda = k h Fr^.3; duty/off per gait keyed by speed; lift, width (track narrowing), bob, sway, roll, yaw, pitch in units of hip height / rad
const G = { // quadruped footfall patterns [LH, LF, RH, RF] as touch-down phase
  walk: [0, .24, .5, .74], amble: [0, .19, .5, .69], trot: [0, .5, .5, 1], gallop: [0, .5, .12, .64], couplet: [0, .4, .5, .9],
};
export const SPECIES = {
  tyrant: {
    spec: { id: 'tyrant', length: 12.5, hipHeight: 3.6, shoulderHeight: 3.3, mass: 8200, biped: true, walkSpeed: 2.1, trotSpeed: 4.2, runSpeed: 8.2, turnRate: .75, eyeHeight: 4.7, bodyRadius: 1.15, predator: 1 },
    move: { accel: 1.7, brake: 2.6, stride: 2.55, gaits: [[0, [0, .5], .66], [2.1, [0, .5], .62], [4.2, [0, .5], .5], [8.2, [0, .5], .36]], lift: [.1, .2], width: .66, bob: [.028, -.02], sway: .072, roll: .066, yaw: .12, pitch: .018, fold: [.62, 1.05], tailAmp: .11, tailW: [3.2, 1.5], lean: .05, neckW: 5, chan: 7 },
    body: { spine: [[3.42, 0, .62, .86], [3.46, .7, .74, .96], [3.44, 1.4, .84, 1.06], [3.5, 2.05, .74, .98]], neck: [[3.74, 2.6, .52, .72], [4.08, 3.0, .44, .58], [4.42, 3.28, .42, .52]], head: [4.62, 3.55], snout: [4.36, 4.98], headW: .4, headH: .46, jawH: .2,
      tail: [[3.4, -.75, .52, .72], [3.36, -1.65, .42, .58], [3.36, -2.55, .34, .46], [3.4, -3.45, .27, .36], [3.46, -4.35, .2, .27], [3.52, -5.25, .14, .19], [3.58, -6.2, .085, .11]], tailTip: [3.62, -7.2],
      hind: [[.45, 3.28, 0, .6], [.5, 2.3, .72, .36], [.5, 1.16, .16, .17], [.5, .2, .36, .15], [.52, .05, 1.02, .05]], fore: [[.52, 2.92, 1.98, .14], [.58, 2.62, 1.82, .085], [.54, 2.46, 2.06, .055], [.52, 2.42, 2.14, .04], [.5, 2.34, 2.26, .02]], tint: [[.085, .062, .04], [.2, .165, .115], [.03, .024, .02]], pat: 1 },
  },
  raptor: {
    spec: { id: 'raptor', length: 3.4, hipHeight: 1.05, shoulderHeight: 1.05, mass: 75, biped: true, walkSpeed: 1.4, trotSpeed: 4, runSpeed: 11.5, turnRate: 3.2, eyeHeight: 1.62, bodyRadius: .3, predator: 1, arms: 'wing' },
    move: { accel: 7, brake: 9, stride: 2.4, gaits: [[0, [0, .5], .66], [1.4, [0, .5], .6], [4, [0, .5], .44], [11.5, [0, .5], .3]], lift: [.14, .34], width: .55, bob: [.02, -.05], sway: .03, roll: .05, yaw: .1, pitch: .03, fold: [.7, 1.35], tailAmp: .05, tailW: [9, 6], tailStiff: 1, lean: .035, neckW: 13, chan: 15, headBob: .5 },
    body: { spine: [[1.02, 0, .13, .17], [1.05, .2, .155, .19], [1.07, .42, .16, .2], [1.1, .6, .125, .17]], neck: [[1.17, .71, .08, .1], [1.29, .81, .062, .075], [1.41, .87, .055, .065], [1.52, .91, .052, .06]], head: [1.59, .96], snout: [1.52, 1.27], headW: .06, headH: .07, jawH: .026,
      tail: [[1.01, -.22, .1, .13], [1.01, -.5, .065, .085], [1.03, -.8, .045, .055], [1.05, -1.1, .034, .04], [1.07, -1.42, .026, .03], [1.09, -1.74, .018, .02]], tailTip: [1.11, -2.1],
      hind: [[.12, .98, 0, .15], [.135, .71, .2, .085], [.13, .385, -.02, .035], [.13, .05, .075, .03], [.13, .015, .27, .012]], fore: [[.12, .97, .56, .045], [.17, .8, .42, .03], [.16, .82, .67, .02], [.15, .74, .76, .014], [.14, .64, .84, .006]], tint: [[.075, .05, .03], [.24, .19, .13], [.025, .02, .02]], pat: 2 },
  },
  longneck: {
    spec: { id: 'longneck', length: 24, hipHeight: 4.8, shoulderHeight: 4.9, mass: 32000, biped: false, walkSpeed: 1.35, trotSpeed: 2.3, runSpeed: 3.9, turnRate: .28, eyeHeight: 9.4, bodyRadius: 1.9 },
    move: { accel: .6, brake: .9, stance: .62, stride: 1.8, gaits: [[0, G.walk, .72], [1.35, G.walk, .7], [2.3, G.amble, .63], [3.9, G.amble, .53]], lift: [.075, .13], width: .78, bob: [.013, .015], sway: .042, roll: .04, yaw: .065, pitch: .006, fold: [.3, .5], foldF: [.45, .75], tailAmp: .1, tailW: [1.5, .8], lean: .02, neckW: 1.7, chan: 3 },
    body: { spine: [[4.75, 0, 1.15, 1.35], [4.8, 1, 1.4, 1.6], [4.72, 2, 1.52, 1.72], [4.72, 3, 1.42, 1.62], [4.85, 3.9, 1.1, 1.38]], neck: [[5.25, 4.75, .74, .98], [5.8, 5.6, .55, .72], [6.4, 6.4, .45, .56], [7.0, 7.15, .39, .47], [7.6, 7.85, .34, .41], [8.15, 8.5, .31, .37], [8.65, 9.1, .29, .33], [9.08, 9.66, .27, .3]], head: [9.38, 10.1], snout: [9.16, 10.86], headW: .22, headH: .24, jawH: .09,
      tail: [[4.6, -1.25, .8, 1.02], [4.35, -2.5, .6, .8], [4.05, -3.7, .46, .62], [3.75, -4.9, .35, .48], [3.48, -6.1, .27, .37], [3.26, -7.3, .2, .27], [3.1, -8.5, .15, .19], [3.0, -9.8, .1, .12], [2.98, -11.2, .06, .07]], tailTip: [3.02, -12.8],
      hind: [[.9, 4.4, -.05, .85], [.95, 2.7, .36, .5], [.95, .95, -.08, .32], [.95, .22, .12, .34], [.97, .1, .6, .24]], fore: [[1.0, 4.1, 3.85, .6], [1.02, 2.62, 3.55, .38], [1.0, 1.18, 3.82, .27], [1.0, .2, 3.88, .29], [1.0, .1, 4.2, .24]], tint: [[.1, .088, .072], [.18, .16, .13], [.05, .045, .04]], pat: 0 },
  },
  threehorn: {
    spec: { id: 'threehorn', length: 7.5, hipHeight: 2.3, shoulderHeight: 2.1, mass: 7000, biped: false, walkSpeed: 1.4, trotSpeed: 3.6, runSpeed: 8.6, turnRate: .8, eyeHeight: 1.95, bodyRadius: 1.05 },
    move: { accel: 2.4, brake: 3, stride: 1.9, gaits: [[0, G.walk, .7], [1.4, G.walk, .66], [3.6, G.trot, .5], [6, G.trot, .45], [8.6, G.gallop, .4]], lift: [.09, .17], width: .8, bob: [.016, -.024], sway: .036, roll: .046, yaw: .075, pitch: .012, fold: [.42, .85], foldF: [.6, 1.15], tailAmp: .1, tailW: [4, 2.4], lean: .03, neckW: 5, chan: 7 },
    body: { spine: [[2.02, 0, .72, .82], [2.1, .6, .9, .98], [2.05, 1.2, .95, 1.02], [1.95, 1.75, .8, .92]], neck: [[1.9, 2.15, .55, .68], [1.88, 2.45, .45, .56]], head: [1.86, 2.72], snout: [1.32, 4.02], headW: .36, headH: .42, jawH: .17, frill: 1, horns: 1,
      tail: [[1.86, -.65, .5, .58], [1.66, -1.2, .34, .4], [1.42, -1.75, .24, .28], [1.2, -2.3, .16, .18], [1.02, -2.85, .09, .1]], tailTip: [.92, -3.45],
      hind: [[.5, 1.95, 0, .5], [.56, 1.2, .38, .3], [.54, .52, -.06, .165], [.54, .14, .08, .17], [.55, .06, .4, .1]], fore: [[.6, 1.55, 1.9, .34], [.7, .98, 1.62, .21], [.62, .44, 1.84, .14], [.62, .12, 1.9, .15], [.62, .05, 2.14, .09]], tint: [[.105, .08, .055], [.2, .165, .12], [.05, .035, .028]], pat: 1 },
  },
  duckbill: {
    spec: { id: 'duckbill', length: 9, hipHeight: 2.7, shoulderHeight: 2.2, mass: 3500, biped: false, walkSpeed: 1.6, trotSpeed: 4.2, runSpeed: 9.6, turnRate: 1, eyeHeight: 3.35, bodyRadius: .8 },
    move: { accel: 2.6, brake: 3.4, stance: .85, stride: 1.8, gaits: [[0, G.walk, .68], [1.6, G.walk, .64], [4.2, G.trot, .48], [6.8, G.trot, .43], [9.6, G.gallop, .36]], lift: [.09, .22], width: .7, bob: [.014, -.028], sway: .03, roll: .035, yaw: .08, pitch: .015, fold: [.55, 1.05], foldF: [.6, 1.1], tailAmp: .07, tailW: [4.4, 3], tailStiff: .6, lean: .03, neckW: 5.5, chan: 7.5 },
    body: { spine: [[2.52, 0, .5, .74], [2.52, .7, .6, .86], [2.4, 1.4, .62, .88], [2.24, 1.98, .46, .7]], neck: [[2.26, 2.4, .3, .45], [2.46, 2.8, .23, .32], [2.78, 3.12, .2, .26]], head: [3.1, 3.36], snout: [2.86, 4.22], headW: .17, headH: .24, jawH: .09, crest: 1,
      tail: [[2.46, -.7, .4, .62], [2.42, -1.45, .28, .52], [2.4, -2.2, .2, .44], [2.38, -2.95, .14, .35], [2.36, -3.7, .09, .25], [2.34, -4.4, .05, .14]], tailTip: [2.32, -5.0],
      hind: [[.38, 2.42, 0, .5], [.44, 1.6, .52, .28], [.42, .82, .04, .13], [.42, .15, .26, .13], [.42, .05, .74, .06]], fore: [[.4, 1.9, 2.05, .2], [.46, 1.35, 1.78, .12], [.42, .68, 2.0, .075], [.42, .13, 2.1, .07], [.42, .04, 2.28, .04]], tint: [[.12, .088, .05], [.3, .245, .17], [.045, .035, .028]], pat: 2 },
  },
  plateback: {
    spec: { id: 'plateback', length: 7.5, hipHeight: 2.6, shoulderHeight: 1.7, mass: 4200, biped: false, walkSpeed: 1.15, trotSpeed: 2.2, runSpeed: 4.4, turnRate: .7, eyeHeight: 1.6, bodyRadius: .95 },
    move: { accel: 1.4, brake: 2.2, stride: 1.55, gaits: [[0, G.walk, .72], [1.15, G.walk, .68], [2.2, G.amble, .6], [4.4, G.amble, .5]], lift: [.08, .13], width: .8, bob: [.012, .012], sway: .03, roll: .04, yaw: .06, pitch: .01, fold: [.4, .7], foldF: [.55, .95], tailAmp: .13, tailW: [4, 2.6], lean: .02, neckW: 5, chan: 6 },
    body: { spine: [[2.32, 0, .66, .84], [2.3, .6, .78, .96], [2.08, 1.2, .74, .9], [1.76, 1.75, .55, .68]], neck: [[1.56, 2.15, .3, .38], [1.48, 2.5, .21, .26]], head: [1.46, 2.82], snout: [1.3, 3.34], headW: .125, headH: .14, jawH: .06, plates: 1,
      tail: [[2.24, -.65, .45, .58], [2.14, -1.25, .3, .4], [2.06, -1.85, .22, .29], [2.0, -2.45, .15, .2], [1.97, -3.05, .1, .13], [1.95, -3.6, .07, .08]], tailTip: [1.94, -4.1], thagomizer: 1,
      hind: [[.45, 2.2, 0, .5], [.52, 1.35, .34, .28], [.5, .54, -.02, .15], [.5, .14, .12, .16], [.5, .05, .42, .1]], fore: [[.45, 1.4, 1.75, .28], [.56, .86, 1.52, .17], [.48, .38, 1.7, .12], [.48, .11, 1.75, .13], [.48, .05, 1.96, .08]], tint: [[.09, .085, .05], [.2, .17, .11], [.13, .05, .025]], pat: 2 },
  },
  clubtail: {
    spec: { id: 'clubtail', length: 6.5, hipHeight: 1.5, shoulderHeight: 1.35, mass: 4800, biped: false, walkSpeed: 1, trotSpeed: 1.9, runSpeed: 3.4, turnRate: .75, eyeHeight: 1.15, bodyRadius: 1.0 },
    move: { accel: 1.4, brake: 2.4, stride: 1.95, gaits: [[0, G.walk, .72], [1, G.walk, .68], [1.9, G.amble, .6], [3.4, G.trot, .5]], lift: [.1, .16], width: .88, bob: [.012, -.015], sway: .035, roll: .045, yaw: .07, pitch: .01, fold: [.45, .75], foldF: [.6, 1], tailAmp: .1, tailW: [4, 3.2], tailStiff: .5, lean: .02, neckW: 5, chan: 6 },
    body: { spine: [[1.3, 0, .84, .62], [1.34, .6, 1.02, .7], [1.32, 1.2, 1.04, .7], [1.22, 1.72, .84, .6]], neck: [[1.1, 2.1, .48, .38], [1.04, 2.36, .36, .3]], head: [1.02, 2.58], snout: [.84, 3.12], headW: .27, headH: .19, jawH: .08, armor: 1,
      tail: [[1.22, -.6, .52, .42], [1.12, -1.1, .32, .28], [1.04, -1.6, .2, .19], [1.0, -2.1, .14, .13], [.98, -2.6, .115, .1], [.97, -3.0, .11, .1]], tailTip: [.96, -3.42], club: 1,
      hind: [[.58, 1.22, 0, .36], [.64, .78, .26, .22], [.62, .36, -.02, .13], [.62, .1, .08, .14], [.63, .04, .34, .08]], fore: [[.62, 1.02, 1.64, .27], [.74, .64, 1.42, .18], [.66, .3, 1.58, .12], [.66, .09, 1.63, .125], [.67, .04, 1.84, .07]], tint: [[.11, .092, .066], [.17, .145, .1], [.22, .19, .145]], pat: 0 },
  },
  skywing: {
    spec: { id: 'skywing', length: 4.2, hipHeight: 1.35, shoulderHeight: 1.75, mass: 110, biped: false, walkSpeed: 1.1, trotSpeed: 2.6, runSpeed: 4.4, flySpeed: 14, turnRate: 1.6, eyeHeight: 2.9, bodyRadius: .5, flyer: true, span: 8 },
    move: { accel: 3, brake: 4, stride: 2.3, gaits: [[0, G.couplet, .66], [1.1, G.couplet, .62], [4.4, G.trot, .46]], lift: [.12, .22], width: .8, bob: [.012, -.02], sway: .03, roll: .04, yaw: .07, pitch: .02, fold: [.6, 1.1], foldF: [.3, .5], tailAmp: .05, tailW: [8, 8], lean: .02, neckW: 7, chan: 9 },
    body: { spine: [[1.42, 0, .14, .15], [1.56, .24, .2, .22], [1.7, .48, .2, .23]], neck: [[1.86, .68, .095, .11], [2.12, .86, .07, .08], [2.4, 1.02, .062, .07], [2.66, 1.18, .06, .066]], head: [2.86, 1.34], snout: [2.5, 2.6], headW: .085, headH: .12, jawH: .04, beak: 1, crest: 2,
      tail: [[1.36, -.14, .06, .06]], tailTip: [1.3, -.34],
      hind: [[.13, 1.38, 0, .08], [.17, .88, .24, .045], [.17, .32, -.04, .022], [.17, .035, .06, .022], [.17, .01, .22, .01]],
      wing: [[.2, 1.7, .5, .075], [.42, 1.38, .12, .055], [.5, .06, .62, .035], [.5, 1.95, -.6, .024], [.44, 3.1, -2.05, .006]], tint: [[.12, .1, .08], [.36, .33, .28], [.24, .07, .03]], pat: 0 },
  },
  runner: {
    spec: { id: 'runner', length: 2.2, hipHeight: .8, shoulderHeight: .8, mass: 22, biped: true, walkSpeed: 1.2, trotSpeed: 4, runSpeed: 13, turnRate: 4.5, eyeHeight: 1.3, bodyRadius: .2 },
    move: { accel: 9, brake: 11, stride: 2.5, gaits: [[0, [0, .5], .65], [1.2, [0, .5], .58], [4, [0, .5], .4], [13, [0, .5], .27]], lift: [.16, .4], width: .5, bob: [.022, -.06], sway: .025, roll: .05, yaw: .1, pitch: .03, fold: [.75, 1.5], tailAmp: .06, tailW: [11, 7], tailStiff: .8, lean: .03, neckW: 16, chan: 17, headBob: 1 },
    body: { spine: [[.79, 0, .095, .125], [.8, .15, .115, .14], [.8, .3, .115, .14], [.81, .42, .085, .115]], neck: [[.86, .5, .052, .065], [.96, .57, .036, .042], [1.07, .61, .031, .036], [1.17, .64, .029, .033]], head: [1.24, .675], snout: [1.2, .86], headW: .034, headH: .04, jawH: .014,
      tail: [[.79, -.16, .07, .09], [.79, -.36, .044, .055], [.8, -.57, .031, .037], [.81, -.78, .023, .026], [.82, -.99, .016, .018]], tailTip: [.83, -1.24],
      hind: [[.085, .76, 0, .115], [.095, .55, .155, .058], [.09, .315, -.03, .022], [.09, .035, .045, .02], [.09, .01, .19, .008]], fore: [[.08, .73, .4, .024], [.105, .64, .33, .016], [.1, .6, .45, .011], [.1, .56, .5, .008], [.1, .52, .54, .004]], tint: [[.13, .1, .058], [.36, .3, .22], [.035, .028, .024]], pat: 2 },
  },
  riverjaw: {
    spec: { id: 'riverjaw', length: 8, hipHeight: .72, shoulderHeight: .68, mass: 1900, biped: false, walkSpeed: .7, trotSpeed: 1.4, runSpeed: 4.2, swimSpeed: 3.2, turnRate: .8, eyeHeight: .85, bodyRadius: .6, predator: 1, swimmer: true },
    move: { accel: 2.2, brake: 2.6, stride: 2.9, gaits: [[0, G.couplet, .72], [.7, G.couplet, .68], [1.4, G.trot, .58], [4.2, G.trot, .46]], lift: [.2, .3], width: 1, bob: [.02, .02], sway: .03, roll: .05, yaw: .2, pitch: .01, fold: [.5, .8], foldF: [.5, .8], tailAmp: .28, tailW: [4, 2.4], lean: .01, neckW: 5, chan: 7, undulate: .17 },
    body: { spine: [[.6, 0, .46, .33], [.62, .7, .58, .38], [.62, 1.4, .6, .38], [.6, 2.0, .48, .34]], neck: [[.6, 2.32, .38, .29]], head: [.62, 2.6], snout: [.47, 3.82], headW: .29, headH: .15, jawH: .09, croc: 1,
      tail: [[.58, -.62, .37, .31], [.52, -1.25, .26, .27], [.46, -1.88, .18, .24], [.4, -2.5, .12, .21], [.34, -3.1, .075, .18], [.28, -3.7, .04, .13]], tailTip: [.24, -4.25],
      hind: [[.36, .5, 0, .2], [.68, .56, .26, .125], [.72, .27, -.08, .075], [.74, .06, .06, .06], [.76, .02, .32, .03]], fore: [[.38, .46, 1.92, .15], [.62, .46, 1.68, .09], [.64, .22, 1.9, .06], [.65, .05, 1.98, .05], [.67, .02, 2.18, .025]], tint: [[.055, .055, .035], [.22, .2, .13], [.028, .028, .02]], pat: 1 },
  },
  fish: {
    spec: { id: 'fish', length: .7, hipHeight: .1, shoulderHeight: .1, mass: 4, biped: false, walkSpeed: .5, trotSpeed: 1.2, runSpeed: 3.4, swimSpeed: 3.4, turnRate: 4, eyeHeight: 0, bodyRadius: .1, fish: true, swimmer: true },
    move: { accel: 4, brake: 3, stride: 1, gaits: [[0, [], .5]], lift: [0, 0], width: 1, bob: [0, 0], sway: 0, roll: 0, yaw: 0, pitch: 0, fold: [0, 0], tailAmp: .4, tailW: [12, 9], lean: 0, neckW: 12, chan: 12 },
    body: { spine: [[0, 0, .05, .085], [.003, .08, .055, .09], [.003, .16, .052, .08]], neck: [[.002, .2, .048, .072]], head: [0, .22], snout: [-.01, .35], headW: .042, headH: .05, jawH: .018, fins: 1,
      tail: [[0, -.08, .043, .075], [0, -.15, .032, .055], [0, -.21, .02, .038]], tailTip: [0, -.35], tint: [[.05, .06, .05], [.3, .29, .24], [.02, .025, .022]], pat: 2 },
  },
};
export const ROSTER = Object.keys(SPECIES);

/** Coats painted over the sculpted maps in rest space (material.js). Linear albedo: back, flank, belly, mark. type 1 broken stripes, 2 bands, 3 blotches, 4 reticulated. k = strength (0 keeps the sculptor's colours), f = marks per 12 m-equivalent metre, moss / scar 0..1 */
export const COAT = {
  tyrant: { k: .9, back: [.07, .046, .03], flank: [.33, .18, .08], belly: [.56, .45, .31], mark: [.032, .022, .017], type: 1, f: 1.05, scar: 1 },
  duckbill: { k: .9, back: [.13, .085, .033], flank: [.40, .27, .11], belly: [.55, .47, .33], mark: [.075, .045, .022], type: 2, f: .62, scar: .3 },
  raptor: { k: .85, back: [.05, .034, .028], flank: [.36, .155, .05], belly: [.55, .46, .34], mark: [.028, .02, .018], type: 2, f: .95, scar: .2 },
  threehorn: { k: .88, back: [.125, .092, .066], flank: [.40, .285, .175], belly: [.58, .48, .35], mark: [.06, .042, .032], type: 3, f: .8, scar: .9 },
  longneck: { k: .9, back: [.15, .148, .125], flank: [.43, .385, .30], belly: [.62, .56, .45], mark: [.075, .072, .064], type: 4, f: .85, moss: .55, scar: .4 },
  plateback: { moss: .2, scar: .3 }, clubtail: { scar: .5 }, riverjaw: { moss: .35 }, skywing: {}, runner: {}, fish: {},
};
