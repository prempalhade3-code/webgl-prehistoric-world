#!/usr/bin/env python3
"""Bakes the 8.192 km world: uplift + stream-power fluvial erosion -> droplet erosion -> rivers/lakes/falls -> masks.
x = east, z = south, y = up, metres. Pixel (row=z, col=x). Output in assets/world/."""
import numpy as np, json, time, sys, os
from scipy import ndimage as ndi
from numba import njit, prange
import heapq
from PIL import Image
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); OUT = os.path.join(ROOT, 'assets/world')
SIZE = 8192.0; HALF = SIZE / 2; SEED = 7741
T0 = time.time()
def log(*a): print(f'[{time.time()-T0:6.1f}s]', *a, flush=True)

# ---------- noise ----------
def grad_noise(x, y, seed):
    r = np.random.default_rng(seed); P = 512
    ang = r.random((P, P)).astype(np.float32) * 2 * np.pi; gx, gy = np.cos(ang), np.sin(ang)
    xi = np.floor(x).astype(np.int32); yi = np.floor(y).astype(np.int32); xf = (x - xi).astype(np.float32); yf = (y - yi).astype(np.float32)
    u = xf*xf*xf*(xf*(xf*6-15)+10); v = yf*yf*yf*(yf*(yf*6-15)+10)
    def d(ix, iy, fx, fy): a = iy % P; b = ix % P; return gx[a, b]*fx + gy[a, b]*fy
    n00 = d(xi, yi, xf, yf); n10 = d(xi+1, yi, xf-1, yf); n01 = d(xi, yi+1, xf, yf-1); n11 = d(xi+1, yi+1, xf-1, yf-1)
    return ((n00*(1-u)+n10*u)*(1-v) + (n01*(1-u)+n11*u)*v) * 1.5
def fbm(x, y, f, o, seed, gain=0.5, lac=2.03, ridged=False):
    s = np.zeros_like(x, dtype=np.float32); a = 1.0; t = 0.0; w = 1.0
    for i in range(o):
        n = grad_noise(x*f + i*17.3, y*f - i*9.1, seed + i)
        if ridged: n = (1 - np.abs(n)*1.6); n = np.clip(n, 0, 1)**2 * w; w = np.clip(n*1.8, 0, 1)
        s += a*n; t += a; a *= gain; f *= lac
    return s / t
def sm(a, b, x): t = np.clip((x-a)/(b-a), 0, 1); return t*t*(3-2*t)
def grid(n):
    c = (np.arange(n, dtype=np.float32) + 0.5) * (SIZE/n) - HALF; return np.meshgrid(c/1000, c/1000)   # km: X, Z
def seg_dist(X, Z, pts):
    best = np.full(X.shape, 1e9, np.float32); val = np.zeros(X.shape, np.float32)
    for (x0, z0, v0), (x1, z1, v1) in zip(pts[:-1], pts[1:]):
        dx, dz = x1-x0, z1-z0; t = np.clip(((X-x0)*dx + (Z-z0)*dz)/(dx*dx+dz*dz), 0, 1)
        d = np.hypot(X-x0-t*dx, Z-z0-t*dz); m = d < best; best = np.where(m, d, best); val = np.where(m, v0+(v1-v0)*t, val)
    return best, val

VOLC = (2.35, -1.35); LAKE = (-0.15, 0.75)
def macro(n):
    X, Z = grid(n)
    wx = X + 0.42*fbm(X, Z, 0.55, 4, 11) + 0.10*fbm(X, Z, 2.4, 3, 15); wz = Z + 0.42*fbm(X, Z, 0.55, 4, 23) + 0.10*fbm(X, Z, 2.4, 3, 27)
    # northern cordillera, western arm, and a lower southern spur
    d1, a1 = seg_dist(wx, wz, [(-4.3, -3.6, 1500), (-3.0, -4.1, 1650), (-1.7, -3.95, 1850), (-0.6, -4.15, 1600), (0.5, -4.0, 1800), (1.9, -4.15, 1400), (4.3, -4.1, 1250)])
    d2, a2 = seg_dist(wx, wz, [(-4.3, -3.6, 1500), (-4.2, -1.6, 1150), (-4.25, 0.3, 900), (-4.1, 1.9, 420)])
    d3, a3 = seg_dist(wx, wz, [(-0.6, -4.15, 1550), (-0.7, -3.0, 1350), (-0.95, -2.1, 900), (-0.45, -1.25, 430)])
    d4, a4 = seg_dist(wx, wz, [(-3.0, -4.1, 1500), (-2.35, -2.85, 1250), (-2.45, -1.95, 820), (-2.6, -1.15, 430)]); d5, a5 = seg_dist(wx, wz, [(0.5, -4.0, 1600), (0.8, -3.0, 1050), (0.45, -2.1, 520)]); d6, a6 = seg_dist(wx, wz, [(-4.2, -1.6, 1050), (-3.35, -0.75, 720), (-2.6, 0.2, 260)])
    d7, a7 = seg_dist(wx, wz, [(4.3, -4.1, 1150), (4.25, -1.8, 760), (4.3, 0.4, 560), (4.2, 1.7, 300)])
    H = np.maximum.reduce([a7*np.exp(-(d7/0.62)**1.7), a4*np.exp(-(d4/0.42)**1.6), a5*np.exp(-(d5/0.42)**1.6), a6*np.exp(-(d6/0.45)**1.6), a1*np.exp(-(d1/0.95)**1.7), a2*np.exp(-(d2/0.75)**1.7), a3*np.exp(-(d3/0.5)**1.6)])
    foothill = 190*np.exp(-(d1/2.0)**2) + 150*np.exp(-(d2/1.5)**2)
    rolling = 95*(fbm(X, Z, 0.9, 5, 31)+0.35) * (1 - 0.6*sm(0.3, 1.6, X)*sm(0.2, 1.2, Z))
    isl = .55*np.exp(-(np.hypot(X+1.35, Z-3.62)/.27)**2)+.45*np.exp(-(np.hypot(X+.75, Z-3.8)/.16)**2)+.4*np.exp(-(np.hypot(X-1.35, Z-3.7)/.2)**2); coast = Z - 3.05 - isl + 1.15*fbm(X, Z, 0.85, 6, 41, gain=.55) + 0.35*sm(-1.5, -3.6, X) - 0.55*np.exp(-((X-2.6)/0.8)**2)
    land = 95*sm(0.55, -2.0, coast) + 8
    H = H + foothill + rolling + land
    H = np.where(coast > 0, np.minimum(H, H*(1-sm(0, 0.5, coast)) - 70*sm(0.05, 1.0, coast)), H)
    e = 0.10*fbm(X, Z, 1.3, 4, 51); sea_w = sm(3.86, 4.06, np.abs(X)+e) * sm(1.2, 2.6, Z); H = H*(1-sea_w) - 30*sea_w
    rg = fbm(X, Z, 1.15, 5, 57, ridged=True); H = np.where(H > 0, H*(1+0.75*(rg-0.42)*sm(150, 600, H)), H); return X, Z, H.astype(np.float32), coast

# ---------- fluvial ----------
@njit(cache=True)
def flood(h, base):
    n, m = h.shape; N = n*m; f = h.copy().ravel(); hr = h.ravel(); rec = np.full(N, -1, np.int32); order = np.empty(N, np.int32); seen = np.zeros(N, np.uint8)
    hp = [(np.float32(0), np.int32(0))]; hp.pop(); b = base.ravel()
    for i in range(N):
        r, c = i//m, i%m
        if b[i]: hp.append((f[i], np.int32(i))); seen[i] = 1; rec[i] = i
    heapq.heapify(hp); k = 0
    while hp:
        v, i = heapq.heappop(hp); order[k] = i; k += 1; r, c = i//m, i%m
        for dr in range(-1, 2):
            for dc in range(-1, 2):
                if dr == 0 and dc == 0: continue
                rr, cc = r+dr, c+dc
                if rr < 0 or cc < 0 or rr >= n or cc >= m: continue
                j = rr*m+cc
                if seen[j]: continue
                seen[j] = 1; rec[j] = i; f[j] = max(hr[j], v + np.float32(1e-3)); heapq.heappush(hp, (f[j], np.int32(j)))
    return f.reshape(n, m), rec, order
@njit(cache=True)
def steepest(f, rec, jitter):
    n, m = f.shape; fr = f.ravel(); jr = jitter.ravel()
    for r in range(1, n-1):
        for c in range(1, m-1):
            i = r*m+c
            if rec[i] == i: continue
            best = 0.0; bj = rec[i]
            for dr in range(-1, 2):
                for dc in range(-1, 2):
                    if dr == 0 and dc == 0: continue
                    j = (r+dr)*m+c+dc; L = 1.41421 if dr != 0 and dc != 0 else 1.0
                    s = (fr[i]-fr[j])/L*(0.75+0.5*jr[j])
                    if s > best: best = s; bj = j
            rec[i] = bj
@njit(cache=True)
def accum(rec, order, w):
    A = w.copy()
    for k in range(order.size-1, -1, -1):
        i = order[k]; r = rec[i]
        if r != i: A[r] += A[i]
    return A
@njit(cache=True)
def spl(h, rec, order, A, U, K, dt, dx, m_exp):
    hr = h.ravel(); m = h.shape[1]
    for k in range(order.size):
        i = order[k]; r = rec[i]
        if r == i: continue
        diag = abs(i//m - r//m) + abs(i%m - r%m) == 2; L = dx*(1.41421 if diag else 1.0)
        F = K[i]*dt*A[i]**m_exp/L; hr[i] = (hr[i] + dt*U[i] + F*hr[r])/(1+F)
@njit(cache=True, parallel=True)
def thermal(h, tal, it, rate):
    n, m = h.shape
    for _ in range(it):
        d = np.zeros_like(h)
        for r in prange(1, n-1):
            for c in range(1, m-1):
                s = 0.0; t = tal[r, c]
                for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                    q = h[r, c]-h[r+dr, c+dc]
                    if q > t: s -= (q-t)
                    elif q < -t: s += (-q-t)
                d[r, c] = s*rate
        h += d
def up(a, n, order=3): return ndi.zoom(a, n/a.shape[0], order=order, mode='nearest', grid_mode=True).astype(np.float32)

def fluvial():
    n = 512; X, Z, H0, coast = macro(n); h = np.where(H0 > 0, H0*(.25+.35*fbm(X, Z, 2.6, 5, 77, ridged=True))+6*fbm(X, Z, 5, 4, 78), H0).astype(np.float32); dx = SIZE/n; r = np.random.default_rng(3)
    hard = 1 + 0.7*fbm(X, Z, 1.6, 4, 61)
    for stage, (n, its) in enumerate(((512, 85), (1024, 24))):
        if stage: X, Z, H0, coast = macro(n); h = up(h, n) + 5*fbm(X, Z, 6, 4, 71)*sm(20, 300, up(h, n)); hard = 1 + 0.7*fbm(X, Z, 1.6, 4, 61); dx = SIZE/n
        base = H0 < 0; U = np.maximum(H0, 0)*0.011; K = (0.0135/np.clip(hard, 0.5, 1.8)).ravel().astype(np.float32); jit = r.random(h.shape).astype(np.float32); area = np.full(n*n, dx*dx, np.float32)
        for k in range(its):
            f, rec, order = flood(h, base); steepest(f, rec, jit); A = accum(rec, order, area); spl(h, rec, order, A, U.ravel(), K, 1.6, dx, 0.44)
            h = np.where(base, H0, h).astype(np.float32); thermal(h, np.full_like(h, dx*1.05), 2, 0.18)
        log('fluvial', n, 'max', h.max(), 'mean', h.mean())
    return X, Z, h.astype(np.float32), H0

@njit(cache=True)
def droplets(h, count, seed, wear, dep, tal):
    np.random.seed(seed); n = h.shape[0]
    for _ in range(count):
        x = np.random.random()*(n-4)+2; y = np.random.random()*(n-4)+2; dx = dy = 0.0; sp = 1.0; w = 1.0; s = 0.0
        if h[int(y), int(x)] < 0.5: continue
        for life in range(64):
            i, j = int(y), int(x); fx, fy = x-j, y-i
            a, b, c, d = h[i, j], h[i, j+1], h[i+1, j], h[i+1, j+1]; gx = (b-a)*(1-fy)+(d-c)*fy; gy = (c-a)*(1-fx)+(d-b)*fx; h0 = a*(1-fx)*(1-fy)+b*fx*(1-fy)+c*(1-fx)*fy+d*fx*fy
            dx = dx*0.08-gx*0.92; dy = dy*0.08-gy*0.92; L = (dx*dx+dy*dy)**0.5
            if L < 1e-5: break
            dx /= L; dy /= L; nx, ny = x+dx, y+dy
            if nx < 2 or ny < 2 or nx >= n-3 or ny >= n-3: break
            i2, j2 = int(ny), int(nx); fx2, fy2 = nx-j2, ny-i2
            h1 = h[i2, j2]*(1-fx2)*(1-fy2)+h[i2, j2+1]*fx2*(1-fy2)+h[i2+1, j2]*(1-fx2)*fy2+h[i2+1, j2+1]*fx2*fy2; dh = h1-h0
            cap = max(-dh, 0.02)*sp*w*3.2
            if s > cap or dh > 0:
                q = min(dh, s) if dh > 0 else (s-cap)*0.25
                s -= q; h[i, j] += q*(1-fx)*(1-fy); h[i, j+1] += q*fx*(1-fy); h[i+1, j] += q*(1-fx)*fy; h[i+1, j+1] += q*fx*fy; dep[i, j] += q
            else:
                q = min((cap-s)*0.28, -dh); s += q; wear[i, j] += q
                for a1 in range(-1, 3):
                    for b1 in range(-1, 3):
                        ww = max(0.0, 1.9-((b1-fx)**2+(a1-fy)**2)**0.5)/12.6; h[i+a1, j+b1] -= q*ww
            sp = min((max(sp*sp-dh*2.0, 0.01))**0.5, 6.0); w *= 0.982; x, y = nx, ny
            if h1 < 0: break

@njit(cache=True)
def trace(rec, A, keep, wet):
    """river polylines: from each head downstream until joining a visited cell"""
    N = rec.size; ndon = np.zeros(N, np.int32)
    for i in range(N):
        if keep[i] and rec[i] != i: ndon[rec[i]] += 1
    heads = [i for i in range(N) if keep[i] and ndon[i] == 0]; return heads
def chaikin(p, k):
    for _ in range(k): q = np.empty((2*len(p), p.shape[1])); q[0] = p[0]; q[-1] = p[-1]; q[1:-1:2] = .75*p[:-1]+.25*p[1:]; q[2:-1:2] = .25*p[:-1]+.75*p[1:]; p = q
    return p
def resample(p, step):
    d = np.r_[0, np.cumsum(np.hypot(*np.diff(p[:, :2], axis=0).T))]; n = max(2, int(d[-1]/step)+1); t = np.linspace(0, d[-1], n); return np.stack([np.interp(t, d, p[:, k]) for k in range(p.shape[1])], 1)
@njit(cache=True)
def stamp(D, L, W, pts, cell, half, R):
    n = D.shape[0]
    for k in range(pts.shape[0]-1):
        x0, z0, l0, w0 = pts[k]; x1, z1, l1, w1 = pts[k+1]; rr = R+max(w0, w1)*.5
        i0 = max(0, int((min(z0, z1)-rr+half)/cell)); i1 = min(n-1, int((max(z0, z1)+rr+half)/cell)+1); j0 = max(0, int((min(x0, x1)-rr+half)/cell)); j1 = min(n-1, int((max(x0, x1)+rr+half)/cell)+1); dx, dz = x1-x0, z1-z0; q = dx*dx+dz*dz+1e-9
        for i in range(i0, i1+1):
            z = (i+.5)*cell-half
            for j in range(j0, j1+1):
                x = (j+.5)*cell-half; t = min(1.0, max(0.0, ((x-x0)*dx+(z-z0)*dz)/q)); w = (w0+(w1-w0)*t)*.5; d = ((x-x0-t*dx)**2+(z-z0-t*dz)**2)**.5 - w
                if d < D[i, j]: D[i, j] = d; L[i, j] = l0+(l1-l0)*t; W[i, j] = w

def main():
    n = 1024; cell = SIZE/n; fc = os.path.join(ROOT, '.cache/fluvial.npz')
    if os.path.exists(fc) and '--fluvial' not in sys.argv: q = np.load(fc); h, H0 = q['h'], q['H0']; X, Z = grid(n)
    else: X, Z, h, H0 = fluvial(); np.savez(fc, h=h, H0=H0)
    if '--fluvial' in sys.argv: return
    pk = h.max(); h = np.where(h > 0, 1780*(np.maximum(h, 0)/pk)**1.42, h).astype(np.float32); h = np.where(H0 > 0, h+np.minimum(H0, 14)*.6, h)
    # volcano (built after erosion so the cone is young and only gullied)
    wv = 0.10*fbm(X, Z, 1.8, 4, 81); vx, vz = X-VOLC[0], Z-VOLC[1]; rv = np.hypot(vx, vz)*(1+wv*1.6); ang = np.arctan2(vz, vx)
    cone = 1180*np.exp(-rv/0.62)*1.32; ribs = 1-0.17*(grad_noise(ang*3.1+60+1.3*fbm(X, Z, 1.9, 3, 83), rv*1.1+40, 84)+.6*grad_noise(ang*7.3+90+1.6*fbm(X, Z, 2.6, 3, 85), rv*1.7+70, 86))*sm(0.2, 0.55, rv)*sm(1.8, 0.8, rv); cone = cone*ribs; rim = 0.235
    crater = np.where(rv < rim, 1180*np.exp(-rim/0.62)*1.32-210*(1-sm(0.10, rim, rv)), cone); h = np.maximum(h, 0)*(1-sm(1.5, 0.5, rv)*0.85) + np.where(h < 0, h, 0) + crater*sm(2.1, 1.3, rv)
    # tepui mesas on the eastern highlands: hard cap rock, vertical walls
    mm = np.zeros_like(h); mh = np.zeros_like(h)
    for cx, cz, rad, hh, sd in ((3.05, 0.75, .46, 430, 1), (2.35, 1.15, .30, 330, 2), (3.45, 1.55, .34, 380, 3), (2.75, 1.85, .22, 260, 4), (1.75, 0.55, .17, 215, 5), (2.95, 0.02, .20, 300, 6)):
        d = np.hypot(X-cx, Z-cz)*(1+0.95*fbm(X, Z, 1.9, 6, 90+sd, gain=.58)); k = sm(rad+0.028, rad-0.018, d); tal_ = 0.42*np.exp(-np.maximum(d-rad, 0)/0.17)
        top = hh*(0.93+0.16*fbm(X, Z, 3.1, 4, 97+sd)); t = np.where(k > 0.02, top*(0.40+0.60*k), hh*tal_*0.9); mm = np.maximum(mm, k); mh = np.maximum(mh, np.maximum(t*k, hh*tal_*0.92))
    h = h + mh
    # lake basins
    for cx, cz, rx, rz, dep, sd in ((LAKE[0], LAKE[1], .92, .64, 44, 1), (-2.05, 1.75, .30, .22, 18, 2), (-1.55, -1.55, .24, .34, 26, 3), (0.95, -1.95, .20, .26, 24, 4), (1.15, 2.15, .28, .16, 12, 5)):
        d = np.hypot((X-cx)/rx, (Z-cz)/rz)*(1+0.75*fbm(X, Z, 1.5, 5, 110+sd)); ref = np.percentile(h[d < 1.12], 42 if sd == 1 else 25) if (d < 1.12).any() else 0
        bowl = np.maximum(ref - dep*(1-sm(0.0, 1.02, d)), 2.5); k = sm(1.28, 0.9, d); h = h*(1-k) + np.minimum(h, bowl)*k
    log('landforms done max', h.max())
    # 2048 refinement: rocky detail + droplets
    n2 = 2048; X2, Z2 = grid(n2); g = up(h, n2); mm2 = up(mm, n2, 1); rv2 = up(rv, n2, 1)
    gy, gx = np.gradient(g, SIZE/n2); sl = np.hypot(gx, gy); rocky = sm(0.35, 0.95, sl)
    g += rocky*22*(fbm(X2, Z2, 5.2, 5, 131, ridged=True)-0.45)*(1-0.8*mm2) + sm(2, 30, g)*5.5*fbm(X2, Z2, 7, 5, 141)*(1-rocky) + mm2*9*fbm(X2, Z2, 9, 4, 149)
    # strata terracing on steep faces
    st = g/19 + 0.8*fbm(X2, Z2, 1.4, 3, 151); fr = st-np.floor(st); g += rocky*sm(120, 260, g)*sm(0.5, 1.0, sl)*(sm(0.25, 0.75, fr)-fr)*9
    wear = np.zeros((n2, n2), np.float32); dep = np.zeros((n2, n2), np.float32); log('droplets...'); g = g.astype(np.float32)
    droplets(g, 1500000, 5, wear, dep, None); talus = np.where(mm2 > .02, 30, 6.8).astype(np.float32); thermal(g, talus, 6, .2); log('droplets done')
    # hydrology on 1024
    h1 = ndi.zoom(ndi.gaussian_filter(g, .8), .5, order=1, grid_mode=True, mode='nearest').astype(np.float32); base = np.zeros(h1.shape, bool); lb_, _ = ndi.label(h1 < 0.0); base = np.isin(lb_, np.unique(np.r_[lb_[-1], lb_[-60:, 0], lb_[-60:, -1]])[1:]); h1 = np.where(base, h1, np.maximum(h1, .4)).astype(np.float32); jit = np.random.default_rng(9).random(h1.shape).astype(np.float32)
    f, rec, order = flood(h1, base); steepest(f, rec, jit); rain = (cell*cell*(0.8+0.5*sm(200, 900, h1))).astype(np.float32).ravel(); mt = ndi.zoom(mm2, .5, order=1) > .85; rain = rain*np.where(mt.ravel(), 7.0, 1.0).astype(np.float32); A = accum(rec, order, rain)/1e6
    lakeMask = (f-h1 > 1.6) & ~base;  lab, nl = ndi.label(lakeMask); area = ndi.sum(lakeMask, lab, range(1, nl+1)); lakes = []; lakeLevel = np.full(h1.shape, -999., np.float32); lakeId = np.zeros(h1.shape, np.int32)
    crat = rv < 0.26
    for k in range(nl):
        m = lab == k+1
        if area[k] < 45 or (m & crat).any(): continue
        lv = float(np.median(f[m])); lakeLevel[m] = lv; lakeId[m] = len(lakes)+1; zz, xx = np.nonzero(m); lakes.append(dict(level=round(lv, 2), x=round(float(X[0, int(xx.mean())]*1000), 1), z=round(float(Z[int(zz.mean()), 0]*1000), 1), area=int(area[k]*cell*cell), depth=round(float((f-h1)[m].max()), 1)))
    log('lakes', [(l['x'], l['z'], l['level'], l['area'], l['depth']) for l in lakes])
    for k, l in enumerate(lakes):   # border basins become high plateaus, not lakes
        if l['z'] < -3750 or (abs(l['x']) > 3880 and l['z'] < 2200): m = lakeId == k+1; lakeLevel[m] = -999; lakeId[m] = 0; lakeMask[m] = False
    fillup = up(np.where((lakeLevel < -900) & ~base & ~crat, f-h1, 0).astype(np.float32), n2, 1); g += np.maximum(fillup, 0)*(1+.10*fbm(X2, Z2, 3, 4, 133)); g = ndi.gaussian_filter(g, .5)*(fillup > 4)+g*(fillup <= 4); TH = 0.42; keep = ((A > TH) & (~base.ravel()) & (~crat.ravel())); heads = trace(rec, A, keep, None); visited = np.zeros(n*n, bool); rivers = []; heads = sorted(heads, key=lambda i: -h1.ravel()[i]); fr_ = f.ravel(); lid = lakeId.ravel(); nodeLevel = {}
    paths = []
    # longest first: compute lengths
    ln = np.zeros(n*n, np.int32)
    for k in range(order.size): i = order[k]; r = rec[i]; ln[i] = 0 if r == i else ln[r]+1
    for i in sorted(heads, key=lambda i: -ln[i]):
        p = []; j = i
        while True:
            p.append(j)
            if visited[j] or rec[j] == j or not keep[j]: break
            visited[j] = True; j = rec[j]
        if len(p) > 10: paths.append(p)
    gz = ndi.gaussian_filter(g, .7)
    def samp(a, x, z, c): return ndi.map_coordinates(a, [(z+HALF)/c-.5, (x+HALF)/c-.5], order=1, mode='nearest')
    falls = []; rng = np.random.default_rng(4)
    D = np.full((4096, 4096), 1e6, np.float32); L = np.zeros_like(D); W = np.zeros_like(D)
    done = np.full((n2, n2), np.nan, np.float32)
    for p in paths:
        p = np.array(p); r_, c_ = p//n, p % n; w = np.clip(3.6*np.maximum(A[p], TH)**0.52, 3.0, 30); pts = np.stack([(c_+.5)*cell-HALF, (r_+.5)*cell-HALF, w, lid[p].astype(float)], 1)
        k = np.ones(5)/5; q = pts.copy()
        if len(q) > 8:
            for a in (0, 1): q[2:-2, a] = np.convolve(pts[:, a], k, 'valid')
        q = resample(chaikin(q[::2] if len(q) > 14 else q, 3), 4.0); lake = np.round(q[:, 3]).astype(int)
        gl = samp(gz, q[:, 0], q[:, 1], SIZE/n2); lvl = gl-0.55-0.02*q[:, 2]
        ll = np.array([lakes[i-1]['level'] if i > 0 else np.nan for i in lakeId[((q[:, 1]+HALF)/cell).astype(int).clip(0, n-1), ((q[:, 0]+HALF)/cell).astype(int).clip(0, n-1)]])
        jl = samp(np.nan_to_num(done, nan=-9999), q[-1:, 0], q[-1:, 1], SIZE/n2)[0]
        lvl = np.where(np.isfinite(ll), ll, lvl); lvl = np.minimum.accumulate(lvl)
        # never below what it flows into
        endv = 0.0 if base.ravel()[rec[p[-1]]] or base.ravel()[p[-1]] else (jl if jl > -900 else lvl[-1]); lvl = np.maximum(lvl, endv); 
        lk = np.isfinite(ll)
        if lk.any(): idx = np.nonzero(lk)[0]; lvl[:idx[0]] = np.maximum(lvl[:idx[0]], ll[idx[0]])
        s = ndi.gaussian_filter1d(lvl, 1.2); dl = -np.gradient(lvl, 4.0); i = 1; keepS = s.copy()
        while i < len(q)-2:                      # waterfalls: runs steeper than ~47deg
            if dl[i] > 1.05 and not lk[i]:
                a = i
                while a > 0 and dl[a-1] > .8: a -= 1
                b = i
                while b < len(q)-2 and dl[b+1] > .8: b += 1
                drop = lvl[a]-lvl[b+1 if b+1 < len(q) else b]
                if drop > 9:
                    lip = (a+b)//2; lt, lb = float(lvl[a]), float(lvl[min(b+1, len(q)-1)]); keepS[a:lip+1] = np.maximum(keepS[a:lip+1], lt-.3); keepS[lip+1:b+2] = lb; tx = q[min(lip+2, len(q)-1), :2]-q[max(lip-2, 0), :2]; tx = tx/(np.hypot(*tx)+1e-6)
                    falls.append(dict(x=round(float(q[lip, 0]), 1), z=round(float(q[lip, 1]), 1), top=round(lt, 2), bottom=round(lb, 2), width=round(float(q[lip, 2])*1.15, 1), dir=[round(float(tx[0]), 3), round(float(tx[1]), 3)]))
                i = b+2
            else: i += 1
        s = np.minimum.accumulate(keepS); seg = np.stack([q[:, 0], q[:, 1], s, q[:, 2]], 1).astype(np.float64); stamp(D, L, W, seg, 2.0, HALF, 46.0)
        ii = ((q[:, 1]+HALF)/(SIZE/n2)).astype(int).clip(0, n2-1); jj = ((q[:, 0]+HALF)/(SIZE/n2)).astype(int).clip(0, n2-1)
        for a in range(-3, 4):
            for b in range(-3, 4): done[(ii+a).clip(0, n2-1), (jj+b).clip(0, n2-1)] = s
        sp = np.clip(0.5+6*np.sqrt(np.maximum(-np.gradient(s, 4.0), 0.0005)), .5, 5)
        rivers.append([[round(float(v), 2) for v in (*seg[k], sp[k], 1 if lk[k] else 0)] for k in range(0, len(seg), 2)])
    log('rivers', len(rivers), 'km', round(sum(len(r) for r in rivers)*8/1000, 1), 'falls', len(falls))
    # 4096 final height
    N = 4096; X4, Z4 = grid(N); F = up(g, N); gy, gx = np.gradient(F, 2.0); sl = np.hypot(gx, gy); rk = sm(.55, 1.2, sl)
    F += rk*3.4*(fbm(X4, Z4, 21, 4, 161, ridged=True)-.45) + (1-rk)*sm(3, 12, F)*0.55*fbm(X4, Z4, 26, 4, 171); log('detail')
    bank = np.clip(D, 0, None); dpt = np.clip(.55+W*.17, .6, 3.2); bed = L-dpt*(1-np.clip((D+W)/np.maximum(W, .5), 0, 1)**2.2)
    inside = D <= 0; lift = np.maximum(F, L+0.35+0.05*bank); soft = L+.12+bank*0.30+np.maximum(F-L, 0)*sm(2, 34, bank); near = np.where(F > L+.35, np.minimum(F, soft), np.where(bank < 22, lift*(1-sm(8, 22, bank))+F*sm(8, 22, bank), F)); Fc = np.where(inside, np.minimum(F, bed), np.where(D < 40, near, F))
    lkL = ndi.zoom(np.where(lakeLevel > -900, lakeLevel, 0), 4, order=0); lkM = ndi.zoom(lakeMask & (lakeLevel > -900), 4, order=0); F = np.where(lkM & (F < lkL), np.minimum(F, np.where(inside, bed, F)), Fc).astype(np.float32)
    F = np.where(F < 1.2, F*1.0-np.where(F < 0, 0.6, 0), F).astype(np.float32); log('carved', F.min(), F.max())
    # water level map 2048 (0=no water else (level+100)/scale)
    cD, cL, cW = D[::2, ::2], L[::2, ::2], W[::2, ::2]; F2 = F[::2, ::2]; w2 = np.full((n2, n2), -999., np.float32); m = cD < 9; w2[m] = cL[m]
    lm = ndi.zoom(np.where(lakeLevel > -900, lakeLevel, -999.), 2, order=0); src = lm > -900; dist, (iy, ix) = ndi.distance_transform_edt(~src, return_indices=True); nr = dist < 7; w2[nr] = lm[iy, ix][nr]
    sea = F2 < 0.2; seam = ndi.binary_dilation(ndi.binary_opening(ndi.label(sea)[0] > 0, iterations=1), iterations=8); w2[seam & (w2 < .4)] = 0.0
    # masks 1024
    h1 = ndi.zoom(F, .25, order=1, grid_mode=True, mode='nearest').astype(np.float32); gy, gx = np.gradient(ndi.gaussian_filter(h1, .7), cell); sl = np.hypot(gx, gy); wl = w2[::2, ::2]; wet = (wl > -900) & (wl > h1-.3); dw = ndi.distance_transform_edt(~wet)*cell; freshw = wet & (wl > 0.2); dfw = ndi.distance_transform_edt(~freshw)*cell
    A2 = A.reshape(n, n); twi = np.log(A2*1e6/(sl+.02)+1); rainW = sm(2.2, -2.2, X+.6*fbm(X, Z, .8, 3, 181)); moist = np.clip(.30*rainW+.42*np.exp(-dfw/230)+.055*(twi-9)+.22*fbm(X, Z, 1.7, 4, 191)+.18, 0, 1)
    volc = np.clip(sm(1.55, .75, rv+.35*fbm(X, Z, 3.0, 4, 201))*1.0, 0, 1); snow = sm(980, 1220, h1+190*fbm(X, Z, 3.5, 4, 211))*sm(1.5, .8, sl)*(1-volc)
    gr = sm(-.1, .55, .95*sm(.1, 1.5, X)*sm(-1.0, .6, Z)*sm(3.3, 2.7, Z)+.75*fbm(X, Z, 1.25, 4, 221)-.52*moist+.12); alp = sm(620, 820, h1)*(1-snow); swamp = np.clip(sm(.085, .02, sl)*np.exp(-dfw/150)*sm(.55, .8, moist)*sm(260, 160, h1)*sm(-.12, .25, fbm(X, Z, 1.9, 3, 231)+.12), 0, 1)
    slopeOK = sm(1.05, .62, sl); beach = sm(5.5, 1.2, h1)*sm(.25, .1, sl)*(np.abs(dfw) > 60); forest = np.clip((.38+1.0*moist)*(1-gr*.93), 0, 1)*slopeOK*sm(960, 720, h1+120*fbm(X, Z, 4, 3, 241))*(1-volc)*(1-beach)*(1-snow); forest = np.clip(forest*(1.15+.9*fbm(X, Z, 5.5, 4, 251)), 0, 1)
    mesaTop = ndi.zoom(mm2, .5, order=1); forest = np.where(mesaTop > .8, np.clip(.55+.8*fbm(X, Z, 6, 3, 255), 0, .9)*slopeOK, forest); forest[wet] = 0
    rock = np.clip(sm(.62, 1.05, sl)+.6*np.clip(ndi.zoom(wear, .5, order=1)*.05, 0, 1)*sm(.3, .7, sl), 0, 1); dp = ndi.gaussian_filter(ndi.zoom(dep, .5, order=1), .6); sand = np.clip(beach+sm(16, 2, dfw)*.9+np.clip(dp*.02, 0, .5)*sm(.4, .15, sl), 0, 1)
    u8 = lambda a: (np.clip(a, 0, 1)*255+.5).astype(np.uint8); mA = np.stack([u8(forest), u8(moist), u8(rock), u8(sand)], -1); mB = np.stack([u8(volc), u8(swamp), u8(gr*(1-volc)*(1-snow)), u8(snow)], -1)
    # flow field from river tangents
    fl = np.zeros((n, n, 2), np.float32)
    for r in rivers:
        a = np.array(r); t = np.gradient(a[:, :2], axis=0); t /= np.linalg.norm(t, axis=1, keepdims=True)+1e-6; ii = ((a[:, 1]+HALF)/cell).astype(int).clip(0, n-1); jj = ((a[:, 0]+HALF)/cell).astype(int).clip(0, n-1); fl[ii, jj] = t*np.minimum(a[:, 4:5]/5, 1)*(1-.8*a[:, 5:6])
    src = np.abs(fl).sum(-1) > 0; dist, (iy, ix) = ndi.distance_transform_edt(~src, return_indices=True); fl = fl[iy, ix]*np.exp(-(dist/4)**2)[..., None]; fl = ndi.gaussian_filter(fl, (1, 1, 0))
    lo, hi = float(F.min()), float(F.max())+1; ((F-lo)/(hi-lo)*65535+.5).astype('<u2').tofile(f'{OUT}/height.bin'); wlo, whi = -10.0, hi
    np.where(w2 > -900, 1+(w2-wlo)/(whi-wlo)*65534, 0).astype('<u2').tofile(f'{OUT}/water.bin'); mA.tofile(f'{OUT}/maskA.bin'); mB.tofile(f'{OUT}/maskB.bin'); u8(fl*.5+.5).tofile(f'{OUT}/flow.bin')
    # sites
    def pick(score, k, sep, minv):
        s = score.copy(); o = []
        for _ in range(k):
            i = int(np.argmax(s)); r, c = divmod(i, n)
            if s[r, c] < minv: break
            o.append([round(float(X[0, c]*1000), 1), round(float(h1[r, c]), 2), round(float(Z[r, 0]*1000), 1)]); s[np.hypot(X-X[0, c], Z-Z[r, 0]) < sep] = -1
        return o
    relief = ndi.maximum_filter(h1, 7)-h1; cliff = pick(np.where((sl < .35) & (~wet), relief, 0), 40, .22, 34); open_ = (gr*(1-forest))*sm(.2, .05, sl)*(~wet); fd = ndi.gaussian_filter(forest, 8)
    spawnS = sm(.18, .04, sl)*sm(20, 45, dfw)*sm(170, 70, dfw)*(.4+fd)*(1-ndi.gaussian_filter(forest, 1.2))*np.exp(-((X+.9)**2+(Z-.55)**2)/.45)*sm(8, 20, h1)*(1-volc); spawn = pick(spawnS, 1, .1, 0)[0]
    meta = dict(size=SIZE, heightRes=N, heightMin=lo, heightMax=hi, waterRes=n2, waterMin=wlo, waterMax=whi, maskRes=n, seaLevel=0, seed=SEED, spawn=spawn, volcano=dict(x=VOLC[0]*1000, z=VOLC[1]*1000, rim=230, y=round(float(h1[int((VOLC[1]*1000+HALF)/cell), int((VOLC[0]*1000+HALF)/cell)]), 1)),
        mesas=[[3050, 750, 460], [2350, 1150, 300], [3450, 1550, 340], [2750, 1850, 220], [1750, 550, 170], [2950, 20, 200]], lakes=[l for k, l in enumerate(lakes) if (lakeId == k+1).any()], waterfalls=sorted(falls, key=lambda q: q['bottom']-q['top']), cliffs=cliff, plains=pick(open_*ndi.gaussian_filter(open_, 12), 14, .5, .05), rivers=rivers)
    json.dump(meta, open(f'{OUT}/world.json', 'w'), separators=(',', ':')); log('spawn', spawn, 'cliffs', len(cliff), 'forest%', float((forest > .4).mean()), 'grass%', float((gr > .5).mean()))
    # preview
    s = F[::2, ::2]; gy, gx = np.gradient(s, 4.0); nrm = np.stack([-gx, np.ones_like(s), -gy], -1); nrm /= np.linalg.norm(nrm, axis=-1, keepdims=True); sh = np.clip(nrm@np.array([-.55, .62, -.56]), 0, 1)*.85+.2
    e = lambda a: ndi.zoom(a.astype(np.float32), 2, order=1)[..., None]; col = np.ones((n2, n2, 3))*[.52, .50, .36]; 
    for a, c in ((gr, [.62, .60, .30]), (forest, [.10, .24, .08]), (swamp, [.22, .27, .15]), (rock, [.46, .43, .40]), (sand, [.74, .68, .52]), (volc, [.20, .18, .18]), (snow, [.95, .96, 1])): col = col*(1-e(a))+np.array(c)*e(a)
    wt = (w2 > -900) & (w2 > s); dd = np.clip((w2-s)/14, 0, 1)[..., None]; col = np.where(wt[..., None], np.array([.16, .42, .48])*(1-dd)+np.array([.02, .10, .20])*dd, col*sh[..., None]); im = (np.clip(col, 0, 1)**.85*255).astype(np.uint8)
    q = lambda x, z: (int((z+HALF)/4), int((x+HALF)/4))
    for f_ in falls: a, b = q(f_['x'], f_['z']); im[a-4:a+5, b-4:b+5] = [255, 0, 255]
    a, b = q(spawn[0], spawn[2]); im[a-9:a+10, b-9:b+10] = [255, 30, 30]
    Image.fromarray(im).save(os.path.join(ROOT, 'shots/world_map.png')); Image.fromarray(im[::2, ::2]).save(os.path.join(ROOT, 'shots/world_map_s.png')); log('DONE')
main()
