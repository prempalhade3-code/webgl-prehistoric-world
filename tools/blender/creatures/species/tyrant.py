"""TYRANT: 12.5 m apex theropod. Hip 3.6 m, horizontal, deep skull with forward eyes, keratin brow crests, old wounds on the left."""
import numpy as np
from kit import *
from bake import N3
ID = 'tyrant'; HEAD = A(0, 4.52, 3.93); PITCH = 7.; JAW = A(0, .055, .07); OPEN = 26.; CLOSE = 2.6   # sculpted jaw opening (deg); closed again at export
VOX = .018; FACES = 16200; LOD = (6100, 1700); QUADRIFLOW = 0
def skeleton():
    s = Skel(); s.bone('root', None, (0, 0, 0), (0, 1, 0)); s.bone('pelvis', 'root', (0, 3.48, -.12), (0, 3.55, .40))
    e = s.chain(['spine1', 'spine2', 'spine3', 'spine4'], 'pelvis', [(0, 3.55, .40), (0, 3.58, 1.02), (0, 3.56, 1.62), (0, 3.52, 2.14), (0, 3.55, 2.56)])
    s.chain(['neck1', 'neck2', 'neck3', 'neck4'], 'spine4', [(0, 3.55, 2.56), (0, 3.68, 2.96), (0, 3.95, 3.30), (0, 4.25, 3.60), HEAD]); R = rotx(PITCH)
    h = lambda *p: R@A(*p)+HEAD
    s.bone('head', 'neck4', HEAD, h(0, .06, 1.40)); s.bone('jaw', 'head', h(*JAW), h(0, -.10, 1.32)); s.bone('tongue1', 'jaw', h(0, -.06, .38), h(0, -.055, .74)); s.bone('tongue2', 'tongue1', h(0, -.055, .74), h(0, -.05, 1.06))
    e, d = EYE, EYE_DIR; s.bone('eye_L', 'head', h(*e), h(*(e+d*.08))); s.bone('lid_L', 'head', h(*e), h(*(e+d*.08)))
    s.bone('breath', 'spine2', (0, 3.25, 1.45), (0, 3.25, 1.95)); s.bone('throat', 'neck3', (0, 3.75, 3.62), (0, 3.95, 3.95))
    z = [-.45, -1.05, -1.70, -2.40, -3.15, -3.95, -4.75, -5.55, -6.35, -7.15]; y = [3.46, 3.42, 3.37, 3.33, 3.31, 3.31, 3.33, 3.37, 3.42, 3.48]; s.chain([f'tail{i+1}' for i in range(9)], 'pelvis', [(0, a, b) for a, b in zip(y, z)])
    s.chain(['thigh_L', 'shin_L', 'foot_L', 'toe_L'], 'pelvis', [(.40, 3.40, .02), (.60, 2.26, .70), (.56, 1.10, .10), (.56, .25, .40), (.58, .08, 1.12)])
    s.chain(['upperarm_L', 'forearm_L', 'hand_L', 'finger_L'], 'spine4', [(.55, 2.98, 2.42), (.68, 2.60, 2.22), (.64, 2.42, 2.50), (.60, 2.30, 2.62), (.57, 2.16, 2.72)]); return s.mirror()

def sculpt(sk):
    s = Sculpt(sk)
    # ---- trunk + tail: y, z, half width, up, down, n_top, n_bottom, height of widest line
    st = [(3.48, -7.16, .015, .015, .015, 2, 2, 0), (3.46, -6.9, .045, .05, .05, 2, 2, 0), (3.42, -6.3, .075, .09, .09, 2, 2, 0), (3.37, -5.5, .12, .145, .145, 2, 2, 0), (3.33, -4.7, .17, .21, .21, 2, 2, 0), (3.31, -3.9, .23, .28, .285, 2, 2, 0), (3.32, -3.1, .30, .36, .38, 2, 2, 0), (3.34, -2.3, .38, .44, .49, 2, 2, 0),
          (3.38, -1.6, .48, .53, .64, 2, 2, 0), (3.42, -1.0, .53, .60, .72, 2, 2, 0), (3.46, -.4, .55, .67, .80, 2.1, 1.9, 0), (3.48, .1, .60, .70, .93, 2.1, 1.95, 0), (3.48, .6, .76, .70, 1.10, 2.05, 2.1, -.05), (3.46, 1.1, .93, .73, 1.21, 2.0, 2.15, -.12), (3.44, 1.6, .97, .77, 1.19, 1.95, 2.15, -.12), (3.42, 2.05, .87, .78, 1.08, 1.95, 2.1, -.08), (3.42, 2.45, .66, .72, .86, 2, 2, 0), (3.45, 2.8, .36, .50, .55, 2, 2, 0), (3.48, 3.0, .10, .2, .2, 2, 2, 0)]
    s.loft(*profile_loft(st, 120), tag='axial', k=.05)
    # ---- neck
    nk = [(3.40, 2.0, .30, .40, .40, 2, 2), (3.50, 2.35, .52, .62, .66, 2, 2), (3.62, 2.72, .47, .56, .58, 2, 2), (3.84, 3.08, .395, .47, .47, 2, 2.1), (4.11, 3.38, .34, .41, .40, 2, 2.1), (4.38, 3.66, .315, .37, .355, 2, 2.1), (4.60, 3.90, .31, .335, .335, 2, 2), (4.72, 4.08, .20, .22, .22, 2, 2)]
    s.loft(*profile_loft(nk, 64), tag='axial', k=.22)
    torso(s); hindlimb(s); arm(s); head(s, sk); folds(s); 
    s.warp(HEAD+A(0, 0, .62), .80, 1.7, 2.9); s.warp((.57, .15, .70), .55, 1.1, 1.7, True); s.warp((.62, 2.35, 2.55), .25, .6, 1.9, True)
    return s

def torso(s):
    m = dict(mirror=True)
    s.muscle([(.19, 4.00, -.5), (.21, 4.10, .3), (.22, 4.12, 1.2), (.22, 4.10, 2.0), (.20, 4.02, 2.5)], .15, .7, (.3, 1, 0), k=.10, tag='axial', spindle=False, **m)      # longissimus along the back
    s.muscle([(.19, 3.98, -.4), (.21, 3.80, -1.2), (.17, 3.66, -2.2), (.12, 3.55, -3.4), (.08, 3.50, -4.6)], [(0, .17), (.4, .15), (1, .05)], .8, (.4, 1, 0), k=.08, tag='axial', **m)   # tail epaxials
    s.muscle([(.30, 3.02, .05), (.36, 3.06, -.7), (.29, 3.10, -1.6), (.18, 3.16, -2.7), (.09, 3.22, -3.8)], [(0, .24), (.25, .33), (.6, .22), (1, .05)], .85, (.8, -.4, 0), k=.10, tag='axial', **m)   # caudofemoralis
    s.muscle([(.20, 3.95, 2.1), (.24, 4.12, 2.70), (.215, 4.42, 3.16), (.170, 4.70, 3.52), (.18, 4.84, 3.86), (.17, 4.84, 4.06)], [(0, .18), (.4, .20), (.8, .135), (1, .06)], .8, (.4, .8, -.4), k=.15, tag='axial', spindle=False, **m)   # neck epaxials
    s.muscle([(.36, 3.30, 2.35), (.39, 3.56, 2.92), (.345, 3.88, 3.34), (.30, 4.26, 3.74)], [(0, .17), (.4, .165), (1, .09)], .75, (1, -.2, 0), k=.13, tag='axial', **m)   # lateral neck
    s.muscle([(.17, 3.05, 2.55), (.18, 3.36, 3.04), (.17, 3.72, 3.44), (.16, 4.02, 3.78)], [(0, .14), (.5, .12), (1, .08)], .8, (.6, -.6, .4), k=.14, tag='axial', **m)   # ventral neck / sternohyoid
    s.muscle([(.56, 3.90, 1.25), (.72, 3.62, 1.75), (.74, 3.25, 2.12), (.62, 3.00, 2.38)], [(0, .07), (.4, .15), (.8, .19), (1, .15)], .55, (1, .2, 0), k=.09, tag='axial', **m)      # scapula + deltoid
    s.muscle([(.05, 2.68, 2.40), (.30, 2.66, 2.32), (.52, 2.86, 2.34)], .17, .7, (0, -.4, 1), k=.20, tag='axial', **m)      # pectorals
    s.ell((0, 2.56, 1.15), (.62, .34, 1.02), k=.25, tag='axial')          # gut
    s.ell((0, 2.72, .42), (.20, .26, .26), k=.2, tag='axial')          # pubic boot
    s.ell((0, 2.82, -.62), (.15, .16, .28), k=.2, tag='axial')         # ischium / cloaca
    s.muscle([(.36, 4.02, .62), (.39, 4.10, .15), (.33, 4.00, -.45)], .14, .5, (1, .4, 0), k=.07, tag='axial', **m)   # iliac blade
    for i in range(9):    # ribs, only just readable under the skin
        z = .72+i*.155; s.stroke([(.70, 3.86, z+.10), (.95, 3.45, z+.05), (.93, 3.05, z-.03), (.72, 2.68, z-.08)], [(0, .05), (.5, .075), (1, .05)], .012, 0, mirror=True)
    s.stroke([(0, 4.28, -.6), (0, 4.36, .4), (0, 4.36, 1.4), (0, 4.28, 2.3), (0, 4.50, 2.95), (0, 4.90, 3.45)], .10, .035, 1, taper=.1)      # neural spines
    s.stroke([(0, 4.12, -.8), (0, 3.85, -1.9), (0, 3.68, -3), (0, 3.60, -4), (0, 3.52, -5.4), (0, 3.50, -6.6)], [(0, .10), (1, .04)], [(0, .045), (1, .02)], 1, taper=.05)

def hindlimb(s):
    m = dict(mirror=True, tag='leg_L')
    s.muscle([(.40, 3.84, .12), (.57, 3.26, .20), (.61, 2.68, .50), (.60, 2.28, .68)], [(0, .34), (.25, .53), (.6, .40), (1, .17)], .62, (1, 0, 0), k=.14, **m)     # thigh mass
    s.muscle([(.42, 3.88, .60), (.60, 3.30, .80), (.655, 2.70, .90), (.62, 2.24, .80)], [(0, .15), (.35, .28), (.75, .19), (1, .11)], .75, (1, 0, .2), k=.07, **m)           # iliotibialis / femorotibialis
    s.muscle([(.43, 3.90, .05), (.655, 3.30, .20), (.68, 2.72, .52), (.63, 2.22, .70)], [(0, .12), (.35, .22), (.7, .15), (1, .07)], .6, (1, 0, 0), k=.06, **m)   # iliotibialis middle head
    s.muscle([(.40, 3.76, -.45), (.57, 3.14, -.22), (.62, 2.56, .26), (.63, 2.10, .56)], [(0, .16), (.4, .26), (.8, .15), (1, .08)], .75, (1, 0, -.2), k=.07, **m)        # iliofibularis
    s.muscle([(.34, 3.08, -.50), (.50, 2.74, -.05), (.57, 2.40, .40)], [(0, .16), (.5, .20), (1, .10)], .8, k=.10, **m)     # flexor tibialis
    s.ell((.625, 2.25, .78), (.14, .17, .14), k=.06, **m); s.bump((.64, 2.30, .92), (.10, .10, .08), .025, mirror=True)      # knee, patella
    s.cap((.61, 2.18, .66), (.565, 1.14, .12), .18, .155, k=.08, **m)
    s.muscle([(.60, 2.26, .52), (.605, 1.90, .26), (.575, 1.45, .03), (.56, 1.06, -.07)], [(0, .17), (.3, .33), (.62, .20), (1, .085)], .85, k=.06, **m)     # gastrocnemius
    s.muscle([(.53, 2.20, .56), (.50, 1.85, .34), (.52, 1.42, .10)], [(0, .13), (.35, .215), (1, .09)], .8, (-1, 0, 0), k=.06, **m)     # medial head
    s.muscle([(.67, 2.12, .74), (.67, 1.75, .56), (.61, 1.25, .24)], [(0, .13), (.35, .20), (1, .10)], .8, k=.05, **m)    # tibialis
    s.ell((.56, 1.10, .09), (.178, .185, .185), k=.05, **m); s.bump((.72, 1.12, .10), (.07, .09, .09), .02, mirror=True); s.bump((.40, 1.12, .10), (.07, .09, .09), .02, mirror=True)    # ankle, malleoli
    s.cap((.56, 1.05, .11), (.56, .36, .36), .165, .180, k=.06, **m); s.cap((.56, 1.10, -.05), (.55, .36, .20), .070, .095, k=.05, **m)    # metatarsus, tendon
    s.muscle([(.565, 1.0, .20), (.565, .7, .32), (.56, .38, .46)], .065, .8, (0, .3, 1), k=.05, **m)
    s.ell((.56, .26, .42), (.235, .185, .19), k=.08, **m)       # ball
    f = dict(layer='foot', mirror=True, tag='leg_L')
    for T in TOES:
        s.muscle(T, [(0, .138), (.35, .124), (.75, .097), (1, .070)], [(0, 1), (1, .92)], (0, 1, 0), k=.012, spindle=False, **f); P = spline(A(T), 9)
        for q, r in zip((2, 4, 6, 8), (.098, .094, .085, .066)): c = P[q].copy(); c[1] = r*.80; s.ell(c, (r*1.02, r*.8, r*1.0), k=.028, **f)
        for q, r in zip((3, 5, 7), (.10, .088, .072)): s.bump(P[q]+A(0, r*.9, 0), (r, r*.7, r*.7), .012, layer='foot', mirror=True)    # knuckles
    s.merge('foot', k=.06); s.ell((.56, .115, .42), (.175, .115, .165), k=.05, **m)
    s.muscle([(.44, .60, .20), (.375, .47, .22), (.345, .34, .29)], [(0, .062), (1, .042)], 1, k=.04, spindle=False, **m)     # hallux
TOES = [[(.49, .25, .44), (.41, .21, .64), (.345, .145, .84), (.32, .10, .97)], [(.56, .26, .46), (.565, .23, .72), (.575, .16, .98), (.58, .11, 1.15)], [(.64, .25, .42), (.74, .20, .60), (.83, .14, .77), (.875, .10, .88)]]
FINGERS = [[(.61, 2.38, 2.57), (.585, 2.29, 2.66), (.57, 2.21, 2.70)], [(.65, 2.37, 2.56), (.655, 2.27, 2.63), (.65, 2.19, 2.66)]]

def arm(s):
    m = dict(mirror=True, tag='arm_L', layer='arm')
    s.muscle([(.52, 3.04, 2.40), (.64, 2.84, 2.32), (.69, 2.60, 2.22)], [(0, .17), (.45, .155), (1, .09)], .9, k=.04, spindle=False, **m)
    s.muscle([(.68, 2.63, 2.19), (.665, 2.50, 2.36), (.64, 2.42, 2.50)], [(0, .085), (.35, .10), (1, .056)], .9, k=.03, spindle=False, **m)
    s.ell((.625, 2.385, 2.55), (.055, .06, .07), k=.03, **m)
    for a in FINGERS: s.muscle(a, [(0, .042), (1, .028)], 1, k=.012, spindle=False, **m)
    s.merge('arm', k=.07)

# ------------------------------------------------------------------ head space: z forward from the occiput, y up, metres. mouth CLOSED; the jaw frame is then opened by OPEN degrees
LIP = curve([(-.2, .05), (.10, .035), (.20, .020), (.32, -.005), (.46, -.030), (.62, -.062), (.85, -.090), (1.05, -.074), (1.22, -.036), (1.35, -.010), (1.45, .012)])   # lower margin of the upper lip
DOR = curve([(-.2, .30), (-.08, .375), (.05, .42), (.2, .435), (.33, .425), (.45, .402), (.58, .375), (.75, .352), (.95, .335), (1.12, .308), (1.22, .276), (1.29, .244), (1.34, .228), (1.38, .205), (1.41, .170), (1.437, .115), (1.452, .04)])
WID = curve([(-.2, .20), (-.08, .345), (.05, .392), (.18, .395), (.31, .362), (.44, .300), (.57, .254), (.75, .228), (.95, .218), (1.12, .203), (1.22, .184), (1.29, .164), (1.34, .155), (1.38, .144), (1.41, .122), (1.43, .096), (1.445, .062), (1.456, .012)])
CHIN = curve([(-.1, -.14), (.0, -.23), (.12, -.305), (.28, -.345), (.45, -.345), (.65, -.322), (.85, -.318), (1.05, -.322), (1.16, -.318), (1.24, -.300), (1.29, -.288), (1.34, -.238), (1.375, -.165), (1.395, -.08)])
LOW = .010     # lower lip margin relative to the upper one when closed
def WLO(z): return np.maximum(WID(z+.045)-.056-.012*sstep(.4, .15, z), .006)
EYE = A(.247, .262, .405); EYE_R = .054; EYE_DIR = nrm(A(.72, .05, .69))
def jawspace(): return rotx(OPEN), JAW-rotx(OPEN)@JAW

BROW = [([(.150, .335, .660), (.196, .372, .555), (.232, .384, .455), (.278, .392, .345), (.312, .396, .235), (.318, .372, .140)], [(0, .022), (.22, .062), (.48, .048), (.72, .064), (1, .034)]),
        ([(.200, .385, .545), (.212, .425, .505), (.226, .462, .455)], [(0, .052), (.55, .036), (1, .010)]), ([(.302, .405, .27), (.322, .440, .215), (.338, .465, .150)], [(0, .055), (.55, .040), (1, .012)])]
def head(s, sk):
    s.push(rotx(PITCH), HEAD); m = dict(mirror=True); U = dict(layer='upper', tag='head'); D = dict(layer='upper', mirror=True); z = np.r_[np.linspace(-.2, 1.2, 26), 1.25, 1.3, 1.34]   # the rounded end cap closes the snout
    l, d, w = LIP(z), DOR(z), WID(z); y0 = l+(d-l)*.36; nt = curve([(-.2, 2.2), (.2, 2.7), (.45, 2.3), (.7, 2.05), (1.1, 2.1), (1.45, 2)])(z); nb = curve([(-.2, 2), (.3, 2.6), (.6, 3.6), (1.2, 3.2), (1.45, 2.2)])(z)
    s.loft(*profile_loft(np.column_stack([y0, z, w, d-y0, y0-l, nt, nb, np.full(len(z), -.35)]), 110, 97), k=.03, cap=(0, .115), **U)
    # masses of the back of the skull
    s.muscle([(.20, .40, .02), (.27, .37, .16), (.27, .345, .30)], .085, .8, (.5, 1, 0), k=.05, **U, **m)         # supratemporal muscle
    s.muscle([(.33, .28, .00), (.365, .13, .05), (.345, .02, .10)], .12, .62, (1, 0, 0), k=.10, **U, **m)       # jaw adductor behind the eye
    s.stroke([(.275, .145, .50), (.325, .085, .38), (.385, .055, .24), (.405, .06, .10)], [(0, .050), (.6, .080), (1, .06)], .050, 0, taper=.25, **D)     # jugal flange
    s.stroke([(.325, .30, .29), (.36, .20, .26), (.385, .08, .22)], .055, .036, 0, **D)                         # postorbital bar
    s.bump((.375, .20, .155), (.10, .10, .085), -.026, **D)                                                   # lateral temporal hollow
    # snout planes
    s.stroke([(.190, .055, 1.245), (.178, .125, 1.215), (.150, .190, 1.17)], .035, -.014, 0, **D)       # premaxilla / maxilla suture hollow
    for i, zz in enumerate((.60, .70, .80, .90, 1.0, 1.10, 1.19)): s.bump((float(WID(zz))+.004, float(LIP(zz))+.062, zz), (.035, .048, .044), .0065+.002*(i % 2), layer='upper', mirror=True)       # tooth root swellings
    s.stroke([(.185, .335, .55), (.160, .285, .74), (.150, .262, .95), (.125, .225, 1.14)], .060, .040, 1, taper=.3, **D)        # nasal shelf
    s.bump((.268, .165, .665), (.12, .115, .150), -.060, kind=0, **D); s.bump((.246, .150, .850), (.10, .085, .13), -.032, kind=0, **D); s.bump((.225, .17, 1.02), (.09, .07, .11), -.016, kind=0, **D)         # antorbital fossae
    s.stroke([(.272, .235, .515), (.262, .16, .535), (.268, .07, .54)], .058, .020, 0, **D)                      # lacrimal bar
    s.stroke([(.262, .035, .60), (.243, .022, .80), (.222, .035, 1.00), (.19, .07, 1.16)], .055, .026, 0, **D)            # maxillary swell over the tooth roots
    s.bump((0, .325, .80), (.05, .05, .32), -.010, layer='upper')
    # keratin brow crest: hooked, swept up and back
    for P_, r_ in BROW: s.muscle(P_, r_, .88, (.5, .85, 0), k=.038, spindle=False, **U, **m)
    s.stroke([(.262, .372, .54), (.312, .372, .40), (.350, .375, .25)], .032, -.012, 1, **D)       # groove between horn sheath and skin
    for i, (bx, by, bz) in enumerate(((.185, .40, .60), (.215, .425, .43), (.250, .43, .37), (.285, .435, .30), (.27, .42, .20), (.30, .42, .36))): s.bump((bx, by, bz), (.045, .04, .04), .012+.003*(i % 3), kind=1, **D)
    s.muscle([(.226, .338, .525), (.288, .338, .425), (.330, .318, .315)], [(0, .020), (.5, .036), (1, .018)], .8, (.4, 1, .3), k=.03, spindle=False, **U, **m)       # brow shelf over the eye
    for x, y, zz, r, h in ((.018, .385, .565, .075, .020), (-.020, .368, .665, .070, .030), (.016, .350, .755, .072, .036), (-.012, .345, .845, .066, .032), (.018, .336, .925, .062, .028), (-.010, .322, 1.005, .056, .022), (.010, .305, 1.085, .050, .016), (.05, .355, .71, .045, .014), (-.055, .345, .80, .045, .015), (.052, .338, .88, .04, .012), (-.045, .325, .96, .04, .010)): s.bump((x, y, zz), (r, r, r*1.15), h, kind=1, layer='upper')
    # orbit + lids
    e = EYE; s.ell(e+EYE_DIR*.030, (.052, .044, .060), axis=EYE_DIR, up=(0, 1, 0), op=1, k=.018, layer='upper', mirror=True)
    f = Sculpt.frame(EYE_DIR, (0, 1, 0)); ring = lambda r, o, a0, a1, sy=.86: [e+f[0]*np.cos(t)*r+f[2]*np.sin(t)*r*sy+EYE_DIR*o for t in np.radians(np.linspace(a0, a1, 9))]
    s.muscle(ring(.056, .020, 170, 370), [(0, .008), (.5, .0135), (1, .008)], .8, EYE_DIR, k=.010, spindle=False, **U, **m)          # lower lid
    s.muscle(ring(.060, .018, 8, 172), .012, .8, EYE_DIR, k=.010, spindle=False, **U, **m)            # upper lid seat
    s.stroke(ring(.082, .006, 185, 355), .013, -.007, 1, **D)                              # crease under the lid
    # nostril
    s.bump((.128, .150, 1.275), (.055, .055, .070), .012, **D); s.ell((.140, .160, 1.285), (.030, .019, .036), op=1, k=.014, layer='upper', mirror=True); s.stroke([(.122, .188, 1.24), (.105, .188, 1.31), (.110, .150, 1.345)], .018, .010, 0, **D)
    # upper lip: rolled margin with a crease above it
    lz = np.array([.22, .36, .5, .66, .84, 1.0, 1.14, 1.25, 1.33, 1.39]); lp = lambda dy, o: [(max(WID(q)+o, .02), LIP(q)+dy, q) for q in lz]
    u2 = lambda P_: [*P_, *[(-x, y, z_) for x, y, z_ in P_[::-1]]]; s.stroke(u2(lp(.014, -.006)), .034, .011, 0, taper=.08, layer='upper', n=48); s.stroke(u2(lp(.056, .0)), .019, -.007, 1, taper=.1, layer='upper', n=48)
    # mouth roof, gum ridge
    pz = np.linspace(.10, 1.395, 24); pw = np.maximum(WID(pz)-.050, .008); s.loft(*profile_loft(np.column_stack([LIP(pz)+.012, pz, pw, np.interp(pz, [.1, .5, 1.1, 1.395], [.050, .075, .055, .012]), np.full(24, .3), np.full(24, 2.6), np.full(24, 6.), np.zeros(24)]), 60), op=1, k=.012, layer='upper')
    s.muscle([(WID(q)-.052, LIP(q)+.050, q) for q in lz], .020, 1., k=.014, spindle=False, layer='upper', tag='head', mirror=True)
    # ------------- lower jaw
    R, t = jawspace(); s.push(R, t); L = dict(layer='lower', tag='jaw'); q = np.r_[np.linspace(-.06, 1.2, 24), 1.25, 1.29]; top = LIP(q)+LOW; bot = CHIN(q); wl = WLO(q); y0 = top+(bot-top)*.45
    s.loft(*profile_loft(np.column_stack([y0, q, wl, top-y0, y0-bot, np.full(len(q), 3.4), np.full(len(q), 2.5), np.full(len(q), .15)]), 100, 97), k=.02, cap=(0, .108), **L)
    s.muscle([(.285, -.05, .0), (.315, -.13, .12), (.285, -.17, .30)], .105, .7, (1, -.3, 0), k=.05, **L, **m)          # surangular / adductor insertion
    s.stroke([(.30, -.06, .22), (.235, -.075, .45), (.185, -.125, .75), (.155, -.12, 1.05)], .05, .024, 0, layer='lower', mirror=True)
    s.stroke([(.27, -.20, .30), (.20, -.205, .55), (.155, -.20, .85)], .055, .026, 0, layer='lower', mirror=True); s.stroke([(.26, -.12, .34), (.20, -.17, .60), (.165, -.17, .90)], .05, -.018, 0, layer='lower', mirror=True)
    lo = lambda dy, o: [(max(WLO(v)+o, .012), LIP(v)+LOW+dy, v) for v in np.array([.24, .4, .58, .78, .98, 1.12, 1.24, 1.32])]
    s.stroke(u2(lo(-.014, -.004)), .028, .009, 0, layer='lower', taper=.08, n=48); s.stroke(u2(lo(-.050, .0)), .017, -.006, 1, layer='lower', n=48, taper=.1)
    pz = np.linspace(.10, 1.335, 22); pw = np.maximum(WLO(pz)-.042, .008); s.loft(*profile_loft(np.column_stack([LIP(pz)-.03, pz, pw, np.full(22, .3), np.interp(pz, [.1, .4, 1.1, 1.335], [.045, .075, .05, .01]), np.full(22, 6.), np.full(22, 2.6), np.zeros(22)]), 60), op=1, k=.012, layer='lower')
    s.muscle([(WLO(v)-.044, LIP(v)-.034, v) for v in (.30, .45, .6, .8, .98, 1.12, 1.23, 1.30)], .018, 1., k=.014, spindle=False, layer='lower', tag='jaw', mirror=True)
    s.pop(); s.merge('lower', k=.012); s.merge('upper', k=.022)
    # cheek: skin stretched between the jaws at the corner of the mouth, jaw hinge, throat pouch
    s.muscle([(.365, .10, .13), (.362, -.03, .13), (.325, -.17, .07)], [(0, .12), (.5, .13), (1, .13)], .42, (1, 0, 0), k=.07, tag='soft', spindle=False, **m)
    s.muscle([(.335, .035, .30), (.322, -.055, .235), (.300, -.150, .255)], [(0, .050), (.5, .050), (1, .050)], .60, (1, 0, 0), k=.03, tag='soft', spindle=False, **m)
    s.ell((0, -.13, .06), (.30, .17, .15), k=.05, tag='soft')       # back of the mouth
    s.ell((0, -.30, .16), (.24, .13, .30), axis=(0, -.4, 1), up=(0, 1, 0), k=.07, tag='soft')
    s.muscle([(0, -.33, .34), (0, -.40, .10), (0, -.46, -.16), (0, -.56, -.42)], [(0, .13), (.5, .20), (1, .20)], .8, (0, 1, .3), k=.10, tag='axial', spindle=False)
    for i in range(4): s.stroke([(.41-.015*i, .03-.02*i, .245-.045*i), (.41-.01*i, -.07, .205-.05*i), (.38, -.17-.02*i, .19-.055*i)], .024, -.014, 1, mirror=True)      # stretch folds at the mouth corner
    s.ell((.235, .06, -.10), (.13, .27, .17), k=.12, tag='head', mirror=True)       # nape, closes the gap behind the jaw
    s.bump((.395, .165, .005), (.030, .034, .026), -.022, kind=2, mirror=True)        # ear
    s.pop()
    for q in (1, -1): s.eyes.append([*(HEAD+rotx(PITCH)@(EYE*A(q, 1, 1))), EYE_R])

def folds(s):
    # skin folds: neck base, throat, flank, elbow, tail root
    for i, (z, y, r, h, e) in enumerate([(2.58, 3.00, .07, .016, .60), (2.80, 3.17, .055, .013, .42), (3.02, 3.36, .06, .015, .52), (3.20, 3.55, .045, .010, .34), (3.36, 3.70, .05, .012, .46), (3.49, 3.86, .04, .010, .30)]):
        s.stroke([(.02, y-.20, z+.17), (.22, y-.06+.03*(i % 2), z+.09), (.38, y+.18, z-.03+.03*(i % 3)), (.42, y+e, z-.05-.25*e)], [(0, r), (.5, r*1.25), (1, r*.7)], -h, 1, mirror=True, taper=.45)
    s.stroke([(.80, 3.60, 1.00), (.86, 3.10, 1.06), (.72, 2.62, 1.02)], .10, -.030, 0, mirror=True)       # flank fold ahead of the thigh
    s.noise(.026, 1.3); s.noise(.006, 4.)
SKIN = {'axial': ([['pelvis']+[f'tail{i}' for i in range(1, 10)], ['pelvis', 'spine1', 'spine2', 'spine3', 'spine4', 'neck1', 'neck2', 'neck3', 'neck4', 'head']], {**{f'tail{i}': .42-.03*i for i in range(1, 10)}, 'spine1': .34, 'spine2': .32, 'spine3': .30, 'spine4': .28, 'neck1': .28, 'neck2': .25, 'neck3': .22, 'neck4': .20, 'head': .17}, .06),
        'head': (['neck4', 'head'], {'head': .16}, .05), 'soft': (['neck4', 'head'], {'head': .16}, .05), 'jaw': (['jaw'], {}, .02)}
for q in 'LR':
    SKIN['leg_'+q] = (['pelvis', 'thigh_'+q, 'shin_'+q, 'foot_'+q, 'toe_'+q], {'thigh_'+q: (.50, .28), 'shin_'+q: .20, 'foot_'+q: .13, 'toe_'+q: .11}, .09)
    SKIN['arm_'+q] = (['spine4', 'upperarm_'+q, 'forearm_'+q, 'hand_'+q, 'finger_'+q], {'upperarm_'+q: (.13, .08), 'forearm_'+q: .06, 'hand_'+q: .04, 'finger_'+q: .03}, .04)
HR = rotx(PITCH); JR, JT = jawspace()
def hs(P): return (P-HEAD)@HR            # world -> head space
def js(Q): return (Q-JT)@JR              # head space -> closed jaw space
def skin_extra(W, ix, P, T):
    q = hs(P); m = np.exp(-np.stack([T['soft']/.04, T['head']/.04, T['jaw']/.03, T['axial']/.06])); soft = m[0]/m.sum(0); d = q-JAW; phi = np.degrees(np.arctan2(-d[:, 1], np.maximum(d[:, 2]+.05, .02))); wj = sstep(OPEN*.02, OPEN*.92, phi)*sstep(-.32, .10, q[:, 2]-.25*np.clip(-q[:, 1]-.2, 0, 1))
    b = soft*wj*.92; tot = W[:, [ix['head'], ix['neck4'], ix['jaw']]].sum(1); k = np.minimum(b, 1); W = W*(1-k)[:, None]; W[:, ix['jaw']] += k*np.maximum(tot, .0)+k*(1-np.maximum(tot, 0))
    d = np.linalg.norm((P-A(0, 3.2, 1.55))/A(1.2, 1.25, 1.0), axis=1); b = .55*sstep(1.05, .35, d)
    for n in ('spine2', 'spine3'): v = W[:, ix[n]]*b; W[:, ix[n]] -= v; W[:, ix['breath']] += v
    d = np.linalg.norm((P-A(0, 3.86, 3.62))/A(.30, .34, .60), axis=1); b = .7*sstep(1.1, .3, d)
    for n in ('neck2', 'neck3', 'neck4', 'head'): v = W[:, ix[n]]*b; W[:, ix[n]] -= v; W[:, ix['throat']] += v
    return W

# ------------------------------------------------------------------ regions used by seams, scales and paint
def mouth(P, N, upper=True):
    """0..1 mask of the wet inside of the mouth"""
    q = hs(P); n = N@HR
    if not upper: q = js(q); n = n@JR
    ax = np.abs(q[:, 0]); z = q[:, 2]; o = nrm(np.stack([q[:, 0], 0*z, .35*sstep(1.0, 1.45, z)*np.maximum(ax, .05)*3], 1)); no = (n*o).sum(1)
    if upper: w = WID(z)-ax; y = q[:, 1]-LIP(z); return sstep(.014, .026, w)*sstep(.125, .10, y)*sstep(-.09, -.05, y)*np.maximum(sstep(.35, -.05, no), sstep(.034, .046, w))*sstep(.02, .08, z)*(z < 1.42)
    w = WLO(z)-ax; y = q[:, 1]-(LIP(z)+LOW); return sstep(.010, .022, w)*sstep(-.13, -.105, y)*np.maximum(sstep(.35, -.05, no), sstep(.030, .042, w))*sstep(.02, .08, z)*(z < 1.37)*(y < .05)
def gape(P, N):   # skin between the jaws at the back of the mouth: inside the wedge the open jaw sweeps, facing forward or inward
    q = hs(P); n = N@HR; d = q-JAW; phi = np.degrees(np.arctan2(-d[:, 1]-.02, np.maximum(d[:, 2]+.02, .012))); fc = n[:, 2]-n[:, 0]*np.sign(q[:, 0])*.8
    return sstep(.325, .295, np.abs(q[:, 0]))*sstep(.46, .36, q[:, 2])*sstep(.0, .05, q[:, 2])*sstep(-14, -2, phi)*sstep(OPEN+9, OPEN+1, phi)*sstep(-.05, .3, fc)
def head_label(P, N, W):
    sk = skeleton(); ix = {n: i for i, n in enumerate(sk.names)}; wj = W[:, ix['jaw']]; wh = W[:, ix['head']]+wj; q = hs(P); L = np.where(wh > .5, np.where(wj > .5, 2, 0)+(P[:, 0] < 0), -1); g = gape(P, N) > .5; mu = np.maximum(mouth(P, N)*(wj < .5), g*(wj < .5)); ml = np.maximum(mouth(P, N, False)*(wj >= .5), g*(wj >= .5)); L = np.where((L >= 0) & (mu > .5), 4, np.where((L >= 0) & (ml > .5), 5, L)); return L, ['upper_L', 'upper_R', 'jaw_L', 'jaw_R', 'palate', 'floor']
CUTS = (-3.6, -.75, 2.35); SOLE = .13
ATLAS = dict(size=(4096, 2048), rects=[(0, 0, 2048, 2048), (2048, 0, 4096, 1856)], slots={'eye': (2048, 1856, 2240, 2048), 'lid': (2244, 1856, 2400, 2048), 'tongue': (2404, 1856, 2752, 2048), 'tooth': (2752, 1856, 3328, 2048, 6), 'claw': (3328, 1856, 3808, 2048, 3)})
DENSITY = {'head_palate': .75, 'head_floor': .75, 'sole': .7, 'inner': .9}

def crest(q): # keratin brow sheath mask in head space
    a = np.hstack([np.abs(q[:, :1]), q[:, 1:]]); d = np.full(len(q), 9.); near = (np.linalg.norm(a-A(.25, .40, .38), axis=1) < .5); Q = a[near]; v = np.full(len(Q), 9.)
    for P_, r_ in BROW: P = spline(P_, 14); r = curve(r_)(np.linspace(0, 1, 14)); v = np.minimum(v, np.min(np.stack([np.linalg.norm(Q-P[i], axis=1)-r[i] for i in range(14)]), 0)) if len(Q) else v
    d[near] = v; return sstep(.016, .0, d)*sstep(.33, .36, q[:, 1]+.02*np.sin(q[:, 2]*60))
def scale_field(P, N, sk, near):
    """seed radius, aspect (length along flow / width), relief for skin scales"""
    r = .0185+.004*N3(P, 1.1, 2, 3); asp = np.full(len(P), 1.12); am = np.ones(len(P)); z = P[:, 2]; y = P[:, 1]
    bel = sstep(-.3, -.75, N[:, 1])*sstep(-3, -1, z)*(y > 2.0); r = lerp(r, .026, bel); asp = lerp(asp, .72, bel); am = lerp(am, .75, bel)
    r = lerp(r, .0125, sstep(-3.0, -6.0, z)); q = hs(P); hd = sstep(-.35, .05, q[:, 2])*(y > 3.6); r = lerp(r, .0125, hd)
    e = np.minimum(np.linalg.norm(q-EYE, axis=1), np.linalg.norm(q-EYE*M3, axis=1)); r = np.where(hd > .5, lerp(.0062, r, sstep(.06, .17, e)), r); sn = sstep(.6, .9, q[:, 2])*hd; r = np.where(sn > 0, r*(1-.12*sn), r); r = np.where(hd > .5, r*(1+.35*sstep(.4, .8, N[:, 1])), r)
    shin = sstep(1.25, .95, y)*(np.abs(P[:, 0]) > .2)*(z < 1.6); front = sstep(.1, .6, N[:, 2]+.6*N[:, 1]); r = lerp(r, lerp(.015, .030, front), shin); asp = lerp(asp, lerp(1., .55, front), shin); sole = (y < SOLE) & (N[:, 1] < -.3); r = np.where(sole, .011, r); asp = np.where(sole, 1, asp)
    armm = (np.abs(P[:, 0]) > .5)*sstep(3.0, 2.8, y)*(z > 2.0)*(z < 2.9)*(y > 2.0); r = lerp(r, .0095, armm); kn = np.exp(-(np.linalg.norm(P*A(1, 1, 1)-A(.63, 2.3, .85)*np.where(P[:, :1] > 0, A(1, 1, 1), M3), axis=1)/.22)**2); r = r*(1-.35*kn)
    return np.clip(r, .0045, .05), asp, am
def feature_seeds(rng):
    """guess points (projected on to the skin), radius, aspect, relief, keel"""
    F = []; s = 0; zs = np.arange(3.45, -6.2, -.118)
    for k, z in enumerate(zs):
        u = sstep(-6.4, -1, z); r = lerp(.022, .046, u)*(1+.25*rng.normal()*.6)
        for row, (dx, f) in enumerate(((0, 1.05), (.115, .78), (.24, .62))):
            for sd in ((1,) if row == 0 else (1, -1)):
                if rng.random() < .10+.13*row: continue
                F.append((sd*dx*lerp(.35, 1, u)*(1+.2*rng.normal()*.5), 9, z+(.05 if row == 1 else 0)+.02*rng.normal(), r*f, 1.45, 1.35, 1.0-.35*row))
    return F
def feature_random(P, N, rng):
    q = hs(P); hd = (q[:, 2] > .02) & (P[:, 1] > 3.6); up = N[:, 1] > -.2; body = up & ~hd & (P[:, 1] > 2.2) & (P[:, 2] > -5); c = N3(P, 1.6, 2, 9); w = np.where(body, np.clip(c+.15, 0, 1)**1.5, 0); ck = hd & (q[:, 2] < .62) & (np.abs(q[:, 0]) > .2) & (q[:, 1] < .30); w2 = np.where(ck, np.clip(N3(P, 9, 2, 4)+.3, 0, 1), 0)
    a = rng.choice(len(P), 900, p=w/w.sum(), replace=False); b = rng.choice(len(P), 150, p=w2/w2.sum(), replace=False); ra = rng.uniform(.028, .046, 900); rb = rng.uniform(.015, .026, 150); i = np.r_[a, b]; return i, np.r_[ra, rb], np.full(len(i), 1.15), np.full(len(i), 1.1), np.r_[np.full(900, .25), np.full(150, .15)]
def lip_seeds():   # labial scales along both jaws
    z = np.arange(.30, 1.42, .036); up = [(q*(WID(v)+.004), LIP(v)+.016, v) for v in z for q in (1, -1)]; z = np.arange(.32, 1.36, .034); lo = [JR@A(q*(WLO(v)+.003), LIP(v)+LOW-.018, v)+JT for v in z for q in (1, -1)]; return np.array(up+lo)@HR.T+HEAD, .0185
def wrinkles(sk):
    """origin, axis (creases run across it), half length, radius, creases per metre, anisotropy, amplitude"""
    W = []; d = sk.dir; a = sk.a
    for b, f, am in (('neck1', 6.5, .010), ('neck2', 7.5, .011), ('neck3', 8.5, .010), ('neck4', 9.5, .009)): W.append([*(a[b]+sk.b[b])/2, *d(b), .42, .75, f, .16, am])
    for q in (1, -1):
        m = A(q, 1, 1)
        for o, ax, L, R, f, an, am in (((.62, 2.30, .80), (0, 1, -.5), .36, .34, 15, .18, .0065), ((.62, 2.15, .45), (0, 1, -.3), .30, .30, 14, .2, .006), ((.56, 1.10, .10), (0, 1, .2), .24, .26, 22, .18, .0055), ((.56, .32, .44), (0, .7, -.7), .24, .32, 24, .2, .0045),
                                       ((.60, 3.05, .95), (-.1, .25, 1), .42, .65, 8, .18, .010), ((.55, 2.95, 2.45), (.5, .8, .1), .34, .42, 11, .2, .008), ((.68, 2.60, 2.21), (0, 1, -.6), .13, .16, 30, .2, .0035), ((.36, 3.05, -.75), (0, .1, 1), .5, .6, 7, .2, .007), ((.44, 3.6, -.3), (0, .3, 1), .55, .5, 6.5, .22, .006)): W.append([*(A(o)*m), *nrm(A(ax)*m), L, R, f, an, am])
        h = lambda p: HR@A(p)+HEAD
        W.append([*h((q*.34, -.03, .20)), *nrm(HR@A(0, 1, .25)), .22, .22, 26, .16, .0045]); W.append([*h((q*.26, .205, .42)), *nrm(HR@A(0, 1, .1)), .09, .13, 55, .14, .0020]); W.append([*h((q*.25, .30, .56)), *nrm(HR@A(0, .5, 1)), .10, .13, 45, .2, .0018]); W.append([*h((q*.12, .18, 1.28)), *nrm(HR@A(0, .3, 1)), .12, .10, 45, .25, .0014])
        for T in TOES: P = spline(A(T), 5); [W.append([*(P[i]*m), *nrm((P[i]-P[i-1])*m), .06, .13, 48, .15, .0028]) for i in (1, 2, 3)]
    W.append([*(HR@A(0, -.40, .12)+HEAD), *nrm(HR@A(0, .15, 1)), .5, .42, 12, .14, .008]); W.append([0, 2.55, 1.2, 0, 0, 1, 1.2, .85, 5.5, .12, .0045]); return np.array(W, float)
def surface(T):
    """per texel detail amplitudes: relief, wrinkles, dome, fine grain (m), crease net (m)"""
    P, N = T['P'], T['N']; n = len(P); S = np.zeros((n, 5), np.float32); q = hs(P); hd = sstep(-.2, .05, q[:, 2])*(P[:, 1] > 3.5); mo = T['mouth'] = np.maximum(np.maximum(mouth(P, N)*(T['jaw'] < .5), mouth(P, N, False)*(T['jaw'] >= .5)), gape(P, N))*hd; kr = T['crest'] = crest(q)*hd
    S[:, 0] = lerp(1.0, .85, hd)*(1-mo)*(1-kr*.93); S[:, 1] = (1-mo*.6)*(1-kr); S[:, 2] = .75; S[:, 3] = lerp(.00035, .00012, hd); S[:, 4] = lerp(.0030, .0011, hd)*(1-mo*.4)*(1-.6*kr); T['hd'] = hd; T['q'] = q; return S
PARTS = dict(iris_in=(.250, .115, .020), iris_out=(.085, .030, .008), sclera=(.055, .038, .028), sclera_edge=(.018, .012, .010), iris_r=.40, pupil_r=.155, pupil_slit=.80, growth=11, claw=(.034, .027, .022), claw_tip=(.150, .120, .080))
def paint(T):
    P, N, D, q, hd = T['P'], T['N'], T['D'], T['q'], T['hd']; ao, cv = T['ao'], T['cv']; g, idh, keel = D[:, 3], D[:, 4], D[:, 5]; n = len(P); c = lambda *v: np.array(v, np.float32); x, y, z = P.T; mix = lambda a, b, t: a+(b-a)*t[:, None]
    n1, n2, n3 = N3(P, .8, 3, 1), N3(P, 2.6, 4, 2), N3(P, 9, 3, 3); up = np.clip(N[:, 1], -1, 1)
    back = sstep(-.35, .75, up+.30*n1+.18*n2); base = mix(np.broadcast_to(c(.128, .105, .078), (n, 3)), c(.050, .041, .033), back)
    belly = sstep(-.25, -.8, up+.25*n1)*(1-sstep(-.2, .2, hd)); base = mix(base, c(.200, .172, .130), belly*.85)
    # umber mottling that gathers into broken bands on back, tail and thighs
    s = z*1.55+.55*n1+.28*n2; band = sstep(.12, .62, np.sin(s*2*np.pi*.62)+.75*n2+.35*n1); bm = band*sstep(-.45, .35, up+.2*n1)*sstep(3.9, 3.0, z); base = mix(base, c(.021, .017, .014), bm*.82)
    base = mix(base, c(.112, .070, .038), sstep(.2, .7, n2-.35*n1)*.55*(1-bm)); base = mix(base, c(.098, .096, .088), sstep(.25, .75, N3(P, 1.7, 3, 8))*.45)          # warm umber / ash grey patches
    # head: darker mask from eye to nape, ochre throat and crest
    e = np.minimum(np.linalg.norm(q-EYE, axis=1), np.linalg.norm(q-EYE*M3, axis=1)); mask = hd*sstep(.30, .10, e+.05*n3); base = mix(base, c(.026, .021, .017), mask*.80); base = mix(base, c(.155, .112, .070), hd*sstep(.10, -.10, q[:, 1]+.05*n2)*.5); base = mix(base, c(.125, .052, .024), hd*sstep(.40, .15, np.abs(q[:, 2]-.25))*sstep(.05, .25, np.abs(q[:, 0]))*sstep(.0, -.2, q[:, 1])*.5)
    var = 1+.42*(idh-.5)+.12*n3; base = base*var[:, None]; base = mix(base, base*c(.40, .37, .36), np.clip(g*.85, 0, 1)); base = mix(base, base*1.35+.008, np.clip(keel, 0, 1)*.8)
    base = base*(1+np.clip(cv, -.5, .5)*.55)[:, None]; dust = sstep(.1, .8, up)*sstep(-.1, .5, n2)*.22*(1-hd); base = mix(base, c(.15, .122, .090), dust*(1-.5*g))
    # scars: pale, slightly raised, left side heavier
    sc = T['scar']; base = mix(base, c(.200, .135, .115)*(1+.25*n3)[:, None], np.clip(sc, 0, 1)*.75)
    kr = T['crest']; gl = .5+.5*np.sin(q[:, 2]*230+6*n3+4*n2); ker = mix(np.broadcast_to(c(.052, .040, .031), (n, 3)), c(.135, .105, .072), sstep(.28, .08, q[:, 2]+.05*n3)*.8)*(.80+.30*gl+.25*n3)[:, None]; base = mix(base, ker, kr)
    # feet: mud and worn keratin scutes
    mud = sstep(.62, .12, y+.22*n2+.05*n3)*(z < 1.6); base = mix(base, c(.060, .045, .031)*(1+.3*n3)[:, None], mud*(.55+.4*g)); ml = sstep(2.55, 2.3, y+.1*n2)*sstep(1.9, 1.6, y*0+2-ao)*0; base = mix(base, c(.10, .078, .055), ml)
    mo = T['mouth']; deep = sstep(.75, .05, q[:, 2]); wet = mix(np.broadcast_to(c(.335, .125, .105), (n, 3)), c(.13, .030, .030), deep*.9)*(1+.18*n3+.12*n2)[:, None]; pig = sstep(.15, .6, N3(P, 7, 3, 12)); wet = mix(wet, c(.085, .045, .045), pig*.55*(1-deep)); lipd = sstep(.05, .5, mo)*sstep(1., .55, mo); base = mix(base, c(.045, .030, .027), sstep(.0, .25, mo)); base = mix(base, wet, sstep(.35, .85, mo)); base = mix(base, base*.45, lipd*.4)
    lid = hd*sstep(.080, .060, e); base = mix(base, c(.030, .022, .019), lid*.8)
    base = np.clip(base*(.62+.38*ao)[:, None], .006, .55); rough = .74+.12*g+.06*n3-.06*np.clip(keel, 0, 1)-.05*sstep(.0, .5, idh-.5); rough = lerp(rough, .52+.1*n3, kr); rough = lerp(rough, .92, mud*.8); rough = lerp(rough, .30+.10*n3, sstep(.4, .8, mo)); rough = lerp(rough, .55, lid*.7); rough = lerp(rough, .6, np.clip(sc, 0, 1)*.6)
    thin = np.clip(.75*sstep(.4, .9, mo)+.10*T['throat']*(1-g)+.25*hd*sstep(.05, .0, e-.06), 0, 1); return base, rough, thin
SCARS = [[(.262, .245, .60), (.258, .150, .70), (.236, .060, .82)], [(.262, .210, .53), (.262, .120, .61), (.246, .045, .70)], [(.248, .270, .68), (.247, .175, .79), (.226, .085, .92)], [(-.225, .225, .86), (-.222, .140, .93)]]   # head space
BSCARS = [[(.80, 3.75, 1.05), (.90, 3.42, 1.32), (.88, 3.10, 1.62)], [(.78, 3.70, 1.22), (.90, 3.36, 1.48), (.87, 3.06, 1.75)], [(.42, 3.55, -1.35), (.46, 3.30, -1.62)], [(-.70, 3.35, .35), (-.72, 2.95, .55)], [(-.72, 3.25, .22), (-.73, 2.90, .40)]]
def scar_field(P):
    d = np.full(len(P), 9., np.float32)
    for L, w in [(spline(np.array(x), 12)@HR.T+HEAD, .008) for x in SCARS]+[(spline(np.array(x), 14), .020) for x in BSCARS]:
        near = np.linalg.norm(P-L.mean(0), axis=1) < .6; Q = P[near]
        if len(Q): v = np.min(np.stack([seg_dist(Q, L[i], L[i+1]) for i in range(len(L)-1)]), 0)/w; d[near] = np.minimum(d[near], v)
    return np.clip(1.5-d, 0, 1)
def parts(sk, slot, lod=0):
    """explicit geometry in the CLOSED rest pose: (bone or weight function, part)"""
    rng = np.random.default_rng(5); O = []; hw = lambda p: (np.asarray(p, float)@HR.T)+HEAD; ns = (7, 5, 4)[lod]; nr = (6, 4, 3)[lod]
    for q, sfx in ((1, 'L'), (-1, 'R')):
        e = hw(EYE*A(q, 1, 1)); d = HR@(EYE_DIR*A(q, 1, 1)); O.append(('eye_'+sfx, eyeball(e, EYE_R, d, slot('eye'), *((20, 10), (12, 6), (8, 4))[lod])))
        if lod < 2: O.append(('lid_'+sfx, eyelid(e, EYE_R, d, slot('lid'), nu=(14, 8)[lod], nv=(5, 3)[lod])))
        if lod < 2:
            for z in (1.402, 1.368, 1.325, 1.275, 1.215, 1.145, 1.068, .985, .900, .815, .732, .652, .578, .510, .448, .392)[::1+lod]:
                L = curve([(.38, .055), (.55, .078), (.8, .108), (1.0, .132), (1.14, .112), (1.24, .078), (1.40, .064)])(z)*rng.uniform(.80, 1.12)*(1 if rng.random() > .13 else .55)*(1.1 if lod else 1); x = q*max(WID(z)-.047, .016); r = .0205*(L/.12)**.55*(1.25 if lod else 1); y = LIP(z)+.052; out = nrm(A(q*1., 0, sstep(1.15, 1.42, z)*2.2))
                O.append(('head', cone(hw([(x, y, z), (x+q*.004, y-.45*L, z-.02*L), (x+q*.002, y-.80*L, z-.12*L), (x-q*.003, y-L, z-.27*L)]), ([(0, r), (.35, r*.98), (.7, r*.66), (.92, r*.26), (1, r*.05)], nr), ns, [(0, .72), (1, .55)], HR@out, slot('tooth', int(rng.integers(6))))))
            for z in (1.348, 1.308, 1.255, 1.19, 1.115, 1.035, .950, .865, .780, .700, .622, .548, .478, .415)[::1+lod]:
                L = curve([(.38, .045), (.6, .064), (.9, .088), (1.15, .098), (1.25, .076), (1.36, .05)])(z)*rng.uniform(.8, 1.12)*(1 if rng.random() > .13 else .55); x = q*max(WLO(z)-.040, .012); r = .0175*(L/.10)**.55*(1.25 if lod else 1); y = LIP(z)-.058; out = nrm(A(q*1., 0, sstep(1.1, 1.36, z)*2.2))
                O.append(('jaw', cone(hw([(x, y, z), (x+q*.003, y+.45*L, z), (x+q*.002, y+.8*L, z-.09*L), (x-q*.002, y+L, z-.22*L)]), ([(0, r), (.35, r*.98), (.7, r*.66), (.92, r*.26), (1, r*.05)], nr), ns, [(0, .72), (1, .55)], HR@out, slot('tooth', int(rng.integers(6))))))
        if lod < 2:
            m = A(q, 1, 1); cl = lambda root, dr, L, r, b, i, drop: O.append((b, cone(np.array([root, root+dr*L*.4+A(0, .012, 0), root+dr*L*.75-A(0, drop*.35, 0), root+dr*L-A(0, drop, 0)]), ([(0, r), (.4, r*.80), (.8, r*.36), (1, r*.08)], (7, 4)[lod]), (9, 6)[lod], [(0, 1.05), (1, 1.25)], (0, 1, 0), slot('claw', i))))
            for i, T in enumerate(TOES): t = spline(A(T), 6)*m; dr = nrm((t[-1]-t[-2])*A(1, .0, 1)); cl(t[-1]*A(1, 1, 1)+A(0, .012, 0)-dr*.03, dr, (.20, .25, .20)[i], (.050, .058, .050)[i], 'toe_'+sfx, i, .085)
            cl(A(.345, .345, .29)*m, nrm(A(-.2, -.55, .75)*m), .15, .036, 'foot_'+sfx, 1, .05)
            for i, T in enumerate(FINGERS): t = A(T)*m; dr = nrm(t[-1]-t[-2]); cl(t[-1]-dr*.012, nrm(dr+A(0, 0, .3)), .125, .025, 'finger_'+sfx, i, .035)
    if lod < 2:
        T = [(0, LIP(z)-.03-d+h, z) for z, d, h in ((.16, .05, .02), (.35, .07, .035), (.6, .07, .04), (.85, .06, .035), (1.05, .05, .028), (1.17, .04, .02))]; O.append((lambda p: tongue_w(p), cone(hw(T), ([(0, .10), (.3, .125), (.6, .105), (.85, .070), (1, .012)], (12, 6)[lod]), (12, 7)[lod], [(0, .38), (1, .26)], (0, 1, 0), slot('tongue'))))
    return O
def tongue_w(P): z = hs(P)[:, 2]; b = sstep(.30, .50, z); c = sstep(.62, .86, z); return {'jaw': 1-b, 'tongue1': b*(1-c), 'tongue2': b*c}
INFO = {'id': 'tyrant', 'length': 12.5, 'hipHeight': 3.6, 'shoulderHeight': 3.3, 'mass': 8200, 'biped': True, 'walkSpeed': 2.1, 'trotSpeed': 4.2, 'runSpeed': 8.2, 'turnRate': .75, 'bodyRadius': 1.15,
        'hit': [('head', .62, 'head'), ('jaw', .42, 'head'), ('neck2', .62, 'body'), ('neck4', .55, 'body'), ('spine1', .95, 'body'), ('spine3', 1.0, 'body'), ('pelvis', .85, 'body'), ('tail1', .62, 'tail'), ('tail3', .45, 'tail'), ('tail5', .32, 'tail'), ('tail7', .22, 'tail'), ('thigh_L', .52, 'leg'), ('thigh_R', .52, 'leg'), ('shin_L', .32, 'leg'), ('shin_R', .32, 'leg'), ('foot_L', .24, 'leg'), ('foot_R', .24, 'leg')]}
