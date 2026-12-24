#!/usr/bin/env python3
"""Sculpts -> simplified LODs with per vertex normal, AO, cavity and tone. rocks_bake.py id[,id]|all | pack
.cache/rocks/<id>.npz per piece, then `pack` writes assets/rocks/rocks.{json,bin}"""
import sys, time
from rocks_lib import *
from rocks_specs import S, ORDER
@njit(cache=True, fastmath=True, parallel=True)
def shade(kind, V, Q, p, s, eps, G, lo, h, dd, gy):
    n = V.shape[0]; N = np.zeros((n, 3), np.float32); A = np.zeros((n, 3), np.float32)
    for i in prange(n):
        x = V[i].astype(np.float64); g = np.zeros(3)
        for c in range(3):
            o = np.zeros(3); o[c] = eps; g[c] = sdf(kind, x[0]+o[0], x[1]+o[1], x[2]+o[2], Q, p, s)[0]-sdf(kind, x[0]-o[0], x[1]-o[1], x[2]-o[2], Q, p, s)[0]
        g /= np.sqrt((g*g).sum())+1e-12; N[i] = g; ao = 0.; w = 0.
        for m in range(dd.shape[0]):
            nd = (g*dd[m]).sum()
            if nd <= 0: continue
            w += nd; tt = h*1.2; ok = 1.
            for _ in range(28):
                q = x+g*h*.7+dd[m]*tt
                if q[1] < gy: ok = .3; break
                q = (q-lo)/h
                if q[0] < 0 or q[1] < 0 or q[2] < 0 or q[0] > G.shape[0]-1 or q[1] > G.shape[1]-1 or q[2] > G.shape[2]-1: break
                v = tri(G, q[0], q[1], q[2])
                if v < -.1*h: ok = .1; break
                tt += max(v, h)
            ao += nd*ok
        A[i, 0] = ao/max(w, 1e-6); e = eps*2.2; v0, tone = sdf(kind, x[0], x[1], x[2], Q, p, s); v1 = sdf(kind, x[0]-g[0]*e, x[1]-g[1]*e, x[2]-g[2]*e, Q, p, s)[0]; r = 0.
        for m in range(0, dd.shape[0], 6): r += sdf(kind, x[0]+dd[m, 0]*e, x[1]+dd[m, 1]*e, x[2]+dd[m, 2]*e, Q, p, s)[0]
        A[i, 1] = (r/((dd.shape[0]+5)//6)-v0)/(abs(v0-v1)+1e-9); A[i, 2] = tone
    return N, A
from scipy import ndimage as ndi
def clean(G, bone):
    """drop floating crumbs, sealed voids and hairline gaps nobody can see into: they only cost triangles"""
    lab, n = ndi.label(G < 0)
    if n > 1: c = np.bincount(lab.ravel()); c[0] = 0; G[(lab > 0) & (c[lab] < c.max()*(.02 if bone else .004))] = .02
    a = np.pad(G >= 0, 5, constant_values=True); o = a if bone else ndi.binary_dilation(ndi.binary_opening(a, iterations=2), iterations=4) & a; lab, n = ndi.label(o); out = (lab == lab[0, 0, 0])[5:-5, 5:-5, 5:-5]; G[(G >= 0) & ~out] = -.01; return G
def terrace():
    """stepped travertine mound as a polar height field: rims, falls and level pools stay crisp"""
    def H(x, z):
        r = np.hypot(x, z); g = lambda f, o, k: np.array([gn(a*f, o, b*f, k) for a, b in zip(x, z)]); w = r+1.9*g(.20, 0., 1)+1.0*g(.5, 1., 2)+.30*g(1.6, 2., 3); st = .52; v = 6*(1-np.clip((w-1.5)/10.5, 0, 1)**.85); i = np.floor(v); f = v-i; on = (v > .06) & (r < 12.6); ss = lambda a, b, t: (lambda u: u*u*(3-2*u))(np.clip((t-a)/(b-a), 0, 1))
        h = st*(i+ss(0, .34, f)); rim = np.exp(-((f-.40)/.09)**2)*.09; pool = ss(.46, .54, f)*on; h = np.where(on, h+rim-.05*pool, -.1-.10*np.maximum(r-11.5, 0)); return h, pool, .45+.3*np.sin(i*2.1)-.25*(f < .3)
    out = {}
    for l, (nr, na) in enumerate(((74, 128), (34, 56), (12, 24))):
        R = np.concatenate([[0], np.linspace(.25, 13, nr)]); A = np.arange(na)/na*2*np.pi; x = np.concatenate([[0], (R[1:, None]*np.cos(A)).ravel()]); z = np.concatenate([[0], (R[1:, None]*np.sin(A)).ravel()]); h, pool, tone = H(x, z); e = .09*(l*1.5+1); nx = H(x-e, z)[0]-H(x+e, z)[0]; nz = H(x, z-e)[0]-H(x, z+e)[0]; N = np.stack([nx, np.full_like(nx, 2*e), nz], 1); N /= np.linalg.norm(N, axis=1, keepdims=True); T = [[0, 1+(a+1) % na, 1+a] for a in range(na)]
        for k in range(nr-1):
            for a in range(na): p, q = 1+k*na+a, 1+k*na+(a+1) % na; T += [[p, q, p+na], [q, q+na, p+na]]
        cav = np.clip((h*4-H(x+.25, z)[0]-H(x-.25, z)[0]-H(x, z+.25)[0]-H(x, z-.25)[0])*2.5, -1, 1); out[f'v{l}'] = np.stack([x, h, z], 1).astype(np.float32); out[f't{l}'] = np.array(T, np.int32); out[f'n{l}'] = N.astype(np.float32); out[f'a{l}'] = np.stack([np.clip(.92+cav*.4, .3, 1), cav, np.where(pool > .5, 3., tone)], 1).astype(np.float32)
    m = 20; X = np.linspace(-13, 13, m); gx, gz = np.meshgrid(X, X, indexing='ij'); out['top'] = H(gx.ravel(), gz.ravel())[0].reshape(m, m).astype(np.float32); out['lo'] = np.array([-13, -.4, -13.]); out['hi'] = np.array([13, 3.6, 13.]); np.savez(f'{CACHE}/terrace.npz', **out); print('terrace', [len(out[f't{l}']) for l in range(3)])
def bake(i):
    if i == 'terrace': return terrace()
    t = time.time(); d = S[i]; lo, hi_ = np.array(d['lo'], float), np.array(d['hi'], float); big = (hi_-lo).max(); h = big/(190 if d['lod'][0] > 6000 else 130); n = np.ceil((hi_-lo)/h).astype(int)+1; Q, p = np.ascontiguousarray(d['Q'], dtype=np.float64), d['p'].astype(float); G = grid_eval(d['kind'], lo, h, n, Q, p, d['s'])
    for ax in range(3):   # close the solid at the box so every piece is watertight
        a = [slice(None)]*3
        for e in (0, -1): a[ax] = e; G[tuple(a)] = np.maximum(G[tuple(a)], h*.3)
    G = clean(G, d['mat'] in ('bone', 'egg') or i == 'stalactite' or d['kind'] == 1); V, T = surface_nets(G); out = {}; src = (V, T); upright = d['mat'] != 'bone' and i not in ('stalactite', 'egg')
    if upright: lab = None
    for l, tgt in enumerate(d['lod']):
        if l and not (l == 1 and d['mat'] == 'bone'):   # coarser field, small holes closed: simpler topology for the far LODs
            f = (2, 3)[l-1] if d['mat'] != 'bone' else 2; g = ndi.uniform_filter(G, f)[f//2::f, f//2::f, f//2::f]; g = np.pad(np.minimum(np.clip(g, -h, h), np.where(ndi.binary_closing(np.pad(g < 0, 3), iterations=2)[3:-3, 3:-3, 3:-3], np.where(g < 0, g, -h*.05), 9)), 1, constant_values=h*.5); src = surface_nets(g.astype(np.float32)); src = ((src[0]-1)*f+f//2, src[1])
        v, tr = simplify(src[0], src[1], tgt); w = v*h+lo; e = np.array([h*.8, h*1.6, h*3])[l]; N, A = shade(d['kind'], w.astype(np.float32), Q, p, d['s'], float(e), G, lo, h, dirs(64), 0. if upright else -1e9)
        fn = np.zeros_like(w, dtype=np.float64); q = np.cross(w[tr[:, 1]]-w[tr[:, 0]], w[tr[:, 2]]-w[tr[:, 0]])
        for k in range(3): np.add.at(fn, tr[:, k], q)
        fn /= np.linalg.norm(fn, axis=1, keepdims=True)+1e-12; bad = (fn*N).sum(1) < .35; N[bad] = fn[bad]; N = np.nan_to_num(N*.75+fn*.25)+[0, 1e-6, 0]; N /= np.linalg.norm(N, axis=1, keepdims=True)
        out[f'v{l}'] = w.astype(np.float32); out[f't{l}'] = tr; out[f'n{l}'] = N.astype(np.float32); out[f'a{l}'] = A
        if l == 0: src = (v, tr)
    if upright:   # top surface height map 20x20 for walkable tops, plus footprint
        m = 20; X = np.linspace(lo[0], hi_[0], m); Zz = np.linspace(lo[2], hi_[2], m); top = np.full((m, m), -9., np.float32)
        for a in range(m):
            for b in range(m):
                c = G[min(int((X[a]-lo[0])/h), n[0]-1), :, min(int((Zz[b]-lo[2])/h), n[2]-1)]; k = np.nonzero(c < 0)[0]
                if len(k): top[a, b] = lo[1]+k[-1]*h
        out['top'] = top
    out['lo'] = lo; out['hi'] = hi_; np.savez(f'{CACHE}/{i}.npz', **out); print(i, len(T), [len(out[f"t{l}"]) for l in range(3)], f'{time.time()-t:.1f}s', flush=True)
def enc(v, n, a):
    r = np.zeros(len(v), dtype=[('p', '<f4', 3), ('n', 'i1', 4), ('a', 'u1', 4)]); r['p'] = v; r['n'][:, :3] = np.round(n*127); cav = np.clip(.5+a[:, 1]*.55, 0, 1); tone = a[:, 2]; mask = np.where(tone > 2.5, 255, np.where(tone > 1.5, 128, 0)); tn = np.where(tone > 1.5, .5, np.clip(tone, 0, 1))
    r['a'][:, 0] = np.clip(a[:, 0], 0, 1)*255; r['a'][:, 1] = cav*255; r['a'][:, 2] = tn*255; r['a'][:, 3] = 255; r['n'][:, 3] = mask//2; return r.tobytes()
def pack():
    blob = bytearray(); J = {}
    for i in ORDER:
        f = f'{CACHE}/{i}.npz'
        if not os.path.exists(f): print('missing', i); continue
        z = np.load(f); L = []
        for l in range(3): v = enc(z[f'v{l}'], z[f'n{l}'], z[f'a{l}']); t = z[f't{l}'].astype('<u2').tobytes(); L.append([len(blob), len(z[f'v{l}']), len(blob)+len(v), z[f't{l}'].size]); blob += v+t+b'\0'*(-len(t) % 4)
        J[i] = dict(mat=S[i]['mat'], lods=L, lo=np.round(z['v0'].min(0), 3).tolist(), hi=np.round(z['v0'].max(0), 3).tolist(), glo=z['lo'].tolist(), ghi=z['hi'].tolist())
        if 'top' in z: J[i]['top'] = np.round(z['top'], 2).ravel().tolist()
    open(f'{OUT}/rocks.bin', 'wb').write(blob); json.dump(J, open(f'{OUT}/rocks.json', 'w'), separators=(',', ':')); print(len(J), 'pieces', len(blob)//1024, 'KB')
if __name__ == '__main__':
    if sys.argv[1] == 'pack': pack()
    else:
        for i in (ORDER if sys.argv[1] == 'all' else sys.argv[1].split(',')): bake(i)
