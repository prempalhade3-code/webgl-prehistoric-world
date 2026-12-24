"""Offline look-dev: perspective render of GLBs with the engine's lighting model (sun+shadow map, sky ambient x AO, translucency, AgX). No GPU / browser lock.
from preview import view; view([dict(id='kapok',x=0,z=0)], cam, target, out, fov=50)"""
import sys, os
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); os.environ.setdefault('NUMBA_CACHE_DIR', ROOT + '/.cache/numba'); sys.pycache_prefix = ROOT + '/.cache/pyc'; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, json
from PIL import Image
from core import *
import raster as R
_c = {}
def img(f, srgb=False):
    if f not in _c: a = np.asarray(Image.open(f'{OUT}/{f}').convert('RGBA')).astype(np.float32) / 255; a = a.copy(); a[..., :3] = R.to_lin(a[..., :3]) if srgb else a[..., :3]; _c[f] = a
    return _c[f]
def mips(f, srgb, k):
    q = (f, srgb, k)
    if q not in _c: a = img(f, srgb); s = 2 ** k; h = a.shape[0] // s; _c[q] = a.reshape(h, s, h, s, 4).mean((1, 3)) if k else a
    return _c[q]
def agx(c):
    M = np.array([[.842479062253094, .0423282422610123, .0423756549057051], [.0784335999999992, .878468636469772, .0784336], [.0792237451477643, .0791661274605434, .879142973793104]]); c = c @ M; c = np.clip((np.log2(np.maximum(c, 1e-10)) + 12.47393) / 16.5, 0, 1); x2 = c * c; x4 = x2 * x2; c = 15.5 * x4 * x2 - 40.14 * x4 * c + 31.96 * x4 - 6.868 * x2 * c + .4298 * x2 + .1191 * c - .00232; l = (c @ np.array([.2126, .7152, .0722]))[..., None]; c = np.maximum(c, 0) ** 1.22; c = l + 1.28 * (c - l); N = np.array([[1.19687900512017, -.0528968517574562, -.0529716355144438], [-.0980208811401368, 1.15190312990417, -.0980434501171241], [-.0990297440797205, -.0989611768448433, 1.15107367264116]]); return np.clip(c @ N, 0, 1)
def scene(items, M):
    S = {s['id']: s for s in M['species']}; out = [[] for _ in range(7)]; n = 0; g_ = {}
    for q in items:
        s = S[q['id']]; G = g_.setdefault(q['id'], read_glb(f"{OUT}/{s['glb']}")); g = G[f"v{q.get('v', 0)}_lod{q.get('lod', 0)}"]; a = q.get('rot', 0); Rm = np.array([[np.cos(a), 0, np.sin(a)], [0, 1, 0], [-np.sin(a), 0, np.cos(a)]]); k = q.get('s', 1)
        for m in ('bark', 'leaf'):
            if m in g: P, N, U, C, F = g[m]; mid = (100 + s['leafLayer']) if m == 'leaf' else (s['barkLayer'] or 0); [o.append(x) for o, x in zip(out, (P @ Rm.T * k + [q.get('x', 0), q.get('y', 0), q.get('z', 0)], N @ Rm.T, U, C, F + n, np.full(len(F), mid)))]; n += len(P)
    return [np.concatenate(o) for o in out[:6]]
def rast(P, U, F, mid, M, W, H, px):
    leaf = (mid >= 100).astype(np.int64); A = np.zeros((1, 1), np.float32); res = None
    for lay in np.unique(mid):
        m = mid == lay; f = F[m]; t = M['textures']['leaf'][lay - 100] if lay >= 100 else None
        if t is not None: A = mips(t['albedo'], True, px)[..., 3]
        tid, b1, b2, zb = R.raster_tex(P, f, U.astype(np.float32), leaf[m], None, A.astype(np.float32), None, 0, W, H, 3.); idx = np.where(m)[0]; tid = np.where(tid >= 0, idx[np.maximum(tid, 0)], -1)
        if res is None: res = [tid, b1, b2, zb]
        else: w = zb > res[3]; res = [np.where(w, a, b) for a, b in zip((tid, b1, b2, zb), res)]
    return res
def view(items, cam, tgt, out, fov=50, w=860, h=484, ss=2, sun=(-.5, .75, .45), human=None, mip=None, overcast=False):
    M = json.load(open(OUT + '/flora.json')); P, N, U, C, F, mid = scene(items, M); gm = 26.; n0 = len(P); mid = np.r_[mid, 8, 8]; gq = np.array([[-gm, 0, -gm], [gm, 0, -gm], [gm, 0, gm], [-gm, 0, gm]]); g2 = []; k = 80; xs = np.sign(np.linspace(-1, 1, k + 1)) * np.abs(np.linspace(-1, 1, k + 1)) ** 1.8 * 140; gx, gz = np.meshgrid(xs, xs); GP = np.stack([gx, 0 * gx, gz], -1).reshape(-1, 3); i = np.arange(k)[:, None] * (k + 1) + np.arange(k)[None]; GF = np.stack([np.stack([i, i + k + 1, i + 1], -1), np.stack([i + 1, i + k + 1, i + k + 2], -1)], 2).reshape(-1, 3)
    P = np.vstack([P, GP]); N = np.vstack([N, np.tile([0, 1., 0], (len(GP), 1))]); U = np.vstack([U, GP[:, [0, 2]] / 1.5]); C = np.vstack([C, np.tile([0, 0, 1., 0], (len(GP), 1))]); F = np.vstack([F, GF + n0]); mid = np.r_[mid[:-2], np.full(len(GF), 7)]; 
    cam = np.asarray(cam, float); f = nrm(np.asarray(tgt, float) - cam); r = nrm(np.cross(f, UP)); u = np.cross(r, f); W, H = w * ss, h * ss; q = P - cam; z = q @ f; fl = H / 2 / np.tan(np.radians(fov) / 2); bad = z < .15; zc = np.maximum(z, .15); Q = np.stack([q @ r / zc * fl + W / 2, H / 2 - q @ u / zc * fl, -1. / zc * -1000], -1).astype(np.float32); FF = F[~bad[F].any(1)]; mm = mid[~bad[F].any(1)]; gface = (np.arange(len(F)) >= len(F) - len(GF))[~bad[F].any(1)]; D = np.median(z[:n0]); mp = int(np.clip(np.log2(max(1, 300 * D / fl)), 0, 5)) if mip is None else mip
    tid, b1, b2, zb = rast(Q, U, FF, mm, M, W, H, mp); hit = tid >= 0; t = tid[hit]; w1, w2 = b1[hit][:, None], b2[hit][:, None]; w0 = 1 - w1 - w2; ix = FF[t]; iz = 1 / zc[ix]; pw = np.concatenate([w0, w1, w2], 1) * iz; pw /= pw.sum(1, keepdims=True); mix = lambda A: (A[ix] * pw[..., None]).sum(1); p, nn, uv, c = mix(P), nrm(mix(N)), mix(U), mix(C); ml = mm[t]
    # sun shadow map
    s = nrm(np.array(sun, float)); a = nrm(np.cross(s, UP)); b = np.cross(a, s); cc = P[:n0].mean(0); ext = np.abs(P[:n0] - cc).max() * 1.35 + 1; SR = 2048; sp = np.stack([((P - cc) @ a / ext * .5 + .5) * SR, ((P - cc) @ b / ext * .5 + .5) * SR, (P - cc) @ s], -1).astype(np.float32); zs = rast(sp, U, F, mid, M, SR, SR, int(np.clip(np.log2(400 * ext / SR), 0, 5)))[3]; pq = p + nn * .02 * ext / 10; sx, sy, sz = ((pq - cc) @ a / ext * .5 + .5) * SR, ((pq - cc) @ b / ext * .5 + .5) * SR, (pq - cc) @ s; sh = 0; rr = np.random.default_rng(0)
    for _ in range(6): j = rr.normal(0, 1.1, (2, len(p))); X, Y = (sx + j[0]).astype(int).clip(0, SR - 1), (sy + j[1]).astype(int).clip(0, SR - 1); sh = sh + (zs[Y, X] < sz + .012 * ext / 10 + .02)
    sh = np.where((sx < 2) | (sy < 2) | (sx > SR - 3) | (sy > SR - 3), 1., sh / 6.); rgb = np.zeros((len(t), 3)); orm = np.zeros((len(t), 3)); mn = np.zeros((len(t), 3))
    for lay in np.unique(ml):
        g = ml == lay; T = M['textures']['leaf'][lay - 100] if lay >= 100 else M['textures']['bark'][lay]; smp = lambda f, srgb, k: (lambda A: A[(uv[g, 1] * A.shape[0]).astype(int) % A.shape[0], (uv[g, 0] * A.shape[1]).astype(int) % A.shape[1]][:, :3])(mips(f, srgb, k)); k = mp if lay >= 100 else min(mp, 5); rgb[g] = smp(T['albedo'], True, k); orm[g] = smp(T['orm'], False, max(0, k - (1 if lay >= 100 else 0))); mn[g] = smp(T['normal'], False, k) * 2 - 1
    leaf = ml >= 100; gr = gface[t]; e1, e2 = P[ix[:, 1]] - P[ix[:, 0]], P[ix[:, 2]] - P[ix[:, 0]]; d1, d2 = U[ix[:, 1]] - U[ix[:, 0]], U[ix[:, 2]] - U[ix[:, 0]]; det = d1[:, 0] * d2[:, 1] - d2[:, 0] * d1[:, 1]; det = np.where(np.abs(det) < 1e-12, 1e-12, det)[:, None]; Tn = (e1 * d2[:, 1:] - e2 * d1[:, 1:]) / det; Bn = (e2 * d1[:, :1] - e1 * d2[:, :1]) / det; fn = np.cross(e1, e2); vd = nrm(cam - p); back = np.where(leaf & (np.sum(np.cross(Tn, Bn) * nn, -1) < 0), 1., 1.)[:, None]; Tn = nrm(Tn - nn * np.sum(Tn * nn, -1, keepdims=True)); Bn = nrm(Bn - nn * np.sum(Bn * nn, -1, keepdims=True)); nm = nrm(Tn * mn[:, :1] + Bn * mn[:, 1:2] + nn * np.maximum(mn[:, 2:], .1)); ao = c[:, 2] * np.where(leaf, .2 + .8 * orm[:, 0], orm[:, 0]); alb = np.where(leaf[:, None], rgb * (.72 + .28 * c[:, 2:3]), rgb); S = np.array([6.2, 5.4, 4.3]) * (.05 if overcast else 1); nl = np.sum(nm * s, -1); hd = nrm(vd + s); rough = np.clip(orm[:, 1], .2, 1); al = rough ** 2; nh = np.clip(np.sum(nm * hd, -1), 0, 1); Dg = al ** 2 / (np.pi * ((nh ** 2 * (al ** 2 - 1) + 1) ** 2)); spec = .04 * Dg / (4 * np.maximum(.25, np.clip(nl, .1, 1))); L = (alb + spec[:, None] * .8) * (np.clip(nl, 0, 1) * sh)[:, None] * S * 1.; tr = alb * np.array([1.5, 1.6, .6]) * (orm[:, 2] * 1.2)[:, None] * leaf[:, None]; bk = np.clip(-nl * .75 + .25, 0, 1); fw = np.clip(-(vd @ s), 0, 1) ** 5; L += S * tr * ((bk * .30 + fw * .55) * .5 * sh)[:, None]; up = nm[:, 1:2] * .5 + .5; sky = np.array([.16, .17, .12]) * (1 - up) + np.array([.40, .53, .74]) * up; L += alb * sky * ao[:, None] * 1.; L[gr] = (L[gr] @ np.array([.4, .5, .1]))[:, None] * np.array([1.1, .85, .6]) * .8
    if not overcast: pass
    O = np.zeros((H, W, 3)); yy = np.linspace(1, 0, H)[:, None, None]; O[:] = np.array([.62, .74, .88]) * (1 - .45 * yy); O[hit] = L; hz = 1 - np.exp(-z.mean() * 0); im = agx(O.reshape(h, ss, w, ss, 3).clip(0, 8).mean((1, 3))); Image.fromarray((im * 255 + .5).astype(np.uint8)).save(out, quality=92)
def grid(views, out, cols=3, w=860, h=484):
    """views: list of (items, cam, target, kw)"""
    L = []
    for i, (a, b, c, k) in enumerate(views): f = f'{ROOT}/shots/flora/_p{i}.jpg'; view(a, b, c, f, w=w, h=h, **k); L.append(Image.open(f))
    S = Image.new('RGB', (w * cols, h * -(-len(L) // cols))); [S.paste(x, (i % cols * w, i // cols * h)) for i, x in enumerate(L)]; S.save(out, quality=88)
def I(id, x=0, z=0, v=0, lod=0, **k): return dict(id=id, x=x, z=z, v=v, lod=lod, **k)
SETS = {
 'main': [([I('kapok')], [0, 1.8, 62], [0, 25, 0], dict(fov=58)), ([I('kapok')], [9, 1.7, 9], [0, 3.5, 0], dict(fov=62)), ([I('broadleaf', -9), I('broadleaf', 9, v=1)], [0, 1.8, 30], [0, 12.5, 0], dict(fov=55)), ([I('araucaria', -10), I('redwood', 10)], [0, 1.8, 50], [0, 20.5, 0], dict(fov=52)), ([I('treefern', -3), I('treefern', 3, 1, 1)], [0, 1.7, 10], [0, 4, 0], dict(fov=55)), ([I('fig')], [0, 1.8, 40], [0, 14, 0], dict(fov=58)), ([I('ginkgo', -7), I('ginkgo', 7, v=1)], [0, 1.8, 26], [0, 10.5, 0], dict(fov=52)), ([I('understory', -3), I('understory', 3, v=1)], [0, 1.7, 10], [0, 3.4, 0], dict(fov=48)), ([I('palm', -3), I('palm', 3, 1, 1)], [0, 1.7, 13], [0, 5, 0], dict(fov=52))],
 'low': [([I('swordfern', -1.6), I('swordfern', .1, v=1), I('bracken', 1.7), I('gunnera', -1, -3.2), I('elephantear', 2, -2.6), I('berrybush', 4.4, -3), I('shrub', -4.6, -3)], [0, 1.6, 4.4], [0, .7, -1], dict(fov=60)), ([I('grass', -2), I('grass', -1.2, v=1), I('savanna', 0), I('reed', 1.8), I('flower', -1.6, 1), I('flower', -.7, 1, 1), I('clubmoss', .3, 1.2), I('seedling', 1.2, 1.2), I('mushrooms', -.2, 1.9), I('debris', 3.4)], [0, 1.6, 4.6], [0, .6, 0], dict(fov=52)), ([I('log', -1), I('hollowlog', 4.6, -4.4, rot=.6), I('stump', -5, -3.5)], [1, 1.8, 7.5], [0, .7, -1], dict(fov=62)), ([I('horsetail', -2.5), I('horsetail', 1, v=1), I('calamites', 5, -3)], [0, 1.7, 11], [0, 3.6, 0], dict(fov=55)), ([I('cycad', -2), I('cycad', .7, v=1), I('fanpalm', 3)], [0, 1.6, 5.6], [.5, 1.2, 0], dict(fov=52)), ([I('snag', -4), I('snag', 3, v=1), I('liana', 0)], [0, 1.7, 19], [0, 8, 0], dict(fov=52)), ([I('lilypad'), I('pickerel', 2), I('pickerel', -2.3)], [0, 1.6, 4], [0, .1, 0], dict(fov=50)), ([I('understory', -1.2)], [0, 1.6, 3.4], [-1, 3, 0], dict(fov=60)), ([I('swordfern', 0)], [0, 1.1, 1.5], [0, .3, 0], dict(fov=55))],
}
SETS['close'] = [
 ([I('kapok', 0)], [5, 1.7, 13], [0, 4.5, 0], dict(fov=62)),
 ([I('shrub', -.9), I('berrybush', 1.1)], [0, 1.5, 2.6], [0, .85, 0], dict(fov=58)),
 ([I('swordfern', -.8), I('bracken', 1., .1)], [0, 1.4, 2.2], [0, .4, 0], dict(fov=58)),
 ([I('treefern', 0)], [1.2, 1.7, 3.4], [0, 5, 0], dict(fov=70)),
 ([I('gunnera', -1.2), I('elephantear', 1.2)], [0, 1.6, 3.2], [0, .9, 0], dict(fov=58)),
 ([I('fig', 0)], [6, 1.7, 13], [0, 7, 0], dict(fov=75)),
 ([I('log', 0)], [1.5, 1.6, 4], [0, .6, 0], dict(fov=60)),
 ([I('stump', -2), I('hollowlog', 2.6, rot=1.2)], [0, 1.7, 5], [0, .7, 0], dict(fov=60)),
 ([I('araucaria', 0)], [4, 1.7, 9], [0, 22, 0], dict(fov=75))]
SETS['lod'] = [([I(k, -d), I(k, 0, lod=1), I(k, d, lod=2)], [0, h * .15, c], [0, h * .5, 0], dict(fov=55)) for k, d, h, c in (
 ('kapok', 46, 52, 100), ('fig', 46, 30, 90), ('broadleaf', 17, 25, 42), ('araucaria', 17, 40, 58), ('redwood', 17, 41, 58), ('ginkgo', 14, 22, 36), ('understory', 6, 6, 13), ('treefern', 7, 8, 15), ('shrub', 2.6, 1.8, 5))]
SETS['fix'] = [
 ([I('broadleaf', -1.6), I('araucaria', 1.8)], [0, 1.7, 7.5], [0, 3.6, 0], dict(fov=62)),
 ([I('flatcrown', -9), I('flatcrown', 9, v=1)], [0, 1.7, 21], [0, 5, 0], dict(fov=60)),
 ([I('flatcrown', 0)], [2, 1.7, 7], [0, 5.5, 0], dict(fov=75)),
 ([I('gunnera', -1.2), I('elephantear', 1.2)], [0, 1.6, 3.2], [0, .9, 0], dict(fov=58)),
 ([I('log', 0)], [1.5, 1.6, 4], [0, .6, 0], dict(fov=60)),
 ([I('stump', -2), I('hollowlog', 2.6, rot=1.2)], [0, 1.7, 5], [0, .7, 0], dict(fov=60)),
 ([I('ginkgo', -2), I('redwood', 2.5)], [0, 1.7, 8.5], [0, 3.6, 0], dict(fov=62)),
 ([I('fig', 0)], [0, 1.8, 48], [0, 14, 0], dict(fov=55)),
 ([I('flatcrown', -13), I('flatcrown', 0, lod=1), I('flatcrown', 13, lod=2)], [0, 2, 30], [0, 5, 0], dict(fov=55))]
if __name__ == '__main__':
    for s in sys.argv[1:]: grid(SETS[s], f'{ROOT}/shots/flora/p_{s}.jpg')
