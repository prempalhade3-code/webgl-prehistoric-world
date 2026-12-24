"""Texture baking straight from the sculpt field: for every texel of the low mesh we find the true sculpted surface point, evaluate millimetre skin detail in object space
(no UV seams), and write normal / AO / roughness / albedo. Nothing here needs Blender."""
import numpy as np
from numba import njit, prange
import core as C
from core import J, vnoise, fbm, sd, grad
# ------------------------------------------------------------------ rasterise
@njit(parallel=True, **J)
def raster(UV, w, h):
    """UV [nt,3,2] in pixels -> triangle id per texel (-1 = empty), slightly conservative"""
    out = np.full((h, w), -1, np.int32); nt = UV.shape[0]; band = 64
    for b in prange((h+band-1)//band):
        for t in range(nt):
            y0 = max(int(np.floor(min(UV[t, 0, 1], UV[t, 1, 1], UV[t, 2, 1])-.8)), b*band); y1 = min(int(np.ceil(max(UV[t, 0, 1], UV[t, 1, 1], UV[t, 2, 1])+.8)), (b+1)*band, h)
            if y0 >= y1: continue
            x0 = max(int(np.floor(min(UV[t, 0, 0], UV[t, 1, 0], UV[t, 2, 0])-.8)), 0); x1 = min(int(np.ceil(max(UV[t, 0, 0], UV[t, 1, 0], UV[t, 2, 0])+.8)), w)
            ax, ay, bx, by, cx, cy = UV[t, 0, 0], UV[t, 0, 1], UV[t, 1, 0], UV[t, 1, 1], UV[t, 2, 0], UV[t, 2, 1]; D = (bx-ax)*(cy-ay)-(cx-ax)*(by-ay)
            if abs(D) < 1e-9: continue
            e = .75*max(abs(bx-ax)+abs(by-ay), abs(cx-ax)+abs(cy-ay), abs(cx-bx)+abs(cy-by))/abs(D)
            for y in range(y0, y1):
                for x in range(x0, x1):
                    u = ((x+.5-ax)*(cy-ay)-(cx-ax)*(y+.5-ay))/D; v = ((bx-ax)*(y+.5-ay)-(x+.5-ax)*(by-ay))/D; m = min(u, v, 1-u-v)
                    if m >= 0 or (m > -e and out[y, x] < 0): out[y, x] = t
    return out
@njit(parallel=True, **J)
def interp(ids, UV, F, AT, w):
    """texel list (flat index, tri) -> attributes [n,k]"""
    n = ids.shape[0]; k = AT.shape[1]; O = np.empty((n, k), np.float32)
    for i in prange(n):
        t = ids[i, 1]; x = ids[i, 0] % w+.5; y = ids[i, 0]//w+.5; ax, ay = UV[t, 0, 0], UV[t, 0, 1]; bx, by, cx, cy = UV[t, 1, 0]-ax, UV[t, 1, 1]-ay, UV[t, 2, 0]-ax, UV[t, 2, 1]-ay; D = bx*cy-cx*by; u = ((x-ax)*cy-cx*(y-ay))/D; v = (bx*(y-ay)-(x-ax)*by)/D; u = min(max(u, 0.), 1.); v = min(max(v, 0.), 1.-u)
        for j in range(k): O[i, j] = AT[F[t, 0], j]*(1-u-v)+AT[F[t, 1], j]*u+AT[F[t, 2], j]*v
    return O
# ------------------------------------------------------------------ blue-noise scale seeds on the surface
@njit(**J)
def dart(P, r, fixed, cell):
    """accept candidates in order when no accepted seed is closer than .86*(ri+rj)... first `fixed` points are feature scales"""
    n = P.shape[0]; lo = np.array([P[:, 0].min(), P[:, 1].min(), P[:, 2].min()])-1e-3; dims = np.array([int((P[:, a].max()-lo[a])/cell)+2 for a in range(3)]); head = {np.int64(-9): np.int64(-1)}
    nxt = np.full(n, -1, np.int64); keep = np.zeros(n, np.uint8); rm = r.max()
    big = np.where(r > cell*.55)[0]; big = big[:0]
    for i in range(n):
        c0, c1, c2 = int((P[i, 0]-lo[0])/cell), int((P[i, 1]-lo[1])/cell), int((P[i, 2]-lo[2])/cell); ok = True
        for a in range(c0-1, c0+2):
            for b in range(c1-1, c1+2):
                for c in range(c2-1, c2+2):
                    ky = np.int64(a*dims[1]*dims[2]+b*dims[2]+c); j = head[ky] if ky in head else np.int64(-1)
                    while j >= 0:
                        d2 = (P[i, 0]-P[j, 0])**2+(P[i, 1]-P[j, 1])**2+(P[i, 2]-P[j, 2])**2; q = .80*(r[i]+r[j])
                        if d2 < q*q: ok = False; break
                        j = np.int64(nxt[j])
                    if not ok: break
                if not ok: break
            if not ok: break
        if ok:
            key = np.int64(c0*dims[1]*dims[2]+c1*dims[2]+c2)
            if key in head: nxt[i] = head[key]
            head[key] = np.int64(i); keep[i] = 1
    return keep
@njit(**J)
def bucket(P, r, lo, dims, cell, reach):
    """cell -> seeds whose influence ball touches it (CSR)"""
    n = P.shape[0]; cnt = np.zeros(dims[0]*dims[1]*dims[2]+1, np.int64)
    for ps in range(2):
        if ps == 1:
            off = np.zeros_like(cnt); s = 0
            for i in range(cnt.shape[0]): off[i] = s; s += cnt[i]
            it = np.empty(s, np.int32); pos = off.copy()
        for i in range(n):
            R = r[i]*reach; a0, a1 = max(int((P[i, 0]-R-lo[0])/cell), 0), min(int((P[i, 0]+R-lo[0])/cell), dims[0]-1); b0, b1 = max(int((P[i, 1]-R-lo[1])/cell), 0), min(int((P[i, 1]+R-lo[1])/cell), dims[1]-1); c0, c1 = max(int((P[i, 2]-R-lo[2])/cell), 0), min(int((P[i, 2]+R-lo[2])/cell), dims[2]-1)
            for a in range(a0, a1+1):
                for b in range(b0, b1+1):
                    for c in range(c0, c1+1):
                        k = (a*dims[1]+b)*dims[2]+c
                        if ps == 0: cnt[k] += 1
                        else: it[pos[k]] = i; pos[k] += 1
    return off, it
@njit(**J)
def detail1(x, y, z, sp, S, off, it, lo, dims, cell, WR):
    """height (m), groove 0..1, scale id at a surface point. sp: relief, wrinkle amp, dome, fine amp, crack amp"""
    w = .0025; qx, qy, qz = x+w*vnoise(x*90, y*90, z*90), y+w*vnoise(y*90+7, z*90, x*90), z+w*vnoise(z*90-5, x*90, y*90)
    a, b, c = int((qx-lo[0])/cell), int((qy-lo[1])/cell), int((qz-lo[2])/cell); d1 = d2 = 9.; b1 = -1
    if 0 <= a < dims[0] and 0 <= b < dims[1] and 0 <= c < dims[2]:
        k = (a*dims[1]+b)*dims[2]+c
        for q in range(off[k], off[k+1]):
            j = it[q]; dx, dy, dz = qx-S[j, 0], qy-S[j, 1], qz-S[j, 2]; t = dx*S[j, 4]+dy*S[j, 5]+dz*S[j, 6]; n_ = dx*S[j, 11]+dy*S[j, 12]+dz*S[j, 13]; as2 = 1/(S[j, 7]*S[j, 7])-1; d = np.sqrt(max(dx*dx+dy*dy+dz*dz-.75*n_*n_+t*t*as2, 0.))/S[j, 3]
            if d < d1: d2 = d1; d1 = d; b1 = j
            elif d < d2: d2 = d
    h = 0.; g = 0.; idh = .5; keel = 0.
    if b1 >= 0:
        e = d2-d1; r = S[b1, 3]; u = min(e/.42, 1.); u = u*u*(3-2*u); idh = S[b1, 10]; dome = max(0., 1-d1*d1*.8); am = S[b1, 8]*sp[0]; g = (1-u)
        dx, dy, dz = x-S[b1, 0], y-S[b1, 1], z-S[b1, 2]; fx, fy, fz = S[b1, 4], S[b1, 5], S[b1, 6]; al = (dx*fx+dy*fy+dz*fz)/r; nn = dx*S[b1, 11]+dy*S[b1, 12]+dz*S[b1, 13]; sx = np.sqrt(max(dx*dx+dy*dy+dz*dz-al*al*r*r-nn*nn, 0.))/r
        keel = S[b1, 9]*max(0., 1-sx*1.5)*max(0., 1-.75*al*al)
        h = r*am*(.20*u+sp[2]*.30*dome*u+keel*.55*u+(idh-.5)*.10*u)
    wr = 0.
    if sp[1] > 0:
        for j in range(WR.shape[0]):
            dx, dy, dz = x-WR[j, 0], y-WR[j, 1], z-WR[j, 2]; t = dx*WR[j, 3]+dy*WR[j, 4]+dz*WR[j, 5]; q2 = dx*dx+dy*dy+dz*dz-t*t; m = 1-(t/WR[j, 6])**2-q2/(WR[j, 7]**2)
            if m <= 0: continue
            m = min(1., m*1.8); f = WR[j, 8]; an = WR[j, 9]; px, py, pz = dx-t*WR[j, 3], dy-t*WR[j, 4], dz-t*WR[j, 5]; s = t*f+.75*vnoise(px*f*.5+j*7.3, py*f*.5, pz*f*.5+t*f*.25)
            n = 1-abs(vnoise(s, (px+py)*f*an+j, (pz-py)*f*an)); n = n**7; n2 = 1-abs(vnoise(s*2.3+9, (px+py)*f*an*2.1, (pz-py)*f*an*2.1)); wr += m*WR[j, 10]*(n+.45*n2**7)
        h -= wr*sp[1]; g = max(g*.8, min(1., wr*sp[1]*220))
    if sp[4] > 0:   # irregular crease net, soft hide between the scales
        n = 1-abs(vnoise(x*16+.6*vnoise(x*7, y*7, z*7), y*16, z*16)); n = n**9; h -= sp[4]*n; g = max(g, n*min(1., sp[4]*400))
    if sp[3] > 0: h += sp[3]*(vnoise(x*330, y*330, z*330)+.6*vnoise(x*150+3, y*150, z*150))
    return h, g, idh, keel
@njit(parallel=True, **J)
def detail(P, N, SP, eps, S, off, it, lo, dims, cell, WR):
    """returns [n,6]: object-space tangential height gradient (3), groove, id, keel"""
    n = P.shape[0]; O = np.empty((n, 7), np.float32)
    for i in prange(n):
        nx, ny, nz = N[i, 0], N[i, 1], N[i, 2]
        if abs(nz) < .9: tx, ty, tz = ny, -nx, 0.
        else: tx, ty, tz = 0., nz, -ny
        l = 1/np.sqrt(tx*tx+ty*ty+tz*tz); tx *= l; ty *= l; tz *= l; bx, by, bz = ny*tz-nz*ty, nz*tx-nx*tz, nx*ty-ny*tx; e = eps*.6; x, y, z = P[i, 0], P[i, 1], P[i, 2]; sp = SP[i]
        h0, g, idh, keel = detail1(x, y, z, sp, S, off, it, lo, dims, cell, WR); a = (detail1(x+tx*e, y+ty*e, z+tz*e, sp, S, off, it, lo, dims, cell, WR)[0]-detail1(x-tx*e, y-ty*e, z-tz*e, sp, S, off, it, lo, dims, cell, WR)[0])/(2*e); b = (detail1(x+bx*e, y+by*e, z+bz*e, sp, S, off, it, lo, dims, cell, WR)[0]-detail1(x-bx*e, y-by*e, z-bz*e, sp, S, off, it, lo, dims, cell, WR)[0])/(2*e)
        q = np.sqrt(a*a+b*b); s = 1/(1+.35*q); a *= s; b *= s
        O[i, 0] = tx*a+bx*b; O[i, 1] = ty*a+by*b; O[i, 2] = tz*a+bz*b; O[i, 3] = g; O[i, 4] = idh; O[i, 5] = keel; O[i, 6] = h0
    return O
@njit(parallel=True, **J)
def ao(g, P, N, scale):
    """cone traced ambient occlusion, 9 cones"""
    n = P.shape[0]; O = np.empty(n, np.float32); D = np.array([[0, 0, 1.], *[[np.sin(.62)*np.cos(a), np.sin(.62)*np.sin(a), np.cos(.62)] for a in (0., 2.094, 4.189)], *[[np.sin(1.15)*np.cos(a), np.sin(1.15)*np.sin(a), np.cos(1.15)] for a in (.6, 1.857, 3.11, 4.37, 5.63)]])
    for i in prange(n):
        nx, ny, nz = N[i, 0], N[i, 1], N[i, 2]
        if abs(nz) < .9: tx, ty, tz = ny, -nx, 0.
        else: tx, ty, tz = 0., nz, -ny
        l = 1/np.sqrt(tx*tx+ty*ty+tz*tz); tx *= l; ty *= l; tz *= l; bx, by, bz = ny*tz-nz*ty, nz*tx-nx*tz, nx*ty-ny*tx; s = 0.; ws = 0.
        for k in range(9):
            u, v, w = D[k, 0], D[k, 1], D[k, 2]; dx, dy, dz = tx*u+bx*v+nx*w, ty*u+by*v+ny*w, tz*u+bz*v+nz*w; t = .012*scale; m = 1.
            for q in range(9):
                d = sd(g, P[i, 0]+nx*.004+dx*t, P[i, 1]+ny*.004+dy*t, P[i, 2]+nz*.004+dz*t); fade = min(1., t/(1.1*scale)); m = min(m, max(0., d/(t*.55))*(1-fade)+fade)
                t *= 1.75
                if m < .02 or t > 1.3*scale: break
            s += m*w; ws += w
        O[i] = s/ws
    return O
@njit(parallel=True, **J)
def noise_v(P, fx, fy, fz, o, off):
    O = np.empty(P.shape[0], np.float32)
    for i in prange(P.shape[0]): O[i] = fbm(P[i, 0]*fx+off, P[i, 1]*fy-off, P[i, 2]*fz+off*.7, o)
    return O
def N3(P, f, o=3, seed=0.): f = (f, f, f) if np.ndim(f) == 0 else f; return noise_v(np.ascontiguousarray(P, np.float64), *map(float, f), o, float(seed))*1.6
@njit(parallel=True, **J)
def curvature(g, P, N, r):
    """signed: + convex, - concave (per metre * r)"""
    O = np.empty(P.shape[0], np.float32)
    for i in prange(P.shape[0]):
        x, y, z = P[i, 0], P[i, 1], P[i, 2]; s = 0.
        s = sd(g, x+r, y, z)+sd(g, x-r, y, z)+sd(g, x, y+r, z)+sd(g, x, y-r, z)+sd(g, x, y, z+r)+sd(g, x, y, z-r); O[i] = s/r
    return O
@njit(parallel=True, **J)
def ts_encode(Np, Nt, P0, P1, P2, UV, tri, out):
    """object normal -> the tangent frame three.js derives from uv derivatives (glTF green up)"""
    for i in prange(Np.shape[0]):
        t = tri[i]; e1 = P1[t]-P0[t]; e2 = P2[t]-P0[t]; u1, v1, u2, v2 = UV[t, 1, 0]-UV[t, 0, 0], UV[t, 1, 1]-UV[t, 0, 1], UV[t, 2, 0]-UV[t, 0, 0], UV[t, 2, 1]-UV[t, 0, 1]; D = u1*v2-u2*v1
        if abs(D) < 1e-12: out[i, 0] = 0; out[i, 1] = 0; out[i, 2] = 1; continue
        N = Nt[i]; Tu = (e1*v2-e2*v1)/D; Tv = (e2*u1-e1*u2)/D; Tu = Tu-N*(Tu*N).sum(); Tv = Tv-N*(Tv*N).sum()   # dP/du, dP/dv
        a, b, c = (Tu*Tu).sum(), (Tu*Tv).sum(), (Tv*Tv).sum(); d = a*c-b*b
        if d < 1e-24: out[i, 0] = 0; out[i, 1] = 0; out[i, 2] = 1; continue
        gu = (c/d); gv = (a/d); k = 1/np.sqrt(max(gu, gv))   # |grad u|^2 = c/d , |grad v|^2 = a/d
        n = Np[i]; z = max((n*N).sum(), .06); x = (n*Tu).sum()/k; y = -(n*Tv).sum()/k; l = 1/np.sqrt(x*x+y*y+z*z); out[i, 0] = x*l; out[i, 1] = y*l; out[i, 2] = z*l
def lin2srgb(x): x = np.clip(x, 0, 1); return np.where(x <= .0031308, x*12.92, 1.055*np.power(x, 1/2.4)-.055)
def dilate(img, mask, px=14):
    from scipy.ndimage import distance_transform_edt
    d, ix = distance_transform_edt(~mask, return_indices=True); m = (~mask) & (d < px); img[m] = img[ix[0][m], ix[1][m]]; mean = img[mask][::97].mean(0); img[(~mask) & ~m] = mean.astype(img.dtype); return img
