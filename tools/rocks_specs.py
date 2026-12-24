"""Every sculpted piece: id -> kind, bounds, parameters, planes, LOD triangle budgets."""
import numpy as np
def unit(v): return v/np.linalg.norm(v)
def joints(seed, hx, hy, hz, jit=12, cuts=8, lo=.70, hi=.93, up=None):
    """three jittered joint sets + random corner cuts; centre at (0,cy,0)"""
    r = np.random.default_rng(seed); P = []; H = np.array([hx, hy, hz])
    for a in range(3):
        for sg in (1, -1): n = np.zeros(3); n[a] = sg; n = unit(n+r.normal(0, np.tan(np.radians(jit))*.7, 3)); P.append([*n, H[a]*r.uniform(.86, 1.06)])
    for i in range(cuts):
        n = unit(r.normal(0, 1, 3)*np.array([1, .8, 1])/H*H.mean()); sup = np.sqrt(((n*H)**2).sum())*1.18; P.append([*n, sup*r.uniform(lo, hi)])
    return np.array(P)
def shift(P, cy): P = P.copy(); P[:, 3] += P[:, 1]*cy; return P
def rounded(seed, hx, hy, hz, n=22, jit=.10):
    r = np.random.default_rng(seed); i = np.arange(n)+.5; t = np.arccos(1-2*i/n); f = np.pi*(1+5**.5)*i+r.uniform(0, 6); D = np.stack([np.cos(f)*np.sin(t), np.cos(t), np.sin(f)*np.sin(t)], 1)+r.normal(0, .18, (n, 3)); D /= np.linalg.norm(D, axis=1, keepdims=True); H = np.array([hx, hy, hz]); return np.concatenate([D, (np.sqrt(((D*H)**2).sum(1))*(1+r.normal(0, jit, n)))[:, None]], 1)
def cracks(seed, n, spread=.4):
    r = np.random.default_rng(seed); P = []
    for i in range(n): v = unit(np.eye(3)[[0, 2, 1][i % 3]]+r.normal(0, .25, 3)); P.append([*v, r.uniform(-spread, spread)+v[1]*.6])
    return np.array(P).reshape(-1, 4)
def par(**k): p = np.zeros(16); [p.__setitem__(int(a[1:]), v) for a, v in k.items()]; return p
def block(seed, h, cut=8, k=.03, A=(.24, 1.35, .085, 3.9, .024, 11), crack=.05, ncr=2, sink=.14, jit=12, bed=None, fine=.010, warp=.08, planes=None, lod=(3000, 700, 130), pad=.18, **kw):
    P = shift(joints(seed, *h, jit=jit, cuts=cut, **kw) if planes is None else planes, h[1]*(1-2*sink)); C = cracks(seed+5, ncr, min(h[0], h[2])*.5); p = par(p0=k, p1=A[0], p2=A[1], p3=A[2], p4=A[3], p5=A[4], p6=A[5], p7=crack if ncr else 0, p13=fine, p14=warp, p15=len(P))
    if bed: p[8:11] = unit(np.array(bed[0], float)); p[11], p[12] = bed[1], bed[2]
    return dict(kind=0, Q=np.vstack([P, C]) if ncr else P, p=p, s=seed, lo=(-h[0]-pad*2, -h[1]*2*sink-pad*1.3, -h[2]-pad*2), hi=(h[0]+pad*2, h[1]*2*(1-sink)+pad*2.4, h[2]+pad*2), lod=lod)
def cluster(seed, R, n, rmin, rmax, m, k, chip, flat, fine, round_=False, lod=(3200, 900, 200)):
    r = np.random.default_rng(seed); Q = []; pl = []
    for i in range(n):
        rad = rmin*(rmax/rmin)**(r.random()**1.7)
        if i == 0: rad = rmax
        for _ in range(60):
            a, q = r.uniform(0, 6.28), R*np.sqrt(r.random())*(1-.25*rad/rmax); x, z = q*np.cos(a), q*np.sin(a)
            if all(np.hypot(x-b[0], z-b[1]) > (rad+b[2])*.86 for b in pl): break
        else: continue
        pl.append((x, z, rad)); fl = r.uniform(flat, .95); H = np.array([1.05, fl*.9, r.uniform(.6, .95)]); th = r.uniform(0, 6.28); P = rounded(int(r.integers(1e6)), *H, n=m, jit=.05) if round_ else joints(int(r.integers(1e6)), *H*.8, jit=16, cuts=m-6, lo=.62, hi=.9)
        if len(P) > m: P = P[:m]
        c, s_ = np.cos(th), np.sin(th); P[:, [0, 2]] = np.stack([P[:, 0]*c-P[:, 2]*s_, P[:, 0]*s_+P[:, 2]*c], 1); tl = r.normal(0, .22); P[:, [0, 1]] = np.stack([P[:, 0]*np.cos(tl)-P[:, 1]*np.sin(tl), P[:, 0]*np.sin(tl)+P[:, 1]*np.cos(tl)], 1); Q.append([x, rad*fl*r.uniform(.25, .6), z, rad]); Q += P.tolist()
    return dict(kind=1, Q=np.array(Q), p=par(p0=k, p1=m, p2=chip, p13=fine), s=seed, lo=(-R-rmax*.8, -rmax*.55, -R-rmax*.8), hi=(R+rmax*.8, rmax*1.9, R+rmax*.8), lod=lod)
B = lambda k, lo, hi, lod, s=3: dict(kind=k, Q=np.zeros((1, 4)), p=np.zeros(16), s=s, lo=lo, hi=hi, lod=lod)
def roots(seed, P):
    """root chains that hug the block: start at a broken stump on the crown, wander down the faces, dive into the soil"""
    from rocks_lib import poly
    r = np.random.default_rng(seed); R = []; f = lambda x, y, z: poly(x, y, z, P, 0, len(P), .1); top = 3.
    while f(0., top, 0.) > 0: top -= .02
    def surf(a, y):
        q = 3.
        while q > .05 and f(q*np.cos(a), y, q*np.sin(a)) > 0: q -= .02
        return q
    R += [(0, top-.15, 0, .26), (.05, top+.42, .03, .17)]
    for i in range(11):
        a = i/11*6.283+r.uniform(-.25, .25); w = r.uniform(.045, .115)*(1.25 if i % 3 == 0 else .8); C = [(np.cos(a)*.10, top+.06, np.sin(a)*.10, w*1.5)]; da = r.uniform(-.5, .5)
        for k in range(1, 9):
            t = k/8; y = top*(1-t**1.5)-.02; a += da*.16+r.uniform(-.12, .12); q = max(surf(a, max(y, .0)), .25+.9*t)+w*.35; q = q if k > 1 else q*.6; C.append((q*np.cos(a), y+(.10 if k == 1 else 0), q*np.sin(a), w*(1.25-.55*t)))
        C.append((C[-1][0]*1.28, -.10, C[-1][2]*1.28, w*.6)); C.append((C[-1][0]*1.2, -.26, C[-1][2]*1.2, w*.4))
        for a_, b_ in zip(C[:-1], C[1:]): R += [a_, b_]
    return np.array(R)
def rootrock():
    h = (1.25, .80, 1.1); d = block(66, h, cut=7, k=.14, A=(.16, 1.3, .06, 3.9, .016, 12), ncr=0, fine=.012, sink=.2); d['Q'] = np.vstack([d['Q'], roots(9, d['Q'])]); d['kind'] = 7; d['lo'] = (-2.3, -.42, -2.2); d['hi'] = (2.3, 2.0, 2.2); d['lod'] = (4200, 1000, 180); return d
KIND = dict(granite=0, sandstone=1, basalt=2, limestone=3, obsidian=4, travertine=5, bone=6, egg=7)
S = dict(
    granite_a=dict(mat='granite', **block(11, (1.15, .85, .95))),
    granite_b=dict(mat='granite', **block(19, (1.25, 1.35, 1.0), cut=10, k=.03, A=(.30, 1.0, .10, 3.4, .024, 10), crack=.10, ncr=3)),
    granite_c=dict(mat='granite', **block(14, (1.35, .55, .95), cut=6, A=(.20, 1.5, .07, 4.6, .020, 12), jit=14)),
    erratic=dict(mat='granite', **block(21, (1.8, 1.35, 1.5), planes=rounded(21, 1.75, 1.3, 1.45, 20, .07), k=.45, A=(.14, .8, .035, 3.2, .010, 10), crack=.09, ncr=2, fine=.014, pad=.22)),
    slab_a=dict(mat='limestone', **block(31, (1.45, .32, 1.0), cut=7, k=.04, A=(.07, 1.8, .03, 5, .012, 13), crack=.03, bed=((.08, 1, .05), .13, .10), sink=.2, pad=.15, lod=(2600, 600, 110))),
    slab_b=dict(mat='sandstone', **block(33, (1.30, .72, 1.05), cut=7, k=.05, A=(.10, 1.4, .04, 4.5, .012, 13), crack=.05, bed=((-.10, 1, .06), .26, .15))),
    river_a=dict(mat='granite', **block(41, (.90, .52, .68), planes=rounded(41, .9, .52, .68, 18, .05), k=.34, A=(.05, 1.3, .010, 5, .003, 13), crack=.012, ncr=1, fine=.004, warp=.10, sink=.22, pad=.10, lod=(1800, 450, 90))),
    river_b=dict(mat='basalt', **block(43, (.70, .52, .60), planes=rounded(43, .7, .52, .6, 24, .035), k=.30, A=(.03, 1.5, .006, 5, .002, 13), ncr=0, fine=.003, warp=.08, sink=.22, pad=.10, lod=(1500, 400, 80))),
    pebbles=dict(mat='granite', **cluster(51, 1.0, 34, .055, .27, 16, .42, .015, .5, .002, True)),
    scree=dict(mat='granite', **cluster(53, 1.35, 30, .07, .42, 11, .07, .09, .45, .006)),
    columns=dict(mat='basalt', kind=2, Q=np.zeros((1, 4)), p=par(p0=.52, p1=1.75, p2=1.45, p3=3.1, p4=.10), s=71, lo=(-2.4, -.4, -2.3), hi=(2.6, 4.3, 2.3), lod=(4200, 1000, 220)),
    fin=dict(mat='sandstone', **block(81, (.80, 2.5, 2.4), cut=9, k=.18, A=(.16, .8, .05, 3, .014, 11), crack=.07, bed=((.05, 1, .08), .46, .23), sink=.07, jit=9, warp=.25, pad=.3, lod=(3800, 900, 170))),
    ledge=dict(mat='sandstone', **block(83, (1.8, .95, 1.5), cut=8, k=.10, A=(.14, 1.0, .05, 3.4, .014, 11), crack=.07, bed=((.03, 1, -.05), .38, .30), sink=.10, warp=.2, pad=.3, lod=(3600, 850, 160))),
    karst_a=dict(mat='limestone', kind=3, Q=np.array([[0, 0, 3.7, .95], [.85, .35, 2.5, .72], [-.75, .5, 2.0, .75], [.1, -.85, 2.75, .7], [-.6, -.55, 1.4, .6]]), p=par(p0=.25, p1=.15, p2=2.1, p3=.14, p9=1, p11=.9, p12=.045), s=91, lo=(-1.9, -.35, -1.9), hi=(1.95, 4.15, 1.75), lod=(4000, 950, 180)),
    karst_b=dict(mat='limestone', kind=3, Q=np.array([[0, 0, 1.15, 1.1], [1.0, .3, .85, .9], [-.95, .4, .95, .85], [.3, -.9, .75, .9], [-.6, -.8, .55, .8]]), p=par(p0=.35, p1=.13, p2=2.4, p3=.18, p9=1, p11=.6, p12=.035), s=95, lo=(-2.1, -.35, -2.0), hi=(2.2, 1.45, 1.6), lod=(3200, 800, 150)),
    bomb=dict(mat='basalt', kind=4, Q=np.zeros((1, 4)), p=par(p0=.85, p1=.50, p2=.52, p3=.055), s=101, lo=(-1.1, -.30, -.8), hi=(1.1, 1.0, .8), lod=(2000, 500, 90)),
    clinker=dict(mat='basalt', kind=4, Q=np.zeros((1, 4)), p=par(p0=.95, p1=.62, p2=.85, p4=.24), s=103, lo=(-1.45, -.45, -1.35), hi=(1.45, 1.55, 1.35), lod=(3200, 800, 150)),
    obsidian_a=dict(mat='obsidian', kind=5, Q=shift(joints(111, .62, .78, .50, jit=22, cuts=9, lo=.62, hi=.9), .5), p=par(p1=.17, p2=1.7, p3=.06, p4=4.5, p15=15), s=111, lo=(-1.1, -.40, -1.0), hi=(1.1, 1.95, 1.0), lod=(2600, 600, 110)),
    obsidian_b=dict(mat='obsidian', kind=5, Q=shift(joints(117, 1.0, .42, .72, jit=20, cuts=8, lo=.62, hi=.9), .26), p=par(p1=.15, p2=1.5, p3=.05, p4=4.5, p15=14), s=117, lo=(-1.5, -.40, -1.15), hi=(1.5, 1.0, 1.15), lod=(2600, 600, 110)),
    cliff_a=dict(mat='granite', kind=6, Q=np.zeros((1, 4)), p=par(p0=6., p1=12., p2=4., p3=2.6, p4=3.1, p5=1.5, p6=.55, p7=.22, p8=.75, p14=.10), s=121, lo=(-6.4, -1.1, -4.2), hi=(6.4, 13.2, 3.9), lod=(5200, 1300, 260)),
    cliff_b=dict(mat='sandstone', kind=6, Q=np.zeros((1, 4)), p=par(p0=7., p1=9., p2=4.5, p3=4.2, p4=1.25, p5=1.5, p6=1.0, p7=.20, p8=.42, p14=.02, p15=1), s=127, lo=(-7.4, -1.1, -4.7), hi=(7.4, 10.2, 5.0), lod=(5200, 1300, 260)),
    cliff_c=dict(mat='basalt', kind=2, Q=np.zeros((1, 4)), p=par(p0=.95, p1=5.4, p2=2.4, p3=12., p4=0., p5=1.), s=131, lo=(-6.2, -.7, -3.4), hi=(6.2, 14.4, 3.6), lod=(6000, 1500, 320)),
    rootrock=dict(mat='granite', **rootrock()),
    monolith=dict(mat='granite', **block(141, (.85, 2.9, .55), cut=8, k=.07, A=(.20, .9, .07, 3.3, .02, 11), crack=.05, ncr=2, sink=.09, jit=6, lo=.78, hi=.97, lod=(3400, 800, 150))),
    stalactite=dict(mat='travertine', kind=8, Q=np.array([[0, 0, .25, -2.3, .26], [.42, .15, .25, -1.25, .17], [-.36, .28, .25, -.85, .15], [.12, -.42, .25, -1.5, .16], [-.30, -.25, .25, -.55, .12], [.62, -.25, .25, -.5, .10], [-.62, .02, .25, -1.0, .11]]), p=par(p0=.012, p1=.10, p2=.55), s=151, lo=(-.95, -2.4, -.8), hi=(1.0, .22, .7), lod=(2600, 600, 120)),
    stalagmite=dict(mat='travertine', kind=8, Q=np.array([[0, 0, -.25, 1.75, .36], [.46, .20, -.25, .85, .27], [-.42, .22, -.25, .50, .26], [.10, -.50, -.25, 1.05, .24]]), p=par(p0=.014, p1=.16, p2=.42), s=153, lo=(-.95, -.22, -.95), hi=(1.0, 1.85, .75), lod=(2400, 560, 110)),
    cervical=dict(mat='bone', **B(20, (-.80, -.32, -.36), (.62, .52, .36), (2600, 700, 140))), dorsal=dict(mat='bone', **B(21, (-.30, -.27, -.62), (.30, 1.14, .62), (3000, 760, 150))),
    caudal=dict(mat='bone', **B(22, (-.40, -.64, -.38), (.26, .60, .38), (2000, 500, 110))), rib=dict(mat='bone', **B(23, (-.28, -2.22, -.10), (.14, .16, .96), (1500, 420, 120))),
    femur=dict(mat='bone', **B(24, (-.27, -.10, -.30), (.24, 2.06, .38), (2200, 520, 110))), skull_long=dict(mat='bone', **B(25, (-.44, -.20, -.22), (.50, .42, .22), (4200, 1000, 200))),
    skull_tyrant=dict(mat='bone', **B(26, (-.66, -.24, -.30), (.78, .48, .30), (5200, 1300, 260))), jaw_tyrant=dict(mat='bone', **B(27, (-.68, -.24, -.30), (.72, .16, .30), (3000, 700, 150))),
    scapula=dict(mat='bone', **B(28, (-1.12, -.36, -.26), (1.18, .48, .12), (1500, 380, 80))), pelvis=dict(mat='bone', **B(29, (-.98, -1.06, -.66), (1.0, 1.12, .66), (4200, 1000, 200))),
    egg=dict(mat='egg', **B(31, (-.12, -.15, -.12), (.12, .15, .12), (700, 220, 60))),
)
Z4 = np.zeros((1, 4))
S.update(
    arch=dict(mat='sandstone', kind=9, Q=Z4, p=par(p9=1, p8=.04, p11=.9, p12=.22), s=201, lo=(-17.5, -1.5, -5.5), hi=(17.5, 14, 5.5), lod=(9000, 2400, 500)),
    terrace=dict(mat='travertine', kind=10, Q=Z4, p=np.zeros(16), s=203, lo=(-13, -.35, -13), hi=(13, 3.7, 13), lod=(12000, 3000, 500)),
    geyser=dict(mat='travertine', kind=11, Q=Z4, p=np.zeros(16), s=205, lo=(-4.2, -.3, -4.2), hi=(4.2, 2.4, 4.2), lod=(3500, 900, 150)),
    nest=dict(mat='wood', kind=12, Q=Z4, p=np.zeros(16), s=207, lo=(-2.3, -.25, -2.3), hi=(2.3, .8, 2.3), lod=(3500, 800, 120)),
    track=dict(mat='limestone', kind=13, Q=Z4, p=np.zeros(16), s=209, lo=(-10.6, -.85, -5.6), hi=(10.6, 1.4, 5.6), lod=(14000, 2500, 300)),
)
CAP = dict(granite_a=1700, granite_b=1800, granite_c=1500, erratic=1700, columns=2400, cliff_a=2600, cliff_b=2600, cliff_c=2800, fin=2200, ledge=2000, scree=1800, pebbles=1600, rootrock=2600)   # near LOD budgets for the 150k in view limit
for k, d in S.items(): a, b, c = d['lod']; a = CAP.get(k, a); d['lod'] = (a, min(b, a//4), min(c, max(60, a//20)))
ORDER = list(S)
