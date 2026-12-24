"""Build plant GLBs + flora.json (updated after every species).  .cache/venv/bin/python tools/flora/build.py [-- --only kapok,fig] [--all]"""
import sys, os
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); os.environ.setdefault('NUMBA_CACHE_DIR', ROOT + '/.cache/numba'); sys.pycache_prefix = ROOT + '/.cache/pyc'; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import time, json, numpy as np
from core import *
import species as S, bark as B, atlases as AT
ATL = ['trees', 'ferns', 'ground']
def manifest():
    fp = OUT + '/flora.json'
    if os.path.exists(fp): return json.load(open(fp))
    return {'species': []}
def save(M, info=None, sid=None):
    M['version'] = 1; M['docs'] = 'docs/flora.md'
    M['textures'] = {'size': {'leaf': 2048, 'bark': 1024}, 'leaf': [{'name': a, 'albedo': f'leaf_{a}_albedo.webp', 'normal': f'leaf_{a}_normal.webp', 'orm': f'leaf_{a}_orm.webp'} for a in ATL], 'bark': [{'name': b, 'albedo': f'bark_{b}_albedo.webp', 'normal': f'bark_{b}_normal.webp', 'orm': f'bark_{b}_orm.webp', 'metresPerRepeat': B.TILE[b]} for b in B.ORDER], 'moss': B.ORDER.index('moss'),
        'conventions': 'albedo sRGB (leaf a = coverage, rgb dilated); normal tangent xyz*.5+.5, green points to +v (image down): use normalScale (1,1) with derivative tangents and flipY=false; leaf orm = AO, roughness, translucency (1024); bark orm = AO, roughness, height. species.leafLayer / species.barkLayer index these arrays.'}
    M['attributes'] = {'COLOR_0': 'r wind flex, g branch phase, b baked AO, a 1 leaf 0 wood', 'NORMAL(leaf)': 'crown-volume normals: do NOT flip them on back faces', 'TEXCOORD_1(bark only)': 'x moss amount 0..1, y dead/bare wood 0..1 (optional)'}
    if info:
        L = {s['id']: s for s in M['species']}; L[sid] = info; M['species'] = [L[k] for k in S.SP if k in L]
    tmp = OUT + '/flora.json'; json.dump(M, open(tmp, 'w'), indent=1)
def build(sid):
    t0 = time.time(); cls, fn, nv, bk, atl, F = S.SP[sid]; nodes = {}; tris = []; hs = []; rad = []
    for v in range(nv):
        L = fn(v); row = []
        for l, q in enumerate(L):
            nodes[f'v{v}_lod{l}'] = q; row.append(sum(q[k].tris for k in ('bark', 'leaf') if q[k] is not None))
        P = np.concatenate([np.concatenate(q.p) for q in L[0].values() if q is not None and q.p]); hs.append(round(float(P[:, 1].max()), 2)); rad.append(round(float(np.hypot(P[:, 0], P[:, 2]).max()), 2)); tris.append(row)
        if not np.isfinite(P).all(): raise ValueError('nan in ' + sid)
    write_glb(f'{OUT}/{sid}.glb', nodes, {'id': sid}); f = dict(F); info = {'id': sid, 'name': f.pop('name'), 'class': cls, 'glb': sid + '.glb', 'variants': nv, 'height': f.pop('height'), 'trunkR': f.pop('trunkR'), 'habitat': f.pop('habitat'), 'density': f.pop('density'), 'spacing': f.pop('spacing'), 'harvest': f.pop('harvest'), **f, 'bark': bk, 'barkLayer': B.ORDER.index(bk) if bk else None, 'leaf': atl, 'leafLayer': ATL.index(atl), 'nominalHeight': hs, 'radius': rad, 'tris': tris, 'imp': None}
    old = next((s for s in manifest()['species'] if s['id'] == sid), None)
    if old and old.get('imp'): info['imp'] = old['imp']
    save(manifest(), info, sid); print(f"{sid:13s} h {hs} r {rad} tris {tris} {os.path.getsize(f'{OUT}/{sid}.glb') / 1e6:.2f} MB {time.time() - t0:.1f}s", flush=True)
if __name__ == '__main__':
    a = sys.argv[1:]; ids = a[a.index('--only') + 1].split(',') if '--only' in a else list(S.SP)
    for i in ids:
        try: build(i)
        except Exception as e:
            import traceback; print('FAILED', i, ''.join(traceback.format_exc().splitlines(True)[-6:]), flush=True)
