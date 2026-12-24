"""Species recipes. Each returns [lod0,lod1,lod2] of {'bark':Mesh,'leaf':Mesh}. Registry SP at the bottom."""
import numpy as np
from core import *
from plant import *
import atlases as AT
V = lambda *a: np.array(a, float)
Rg = np.random.default_rng
def lobe_pts(lobes, n, rng, shell=.45):
    out = []; vol = np.array([np.prod(r) ** .7 for _, r in lobes]); vol = vol / vol.sum()
    for (c, r), f in zip(lobes, vol): k = max(6, int(n * f)); d = rand_dir(rng, k); d[:, 1] = np.where(d[:, 1] < -.35, -d[:, 1], d[:, 1]); u = (shell + (1 - shell) * rng.random(k)) ; out.append(np.asarray(c) + d * u[:, None] * np.asarray(r))
    return np.vstack(out)
def trunk_nodes(y0, y1, step, rng, wob=.3, lean=(0, 0)):
    n = max(3, int((y1 - y0) / step)); y = np.linspace(y0, y1, n); t = y / y1; s = rng.uniform(0, 50); return np.stack([wob * noise1(y * .16, s) * t + lean[0] * t ** 1.5, y, wob * noise1(y * .16, s + 9) * t + lean[1] * t ** 1.5], -1), np.arange(n) - 1
class Tree:
    """space-colonised tree"""
    def __init__(s, seed, atlas, y0, ytop, lobes, nattr, step, infl, kill, rfun, rlimb, rtip, wob=.3, lean=(0, 0), trop=(0, .08, 0), e=2.3, gnarl=.0, jit=.12, tile=1.2, H=None, nstart=None, shell=.45, inertia=.35):
        s.rng = rng = Rg(seed); s.atlas = atlas; s.T, par = trunk_nodes(y0, ytop, step, rng, wob, lean); s.nT = len(s.T); s.rfun = rfun; s.tile = tile; s.H = H or max(c[1] + r[1] for c, r in lobes); A = lobe_pts(lobes, nattr, rng, shell); P, par = colonize(s.T, par, A, step, infl, kill, rng, trop, inertia, jit); s.sk = k = Skel(P, par, rtip, e, None)
        g = np.log(rlimb / rtip) / np.log(max(k.r[s.nT - 1], rtip * 1.5) / rtip); k.r = rtip * (k.r / rtip) ** min(g, 1.6); k.r[:s.nT] = [rfun(y) for y in s.T[:, 1]]
        if gnarl: w = np.clip(np.linalg.norm(k.P - s.T[-1], axis=1) / 6, 0, 1)[:, None] * (np.arange(len(k.P)) >= s.nT)[:, None]; k.P = k.P + w * gnarl * np.stack([noise3(k.P * .33, q) for q in (1, 2, 3)], -1)
        k.P[:s.nT] = s.T; s.crown(lobes); n = len(k.P); s.ph = np.zeros(n); s.tipd = np.zeros(n); L0 = k.len[s.nT - 1]; Lm = max(k.len.max() - s.T[0, 1] * 0, 1)
        for i in k.order:
            p = k.par[i]; s.ph[i] = 0 if i < s.nT else (rng.random() if p < s.nT else s.ph[p])
        for i in reversed(k.order):
            for j in k.kids[i]: s.tipd[i] = max(s.tipd[i], s.tipd[j] + np.linalg.norm(k.P[i] - k.P[j]))
        s.fl = np.where(np.arange(n) < s.nT, .06 * (k.P[:, 1] / s.H), .06 + .74 * np.clip(1 - s.tipd / max(s.tipd[s.nT:].max() if n > s.nT else 1, .1), 0, 1) ** 1.6 * np.clip(k.len / Lm, 0, 1)); s.limbs = []; s.cards = Cards()
        for c, lv in k.chains():
            r = k.r[c].copy(); Q = k.P[c].copy()
            if c[0] < s.nT and lv > 0: r[0] = min(r[1] * 1.7 if len(r) > 1 else r[0], k.r[c[0]] * .85); r[1:2] *= 1.12
            elif lv > 0: r[0] = min(r[1] * 1.25 if len(r) > 1 else r[0], r[0])
            if len(c) < 2: continue
            s.limbs.append(Limb(Q, r, s.fl[c], s.ph[c[-1]], moss=.55 * float(np.clip(r.max() / .25, 0, 1)), tile=tile))
    def crown(s, lobes): c = np.array([q for q, _ in lobes]); r = np.array([q for _, q in lobes]); lo, hi = (c - r).min(0), (c + r).max(0); s.cc = V((lo[0] + hi[0]) / 2, lo[1] + (hi[1] - lo[1]) * .22, (lo[2] + hi[2]) / 2); s.cr = np.maximum((hi - lo) * [.5, .78, .5], .5)
    def foliate(s, n, cells, L, thr, out=.45, up=.15, rnd=.45, tan=.7, nup=.75, nrnd=.55, droop=.15, tip=1.5, cw=None, w=1.):
        k, rng = s.sk, s.rng; i = np.where((np.arange(len(k.P)) >= s.nT) & (k.r < thr))[0]; pr = 1 / (.35 + s.tipd[i] / tip) ; pr /= pr.sum(); j = rng.choice(i, n, p=pr); f = rng.random(n)[:, None]; pa = k.par[j]; b = k.P[pa] * (1 - f) + k.P[j] * f; t = nrm(k.P[j] - k.P[pa]); o = nrm(b - s.cc); d = nrm(t * tan + o * out + UP * up + rng.normal(0, rnd, (n, 3))); nn = UP * nup + o * .35 + rng.normal(0, nrnd, (n, 3)); s.cards.add(b - d * .06 * L, d, nn, L * rng.uniform(.68, 1.32, n), rng.choice(cells, n, p=cw), s.ph[j] + rng.uniform(-.08, .08, n), np.clip(s.fl[j] + .08, 0, 1), np.clip(s.fl[j] + .32, 0, 1), droop=droop * rng.uniform(.3, 1.8, n), w=w); return s
_mip = {}
def cover(m, atlas, lo, hi, px=150):
    """silhouette coverage (covered pixels over 4 azimuths, 12 deg elevation) of a leaf mesh inside fixed bounds"""
    import raster as R
    if atlas not in _mip: A = atlas_alpha(atlas); _mip[atlas] = A.reshape(A.shape[0] // 8, 8, A.shape[1] // 8, 8).mean((1, 3)).astype(np.float32)
    P, _, U, _, _, F = m.arrays(); R0 = max(abs(lo[0]), abs(hi[0]), abs(lo[2]), abs(hi[2])) * 1.25; y0, y1 = lo[1] - 2, hi[1] + 2; k = px / (y1 - y0); W = int(2 * R0 * k) + 2; n = 0
    for a in (.3, 1.1, 1.9, 2.7):
        f = np.array([np.cos(a) * .978, .208, np.sin(a) * .978]); r = np.array([np.sin(a), 0, -np.cos(a)]); u = np.cross(f, r); u = u * np.sign(u[1]); Q = np.stack([P @ r * k + W / 2, (y1 - P @ u) * k, P @ f], -1).astype(np.float32); n += int((R.raster_tex(Q, F, U.astype(np.float32), np.ones(len(F), np.int64), None, _mip[atlas], None, 0, W, px, 1.)[0] >= 0).sum())
    return max(n, 1)
def assemble(limbs, cards, atlas, wood, tol, ncards, seg, maps, crown, volw=(.55, .55, .3, .35), extra=None, puffn=40, rng=None, ao=None, grow=(1.0, 1.05), mossf=None, aoK=dict(), fold=.10, gao=1.2, sbias=0):
    """build the three LODs. wood/tol/seg per lod, ncards for lod1,2, maps = cell renames for lod1,2"""
    rng = rng or Rg(5); K = cards.get() if cards else None; out = []; cov = []
    if K is not None:
        if puffn: puffs(K, puffn, rng, K['keep'] == 0)
        ca = ao or CrownAO(K, atlas, **aoK); aof = lambda P: ca(P) * ground_ao(P, gao)
    else: aof = lambda P: ground_ao(P, gao)
    for l in range(3):
        W, F = Mesh(), Mesh(); used = 0
        if extra: extra(l, W, F, aof)
        used = W.tris; limbs_mesh(W, limbs, l, max(0, wood[l] - used), tol[l], mossf, sbias)
        for q in range(len(W.p)): W.c[q][:, 2] *= aof(W.p[q])
        if K is not None:
            kp = K['keep']; sub = lambda m: {a: b[m] for a, b in K.items()}; sg = seg[l]
            if l == 0: P = [sub(np.ones(len(kp), bool))]
            else:
                P = [sub((kp == 2) | ((kp == 1) & (l == 1)))]; z = kp == 0
                if z.any() and ncards[l - 1]:
                    q = merge_cards(sub(z), ncards[l - 1], maps[l - 1], rng, grow[l - 1])
                    if z.sum() > 200:  # scale the clusters until the lod0 silhouette coverage is matched
                        q0 = sub(z); bb = q0['b'].min(0), (q0['b'] + q0['d'] * q0['L'][:, None]).max(0)
                        def cv(k_): m_ = Mesh(); emit(m_, k_, atlas, sg, crown, 1., volw, fold=0., ncol=1); return cover(m_, atlas, *bb)
                        c0 = cv(q0); cen = q['b'] + q['d'] * q['L'][:, None] * .5; L_ = q['L'].copy(); s_ = 1.
                        for it in range(6):
                            q['L'] = L_ * s_; q['b'] = cen - q['d'] * q['L'][:, None] * .5; c1 = cv(q) / c0
                            if abs(c1 - 1) < .02 or it == 5: break
                            s_ = float(np.clip(s_ * c1 ** -.8, .7, 1.9))
                        cov.append((round(s_, 2), round(c1, 2)))
                    P.append(q)
            for q in P:
                if len(q['b']): emit(F, q, atlas, sg, crown, aof, volw, fold=0., ncol=1)
        out.append({'bark': W if W.p else None, 'leaf': F if F.p else None})
    if cov: print('   lod scale, coverage vs lod0', cov)
    return out
def ring_lobes(rng, rings, jit=.12):
    """rings: (count, radius, y, rx, ry)"""
    L = []
    for n, R, y, rx, ry in rings:
        a0 = rng.uniform(0, 6.28)
        for i in range(n): a = a0 + (i + rng.uniform(-.28, .28)) * 6.2832 / n; q = R * rng.uniform(1 - jit * 1.6, 1 + jit); k = rng.uniform(.78, 1.2); L.append((V(np.cos(a) * q, y + rng.uniform(-1, 1) * ry * .45, np.sin(a) * q), V(rx * k, ry * k, rx * k)))
    return L
def drape(rng, a, b, sag, r, n=9, ph=.5, top=.5): t = np.linspace(0, 1, n)[:, None]; P = a * (1 - t) + b * t - UP * sag * 4 * t * (1 - t) + np.stack([noise1(t[:, 0] * 5, rng.uniform(0, 99)), t[:, 0] * 0, noise1(t[:, 0] * 5, rng.uniform(0, 99))], -1) * .15; return Limb(P, r, top * np.sin(np.pi * t[:, 0]) + .1, ph, moss=.35, tile=.6, imp=.02)
def dress(tr, rng, nmoss=40, nepi=10, nvine=0, vineR=None, vineH=12, mossL=1.6, rmin=.12, rmax=.75, nl=0, lianas=None):
    """epiphytes, hanging moss, climbing vines, lianas"""
    k = tr.sk; ty = np.zeros(len(k.P)); i = np.where((np.arange(len(k.P)) >= tr.nT) & (k.r > rmin) & (k.r < rmax))[0]; d = nrm(k.P[i] - k.P[k.par[i]]); i = i[np.abs(d[:, 1]) < .75]
    if len(i) and nmoss: j = rng.choice(i, nmoss); f = rng.random((nmoss, 1)); b = k.P[j] * f + k.P[k.par[j]] * (1 - f) - UP * (k.r[j] * .8)[:, None]; a = rng.uniform(0, 6.28, nmoss); tr.cards.add(b, V(0, -1, 0), np.stack([np.cos(a), a * 0, np.sin(a)], -1), mossL * rng.uniform(.5, 1.4, nmoss), 'moss', tr.ph[j], tr.fl[j], .9, vc=b + [0, 1, 0], vr=2, droop=0, keep=np.where(rng.random(nmoss) < .5, 1, 3))
    if len(i) and nepi:
        for j in rng.choice(i, nepi): b = k.P[j] + UP * k.r[j] * .7; a = rng.uniform(0, 6.28); [tr.cards.add(b, V(np.cos(a + q) * .25, 1, np.sin(a + q) * .25), V(np.cos(a + q), .3, np.sin(a + q)), rng.uniform(1.0, 1.7), 'epi', tr.ph[j], tr.fl[j], .5, vc=b - UP * .3, vr=1, droop=.05, keep=1 if q == 0 else 3) for q in (0, 2.1, 4.2)]
    for _ in range(nl):
        j = rng.choice(i); b = k.P[j]; q = b * [.55, 0, .55] + V(rng.uniform(-1.5, 1.5), rng.uniform(-.3, 7), rng.uniform(-1.5, 1.5)); a = np.arctan2(b[2], b[0]) + rng.uniform(-.7, .7); q = V(np.cos(a), 0, np.sin(a)) * rng.uniform(1.6, 5.5) - UP * .1; mid = b * [.8, 0, .8] + UP * b[1] * rng.uniform(.35, .6); P = catmull(np.array([b, b * .94 + [0, -b[1] * .06, 0], mid, lerp(mid, q, .6) + rng.normal(0, .7, 3) * [1, 0, 1], q]), 18); s_ = np.linspace(0, 1, 18); w_ = rng.uniform(0, 99, 2); P += np.stack([noise1(s_ * 7, w_[0]), 0 * s_, noise1(s_ * 7, w_[1])], -1) * (.55 * np.sin(np.pi * s_))[:, None]; rr_ = rng.uniform(.045, .10); tr.limbs.append(Limb(P, rr_, .55 * np.sin(np.pi * s_) + .05, rng.random(), moss=.35, tile=.6, imp=.02)); m_ = 5; f_ = rng.uniform(.25, .95, m_); b_ = np.stack([np.interp(f_, s_, P[:, k_]) for k_ in range(3)], -1); g_ = rng.uniform(0, 6.28, m_); tr.cards.add(b_, np.stack([np.cos(g_) * .3, -np.ones(m_), np.sin(g_) * .3], -1), np.stack([np.cos(g_), .2 + 0 * g_, np.sin(g_)], -1), rng.uniform(1.4, 2.6, m_), 'vine', .4, .4, .8, vc=b_, vr=1., droop=0, keep=3)
    return tr
def climb(tr, rng, n, rfun, path, h0, h1, L=1.9, keep=1, cell='vine'):
    y = h0 + (h1 - h0) * rng.random(n) ** 1.4; a = rng.vonmises(rng.uniform(0, 6.28), .9, n); r = np.array([rfun(q) for q in y]) * 1.02; c = np.stack([np.interp(y, path[:, 1], path[:, 0]), y, np.interp(y, path[:, 1], path[:, 2])], -1); o = np.stack([np.cos(a), a * 0, np.sin(a)], -1); tr.cards.add(c + o * r[:, None], UP + o * .10 + rng.normal(0, .16, (n, 3)), o + rng.normal(0, .12, (n, 3)), L * rng.uniform(.7, 1.3, n), cell, .3, .04, .12, vc=c, vr=r * 1.6, droop=0, keep=np.where(rng.random(n) < .5, keep, 3))
# ------------------------------------------------------------------ giants
def kapok(v):
    rng = Rg(100 + v); yt = (30., 27.5)[v]; rf = lambda y: float(np.interp(y, [0, 6, 12, yt, yt + 5], [1.45, 1.28, 1.12, .82, .7])); L = ring_lobes(rng, [(3, 4.5, yt + 17, 5, 2.6), (6, 10.5, yt + 14.5, 5, 2.6), (8, 16.5, yt + 10.5, 4.8, 2.3)]); L += [(V(9.5, yt + 2, -4), V(3.6, 1.7, 3.6)), (V(-7, yt + 5, 8.), V(3.4, 1.7, 3.4))] if v == 0 else [(V(-10, yt + 3, 3), V(4, 1.8, 4))]; [L.pop(int(rng.integers(5, len(L) - 2))) for _ in range(2)]
    t = Tree(101 + v, 'trees', 9.4, yt, L, 2300, .95, 9, 1.75, rf, .62, .022, wob=.7, lean=(.8, -.5), trop=(0, .10, 0), gnarl=.55, tile=2.2, H=yt + 19); t.foliate(3700, ['kapok_a'], 2.3, .16, tip=2.4, rnd=.5); dress(t, rng, 46, 12, nl=5); path = np.vstack([[[0, -3, 0], [0, 0, 0]], t.T]); climb(t, rng, 26, rf, path, 5, 20, 2.4)
    nb = 7 - v; a0 = rng.uniform(0, 6); B = [(a0 + (i + rng.uniform(-.2, .2)) * 6.2832 / nb, rng.uniform(2.9, 5.2), rng.uniform(6.5, 10.3), rng.uniform(-.22, .22)) for i in range(nb)]; roots = []
    for b in B: roots += surface_roots(rng, 1, 1.3 + b[1], 6.5, .30, start=[b[0] + .1 * b[3]])
    def ex(l, W, F, ao): buttress(W, l, path, rf, B, 0, seed=v); limbs_mesh(W, roots, l, (760, 170, 0)[l], (.03, .10, 1)[l])
    return assemble(t.limbs, t.cards, 'trees', (7600, 2000, 330), (.07, .28, .8), (1750, 430), ({'*': 1, 'epi': 2}, 1, 1), ({'kapok_a': 'kapok_b'},) * 2, (t.cc, t.cr), volw=(.5, .6, .3, .35), extra=ex, puffn=70, rng=rng, grow=(1.12, 1.22))
def fig(v):
    rng = Rg(200 + v); yt = 7.5; rf = lambda y: float(np.interp(y, [0, 3, yt, yt + 4], [1.5, 1.25, 1.0, .8])); L = ring_lobes(rng, [(1, 0, 25.5, 6.6, 3.2), (6, 7.5, 23.5, 6.4, 3.2), (10, 14.5, 19.2, 6.2, 3.4), (9, 14.5, 14.5, 5., 2.6)]); t = Tree(201 + v, 'trees', 1.2, yt, L, 2900, .9, 8, 1.55, rf, .85, .022, shell=.3, wob=.5, trop=(0, .06, 0), gnarl=.7, tile=2.0, H=30, inertia=.45); t.foliate(3900, ['fig_a'], 2.35, .13, tip=2.2, rnd=.55, out=.4); dress(t, rng, 40, 12, nl=3); stems = []
    for i in range(10 - v):  # strangler lattice: stems that cross and fuse
        a = i * 6.2832 / (10 - v) + rng.uniform(-.2, .2); n = 14; y = np.linspace(-1.2, yt + 2.5, n); tw = rng.choice([-1, 1]) * rng.uniform(.3, 1.1); R_ = np.interp(y, [-1.2, 0, 1.2, 4, yt + 2.5], [3.4, 2.5, 1.55, 1.1, .75]) * rng.uniform(.9, 1.12); aa = a + tw * (y + 1) / 10 + .12 * noise1(y * .7, i); stems.append(Limb(np.stack([np.cos(aa) * R_, y, np.sin(aa) * R_], -1), np.interp(y, [-1.2, .3, 3, yt + 2.5], [.62, .5, .42, .3]) * rng.uniform(.75, 1.25), .0, moss=.75, tile=2., imp=3))
    k = t.sk; ii = np.where((np.arange(len(k.P)) >= t.nT) & (k.r > .09) & (k.r < .5) & (k.P[:, 1] < 19) & (np.hypot(k.P[:, 0], k.P[:, 2]) > 4))[0]; pil = rng.choice(ii, 26, replace=False)
    for q, j in enumerate(pil):
        b = k.P[j]; full = q < 13; y1 = -.6 if full else rng.uniform(1.5, b[1] * .7); n = 11; y = np.linspace(b[1], y1, n); s = np.linspace(0, 1, n); r0 = rng.uniform(.07, .22) if full else rng.uniform(.02, .045); w = np.stack([noise1(s * 3, q), noise1(s * 3, q + 40)], -1) * (.45 if full else .2) * np.minimum(1, s * 4)[:, None]; stems.append(Limb(np.stack([b[0] + w[:, 0], y, b[2] + w[:, 1]], -1), r0 * (np.interp(s, [0, .3, .9, 1], [.75, .8, 1.15, 1.7]) if full else 1 - .6 * s), 0. if full else np.linspace(.1, .6, n), rng.random(), moss=.5, tile=1.2, imp=.5 if full else .01))
        if full and r0 > .13: stems += surface_roots(rng, 2, r0, 1.8, .07, branch=False); [setattr(x, 'P', x.P + [b[0] + w[-2, 0], 0, b[2] + w[-2, 1]]) for x in stems[-2:]]
    roots = surface_roots(rng, 11, 2.4, 6.5, .34)
    def ex(l, W, F, ao): limbs_mesh(W, stems, l, (2500, 760, 150)[l], (.05, .18, .6)[l]); limbs_mesh(W, roots, l, (1000, 220, 0)[l], (.03, .10, 1)[l])
    return assemble(t.limbs, t.cards, 'trees', (8300, 2000, 330), (.06, .26, .8), (1750, 430), ({'*': 1, 'epi': 2}, 1, 1), ({'fig_a': 'fig_b'},) * 2, (t.cc, t.cr), volw=(.45, .65, .3, .35), extra=ex, puffn=70, rng=rng, grow=(1.12, 1.22))
# ------------------------------------------------------------------ trees
def flare(R, y, n=2.6, k=.9): return R * (1 + k * np.exp(-np.maximum(y, 0) * n))
def base_trunk(W, l, T, rf, seed, lobes=6, amp=.25, top=5., tile=1.2, moss=.7, sink=1.3, limb=None):
    """flared, lobed bole. limb: the trunk limb it is welded to (shared end ring, texture repeats, v and moss)"""
    reps = None
    if limb is not None: top = float(limb.P[0, 1]); reps = limb.reps = max(1, round(2 * np.pi * limb.r[0] / tile)); T = np.vstack([T[T[:, 1] < top - .05], limb.P[:3]])
    ys = {0: [-sink, -.02, .22, .5, .95, 1.7, 3., top], 1: [-sink, .15, .9, top], 2: [-sink, .4, top]}[l]; ys = [y for y in ys[:-1] if y < top - .25] + [top]; pp = np.array([[np.interp(y, T[:, 1], T[:, 0]), y, np.interp(y, T[:, 1], T[:, 2])] for y in ys]); lf = lobed(lobes, 1., seed); th0 = None; f = lambda th, i: 1 + amp * np.exp(-max(ys[i], 0) * .85) * (1 if ys[i] < top - .01 else 0) * (lf(th) - 1); n = (22, 11, 6)[l]; q = Mesh(); tube(q, pp, [rf(y) for y in ys[:-1]] + [limb.r[0] if limb is not None else rf(ys[-1])], n, tile=tile, rfun=f, phase=0., reps=reps); q.u[0][:, 1] -= q.u[0][-1, 1]; [q.m[j].__setitem__((slice(None), 0), np.clip(moss * smooth(5, 0, q.p[j][:, 1]) * (.45 + .9 * (noise3(q.p[j] * 1.1, seed) * .5 + .5)) + (0 if limb is None else smooth(0, top, q.p[j][:, 1]) * limb_moss(limb.moss, q.p[j], q.n[j])), 0, 1)) for j in range(len(q.p))]; W.merge(q)
def trunk_of(L): return max(L, key=lambda q: q.r[0] - .02 * q.P[0, 1])
def broadleaf(v):
    rng = Rg(300 + v); yt = (14.5, 15.5)[v]; rf = lambda y: float(np.interp(y, [0, 2, 9, yt, yt + 4], [.46, .39, .32, .22, .18]) * (1 + .55 * np.exp(-max(y, 0) * 1.6))); L = ring_lobes(rng, [(1, .6, 21.8, 3.2, 2.5), (4, 3.5, 19.4, 3.3, 2.4), (6, 5.2, 15.8, 3., 2.2), (4, 4.6, 12.3, 2.5, 1.5)]) if v == 0 else ring_lobes(rng, [(1, .5, 23.2, 2.9, 2.5), (4, 2.9, 20.6, 3., 2.5), (5, 4.3, 17.2, 2.8, 2.2), (3, 3.8, 13.6, 2.2, 1.4)])
    t = Tree(301 + v, 'trees', 4.4, yt, L, 2000, .55, 5, 1.0, rf, .17, .011, shell=.25, wob=.45, lean=(.5, .3), trop=(0, .14, 0), gnarl=.3, tile=1.2, H=24); t.foliate(2750, ['broad_a'], 1.28, .075, tip=2.4, out=.35, rnd=.55, nrnd=.65); dress(t, rng, 12, 3, mossL=1.1, rmin=.06, rmax=.3); climb(t, rng, 8, rf, np.vstack([[[0, 0, 0]], t.T]), .6, 7, 1.7); roots = surface_roots(rng, 5, .6, 2.6, .11, branch=False)
    def ex(l, W, F, ao): base_trunk(W, l, np.vstack([[[0, -2, 0], [0, 0, 0]], t.T]), rf, 5 + v, 5, .32, limb=trunk_of(t.limbs)); limbs_mesh(W, roots, l, (240, 0, 0)[l], .02)
    return assemble(t.limbs, t.cards, 'trees', (3150, 850, 170), (.035, .14, .4), (1000, 255), (1, 1, 1), ({'broad_a': 'broad_b'},) * 2, (t.cc, t.cr), volw=(.42, .7, .3, .4), extra=ex, puffn=36, rng=rng, grow=(1.12, 1.25))
def flatcrown(v):
    """open-country umbrella tree: low fork, rising limbs, thin flat layered crown"""
    rng = Rg(340 + v); yt = (2.6, 3.3)[v]; k = (1., .82)[v]; rf = lambda y: float(np.interp(y, [0, 1.2, yt, yt + 3], [.40, .33, .29, .18]) * (1 + .45 * np.exp(-max(y, 0) * 2.2)))
    L = ring_lobes(rng, [(1, .4, 9.7, 3.1, .5), (6, 3.3, 9.5, 2.9, .5), (10, 5.8, 9.0, 2.5, .42)] if v == 0 else [(1, .4, 9.2, 2.7, .5), (5, 2.7, 9.0, 2.6, .5), (8, 4.7, 8.5, 2.2, .42), (2, 3.2, 6.6, 1.5, .3)], .12)
    t = Tree(341 + v, 'trees', 1.2, yt, L, 2300, .42, 9, .62, rf, .19, .010, shell=.1, wob=.25, lean=(.3, -.2), trop=(0, .05, 0), gnarl=.45, tile=1.2, H=10.5, inertia=.5); t.foliate(3000, ['broad_a'], .92, .05, tip=1.6, out=.45, up=.3, rnd=.5, nup=1.2, nrnd=.4, droop=.05)
    def ex(l, W, F, ao): base_trunk(W, l, np.vstack([[[0, -2, 0], [0, 0, 0]], t.T]), rf, 55 + v, 5, .28, tile=1.2, moss=.12, limb=trunk_of(t.limbs)); limbs_mesh(W, surface_roots(Rg(56 + v), 5, .45, 1.8, .10, branch=False), l, (240, 0, 0)[l], .02)
    for q in t.limbs: q.moss = .1
    return assemble(t.limbs, t.cards, 'trees', (2700, 850, 190), (.035, .11, .3), (980, 245), (1, 1, 1), ({'broad_a': 'broad_b'},) * 2, (t.cc, t.cr), volw=(.35, .5, .6, .4), extra=ex, puffn=30, rng=rng, grow=(1.05, 1.15), aoK=dict(k=.5))
def whorl_tree(seed, H, rf, wob, whorls, card, atlas='trees', lean=(0, 0)): pass
def araucaria(v):
    rng = Rg(400 + v); H = (39., 34.)[v]; rf = lambda y: float(np.interp(y, [0, 3, H * .6, H], [.62, .52, .36, .06]) * (1 + .35 * np.exp(-max(y, 0) * 1.2))); T, _ = trunk_nodes(0, H, 1.2, rng, .55, (.9, .4)); C = Cards(); limbs = [Limb(T[3:], [rf(y) for y in T[3:, 1]], .08 * (T[3:, 1] / H) ** 2, 0, moss=.25, tile=1.4, imp=9)]; y = H * (.50 if v == 0 else .42)
    while y < H - .4:
        t = (y / H - .42) / .58; n = int(rng.integers(6, 9)); a0 = rng.uniform(0, 6.28); Lb = (6.6 * np.interp(t, [0, .25, .75, 1], [.72, 1, .82, .22])) * (1 if v == 0 else .9)
        for i in range(n):
            if rng.random() < .10: continue
            a = a0 + i * 6.2832 / n + rng.normal(0, .12); l = Lb * rng.uniform(.75, 1.12); k = 8; s = np.linspace(0, 1, k); o = V(np.cos(a), 0, np.sin(a)); rise = np.interp(t, [0, .5, 1], [-.22, .10, .70]); c = np.array([np.interp(y, T[:, 1], T[:, 0]), y, np.interp(y, T[:, 1], T[:, 2])]); P = c + o * (s * l)[:, None] + UP * ((rise * s + (-.25 * np.sin(np.pi * s * .8) + .32 * s ** 3)) * l * .8)[:, None] + V(-o[2], 0, o[0]) * (.12 * noise1(s * 3, rng.uniform(0, 99)) * l * s)[:, None]; ph = rng.random(); limbs.append(Limb(P, np.linspace(.085, .02, k) * (l / 6.5 + .25), np.linspace(.06, .6, k), ph, moss=.15, tile=1.2, imp=.08))
            m = max(7, int(l * 2.9)); q = np.linspace(.40, 1, m) ** .85 + rng.normal(0, .02, m); q = np.clip(q, .3, 1); b = np.stack([np.interp(q, s, P[:, j]) for j in range(3)], -1); tg = nrm(np.gradient(P, axis=0)); td = np.stack([np.interp(q, s, tg[:, j]) for j in range(3)], -1); sd = np.where(np.arange(m) % 2, 1, -1); side = V(-o[2], 0, o[0]); ang = sd * np.interp(q, [.3, .95, 1], [1.05, .55, .0]); d = td * np.cos(ang)[:, None] + side * np.sin(ang)[:, None] + UP * rng.uniform(.0, .45, m)[:, None]; big = rng.uniform(1.5, 2.25, m) * np.interp(q, [.3, .8, 1], [.8, 1, .85]) * (.6 + .4 * l / 6.6); C.add(b, d, UP * 1. + rng.normal(0, .35, (m, 3)), big, 'arauc_b', ph, np.interp(q, [0, 1], [.1, .6]), .85, vc=c + o * l * .55 - UP * 1.2, vr=l * .6, droop=-.12, w=1.25)
        y += rng.uniform(.85, 1.35) * np.interp(t, [0, 1], [1.15, .62])
    for _ in range(14): yy = rng.uniform(.18, .46) * H; a = rng.uniform(0, 6.28); l = rng.uniform(.4, 2.2); o = V(np.cos(a), -.15, np.sin(a)); c = np.array([np.interp(yy, T[:, 1], T[:, 0]), yy, np.interp(yy, T[:, 1], T[:, 2])]); limbs.append(Limb(np.array([c, c + o * l * .5 - UP * .05, c + o * l - UP * .25 * l]), [.07, .05, .03], .1, dead=.8, tile=1.2, imp=.03, cap=False))
    def ex(l, W, F, ao): base_trunk(W, l, T, rf, 15 + v, 6, .15, tile=1.4, limb=limbs[0])
    K = C.get(); cr = (V(.8, H * .62, .3), V(7, H * .42, 7)); print('  arauc cards', len(K['b'])); return assemble(limbs, C, 'trees', (4200, 1300, 230), (.03, .12, .5), (820, 235), (1, 1, 1), ({}, {}), cr, volw=(.6, .5, .45, .4), extra=ex, puffn=0, rng=rng, grow=(1.05, 1.15), aoK=dict(cover=.32, k=.55, res=34))
def redwood(v):
    rng = Rg(500 + v); H = (41., 36.)[v]; rf = lambda y: float(np.interp(y, [0, 2, 6, H * .5, H], [.95, .78, .66, .42, .04]) * (1 + .65 * np.exp(-max(y, 0) * .9))); T, _ = trunk_nodes(0, H, 1.2, rng, .35, (.4, -.3)); C = Cards(); limbs = [Limb(T[4:], [rf(y) for y in T[4:, 1]], .08 * (T[4:, 1] / H) ** 2, 0, moss=.2, tile=1.6, imp=9)]; y = H * .17; g = rng.uniform(0, 6)
    while y < H - .3:
        t = (y / H - .17) / .83; g += 2.4 + rng.normal(0, .25); l = 6.0 * np.interp(t, [0, .12, .5, .85, 1], [.62, 1, .80, .38, .10]) * rng.uniform(.62, 1.15) * (1.3 if rng.random() < .06 else 1); o = V(np.cos(g), 0, np.sin(g)); k = 7; s = np.linspace(0, 1, k); el = np.interp(t, [0, .4, 1], [-.16, .16, .95]) + rng.normal(0, .13); c = np.array([np.interp(y, T[:, 1], T[:, 0]), y, np.interp(y, T[:, 1], T[:, 2])]); P = c + o * (s * l * np.cos(el))[:, None] + UP * ((np.sin(el) * s - .20 * s ** 2 * (1 - t)) * l)[:, None] + V(-o[2], 0, o[0]) * (.1 * noise1(s * 3, rng.uniform(0, 99)) * l * s)[:, None]; ph = rng.random(); limbs.append(Limb(P, np.linspace(.075, .012, k) * (l / 6 + .2), np.linspace(.06, .6, k), ph, moss=.15, tile=1.2, imp=.05 * l / 6)); m = max(5, int(l * 3.3 + 3)); q = np.clip(np.linspace(.10, 1., m) + rng.normal(0, .02, m), .15, 1); b = np.stack([np.interp(q, s, P[:, j]) for j in range(3)], -1); tg = nrm(np.gradient(P, axis=0)); td = np.stack([np.interp(q, s, tg[:, j]) for j in range(3)], -1); sd = np.where(np.arange(m) % 2, 1, -1); side = V(-o[2], 0, o[0]); ang = sd * np.interp(q, [.2, .9, 1], [1.0, .6, 0]); d = td * np.cos(ang)[:, None] + side * np.sin(ang)[:, None] - UP * rng.uniform(-.25, .75, m)[:, None]; C.add(b, d, UP + rng.normal(0, .55, (m, 3)), rng.uniform(.95, 1.6, m) * np.interp(l, [.5, 5], [.62, 1.12]), 'redwood_a', ph, np.interp(q, [0, 1], [.1, .55]), .85, vc=c + o * l * .5 - UP * .9, vr=l * .55 + .4, droop=.24, w=1.05); y += .215 * np.interp(t, [0, 1], [1.05, .72])
    def ex(l, W, F, ao): base_trunk(W, l, T, rf, 25 + v, 9, .42, tile=1.6, moss=.45, limb=limbs[0]); limbs_mesh(W, surface_roots(Rg(7 + v), 7, 1.1, 2.6, .16, branch=False), l, (300, 0, 0)[l], .03)
    K = C.get(); print('  redwood cards', len(K['b'])); return assemble(limbs, C, 'trees', (3300, 900, 170), (.03, .14, .5), (1000, 260), (1, 1, 1), ({'redwood_a': 'redwood_b'},) * 2, (V(0, H * .3, 0), V(6, H * .66, 6)), volw=(.6, .6, .35, .3), extra=ex, puffn=0, rng=rng, grow=(1.15, 1.25), aoK=dict(cover=.35, k=.5, res=36))
def ginkgo(v):
    rng = Rg(600 + v); yt = (12.5, 11.)[v]; rf = lambda y: float(np.interp(y, [0, 2, 6, yt, yt + 4], [.42, .34, .27, .15, .12]) * (1 + .45 * np.exp(-max(y, 0) * 1.8))); L = ring_lobes(rng, [(1, .3, 17.2, 1.5, 3.4), (4, 1.9, 14, 1.7, 3.), (6, 3.1, 10.2, 1.8, 2.6), (6, 3.5, 6.6, 1.8, 1.8)], .25); t = Tree(601 + v, 'trees', 2.2, yt, L, 1700, .5, 4, .85, rf, .13, .010, shell=.2, wob=.3, lean=(-.3, .3), trop=(0, .26, 0), gnarl=.25, tile=1.2, H=20, inertia=.5); t.foliate(2650, ['ginkgo_a'], 1.08, .10, tip=3.5, out=.3, up=.3, rnd=.5, nrnd=.85, nup=.4)
    def ex(l, W, F, ao): base_trunk(W, l, np.vstack([[[0, -2, 0], [0, 0, 0]], t.T]), rf, 35 + v, 6, .25, limb=trunk_of(t.limbs)); limbs_mesh(W, surface_roots(Rg(17 + v), 5, .55, 1.6, .09, branch=False), l, (200, 0, 0)[l], .02)
    return assemble(t.limbs, t.cards, 'trees', (3400, 850, 170), (.03, .12, .35), (1000, 255), (1, 1, 1), ({'ginkgo_a': 'ginkgo_b'},) * 2, (t.cc, t.cr), volw=(.4, .7, .3, .45), extra=ex, puffn=34, rng=rng, grow=(1.1, 1.2))
def snag(v):
    rng = Rg(700 + v); H = (15., 9.)[v]; rf = lambda y: float(np.interp(y, [0, 2, H], [.55, .44, .24]) * (1 + .5 * np.exp(-max(y, 0) * 1.4))); T, _ = trunk_nodes(0, H, .9, rng, .5, (.9, -.4)); C = Cards(); limbs = []
    for i in range((13, 8)[v]):
        yy = rng.uniform(.38, .97) * H; a = rng.uniform(0, 6.28); l = rng.uniform(.5, 3.6) * (1.15 - .5 * yy / H); k = 7; s = np.linspace(0, 1, k); d = nrm(V(np.cos(a), rng.uniform(.1, .8), np.sin(a))); c = np.array([np.interp(yy, T[:, 1], T[:, 0]), yy, np.interp(yy, T[:, 1], T[:, 2])]); P = c + d * (s * l)[:, None] + np.stack([noise1(s * 4, i + q * 9) for q in range(3)], -1) * (.14 * l * s)[:, None]; r = np.linspace(.13, .055, k) * (.5 + .2 * l); limbs.append(Limb(P, r, np.linspace(0, .25, k), rng.random(), dead=1, tile=1., cap=True, imp=.3))
        if l > 1.6: e = nrm(P[-1] - P[-3]); b = np.stack([P[4], P[5], P[-1]]); C.add(b, e + rng.normal(0, .5, (3, 3)), rng.normal(0, 1, (3, 3)), rng.uniform(1.1, 2., 3), 'twig', rng.random(), .25, .6, droop=.05, keep=1)
    def ex(l, W, F, ao):
        base_trunk(W, l, T, rf, 45 + v, 6, .3, top=2.6, tile=1., moss=.45); n = (13, 8, 5)[l]; q = Mesh(); tube(q, T[2:] if l < 2 else T[[2, 5, -1]], [rf(y) for y in (T[2:, 1] if l < 2 else T[[2, 5, -1], 1])], n, tile=1., rfun=lambda th, i: 1 + .07 * np.sin(th * 3 + i * .25) + .04 * np.sin(th * 7 - i * .4), phase=0, flex=(0, .05), dead=1.)
        # shattered top: pull ring vertices up into splinters
        P = q.p[0]; top = P[:, 1] > T[-1, 1] - .5; a = np.arctan2(P[:, 2] - T[-1, 2], P[:, 0] - T[-1, 0]); P[top, 1] += (.9 * np.abs(np.sin(a * 2.5 + v)) ** 2.2 + .5 * np.abs(np.sin(a * 5.5 + 1)) ** 3)[top] * 1.3; P[top, 0] = lerp(P[top, 0], T[-1, 0], .25 * np.abs(np.sin(a[top] * 2.5 + v))); W.merge(q); r = Mesh(); tube(r, np.array([T[-1] - [0, .05, 0], T[-1] - [0, 1.6, 0]]), [rf(H) * .93, .05], n, tile=1., dead=1., ao=np.array([.45, .1])); r.f = [f[:, ::-1] for f in r.f]; r.n = [-n_ for n_ in r.n]; W.merge(r) if l == 0 else None; limbs_mesh(W, surface_roots(Rg(27 + v), 6, .7, 2., .11, branch=False), l, (260, 0, 0)[l], .02)
    return assemble(limbs, C, 'trees', (2600, 800, 200), (.02, .08, .3), (12, 6), (1, 1, 1), ({}, {}), (V(0, H * .5, 0), V(4, H, 4)), extra=ex, puffn=0, rng=rng, ao=lambda P: np.ones(len(P)) * .92)
def understory(v):
    rng = Rg(800 + v); yt = (3.6, 4.4)[v]; rf = lambda y: float(np.interp(y, [0, 1, yt + 1], [.085, .07, .035]) * (1 + .5 * np.exp(-max(y, 0) * 5))); L = ring_lobes(rng, [(1, .2, 5.2, 1.0, .8), (4, 1.1, 4.4, 1.05, .7), (5, 1.7, 3.2, 1.0, .6)] if v == 0 else [(1, .2, 6.3, .9, .9), (3, .9, 5.3, .95, .8), (5, 1.35, 4.0, .95, .65), (3, 1.4, 2.8, .8, .45)], .2); t = Tree(801 + v, 'trees', 0., yt, L, 620, .22, 3, .42, rf, .045, .006, wob=.25, lean=(.3, .1), trop=(0, .2, 0), gnarl=.12, tile=.8, H=6.2, inertia=.5); t.foliate(570, ['under_a'], .88, .03, tip=1.1, droop=.32, up=.0, nup=.8, nrnd=.45)
    return assemble(t.limbs, t.cards, 'trees', (1650, 420, 60), (.012, .05, .2), (380, 92), (2, 1, 1), ({'under_a': 'under_b'},) * 2, (t.cc, t.cr), volw=(.35, .6, .35, .5), puffn=16, rng=rng, grow=(1.08, 1.2), gao=.5, aoK=dict(k=.45))
# ------------------------------------------------------------------ fronds
def strip(m, atlas, cell, base, az, e0, bend, L, seg, ncol=2, fold=.22, f0=.15, f1=1., ph=0., ao=1., ws=1., roll=0., bpow=1.25, side=0., nup=.35, aof=None):
    """arching frond strip. e0 launch elevation, bend = total downward turn (rad), fold = V angle (edges fall)"""
    x, y, w, h, x0, x1, y0, y1 = cell_box(atlas, cell); tr = trim(atlas, cell, seg); t = tr[:, 0]; tt = np.linspace(0, 1, 33); an = e0 - bend * tt ** bpow; azz = az + side * tt ** 2; dv = np.stack([np.cos(an) * np.cos(azz), np.sin(an), np.cos(an) * np.sin(azz)], -1); Q = np.vstack([[0, 0, 0], np.cumsum((dv[1:] + dv[:-1]) * .5, 0) / 32]) * L; P0 = np.asarray(base) + np.stack([np.interp(t, tt, Q[:, k]) for k in range(3)], -1); D = nrm(np.stack([np.interp(t, tt, dv[:, k]) for k in range(3)], -1)); a2 = az + side * t ** 2; S = np.stack([-np.sin(a2), 0 * a2, np.cos(a2)], -1); N = np.cross(S, D); N[N[:, 1] < 0] *= 1; S = S * np.cos(roll) + N * np.sin(roll); N = np.cross(S, D); W = L * w / h * ws; cols = [tr[:, 1], np.zeros(len(t)), tr[:, 2]] if ncol == 2 else [tr[:, 1], tr[:, 2]]; X = np.stack(cols, 1); P = P0[:, None] + S[:, None] * (X * W * np.cos(fold))[..., None] - N[:, None] * (np.abs(X) * W * np.sin(fold))[..., None]; nn = nrm(N[:, None] + S[:, None] * (np.sign(X) * np.sin(fold) * .8)[..., None] + UP * nup); nc = X.shape[1]; U = np.stack([(x + (X + .5) * (w - 3) + 1.5) / 2048, (y + (1 - np.repeat(t[:, None], nc, 1)) * (h - 3) + 1.5) / 2048], -1); i = np.arange(len(t) - 1)[:, None] * nc + np.arange(nc - 1)[None]; F = np.stack([np.stack([i, i + 1, i + nc], -1), np.stack([i + 1, i + nc + 1, i + nc], -1)], 2).reshape(-1, 3); a = np.interp(t, [0, .35, 1], [.45, .85, 1]) * ao; C = np.stack([np.repeat(f0 + (f1 - f0) * t ** 1.3, nc), np.full(P.shape[0] * nc, ph % 1), np.repeat(a, nc), np.ones(P.shape[0] * nc)], -1); m.add(P.reshape(-1, 3), nn.reshape(-1, 3), U.reshape(-1, 2), C, F)
def rosette(atlas, cell, specs, trunk, segs, stems=None, extra=None, lodpick=(1, .62, .4), wsc=(1, 1.25, 1.6), cells=None, wood=(900, 300, 60), tol=(.01, .04, .1)):
    """specs: list of kwargs for strip"""
    out = []
    for l in range(3):
        W, F = Mesh(), Mesh(); n = len(specs); k = max(1, int(round(n * lodpick[l]))); idx = np.unique(np.linspace(0, n - 1, k).round().astype(int))
        for i in idx: s = dict(specs[i]); c = s.pop('cell', cell); c = (cells[l].get(c, c) if cells else c); s['ws'] = s.get('ws', 1) * wsc[l]; strip(F, atlas, c, seg=segs[l], ncol=2 if l == 0 else 1, **s)
        if trunk: limbs_mesh(W, trunk, l, wood[l], tol[l])
        if extra: extra(l, W, F)
        for q in range(len(W.p)): W.c[q][:, 2] *= ground_ao(W.p[q], .6)
        out.append({'bark': W if W.p else None, 'leaf': F if F.p else None})
    return out
def treefern(v):
    rng = Rg(900 + v); H = (6.2, 4.3)[v]; y = np.linspace(-.6, H, 12); P = np.stack([.25 * noise1(y * .5, 3 + v) * np.clip(y, 0, 9) / H + .35 * (np.clip(y, 0, 99) / H) ** 2, y, .25 * noise1(y * .5, 8 + v) * np.clip(y, 0, 9) / H], -1); r = np.interp(y, [-.6, 0, .8, 2.2, H - .5, H], [.36, .30, .19, .125, .105, .15]); top = P[-1]; tr = [Limb(P, r, .1 * (np.clip(y, 0, 99) / H) ** 2, 0, moss=.45, tile=.55, imp=9)]; S = []; n = 30
    for i in range(n): q = i / n; S.append(dict(base=top + rng.normal(0, .05, 3) - UP * .15 * (1 - q), az=i * 2.39996 + rng.normal(0, .12), e0=lerp(.42, 1.22, q ** .9) + rng.normal(0, .07), bend=lerp(1.45, 1.5, q) * rng.uniform(.82, 1.2), bpow=1.05, L=lerp(3.7, 2.9, q) * rng.uniform(.88, 1.1), ws=1.32, fold=.20, ph=rng.random(), f0=.12, f1=.95, ao=lerp(.62, 1, q), side=rng.normal(0, .12), roll=rng.normal(0, .1)))
    for i in range(12): S.append(dict(cell='treefern_dead', ws=1.5, base=top - UP * rng.uniform(.1, .6), az=rng.uniform(0, 6.28), e0=rng.uniform(-.9, -.1), bend=rng.uniform(.5, 1.0), L=rng.uniform(1.4, 2.5), fold=.5, ph=rng.random(), f0=.05, f1=.6, ao=.6, bpow=.6, nup=.1))
    def ex(l, W, F):
        if l == 0: [strip(F, 'ferns', 'fiddle', top + V(np.cos(a) * .08, 0, np.sin(a) * .08), a, 1.45, .1, .95, 2, 1, 0., f0=.1, f1=.4, ph=.2) for a in (0, 2.2, 4.4)]
    return rosette('ferns', 'treefern', S, tr, (8, 4, 2), extra=ex, cells=({}, {'treefern': 'treefern_b'}, {'treefern': 'treefern_b'}), lodpick=(1, .8, .55), wsc=(1, 1.1, 1.35))
def cycad(v):
    rng = Rg(1000 + v); H = (1.35, .55)[v]; y = np.linspace(-.25, H, 6); P = np.stack([.1 * (y / H).clip(0) ** 2, y, .05 * y], -1); tr = [Limb(P, np.interp(y, [-.25, 0, H * .8, H], [.25, .24, .22, .16]), 0., 0, moss=.35, tile=.9, imp=9, cap=True)]; S = []; n = 34
    for i in range(n): q = i / n; S.append(dict(base=P[-1] - UP * .08 * (1 - q) + V(np.cos(i * 2.4), 0, np.sin(i * 2.4)) * .08, az=i * 2.39996 + rng.normal(0, .1), e0=lerp(.15, 1.38, q ** .85) + rng.normal(0, .05), bend=lerp(.75, .5, q) * rng.uniform(.7, 1.3), L=lerp(1.75, 1.45, q) * rng.uniform(.9, 1.08), fold=.42, ph=rng.random(), f0=.05, f1=.6, ao=lerp(.6, 1, q), side=rng.normal(0, .07), roll=rng.normal(0, .12)))
    return rosette('ferns', 'cycad', S, tr, (5, 3, 1), wood=(170, 60, 24), lodpick=(1, .85, .6), wsc=(1, 1.1, 1.4))
def palm(v):
    rng = Rg(1100 + v); H = (8.4, 5.6)[v]; y = np.linspace(-.5, H, 13); s = np.clip(y, 0, 99) / H; P = np.stack([.75 * s ** 2 + .1 * noise1(y * .5, v), y, .1 * noise1(y * .4, v + 5) - .3 * s], -1); tr = [Limb(P, np.interp(y, [-.5, 0, .5, H - .6, H], [.27, .25, .17, .14, .17]), .15 * s ** 2, 0, moss=.3, tile=.9, imp=9)]; top = P[-1]; S = []; n = 20
    for i in range(n): q = i / n; S.append(dict(base=top + rng.normal(0, .03, 3), az=i * 2.39996 + rng.normal(0, .14), e0=lerp(.1, 1.38, q ** .8), bend=lerp(1.45, .95, q) * rng.uniform(.8, 1.2), L=lerp(3.7, 3.2, q) * rng.uniform(.88, 1.1), fold=.5, ph=rng.random(), f0=.1, f1=1., ao=lerp(.6, 1, q), side=rng.normal(0, .15), roll=rng.normal(0, .22), ws=1.05))
    for i in range(4): S.append(dict(cell='treefern_dead', base=top - UP * .2, az=rng.uniform(0, 6.28), e0=-.5, bend=.95, L=rng.uniform(1.8, 2.6), fold=.6, ph=.3, f0=.05, f1=.6, ao=.6, bpow=.5))
    return rosette('ferns', 'palm', S, tr, (9, 4, 2), wood=(420, 130, 40), lodpick=(1, .9, .6), wsc=(1, 1.05, 1.3))
def swordfern(v):
    rng = Rg(1200 + v); S = []; n = (27, 19)[v]; k = (1., .78)[v]
    for i in range(n): q = i / n; S.append(dict(base=V(np.cos(i * 2.4), 0, np.sin(i * 2.4)) * .035 - UP * .02, az=i * 2.39996 + rng.normal(0, .2), e0=lerp(.45, 1.35, q ** .8) + rng.normal(0, .08), bend=lerp(1.15, 1.35, q) * rng.uniform(.7, 1.25), L=lerp(.95, 1.1, q) * k * rng.uniform(.8, 1.12), fold=.18, ph=rng.random(), f0=.0, f1=1., ao=lerp(.55, 1, q), side=rng.normal(0, .25), roll=rng.normal(0, .2), ws=1.45))
    return rosette('ferns', 'swordfern', S, None, (6, 3, 1), lodpick=(1, .85, .6), wsc=(1, 1.15, 1.7))
def bracken(v):
    rng = Rg(1300 + v); S = []; tr = []; n = (8, 6)[v]
    for i in range(n): a = i * 2.4 + rng.normal(0, .3); h = rng.uniform(.4, .85); b = V(np.cos(a), 0, np.sin(a)) * rng.uniform(.05, .22); e = b + V(np.cos(a) * h * .28, h, np.sin(a) * h * .28); tr.append(Limb(bezier(b - UP * .03, b + UP * h * .6, e, 5), np.linspace(.008, .005, 5), np.linspace(0, .4, 5), .1 * i, tile=.3, imp=.01)); S.append(dict(base=e, az=a, e0=rng.uniform(.3, .75), bend=rng.uniform(.6, 1.1), L=rng.uniform(.75, 1.15), fold=.12, ph=.1 * i, f0=.4, f1=1., ao=rng.uniform(.8, 1), roll=rng.normal(0, .2)))
    return rosette('ferns', 'bracken', S, tr, (4, 2, 1), wood=(200, 40, 0), lodpick=(1, 1, .7), wsc=(1, 1.05, 1.25))
# ------------------------------------------------------------------ broad sheets
def sheet(m, atlas, cell, org, d, n, size, res, bendy=.6, cup=.1, wav=.04, f0=.5, f1=.95, ph=0., ao=1., seed=0, anchor=0.):
    """whole-leaf grid. org = petiole joint, d = towards the leaf tip, n = upper side. droops over its length"""
    x, y, w, h, x0, x1, y0, y1 = cell_box(atlas, cell); A = atlas_alpha(atlas)[y:y + h, x:x + w]; sc = size / (y1 - y0); d = nrm(np.asarray(d, float)); n = np.asarray(n, float); n = nrm(n - d * np.dot(n, d)); S = np.cross(d, n); u = np.linspace(0, 1, res + 1); Uu, Vv = np.meshgrid(u, u); X, Y = (x0 + (x1 - x0) * Uu) * sc, (y1 - (y1 - y0) * Vv) * sc; R_ = np.hypot(X, Y) / size; th = np.arctan2(X, Y); a = bendy * np.clip(Y / size, -.6, 1.1); Yb = np.where(np.abs(a) > 1e-4, np.sin(a) / np.where(np.abs(a) > 1e-4, a, 1), 1) * Y; Zb = -np.abs(1 - np.cos(a)) * np.abs(Y) * .8 + cup * R_ ** 2 * size + wav * size * np.sin(th * 4 + seed) * R_ ** 1.5 - .12 * bendy * R_ ** 2 * size * np.abs(np.sin(th)); P = np.asarray(org) + S * X[..., None] + d * Yb[..., None] + n * Zb[..., None]; N = nrm(np.cross(np.gradient(P, axis=1), -np.gradient(P, axis=0))); q = res; ky, kx = h // q, w // q; F = []
    for j in range(q):
        for i in range(q):
            if A[j * ky:(j + 1) * ky, i * kx:(i + 1) * kx].max() < .1: continue
            k = j * (q + 1) + i; F += [[k, k + q + 1, k + 1], [k + 1, k + q + 1, k + q + 2]]
    if np.mean(N @ n) < 0: N = -N
    N = nrm(N + .25 * UP); C = np.stack([np.clip(f0 + (f1 - f0) * R_, 0, 1).ravel(), np.full(R_.size, ph % 1), np.full(R_.size, ao), np.ones(R_.size)], -1); U = np.stack([(x + Uu * (w - 3) + 1.5) / 2048, (y + Vv * (h - 3) + 1.5) / 2048], -1); m.add(P.reshape(-1, 3), N.reshape(-1, 3), U.reshape(-1, 2), C, np.array(F))
def bigleaf(v, cell='gunnera'):
    g = cell == 'gunnera'; rng = Rg(1400 + v + (0 if g else 50)); n = (11, 8)[v] if g else (10, 7)[v]; L = []; tr = []
    for i in range(n): q = i / n; a = i * 2.39996 + rng.normal(0, .2); H = (lerp(.7, 1.75, q) if g else lerp(.5, 1.45, q)) * rng.uniform(.88, 1.1); R_ = (lerp(1.05, .35, q) if g else lerp(.62, .22, q)) * rng.uniform(.85, 1.15); b = V(np.cos(a), 0, np.sin(a)) * .06; e = V(np.cos(a) * R_, H, np.sin(a) * R_); tr.append(Limb(bezier(b - UP * .08, b + UP * H * .65 + V(np.cos(a), 0, np.sin(a)) * R_ * .15, e, 7), np.linspace(.032, .016, 7) if g else np.linspace(.022, .009, 7), np.linspace(0, .5, 7), .13 * i, tile=.3, imp=.1 + q)); L.append((e, a, lerp(.95, .45, q), (rng.uniform(1.15, 1.75) if g else rng.uniform(.75, 1.15)) * lerp(1, .8, q), .13 * i, lerp(.7, 1, q)))
    out = []
    for l in range(3):
        W, F = Mesh(), Mesh(); limbs_mesh(W, tr, l, (460, 130, 0)[l], (.008, .03, 1)[l])
        for i, (e, a, tl, sz, ph, ao) in enumerate(L):
            if l == 2 and i % 3 == 2: continue
            o = V(np.cos(a), 0, np.sin(a)); d = o * np.cos(tl) - UP * np.sin(tl) * (.55 if g else 1.); nn = UP * np.cos(tl) + o * np.sin(tl); sheet(F, 'ferns', cell, e, d, nn, sz * (1.15 if l == 2 else 1), (6, 3, 1)[l], .75 if g else .9, .16 if g else .03, .05, .5, .95, ph, ao, i)
        for q in range(len(W.p)): W.c[q][:, 2] *= ground_ao(W.p[q], .8, .35)
        out.append({'bark': W if W.p else None, 'leaf': F})
    return out
def fanpalm(v):
    rng = Rg(1500 + v); H = (2.1, 1.)[v]; y = np.linspace(-.3, H, 6); tr = [Limb(np.stack([.06 * y, y, .03 * y], -1), np.interp(y, [-.3, 0, H], [.12, .11, .095]), 0., 0, moss=.3, tile=.9, imp=9, cap=True)]; top = V(.06 * H, H, .03 * H); L = []; n = 15
    for i in range(n): q = i / n; a = i * 2.39996 + rng.normal(0, .15); el = lerp(-.1, 1.25, q ** .8); d = V(np.cos(a) * np.cos(el), np.sin(el), np.sin(a) * np.cos(el)); l = lerp(1.0, .75, q) * rng.uniform(.85, 1.15); e = top + d * l - UP * .06; tr.append(Limb(bezier(top - UP * .1, top + d * l * .5 + UP * .05, e, 5), np.linspace(.014, .008, 5), np.linspace(.05, .45, 5), .1 * i, tile=.3, imp=.05)); L.append((e, d, a, rng.uniform(.95, 1.3), .1 * i, lerp(.65, 1, q), el))
    out = []
    for l in range(3):
        W, F = Mesh(), Mesh(); limbs_mesh(W, tr, l, (460, 110, 24)[l], (.01, .04, .2)[l])
        for i, (e, d, a, sz, ph, ao, el) in enumerate(L):
            if l == 2 and i % 3 == 2: continue
            nn = nrm(UP * np.cos(el) - V(np.cos(a), 0, np.sin(a)) * np.sin(el) + V(np.cos(a), 0, np.sin(a)) * .5); sheet(F, 'ferns', 'fan', e, d - UP * .25, nn, sz, (4, 2, 1)[l], .55, .10, .03, .45, .95, ph, ao, i)
        for q in range(len(W.p)): W.c[q][:, 2] *= ground_ao(W.p[q], .6)
        out.append({'bark': W, 'leaf': F})
    return out
# ------------------------------------------------------------------ shrubs + ground cards
def shrub(v, which=1):
    rng = Rg(1600 + v + which * 20); H, R_ = ((1.75, .85), (1.25, .75))[v] if which == 1 else ((1.6, .8), (1.15, .65))[v]; limbs = []; C = Cards(); n = 9 - v * 2; cell = f'shrub{which}_a'
    for i in range(n):
        a = i * 2.4 + rng.normal(0, .25); o = V(np.cos(a), 0, np.sin(a)); h = H * rng.uniform(.62, 1.); r = R_ * rng.uniform(.35, .95); s = np.linspace(0, 1, 8); P = np.stack([o * .05 + o * r * q ** 1.3 + UP * (h * .86 * q ** .85) + V(noise1(q * 4, i), 0, noise1(q * 4, i + 30)) * .06 for q in s]); ph = rng.random(); limbs.append(Limb(P, np.linspace(.017, .005, 8), np.linspace(0, .5, 8), ph, moss=.3, tile=.6, imp=.02)); m = 11 if which == 1 else 9; q = rng.uniform(.28, 1, m); q[0] = 1; b = np.stack([np.interp(q, s, P[:, k]) for k in range(3)], -1); d = o * rng.uniform(.0, .9, (m, 1)) + UP * rng.uniform(.25, 1., (m, 1)) + rng.normal(0, .5, (m, 3)); C.add(b, d, o * .6 + UP * .5 + rng.normal(0, .6, (m, 3)), rng.uniform(.42, .68, m) * (H / 1.6) ** .5, cell, ph, .2 + .4 * q, .6 + .4 * q, droop=.15)
    return assemble(limbs, C, 'ground', (260, 90, 0), (.01, .05, .1), (145, 30), (2, 1, 1), ({cell: cell[:-1] + 'b'},) * 2, (V(0, H * .3, 0), V(R_ * 1.2, H * .75, R_ * 1.2)), puffn=8, rng=rng, grow=(1.05, 1.35), gao=.45, aoK=dict(res=14, k=.35, floor=.25))
def clump(v, cell, n, R_, L, W=1., lean=.2, seg=(2, 1, 1), pick=(1, .55, .3), wsc=(1, 1.35, 1.9), seed=0, limbs=None, wood=(0, 0, 0), up=1., ring=False, atlas='ground', cells=None, big=None):
    """upright crossed cards: grasses, reeds, herbs"""
    rng = Rg(1700 + seed + v); C = []
    for i in range(n): a = i * 2.39996 + rng.normal(0, .4); q = np.sqrt((i + .5) / n) * R_ * rng.uniform(.7, 1.2); o = V(np.cos(a), 0, np.sin(a)); b = o * q - UP * .015; f = a + rng.uniform(-.9, .9); C.append((b, UP + o * lean * q / max(R_, .01) * rng.uniform(.4, 1.6) + rng.normal(0, .06, 3), V(np.cos(f), .15, np.sin(f)), L * rng.uniform(.7, 1.15) * (1 - .25 * q / max(R_, .01)), cell if isinstance(cell, str) else cell[rng.integers(len(cell))], rng.random()))
    out = []
    for l in range(3):
        k = max(2, int(round(n * pick[l]))); K = Cards(); 
        for b, d, nn, Lc, ce, ph in C[:k]: K.add(b, d, nn, Lc * (1, 1.04, 1.1)[l], ce, ph, 0., 1., droop=.03, w=W * wsc[l])
        F = Mesh(); WM = Mesh(); limbs and limbs_mesh(WM, limbs, l, wood[l], (.01, .04, .1)[l]); emit(F, K.get(), atlas, seg[l], (V(0, -.4 * L, 0), V(R_ + .3, L, R_ + .3)), lambda P: .42 + .58 * smooth(0, L * .55, P[:, 1]), (0, .35, 1.1, .25)); out.append({'bark': WM if WM.p else None, 'leaf': F})
    return out
def flat_cards(specs, atlas, l): pass
def mat_cards(v, cell, n, R_, L, seed, tilt=.35, seg=(1, 1, 1), extra=None, pick=(1, .6, .4)):
    """low cushions: leaning cards all over a disc"""
    return clump(v, cell, n, R_, L, 1., tilt, seg, pick, (1, 1.3, 1.7), seed)
def horsetail(v):
    rng = Rg(1800 + v); n = (11, 7)[v]; C = []; limbs = []
    for i in range(n):
        a = i * 2.4 + rng.normal(0, .3); q = np.sqrt((i + .3) / n) * (.95, .7)[v]; H = rng.uniform(3.4, 5.9) * (1, .75)[v]; ln = V(np.cos(a), 0, np.sin(a)) * rng.uniform(.02, .10) * H; b = V(np.cos(a) * q, 0, np.sin(a) * q); s = np.linspace(-.05, 1, 9); P = b + UP * (s * H)[:, None] + ln * (np.clip(s, 0, 1) ** 2)[:, None]; ph = rng.random(); limbs.append(Limb(P, np.interp(s, [-.05, 0, .7, 1], [.045, .042, .030, .008]) * rng.uniform(.85, 1.2), .5 * np.clip(s, 0, 1) ** 1.6, ph, tile=.3, imp=1)); y = H * .22; f = rng.uniform(0, 3); w0 = rng.uniform(.95, 1.25)
        while y < H - 1.1: C.append((b + UP * y + ln * (y / H) ** 2, 1.0, 'horsetail', f, ph, .5 * (y / H) ** 1.6, np.interp(y / H, [.2, .45, .9], [.55, 1., .72]) * w0)); y += .92; f += .6
        C.append((b + UP * (H - 1.25) + ln * ((H - 1.25) / H) ** 2, 1.42, 'horsetail_top', f, ph, .45, 1.15 * w0))
    out = []
    for l in range(3):
        W, F = Mesh(), Mesh(); limbs_mesh(W, limbs, l, (1100, 300, 60)[l], (.02, .08, .3)[l]); K = Cards()
        for j, (b, L, c, f, ph, fl, w) in enumerate(C):
            for q in range((3, 2, 1)[l]): a = f + q * np.pi / (3, 2, 1)[l]; K.add(b, UP, V(np.cos(a), .0, np.sin(a)), L, c, ph, fl, fl + .12, vc=b, vr=.5, droop=0, w=w)
        emit(F, K.get(), 'ferns', 1, (V(0, 1.5, 0), V(1.5, 4, 1.5)), lambda P: .5 + .5 * smooth(0, 3., P[:, 1]), (.3, .3, .7, .1)); [W.c[q].__setitem__((slice(None), 2), ground_ao(W.p[q], 1.5)) for q in range(len(W.p))]; out.append({'bark': W, 'leaf': F})
    return out
def calamites(v):
    rng = Rg(1900 + v); n = (4, 3)[v]; C = Cards(); limbs = []
    for i in range(n):
        a = i * 2.4 + rng.normal(0, .4); q = .25 + .5 * rng.random(); H = rng.uniform(7.5, 11.5) * (1, .8)[v]; ln = V(np.cos(a), 0, np.sin(a)) * rng.uniform(.03, .10) * H; b = V(np.cos(a) * q, 0, np.sin(a) * q); s = np.linspace(-.04, 1, 12); P = b + UP * (s * H)[:, None] + ln * (np.clip(s, 0, 1) ** 2)[:, None]; ph = rng.random(); limbs.append(Limb(P, np.interp(s, [-.04, 0, .06, .7, 1], [.17, .15, .115, .08, .015]), .3 * np.clip(s, 0, 1) ** 1.8, ph, moss=.2, tile=.45, imp=5)); y = H * .36; g = 0
        while y < H - .3:
            t = y / H; m = 6; l = np.interp(t, [.36, .55, 1], [1.5, 1.9, .5]) * rng.uniform(.85, 1.15); c = b + UP * y + ln * t ** 2; g += .5; aa = g + np.arange(m) * 6.2832 / m + rng.normal(0, .12, m); o = np.stack([np.cos(aa), 0 * aa, np.sin(aa)], -1); el = np.interp(t, [.36, 1], [.35, 1.0]); C.add(np.repeat(c[None], m, 0), o * np.cos(el) + UP * np.sin(el), UP + rng.normal(0, .3, (m, 3)), l, 'horsetail_top', ph, .3 * t ** 1.8 + .1, .8, vc=c - UP * .3, vr=l, droop=.35, w=1.25); y += np.interp(t, [.36, 1], [.62, .36])
        
    return assemble(limbs, C, 'ferns', (900, 260, 60), (.02, .08, .3), (300, 80), (2, 1, 1), ({}, {}), (V(0, 3, 0), V(2.5, 7, 2.5)), volw=(.5, .3, .4, .3), puffn=0, rng=rng, grow=(.95, 1.1), aoK=dict(cover=.2))
# ------------------------------------------------------------------ logs, stumps, fungi, water
def bracket_shelf(F, p, out, r, ph=0., ao=.9, res=8):
    out = nrm(out * [1, 0, 1] + 1e-6); s = np.cross(UP, out); a = np.linspace(-1.5, 1.5, res + 1); rim = np.stack([p + (s * np.sin(q) * r + out * np.cos(q) * r * .8) + UP * .02 * r for q in a]); top = p + UP * r * .22; bot = p - UP * r * .20; f = lambda c, q: AT.cell_uv('ground', c)
    for c, ap, sg in (('bracket', top, 1), ('bracketunder', bot, -1)): u0, v0, u1, v1 = AT.cell_uv('ground', c); cu, cv = (u0 + u1) / 2, v0; U = np.vstack([[[cu, cv + .002]], np.stack([cu + np.sin(a) * (u1 - u0) * .47, cv + np.cos(a) * (v1 - v0) * .97], -1)]); P = np.vstack([[ap], rim]); Fc = np.array([[0, i + 1, i + 2] if sg > 0 else [0, i + 2, i + 1] for i in range(res)]); fn = np.cross(P[2] - P[1], P[0] - P[1]); N = nrm(np.vstack([[UP * sg], nrm(rim - p) * .7 + UP * sg * .7])); F.add(P, N, U, [0, ph, ao * (1 if sg > 0 else .45), 1], Fc)
def mushroom(F, p, h, r, lean, seg=8, ph=0., rings=3):
    ax = nrm(UP + lean); s = perp(ax[None])[0]; b = np.cross(ax, s); a = np.linspace(0, 2 * np.pi, seg + 1); ring = lambda c, q: c + (np.cos(a)[:, None] * s + np.sin(a)[:, None] * b) * q; top = p + ax * h; q = [r, r * .72, r * .34][:rings] if rings > 1 else [r]; hh = [0, .30 * r, .46 * r]; u0, v0, u1, v1 = AT.cell_uv('ground', 'capring'); uvd = lambda k, c: np.stack([(c[0] + c[2]) / 2 + np.cos(a) * (c[2] - c[0]) * .48 * k, (c[1] + c[3]) / 2 + np.sin(a) * (c[3] - c[1]) * .48 * k], -1); P = [ring(top + ax * hh[i], q[i]) for i in range(len(q))] + [(top + ax * r * .52)[None]]; U = [uvd(q[i] / r, (u0, v0, u1, v1)) for i in range(len(q))] + [np.array([[(u0 + u1) / 2, (v0 + v1) / 2]])]; Fc = []; k = seg + 1
    for i in range(len(q) - 1): j = np.arange(seg) + i * k; Fc += np.stack([np.stack([j, j + 1, j + k], -1), np.stack([j + 1, j + k + 1, j + k], -1)], 1).reshape(-1, 3).tolist()
    j = np.arange(seg) + (len(q) - 1) * k; Fc += [[x, x + 1, len(q) * k] for x in j]; PP = np.vstack(P); N = nrm(PP - (top - ax * r * .45)); F.add(PP, N, np.vstack(U), [0, ph, 1, 1], np.array(Fc)); g = AT.cell_uv('ground', 'gills'); PP = np.vstack([ring(top, r * .98), (top + ax * r * .12)[None]]); F.add(PP, np.repeat(-ax[None], k + 1, 0), np.vstack([uvd(1, g), [[(g[0] + g[2]) / 2, (g[1] + g[3]) / 2]]]), [0, ph, .4, 1], np.array([[x + 1, x, k] for x in range(seg)])); st = AT.cell_uv('ground', 'stipe'); n = max(4, seg - 2); a2 = np.linspace(0, 2 * np.pi, n + 1); D = np.cos(a2)[:, None] * s + np.sin(a2)[:, None] * b; PP = np.vstack([p - UP * .01 + D * r * .20, top + D * r * .14]); uu = np.linspace(st[0], st[2], n + 1); F.add(PP, np.vstack([D, D]), np.vstack([np.stack([uu, 0 * uu + st[3]], -1), np.stack([uu, 0 * uu + st[1]], -1)]), [0, ph, .75, 1], np.array([[[x, x + 1, x + n + 1], [x + 1, x + n + 2, x + n + 1]] for x in range(n)]).reshape(-1, 3))
def facing(P, F, n):
    """orient a planar cap so its triangles face n"""
    return F if np.sum(np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]]) @ n) >= 0 else F[:, ::-1]
def log(v, hollow=False):
    rng = Rg(2000 + v + 50 * hollow); L0 = (9.5, 6.5)[v] if not hollow else 6.2; R0 = ((.52, .40)[v]) if not hollow else .78; nz = rng.uniform(0, 50); C = Cards(); limbs = []
    cx = lambda t: V((t - .5) * L0, R0 * (.80 + .05 * np.sin(t * 7 + v)) * (1 - .18 * t), .18 * np.sin(t * 3.7 + v)); rr = lambda t: R0 * (1.08 - .32 * t) * (1 + .30 * np.exp(-t * 14)); up = lambda th: .5 + .5 * np.sin(th)
    for i in range(5 if not hollow else 3): t = rng.uniform(.3, .92); a = rng.uniform(.2, 2.9); o = V(rng.uniform(.2, .7), np.sin(a), np.cos(a)); l = rng.uniform(.25, 1.1); c = cx(t); limbs.append(Limb(np.array([c, c + o * (rr(t) + l * .5), c + o * (rr(t) + l) + V(.1, .05, 0)]), [.10, .075, .05], 0, dead=1, moss=.5, tile=1.2, cap=True, imp=.1))
    if not hollow:
        for i in range(9): a = i * 6.28 / 9 + rng.normal(0, .2); o = V(-.5, np.sin(a), np.cos(a)); c = cx(0); l = rng.uniform(.12, .55); limbs.append(Limb(catmull(np.array([c + V(.25, 0, 0), c + o * V(.35, 1, 1) * R0 * .85, c + o * V(.7, 1, 1) * (R0 + l * .5) + rng.normal(0, .06, 3), c + o * V(1, 1, 1) * (R0 + l) + rng.normal(0, .14, 3)]), 7), np.linspace(.24, .06, 7) * rng.uniform(.6, 1.1), 0, moss=.45, tile=1.2, cap=True, imp=.1))
    m = 46 if not hollow else 34; t = rng.random(m); a = rng.normal(np.pi / 2, .55, m); ct = np.array([cx(q) for q in t]); o = np.stack([0 * a, np.sin(a), np.cos(a)], -1); r = np.array([rr(q) for q in t]); b = ct + o * (r * .96)[:, None]; cells = rng.choice(['moss_tuft', 'mossfuzz', 'clubmoss', 'seedling'], m, p=[.52, .22, .16, .10]); f = rng.uniform(0, 6.28, m); C.add(b, o + rng.normal(0, .25, (m, 3)), np.stack([np.cos(f), .5 + 0 * f, np.sin(f)], -1), np.where(cells == 'moss_tuft', .15, np.where(cells == 'seedling', .26, .2)) * rng.uniform(.8, 1.5, m), cells, rng.random(m), 0, .5, vc=ct, vr=r * 1.4, droop=0, keep=np.where(rng.random(m) < .5, 1, 3))
    kf = 5; t = rng.random(kf); [C.add(cx(q) + V(0, rr(q) * .9, rng.normal(0, .15)), V(np.cos(g) * .6, .9, np.sin(g) * .6), V(np.cos(g), .4, np.sin(g)), rng.uniform(.35, .6), 'pickerel' if False else 'seedling', rng.random(), 0, .8, vc=cx(q), vr=.8, droop=.2, keep=1) for q in t for g in rng.uniform(0, 6.28, 2)]
    sh = [(rng.uniform(.12, .9), rng.choice([-1, 1]), rng.uniform(-.25, .45), rng.uniform(.09, .2)) for _ in range(13)]
    def ex(l, W, F, ao):
        n = ((26, 14, 8) if hollow else (20, 11, 6))[l]; k = ((9, 5, 3) if hollow else (14, 6, 3))[l]; ts = np.linspace(0, 1, k); rf = lambda th, i: 1 + .07 * noise1(th * 3 / 6.2832 * 3 + 0, nz) * np.sin(th * .5) ** 2 + .05 * np.sin(th * 3 + ts[i] * 5 + nz) + .045 * np.sin(th * 7 - ts[i] * 9) + .035 * np.sin(th * 2 + ts[i] * 21); q = Mesh(); tube(q, [cx(t) for t in ts], [rr(t) for t in ts], n, tile=1.2, rfun=rf, moss=0); P = q.p[0]; N = q.n[0]; cen = np.repeat(np.array([cx(t) for t in ts]), n + 1, 0); th = np.arctan2(P[:, 1] - cen[:, 1], P[:, 2] - cen[:, 2]); e0 = np.repeat(np.arange(k) == 0, n + 1); e1 = np.repeat(np.arange(k) == k - 1, n + 1); jag = .30 * R0 * (np.sin(th * 3 + v) + .7 * np.sin(th * 7 + 2) + .5 * np.sin(th * 13)); P[e1, 0] += jag[e1] * 1.3
        if hollow: P[e0, 0] += jag[e0]
        P[:, 1] = np.maximum(P[:, 1], -.10); q.m[0][:, 0] = np.clip(.95 * smooth(-.15, .75, N[:, 1] + .35 * noise3(P * 2.2, 4)), 0, 1); q.c[0][:, 2] = .35 + .65 * smooth(-.9, .25, N[:, 1]); W.merge(q); rings = [(k - 1, 1)] + ([(0, -1)] if hollow else [(0, -1)])
        P = q.p[0]
        if hollow:   # inner wall + rim
            ri = .74; I = cen + (P - cen) * ri; I[:, 1] = np.maximum(I[:, 1], -.02); u = q.u[0] * [1, 1]; F2 = q.f[0][:, ::-1]; NI = -N; tt = np.repeat(ts, n + 1); W.add(I, NI, u, np.stack([0 * tt, 0 * tt, .10 + .55 * np.abs(tt * 2 - 1) ** 3, 0 * tt], -1), F2, np.stack([.5 * smooth(.3, 1, NI[:, 1]), 0 * tt + 1], -1))
            for r_, sg in rings: s0 = r_ * (n + 1); a = np.arange(n); PP = np.vstack([P[s0:s0 + n + 1], I[s0:s0 + n + 1]]); FF = np.array([[[x, x + n + 1, x + 1], [x + 1, x + n + 1, x + n + 2]] for x in a]).reshape(-1, 3); FF = facing(PP, FF, V(sg, 0, 0)); uu = np.vstack([np.stack([np.linspace(0, 3, n + 1), np.zeros(n + 1)], -1), np.stack([np.linspace(0, 3, n + 1), np.full(n + 1, .15)], -1)]); W.add(PP, np.repeat(V(sg, 0, 0)[None], 2 * n + 2, 0), uu, [0, 0, .7, 0], FF, [.2, 1])
        else:
            for r_, sg in rings: s0 = r_ * (n + 1); Q = P[s0:s0 + n + 1]; c = Q[:-1].mean(0) - V(sg * .22, 0, 0); PP = np.vstack([Q, [c]]); FF = np.array([[x, n + 1, x + 1] for x in range(n)]); FF = facing(PP, FF, V(sg, 0, 0)); W.add(PP, np.repeat(V(sg, 0, 0)[None], n + 2, 0), np.vstack([(Q - c)[:, [2, 1]] / 1.2, [[0, 0]]]), [0, 0, .55, 0], FF, [.15, 1])
        for i, (t, sd, el, r) in enumerate(sh):
            if l == 2 or (l == 1 and i % 2): continue
            o = V(0, np.sin(el), sd * np.cos(el)); bracket_shelf(F, cx(t) + o * rr(t) * .97, o, r, ao=.85, res=(8, 4)[l])
    return assemble(limbs, C, 'ground', (1500, 420, 90), (.02, .08, .3), (0, 0), (1, 1, 1), ({}, {}), (V(0, 0, 0), V(L0, 2, 2)), extra=ex, puffn=0, rng=rng, ao=lambda P: np.ones(len(P)), gao=.35)
def stump(v):
    rng = Rg(2100 + v); H = (1.25, .75)[v]; rf = lambda y: float(np.interp(y, [0, .5, H], [.62, .5, .46]) * (1 + .5 * np.exp(-max(y, 0) * 4))); T = np.array([[0, -1, 0], [0, 0, 0], [0, H, 0.]]); roots = surface_roots(rng, 8, .75, 2.1, .17); C = Cards(); m = 22; a = rng.uniform(0, 6.28, m); y = rng.uniform(.1, H, m); o = np.stack([np.cos(a), 0 * a, np.sin(a)], -1); b = o * np.array([rf(q) for q in y])[:, None] * .97 + UP * y[:, None]; C.add(b, o * .6 + UP, o + UP * .3 + rng.normal(0, .3, (m, 3)), rng.uniform(.14, .26, m), rng.choice(['moss_tuft', 'mossfuzz', 'seedling'], m), rng.random(m), 0, .5, vc=b * [0, 1, 0], vr=.6, droop=0, keep=np.where(rng.random(m) < .5, 1, 3))
    def ex(l, W, F, ao):
        n = (20, 10, 6)[l]; ys = {0: [-.6, 0, .18, .45, .8, 1.], 1: [-.6, .1, .5, 1.], 2: [-.5, .3, 1.]}[l]; ys = [q * H if q > 0 else q for q in ys]; lf = lobed(7, 1., 60 + v); q = Mesh(); tube(q, np.array([[0, y, 0] for y in ys]), [rf(y) for y in ys], n, tile=1.2, rfun=lambda th, i: 1 + .3 * np.exp(-max(ys[i], 0) * 2.4) * (lf(th) - 1) + .05 * np.sin(th * 5)); P = q.p[0]; th = np.arctan2(P[:, 2], P[:, 0]); top = P[:, 1] > H - .01; j = .22 * np.abs(np.sin(th * 1.5 + v)) ** 2 + .10 * np.sin(th * 6) + .07 * np.sin(th * 11); P[top, 1] += j[top]; q.m[0][:, 0] = np.clip(.75 * (.4 + .9 * noise3(P * 2, 5)) + .3 * smooth(.5, 0, P[:, 1]), 0, 1); W.merge(q); Q = P[-(n + 1):]; c = V(.05, H * .72, 0); W.add(np.vstack([Q, [c]]), np.vstack([nrm(-Q * [1, 0, 1] + UP * .9), [UP]]), np.vstack([Q[:, [0, 2]] / 1.2, [[0, 0]]]), np.vstack([np.tile([0, 0, .85, 0], (n + 1, 1)), [[0, 0, .3, 0]]]), np.array([[x, x + 1, n + 1] if np.cross(Q[x + 1] - Q[x], c - Q[x])[1] > 0 else [x, n + 1, x + 1] for x in range(n)]), [.35, 1])
        limbs_mesh(W, roots, l, W.tris + (900, 220, 60)[l], (.015, .06, .2)[l]); 
        for i in range((7, 3, 0)[l]): a = 1 + i * .4; o = V(np.cos(a), 0, np.sin(a)); y = .25 + .1 * i; bracket_shelf(F, o * rf(y) * .98 + UP * y, o, .10 + .03 * (i % 3), res=(7, 4, 3)[l])
    return assemble([], C, 'ground', (1500, 420, 120), (.02, .06, .2), (0, 0), (1, 1, 1), ({}, {}), (V(0, 0, 0), V(1, 1.5, 1)), extra=ex, puffn=0, rng=rng, ao=lambda P: np.ones(len(P)), gao=.4)
def debris(v):
    rng = Rg(2200 + v); limbs = []; C = Cards()
    for i in range(9): a = rng.uniform(0, 6.28); l = rng.uniform(.7, 2.6); b = V(rng.normal(0, .5), .03, rng.normal(0, .5)); s = np.linspace(-.5, .5, 7); d = V(np.cos(a), rng.normal(0, .06), np.sin(a)); r = rng.uniform(.018, .05); P = b + d * (s * l)[:, None] + UP * r + np.stack([noise1(s * 4, i), 0 * s, noise1(s * 4, i + 20)], -1) * .09 * l; P[:, 1] = np.maximum(P[:, 1], r * .6); limbs.append(Limb(P, r * np.linspace(1, .45, 7), 0, dead=.8, moss=.5, tile=1., cap=True, imp=r))
    for i in range(5): a = rng.uniform(0, 6.28); C.add(V(rng.normal(0, .3), .04, rng.normal(0, .3)), V(np.cos(a), rng.uniform(.05, .35), np.sin(a)), UP + rng.normal(0, .3, 3), rng.uniform(1., 1.8), 'deadtuft' if False else 'litter', 0, 0, .1, vc=V(0, -1, 0), vr=1, droop=.1, keep=1) if i < 0 else None
    for i in range(7): a = rng.uniform(0, 6.28); d = V(np.cos(a), 0, np.sin(a)); L = rng.uniform(.7, 1.15); C.add(V(rng.normal(0, .55), .018 + .006 * i, rng.normal(0, .55)) - d * L * .5, d + UP * rng.uniform(-.01, .03), UP, L, 'litter', 0, 0, 0, vc=V(0, -3, 0), vr=2, droop=0, keep=2 if i < 3 else 1)
    return assemble(limbs, C, 'ground', (170, 48, 12), (.03, .10, .3), (0, 0), (1, 1, 1), ({}, {}), (V(0, -2, 0), V(3, 3, 3)), volw=(0, 0, 1, 0), puffn=0, rng=rng, ao=lambda P: np.ones(len(P)) * .9, gao=.12)
def mushrooms(v):
    out = []
    for l in range(3):
        rng = Rg(2300 + v); F = Mesh()
        for i in range((9, 6)[v]): a = i * 2.4; q = .035 * np.sqrt(i) * (1.3, 1.8)[v] * 1.6; r = rng.uniform(.022, .05) * (1, 1.7)[v]; h = rng.uniform(.05, .13) * (1, 1.2)[v]; p = V(np.cos(a) * q, 0, np.sin(a) * q); ln = V(np.cos(a), 0, np.sin(a)) * rng.uniform(0, .35); (l == 0 or (l == 1 and i % 2 == 0) or i % 3 == 0) and mushroom(F, p, h, r, ln, (6, 4, 3)[l], 0, (1, 1, 1)[l]) if not (l == 0 and False) else None
        out.append({'bark': None, 'leaf': F})
    return out
def brackets(v):
    out = []
    for l in range(3):
        rng = Rg(2350 + v); F = Mesh()
        for i in range((7, 5)[v]): bracket_shelf(F, V(rng.normal(0, .10), .05 + i * .085, rng.uniform(-.02, .02)), V(rng.normal(0, .25), 0, 1), rng.uniform(.07, .17), res=(7, 4, 2)[l])
        out.append({'bark': None, 'leaf': F})
    return out
def lily(v):
    out = []
    for l in range(3):
        rng = Rg(2400 + v); F = Mesh()
        for i in range((13, 8)[v]): a = i * 2.4; q = .42 * np.sqrt(i) * rng.uniform(.9, 1.1); s = rng.uniform(.32, .62); t = rng.uniform(0, 6.28); sheet(F, 'ground', 'lily', V(np.cos(a) * q, .012 + .004 * (i % 4), np.sin(a) * q), V(np.cos(t), 0, np.sin(t)) + UP * rng.normal(0, .02), UP, s * 2, (4, 2, 1)[l], 0., .03, .008, .1, .2, .1 * i, 1., i) if l < 2 or i % 2 == 0 else None
        if l < 2: K = Cards(); [K.add(V(x, .0, z), UP, V(np.cos(f), 0, np.sin(f)), .30, 'lilyflower', .3, .1, .2, vc=V(x, -.3, z), vr=.3, droop=0) for x, z in ((.35, .28), (-.55, .1), (.1, -.7))[:3 - v] for f in ((0, 1.57) if l == 0 else (0,))]; emit(F, K.get(), 'ground', 1, (V(0, -1, 0), V(2, 2, 2)), 1., (0, 0, 1, .2))
        out.append({'bark': None, 'leaf': F})
    return out
def liana(v):
    rng = Rg(2500 + v); H = (17., 13.)[v]; limbs = []; C = Cards()
    for i in range((6, 4)[v]):
        n = 18; s = np.linspace(0, 1, n); a = rng.uniform(0, 6.28); b = V(np.cos(a), 0, np.sin(a)) * rng.uniform(.1, .7); w1, w2 = rng.uniform(0, 99, 2); amp = rng.uniform(.25, .9); loop = i % 3 == 2; P = b + np.stack([amp * noise1(s * 4.5, w1), H * s * rng.uniform(.8, 1) - .15, amp * noise1(s * 4.5, w2)], -1)
        if loop: P = np.array([b[0], H * .95, b[2]]) + np.stack([1.6 * np.sin(np.pi * s) * np.cos(a) + s * .8, -H * .62 * np.sin(np.pi * s) ** .8, 1.6 * np.sin(np.pi * s) * np.sin(a) + s * .5], -1)
        r = rng.uniform(.028, .075) * np.linspace(1.15, .8, n); ph = rng.random(); limbs.append(Limb(P, r, .75 * np.sin(np.pi * np.clip(s, 0, 1)) ** 1.2, ph, moss=.45, tile=.55, imp=r.mean(), twist=rng.uniform(2, 7)))
        if i < 2: q = P + np.stack([np.cos(s * 26), 0 * s, np.sin(s * 26)], -1) * (r * 1.5)[:, None]; limbs.append(Limb(catmull(q, 30), r.mean() * .55, .7 * np.sin(np.pi * np.linspace(0, 1, 30)), ph, moss=.3, tile=.4, imp=.01))
        m = 9; q = rng.uniform(.12, 1., m); b2 = np.stack([np.interp(q, s, P[:, k]) for k in range(3)], -1); f = rng.uniform(0, 6.28, m); C.add(b2, np.stack([np.cos(f) * .35, -np.ones(m), np.sin(f) * .35], -1), np.stack([np.cos(f), .3 + 0 * f, np.sin(f)], -1), rng.uniform(.8, 1.7, m), rng.choice(['vine', 'moss'], m, p=[.72, .28]), ph, .5, 1., vc=b2 - UP * .2, vr=.6, droop=0)
    return assemble(limbs, C, 'trees', (1500, 420, 80), (.03, .12, .5), (34, 14), (2, 1, 1), ({}, {}), (V(0, H * .4, 0), V(2, H * .6, 2)), volw=(.5, .2, .4, .2), puffn=0, rng=rng, ao=lambda P: np.ones(len(P)) * .85, gao=.5, grow=(1.1, 1.25))
E = lambda **k: k
W5 = E(forest=[.5, 1], moisture=[.4, 1])
# id: (class, builder, variants, bark set, atlas, manifest fields)
SP = {
 'kapok': ('giant', kapok, 2, 'kapok', 'trees', E(name='Pillar kapok', height=[40, 52], habitat=E(forest=[.55, 1], moisture=[.45, 1], height=[2, 460], slope=[0, .6]), density=1., spacing=17, harvest='fiber', trunkR=1.45)),
 'broadleaf': ('tree', broadleaf, 2, 'ridged', 'trees', E(name='Canopy laurel', height=[18, 27], habitat=E(forest=[.32, 1], moisture=[.28, 1], height=[2, 600], slope=[0, .9]), density=1.25, spacing=6.5, harvest='branch', trunkR=.42)),
 'araucaria': ('tree', araucaria, 2, 'araucaria', 'trees', E(name='Scaled araucaria', height=[26, 42], habitat=E(forest=[.12, .85], moisture=[.12, .72], height=[40, 900], slope=[0, 1.1]), density=.85, spacing=8, harvest='branch', trunkR=.55)),
 'treefern': ('understory', treefern, 2, 'treefern', 'ferns', E(name='Tree fern', height=[4.5, 9.5], habitat=E(forest=[.42, 1], moisture=[.45, 1], height=[2, 640], slope=[0, 1]), density=1.3, spacing=3.4, harvest='fiber', trunkR=.17)),
 'understory': ('understory', understory, 2, 'fig', 'trees', E(name='Drip-leaf tree', height=[4.2, 7.5], habitat=E(forest=[.3, 1], moisture=[.25, 1], height=[2, 700], slope=[0, 1]), density=1.2, spacing=2.6, harvest='branch', trunkR=.08)),
 'swordfern': ('fern', swordfern, 2, 'treefern', 'ferns', E(name='Sword fern', height=[.7, 1.15], habitat=E(forest=[.25, 1], moisture=[.3, 1], height=[1, 800], slope=[0, 1.2]), density=1.3, spacing=.9, harvest=None, trunkR=0)),
 'gunnera': ('shrub', bigleaf, 2, 'greenstem', 'ferns', E(name='Giant gunnera', height=[1.5, 2.6], habitat=E(forest=[.3, 1], moisture=[.55, 1], height=[1, 560], slope=[0, 1]), density=.55, spacing=2.4, harvest='fiber', trunkR=0)),
 'berrybush': ('shrub', lambda v: shrub(v, 2), 2, 'ridged', 'ground', E(name='Bloodbead bush', height=[1.1, 1.8], habitat=E(forest=[.12, .95], moisture=[.2, 1], height=[2, 700], slope=[0, 1]), density=.6, spacing=1.6, harvest='berry', trunkR=0)),
 'grass': ('ground', lambda v: clump(v, ['grass_a', 'grass_b'], (13, 9)[v], .16, .62, 1., .55, (2, 1, 1), seed=1), 2, None, 'ground', E(name='Tuft grass', height=[.4, .75], habitat=E(forest=[0, .6], moisture=[.12, .9], height=[1, 900], slope=[0, 1.1]), density=1., spacing=.5, harvest='fiber', trunkR=0)),
 'savanna': ('ground', lambda v: clump(v, 'savanna', (10, 7)[v], .16, 1.65, 1., .35, (2, 1, 1), seed=2), 2, None, 'ground', E(name='Plume grass', height=[1.2, 2.], habitat=E(forest=[0, .35], grass=[.35, 1], moisture=[0, .6], height=[2, 700], slope=[0, .8]), density=1.2, spacing=.9, harvest='fiber', trunkR=0)),
 'reed': ('aquatic', lambda v: clump(v, 'reed', (13, 8)[v], .34, 2.2, 1., .22, (2, 1, 1), seed=3), 2, None, 'ground', E(name='Giant reed', height=[1.6, 2.7], habitat=E(height=[-2, 700]), density=1.2, spacing=1.1, harvest='fiber', trunkR=0)),
 'horsetail': ('understory', horsetail, 2, 'greenstem', 'ferns', E(name='Giant horsetail', height=[3.6, 6.2], habitat=E(forest=[0, 1], moisture=[.6, 1], swamp=[.2, 1], height=[0, 420], slope=[0, .5]), density=1.6, spacing=2.4, harvest='fiber', trunkR=.05)),
 'log': ('log', log, 2, 'rotten', 'ground', E(name='Mossy log', height=[.9, 1.3], habitat=E(forest=[.2, 1], height=[1, 900], slope=[0, .8]), density=1., spacing=12, harvest='log', trunkR=.5, length=[6.5, 9.5])),
 'liana': ('liana', liana, 2, 'ridged', 'trees', E(name='Rope liana', height=[11, 18], habitat=E(forest=[.55, 1], moisture=[.4, 1], height=[2, 460], slope=[0, 1]), density=1., spacing=7, harvest='fiber', trunkR=.07)),
 'flatcrown': ('tree', flatcrown, 2, 'ridged', 'trees', E(name='Umbrella tree', height=[8, 13], habitat=E(forest=[0, .34], moisture=[.05, .6], height=[3, 420], slope=[0, .7]), density=1.3, spacing=16, harvest='branch', trunkR=.36)),
 'snag': ('tree', snag, 2, 'deadwood', 'trees', E(name='Bleached snag', height=[8, 16], habitat=E(forest=[0, 1], height=[2, 950], slope=[0, 1.1]), density=.22, spacing=14, harvest='branch', trunkR=.5)),
 'fig': ('giant', fig, 2, 'fig', 'trees', E(name='Strangler fig', height=[24, 33], habitat=E(forest=[.6, 1], moisture=[.5, 1], height=[2, 320], slope=[0, .5]), density=.55, spacing=19, harvest='medicinal', trunkR=2.)),
 'redwood': ('tree', redwood, 2, 'redwood', 'trees', E(name='Dawn redwood', height=[30, 44], habitat=E(forest=[.3, 1], moisture=[.35, 1], height=[120, 980], slope=[0, 1.1]), density=1.1, spacing=7, harvest='branch', trunkR=.8)),
 'ginkgo': ('tree', ginkgo, 2, 'ridged', 'trees', E(name='Fan-leaf ginkgo', height=[14, 22], habitat=E(forest=[.12, .75], moisture=[.2, .75], height=[20, 720], slope=[0, .9]), density=.65, spacing=6, harvest='medicinal', trunkR=.36)),
 'cycad': ('shrub', cycad, 2, 'palm', 'ferns', E(name='Cycad', height=[1.6, 2.8], habitat=E(forest=[.02, .75], moisture=[.08, .7], height=[2, 520], slope=[0, 1]), density=.7, spacing=2.4, harvest='medicinal', trunkR=.24)),
 'palm': ('understory', palm, 2, 'palm', 'ferns', E(name='Feather palm', height=[6, 11], habitat=E(forest=[.1, .9], moisture=[.3, 1], height=[1, 260], slope=[0, .7]), density=.8, spacing=3.5, harvest='fiber', trunkR=.16)),
 'fanpalm': ('shrub', fanpalm, 2, 'palm', 'ferns', E(name='Fan palm', height=[1.9, 3.4], habitat=E(forest=[.25, 1], moisture=[.35, 1], height=[1, 340], slope=[0, .9]), density=.55, spacing=2.2, harvest='fiber', trunkR=.1)),
 'shrub': ('shrub', lambda v: shrub(v, 1), 2, 'ridged', 'ground', E(name='Boxleaf shrub', height=[1.2, 2.], habitat=E(forest=[.05, 1], moisture=[.1, .9], height=[2, 880], slope=[0, 1.2]), density=1., spacing=1.5, harvest='branch', trunkR=0)),
 'elephantear': ('shrub', lambda v: bigleaf(v, 'elephant'), 2, 'greenstem', 'ferns', E(name='Elephant ear', height=[1.2, 1.9], habitat=E(forest=[.45, 1], moisture=[.55, 1], height=[1, 380], slope=[0, .8]), density=.7, spacing=1.6, harvest='medicinal', trunkR=0)),
 'bracken': ('fern', bracken, 2, 'greenstem', 'ferns', E(name='Bracken', height=[.8, 1.5], habitat=E(forest=[.08, .8], moisture=[.15, .85], height=[2, 900], slope=[0, 1.2]), density=.9, spacing=1., harvest=None, trunkR=0)),
 'clubmoss': ('ground', lambda v: mat_cards(v, 'clubmoss', (15, 9)[v], .34, .2, 11), 1, None, 'ground', E(name='Clubmoss', height=[.12, .24], habitat=E(forest=[.35, 1], moisture=[.4, 1], height=[1, 900], slope=[0, 1.2]), density=1., spacing=.6, harvest='medicinal', trunkR=0)),
 'seedling': ('ground', lambda v: mat_cards(v, 'seedling', 14, .32, .28, 12), 1, None, 'ground', E(name='Forest seedlings', height=[.18, .4], habitat=E(forest=[.3, 1], moisture=[.2, 1], height=[1, 760], slope=[0, 1.1]), density=.9, spacing=.7, harvest=None, trunkR=0)),
 'flower': ('ground', lambda v: clump(v, ('flower_a', 'flower_b')[v], (9, 9)[v], .20, .58, 1., .4, (1, 1, 1), seed=13), 2, None, 'ground', E(name='Pale starflower', height=[.4, .7], habitat=E(forest=[.05, .7], moisture=[.25, .95], height=[2, 820], slope=[0, 1]), density=.45, spacing=.8, harvest='medicinal', trunkR=0)),
 'stump': ('log', stump, 1, 'rotten', 'ground', E(name='Rotten stump', height=[.8, 1.5], habitat=E(forest=[.25, 1], height=[1, 900], slope=[0, .8]), density=.45, spacing=14, harvest='log', trunkR=.6)),
 'hollowlog': ('log', lambda v: log(0, True), 1, 'rotten', 'ground', E(name='Hollow log', height=[1.3, 1.6], habitat=E(forest=[.35, 1], moisture=[.3, 1], height=[1, 700], slope=[0, .5]), density=.35, spacing=20, harvest='log', trunkR=.78, length=[6, 6.5])),
 'debris': ('ground', debris, 2, 'deadwood', 'ground', E(name='Branch litter', height=[.1, .25], habitat=E(forest=[.3, 1], height=[1, 900], slope=[0, .9]), density=.7, spacing=2.5, harvest='branch', trunkR=0)),
 'mushrooms': ('ground', mushrooms, 2, None, 'ground', E(name='Tawny caps', height=[.1, .2], habitat=E(forest=[.5, 1], moisture=[.5, 1], height=[1, 700], slope=[0, 1]), density=.3, spacing=2.5, harvest='medicinal', trunkR=0)),
 'lilypad': ('aquatic', lily, 2, None, 'ground', E(name='Lily pads', height=[.1, .3], habitat=E(height=[-2, 600]), density=.8, spacing=2.2, harvest='fiber', trunkR=0)),
 'pickerel': ('aquatic', lambda v: clump(v, 'pickerel', 13, .32, .62, 1., .5, (1, 1, 1), seed=14), 1, None, 'ground', E(name='Arrowleaf', height=[.5, .85], habitat=E(height=[-2, 600]), density=.7, spacing=1.2, harvest='medicinal', trunkR=0)),
 'calamites': ('understory', calamites, 2, 'greenstem', 'ferns', E(name='Calamites', height=[7, 12], habitat=E(forest=[.1, 1], moisture=[.6, 1], swamp=[.25, 1], height=[0, 300], slope=[0, .4]), density=1.3, spacing=3., harvest='branch', trunkR=.13)),
 'bracketfungi': ('ground', brackets, 1, None, 'ground', E(name='Shelf fungus', height=[.5, .7], habitat=E(forest=[2, 3]), density=0, spacing=9, harvest='medicinal', trunkR=0, attach='trunk')),
}
