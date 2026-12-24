"""FISH: .7 m deep-bodied river fish. Teal back, mirror flanks with an orange stripe and dark bars, scarlet rayed fins. Origin at the body centre; sculpted Y0 higher so the ground rules of the kit never touch it."""
from species.base import *
Y0 = .15; y = lambda R: [(r[0]+Y0, *r[1:]) for r in R]
def fin(R, E, S, bow=0., nv=4):
    """double-sided rayed sheet between a root line and a free edge"""
    R, E = A(R), A(E); nu = len(R); P = []; UV = []
    for i in range(nu):
        for j in range(nv): v = j/(nv-1); P.append(lerp(R[i], E[i], v)+A(bow*np.sin(np.pi*v), 0, 0)); UV.append((lerp(S[0], S[2], i/(nu-1)), lerp(S[1], S[3], v)))
    P = A(P); I = np.arange(nu*nv).reshape(nu, nv); q = np.stack([I[:-1, :-1], I[1:, :-1], I[1:, 1:], I[:-1, 1:]], -1).reshape(-1, 4); F = np.vstack([q[:, [0, 1, 2]], q[:, [0, 2, 3]]]); N = tri_normals(P, F); k = len(P); return dict(p=np.vstack([P, P]), f=np.vstack([F, F[:, ::-1]+k]), n=np.vstack([N, -N]), uv=np.array(UV+UV))
def line(P, n): return spline(A(P), n)
def more_parts(b, q, sx, slot, lod):
    O = []; f = b.f; S = slot('fin'); n = (16, 9, 5)[lod]; nv = (5, 3, 2)[lod]; g = lambda L: line([(x, yy+Y0, z) for x, yy, z in L], n)*f; m = A(q, 1, 1); C = {'spine1': .055, 'pelvis': -.01, 'tail1': -.07, 'tail2': -.13}
    def wt(P):
        z = P[:, 2]/f; k = list(C); c = np.array([C[i] for i in k]); t = np.clip(np.interp(-z, -c, np.arange(4)), 0, 3); return {i: np.clip(1-np.abs(t-j), 0, 1) for j, i in enumerate(k)}
    if q > 0:
        O.append((wt, fin(g([(0, .078, .085), (0, .076, .02), (0, .056, -.06), (0, .034, -.14)]), g([(0, .105, .075), (0, .165, .0), (0, .105, -.10), (0, .058, -.185)]), S, 0, nv))); O.append((wt, fin(g([(0, -.066, -.045), (0, -.050, -.09), (0, -.030, -.15)]), g([(0, -.090, -.055), (0, -.128, -.115), (0, -.055, -.192)]), S, 0, nv)))
        O.append(('tail4', fin(g([(0, .028, -.222), (0, .010, -.236), (0, -.010, -.236), (0, -.028, -.222)]), g([(0, .125, -.352), (0, .050, -.315), (0, .0, -.292), (0, -.050, -.315), (0, -.125, -.352)]), S, 0, nv+1)))
    O.append((b.sp[-1], fin(g([(.050, -.022, .148), (.050, -.034, .142), (.049, -.046, .138)])*m, g([(.095, -.028, .055), (.092, -.060, .045), (.078, -.082, .062)])*m, S, 0, nv))); O.append(('spine1', fin(g([(.022, -.080, .075), (.020, -.080, .058), (.017, -.078, .042)])*m, g([(.044, -.128, .030), (.040, -.128, .008), (.026, -.112, -.004)])*m, S, 0, nv))); return O
def extra(b, s, o):
    m = dict(mirror=True); o.stroke([(.030, Y0+.060, .205), (.050, Y0+.020, .188), (.050, Y0-.025, .190), (.030, Y0-.060, .210)], .006, -.0022, 0, **m); o.stroke([(.030, Y0+.055, .214), (.050, Y0+.018, .199), (.048, Y0-.022, .202)], .012, .0016, 0, **m)
def scale_extra(b, P, N, q, r, asp, am): h = sstep(-.10, .02, q[:, 2]); return lerp(.058, .017, h), lerp(.92, 1., h), lerp(1.0, .22, h)
def pattern(b, T): z = T['P'][:, 2]/b.f; return sstep(.35, .75, np.sin(z*2*np.pi/.052+.8*T['n1'])+.35*T['n2'])*sstep(-.35, .35, (T['P'][:, 1]/b.f-Y0)/.06)*(1-T['hd'])*.75
def paint_extra(b, T, base, mix):
    P = T['P']/b.f; h = (P[:, 1]-Y0)/.085; n2, n3 = T['n2'], T['n3']; c = mix(np.broadcast_to(np.array((.50, .53, .50)), base.shape), np.array((.022, .150, .150)), sstep(.22, .62, h+.08*n2)); c = mix(c, np.array((.012, .045, .050)), sstep(.6, .95, h)); c = mix(c, np.array((.55, .52, .44)), sstep(-.45, -.8, h)); bar = pattern(b, T); c = mix(c, np.array((.015, .055, .060)), bar*sstep(-.2, .2, h)*.8); st = sstep(.20, .11, np.abs(h-.02+.03*n2)); c = mix(c, np.array((.55, .20, .020)), st*sstep(-.24, -.18, P[:, 2])*.92)
    q = T['q']; e = np.linalg.norm(q*np.where(q[:, :1] > 0, 1, M3)-b.EYE, axis=1); return mix(c, np.array((.50, .085, .025)), T['hd']*sstep(.62, .45, q[:, 2])*sstep(.05, -.15, q[:, 1])*.8)
class FI(Beast):
    def torso(b, s): pass
    def paint(b, T): c, r, t = Beast.paint(b, T); return c, np.clip(r*.42, .16, .5), t
D5 = [(.01, .004, 0), (.01, .003, 0), (.01, .002, 0), (.01, .001, 0), (.01, .001, .01)]; R5 = dict(top=.005, knee=.004, calf=.004, ankle=.003, ball=.003)
b = FI(ID='fish', SCALE=.0583, headlen=.130, PITCH=2, OPEN=12, WALL=1., eye=(.292, .165, .74), eye_r=.092, eye_dir=(.96, .10, .26), nostril=(.135, .175, 1.14), nostril_r=.020, lips=False, corner=.95, brow=0, HEADWARP=1.35, VOX=.0195, FACES=10200, LOD=(3600, 1000), row=0, ribs=0, folds=False, limbs=False, OFF=(0, Y0/.0583, 0),
    spine=y([(0, -.03), (.002, .04), (.002, .09), (0, .14)]), neck=y([(0, .14), (0, .18), (0, .22)]), tail=y([(0, -.04), (0, -.10), (0, -.155), (0, -.20), (0, -.24)]), hind=D5, fore=D5, hr=R5, fr=R5, hind_toes=[], cuts=(-.12, 0., .10), SOLE=.05,
    trunk=y([(0, -.245, .006, .026, .026, 2, 2, 0), (0, -.21, .013, .031, .031, 2, 2, 0), (0, -.16, .025, .044, .044, 2, 2, 0), (0, -.09, .040, .064, .064, 2, 2, 0), (0, -.01, .052, .082, .080, 2, 2, 0), (.002, .07, .056, .089, .088, 2, 2, 0), (.002, .14, .054, .084, .084, 2, 2, 0), (0, .19, .048, .073, .074, 2, 2, 0), (0, .235, .025, .045, .045, 2, 2, 0)]), neckloft=y([(0, .13, .053, .084, .084, 2, 2), (0, .17, .050, .078, .078, 2, 2), (0, .205, .045, .068, .069, 2, 2), (0, .235, .036, .054, .055, 2, 2), (0, .255, .018, .03, .03, 2, 2)]),
    lip=[(-.2, -.05), (.5, -.07), (1.0, -.06), (1.45, -.03)], dor=[(-.2, .76), (0, .70), (.3, .59), (.6, .455), (.9, .305), (1.15, .180), (1.34, .080), (1.41, .035), (1.452, -.02)], wid=[(-.2, .52), (0, .49), (.3, .425), (.6, .345), (.9, .255), (1.2, .160), (1.34, .105), (1.41, .065), (1.456, .015)], chin=[(-.1, -.74), (0, -.72), (.3, -.62), (.6, -.50), (.9, -.37), (1.2, -.235), (1.33, -.165), (1.395, -.085)],
    feat=1, feat_r=(.012, .014), scale=.05, head_scale=.017, grain=.6, pal=dict(back=(.02, .12, .12), side=(.5, .52, .5), belly=(.55, .53, .46), dark=(.012, .04, .045), warm=(.5, .4, .3), ash=(.5, .52, .5), head=(.35, .42, .36), wet=(.38, .16, .14), bands=0, mask=0),
    parts=dict(iris_in=(.62, .50, .12), iris_out=(.55, .20, .03), sclera=(.10, .09, .07), pupil_slit=1., pupil_r=.24, fin=(.52, .070, .025), fin_out=(.50, .10, .03), fin_edge=(.10, .015, .012), fin_root=(.40, .20, .08), fin_rays=15, fin_rim=(.82, .97)), slots={'fin': (1764, 1856, 2048, 2048)},
    extra=extra, more_parts=more_parts, scale_extra=scale_extra, pattern=pattern, paint_extra=paint_extra, spec=dict(length=.7, hipHeight=.1, shoulderHeight=.1, mass=4, biped=False, fish=True, swimmer=True, swimSpeed=3.4, walkSpeed=.5, trotSpeed=1.2, runSpeed=3.4, turnRate=4, bodyRadius=.1))
b.export(globals())
