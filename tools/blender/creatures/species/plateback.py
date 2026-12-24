"""PLATEBACK: 7.5 m arched browser, hip 2.6 m. Two alternating rows of tall swept plates in flame orange with cream rims over a sage and cream-spotted hide; four pale tail spikes; tiny beaked head carried low."""
from species.base import *
#        z    side height half-width (metres)
PL = [(2.44, 1, .20, .10), (2.22, -1, .27, .13), (1.98, 1, .36, .17), (1.70, -1, .47, .22), (1.40, 1, .60, .27), (1.06, -1, .74, .33), (.68, 1, .86, .37), (.26, -1, .92, .39), (-.18, 1, .88, .37), (-.62, -1, .76, .32), (-1.04, 1, .62, .27), (-1.44, -1, .48, .22), (-1.82, 1, .36, .17), (-2.18, -1, .26, .13), (-2.50, 1, .18, .10)]
def frame(b):
    o = []
    for z, s, h, w in PL:
        zz = z*b.f
        if z > 1.9: y, wd, up = [float(np.interp(zz, b.nk[:, 1], b.nk[:, c])) for c in (0, 2, 3)]
        else: y, wd, up, _ = b.prof(zz)
        e = .05; g = (lambda v: float(np.interp(v*b.f, b.nk[:, 1], b.nk[:, 0]+b.nk[:, 3])) if z > 1.9 else float(b.prof(v*b.f)[0]+b.prof(v*b.f)[2])); T = nrm(A(0, g(z+e)-g(z-e), 2*e*b.f)); U = nrm(np.cross(T, A(1, 0, 0))*A(1, 1, 1)); U = U*np.sign(U[1]); U = nrm(U+A(s*.20, 0, 0)); o.append((A(s*wd*.17, y+up*.93, zz), U, T, nrm(np.cross(U, T)), h*b.f, w*1.14*b.f))
    return o
def extra(b, s, o):
    for B, U, T, X, h, w in b.PF:
        P = [B-U*.12*w, B+U*.30*h-T*.02*h, B+U*.68*h-T*.09*h, B+U*h-T*.24*h]; s.muscle(np.array(P), [(0, w*.62), (.22, w*.96), (.42, w), (.70, w*.62), (.90, w*.24), (1, w*.05)], [(0, .34), (.25, .20), (.6, .17), (1, .5)], X, k=.05, spindle=False, tag='axial')
def plate(b, P):
    """mask, height 0..1, |across| 0..1, side of the sheet, plate index"""
    n = len(P); M = np.zeros(n); H = np.zeros(n); V = np.zeros(n); S = np.zeros(n); I = np.zeros(n, int)
    for i, (B, U, T, X, h, w) in enumerate(b.PF):
        d = P-B; t = d@U/h; c = np.abs(d@T+h*(.02+.22*np.clip(t, 0, 1)**2))/w; x = d@X; prof = np.interp(t, [0, .25, .45, .72, .92, 1.03], [.95, 1.05, 1.03, .68, .30, .15]); m = (t > .02)*(t < 1.06)*(c < prof+.16)*(np.abs(x) < .17*w+.03); k = m > M; M[k] = 1; H[k] = t[k]; V[k] = (c/np.maximum(prof, .1))[k]; S[k] = x[k]; I[k] = i
    return M*sstep(.02, .12, H), H, V, S, I
def label_extra(b, q, n, L): P = b.h(q); N = n@b.HR.T; m, h, v, s, i = plate(b, P); X = np.array([p[3] for p in b.PF])[i]; f = (N*X).sum(1) > 0; k = (m > .3); return np.where(k, 6+f, L), ['plate_L', 'plate_R']
def more_parts(b, q, sx, slot, lod):
    O = []; f = b.f; m = A(q, 1, 1)
    for z, L, dz in ((-3.42, .74, -.40), (-3.80, .62, -.62)):
        r = b.prof(z*f); c = A(0, r[0], z*f); d = nrm(A(1., .42, dz)); P = [c+d*.02*f, c+d*L*.4*f+A(0, .02, 0)*f, c+d*L*.75*f+A(0, .06, -.02)*f, c+d*L*f+A(0, .13, -.06)*f]; O.append(('tail%d' % (len(b.tail)-1 if z < -3.6 else len(b.tail)-2), cone(np.array(P)*m, ([(0, .078*f), (.12, .070*f), (.5, .050*f), (.85, .022*f), (1, .003*f)], (9, 5, 3)[lod]), (12, 7, 4)[lod], [(0, 1.), (1, .9)], (0, 1, 0), slot('spike'))))
    return O
def scale_extra(b, P, N, q, r, asp, am): m = plate(b, P)[0]; return lerp(r, .017, m), lerp(asp, 1.5, m), lerp(am, .55, m)
def keratin(b, q, P): n = N3(P, 9, 2, 4)*.02; return sstep(1.0, 1.06, q[:, 2]+n)*(np.abs(q[:, 0]) < .35)*(q[:, 2] < 1.7)*(np.abs(q[:, 1]+.15) < .7)
def pattern(b, T): P = T['P']; z = P[:, 2]; return sstep(.10, .45, np.sin(z*2.1+1.2*T['n1'])+.8*T['n2'])*sstep(-.5, .25, T['up']+.3*T['n1'])*(1-T['hd'])
def paint_extra(b, T, base, mix):
    P, q, n2, n3, D = T['P'], T['q'], T['n2'], T['n3'], T['D']; sp = N3(P, 2.3, 2, 21)+.25*n3; base = mix(base, np.array((.44, .40, .24)), sstep(.24, .34, sp)*sstep(-.75, -.2, T['up'])*(1-T['hd'])*.9); m, h, v, s, i = plate(b, P); r = np.clip(np.maximum(v, h*1.0), 0, 1.2)
    c = mix(np.broadcast_to(np.array((.50, .150, .030)), base.shape), np.array((.42, .045, .020)), sstep(.75, .1, h+.12*n2)); c = mix(c, np.array((.10, .022, .016)), sstep(.25, .7, np.sin(v*np.sign(s+1e-6)*9+n2*3+h*4))*sstep(.8, .2, h)*.55); c = mix(c, np.array((.52, .44, .27)), sstep(.72, .86, r+.05*n3)); c = mix(c, np.array((.05, .025, .02)), sstep(.60, .68, r+.05*n3)*sstep(.82, .74, r+.05*n3)*.85); base = mix(base, c, m); T['pl'] = m
    a = q*np.where(q[:, :1] > 0, 1, M3); return mix(base, np.array((.50, .44, .28)), T['hd']*sstep(-.10, -.2, q[:, 1])*.7)
b = Beast(ID='plateback', SCALE=.625, headlen=.55, PITCH=16, OPEN=15, WALL=.85, eye=(.222, .160, .46), eye_r=.050, eye_dir=(.93, .08, .33), nostril=(.105, .05, 1.10), nostril_r=.034, lips=False, corner=.55, brow=.014, HEADWARP=2.1, limb_k=2.4, VOX=.0195, FACES=14000, LOD=(5000, 1350), ribs=.004, row=0,
    spine=[(2.32, -.05), (2.32, .45), (2.22, .90), (2.04, 1.32), (1.80, 1.72)], neck=[(1.80, 1.72), (1.63, 2.08), (1.53, 2.45), (1.47, 2.82)], tail=[(2.26, -.50), (2.15, -1.10), (2.06, -1.70), (2.01, -2.30), (1.97, -2.90), (1.95, -3.48), (1.94, -4.08)],
    hind=[(.42, 2.15, 0), (.54, 1.35, .32), (.52, .54, -.03), (.52, .14, .12), (.53, .05, .42)], fore=[(.44, 1.38, 1.72), (.58, .88, 1.50), (.52, .38, 1.68), (.52, .115, 1.75), (.53, .05, 1.97)],
    trunk=[(1.94, -4.11, .012, .015, .015, 2, 2, 0), (1.94, -3.95, .045, .05, .05, 2, 2, 0), (1.95, -3.6, .068, .078, .08, 2, 2, 0), (1.97, -3.05, .100, .120, .130, 2, 2, 0), (2.0, -2.45, .150, .175, .200, 2, 2, 0), (2.06, -1.85, .215, .240, .300, 2, 2, 0), (2.14, -1.25, .310, .330, .440, 2, 2, 0), (2.23, -.65, .460, .470, .650, 2, 2, 0), (2.29, -.05, .640, .660, .880, 2, 2.05, -.05), (2.28, .55, .760, .740, .990, 2, 2.15, -.12), (2.12, 1.10, .740, .740, .930, 2, 2.15, -.12), (1.90, 1.55, .590, .620, .760, 2, 2.1, -.05), (1.70, 1.92, .400, .440, .520, 2, 2, 0), (1.60, 2.16, .16, .2, .24, 2, 2, 0)],
    neckloft=[(1.88, 1.50, .50, .52, .62, 2, 2), (1.72, 1.86, .39, .43, .49, 2, 2), (1.60, 2.16, .285, .31, .36, 2, 2), (1.52, 2.45, .195, .215, .245, 2, 2), (1.475, 2.72, .160, .175, .20, 2, 2), (1.465, 2.88, .09, .10, .12, 2, 2)],
    hr=dict(top=.50, knee=.205, calf=.205, ankle=.150, ball=.180), fr=dict(top=.33, knee=.150, calf=.160, ankle=.115, ball=.140), hind_toes=[(-24, .22, .072), (2, .25, .076), (30, .22, .070)], fore_toes=[(-34, .15, .055), (0, .18, .060), (34, .15, .055)], claw_kind='hoof', cuts=(-1.6, -.35, 1.42),
    lip=[(-.2, -.02), (.1, -.06), (.4, -.095), (.7, -.10), (1.0, -.095), (1.2, -.105), (1.34, -.13), (1.45, -.15)], dor=[(-.2, .22), (0, .29), (.2, .315), (.4, .31), (.6, .27), (.8, .225), (1.0, .18), (1.15, .135), (1.27, .08), (1.35, .025), (1.41, -.045), (1.452, -.12)], wid=[(-.2, .20), (0, .285), (.2, .305), (.4, .265), (.6, .215), (.8, .185), (1.0, .160), (1.15, .135), (1.27, .110), (1.35, .085), (1.41, .058), (1.456, .012)], chin=[(-.1, -.22), (0, -.28), (.2, -.325), (.5, -.315), (.8, -.29), (1.0, -.275), (1.15, -.265), (1.27, -.25), (1.34, -.225), (1.395, -.175)],
    teeth=dict(up=(10, .52, .94, .040, .013, .05, .035), lo=(10, .52, .92, .036, .012, .05, .035), blunt=.5), feat=1300, feat_r=(.030, .055), scale=.0195, head_scale=.0125, headdens=1.7, dens={'plate_L': 1.15, 'plate_R': 1.15},
    pal=dict(back=(.085, .135, .055), side=(.20, .235, .105), belly=(.46, .42, .28), dark=(.040, .066, .036), warm=(.28, .21, .075), ash=(.22, .25, .16), head=(.17, .20, .09), beak=(.10, .080, .055), bands=.75, mask=.5), parts=dict(iris_in=(.42, .16, .03), iris_out=(.16, .05, .01), sclera=(.045, .032, .024), pupil_slit=1., pupil_r=.19, tooth=(.36, .30, .20), claw=(.075, .062, .045), claw_tip=(.16, .13, .09), spike=(.20, .15, .09), spike_tip=(.55, .49, .36)), slots={'spike': (1764, 1856, 2048, 2048)},
    extra=extra, keratin=keratin, label_extra=label_extra, more_parts=more_parts, scale_extra=scale_extra, pattern=pattern, paint_extra=paint_extra, spec=dict(length=7.5, hipHeight=2.6, shoulderHeight=1.7, mass=4200, biped=False, walkSpeed=1.15, trotSpeed=2.2, runSpeed=4.4, turnRate=.7, bodyRadius=.95))
b.PF = frame(b); b.export(globals())
