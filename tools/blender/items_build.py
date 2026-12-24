#!/usr/bin/env python3
"""Builds assets/items: packed crafted meshes, detail texture layers, flame flipbook, smoke puffs. Pure numpy/numba (no Blender needed).
  .cache/venv/bin/python tools/blender/items_build.py [tex] [flame] [mesh]     (no argument = everything)"""
import sys, json, math, os
os.environ.setdefault('NUMBA_CACHE_DIR', '.cache/numba')
import numpy as np, numba as nb
from scipy.ndimage import gaussian_filter, map_coordinates
from PIL import Image
OUT = 'assets/items/'; A = np.array; pi = math.pi; R = np.random.default_rng(11)
LAY = {k: i for i, k in enumerate(['smooth', 'bark', 'wood', 'stone', 'glass', 'cord', 'hide', 'fur', 'bone', 'leaf', 'meat', 'char', 'clay', 'thatch'])}
# ---------------------------------------------------------------- geometry
def nrm(v): return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)
def vn(p, f, seed=0):  # cheap smooth 3D noise, -1..1
    r = np.random.default_rng(int(abs(seed))); s = 0
    for k in range(5): d = nrm(r.normal(size=3)); s = s + np.sin(p @ d * f * (1 + .55 * k) + r.uniform(0, 6.28)) * np.cos(p @ nrm(r.normal(size=3)) * f * (1.3 + .4 * k) + r.uniform(0, 6.28)) / (1 + .35 * k)
    return s / 2.4
class Mesh:
    def __init__(s): s.P = []
    def add(s, V, F, uv=None, col=(.3, .3, .3), lay='wood', crease=40, glow=0, flex=0, var=.18, seed=1, box=False):
        V = np.asarray(V, float); F = np.asarray(F, int); n = len(V); col = np.broadcast_to(np.asarray(col, float), (n, 3)).copy(); col *= (1 + var * vn(V, 34, seed) + var * .7 * vn(V, 9, seed + 3))[:, None]
        s.P.append(dict(V=V, F=F, uv=uv, col=col, lay=LAY[lay], cr=crease, glow=np.broadcast_to(np.asarray(glow, float), n).copy(), flex=np.broadcast_to(np.asarray(flex, float), n).copy(), box=box or uv is None)); return s
    def xf(s, M=None, t=(0, 0, 0), sc=1, frm=0):
        for p in s.P[frm:]: p['V'] = p['V'] * sc @ (np.eye(3) if M is None else M).T + A(t)
        return s
    def join(s, o, M=None, t=(0, 0, 0), sc=1): k = len(s.P); s.P += [dict(p, V=p['V'].copy()) for p in o.P]; return s.xf(M, t, sc, k)
def rx(a): c, s = math.cos(a), math.sin(a); return A([[1, 0, 0], [0, c, -s], [0, s, c]])
def ry(a): c, s = math.cos(a), math.sin(a); return A([[c, 0, s], [0, 1, 0], [-s, 0, c]])
def rz(a): c, s = math.cos(a), math.sin(a); return A([[c, -s, 0], [s, c, 0], [0, 0, 1]])
def align(d):  # rotation taking +Y to d
    d = nrm(A(d, float)); a = A([0, 1, 0.]); v = np.cross(a, d); c = a @ d
    if c < -.9999: return rx(pi)
    K = A([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]]); return np.eye(3) + K + K @ K / (1 + c)
def tube(m, pts, rad, seg=8, col=(.3, .2, .12), lay='wood', bump=0, seed=1, cap=True, flat=1, **k):
    P = np.asarray(pts, float); n = len(P); rad = np.broadcast_to(np.asarray(rad, float), n); T = nrm(np.gradient(P, axis=0)); u = np.cross(T[0], [0.31, .17, .93]); u = u / np.linalg.norm(u); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; V = []; UV = []; mr = max(rad.mean(), .004)
    for i in range(n):
        u = nrm(u - T[i] * (u @ T[i])); w = np.cross(T[i], u); a = np.linspace(0, 2 * pi, seg + 1); V.append(P[i] + (np.cos(a)[:, None] * u + np.sin(a)[:, None] * w * flat) * rad[i]); UV.append(np.c_[a * mr, np.full(seg + 1, L[i])])
    V = np.concatenate(V); UV = np.concatenate(UV)
    if bump:
        c = np.repeat(P, seg + 1, 0); V = V + nrm(V - c) * (vn(V - 0, .35 / mr, seed) * bump * np.repeat(rad, seg + 1))[:, None]; V[seg::seg + 1] = V[0::seg + 1]
    F = []
    for i in range(n - 1):
        for j in range(seg): a = i * (seg + 1) + j; b = a + seg + 1; F += [[a, a + 1, b], [a + 1, b + 1, b]]
    if cap:
        for e, i in ((0, 0), (1, n - 1)):
            if rad[i] < 1e-4: continue
            c = len(V); V = np.r_[V, [P[i]]]; UV = np.r_[UV, [[0, L[i]]]]; b = i * (seg + 1); F += [[c, b + j + 1, b + j] if e == 0 else [c, b + j, b + j + 1] for j in range(seg)]
    return m.add(V, F, UV, col, lay, seed=seed, **k)
_ico = {}
def ico(n):
    if n in _ico: return _ico[n]
    t = (1 + 5 ** .5) / 2; V = nrm(A([[-1, t, 0], [1, t, 0], [-1, -t, 0], [1, -t, 0], [0, -1, t], [0, 1, t], [0, -1, -t], [0, 1, -t], [t, 0, -1], [t, 0, 1], [-t, 0, -1], [-t, 0, 1]], float)); F = A([[0, 11, 5], [0, 5, 1], [0, 1, 7], [0, 7, 10], [0, 10, 11], [1, 5, 9], [5, 11, 4], [11, 10, 2], [10, 7, 6], [7, 1, 8], [3, 9, 4], [3, 4, 2], [3, 2, 6], [3, 6, 8], [3, 8, 9], [4, 9, 5], [2, 4, 11], [6, 2, 10], [8, 6, 7], [9, 8, 1]])
    for _ in range(n):
        E = {}; V = list(V); G = []
        def mid(a, b):
            k = (min(a, b), max(a, b))
            if k not in E: E[k] = len(V); V.append(nrm(V[a] + V[b]))
            return E[k]
        for a, b, c in F: x, y, z = mid(a, b), mid(b, c), mid(c, a); G += [[a, x, z], [b, y, x], [c, z, y], [x, y, z]]
        V = A(V); F = A(G)
    _ico[n] = (V, F); return V, F
def blob(m, r, c=(0, 0, 0), sub=3, n=.12, f=3, seed=1, rot=None, fn=None, **k):
    D, F = ico(sub); V = D * (1 + n * vn(D, f, seed) + n * .4 * vn(D, f * 2.7, seed + 9))[:, None] * A(r)
    if fn: V = fn(V)
    if rot is not None: V = V @ rot.T
    return m.add(V + A(c), F, None, seed=seed, **k)
def scars(V, n, seed, depth=(.06, .18), rad=(1.2, 3), edge=False):  # flake removal: push vertices out of big spheres so sharp ridges remain
    r = np.random.default_rng(int(abs(seed))); V = V.copy(); S = np.abs(V).max()
    for i in range(n):
        d = nrm(r.normal(size=3) * (A([1, .75, .2]) if edge else 1)); h = (V @ d).max(); Rr = S * r.uniform(*rad); c = d * (h + Rr - S * r.uniform(*depth)); q = V - c; L = np.linalg.norm(q, axis=1); b = L < Rr; V[b] = c + q[b] / L[b, None] * Rr
    return V
def biface(m, L, W, T, seed=3, col=(.10, .10, .105), lay='glass', pt=1.5, base=.55, sub=4, cortex=0, t=(0, 0, 0), rot=None, n=26):
    """knapped point / axe: pointed along +Y, edges in the YZ plane. origin at the base"""
    D, F = ico(sub); y = D[:, 1]; s = (y + 1) / 2; w = np.where(s < .3, base + (1 - base) * np.sin(np.clip(s / .3, 0, 1) * pi / 2), np.clip(1 - ((s - .3) / .7) ** pt, 0, 1)); q = np.hypot(D[:, 0], D[:, 2]) + 1e-6; th = np.sign(D[:, 0]) * np.abs(D[:, 0] / q) ** 1.0
    V = np.c_[th * w * T / 2 * np.minimum(1, q * 1.4), s * L, D[:, 2] / q * w * W / 2 * np.minimum(1, q * 1.25)]; r = np.random.default_rng(int(abs(seed)))
    for i in range(n):
        side = 1 if i % 2 else -1; z = 1 if r.random() < .5 else -1; yy = r.uniform(.04, .97) * L; c0 = A([side * T * .5 * r.uniform(.5, .85), yy, z * W * r.uniform(.1, .42) * (1 - (yy / L) ** 2 * .7)]); Rr = W * r.uniform(.35, .9); d = nrm(A([side, r.uniform(-.2, .2), z * r.uniform(.25, .7)])); c = c0 + d * (Rr - T * r.uniform(.03, .12)); k = V - c; ln = np.linalg.norm(k, axis=1); b = ln < Rr; V[b] = c + k[b] / ln[b, None] * Rr
    V[:, 2] += .012 * L * np.sin(V[:, 1] / L * 40 + seed) * (np.abs(V[:, 2]) > W * .3); C = np.tile(A(col), (len(V), 1))
    if cortex: k = np.clip((cortex * L - V[:, 1]) / (.08 * L) + vn(V, 60, seed), 0, 1)[:, None]; C = C * (1 - k) + A([.42, .38, .31]) * k
    if rot is not None: V = V @ rot.T
    return m.add(V + A(t), F, None, C, lay, crease=24, var=.12, seed=seed)
def wrap(m, y0, y1, r, col=(.26, .19, .11), th=.0032, turns=None, lay='cord', seed=1, ax=None, ell=1):
    n = turns or max(3, int((y1 - y0) / (th * 1.75))); t = np.linspace(0, n * 2 * pi, n * 14 + 1); k = t / t[-1]; rr = r + th * .6 + .0006 * np.sin(t * .37 + seed) if np.isscalar(r) else np.interp(k, np.linspace(0, 1, len(r)), r) + th * .6; P = np.c_[np.cos(t) * rr, y0 + (y1 - y0) * k + .0012 * np.sin(t * .5 + seed), np.sin(t) * rr * ell]
    tube(m, P, th, 5, col, lay, cap=False, seed=seed, crease=80)
    a = seed * 1.7; e = P[-1]; tube(m, [e, e + A([math.cos(a) * .012, .008, .01]), e + A([math.cos(a) * .02, -.012, .022])], [th, th * .8, th * .3], 5, col, lay, crease=80); return m
def rod(m, y0, y1, r0, r1, bend=.01, n=14, seed=2, col=(.25, .165, .095), lay='wood', bump=.10, seg=9, knots=2, **k):
    r = np.random.default_rng(int(abs(seed))); y = np.linspace(y0, y1, n); t = (y - y0) / (y1 - y0); a = r.uniform(0, 6.28); P = np.c_[bend * np.sin(t * pi * 1.3 + a) * np.sin(t * pi), y, bend * .8 * np.sin(t * pi * 2.1 + a * 2) * np.sin(t * pi)]; tube(m, P, r0 + (r1 - r0) * t, seg, col, lay, bump, seed, **k)
    for i in range(knots): j = r.integers(2, n - 2); b = r.uniform(0, 6.28); rr = r0 + (r1 - r0) * t[j]; blob(m, A([.55, .8, .55]) * rr, P[j] + A([math.cos(b), 0, math.sin(b)]) * rr * .7, 1, .1, seed=seed + i, col=A(col) * .72, lay=lay)
    return P
def lash(m, p, r, d=(0, 1, 0), turns=5, th=.006, col=(.27, .2, .115), seed=1):  # cross lashing: two crossed bands around a joint
    for k, a in enumerate((.62, -.62)): q = Mesh(); wrap(q, -turns * th * .85, turns * th * .85, r, col, th, turns, seed=seed + k); m.join(q, align(d) @ rz(a), p)
    return m
def pole(m, a, b, r0, r1, seed=1, col=(.10, .072, .05), lay='bark', bend=.02, n=12, bump=.16, seg=9, stubs=2):
    a = A(a, float); b = A(b, float); L = np.linalg.norm(b - a); q = Mesh(); P = rod(q, 0, L, r0, r1, L * bend, n, seed, col, lay, bump, seg, 0); r = np.random.default_rng(seed + 50)
    for i in range(stubs): j = r.integers(2, n - 2); an = r.uniform(0, 6.28); d = A([math.cos(an), .8, math.sin(an)]) ; tube(q, [P[j], P[j] + d * r0 * 1.6, P[j] + d * r0 * r.uniform(2, 3.4)], [r0 * .4, r0 * .3, r0 * .22], 6, col, lay, .1, seed + i)
    for e in (0, L): blob(q, [r0 * .9 if e == 0 else r1 * .9, .006, r0 * .9 if e == 0 else r1 * .9], (0, e, 0) if e else (0, 0, 0), 1, .05, col=(.30, .21, .12), lay='wood')
    return m.join(q, align(b - a), a)
def blade(m, base, d, L, W, droop=.5, n=7, col=(.05, .09, .025), lay='leaf', fold=.25, flex=1, seed=1, tip=1.2, w0=.25, cr=60):
    d = nrm(A(d, float)); up = A([0, 1, 0.]); s = np.cross(d, up); s = nrm(s) if np.linalg.norm(s) > 1e-3 else A([1, 0, 0.]); P = [A(base, float)]; g = d.copy()
    for i in range(n - 1): g = nrm(g + A([0, -droop / n, 0]) * 1.6); P.append(P[-1] + g * L / (n - 1))
    P = A(P); t = np.linspace(0, 1, n); w = W * np.maximum((w0 + (1 - w0) * np.sin(np.clip(t * 2.2, 0, 1) * pi / 2)) * np.clip(1 - t ** (tip * 2.4), 0, 1), .02) / 2; T = nrm(np.gradient(P, axis=0)); N = nrm(np.cross(s, T)); V = np.concatenate([P - s * w[:, None] - N * (w * fold)[:, None] * -1, P, P + s * w[:, None] + N * (w * fold)[:, None]]); UV = np.concatenate([np.c_[-w, t * L], np.c_[0 * w, t * L], np.c_[w, t * L]]); F = []
    for i in range(n - 1):
        for a in (0, n): F += [[a + i, a + i + n, a + i + 1], [a + i + n, a + i + n + 1, a + i + 1]]
    f = np.tile(t, 3) * flex; return m.add(V, F, UV, np.tile(A(col), (3 * n, 1)) * (0.75 + .5 * np.tile(t, 3))[:, None], lay, cr, flex=f, var=.25, seed=seed)
def sheet(m, fn, nu, nv, su, sv, col, lay='hide', **k):
    u, v = np.meshgrid(np.linspace(0, 1, nu), np.linspace(0, 1, nv)); u = u.ravel(); v = v.ravel(); V = fn(u, v); F = []
    for j in range(nv - 1):
        for i in range(nu - 1): a = j * nu + i; F += [[a, a + 1, a + nu], [a + 1, a + nu + 1, a + nu]]
    return m.add(V, F, np.c_[u * su, v * sv], col, lay, 70, **k)
def pebble(m, c, r, seed, col=(.19, .18, .165), sq=.72, sub=2, lay='stone', nsc=0, **k): q = np.random.default_rng(int(abs(seed))); s = A([1, sq, q.uniform(.75, 1)]) * r; D, F = ico(sub); V = D * (1 + .13 * vn(D, 2.2, seed) + .05 * vn(D, 6, seed + 1))[:, None] * s; V = scars(V, nsc, seed) if nsc else V; return m.add(V @ ry(q.uniform(0, 6.28)).T + A(c), F, None, A(col) * q.uniform(.75, 1.25), lay, 50, seed=seed, **k)
# ---------------------------------------------------------------- bake: crease normals, box uv, AO, weld, pack
@nb.njit(cache=True)
def corner_normals(F, fn, area, start, items, cosc):
    N = np.zeros((F.shape[0], 3, 3))
    for f in range(F.shape[0]):
        for k in range(3):
            v = F[f, k]; s = np.zeros(3)
            for q in range(start[v], start[v + 1]):
                g = items[q]
                if fn[f, 0] * fn[g, 0] + fn[f, 1] * fn[g, 1] + fn[f, 2] * fn[g, 2] >= cosc: s += fn[g] * area[g]
            l = np.sqrt((s * s).sum()); N[f, k] = s / l if l > 1e-14 else fn[f]
    return N
def bake(m, ao=1.0, ground=False):
    pos, nor, uv, col, mat, idx = [], [], [], [], [], []; allp = np.concatenate([p['V'] for p in m.P]); lo, hi = allp.min(0), allp.max(0); ext = max((hi - lo).max(), 1e-3); cs = ext / 52; dim = np.ceil((hi - lo) / cs).astype(int) + 13; G = np.zeros(dim); parts = []
    for p in m.P:
        V, F = p['V'], p['F']; a = V[F[:, 1]] - V[F[:, 0]]; b = V[F[:, 2]] - V[F[:, 0]]; n = np.cross(a, b); ar = np.linalg.norm(n, axis=1); keep = ar > 1e-13; F = F[keep]; n = n[keep]; ar = ar[keep]; fnn = n / ar[:, None]; o = np.argsort(F.ravel(), kind='stable'); st = np.searchsorted(F.ravel()[o], np.arange(len(V) + 1)); N = corner_normals(F, fnn, ar, st, o // 3, math.cos(math.radians(p['cr']))); parts.append((p, F, N, fnn)); ns = np.minimum(40, np.ceil(ar / 2 / (cs * cs) * 2).astype(int) + 1); r = np.repeat(np.arange(len(F)), ns); x, y = R.random((2, len(r))); fl = x + y > 1; x[fl] = 1 - x[fl]; y[fl] = 1 - y[fl]; S = V[F[r, 0]] + a[keep][r] * x[:, None] + b[keep][r] * y[:, None]; g = ((S - lo) / cs + 6).astype(int); np.add.at(G, tuple(g.T), (ar[r] / 2 / ns[r]) / (cs * cs))
    if ground: G[:, :max(1, int((0 - lo[1]) / cs + 6)), :] = 1
    G = np.minimum(G, 1.2); g1 = gaussian_filter(G, 1.3); g2 = gaussian_filter(G, 3.6)
    for p, F, N, fnn in parts:
        V = p['V']; c = F.ravel(); P = V[c]; NN = N.reshape(-1, 3)
        if p['box']: ax = np.abs(np.repeat(fnn, 3, 0)).argmax(1); U = np.where((ax == 0)[:, None], P[:, [2, 1]], np.where((ax == 1)[:, None], P[:, [0, 2]], P[:, [0, 1]]))
        else: U = p['uv'][c]
        q = (P - lo) / cs + 6; e = lambda g, k: map_coordinates(g, (q + NN * k).T, order=1, mode='nearest'); O = np.clip(1.06 - ao * (1.15 * np.maximum(0, e(g1, 1.9) - .05) + 1.5 * np.maximum(0, e(g2, 4.2) - .03)), .12, 1)
        pos.append(P); nor.append(NN); uv.append(U); col.append(p['col'][c]); mat.append(np.c_[np.full(len(c), p['lay'] / 255), O, p['glow'][c], p['flex'][c]])
    P, N, U, C, Q = [np.concatenate(x) for x in (pos, nor, uv, col, mat)]; B = np.zeros(len(P), np.dtype([('p', '<f4', 3), ('u', '<f4', 2), ('n', 'i1', 4), ('c', 'u1', 4), ('m', 'u1', 4)])); B['p'] = np.round(P, 5); B['u'] = np.round(U, 4); B['n'][:, :3] = np.round(N * 126); B['c'][:, :3] = np.round(np.sqrt(np.clip(C, 0, 1)) * 255); B['c'][:, 3] = 255; B['m'] = np.round(np.clip(Q, 0, 1) * 255); w, inv = np.unique(B, return_inverse=True); return w, inv.astype(np.uint32)
# ---------------------------------------------------------------- the things
WOOD, PALE, BARK, STONE, FLINT, OBS = (.23, .15, .085), (.34, .245, .145), (.10, .072, .05), (.19, .18, .165), (.10, .098, .10), (.013, .013, .016); CORD, SIN, HIDE, LEA, BONE, RES, LEAF = (.27, .2, .115), (.42, .33, .2), (.33, .19, .13), (.19, .105, .055), (.52, .45, .34), (.22, .085, .012), (.045, .085, .022)
I = {}; item = lambda f: I.__setitem__(f.__name__, f)
def lying(r, L, seed, bend=.05, fork=0, lay='bark', col=BARK, taper=.6, stubs=2):
    m = Mesh(); pole(m, [-L / 2, r, 0], [L / 2, r * .9, 0], r, r * taper, seed, col, lay, bend, 11, .16, 8, stubs)
    if fork: tube(m, [[L * .1, r, 0], [L * .22, r * 1.3, .05 * L], [L * .38, r, .13 * L]], [r * .6, r * .5, r * .3], 6, col, lay, .15, seed + 1)
    return m
I['stick'] = lambda: lying(.013, .62, 4, .05, 1).join(lying(.009, .4, 9, .07), ry(.5), (.03, 0, .06)); I['branch'] = lambda: lying(.021, 2.1, 6, .03, 1); I['log'] = lambda: lying(.11, 1.25, 8, .01, 0, taper=.92, stubs=3)
I['stone'] = lambda: pebble(Mesh(), (0, .045, 0), .072, 5, sub=3); I['sling_stone'] = lambda: pebble(Mesh(), (0, .02, 0), .024, 8, sub=2, sq=.9)
def nodule(col, cortex, seed, r=.075, lay='glass'):
    m = Mesh(); D, F = ico(4); V0 = D * (1 + .2 * vn(D, 2.4, seed))[:, None] * A([1, .74, .82]) * r; V = scars(V0, 9, seed, (.12, .42), (.9, 2.4)); k = (np.linalg.norm(V - V0, axis=1) < .0012)[:, None] * cortex; C = A(col) * (1 - k) + A([.44, .40, .33]) * k; return m.add(V + A([0, r * .6, 0]), F, None, C, lay, 22, seed=seed, var=.12)
I['flint'] = lambda: nodule(FLINT, 1, 3); I['obsidian'] = lambda: nodule(OBS, 0, 7, .08); I['ochre'] = lambda: nodule((.27, .062, .022), 0, 12, .075, 'clay')
def bundle(col, n, L, r, lay, seed, tie=CORD, W=.028):
    m = Mesh(); q = np.random.default_rng(int(abs(seed)))
    for i in range(n): a = q.uniform(0, 6.28); d = W * math.sqrt(q.random()); x = np.linspace(-L / 2, L / 2, 9) * q.uniform(.8, 1.1); s = (abs(x) / L * 2) ** 2; tube(m, np.c_[x, W + math.sin(a) * d * (.6 + 1.3 * s), math.cos(a) * d * (.6 + 1.8 * s) + q.uniform(-.01, .01) * s], r * q.uniform(.6, 1.3), 4, A(col) * q.uniform(.7, 1.3), lay, cap=False, seed=i)
    if tie: b = Mesh(); wrap(b, -.018, .018, W * .75, tie, .0035, 5); m.join(b, rz(pi / 2), (0, W, 0))
    return m
I['fiber'] = lambda: bundle((.2, .17, .07), 46, .42, .0018, 'thatch', 3); I['tinder'] = lambda: bundle((.27, .2, .11), 60, .12, .0014, 'thatch', 5, None, .035)
def curl(L, W, k, col, seed=1, lay='bark'): m = Mesh(); return sheet(m, lambda u, v: np.c_[(u - .5) * L, .045 * (1 - np.cos((v - .5) * k)) + .006 * vn(np.c_[u, v, u * 0], 7, seed), W / k * np.sin((v - .5) * k)], 9, 11, W, L, col, lay, seed=seed)
I['bark'] = lambda: curl(.36, .2, 2.6, (.12, .08, .052)).join(curl(.25, .16, 2.1, (.2, .125, .07), 4, 'wood'), ry(.7), (.02, .012, .03))
def frond():
    m = Mesh(); q = np.random.default_rng(2)
    for s in range(3): 
        a = s * .5 - .5; d = A([math.cos(a), .12, math.sin(a)]); P = [A([-.3 * math.cos(a), .02 + .012 * s, -.3 * math.sin(a)]) + d * t * .75 + A([0, .09 * math.sin(t * pi) - .06 * t, 0]) for t in np.linspace(0, 1, 9)]; tube(m, P, np.linspace(.006, .0015, 9), 5, (.12, .12, .045), 'leaf', crease=80)
        for i in range(1, 9):
            for sd in (-1, 1): w = np.cross(d, [0, 1, 0]) * sd; blade(m, P[i], nrm(w + d * .8), .2 * (1 - i / 11), .036, .35, 5, LEAF, seed=i, flex=0)
    return m
item(frond)
def spiky(n, L, seed, h=.25, r=.004, col=(.12, .085, .05)):
    m = Mesh(); q = np.random.default_rng(int(abs(seed)))
    for i in range(n):
        a = q.uniform(0, 6.28); e = q.uniform(.15, 1.2); d = A([math.cos(a) * math.cos(e), math.sin(e), math.sin(a) * math.cos(e)]); P = [A([0, .01, 0])]
        for k in range(6): d = nrm(d + q.normal(size=3) * .28 + A([0, -.06, 0])); P.append(P[-1] + d * L / 6)
        P = A(P); P[:, 1] = np.maximum(P[:, 1], .012); rr = np.linspace(r, r * .35, 7); tube(m, P, rr, 5, col, 'bark', .1, i, flex=np.repeat(np.linspace(0, .5, 7), 6).tolist() + [0, 0] if False else .15)
        for k in range(1, 7):
            for _ in range(2): t = nrm(q.normal(size=3)); tube(m, [P[k], P[k] + t * .022, P[k] + t * .042], [r * .45, r * .25, 0], 4, (.24, .17, .1), 'bone', cap=False)
            if q.random() < .5: blade(m, P[k], nrm(q.normal(size=3) + A([0, .4, 0])), .045, .018, .3, 4, (.05, .07, .025), seed=k, flex=.5)
    return m
I['thorn'] = lambda: spiky(5, .42, 4); I['thorn_plant'] = lambda: spiky(13, .85, 7, r=.006)
def goo(seed=3, r=.035): m = Mesh(); blob(m, [r, r * .7, r * .9], (0, r * .5, 0), 3, .25, 3.2, seed, col=RES, lay='smooth', var=.35); blob(m, [r * .5, r * .4, r * .5], (r, r * .3, r * .3), 2, .2, 3, seed + 1, col=A(RES) * 1.5, lay='smooth'); return m
I['resin'] = lambda: goo().xf(None, (0, 0, .01)); I['fat'] = lambda: blob(Mesh(), [.07, .035, .05], (0, .03, 0), 3, .2, 3, 5, col=(.55, .46, .33), lay='smooth'); I['clay'] = lambda: blob(Mesh(), [.075, .05, .065], (0, .045, 0), 3, .16, 2.4, 6, col=(.2, .14, .095), lay='clay')
def clay_bank(): m = Mesh(); [blob(m, A([.16, .07, .13]) * s, (x, .02, z), 3, .2, 2.6, i, col=(.19, .135, .09), lay='clay') for i, (x, z, s) in enumerate([(0, 0, 1), (.14, .08, .7), (-.12, .1, .6), (.03, -.13, .55)])]; return m
item(clay_bank)
I['charcoal'] = lambda: (lambda m: [blob(m, [.05 * s, .025 * s, .024 * s], (x, .022, z), 2, .14, 4, i, ry(a), None, col=(.012, .011, .010), lay='char', crease=25) for i, (x, z, s, a) in enumerate([(0, 0, 1, .3), (.05, .04, .8, 1.4), (-.045, .035, .7, 2.5)])] and m)(Mesh())
def bonem(L, r, seed=2): 
    m = Mesh(); x = np.linspace(-L / 2, L / 2, 15); t = np.linspace(-1, 1, 15); tube(m, np.c_[x, r * 1.4 + .05 * L * t ** 2 * .3, .04 * L * np.sin(t * 2)], r * (.62 + .5 * np.abs(t) ** 4), 10, BONE, 'bone', .1, seed)
    for e in (-1, 1): 
        for z in (-1, 1): blob(m, [r * 1.05, r * .95, r * .85], (e * L * .485, r * 1.45, z * r * .75 + .04 * L * math.sin(e * 2)), 2, .12, 3, seed + z, col=A(BONE) * .92, lay='bone')
    return m
I['bone'] = lambda: bonem(.24, .013).join(bonem(.17, .01, 5), ry(1), (.02, 0, .06)); I['longbone'] = lambda: bonem(.85, .045)
def roll(col, lay, L=.42, r=.075, tie=CORD, seed=2, inner=None):
    m = Mesh(); t = np.linspace(.3, 1, 60) * 5.2 * 2 * pi / 2; rr = r * t / t[-1]; P = np.c_[np.cos(t) * rr, np.sin(t) * rr]; V = lambda u, v: np.c_[(v - .5) * L * (1 + .05 * np.sin(u * 60)), r + np.interp(u, np.linspace(0, 1, 60), P[:, 1]) + .003 * vn(np.c_[u * 3, v, v], 8, seed), np.interp(u, np.linspace(0, 1, 60), P[:, 0])]; sheet(m, V, 60, 8, 1.2, L, col, lay, seed=seed)
    for x in (-.1, .1): b = Mesh(); wrap(b, -.01, .01, r, tie, .0035, 3); m.join(b, rz(pi / 2), (x, r, 0))
    return m
I['hide'] = lambda: roll(HIDE, 'hide'); I['leather'] = lambda: roll(LEA, 'hide', .4, .065); I['pelt'] = lambda: roll((.15, .095, .055), 'fur', .38, .08)
def coil(col, th, r, n, seed=1): m = Mesh(); q = np.random.default_rng(int(abs(seed))); t = np.linspace(0, n * 2 * pi, n * 22); tube(m, np.c_[np.cos(t) * (r + .006 * np.sin(t * .31 + 1)), th * 1.2 + np.abs(np.sin(t * .23)) * th * 2.6, np.sin(t) * (r * .8 + .006 * np.cos(t * .27))], th, 6, col, 'cord', crease=80); b = Mesh(); wrap(b, -.012, .012, .014, col, th * .8, 4); m.join(b, rz(pi / 2), (0, th * 2.4, r * .8)); return m
I['cord'] = lambda: coil(CORD, .0034, .05, 7); I['sinew'] = lambda: coil(SIN, .0018, .035, 8, 3)
def feather_():
    m = Mesh(); x = np.linspace(-.14, .14, 13); P = np.c_[x, .006 + .02 * ((x + .14) / .28) ** 2, .014 * np.sin((x + .14) * 7)]; tube(m, P, np.linspace(.0022, .0005, 13), 5, (.5, .42, .3), 'bone', crease=80)
    for sd in (-1, 1): sheet(m, lambda u, v: np.c_[np.interp(u, np.linspace(0, 1, 13), P[:, 0]) + v * .02, np.interp(u, np.linspace(0, 1, 13), P[:, 1]) + v * .005 * np.sin(u * 23), np.interp(u, np.linspace(0, 1, 13), P[:, 2]) + sd * v * (.024 if sd > 0 else .014) * np.clip(np.sin(np.clip((u - .22) / .8, 0, 1) * pi) ** .5, 0, 1)], 26, 4, .03, .28, (.07, .05, .036), 'fur')
    return m
I['feather'] = feather_
def curved(L, r, k, col, lay='bone', flat=1, sd=9, n=14, base=None):
    m = Mesh(); a = np.linspace(0, k, n); Rr = L / k; tube(m, np.c_[Rr * np.sin(a), .5 * r + 0 * a, Rr * (1 - np.cos(a))], r * (1 - np.linspace(0, 1, n) ** 1.4) + .0004, sd, np.repeat(np.linspace(1, .55, n), sd + 1).tolist() and col, lay, .05, 3, flat=flat); return m
I['claw'] = lambda: curved(.13, .017, 1.5, (.06, .05, .042), flat=.55); I['horn'] = lambda: curved(.52, .05, .8, (.17, .13, .09)); I['giant_tooth'] = lambda: curved(.27, .032, .55, (.5, .42, .29), flat=.6)
I['plate'] = lambda: sheet(Mesh(), lambda u, v: np.c_[(u - .5) * .42 * np.sin(np.clip(v * .9 + .1, 0, 1) * pi) ** .7, .03 + .05 * (1 - (2 * u - 1) ** 2) * (1 - v) + .006 * vn(np.c_[u, v, v], 9, 3), (v - .5) * .5], 13, 15, .42, .5, (.2, .15, .1), 'bone')
def berries_(col, seed=2, leaf=LEAF, r=.009):
    m = Mesh(); q = np.random.default_rng(int(abs(seed)))
    for i in range(13): blob(m, [r, r, r], (q.normal() * .02, r + abs(q.normal()) * .014, q.normal() * .02), 1, .05, seed=i, col=A(col) * q.uniform(.7, 1.3), lay='smooth')
    for a in (0, 2, 4): blade(m, (0, .006, 0), (math.cos(a), .3, math.sin(a)), .06, .028, .6, 5, leaf, seed=a, flex=0)
    return m
I['berries'] = lambda: berries_((.55, .13, .015)); I['duskberries'] = lambda: berries_((.03, .012, .05), 4)
def root(col, lay='bark', seed=3): m = Mesh(); x = np.linspace(-.09, .09, 13); t = np.linspace(-1, 1, 13); tube(m, np.c_[x, .032 + .008 * t, .015 * np.sin(t * 3)], .034 * np.sqrt(np.clip(1.02 - t ** 2, .01, 1)) * (1 + .15 * np.sin(t * 6)), 11, col, lay, .2, seed); [tube(m, [[x0, .02, .02], [x0 + .02, .008, .06], [x0 + .05, .006, .08]], [.003, .002, .0006], 4, col, lay) for x0 in (-.05, .02, .06)]; return m
I['tuber'] = lambda: root((.19, .115, .065)); I['tuber_roast'] = lambda: root((.055, .03, .018), 'char')
def shelf():
    m = Mesh()
    for i, (y, s, a) in enumerate([(0, 1, 0), (.055, .72, .35), (-.045, .6, -.4)]): sheet(m, lambda u, v: np.c_[np.sin((u - .5) * pi + a) * v * .085 * s, y + .022 * s * (1 - v ** 2) - .012 * v, np.cos((u - .5) * pi) * v * .075 * s], 17, 7, .2, .08, (.33, .2, .1), 'clay', seed=i); sheet(m, lambda u, v: np.c_[np.sin((u - .5) * pi + a) * v * .085 * s, y - .012 * v - .012 * (1 - v ** 3), np.cos((u - .5) * pi) * v * .075 * s], 17, 5, .2, .08, (.5, .42, .3), 'smooth', seed=i)
    return m
I['shelfcap'] = shelf
def mush():
    m = Mesh(); q = np.random.default_rng(3)
    for x, z, h, r in [(0, 0, .085, .034), (.045, .02, .06, .024), (-.03, .035, .045, .018)]: tube(m, [[x, 0, z], [x + .004, h * .5, z], [x, h, z]], [r * .3, r * .2, r * .2], 8, (.6, .57, .5), 'smooth'); sheet(m, lambda u, v: np.c_[x + np.cos(u * 2 * pi) * v * r, h + r * .55 * (1 - v ** 2.4) - .1 * r * v, z + np.sin(u * 2 * pi) * v * r], 17, 8, .1, r, (.66, .63, .55), 'smooth'); sheet(m, lambda u, v: np.c_[x + np.cos(u * 2 * pi) * v * r, h - .1 * r * v + .002, z + np.sin(u * 2 * pi) * v * r], 17, 3, .2, r, (.5, .44, .36), 'thatch')
    return m
I['palecap'] = mush
def cone(): 
    m = Mesh(); blob(m, [.032, .03, .055], (0, .032, 0), 2, .03, col=(.13, .08, .045), lay='wood')
    for i in range(90): t = i / 90; z = (t - .5) * .11; r = .036 * math.sqrt(max(.03, 1 - (z / .062) ** 2)); a = i * 2.399; d = A([math.cos(a), math.sin(a), .55]); blade(m, A([math.cos(a) * r * .7, .032 + math.sin(a) * r * .7, z]), d, .021, .017, 0, 3, (.2, .125, .07), 'wood', .4, 0, i, 1.6, .7)
    return m
I['conenut'] = cone
I['bitterleaf'] = lambda: (lambda m: [blade(m, (0, .01 + i * .004, 0), (math.cos(a), .2, math.sin(a)), .13, .045, .5, 7, (.075, .1, .06), seed=i, flex=0) for i, a in enumerate((0, .5, 1.1, -.5, -1))] and m)(Mesh())
egg = lambda col: blob(Mesh(), [.085, .06, .062], (0, .06, 0), 4, .015, 3, 2, fn=lambda V: V * (1 + .12 * V[:, :1] / .085), col=col, lay='bone', var=.4); I['egg'] = lambda: egg((.42, .38, .29)); I['egg_roast'] = lambda: egg((.13, .1, .07))
meat = lambda col, lay='meat', s=1: (lambda m: blob(m, [.085 * s, .032 * s, .06 * s], (0, .032 * s, 0), 3, .2, 2.6, 4, col=col, lay=lay).join(blob(Mesh(), [.05 * s, .012 * s, .058 * s], (-.03, .052 * s, 0), 2, .3, 3, 6, col=(.5, .38, .27), lay='smooth')))(Mesh())
I['meat_raw'] = lambda: meat((.26, .045, .035)); I['meat_cooked'] = lambda: meat((.11, .05, .024)); I['meat_spoiled'] = lambda: meat((.12, .11, .055)); strip = lambda col, y=0: (lambda m: sheet(m, lambda u, v: np.c_[(u - .5) * .045 * (1 + .3 * np.sin(v * 7)), y - v * .3, .012 * np.sin(v * 9 + u * 2) + .006 * np.sin(u * 5)], 5, 12, .05, .3, col, 'meat').join(sheet(Mesh(), lambda u, v: np.c_[(u - .5) * .043 * (1 + .3 * np.sin(v * 7)), y - v * .3, .012 * np.sin(v * 9 + u * 2) + .006 * np.sin(u * 5) + .008], 5, 12, .05, .3, col, 'meat')))(Mesh())
I['meat_dried'] = lambda: (lambda m: [m.join(strip((.085, .028, .018)), rx(-pi / 2) @ rz(a), (x, .008 + i * .006, -.13)) for i, (x, a) in enumerate(((0, 0), (.04, .2), (-.035, -.25)))] and m)(Mesh()); I['meat_strip'] = lambda: strip((.27, .05, .04)); I['meat_strip_dry'] = lambda: strip((.085, .028, .018))
def fish(col):
    m = Mesh(); t = np.linspace(0, 1, 18); w = .052 * np.sin(np.clip(t * 1.05 + .05, 0, 1) * pi) ** .75 + .008; tube(m, np.c_[(t - .5) * .5, .035 + 0 * t, .01 * np.sin(t * 4)], w, 12, col, 'hide', .02, flat=.55)
    for x, y, a, L in [(.22, .035, 0, .1), (.22, .035, .9, .08), (.22, .035, -.9, .08), (.08, .07, 2.0, .08), (-.08, .03, -1.9, .09), (.09, .02, -1.7, .07)]: blade(m, (x, y, 0), (math.cos(a), math.sin(a), .1), L, .05, 0, 5, A(col) * .7, 'fur', .1, 0, 3, 1.6, .5)
    blob(m, [.007] * 3, (-.2, .05, .02), 1, 0, col=(.01, .01, .01), lay='glass'); return m
I['fish_raw'] = lambda: fish((.13, .14, .12)); I['fish_cooked'] = lambda: fish((.17, .09, .045))
I['poultice'] = lambda: (lambda m: [blade(m, (0, .012, 0), (math.cos(a), .1, math.sin(a)), .075, .05, .8, 6, (.07, .095, .05), seed=a, flex=0) for a in range(6)] and wrap(m, -.004, .03, .032, CORD, .0028, 5))(blob(Mesh(), [.035, .02, .035], (0, .018, 0), 2, .1, col=(.08, .09, .04), lay='leaf'))
def gourd_(col, cord=True, plug=None, y0=0):
    m = Mesh(); y = np.linspace(0, .27, 26); r = .012 + .078 * np.exp(-((y - .075) / .062) ** 2) + .034 * np.exp(-((y - .19) / .036) ** 2) + .006 * (y > .22); r[0] = .015; tube(m, np.c_[.012 * np.sin(y * 9), y + y0, 0 * y], r, 18, col, 'bone', .02, 4)
    if cord: wrap(m, .132 + y0, .150 + y0, .034, CORD, .0032, 4); tube(m, [[.034, .14 + y0, 0], [.09, .2 + y0, .01], [.06, .28 + y0, .02], [-.02, .3 + y0, .01], [-.05, .22 + y0, 0], [-.034, .14 + y0, 0]], .003, 5, CORD, 'cord', crease=80)
    if plug: blob(m, [.014, .02, .014], (.01, .275 + y0, 0), 2, .1, col=plug, lay='wood')
    return m
I['gourd_fruit'] = lambda: gourd_((.1, .15, .04), False).xf(rz(1.25), (.09, .085, 0)); I['gourd'] = lambda: gourd_((.33, .2, .09)); I['gourd_raw'] = lambda: gourd_((.29, .17, .075), True, WOOD); I['gourd_clean'] = lambda: gourd_((.31, .19, .085), True, BONE)
def pot(): 
    m = Mesh(); y = np.r_[np.linspace(0, .16, 16), np.linspace(.16, .02, 10)]; ro = .05 + .055 * np.sin(np.clip(np.linspace(0, .16, 16) / .16, 0, 1) * 2.3); r = np.r_[ro, np.interp(np.linspace(.16, .02, 10), np.linspace(0, .16, 16), ro) - .01]; tube(m, np.c_[0 * y, y, 0 * y], r, 22, (.2, .105, .06), 'clay', .03, 5, cap=True); return m
I['clay_pot'] = pot; I['pigment'] = lambda: (lambda m: sheet(m, lambda u, v: np.c_[np.cos(u * 6.2832) * .05 * v ** .5, .004 + .035 * v ** 2, np.sin(u * 6.2832) * .05 * v ** .5], 22, 7, .3, .05, (.3, .26, .2), 'bone').join(blob(Mesh(), [.042, .01, .042], (0, .024, 0), 3, .1, col=(.24, .038, .014), lay='clay')))(Mesh())
# tools and weapons: origin at the grip, +Y towards the head, +Z the edge
I['hand_axe'] = lambda: biface(Mesh(), .165, .098, .042, 5, FLINT, cortex=.16, base=.75, t=(0, -.05, 0), n=34); I['flint_knife'] = lambda: wrap(biface(blob(Mesh(), [.014, .062, .019], (0, -.01, 0), 2, .06, col=WOOD, lay='wood'), .15, .042, .013, 8, FLINT, base=.5, t=(0, .035, 0), pt=2.2, n=30), -.045, .05, [.013, .0165, .015], SIN, .0021, ell=1.2)
I['obsidian_knife'] = lambda: wrap(biface(blob(Mesh(), [.013, .062, .017], (0, -.01, 0), 2, .06, col=BONE, lay='bone'), .165, .044, .012, 14, OBS, base=.45, t=(0, .035, 0), pt=2, n=34), -.03, .05, [.012, .015, .014], SIN, .002, ell=1.2)
def hafted(): m = Mesh(); rod(m, -.2, .43, .0165, .019, .012, 18, 7, WOOD); biface(m, .19, .085, .038, 21, (.12, .115, .105), rot=rx(pi / 2), t=(0, .36, -.065), n=30, base=.8); blob(m, [.026, .034, .036], (0, .36, 0), 2, .12, col=A(RES) * .35, lay='smooth'); lash(m, (0, .36, 0), .029, th=.0034, turns=6, col=SIN); wrap(m, -.09, .05, .0175, LEA, .0045, lay='hide'); return m
I['hafted_axe'] = hafted
def dig(): m = Mesh(); rod(m, -.45, .5, .016, .015, .02, 18, 9, WOOD); k = Mesh(); tube(k, [[0, .48, 0], [0, .56, 0], [0, .65, .008]], [.015, .013, .004], 9, (.04, .027, .018), 'char'); m.join(k); wrap(m, -.06, .05, .0165, CORD, .003); return m
I['digging_stick'] = dig
def torch():
    m = Mesh(); rod(m, -.26, .3, .014, .016, .01, 14, 3, BARK, 'bark'); q = np.random.default_rng(3); tube(m, [[0, .26, 0], [0, .33, 0], [0, .42, 0], [0, .455, 0]], [.022, .036, .034, .016], 12, (.05, .032, .02), 'char', .25, 3, glow=.85); wrap(m, .265, .4, [.026, .037, .034], (.06, .04, .025), .0055, 7, 'char')
    for i in range(14): a = q.uniform(0, 6.28); tube(m, [[math.cos(a) * .03, .3, math.sin(a) * .03], [math.cos(a) * .042, .42, math.sin(a) * .042], [math.cos(a) * .035, .47, math.sin(a) * .035]], [.003, .003, .001], 4, (.03, .02, .014), 'char', glow=.9)
    return m
item(torch)
def drill(): m = Mesh(); k = Mesh(); sheet(k, lambda u, v: np.c_[(u - .5) * .3, .018 + 0 * u - .003 * np.exp(-((u - .7) ** 2 + (v - .5) ** 2) * 900), (v - .5) * .05], 15, 7, .05, .3, PALE, 'wood'); blob(k, [.155, .01, .027], (0, .008, 0), 2, .05, col=WOOD, lay='wood'); blob(k, [.011, .004, .011], (.06, .017, 0), 2, .1, col=(.02, .014, .01), lay='char'); k.join(lying(.006, .26, 3, .01, lay='wood', col=PALE, stubs=0), ry(.2), (0, .02, .055)); a = np.linspace(-1, 1, 15); tube(k, np.c_[a * .2, .008 + 0 * a, -.06 - .05 * (1 - a ** 2)], .0065, 7, WOOD, 'wood', .1); tube(k, [[-.195, .008, -.062], [0, .014, -.055], [.195, .008, -.062]], .0018, 4, CORD, 'cord'); return m.join(k)
I['fire_drill'] = drill
def club(): m = Mesh(); rod(m, -.22, .5, .016, .024, .02, 16, 5, WOOD, bump=.2); blob(m, [.056, .075, .052], (0, .53, 0), 4, .22, 3.4, 5, col=(.14, .09, .055), lay='wood'); [blob(m, [.022, .024, .022], A([math.cos(i * 1.9) * .045, .53 + .035 * math.sin(i * 2.7), math.sin(i * 1.9) * .045]), 2, .2, seed=i, col=(.12, .075, .045), lay='bark') for i in range(7)]; wrap(m, -.1, .06, .0175, LEA, .005, lay='hide'); return m
item(club)
def spear(tip, col=WOOD):
    m = Mesh(); rod(m, -.95, .93, .0135, .0135, .018, 26, 4, col, bump=.1, knots=3); wrap(m, -.07, .09, .0145, LEA, .0045, lay='hide'); return tip(m) or m
pt = lambda c, lay: lambda m: tube(m, [[0, .92, 0], [0, 1.0, 0], [0, 1.08, 0], [0, 1.15, 0]], [.0138, .0115, .0065, .0006], 10, c, lay, .05) and None
def head(L, W, T, c, s, lay='glass'): return lambda m: (biface(m, L, W, T, s, c, lay, n=36, pt=1.8, base=.4, t=(0, .915, 0)), blob(m, [.0165, .03, .018], (0, .93, 0), 2, .12, col=A(RES) * .35, lay='smooth'), wrap(m, .87, .955, [.0142, .017, .0175], SIN, .0022, ell=1.15)) and None
I['spear_wood'] = lambda: spear(pt(PALE, 'wood')); I['spear_hard'] = lambda: spear(pt((.035, .024, .017), 'char')); I['spear_flint'] = lambda: spear(head(.2, .055, .014, FLINT, 31)); I['spear_obsidian'] = lambda: spear(head(.23, .06, .014, OBS, 33))
def tooth_tip(m): k = Mesh(); a = np.linspace(0, .5, 14); tube(k, np.c_[.55 * (1 - np.cos(a)), .55 * np.sin(a), 0 * a], .031 * (1 - np.linspace(0, 1, 14) ** 1.5) + .0004, 11, (.5, .42, .29), 'bone', .04, flat=.6); m.join(k, ry(-pi / 2), (0, .9, 0)); blob(m, [.024, .045, .028], (0, .91, 0), 2, .1, col=A(RES) * .35, lay='smooth'); wrap(m, .83, .975, [.0145, .025, .027], SIN, .0026, ell=1.1); [tube(m, [[.014, .84, 0], [.03 + i * .006, .77, .012 * i], [.026 + i * .009, .68, .02 * i]], [.0016, .002, .003], 4, (.3, .05, .02), 'fur') for i in (-1, 0, 1)]; return None
I['spear_tooth'] = lambda: spear(tooth_tip, (.19, .12, .07))
def fork(m):
    for z in (-1, 1):
        tube(m, [[0, .84, z * .012], [0, .95, z * .024], [0, 1.15, z * .034]], [.006, .0055, .0008], 7, BONE, 'bone', .06)
        for y in (.98, 1.03, 1.08): tube(m, [[0, y, z * .026], [0, y - .022, z * .012]], [.003, .0004], 5, BONE, 'bone')
    wrap(m, .83, .92, [.017, .02, .016], CORD, .0028); return None
I['fish_spear'] = lambda: spear(fork)
def sling(): m = Mesh(); sheet(m, lambda u, v: np.c_[(u - .5) * .12, -.3 + .03 * (2 * u - 1) ** 2 + .012 * (2 * v - 1) ** 2, (v - .5) * .055 * (1 - (2 * u - 1) ** 2 * .7)], 11, 6, .12, .055, LEA, 'hide'); [tube(m, [[s * .058, -.27, 0], [s * .04, -.15, .01], [s * .012, 0, 0], [s * .01, .05, .01]], .0028, 5, CORD, 'cord', crease=80) for s in (-1, 1)]; return m
item(sling)
def bow(): m = Mesh(); t = np.linspace(-1, 1, 33); y = t * .68; z = .05 - .16 * t ** 2 + .05 * np.maximum(0, np.abs(t) - .85) * 3; tube(m, np.c_[0 * t, y, z - .05], .0145 * (1 - .55 * np.abs(t) ** 1.6), 9, (.2, .12, .06), 'wood', .06, flat=1.25); tube(m, [[0, -.665, -.145], [0, 0, -.147], [0, .665, -.145]], .0014, 4, SIN, 'cord'); wrap(m, -.06, .06, .0155, LEA, .0045, lay='hide'); [wrap(m, s * .3 - .02, s * .3 + .02, .0128, SIN, .002) for s in ()]; return m
item(bow)
def arrow(tipc, lay, stone):
    m = Mesh(); rod(m, -.62, .07, .0042, .0042, .003, 10, 3, PALE, seg=7, knots=0)
    if stone: biface(m, .055, .022, .006, 5, tipc, lay, sub=3, n=18, t=(0, .055, 0)); wrap(m, .045, .075, .0046, SIN, .0013)
    else: tube(m, [[0, .065, 0], [0, .09, 0], [0, .115, 0]], [.0043, .003, .0003], 7, tipc, lay)
    for i in range(3): a = i * 2.094; sheet(m, lambda u, v: np.c_[np.cos(a) * (.004 + v * .014 * np.sin(np.clip(u * 1.15, 0, 1) * pi) ** .6), -.6 + u * .12 - v * .012, np.sin(a) * (.004 + v * .014 * np.sin(np.clip(u * 1.15, 0, 1) * pi) ** .6)], 12, 3, .02, .12, (.09, .065, .045), 'fur')
    wrap(m, -.485, -.47, .0046, SIN, .0011); return m
I['arrow_wood'] = lambda: arrow((.05, .034, .022), 'char', 0); I['arrow_flint'] = lambda: arrow(FLINT, 'glass', 1); I['arrow_obsidian'] = lambda: arrow(OBS, 'glass', 1)
def bolas(): m = Mesh(); [(pebble(m, (math.sin(a) * .06, -.4 + .05 * i, math.cos(a) * .06), .034, i + 4, sq=.95, sub=3), wrap(m, 0, 0.001, .001, CORD, .001, 3), tube(m, [[0, .02, 0], [math.sin(a) * .02, -.18, math.cos(a) * .02], [math.sin(a) * .055, -.37 + .05 * i, math.cos(a) * .055]], .003, 5, CORD, 'cord', crease=80)) for i, a in enumerate((0, 2.1, 4.2))]; blob(m, [.013, .016, .013], (0, .02, 0), 2, .1, col=CORD, lay='cord'); return m
item(bolas)
I['hide_wrap'] = lambda: roll(LEA, 'hide', .46, .07, SIN, 7); I['fur_mantle'] = lambda: roll((.17, .11, .065), 'fur', .5, .1, SIN, 8); I['wading_leggings'] = lambda: roll((.14, .08, .045), 'hide', .4, .055, SIN, 9); I['scent_mud'] = lambda: I['pigment']().join(blob(Mesh(), [.043, .014, .043], (0, .026, 0), 3, .14, col=(.09, .075, .045), lay='clay'))
def charm(o, M=None, t=(0, 0, 0)): m = coil(CORD, .0018, .06, 2, 5); return m.join(o, M, t)
I['charm_claw'] = lambda: charm(I['claw'](), ry(1), (-.03, .008, .05)); I['charm_tooth'] = lambda: charm(I['giant_tooth'](), ry(.6), (-.1, .008, .05)); I['charm_bone'] = lambda: charm(sheet(Mesh(), lambda u, v: np.c_[(u - .5) * .035, .01 + .003 * np.sin(v * 20), .05 + v * .07], 5, 14, .035, .07, BONE, 'bone'))
# plants on the ground
def tuft(n, L, W, col, seed, lean=(.5, 1.25), droop=.8, lay='leaf', spread=.05, nseg=7):
    m = Mesh(); q = np.random.default_rng(int(abs(seed)))
    for i in range(n): a = q.uniform(0, 6.28); e = q.uniform(*lean); s = spread * math.sqrt(q.random()); blade(m, (math.cos(a) * s, -.01, math.sin(a) * s), (math.cos(a) * math.cos(e), math.sin(e), math.sin(a) * math.cos(e)), L * q.uniform(.6, 1.1), W * q.uniform(.7, 1.2), droop * q.uniform(.5, 1.2), nseg, A(col) * q.uniform(.7, 1.35), lay, seed=i)
    return m
I['fiber_plant'] = lambda: tuft(38, .62, .02, (.075, .1, .032), 3); I['tuber_plant'] = lambda: tuft(12, .3, .075, (.05, .095, .025), 5, (.3, 1.1), .9); I['bitterleaf_plant'] = lambda: tuft(20, .26, .05, (.085, .11, .068), 7, (.2, 1.3), .7)
def bush(col, seed, r=.011, h=.55):
    m = Mesh(); q = np.random.default_rng(int(abs(seed)))
    for i in range(9):
        a = q.uniform(0, 6.28); d = A([math.cos(a) * .6, 1, math.sin(a) * .6]); P = [A([0, 0, 0.])]
        for k in range(6): d = nrm(d + q.normal(size=3) * .22); P.append(P[-1] + d * h / 6)
        tube(m, P, np.linspace(.006, .0015, 7), 5, (.09, .06, .04), 'bark', flex=.35)
        for k in range(2, 7):
            for _ in range(4): t = nrm(q.normal(size=3) + A([0, .3, 0])); blade(m, P[k], t, .085, .042, .5, 5, A((.05, .085, .024)) * q.uniform(.7, 1.3), seed=k, flex=.8)
            if k > 2 and q.random() < .75: 
                for _ in range(5): blob(m, [r] * 3, P[k] + q.normal(size=3) * .016 + A([0, -.018, 0]), 0, .0, col=A(col) * q.uniform(.7, 1.25), lay='smooth', flex=.5)
    return m
I['berry_plant'] = lambda: bush((.55, .13, .015), 4); I['dusk_plant'] = lambda: bush((.03, .012, .05), 6, .01, .42)
def gplant(): m = tuft(9, .24, .14, (.05, .085, .025), 9, (.15, .8), .5); t = np.linspace(0, 5, 30); tube(m, np.c_[t * .13 - .3, .012 + .01 * np.sin(t * 5), .1 * np.sin(t * 1.7)], .004, 5, (.09, .1, .04), 'leaf'); m.join(I['gourd_fruit'](), ry(.4), (.12, 0, .1)); m.join(I['gourd_fruit'](), ry(2.6), (-.16, 0, .06), .8); return m
I['gourd_plant'] = gplant
# camp
def logs(m, n, r, L, h, seed, glow=1, col=(.028, .02, .015)):
    q = np.random.default_rng(int(abs(seed)))
    for i in range(n): a = i / n * 2 * pi + q.uniform(-.2, .2); b = A([math.cos(a) * L, .03, math.sin(a) * L]); t = A([-math.cos(a) * L * .06, h, -math.sin(a) * L * .06]); k = Mesh(); P = A([b + (t - b) * s for s in np.linspace(0, 1, 10)]); g = np.repeat(np.clip(np.linspace(-.35, 1.3, 10), 0, 1), 10) * glow; tube(k, P, r * q.uniform(.75, 1.2), 9, np.repeat(np.linspace(1, 0, 10)[:, None] ** 2, 10, 0) * A(BARK) + np.repeat(1 - np.linspace(1, 0, 10)[:, None] ** 2, 10, 0) * A(col), 'char', .16, i, cap=False, glow=g); m.join(k)
def campfire():
    m = Mesh(); q = np.random.default_rng(5); sheet(m, lambda u, v: np.c_[np.cos(u * 6.2832) * v * .46, .035 * (1 - v ** 2) + .012 * vn(np.c_[np.cos(u * 6.28) * v, np.sin(u * 6.28) * v, v * 0], 9, 2), np.sin(u * 6.2832) * v * .46], 25, 9, 1.4, .46, (.10, .095, .09), 'char', glow=0.35)
    for i in range(11): a = i / 11 * 6.2832 + q.uniform(-.08, .08); r = q.uniform(.085, .125); pebble(m, (math.cos(a) * .5, r * .5, math.sin(a) * .5), r, i + 20, (.13, .12, .11), sq=.8, sub=3)
    for i in range(16): a = q.uniform(0, 6.28); s = .26 * math.sqrt(q.random()); blob(m, A([.045, .024, .028]) * q.uniform(.6, 1.2), (math.cos(a) * s, .05, math.sin(a) * s), 2, .18, 4, i, ry(q.uniform(0, 3)), None, col=(.02, .016, .013), lay='char', crease=26, glow=1)
    logs(m, 6, .036, .36, .3, 6); return m
def signal():
    m = Mesh(); q = np.random.default_rng(6)
    for k in range(4):
        for s in (-1, 1): a = (.55 * s, .13 + k * .22, -.85) if k % 2 == 0 else (-.85, .13 + k * .22, .55 * s); b = (a[0], a[1], .85) if k % 2 == 0 else (.85, a[1], a[2]); pole(m, a, b, .1, .09, k * 2 + s + 9, stubs=1)
    logs(m, 9, .035, .5, 1.45, 8); [blob(m, [.1, .06, .08], (q.normal() * .25, .1, q.normal() * .25), 2, .2, 3, i, col=(.02, .016, .013), lay='char', glow=1) for i in range(10)]; return m
def thatch(m, a, b, down, L, n, seed, rows, col=(.14, .105, .05)):  # overlapping fronds on a slope from ridge a-b, going 'down'
    q = np.random.default_rng(int(abs(seed))); a = A(a, float); b = A(b, float); down = A(down, float); dl = np.linalg.norm(down); dd = down / dl; N = nrm(np.cross(b - a, dd)); N = N if N[1] > 0 else -N
    for r in range(rows - 1, -1, -1):
        for i in range(n): t = (i + q.uniform(-.3, .3) + .5) / n; p = a + (b - a) * t + down * (r / rows) + N * (.035 + .02 * q.random()); d = nrm(dd + (b - a) / np.linalg.norm(b - a) * q.uniform(-.22, .22) + N * .05); g = q.random(); blade(m, p, d, L * q.uniform(.8, 1.15), .15 * q.uniform(.7, 1.2), .06, 6, A(col) * q.uniform(.65, 1.25) * (1 - .45 * g) + A((.05, .075, .025)) * .55 * g, 'thatch', .22, 0, i + r * 40, 1.1, .5)
def lean_to():
    m = Mesh(); [(pole(m, (x, -.15, .75), (x * .98, 1.62, .72), .036, .03, i + 3), pole(m, (x * .98, 1.52, .78), (x * 1.04, -.05, -1.25), .034, .028, i + 6)) for i, x in enumerate((-1.25, 1.25))]; pole(m, (-1.45, 1.55, .74), (1.45, 1.58, .74), .034, .028, 12)
    [pole(m, (x, 1.5, .72), (x * 1.02, -.02, -1.22), .022, .016, i + 20, stubs=1) for i, x in enumerate(np.linspace(-.85, .85, 5))]; [pole(m, (-1.35, 1.55 - 1.5 * t, .74 - 1.95 * t), (1.35, 1.55 - 1.5 * t, .74 - 1.95 * t), .015, .012, i + 30, stubs=0) for i, t in enumerate((.3, .6, .88))]; [lash(m, (x * .99, 1.55, .74), .045, (1, 0, 0), 6, .007, seed=i) for i, x in enumerate((-1.25, 1.25))]; thatch(m, (-1.38, 1.62, .80), (1.38, 1.62, .80), (0, -1.5, -1.95), .62, 17, 4, 7); q = np.random.default_rng(1); [blade(m, (q.uniform(-1.1, 1.1), .03 + .02 * q.random(), q.uniform(-.7, .4)), (q.normal(), .02, q.normal()), .5, .12, .02, 5, (.12, .095, .045), 'thatch', .1, 0, i) for i in range(46)]; return m
def tent():
    m = Mesh(); top = 1.95; [(pole(m, (-1.35, -.1, z), (.14, top + .28, z * .96), .034, .026, i + 2, stubs=1), pole(m, (1.35, -.1, z), (-.14, top + .28, z * .96), .034, .026, i + 9, stubs=1), lash(m, (0, top, z * .96), .055, (0, 0, 1), 6, .007, seed=i)) for i, z in enumerate((-1.7, 0, 1.7))]; pole(m, (0, top + .03, -1.95), (0, top + .02, 1.95), .034, .028, 20, stubs=1)
    for s in (-1, 1): f = lambda u, v: np.c_[s * (.03 + 1.36 * v), top + .07 - (top + .02) * v - .10 * np.sin(v * pi) * (.5 + .5 * np.cos((u - .5) * 4 * pi)) + .018 * vn(np.c_[u * 3, v * 2, u], 7, 3 + s), (u - .5) * 3.55 + .05 * np.sin(v * 9 + s)]; sheet(m, f, 37, 17, 3.5, 2.3, (.21, .125, .072), 'hide', seed=s + 4); [tube(m, f(np.full(12, u), np.linspace(.02, .98, 12)) + A([s * .008, .008, 0]), .0045, 5, SIN, 'cord', crease=80) for u in (.27, .52, .76)]; [pebble(m, (s * 1.45, .06, z), .13, int(z * 7) + 30 + s, sub=2) for z in np.linspace(-1.5, 1.5, 6)]
    sheet(m, lambda u, v: np.c_[(u - .5) * 2.6 * v, top - (top - .02) * v + 0 * u, -1.72 - .1 * np.sin(u * pi) * v + .02 * np.sin(u * 14)], 17, 11, 2, 1.9, (.19, .11, .062), 'hide', seed=8); q = np.random.default_rng(1); sheet(m, lambda u, v: np.c_[(u - .5) * 1.3, .05 + .025 * vn(np.c_[u, v, u], 9, 2), (v - .5) * 2.2 - .3], 13, 17, 1.3, 2.2, (.16, .1, .06), 'fur'); return m
def barricade():
    m = Mesh(); q = np.random.default_rng(8)
    for i in range(9): x = -1.3 + i * .325; s = 1 if i % 2 else -1; pole(m, (x + q.uniform(-.1, .1), -.12, .34 * s), (x + q.uniform(-.25, .25), 1.15 + q.uniform(-.1, .15), -.42 * s), .026, .012, i + 40, stubs=2)
    pole(m, (-1.5, .55, 0), (1.5, .6, .02), .03, .022, 60); [lash(m, (x, .57, 0), .045, (1, 0, 0), 4, .006, seed=i) for i, x in enumerate((-1, 0, 1))]; [m.join(spiky(7, .7, i + 11, r=.0065), rx(q.uniform(-.5, .5)) @ ry(q.uniform(0, 6)), (x, .12 + .25 * (i % 2), q.uniform(-.15, .15))) for i, x in enumerate(np.linspace(-1.25, 1.25, 9))]; return m
def rack():
    m = Mesh(); [(pole(m, (x, -.1, -.4), (x, 1.5, .08), .024, .018, i + 2, stubs=1), pole(m, (x, -.1, .4), (x, 1.5, -.08), .024, .018, i + 5, stubs=1), lash(m, (x, 1.33, 0), .034, (1, 0, 0), 5, .006, seed=i)) for i, x in enumerate((-.9, .9))]; [pole(m, (-1.1, y, z), (1.1, y + .02, z), .017, .013, i + 9, stubs=1) for i, (y, z) in enumerate(((1.36, 0), (.75, .19), (.75, -.19)))]; return m
def frame():
    m = Mesh(); [pole(m, (x, -.12, 0), (x * 1.02, 1.85, .02), .03, .023, i + 2, stubs=2) for i, x in enumerate((-.78, .78))]; [pole(m, (-.98, y, .03), (.98, y + .02, .03), .025, .019, i + 6, stubs=1) for i, y in enumerate((.22, 1.68))]; [lash(m, (x, y, .02), .04, (1, 0, 0), 5, .006, seed=int(y * 3 + x)) for x in (-.78, .78) for y in (.23, 1.69)]; [pole(m, (x, 1.3, 0), (x * 1.1, -.1, -.75), .022, .017, i + 14, stubs=0) for i, x in enumerate((-.78, .78))]; return m
def stretched():
    m = Mesh(); ed = lambda u, v: .84 + .10 * np.cos(np.arctan2(v - .5, u - .5) * 8); f = lambda u, v: np.c_[(u - .5) * 1.16 * ed(u, v), (v - .5) * 1.12 * ed(u, v), .03 + .035 * np.sin(u * pi) * np.sin(v * pi) + .008 * vn(np.c_[u, v, v], 8, 2)]; sheet(m, f, 25, 25, 1.1, 1.1, (.36, .22, .14), 'hide'); q = np.random.default_rng(2)
    for i in range(20): a = i / 20 * 2 * pi; c = A([math.cos(a), math.sin(a)]); c = c / max(abs(c)); p = f(A([.5 + c[0] * .49]), A([.5 + c[1] * .49]))[0]; tube(m, [p, [c[0] * .78, c[1] * .73, .03]], .003, 4, CORD, 'cord')
    return m
def snare(): m = Mesh(); a = np.linspace(0, 1.45, 14); tube(m, np.c_[-.35 + .55 * np.sin(a) * .9, .95 * np.sin(a * 1.05), 0 * a], np.linspace(.016, .006, 14), 7, BARK, 'bark', .1); t = np.linspace(0, 2 * pi, 24); tube(m, np.c_[.19 + .13 * np.sin(t), .17 - .13 * np.cos(t), .02 * np.sin(t)], .0024, 5, CORD, 'cord'); tube(m, [[.17, .94, 0], [.2, .6, 0], [.19, .3, 0]], .0024, 5, CORD, 'cord'); [pole(m, (.19 + s * .17, -.1, 0), (.19 + s * .16, .3, 0), .012, .009, s + 4, stubs=1) for s in (-1, 1)]; return m
def raft():
    m = Mesh(); q = np.random.default_rng(4); [pole(m, (x, .02 + q.uniform(-.02, .02), -1.65 + q.uniform(-.12, .12)), (x + .02, .02, 1.65 + q.uniform(-.12, .12)), .135, .12, i + 3, stubs=2, seg=12) for i, x in enumerate(np.linspace(-1.05, 1.05, 9))]; [pole(m, (-1.25, .17, z), (1.25, .18, z), .045, .04, i + 20, stubs=1) for i, z in enumerate((-1.15, 0, 1.15))]
    for z in (-1.15, 0, 1.15): 
        for x in np.linspace(-1.05, 1.05, 9): b = Mesh(); wrap(b, -.03, .03, .075, CORD, .008, 4, seed=int(x * 9)); m.join(b, rz(pi / 2) @ rx(.6), (x, .15, z))
    return m
def cairn():
    m = Mesh(); q = np.random.default_rng(9); y = 0
    for i in range(7): r = .36 - i * .042; pebble(m, (q.uniform(-.04, .04), y + r * .33, q.uniform(-.04, .04)), r, i + 60, (.15, .145, .13), sq=.36 + .02 * i, sub=3, nsc=3); y += r * .64
    k = len(m.P); hand = [(0, 0, .034), (-.034, .034, .012), (-.016, .056, .011), (.004, .06, .011), (.023, .052, .010), (.043, .012, .011)]; [blob(m, [r, r * 1.5 if i else r, .004], (x, .30 + yy, .272), 2, .05, col=(.25, .035, .014), lay='clay') for i, (x, yy, r) in enumerate(hand)]
    for i in range(9): a = i * .7 + q.uniform(-.2, .2); pebble(m, (math.cos(a) * q.uniform(.42, .62), .05, math.sin(a) * q.uniform(.42, .62)), q.uniform(.06, .12), i + 80, (.15, .145, .13), sub=2)
    m.join(I['spear_wood'](), rz(.42) @ rx(.12), (.42, .78, -.18), .92); m.join(I['bone'](), ry(.8), (.35, .02, .5)); return m
for n, f in dict(campfire=campfire, signal_fire=signal, lean_to=lean_to, hide_tent=tent, thorn_barricade=barricade, drying_rack=rack, tanning_frame=frame, snare=snare, raft=raft, cairn=cairn).items(): I['s_' + n] = f
I['hide_stretched'] = stretched; skew = lambda c: lying(.006, .62, 3, .01, lay='wood', col=PALE, stubs=0).xf(rz(-1.05), (.0, .25, 0)).join(meat(c, s=.95), rz(-1.05), (-.10, .40, 0)).join(meat(c, s=.7), rz(-1.05), (-.05, .30, 0)); I['skewer'] = lambda: skew((.26, .045, .035)); I['skewer_done'] = lambda: skew((.10, .045, .022))
I['catch'] = lambda: blob(blob(Mesh(), [.2, .075, .075], (0, .07, 0), 3, .1, col=(.16, .12, .07), lay='fur'), [.06, .04, .035], (.24, .05, .03), 2, .1, col=(.18, .13, .075), lay='fur')
def pack(): m = Mesh(); blob(m, [.23, .19, .16], (0, .17, 0), 4, .1, 3, 4, col=(.2, .12, .068), lay='hide'); [wrap(m.join(Mesh()), 0, 0, .001, CORD, .001, 3) for _ in ()]; b = Mesh(); wrap(b, -.02, .02, .165, CORD, .007, 3); m.join(b, rz(pi / 2), (-.08, .17, 0)).join(b, rz(pi / 2), (.09, .17, 0)); m.join(roll((.15, .095, .055), 'fur', .44, .06), None, (0, .31, 0)); return m
item(pack)
def build_meshes():
    blob_, meta = bytearray(), {}; tot = 0
    for n, f in sorted(I.items()):
        try: m = f(); w, i = bake(m, .85 if n.startswith('s_') else 1, n.startswith('s_') and n != 's_raft')
        except Exception as e: print('FAIL', n, repr(e)); raise
        v = len(blob_); blob_ += w.tobytes(); ib = (i.astype('<u2') if len(w) <= 65535 else i.astype('<u4')).tobytes(); k = len(blob_); blob_ += ib + b'\0' * (-len(ib) % 4); meta[n] = dict(v=v, nv=len(w), i=k, ni=len(i)); tot += len(i) // 3
    open(OUT + 'items.bin', 'wb').write(blob_); json.dump(dict(stride=32, meshes=meta), open(OUT + 'items.json', 'w'), separators=(',', ':')); print(len(meta), 'meshes', tot, 'tris', round(len(blob_) / 1e6, 2), 'MB', {k: v['ni'] // 3 for k, v in meta.items() if v['ni'] > 24000})
# ---------------------------------------------------------------- detail textures (tileable, 256 px = 0.25 m): rg normal, b albedo/height, a = .5 + .5 * roughness
def spec(n, beta, seed, su=1, sv=1, lo=0, hi=1e9): r = np.random.default_rng(int(abs(seed))); f = np.fft.fft2(r.normal(size=(n, n))); fy, fx = np.meshgrid(np.fft.fftfreq(n) * n, np.fft.fftfreq(n) * n, indexing='ij'); k = np.hypot(fx * su, fy * sv); w = np.where((k > lo) & (k < hi), np.maximum(k, 1) ** -beta, 0); x = np.fft.ifft2(f * w).real; return (x - x.mean()) / x.std()
def cells(n, k, seed): 
    r = np.random.default_rng(int(abs(seed))); P = r.random((k, 2)) * n; y, x = np.mgrid[0:n, 0:n]; d = []
    for p in P: dx = np.abs(x - p[0]); dy = np.abs(y - p[1]); d.append(np.hypot(np.minimum(dx, n - dx), np.minimum(dy, n - dy)))
    d = np.sort(np.array(d), 0); return d[0], d[min(1, k - 1)]
def textures():
    n = 256; y, x = np.mgrid[0:n, 0:n] / n; u01 = lambda h: np.clip(.5 + h * .2, 0, 1); L = []
    def lay(h, s, alb, rough): gx = np.roll(h, -1, 1) - np.roll(h, 1, 1); gy = np.roll(h, -1, 0) - np.roll(h, 1, 0); L.append(np.stack([np.clip(.5 - gx * s, 0, 1), np.clip(.5 - gy * s, 0, 1), np.clip(alb, 0, 1), .5 + .5 * np.clip(np.broadcast_to(np.asarray(rough, float), h.shape), .03, 1)], -1))
    z = spec(n, 1.6, 1); f = spec(n, 1.1, 2); lay(z * .3, .3, .5 + .04 * z, .32 + .05 * z)
    b = spec(n, 1.25, 3, 1, .22); b2 = -np.abs(b) + .3 * spec(n, .9, 4, 1, .5); lay(b2, .32, .5 + .17 * b2 + .05 * f, .93)
    w = spec(n, .95, 5, .8, .05); lay(w, .12, .5 + .085 * w + .05 * spec(n, 1.6, 6, 1, .2), .72 - .05 * w)
    s = spec(n, 1.15, 7); pit = -np.clip(spec(n, .5, 8) - 1.5, 0, 2); lay(s * .7 + pit, .22, .5 + .09 * f + .06 * s + .15 * pit, .82)
    g = sum(np.sin(cells(n, 1, q)[0] * .42 + q) * np.exp(-cells(n, 1, q)[0] / 60) for q in range(9, 15)); lay(g, .05, .5 + .05 * z + .04 * f, .19 + .03 * f)
    t = np.sin(2 * pi * (x * 14 + y * 26)); t2 = np.sign(t) * np.abs(t) ** .7 + .3 * spec(n, .7, 15, 1, 1); lay(t2, .3, .5 + .16 * t2, .9)
    a, c = cells(n, 260, 16); wr = np.clip((c - a) / 5, 0, 1) + .25 * f + .3 * spec(n, 1.7, 17); lay(wr, .3, .5 + .09 * (wr - 1) + .07 * z, .74)
    h = spec(n, .9, 18, .9, .13) + .7 * spec(n, 1.7, 19, 1, .5); lay(h, .42, .5 + .15 * h, .96)
    p = spec(n, 1.1, 20, 1, .15); lay(p * .5 - np.clip(spec(n, .4, 21) - 1.8, 0, 1), .13, .5 + .07 * p + .05 * z, .5)
    v = -np.abs(np.sin(2 * pi * (y * 12 + np.abs(((x * 4) % 1) - .5) * 3))) ** 6 + .2 * f; lay(v, .18, .5 + .08 * v + .05 * z, .5)
    m = spec(n, 1.0, 22, 1, .14); ft = np.clip(spec(n, 1.7, 23, 1, .3) - 1, 0, 1); lay(m, .16, .46 + .10 * m + .5 * ft, .34)
    a, c = cells(n, 70, 24); k = np.clip((c - a) / 4, 0, 1); lay(k * 1.4 + .3 * f, .4, .28 + .24 * k + .09 * f, .93)
    lay(z * .8 + .2 * f + .5 * spec(n, 1.6, 25, .3, 1), .24, .5 + .08 * z + .04 * f, .86)
    h = spec(n, .8, 26, .7, .03) + .4 * spec(n, 1, 27, 1, .2); lay(h, .34, .5 + .15 * h, .85)
    Image.fromarray((np.concatenate(L, 0) * 255 + .5).astype(np.uint8)).save(OUT + 'detail.png', optimize=True); print('detail', len(L))
    N = 128; q = []; Y, X = np.mgrid[-1:1:N * 1j, -1:1:N * 1j]
    for i in range(4): e = spec(N, 1.55, 30 + i) ; r = np.hypot(X, Y) + .13 * e; q.append(np.clip(1 - r, 0, 1) ** 1.1 * np.clip(.72 + .33 * spec(N, 1.25, 40 + i), 0, 1.4))
    S = np.block([[q[0], q[1]], [q[2], q[3]]]); Image.fromarray((np.clip(S, 0, 1) * 255).astype(np.uint8)).convert('RGB').save(OUT + 'smoke.webp', quality=88)
# ---------------------------------------------------------------- flame: 2D buoyant combustion, 64 frame loop
@nb.njit(parallel=True, cache=True, fastmath=True)
def adv(q, u, v, dt, k):
    H, W = q.shape; o = np.empty_like(q)
    for j in nb.prange(H):
        for i in range(W):
            x = min(max(i - u[j, i] * dt, 0), W - 1.001); y = min(max(j - v[j, i] * dt, 0), H - 1.001); a = int(x); b = int(y); f = x - a; g = y - b; o[j, i] = ((q[b, a] * (1 - f) + q[b, a + 1] * f) * (1 - g) + (q[b + 1, a] * (1 - f) + q[b + 1, a + 1] * f) * g) * k
    return o
@nb.njit(cache=True, fastmath=True)
def proj(u, v, p, it):
    H, W = u.shape; d = np.zeros((H, W))
    for j in range(1, H - 1):
        for i in range(1, W - 1): d[j, i] = .5 * (u[j, i + 1] - u[j, i - 1] + v[j + 1, i] - v[j - 1, i])
    for _ in range(it):
        for c in range(2):
            for j in range(1, H - 1):
                for i in range(1 + (j + c) % 2, W - 1, 2): p[j, i] += 1.72 * ((p[j, i - 1] + p[j, i + 1] + p[j - 1, i] + p[j + 1, i] - d[j, i]) * .25 - p[j, i])
        p[0, :] = p[1, :]
    for j in range(1, H - 1):
        for i in range(1, W - 1): u[j, i] -= .5 * (p[j, i + 1] - p[j, i - 1]); v[j, i] -= .5 * (p[j + 1, i] - p[j - 1, i])
def flame():
    W, H = 96, 192; u = np.zeros((H, W)); v = np.zeros((H, W)); T = np.zeros((H, W)); S = np.zeros((H, W)); p = np.zeros((H, W)); y, x = np.mgrid[0:H, 0:W].astype(float); fr = []; r = np.random.default_rng(5); ph = r.uniform(0, 6.28, 12); t = 0
    for f in range(40 + 16 + 64):
        for s in range(3):
            t += 1; dt = 1.; src = np.zeros((H, W)); 
            for k in range(6): cx = W / 2 + (k - 2.5) * 9.2 + 4 * math.sin(t * .05 + ph[k]); a = .55 + .45 * math.sin(t * (.09 + .02 * k) + ph[k + 6]); src += a * np.exp(-((x - cx) / 5.2) ** 2 - ((y - 7) / 5) ** 2)
            T = np.maximum(T, np.minimum(src * 1.15, 1.25)); S = np.clip(S + .022 * T * (T > .15), 0, 1); v += .165 * T * dt; w = np.gradient(v, axis=1) - np.gradient(u, axis=0); gy, gx = np.gradient(np.abs(w)); l = np.hypot(gx, gy) + 1e-5; u += .24 * gy / l * w; v -= .24 * gx / l * w; u -= .0035 * (x - W / 2) * np.exp(-y / 60) ; e = np.clip(np.minimum(x, W - 1 - x) / 8, 0, 1); u *= .992 * e; v *= .992 * np.clip(.15 + e, 0, 1); proj(u, v, p, 26); u, v = adv(u, u, v, dt, 1), adv(v, u, v, dt, 1); T = adv(T, u, v, dt, 1.); T = np.maximum(0, T - .0118 - .021 * T ** 3 - .012 * (y / H) * T); S = adv(S, u, v, dt, .972)
        if f >= 40: fr.append((T.copy(), S.copy()))
    A0 = np.array([[a, b] for a, b in fr]); F = A0[16:].copy()
    for i in range(16): k = (i + 1) / 17; k = k * k * (3 - 2 * k); F[48 + i] = F[48 + i] * (1 - k) + A0[i] * k
    e = np.clip(np.minimum(x, W - 1 - x) / 14, 0, 1) * np.clip((H - 1 - y) / 26, 0, 1) * np.clip(y / 5 + .3, 0, 1); R_ = np.clip((F[:, 0] - .06) * 1.12, 0, 1) * e; G_ = np.clip(F[:, 1] * 1.5, 0, 1) * e; at = np.zeros((8 * H, 8 * W, 3), np.uint8)
    for i in range(64): j, k = divmod(i, 8); at[j * H:(j + 1) * H, k * W:(k + 1) * W, 0] = (R_[i][::-1] * 255); at[j * H:(j + 1) * H, k * W:(k + 1) * W, 1] = (G_[i][::-1] * 255)
    Image.fromarray(at).save(OUT + 'flame.webp', quality=90); print('flame', at.shape, 'max', R_.max(), 'mean height', (R_.max(2) > .15).sum(1).mean()); Image.fromarray(at[:H * 2]).save('shots/survival/flame.png')
os.makedirs(OUT, exist_ok=True); a = sys.argv[1:] or ['tex', 'flame', 'mesh']
if 'tex' in a: textures()
if 'flame' in a: flame()
if 'mesh' in a: build_meshes()
