"""Plant kit: space colonisation skeletons, da Vinci radii, limb tubes, alpha-trimmed leaf cards, crown volume normals, volumetric AO, LOD by re-clustering."""
import numpy as np, json, os, math
from numba import njit, prange
from scipy.spatial import cKDTree
from scipy.cluster.vq import kmeans2
from scipy.optimize import linprog
from core import *
import atlases as AT
CACHE = os.path.join(ROOT, '.cache', 'flora'); _trim = {}; _alpha = {}
def atlas_alpha(a):
    if a not in _alpha:
        from PIL import Image
        _alpha[a] = np.asarray(Image.open(f'{OUT}/leaf_{a}_albedo.webp'))[..., 3].astype(np.float32) / 255
    return _alpha[a]
def trim(a, cell, seg):
    """tight strip (seg quads) around the alpha of a cell: [(t from base, xl, xr)], x in -.5...5 of the cell width; minimal area by LP"""
    k = (a, cell, seg)
    if k in _trim: return _trim[k]
    x, y, w, h = AT.LAY[a][cell][:4]; A = atlas_alpha(a)[y:y + h, x:x + w] > .12; rows = np.where(A.any(1))[0]; t1 = min(1, (h - rows[0] + 1.5) / h); t0 = max(0, (h - rows[-1] - 2.5) / h); tt = (h - rows - .5) / h; xl = (A.argmax(1)[rows] - 1.5) / w - .5; xr = (w - A[:, ::-1].argmax(1)[rows] + 1.5) / w - .5
    best = None; mids = [np.linspace(0, 1, seg + 1)] if seg != 2 else [np.array([0, q, 1.]) for q in (.2, .3, .4, .5, .6, .7)]
    for m in mids:
        kn = t0 + (t1 - t0) * m; i = np.clip(np.searchsorted(kn, tt) - 1, 0, seg - 1); f = np.clip((tt - kn[i]) / (kn[i + 1] - kn[i]), 0, 1); M = np.zeros((len(tt), seg + 1)); M[np.arange(len(tt)), i] = 1 - f; M[np.arange(len(tt)), i + 1] += f; wts = np.zeros(seg + 1); dk = np.diff(kn); wts[:-1] += dk / 2; wts[1:] += dk / 2
        L = linprog(-wts, A_ub=M, b_ub=xl, bounds=[(-.5, .5)] * (seg + 1), method='highs'); Rr = linprog(wts, A_ub=-M, b_ub=-xr, bounds=[(-.5, .5)] * (seg + 1), method='highs')
        if L.x is None or Rr.x is None: continue
        ar = wts @ (Rr.x - L.x)
        if best is None or ar < best[0]: best = (ar, np.stack([kn, L.x, Rr.x], -1))
    r = best[1] if best else np.stack([np.linspace(0, 1, seg + 1), np.full(seg + 1, -.5), np.full(seg + 1, .5)], -1); _trim[k] = r; return r
def cell_box(a, cell): return AT.LAY[a][cell]
# ------------------------------------------------------------------ growth
def colonize(P0, par0, A, step, infl, kill, rng, trop=(0, .08, 0), inertia=.35, jit=.12, iters=260):
    P = [np.asarray(p, float) for p in P0]; par = list(par0); D = [np.array([0, 1., 0]) if q < 0 else nrm(P[i] - P[q]) for i, q in enumerate(par)]; A = np.asarray(A, float).copy(); trop = np.asarray(trop, float)
    for it in range(iters):
        if not len(A): break
        Pn = np.array(P); T = cKDTree(Pn); d, i = T.query(A); lim = infl * (3 if it < 25 else 1); ok = d < lim
        if not ok.any(): break
        dr = np.zeros_like(Pn); np.add.at(dr, i[ok], nrm(A[ok] - Pn[i[ok]])); act = np.unique(i[ok]); new = 0
        for a in act:
            v = nrm(nrm(dr[a]) + trop + inertia * D[a] + rng.normal(0, jit, 3)); q = Pn[a] + v * step; dd, _ = T.query(q)
            if dd < step * .45: continue
            P.append(q); par.append(a); D.append(v); new += 1
        Q = np.array(P); dk, _ = cKDTree(Q[-max(new, 1):]).query(A); keep = dk > kill
        if new == 0: keep &= ~(ok & (d < np.percentile(d[ok], 30) + 1e-6))
        A = A[keep]
    return np.array(P), np.array(par)
class Skel:
    def __init__(s, P, par, rtip=.02, e=2.3, rroot=None, smooth_it=3):
        s.P, s.par = P, par; n = len(P); s.kids = [[] for _ in range(n)]
        for i, p in enumerate(par):
            if p >= 0: s.kids[p].append(i)
        s.order = s._topo(); s.radii(rtip, e, rroot)
        for _ in range(smooth_it):
            Q = s.P.copy()
            for i in range(n):
                if par[i] >= 0 and s.kids[i]: k = max(s.kids[i], key=lambda j: s.r[j]); Q[i] = .5 * s.P[i] + .25 * (s.P[par[i]] + s.P[k])
            s.P = Q
        s.len = np.zeros(n)
        for i in s.order:
            if par[i] >= 0: s.len[i] = s.len[par[i]] + np.linalg.norm(s.P[i] - s.P[par[i]])
    def _topo(s):
        o = [i for i, p in enumerate(s.par) if p < 0]; k = 0
        while k < len(o): o.extend(s.kids[o[k]]); k += 1
        return o
    def radii(s, rtip, e, rroot):
        a = np.zeros(len(s.P))
        for i in reversed(s.order): a[i] = max(sum(a[j] for j in s.kids[i]) , rtip ** e) if s.kids[i] else rtip ** e
        s.r = a ** (1 / e)
        if rroot: r0 = s.r[s.order[0]]; g = np.log(rroot / rtip) / np.log(r0 / rtip); s.r = rtip * (s.r / rtip) ** g
    def chains(s):
        """[(node indices incl. parent start, level)] thickest child continues"""
        out = []; st = [(i, 0, -1) for i in s.order if s.par[i] < 0]
        while st:
            i, lv, p = st.pop(); c = [p, i] if p >= 0 else [i]
            while s.kids[i]:
                ks = sorted(s.kids[i], key=lambda j: -s.r[j]); [st.append((j, lv + 1, i)) for j in ks[1:]]; i = ks[0]; c.append(i)
            out.append((c, lv))
        return out
def rdp(P, r, tol):
    """indices kept by Douglas-Peucker, tolerance also covers radius change"""
    n = len(P); keep = np.zeros(n, bool); keep[[0, -1]] = True; st = [(0, n - 1)]
    while st:
        a, b = st.pop()
        if b - a < 2: continue
        t = np.linspace(0, 1, b - a + 1)[1:-1, None]; ab = P[b] - P[a]; L2 = max(ab @ ab, 1e-9); q = P[a + 1:b]; u = np.clip(((q - P[a]) @ ab) / L2, 0, 1)[:, None]; d = np.linalg.norm(q - (P[a] + ab * u), axis=1) + .6 * np.abs(r[a + 1:b] - (r[a] + (r[b] - r[a]) * t[:, 0])); k = int(d.argmax())
        if d[k] > tol: keep[a + 1 + k] = True; st += [(a, a + 1 + k), (a + 1 + k, b)]
    return np.where(keep)[0]
class Limb:
    """one swept branch at full resolution"""
    __slots__ = ('P', 'r', 'fl', 'ph', 'moss', 'dead', 'cap', 'tile', 'imp', 'twist', 'reps')
    def __init__(s, P, r, fl, ph=0., moss=0., dead=0., cap=False, tile=1., imp=None, twist=0.):
        s.P = np.asarray(P, float); n = len(s.P); s.r = np.broadcast_to(np.asarray(r, float), (n,)).copy(); s.fl = np.broadcast_to(np.asarray(fl, float), (n,)).copy(); s.ph, s.moss, s.dead, s.cap, s.tile, s.twist, s.reps = ph, moss, dead, cap, tile, twist, None; s.imp = s.r[:max(1, n // 2)].mean() * (1 if imp is None else imp)
SIDES = {0: ((.7, 14), (.35, 10), (.16, 7), (.07, 5), (0, 3)), 1: ((.7, 9), (.35, 7), (.16, 5), (.05, 4), (0, 3)), 2: ((.7, 6), (.35, 5), (.12, 4), (0, 3))}
def sides_for(r, lod): return next(s for q, s in SIDES[lod] if r >= q)
def limb_moss(ms, P, N): return (ms if np.ndim(ms) == 0 else float(np.mean(ms))) * (.35 + .65 * np.clip(N[:, 1] + .35, 0, 1)) * (.6 + .8 * (noise3(P * 1.7, 3) * .5 + .5))
def limbs_mesh(m, limbs, lod, budget, tol, mossf=None, sbias=0):
    """thickest limbs first until the triangle budget is used"""
    used = 0
    for L in sorted(limbs, key=lambda l: -l.imp):
        k = rdp(L.P, L.r, tol * (1 + L.r.mean())); P, r = L.P[k], L.r[k]; n = max(3, sides_for(L.r.max(), lod) + sbias); t = (len(k) - 1) * n * 2
        if used + t > budget: continue
        used += t; ms = L.moss
        T = nrm(np.gradient(P, axis=0)) if len(P) > 2 else nrm(np.repeat(P[1:] - P[:1], 2, 0))
        b = Mesh(); tube(b, P, r, n, tile=L.tile, flex=L.fl[k], phase=L.ph, dead=L.dead, cap=L.cap and lod < 2, twist=L.twist, reps=L.reps)
        if mossf is not None or np.any(ms):
            for q in range(len(b.p)): b.m[q][:, 0] = np.clip(limb_moss(ms, b.p[q], b.n[q]) + (mossf(b.p[q], b.n[q]) if mossf else 0), 0, 1)
        m.merge(b)
    return used
# ------------------------------------------------------------------ leaf cards
class Cards:
    F = ('b', 'd', 'n', 'L', 'cell', 'ph', 'f0', 'f1', 'vc', 'vr', 'droop', 'w', 'keep')
    def __init__(s): s.parts = {k: [] for k in s.F}
    def add(s, b, d, n, L, cell, ph=0., f0=.6, f1=1., vc=None, vr=1., droop=.12, w=1., keep=0):
        """keep: 0 mergeable in LODs, 1 kept verbatim in lod1, 2 kept in all lods, 3 lod0 only"""
        b = np.atleast_2d(np.asarray(b, float)); k = len(b); f = lambda x: np.broadcast_to(np.asarray(x, float), (k,)).copy(); v = lambda x: np.broadcast_to(np.asarray(x, float), (k, 3)).copy(); d = nrm(v(d)); n = v(n); n = nrm(n - d * np.sum(n * d, -1, keepdims=True)); L = f(L)
        for q, x in zip(s.F, (b, d, n, L, np.broadcast_to(np.asarray(cell, object), (k,)).copy(), f(ph), f(f0), f(f1), b + d * L[:, None] * .5 if vc is None else v(vc), f(vr), f(droop), f(w), np.broadcast_to(np.asarray(keep, int), (k,)).copy())): s.parts[q].append(x)
        return s
    def get(s): return {k: np.concatenate(v) for k, v in s.parts.items()} if s.parts['b'] else None
def emit(m, K, atlas, seg, crown, ao, volw=(.55, .55, .3, .35), ncol=1, fold=0.):
    """K: card dict. crown=(centre, radii). volw: puff, crown, up, card weights for the volume normal. fold lifts the edges (needs ncol=2)"""
    cc, cr = np.asarray(crown[0], float), np.asarray(crown[1], float)
    for cell in np.unique(K['cell'].astype(str)):
        i = np.where(K['cell'] == cell)[0]; x, y, w, h, x0, x1, y0, y1 = cell_box(atlas, cell); asp = w / h; sg = seg.get(cell, seg['*']) if isinstance(seg, dict) else seg; tr = trim(atlas, cell, sg); t = tr[:, 0]; nc = ncol + 1; q = np.linspace(0, 1, nc); X = tr[:, 1:2] + (tr[:, 2:3] - tr[:, 1:2]) * q[None]; ri = len(t); d, n = K['d'][i], K['n'][i]; S = np.cross(d, n); L = K['L'][i][:, None, None]; W = L * asp * K['w'][i][:, None, None]; Tt = np.broadcast_to(t[:, None], X.shape)
        P = K['b'][i][:, None, None] + d[:, None, None] * (Tt[None] * L)[..., None] + S[:, None, None] * (X[None] * W)[..., None] - UP * (K['droop'][i][:, None, None] * L * Tt[None] ** 2)[..., None] + n[:, None, None] * (fold * W * np.abs(X[None]) * 2 - fold * W * .5)[..., None]
        # volume normal
        pf = (P - K['vc'][i][:, None, None]) / K['vr'][i][:, None, None, None]; cv = (P - cc) / cr; sgn = np.sign(np.sum(n * nrm(K['b'][i] + d * K['L'][i][:, None] * .5 - cc + [0, cr[1] * .35, 0]), -1)); sgn[sgn == 0] = 1; N = nrm(volw[0] * pf + volw[1] * cv + volw[2] * UP + volw[3] * (n * sgn[:, None])[:, None, None])
        U = np.stack([(x + (X + .5) * (w - 3) + 1.5) / 2048, (y + (1 - Tt) * (h - 3) + 1.5) / 2048], -1); k = len(i); g = ri * nc; f0, f1 = K['f0'][i][:, None, None], K['f1'][i][:, None, None]; fl = f0 + (f1 - f0) * Tt[None]; Pq = P.reshape(-1, 3); C = np.stack([np.clip(fl, 0, 1).ravel(), np.repeat(np.mod(K['ph'][i], 1.), g), ao(Pq) if callable(ao) else np.full(len(Pq), ao), np.ones(len(Pq))], -1)
        a = np.arange(ri - 1)[:, None] * nc + np.arange(nc - 1)[None]; q2 = np.stack([np.stack([a, a + 1, a + nc], -1), np.stack([a + 1, a + nc + 1, a + nc], -1)], 2).reshape(-1, 3); F = (q2[None] + np.arange(k)[:, None, None] * g).reshape(-1, 3); m.add(Pq, N.reshape(-1, 3), np.broadcast_to(U, (k,) + U.shape).reshape(-1, 2), C, F)
def merge_cards(K, n, cellmap, rng, grow=1.0, jit=.35):
    """re-cluster foliage into n larger cards"""
    c = K['b'] + K['d'] * K['L'][:, None] * .5; n = min(n, len(c)); C, lab = kmeans2(c, c[rng.permutation(len(c))[:n]].copy(), iter=12, minit='matrix'); O = Cards(); u = np.unique(lab)
    for j in u:
        i = np.where(lab == j)[0]; A = np.sum(K['L'][i] ** 2 * K['w'][i]); sp = np.sqrt(np.mean(np.sum((c[i] - c[i].mean(0)) ** 2, -1)) + 1e-9); L0 = K['L'][i].mean(); L = np.clip(np.sqrt(A) * grow, L0 * 1.1, max(L0 * 1.25, sp * 2.1 + L0 * 1.05)); d = nrm(K['d'][i].mean(0) + rng.normal(0, jit, 3)); nn = nrm(K['n'][i].mean(0) + rng.normal(0, jit, 3)); ce = K['cell'][i[0]]
        O.add(c[i].mean(0) - d * L * .5, d, nn, L, cellmap.get(ce, ce), K['ph'][i[0]], K['f0'][i].mean(), K['f1'][i].mean(), K['vc'][i].mean(0), K['vr'][i].max() + sp * .3, K['droop'][i].mean())
    return O.get()
def puffs(K, k, rng, only=None):
    """assign foliage volumes: k-means blobs whose centres sit low inside the blob"""
    c = K['b'] + K['d'] * K['L'][:, None] * .5; i = np.arange(len(c)) if only is None else np.where(only)[0]; k = min(k, len(i)); C, lab = kmeans2(c[i], c[i][rng.permutation(len(i))[:k]].copy(), iter=15, minit='matrix')
    for j in np.unique(lab): q = i[lab == j]; r = np.sqrt(np.mean(np.sum((c[q] - C[j]) ** 2, -1))) + .3 * K['L'][q].mean(); K['vc'][q] = C[j] - UP * r * .35; K['vr'][q] = r
    return K
# ------------------------------------------------------------------ volumetric crown occlusion
@njit(cache=True, parallel=True, fastmath=True)
def _march(G, P, D, W, o, h, st, k):
    n = len(P); O = np.ones(n, np.float32); nx, ny, nz = G.shape
    for i in prange(n):
        s = 0.
        for j in range(len(D)):
            t = 0.
            for q in range(1, st + 1):
                x, y, z = (P[i, 0] + D[j, 0] * q * h - o[0]) / h, (P[i, 1] + D[j, 1] * q * h - o[1]) / h, (P[i, 2] + D[j, 2] * q * h - o[2]) / h; a, b, c = int(x), int(y), int(z)
                if x < 0 or y < 0 or z < 0 or a >= nx - 1 or b >= ny - 1 or c >= nz - 1:
                    if y > ny: break
                    continue
                fx, fy, fz = x - a, y - b, z - c
                t += ((G[a, b, c] * (1 - fx) + G[a + 1, b, c] * fx) * (1 - fy) + (G[a, b + 1, c] * (1 - fx) + G[a + 1, b + 1, c] * fx) * fy) * (1 - fz) + ((G[a, b, c + 1] * (1 - fx) + G[a + 1, b, c + 1] * fx) * (1 - fy) + (G[a, b + 1, c + 1] * (1 - fx) + G[a + 1, b + 1, c + 1] * fx) * fy) * fz
            s += W[j] * math.exp(-t * h * k)
        O[i] = s
    return O
class CrownAO:
    """leaf area density grid from the card set; occlusion = cosine weighted sky visibility"""
    def __init__(s, K, atlas, res=26, k=.5, floor=.16, gamma=.8, cover=.42):
        c = K['b'] + K['d'] * K['L'][:, None] * .5; lo, hi = c.min(0) - 2, c.max(0) + 2; s.h = h = max((hi - lo).max() / res, .02); s.o = lo; n = np.ceil((hi - lo) / h).astype(int) + 2; G = np.zeros(n, np.float32); ar = K['L'] ** 2 * cover * np.array([AT.LAY[atlas][str(x)][2] / AT.LAY[atlas][str(x)][3] for x in K['cell']]) * K['w']
        for t in (.2, .5, .8):
            for sx in (-.25, .25): S = np.cross(K['d'], K['n']); p = K['b'] + K['d'] * (K['L'] * t)[:, None] + S * (K['L'] * sx)[:, None]; i = np.clip(((p - lo) / h).astype(int), 0, n - 1); np.add.at(G, (i[:, 0], i[:, 1], i[:, 2]), ar / 6 / h ** 3)
        s.G, s.k, s.fl, s.g = G, k, floor, gamma; r = np.random.default_rng(1); g = np.arange(40) + .5; y = np.sqrt(1 - g / 40 * .985); a = g * 2.39996; s.D = np.stack([np.cos(a) * np.sqrt(1 - y * y), y, np.sin(a) * np.sqrt(1 - y * y)], -1); s.W = np.full(40, 1 / 40.)
    def __call__(s, P): return s.fl + (1 - s.fl) * np.clip(_march(s.G, np.asarray(P, float), s.D, s.W, s.o, s.h, int(max(s.G.shape) * .9), s.k), 0, 1) ** s.g
def ground_ao(P, h=1.2, lo=.45): return lo + (1 - lo) * smooth(-.1, h, np.asarray(P)[:, 1])
# ------------------------------------------------------------------ trunks
def buttress(m, lod, path, rfun, B, top, tile=2.2, moss=.5, sink=2.2, tip=.10, seed=0, topmoss=.55):
    """plank buttresses. B: list of (theta, extent, height, curl). star section blending into a circle; mirrored arc-length uv anchored in the valleys"""
    lat = {0: (.14, .5, 1.), 1: (.25, 1.), 2: (1.,)}[lod]; ys = {0: [-sink, -.05, .3, .75, 1.3, 2., 2.9, 4., 5.3, 6.8, 8.5, 10.3], 1: [-sink, 0, .8, 2., 3.8, 6.2, 10.3], 2: [-sink, .4, 2.4, 10.3]}[lod]; mx = max(b[2] for b in B); ys = np.array(ys) * np.where(np.array(ys) < 0, 1, mx / 10.3); ys[-1] = max(ys[-1], 10.3); nb = len(B); th = np.array([b[0] for b in B]); o = np.argsort(th); B = [B[i] for i in o]; th = th[o]; k = len(lat); per = 2 * k + 1; R_ = []; U_ = []
    for yi, y in enumerate(ys):
        r0 = rfun(max(y, 0)); ce = np.array([np.interp(y, path[:, 1], path[:, 0]), y, np.interp(y, path[:, 1], path[:, 2])]); ring = []; us = []
        for i, (t, E0, H, cu) in enumerate(B):
            tp, tn = th[i - 1] - (2 * np.pi if i == 0 else 0), th[(i + 1) % nb] + (2 * np.pi if i == nb - 1 else 0); s = np.clip(max(y, 0) / H, 0, 1); E = E0 * (1 - s) ** 1.7 / (1 + 2.1 * s) * (1 + .07 * noise1(y * 1.1 + i * 7, seed)); bl = smooth(0, .8, E / r0); e = np.array([np.cos(t), 0, np.sin(t)]); l = np.array([-np.sin(t), 0, np.cos(t)]); a0, a1 = (tp + t) / 2, (t + tn) / 2; pts = []
            vr = r0 * lerp(1., .90, bl); pts.append(ce + vr * np.array([np.cos(a0), 0, np.sin(a0)]))
            seq = [(-1, d) for d in lat] + [(1, d) for d in lat[::-1]]
            for j, (sd, d) in enumerate(seq): tw = tip * (1 + .5 * (y < .4)); hw = tw + (r0 * .44 - tw) * (1 - d) ** 2.4; sh = cu * d * d * E + .10 * E * d * np.sin(y * 1.4 + i * 2.1); p = ce + e * (r0 * .86 + d * E) + l * (sd * hw + sh); a = a0 + (a1 - a0) * (j + 1) / per; pts.append(lerp(ce + r0 * np.array([np.cos(a), 0, np.sin(a)]), p, bl))
            pts = np.array(pts); arc = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pts[:k + 1], axis=0), axis=1))]; nxt = ce + r0 * lerp(1., .90, bl) * np.array([np.cos(a1), 0, np.sin(a1)]); back = np.vstack([pts[k + 1:], nxt[None]]); arb = np.cumsum(np.linalg.norm(np.diff(back, axis=0), axis=1)[::-1])[::-1]; ring.append(pts); us.append(np.r_[arc, arb])
        R_.append(np.vstack(ring + [ring[0][:1]])); U_.append(np.r_[np.concatenate(us), 0.])
    P = np.array(R_); U = np.array(U_) / tile; P[-1] = lerp(P[-1], np.array([np.interp(ys[-1], path[:, 1], path[:, 0]), ys[-1], np.interp(ys[-1], path[:, 1], path[:, 2])]), .07); v = np.zeros(U.shape); v[1:] = np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=2), 0); v = -(v - v[-1:]) / tile; nr, nc = U.shape; i = np.arange(nr - 1)[:, None] * nc + np.arange(nc - 1)[None]; F = np.stack([np.stack([i, i + nc, i + 1], -1), np.stack([i + 1, i + nc, i + nc + 1], -1)], 2).reshape(-1, 3); Q = P.reshape(-1, 3); N = vnormals(Q, F)
    if np.mean(np.sum(N * (Q - np.repeat(P.mean(1), nc, 0)), -1)) < 0: F = F[:, ::-1]; N = -N
    cen = np.repeat(P.mean(1), nc, 0); rad = np.linalg.norm((Q - cen)[:, [0, 2]], axis=1); r0 = np.repeat([rfun(max(y, 0)) for y in ys], nc); near = smooth(2.2, .9, rad / r0) * smooth(mx, 0, Q[:, 1]); ao = ground_ao(Q, 1.0, .5) * (1 - .45 * near); ms = np.clip(moss * (.25 + .9 * smooth(6, 0, Q[:, 1])) * (.4 + 1.1 * (noise3(Q * .8, seed) * .5 + .5)) + .5 * np.clip(N[:, 1], 0, 1) * moss, 0, 1); w_ = smooth(ys[-1] * .45, ys[-1] * .97, Q[:, 1]); ms = ms * (1 - w_) + w_ * np.clip(limb_moss(topmoss, Q, N), 0, 1); m.add(Q, N, np.stack([U.ravel(), v.ravel()], -1), np.stack([np.zeros(len(Q)), np.zeros(len(Q)), ao, np.zeros(len(Q))], -1), F, np.stack([ms, np.zeros(len(Q))], -1)); return ys[-1]
def lobed(nl, amp, seed, phase=0.):
    r = np.random.default_rng(seed); a = r.uniform(.6, 1.2, nl); 
    def f(th): s = 0; q = (th - phase) * nl / (2 * np.pi); i = np.floor(q).astype(int) % nl; return 1 + amp * (a[i] * np.abs(np.sin(np.pi * q)) ** .8 - .55)
    return f
def surface_roots(rng, n, r0, reach, rad, y0=.12, z=0., branch=True, start=None):
    """snaking roots, half buried, dipping in and out of the soil"""
    out = []; A = (np.arange(n) + rng.uniform(-.3, .3, n)) * 2 * np.pi / n if start is None else start
    for a in A:
        L = reach * rng.uniform(.55, 1.15); k = 11; t = np.linspace(0, 1, k); aa = a + np.cumsum(rng.normal(0, .13, k)) * t ** .5; rr = r0 * .7 + t * L; R_ = rad * rng.uniform(.7, 1.3); r = R_ * (1 - .82 * t ** .8); y = r * .35 + .10 * R_ * np.sin(t * rng.uniform(5, 10) + rng.uniform(0, 6)) + np.where(t < .2, (1 - t / .2) ** 2 * R_ * 1.6, 0) - .6 * R_ * smooth(.75, 1, t) - t * .04; P = np.stack([np.cos(aa) * rr, y, np.sin(aa) * rr], -1); out.append(Limb(catmull(P, 16), np.interp(np.linspace(0, 1, 16), t, r), 0., moss=.7, tile=1.6, imp=.8))
        if branch and rng.random() < .8: i = rng.integers(4, 7); d = aa[i] + rng.choice([-1, 1]) * rng.uniform(.4, .9); q = np.linspace(0, 1, 7); l2 = L * .4; d2 = d + np.cumsum(rng.normal(0, .12, 7)); Q = P[i] + np.stack([np.cos(d2) * q * l2, -q * R_ * .7, np.sin(d2) * q * l2], -1); out.append(Limb(Q, r[i] * .7 * (1 - .8 * q), 0., moss=.7, tile=1.6, imp=.6))
    return out
