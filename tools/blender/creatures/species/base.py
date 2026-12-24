"""Shared anatomy for new species. A species file fills a Beast with joints and stations (REAL metres), head curves (HEAD UNITS: z from -.2 at the nape to 1.45 at the snout tip) and a palette, then calls b.export(globals()).
Everything is sculpted in WORK units = metres / SCALE (animal about 12 long, so kernel constants fit) and scaled back by build.py at export."""
import numpy as np
from kit import *
from bake import N3
class Soft:
    """Sculpt proxy that widens the blends: pillar legs instead of strung beads"""
    def __init__(o, s, f): o.s, o.f = s, f
    def __getattr__(o, n):
        g = getattr(o.s, n)
        if n not in ('ell', 'cap', 'muscle') or o.f == 1: return g
        def w(*a, **k):
            if k.get('layer') is None: k['k'] = k.get('k', .05)*o.f
            return g(*a, **k)
        return w
class Sc:
    """Sculpt proxy that multiplies every length by f"""
    def __init__(o, s, f): o.s, o.f = s, f
    def r(o, r): return (np.array([(t, v*o.f) for t, v in r]) if np.ndim(r) == 2 else np.asarray(r, float)*o.f) if np.ndim(r) else r*o.f
    def kw(o, k): k = dict(k); k['k'] = k.get('k', .05)*o.f; return k
    def ell(o, c, r, **k): o.s.ell(A(c)*o.f, tuple(o.r(r)) if np.ndim(r) else r*o.f, **o.kw(k))
    def cap(o, a, b, ra, rb=None, **k): o.s.cap(A(a)*o.f, A(b)*o.f, ra*o.f, None if rb is None else rb*o.f, **o.kw(k))
    def bump(o, c, r, h, **k): o.s.bump(A(c)*o.f, tuple(o.r(r)), h*o.f, **k)
    def muscle(o, P, r, flat=1., thin=None, **k): o.s.muscle(np.array(P, float)*o.f, o.r(r), flat, thin, **o.kw(k))
    def stroke(o, P, r, h, kind=0, **k): o.s.stroke(np.array(P, float)*o.f, o.r(r), o.r(h), kind, **k)
    def loft(o, st, n, nth, cap=(0, 0), **k): a, t = profile_loft(st, n, nth); o.s.loft(a*o.f, t*o.f, cap=(cap[0]*o.f, cap[1]*o.f), **o.kw(k))
DEF = dict(PITCH=10., OPEN=18., JAW=(0, .0, .07), LOW=.010, WALL=1., VOX=.019, FACES=14500, LOD=(5200, 1500), HEADWARP=2.2, QUADRIFLOW=0, lips=True, corner=.30, nt=2.2, nb=2.8, nostril=(.12, .15, 1.27), nostril_r=.03, folds=True, ribs=.005, brow=.03,
           cuts=(-3.6, -.6, 2.3), SOLE=.13, limb_k=1., scale=.0185, aspect=1.12, head_scale=.0125, feat=700, feat_r=(.028, .046), row=1., relief=1., grain=1., tongue=True, teeth=None, claw_kind='claw', toe_r=1., fore_toes=None, lid_open=True, spec={}, hit=None, pal={}, parts={}, BREATH=None, slots={}, pattern=None, fluff=0., gular=None, gular_k=1., soft=1., carve=(1.395, 1.335), arm=('upperarm', 'forearm', 'hand', 'finger'), OFF=(0, 0, 0), limbs=True, main=(0, 0, 2048, 1856))      # gular: throat muscle path in head units, for upright necks
PAL = dict(back=(.050, .041, .033), side=(.128, .105, .078), belly=(.20, .172, .13), dark=(.021, .017, .014), warm=(.112, .07, .038), ash=(.098, .096, .088), head=(.09, .07, .05), mud=(.060, .045, .031), wet=(.30, .125, .105), beak=(.07, .055, .04), mask=.6, bands=.8)
class Beast:
    def __init__(b, **k):
        b.__dict__.update(DEF); b.__dict__.update(k); b.pal = {**PAL, **b.pal}; f = b.f = 1/b.SCALE; w = lambda L: [A(p)*f for p in L]
        yz = lambda L: [A(0, *p)*f for p in L]; b.spine, b.neck, b.tail = yz(b.spine), yz(b.neck), yz(b.tail); b.HEAD = b.neck[-1]; b.hind = w(b.hind); b.fore = w(b.fore); b.HR = rotx(b.PITCH); b.u = b.headlen*f/1.45; b.JAW = A(b.JAW); b.EYE = A(b.eye); b.EYE_DIR = nrm(A(b.eye_dir)); b.JR = rotx(b.OPEN); b.JT = b.JAW-b.JR@b.JAW
        b.LIP, b.DOR, b.WID, b.CHIN = map(curve, (b.lip, b.dor, b.wid, b.chin)); b.st = np.array(b.trunk, float); b.st[:, :5] *= f; b.nk = np.array(b.neckloft, float); b.nk[:, :5] *= f; o = np.argsort(b.st[:, 1]); q = b.st[o]; b.prof = curve(np.column_stack([q[:, 1], q[:, 0], q[:, 2], q[:, 3], q[:, 4]]))
        for n in ('hr', 'fr'): b.__dict__[n] = {i: v*f for i, v in b.__dict__[n].items()}
        b.htoes = b.toes(b.hind, b.hind_toes, b.hr['ball']); b.ftoes = b.toes(b.fore, b.fore_toes, b.fr['ball']) if b.fore_toes else []
    def WLO(b, z): return np.maximum(b.WID(z+.045)-(.056+.012*sstep(.4, .15, z))*b.WALL, .006)
    def h(b, p): return np.asarray(p, float)*b.u@b.HR.T+b.HEAD
    def hs(b, P): return (P-b.HEAD)@b.HR/b.u
    def js(b, Q): return (Q-b.JT)@b.JR
    def toes(b, J, T, rb):
        """T rows: angle from forward (deg, + = outward), length, radius (real metres)"""
        o = []; F = J[3]; up = lerp(J[2], F, .8)
        for a, L, r in T: L, r = L*b.f, r*b.f; d = A(np.sin(np.radians(a)), 0, np.cos(np.radians(a))); s0 = F+d*rb*.35; o.append(([A(s0[0], max(F[1], r*1.6)*1.25, s0[2]), A(*(s0+d*L*.35)[[0]], r*1.75, (s0+d*L*.35)[2]), A((s0+d*L*.72)[0], r*1.25, (s0+d*L*.72)[2]), A((s0+d*L)[0], r*.95, (s0+d*L)[2])], r))
        return o
    # ------------------------------------------------ skeleton
    def skeleton(b):
        s = Skel(); s.bone('root', None, (0, 0, 0), (0, 1, 0)); s.bone('pelvis', 'root', b.spine[0], b.spine[1]); ns = len(b.spine)-2; sp = [f'spine{i+1}' for i in range(ns)]; s.chain(sp, 'pelvis', b.spine[1:]); nn = [f'neck{i+1}' for i in range(len(b.neck)-1)]; s.chain(nn, sp[-1], b.neck); h = b.h
        s.bone('head', nn[-1], b.HEAD, h((0, .06, 1.40))); s.bone('jaw', 'head', h(b.JAW), h((0, float(b.LIP(1.3))-.06, 1.32))); ty = float(b.LIP(.7))-.03; s.bone('tongue1', 'jaw', h((0, ty, .38)), h((0, ty, .74))); s.bone('tongue2', 'tongue1', h((0, ty, .74)), h((0, ty, 1.06)))
        e, d = b.EYE, b.EYE_DIR; s.bone('eye_L', 'head', h(e), h(e+d*.08)); s.bone('lid_L', 'head', h(e), h(e+d*.08)); m = b.spine[2] if ns > 1 else b.spine[1]; b.BR = m+A(0, -.25, 0); s.bone('breath', sp[1], b.BR, b.BR+A(0, 0, .5)); q = b.neck[-2]; b.TH = lerp(q, b.HEAD, .5)-A(0, .5*b.nk[-2, 4]+.02, 0); s.bone('throat', nn[-1], b.TH, b.TH+nrm(b.HEAD-q)*.3)
        s.chain([f'tail{i+1}' for i in range(len(b.tail)-1)], 'pelvis', b.tail); b.sp, b.nn = sp, nn
        if b.limbs: s.chain(['thigh_L', 'shin_L', 'foot_L', 'toe_L'], 'pelvis', b.hind); s.chain([n+'_L' for n in b.arm], sp[-1], b.__dict__.get('wing', b.fore))
        return s.mirror()
    # ------------------------------------------------ body
    def sculpt(b, sk):
        s = Sculpt(sk); s.loft(*profile_loft(b.st, 120), tag='axial', k=.05); s.loft(*profile_loft(b.nk, 70), tag='axial', k=.20); b.torso(s)
        if b.limbs: b.limb(s, b.hind, b.hr, 1, 'leg_L', b.htoes); b.limb(s, b.fore, b.fr, -1, 'arm_L', b.ftoes)
        b.head(s)
        if hasattr(b, 'extra'): b.extra(b, s, Sc(s, b.f))
        s.noise(.016, 1.3); s.noise(.005, 4.); c = b.h((0, .05, .62)); s.warp(c, .85*b.u+.05, 1.8*b.u+.1, b.HEADWARP)
        for J, T in ((b.hind, b.htoes), (b.fore, b.ftoes)):
            if T: c = lerp(J[3], J[4], .4); s.warp((c[0], .12, c[2]), .5, .95, 1.6, True)
        return s
    def at(b, z, a, k=1.):
        """point on the trunk at z; a = angle from dorsal (deg), k = fraction of the radius"""
        y, w, u, d = b.prof(z); t = np.radians(a); return A(np.sin(t)*w*k, y+np.cos(t)*(u if np.cos(t) > 0 else d)*k, z)
    def torso(b, s):
        m = dict(mirror=True, tag='axial'); z0, z1 = b.spine[0][2], b.neck[0][2]; L = z1-z0; zt = b.tail[-1][2]; w = lambda z: float(b.prof(z)[1]); a = b.at
        s.muscle([a(z0-.05*L, 24, .82), a(z0+.35*L, 22, .85), a(z0+.7*L, 22, .85), a(z1, 22, .8)], .16*w(z0+.5*L)+.02, .7, (.3, 1, 0), k=.10, spindle=False, **m)
        zz = [z0-.02*L, lerp(z0, zt, .2), lerp(z0, zt, .42), lerp(z0, zt, .62)]; s.muscle([a(z, 38, .62) for z in zz], [(0, .32*w(zz[0])), (.4, .5*w(zz[1])), (1, .2*w(zz[3]))], .8, (.4, 1, 0), k=.08, **m); s.muscle([a(z, 112, .60) for z in zz], [(0, .36*w(zz[0])), (.3, .60*w(zz[1])), (1, .2*w(zz[3]))], .85, (.8, -.4, 0), k=.10, **m)
        F = b.fore[0]; r = b.fr['top']; s.muscle([a(F[2]-.45*L*.6, 42, .84), lerp(a(F[2]-.15*L, 60, .92), F, .2), F*A(1, 1, 1)+A(0, .15*r, -.1*r)], [(0, .25*r), (.5, .7*r), (1, .95*r)], .55, (1, .2, 0), k=.09, **m)      # scapula + deltoid
        s.muscle([a(F[2]+.05*L, 175, .92), lerp(a(F[2]+.05*L, 140, .95), F, .3), F], .75*r, .7, (0, -.4, 1), k=.18, **m); H = b.hind[0]; s.muscle([a(H[2]+.20*L, 40, .93), a(H[2], 36, .95), a(H[2]-.18*L, 40, .92)], .24*b.hr['top'], .45, (1, .4, 0), k=.12, **m)
        if b.ribs:
            for i in range(8): z = z0+L*(.30+i*.075); s.stroke([a(z+.10, 40), a(z+.05, 75), a(z-.03, 110), a(z-.08, 142)], [(0, .05), (.5, .075), (1, .05)], b.ribs, 0, mirror=True)
        z = np.linspace(z0-.3, z1-.1, 6); s.stroke([a(v, 0) for v in z], .10, .035*b.row, 1, taper=.1); z = np.linspace(z0-.35, lerp(z0, zt, .9), 6); s.stroke([a(v, 0) for v in z], [(0, .10), (1, .035)], [(0, .04*b.row), (1, .012)], 1, taper=.05)
        s.stroke([a(H[2]+.26*L, 60), a(H[2]+.28*L, 95), a(H[2]+.25*L, 130)], .10, -.028, 0, mirror=True)
        if b.folds:
            n = b.nk
            for i in range(5): t = (i+.8)/5.6; j = lerp(1, len(n)-2, t); y, zc, wd, up, dn = [np.interp(j, np.arange(len(n)), n[:, c]) for c in range(5)]; s.stroke([(.02, y-dn*.98, zc+.08), (wd*.6, y-dn*.75, zc+.04+.02*(i % 2)), (wd, y, zc-.05), (wd*.9, y+up*.45, zc-.12)], .15*dn+.01, -(.008+.004*(i % 2)), 1, mirror=True, taper=.45)
    def limb(b, s, J, R, sg, tag, toes):
        """sg +1: knee points forward, -1: elbow points back. R: top, knee, calf, ankle, ball radii"""
        s = Soft(s, b.limb_k)
        m = dict(mirror=True, tag=tag); H, K, Q, F, T = J; ax = nrm(K-H); f = nrm(A(0, -ax[2], ax[1])*(-1)); f = f*np.sign(f[2] or 1); rt, rk, rc, ra, rb = (R[i] for i in ('top', 'knee', 'calf', 'ankle', 'ball')); p = lambda t, o=0, x=0: lerp(H, K, t)+f*o+A(x, 0, 0); X = A(1, 0, 0)
        s.muscle([p(-.22, 0, -.1*rt), p(.18, 0, .05*rt), p(.62, 0, .02*rt), p(1)], [(0, .62*rt), (.28, rt), (.65, .74*rt), (1, rk*.95)], .64, X, k=.13, **m)
        s.muscle([p(-.15, .45*rt), p(.3, .50*rt, .1*rt), p(.72, .36*rt, .1*rt), K+f*rk*.3], [(0, .28*rt), (.4, .50*rt), (.75, .36*rt), (1, rk*.7)], .75, (1, 0, .2), k=.06, **m)
        s.muscle([p(-.12, -.62*rt), p(.35, -.48*rt, .08*rt), p(.8, -.32*rt, .06*rt), lerp(K, Q, .16)-f*rk*.35], [(0, .28*rt), (.4, .48*rt), (.8, .30*rt), (1, rk*.5)], .75, (1, 0, -.2), k=.07, **m)
        s.ell(K, (rk*1.0, rk*1.1, rk*1.05), k=.06, **m); d = nrm(Q-K); g = nrm(np.cross(X, d)); g = g*np.sign(g[2] or 1); e = lambda t, o, x=0: lerp(K, Q, t)+g*o+A(x, 0, 0)
        if b.limb_k > 1.5: s.cap(p(.45), K, rk*1.12, rk*1.0, k=.08, **m); s.cap(K, Q, rk*1.0, ra*1.08, k=.08, **m)      # pillar core
        if sg < 0: s.bump(K-g*rk*.9, (rk*.6,)*3, rk*.18, mirror=True)
        else: s.bump(K+f*rk*.8, (rk*.7,)*3, rk*.16, mirror=True)
        s.cap(e(0, 0), e(1, 0), rk*.85, ra*.95, k=.08, **m); s.muscle([e(.0, -.45*rk), e(.3, -.38*rc), e(.7, -.18*rc), e(1.02, -.5*ra)], [(0, rk*.7), (.3, rc), (.65, rc*.62), (1, ra*.55)], .85, X, k=.06, **m); s.muscle([e(.06, .3*rk, .2*rk), e(.35, .35*rc, .25*rc), e(.95, .3*ra)], [(0, rk*.5), (.35, rc*.68), (1, ra*.6)], .8, X, k=.05, **m)
        s.ell(Q, (ra*1.08, ra*1.12, ra*1.12), k=.05, **m); s.bump(Q+A(ra, 0, 0), (ra*.5,)*3, ra*.14, mirror=True)
        if not toes: # grasping hand
            for a in b.fingers: s.muscle(np.array(a)*b.f, [(0, ra*.62), (1, ra*.42)], 1, k=.012, spindle=False, **{**m, 'layer': 'hand'})
            s.cap(Q, F, ra*.98, ra*.95, k=.05, **m); s.ell(lerp(Q, F, .6), (ra*.85, ra*1.15, ra*1.1), k=.05, **m); s.merge('hand', k=.03); return
        s.cap(Q, F, ra*.98, rb*.86, k=.06, **m); s.muscle([Q-A(0, .1*ra, .75*ra), lerp(Q, F, .5)-A(0, 0, .7*ra), F-A(0, 0, .55*rb)], [(0, ra*.42), (1, rb*.55)], 1, k=.05, spindle=False, **m); s.ell(F, (rb, max(F[1]*.8, rb*.6), rb*.95), k=.07, **m)
        L = dict(layer='foot', mirror=True, tag=tag)
        for P, r in toes:
            s.muscle(P, [(0, r*1.12), (.4, r*1.05), (.8, r*.92), (1, r*.72)], [(0, 1), (1, .92)], (0, 1, 0), k=.012, spindle=False, **L); W = spline(A(P), 9)
            for q in (3, 5, 7): c = W[q].copy(); c[1] = r*.72; s.ell(c, (r*.98, r*.72, r*.92), k=.028, **L); s.bump(W[q]+A(0, r*.85, 0), (r, r*.7, r*.6), r*.10, layer='foot', mirror=True)
        s.merge('foot', k=.055); s.ell((F[0], rb*.45, F[2]), (rb*.92, rb*.45, rb*.92), k=.05, **m)
    # ------------------------------------------------ head
    def head(b, s):
        s.push(b.HR, b.HEAD); o = Sc(s, b.u); LIP, DOR, WID, CHIN, WLO, LOW = b.LIP, b.DOR, b.WID, b.CHIN, b.WLO, b.LOW; mi = dict(mirror=True); U = dict(layer='upper', tag='head'); D = dict(layer='upper', mirror=True); w_ = b.WALL
        z = np.r_[np.linspace(-.2, 1.2, 26), 1.25, 1.3, 1.34]; l, d, w = LIP(z), DOR(z), WID(z); y0 = l+(d-l)*.36; n = len(z); o.loft(np.column_stack([y0, z, w, d-y0, y0-l, np.full(n, b.nt), np.full(n, b.nb), np.full(n, -.35)]), 110, 97, k=.03, cap=(.10, .115), **U)
        at = lambda zz, t: (float(WID(zz))*(1-.25*max(t-.5, 0)), float(lerp(LIP(zz), DOR(zz), t)), zz); e = b.EYE; ez = e[2]
        o.stroke([at(ez+.12, .30), at(ez-.05, .22), at(ez-.22, .20), at(.04, .25)], [(0, .05*b.soft), (.6, .075*b.soft), (1, .06*b.soft)], .032*b.soft**1.5, 0, taper=.25, **D); o.stroke([at(ez+.26, .9), at(ez+.45, .85), at(1.1, .85)], .06*b.soft, .022*b.soft**1.5, 1, taper=.3, **D); sf = b.soft; o.bump(at(ez+.30, .55), (.11*sf, .10*sf, .14), -.028*sf**1.5, **D); o.bump(at(max(ez-.24, .04), .55), (.10*sf, .10*sf, .085*sf), -.020*sf**1.5, **D)
        if b.brow: o.muscle([e+A(-.055, .075, .12), e+A(-.005, .085, .0), e+A(.01, .06, -.11)], [(0, b.brow*.6), (.5, b.brow*1.1), (1, b.brow*.6)], .8, (.4, 1, .3), k=.03, spindle=False, **U, **mi)
        if hasattr(b, 'head_extra'): b.head_extra(b, o, U, D)
        ED, r = b.EYE_DIR, b.eye_r; q = r/.054; o.ell(e+ED*.030*q, (.052*q, .044*q, .060*q), axis=ED, up=(0, 1, 0), op=1, k=.018, layer='upper', mirror=True); f = Sculpt.frame(ED, (0, 1, 0)); ring = lambda rr, of, a0, a1: [e+f[0]*np.cos(t)*rr*q+f[2]*np.sin(t)*rr*q*.86+ED*of*q for t in np.radians(np.linspace(a0, a1, 9))]
        o.muscle(ring(.056, .020, 170, 370), [(0, .008*q), (.5, .0135*q), (1, .008*q)], .8, ED, k=.010, spindle=False, **U, **mi); o.muscle(ring(.060, .018, 8, 172), .012*q, .8, ED, k=.010, spindle=False, **U, **mi); o.stroke(ring(.082, .006, 185, 355), .013*q, -.007, 1, **D)
        nx = A(b.nostril); nr = b.nostril_r; o.bump(nx, (nr*1.8, nr*1.8, nr*2.3), .012, **D); o.ell(nx+A(.012, .01, .01), (nr, nr*.65, nr*1.25), op=1, k=.014, layer='upper', mirror=True)
        lz = np.array([.22, .36, .5, .66, .84, 1.0, 1.14, 1.25, 1.33, 1.39]); u2 = lambda P_: [*P_, *[(-x, y, v) for x, y, v in P_[::-1]]]; lp = lambda dy, of: [(max(float(WID(v))+of, .02), float(LIP(v))+dy, v) for v in lz]
        if b.lips: o.stroke(u2(lp(.014, -.006)), .034, .009, 0, taper=.08, layer='upper', n=48); o.stroke(u2(lp(.056, 0)), .019, -.006, 1, taper=.1, layer='upper', n=48)
        pz = np.linspace(.10, b.carve[0], 24); pw = np.maximum(WID(pz)-.050*w_, .008); o.loft(np.column_stack([LIP(pz)+.012, pz, pw, np.minimum(np.interp(pz, [.1, .5, 1.1, 1.395], [.050, .075, .055, .012]), (DOR(pz)-LIP(pz))*.42), np.full(24, .3), np.full(24, 2.6), np.full(24, 6.), np.zeros(24)]), 60, 65, op=1, k=.012, layer='upper')
        s.push(b.JR, b.JT*b.u); L = dict(layer='lower', tag='jaw'); q = np.r_[np.linspace(-.06, 1.2, 24), 1.25, 1.29]; top = LIP(q)+LOW; bot = CHIN(q); wl = WLO(q); y0 = top+(bot-top)*.45; n = len(q); o.loft(np.column_stack([y0, q, wl, top-y0, y0-bot, np.full(n, 3.4), np.full(n, 2.4), np.full(n, .15)]), 100, 97, k=.02, cap=(0, .108), **L)
        jt = lambda v, t: (float(WLO(v)), float(lerp(LIP(v), CHIN(v), t)), v); o.stroke([jt(.22, .35), jt(.5, .4), jt(.8, .4), jt(1.05, .4)], .05*sf, .016*sf**1.5, 0, layer='lower', mirror=True); o.stroke([jt(.30, .75), jt(.55, .75), jt(.85, .75)], .055*sf, .018*sf**1.5, 0, layer='lower', mirror=True)
        if b.lips: lo = [(max(float(WLO(v))-.004, .012), float(LIP(v))+LOW-.014, v) for v in (.24, .4, .58, .78, .98, 1.12, 1.24, 1.32)]; o.stroke(u2(lo), .028, .008, 0, layer='lower', taper=.08, n=48)
        pz = np.linspace(.10, b.carve[1], 22); pw = np.maximum(WLO(pz)-.042*w_, .008); dp = np.minimum(np.interp(pz, [.1, .4, 1.1, 1.335], [.045, .075, .05, .01]), np.maximum((LIP(pz)-CHIN(pz))*.62-.045, .006)); o.loft(np.column_stack([LIP(pz)-.03, pz, pw, np.full(22, .3), dp, np.full(22, 6.), np.full(22, 2.6), np.zeros(22)]), 60, 65, op=1, k=.012, layer='lower')
        if hasattr(b, 'jaw_extra'): b.jaw_extra(b, o)
        s.pop(); s.merge('lower', k=.012*b.u); s.merge('upper', k=.022*b.u); S_ = dict(tag='soft', spindle=False, mirror=True); W0 = float(WID(.13)); l0 = float(LIP(.13)); C0 = float(CHIN(.15))
        o.muscle([(W0-.035*sf, l0+.07*sf, .13), (W0-.038*sf, l0-.06*sf, .13), (W0-.075*sf, C0*.55, .07)], .125*sf, .42, (1, 0, 0), k=.07*sf, **S_); cz = b.corner
        V = np.linspace(.20, cz, 6); th = np.tan(np.radians(b.OPEN))*V; hf = (th*.5+.050*sf)*A(1, 1, 1, .97, .86, .62); o.muscle([(float(WID(v))-.062*sf, float(LIP(v))-t*.5, v-.02) for v, t in zip(V, th)], [((v-.20)/(cz-.20), r) for v, r in zip(V, hf)], [(0, .36*sf**.5), (1, .035*sf/hf[-1])], (1, 0, 0), k=.05*sf, **S_)       # cheek sheet between the jaws
        o.ell((0, l0-.17*sf, .06), (W0*.78, .17*sf, .15*sf**.5), k=.05*sf, tag='soft'); o.ell((0, C0*.72, .16), (W0*.62, .12*sf, .30*sf**2), axis=(0, -.4, 1), up=(0, 1, 0), k=.07*sf, tag='soft'); o.muscle(b.gular or [(0, C0*.80, .36), (0, C0*.95, .12), (0, C0*1.0, -.14), (0, C0*1.05, -.42)], [(0, .08*sf), (.4, .15*b.gular_k), (1, .16*b.gular_k)], .85, (0, 1, .3), k=.12*sf, tag='axial', spindle=False); o.ell((W0*.6, .06*sf, -.10), (W0*.36, .24*sf, .17), k=.12*sf, tag='head', mirror=True); o.bump((W0+.0, .15, .005), (.030, .034, .026), -.02, kind=2, mirror=True); s.pop()
        for q in (1, -1): s.eyes.append([*b.h(b.EYE*A(q, 1, 1)), b.eye_r*b.u])
    # ------------------------------------------------ skinning
    def skin(b):
        sk = b.skeleton(); L = lambda n: np.linalg.norm(sk.b[n]-sk.a[n]); w = {}
        for c in ([f'tail{i+1}' for i in range(len(b.tail)-1)], b.sp, b.nn): pr = 'pelvis'; [w.__setitem__(n, .46*min(L(n), L(c[max(i-1, 0)]))) for i, n in enumerate(c)]
        w['head'] = min(.17, .5*L(b.nn[-1])); tl = [f'tail{i+1}' for i in range(len(b.tail)-1)]; R = {'axial': ([['pelvis']+tl, ['pelvis']+b.sp+b.nn+['head']], w, .06), 'head': ([b.nn[-1], 'head'], {'head': .10*b.u}, .05), 'soft': ([b.nn[-1], 'head'], {'head': .12*b.u}, .05), 'jaw': (['jaw'], {}, .02)}
        for q in 'LR' if b.limbs else '':
            t, h, a, f = ('thigh_'+q, 'shin_'+q, 'foot_'+q, 'toe_'+q); R['leg_'+q] = (['pelvis', t, h, a, f], {t: (.37*L(t), .21*L(t)), h: .15*L(t), a: .14*L(h), f: .10}, .09); t, h, a, f = [n+'_'+q for n in b.arm]; R['arm_'+q] = ([b.sp[-1], t, h, a, f], {t: (.32*L(t), .18*L(t)), h: .15*L(t), a: .13*L(h), f: .22*L(a)}, .06)
        return R
    def skin_extra(b, W, ix, P, T):
        q = b.hs(P); T = {k: T[k] for k in ('soft', 'head', 'jaw', 'axial')}; g = b.u; m = np.exp(-np.stack([T['soft']/(.04*g), T['head']/(.04*g), T['jaw']/(.03*g), T['axial']/(.06*g)])); soft = m[0]/(m.sum(0)+1e-12); d = q-b.JAW; phi = np.degrees(np.arctan2(-d[:, 1], np.maximum(d[:, 2]+.05, .02))); wj = sstep(b.OPEN*.02, b.OPEN*.92, phi)*sstep(-.32, .10, q[:, 2]-.25*np.clip(-q[:, 1]-.2, 0, 1)); n = b.nn[-1]
        k = np.minimum(soft*wj*.92, 1); W = W*(1-k)[:, None]; W[:, ix['jaw']] += k; d = np.linalg.norm((P-b.BR)/A(1.15, 1.2, 1.0), axis=1); v_ = .5*sstep(1.05, .35, d)
        for n in b.sp[:3]: v = W[:, ix[n]]*v_; W[:, ix[n]] -= v; W[:, ix['breath']] += v
        d = np.linalg.norm((P-b.TH)/A(.30, .30, .5), axis=1); v_ = .6*sstep(1.1, .3, d)
        for n in b.nn[-2:]+['head']: v = W[:, ix[n]]*v_; W[:, ix[n]] -= v; W[:, ix['throat']] += v
        return W
    # ------------------------------------------------ masks, seams
    def mouth(b, P, N, upper=True):
        q = b.hs(P); n = N@b.HR; w_ = b.WALL
        if not upper: q = b.js(q); n = n@b.JR
        ax = np.abs(q[:, 0]); z = q[:, 2]; o = nrm(np.stack([q[:, 0], 0*z, .35*sstep(1.0, 1.45, z)*np.maximum(ax, .05)*3], 1)); no = (n*o).sum(1); y = q[:, 1]-b.LIP(z)-(0 if upper else b.LOW)
        if upper: w = b.WID(z)-ax; return sstep(.014*w_, .026*w_, w)*sstep(.125, .10, y)*(y < (b.DOR(z)-b.LIP(z))*.45)*np.maximum(sstep(.35, -.05, no), sstep(.034*w_, .046*w_, w))*sstep(.02, .08, z)*sstep(1.405, 1.385, z)*(y > -.1)
        w = b.WLO(z)-ax; return sstep(.010*w_, .022*w_, w)*sstep(-.13, -.105, y)*(y > -(b.LIP(z)-b.CHIN(z))*.5)*np.maximum(sstep(.35, -.05, no), sstep(.030*w_, .042*w_, w))*sstep(.02, .08, z)*sstep(1.335, 1.315, z)*(y < .05)
    def gape(b, P, N):
        q = b.hs(P); n = N@b.HR; d = q-b.JAW; phi = np.degrees(np.arctan2(-d[:, 1]-.02, np.maximum(d[:, 2]+.02, .012))); fc = n[:, 2]-n[:, 0]*np.sign(q[:, 0])*.8; g = np.abs(q[:, 0])-b.WID(q[:, 2]); c = b.corner
        return sstep(-.055*b.soft, -.080*b.soft, g)*sstep(c+.16, c+.06, q[:, 2])*sstep(.0, .05, q[:, 2])*sstep(-14, -2, phi)*sstep(b.OPEN+9, b.OPEN+1, phi)*sstep(-.05, .3, fc)
    def head_label(b, P, N, W):
        sk = b.skeleton(); ix = {n: i for i, n in enumerate(sk.names)}; wj = W[:, ix['jaw']]; wh = W[:, ix['head']]+wj; q = b.hs(P); L = np.where(wh > .5, np.where(wj > .5, 2, 0)+(P[:, 0] < 0), -1); g = b.gape(P, N) > .5; mu = np.maximum(b.mouth(P, N), g)*(wj < .5); ml = np.maximum(b.mouth(P, N, False), g)*(wj >= .5); L = np.where((L >= 0) & (mu > .5), 4, np.where((L >= 0) & (ml > .5), 5, L)); nm = ['upper_L', 'upper_R', 'jaw_L', 'jaw_R', 'palate', 'floor']
        if hasattr(b, 'label_extra'): L, ex = b.label_extra(b, q, N@b.HR, L); nm += ex
        return L, nm
    # ------------------------------------------------ skin detail
    def scale_field(b, P, N, sk, near):
        r = b.scale*(1+.2*N3(P, 1.1, 2, 3)); n = len(P); asp = np.full(n, b.aspect); am = np.full(n, b.relief); z = P[:, 2]; y = P[:, 1]; q = b.hs(P); ax = np.abs(P[:, 0]); hd = sstep(-.35, .05, q[:, 2])*(np.linalg.norm(q-A(0, .1, .5), axis=1) < 1.6); bel = sstep(-.3, -.75, N[:, 1])*(y > b.hind[1][1]*.6)*(1-hd); r = lerp(r, b.scale*1.3, bel); asp = lerp(asp, .72 if not b.fluff else asp, bel); zt = b.tail[-1][2]; r = lerp(r, b.scale*.68, sstep(zt*.4, zt*.85, z)); r = lerp(r, b.head_scale*(1+.35*sstep(.4, .8, N[:, 1])), hd); asp = lerp(asp, 1.05 if not b.fluff else 1.6, hd)
        e = np.minimum(np.linalg.norm(q-b.EYE, axis=1), np.linalg.norm(q-b.EYE*M3, axis=1)); r = np.where(hd > .5, lerp(b.head_scale*.5, r, sstep(.06, .17, e)), r); ya = max(b.hind[2][1]*1.1, .4); sh = sstep(ya*1.25, ya*.85, y)*(ax > .1)*(1-hd); fr = sstep(.1, .6, N[:, 2]+.6*N[:, 1]); r = lerp(r, lerp(.015, .028, fr), sh); asp = lerp(asp, lerp(1., .6, fr), sh); am = lerp(am, 1., sh); so = (y < b.SOLE) & (N[:, 1] < -.3); r = np.where(so, .011, r); asp = np.where(so, 1, asp)
        if hasattr(b, 'scale_extra'): r, asp, am = b.scale_extra(b, P, N, q, r, asp, am)
        return np.clip(r, .0045, .06), asp, am
    def feature_seeds(b, rng):
        F = []
        if not b.row: return F
        for z in np.arange(b.neck[0][2]+.3, b.tail[-1][2]*.85, -.12):
            v = sstep(b.tail[-1][2], -1, z); r = lerp(.022, .044, v)*(1+.15*rng.normal())*min(b.row, 1.4)
            for k, (dx, f) in enumerate(((0, 1.05), (.12, .75))):
                for sd in ((1,) if k == 0 else (1, -1)):
                    if rng.random() > .12+.15*k: F.append((sd*dx*lerp(.35, 1, v), 9, z+.05*k+.02*rng.normal(), r*f, 1.4, 1.3, 1.-.4*k))
        return F
    def feature_random(b, P, N, rng):
        q = b.hs(P); hd = np.linalg.norm(q-A(0, .1, .5), axis=1) < 1.1; w = np.where((N[:, 1] > -.3) & ~hd & (P[:, 1] > b.hind[1][1]*.8), np.clip(N3(P, 1.6, 2, 9)+.2, 0, 1)**1.5+1e-6, 0); n = max(b.feat, 1); a = rng.choice(len(P), n, p=w/w.sum(), replace=False); return a, rng.uniform(*b.feat_r, n), np.full(n, 1.12), np.full(n, 1.1), np.full(n, .25)
    def lip_seeds(b):
        z = np.arange(.30, 1.42, .036); up = [(q*(float(b.WID(v))+.004), float(b.LIP(v))+.016, v) for v in z for q in (1, -1)]; z = np.arange(.32, 1.36, .034); lo = [b.JR@A(q*(float(b.WLO(v))+.003), float(b.LIP(v))+b.LOW-.018, v)+b.JT for v in z for q in (1, -1)]; return b.h(np.array(up+lo)), .0185*b.u
    def wrinkles(b, sk):
        W = []; a = lambda c, ax, L, R, f, an, am: W.append([*c, *nrm(A(ax)), L, R, f, an, am]); d = sk.dir; k = 0 if b.fluff else 1
        for i, n in enumerate(b.nn): j = min(int(lerp(1, len(b.nk)-2, i/len(b.nn))), len(b.nk)-1); r = float(b.nk[j, 2]); a((sk.a[n]+sk.b[n])/2, d(n), .6*np.linalg.norm(sk.b[n]-sk.a[n])+.15, r*1.9, 7+1.2/max(r, .15), .16, .009*k)
        for q in (1, -1):
            m = A(q, 1, 1)
            for J, R, T in ((b.hind, b.hr, b.htoes), (b.fore, b.fr, b.ftoes)) if b.limbs else ():
                H, K, Q, F, _ = J; a(K*m, nrm(Q-H)*m, R['knee']*2, R['knee']*2.2, 14, .18, .0065*k); a(Q*m, nrm(F-K)*m, R['ankle']*1.8, R['ankle']*2, 21, .18, .0055); a(lerp(H, K, .15)*m+A(0, 0, .35*R['top']), (0, .3, 1), .5, R['top']*1.3, 8, .18, .008*k)
                for P, r in T: a(spline(A(P), 5)[2]*m, (P[-1]-P[0])*m, r*1.6, r*1.6, 40, .15, .0028)
            t = lambda c, ax, L, R, f, an, am: a(b.h(A(c)*m), b.HR@A(ax), L*b.u, R*b.u, f/b.u, an, am*b.u); e = b.EYE; t((float(b.WID(.2)), float(b.LIP(.2))-.05, .20), (0, 1, .25), .22, .22, 26, .16, .0045); t(e+A(0, -.06, .02), (0, 1, .1), .09, .13, 55, .14, .0020); t(e+A(0, .05, .13), (0, .5, 1), .10, .12, 45, .2, .0018)
        c = b.h((0, float(b.CHIN(.2))-.06, .12)); a(c, b.HR@A(0, .15, 1), .4*b.u+.05, .4*b.u+.05, 12/b.u**.5, .14, .007*k); a(b.at(b.BR[2], 180), (0, 0, 1), 1.2, .85, 5.5, .12, .0045*k)
        if hasattr(b, 'wrinkle_extra'): b.wrinkle_extra(b, a)
        return np.array(W, float)
    def surface(b, T):
        P, N = T['P'], T['N']; n = len(P); S = np.zeros((n, 5), np.float32); q = T['q'] = b.hs(P); hd = T['hd'] = sstep(-.2, .05, q[:, 2])*(np.linalg.norm(q-A(0, .1, .5), axis=1) < 1.6); mo = T['mouth'] = np.maximum(np.maximum(b.mouth(P, N)*(T['jaw'] < .5), b.mouth(P, N, False)*(T['jaw'] >= .5)), b.gape(P, N))*hd; kr = T['crest'] = b.keratin(b, q, P) if hasattr(b, 'keratin') else np.zeros(n)
        S[:, 0] = lerp(1.0, .85, hd)*(1-mo)*(1-kr*.95); S[:, 1] = (1-mo*.6); S[:, 2] = .75; S[:, 3] = lerp(.00035, .00012, hd)*b.grain; S[:, 4] = lerp(.0030, .0011, hd)*(1-mo*.4)*(1-.6*kr)*b.grain; return S
    def paint(b, T):
        P, N, D, q, hd = T['P'], T['N'], T['D'], T['q'], T['hd']; ao, cv = T['ao'], T['cv']; g, idh, keel = D[:, 3], D[:, 4], D[:, 5]; n = len(P); C_ = {k: np.array(v, np.float32) for k, v in b.pal.items()}; full = lambda c: np.broadcast_to(c, (n, 3)); x, y, z = P.T; mix = lambda a, c, t: a+(c-a)*np.asarray(t)[:, None]
        n1, n2, n3 = N3(P, .8, 3, 1), N3(P, 2.6, 4, 2), N3(P, 9, 3, 3); up = np.clip(N[:, 1], -1, 1); T.update(n1=n1, n2=n2, n3=n3, up=up); base = mix(full(C_['side']), C_['back'], sstep(-.35, .75, up+.30*n1+.18*n2)); base = mix(base, C_['belly'], sstep(-.25, -.8, up+.25*n1)*.85); base = mix(base, C_['warm'], sstep(.2, .7, n2-.35*n1)*.5); base = mix(base, C_['ash'], sstep(.25, .75, N3(P, 1.7, 3, 8))*.4)
        bm = b.pattern(b, T) if b.pattern else sstep(.12, .62, np.sin((z*1.55+.55*n1+.28*n2)*3.9)+.75*n2+.35*n1)*sstep(-.45, .35, up+.2*n1); base = mix(base, C_['dark'], np.clip(bm, 0, 1)*b.pal['bands']); e = np.minimum(np.linalg.norm(q-b.EYE, axis=1), np.linalg.norm(q-b.EYE*M3, axis=1)); base = mix(base, C_['head'], hd*.6); base = mix(base, C_['dark'], hd*sstep(.30, .10, e+.05*n3)*b.pal['mask'])
        if hasattr(b, 'paint_extra'): base = b.paint_extra(b, T, base, mix)
        base = base*(1+.42*(idh-.5)+.12*n3)[:, None]; base = mix(base, base*np.array((.40, .37, .36)), np.clip(g*.85, 0, 1)); base = mix(base, base*1.35+.008, np.clip(keel, 0, 1)*.8); base = base*(1+np.clip(cv, -.5, .5)*.55)[:, None]; kr = T['crest']; ker = full(C_['beak'])*(1+.22*n3+.15*np.sin(q[:, 2]*150+5*n3))[:, None]; base = mix(base, ker, kr)
        ya = max(b.hind[2][1], .4); mud = sstep(ya*.6, ya*.12, y+.2*n2+.05*n3); base = mix(base, C_['mud']*(1+.3*n3)[:, None], mud*(.55+.4*g)); mo = T['mouth']; deep = sstep(.75, .05, q[:, 2]); wet = mix(full(C_['wet']), np.array((.11, .032, .032)), deep*.9)*(1+.18*n3+.12*n2)[:, None]; wet = mix(wet, np.array((.085, .045, .045)), sstep(.15, .6, N3(P, 7, 3, 12))*.55*(1-deep)); base = mix(base, np.array((.045, .030, .027)), sstep(.0, .25, mo)); base = mix(base, wet, sstep(.35, .85, mo)); lid = hd*sstep(1.45, 1.1, e/b.eye_r); base = mix(base, np.array((.030, .022, .019)), lid*.8)
        base = np.clip(base*(.62+.38*ao)[:, None], .006, .55); ro = .74+.12*g+.06*n3-.06*np.clip(keel, 0, 1); ro = lerp(ro, .88, b.fluff); ro = lerp(ro, .45+.1*n3, kr); ro = lerp(ro, .92, mud*.8); ro = lerp(ro, .30+.10*n3, sstep(.4, .8, mo)); ro = lerp(ro, .55, lid*.7); return base, ro, np.clip(.75*sstep(.4, .9, mo)+.08*T['throat']*(1-g), 0, 1)
    # ------------------------------------------------ explicit parts, CLOSED rest pose
    def make_parts(b, sk, slot, lod=0):
        rng = np.random.default_rng(5); O = []; hw = b.h; u = b.u; ns = (6, 5, 4)[lod]; nr = (6, 4, 3)[lod]
        for q, sx in ((1, 'L'), (-1, 'R')):
            m = A(q, 1, 1); e = hw(b.EYE*m); d = b.HR@(b.EYE_DIR*m); O.append(('eye_'+sx, eyeball(e, b.eye_r*u, d, slot('eye'), *((20, 10), (12, 6), (8, 4))[lod])))
            if lod == 2: continue
            O.append(('lid_'+sx, eyelid(e, b.eye_r*u, d, slot('lid'), nu=(14, 8)[lod], nv=(5, 3)[lod])))
            for bone, t, sg in (('head', (b.teeth or {}).get('up'), -1), ('jaw', (b.teeth or {}).get('lo'), 1)):
                if not t: continue
                n, z0, z1, Lc, rr, curl, depth = t; Lf = curve(Lc) if np.ndim(Lc) else (lambda v, c=Lc: c)
                for z in np.linspace(z0, z1, n)[::1+lod]:
                    L = float(Lf(z))*rng.uniform(.82, 1.1)*(1 if rng.random() > b.teeth.get('gap', .1) else .6); r = rr*(L/float(Lf((z0+z1)/2)))**.5*(1.25 if lod else 1); wd = float(b.WID(z))-.047*b.WALL if bone == 'head' else float(b.WLO(z))-.040*b.WALL; wd += b.teeth.get('out', 0)*(1 if bone == 'head' else .3); x = q*max(wd, .008); y = float(b.LIP(z))-sg*depth; o = nrm(A(q, 0, sstep(1.12, 1.42, z)*2.2))
                    O.append((bone, cone(hw([(x, y, z), (x+q*.003, y+sg*.45*L, z-.02*L), (x+q*.002, y+sg*.8*L, z-curl*.45*L), (x-q*.002, y+sg*L, z-curl*L)]), ([(0, r*u), (.35, r*.98*u), (.7, r*.7*u), (.92, r*b.teeth.get('blunt', .28)*u), (1, r*.06*u)], nr), ns, [(0, .75), (1, .6)], b.HR@o, slot('tooth', int(rng.integers(6))))))
            for bone, T, kd in (('toe_', b.htoes, b.claw_kind), (b.arm[2 if 'wing' in b.arm[0] else 3]+'_', b.ftoes, getattr(b, 'fore_claw', b.claw_kind))):
                for i, (P, r) in enumerate(T):
                    t = spline(A(P), 6)*m; dr = nrm((t[-1]-t[-3])*A(1, 0, 1)); s0 = t[-1]-dr*r*.55
                    if kd == 'hoof': O.append((bone+sx, cone(np.array([s0+A(0, r*.10, 0), s0+dr*r*.75+A(0, 0, 0), s0+dr*r*1.5-A(0, r*.35, 0), s0+dr*r*1.8-A(0, r*.62, 0)]), ([(0, r*.98), (.5, r*.95), (.85, r*.66), (1, r*.22)], (6, 4)[lod]), (10, 6)[lod], [(0, .82), (1, .5)], (0, 1, 0), slot('claw', i % 3))))
                    else: L = r*b.__dict__.get('claw_len', 2.4); O.append((bone+sx, cone(np.array([s0, s0+dr*L*.4+A(0, r*.12, 0), s0+dr*L*.75-A(0, r*.25, 0), s0+dr*L-A(0, r*.75, 0)]), ([(0, r*.6), (.4, r*.48), (.8, r*.22), (1, r*.05)], (7, 4)[lod]), (9, 6)[lod], [(0, 1.05), (1, 1.25)], (0, 1, 0), slot('claw', i % 3))))
            if hasattr(b, 'more_parts'): O += b.more_parts(b, q, sx, slot, lod)
        if lod < 2 and b.tongue:
            T = [(0, float(b.LIP(z))-.03-min(d_, (float(b.LIP(z))-float(b.CHIN(z)))*.42)+h_, z) for z, d_, h_ in ((.16, .05, .02), (.35, .07, .035), (.6, .07, .04), (.85, .06, .035), (1.05, .05, .028), (1.17, .04, .02))]; w = lambda z: max(float(b.WLO(z))-.075*b.WALL, .02)*u; O.append((b.tongue_w, cone(hw(T), ([(0, w(.2)*.7), (.3, w(.45)), (.6, w(.75)), (.85, w(1.)*.8), (1, .010*u)], (12, 6)[lod]), (12, 7)[lod], [(0, .38), (1, .26)], (0, 1, 0), slot('tongue'))))
        return O
    def tongue_w(b, P): z = b.hs(P)[:, 2]; k = sstep(.30, .50, z); c = sstep(.62, .86, z); return {'jaw': 1-k, 'tongue1': k*(1-c), 'tongue2': k*c}
    def export(b, G):
        sk = b.skeleton(); f = b.SCALE; hit = [('head', .42*b.u, 'head'), ('jaw', .30*b.u, 'head')]+[(n, float(b.nk[min(1+i*(len(b.nk)-2)//len(b.nn), len(b.nk)-1), 2])*1.1, 'body') for i, n in enumerate(b.nn)]+[(n, float(b.prof(sk.a[n][2])[1])*1.02, 'body') for n in ['pelvis']+b.sp]+[(f'tail{i+1}', float(b.prof(b.tail[i][2])[1])*1.05, 'tail') for i in range(0, len(b.tail)-1, 2)]+[(n+'_'+q, r, 'leg') for q in ('LR' if b.limbs else '') for n, r in (('thigh', b.hr['top']*.7), ('shin', b.hr['calf']), ('foot', b.hr['ankle']*1.2), (b.arm[0], b.fr['top']*.7), (b.arm[1], b.fr['calf']))]
        P0 = {'iris_r': .42, 'growth': 9, **b.parts}; sl = {'eye': (0, 1856, 192, 2048), 'lid': (196, 1856, 352, 2048), 'tongue': (356, 1856, 704, 2048), 'tooth': (704, 1856, 1280, 2048, 6), 'claw': (1280, 1856, 1760, 2048, 3), **b.slots}
        G.update(OFF=A(b.OFF), ID=b.ID, SCALE=f, HEAD=b.HEAD, OPEN=b.OPEN, VOX=b.VOX, FACES=b.FACES, LOD=b.LOD, QUADRIFLOW=0, CUTS=tuple(v*b.f for v in b.cuts), SOLE=b.SOLE, ATLAS=dict(size=(2048, 2048), rects=[tuple(b.main)], slots=sl, orm_div=2), DENSITY={**{'head_'+n: b.__dict__.get('headdens', 1.9) for n in ('upper_L', 'upper_R', 'jaw_L', 'jaw_R')}, 'head_palate': 1.2, 'head_floor': 1.2, 'sole': .7, 'inner': .9, **b.__dict__.get('dens', {})}, PARTS=P0, INFO={k: v for k, v in b.spec.items()}, SKIN=b.skin(), SEEDKEY=str((b.scale, b.aspect, b.head_scale, b.feat, b.feat_r, b.row, b.fluff)))
        G['INFO'].update(id=b.ID, hit=hit)
        for n in ('skeleton', 'sculpt', 'skin_extra', 'head_label', 'scale_field', 'feature_seeds', 'feature_random', 'wrinkles', 'surface', 'paint'): G[n] = getattr(b, n)
        if b.lips: G['lip_seeds'] = b.lip_seeds
        G['parts'] = b.make_parts
