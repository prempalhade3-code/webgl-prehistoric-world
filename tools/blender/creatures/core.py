"""Numba kernels for the creature kit: SDF primitives, sparse sculpt grid, surface nets, ray-march preview, mesh helpers.
Everything here is plain arrays; the friendly API is in kit.py. All units are metres, y up, +Z forward, +X = the animal's LEFT."""
import os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
os.environ.setdefault('NUMBA_CACHE_DIR', os.path.join(ROOT, '.cache', 'numba')); os.environ.setdefault('NUMBA_NUM_THREADS', '4'); sys.pycache_prefix = os.path.join(ROOT, '.cache', 'pyc')
import numpy as np
from numba import njit, prange
B = 16; BS = B + 1  # block size in cells / samples
CAP, ELL, SWEEP, LOFT, STROKE, DISP, NOISE, MERGE = range(8)
NLAY = 8
J = dict(fastmath=True, cache=True, nogil=True)

# ------------------------------------------------------------------ noise
@njit(**J)
def hash3(i, j, k):
    h = (i * 374761393 + j * 668265263 + k * 1274126177) & 0xffffffff
    h = ((h ^ (h >> 13)) * 1274126177) & 0xffffffff
    return ((h ^ (h >> 16)) & 0xffffff) / 16777215.0
@njit(**J)
def vnoise(x, y, z):
    i, j, k = int(np.floor(x)), int(np.floor(y)), int(np.floor(z)); u, v, w = x - i, y - j, z - k
    u = u*u*u*(u*(u*6-15)+10); v = v*v*v*(v*(v*6-15)+10); w = w*w*w*(w*(w*6-15)+10)
    a = hash3(i, j, k)*(1-u) + hash3(i+1, j, k)*u; b = hash3(i, j+1, k)*(1-u) + hash3(i+1, j+1, k)*u
    c = hash3(i, j, k+1)*(1-u) + hash3(i+1, j, k+1)*u; d = hash3(i, j+1, k+1)*(1-u) + hash3(i+1, j+1, k+1)*u
    return ((a*(1-v)+b*v)*(1-w) + (c*(1-v)+d*v)*w)*2-1
@njit(**J)
def fbm(x, y, z, o):
    s = 0.; a = .5; 
    for i in range(o):
        s += a*vnoise(x, y, z); x, y, z = x*2.03+17.1, y*2.03+5.7, z*2.03-9.3; a *= .5
    return s

# ------------------------------------------------------------------ smooth ops
@njit(**J)
def smin(a, b, k):
    if k <= 1e-6: return min(a, b)
    h = max(k-abs(a-b), 0.)/k; return min(a, b) - h*h*h*k*(1/6.)
@njit(**J)
def smax(a, b, k): return -smin(-a, -b, k)

# ------------------------------------------------------------------ space warp (more resolution where it matters)
@njit(**J)
def _G(r, R0, R1, s):
    if r <= R0: return s*r, s
    L = R1-R0
    if r >= R1: return r+(s-1)*(R0+.5*L), 1.
    u = (r-R0)/L; return r+(s-1)*(R0+L*(u-u*u*u+.5*u*u*u*u)), 1+(s-1)*(1-u*u*(3-2*u))
@njit(**J)
def fwd(W, x, y, z):
    for i in range(W.shape[0]):
        dx, dy, dz = x-W[i, 0], y-W[i, 1], z-W[i, 2]; r = np.sqrt(dx*dx+dy*dy+dz*dz)
        g = _G(r, W[i, 3], W[i, 4], W[i, 5])[0]/r if r > 1e-9 else W[i, 5]
        x, y, z = W[i, 0]+dx*g, W[i, 1]+dy*g, W[i, 2]+dz*g
    return x, y, z
@njit(**J)
def inv(W, x, y, z):
    for i in range(W.shape[0]-1, -1, -1):
        dx, dy, dz = x-W[i, 0], y-W[i, 1], z-W[i, 2]; g = np.sqrt(dx*dx+dy*dy+dz*dz)
        if g < 1e-9: continue
        r = g/W[i, 5]
        for _ in range(9):
            v, dv = _G(r, W[i, 3], W[i, 4], W[i, 5]); r += (g-v)/dv
        f = r/g; x, y, z = W[i, 0]+dx*f, W[i, 1]+dy*f, W[i, 2]+dz*f
    return x, y, z
@njit(parallel=True, **J)
def warp_pts(W, P, direction):
    Q = np.empty_like(P)
    for i in prange(P.shape[0]):
        Q[i, 0], Q[i, 1], Q[i, 2] = fwd(W, P[i, 0], P[i, 1], P[i, 2]) if direction > 0 else inv(W, P[i, 0], P[i, 1], P[i, 2])
    return Q

# ------------------------------------------------------------------ primitive distances
@njit(**J)
def d_cap(p, x, y, z):   # round cone (iq)
    bx, by, bz = p[3]-p[0], p[4]-p[1], p[5]-p[2]; r1, r2 = p[6], p[7]; l2 = bx*bx+by*by+bz*bz; rr = r1-r2; a2 = l2-rr*rr; il2 = 1/max(l2, 1e-12)
    ax, ay, az = x-p[0], y-p[1], z-p[2]; yy = ax*bx+ay*by+az*bz; zz = yy-l2
    vx, vy, vz = ax*l2-bx*yy, ay*l2-by*yy, az*l2-bz*yy; x2 = vx*vx+vy*vy+vz*vz; y2 = yy*yy*l2; z2 = zz*zz*l2
    k = (1. if rr > 0 else -1. if rr < 0 else 0.)*rr*rr*x2
    if (1. if zz > 0 else -1.)*a2*z2 > k: return np.sqrt(x2+z2)*il2-r2
    if (1. if yy > 0 else -1.)*a2*y2 < k: return np.sqrt(x2+y2)*il2-r1
    return (np.sqrt(x2*max(a2, 0.)*il2)+yy*rr)*il2-r1
@njit(**J)
def m_ell(p, x, y, z):   # normalised coordinates of an oriented ellipsoid
    dx, dy, dz = x-p[0], y-p[1], z-p[2]
    return (dx*p[3]+dy*p[4]+dz*p[5])/p[12], (dx*p[6]+dy*p[7]+dz*p[8])/p[13], (dx*p[9]+dy*p[10]+dz*p[11])/p[14]
@njit(**J)
def d_ell(p, x, y, z):
    a, b, c = m_ell(p, x, y, z); k0 = np.sqrt(a*a+b*b+c*c); a, b, c = a/p[12], b/p[13], c/p[14]; k1 = np.sqrt(a*a+b*b+c*c)
    return k0*(k0-1)/k1 if k1 > 1e-9 else -min(p[12], min(p[13], p[14]))
@njit(**J)
def d_sweep(S, o, n, x, y, z):   # rows: x y z r nx ny nz flat amp. slab parametrisation between station planes keeps the belly smooth
    bi = o; bd = 1e18
    for i in range(o, o+n):
        dx, dy, dz = x-S[i, 0], y-S[i, 1], z-S[i, 2]; d = dx*dx+dy*dy+dz*dz
        if d < bd: bd = d; bi = i
    lo = max(bi-1, o); hi = min(bi+1, o+n-1); c = -1.; pf = 0.
    for i in range(lo, hi+1):
        a = max(i-1, o); b = min(i+1, o+n-1); f = (x-S[i, 0])*(S[b, 0]-S[a, 0])+(y-S[i, 1])*(S[b, 1]-S[a, 1])+(z-S[i, 2])*(S[b, 2]-S[a, 2]); f /= np.sqrt((S[b, 0]-S[a, 0])**2+(S[b, 1]-S[a, 1])**2+(S[b, 2]-S[a, 2])**2)+1e-9
        if i > lo and pf >= 0 and f < 0:
            q = i-1+pf/(pf-f)
            if c < 0 or abs(q-bi) < abs(c-bi): c = q
        pf = f
    if c < 0: c = float(bi)
    i = min(int(c), o+n-2); t = c-i
    vx, vy, vz = x-(S[i, 0]+(S[i+1, 0]-S[i, 0])*t), y-(S[i, 1]+(S[i+1, 1]-S[i, 1])*t), z-(S[i, 2]+(S[i+1, 2]-S[i, 2])*t); r = S[i, 3]+(S[i+1, 3]-S[i, 3])*t; fl = S[i, 7]+(S[i+1, 7]-S[i, 7])*t
    nx, ny, nz = S[i, 4]+(S[i+1, 4]-S[i, 4])*t, S[i, 5]+(S[i+1, 5]-S[i, 5])*t, S[i, 6]+(S[i+1, 6]-S[i, 6])*t
    vv = vx*vx+vy*vy+vz*vz; vn = vx*nx+vy*ny+vz*nz; m = np.sqrt(vv+vn*vn*(1/(fl*fl)-1)); return np.sqrt(vv)*(1-r/m) if m > 1e-9 else -r*fl
@njit(**J)
def d_loft(S, T, o, n, to, nth, x, y, z, E0, E1):
    """rows of S: pos3 tan3 up3. table R[n,nth], theta 0 = dorsal .. pi = ventral (mirror symmetric)."""
    bi = 0; bd = 1e18
    for i in range(0, n, 6):
        dx, dy, dz = x-S[o+i, 0], y-S[o+i, 1], z-S[o+i, 2]; d = dx*dx+dy*dy+dz*dz
        if d < bd: bd = d; bi = i
    for i in range(max(bi-6, 0), min(bi+7, n)):
        dx, dy, dz = x-S[o+i, 0], y-S[o+i, 1], z-S[o+i, 2]; d = dx*dx+dy*dy+dz*dz
        if d < bd: bd = d; bi = i
    lo = max(bi-2, 0); hi = min(bi+2, n-1); s = -1.; pf = 0.
    for i in range(lo, hi+1):
        q = o+i; f = (x-S[q, 0])*S[q, 3]+(y-S[q, 1])*S[q, 4]+(z-S[q, 2])*S[q, 5]
        if i > lo and pf >= 0 and f < 0:
            c = i-1+pf/(pf-f)
            if s < 0 or abs(c-bi) < abs(s-bi): s = c
        pf = f
    if s < 0: s = 0. if bi < n*.5 else float(n-1) if bi > n-3 else float(bi)
    i = min(int(s), n-2); t = s-i; q = o+i
    cx, cy, cz = S[q, 0]+(S[q+1, 0]-S[q, 0])*t, S[q, 1]+(S[q+1, 1]-S[q, 1])*t, S[q, 2]+(S[q+1, 2]-S[q, 2])*t
    ux, uy, uz = S[q, 6]+(S[q+1, 6]-S[q, 6])*t, S[q, 7]+(S[q+1, 7]-S[q, 7])*t, S[q, 8]+(S[q+1, 8]-S[q, 8])*t
    tx, ty, tz = S[q, 3]+(S[q+1, 3]-S[q, 3])*t, S[q, 4]+(S[q+1, 4]-S[q, 4])*t, S[q, 5]+(S[q+1, 5]-S[q, 5])*t
    lx, ly, lz = uy*tz-uz*ty, uz*tx-ux*tz, ux*ty-uy*tx
    dx, dy, dz = x-cx, y-cy, z-cz; a = abs(dx*lx+dy*ly+dz*lz); b = dx*ux+dy*uy+dz*uz; e = dx*tx+dy*ty+dz*tz; rho = np.sqrt(a*a+b*b)
    th = np.arctan2(a, b)*(nth-1)/np.pi; j = min(int(th), nth-2); v = th-j; w = nth
    r00, r01, r10, r11 = T[to+i*w+j], T[to+i*w+j+1], T[to+(i+1)*w+j], T[to+(i+1)*w+j+1]
    r = (r00*(1-v)+r01*v)*(1-t)+(r10*(1-v)+r11*v)*t; dth = ((r01-r00)*(1-t)+(r11-r10)*t)*(nth-1)/np.pi
    ds = np.sqrt((S[q+1, 0]-S[q, 0])**2+(S[q+1, 1]-S[q, 1])**2+(S[q+1, 2]-S[q, 2])**2)+1e-9; drs = ((r10-r00)*(1-v)+(r11-r01)*v)/ds; k = dth/max(r, .02)
    E = E1 if s > n-1.001 and e > 0 else E0 if s < .001 and e < 0 else 0.
    if E > 0: q_ = np.sqrt((rho/max(r, 1e-4))**2+(e/E)**2); return np.sqrt(rho*rho+e*e)*(1-1/max(q_, 1e-3))   # ellipsoidal end cap of length E
    return (np.sqrt(rho*rho+e*e)-r)/np.sqrt(1+min(k*k, 4.)+min(drs*drs, 4.))
@njit(**J)
def prof(kind, u):
    if u >= 1: return 0.
    if kind == 0: v = 1-u*u; return v*v
    if kind == 1: v = 1-u; return v*v*(1+.6*u)       # sharp crest / crease
    if kind == 2: v = min(1., (1-u)*2.4); return v*v*(3-2*v)  # plateau
    v = 1-u; return v*v*v
@njit(**J)
def stroke(S, o, n, kind, x, y, z):
    best = 0.
    for i in range(o, o+n-1):
        ax, ay, az = S[i, 0], S[i, 1], S[i, 2]; bx, by, bz = S[i+1, 0]-ax, S[i+1, 1]-ay, S[i+1, 2]-az
        px, py, pz = x-ax, y-ay, z-az; t = (px*bx+py*by+pz*bz)/max(bx*bx+by*by+bz*bz, 1e-12); t = 0. if t < 0 else 1. if t > 1 else t
        vx, vy, vz = px-bx*t, py-by*t, pz-bz*t; r = S[i, 3]+(S[i+1, 3]-S[i, 3])*t; d2 = vx*vx+vy*vy+vz*vz
        if d2 < r*r:
            v = prof(kind, np.sqrt(d2)/r)*(S[i, 8]+(S[i+1, 8]-S[i, 8])*t)
            if v > best: best = v
    return best

@njit(**J)
def ev(ids, nid, I, F, K, S, T, x, y, z, L, dt):
    """evaluate the op list. I: type,op,layer,off,cnt,toff,nth,kind,tag. L: layer scratch. dt: per-tag unsmoothed distance (may be size 0)"""
    for i in range(NLAY): L[i] = 1e3
    for i in range(dt.shape[0]): dt[i] = 1e3
    for a in range(nid):
        i = ids[a]; ty = I[i, 0]; la = I[i, 2]; p = F[i]
        if ty == CAP: d = d_cap(p, x, y, z)
        elif ty == ELL: d = d_ell(p, x, y, z)
        elif ty == SWEEP: d = d_sweep(S, I[i, 3], I[i, 4], x, y, z)
        elif ty == LOFT: d = d_loft(S, T, I[i, 3], I[i, 4], I[i, 5], I[i, 6], x, y, z, p[0], p[1])
        elif ty == STROKE: L[la] -= p[0]*stroke(S, I[i, 3], I[i, 4], I[i, 7], x, y, z); continue
        elif ty == DISP:
            u, v, w = m_ell(p, x, y, z); m = u*u+v*v+w*w
            if m < 1: L[la] -= p[15]*prof(I[i, 7], np.sqrt(m))
            continue
        elif ty == NOISE:
            u, v, w = m_ell(p, x, y, z); m = u*u+v*v+w*w
            if m < 1: L[la] -= p[15]*min(1., (1-m)*2.5)*fbm(x*p[16], y*p[17], z*p[18], 3)
            continue
        else: L[la] = smin(L[la], L[I[i, 7]], K[i]); continue
        d += p[19]
        if I[i, 1] == 0:
            L[la] = smin(L[la], d, K[i]); t = I[i, 8]
            if t >= 0 and t < dt.shape[0] and d < dt[t]: dt[t] = d
        elif I[i, 1] == 1: L[la] = smax(L[la], -d, K[i])
        else: L[la] = smax(L[la], d, K[i])
    return L[0]
@njit(**J)
def cull(BB, lo, hi, ids):
    n = 0
    for i in range(BB.shape[0]):
        if BB[i, 0] <= hi[0] and BB[i, 3] >= lo[0] and BB[i, 1] <= hi[1] and BB[i, 4] >= lo[1] and BB[i, 2] <= hi[2] and BB[i, 5] >= lo[2]: ids[n] = i; n += 1
    return n
@njit(parallel=True, **J)
def eval_pts(prog, P, ntag, lay=0):
    I, F, K, S, T, BB, W = prog; n = P.shape[0]; D = np.empty(n, np.float32); TG = np.empty((n, ntag), np.float32); m = I.shape[0]
    for c in prange((n+255)//256):
        L = np.empty(NLAY); dt = np.empty(ntag); ids = np.arange(m)
        for i in range(c*256, min(n, c*256+256)):
            ev(ids, m, I, F, K, S, T, P[i, 0], P[i, 1], P[i, 2], L, dt); D[i] = L[lay]
            for t in range(ntag): TG[i, t] = dt[t]
    return D, TG
@njit(parallel=True, **J)
def eval_dense(prog, o, h, nx, ny, nz):
    """coarse far field, clamped to +0.6 m outside, op list culled per 6^3 brick"""
    I, F, K, S, T, BB, W = prog; G = np.empty((nx, ny, nz), np.float32); q = 6; pad = .6; bx, by, bz = (nx+q-1)//q, (ny+q-1)//q, (nz+q-1)//q
    for b in prange(bx*by):
        L = np.empty(NLAY); dt = np.empty(0); ids = np.empty(I.shape[0], np.int64); lo = np.empty(3); hi = np.empty(3); i0 = (b//by)*q; j0 = (b % by)*q
        for c in range(bz):
            k0 = c*q; lo[0] = o[0]+i0*h-pad; lo[1] = o[1]+j0*h-pad; lo[2] = o[2]+k0*h-pad; hi[0] = o[0]+(i0+q)*h+pad; hi[1] = o[1]+(j0+q)*h+pad; hi[2] = o[2]+(k0+q)*h+pad; m = cull(BB, lo, hi, ids); m = cull2(prog, ids, m, o[0]+(i0+q*.5)*h, o[1]+(j0+q*.5)*h, o[2]+(k0+q*.5)*h, q*h*.87, pad)
            for i in range(i0, min(i0+q, nx)):
                for j in range(j0, min(j0+q, ny)):
                    for k in range(k0, min(k0+q, nz)): G[i, j, k] = min(pad, ev(ids, m, I, F, K, S, T, o[0]+i*h, o[1]+j*h, o[2]+k*h, L, dt))
    return G
@njit(parallel=True, **J)
def find_blocks(prog, o, h, nb, smax_):
    I, F, K, S, T, BB, W = prog; A = np.zeros((nb[0], nb[1], nb[2]), np.uint8); m = I.shape[0]; bh = h*B; R = bh*.87
    for i in prange(nb[0]):
        L = np.empty(NLAY); dt = np.empty(0); ids = np.arange(m)
        for j in range(nb[1]):
            for k in range(nb[2]):
                hit = False
                for s in range(9):   # centre + octant centres: robust to approximate distances
                    if s == 0: f = (.5, .5, .5)
                    else: q = s-1; f = (.25+.5*(q & 1), .25+.5*((q >> 1) & 1), .25+.5*((q >> 2) & 1))
                    qx, qy, qz = o[0]+(i+f[0])*bh, o[1]+(j+f[1])*bh, o[2]+(k+f[2])*bh; x, y, z = inv(W, qx, qy, qz)
                    x2, y2, z2 = inv(W, qx+.01, qy+.01, qz+.01); sc = .0173205/max(np.sqrt((x2-x)**2+(y2-y)**2+(z2-z)**2), 1e-9)
                    d = abs(ev(ids, m, I, F, K, S, T, x, y, z, L, dt))*sc
                    if s == 0 and d > R*5: break
                    if d < (R*1.15 if s == 0 else R*1.15): hit = True; break
                if hit: A[i, j, k] = 1
    return A
@njit(**J)
def d_poly(S, o, n, x, y, z):   # distance to the outside of a stroke tube
    b = 1e9
    for i in range(o, o+n): b = min(b, np.sqrt((x-S[i, 0])**2+(y-S[i, 1])**2+(z-S[i, 2])**2)-S[i, 3])
    return b
@njit(**J)
def cull2(prog, ids, n, x, y, z, R, band):
    """tight per-block op list: drop everything that cannot influence values within `band` of the surface inside the ball (x,y,z,R)"""
    I, F, K, S, T, BB, W = prog; m = 0
    for a in range(n):
        i = ids[a]; ty = I[i, 0]; p = F[i]; keep = True
        if ty == CAP: keep = d_cap(p, x, y, z)+p[19] < R*1.1+K[i]+band
        elif ty == ELL: q = min(p[12], min(p[13], p[14]))/max(p[12], max(p[13], p[14])); keep = d_ell(p, x, y, z)+p[19] < (R*1.4+K[i]+band)/max(q, .4)
        elif ty == SWEEP: keep = d_sweep(S, I[i, 3], I[i, 4], x, y, z)+p[19] < R*1.6+K[i]+band
        elif ty == LOFT: keep = d_loft(S, T, I[i, 3], I[i, 4], I[i, 5], I[i, 6], x, y, z, p[0], p[1])+p[19] < R*1.5+K[i]+band+.03
        elif ty == STROKE: keep = d_poly(S, I[i, 3], I[i, 4], x, y, z) < R*1.15+.02
        elif ty == DISP: u, v, w = m_ell(p, x, y, z); keep = (np.sqrt(u*u+v*v+w*w)-1)*min(p[12], min(p[13], p[14])) < R*1.05
        if keep: ids[m] = i; m += 1
    return m
@njit(parallel=True, **J)
def fill_blocks(prog, o, h, BL, pad):
    I, F, K, S, T, BB, W = prog; n = BL.shape[0]; D = np.empty((n, BS, BS, BS), np.float32); st = 4; Bst = B//st
    for b in prange(n):
        L = np.empty(NLAY); dt = np.empty(0); ids = np.empty(I.shape[0], np.int64); lo = np.full(3, 1e9); hi = np.full(3, -1e9); X = np.empty((BS, BS, BS, 3)); X[:, :, :, 0] = np.nan; G = D[b]; ox, oy, oz = o[0]+BL[b, 0]*B*h, o[1]+BL[b, 1]*B*h, o[2]+BL[b, 2]*B*h
        for i in range(0, BS, st):
            for j in range(0, BS, st):
                for k in range(0, BS, st):
                    x, y, z = inv(W, ox+i*h, oy+j*h, oz+k*h); X[i, j, k, 0] = x; X[i, j, k, 1] = y; X[i, j, k, 2] = z
                    lo[0] = min(lo[0], x); lo[1] = min(lo[1], y); lo[2] = min(lo[2], z); hi[0] = max(hi[0], x); hi[1] = max(hi[1], y); hi[2] = max(hi[2], z)
        m = cull(BB, lo-pad, hi+pad, ids); c = (lo+hi)*.5; R = .5*np.sqrt(((hi-lo)**2).sum()); m = cull2(prog, ids, m, c[0], c[1], c[2], R, pad); sc = 2*R/(B*h*1.7321)
        for i in range(0, BS, st):
            for j in range(0, BS, st):
                for k in range(0, BS, st): G[i, j, k] = ev(ids, m, I, F, K, S, T, X[i, j, k, 0], X[i, j, k, 1], X[i, j, k, 2], L, dt)
        thr = st*h*1.7321*sc*1.25
        done = np.zeros((BS, BS, BS), np.uint8)
        for ci in range(Bst):
            for cj in range(Bst):
                for ck in range(Bst):
                    i0, j0, k0 = ci*st, cj*st, ck*st; mn = 1e9; pos = neg = False
                    for q in range(8):
                        v = G[i0+st*(q & 1), j0+st*((q >> 1) & 1), k0+st*((q >> 2) & 1)]; mn = min(mn, abs(v)); pos = pos or v > 0; neg = neg or v <= 0
                    full = mn < thr or (pos and neg)
                    for i in range(i0, i0+st+1):
                        for j in range(j0, j0+st+1):
                            for k in range(k0, k0+st+1):
                                if i % st == 0 and j % st == 0 and k % st == 0: continue
                                if full:
                                    if done[i, j, k] == 1: continue
                                    x, y, z = inv(W, ox+i*h, oy+j*h, oz+k*h); G[i, j, k] = ev(ids, m, I, F, K, S, T, x, y, z, L, dt); done[i, j, k] = 1
                                elif done[i, j, k] == 0:
                                    u, v, w = (i-i0)/st, (j-j0)/st, (k-k0)/st
                                    G[i, j, k] = ((G[i0, j0, k0]*(1-w)+G[i0, j0, k0+st]*w)*(1-v)+(G[i0, j0+st, k0]*(1-w)+G[i0, j0+st, k0+st]*w)*v)*(1-u)+((G[i0+st, j0, k0]*(1-w)+G[i0+st, j0, k0+st]*w)*(1-v)+(G[i0+st, j0+st, k0]*(1-w)+G[i0+st, j0+st, k0+st]*w)*v)*u; done[i, j, k] = 2
    return D

# ------------------------------------------------------------------ sampling
@njit(**J)
def tri(G, x, y, z):
    nx, ny, nz = G.shape; x = min(max(x, 0.), nx-1.001); y = min(max(y, 0.), ny-1.001); z = min(max(z, 0.), nz-1.001); i, j, k = int(x), int(y), int(z); u, v, w = x-i, y-j, z-k
    return ((G[i, j, k]*(1-w)+G[i, j, k+1]*w)*(1-v)+(G[i, j+1, k]*(1-w)+G[i, j+1, k+1]*w)*v)*(1-u)+((G[i+1, j, k]*(1-w)+G[i+1, j, k+1]*w)*(1-v)+(G[i+1, j+1, k]*(1-w)+G[i+1, j+1, k+1]*w)*v)*u
@njit(**J)
def sd(g, x, y, z):
    """signed distance in metres at world point: fine grid near the surface, coarse grid elsewhere"""
    o, h, IX, D, W, co, ch, C = g
    qx, qy, qz = fwd(W, x, y, z); a, b, c = (qx-o[0])/h, (qy-o[1])/h, (qz-o[2])/h; i, j, k = int(np.floor(a/B)), int(np.floor(b/B)), int(np.floor(c/B))
    if i >= 0 and j >= 0 and k >= 0 and i < IX.shape[0] and j < IX.shape[1] and k < IX.shape[2]:
        n = IX[i, j, k]
        if n >= 0: return tri(D[n], a-i*B, b-j*B, c-k*B)
    return tri(C, (x-co[0])/ch, (y-co[1])/ch, (z-co[2])/ch)
@njit(**J)
def grad(g, x, y, z, e):
    a = sd(g, x+e, y-e, z-e); b = sd(g, x-e, y-e, z+e); c = sd(g, x-e, y+e, z-e); d = sd(g, x+e, y+e, z+e)
    nx, ny, nz = a-b-c+d, -a-b+c+d, -a+b-c+d; l = np.sqrt(nx*nx+ny*ny+nz*nz)+1e-12; return nx/l, ny/l, nz/l
@njit(parallel=True, **J)
def sample_sd(g, P):
    D = np.empty(P.shape[0], np.float32)
    for i in prange(P.shape[0]): D[i] = sd(g, P[i, 0], P[i, 1], P[i, 2])
    return D
@njit(parallel=True, **J)
def normals_at(g, P, e):
    N = np.empty(P.shape, np.float32)
    for i in prange(P.shape[0]): N[i, 0], N[i, 1], N[i, 2] = grad(g, P[i, 0], P[i, 1], P[i, 2], e)
    return N
@njit(parallel=True, **J)
def project(g, P, N, maxd, it):
    """slide points along N (or the gradient when N is zero) on to the surface"""
    Q = np.empty(P.shape, P.dtype)
    for i in prange(P.shape[0]):
        x, y, z = P[i, 0], P[i, 1], P[i, 2]; nx, ny, nz = N[i, 0], N[i, 1], N[i, 2]; tt = 0.; free = nx*nx+ny*ny+nz*nz < .25
        for _ in range(it):
            d = sd(g, x, y, z)
            if free: nx, ny, nz = grad(g, x, y, z, .004); c = 1.
            else:
                gx, gy, gz = grad(g, x, y, z, .004); c = max(gx*nx+gy*ny+gz*nz, .35)
            s = -d/c*.9; s = max(-maxd-tt, min(maxd-tt, s)); tt += s; x += nx*s; y += ny*s; z += nz*s
        Q[i, 0] = x; Q[i, 1] = y; Q[i, 2] = z
    return Q

# ------------------------------------------------------------------ surface nets on the sparse grid
@njit(**J)
def surface_nets(o, h, IX, BL, D):
    nb = BL.shape[0]; V = np.full((nb, B, B, B), -1, np.int32); cap = nb*900+1000; P = np.empty((cap, 3)); nv = 0
    for b in range(nb):
        G = D[b]
        for i in range(B):
            for j in range(B):
                for k in range(B):
                    c = 0; sx = sy = sz = 0.; s0 = G[i, j, k] < 0; mixed = False
                    for q in range(1, 8):
                        if (G[i+(q & 1), j+((q >> 1) & 1), k+((q >> 2) & 1)] < 0) != s0: mixed = True; break
                    if not mixed: continue
                    for a in range(3):
                        for u in range(2):
                            for v in range(2):
                                if a == 0: i0, j0, k0, i1, j1, k1 = 0, u, v, 1, u, v
                                elif a == 1: i0, j0, k0, i1, j1, k1 = u, 0, v, u, 1, v
                                else: i0, j0, k0, i1, j1, k1 = u, v, 0, u, v, 1
                                f0 = G[i+i0, j+j0, k+k0]; f1 = G[i+i1, j+j1, k+k1]
                                if (f0 < 0) != (f1 < 0): t = f0/(f0-f1); sx += i0+(i1-i0)*t; sy += j0+(j1-j0)*t; sz += k0+(k1-k0)*t; c += 1
                    if nv < cap:
                        V[b, i, j, k] = nv; P[nv, 0] = o[0]+(BL[b, 0]*B+i+sx/c)*h; P[nv, 1] = o[1]+(BL[b, 1]*B+j+sy/c)*h; P[nv, 2] = o[2]+(BL[b, 2]*B+k+sz/c)*h; nv += 1
    Q = np.empty((nv*2+1000, 4), np.int32); nq = 0; lost = 0; ids = np.empty(4, np.int64)
    for b in range(nb):
        G = D[b]
        for i in range(B):
            for j in range(B):
                for k in range(B):
                    f0 = G[i, j, k] < 0
                    for a in range(3):
                        f1 = G[i+(a == 0), j+(a == 1), k+(a == 2)] < 0
                        if f0 == f1: continue
                        ok = True
                        for q in range(4):
                            du, dv = ((0, 0), (1, 0), (1, 1), (0, 1))[q]
                            ci, cj, ck = (i, j-du, k-dv) if a == 0 else (i-dv, j, k-du) if a == 1 else (i-du, j-dv, k); bi, bj, bk = BL[b, 0], BL[b, 1], BL[b, 2]
                            if ci < 0: ci += B; bi -= 1
                            if cj < 0: cj += B; bj -= 1
                            if ck < 0: ck += B; bk -= 1
                            n = IX[bi, bj, bk] if bi >= 0 and bj >= 0 and bk >= 0 else -1; v = V[n, ci, cj, ck] if n >= 0 else -1
                            if v < 0: ok = False; break
                            ids[q] = v
                        if not ok: lost += 1; continue
                        if nq < Q.shape[0]:
                            for q in range(4): Q[nq, q] = ids[q] if f0 else ids[3-q]
                            nq += 1
    return P[:nv].copy(), Q[:nq].copy(), lost

# ------------------------------------------------------------------ clay preview (sphere traced)
@njit(parallel=True, **J)
def render(g, cam, R, fov, w, h, lo, hi, sun, ortho, eyes):
    img = np.zeros((h, w, 4), np.float32); tf = np.tan(fov*.5)
    for py in prange(h):
        for px in range(w):
            u = (px+.5-w*.5)/(h*.5); v = -(py+.5-h*.5)/(h*.5); ox, oy, oz = cam[0], cam[1], cam[2]
            if ortho > 0: ox += (R[0, 0]*u+R[1, 0]*v)*ortho; oy += (R[0, 1]*u+R[1, 1]*v)*ortho; oz += (R[0, 2]*u+R[1, 2]*v)*ortho; dx, dy, dz = R[2, 0], R[2, 1], R[2, 2]
            else:
                u *= tf; v *= tf; dx, dy, dz = R[0, 0]*u+R[1, 0]*v+R[2, 0], R[0, 1]*u+R[1, 1]*v+R[2, 1], R[0, 2]*u+R[1, 2]*v+R[2, 2]; l = np.sqrt(dx*dx+dy*dy+dz*dz); dx /= l; dy /= l; dz /= l
            t0 = 0.; t1 = 1e4
            for a in range(3):
                q = (ox, oy, oz)[a]; e = (dx, dy, dz)[a]; e = e if abs(e) > 1e-9 else 1e-9; a0 = (lo[a]-q)/e; a1 = (hi[a]-q)/e; t0 = max(t0, min(a0, a1)); t1 = min(t1, max(a0, a1))
            t = t0; hit = False; px_ = (2*ortho/h if ortho > 0 else 0.); mat = 0
            if t0 < t1:
                for _ in range(160):
                    x, y, z = ox+dx*t, oy+dy*t, oz+dz*t; d = sd(g, x, y, z); mat = 0
                    for e in range(eyes.shape[0]):
                        de = np.sqrt((x-eyes[e, 0])**2+(y-eyes[e, 1])**2+(z-eyes[e, 2])**2)-eyes[e, 3]
                        if de < d: d = de; mat = 1+e
                    if d < .0012: hit = True; break
                    t += max(d*.75, .0008)
                    if t > t1: break
            if not hit: 
                img[py, px, 0] = img[py, px, 1] = img[py, px, 2] = .16+.10*(1-py/h); continue
            if mat: nx, ny, nz = (x-eyes[mat-1, 0])/eyes[mat-1, 3], (y-eyes[mat-1, 1])/eyes[mat-1, 3], (z-eyes[mat-1, 2])/eyes[mat-1, 3]
            else: nx, ny, nz = grad(g, x, y, z, .0035)
            ao = 0.; sc = 1.
            for s in range(1, 6): r = .02*s*s; ao += sc*max(0., r-sd(g, x+nx*r, y+ny*r, z+nz*r)); sc *= .55
            ao = max(0., 1-1.6*ao/.3)*max(0., 1-1.2*max(0., .03-sd(g, x+nx*.03, y+ny*.03, z+nz*.03))/.03)
            sh = 1.; q = .03; nl = nx*sun[0]+ny*sun[1]+nz*sun[2]
            if nl > 0:
                for _ in range(48):
                    d = sd(g, x+nx*.01+sun[0]*q, y+ny*.01+sun[1]*q, z+nz*.01+sun[2]*q); sh = min(sh, max(0., 14*d/q))
                    if d < .001 or q > 4: break
                    q += max(d*.9, .01)
            hx, hy, hz = sun[0]-dx, sun[1]-dy, sun[2]-dz; hl = np.sqrt(hx*hx+hy*hy+hz*hz); nh = max(0., (nx*hx+ny*hy+nz*hz)/hl); al = .02 if mat else .17; sp = nh**(400 if mat else 18)*(1.6 if mat else .10)
            dif = max(nl, 0.)*sh*2.6; am = (.22+.16*ny)*ao; rim = .10*(1+dx*nx+dy*ny+dz*nz)**3*ao
            img[py, px, 0] = al*(dif*1.05+am*.95)+sp*dif*.4+rim*.5; img[py, px, 1] = al*(dif*.98+am)+sp*dif*.4+rim*.55; img[py, px, 2] = al*(dif*.88+am*1.12)+sp*dif*.4+rim*.65; img[py, px, 3] = t
    return img
