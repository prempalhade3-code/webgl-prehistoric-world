#!/usr/bin/env python3
"""creature build driver.  .cache/venv/bin/python tools/blender/creatures/build.py SPECIES STAGE [options]
 stages: clay (preview the sculpt)  mesh (hi mesh for retopo)  [blend.py bl_mesh.py]  skin  bake  export  sheet  blockout"""
import sys, importlib, argparse; from kit import *
P = argparse.ArgumentParser(); P.add_argument('id'); P.add_argument('stage'); P.add_argument('--part', type=int, default=-1); P.add_argument('--q', type=int, default=92); P.add_argument('--vox', type=float); P.add_argument('--view', default='body'); P.add_argument('--out'); P.add_argument('--w', type=int, default=900); P.add_argument('--h', type=int, default=560); P.add_argument('--cols', type=int, default=2)
a = P.parse_args(); _s = os.path.join(CACHE, 'snap', a.id); sys.path.insert(0, _s) if os.environ.get('SNAP') and os.path.isdir(_s) else None; sp = importlib.import_module('species.'+a.id)
def clay():
    sk = sp.skeleton(); g = Grid(sp.sculpt(sk), a.vox or .03); V = getattr(sp, 'VIEWS', None) or views(sk); g.shot(a.out or f'shots/creature-art/{a.id}_clay_{a.view}.jpg', V[a.view], a.w, a.h, a.cols)
def views(sk):
    P_ = np.stack([*sk.a.values(), *sk.b.values()]); lo, hi = P_.min(0), P_.max(0); c = (lo+hi)/2; r = max((hi-lo)[2]*.33, (hi-lo)[1]*.6); hd = (sk.a['head']+sk.b['head'])/2; L = np.linalg.norm(sk.b['head']-sk.a['head']); fl = 'foot_L' if 'foot_L' in sk.names else 'jaw'; tl = 'toe_L' if 'toe_L' in sk.names else 'jaw'; ft = (sk.a[tl]+sk.b[tl])/2; q = np.linalg.norm(sk.b[tl]-sk.a[tl])
    return {'body': [((1, 0, 0), c, r, 'o'), ((.75, .25, .9), c, r*.95, 'o'), ((0, .05, 1), (0, c[1], 0), r*.72, 'o'), ((-.05, 1, .01), c, r, 'o'), ((.8, .1, -.9), c, r*.95, 'o'), ((0, .1, -1), (0, c[1], 0), r*.72, 'o')],
            'head': [((1, 0, 0), hd, L*.62, 'o'), ((.8, .25, 1), hd, L*.62, 'o'), ((0, .02, 1), hd, L*.62, 'o'), ((.0, 1, .02), hd, L*.62, 'o'), ((.9, -.35, .7), hd, L*.62, 'o'), ((.7, .35, -.7), hd, L*.62, 'o')],
            'face': [((.95, .12, .5), hd, L*.55, 'o'), ((.35, .1, 1), hd, L*.5, 'o')], 'foot': [((1, .1, .15), ft, q*.9, 'o'), ((.7, .5, 1), ft, q*.9, 'o'), ((0, .3, 1), ft, q*.9, 'o'), ((0, 1, .05), ft, q*.9, 'o')]}
def real(sk):
    """species with SCALE are sculpted in work units; everything exported is multiplied by it"""
    f = getattr(sp, 'SCALE', 1.); import copy; r = copy.copy(sk); of = getattr(sp, 'OFF', 0); r.a = {k: (v-of)*f for k, v in sk.a.items()}; r.b = {k: (v-of)*f for k, v in sk.b.items()}; r.a['root'] = A(0, 0, 0); r.b['root'] = A(0, 1, 0); return r, f
def info(sk):
    sk, sf = real(sk); d = dict(sp.INFO); W = sk.world(); legs = []; bi = d['biped']
    for nm, b in (('hind', ['thigh', 'shin', 'foot', 'toe']), ('fore', ['upperarm', 'forearm', 'hand', 'finger'] if 'upperarm_L' in sk.names else ['wing1', 'wing2', 'wing3'])):
        if f'{b[0]}_L' not in sk.names: continue
        if nm == 'fore' and bi: continue
        for q in 'LR': bb = [f'{x}_{q}' for x in b if f'{x}_{q}' in sk.names]; legs.append({'name': f'{nm}_{q}', 'bones': bb, 'ankleRest': [round(float(v), 4) for v in sk.a[bb[-2] if len(bb) > 3 else bb[-1]]], 'contactRest': [round(float(v), 4) for v in sk.a[bb[-1]]*A(1, 0, 1)]})
    d['legs'] = legs; d['hit'] = [{'bone': b, 'r': round(float(r*sf), 3), 'part': p} for b, r, p in d['hit']]; d['eyeHeight'] = round(float(sk.a['eye_L'][1]), 3) if 'eye_L' in sk.names else 0; m = sk.a['jaw']+(sk.b['jaw']-sk.a['jaw'])*.8; d['mouth'] = [round(float(v), 3) for v in m]
    
    if 'lid_L' in sk.names: f = Sculpt.frame(sk.dir('eye_L'), (0, 1, 0)); d['lid'] = {'axis_L': [round(float(-v), 4) for v in f[0]], 'axis_R': [round(float(-v), 4) for v in f[0]*A(-1, 1, 1)*-1], 'close': 1.0, 'note': 'rotate lid_* about axis by +close rad (model axes) to shut the eye'}; d['eyeDir_L'] = [round(float(v), 4) for v in sk.dir('eye_L')]
    if 'wing4_L' in sk.names: d['wingTip_L'] = [round(float(v), 4) for v in sk.b['wing4_L']]
    d['jawOpenMax'] = getattr(sp, 'OPEN', 20)+getattr(sp, 'CLOSE', 0); d['axes'] = 'bone +Y to child, +X = animal left; +rotX: jaw opens, neck/head down, tail up, limb segments swing back'; d['order'] = sk.names; json.dump(d, open(os.path.join(OUT, a.id+'.json'), 'w'), indent=1); print('json ok')
def blockout():
    sk = sp.skeleton(); sc = sp.sculpt(sk); sc.warps = [w[:5]+[1+(w[5]-1)*.5] for w in sc.warps]; prims = {}
    for nm, h in (('body', .095), ('body_lod1', .19), ('body_lod2', .34)):
        g = Grid(sc, h); P, Q = g.mesh(); W = skin(P, Q, sk, g, sp.SKIN, extra=sp.skin_extra); N = C.normals_at(g.g, P, .02); F = quads2tris(Q, P); uv = np.stack([(P[:, 2]-g.lo[2])/(g.hi[2]-g.lo[2]), (P[:, 1])/(g.hi[1])*.5+np.where(P[:, 0] > 0, .5, 0)], 1); j, w = top4(W)
        ps, ns, fs, us, js, ws = [P], [N], [F], [uv], [j], [w]; o = len(P)
        for q in 'LR':
            b = 'eye_'+q; p, f, n, u = ball(sk.a[b], .055, 10, 6); ps.append(p); ns.append(n); fs.append(f+o); us.append(u*0+.001); js.append(np.tile([sk.names.index(b), 0, 0, 0], (len(p), 1))); ws.append(np.tile([1., 0, 0, 0], (len(p), 1))); o += len(p)
        prims[nm] = dict(p=np.vstack(ps), n=np.vstack(ns), f=np.vstack(fs), uv=np.vstack(us), j=np.vstack(js), w=np.vstack(ws))
    t = np.zeros((256, 256, 3), np.uint8); yy = np.linspace(0, 1, 256)[:, None]; t[:] = (np.array([112, 101, 86])*(1.15-.5*((yy*2) % 1))[..., None]); t[:2, :2] = 8
    save_webp(f'{OUT}/{a.id}_albedo.webp', t); save_webp(f'{OUT}/{a.id}_normal.webp', np.full((64, 64, 3), (128, 128, 255), np.uint8), lossless=True); save_webp(f'{OUT}/{a.id}_orm.webp', np.full((64, 64, 3), (255, 170, 128), np.uint8), lossless=True)
    rs, sf = real(sk)
    for m in prims.values(): m['p'] = m['p']*sf
    write_glb(f'{OUT}/{a.id}.glb', rs, prims, {k: f'{a.id}_{k}.webp' for k in ('albedo', 'normal', 'orm')}, a.id); info(sk)
def grid(vox=None):
    """sculpt grid, cached until the species file or the kit changes"""
    import hashlib, pickle; sk = sp.skeleton(); sc = sp.sculpt(sk); h = vox or sp.VOX; pr = sc.prog(); key = hashlib.md5(b''.join(np.ascontiguousarray(x).tobytes() for x in pr)+str(h).encode()).hexdigest(); f = f'{CACHE}/{a.id}_grid.pkl'
    if os.path.exists(f):
        k, g = pickle.load(open(f, 'rb'))
        if k == key: g.sc = sc; print('grid cached'); return sk, g
    g = Grid(sc, h); g.sc = None; pickle.dump((key, g), open(f, 'wb'), protocol=4); g.sc = sc; return sk, g
def keep_largest(P, Q):
    """drop sealed pockets inside the body"""
    import scipy.sparse as ss; from scipy.sparse.csgraph import connected_components as cc
    e = np.vstack([Q[:, [0, 1]], Q[:, [1, 2]], Q[:, [2, 3]]]); n, c = cc(ss.coo_matrix((np.ones(len(e), np.int8), (e[:, 0], e[:, 1])), shape=(len(P), len(P))), directed=False); k = np.bincount(c); m = c == k.argmax(); ix = np.cumsum(m)-1; print('components', n, np.sort(k)[::-1][:6]); return P[m], ix[Q[m[Q[:, 0]]]]
def mesh():
    sk, g = grid(); P, Q = keep_largest(*g.mesh(warped=True)); np.savez(f'{CACHE}/{a.id}_hi.npz', P=P.astype(np.float32), Q=Q, faces=sp.FACES, quadriflow=getattr(sp, 'QUADRIFLOW', 1)); print('hi mesh', len(P), len(Q))
def slots(name, i=0): x0, y0, x1, y1, *n = sp.ATLAS['slots'][name]; W_, H_ = sp.ATLAS['size']; n = n[0] if n else 1; w = (x1-x0)/n; return ((x0+i*w+1.5)/W_, (y0+1.5)/H_, (x0+(i+1)*w-1.5)/W_, (y1-1.5)/H_)
def seam():
    """unwarp + project the retopo mesh, skin it, label faces, write seams for the UV step"""
    sk, g = grid(); d = np.load(f'{CACHE}/{a.id}_low.npz'); F = quads2tris(d['F'].astype(np.int64)); P = C.warp_pts(g.prog[6], d['P'].astype(float), -1); P = C.project(g.g, P, np.zeros_like(P), .04, 5); P, F = clean_mesh(P, F); t = F
    W = skin(P, t, sk, g, sp.SKIN, extra=sp.skin_extra, it=getattr(sp, 'SMOOTH', 8)); ix = {n: i for i, n in enumerate(sk.names)}; N = nrm(tri_normals(P, t)+C.normals_at(g.g, P, .012)); fc = P[F].mean(1); fn = nrm(np.cross(P[F[:, 1]]-P[F[:, 0]], P[F[:, 2]]-P[F[:, 0]])); L, names = default_labels(fc, fn, W[F].mean(1), ix, sk, sp.head_label, sp.SOLE, sp.CUTS); L, seam_ = smooth_labels(L, F)
    reg = np.array([1 if n.startswith('head_') and len(sp.ATLAS['rects']) > 1 else 0 for n in names])[L]; dn = np.array([next((v for k, v in sp.DENSITY.items() if n == k or n.endswith(k)), 1.) for n in names])[L]
    L = np.where(np.bincount(L)[L] < 1, 0, L); V_, old, comp = cut_handles(P, F, L); cs = np.bincount(comp); print('islands', len(cs), np.sort(cs)[::-1][:34]); np.savez(f'{CACHE}/{a.id}_seam.npz', P=P[old].astype(np.float32), F=V_, old=old, comp=comp, region=reg, density=dn.astype(np.float32), label=L); np.savez(f'{CACHE}/{a.id}_skin.npz', P=P, N=N, W=W.astype(np.float32)); print('labels', {n: int((L == i).sum()) for i, n in enumerate(names) if (L == i).any()})
def lowmesh():
    """final low mesh in the sculpted pose with split uv vertices: P,N,W per vertex, F tris, UV [nv,2] normalised atlas coordinates"""
    u = np.load(f'{CACHE}/{a.id}_uv.npz'); s_ = np.load(f'{CACHE}/{a.id}_seam.npz'); k = np.load(f'{CACHE}/{a.id}_skin.npz'); F = s_['old'][s_['F']]; UV = u['UV'].astype(float); W_, H_ = sp.ATLAS['size']; reg = s_['region']; m = 4
    for r, (x0, y0, x1, y1) in enumerate(sp.ATLAS['rects']): q = reg == r; UV[q] = (A(x0+m, y0+m)+np.clip(UV[q], 0, 1)*A(x1-x0-2*m, y1-y0-2*m))/A(W_, H_)
    key = np.column_stack([F.ravel(), np.round(UV.reshape(-1, 2)*16384).astype(np.int64)]); _, i, inv = np.unique(key, axis=0, return_index=True, return_inverse=True); v = F.ravel()[i]; return k['P'][v], k['N'][v], k['W'][v], inv.reshape(F.shape), UV.reshape(-1, 2)[i]
def seeds(sk, g, part):
    """blue-noise scale seeds for the whole animal, cached"""
    import bake, hashlib, inspect; f = f'{CACHE}/{a.id}_seeds.npz'; key = hashlib.md5((''.join(inspect.getsource(getattr(sp, n)) for n in ('scale_field', 'feature_seeds', 'feature_random', 'lip_seeds') if hasattr(sp, n))+getattr(sp, 'SEEDKEY', '')+str(g.D.shape)+str(float(g.D[::7].sum()))).encode()).hexdigest()
    if os.path.exists(f):
        z = np.load(f)
        if str(z['key']) == key: return z['S']
    t0 = time.time(); rng = np.random.default_rng(11); d = np.load(f'{CACHE}/{a.id}_hi.npz'); H = C.warp_pts(g.prog[6], d['P'].astype(float), -1); Q = d['Q']; e1 = H[Q[:, 1]]-H[Q[:, 0]]; e2 = H[Q[:, 3]]-H[Q[:, 0]]; ar = np.linalg.norm(np.cross(e1, e2), axis=1); c0 = H[Q].mean(1); r0 = sp.scale_field(c0, C.normals_at(g.g, c0, .01), sk, None)[0]
    n = getattr(sp, 'CANDIDATES', 2200000); dens = ar/r0**2; f_ = rng.choice(len(Q), n, p=dens/dens.sum()); u, v = rng.random((2, n, 1)); P = H[Q[f_, 0]]+u*e1[f_]+v*e2[f_]; r = r0[f_]*rng.uniform(.80, 1.22, n)
    # feature scales first
    from scipy.spatial import cKDTree
    X = []; tr = cKDTree(H[:, [0, 2]]) ; fs = sp.feature_seeds(rng) if hasattr(sp, 'feature_seeds') else []
    if fs:
        fs = np.array(fs); top = []
        for q in fs: i = tr.query_ball_point(q[[0, 2]], .03); top.append(H[i][H[i][:, 1].argmax()] if i else H[np.argmin((H[:, 0]-q[0])**2+(H[:, 2]-q[2])**2)])
        X.append(np.column_stack([np.array(top), fs[:, 3:7]]))
    if hasattr(sp, 'lip_seeds'): lp, lr = sp.lip_seeds(); X.append(np.column_stack([cl(lp, g), np.full(len(lp), lr), np.full(len(lp), 1.0), np.full(len(lp), 1.0), np.zeros(len(lp))]))
    if hasattr(sp, 'feature_random'): sub = rng.choice(len(H), 60000); Hs = H[sub]; i, fr, fa, fm, fk = sp.feature_random(Hs, C.normals_at(g.g, Hs, .01), rng); X.append(np.column_stack([Hs[i], fr, fa, fm, fk]))
    X = np.vstack(X) if X else np.zeros((0, 7)); PP = np.vstack([X[:, :3], P]); rr = np.r_[X[:, 3], r]; keep = bake.dart(PP, rr, len(X), float(rr.max()*1.7)).astype(bool); k = np.nonzero(keep)[0]; PP = PP[k]; rr = rr[k]; N = C.normals_at(g.g, PP, .008).astype(float); _, asp, am = sp.scale_field(PP, N, sk, None); kl = np.zeros(len(k)); ft = k < len(X); asp[ft] = X[k[ft], 4]; am[ft] = X[k[ft], 5]; kl[ft] = X[k[ft], 6]
    fl = flow(PP, N, sk); S = np.column_stack([PP, rr*.98, fl, asp, am, kl, rng.random(len(k)), N]); np.savez(f, S=S, key=key); print(f'seeds {len(S)} ({ft.sum()} features) {time.time()-t0:.1f}s', flush=True); return S
def cl(P, g): return C.project(g.g, P, np.zeros_like(P), .08, 8)
def flow(P, N, sk, sig=.14):
    b = [n for n in sk.names if n not in ('root', 'breath', 'throat') and not n.startswith(('eye', 'lid', 'tongue'))]; v = 0; 
    for n in b: v = v+np.exp(-seg_dist(P, sk.a[n], sk.b[n])/sig)[:, None]*(sk.dir(n)*(-1 if n.startswith('tail') else 1))
    v = v-N*(v*N).sum(1, keepdims=True); return nrm(v)
def bake_():
    import bake; from bake import lin2srgb; t0 = time.time(); tm = lambda s: print(f'  {s} {time.time()-t0:.1f}s', flush=True)
    sk, g = grid(); P, N, W, F, uv = lowmesh(); W_, H_ = sp.ATLAS['size']; S = seeds(sk, g, a.part); lo = S[:, :3].min(0)-.1; cell = .03; dims = np.ceil((S[:, :3].max(0)+.1-lo)/cell).astype(np.int64); off, it = bake.bucket(S[:, :3], S[:, 3], lo, dims, cell, 1.55); WR = sp.wrinkles(sk); tm('setup'); ix = {n: i for i, n in enumerate(sk.names)}
    for r, (x0, y0, x1, y1) in enumerate(sp.ATLAS['rects']):
        if a.part >= 0 and a.part != r: continue
        w, h = x1-x0, y1-y0; U = uv[F]*A(W_, H_)-A(x0, y0); sel = np.nonzero((U.mean(1) > 0).all(1) & (U.mean(1) < A(w, h)).all(1))[0]; T_ = bake.raster(U[sel], w, h); m = T_ >= 0; ids = np.column_stack([np.nonzero(m.ravel())[0], sel[T_[m]]]); AT = np.column_stack([P, N, W[:, ix['jaw']], W[:, ix['throat']]]).astype(np.float32); alb = np.zeros((h, w, 3), np.float32); nrmm = np.zeros((h, w, 3), np.float32); orm = np.zeros((h, w, 3), np.float32); tm(f'raster {len(ids)} texels, {m.mean()*100:.0f}% used'); eps = float(np.sqrt(np.median(np.linalg.norm(np.cross(P[F[sel, 1]]-P[F[sel, 0]], P[F[sel, 2]]-P[F[sel, 0]]), axis=1)/np.maximum(np.abs((U[sel, 1]-U[sel, 0])[:, 0]*(U[sel, 2]-U[sel, 0])[:, 1]-(U[sel, 1]-U[sel, 0])[:, 1]*(U[sel, 2]-U[sel, 0])[:, 0]), 1e-9))))
        print(f'  texel {eps*1000:.2f} mm'); ch = 700000
        for i0 in range(0, len(ids), ch):
            I_ = ids[i0:i0+ch]; O = bake.interp(I_, U, F, AT, w); Pl = O[:, :3].astype(np.float64); Nl = nrm(O[:, 3:6]); Ph = C.project(g.g, Pl, Nl.astype(np.float64), .035 if r else .06, 4); Nh = C.normals_at(g.g, Ph, max(.0045, eps*1.3)); T = dict(P=Ph, N=Nh.astype(np.float64), jaw=O[:, 6], throat=O[:, 7], sk=sk, g=g, eps=eps, region=r); SP = np.asarray(sp.surface(T), np.float64); D = bake.detail(Ph, T['N'], SP, eps, S, off, it, lo, dims, cell, WR); T['D'] = D
            T['scar'] = sp.scar_field(Ph) if hasattr(sp, 'scar_field') else np.zeros(len(Ph)); G = D[:, :3].astype(np.float64)*(1-.75*T['scar'])[:, None]; Nn = nrm(T['N']-G); T['ao'] = bake.ao(g.g, Ph, T['N'], 1. if not r else .55); T['cv'] = bake.curvature(g.g, Ph, T['N'], .03 if r else .06); col, ro, th = sp.paint(T); ts = np.empty((len(Ph), 3)); bake.ts_encode(Nn, Nl.astype(np.float64), P[F[:, 0]], P[F[:, 1]], P[F[:, 2]], U, I_[:, 1], ts)
            y, x = np.divmod(I_[:, 0], w); alb[y, x] = col; nrmm[y, x] = ts; orm[y, x] = np.column_stack([np.clip(T['ao']*(1-.45*D[:, 3]*SP[:, 0]), 0, 1), np.clip(ro, .05, 1), th])
        tm('shaded'); alb = bake.dilate(alb, m); nrmm = bake.dilate(nrmm, m); orm = bake.dilate(orm, m); nrmm[np.linalg.norm(nrmm, axis=2) < .1] = (0, 0, 1); np.savez(f'{CACHE}/{a.id}_maps{r}.npz', alb=(lin2srgb(alb)*255+.5).astype(np.uint8), nrm=np.clip(nrm(nrmm)*127.5+128, 0, 255).astype(np.uint8), orm=(np.clip(orm, 0, 1)*255+.5).astype(np.uint8)); tm('saved')
def export():
    import bake, partmaps; from PIL import Image; sk, g = grid(); W_, H_ = sp.ATLAS['size']; im = {k: np.zeros((H_, W_, 3), np.uint8) for k in ('alb', 'nrm', 'orm')}
    for r, (x0, y0, x1, y1) in enumerate(sp.ATLAS['rects']):
        z = np.load(f'{CACHE}/{a.id}_maps{r}.npz')
        for k in im: im[k][y0:y1, x0:x1] = z[k]
    partmaps.draw(sp, im); hw = lambda k: (W_//sp.ATLAS.get('orm_div', 2), H_//sp.ATLAS.get('orm_div', 2))
    save_webp(f'{OUT}/{a.id}_albedo.webp', im['alb'], a.q); save_webp(f'{OUT}/{a.id}_normal.webp', im['nrm'], a.q+2); Image.fromarray(im['orm']).resize(hw(0), Image.BOX).save(f'{OUT}/{a.id}_orm.webp', 'WEBP', quality=a.q, method=4)
    P, N, W, F, uv = lowmesh(); prims = {}; f = f'{CACHE}/{a.id}_lod.npz'; from scipy.spatial import cKDTree; tr = cKDTree(P)
    if not os.path.exists(f) or a.part == 9: np.savez(f'{CACHE}/{a.id}_lodin.npz', P=P.astype(np.float32), F=F, UV=uv[F], targets=getattr(sp, 'LOD', (6800, 1750))); print('now run bl_mesh.py ... lod, then export again') 
    L = [(P, N, W, F, uv)]
    if os.path.exists(f):
        z = np.load(f)
        for i in range(2):
            p, t, u = z[f'P{i}'].astype(float), z[f'F{i}'].astype(np.int64), z[f'UV{i}'].astype(float); key = np.column_stack([t.ravel(), np.round(u.reshape(-1, 2)*16384).astype(np.int64)]); _, j, inv = np.unique(key, axis=0, return_index=True, return_inverse=True); v = t.ravel()[j]; inv = inv.reshape(-1, 3); dd, nn = tr.query(p, k=4); wt = 1/(dd+1e-4); wt /= wt.sum(1, keepdims=True); w = (W[nn]*wt[..., None]).sum(1); n_ = nrm(tri_normals(p, t)+(N[nn]*wt[..., None]).sum(1)); L.append((p[v], n_[v], w[v], inv, u.reshape(-1, 2)[j]))
    for i, (p, n, w, t, u) in enumerate(L):
        J_, ww = top4(w); p, n = close_jaw(p, n, J_, ww, sk) if hasattr(sp, 'OPEN') else (p, n); ps, ns, fs, us, js, ws = [p], [n], [t], [u], [J_], [ww]; o = len(p)
        for b, q in sp.parts(sk, slots, i):
            k = len(q['p']); jj = np.zeros((k, 4), np.uint8); wq = np.zeros((k, 4), np.float32)
            if callable(b):
                d = b(q['p']); 
                for c, (bn, v) in enumerate(d.items()): jj[:, c] = sk.names.index(bn); wq[:, c] = v
            else: jj[:, 0] = sk.names.index(b); wq[:, 0] = 1
            if getattr(sp, 'CLOSE', 0) and (callable(b) or b == 'jaw'): R_ = rotx(-sp.CLOSE); c_ = sk.a['jaw']; q['p'] = (q['p']-c_)@R_.T+c_; q['n'] = q['n']@R_.T      # CLOSE: extra degrees that bring the lips together
            ps.append(q['p']); ns.append(q['n']); fs.append(q['f']+o); us.append(q['uv']); js.append(jj); ws.append(wq); o += k
        prims['body' if i == 0 else f'body_lod{i}'] = dict(p=np.vstack(ps), n=np.vstack(ns), f=np.vstack(fs), uv=np.vstack(us), j=np.vstack(js), w=np.vstack(ws))
    rs, sf = real(sk)
    for m in prims.values(): m['p'] = (m['p']-getattr(sp, 'OFF', 0))*sf
    write_glb(f'{OUT}/{a.id}.glb', rs, prims, {k: f'{a.id}_{k}.webp' for k in ('albedo', 'normal', 'orm')}, a.id); info(sk); print({k: round(os.path.getsize(f'{OUT}/{a.id}_{k}.webp')/1e6, 2) for k in ('albedo', 'normal', 'orm')})
def close_jaw(P, N, J_, w, sk):
    """solve for rest positions so that opening the jaw by OPEN degrees reproduces the sculpted shape exactly"""
    wj = np.where(J_ == sk.names.index('jaw'), w, 0).sum(1); R = rotx(sp.OPEN+getattr(sp, 'CLOSE', 0)); c = sk.a['jaw']; M = np.eye(3)[None]*(1-wj)[:, None, None]+R[None]*wj[:, None, None]; t = wj[:, None]*(c-R@c); Mi = np.linalg.inv(M); return np.einsum('nij,nj->ni', Mi, P-t), nrm(np.einsum('nij,nj->ni', Mi, N))
if __name__ == '__main__' and a.stage == 'blockout': blockout()
if __name__ == '__main__' and a.stage in ('mesh', 'seam', 'bake', 'export'): {'mesh': mesh, 'seam': seam, 'bake': bake_, 'export': export}[a.stage]()
if __name__ == '__main__' and a.stage == 'clay': clay()
