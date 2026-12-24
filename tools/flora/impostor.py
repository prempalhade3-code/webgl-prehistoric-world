"""Impostor atlases from lod0 GLBs with the software rasteriser: 8 azimuths x 4 elevations per variant. python tools/flora/impostor.py [--only kapok] [--cell 128]"""
import sys, os
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); os.environ.setdefault('NUMBA_CACHE_DIR', ROOT + '/.cache/numba'); sys.pycache_prefix = ROOT + '/.cache/pyc'; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, json, time
from PIL import Image
from core import *
import raster as R
ELEV = [3, 20, 43, 68]; COLS = 8; SS = 4
_t = {}
def tex(f, mip, srgb=False):
    k = (f, mip)
    if k not in _t:
        im = np.asarray(Image.open(f'{OUT}/{f}').convert('RGBA')).astype(np.float32) / 255; c = R.to_lin(im[..., :3]) if srgb else im[..., :3]; a = im[..., 3:]; c = c * a; q = 2 ** mip; h = im.shape[0] // q; f_ = lambda x: x.reshape(h, q, h, q, -1).mean((1, 3)); a2 = f_(a); _t[k] = (f_(c) / np.maximum(a2, 1e-3), a2[..., 0])
    return _t[k]
def bake(sp, M, cell):
    G = read_glb(f"{OUT}/{sp['glb']}"); rows = []; nr = []; sizes = []
    for v in range(sp['variants']):
        g = G[f'v{v}_lod0']; P, N, U, C, F, K = [], [], [], [], [], []; n = 0
        for k, m in (('bark', 0), ('leaf', 1)):
            if k in g: p, nn, u, c, f = g[k]; P.append(p); N.append(nn); U.append(u); C.append(c); F.append(f + n); K.append(np.full(len(f), m)); n += len(p)
        P, N, U, C, F, K = map(np.concatenate, (P, N, U, C, F, K)); P = P.astype(float); h0 = P[:, 1].max() / 2; vis = P[:, 1] > -.3; Rr = np.hypot(P[:, 0], P[:, 2]).max(); W = 2 * Rr * 1.02; H = 0
        for e in ELEV: a = np.radians(e); H = max(H, 2 * (h0 * np.cos(a) + Rr * np.sin(a) * .92))
        H *= 1.02; sizes.append([round(float(W), 2), round(float(H), 2)]); mip = int(np.clip(np.log2(200 / (cell * SS / H)), 0, 5)); LA, La = tex(M['textures']['leaf'][sp['leafLayer']]['albedo'], mip, True); BA = tex(M['textures']['bark'][sp['barkLayer']]['albedo'], 3, True)[0] if sp['barkLayer'] is not None else None
        for e in ELEV:
            Q = []; FF = []; el = np.radians(e)
            for a in range(COLS):
                az = a / COLS * 2 * np.pi; f = V(np.cos(az) * np.cos(el), np.sin(el), np.sin(az) * np.cos(el)); r = V(np.sin(az), 0, -np.cos(az)); u = np.cross(f, r); q = P - [0, h0, 0]; Q.append(np.stack([(q @ r / W + .5 + a) * cell * SS, (.5 - q @ u / H) * cell * SS, q @ f], -1)); FF.append(F + a * len(P))
            Q = np.concatenate(Q).astype(np.float32); FF = np.concatenate(FF); KK = np.tile(K, COLS); UU = np.tile(U, (COLS, 1)).astype(np.float32); tid, b1, b2, zb = R.raster_tex(Q, FF, UU, KK, None, La, None, 0, cell * SS * COLS, cell * SS, e); hit = tid >= 0; t = tid[hit]; w1, w2 = b1[hit][:, None], b2[hit][:, None]; w0 = 1 - w1 - w2; ix = FF[t]; mix = lambda A: A[ix[:, 0] % len(P)] * w0 + A[ix[:, 1] % len(P)] * w1 + A[ix[:, 2] % len(P)] * w2; uv = mix(U); nn = nrm(mix(N)); c = mix(C); leaf = KK[t] == 1; rgb = np.zeros((len(t), 3)); s = LA.shape[0]; rgb[leaf] = LA[np.clip((uv[leaf, 1] * s).astype(int), 0, s - 1), np.clip((uv[leaf, 0] * s).astype(int), 0, s - 1)]
            if BA is not None: s = BA.shape[0]; b = ~leaf; rgb[b] = BA[(uv[b, 1] * s).astype(int) % s, (uv[b, 0] * s).astype(int) % s]
            rgb = rgb * (.72 + .28 * c[:, 2:3]); O = np.zeros(tid.shape + (8,), np.float32); O[hit] = np.concatenate([rgb, np.ones((len(t), 1)), nn, c[:, 2:3]], -1); O = O.reshape(cell, SS, cell * COLS, SS, 8).mean((1, 3)); A = O[..., 3]; i = np.maximum(A, 1e-4)[..., None]; col = R.dilate((O[..., :3] / i).astype(np.float32), np.clip(A, 0, 1)); no = R.dilate((O[..., 4:8] / i).astype(np.float32), np.clip(A, 0, 1)); rows.append(np.dstack([R.to_srgb(col), A])); nr.append(np.dstack([nrm(no[..., :3]) * .5 + .5, no[..., 3]]))
    for nm, L in (('albedo', rows), ('normal', nr)): Image.fromarray((np.clip(np.vstack(L), 0, 1) * 255 + .5).astype(np.uint8), 'RGBA').save(f"{OUT}/{sp['id']}_imp_{nm}.webp", quality=86, alpha_quality=90, method=4, exact=True)
    return {'albedo': f"{sp['id']}_imp_albedo.webp", 'normal': f"{sp['id']}_imp_normal.webp", 'cols': COLS, 'rows': len(ELEV), 'elev': ELEV, 'cell': cell, 'size': sizes, 'azimuth': 'camera direction = (cos a cos e, sin e, sin a cos e), a = col/8*2pi'}
V = lambda *a: np.array(a, float)
if __name__ == '__main__':
    a = sys.argv[1:]; M = json.load(open(OUT + '/flora.json')); only = a[a.index('--only') + 1].split(',') if '--only' in a else [s['id'] for s in M['species'] if s['class'] in ('giant', 'tree') or s['id'] in ('treefern', 'palm', 'understory', 'horsetail', 'calamites')]; cell = int(a[a.index('--cell') + 1]) if '--cell' in a else 128
    for i in only:
        t = time.time(); s = next(q for q in M['species'] if q['id'] == i); imp = bake(s, M, cell); M2 = json.load(open(OUT + '/flora.json')); next(q for q in M2['species'] if q['id'] == i)['imp'] = imp; json.dump(M2, open(OUT + '/flora.json', 'w'), indent=1); print(i, imp['size'], f'{time.time() - t:.1f}s', flush=True)
