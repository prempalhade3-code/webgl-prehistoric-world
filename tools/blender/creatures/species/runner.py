"""RUNNER: 2.2 m plains sprinter, hip .8 m. Sand and white plumage barred in black, bare blue neck, coral casque and wattles, toothless beak, black and white tail fan."""
from species.base import *
from species.raptor import blade
COR = np.array((.52, .085, .030)); BLU = np.array((.045, .20, .40)); INK = np.array((.016, .014, .014)); WHT = np.array((.53, .49, .42))
def more_parts(b, q, sx, slot, lod):
    O = []; m = A(q, 1, 1); f = b.f; E, W, F = b.fore[1], b.fore[2], b.fore[3]; st = (1, 2, 3)[lod]; rng = np.random.default_rng(4); S = slot('feather'); wd = st**.6
    for i in range(0, 9, st):       # arm plumes
        t = i/8; r = lerp(E, W, t/.7) if t < .7 else lerp(W, F, (t-.7)/.3); L = lerp(.11, .20, np.sin(np.pi*min(t*1.1, 1)**.8))*f*rng.uniform(.92, 1.08); d = nrm(A(.50, lerp(-.15, -.55, t), -1.)); O.append((('forearm_' if t < .7 else 'hand_')+sx, blade(r*m, (r+d*L)*m, .017*f*wd, A(q*.9, .5, 0), S, .12)))
    for k in range(0, 17, st):      # broad tail fan
        t = k/16; zz = lerp(b.tail[2][2], b.tail[-1][2], t*.99); j = max(i for i in range(len(b.tail)-1) if b.tail[i][2] >= zz-1e-6); r = lerp(b.tail[j], b.tail[j+1], (zz-b.tail[j][2])/(b.tail[j+1][2]-b.tail[j][2])); L = lerp(.10, .30, t**.7)*f; a = lerp(.55, .22, t); O.append((f'tail{j+1}', blade(r+A(q*.008*f, .003*f, 0), r+A(q*np.sin(a)*L, .01*f*t, -np.cos(a)*L), lerp(.018, .034, t)*f*wd, A(0, 1, 0), S, .10)))
    if q > 0: O.append((f'tail{len(b.tail)-1}', blade(b.tail[-1]+A(0, .01*f, .05*f), b.tail[-1]+A(0, .01*f, -.29*f), .034*f, A(0, 1, 0), S, .08)))
    return O
def head_extra(b, o, U, D): o.muscle([(0, .27, .52), (0, .42, .34), (0, .47, .10), (0, .34, -.14)], [(0, .05), (.4, .12), (.75, .12), (1, .05)], .42, (1, 0, 0), k=.04, spindle=False, **U)
def jaw_extra(b, o): o.muscle([(.05, -.13, .36), (.075, -.25, .33), (.085, -.38, .27)], [(0, .055), (.6, .072), (1, .042)], .55, (1, 0, 0), k=.035, spindle=False, layer='lower', tag='jaw', mirror=True)
def keratin(b, q, P): n = N3(P, 9, 2, 4)*.03; return sstep(.74, .82, q[:, 2]+n)*(np.abs(q[:, 0]) < .3)*(q[:, 2] < 1.7)*(np.abs(q[:, 1]+.1) < .75)
def neckm(b, P): return sstep(.985, 1.005, P[:, 1]/b.f+.008*N3(P, 6, 2, 5))*(P[:, 2]/b.f > .47)
def bare(b, P, q): return np.maximum(neckm(b, P), sstep(b.hind[2][1]*1.5, b.hind[2][1]*1.15, P[:, 1]))
def scale_extra(b, P, N, q, r, asp, am): k = bare(b, P, q); return lerp(.036, np.minimum(r, .015), k), lerp(4.2, asp, k), lerp(.42, .8, k)
def pattern(b, T):
    z = T['P'][:, 2]/b.f; y = T['P'][:, 1]/b.f; k = np.sin((z*1.0+.10*(y-.8))*2*np.pi/.105+.9*T['n1']+.5*T['n2']); return sstep(-.05, .30, k)*sstep(-.30, .15, T['up']+.25*sstep(.0, -.3, z))*sstep(.52, .40, z)*(1-T['hd'])
def paint_extra(b, T, base, mix):
    q, P, D, hd = T['q'], T['P'], T['D'], T['hd']; y, z = P[:, 1]/b.f, P[:, 2]/b.f; n3 = T['n3']; k = bare(b, P, q); base = base*(1+.28*(np.sin(D[:, 4]*40)*.5)*(1-k))[:, None]; nk = neckm(b, P)
    base = mix(base, WHT, sstep(.40, .47, z)*(1-nk)); base = mix(base, INK, sstep(.905, .915, y+.006*n3)*sstep(.965, .955, y+.006*n3)*(z > .47)*(1-hd)); base = mix(base, BLU*(1+.25*n3)[:, None], nk); base = mix(base, COR*.8, nk*(1-hd)*sstep(.35, .7, np.sin(D[:, 4]*31))*sstep(1.10, 1.0, y)*.8)
    leg = sstep(b.hind[2][1]*1.5, b.hind[2][1]*1.15, P[:, 1]); base = mix(base, np.array((.30, .22, .13)), leg); a = q*np.where(q[:, :1] > 0, 1, M3); base = mix(base, INK, hd*sstep(.085, .055, np.abs(a[:, 1]-b.EYE[1]+.03+.01*n3))*sstep(-.10, .0, q[:, 2])*sstep(.80, .74, q[:, 2])*.92)
    cas = sstep(.335, .37, q[:, 1]+.01*n3)*(np.abs(q[:, 0]) < .14)*hd; wat = sstep(-.16, -.20, q[:, 1])*sstep(.12, .2, q[:, 2])*sstep(.62, .55, q[:, 2])*hd; return mix(base, COR*(1+.3*n3)[:, None], np.maximum(cas, wat))
b = Beast(ID='runner', SCALE=.183, headlen=.20, PITCH=12, OPEN=22, WALL=.55, eye=(.178, .165, .40), eye_r=.074, eye_dir=(.93, .06, .34), nostril=(.060, .055, 1.02), nostril_r=.016, lips=False, gular=[(0, -.13, .34), (0, -.20, .16), (.0, -.34, .06), (0, -.52, .0)], gular_k=.8, corner=.32, brow=.018, fluff=.8, row=0, folds=False, ribs=0, FACES=13200, LOD=(5000, 1400),
    spine=[(.79, -.02), (.80, .10), (.805, .22), (.81, .33), (.82, .42)], neck=[(.82, .42), (.87, .50), (.96, .565), (1.07, .605), (1.17, .64), (1.24, .675)], tail=[(.785, -.10), (.78, -.30), (.79, -.52), (.80, -.75), (.81, -.97), (.82, -1.14)],
    hind=[(.072, .765, 0), (.095, .55, .150), (.090, .305, -.035), (.090, .040, .045), (.092, .012, .165)], fore=[(.078, .735, .39), (.110, .640, .32), (.104, .610, .44), (.102, .570, .49), (.100, .52, .53)],
    trunk=[(.822, -1.155, .003, .004, .004, 2, 2, 0), (.82, -1.09, .010, .010, .011, 2, 2, 0), (.81, -.95, .014, .015, .016, 2, 2, 0), (.80, -.72, .021, .024, .026, 2, 2, 0), (.79, -.48, .034, .042, .044, 2, 2, 0), (.785, -.27, .054, .068, .076, 2, 2, 0), (.79, -.10, .080, .096, .108, 2, 2, 0), (.80, .04, .100, .106, .130, 2, 2, -.05), (.805, .18, .114, .108, .145, 2, 2.1, -.1), (.81, .30, .112, .100, .145, 2, 2.1, -.1), (.815, .39, .094, .086, .125, 2, 2, 0), (.82, .46, .062, .064, .084, 2, 2, 0), (.83, .51, .024, .03, .035, 2, 2, 0)],
    neckloft=[(.815, .37, .068, .066, .085, 2, 2), (.835, .44, .068, .066, .080, 2, 2), (.88, .505, .052, .054, .060, 2, 2), (.96, .565, .038, .040, .043, 2, 2), (1.06, .60, .031, .033, .035, 2, 2), (1.15, .633, .029, .031, .032, 2, 2), (1.215, .662, .029, .031, .032, 2, 2), (1.245, .685, .018, .02, .022, 2, 2)],
    hr=dict(top=.092, knee=.033, calf=.041, ankle=.0165, ball=.0195), fr=dict(top=.038, knee=.0165, calf=.0165, ankle=.0105, ball=.0085), hind_toes=[(-25, .085, .0098), (2, .120, .0112), (27, .088, .0098)], fingers=[[(.106, .572, .485), (.103, .53, .525), (.100, .495, .535)], [(.099, .572, .488), (.095, .535, .518), (.092, .505, .528)]], claw_kind='claw', claw_len=2.2, cuts=(-.55, -.09, .36),
    lip=[(-.2, .04), (.1, .02), (.5, -.03), (1.0, -.045), (1.45, -.035)], dor=[(-.2, .22), (0, .33), (.2, .37), (.4, .34), (.6, .235), (.8, .155), (1.0, .118), (1.2, .092), (1.34, .066), (1.40, .040), (1.452, -.01)], wid=[(-.2, .16), (0, .24), (.2, .255), (.4, .205), (.6, .140), (.9, .100), (1.2, .080), (1.34, .064), (1.41, .046), (1.44, .028), (1.456, .012)], chin=[(-.1, -.10), (0, -.15), (.2, -.185), (.5, -.175), (.9, -.150), (1.2, -.135), (1.33, -.115), (1.395, -.055)],
    feat=1, feat_r=(.012, .014), scale=.020, head_scale=.0105, grain=1.5, SOLE=.075,
    pal=dict(back=(.36, .235, .110), side=(.45, .335, .19), belly=(.55, .52, .46), dark=(.018, .015, .014), warm=(.42, .22, .08), ash=(.46, .40, .30), head=(.05, .20, .38), beak=(.36, .27, .12), wet=(.32, .11, .10), bands=.95, mask=.5), parts=dict(iris_in=(.62, .30, .03), iris_out=(.40, .12, .01), sclera=(.05, .035, .025), pupil_slit=1., pupil_r=.20, claw=(.030, .025, .022), claw_tip=(.07, .06, .05), feather=(.52, .47, .39), feather_tip=(.018, .015, .014)), slots={'feather': (1764, 1856, 2048, 2048)},
    head_extra=head_extra, jaw_extra=jaw_extra, keratin=keratin, more_parts=more_parts, scale_extra=scale_extra, pattern=pattern, paint_extra=paint_extra, spec=dict(length=2.2, hipHeight=.8, shoulderHeight=.8, mass=22, biped=True, walkSpeed=1.2, trotSpeed=4, runSpeed=13, turnRate=4.5, bodyRadius=.2))
b.export(globals())
