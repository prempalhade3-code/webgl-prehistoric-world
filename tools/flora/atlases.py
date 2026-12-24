"""The three leaf atlases: layout + species clusters. python tools/flora/atlases.py [trees|ferns|ground] [--cells a,b] [--quick]"""
import numpy as np, sys, os, time, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from core import *
from leafkit import *
V = lambda *a: np.array(a, float)
# name: (x,y,w,h, box metres x0,x1,y0,y1). Card base = bottom centre (y=0), tip = top.
TREES = {
 'kapok_a': (0, 0, 512, 512, -.72, .72, -.02, 1.42), 'kapok_b': (512, 0, 512, 512, -2., 2., -.05, 3.95), 'fig_a': (1024, 0, 512, 512, -.6, .6, -.02, 1.18), 'fig_b': (1536, 0, 512, 512, -1.7, 1.7, -.05, 3.35),
 'broad_a': (0, 512, 512, 512, -.6, .6, -.02, 1.18), 'broad_b': (512, 512, 512, 512, -1.7, 1.7, -.05, 3.35), 'ginkgo_a': (1024, 512, 512, 512, -.6, .6, -.02, 1.18), 'ginkgo_b': (1536, 512, 512, 512, -1.6, 1.6, -.05, 3.15),
 'under_a': (0, 1024, 512, 512, -.55, .55, -.02, 1.08), 'under_b': (512, 1024, 512, 512, -1.2, 1.2, -.03, 2.37), 'redwood_a': (1024, 1024, 512, 512, -.5, .5, -.02, .98), 'redwood_b': (1536, 1024, 512, 512, -1.3, 1.3, -.03, 2.57),
 'arauc_a': (0, 1536, 256, 512, -.3, .3, -.01, 1.19), 'arauc_b': (256, 1536, 256, 512, -.75, .75, -.02, 2.98), 'twig': (512, 1536, 512, 512, -.7, .7, -.01, 1.39),
 'moss': (1024, 1536, 256, 512, -.3, .3, -.0, 1.2), 'vine': (1280, 1536, 256, 512, -.34, .34, -.0, 1.36), 'epi': (1536, 1536, 512, 512, -.62, .62, -.02, 1.22),
}
FERNS = {
 'treefern': (0, 0, 512, 1408, -.62, .62, 0, 3.41), 'cycad': (512, 0, 288, 1152, -.2, .2, 0, 1.6), 'palm': (800, 0, 384, 1408, -.55, .55, 0, 4.03), 'swordfern': (1184, 0, 160, 1024, -.075, .075, 0, .96), 'treefern_dead': (1344, 0, 224, 1024, -.45, .45, 0, 3.4),
 'gunnera': (1568, 0, 480, 480, -.9, .9, -.75, 1.05), 'fan': (1568, 480, 480, 480, -.75, .75, -.55, .95), 'elephant': (1568, 960, 480, 576, -.42, .42, -.18, .83),
 'horsetail': (1184, 1024, 384, 512, -.36, .36, 0, .96), 'bracken': (0, 1408, 640, 640, -.5, .5, 0, 1.0), 'horsetail_top': (640, 1408, 256, 640, -.2, .2, 0, 1.0), 'treefern_b': (896, 1408, 288, 640, -.62, .62, 0, 2.76),
 'fiddle': (1184, 1536, 256, 512, -.16, .16, 0, .64), 'fernclump': (1440, 1536, 608, 512, -.75, .75, 0, 1.26),
}
GROUND = {
 'shrub1_a': (0, 0, 512, 512, -.34, .34, 0, .68), 'shrub1_b': (512, 0, 512, 512, -.65, .65, 0, 1.3), 'shrub2_a': (1024, 0, 512, 512, -.32, .32, 0, .64), 'shrub2_b': (1536, 0, 512, 512, -.65, .65, 0, 1.3),
 'grass_a': (0, 512, 512, 512, -.34, .34, 0, .68), 'grass_b': (512, 512, 512, 512, -.34, .34, 0, .68), 'savanna': (1024, 512, 512, 768, -.55, .55, 0, 1.65), 'reed': (1536, 512, 512, 768, -.72, .72, 0, 2.16),
 'flower_a': (0, 1024, 256, 512, -.16, .16, 0, .64), 'flower_b': (256, 1024, 256, 512, -.16, .16, 0, .64), 'clubmoss': (512, 1024, 512, 256, -.24, .24, 0, .24), 'seedling': (512, 1280, 256, 256, -.14, .14, 0, .28), 'mossfuzz': (768, 1280, 256, 256, -.12, .12, 0, .24),
 'lily': (0, 1536, 512, 512, -.5, .5, -.5, .5), 'lilyflower': (512, 1536, 256, 256, -.16, .16, 0, .32), 'pickerel': (512, 1792, 256, 256, -.2, .2, 0, .4), 'aquagrass': (768, 1536, 256, 512, -.3, .3, 0, 1.2),
 'litter': (1024, 1280, 512, 512, -.4, .4, -.4, .4), 'moss_tuft': (1536, 1280, 512, 256, -.3, .3, 0, .3), 'capring': (1024, 1792, 256, 256, -1, 1, -1, 1), 'gills': (1280, 1792, 256, 256, -1, 1, -1, 1), 'stipe': (1536, 1792, 128, 256, -.5, .5, 0, 2), 'bracket': (1664, 1536, 384, 256, -1, 1, -1, .33), 'bracketunder': (1664, 1792, 384, 256, -1, 1, -1, .33), 'deadtuft': (1536, 1536, 128, 256, -.12, .12, 0, .48),
}
CULL = {'grass_a', 'grass_b', 'savanna', 'reed', 'aquagrass', 'deadtuft', 'litter'}
LAY = {'trees': TREES, 'ferns': FERNS, 'ground': GROUND}
def cell_uv(atlas, name, size=2048, inset=1.5):
    x, y, w, h = LAY[atlas][name][:4]; return ((x + inset) / size, (y + inset) / size, (x + w - inset) / size, (y + h - inset) / size)
def curvy(p0, d, L, rng, n=7, bend=.15, z=0.):
    d = nrm(V(*d) if len(np.shape(d)) == 0 else np.asarray(d, float)); s = nrm(np.cross(d, [0, 0, 1.])); t = np.linspace(0, 1, n)[:, None]; b = rng.normal(0, bend); b2 = rng.normal(0, bend * .4); return np.asarray(p0) + d * t * L + s * (b * t ** 2 + b2 * np.sin(t * 5)) * L + np.array([0, 0, 1.]) * z * t ** 2 * L
def at(path, t): t = np.clip(np.atleast_1d(t), 0, 1) * (len(path) - 1); i = np.minimum(t.astype(int), len(path) - 2); f = (t - i)[:, None]; return path[i] * (1 - f) + path[i + 1] * f, nrm(path[i + 1] - path[i])
Z = V(0, 0, 1)
# ------------------------------------------------------------------ twigs
def palmate(c, base, d, n, size, rng, mat='kapok', k=7):
    """palmately compound leaf: petiole + k leaflets"""
    d = nrm(d); n = nrm(n - d * np.dot(n, d)); pl = size * rng.uniform(.9, 1.3); tip = base + d * pl - n * pl * .12; c.stem(np.array([base, (base + tip) / 2 + n * pl * .05, tip]), .0032, .0022, 'greenstem'); k = k if rng.random() < .7 else k - 2; a = np.linspace(-1, 1, k) * rng.uniform(1.75, 2.2) + rng.normal(0, .06, k); dd = np.array([rotv(d, n, x) for x in a]) - n * rng.uniform(.1, .45); L = size * (1.12 - .42 * np.abs(np.linspace(-1, 1, k)) ** 1.5) * rng.uniform(.9, 1.1, k)
    hue = np.clip(rng.beta(1.6, 2.4) + rng.normal(0, .06, k), 0, 1); age = np.clip((rng.uniform(.5, 1) if rng.random() < .05 else rng.uniform(0, .2)) + rng.normal(0, .05, k), 0, 1)
    c.leaves(np.repeat(tip[None], k, 0), dd, n + rng.normal(0, .12, (k, 3)), L, L * .155, mat, lambda v: ell(v, 1.25, .8, .25), curl=rng.uniform(.1, .5, k), nu=2, nv=7, hue=hue, age=age, dead=np.where(rng.random(k) < .012, .8, 0.))
def kapok_twig(seed, L=1.1, n=30, size=.185):
    c = Cluster(seed); r = c.rng; P = curvy(V(0, 0, 0), (0, 1, 0), L, r, 9, .1); c.stem(P, .012, .006)
    side = [(.10, 1), (.20, -1), (.33, 1), (.46, -1), (.6, 1), (.74, -1)]; br = [(P, 1.)]
    for t, s in side: b, d = at(P, t); q = curvy(b[0], rotv(d[0], Z, s * r.uniform(.62, 1.0)), L * r.uniform(.42, .56) * (1.1 - .55 * t), r, 6, .15); c.stem(q, .007, .004); br.append((q, .8))
    g = 0
    for Q, w in br:
        m = int(round(n * (.42 if w == 1 else .19))) + 1; ts = np.linspace(.16 if w == 1 else .3, 1, m)
        for t in ts: b, d = at(Q, t); g += 2.4; a = (g % 6.283) - 3.1416; a = a * (.45 if t > .95 else .62); dd = rotv(d[0], Z, a) + Z * r.uniform(-.25, .35); palmate(c, b[0], dd, Z + r.normal(0, .3, 3) + V(0, -.12, 0), size * r.uniform(.8, 1.15), r)
    return c
def simple_twig(seed, mat, L=.9, n=26, ll=.15, asp=.42, outline=ell, spread=.95, sides=4, droop=.3, tilt=.32, petiole=.02, curl=.3, distich=False, stemr=.008, fold=.2, nv=8, dmg=None, top=.12):
    """alternate simple leaves on a branched twig"""
    c = Cluster(seed); r = c.rng; P = curvy(V(0, 0, 0), (0, 1, 0), L, r, 9, .12); c.stem(P, stemr, stemr * .4); br = [(P, 1., .08)]; sg = 1 if r.random() < .5 else -1
    for i in range(sides): t = .05 + .74 * i / max(1, sides - 1) + r.uniform(-.03, .03); b, d = at(P, t); sg = -sg; q = curvy(b[0] , rotv(d[0], Z, sg * r.uniform(.6, .95)), L * (.40 + .42 * np.sin(np.pi * min(1, t + .22)) - .30 * t) * r.uniform(.85, 1.15), r, 6, .16, r.uniform(-.25, .25)); c.stem(q, stemr * .55, stemr * .28); br.append((q, .75, .12))
    B, D, N_, S = [], [], [], []; tot = sum(np.linalg.norm(np.diff(q, axis=0), axis=1).sum() for q, _, _ in br)
    for q, w, t0 in br:
        ln = np.linalg.norm(np.diff(q, axis=0), axis=1).sum(); m = max(3, int(round(n * ln / tot))); ts = np.linspace(t0, 1, m) + r.normal(0, .012, m); ts[-1] = 1; b, d = at(q, ts); sd = np.where(np.arange(m) % 2 == 0, 1, -1); a = sd * (spread * (1 - .55 * np.clip(ts - .5, 0, 1)) + r.normal(0, .16, m)); a[-1] = r.normal(0, .15)
        if not distich: a = a * r.uniform(.35, 1.15, m)
        dd = rotv(d, np.repeat(Z[None], m, 0), a) - Z * r.uniform(-.1, droop, m)[:, None]; B.append(b + nrm(dd) * petiole); D.append(dd); N_.append(Z + r.normal(0, tilt, (m, 3)) + V(0, -.1, 0)); S.append((.72 + .4 * np.sin(np.pi * np.clip(ts, 0, 1) ** 1.3)) * r.uniform(.78, 1.18, m) * (.9 if w < 1 else 1))
        if petiole > .012:
            for bb, d2 in zip(b, nrm(dd)): c.stem(np.array([bb, bb + d2 * petiole * 1.1]), .0017, .0014, 'greenstem')
    B, D, N_, S = map(np.concatenate, (B, D, N_, S)); k = len(B); c.leaves(B + Z * r.uniform(-.01, .02, k)[:, None], D, N_, ll * S, ll * S * asp * .5 * r.uniform(.88, 1.12, k), mat, outline, curl=r.uniform(0, 2 * curl, k), fold=fold, nu=4, nv=nv, wave=.06, damage=dmg)
    return c
def bough(twigs, seed, L, n, k=1., spread=.9, layers=3, stem=.02, zspread=.35, curl=.0, dens_tip=1.):
    """larger branch built from instanced twigs, layered in depth so LOD cards read as mass"""
    c = Cluster(seed); r = c.rng; T = [t.arr() for t in twigs]; P = curvy(V(0, 0, 0), (0, 1, 0), L * .78, r, 9, .1); c.stem(P, stem, stem * .35); br = [(P, .06)]
    m = 10
    for i in range(m): t = .05 + .78 * i / (m - 1); b, d = at(P, t); s = 1 if i % 2 else -1; q = curvy(b[0], rotv(d[0], Z, s * r.uniform(.65, .95)), L * (.34 + .26 * np.sin(np.pi * min(1, t + .25)) - .20 * t) * r.uniform(.85, 1.12), r, 6, .14, r.uniform(-.25, .1)); c.stem(q, stem * .5, stem * .2); br.append((q, .22))
    for i in range(n):
        q, t0 = br[i % len(br)]; t = t0 + (1 - t0) * r.random() ** .7; b, d = at(q, t); a = r.normal(0, spread * .6); dz = r.uniform(-zspread, zspread); c.put(T[r.integers(len(T))], b[0] + Z * dz * .5, rotv(d[0], Z, a) + Z * dz * .5, Z + r.normal(0, .28, 3), k * r.uniform(.75, 1.1), bright=.86 + .3 * (dz / zspread * .5 + .5))
    return c
def ginkgo_twig(seed, L=1.02):
    c = Cluster(seed); r = c.rng; P = curvy(V(0, 0, 0), (0, 1, 0), L, r, 9, .08); c.stem(P, .010, .004); br = [P]
    for t, s in ((.05, 1), (.14, -1), (.25, 1), (.37, -1), (.5, 1), (.64, -1), (.78, 1)): b, d = at(P, t); q = curvy(b[0], rotv(d[0], Z, s * r.uniform(.6, .9)), L * r.uniform(.42, .56) * (1.05 - .6 * t), r, 6, .1); c.stem(q, .006, .003); br.append(q)
    B, D, N_, S = [], [], [], []
    for q in br:
        ln = np.linalg.norm(np.diff(q, axis=0), axis=1).sum(); m = max(3, int(ln / .052))
        for i, t in enumerate(np.linspace(.1, 1, m)):
            b, d = at(q, t); s = 1 if i % 2 else -1; sp = rotv(d[0], Z, s * 1.35); j = b[0] + sp * .012; c.stem(np.array([b[0], j]), .0035, .003); kk = r.integers(3, 6)
            for x in range(kk): dd = nrm(rotv(d[0], Z, s * r.uniform(.2, 1.9) if t < .97 else r.uniform(-1, 1)) + Z * r.uniform(-.3, .5)); pl = r.uniform(.035, .065); e = j + dd * pl; c.stem(np.array([j, (j + e) / 2 + Z * .004, e]), .0011, .0009, 'greenstem'); B.append(e); D.append(dd + V(0, -.15, 0)); N_.append(Z + r.normal(0, .42, 3)); S.append(r.uniform(.75, 1.15))
    B, D, N_, S = map(np.array, (B, D, N_, S)); k = len(B)
    # fan leaf: polar grid, central notch
    fan = lambda U, Vv: np.ones_like(U)
    c.leaves(B, D, N_, .060 * S, .046 * S, 'ginkgo', lambda v: v, fan=1.05, fold=.10, curl=r.uniform(-.1, .5, k), wave=.16, nu=12, nv=5, age=np.where(r.random(k) < .05, r.uniform(.5, .9, k), r.uniform(0, .3, k)))
    return c
def needle_axis(c, P, ll, w, pairs, mat, t0=.03, t1=1., ang=1.25, tilt=.15, taper=.45, gap=1., bright=1., hue=None):
    r = c.rng; ts = np.linspace(t0, t1, pairs); b, d = at(P, ts); B = np.repeat(b, 2, 0); D = np.repeat(d, 2, 0); s = np.tile([1., -1.], pairs); a = s * (ang * (1 - .5 * np.repeat(ts, 2) ** 3) + r.normal(0, .07, pairs * 2)); dd = rotv(D, np.repeat(Z[None], pairs * 2, 0), a) + Z * r.normal(0, tilt, pairs * 2)[:, None]
    l = ll * (1 - taper * np.abs(np.repeat(ts, 2) * 2 - .85) ** 2.2) * r.uniform(.88, 1.1, pairs * 2); k = pairs * 2; c.leaves(B, dd, Z + r.normal(0, .25, (k, 3)), l, np.full(k, w), mat, lambda v: np.minimum(1, np.minimum(v * 8 + .5, (1 - v) * 5 + .12)), fold=.0, curl=r.uniform(-.1, .35, k), wave=0, nu=1, nv=3, hue=np.clip((r.random() if hue is None else hue) + r.normal(0, .06, k), 0, 1), damage=0, bright=bright * r.uniform(.9, 1.1, k))
def redwood_twig(seed, L=.92):
    c = Cluster(seed); r = c.rng; P = curvy(V(0, 0, 0), (0, 1, 0), L, r, 9, .08); c.stem(P, .007, .0025); n = 18
    for i in range(n):
        t = .03 + .95 * i / (n - 1); b, d = at(P, t)
        for s in (1, -1):
            if r.random() < .06: continue
            l = L * (.52 * np.sin(np.pi * min(1, t * .70 + .27)) ** .7) * r.uniform(.78, 1.1); q = curvy(b[0], rotv(d[0], Z, s * r.uniform(.85, 1.1)), l, r, 6, .10, r.uniform(-.35, .1)); c.stem(q, .0028, .0012, 'greenstem' if t > .4 else 'twig'); h = r.beta(2, 2.5); needle_axis(c, q, .024, .0016, max(6, int(l / .0052)), 'redwood', hue=h)
            for u in (.35, .62):
                if l > .22: b2, d2 = at(q, u + r.uniform(-.06, .06)); s2 = 1 if r.random() < .5 else -1; q2 = curvy(b2[0], rotv(d2[0], Z, s2 * r.uniform(.6, .9)), l * .4, r, 5, .1, -.2); needle_axis(c, q2, .021, .0016, max(5, int(l * .4 / .0055)), 'redwood', hue=h)
    b, d = at(P, 1.); needle_axis(c, P[-4:], .024, .0016, 30, 'redwood'); return c
def arauc_rope(seed, L=1.12, rr=.055, mat='arauc', n=520, sl=.052, x=0, taper=True, bend=.05, c=None, p0=None, d=(0, 1, 0)):
    c = c or Cluster(seed); r = c.rng; P = curvy(V(x, 0, 0) if p0 is None else p0, d, L, r, 11, bend); c.stem(P, rr * .55, rr * .3); g = np.arange(n) * 2.39996 + r.normal(0, .1, n); ts = np.linspace(0, 1, n); b, dd = at(P, ts); S = nrm(np.cross(dd, Z)); B = np.cross(S, dd); rad = S * np.cos(g)[:, None] + B * np.sin(g)[:, None]; k = rad[:, 2] > -.45; ts, b, dd, rad = ts[k], b[k], dd[k], rad[k]; m = len(ts); f = (1 - .45 * ts ** 3) if taper else 1; out = .62 + .25 * r.random(m)
    c.leaves(b + rad * (rr * .42 * np.asarray(f)).reshape(-1, 1), dd * .8 + rad * out[:, None], rad - dd * .55 + r.normal(0, .06, (m, 3)), sl * f * r.uniform(.85, 1.15, m), sl * .34 * np.ones(m) * f, mat, lambda v: np.clip((1 - v) * 1.7, 0, 1) ** .8 * np.minimum(1, v * 6 + .6), fold=.35, curl=r.uniform(-.5, -.1, m), wave=0, nu=2, nv=4, damage=0, dead=np.where(r.random(m) < .02, 1., 0.) if L < 2 else 0., age=np.where(r.random(m) < .03, .7, 0.1)); return c
def arauc_b():
    c = Cluster(33); r = c.rng; P = curvy(V(0, 0, 0), (0, 1, 0), 2.55, r, 11, .03)
    for i in range(24): t = .06 + .90 * i / 23; b, d = at(P, t); s = 1 if i % 2 else -1; arauc_rope(0, (.74 - .30 * t) * r.uniform(.8, 1.12), .066, n=230, sl=.075, c=c, p0=b[0] - Z * .02, d=rotv(d[0], Z, s * r.uniform(.6, .95)) + Z * r.uniform(-.2, .3), bend=.12)
    arauc_rope(0, 2.75, .066, n=800, sl=.075, c=c, p0=V(0, 0, .03), bend=.03); return c
def dead_twig(seed):
    c = Cluster(seed); r = c.rng
    def rec(p, d, L, rad, lv):
        q = curvy(p, d, L, r, 7, .22, r.uniform(-.2, .2)); c.stem(q, rad, rad * .45, bright=.9)
        if lv == 0: return
        for i in range(5 if lv > 1 else 4): t = r.uniform(.25, .98); b, dd = at(q, t); rec(b[0], rotv(dd[0], Z, r.choice([-1, 1]) * r.uniform(.4, 1.0)) + Z * r.uniform(-.4, .4), L * (.62 - .25 * t) * r.uniform(.6, 1.1), rad * .45, lv - 1)
    rec(V(0, 0, 0), (0, 1, 0), 1.2, .012, 3); k = 9; b = r.uniform(-.4, .4, (k, 3)) * [1, 0, .1] + V(0, .7, 0) + V(0, 1, 0) * r.uniform(-.3, .4, (k, 1)); return c
def moss_hang():
    """hanging beard moss; y=0 is the attachment (bottom of the cell), strands run to the tip"""
    c = Cluster(5); r = c.rng
    for i in range(190):
        x = r.normal(0, .125); L = r.uniform(.35, 1.12) * np.exp(-(x / .24) ** 2) + .05; p = curvy(V(x, r.uniform(-.02, .05), r.normal(0, .05)), (-x * .35, 1, 0), L, r, 10, .06); p[:, 0] += np.sin(np.linspace(0, r.uniform(5, 14), 10) + r.uniform(0, 6)) * .009; m = 'lichen' if r.random() < .35 else 'moss'; k = max(6, int(L / .012)); ts = np.sort(r.random(k)); b, d = at(p, ts); c.leaves(b, rotv(d, np.repeat(Z[None], k, 0), r.uniform(-1.1, 1.1, k)) + Z * r.uniform(-.3, .5, k)[:, None], Z + r.normal(0, .3, (k, 3)), r.uniform(.016, .042, k) * (1.2 - .7 * ts), np.full(k, .0011), m, linear, nu=1, nv=3, wave=0, fold=0, curl=r.uniform(-.8, .8, k), hue=np.clip(r.random() + r.normal(0, .1, k), 0, 1), damage=0, dead=0)
        c.stem(p, .0014, .0006, 'greenstem', bright=1.1)
    return c
def vine_strip():
    """climbing/hanging vine with heart leaves, both sides of a thin stem"""
    c = Cluster(9); r = c.rng
    for x0, L in ((0, 1.3), (-.10, 1.12), (.11, .98), (-.19, .7), (.2, .62), (.04, 1.2)):
        P = curvy(V(x0, 0, 0), (0, 1, 0), L, r, 12, .06); P[:, 0] += .03 * np.sin(np.linspace(0, 9, 12) + x0 * 30); c.stem(P, .006, .003); k = int(L * 24); ts = np.linspace(.02, 1, k); b, d = at(P, ts); s = np.where(np.arange(k) % 2, 1, -1); dd = rotv(d, np.repeat(Z[None], k, 0), s * r.uniform(.5, 1.7, k)) + Z * r.uniform(.05, .4, k)[:, None]; pl = r.uniform(.03, .06, k); e = b + nrm(dd) * pl[:, None]
        for a_, b_ in zip(b, e): c.stem(np.array([a_, b_]), .0016, .0013, 'greenstem')
        sz = r.uniform(.07, .125, k) * (1 - .45 * ts); c.leaves(e, dd * .5 + V(0, 1, 0) * .6 - Z * .2, Z + r.normal(0, .3, (k, 3)), sz, sz * .46, 'vine', cord, curl=r.uniform(.1, .6, k), nv=9)
    return c
def epiphyte():
    """bird's-nest / bromeliad rosette with trailing strands"""
    c = Cluster(21); r = c.rng; k = 26; a = np.linspace(-1.45, 1.45, k) + r.normal(0, .08, k); L = r.uniform(.6, 1.12, k) * (1 - .15 * np.abs(a)); z = r.uniform(-.2, .6, k); d = np.stack([np.sin(a), np.cos(a) * .95 + .12, z], -1); c.leaves(np.stack([r.normal(0, .03, k), np.full(k, .03), r.normal(0, .03, k)], -1), d, np.stack([-np.sin(a) * .5, np.zeros(k) + .25, np.ones(k)], -1), L, L * r.uniform(.05, .075, k), 'fernep', lance, curl=r.uniform(.25, .95, k), wave=.35, nv=14, fold=.28, dead=np.where(r.random(k) < .1, .9, 0)); return c
# ------------------------------------------------------------------ fronds
def frond(seed, mat, L, W, n, prof, leaf, stem=.012, t0=.12, ang=1.15, tipang=.45, tilt=.12, bright=1., smat='greenstem', droop=.25, dead=0.):
    """rachis with paired pinnae. leaf(c, base, dir, normal, length, t, side)"""
    c = Cluster(seed); r = c.rng; P = curvy(V(0, 0, 0), (0, 1, 0), L, r, 24, .02); c.stem(P, stem, stem * .22, smat, hue=.4); ts = t0 + (1 - t0) * (np.arange(n) + .5) / n
    for i, t in enumerate(ts):
        b, d = at(P, t); l = W * prof((t - t0) / (1 - t0))
        for s in (1, -1):
            if r.random() < .015: continue
            a = lerp(ang, tipang, ((t - t0) / (1 - t0)) ** 2) + r.normal(0, .045); leaf(c, b[0] + Z * .002, rotv(d[0], Z, s * a) - Z * r.uniform(0, droop), Z + r.normal(0, tilt, 3), l * r.uniform(.93, 1.05), t, s)
    return c, P
def pinna_bi(mat, w, dens, lobes=ell, seg=.5, dead=0., taper=1.4, ang=1.2, rach='greenstem', hue0=None):
    """second-order pinna: a midrib with many small leaflets"""
    def f(c, b, d, n, l, t, s):
        r = c.rng; q = curvy(b, d, l, r, 7, .05, -.1); c.stem(q, .0028 * min(1, l / .4), .0009, rach); k = max(4, int(l / dens)); ts = (np.arange(k) + .7) / k; bb, dd = at(q, ts); B = np.repeat(bb, 2, 0); D = np.repeat(dd, 2, 0); sg = np.tile([1., -1.], k); T = np.repeat(ts, 2); ll = w * np.clip(1.06 - T ** taper, .1, 1) * (.75 + .25 * np.minimum(1, T * 6)) * r.uniform(.9, 1.08, 2 * k) * min(1, .55 + l); h = np.clip((r.beta(2, 2.8) if hue0 is None else hue0) + r.normal(0, .05, 2 * k), 0, 1); dn = (1. if dead else 0.) if r.random() > .03 else 1.
        c.leaves(B, rotv(D, np.repeat(nrm(n)[None], 2 * k, 0), sg * (ang - .35 * T)) - Z * .12, n + r.normal(0, .16, (2 * k, 3)), ll, dens * seg * np.ones(2 * k) * (1.05 - .3 * T), mat, lobes, nu=2, nv=5, curl=r.uniform(.05, .5, 2 * k), wave=0, fold=.15, hue=h, damage=0, dead=dn, age=np.where(r.random(2 * k) < .03, .8, .1), bright=r.uniform(.9, 1.1))
    return f
def pinna_tri(mat, w, dens, w2, dens2, dead=0.):
    def f(c, b, d, n, l, t, s):
        r = c.rng; q = curvy(b, d, l, r, 7, .05, -.12); c.stem(q, .003 * min(1, l / .3), .001, 'greenstem'); k = max(3, int(l / dens)); ts = (np.arange(k) + .6) / k; sub = pinna_bi(mat, w2, dens2, seg=.52, dead=dead, hue0=r.beta(2, 2.5))
        for u in ts:
            bb, dd = at(q, u)
            for sg in (1, -1): sub(c, bb[0], rotv(dd[0], Z, sg * (1.15 - .4 * u)) - Z * .1, n + r.normal(0, .12, 3), w * np.clip(1.05 - u ** 1.2, .12, 1) * min(1, .4 + l * 1.5), u, sg)
    return f
def pinna_simple(mat, asp, outline=lance, curl=(.0, .3), nu=2, nv=9, fold=.35, wave=.02, dead=0., jit=.1, dmg=0.):
    acc = {}
    def f(c, b, d, n, l, t, s):
        r = c.rng; c.leaves(b, d, n, l, l * asp if asp < 1 else asp / 1000, mat, outline, curl=r.uniform(*curl), nu=nu, nv=nv, fold=fold, wave=wave, dead=dead if dead else (1. if r.random() < .012 else 0.), age=r.uniform(.6, 1) if r.random() < .03 else r.uniform(0, .2), damage=dmg)
    return f
def radial_leaf(seed, mat, lobes, r0, r1, notch, tooth, veins, nu=160, nv=26, cup=.2, wavea=.03, stem=None, center=(0, 0), hue=.4, puck=.0, gap=.5, bright=1.):
    """big rounded leaf (gunnera / lily): polar grid; u,v feed the radial venation shader through several sector 'leaves'"""
    c = Cluster(seed); r = c.rng; ns = lobes; span = 2 * np.pi - gap; a0 = -span / 2; sec = span / ns
    for i in range(ns):
        am = a0 + sec * (i + .5); nuu = 14; u = np.linspace(-1, 1, nuu + 1); v = np.linspace(0, 1, nv + 1); Uu, Vv = np.meshgrid(u, v); A = am + Uu * sec * .5 * 1.0; lob = lerp(r0, r1, np.cos(am * .5) ** 2) * (1 - notch * np.abs(Uu) ** 2.2); rr = lob * (1 - tooth * (np.abs(np.modf(np.abs(Uu) * 3.5 + .2)[0] - .5))) * Vv
        X, Y = np.sin(A) * rr + center[0], np.cos(A) * rr + center[1]; z = cup * rr ** 2 * .8 - np.abs(Uu) * 0 + puck * np.sin(np.abs(Uu) * 9) * Vv + wavea * np.sin(A * 5 + 1.3) * Vv ** 2 - .05 * (1 - np.abs(Uu)) * Vv * r1; P = np.stack([X, Y, z], -1); dU = np.gradient(P, axis=1); dV = np.gradient(P, axis=0); N = nrm(np.cross(dU, dV) + 1e-9); bad = N[..., 2] < 0; N[bad] *= -1; T = nrm(np.stack([np.sin(A), np.cos(A), np.zeros_like(A)], -1)); ii = np.arange(nv)[:, None] * (nuu + 1) + np.arange(nuu)[None]; F = np.stack([np.stack([ii, ii + 1, ii + nuu + 1], -1), np.stack([ii + 1, ii + nuu + 2, ii + nuu + 1], -1)], 2).reshape(-1, 3)
        c._push(P.reshape(-1, 3), N.reshape(-1, 3), T.reshape(-1, 3), np.stack([Uu, Vv], -1).reshape(-1, 2), np.zeros(Uu.size, int), F, np.array([[MID[mat], np.clip(hue + r.normal(0, .06), 0, 1), .1, 0, lob.mean() * sec * .5, lob.mean(), 3.3 + i, (.0 if mat == 'lily' and r.random() < .75 else r.choice([0, .2, .4])), bright * r.uniform(.95, 1.05)]]))
    return c
def tuft(seed, mat, n, H, w, spread=.16, lean=.35, x=.05, dry=0., nv=9, droop=.7, dmat='grassdry', hv=.35, dmg=0.):
    c = Cluster(seed); r = c.rng; b = np.stack([r.normal(0, x, n), np.zeros(n) - .005, r.normal(0, x, n)], -1); a = r.normal(0, lean, n) + b[:, 0] * spread * 8; d = np.stack([np.sin(a), np.cos(a), r.normal(0, .25, n)], -1); L = H * r.uniform(1 - hv * 1.4, 1.08, n) / np.maximum(.6, np.cos(a)) * .95; isd = r.random(n) < dry; side = np.sign(np.sin(a) + 1e-6)
    for m, sel in ((mat, ~isd), (dmat, isd)):
        k = int(sel.sum());
        if not k: continue
        # curl bends towards -n: make n point against the lean so blades arch over
        nn = np.stack([-side[sel] * r.uniform(.4, 1.6, k), np.full(k, .3), r.uniform(.3, 1., k)], -1); c.leaves(b[sel], d[sel], nn, L[sel], w * r.uniform(.7, 1.25, k), m, linear, fold=.4, curl=r.uniform(.05, droop, k), wave=0, nu=2, nv=nv, damage=dmg, dead=np.where(r.random(k) < .06, .8, 0.), age=np.where(r.random(k) < .12, r.uniform(.5, 1, k), r.uniform(0, .3, k)), twist=r.uniform(-1.2, 1.2, k))
    return c
def panicle(c, base, d, L, n, r, mat='seed', gl=.012, sp=.05):
    P = curvy(base, d, L, r, 10, .12); c.stem(P, .0022, .0008, 'grassdry'); T0 = .68; k = n; ts = T0 + (1 - T0) * r.random(k); b, dd = at(P, ts); o = rotv(dd, np.repeat(Z[None], k, 0), r.uniform(-.7, .7, k)); e = b + o * (sp * (1.15 - (ts - T0) / (1 - T0)) * r.random(k))[:, None]; c.leaves(e, o + V(0, -.2, 0), Z + r.normal(0, .3, (k, 3)), gl * r.uniform(.7, 1.2, k), gl * .2, mat, lance, nu=2, nv=3, wave=0, damage=0, dead=0)
def flower(c, p, d, r, petals=6, R_=.026, mat='petal'):
    a = np.arange(petals) * 2 * np.pi / petals + r.uniform(0, 1); d = nrm(d); s = perp(d[None])[0]; b = np.cross(d, s); dd = np.cos(a)[:, None] * s + np.sin(a)[:, None] * b + d * r.uniform(.15, .6); c.leaves(np.repeat(p[None], petals, 0), dd, d - .2 * dd, R_ * r.uniform(.9, 1.1, petals), R_ * .36, mat, lambda v: ell(v, 1.35, .7), curl=-.1, wave=.1, nu=4, nv=6, damage=0, dead=np.where(r.random(petals) < .08, .5, 0))
    for i in range(7): q = p + d * .006 + (s * np.cos(i * 2.4) + b * np.sin(i * 2.4)) * .0022 * np.sqrt(i); c.ball(q, .0022, 'stamen')
# ------------------------------------------------------------------ cell recipes
def make(atlas, name):
    f = CELLS[name]; return f()
_c = {}
def memo(k, f):
    if k not in _c: _c[k] = f()
    return _c[k]
kt = lambda: memo('kt', lambda: [kapok_twig(1), kapok_twig(2)])
fig = lambda s: simple_twig(s, 'fig', L=1.0, n=112, ll=.185, asp=.47, outline=lambda v: ell(v, 1.0, .72, .2), sides=8, curl=.25, petiole=.025, stemr=.010, tilt=.36, fold=.14)
brd = lambda s: simple_twig(s, 'broad', L=1.02, n=230, ll=.135, asp=.42, outline=lambda v: ell(v, .92, .85, .3), sides=10, curl=.3, distich=True, petiole=.010, stemr=.008, tilt=.30)
und = lambda s: simple_twig(s, 'under', L=.84, n=74, ll=.27, asp=.28, outline=lambda v: ell(v, .82, .95, .45), sides=6, spread=1.0, curl=.5, droop=.5, petiole=.02, stemr=.007, tilt=.3, nv=12)
sh1 = lambda s: simple_twig(s, 'shrub1', L=.58, n=230, ll=.066, asp=.54, outline=lambda v: ell(v, 1.15, .8), sides=10, curl=.2, petiole=.004, stemr=.004, tilt=.42, nv=6)
def sh2(s):
    c = simple_twig(s, 'shrub2', L=.52, n=88, ll=.12, asp=.50, outline=lambda v: ell(v, .85, .8, .3), sides=7, curl=.35, petiole=.008, stemr=.004, tilt=.34, nv=9); r = c.rng
    for j in range(7):
        b = V(r.uniform(-.17, .17), r.uniform(.12, .52), .05); 
        for i in range(r.integers(5, 12)): c.ball(b + r.normal(0, .011, 3) + V(0, -.004 * i * .4, .004), r.uniform(.0052, .0075), 'berry' if r.random() < .85 else 'berryg')
    return c
CELLS = {
 'kapok_a': lambda: kapok_twig(1), 'kapok_b': lambda: bough(kt(), 11, 4.1, 46, .95, stem=.03), 'fig_a': lambda: fig(3), 'fig_b': lambda: bough(memo('ft', lambda: [fig(3), fig(4)]), 12, 3.5, 48, .9, stem=.03), 'broad_a': lambda: brd(5), 'broad_b': lambda: bough(memo('bt', lambda: [brd(5), brd(6)]), 13, 3.5, 48, .9, stem=.028),
 'ginkgo_a': lambda: ginkgo_twig(7), 'ginkgo_b': lambda: bough(memo('gt', lambda: [ginkgo_twig(7), ginkgo_twig(8)]), 14, 3.25, 44, .85, stem=.024, spread=.7), 'under_a': lambda: und(9), 'under_b': lambda: bough(memo('ut', lambda: [und(9), und(10)]), 15, 2.5, 34, .85, stem=.016), 'redwood_a': lambda: redwood_twig(11), 'redwood_b': lambda: bough(memo('rt', lambda: [redwood_twig(11), redwood_twig(12)]), 16, 2.7, 36, .85, stem=.016, zspread=.2, spread=.6),
 'arauc_a': lambda: arauc_rope(13), 'arauc_b': arauc_b, 'twig': lambda: dead_twig(14), 'moss': moss_hang, 'vine': vine_strip, 'epi': epiphyte,
 'treefern': lambda: frond(41, 'treefern', 3.38, .66, 34, lambda t: np.sin(np.pi * np.clip(t * .86 + .1, 0, 1)) ** .62, pinna_bi('treefern', .095, .0235, ell, .50), .016, .07, 1.25, .5)[0],
 'treefern_b': lambda: frond(42, 'treefern', 2.7, .62, 24, lambda t: np.sin(np.pi * np.clip(t * .86 + .1, 0, 1)) ** .62, pinna_bi('treefern', .11, .034, ell, .54), .018, .07, 1.25, .5)[0],
 'treefern_dead': lambda: frond(43, 'treefern', 3.35, .50, 40, lambda t: np.sin(np.pi * np.clip(t * .8 + .12, 0, 1)) ** .7 * .9, pinna_bi('treefern', .085, .022, ell, .6, dead=1., rach='twig'), .016, .06, .95, .3, tilt=.5, smat='twig', droop=.6)[0],
 'cycad': lambda: frond(44, 'cycad', 1.58, .205, 62, lambda t: np.sin(np.pi * np.clip(t * .8 + .17, 0, 1)) ** .55, pinna_simple('cycad', .038, linear, (.0, .15), 2, 6, .3, 0), .008, .10, 1.05, .35, .10, droop=.1)[0],
 'palm': lambda: frond(45, 'palm', 3.95, .66, 66, lambda t: np.sin(np.pi * np.clip(t * .8 + .17, 0, 1)) ** .6, pinna_simple('palm', .034, lance, (.1, .5), 2, 9, .4, .02), .017, .13, .92, .3, .2, droop=.35)[0],
 'swordfern': lambda: frond(46, 'swordfern', .95, .072, 44, lambda t: np.clip(t * 5 + .55, 0, 1) * np.clip((1 - t) * 1.6, .03, 1) ** .6, pinna_simple('swordfern', .17, lambda v: ell(v, .72, .6), (.0, .3), 4, 8, .1, .03), .0032, .07, 1.35, .8, .12, droop=.12)[0],
 'bracken': lambda: frond(47, 'bracken', .97, .50, 15, lambda t: np.clip((1 - t), .02, 1) ** 1.05, pinna_tri('bracken', .15, .036, .020, .0085), .0045, .18, 1.0, .6, .1)[0],
 'gunnera': lambda: radial_leaf(48, 'gunnera', 9, .72, .98, .30, .12, 9, cup=.12, wavea=.06, gap=.55, puck=.004), 'lily': lambda: radial_leaf(49, 'lily', 11, .46, .47, .012, .0, 9, cup=.08, wavea=.008, gap=.12, hue=.35),
 'elephant': lambda: Cluster(50).leaves(V(0, 0, 0), V(0, 1, 0), Z, .8, .37, 'elephant', lambda v: np.clip(np.sin(np.pi * np.clip(v * .80 + .20, 0, 1)) ** .72, 0, 1), fold=.10, curl=.12, wave=.07, nu=14, nv=40, hue=.35, age=.1, dead=0, damage=.35),
}
def fanpalm():
    c = Cluster(51); r = c.rng; k = 38; a = np.linspace(-2.35, 2.35, k); d = np.stack([np.sin(a), np.cos(a), .1 + .06 * np.sin(a * 9)], -1); L = (.86 - .16 * np.abs(a / 2.35) ** 2) * r.uniform(.95, 1.03, k); s = np.where(np.arange(k) % 2, 1, -1)
    c.leaves(np.zeros((k, 3)), d, Z + np.stack([np.cos(a), -np.sin(a), np.zeros(k)], -1) * .3 * s[:, None], L, .046, 'palm', lambda v: np.where(v < .55, v / .55 * .98 + .02, np.clip((1 - v) / .45, 0, 1) ** .8), fold=.35, curl=r.uniform(.0, .30, k), wave=.0, nu=2, nv=14, dead=0, age=np.where(r.random(k) < .06, .7, .1)); return c
def fern_clump():
    c = Cluster(52); r = c.rng; o = memo('sf', lambda: make('ferns', 'swordfern')).arr(); k = 15
    for i in range(k): a = np.linspace(-1.35, 1.35, k)[i] + r.normal(0, .08); z = r.uniform(-.3, .7); c.put(o, (r.normal(0, .02), .0, r.normal(0, .02)), (np.sin(a), np.cos(a) + .12, z * .5), (-.3 * np.sin(a), .1, 1), r.uniform(.72, 1.18))
    return c
def horsetail(w=.33, nodes=9, H=.96, top=False):
    """stem segment with whorls of thin upturned branches"""
    c = Cluster(53 + top); r = c.rng; P = np.stack([np.zeros(12), np.linspace(-.01, H, 12), np.zeros(12)], -1); c.stem(P, .012 if not top else .010, .0105 if not top else .002, 'horsetail', hue=.3)
    for i in range(nodes):
        t = (i + .5) / nodes; y = t * H; ww = w * ((1 - t) ** .75 + .04 if top else 1.) * r.uniform(.9, 1.05); k = 26
        c.stem(np.array([[0, y - .012, .0135], [0, y + .010, .0145]]) - [0, 0, .0135], .0135 * (1 if not top else 1.1 - t), .0145 * (1 if not top else 1.1 - t), 'twig', bright=.55)
        for j in range(k): a = j / k * 2 * np.pi + r.uniform(-.1, .1); x, z = np.cos(a), np.sin(a); L = ww * r.uniform(.85, 1.1); q = np.linspace(0, 1, 7)[:, None]; pp = V(0, y, 0) + np.array([x, 0, z]) * q * L * .92 + V(0, 1, 0) * (q ** 2.0 * L * .52 - np.sin(np.pi * q) * L * .06); c.stem(pp, .0026, .0010, 'horsetail', hue=r.uniform(.2, .9), bright=.85 + .3 * (z * .5 + .5))
    if top: c.leaves(V(0, H - .06, .01), V(0, 1, 0), Z, .055, .012, 'seed', ell, dead=0, damage=0)
    return c
def fiddle():
    c = Cluster(54); r = c.rng
    for x, H, k in ((-.05, .40, 1), (.045, .54, -1), (.0, .28, 1)):
        th = np.linspace(0, 3.2 * np.pi, 40); rr = .042 * np.exp(-th * .13); st = np.stack([np.full(12, x) + np.linspace(0, .02 * k, 12) ** 1, np.linspace(0, H, 12), np.zeros(12)], -1); cx = x + .02 * k + k * .042; sp = np.stack([cx - k * rr * np.cos(th), H + rr * np.sin(th), th * .0006], -1); q = np.vstack([st, sp[1:]]); c.stem(q, .0075, .0035, 'greenstem', hue=.8); n = 90; b, d = at(q, np.linspace(.1, 1, n)); c.leaves(b, rotv(d, np.repeat(Z[None], n, 0), r.choice([-1, 1], n) * r.uniform(.5, 1.3, n)), Z + r.normal(0, .4, (n, 3)), r.uniform(.006, .015, n), .0016, 'litter', linear, nu=1, nv=2, wave=0, damage=0, dead=.6)
    return c
def flower_plant(seed, pet):
    c = Cluster(seed); r = c.rng; k = 12; a = np.linspace(-1.5, 1.5, k) + r.normal(0, .1, k); L = r.uniform(.12, .19, k); c.leaves(np.zeros((k, 3)) + V(0, .004, 0), np.stack([np.sin(a), np.cos(a) * .8 + .1, r.uniform(-.2, .8, k)], -1), np.stack([-np.sin(a) * .4, np.full(k, .3), np.ones(k)], -1), L, L * .2, 'flowerleaf', lambda v: ell(v, 1.2, .8), curl=r.uniform(.2, .9, k), nv=9)
    for i in range(5):
        x = r.normal(0, .5); H = r.uniform(.3, .56); P = curvy(V(r.normal(0, .012), 0, 0), (x * .35, 1, r.uniform(-.1, .2)), H, r, 9, .08); c.stem(P, .0028, .0014, 'greenstem'); m = 6; b, d = at(P, np.linspace(.15, .78, m)); s = np.where(np.arange(m) % 2, 1, -1); c.leaves(b, rotv(d, np.repeat(Z[None], m, 0), s * r.uniform(.6, 1.1, m)), Z + r.normal(0, .3, (m, 3)), r.uniform(.045, .085, m), r.uniform(.009, .013, m), 'flowerleaf', lambda v: ell(v, .8, .9), curl=.3)
        for j in range(3): e, d2 = at(P, 1 - j * .13); q = curvy(e[0], rotv(d2[0], Z, r.normal(0, .7) if j else 0), .035 + .02 * j, r, 4, .1); c.stem(q, .0013, .001, 'greenstem'); flower(c, q[-1], d2[0] * .5 + Z * r.uniform(.5, 1.2) + r.normal(0, .3, 3), r, r.integers(5, 8), r.uniform(.017, .024), pet)
    return c
def clubmoss():
    c = Cluster(56); r = c.rng
    for i in range(34):
        x = r.uniform(-.2, .2); L = r.uniform(.07, .19) * (1 - (abs(x) / .3) ** 2); P = curvy(V(x, 0, r.uniform(-.06, .06)), (r.normal(0, .3) + x, 1, r.normal(0, .3)), L, r, 7, .15); br = [P]; 
        if L > .1: b, d = at(P, r.uniform(.3, .6)); br.append(curvy(b[0], rotv(d[0], Z, r.choice([-1, 1]) * .7), L * .5, r, 6, .15))
        for q in br: k = int(np.linalg.norm(np.diff(q, axis=0), axis=1).sum() / .0011); b, d = at(q, np.linspace(0, 1, k)); g = np.arange(k) * 2.4; o = np.cos(g)[:, None] * V(1, 0, 0) + np.sin(g)[:, None] * Z; c.stem(q, .0016, .001, 'greenstem'); c.leaves(b, d * .9 + o * .8, Z + o * .5 + r.normal(0, .1, (k, 3)), r.uniform(.006, .0095, k), .0009, 'clubmoss', linear, nu=1, nv=2, wave=0, damage=0, dead=0, hue=np.clip(r.beta(2, 2.5) + .35 * np.linspace(0, 1, k), 0, 1))
    return c
def seedling():
    c = Cluster(57); r = c.rng
    for x, H in ((-.05, .17), (.045, .22), (.0, .11), (.085, .1), (-.1, .09)):
        P = curvy(V(x, 0, 0), (r.normal(0, .15), 1, 0), H, r, 6, .1); c.stem(P, .0022, .0012, 'greenstem'); m = r.integers(5, 8); b, d = at(P, np.linspace(.45, 1, m)); a = np.arange(m) * 2.4; c.leaves(b, np.stack([np.sin(a), np.full(m, .35), np.cos(a) * .6], -1), np.stack([-.3 * np.sin(a), np.full(m, .6), np.full(m, .8)], -1), H * r.uniform(.3, .46, m), H * r.uniform(.08, .12, m), 'flowerleaf', lambda v: ell(v, .85, .85), curl=.5)
    return c
def mossfuzz(seed, w, h, n, mats=('moss', 'clubmoss')):
    c = Cluster(seed); r = c.rng
    for i in range(n):
        x = r.uniform(-w, w); L = h * r.uniform(.3, 1) * (1 - (abs(x) / w) ** 3 * .8); P = curvy(V(x, 0, r.uniform(-.03, .03)), (r.normal(0, .45), 1, r.normal(0, .3)), L, r, 6, .2); k = max(5, int(L / .0016)); b, d = at(P, np.linspace(0, 1, k)); g = np.arange(k) * 2.4; o = np.cos(g)[:, None] * V(1, 0, 0) + np.sin(g)[:, None] * Z; c.leaves(b, d + o * .7, Z + o * .5, r.uniform(.004, .0075, k), .0007, mats[int(r.random() < .3)], linear, nu=1, nv=2, wave=0, damage=0, dead=0, hue=np.clip(r.beta(1.5, 2) + .3 * np.linspace(0, 1, k), 0, 1))
    return c
def grass_cell(seed, dry): return tuft(seed, 'grass', 210, .64, .0040, x=.07, lean=.24, dry=dry, droop=.62)
def savanna():
    c = tuft(61, 'grass', 230, 1.18, .0052, x=.10, lean=.17, dry=.42, droop=.5, nv=11); r = c.rng
    for i in range(17): a = r.normal(0, .14); panicle(c, V(r.normal(0, .06), 0, r.normal(0, .05)), (np.sin(a), np.cos(a), 0), r.uniform(1.1, 1.58), 95, r)
    return c
def reedc():
    c = tuft(62, 'reed', 95, 2.0, .0125, x=.20, lean=.08, dry=.14, droop=.30, nv=14, hv=.4); r = c.rng
    for i in range(6): a = r.normal(0, .07); L = r.uniform(1.5, 2.1); b = V(r.normal(0, .16), 0, .02); P = curvy(b, (np.sin(a), np.cos(a), 0), L, r, 8, .04); c.stem(P, .0042, .003, 'greenstem'); q, d = at(P, np.linspace(.86, .97, 6)); c.stem(q, .012, .011, 'twig', bright=.75, hue=.2)
    return c
def pickerel():
    c = Cluster(63); r = c.rng
    for i in range(9): a = np.linspace(-.7, .7, 9)[i] + r.normal(0, .08); L = r.uniform(.17, .28); d = V(np.sin(a), np.cos(a), r.uniform(-.1, .3)); e = nrm(d) * L * .75; c.stem(np.array([[0, 0, 0], e * .5 + V(0, .01, 0), e]), .0035, .0025, 'greenstem'); c.leaves(e, d + V(0, .15, .1), Z + r.normal(0, .25, 3), .13 * r.uniform(.8, 1.2), .035, 'elephant', cord, curl=.3, nv=10, dead=0)
    return c
def litter():
    c = Cluster(64); r = c.rng; k = 330; a = r.uniform(0, 6.28, k); p = r.normal(0, .165, (k, 3)) * [1, 1, .03]; L = r.uniform(.05, .13, k); c.leaves(p, np.stack([np.cos(a), np.sin(a), r.normal(0, .1, k)], -1), Z + r.normal(0, .35, (k, 3)), L, L * r.uniform(.18, .3, k), 'litter', lambda v: ell(v, .95, .85, .2), curl=r.uniform(-.5, .9, k), wave=.2, damage=np.where(r.random(k) < .4, r.uniform(.2, .9, k), 0), dead=np.where(r.random(k) < .5, r.uniform(.3, 1, k), 0), age=np.where(r.random(k) < .12, .8, .2), bright=r.uniform(.55, 1.25, k))
    for i in range(16): x, y = r.normal(0, .15, 2); t = r.uniform(0, 6.28); c.stem(curvy(V(x, y, .01), (np.cos(t), np.sin(t), 0), r.uniform(.08, .3), r, 6, .12), r.uniform(.002, .005), .0015, 'twig')
    return c
def lilyflower():
    c = Cluster(65); r = c.rng; p = V(0, .1, 0); c.stem(np.array([[0, 0, 0], [0, .05, 0], p]), .005, .005, 'greenstem')
    for ring, (k, el, L) in enumerate(((9, .25, .14), (8, .7, .125), (6, 1.15, .10))): a = np.arange(k) / k * 6.283 + ring * .4; d = np.stack([np.cos(a) * np.cos(el), np.full(k, np.sin(el)), np.sin(a) * np.cos(el)], -1); c.leaves(np.repeat(p[None], k, 0), d, np.stack([-np.cos(a), np.full(k, .7), -np.sin(a)], -1) * 1., L, L * .19, 'petal', lambda v: ell(v, 1.1, .8), curl=-.35, fold=.35, nu=4, nv=8, dead=0, damage=0)
    return c
def disc(seed, kind):
    """mushroom / bracket swatches painted directly"""
    return ('paint', kind, seed)
CELLS.update({'fan': fanpalm, 'fernclump': fern_clump, 'horsetail': lambda: horsetail(), 'horsetail_top': lambda: horsetail(.17, 13, .95, True), 'fiddle': fiddle,
 'shrub1_a': lambda: sh1(71), 'shrub1_b': lambda: bough(memo('s1', lambda: [sh1(71), sh1(72)]), 73, 1.36, 44, .85, stem=.007, zspread=.12), 'shrub2_a': lambda: sh2(74), 'shrub2_b': lambda: bough(memo('s2', lambda: [sh2(74), sh2(75)]), 76, 1.36, 40, .85, stem=.007, zspread=.12),
 'grass_a': lambda: grass_cell(58, .06), 'grass_b': lambda: grass_cell(59, .22), 'savanna': savanna, 'reed': reedc, 'flower_a': lambda: flower_plant(66, 'petal'), 'flower_b': lambda: flower_plant(67, 'petal2'), 'clubmoss': clubmoss, 'seedling': seedling, 'mossfuzz': lambda: mossfuzz(68, .1, .09, 120), 'moss_tuft': lambda: mossfuzz(69, .26, .14, 230), 'deadtuft': lambda: tuft(70, 'grassdry', 70, .4, .003, x=.03, lean=.16, droop=.4),
 'lilyflower': lilyflower, 'pickerel': pickerel, 'aquagrass': lambda: tuft(77, 'grass', 60, 1.05, .010, x=.07, lean=.10, droop=.35, nv=16), 'litter': litter, 'capring': lambda: disc(81, 'cap'), 'gills': lambda: disc(82, 'gills'), 'stipe': lambda: disc(83, 'stipe'), 'bracket': lambda: disc(84, 'bracket'), 'bracketunder': lambda: disc(85, 'pores')})
def paint(kind, seed, w, h):
    """fungus surfaces: full opaque swatches"""
    y, x = np.mgrid[0:h, 0:w].astype(np.float32); u, v = (x + .5) / w * 2 - 1, (y + .5) / h * 2 - 1; f = lambda a, b, s: np.array(noise3(np.stack([a, b, np.full_like(a, s)], -1))) * .5 + .5; z = np.zeros_like(u)
    if kind == 'cap': r = np.hypot(u, v); t = np.clip(r, 0, 1); n = f(u * 9, v * 9, seed) * .6 + f(u * 26, v * 26, seed + 3) * .4; c = lerp(np.array([.105, .058, .030]), np.array([.30, .20, .115]), (t ** 1.6)[..., None]) * (.7 + .6 * n)[..., None]; warts = smooth(.62, .8, f(u * 11, v * 11, seed + 7) * .8 + .2 * n) * (1 - t) ** .3; c = lerp(c, np.array([.42, .36, .27]), warts[..., None] * .8); H = n * .3 + warts; ro = .5 + .3 * n; tr = z + .15
    elif kind == 'gills': a = np.arctan2(v, u); r = np.hypot(u, v); g = np.abs(np.sin(a * 46 + np.sin(r * 9) * .3)); c = np.array([.36, .29, .20]) * (.35 + .65 * g)[..., None]; H = g; ro = z + .8; tr = z + .3
    elif kind == 'stipe': n = f(u * 14, v * 1.5, seed) * .7 + f(u * 5, v * 7, seed + 2) * .3; c = lerp(np.array([.20, .14, .085]), np.array([.42, .35, .25]), n[..., None]); H = n; ro = z + .75; tr = z + .2
    else:
        yy = (v + 1) * .5; r = np.hypot(u * .92, (yy - 0) * 1.0); wv = f(u * 4, yy * 4, seed) * .10; rr = np.clip(r + wv, 0, 1.1); band = .5 + .5 * np.sin(rr * 34 + f(u * 3, yy * 3, seed + 4) * 3); 
        if kind == 'bracket': c = lerp(np.array([.075, .042, .025]), np.array([.26, .155, .075]), band[..., None]); edge = smooth(.84, .97, rr); c = lerp(c, np.array([.50, .42, .29]), edge[..., None]); n = f(u * 30, yy * 30, seed + 6); c = c * (.7 + .6 * n)[..., None]; H = band * .8 + n * .3; ro = .62 + .2 * n; tr = z + .05
        else: n = f(u * 70, yy * 50, seed); c = np.array([.40, .33, .22]) * (.55 + .5 * smooth(.3, .6, n))[..., None]; H = n; ro = z + .85; tr = z + .1
    gy, gx = np.gradient(H); k = 3.5; n_ = nrm(np.stack([-gx * k, -gy * k, np.ones_like(H)], -1)); return {'rgb': (c * .55).astype(np.float32), 'a': np.ones((h, w), np.float32), 'n': n_, 'rough': ro, 'trans': tr, 'ao': .7 + .3 * H}
def build(which, cells=None, quick=False, out=OUT):
    lay = LAY[which]; cache = os.path.join(ROOT, '.cache', 'flora'); os.makedirs(cache, exist_ok=True); A = Atlas('leaf_' + which); fp = f'{cache}/{which}.npz'
    if cells and os.path.exists(fp): d = np.load(fp); A.rgb, A.a, A.n, A.o = d['rgb'].astype(np.float32), d['a'].astype(np.float32), d['n'].astype(np.float32), d['o'].astype(np.float32)
    for k, (x, y, w, h, *box) in lay.items():
        if cells and k not in cells: continue
        t = time.time(); c = CELLS[k]()
        if isinstance(c, tuple): m = paint(c[1], c[2], w, h)
        else:
            Q = np.concatenate(c.P); x0, x1, y0, y1 = box; g = 1.0; ay = y0 if y0 >= -.1 else 0
            if y0 >= -.1: g = max(1., np.abs(Q[:, 0]).max() * 1.012 / x1, (Q[:, 1].max() * 1.012) / y1)
            else: g = max(1., np.abs(Q[:, 0]).max() * 1.012 / x1, Q[:, 1].max() * 1.012 / y1, Q[:, 1].min() * 1.012 / y0)
            if k in CULL:
                PP, LL, FF = np.concatenate(c.P), np.concatenate(c.L), np.concatenate(c.F); out_ = (np.abs(PP[:, 0]) > x1 * .985) | (PP[:, 1] > y1 * .985); badl = np.zeros(LL.max() + 1, bool); badl[LL[out_]] = True; c.F = [FF[~badl[LL[FF[:, 0]]]]]; g = 1.; print(f'   cull {k} {badl.mean():.2f}')
            box = [x0 * g, x1 * g, y0 * g, y1 * g]
            if g > 1.001: print(f'   fit {k} x{g:.2f}')
            m = render(c, w, h, box, 2 if quick else (4 if w * h <= 512 * 512 else 3))
        A.put((x, y, w, h), m); print(f'{k}: cover {m["a"].mean():.2f} tris {0 if isinstance(c, tuple) else sum(len(f) for f in c.F)} {time.time() - t:.1f}s', flush=True)
    np.savez(fp, rgb=A.rgb.astype(np.float16), a=A.a.astype(np.float16), n=A.n.astype(np.float16), o=A.o.astype(np.float16)); A.save(out); return A
def preview(which, path, scale=1024, bg=(.10, .10, .09)):
    """contact image: lit version over a neutral ground"""
    from PIL import Image
    c = np.asarray(Image.open(f'{OUT}/leaf_{which}_albedo.webp')).astype(np.float32) / 255; n = np.asarray(Image.open(f'{OUT}/leaf_{which}_normal.webp')).astype(np.float32) / 127.5 - 1; rgb = R.to_lin(c[..., :3]); l = nrm(np.array([-.45, -.5, .75])); d = np.clip((n * l).sum(-1), 0, 1)[..., None]; L = rgb * (d * 5.5 + .9) ; a = c[..., 3:]; im = L * a + np.array(bg) * (1 - a); im = R.to_srgb(im / (1 + im * .35)); Image.fromarray((im * 255).clip(0, 255).astype(np.uint8)).resize((scale, scale), Image.LANCZOS).save(path, quality=90)
if __name__ == '__main__':
    a = sys.argv[1:]; q = '--quick' in a; cells = a[a.index('--cells') + 1].split(',') if '--cells' in a else None; ws = [x for x in a if x in LAY] or list(LAY)
    for w in ws: build(w, cells, q); preview(w, f'{ROOT}/shots/flora/atlas_{w}.jpg', 1600)
