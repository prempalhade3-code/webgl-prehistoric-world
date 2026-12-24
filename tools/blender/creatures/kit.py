"""CREATURE KIT: author an animal as skeleton + anatomical volumes + sculpt strokes, get a game-ready skinned GLB.
See docs/creatures-art.md. Runs in .cache/venv python (numba); Blender is only used by bl_mesh.py (retopo, UV) and bl_render.py (Cycles sheets)."""
import os, sys, json, struct, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import core as C
from core import ROOT, CAP, ELL, SWEEP, LOFT, STROKE, DISP, NOISE, MERGE
CACHE = os.path.join(ROOT, '.cache', 'creatures'); OUT = os.path.join(ROOT, 'assets', 'creatures'); os.makedirs(CACHE, exist_ok=True)
A = lambda *v: np.array(v[0] if len(v) == 1 else v, float)
def rotx(deg): c, s = np.cos(np.radians(deg)), np.sin(np.radians(deg)); return A([[1, 0, 0], [0, c, -s], [0, s, c]])   # + = nose down / jaw open
def nrm(v): v = np.asarray(v, float); return v/(np.linalg.norm(v, axis=-1, keepdims=True)+1e-12)
def sstep(a, b, x): t = np.clip((np.asarray(x)-a)/(b-a), 0, 1); return t*t*(3-2*t)
def lerp(a, b, t): return a+(b-a)*t
def spline(P, n, closed=False):
    """centripetal-ish Catmull-Rom through rows of P (any number of columns), n samples, uniform in chord length of the first 3 columns"""
    P = np.asarray(P, float); k = len(P)
    if k == 2: t = np.linspace(0, 1, n)[:, None]; return P[0]*(1-t)+P[1]*t
    from scipy.interpolate import PchipInterpolator, CubicSpline
    s = np.r_[0, np.cumsum(np.maximum(np.linalg.norm(np.diff(P[:, :3], axis=0), axis=1), 1e-6))]; t = np.linspace(0, s[-1], n)
    a = CubicSpline(s, P[:, :3])(t); return np.hstack([a, PchipInterpolator(s, P[:, 3:])(t)]) if P.shape[1] > 3 else a
def curve(pts, n=None):
    """1-D profile: list of (x, value...) -> function of x, monotone cubic (no overshoot)"""
    from scipy.interpolate import PchipInterpolator
    p = np.asarray(pts, float); f = PchipInterpolator(p[:, 0], p[:, 1:] if p.shape[1] > 2 else p[:, 1]); lo, hi = p[0, 0], p[-1, 0]; return lambda x: f(np.clip(x, lo, hi))
M3 = A(-1, 1, 1)

# ================================================================== skeleton
class Skel:
    """joints in world metres. bone local +Y runs to the child / tail, local +X = the animal's left (world +X) as closely as possible,
    so a positive rotation about local X: opens the jaw, lowers head and neck, raises the tail, swings thigh and foot backwards."""
    def __init__(s): s.names = []; s.par = {}; s.a = {}; s.b = {}
    def bone(s, n, par, head, tail): s.names.append(n); s.par[n] = par; s.a[n] = A(head); s.b[n] = A(tail); return n
    def chain(s, names, par, pts):
        for i, n in enumerate(names): s.bone(n, par, pts[i], pts[i+1]); par = n
        return par
    def mirror(s):
        for n in [n for n in s.names if n.endswith('_L')]:
            r = n[:-2]+'_R'; p = s.par[n]; s.bone(r, p[:-2]+'_R' if p.endswith('_L') else p, s.a[n]*M3, s.b[n]*M3)
        return s
    def dir(s, n): return nrm(s.b[n]-s.a[n])
    def world(s):
        o = {}
        for n in s.names:
            m = np.eye(4)
            if n != 'root':
                y = s.dir(n); x = A(1, 0, 0)-y*y[0]
                if np.linalg.norm(x) < .2: x = A(0, 0, 1)-y*y[2]
                x = nrm(x); m[:3, 0] = x; m[:3, 1] = y; m[:3, 2] = np.cross(x, y)
            m[:3, 3] = s.a[n]; o[n] = m
        return o

# ================================================================== sculpt program
class Sculpt:
    """ordered list of operations. Shapes (union / subtract / intersect with smooth radius k) are written to a layer; displacement strokes edit a layer;
    merge() folds a layer into another. The result is layer 'body'. `tag` names the skinning part a shape belongs to."""
    def __init__(s, sk=None): s.sk = sk; s.I = []; s.F = []; s.K = []; s.S = []; s.T = []; s.BB = []; s.ns = 0; s.nt = 0; s.layers = {'body': 0}; s.tags = {}; s.eyes = []; s.warps = []; s.paths = {}; s.XR = np.eye(3); s.Xt = np.zeros(3)
    # local frames: everything between push() and pop() is authored in a rotated / shifted sagittal frame (head space, jaw space)
    def push(s, R, t): s._st = getattr(s, '_st', []); s._st.append((s.XR, s.Xt)); s.Xt = s.XR@A(t)+s.Xt; s.XR = s.XR@np.asarray(R, float)
    def pop(s): s.XR, s.Xt = s._st.pop()
    def pt(s, p): return np.asarray(p, float)@s.XR.T+s.Xt
    def vec(s, v): return np.asarray(v, float)@s.XR.T
    def _lay(s, l): return s.layers.setdefault(l, len(s.layers))
    def _tag(s, t): return -1 if t is None else s.tags.setdefault(t, len(s.tags))
    def _add(s, ty, op, layer, f, k, bb, tag=None, off=0, cnt=0, toff=0, nth=0, kind=0, grow=0.):
        s.I.append([ty, op, s._lay(layer), off, cnt, toff, nth, kind, s._tag(tag)]); r = np.zeros(20); r[:len(f)] = f; r[19] = -grow; s.F.append(r); s.K.append(k); lo, hi = bb; e = k+max(grow, 0)+.002; s.BB.append(np.r_[np.asarray(lo)-e, np.asarray(hi)+e])
    def _pool(s, R): o = s.ns; s.S.append(R); s.ns += len(R); return o
    @staticmethod
    def _m(tag, side): return tag if tag is None or not tag.endswith('_L') or side > 0 else tag[:-2]+'_R'
    def _sides(s, mirror): return ((1, A(1, 1, 1)), (-1, M3)) if mirror else ((1, A(1, 1, 1)),)
    def cap(s, a, b, ra, rb=None, k=.05, tag=None, op=0, layer='body', mirror=False, grow=0.):
        rb = ra if rb is None else rb; a, b = s.pt(a), s.pt(b)
        for sd, m in s._sides(mirror): p, q = a*m, b*m; s._add(CAP, op, layer, [*p, *q, ra, rb], k, (np.minimum(p-ra, q-rb), np.maximum(p+ra, q+rb)), s._m(tag, sd), grow=grow)
    @staticmethod
    def frame(axis=None, up=None):
        """rows = local x,y,z axes. y along `axis`, z toward `up`"""
        y = nrm(axis) if axis is not None else A(0, 1, 0); u = A(up) if up is not None else (A(0, 0, 1) if abs(y[2]) < .9 else A(0, 1, 0)); z = nrm(u-y*np.dot(u, y)); return np.stack([np.cross(y, z), y, z])
    def _ell(s, ty, op, c, r, R, k, tag, layer, mirror, extra=(), kind=0, grow=0.):
        c = s.pt(c); R = s.vec(R); r = A(r) if np.ndim(r) else A(r, r, r)
        for sd, m in s._sides(mirror): Q = R*m; ext = np.sqrt(((Q*r[:, None])**2).sum(0)); s._add(ty, op, layer, [*(c*m), *Q.ravel(), *r, *extra], k, (c*m-ext, c*m+ext), s._m(tag, sd), kind=kind, grow=grow)
    def ell(s, c, r, axis=None, up=None, k=.05, tag=None, op=0, layer='body', mirror=False, grow=0.):
        """ellipsoid: radii r = (across, along axis, toward up); without axis: world x,y,z radii"""
        s._ell(ELL, op, c, r, np.eye(3) if axis is None else s.frame(axis, up), k, tag, layer, mirror, grow=grow)
    def bump(s, c, r, h, axis=None, up=None, kind=0, layer='body', mirror=False):
        """displace outwards by h metres inside an ellipsoid (h<0 = dent). kind 0 soft, 1 sharp, 2 plateau, 3 spike"""
        s._ell(DISP, 0, c, r, np.eye(3) if axis is None else s.frame(axis, up), 0, None, layer, mirror, [h], kind)
    def noise(s, h, f, c=(0, 2, 0), r=50., layer='body'):
        f = A(f) if np.ndim(f) else A(f, f, f); s._ell(NOISE, 0, c, r, np.eye(3), 0, None, layer, False, [h, *f])
    def muscle(s, pts, r, flat=1., nrm_=None, k=.05, tag=None, op=0, layer='body', mirror=False, n=26, spindle=True, grow=0.):
        """muscle belly along a curve. pts: points (origin .. insertion); r: max radius, or list of (t,radius); flat: thickness / width; nrm_: the thin direction (outward)"""
        P = spline(s.pt(pts), n); t = np.linspace(0, 1, n)
        rr = np.asarray(curve(r)(t)) if np.ndim(r) else (r*(.28+.72*np.sin(np.pi*np.clip(t, 0, 1)**.85)**.8) if spindle else np.full(n, r))
        T = nrm(np.gradient(P, axis=0)); N = s.vec(nrm_ if nrm_ is not None else (1, 0, 0)); N = np.broadcast_to(N, P.shape) if N.ndim == 1 else spline(N, n); N = nrm(N-T*(N*T).sum(1, keepdims=True)); fl = np.asarray(curve(flat)(t)) if np.ndim(flat) else np.full(n, flat)
        for sd, m in s._sides(mirror): R = np.column_stack([P*m, rr, N*m, fl, np.ones(n)]); s._add(SWEEP, op, layer, [], k, ((P*m-rr[:, None]).min(0), (P*m+rr[:, None]).max(0)), s._m(tag, sd), s._pool(R), n, grow=grow)
    def snap(s, W, layer='body', it=7):
        """slide world points on to the surface sculpted so far"""
        p = s.prog(); l = s._lay(layer); P = np.array(W, float); P0 = P.copy(); e = .006; E = np.array([[1, -1, -1], [-1, -1, 1], [-1, 1, -1], [1, 1, 1]], float)
        for _ in range(it): D = C.eval_pts(p, np.vstack([P]+[P+q*e for q in E]), 1, l)[0].reshape(5, -1).astype(float); G = nrm(np.einsum('ij,ik->jk', D[1:], E)); P = P-G*np.clip(D[0], -.12, .12)[:, None]*.9
        m = np.linalg.norm(P-P0, axis=1).max(); 
        if m > .22: print(f'  snap moved {m:.2f} m near', P0.mean(0).round(2))
        return P
    def stroke(s, pts, r, h, kind=0, layer='body', mirror=False, n=None, taper=.35, snap=True):
        """clay stroke: raise (h>0) or carve (h<0) along a curve near the surface; the curve is snapped on to the skin sculpted so far in that layer. r may be list of (t,r), h list of (t,h). taper: fraction faded at both ends"""
        n = n or max(8, min(32, len(pts)*6)); P = spline(s.pt(pts), n); P = s.snap(P, layer) if snap else P; t = np.linspace(0, 1, n); rr = np.asarray(curve(r)(t)) if np.ndim(r) else np.full(n, r); hh = np.asarray(curve(h)(t)) if np.ndim(h) else np.full(n, h, float)
        am = hh/max(np.abs(hh).max(), 1e-9); H = hh[np.abs(hh).argmax()]; am = np.abs(am)*(np.minimum(1, np.minimum(t, 1-t)/max(taper, 1e-6)+.02)**.8 if taper else 1)
        for sd, m in s._sides(mirror): R = np.column_stack([P*m, rr, np.zeros((n, 3)), np.ones(n), am]); s._add(STROKE, 0, layer, [H], 0, ((P*m-rr[:, None]).min(0), (P*m+rr[:, None]).max(0)), None, s._pool(R), n, kind=kind)
    def loft(s, axis, table, k=.05, tag=None, op=0, layer='body', up=(0, 1, 0), grow=0., cap=(0, 0)):
        """axis: [n,3] stations (dense), table: [n,nth] radius for theta 0 (dorsal) .. pi (ventral), mirror symmetric. cap: length of the rounded end beyond the first / last station (0 = plain); let the profile level out before a capped end"""
        P = s.pt(axis); T = nrm(np.gradient(P, axis=0)); up = s.vec(up); U = nrm(up-T*(T@up)[:, None]); n, m = table.shape; o = s.nt; s.T.append(table.ravel()); s.nt += table.size; e = np.maximum(table.max(1), max(cap))[:, None]
        s._add(LOFT, op, layer, list(cap), k, ((P-e).min(0), (P+e).max(0)), tag, s._pool(np.column_stack([P, T, U])), n, o, m, grow=grow)
    def merge(s, src, dst='body', k=.02): s._add(MERGE, 0, dst, [], k, (A(-99, -99, -99), A(99, 99, 99)), kind=s._lay(src))
    def warp(s, c, r0, r1, scale, mirror=False):
        """give the sphere r0 around c `scale` times more grid + polygon resolution, blending out at r1"""
        for _, m in s._sides(mirror): s.warps.append([*(A(c)*m), r0, r1, scale])
    def prog(s):
        S = np.vstack([np.pad(r, ((0, 0), (0, 9-r.shape[1]))) for r in s.S]) if s.S else np.zeros((1, 9)); T = np.concatenate(s.T) if s.T else np.zeros(1)
        W = np.array(s.warps, float).reshape(-1, 6).copy()
        for i in range(1, len(W)): W[i, :3] = C.fwd(W[:i], *W[i, :3])
        return (np.array(s.I, np.int64), np.array(s.F), np.array(s.K, float), S, T, np.array(s.BB), W)

def profile_loft(stations, n=96, nth=65):
    """stations: rows (y, z, half_width, up, down, n_top, n_bottom [, width_height]) along a sagittal axis curve (x=0).
    half_width at the widest line; up/down = distance from axis to dorsal / ventral line; n_* superellipse exponents (2 = ellipse, <2 = keeled, >2 = boxy);
    width_height: vertical offset of the widest line as fraction (-1..1). returns axis[n,3], table[n,nth]"""
    P = np.asarray(stations, float); P = P if P.shape[1] > 7 else np.column_stack([P, np.zeros(len(P))]); R = spline(np.column_stack([np.zeros(len(P)), P]), n); th = np.linspace(0, np.pi, nth); ax = R[:, :3]; t = np.zeros((n, nth)); s_, c_ = np.sin(th), np.cos(th)
    for i in range(n):
        w, u, d, nu, nd, o = np.maximum(R[i, 3:9], [1e-4, 1e-4, 1e-4, .8, .8, -1]); o = R[i, 8]; off = o*(u if o > 0 else d)
        r = np.full(nth, 1e-4); lo = np.zeros(nth); hi = np.full(nth, max(w, u, d)*1.6)
        for _ in range(26):
            m = (lo+hi)/2; x = m*s_; y = m*c_-off; e = np.where(y > 0, nu, nd); H = np.where(y > 0, max(u-off, 1e-4), max(d+off, 1e-4)); f = (np.abs(x)/w)**e+(np.abs(y)/H)**e; ins = f < 1; lo = np.where(ins, m, lo); hi = np.where(ins, hi, m)
        t[i] = (lo+hi)/2
    return ax, t

# ================================================================== grid
class Grid:
    def __init__(s, sc, h, pad=.12, quiet=False):
        t0 = time.time(); p = s.prog = sc.prog(); s.sc = sc; sh = p[0][:, 0] < STROKE; un = sh & (p[0][:, 1] == 0); lo = p[5][un, :3].min(0)-pad; hi = p[5][un, 3:].max(0)+pad; s.lo, s.hi = lo, hi
        co = np.stack(np.meshgrid(*[np.linspace(lo[a], hi[a], 24) for a in range(3)], indexing='ij'), -1).reshape(-1, 3); q = C.warp_pts(p[6], co, 1); qo = q.min(0)-h*4; nb = np.ceil((q.max(0)+h*4-qo)/(h*C.B)).astype(int)
        act = C.find_blocks(p, qo, h, nb, 1.); s.BL = np.argwhere(act).astype(np.int64); s.IX = np.full(tuple(nb), -1, np.int32); s.IX[tuple(s.BL.T)] = np.arange(len(s.BL)); s.D = C.fill_blocks(p, qo, h, s.BL, h*3)
        s.ch = .06; n = np.ceil((hi-lo)/s.ch).astype(int)+1; s.CG = C.eval_dense(p, lo, s.ch, *n); s.g = (qo, float(h), s.IX, s.D, p[6], lo, s.ch, s.CG); s.h = h; s.qo = qo
        if not quiet: print(f'grid {len(s.BL)} blocks {s.D.nbytes/1e6:.0f} MB, {len(p[0])} ops, {time.time()-t0:.1f}s', flush=True)
    def mesh(s, warped=False):
        P, Q, lost = C.surface_nets(s.qo, s.h, s.IX, s.BL, s.D); 
        if lost: print('surface nets: open edges', lost)
        return (P, Q) if warped else (C.warp_pts(s.prog[6], P, -1), Q)
    def tags(s, P): D, T = C.eval_pts(s.prog, np.asarray(P, float), len(s.sc.tags)); return {k: T[:, i] for k, i in s.sc.tags.items()}
    def shot(s, path, views, w=900, h=560, cols=2, sun=(.45, .75, .5)):
        """clay contact sheet. views: (eye, target, fov_deg) or (dir, target, half_height, 'ortho')"""
        from PIL import Image; t0 = time.time(); L = []; E = np.array(s.sc.eyes, float).reshape(-1, 4)
        for v in views:
            o = len(v) > 3; tg = A(v[1]); e = A(v[0]); f = nrm(-e if o else tg-e); cam = tg-f*12 if o else e; r = nrm(np.cross(f, A(0, 1, 0))); R = np.stack([r, np.cross(r, f), f])
            im = C.render(s.g, cam, R, np.radians(v[2]) if not o else 1., w, h, s.lo, s.hi, nrm(A(sun)), float(v[2]) if o else 0., E)[..., :3]; im = im*1.25; im = np.clip((im*(2.51*im+.03))/(im*(2.43*im+.59)+.14), 0, 1)**(1/2.2); L.append(Image.fromarray((im*255).astype(np.uint8)))
        r = -(-len(L)//cols); S = Image.new('RGB', (cols*w, r*h)); [S.paste(i, (j % cols*w, j//cols*h)) for j, i in enumerate(L)]; p = os.path.join(ROOT, path); os.makedirs(os.path.dirname(p), exist_ok=True); S.save(p, quality=90); print(f'{path} {time.time()-t0:.1f}s', flush=True)

# ================================================================== skinning
def vert_adj(F, n):
    import scipy.sparse as sp
    e = np.vstack([F[:, [i, (i+1) % F.shape[1]]] for i in range(F.shape[1])]); e = e[e[:, 0] != e[:, 1]]; a = sp.coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(n, n)).tocsr(); a = a+a.T; a.data[:] = 1; return a
def chain_weights(P, sk, bones, J_):
    """weights along bones[0] (parent) .. bones[-1]. J_[bone] = half width of the blend at the joint where `bone` starts, or (half width, offset along the bone) for limb roots
    whose blend plane should follow the limb instead of the bisector (hip, shoulder)."""
    n = len(P); k = len(bones); D = np.stack([seg_dist(P, sk.a[b], sk.b[b]) for b in bones]); near = D.argmin(0); t = np.ones((k+1, n)); t[k] = 0
    for j in range(1, k):
        a, b = bones[j-1], bones[j]; w = J_[b]; pj = sk.a[b]
        if np.ndim(w): w, off = w; nn = sk.dir(b); pj = pj+nn*off; root = True
        else: nn = nrm(sk.dir(a)+sk.dir(b)); root = False
        x = sstep(-w, w, (P-pj)@nn); t[j] = x if root else np.where(near < j-2, 0, np.where(near > j+1, 1, x))
    for j in range(1, k): t[j] = np.minimum(t[j], t[j-1])
    return {b: t[j]-t[j+1] for j, b in enumerate(bones)}
def skin(P, F, sk, grid, SK, tags=None, it=8, extra=None):
    """SK: {tag: (bones, joint widths, sigma)}. Part membership = softmax of the unsmoothed distance to each part's volumes (sigma metres), then weights along the part's chain, then
    mesh smoothing. extra(W, idx, P, tags) may edit (jaw corner, breath, throat)."""
    T = tags or grid.tags(P); ix = {n: i for i, n in enumerate(sk.names)}; W = np.zeros((len(P), len(ix))); M = np.stack([-T[t]/SK[t][2] for t in SK]); M = np.exp(M-M.max(0)); M /= M.sum(0)
    for m, (bones, wd, _) in zip(M, SK.values()):
        for ch in (bones if isinstance(bones[0], (list, tuple)) else [bones]):
            w = chain_weights(P, sk, ch, wd)
            for b in ch[1:]: W[:, ix[b]] += m*w[b]
        r = (bones if isinstance(bones[0], (list, tuple)) else [bones])[0][0]; ow = sum(chain_weights(P, sk, ch, wd)[b] for ch in (bones if isinstance(bones[0], (list, tuple)) else [bones]) for b in ch[1:]) if len(np.ravel(np.array(bones, object))) > 1 else 0; W[:, ix[r]] += m*np.clip(1-ow, 0, 1)
    W = smooth_w(W, F, it)
    if extra: W = extra(W, ix, P, T) 
    return W/np.maximum(W.sum(1, keepdims=True), 1e-9)
def seg_dist(P, a, b): d = b-a; t = np.clip((P-a)@d/max(d@d, 1e-9), 0, 1); return np.linalg.norm(P-a-t[:, None]*d, axis=1)
def smooth_w(W, F, it, lam=.6, pin=None):
    a = vert_adj(F, len(W)); import scipy.sparse as sp; a = sp.diags(1/np.maximum(np.asarray(a.sum(1)).ravel(), 1))@a
    for _ in range(it): V = W+(a@W-W)*lam; W = V if pin is None else np.where(pin[:, None], W, V)
    return W
def top4(W):
    J_ = np.argsort(-W, 1)[:, :4]; w = np.take_along_axis(W, J_, 1); w = np.where(w < .004, 0, w); w /= w.sum(1, keepdims=True); return J_.astype(np.uint8), w.astype(np.float32)

# ================================================================== glb
def write_glb(path, sk, prims, tex, name='creature'):
    """prims: {node: dict(p,n,uv,f,j,w)}; one skin; textures referenced by uri"""
    B_ = bytearray(); bv = []; ac = []
    def acc(a, ct, ty, tgt=None, mm=False, norm=False):
        while len(B_) % 4: B_.append(0)
        a = np.ascontiguousarray(a); bv.append({'buffer': 0, 'byteOffset': len(B_), 'byteLength': a.nbytes, **({'target': tgt} if tgt else {})}); B_.extend(a.tobytes()); d = {'bufferView': len(bv)-1, 'componentType': ct, 'count': len(a), 'type': ty}
        if norm: d['normalized'] = True
        if mm: d['min'] = [float(v) for v in a.min(0)]; d['max'] = [float(v) for v in a.max(0)]
        ac.append(d); return len(ac)-1
    W = sk.world(); names = sk.names; nodes = []; idx = {n: i for i, n in enumerate(names)}
    from scipy.spatial.transform import Rotation as Ro
    for n in names:
        m = W[n] if sk.par[n] is None else np.linalg.inv(W[sk.par[n]])@W[n]; q = Ro.from_matrix(m[:3, :3]).as_quat(); d = {'name': n, 'translation': [round(float(v), 6) for v in m[:3, 3]], 'rotation': [round(float(v), 7) for v in q]}; ch = [idx[c] for c in names if sk.par[c] == n]
        if ch: d['children'] = ch
        nodes.append(d)
    ib = np.stack([np.linalg.inv(W[n]).T for n in names]).astype(np.float32).reshape(-1, 16); skin = {'joints': list(range(len(names))), 'skeleton': 0, 'inverseBindMatrices': acc(ib, 5126, 'MAT4')}
    meshes = []; roots = [0]
    for node, m in prims.items():
        at = {'POSITION': acc(m['p'].astype(np.float32), 5126, 'VEC3', 34962, True), 'NORMAL': acc(m['n'].astype(np.float32), 5126, 'VEC3', 34962), 'TEXCOORD_0': acc(m['uv'].astype(np.float32), 5126, 'VEC2', 34962), 'JOINTS_0': acc(m['j'].astype(np.uint8), 5121, 'VEC4', 34962), 'WEIGHTS_0': acc(m['w'].astype(np.float32), 5126, 'VEC4', 34962)}
        f = m['f'].astype(np.uint32 if len(m['p']) > 65535 else np.uint16).ravel(); meshes.append({'name': node, 'primitives': [{'attributes': at, 'indices': acc(f, 5125 if f.dtype == np.uint32 else 5123, 'SCALAR', 34963), 'material': 0}]}); nodes.append({'name': node, 'mesh': len(meshes)-1, 'skin': 0}); roots.append(len(nodes)-1)
    tx = {k: i for i, k in enumerate(tex)}; mat = {'name': name, 'pbrMetallicRoughness': {'metallicFactor': 0, 'roughnessFactor': 1}}
    if 'albedo' in tx: mat['pbrMetallicRoughness']['baseColorTexture'] = {'index': tx['albedo']}
    if 'orm' in tx: mat['pbrMetallicRoughness']['metallicRoughnessTexture'] = {'index': tx['orm']}; mat['occlusionTexture'] = {'index': tx['orm']}
    if 'normal' in tx: mat['normalTexture'] = {'index': tx['normal']}
    g = {'asset': {'version': '2.0', 'generator': 'before-names creature kit'}, 'scene': 0, 'scenes': [{'nodes': roots}], 'nodes': nodes, 'skins': [skin], 'meshes': meshes, 'materials': [mat], 'accessors': ac, 'bufferViews': bv, 'extensionsUsed': ['EXT_texture_webp'], 'images': [{'uri': u, 'mimeType': 'image/webp'} for u in tex.values()], 'samplers': [{'magFilter': 9729, 'minFilter': 9987, 'wrapS': 33071, 'wrapT': 33071}], 'textures': [{'sampler': 0, 'extensions': {'EXT_texture_webp': {'source': i}}} for i in range(len(tex))]}
    while len(B_) % 4: B_.append(0)
    g['buffers'] = [{'byteLength': len(B_)}]; j = json.dumps(g, separators=(',', ':')).encode(); j += b' '*(-len(j) % 4)
    with open(path, 'wb') as f: f.write(struct.pack('<4sII', b'glTF', 2, 12+8+len(j)+8+len(B_))); f.write(struct.pack('<I4s', len(j), b'JSON')); f.write(j); f.write(struct.pack('<I4s', len(B_), b'BIN\0')); f.write(B_)
    print(f'{os.path.relpath(path, ROOT)} {os.path.getsize(path)/1e6:.2f} MB '+' '.join(f'{k}:{len(m["f"])}t/{len(m["p"])}v' for k, m in prims.items()), flush=True)
def save_webp(path, a, q=90, lossless=False):
    from PIL import Image; Image.fromarray(a).save(path, 'WEBP', quality=q, method=4, lossless=lossless)

# ================================================================== small explicit parts (teeth, claws, eyes) : vertices, triangles, normals, local uv
def tri_normals(P, F): n = np.cross(P[F[:, 1]]-P[F[:, 0]], P[F[:, 2]]-P[F[:, 0]]); N = np.zeros_like(P); [np.add.at(N, F[:, i], n) for i in range(3)]; return nrm(N)
def quads2tris(Q, P=None):
    if P is None: return np.vstack([Q[:, [0, 1, 2]], Q[:, [0, 2, 3]]])
    a = np.linalg.norm(P[Q[:, 0]]-P[Q[:, 2]], axis=1) <= np.linalg.norm(P[Q[:, 1]]-P[Q[:, 3]], axis=1); return np.vstack([Q[a][:, [0, 1, 2]], Q[a][:, [0, 2, 3]], Q[~a][:, [0, 1, 3]], Q[~a][:, [1, 2, 3]]])
def ball(c, r, nu=16, nv=10):
    th = np.linspace(0, np.pi, nv+1); ph = np.linspace(0, 2*np.pi, nu+1); T, H = np.meshgrid(th, ph, indexing='ij'); D = np.stack([np.sin(T)*np.cos(H), np.sin(T)*np.sin(H), np.cos(T)], -1); i, j = np.meshgrid(np.arange(nv), np.arange(nu), indexing='ij'); a = i*(nu+1)+j; Q = np.stack([a, a+nu+1, a+nu+2, a+1], -1).reshape(-1, 4); F = quads2tris(Q); P = D.reshape(-1, 3); F = F[(np.linalg.norm(P[F[:, 0]]-P[F[:, 1]], axis=1) > 1e-6) & (np.linalg.norm(P[F[:, 1]]-P[F[:, 2]], axis=1) > 1e-6) & (np.linalg.norm(P[F[:, 0]]-P[F[:, 2]], axis=1) > 1e-6)]; return P*r+A(c), F, P, np.stack([H/(2*np.pi), T/np.pi], -1).reshape(-1, 2)

# ================================================================== labels -> seams
def smooth_labels(L, F, it=4, minf=40):
    """majority filter + absorb small islands so that seams are clean"""
    import scipy.sparse as sp; from scipy.sparse.csgraph import connected_components
    n = len(F); e = np.sort(np.vstack([F[:, [i, (i+1) % F.shape[1]]] for i in range(F.shape[1])]), 1); f = np.tile(np.arange(n), F.shape[1]); ok = e[:, 0] != e[:, 1]; e, f = e[ok], f[ok]; o = np.lexsort((e[:, 1], e[:, 0])); e, f = e[o], f[o]; m = (e[1:] == e[:-1]).all(1); a, b, ed = f[1:][m], f[:-1][m], e[1:][m]
    A_ = sp.coo_matrix((np.ones(len(a)), (a, b)), shape=(n, n)).tocsr(); A_ = A_+A_.T; k = L.max()+1
    for _ in range(it): H = np.asarray(A_@np.eye(k, dtype=np.float32)[L]); H[np.arange(n), L] += 1.1; L = H.argmax(1)
    for _ in range(6):
        s_ = L[a] == L[b]; G = sp.coo_matrix((np.ones(s_.sum()), (a[s_], b[s_])), shape=(n, n)); nc, comp = connected_components(G, directed=False); sz = np.bincount(comp); small = sz[comp] < minf
        big = np.zeros(k, int); np.maximum.at(big, L, sz[comp]); small &= sz[comp] < big[L]
        if not small.any(): break
        H = np.asarray(A_@(np.eye(k, dtype=np.float32)[L]*(~small)[:, None])); r = small & (H.sum(1) > 0); L = np.where(r, H.argmax(1), L)
    return L, ed[L[a] != L[b]]
def default_labels(P, N, W, ix, sk, head_label=None, sole=.10, cuts=()):
    """island ids for faces. axial body: left/right halves cut into segments at the z values in `cuts`; limbs: outer / inner; feet: top / sole; head: whatever head_label(P,N,wjaw) returns (0..n)"""
    g = lambda *n: sum(W[:, ix[k]] for k in n if k in ix); L = (P[:, 0] < 0).astype(int)+2*np.searchsorted(np.sort(np.asarray(cuts)), P[:, 2]); o = 2*(len(cuts)+1); lab = {f'axial{i}': 'body' for i in range(o)}; k = o; names = [f'axial{i}' for i in range(o)]
    for root, bones in (('leg', ('thigh', 'shin', 'foot', 'toe')), ('arm', ('upperarm', 'forearm', 'hand', 'finger') if 'upperarm_L' in ix else ('wing1', 'wing2', 'wing3'))):
        for q, sg in (('L', 1), ('R', -1)):
            b = [f'{x}_{q}' for x in bones if f'{x}_{q}' in ix]
            if not b: continue
            w = g(*b); m = w > .5; near = np.stack([seg_dist(P, sk.a[x], sk.b[x]) for x in b]); nb = near.argmin(0); a = np.stack([sk.a[x] for x in b])[nb]; d = np.stack([sk.b[x]-sk.a[x] for x in b])[nb]; t = np.clip(((P-a)*d).sum(1)/(d*d).sum(1), 0, 1); off = ((P-a-d*t[:, None])[:, 0])*sg; foot = nb >= len(b)-1; solef = (P[:, 1] < sole) & (N[:, 1] < -.35)
            L = np.where(m & (off >= 0) & ~foot, k, L); L = np.where(m & (off < 0) & ~foot, k+1, L); L = np.where(m & foot, k+2, L); L = np.where(m & solef, k+3, L); names += [f'{root}_{q}_{x}' for x in ('outer', 'inner', 'foot', 'sole')]; k += 4
    if head_label is not None:
        hl, hn = head_label(P, N, W); m = hl >= 0; L = np.where(m, k+hl, L); names += ['head_'+x for x in hn]
    return L, names

# ================================================================== explicit parts
def cone(pts, r, sides=6, flat=None, up=(0, 1, 0), slot=(0, 0, 1, 1)):
    """curved horn / tooth / claw along pts (root .. tip). r: list of (t, radius); flat: list of (t, thickness ratio across `up`). uv: u around, v root -> tip inside slot (texel rect u0,v0,u1,v1)"""
    P = spline(pts, max(len(pts), 4) if not isinstance(r, tuple) else r[1]); n = len(P); t = np.linspace(0, 1, n); rr = curve(r[0] if isinstance(r, tuple) else r)(t); fl = curve(flat)(t) if flat is not None else np.ones(n); T = nrm(np.gradient(P, axis=0)); U = nrm(A(up)-T*(T@A(up))[:, None]); S = np.cross(T, U); th = np.linspace(0, 2*np.pi, sides+1); V = P[:, None]+(S[:, None]*np.cos(th)[None, :, None]*rr[:, None, None])+(U[:, None]*np.sin(th)[None, :, None]*(rr*fl)[:, None, None]); uv = np.stack(np.broadcast_arrays(slot[0]+(slot[2]-slot[0])*th[None]/(2*np.pi), slot[1]+(slot[3]-slot[1])*t[:, None]), -1); i, j = np.meshgrid(np.arange(n-1), np.arange(sides), indexing='ij'); a = i*(sides+1)+j; Q = np.stack([a, a+1, a+sides+2, a+sides+1], -1).reshape(-1, 4); F = quads2tris(Q); V = V.reshape(-1, 3); w = V.reshape(n, sides+1, 3); N_ = tri_normals(V, F).reshape(n, sides+1, 3); N_[:, 0] = N_[:, -1] = nrm(N_[:, 0]+N_[:, -1])
    good = np.linalg.norm(np.cross(V[F[:, 1]]-V[F[:, 0]], V[F[:, 2]]-V[F[:, 0]]), axis=1) > 1e-10; F = F[good]; c = (V[F].mean(1)-P.mean(0)); 
    if (np.einsum('ij,ij->i', np.cross(V[F[:, 1]]-V[F[:, 0]], V[F[:, 2]]-V[F[:, 0]]), V[F].mean(1)-P[np.minimum(F[:, 0]//(sides+1), n-1)])).sum() < 0: F = F[:, ::-1]; N_ = -N_
    return dict(p=V, f=F, n=N_.reshape(-1, 3), uv=uv.reshape(-1, 2))
def eyeball(c, r, d, slot, nu=18, nv=9, cover=.62):
    f = Sculpt.frame(d, (0, 1, 0)); T, H = np.meshgrid(np.linspace(0, np.pi*cover, nv+1), np.linspace(0, 2*np.pi, nu+1), indexing='ij'); D = f[0]*(np.sin(T)*np.cos(H))[..., None]+f[2]*(np.sin(T)*np.sin(H))[..., None]+f[1]*np.cos(T)[..., None]; q = T/(np.pi*cover)*.48; uv = np.stack([slot[0]+(slot[2]-slot[0])*(.5+q*np.cos(H)), slot[1]+(slot[3]-slot[1])*(.5-q*np.sin(H))], -1); i, j = np.meshgrid(np.arange(nv), np.arange(nu), indexing='ij'); a = i*(nu+1)+j; Q = np.stack([a, a+1, a+nu+2, a+nu+1], -1).reshape(-1, 4); F = quads2tris(Q); V = (D*r+A(c)).reshape(-1, 3); N_ = D.reshape(-1, 3); cr = np.cross(V[F[:, 1]]-V[F[:, 0]], V[F[:, 2]]-V[F[:, 0]]); F = F[np.linalg.norm(cr, axis=1) > 1e-12]; cr = np.cross(V[F[:, 1]]-V[F[:, 0]], V[F[:, 2]]-V[F[:, 0]]); F = np.where((np.einsum('ij,ij->i', cr, N_[F[:, 0]]) < 0)[:, None], F[:, ::-1], F); return dict(p=V, f=F, n=N_, uv=uv.reshape(-1, 2))
def eyelid(c, r, d, slot, open_=.95, nu=14, nv=5, thick=.07):
    """upper lid: spherical shell that hangs above the pupil line when open; closes by rotating about the lateral axis (json lid.axis, lid.close)"""
    f = Sculpt.frame(d, (0, 1, 0)); ph = np.linspace(-1.25, 1.25, nu+1); el = np.linspace(.36, 1.75, nv+1); E, H = np.meshgrid(el, ph, indexing='ij'); lat = f[0]; D = (f[1]*np.cos(E)[..., None]+f[2]*np.sin(E)[..., None])*np.cos(H)[..., None]+lat*np.sin(H)[..., None]; R = r*(1.05+thick*np.where(np.arange(nv+1)[:, None] == 0, 0, 1)); V = (D*R[..., None]+A(c)).reshape(-1, 3); uv = np.stack([slot[0]+(slot[2]-slot[0])*(H+1.25)/2.5, slot[1]+(slot[3]-slot[1])*(1-(E-.36)/1.39)], -1).reshape(-1, 2); i, j = np.meshgrid(np.arange(nv), np.arange(nu), indexing='ij'); a = i*(nu+1)+j; F = quads2tris(np.stack([a, a+1, a+nu+2, a+nu+1], -1).reshape(-1, 4)); N_ = D.reshape(-1, 3); cr = np.cross(V[F[:, 1]]-V[F[:, 0]], V[F[:, 2]]-V[F[:, 0]]); F = np.where((np.einsum('ij,ij->i', cr, N_[F[:, 0]]) < 0)[:, None], F[:, ::-1], F); return dict(p=V, f=F, n=N_, uv=uv)
def xform(part, R=np.eye(3), t=(0, 0, 0)): q = dict(part); q['p'] = part['p']@np.asarray(R).T+A(t); q['n'] = part['n']@np.asarray(R).T; return q
def mirrored(part): q = dict(part); q['p'] = part['p']*M3; q['n'] = part['n']*M3; q['f'] = part['f'][:, ::-1]; return q

def split_islands(F, L):
    """cut a triangle mesh along label borders and every non-manifold edge: returns corner -> new vertex, new vertex -> old vertex, component per face. The result is always manifold."""
    import scipy.sparse as sp; from scipy.sparse.csgraph import connected_components as cc
    n = len(F); a = F[:, [0, 1, 2]].ravel(); b = F[:, [1, 2, 0]].ravel(); ca = np.arange(3*n); cb = (np.arange(3*n)//3)*3+(np.arange(3*n)+1) % 3; k = np.sort(np.column_stack([a, b]), 1); o = np.lexsort((k[:, 1], k[:, 0])); k = k[o]; st = np.r_[True, (k[1:] != k[:-1]).any(1)]; g = np.cumsum(st)-1; cnt = np.bincount(g); first = np.nonzero(st)[0]; two = first[cnt == 2]; e, f = o[two], o[two+1]; ok = (a[e] == b[f]) & (L[e//3] == L[f//3]); e, f = e[ok], f[ok]
    r = np.r_[ca[e], cb[e]]; c = np.r_[cb[f], ca[f]]; nv, v = cc(sp.coo_matrix((np.ones(len(r)), (r, c)), shape=(3*n, 3*n)), directed=False); old = np.empty(nv, np.int64); old[v] = F.ravel(); nf, comp = cc(sp.coo_matrix((np.ones(len(e)), (e//3, f//3)), shape=(n, n)), directed=False); return v.reshape(-1, 3), old, comp

def genus(V, comp):
    """handles per island (0 for a clean disc / annulus)"""
    n = comp.max()+1; e = np.sort(np.vstack([V[:, [0, 1]], V[:, [1, 2]], V[:, [2, 0]]]), 1); ue, i, c = np.unique(e, axis=0, return_index=True, return_counts=True); ec = np.tile(comp, 3)[i]; vv, vi = np.unique(V.ravel(), return_index=True); vc = np.repeat(comp, 3)[vi]; chi = np.bincount(vc, minlength=n)-np.bincount(ec, minlength=n)+np.bincount(comp, minlength=n); b = ue[c == 1]; import scipy.sparse as sp; from scipy.sparse.csgraph import connected_components as cc
    m = V.max()+1; _, lab = cc(sp.coo_matrix((np.ones(len(b)), (b[:, 0], b[:, 1])), shape=(m, m)), directed=False); bl, bi = np.unique(lab[b[:, 0]], return_index=True); nb = np.bincount(ec[c == 1][bi], minlength=n); return (2-nb-chi)//2, nb
def cut_handles(P, F, L, rounds=5):
    """islands with a handle cannot be flattened: keep slicing them across their long axis until every piece is a disc / annulus"""
    L = L.copy(); base = L.copy()
    for r in range(rounds):
        V, old, comp = split_islands(F, L); g, nb = genus(V, comp); sz = np.bincount(comp); bad = np.nonzero((g > 0) & (sz > 8))[0]
        if r == 0: print('handles:', [(int(base[comp == c][0]), int(sz[c]), int(g[c]), int(nb[c])) for c in bad])
        if not len(bad): break
        for c in bad: m = np.nonzero(comp == c)[0]; q = P[F[m]].mean(1); d = q-q.mean(0); a = np.linalg.eigh(d.T@d)[1][:, 2]; h = d@a; L[m[h > np.median(h)]] = L.max()+1
    return split_islands(F, L)

def clean_mesh(P, F, eps=.0025, sliver=.10, rounds=6):
    """collapse tiny edges and slivers, drop flaps and loose crumbs. P is not moved"""
    import scipy.sparse as sp; from scipy.sparse.csgraph import connected_components as cc
    n0 = len(F)
    for r in range(rounds):
        F = F[(F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 0] != F[:, 2])]; _, iv, ct = np.unique(np.sort(F, 1), axis=0, return_inverse=True, return_counts=True); F = F[ct[iv.ravel()] == 1]
        X = P[F]; e = np.linalg.norm(X-np.roll(X, -1, 1), axis=2); ar = np.linalg.norm(np.cross(X[:, 1]-X[:, 0], X[:, 2]-X[:, 0]), axis=1); L = e.max(1); k = e.argmin(1); bad = np.nonzero((e.min(1) < eps) | (ar/(L*L) < sliver*.5) & (e.min(1) < L*.45))[0]
        if not len(bad): break
        used = np.zeros(len(P), bool); mp = np.arange(len(P)); d = 0
        for f in bad[np.argsort(e[bad].min(1))]:
            a, b = F[f, k[f]], F[f, (k[f]+1) % 3]
            if used[F[f]].any(): continue
            used[F[f]] = True; mp[b] = a; d += 1
        F = mp[F]
    F = F[(F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 0] != F[:, 2])]; _, iv, ct = np.unique(np.sort(F, 1), axis=0, return_inverse=True, return_counts=True); F = F[ct[iv.ravel()] == 1]; _, c = cc(sp.coo_matrix((np.ones(3*len(F)), (F.ravel(), np.roll(F, -1, 1).ravel())), shape=(len(P), len(P))), directed=False); F = F[c[F[:, 0]] == np.bincount(c[F[:, 0]]).argmax()]; u, inv = np.unique(F, return_inverse=True); print(f'clean {n0} -> {len(F)} tris'); return P[u], inv.reshape(F.shape)
