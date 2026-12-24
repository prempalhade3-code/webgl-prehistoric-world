"""SKYWING: 4.2 m glider, 8+ m of wing. White downy body, long stiff neck, spear beak in yellow and black, scarlet and gold sail crest, cream wings with black hands and a red band.
The membrane is designed in the engine's glide pose (creature.js poseWings) and solved back through the skin weights to the folded rest pose."""
from species.base import *
WJ = [A(.2, 1.7, .5), A(.42, 1.38, .12), A(.5, .06, .62), A(.5, 1.95, -.6), A(.44, 3.1, -2.05)]
def fr3(d, n): d = nrm(d); n = nrm(n-d*(n@d)); return np.stack([d, n, np.cross(d, n)], 1)
def glide():
    M, T, p = [], [], WJ[0]
    for i, (dih, sw) in enumerate(zip((.12, .02, -.04, -.1), (-.28, .1, .34, .62))):
        r = WJ[i+1]-WJ[i]; c = np.cos(dih); m = fr3(A(c*np.cos(sw), np.sin(dih), -c*np.sin(sw)), A(0, 1, -.12))@fr3(r, A(1, 0, 0)).T; M.append(m); T.append(p-m@WJ[i]); p = p+m@r
    return M, T
M_, T_ = glide(); FJ = [M_[i]@WJ[i]+T_[i] for i in range(4)]+[M_[3]@WJ[4]+T_[3]]; BN = ('body', 'wing1', 'wing2', 'wing3', 'wing4')
def web(nu, nv):
    X = np.array([p[0] for p in FJ]); xs = np.r_[np.linspace(FJ[0][0], FJ[2][0], nu//2, endpoint=False), np.linspace(FJ[2][0], FJ[4][0]-.004, nu-nu//2)]; xw = FJ[2][0]; F = np.array(FJ); sp = lambda x: A(x, np.interp(x, X, F[:, 1]), np.interp(x, X, F[:, 2]))
    tx = [.15, FJ[1][0], lerp(FJ[1][0], xw, .55), xw, xw+.55, lerp(xw, FJ[3][0], .6), FJ[3][0], lerp(FJ[3][0], FJ[4][0], .55), FJ[4][0]]; ch = curve(list(zip(tx, [.50, .60, .50, .35, .43, .48, .41, .26, .004])))
    P = np.zeros((nu, nv, 3)); W = np.zeros((nu, nv, 5)); UV = np.zeros((nu, nv, 2)); ss = sstep
    for i, x in enumerate(xs):
        s = sp(x); t = np.clip((x-X[0])/(xw-X[0]), 0, 1); a = s+A(0, 0, .20*np.sin(np.pi*t)**.8*(t < 1)); c = float(ch(x)); e = s-A(0, .04*c, c)
        if i == 0: a, e = A(.12, 1.80, .62), A(.10, 1.46, -.06)
        for j, v in enumerate(np.linspace(0, 1, nv)):
            p = lerp(a, e, v)+A(0, .10*c*np.sin(np.pi*v)*(1-ss(4.2, 5.5, x)), 0); P[i, j] = p; back = max(s[2]-p[2], .04); w3 = float(ss(-.75, .75, np.arctan2(x-xw, back))); w4 = float(ss(X[3]-.22, X[3]+.22, x)); bo = float(1-ss(.2, .80, x)); w1 = (1-bo)*float(1-ss(X[1]-.15, X[1]+.35, x))*float(1-ss(.10, .55, v)); W[i, j] = [bo, w1, max(1-bo-w1, 0)*(1-w3), max(1-bo-w1, 0)*w3*(1-w4), max(1-bo-w1, 0)*w3*w4]
            if i == 0: W[i, j] = [1, 0, 0, 0, 0]
            UV[i, j] = (i/(nu-1), v)
    Mb = np.stack([np.eye(3)]+M_); Tb = np.stack([np.zeros(3)]+T_); A_ = np.einsum('uvb,bij->uvij', W, Mb); B_ = np.einsum('uvb,bi->uvi', W, Tb); R = np.zeros_like(P); prior = np.zeros_like(P)
    for i in range(nu):
        s = P[i, 0]; k = np.searchsorted(X, xs[i], 'right')-1; k = min(max(k, 0), 3); base = lerp(WJ[k], WJ[k+1], (xs[i]-X[k])/(X[k+1]-X[k])); prior[i] = lerp(base, base*A(1, 0, 1)+A(0, np.clip(base[1], .7, 2.2), 0), np.linspace(0, 1, nv)[:, None])
    lam = .05; R = np.linalg.solve(np.einsum('uvji,uvjk->uvik', A_, A_)+lam*np.eye(3), (np.einsum('uvji,uvj->uvi', A_, P-B_)+lam*prior)[..., None])[..., 0]; R[..., 1] = np.maximum(R[..., 1], .10); R[..., 0] = np.maximum(R[..., 0], .10)
    N = nrm(np.einsum('uvji,j->uvi', A_, A(0, 1, 0))); fl = np.einsum('uvij,uvj->uvi', A_, R)+B_; b.err = np.abs(fl-P).max(-1); return R, N, UV, W, xs, fl
def strip(R, N, UV, W, i0, i1, bones, cols, m, f, S, body):
    r, n, uv, w = (a[i0:i1+1] for a in (R, N, UV, W)); a, c = r.shape[:2]; I = np.arange(a*c).reshape(a, c); q = np.stack([I[:-1, :-1], I[1:, :-1], I[1:, 1:], I[:-1, 1:]], -1).reshape(-1, 4); F = np.vstack([q[:, [0, 1, 2]], q[:, [0, 2, 3]]]); p = (r*m*f).reshape(-1, 3); nn = (n*m).reshape(-1, 3); k = len(p)
    fn = np.cross(p[F[:, 1]]-p[F[:, 0]], p[F[:, 2]]-p[F[:, 0]]); F = np.where(((fn*nn[F[:, 0]]).sum(1) > 0)[:, None], F, F[:, ::-1]); ww = w.reshape(-1, 5)[:, cols]; ww = ww/ww.sum(1, keepdims=True); W2 = np.vstack([ww, ww]); t = uv.reshape(-1, 2)*A(S[2]-S[0], S[3]-S[1])+A(S[0], S[1])
    return (lambda P, W2=W2: {bn: W2[:, j] for j, bn in enumerate(bones)}), dict(p=np.vstack([p, p]), n=np.vstack([nn, -nn]), f=np.vstack([F, F[:, ::-1]+k]), uv=np.vstack([t, t]))
def more_parts(b, q, sx, slot, lod):
    nu, nv = ((44, 9), (22, 5), (14, 3))[lod]; R, N, UV, W, xs, _ = web(nu, nv); m = A(q, 1, 1); f = b.f; S = slot('web'); k = int(np.searchsorted(xs, (FJ[2][0]+FJ[3][0])/2)); w = lambda n: f'wing{n}_{sx}'; W = W.copy(); mid = xs >= xs[k]-1e-9; W[mid, :, 3] += W[mid, :, :3].sum(-1); W[mid, :, :3] = 0
    O = [strip(R, N, UV, W, 0, k, [b.sp[-1], w(1), w(2), w(3)], [0, 1, 2, 3], m, f, S, b), strip(R, N, UV, W, k, nu-1, [w(3), w(4)], [3, 4], m, f, S, b)]; ns = (9, 6, 4)[lod]; a, c, d = (WJ[i]*m*f for i in (2, 3, 4))
    O.append((w(3), cone(np.array([a+A(0, .03, 0)*f, lerp(a, c, .35), lerp(a, c, .7), c]), ([(0, .034*f), (.08, .036*f), (.9, .023*f), (1, .029*f)], (8, 4, 2)[lod]), ns, [(0, 1), (1, 1)], (1, 0, 0), slot('spar')))); O.append((w(4), cone(np.array([c, lerp(c, d, .4)+A(0, .02, .01)*f, lerp(c, d, .75)+A(0, .02, .01)*f, d]), ([(0, .029*f), (.1, .021*f), (.7, .012*f), (1, .004*f)], (8, 4, 2)[lod]), ns, [(0, 1), (1, 1)], (1, 0, 0), slot('spar'))))
    return O
def head_extra(b, o, U, D):
    o.muscle([(0, .0, .66), (0, .06, .42), (0, .13, .15), (0, .22, -.12), (0, .29, -.36)], [(0, .03), (.25, .085), (.5, .13), (.75, .115), (1, .018)], [(0, .7), (.3, .34), (.6, .24), (1, .4)], (1, 0, 0), k=.03, spindle=False, **U)
    o.muscle([(0, -.075, .60), (0, -.125, .80), (0, -.095, 1.0)], [(0, .012), (.5, .03), (1, .012)], .35, (1, 0, 0), k=.02, spindle=False, layer='lower', tag='jaw') if 0 else None
def crest(q): return sstep(.125, .15, q[:, 1]-.10*sstep(.1, .5, q[:, 2])*0+.10*sstep(.15, .55, q[:, 2]))*(np.abs(q[:, 0]) < .07)*(q[:, 2] > -.6)*(q[:, 2] < .62)*(q[:, 1] < .5)
def keratin(b, q, P): n = N3(P, 5, 2, 4)*.02; return sstep(.36, .42, q[:, 2]+n)*(np.abs(q[:, 0]) < .12)*(q[:, 2] < 1.6)*(np.abs(q[:, 1]+.05) < .6)*(1-crest(q))
def scale_extra(b, P, N, q, r, asp, am): k = np.maximum(sstep(-.10, .0, q[:, 2])*(np.abs(q[:, 0]) < .3), sstep(b.hind[2][1]*1.3, b.hind[2][1], P[:, 1])); return lerp(.030, np.minimum(r, .016), k), lerp(4.2, asp, k), lerp(.38, .7, k)
def pattern(b, T): P = T['P']/b.f; return sstep(.10, .5, np.sin((P[:, 2]+P[:, 1]*.7)*2*np.pi/.17+T['n1'])+.4*T['n2'])*sstep(.1, .55, T['up'])*(P[:, 1] < 2.0)*(1-T['hd'])*.8
def paint_extra(b, T, base, mix):
    q, P, n2, n3 = T['q'], T['P']/b.f, T['n2'], T['n3']; base = mix(base, np.array((.47, .25, .055)), sstep(2.05, 2.5, P[:, 1]+.05*n2)*(P[:, 2] > .8)*(1-T['hd'])*.85); arm = sstep(1.35, 1.0, P[:, 1])*(np.abs(P[:, 0]) > .33); base = mix(base, np.array((.05, .042, .040)), arm*.9); hd = T['hd']; a = np.abs(q[:, 1]-b.EYE[1]+.004*n3)
    base = mix(base, np.array((.018, .016, .016)), hd*sstep(.050, .036, a)*sstep(.0, .06, q[:, 2])*.95); c = crest(q); r = np.clip((q[:, 1]-.14)/.20, 0, 1); cc = mix(np.broadcast_to(np.array((.54, .30, .030)), base.shape), np.array((.50, .035, .018)), sstep(.12, .5, r+.1*n2)); cc = mix(cc, np.array((.03, .02, .02)), sstep(.2, .7, np.sin(q[:, 2]*46+2*n2))*sstep(.9, .3, r)*.45); T['cr'] = c; return mix(base, cc, c)
class SK(Beast):
    def paint(b, T):
        c, r, t = Beast.paint(b, T); q = T['q']; k = np.clip(T['crest'], 0, 1); s = k*sstep(1.02, 1.10, q[:, 2]+.02*T['n3']); g = (k*sstep(.85, .55, q[:, 2]))[:, None]; ao = (.6+.4*np.clip(T['ao'], 0, 1)); c = c*(1-s[:, None]*.93)+np.outer(s*ao*.93, (.022, .018, .018)); c = c*(1-g*.6)+np.outer(g[:, 0]*ao*.6, (.52, .17, .03)); return c, r, np.maximum(t, .5*T['cr'])
F_ = [WJ[0], WJ[1], A(.5, .13, .595), A(.5, .05, .65), A(.5, .02, .80)]
b = SK(ID='skywing', SCALE=.35, headlen=1.31, PITCH=16, OPEN=20, WALL=.30, carve=(.98, .92), soft=.40, gular=[(0, -.08, .24), (0, -.095, .10), (0, -.115, .0), (0, -.15, -.065)], gular_k=.36, eye=(.080, .062, .185), eye_r=.0225, eye_dir=(.95, .06, .28), nostril=(.045, .035, .52), nostril_r=.010, lips=False, corner=.28, brow=0, HEADWARP=1., fluff=.85, row=0, folds=False, ribs=0, VOX=.0185, FACES=12000, LOD=(5000, 1300), arm=('wing1', 'wing2', 'wing3', 'wing4'), wing=[p/.35 for p in WJ], main=(0, 0, 2048, 1400),
    spine=[(1.42, .0), (1.50, .15), (1.59, .31), (1.70, .48)], neck=[(1.70, .48), (1.88, .69), (2.12, .86), (2.40, 1.02), (2.66, 1.18), (2.86, 1.34)], tail=[(1.39, -.07), (1.345, -.20), (1.30, -.33)],
    hind=[(.125, 1.38, .02), (.185, .88, .24), (.180, .31, -.04), (.180, .036, .06), (.182, .012, .21)], fore=F_,
    trunk=[(1.30, -.35, .008, .01, .01, 2, 2, 0), (1.325, -.25, .034, .034, .034, 2, 2, 0), (1.365, -.12, .070, .070, .080, 2, 2, 0), (1.42, .0, .120, .115, .145, 2, 2, 0), (1.50, .15, .165, .145, .195, 2, 2, 0), (1.59, .30, .195, .155, .230, 2, 2, 0), (1.69, .47, .200, .160, .245, 2, 2, 0), (1.77, .60, .155, .13, .19, 2, 2, 0), (1.84, .70, .06, .06, .08, 2, 2, 0)],
    neckloft=[(1.70, .46, .165, .14, .20, 2, 2), (1.80, .61, .125, .115, .15, 2, 2), (1.90, .71, .098, .10, .115, 2, 2), (2.12, .86, .074, .078, .085, 2, 2), (2.40, 1.02, .063, .067, .073, 2, 2), (2.66, 1.18, .059, .064, .070, 2, 2), (2.82, 1.31, .060, .062, .066, 2, 2), (2.90, 1.40, .03, .03, .035, 2, 2)],
    hr=dict(top=.085, knee=.034, calf=.036, ankle=.0215, ball=.024), fr=dict(top=.085, knee=.047, calf=.047, ankle=.034, ball=.036), hind_toes=[(-26, .115, .0135), (-6, .140, .0145), (14, .135, .0145), (34, .110, .0130)], fore_toes=[(20, .11, .016), (50, .125, .0165), (82, .11, .016)], claw_kind='claw', claw_len=2.3, cuts=(-.02, .62), SOLE=.075,
    lip=[(-.2, .0), (.1, -.010), (.4, -.025), (1.0, -.020), (1.45, -.012)], dor=[(-.2, .09), (0, .125), (.15, .135), (.3, .115), (.5, .088), (.8, .066), (1.1, .047), (1.3, .031), (1.40, .016), (1.452, -.005)], wid=[(-.2, .06), (0, .088), (.15, .094), (.3, .074), (.5, .056), (.8, .046), (1.1, .041), (1.3, .035), (1.41, .025), (1.456, .010)], chin=[(-.1, -.065), (0, -.095), (.2, -.110), (.5, -.100), (.9, -.078), (1.2, -.070), (1.33, -.063), (1.395, -.045)],
    feat=1, feat_r=(.012, .014), scale=.019, head_scale=.0125, grain=1.4, headdens=1.25, pal=dict(back=(.40, .37, .33), side=(.52, .49, .43), belly=(.55, .53, .48), dark=(.10, .085, .075), warm=(.48, .36, .20), ash=(.46, .45, .42), head=(.52, .48, .40), beak=(.54, .36, .055), wet=(.20, .09, .07), mud=(.10, .075, .05), bands=.8, mask=0.),
    parts=dict(iris_in=(.55, .42, .06), iris_out=(.35, .18, .02), sclera=(.05, .035, .025), pupil_slit=1., pupil_r=.18, claw=(.028, .024, .022), claw_tip=(.07, .06, .05), spar=(.055, .045, .042), spar_tip=(.030, .025, .024), growth=3, web=(.50, .335, .175), web_out=(.075, .048, .040), web_edge=(.035, .026, .025), web_root=(.42, .25, .12), web_band=(.46, .13, .045), web_fade=(.40, .62)), slots={'web': (0, 1404, 2048, 1852), 'spar': (1764, 1856, 2048, 2048)},
    head_extra=head_extra, keratin=keratin, more_parts=more_parts, scale_extra=scale_extra, pattern=pattern, paint_extra=paint_extra, spec=dict(length=4.2, hipHeight=1.35, shoulderHeight=1.75, mass=110, biped=False, flyer=True, span=8, walkSpeed=1.1, trotSpeed=2.6, runSpeed=4.4, flySpeed=14, turnRate=1.6, bodyRadius=.5))
b.export(globals())
