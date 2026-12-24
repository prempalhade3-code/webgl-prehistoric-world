"""Toroidal orthographic rasteriser for ground materials: thousands of modelled leaves, twigs, stones, blades and shoots are z-buffered into a
height / albedo / roughness tile that wraps on both axes. Everything is metres and LINEAR albedo. Used by tools/ground_bake.py."""
import numpy as np, os
os.environ.setdefault('NUMBA_NUM_THREADS', '4')
from numba import njit, prange
from scipy import ndimage as ndi
R = 2048
# ---------------------------------------------------------------- periodic noise
@njit(cache=True, parallel=True, fastmath=True)
def _perlin(n, fx, fy, ang, out, amp):
    for i in prange(n):
        y = (i+.5)/n*fy; yi = int(y); yf = y-yi; v = yf*yf*yf*(yf*(yf*6-15)+10)
        for j in range(n):
            x = (j+.5)/n*fx; xi = int(x); xf = x-xi; u = xf*xf*xf*(xf*(xf*6-15)+10)
            x1 = (xi+1) % fx; y1 = (yi+1) % fy; x0 = xi % fx; y0 = yi % fy
            a = ang[y0, x0]; b = ang[y0, x1]; c = ang[y1, x0]; d = ang[y1, x1]
            n00 = np.cos(a)*xf+np.sin(a)*yf; n10 = np.cos(b)*(xf-1)+np.sin(b)*yf; n01 = np.cos(c)*xf+np.sin(c)*(yf-1); n11 = np.cos(d)*(xf-1)+np.sin(d)*(yf-1)
            out[i, j] += amp*1.5*((n00*(1-u)+n10*u)*(1-v)+(n01*(1-u)+n11*u)*v)
def noise(f, seed, octv=1, gain=.5, fy=None, n=R, ridged=False):
    """periodic fbm, roughly -1..1. f = lattice cells per tile (x), fy (y)"""
    o = np.zeros((n, n), np.float32); a = 1.; t = 0.; fy = f if fy is None else fy
    for k in range(octv):
        ang = (np.random.default_rng(seed*131+k).random((max(1, fy), max(1, f)))*2*np.pi).astype(np.float32); q = np.zeros((n, n), np.float32) if ridged else o
        if f > n or fy > n: break
        _perlin(n, max(1, f), max(1, fy), ang, q, 1. if ridged else a)
        if ridged: o += a*(1-2*np.minimum(np.abs(q)*1.7, 1))
        t += a; a *= gain; f *= 2; fy *= 2
    return o/t
@njit(cache=True, parallel=True, fastmath=True)
def tsample(a, x, y):
    n = a.shape[0]; o = np.empty(x.shape, np.float32)
    for i in prange(x.shape[0]):
        for j in range(x.shape[1]):
            u = x[i, j]; v = y[i, j]; ui = int(np.floor(u)); vi = int(np.floor(v)); fu = u-ui; fv = v-vi; u0 = ui % n; u1 = (ui+1) % n; v0 = vi % n; v1 = (vi+1) % n
            o[i, j] = (a[v0, u0]*(1-fu)+a[v0, u1]*fu)*(1-fv)+(a[v1, u0]*(1-fu)+a[v1, u1]*fu)*fv
    return o
_J, _I = np.meshgrid(np.arange(R, dtype=np.float32), np.arange(R, dtype=np.float32))
def warp(a, dx, dy): return tsample(a, _J+dx, _I+dy)
@njit(cache=True, parallel=True, fastmath=True)
def _worley(n, nx, ny, P, sx, sy, F1, F2, ID, X, Y):
    for i in prange(n):
        for j in range(n):
            x = X[i, j]/n*nx; y = Y[i, j]/n*ny; cx = int(np.floor(x)); cy = int(np.floor(y)); a = 1e9; b = 1e9; q = 0
            for dy in range(-2, 3):
                for dx in range(-2, 3):
                    kx = (cx+dx) % nx; ky = (cy+dy) % ny; px = cx+dx+P[ky, kx, 0]; py = cy+dy+P[ky, kx, 1]; d = ((px-x)*sx)**2+((py-y)*sy)**2
                    if d < a: b = a; a = d; q = ky*nx+kx
                    elif d < b: b = d
            F1[i, j] = np.sqrt(a); F2[i, j] = np.sqrt(b); ID[i, j] = q
def worley(nx, ny, seed, dx=0, dy=0, sx=1., sy=1., jit=.95):
    """returns F1, F2, id and the random per-cell table helper"""
    P = (np.random.default_rng(seed).random((ny, nx, 2))*jit+(1-jit)/2).astype(np.float32); F1 = np.empty((R, R), np.float32); F2 = np.empty((R, R), np.float32); ID = np.empty((R, R), np.int32)
    _worley(R, nx, ny, P, sx, sy, F1, F2, ID, (_J+dx).astype(np.float32), (_I+dy).astype(np.float32)); return F1, F2, ID, P
@njit(cache=True, parallel=True, fastmath=True)
def cellplane(nx, ny, P, ID, T, X, Y, o):
    """value of the owning cell's tilted plane"""
    n = o.shape[0]
    for i in prange(n):
        for j in range(n):
            q = ID[i, j]; ky = q//nx; kx = q % nx; dx = X[i, j]/n*nx-(kx+P[ky, kx, 0]); dy = Y[i, j]/n*ny-(ky+P[ky, kx, 1]); dx -= nx*np.round(dx/nx); dy -= ny*np.round(dy/ny)
            o[i, j] = T[q, 0]+T[q, 1]*dx+T[q, 2]*dy
def facets(nx, ny, seed, dx=0, dy=0, tilt=.5, off=.5, sx=1., sy=1.):
    F1, F2, ID, P = worley(nx, ny, seed, dx, dy, sx, sy); r = np.random.default_rng(seed+5); T = np.stack([(r.random(nx*ny)-.5)*2*off, r.normal(0, tilt, nx*ny), r.normal(0, tilt, nx*ny)], 1).astype(np.float32); o = np.empty((R, R), np.float32)
    cellplane(nx, ny, P, ID, T, (_J+dx).astype(np.float32), (_I+dy).astype(np.float32), o); return o, F2-F1, ID
@njit(cache=True, parallel=True, fastmath=True)
def _env(n, nx, ny, P, T, k, sgn, X, Y, o, ID, ED):
    for i in prange(n):
        for j in range(n):
            x = X[i, j]/n*nx; y = Y[i, j]/n*ny; cx = int(np.floor(x)); cy = int(np.floor(y)); b = -1e9; b2 = -1e9; q = 0
            for dy in range(-2, 3):
                for dx in range(-2, 3):
                    kx = (cx+dx) % nx; ky = (cy+dy) % ny; c = ky*nx+kx; ex = x-(cx+dx+P[ky, kx, 0]); ey = y-(cy+dy+P[ky, kx, 1]); v = T[c, 0]+T[c, 1]*ex+T[c, 2]*ey-k*(ex*ex+ey*ey)
                    if v > b: b2 = b; b = v; q = c
                    elif v > b2: b2 = v
            o[i, j] = b*sgn; ID[i, j] = q; ED[i, j] = b-b2
def env(nx, ny, seed, dx=0, dy=0, tilt=.6, off=.35, k=.55, sgn=1.):
    """continuous chiselled surface: upper (sgn 1) or lower (sgn -1) envelope of random tilted caps. returns height, cell id, distance-to-crease"""
    r = np.random.default_rng(seed); P = (r.random((ny, nx, 2))*.95+.025).astype(np.float32); m = nx*ny; T = np.stack([(r.random(m)-.5)*2*off, r.normal(0, tilt, m), r.normal(0, tilt, m)], 1).astype(np.float32); o = np.empty((R, R), np.float32); ID = np.empty((R, R), np.int32); ED = np.empty((R, R), np.float32)
    _env(R, nx, ny, P, T, k, sgn, (_J+dx).astype(np.float32), (_I+dy).astype(np.float32), o, ID, ED); return o, ID, ED
def sm(a, b, x): t = np.clip((x-a)/(b-a), 0, 1); return t*t*(3-2*t)
def mix(a, b, t): return a+(b-a)*t
def col(*c): return np.array(c, np.float32)

# ---------------------------------------------------------------- tile state
class Tile:
    def __init__(s, size): s.S = size; s.px = R/size; s.Z = np.zeros((R, R), np.float32); s.C = np.zeros((R, R, 3), np.float32); s.G = np.full((R, R), .9, np.float32)
@njit(cache=True, fastmath=True)
def _q(buf, n, q): a = np.sort(buf[:n]); return a[min(n-1, int(n*q))]
# L: per leaf params  cx cy ang len halfwidth shapeA shapeB bend curlV curlU tiltX tiltY twist nveins lift quant c0(3) c1(3) cv(3) rough edgeDark holes seed serr crease
@njit(cache=True, fastmath=True)
def leaves(Z, C, G, N, S, L):
    R_ = Z.shape[0]; px = R_/S; buf = np.empty(400000, np.float32); nN = N.shape[0]
    for k in range(L.shape[0]):
        p = L[k]; cx, cy, ang, ln, hw, sa, sb, bend, cuv, cuu, tx, ty, tw, nv, lift, qt = p[:16]; ca = np.cos(ang); si = np.sin(ang); rad = ln*.75+hw*.3
        i0 = int((cy-rad)*px); i1 = int((cy+rad)*px)+1; j0 = int((cx-rad)*px); j1 = int((cx+rad)*px)+1; pk = (sa/(sa+sb))**sa*(sb/(sa+sb))**sb; so = int(p[28]*7919) % nN; so2 = int(p[28]*104729) % nN
        base = 0.0
        for ps in range(2):
            cnt = 0; st = 2 if ps == 0 else 1
            for i in range(i0, i1, st):
                y = (i+.5)/px-cy
                for j in range(j0, j1, st):
                    x = (j+.5)/px-cx; lx = x*ca+y*si; ly = -x*si+y*ca; u = lx/ln+.5; ly -= bend*ln*((u-.5)**2*4-.5)
                    if u < -.22 or u > 1: continue
                    if u < .004:
                        if abs(ly) > .0011: continue
                        v = 0.0; w = .0011; stem = True
                    else:
                        w = hw*(u**sa*(1-u)**sb)/pk*(1+p[29]*abs(((u*34) % 1)*2-1)); stem = False
                        v = ly/max(w, 1e-5)
                        if abs(v) > 1: continue
                    nn = N[(i*3+so) % nN, (j*3+so2) % nN]; nl = N[(i//2+so2) % nN, (j//2+so) % nN]
                    if p[27] > 0 and not stem and nl+.35*nn > 1.0-p[27]: continue
                    h = tx*lx+ty*ly+cuv*v*v*hw+cuu*((u-.45)**2*4)*ln+tw*lx*ly/max(hw, 1e-4)+nl*.035*hw+p[30]*abs(v)*hw
                    if ps == 0: buf[cnt] = Z[i % R_, j % R_]-h; cnt += 1; continue
                    h += base; mid = np.exp(-(ly/.0011)**2) if not stem else 1.0; s2 = ((u-abs(v)*.20)*nv) % 1.0; s2 = abs(s2-.5)*2; ve = max(0.0, 1-(1-s2)*7) * (1-abs(v)*.4) if not stem else 0.0
                    h += mid*.0009+ve*.00035
                    a = i % R_; b = j % R_
                    if h <= Z[a, b]: continue
                    Z[a, b] = h; t = min(1.0, max(0.0, .5+1.1*nl)); e = max(0.0, abs(v)-.72)/.28; e = e*e*p[26]; m = min(1.0, mid*.75+ve*.33); br = 1+.28*nn
                    for c in range(3): q = p[16+c]*(1-t)+p[19+c]*t; q = q*(1-e*.6); q = q*(1-m)+p[22+c]*m; C[a, b, c] = q*br
                    G[a, b] = p[25]+.12*nn
            if ps == 0:
                if cnt < 3: break
                base = _q(buf, cnt, qt)+lift
# stones: cx cy a b c ang sq bump quant sink col(3) col2(3) mode rough seed facet
@njit(cache=True, fastmath=True)
def stones(Z, C, G, N, S, L, F):
    R_ = Z.shape[0]; px = R_/S; buf = np.empty(2000000, np.float32); nN = N.shape[0]
    for k in range(L.shape[0]):
        p = L[k]; cx, cy, a_, b_, c_, ang, sq, bump, qt, sink = p[:10]; ca = np.cos(ang); si = np.sin(ang); rad = max(a_, b_)*1.25; sd = p[18]; so = int(sd*7919) % nN; so2 = int(sd*104729) % nN; sc = 1.0/max(1.0, a_*px/90)
        i0 = int((cy-rad)*px); i1 = int((cy+rad)*px)+1; j0 = int((cx-rad)*px); j1 = int((cx+rad)*px)+1; st0 = max(1, int(rad*px/24)); base = 0.0; nf = int(p[19]); f0 = k*12 % F.shape[0]
        for ps in range(2):
            cnt = 0; st = st0 if ps == 0 else 1
            for i in range(i0, i1, st):
                y = (i+.5)/px-cy
                for j in range(j0, j1, st):
                    x = (j+.5)/px-cx; lx = (x*ca+y*si)/a_; ly = (-x*si+y*ca)/b_; fi = (y+cy)*px*sc*1.0; n1 = N[(int((i-i0)*sc*1.6)+so) % nN, (int((j-j0)*sc*1.6)+so2) % nN]; n2 = N[(i*2+so) % nN, (j*2+so2) % nN]
                    if nf == 0:
                        r = (abs(lx)**sq+abs(ly)**sq)**(1/sq)*(1+bump*n1)
                        if r >= 1: continue
                        h = c_*(1-r**(sq*1.05))**(1/2.1)*(1+bump*.5*n1)
                    else:                                    # convex polyhedron: lower envelope of random planes
                        h = 1.0+.10*(F[f0, 0]*lx+F[f0, 1]*ly)
                        for f in range(nf): q = F[(f0+f) % F.shape[0]]; aa = 6.2831853*(f+.8*q[2])/nf; g = q[3]*(.80+.32*q[4]-(np.cos(aa)*lx+np.sin(aa)*ly)); h = min(h, g)
                        h2 = .82+.25*q[5]-.5*(q[0]*lx+q[1]*ly); h = min(h, h2); h += bump*.35*n1
                        if h <= 0: continue
                        h *= c_
                    if ps == 0: buf[cnt] = Z[i % R_, j % R_]; cnt += 1; continue
                    h = base+h-sink*c_+.0004*n2; a = i % R_; b = j % R_
                    if h <= Z[a, b]: continue
                    Z[a, b] = h; m = p[16]; t = 0.0
                    if m == 1: t = max(0.0, min(1.0, .5+2.4*n2))*.8                                 # speckle
                    elif m == 2: v_ = np.sin((lx*np.cos(sd*9)+ly*np.sin(sd*9))*7*(1+.3*np.sin(sd*31))+n1*3); t = max(0.0, min(1.0, v_*3-1.6))   # veins
                    elif m == 3: t = max(0.0, min(1.0, .5+1.5*n1))
                    for c in range(3): C[a, b, c] = (p[10+c]*(1-t)+p[13+c]*t)*(1+.16*n2+.12*n1)
                    G[a, b] = p[17]+.08*n2
            if ps == 0:
                if cnt < 1: break
                base = _q(buf, cnt, qt)
# strokes: x y ang len r curve z0mode(quantile) arch taper c0(3) c1(3) rough bark seed wobble flat
@njit(cache=True, fastmath=True)
def strokes(Z, C, G, N, S, L):
    R_ = Z.shape[0]; px = R_/S; nN = N.shape[0]; bz = np.empty(20000, np.float32)
    for k in range(L.shape[0]):
        p = L[k]; x, y, ang, ln, r0, curve, qt, arch, taper = p[:9]; so = int(p[17]*7919) % nN; n = max(3, min(19990, int(ln*px*1.4))); ds = ln/n; X = np.empty(n); Y = np.empty(n); A = np.empty(n)
        for q in range(n):
            X[q] = x; Y[q] = y; w = N[(q//3+so) % nN, so]; A[q] = ang; ang += (curve/ln+p[18]*w*28)*ds; x += np.cos(ang)*ds; y += np.sin(ang)*ds; bz[q] = Z[int(y*px) % R_, int(x*px) % R_]
        # rest on the ground at a few support points: running smooth of local surface quantile
        srt = np.sort(bz[:n]); zq = srt[min(n-1, int(n*qt))]
        for q in range(n):
            t = q/n; r = r0*(1-taper*t); rp = r*px+.8; zc = zq+arch*4*t*(1-t) if arch >= 0 else zq-arch*t*t; ca = np.cos(A[q]); si = np.sin(A[q]); bi = int(rp)+1; ci = int(Y[q]*px); cj = int(X[q]*px)
            for i in range(ci-bi, ci+bi+1):
                for j in range(cj-bi, cj+bi+1):
                    dx = (j+.5)/px-X[q]; dy = (i+.5)/px-Y[q]; al = dx*ca+dy*si; d = -dx*si+dy*ca
                    if abs(al) > max(ds*1.2, .8/px): continue
                    e = d/max(r, .45/px)
                    if abs(e) >= 1: continue
                    a = i % R_; b = j % R_; n2 = N[(int(q*.6)+so) % nN, (int(e*9)+so) % nN]; n3 = N[(i*2) % nN, (j*2) % nN]
                    h = zc+(r*np.sqrt(1-e*e)*2*.8 if p[19] == 0 else r*.5*(1-abs(e))*p[19])+p[16]*r*n2
                    if h <= Z[a, b]: continue
                    Z[a, b] = h; m = max(0.0, min(1.0, .5+1.2*n2)); u = t if p[19] != 0 else m
                    for c in range(3): C[a, b, c] = (p[9+c]*(1-u)+p[12+c]*u)*(1+.22*n3)*(1-.25*abs(e))
                    G[a, b] = p[15]
def pal(r, P, n, j=.18):
    P = np.array(P, np.float32); w = P[:, 3]/P[:, 3].sum(); k = r.choice(len(P), n, p=w); c = P[k, :3]*(1+r.normal(0, j, (n, 1)))*(1+r.normal(0, j*.25, (n, 3))); return np.clip(c, .008, .9)

# ---------------------------------------------------------------- finishing
@njit(cache=True, parallel=True, fastmath=True)
def ao_calc(Z, S, maxd, dirs, steps):
    n = Z.shape[0]; o = np.empty_like(Z); px = n/S
    for i in prange(n):
        for j in range(n):
            s = 0.0; z = Z[i, j]
            for d in range(dirs):
                a = (d+.5*((i+j) & 1))/dirs*6.2831853; ca = np.cos(a); sa = np.sin(a); t = 0.0
                for k in range(1, steps+1):
                    r = maxd*(k/steps)**1.8; h = (Z[int(i+sa*r*px+n) % n, int(j+ca*r*px+n) % n]-z)/r
                    if h > t: t = h
                s += 1-t/np.sqrt(1+t*t)
            o[i, j] = s/dirs
    return o
def down(a): return a.reshape(R//2, 2, R//2, 2, *a.shape[2:]).mean((1, 3))
def srgb(x): x = np.clip(x, 0, 1); return np.where(x < .0031308, x*12.92, 1.055*x**(1/2.4)-.055)
def finish(name, t, out, depth=None, ao_r=None, nstr=1., micro=None, prev='shots/terrain'):
    """height -> normal, ao; pack; write webps + preview; returns stats"""
    from PIL import Image
    Z = t.Z; lo, hi = np.percentile(Z, .3), np.percentile(Z, 99.8); gy = (np.roll(Z, -1, 0)-np.roll(Z, 1, 0))*t.px*.5*nstr; gx = (np.roll(Z, -1, 1)-np.roll(Z, 1, 1))*t.px*.5*nstr
    lim = 2.2; m = np.sqrt(gx*gx+gy*gy); k = lim*np.tanh(m/lim)/np.maximum(m, 1e-6); gx *= k; gy *= k
    N = np.stack([-gx, -gy, np.ones_like(gx)], -1); N /= np.linalg.norm(N, axis=-1, keepdims=True); N = down(N); C = np.clip(down(t.C), .004, .95); G = down(t.G); z = down(Z); H = np.clip((z-lo)/(hi-lo), 0, 1)
    ao = np.minimum(ao_calc(z.astype(np.float32), t.S, ao_r or t.S*.03, 10, 7), 1); ln = np.linalg.norm(N, axis=-1, keepdims=True); G = np.clip(np.sqrt(np.clip(G, .03, 1)**2+(1-ln[..., 0])*.6), .04, 1); N = N/ln; ao = np.clip(ao, 0, 1)
    u8 = lambda a: (np.clip(a, 0, 1)*255+.5).astype(np.uint8); A = np.concatenate([u8(srgb(C)), u8(H)[..., None]], -1); B = np.stack([u8(N[..., 0]*.5+.5), u8(N[..., 1]*.5+.5), u8(G), u8(ao)], -1)
    os.makedirs(out, exist_ok=True); Image.fromarray(A, 'RGBA').save(f'{out}/{name}_a.webp', lossless=True, exact=True, quality=40, method=3); Image.fromarray(B, 'RGBA').save(f'{out}/{name}_n.webp', lossless=True, exact=True, quality=40, method=3)
    # preview: 2 m wide look, sun 38 deg
    L = np.array([-.62, -.48, .62]); L /= np.linalg.norm(L); nl = np.clip((N*L).sum(-1), 0, 1); sh = np.ones_like(z); st = 3
    for k in range(1, 40): d = k*st/2; sh = np.minimum(sh, np.clip(1-(np.roll(z, (int(round(.61*d)), int(round(.79*d))), (0, 1))-z-d*t.S/(R//2)*L[2]/.784)*t.px*.5, 0, 1))
    P = C*(nl*sh*5.2/np.pi*1.0+ao*.55)[..., None]*1.35; im = u8(srgb(P/(1+P*.35))); os.makedirs(prev, exist_ok=True); Image.fromarray(im).save(f'{prev}/g_{name}.jpg', quality=92)
    mean = C.mean((0, 1)); print(name, 'albedo', [round(float(v), 4) for v in mean], 'relief %.3f m' % (hi-lo), 'rough %.2f' % G.mean(), 'ao %.2f' % ao.mean(), 'hmean %.2f' % H.mean(), flush=True)
    return dict(albedo=[round(float(v), 4) for v in mean], relief=round(float(hi-lo), 4), rough=round(float(G.mean()), 3), hmean=round(float(H.mean()), 3), size=t.S)
