#!/usr/bin/env python3
"""Enterable caves: SDF of terrain + crag - passages -> mesh with baked sky light, collision grid, wall panels.  rocks_caves.py id[,id]|all | pack"""
import sys
from rocks_lib import *
from rocks_specs import joints, shift, par
from scipy.spatial import cKDTree
META = json.load(open(f'{ROOT}/assets/world/world.json')); HM = np.fromfile(f'{ROOT}/assets/world/height.bin', '<u2').reshape(4096, 4096); HS, HO = (META['heightMax']-META['heightMin'])/65535, META['heightMin']
@njit(cache=True)
def cr(a, b, c, d, t): return .5*(2*b+(c-a)*t+(2*a-5*b+4*c-d)*t*t+(3*b-a-3*c+d)*t*t*t)
@njit(cache=True)
def terr(HM, x, z):
    u = (x+4096)*.5-.5; v = (z+4096)*.5-.5; i = int(np.floor(u)); j = int(np.floor(v)); t = u-i; s = v-j; r = np.zeros(4)
    for k in range(4): r[k] = cr(float(HM[j-1+k, i-1]), float(HM[j-1+k, i]), float(HM[j-1+k, i+1]), float(HM[j-1+k, i+2]), t)
    return cr(r[0], r[1], r[2], r[3], s)
T = lambda x, z: terr(HM, float(x), float(z))*HS+HO
# mouth x,z, yaw (deg, inward), nodes: forward, right, half width, half height, kind(0 passage 1 chamber). sky = node with a shaft. mode 0 limestone 1 sandstone 2 lava 3 granite
C = dict(
    firstdark=dict(name='The First Dark', type='cave', mat='limestone', mode=0, at=(-451.5, -151.4, 23), flat=1, nodes=[(-5, 0, 2.0, 2.1), (3, 0, 1.9, 2.0), (12, .6, 1.7, 1.9), (21, -1, 1.8, 1.9), (30, 1, 5.4, 3.4, 1), (37, 5, 4.4, 2.9, 1), (43, 11, 1.5, 1.6), (47, 16, 3.0, 2.3, 1)], spel=70, paint=3),
    falldoor=dict(name='The Door Behind the Water', type='cave', mat='sandstone', mode=1, at=(3084.6, 1265.2, 234.6), nodes=[(-4, 0, 2.6, 2.6), (3, 0, 2.6, 2.6), (10, .5, 2.2, 2.2), (19, 2, 5.2, 3.6, 1), (27, 6, 4.0, 2.8, 1), (34, 4, 1.6, 1.7), (40, 0, 3.2, 2.4, 1)], spel=36, paint=3),
    standingdoor=dict(name='The Drawn Door', type='painted_cave', mat='sandstone', mode=1, at=(1578.2, 532.5, 79.7), nodes=[(-4, 0, 3.4, 2.7), (3, 0, 3.1, 2.6), (11, -1, 2.3, 2.1), (20, -1, 6.4, 3.8, 1), (29, 2, 4.6, 3.0, 1), (36, 8, 1.6, 1.7), (43, 11, 3.6, 2.7, 1)], spel=0, paint=5),
    redthroat=dict(name='The Red Throat', type='cave', mat='basalt', mode=2, at=(1638.8, -940.6, 94.9), nodes=[(-5, 0, 3.4, 2.7), (4, 0, 3.3, 2.6), (15, 2.5, 3.1, 2.5), (28, 1, 3.4, 2.7), (41, -4, 3.0, 2.4), (53, -3, 5.6, 3.6, 1), (62, 1, 3.4, 2.4)], sky=3, spel=0, paint=0),
    motherwall=dict(name='The Wall That Remembers', type='painted_cave', mat='limestone', mode=0, at=(-1214.6, 1426.8, 135.6), flat=1, nodes=[(-5, 0, 2.2, 2.2), (3, 0, 2.0, 2.1), (13, -.8, 1.8, 2.0), (23, 0, 2.0, 2.0), (33, 1, 7.0, 4.4, 1), (42, -2, 5.2, 3.3, 1), (49, -8, 1.6, 1.7), (54, -13, 3.6, 2.6, 1)], sky=4, spel=60, paint=7),
    saltmouth=dict(name='Saltmouth', type='cave', mat='granite', mode=3, at=(-792.1, 3342.9, 343.7), nodes=[(-6, 0, 3.6, 2.9), (3, 0, 3.4, 2.8), (12, 1, 2.6, 2.3), (21, 0, 5.4, 3.0, 1), (29, -4, 3.4, 2.2, 1)], spel=0, paint=1, low=1),
    coldlung=dict(name='The Cold Lung', type='cave', mat='granite', mode=3, at=(-2860, -2698.5, 76.4), nodes=[(-4, 0, 2.6, 3.0), (4, 0, 2.3, 2.9), (13, 1.5, 1.6, 2.4), (22, -1, 4.6, 4.4, 1), (31, 2, 2.0, 2.2), (38, 5, 4.2, 3.2, 1)], spel=26, paint=2),
)
@njit(cache=True, fastmath=True)
def air(x, y, z, N, mode, s):
    d = 1e9; fy = 0.; ch = 0.
    for i in range(N.shape[0]-1):
        a = N[i]; b = N[i+1]; ex = b[0]-a[0]; ey = b[1]-a[1]; ez = b[2]-a[2]; t = ((x-a[0])*ex+(z-a[2])*ez)/(ex*ex+ez*ez); t = min(1., max(0., t)); rx = a[3]+(b[3]-a[3])*t; ry = a[4]+(b[4]-a[4])*t; cy = a[1]+ey*t; q = math.sqrt((x-a[0]-ex*t)**2+(z-a[2]-ez*t)**2+((y-cy)*rx/ry)**2)-rx; q *= min(1., ry/rx)
        if q < d: fy = cy-ry*.72; ch = a[5]+(b[5]-a[5])*t
        d = smin(d, q, .9)
    if d > 3: return d*.8, fy, ch
    k = .30 if mode == 2 else 1.; d += k*(.75*gn(x*.23, y*.27, z*.23, s)+.55*(scal(x*.42, y*.46, z*.42, s+1, .7, .5, .7)-.32)+.18*(scal(x*1.3, y*1.4, z*1.3, s+2, .8, .6, .5)-.3))
    if mode == 1: t = y/.62+.8*gn(x*.12, y*.3, z*.12, s+3); i = np.floor(t); f = t-i; d += .42*(hf(int(i), 3, 0, s)*sst(0., .15, f)+hf(int(i)-1, 3, 0, s)*(1-sst(0., .15, f))-.5)+.05*gn(x*.5, y*7, z*.5, s+4)
    if mode == 2: d += .16*math.exp(-((y-fy-1.05)/.16)**2)+.05*gn(x*.8, y*3.2, z*.8, s+5)+.04*(1-2*min(.5, abs(gn(x*2.2, y*2.2, z*2.2, s+6))))
    if mode == 0: d += .10*gn(x*1.7, y*.45, z*1.7, s+7)
    fl = fy+.14*gn(x*.5, 0., z*.5, s+8)+.05*gn(x*1.9, 0., z*1.9, s+9)+(.10*(.35-scal(x*.9, 0., z*.9, s+10, 1.2, .4, .5)) if mode != 2 else .035*math.sin(3*(x+.8*gn(x*.4, 0., z*.4, s+11))))
    return smax(d*.8, fl-y, .35), fy, ch
@njit(cache=True, fastmath=True, parallel=True)
def fields(lo, h, n, N, TG, B, BQ, bp, mode, s):
    S = np.empty((n[0], n[1], n[2]), np.float32); O = np.empty_like(S); A = np.empty_like(S)
    for i in prange(n[0]):
        for k in range(n[2]):
            x = lo[0]+i*h; z = lo[2]+k*h; t = TG[i, k]
            for j in range(n[1]):
                y = lo[1]+j*h; o = 9.
                for b in range(B.shape[0]):
                    sc = B[b, 3]; c = math.cos(B[b, 4]); sn = math.sin(B[b, 4]); u = (x-B[b, 0])/sc; v = (y-B[b, 1])/sc; w = (z-B[b, 2])/sc
                    if u*u+v*v+w*w > 8: continue
                    o = min(o, f_block(u*c-w*sn, v, u*sn+w*c, BQ[b], bp, s+b)[0]*sc)
                a = air(x, y, z, N, mode, s)[0]; O[i, j, k] = o; A[i, j, k] = a; S[i, j, k] = max(min((y-t)*.75, o), -a)
    return S, O, A
@njit(cache=True, fastmath=True, parallel=True)
def light(P, NN, G, lo, h, TG, dd):
    n = P.shape[0]; m = dd.shape[0]; HP = np.zeros((n, m, 3), np.float32); W = np.zeros((n, m), np.float32); K = np.zeros((n, m), np.float32); ao = np.zeros(n, np.float32)
    for i in prange(n):
        w = 0.
        for r in range(m):
            nd = (NN[i]*dd[r]).sum()
            if nd <= .02: continue
            w += nd; t = h*1.3; sky = -1.; q = np.zeros(3)
            for _ in range(140):
                for c in range(3): q[c] = (P[i, c]+NN[i, c]*h*.8+dd[r, c]*t-lo[c])/h
                if q[1] >= G.shape[1]-2: sky = 1.; break
                if q[0] < 0 or q[2] < 0 or q[0] > G.shape[0]-1 or q[2] > G.shape[2]-1 or q[1] < 0: sky = 1. if dd[r, 1] > 0 else .3; break
                v = tri(G, q[0], q[1], q[2])
                if v < 0: break
                if v > 1.2 and dd[r, 1] > .5 and q[1]*h+lo[1] > TG[int(q[0]), int(q[2])]+2.5: sky = 1.; break
                t += max(v, h*.6)
            W[i, r] = nd; K[i, r] = sky; HP[i, r] = q*h; ao[i] += nd*min(1., t/2.2 if sky < 0 else 1.)
        W[i] /= max(w, 1e-6); ao[i] /= max(w, 1e-6)
    return HP, W, K, ao
def build(id_):
    t0 = time.time(); c = C[id_]; mx, mz, yaw = c['at']; ya = np.radians(yaw); f = np.array([np.sin(ya), -np.cos(ya)]); r = np.array([-f[1], f[0]]); s = 300+list(C).index(id_)*20; y0 = T(mx, mz) if not c.get('low') else .42; N = []; fl = y0-(.1 if c.get('low') else .25); prev = None
    for q in c['nodes']:
        x, z = mx+f[0]*q[0]+r[0]*q[1], mz+f[1]*q[0]+r[1]*q[1]; rx, ry = q[2], q[3]; roof = min(T(x+a, z+b) for a in (-rx, 0, rx) for b in (-rx, 0, rx))-2.2
        if q[0] > 4 and not c.get('low'): L = q[0]-prev; fl = max(min(fl, roof-1.72*ry), fl-L*.50)
        elif q[0] <= 4 and c.get('flat') and q[0] > 0: fl -= 1.2
        prev = q[0]; N.append([x, fl+.72*ry, z, rx, ry, q[4] if len(q) > 4 else 0]); cover = T(x, z)-(fl+1.72*ry)
        if q[0] > 8 and cover < 1.4: print('  thin roof at', q, round(cover, 1))
    N = np.array(N); ml = N[:]
    # crag around the mouth: jamb, jamb, lintel, back
    big = 1. if c.get('flat') else .72; P0 = lambda q: joints(q, 1.2, 1.15, 1.0, jit=11, cuts=9, lo=.66, hi=.9); BL = []; rx = N[1, 3]
    for a, b, up, sc, sd in ((1.5, -(rx+2.5*big), .25, 2.5*big, 1), (1.2, rx+2.7*big, .1, 2.6*big, 2), (3.4 if c.get('flat') else 4.6 if c.get('low') else 1.8, .3, 1., 2.7*big, 3), (7.5, -2.6, .0, 3.2*big, 4), (7.8, 3.0, .1, 2.9*big, 5), (-2.5, rx+4.6*big, -.35, 1.5*big, 6)):
        x, z = mx+f[0]*a+r[0]*b, mz+f[1]*a+r[1]*b; g = T(x, z); BL.append(([x, (g+up*sc if up < 1 else y0+2*N[1, 4]*.9+sc*.42), z, sc, ya+sd*1.3], P0(s+sd)))
    if not c.get('flat') and c['type'] != 'x': BL = BL[:3]+BL[5:]
    if c.get('low'): BL = [BL[0], BL[1], BL[2]]
    B = np.array([b[0] for b in BL]); BQ = np.array([b[1] for b in BL]); bp = par(p0=.03, p1=.26, p2=1.2, p3=.09, p4=3.4, p5=.028, p6=9, p13=.008, p14=.10, p15=BQ.shape[1])
    holes = []; hr = lambda x, z, R: holes.append([x, T(x, z), z, R])
    if c.get('low'): hr(mx-f[0]*3.5, mz-f[1]*3.5, 4.2)
    if c.get('flat'): hr(mx+f[0]*.5, mz+f[1]*.5, 3.1); hr(mx+f[0]*5, mz+f[1]*5, 3.1)
    else: hr(mx+f[0]*1.6, mz+f[1]*1.6, rx*1.28+.35)
    shaft = None
    if 'sky' in c: a = N[c['sky']]; sx, sz = a[0]+a[3]*.35, a[2]-a[3]*.3; g = T(sx, sz); shaft = (sx, sz, a[1], g+3, 1.55); hr(sx, sz, 2.1)
    lo = np.array([N[:, 0].min()-9, 0, N[:, 2].min()-9]); hi_ = np.array([N[:, 0].max()+9, 0, N[:, 2].max()+9]); lo[1] = (N[:, 1]-N[:, 4]).min()-1.6; tops = [b[1]+1.4*b[3] for b in B]+[N[1, 1]+N[1, 4]+2]+([shaft[3]] if shaft else []); hi_[1] = max(tops); h = .25; n = np.ceil((hi_-lo)/h).astype(int)+1
    TG = np.array([[T(lo[0]+i*h, lo[2]+k*h) for k in range(n[2])] for i in range(n[0])]); S, O, A = fields(lo, h, n, N, TG, B, BQ, bp, c['mode'], s)
    X, Y, Z = [np.arange(n[a])*h+lo[a] for a in range(3)]
    if shaft: sx, sz, ya0, yb, R = shaft; q = np.hypot(X[:, None]-sx, Z[None]-sz); w = np.array([[gn(x*.5, 0, z*.5, s+40) for z in Z] for x in X]); m = (Y >= ya0) & (Y <= yb); S[:, m, :] = np.maximum(S[:, m, :], np.where(1, (R*(1+.5*w)-q), 0)[:, None, :]*.9)
    # dripstone: matched stalactite / stalagmite pairs off the walking line
    R = np.random.default_rng(s); path = N[:, [0, 2]]; done = 0; props = []
    for _ in range(3000):
        if done >= c['spel']: break
        i, k = R.integers(4, n[0]-4), R.integers(4, n[2]-4); col = S[i, :, k]; op = np.nonzero((col > 0) & (Y < TG[i, k]-2) & (A[i, :, k] < 0))[0]
        if len(op) < 9: continue
        a, b = Y[op[0]], Y[op[-1]]; x, z = X[i], Z[k]; dl = min(np.hypot(*(np.array([x, z])-(p+(q-p)*np.clip(((np.array([x, z])-p)@(q-p))/((q-p)@(q-p)), 0, 1)))) for p, q in zip(path[:-1], path[1:]))
        H = b-a; Ls = H*R.uniform(.12, .5)*(1 if dl > 1.3 else .35); Lm = H*R.uniform(.10, .42)*(R.random() < .6) if dl > 1.6 else 0
        if R.random() < .12 and dl > 2: Ls = Lm = H*.56
        done += 1; I = slice(max(i-5, 0), i+6); K_ = slice(max(k-5, 0), k+6); q = np.hypot(X[I][:, None]-x, Z[K_][None]-z)[:, None, :]; yy = Y[None, :, None]
        for y1, L, sg in ((b+.2, Ls+.2, 1), (a-.2, Lm+.2, -1)):
            if L < .45: continue
            t = np.clip((y1-yy)*sg/L, 0, 1.2); r0 = (.10+.11*L)*(1.25 if sg < 0 else 1); d = (q-r0*np.maximum(1-t, 0)**.7-.06*(t < 1)) *.8; d = np.where((t <= 0) | (t >= 1.02), 9, d); S[I, :, K_] = np.minimum(S[I, :, K_], d)
    V, Tr = surface_nets(S.astype(np.float32)); W = V*h+lo; gi = np.clip(np.round(V).astype(int), 0, np.array(n)-1); tv = np.array([T(a, b) for a, b in W[:, [0, 2]]]); inh = np.zeros(len(W), bool); near = np.zeros(len(W), bool)
    for a in holes: q = np.sqrt((W[:, 0]-a[0])**2+(W[:, 1]-a[1])**2+(W[:, 2]-a[2])**2); inh |= q < a[3]*1.14+.45; near |= q < a[3]*.86
    isT = (np.abs(W[:, 1]-tv) < .34) & (O[gi[:, 0], gi[:, 1], gi[:, 2]] > .30) & ~inh; W[(np.abs(W[:, 1]-tv) < .34) & (O[gi[:, 0], gi[:, 1], gi[:, 2]] > .30) & ~near, 1] -= .05
    keep = ~isT[Tr].all(1); edge = ((V < 1.2) | (V > np.array(n)-2.8)).any(1); keep &= ~edge[Tr].any(1); Tr = Tr[keep]
    from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components   # drop specks
    nc, lab = connected_components(coo_matrix((np.ones(len(Tr)*2), (Tr[:, [0, 1]].ravel(), Tr[:, [1, 2]].ravel())), shape=(len(W),)*2), directed=False); cnt = np.bincount(lab[Tr[:, 0]], minlength=nc); Tr = Tr[cnt[lab[Tr[:, 0]]] > 250]
    v, tr = simplify(W.astype(np.float32), Tr, 24000); g = (v-lo)/h; e = 1.; Gs = S.astype(np.float32); NN = np.array([[tri(Gs, *(p+d*e))-tri(Gs, *(p-d*e)) for d in np.eye(3)] for p in g.astype(float)]); NN /= np.linalg.norm(NN, axis=1, keepdims=True)+1e-9
    HP, Wt, K, ao = light(v.astype(float), NN, Gs, lo, h, TG, dirs(110)); kt = cKDTree(v); hit = (K < 0) & (Wt > 0); ix = np.zeros(K.shape, int); ix[hit] = kt.query(HP[hit]+lo)[1]; L0 = (Wt*np.maximum(K, 0)).sum(1); L = L0.copy(); alb = .26 if c['mode'] == 2 else .42
    for _ in range(6): L = L0+alb*(Wt*np.where(hit, L[ix], 0)).sum(1)
    # panels for paintings: smooth, nearly vertical chamber walls
    pan = []; props = []
    for j in np.nonzero(N[:, 5])[0]:
        for a in np.arange(0, 6.283, .26):
            d = np.array([np.cos(a), 0, np.sin(a)]); p = np.array([N[j, 0], N[j, 1]-N[j, 4]*.72+1.65, N[j, 2]]); pts = []
            for u in (-.8, 0, .8):
                for w in (-.5, 0, .5):
                    q = p+np.array([-d[2]*u, w, d[0]*u]); t = 0.
                    while t < 12 and tri(Gs, *((q+d*t-lo)/h)) > .02: t += .06
                    pts.append(t)
            pts = np.array(pts)
            if pts.max() < 11 and pts.min() > 2: P = p+d*pts[4]; pan.append((pts.std()+.03*abs(pts[4]-4), P, d, pts[4]))
    pan.sort(key=lambda q: q[0]); sel = []
    for q in pan:
        if len(sel) < c['paint'] and all(np.linalg.norm(q[1]-o[1]) > 2.7 for o in sel): sel.append(q)
    D = []
    for sd, P, d, _ in sel:
        g2 = []; tn = np.array([-d[2], 0, d[0]])
        for b in range(13):
            for a in range(19):
                q = P-d*1.4+tn*(1.35-2.7*a/18)+np.array([0, .95-1.9*b/12, 0]); t = 0.
                while t < 3.2 and tri(Gs, *((q+d*t-lo)/h)) > .015: t += .02
                w = q+d*(t-.045); g2.append(np.round(w, 3).tolist())
        D.append(dict(p=np.round(P, 2).tolist(), n=np.round(-d, 3).tolist(), v=g2))
    ch = [int(j) for j in np.nonzero(N[:, 5])[0]] or [len(N)//2]; m = N[ch[0]]; Gc = np.clip(S[::2, ::2, ::2]*63, -127, 127).astype(np.int8)
    np.savez(f'{CACHE}/cave_{id_}.npz', v=v, t=tr, n=NN, ao=ao, L=np.clip(L, 0, 1), g=Gc); fr = [round(float(np.linalg.norm(N[-1]-N[0])), 1)]
    json.dump(dict(id=id_, name=c['name'], type=c['type'], mat=c['mat'], mode=c['mode'], lo=lo.tolist(), h=h*2, dim=list(Gc.shape), holes=np.round(holes, 2).tolist(), mouth=[mx, round(y0, 2), mz, yaw], nodes=np.round(N, 2).tolist(), chamber=[round(m[0], 2), round(m[1]-.72*m[4], 2), round(m[2], 2), round(m[3], 2)], panels=D, sky=[round(float(q), 2) for q in shaft] if shaft else None), open(f'{CACHE}/cave_{id_}.json', 'w')); print(id_, 'tris', len(Tr), len(tr), 'grid', n, 'panels', len(D), 'floor drop', round(y0-N[:, 1].min(), 1), 'L', np.round(np.percentile(L, [5, 50, 95]), 3), f'{time.time()-t0:.0f}s', flush=True)
def pack():
    J = {}; b = bytearray()
    for i in C:
        z = np.load(f'{CACHE}/cave_{i}.npz'); j = json.load(open(f'{CACHE}/cave_{i}.json')); o = np.array(j['lo']); r = np.zeros(len(z['v']), dtype=[('p', '<f4', 3), ('n', 'i1', 4), ('a', 'u1', 4)]); r['p'] = z['v']-o; r['n'][:, :3] = np.round(np.nan_to_num(z['n'])*127); r['a'][:, 0] = z['ao']*255; r['a'][:, 1] = 128; r['a'][:, 2] = 128; r['a'][:, 3] = np.sqrt(z['L'])*255; idx = z['t'].astype('<u2').tobytes(); idx += b'\0'*(-len(idx) % 4)
        j['geo'] = [len(b), len(r), len(b)+16*0+r.nbytes, int(z['t'].size)]; b += r.tobytes()+idx; j['grid'] = len(b); b += z['g'].tobytes(); b += b'\0'*(-len(b) % 4); J[i] = j
    open(f'{OUT}/caves.bin', 'wb').write(b); json.dump(J, open(f'{OUT}/caves.json', 'w'), separators=(',', ':')); print(len(J), len(b)//1024, 'KB')
if __name__ == '__main__':
    if sys.argv[1] == 'pack': pack()
    else: [build(i) for i in (C if sys.argv[1] == 'all' else sys.argv[1].split(','))]
