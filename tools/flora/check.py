"""Sanity checks on the exported GLBs: LOD wood continuity, bounds drift, foliage area drift, budgets, NaNs, folder size.  check.py [--only a,b]"""
import sys, os, json; import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from core import read_glb
R = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')); D = f'{R}/assets/flora'
J = json.load(open(f'{D}/flora.json')); S = J['species']; S = S if isinstance(S, list) else [dict(v, id=k) for k, v in S.items()]
only = sys.argv[sys.argv.index('--only') + 1].split(',') if '--only' in sys.argv else None
BUD = dict(giant=(18000, 6000, 1200), tree=(9000, 3000, 700), understory=(4000, 1200, 250), shrub=(1200, 400, 60), fern=(1200, 400, 60), ground=(200, 60, 1e9)); bad = 0
def area(P, F): a, b, c = P[F[:, 0]], P[F[:, 1]], P[F[:, 2]]; return .5 * np.linalg.norm(np.cross(b - a, c - a), axis=1).sum()
for s in S:
    if only and s['id'] not in only: continue
    g = read_glb(f"{D}/{s['glb']}"); msg = []
    for v in range(s.get('variants', 1)):
        ref = None
        for l in range(3):
            o = g.get(f'v{v}_lod{l}')
            if not o: msg.append(f'v{v}l{l} missing'); continue
            P = np.vstack([q[0] for q in o.values()]); h = P[:, 1].max(); r = np.percentile(np.hypot(P[:, 0], P[:, 2]), 98); t = sum(len(q[4]) for q in o.values()); A = area(o['leaf'][0], o['leaf'][4]) if 'leaf' in o else 0
            if any(not np.isfinite(x).all() for q in o.values() for x in q[:4]): msg.append(f'v{v}l{l} NaN')
            if 'bark' in o:  # triangles whose winding disagrees with their shading normal would be culled or lit inside out
                p, nn, f = o['bark'][0].astype(float), o['bark'][1], o['bark'][4]; g_ = np.cross(p[f[:, 1]] - p[f[:, 0]], p[f[:, 2]] - p[f[:, 0]]); ar = np.linalg.norm(g_, axis=1); w = ar[(g_ * nn[f].mean(1)).sum(1) < 0].sum() / max(ar.sum(), 1e-9)
                if w > .02: msg.append(f'v{v}l{l} INSIDE-OUT {w:.0%} of bark area')
            B = BUD.get(s['class'])
            if B and t > B[l] * 1.02: msg.append(f'v{v}l{l} tris {t}>{B[l]}')
            if s['class'] in ('giant', 'tree', 'understory') and 'bark' in o:
                y = np.sort(np.concatenate([np.stack([o['bark'][0][o['bark'][4]][..., 1].min(1), o['bark'][0][o['bark'][4]][..., 1].max(1)], 1)]), 0); q = o['bark'][0][o['bark'][4]][..., 1]; lo, hi = q.min(1), q.max(1); k = np.argsort(lo); top = np.maximum.accumulate(hi[k]); gap = (lo[k][1:] - top[:-1]).max()
                if gap > .05: msg.append(f'v{v}l{l} WOOD GAP {gap:.1f} m')
            if ref is None: ref = (h, r, A)
            else:
                if abs(h / ref[0] - 1) > .08: msg.append(f'v{v}l{l} height {h / ref[0]:.2f}x')
                if abs(r / ref[1] - 1) > .15: msg.append(f'v{v}l{l} spread {r / ref[1]:.2f}x')
                if ref[2] and not .6 < A / ref[2] < 1.6: msg.append(f'v{v}l{l} leaf area {A / ref[2]:.2f}x')
    bad += len(msg); print(f"{s['id']:12}", 'ok' if not msg else '; '.join(msg))
print('faults', bad, '| folder MB', round(sum(os.path.getsize(os.path.join(a, f)) for a, _, fs in os.walk(D) for f in fs) / 1e6, 1), '| species', len(S), '| variants', sum(s.get('variants', 1) for s in S))
