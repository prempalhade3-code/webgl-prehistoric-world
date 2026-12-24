"""Leaf / frond / needle cluster modelling (real geometry) and orthographic capture into atlas cells. Cluster space: x right, y towards the tip, z to the viewer, metres."""
import numpy as np
from core import nrm, rotv, perp, smooth, noise1, frames
import raster as R
# type deep(3) young(3) vein(3) under(3) nveins slope veinw rough trans quilt edge blotch   (linear reflectances)
MATS = {
 'kapok':   [0, .032, .058, .017, .062, .094, .024, .075, .100, .036, .060, .080, .042, 9, .55, .045, .50, .62, .22, .10, .10],
 'fig':     [0, .021, .041, .014, .044, .072, .019, .070, .092, .032, .052, .072, .035, 8, .45, .050, .36, .42, .26, .05, .06],
 'broad':   [0, .028, .048, .014, .058, .082, .020, .066, .088, .030, .055, .072, .036, 7, .60, .050, .46, .58, .26, .12, .12],
 'ginkgo':  [1, .046, .074, .018, .088, .112, .024, .080, .100, .030, .068, .090, .036, 13, .05, .0, .55, .75, .18, .14, .05],
 'under':   [0, .022, .044, .015, .042, .072, .020, .058, .082, .030, .046, .064, .032, 11, .70, .045, .42, .60, .30, .08, .10],
 'redwood': [4, .026, .046, .014, .056, .084, .020, .050, .074, .034, .046, .066, .036, 1, 0, .05, .58, .50, .10, .10, .02],
 'arauc':   [1, .017, .034, .013, .036, .056, .019, .034, .050, .024, .024, .040, .020, 5, .5, .0, .44, .16, .20, .30, .05],
 'vine':    [0, .024, .048, .014, .050, .082, .020, .078, .104, .034, .050, .070, .034, 6, .75, .055, .40, .55, .26, .08, .08],
 'fernep':  [0, .030, .056, .014, .062, .094, .022, .070, .096, .030, .050, .072, .034, 26, .20, .060, .46, .60, .20, .15, .06],
 'moss':    [4, .046, .060, .022, .080, .092, .036, .080, .090, .040, .050, .060, .026, 1, 0, .05, .85, .45, .05, .0, .0],
 'lichen':  [4, .085, .098, .062, .130, .140, .090, .120, .130, .080, .085, .098, .062, 1, 0, .05, .88, .45, .05, .0, .0],
 'twig':    [2, .060, .046, .032, .095, .078, .056, .040, .030, .021, .060, .046, .032, 1, 0, .1, .85, .0, .55, 0, 0],
 'greenstem': [2, .040, .056, .020, .070, .076, .030, .046, .056, .022, .04, .05, .02, 1, 0, .1, .60, .25, .20, 0, 0],
 'deadleaf': [0, .100, .062, .028, .150, .098, .044, .070, .044, .020, .120, .080, .040, 7, .6, .05, .80, .25, .40, .5, .4],
 'treefern': [0, .026, .052, .013, .058, .092, .021, .066, .086, .030, .050, .070, .034, 8, .60, .07, .50, .66, .24, .08, .04],
 'cycad':   [1, .020, .042, .014, .044, .070, .021, .046, .066, .026, .038, .056, .028, 5, .35, .0, .36, .26, .22, .16, .03],
 'palm':    [1, .027, .050, .016, .058, .084, .024, .072, .092, .036, .046, .064, .032, 7, .45, .0, .40, .44, .24, .20, .05],
 'swordfern': [0, .026, .052, .013, .060, .096, .021, .064, .090, .028, .048, .070, .032, 9, .35, .05, .48, .66, .26, .10, .05],
 'bracken': [0, .040, .066, .017, .078, .104, .026, .078, .100, .034, .058, .080, .038, 7, .55, .06, .60, .68, .24, .14, .06],
 'horsetail': [2, .030, .054, .022, .058, .086, .034, .028, .046, .020, .03, .05, .02, 1, 0, .1, .58, .40, .18, 0, 0],
 'gunnera': [5, .028, .050, .016, .052, .078, .023, .072, .092, .036, .056, .076, .038, 10, .85, .017, .60, .50, .13, .20, .16],
 'elephant': [0, .026, .056, .018, .050, .088, .026, .078, .110, .046, .050, .074, .036, 9, 1.05, .020, .42, .64, .14, .08, .06],
 'shrub1':  [0, .028, .046, .015, .054, .076, .022, .060, .080, .028, .056, .070, .040, 6, .55, .055, .48, .50, .26, .10, .14],
 'shrub2':  [0, .024, .046, .015, .050, .080, .020, .058, .084, .028, .046, .066, .032, 7, .60, .055, .42, .58, .30, .14, .14],
 'berry':   [3, .060, .008, .012, .130, .014, .014, .06, .01, .01, .06, .01, .01, 1, 0, .1, .24, .20, .0, 0, 0],
 'berryg':  [3, .070, .090, .024, .120, .090, .020, .06, .08, .02, .06, .08, .02, 1, 0, .1, .30, .25, .0, 0, 0],
 'petal':   [1, .420, .380, .270, .520, .430, .330, .360, .260, .200, .380, .340, .240, 7, .2, .0, .60, .70, .10, .22, .06],
 'petal2':  [1, .230, .090, .120, .340, .150, .160, .160, .050, .080, .220, .100, .120, 7, .2, .0, .60, .65, .10, .20, .06],
 'stamen':  [3, .360, .230, .040, .450, .300, .060, .3, .2, .04, .3, .2, .04, 1, 0, .1, .70, .30, .0, 0, 0],
 'flowerleaf': [0, .032, .056, .017, .058, .086, .024, .070, .094, .034, .050, .072, .034, 6, .65, .055, .52, .60, .30, .12, .12],
 'clubmoss': [4, .036, .062, .017, .078, .106, .026, .060, .084, .026, .046, .070, .026, 1, 0, .05, .60, .50, .10, .04, .0],
 'grass':   [1, .044, .068, .020, .084, .102, .030, .066, .086, .030, .050, .072, .026, 5, .5, .0, .56, .60, .20, .10, .05],
 'grassdry': [1, .150, .122, .060, .220, .182, .092, .180, .150, .080, .150, .125, .070, 5, .4, .0, .72, .50, .20, .10, .15],
 'reed':    [1, .038, .062, .022, .072, .094, .032, .062, .080, .032, .050, .068, .030, 6, .6, .0, .52, .52, .22, .18, .05],
 'seed':    [4, .170, .130, .070, .240, .190, .110, .15, .11, .06, .17, .13, .07, 1, 0, .05, .85, .40, .05, .0, .1],
 'lily':    [5, .034, .062, .017, .064, .094, .026, .080, .108, .040, .085, .050, .040, 5, .30, .030, .34, .40, .22, .20, .10],
 'litter':  [0, .085, .054, .027, .140, .094, .044, .060, .040, .020, .110, .078, .046, 7, .6, .05, .78, .15, .45, .4, .5],
}
NAMES = list(MATS); MT = np.array([MATS[k] for k in NAMES], np.float64); MID = {k: i for i, k in enumerate(NAMES)}
def _pad(): return MT
# ---- outlines: half width (0..1) along v (0 base .. 1 tip)
def ell(v, a=.9, b=.85, tip=0.): v = np.asarray(v, float); w = np.sin(np.pi * np.clip(v, 0, 1) ** a) ** b; return np.maximum(w * (1 - tip * smooth(.62, .92, v)) , 0) if tip else np.maximum(w, 0)
def lance(v): v = np.asarray(v, float); return np.clip(np.sin(np.pi * v ** .62) ** .9, 0, 1) * (1 - .25 * v)
def linear(v): v = np.asarray(v, float); return np.minimum(1, v * 9 + .45) * np.clip((1 - v) * 3.2, 0, 1) ** .7
def obov(v): v = np.asarray(v, float); return np.clip(np.sin(np.pi * np.clip(v, 0, 1) ** 1.6), 0, 1) ** .75
def cord(v): v = np.asarray(v, float); return np.clip((1 - v) ** .75 * (v + .08) ** .32 * 1.45, 0, 1)
def triang(v): v = np.asarray(v, float); return np.clip((1 - v) ** .85, 0, 1) * np.minimum(1, .7 + v * 4)
class Cluster:
    def __init__(s, seed=0): s.rng = np.random.default_rng(seed); s.P, s.N, s.T, s.UV, s.L, s.F, s.tab = [], [], [], [], [], [], []; s.nv = 0; s.nl = 0
    def _push(s, P, N, T, UV, L, F, tab): s.P.append(P); s.N.append(N); s.T.append(T); s.UV.append(UV); s.L.append(L + s.nl); s.F.append(F + s.nv); s.tab.append(tab); s.nv += len(P); s.nl += len(tab)
    def leaves(s, base, d, n, L, W, mat, outline=ell, fold=.18, curl=.35, wave=.05, nu=4, nv=8, hue=None, age=None, dead=None, damage=None, bright=None, twist=0., serr=None, halfside=None, fan=0.):
        """vectorised leaves. base,d,n (k,3); L,W (k). halfside: asymmetry fn(u,v)->x multiplier"""
        base = np.atleast_2d(np.asarray(base, float)); k = len(base); f = lambda x: np.broadcast_to(np.asarray(x, float), (k,)); d = nrm(np.broadcast_to(d, (k, 3))); n = np.broadcast_to(np.asarray(n, float), (k, 3)); n = nrm(n - d * np.sum(n * d, -1, keepdims=True)); S = np.cross(d, n); L, W, fold, curl, wave = map(f, (L, W, fold, curl, wave)); rng = s.rng
        v = np.linspace(0, 1, nv + 1); u = np.linspace(-1, 1, nu + 1); w = outline(v) if serr is None else outline(v) * serr(v); a = curl[:, None] * (v[None] ** 1.3) * 1.6; dl = np.diff(v, prepend=0.)
        my = np.cumsum(np.cos(a) * dl, 1); mz = -np.cumsum(np.sin(a) * dl, 1); seed = rng.uniform(0, 50, k)
        U, V = np.meshgrid(u, v); X = U[None] * w[None, :, None] * W[:, None, None]
        if halfside is not None: X = X * halfside(U, V)[None]
        Yf = 0.
        if fan: lob = 1 - .13 * np.exp(-(U / .09) ** 2) * (V > .6) + .035 * np.sin(U * 17) * V; X = np.sin(U * fan)[None] * (V * lob)[None] * L[:, None, None]; Yf = ((np.cos(U * fan) * lob - 1) * V)[None] * L[:, None, None]
        Zf = np.abs(X) * fold[:, None, None] + wave[:, None, None] * W[:, None, None] * np.sin(V[None] * 11 + seed[:, None, None] + U[None] * 1.3) * U[None] ** 2
        tw = np.asarray(twist) * V[None] if np.ndim(twist) == 0 else np.asarray(twist)[:, None, None] * V[None]; Xc, Zc = X * np.cos(tw) - Zf * np.sin(tw), X * np.sin(tw) + Zf * np.cos(tw)
        up = np.stack([np.zeros_like(a), np.sin(a), np.cos(a)], -1)   # local normal of the bent midrib in (S,d,n)
        P = Xc[..., None] * S[:, None, None] + (my[:, :, None] * L[:, None, None] + Yf + Zc * up[:, :, None, 1])[..., None] * d[:, None, None] + (mz[:, :, None] * L[:, None, None] + Zc * up[:, :, None, 2])[..., None] * n[:, None, None] + base[:, None, None]
        dU = np.gradient(P, axis=2); dV = np.gradient(P, axis=1); bad = np.linalg.norm(dU, axis=-1) < 1e-7; dU[bad] = (np.broadcast_to(S[:, None, None], P.shape))[bad] * 1e-3; N = nrm(np.cross(dU, dV)); T = nrm(dV)
        g = (nv + 1) * (nu + 1); i = np.arange(nv)[:, None] * (nu + 1) + np.arange(nu)[None]; q = np.stack([np.stack([i, i + 1, i + nu + 1], -1), np.stack([i + 1, i + nu + 2, i + nu + 1], -1)], 2).reshape(-1, 3); F = (q[None] + np.arange(k)[:, None, None] * g).reshape(-1, 3)
        uv = np.broadcast_to(np.stack([U, V], -1), (k, nv + 1, nu + 1, 2)).reshape(-1, 2); f2 = lambda x, dflt: dflt() if x is None else f(x)
        tab = np.stack([np.full(k, MID[mat], float), f2(hue, lambda: rng.beta(1.6, 2.6, k)), f2(age, lambda: np.where(rng.random(k) < .025, rng.uniform(.5, .95, k), rng.uniform(0, .25, k))), f2(dead, lambda: np.where(rng.random(k) < .010, rng.uniform(.5, 1, k), 0.)), W, L, seed, f2(damage, lambda: np.where(rng.random(k) < .3, rng.uniform(.1, .8, k), 0.)), f2(bright, lambda: rng.uniform(.82, 1.18, k))], -1)
        s._push(P.reshape(-1, 3), N.reshape(-1, 3), T.reshape(-1, 3), uv, np.repeat(np.arange(k), g), F, tab); return s
    def stem(s, path, r0, r1=None, mat='twig', bright=1., hue=None):
        path = np.asarray(path, float); r1 = r0 * .5 if r1 is None else r1; n = len(path); T, _, _ = frames(path); S = np.cross(T, [0, 0, 1.]); bad = np.linalg.norm(S, axis=-1) < .05; S[bad] = [1, 0, 0]; S = nrm(S); B = np.cross(S, T); r = np.linspace(r0, r1, n)[:, None, None]; th = np.linspace(-np.pi * .5, np.pi * .5, 5); D = np.sin(th)[None, :, None] * S[:, None] + np.cos(th)[None, :, None] * B[:, None]; P = path[:, None] + D * r
        ln = np.r_[0, np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))]; UV = np.stack([np.broadcast_to(th / (np.pi * .5), (n, 5)), np.repeat((ln / max(ln[-1], 1e-6))[:, None], 5, 1)], -1); i = np.arange(n - 1)[:, None] * 5 + np.arange(4)[None]; F = np.stack([np.stack([i, i + 1, i + 5], -1), np.stack([i + 1, i + 6, i + 5], -1)], 2).reshape(-1, 3)
        s._push(P.reshape(-1, 3), D.reshape(-1, 3), np.repeat(T, 5, 0), UV.reshape(-1, 2), np.zeros(n * 5, int), F, np.array([[MID[mat], s.rng.random() if hue is None else hue, 0, 0, r0, ln[-1], s.rng.uniform(0, 50), 0, bright]])); return s
    def ball(s, c, r, mat, hue=None, squash=1.):
        th = np.linspace(0, np.pi, 7); ph = np.linspace(0, 2 * np.pi, 11); A, B = np.meshgrid(th, ph, indexing='ij'); D = np.stack([np.sin(A) * np.cos(B), np.cos(A), np.sin(A) * np.sin(B)], -1); P = np.asarray(c) + D * r * [1, squash, 1]; i = np.arange(6)[:, None] * 11 + np.arange(10)[None]; F = np.stack([np.stack([i, i + 11, i + 1], -1), np.stack([i + 1, i + 11, i + 12], -1)], 2).reshape(-1, 3)
        T = nrm(np.stack([np.cos(A) * np.cos(B), -np.sin(A), np.cos(A) * np.sin(B)], -1) + 1e-6); s._push(P.reshape(-1, 3), D.reshape(-1, 3), T.reshape(-1, 3), np.stack([B / np.pi - 1, A / np.pi], -1).reshape(-1, 2), np.zeros(77, int), F, np.array([[MID[mat], s.rng.random() if hue is None else hue, 0, 0, r, r * 2, s.rng.uniform(0, 50), 0, s.rng.uniform(.8, 1.15)]])); return s
    def arr(s): return [np.concatenate(x) for x in (s.P, s.N, s.T, s.UV, s.L, s.F, s.tab)]
    def put(s, o, t=(0, 0, 0), d=(0, 1, 0), n=(0, 0, 1), k=1., bright=1.):
        """instance another cluster: its +y goes to d, +z towards n"""
        P, N, T, UV, L, F, tab = o if isinstance(o, list) else o.arr(); d = nrm(np.asarray(d, float)); n = np.asarray(n, float); n = nrm(n - d * np.dot(n, d)); S = np.cross(d, n); M = np.stack([S, d, n], 0); tab = tab.copy(); tab[:, 4:6] *= k; tab[:, 6] += s.rng.uniform(0, 20); tab[:, 8] *= bright; tab[:, 1] = np.clip(tab[:, 1] + s.rng.normal(0, .08), 0, 1)
        s._push(P @ M * k + np.asarray(t), N @ M, T @ M, UV, L, F, tab); return s
def render(cl, w, h, box, ss=4, aok=.95, aorad=None, bake=.45):
    """box=(x0,x1,y0,y1) metres mapped onto w x h px. -> dict of float maps"""
    P, N, T, UV, L, F, tab = cl.arr(); x0, x1, y0, y1 = box; sx, sy = w * ss / (x1 - x0), h * ss / (y1 - y0); k = (sx * sy) ** .5; Q = np.stack([(P[:, 0] - x0) * sx, (y1 - P[:, 1]) * sy, P[:, 2] * k], -1).astype(np.float32); tab = tab.copy(); tab[:, 4:6] *= k / ss
    tid, b1, b2, zb = R.raster(Q, F.astype(np.int64), w * ss, h * ss); O = R.shade(tid, b1, b2, zb, F.astype(np.int64), N.astype(np.float32), T.astype(np.float32), UV.astype(np.float32), L.astype(np.int64), tab, MT, ss); del tid, b1, b2, zb
    A = O[..., 3]; Z = O[..., 9] / ss; Z = np.where(A > 0, Z, -1e6).astype(np.float32); ao = R.depth_ao(Z, A, np.array(aorad or [1.5, 3, 6, 11, 20, 34], np.float32) * (max(w, h) / 512), aok)
    zz = Z[A > 0]; lo, hi = np.percentile(zz, [2, 98]) if len(zz) else (0, 1); dep = np.clip((Z - lo) / max(hi - lo, 1e-3), 0, 1); rgb = O[..., :3] * (1 - bake * (1 - ao))[..., None] * (.80 + .22 * dep)[..., None]
    return {'rgb': rgb, 'a': A, 'n': np.stack([O[..., 4], -O[..., 5], O[..., 6]], -1), 'rough': O[..., 7], 'trans': O[..., 8], 'ao': ao}
class Atlas:
    def __init__(s, name, size=2048): s.name = name; s.size = size; s.rgb = np.zeros((size, size, 3), np.float32); s.a = np.zeros((size, size), np.float32); s.n = np.zeros((size, size, 3), np.float32); s.n[..., 2] = 1; s.o = np.zeros((size, size, 3), np.float32); s.o[...] = [1, .6, .4]; s.done = np.zeros((size, size), bool)
    def put(s, rect, m):
        x, y, w, h = rect; sl = np.s_[y:y + h, x:x + w]; A = m['a']; ms = np.clip(A, 0, 1); s.rgb[sl] = R.dilate(m['rgb'].astype(np.float32), ms); s.a[sl] = A; n = R.dilate(m['n'].astype(np.float32), ms); s.n[sl] = nrm(n); o = np.stack([m['ao'], m['rough'], m['trans']], -1).astype(np.float32); s.o[sl] = R.dilate(o, ms); s.done[sl] = True
    def save(s, out, q=90):
        from PIL import Image
        c = np.dstack([R.to_srgb(s.rgb), s.a]); Image.fromarray((np.clip(c, 0, 1) * 255 + .5).astype(np.uint8), 'RGBA').save(f'{out}/{s.name}_albedo.webp', quality=q, alpha_quality=90, method=4, exact=True)
        Image.fromarray(((s.n * .5 + .5) * 255 + .5).clip(0, 255).astype(np.uint8), 'RGB').save(f'{out}/{s.name}_normal.webp', quality=q, method=4)
        im = Image.fromarray((s.o * 255 + .5).clip(0, 255).astype(np.uint8), 'RGB').resize((s.size // 2,) * 2, Image.BOX); im.save(f'{out}/{s.name}_orm.webp', quality=q - 4, method=4)
