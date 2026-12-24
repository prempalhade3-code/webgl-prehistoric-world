"""SDF sculpting kernel for the survivor (numba). A model is a 'tape' of primitives combined with smooth booleans; also gaussian 'sculpt strokes'.
Tape(): add ellipsoids, round cones, tubes, boxes, tori, planes; ops union/sub/inter with blend radius k; registers for grouped parts.
mesh(): lazily evaluated dense grid -> surface nets. project(): Newton projection to the iso surface + gradient, used by the texture baker."""
import numpy as np, math
from numba import njit, prange
W = 32
ELL, CONE, BOX, TOR, PLANE, BUMP, MERGE, RESET, SHELL, OFFSET, CYLX = range(11)
UN, SUB, INT = 0, 1, 2
def rot(rx=0, ry=0, rz=0):
    a, b, c = (math.radians(v) for v in (rx, ry, rz)); X = np.array([[1,0,0],[0,math.cos(a),-math.sin(a)],[0,math.sin(a),math.cos(a)]]); Y = np.array([[math.cos(b),0,math.sin(b)],[0,1,0],[-math.sin(b),0,math.cos(b)]]); Z = np.array([[math.cos(c),-math.sin(c),0],[math.sin(c),math.cos(c),0],[0,0,1]]); return Y @ X @ Z
def frame(axis, hint=(0, 0, 1)):
    """rotation whose Y axis is `axis` and Z axis is close to hint"""
    y = np.array(axis, float); y /= np.linalg.norm(y); z = np.array(hint, float); z -= y * z.dot(y); z /= np.linalg.norm(z); x = np.cross(y, z); return np.stack([x, y, z], 1)
MIR = np.diag([-1., 1, 1])
class Tape:
    def __init__(s): s.rows = []; s.reg = 0; s.op = UN; s.k = .01
    def _row(s, kind, k, op, reg): r = np.zeros(W); r[0] = kind; r[1] = s.op if op is None else op; r[2] = s.k if k is None else k; r[3] = s.reg if reg is None else reg; s.rows.append(r); return r
    def _xf(s, r, c, R, m): # world->local 3x4 at 4..15
        if m: c = MIR @ c; R = MIR @ R @ MIR
        Ri = R.T; r[4:13] = Ri.ravel(); r[13:16] = -Ri @ c; return c
    def _b(s, r, c, rad): r[24:27] = c; r[27] = rad
    def _m(s, f, sym):
        f(False)
        if sym: f(True)
    def ell(s, c, rad, R=None, k=None, op=None, sym=False, reg=None):
        c = np.array(c, float); R = np.eye(3) if R is None else R
        def f(m): r = s._row(ELL, k, op, reg); cc = s._xf(r, c, R, m); r[16:19] = rad; s._b(r, cc, max(rad))
        s._m(f, sym); return s
    def cone(s, a, b, ra, rb, k=None, op=None, sym=False, reg=None, flat=None, hint=(0, 0, 1)):
        """round cone a->b. flat=(sx,sz): squash across the bone in the frame built from hint"""
        a = np.array(a, float); b = np.array(b, float); L = np.linalg.norm(b - a); R = frame(b - a, hint) if L > 1e-7 else np.eye(3); L = max(L, 1e-6)
        def f(m): r = s._row(CONE, k, op, reg); s._xf(r, a, R, m); r[16:19] = ra, rb, L; r[19:21] = flat or (1, 1); c = (a + b) / 2 * ([-1, 1, 1] if m else 1); s._b(r, c, L / 2 + max(ra, rb) * max(1, *(flat or (1, 1))))
        s._m(f, sym); return s
    def tube(s, P, rad, k=None, op=None, sym=False, reg=None, sub=4, flat=None, hint=(0, 0, 1), join=None):
        """smooth tube through points (Catmull-Rom)"""
        P = np.array(P, float); rad = np.broadcast_to(np.array(rad, float), (len(P),)); Q = np.vstack([2*P[0]-P[1], P, 2*P[-1]-P[-2]]); q = []; rr = []
        for i in range(len(P) - 1):
            for t in np.arange(sub) / sub: p0, p1, p2, p3 = Q[i:i+4]; q.append(.5*((2*p1)+(-p0+p2)*t+(2*p0-5*p1+4*p2-p3)*t*t+(-p0+3*p1-3*p2+p3)*t**3)); rr.append(rad[i]*(1-t)+rad[i+1]*t)
        q.append(P[-1]); rr.append(rad[-1])
        kk = s.k if k is None else k
        if s.reg == 0 and kk > .004: # build the tube on its own, then blend it in once (repeated blending would inflate it)
            for m in ((1, -1) if sym else (1,)):
                M = np.array([m, 1, 1.]); s.begin(5)
                for i in range(len(q) - 1): s.cone(q[i]*M, q[i+1]*M, rr[i], rr[i+1], .002, UN, False, 5, flat, np.array(hint, float)*M)
                s.merge(5, 0, UN if op is None else op, kk)
            return s
        for i in range(len(q) - 1): s.cone(q[i], q[i+1], rr[i], rr[i+1], k, op, sym, reg, flat, hint)
        return s
    def box(s, c, h, R=None, r_=.002, k=None, op=None, sym=False, reg=None):
        c = np.array(c, float); R = np.eye(3) if R is None else R
        def f(m): r = s._row(BOX, k, op, reg); cc = s._xf(r, c, R, m); r[16:19] = h; r[19] = r_; s._b(r, cc, float(np.linalg.norm(h)))
        s._m(f, sym); return s
    def tor(s, c, Rr, rr, R=None, k=None, op=None, sym=False, reg=None, sq=(1, 1)):
        """torus around local Y. sq squashes local x,z"""
        c = np.array(c, float); R = np.eye(3) if R is None else R
        def f(m): r = s._row(TOR, k, op, reg); cc = s._xf(r, c, R, m); r[16:18] = Rr, rr; r[18:20] = sq; s._b(r, cc, (Rr + rr) * max(1, *sq))
        s._m(f, sym); return s
    def plane(s, p, n, k=None, op=None, sym=False, reg=None):
        """half space behind n is solid"""
        def f(m): r = s._row(PLANE, k, op, reg); nn = np.array(n, float) / np.linalg.norm(n); pp = np.array(p, float); 
        def g(m):
            r = s._row(PLANE, k, op, reg); nn = np.array(n, float) / np.linalg.norm(n); pp = np.array(p, float)
            if m: nn = MIR @ nn; pp = MIR @ pp
            r[4:7] = nn; r[7] = nn.dot(pp); r[27] = 1e9
        s._m(g, sym); return s
    def bump(s, c, rad, amp, R=None, sym=False, reg=None):
        """gaussian sculpt stroke: +amp raises the surface by amp metres. rad = scalar or 3 (sigma-like radii: falls to 1/e at rad)"""
        c = np.array(c, float); rad = np.broadcast_to(np.array(rad, float), (3,)); R = np.eye(3) if R is None else R
        def f(m): r = s._row(BUMP, 0, 0, reg); cc = s._xf(r, c, R, m); r[16:19] = rad; r[19] = amp; s._b(r, cc, max(rad) * 2.6)
        s._m(f, sym); return s
    def stroke(s, P, rad, amp, sym=False, reg=None, sub=5):
        """gaussian ridge (amp>0) or groove along a polyline"""
        P = np.array(P, float); rad = np.broadcast_to(np.array(rad, float), (len(P),)); amp = np.broadcast_to(np.array(amp, float), (len(P),))
        for m in ((False, True) if sym else (False,)):
          for i in range(len(P) - 1): 
            a, b = P[i], P[i+1]
            def f(m, i=i, a=a, b=b): r = s._row(CYLX, 0, 0, reg); M = np.array([-1, 1, 1]) if m else 1; r[4:7] = a * M; r[7:10] = b * M; r[16] = rad[i]; r[17] = rad[i+1]; r[18] = amp[i]; r[19] = amp[i+1]; r[20] = i == 0; r[21] = i == len(P) - 2; s._b(r, (a + b) / 2 * M, np.linalg.norm(b - a) / 2 + max(rad[i], rad[i+1]) * 2.6)
            f(m)
        return s
    def begin(s, reg): r = s._row(RESET, 0, 0, reg); r[27] = 1e9; s.reg = reg; return s
    def merge(s, src, dst=0, op=UN, k=.004): r = s._row(MERGE, k, op, dst); r[16] = src; r[27] = 1e9; s.reg = dst; return s
    def shell(s, t, reg=None): r = s._row(SHELL, 0, 0, reg); r[16] = t; r[27] = 1e9; return s
    def offset(s, o, reg=None): r = s._row(OFFSET, 0, 0, reg); r[16] = o; r[27] = 1e9; return s
    def arr(s): return np.array(s.rows)
@njit(fastmath=True, inline='always')
def _comb(d, x, op, k):
    if op == 0: a, b = d, x
    elif op == 1: a, b = -d, x
    else: a, b = -d, -x
    if k > 0: h = max(k - abs(a - b), 0.) / k; m = min(a, b) - h * h * k * .25
    else: m = min(a, b)
    return m if op == 0 else -m
@njit(fastmath=True)
def ev(T, x, y, z):
    R = [1e3, 1e3, 1e3, 1e3, 1e3, 1e3]; be = 99.; ba = 0.; far = 0.; px = 0.; py = 0.; pz = 0.; v = 0.
    for i in range(T.shape[0]):
        t = T[i]; kind = int(t[0]); g = int(t[3]); d = R[g]
        if t[27] < 1e8:
            bx = x - t[24]; by = y - t[25]; bz = z - t[26]; far = math.sqrt(bx*bx+by*by+bz*bz) - t[27]
            if kind == CYLX: pass
            elif kind == BUMP:
                if far > 0: continue
            elif t[1] == 0:
                if far > d + t[2]: continue
            elif t[1] == 1:
                if far > -d + t[2]: continue
        if kind <= TOR or kind == BUMP: px = t[4]*x+t[5]*y+t[6]*z+t[13]; py = t[7]*x+t[8]*y+t[9]*z+t[14]; pz = t[10]*x+t[11]*y+t[12]*z+t[15]
        if kind == ELL:
            a = px/t[16]; b = py/t[17]; c = pz/t[18]; k0 = math.sqrt(a*a+b*b+c*c)
            if k0 < 1e-6: v = -min(t[16], t[17], t[18])
            else: a /= t[16]; b /= t[17]; c /= t[18]; v = k0*(k0-1)/math.sqrt(a*a+b*b+c*c)
        elif kind == CONE:
            sx = t[19]; sz = t[20]; qx = px/sx; qz = pz/sz; r1 = t[16]; r2 = t[17]; h = t[18]; q = math.sqrt(qx*qx+qz*qz); b = (r1-r2)/h
            if b >= 1: v = math.sqrt(q*q+py*py)-r1
            elif b <= -1: v = math.sqrt(q*q+(py-h)**2)-r2
            else:
                a = math.sqrt(1-b*b); k = -q*b+py*a
                if k < 0: v = math.sqrt(q*q+py*py)-r1
                elif k > a*h: v = math.sqrt(q*q+(py-h)**2)-r2
                else: v = q*a+py*b-r1
            if sx != 1 or sz != 1:
                if q > 1e-9: v *= math.sqrt((px*px+pz*pz))/q if v > 0 else 1.
                v *= 1. if v > 0 else min(sx, sz, 1.)
        elif kind == BOX:
            r = t[19]; a = abs(px)-t[16]+r; b = abs(py)-t[17]+r; c = abs(pz)-t[18]+r; v = math.sqrt(max(a,0)**2+max(b,0)**2+max(c,0)**2)+min(max(a,b,c),0)-r
        elif kind == TOR:
            qx = px/t[18]; qz = pz/t[19]; q = math.sqrt(qx*qx+qz*qz)-t[16]; v = math.sqrt(q*q+py*py)-t[17]
        elif kind == PLANE: v = t[4]*x+t[5]*y+t[6]*z-t[7]
        elif kind == BUMP:
            a = px/t[16]; b = py/t[17]; c = pz/t[18]; e = a*a+b*b+c*c
            if e < 6.7: R[g] = d - t[19]*(math.exp(-e)-.00123)
            continue
        elif kind == CYLX: # one polyline = consecutive rows; only the nearest segment acts
            if t[20] == 1: be = 99.; ba = 0.
            if far <= 0:
                ax = t[7]-t[4]; ay = t[8]-t[5]; az = t[9]-t[6]; qx = x-t[4]; qy = y-t[5]; qz = z-t[6]; h = (qx*ax+qy*ay+qz*az)/(ax*ax+ay*ay+az*az); h = min(1., max(0., h)); qx -= ax*h; qy -= ay*h; qz -= az*h; r = t[16]+(t[17]-t[16])*h; e = (qx*qx+qy*qy+qz*qz)/(r*r)
                if e < be: be = e; ba = t[18]+(t[19]-t[18])*h
            if t[21] == 1 and be < 6.7: R[g] = d - ba*(math.exp(-be)-.00123)
            continue
        elif kind == MERGE: R[g] = _comb(d, R[int(t[16])], int(t[1]), t[2]); continue
        elif kind == RESET: R[g] = 1e3; continue
        elif kind == SHELL: R[g] = abs(d) - t[16]; continue
        elif kind == OFFSET: R[g] = d - t[16]; continue
        else: continue
        R[g] = _comb(d, v, int(t[1]), t[2])
    return R[0]
@njit(parallel=True, fastmath=True)
def grid(T, lo, h, n, C=4):
    nx, ny, nz = n; mx, my, mz = nx//C+2, ny//C+2, nz//C+2; A = np.empty((mx, my, mz), np.float32); H = h*C
    for i in prange(mx):
        for j in range(my):
            for k in range(mz): A[i, j, k] = ev(T, lo[0]+i*H, lo[1]+j*H, lo[2]+k*H)
    G = np.empty((nx, ny, nz), np.float32); lim = H*2.2
    for i in prange(nx):
        a = i//C; u = (i-a*C)/C
        for j in range(ny):
            b = j//C; v = (j-b*C)/C
            for k in range(nz):
                c = k//C; w = (k-c*C)/C
                d = ((A[a,b,c]*(1-w)+A[a,b,c+1]*w)*(1-v)+(A[a,b+1,c]*(1-w)+A[a,b+1,c+1]*w)*v)*(1-u)+((A[a+1,b,c]*(1-w)+A[a+1,b,c+1]*w)*(1-v)+(A[a+1,b+1,c]*(1-w)+A[a+1,b+1,c+1]*w)*v)*u
                G[i,j,k] = d if abs(d) > lim else ev(T, lo[0]+i*h, lo[1]+j*h, lo[2]+k*h)
    return G
@njit
def nets(G, lo, h):
    nx, ny, nz = G.shape; I = np.full((nx, ny, nz), -1, np.int32); V = []; 
    for i in range(nx-1):
        for j in range(ny-1):
            for k in range(nz-1):
                m = 0; s = 0
                for q in range(8):
                    if G[i+(q&1), j+((q>>1)&1), k+(q>>2)] < 0: s += 1
                if s == 0 or s == 8: continue
                x = 0.; y = 0.; z = 0.
                for a in range(8):
                    for ax in range(3):
                        b = a | (1 << ax)
                        if b == a: continue
                        ga = G[i+(a&1), j+((a>>1)&1), k+(a>>2)]; gb = G[i+(b&1), j+((b>>1)&1), k+(b>>2)]
                        if (ga < 0) == (gb < 0): continue
                        t = ga/(ga-gb); x += (a&1)+(t if ax == 0 else 0); y += ((a>>1)&1)+(t if ax == 1 else 0); z += (a>>2)+(t if ax == 2 else 0); m += 1
                I[i,j,k] = len(V); V.append((lo[0]+(i+x/m)*h, lo[1]+(j+y/m)*h, lo[2]+(k+z/m)*h))
    F = []
    for i in range(1, nx-1):
        for j in range(1, ny-1):
            for k in range(1, nz-1):
                s = G[i,j,k] < 0
                if (G[i+1,j,k] < 0) != s:
                    q = (I[i,j-1,k-1], I[i,j,k-1], I[i,j,k], I[i,j-1,k]); F.append(q if s else (q[3], q[2], q[1], q[0]))
                if (G[i,j+1,k] < 0) != s:
                    q = (I[i-1,j,k-1], I[i-1,j,k], I[i,j,k], I[i,j,k-1]); F.append(q if s else (q[3], q[2], q[1], q[0]))
                if (G[i,j,k+1] < 0) != s:
                    q = (I[i-1,j-1,k], I[i,j-1,k], I[i,j,k], I[i-1,j,k]); F.append(q if s else (q[3], q[2], q[1], q[0]))
    return V, F
def mesh(T, lo, hi, h):
    lo = np.array(lo, float); n = tuple(int(v) for v in np.ceil((np.array(hi) - lo) / h) + 1); G = grid(T, lo, h, n); V, F = nets(G, lo, h); return np.array(V, np.float64).reshape(-1, 3), np.array(F, np.int32).reshape(-1, 4)
@njit(parallel=True, fastmath=True)
def evs(T, P):
    o = np.empty(len(P))
    for i in prange(len(P)): o[i] = ev(T, P[i,0], P[i,1], P[i,2])
    return o
@njit(parallel=True, fastmath=True)
def grads(T, P, e=4e-4):
    o = np.empty((len(P), 3))
    for i in prange(len(P)):
        x, y, z = P[i,0], P[i,1], P[i,2]; a = ev(T,x+e,y-e,z-e); b = ev(T,x-e,y-e,z+e); c = ev(T,x-e,y+e,z-e); d = ev(T,x+e,y+e,z+e); gx = a-b-c+d; gy = -a-b+c+d; gz = -a+b-c+d; l = math.sqrt(gx*gx+gy*gy+gz*gz)+1e-12; o[i,0] = gx/l; o[i,1] = gy/l; o[i,2] = gz/l
    return o
@njit(parallel=True, fastmath=True)
def project(T, P, it=4, mx=.012):
    o = P.copy()
    for i in prange(len(P)):
        x, y, z = P[i,0], P[i,1], P[i,2]; e = 4e-4
        for _ in range(it):
            v = ev(T,x,y,z)
            if abs(v) < 5e-5: break
            a = ev(T,x+e,y-e,z-e); b = ev(T,x-e,y-e,z+e); c = ev(T,x-e,y+e,z-e); d = ev(T,x+e,y+e,z+e); gx = a-b-c+d; gy = -a-b+c+d; gz = -a+b-c+d; l = math.sqrt(gx*gx+gy*gy+gz*gz)+1e-12; v = max(-.004, min(.004, v)); x -= gx/l*v; y -= gy/l*v; z -= gz/l*v
        if abs(x-P[i,0])+abs(y-P[i,1])+abs(z-P[i,2]) < mx: o[i,0] = x; o[i,1] = y; o[i,2] = z
    return o
@njit(parallel=True, fastmath=True)
def ao(T, P, N, R=.05, n=5):
    o = np.empty(len(P)); G = np.array([(0,0,1),(.7,0,.71),(-.35,.61,.71),(-.35,-.61,.71),(0.,.93,.36),(.8,-.46,.36),(-.8,-.46,.36)])
    for i in prange(len(P)):
        nx, ny, nz = N[i,0], N[i,1], N[i,2]
        if abs(ny) < .9: tx, ty, tz = nz, 0., -nx
        else: tx, ty, tz = 0., -nz, ny
        l = math.sqrt(tx*tx+ty*ty+tz*tz); tx /= l; ty /= l; tz /= l; bx = ny*tz-nz*ty; by = nz*tx-nx*tz; bz = nx*ty-ny*tx; s = 0.; w = 0.
        for q in range(7):
            dx = tx*G[q,0]+bx*G[q,1]+nx*G[q,2]; dy = ty*G[q,0]+by*G[q,1]+ny*G[q,2]; dz = tz*G[q,0]+bz*G[q,1]+nz*G[q,2]; m = 1.; r = .003
            for _ in range(n): v = ev(T, P[i,0]+dx*r, P[i,1]+dy*r, P[i,2]+dz*r); m = min(m, max(0., v/r*1.6)); r = r*1.75
            s += m*G[q,2]; w += G[q,2]
        o[i] = s/w
    return o
# ---- noise (3D value/gradient) for textures
@njit(fastmath=True, inline='always')
def _h(i, j, k): 
    n = (i*374761393 + j*668265263 + k*1274126177) & 0xffffffff; n = ((n ^ (n >> 13))*1274126177) & 0xffffffff; n = ((n ^ (n >> 16))*2246822519) & 0xffffffff; return ((n ^ (n >> 15)) & 0xffffff)/16777215.
@njit(fastmath=True)
def _vn(x, y, z):
    i = math.floor(x); j = math.floor(y); k = math.floor(z); u = x-i; v = y-j; w = z-k; u = u*u*u*(u*(u*6-15)+10); v = v*v*v*(v*(v*6-15)+10); w = w*w*w*(w*(w*6-15)+10); i = int(i); j = int(j); k = int(k)
    a = _h(i,j,k)*(1-u)+_h(i+1,j,k)*u; b = _h(i,j+1,k)*(1-u)+_h(i+1,j+1,k)*u; c = _h(i,j,k+1)*(1-u)+_h(i+1,j,k+1)*u; d = _h(i,j+1,k+1)*(1-u)+_h(i+1,j+1,k+1)*u; return (a*(1-v)+b*v)*(1-w)+(c*(1-v)+d*v)*w
@njit(parallel=True, fastmath=True)
def noise(P, f, octv=4, gain=.5, lac=2.07, seed=0, ridged=False):
    o = np.empty(len(P))
    for i in prange(len(P)):
        x = P[i,0]*f+seed*17.3; y = P[i,1]*f+seed*5.1; z = P[i,2]*f-seed*9.7; a = 1.; s = 0.; w = 0.
        for _ in range(octv):
            v = _vn(x, y, z)
            if ridged: v = 1-abs(v*2-1)
            s += v*a; w += a; a *= gain; X = x*lac; x = .8*X-.6*y*lac+3.1; y = .6*X+.8*y*lac-1.7; z = z*lac+5.3
        o[i] = s/w
    return o
@njit(parallel=True, fastmath=True)
def cells(P, f, seed=0):
    """worley: returns F1, F2-F1, id hash"""
    o = np.empty((len(P), 3))
    for q in prange(len(P)):
        x = P[q,0]*f; y = P[q,1]*f; z = P[q,2]*f; i = int(math.floor(x)); j = int(math.floor(y)); k = int(math.floor(z)); a = 9.; b = 9.; id = 0.
        for di in range(-1, 2):
            for dj in range(-1, 2):
                for dk in range(-1, 2):
                    I = i+di; J = j+dj; K = k+dk; dx = I+_h(I+seed,J,K)-x; dy = J+_h(I,J+77,K)-y; dz = K+_h(I,J,K+155)-z; d = dx*dx+dy*dy+dz*dz
                    if d < a: b = a; a = d; id = _h(I,J,K+311)
                    elif d < b: b = d
        o[q,0] = math.sqrt(a); o[q,1] = math.sqrt(b)-math.sqrt(a); o[q,2] = id
    return o
