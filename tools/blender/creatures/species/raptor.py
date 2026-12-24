"""RAPTOR: 3.4 m pack hunter, hip 1.05 m. Plumage lies flat like a kiwi's coat, long forearm blades and a tail fan, bare scaly face and shins, raised sickle claw."""
from species.base import *
def blade(root, tip, w, up, slot, bend=0.):
    """one stiff feather: thin, slightly bowed double-sided strip, root to tip"""
    root, tip = A(root), A(tip); d = tip-root; L = np.linalg.norm(d); d /= L; s = nrm(np.cross(d, up)); n = np.cross(s, d); T = np.array((0, .15, .45, .75, .93, 1)); W = np.array((.25, .7, 1, .95, .6, .08))*w; P = []; UV = []
    for t, wd in zip(T, W):
        c = root+d*L*t+n*bend*L*(4*t*(1-t))*.25-n*bend*L*t*t*.5
        for k in (-1, 0, 1): P.append(c+s*wd*k-n*abs(k)*w*.18); UV.append((slot[0]+(slot[2]-slot[0])*(.5+.48*k), slot[1]+(slot[3]-slot[1])*(.02+.96*t)))
    P = np.array(P); q = [(3*i+j, 3*i+j+1, 3*i+j+4, 3*i+j+3) for i in range(5) for j in range(2)]; F = np.array([t for a, b, c, d_ in q for t in ((a, b, c), (a, c, d_))]); N = tri_normals(P, F); m = len(P); return dict(p=np.vstack([P, P]), f=np.vstack([F, F[:, ::-1]+m]), n=np.vstack([N, -N]), uv=np.array(UV+UV))
def more_parts(b, q, sx, slot, lod):
    O = []; m = A(q, 1, 1); f = b.f; E, W, F = b.fore[1], b.fore[2], b.fore[3]; st = 1+lod; rng = np.random.default_rng(3)
    for i in range(0, 14, st):      # forearm and hand blades, sweeping back and down
        t = i/13; r = lerp(E, W, t/.62) if t < .62 else lerp(W, F, (t-.62)/.38); L = lerp(.17, .27, np.sin(np.pi*min(t*1.1, 1)**.8))*f*rng.uniform(.93, 1.07); d = nrm(A(.42, lerp(-.25, -.55, t), lerp(-1., -.55, t))); O.append((('forearm_' if t < .62 else 'hand_')+sx, blade(r*m, (r+d*L)*m, .021*f*st**.6, A(q*.9, .5, 0), slot('feather'), .12)))
    for k in range(0, 22, st):       # tail fan along the last third
        t = k/21; zz = lerp(b.tail[2][2], b.tail[-1][2], t*.98); j = max(i for i in range(len(b.tail)-1) if b.tail[i][2] >= zz-1e-6); r = lerp(b.tail[j], b.tail[j+1], (zz-b.tail[j][2])/(b.tail[j+1][2]-b.tail[j][2])); L = lerp(.13, .36, t**.8)*f; a = lerp(.42, .16, t); O.append((f'tail{j+1}', blade(r+A(q*.012*f, .004*f, 0), r+A(q*np.sin(a)*L, -.02*f, -np.cos(a)*L), lerp(.022, .036, t)*f*st**.6, A(0, 1, 0), slot('feather'), .08)))
    if q > 0: O.append((f'tail{len(b.tail)-1}', blade(b.tail[-1]+A(0, .01*f, .05*f), b.tail[-1]+A(0, 0, -.33*f), .03*f, A(0, 1, 0), slot('feather'), .06)))
    for k in range(0, 7, st):       # short nape crest
        t = k/6; p = b.h((.05*(1+(k % 2)), float(b.DOR(.30-.42*t))-.02, .30-.42*t)); O.append(('head', blade(p*m, (p+b.HR@nrm(A(.22, .16, -1))*.070*f*(1+.4*t))*m, .010*f, A(q, .2, 0), slot('feather'), .1)))
    F0 = b.hind[3]; k = A(F0[0]-.030*f, F0[1]+.020*f, F0[2]+.03*f); O.append(('foot_'+sx, cone(np.array([k, k+A(0, .035, .035)*f, k+A(0, .040, .075)*f, k+A(0, .0, .100)*f])*m, ([(0, .011*f), (.4, .0095*f), (.8, .005*f), (1, .001*f)], (7, 4)[lod]), (8, 5)[lod], [(0, .7), (1, .6)], (0, 1, 0), slot('claw', 0))))     # sickle claw
    return O
def extra(b, s, o):
    F = b.hind[3]*b.SCALE; o.muscle([F+A(-.012, .03, -.005), F+A(-.028, .040, .018), F+A(-.030, .024, .036)], [(0, .015), (1, .012)], 1, k=.006, spindle=False, tag='leg_L', mirror=True)
def bare(b, P, q): e = sstep(.55, .75, q[:, 2]); return np.maximum(e*(np.abs(q[:, 0]) < .5)*(np.linalg.norm(q-A(0, .1, .8), axis=1) < 1.), sstep(b.hind[2][1]*1.35, b.hind[2][1]*1.0, P[:, 1]))
def scale_extra(b, P, N, q, r, asp, am):
    k = bare(b, P, q); e = np.linalg.norm(q*A(1, 1, 1)-b.EYE*np.where(q[:, :1] > 0, 1, M3), axis=1); k = np.maximum(k, sstep(.20, .13, e)); hd = np.linalg.norm(q-A(0, .1, .3), axis=1) < .9; fr = np.where(hd, .016, .030); return lerp(fr, np.minimum(r, .016), k), lerp(3.8, asp, k), lerp(.5, 1., k)
def pattern(b, T): z = T['P'][:, 2]; return sstep(.15, .6, np.sin(z*5.2+1.4*T['n1'])+.5*T['n2'])*sstep(-.2, .45, T['up'])*(1-T['hd'])*.9
def paint_extra(b, T, base, mix):
    q, P = T['q'], T['P']; k = bare(b, P, q); D = T['D']; st = .5+.5*np.sin(D[:, 4]*40); base = base*(1+.30*(st-.5)*(1-k))[:, None]; base = mix(base, np.array((.105, .078, .060)), k*T['hd']*.75); base = mix(base, np.array((.085, .066, .046)), k*(1-T['hd'])*.8); e = np.abs(q[:, 1]-b.EYE[1]-.25*(b.EYE[2]-q[:, 2])*0); stripe = T['hd']*sstep(.075, .03, e+.02*T['n3'])*sstep(.75, .55, q[:, 2]); base = mix(base, np.array((.016, .013, .012)), stripe*.9); return mix(base, np.array((.235, .20, .15)), T['hd']*(1-k)*sstep(.0, -.12, q[:, 1])*.7)
b = Beast(ID='raptor', SCALE=.28, headlen=.325, PITCH=9, OPEN=24, WALL=.62, eye=(.170, .165, .42), eye_r=.060, eye_dir=(.80, .06, .60), nostril=(.070, .085, 1.27), nostril_r=.018, lips=True, corner=.34, brow=.030, fluff=.8, row=0, folds=False, ribs=0,
    spine=[(1.03, -.03), (1.05, .13), (1.065, .30), (1.08, .46), (1.10, .60)], neck=[(1.10, .60), (1.17, .72), (1.29, .82), (1.43, .87), (1.57, .92)], tail=[(1.02, -.15), (1.01, -.42), (1.02, -.72), (1.04, -1.04), (1.06, -1.38), (1.08, -1.72), (1.10, -2.06)],
    hind=[(.085, 1.0, .0), (.118, .70, .185), (.112, .37, -.035), (.112, .052, .065), (.114, .015, .215)], fore=[(.105, .965, .56), (.165, .82, .43), (.155, .84, .63), (.148, .77, .72), (.140, .68, .79)],
    trunk=[(1.10, -2.08, .004, .005, .005, 2, 2, 0), (1.09, -1.95, .013, .014, .014, 2, 2, 0), (1.07, -1.5, .021, .024, .024, 2, 2, 0), (1.045, -1.1, .029, .034, .035, 2, 2, 0), (1.025, -.75, .042, .050, .052, 2, 2, 0), (1.015, -.42, .062, .076, .084, 2, 2, 0), (1.02, -.16, .090, .105, .130, 2, 2, 0), (1.04, .05, .115, .118, .170, 2, 2, -.05), (1.05, .25, .138, .120, .185, 2, 2.1, -.1), (1.06, .42, .140, .115, .185, 2, 2.1, -.1), (1.08, .55, .118, .105, .165, 2, 2, 0), (1.10, .65, .080, .085, .115, 2, 2, 0), (1.12, .72, .03, .04, .05, 2, 2, 0)],
    neckloft=[(1.08, .52, .085, .085, .11, 2, 2), (1.11, .62, .092, .092, .115, 2, 2), (1.18, .73, .078, .082, .088, 2, 2), (1.29, .82, .064, .070, .072, 2, 2), (1.42, .87, .058, .062, .062, 2, 2), (1.54, .91, .056, .058, .058, 2, 2), (1.59, .95, .035, .04, .04, 2, 2)],
    hr=dict(top=.125, knee=.046, calf=.056, ankle=.026, ball=.030), fr=dict(top=.058, knee=.024, calf=.026, ankle=.015, ball=.012), hind_toes=[(4, .145, .0165), (30, .125, .0155)], fingers=[[(.150, .785, .705), (.143, .72, .77), (.138, .665, .795)], [(.158, .785, .70), (.158, .715, .755), (.156, .67, .775)], [(.142, .79, .71), (.130, .75, .765), (.124, .715, .79)]], claw_kind='claw', claw_len=2.7, cuts=(-.95, -.12, .50),
    lip=[(-.2, .04), (.1, .02), (.3, -.02), (.6, -.055), (.9, -.05), (1.2, -.028), (1.45, .0)], dor=[(-.2, .22), (0, .315), (.2, .345), (.4, .325), (.6, .245), (.8, .195), (1.0, .172), (1.2, .160), (1.34, .140), (1.40, .105), (1.452, .02)],
    wid=[(-.2, .15), (0, .235), (.2, .245), (.4, .195), (.6, .140), (.9, .112), (1.2, .098), (1.34, .088), (1.41, .064), (1.44, .036), (1.456, .012)], chin=[(-.1, -.09), (0, -.14), (.2, -.185), (.5, -.185), (.9, -.165), (1.2, -.150), (1.33, -.135), (1.395, -.04)],
    teeth=dict(up=(16, .44, 1.40, [(.44, .050), (.8, .078), (1.1, .072), (1.4, .045)], .0135, .36, .040), lo=(16, .46, 1.34, [(.46, .040), (.8, .056), (1.34, .042)], .0115, .26, .045)), feat=1, feat_r=(.012, .014), scale=.020, head_scale=.0115, grain=1.6, SOLE=.075,
    pal=dict(back=(.055, .034, .019), side=(.120, .074, .038), belly=(.250, .205, .145), dark=(.017, .014, .013), warm=(.150, .070, .026), ash=(.085, .075, .062), head=(.080, .055, .036), bands=.85, mask=.35), parts=dict(iris_in=(.42, .25, .03), iris_out=(.20, .08, .010), sclera=(.05, .035, .025), pupil_slit=.92, pupil_r=.17, claw=(.022, .018, .016), claw_tip=(.055, .045, .035), feather=(.060, .034, .018), feather_tip=(.022, .017, .014)), slots={'feather': (1764, 1856, 2048, 2048)},
    extra=extra, more_parts=more_parts, scale_extra=scale_extra, pattern=pattern, paint_extra=paint_extra, spec=dict(length=3.4, hipHeight=1.05, shoulderHeight=1.05, mass=75, biped=True, walkSpeed=1.4, trotSpeed=4, runSpeed=11.5, turnRate=3.2, bodyRadius=.3))
b.hit = None
b.export(globals())
