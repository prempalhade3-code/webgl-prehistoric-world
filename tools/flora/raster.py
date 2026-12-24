"""Orthographic software rasteriser (numba) used for the leaf atlases and the impostors: exact G-buffer control, no Blender lock."""
import numpy as np, math
from numba import njit, prange
@njit(cache=True, fastmath=True)
def _h(x, y, s):
    a = math.sin(x * 127.1 + y * 311.7 + s * 74.7) * 43758.5453; return a - math.floor(a)
@njit(cache=True, fastmath=True)
def vn(x, y, s):
    i, j = math.floor(x), math.floor(y); f, g = x - i, y - j; f = f * f * (3 - 2 * f); g = g * g * (3 - 2 * g)
    return (_h(i, j, s) * (1 - f) + _h(i + 1, j, s) * f) * (1 - g) + (_h(i, j + 1, s) * (1 - f) + _h(i + 1, j + 1, s) * f) * g
@njit(cache=True, fastmath=True)
def fbm(x, y, s):
    return .55 * vn(x, y, s) + .28 * vn(x * 2.13 + 5.1, y * 2.13, s + 1) + .17 * vn(x * 4.7, y * 4.7 + 3.3, s + 2)
@njit(cache=True, parallel=True, fastmath=True)
def raster(P, F, W, H):
    """P: x right, y DOWN in sample pixels, z towards the viewer. -> triangle id, barycentrics, depth"""
    tid = np.full((H, W), -1, np.int32); zb = np.full((H, W), -1e30, np.float32); b1 = np.zeros((H, W), np.float32); b2 = np.zeros((H, W), np.float32); nb = 16; bh = (H + nb - 1) // nb
    for b in prange(nb):
        y0b, y1b = b * bh, min(H, (b + 1) * bh)
        for t in range(F.shape[0]):
            i0, i1, i2 = F[t, 0], F[t, 1], F[t, 2]; ax, ay, bx, by, cx, cy = P[i0, 0], P[i0, 1], P[i1, 0], P[i1, 1], P[i2, 0], P[i2, 1]
            y0, y1 = max(y0b, int(math.ceil(min(ay, by, cy) - .5))), min(y1b - 1, int(math.floor(max(ay, by, cy) - .5)))
            if y1 < y0: continue
            x0, x1 = max(0, int(math.ceil(min(ax, bx, cx) - .5))), min(W - 1, int(math.floor(max(ax, bx, cx) - .5))); D = (bx - ax) * (cy - ay) - (cx - ax) * (by - ay)
            if x1 < x0 or abs(D) < 1e-12: continue
            iD = 1. / D; az, bz, cz = P[i0, 2], P[i1, 2], P[i2, 2]
            for y in range(y0, y1 + 1):
                py = y + .5 - ay
                for x in range(x0, x1 + 1):
                    px = x + .5 - ax; w1 = (px * (cy - ay) - (cx - ax) * py) * iD; w2 = ((bx - ax) * py - px * (by - ay)) * iD
                    if w1 >= -1e-6 and w2 >= -1e-6 and w1 + w2 <= 1.000001:
                        z = az + (bz - az) * w1 + (cz - az) * w2
                        if z > zb[y, x]: zb[y, x] = z; tid[y, x] = t; b1[y, x] = w1; b2[y, x] = w2
    return tid, b1, b2, zb

# leaf table columns: 0 material, 1 hue 0..1, 2 age/yellow 0..1, 3 dead 0..1, 4 half width px, 5 length px, 6 seed, 7 damage 0..1, 8 brightness
# material columns:   0 type, 1-3 deep, 4-6 young, 7-9 vein, 10-12 underside, 13 nveins, 14 vein slope, 15 vein width, 16 roughness, 17 translucency, 18 quilt bump, 19 edge browning, 20 blotch
@njit(cache=True, parallel=True, fastmath=True)
def shade(tid, b1, b2, zb, F, N, T, UV, leaf, LT, MT, SS):
    H, W = tid.shape[0] // SS, tid.shape[1] // SS; O = np.zeros((H, W, 10), np.float32)   # rgb a nx ny nz rough trans z
    for y in prange(H):
        for x in range(W):
            c = 0; r = g = b = nx = ny = nz = ro = tr = 0.; zm = -1e30
            for sy in range(SS):
                for sx in range(SS):
                    Y, X = y * SS + sy, x * SS + sx; t = tid[Y, X]
                    if t < 0: continue
                    i0, i1, i2 = F[t, 0], F[t, 1], F[t, 2]; w1, w2 = b1[Y, X], b2[Y, X]; w0 = 1 - w1 - w2; l = leaf[i0]; m = int(LT[l, 0]); M = MT[m]; ty = int(M[0]); sd = LT[l, 6]
                    u = UV[i0, 0] * w0 + UV[i1, 0] * w1 + UV[i2, 0] * w2; v = UV[i0, 1] * w0 + UV[i1, 1] * w1 + UV[i2, 1] * w2
                    nX = N[i0, 0] * w0 + N[i1, 0] * w1 + N[i2, 0] * w2; nY = N[i0, 1] * w0 + N[i1, 1] * w1 + N[i2, 1] * w2; nZ = N[i0, 2] * w0 + N[i1, 2] * w1 + N[i2, 2] * w2
                    tX = T[i0, 0] * w0 + T[i1, 0] * w1 + T[i2, 0] * w2; tY = T[i0, 1] * w0 + T[i1, 1] * w1 + T[i2, 1] * w2; tZ = T[i0, 2] * w0 + T[i1, 2] * w1 + T[i2, 2] * w2
                    q = 1. / max(1e-6, math.sqrt(nX * nX + nY * nY + nZ * nZ)); nX *= q; nY *= q; nZ *= q; back = nZ < 0
                    hw, ln = max(LT[l, 4], .5), max(LT[l, 5], .5); dhu = dhv = 0.; vein = 0.; au = abs(u); dmg = LT[l, 7]; dead = LT[l, 3]
                    asp = ln / hw
                    if dmg > 0 and ty in (0, 1, 5):
                        hole = fbm(u * 2.3 + sd, v * 2.3 * asp * .5, sd + 9)
                        if hole + .16 * au > 1.02 - dmg * .42: continue
                    if ty == 0 or ty == 5:   # pinnate (5: palmate/large leaf with radial main veins given by v,u already) 
                        nv, sl, vw = M[13], M[14], M[15]; ph = nv * (v ** .85 - sl * au ** 1.25 * hw / ln * 2.) + (.5 if u > 0 else 0.) + (sd * .37 + .25 * math.sin(sd * 5.1 + v * 4.) if ty == 5 else 0.); f = ph - math.floor(ph); d = min(f, 1 - f)
                        ww = vw * nv * (1.1 - .7 * au); s = max(0., 1 - d / max(ww, 1e-4)); s = s * s * (3 - 2 * s) * (1 - .55 * au); mw = vw * 1.7 * (1.15 - v) * ln / hw; k = max(0., 1 - au / max(mw, 1e-4)); k = k * k * (3 - 2 * k); vein = max(s * .7, k)
                        A = M[18]; dhv = -A * math.sin(2 * math.pi * f) * (1 - k); dhu = A * .8 * math.sin(2 * math.pi * f) * (1 if u > 0 else -1) * sl - (1 if u > 0 else -1) * A * 1.4 * k
                        n2 = vn(u * hw * .35 + sd * 13, v * ln * .35, sd); dhu += (n2 - .5) * A * 1.2; dhv += (vn(u * hw * .35 + sd * 7, v * ln * .35 + 4, sd + 5) - .5) * A * 1.2
                    elif ty == 1:            # parallel venation
                        nv = M[13]; f = (u * .5 + .5) * nv; f -= math.floor(f); s = .5 + .5 * math.cos(2 * math.pi * f); k = max(0., 1 - au / .12); vein = max(s * s * .45, k * M[14]); dhu = M[18] * math.sin(2 * math.pi * f) - M[14] * M[18] * 1.5 * k * (1 if u > 0 else -1)
                        dhv = (vn(v * ln * .12 + sd, u * 2, sd) - .5) * M[18] * .6
                    elif ty == 2:            # woody stem
                        n2 = fbm(u * 3 + sd * 5, v * ln * .22, sd); vein = n2 - .3; dhu = (vn(u * 4 + sd, v * ln * .3, sd) - .5) * M[18]; dhv = (vn(u * 2 + sd, v * ln * .5, sd + 3) - .5) * M[18]
                    elif ty == 4: vein = max(0., 1 - abs(au - .5) / .25) * .6
                    hue = LT[l, 1]; n1 = fbm(u * 1.4 + sd * 3.1, v * asp * .7, sd + 2); mixy = min(1., max(0., hue * .75 + (n1 - .5) * .5 + LT[l, 2] * .35)); br = LT[l, 8] * (.82 + .36 * n1)
                    R = (M[1] + (M[4] - M[1]) * mixy) * br; G = (M[2] + (M[5] - M[2]) * mixy) * br; B = (M[3] + (M[6] - M[3]) * mixy) * br
                    if back and ty in (0, 1, 5): R = M[10] * (.85 + .3 * n1); G = M[11] * (.85 + .3 * n1); B = M[12] * (.85 + .3 * n1)
                    k = min(1., max(0., vein)) * (.75 if ty != 2 else .5); R += (M[7] - R) * k; G += (M[8] - G) * k; B += (M[9] - B) * k
                    ag = LT[l, 2]
                    if ag > .5 and ty in (0, 1, 5): k = (ag - .5) * 1.5 * (.55 + .9 * n1) * (1 - .6 * vein); k = min(1., max(0., k)); R += (.135 - R) * k; G += (.112 - G) * k; B += (.024 - B) * k
                    e = M[19] * max(0., (au - .72) / .28) ** 2 * (.4 + n1) + M[19] * max(0., (v - .9) / .1) * n1; bl = max(0., fbm(u * 3.1 + sd, v * asp * 1.9, sd + 4) - (1 - M[20] * .5)) * 6 * M[20]; dd = min(1., max(dead * (.75 + .5 * n1), min(1., e + bl)))
                    if ty != 2 and ty != 3: dn = .6 + .9 * vn(u * 5 + sd, v * asp * 3, sd + 8); R += (.082 * dn - R) * dd; G += (.050 * dn - G) * dd; B += (.025 * dn - B) * dd
                    # bump: h = f(u,v): normal -= dh/dv T + dh/du S
                    if back: nX, nY, nZ = -nX, -nY, -nZ; dhu = -dhu; dhv = -dhv
                    sX = tY * nZ - tZ * nY; sY = tZ * nX - tX * nZ; sZ = tX * nY - tY * nX; nX -= dhv * tX + dhu * sX; nY -= dhv * tY + dhu * sY; nZ -= dhv * tZ + dhu * sZ
                    q = 1. / max(1e-6, math.sqrt(nX * nX + nY * nY + nZ * nZ)); c += 1; r += R; g += G; b += B; nx += nX * q; ny += nY * q; nz += max(nZ * q, .05); ro += min(1., M[16] + .13 + .25 * dd + (.12 if back else 0.) + (n1 - .5) * .12); tr += M[17] * (1 - .55 * min(1., max(0., vein)) if ty != 2 else 1.) * (1 - .6 * dd); zm = max(zm, zb[Y, X])
            if c:
                i = 1. / c; O[y, x, 0] = r * i; O[y, x, 1] = g * i; O[y, x, 2] = b * i; O[y, x, 3] = c / (SS * SS); O[y, x, 4] = nx * i; O[y, x, 5] = ny * i; O[y, x, 6] = nz * i; O[y, x, 7] = ro * i; O[y, x, 8] = tr * i; O[y, x, 9] = zm
    return O
@njit(cache=True, parallel=True, fastmath=True)
def depth_ao(Z, A, rad, k):
    """hemisphere-ish occlusion from a height field (px units). rad: sample radii px, k: strength"""
    H, W = Z.shape; O = np.ones((H, W), np.float32)
    for y in prange(H):
        for x in range(W):
            if A[y, x] <= 0: continue
            s = 0.; n = 0; z = Z[y, x]; rot = _h(x, y, 1.) * 6.283
            for d in range(12):
                a = rot + d * 6.2831853 / 12; ca, sa = math.cos(a), math.sin(a); hz = 0.
                for q in rad:
                    X, Y = int(x + ca * q), int(y + sa * q)
                    if 0 <= X < W and 0 <= Y < H and A[Y, X] > .3: hz = max(hz, (Z[Y, X] - z) / math.sqrt(q * q + (Z[Y, X] - z) ** 2) * (1 - .4 * q / rad[-1]))
                s += hz; n += 1
            O[y, x] = max(0., 1 - k * s / n)
    return O
@njit(cache=True, parallel=True, fastmath=True)
def raster_tex(P, F, UV, MAT, TEXW, TA, TB, atl, W, H, seed):
    """alpha-tested raster for impostors. MAT per tri: 0 bark layer / 1 leaf. TA = leaf atlas mip alpha (h,w). stochastic alpha so distant coverage is right"""
    tid = np.full((H, W), -1, np.int32); zb = np.full((H, W), -1e30, np.float32); b1 = np.zeros((H, W), np.float32); b2 = np.zeros((H, W), np.float32); nb = 16; bh = (H + nb - 1) // nb; th, tw = TA.shape
    for b in prange(nb):
        y0b, y1b = b * bh, min(H, (b + 1) * bh)
        for t in range(F.shape[0]):
            i0, i1, i2 = F[t, 0], F[t, 1], F[t, 2]; ax, ay, bx, by, cx, cy = P[i0, 0], P[i0, 1], P[i1, 0], P[i1, 1], P[i2, 0], P[i2, 1]
            y0, y1 = max(y0b, int(math.ceil(min(ay, by, cy) - .5))), min(y1b - 1, int(math.floor(max(ay, by, cy) - .5)))
            if y1 < y0: continue
            x0, x1 = max(0, int(math.ceil(min(ax, bx, cx) - .5))), min(W - 1, int(math.floor(max(ax, bx, cx) - .5))); D = (bx - ax) * (cy - ay) - (cx - ax) * (by - ay)
            if x1 < x0 or abs(D) < 1e-12: continue
            iD = 1. / D; az, bz, cz = P[i0, 2], P[i1, 2], P[i2, 2]; lf = MAT[t] == 1
            for y in range(y0, y1 + 1):
                py = y + .5 - ay
                for x in range(x0, x1 + 1):
                    px = x + .5 - ax; w1 = (px * (cy - ay) - (cx - ax) * py) * iD; w2 = ((bx - ax) * py - px * (by - ay)) * iD
                    if w1 >= -1e-6 and w2 >= -1e-6 and w1 + w2 <= 1.000001:
                        z = az + (bz - az) * w1 + (cz - az) * w2
                        if z > zb[y, x]:
                            if lf:
                                w0 = 1 - w1 - w2; u = (UV[i0, 0] * w0 + UV[i1, 0] * w1 + UV[i2, 0] * w2) * tw; v = (UV[i0, 1] * w0 + UV[i1, 1] * w1 + UV[i2, 1] * w2) * th; a = TA[min(th - 1, max(0, int(v))), min(tw - 1, max(0, int(u)))]
                                if a < .22 + .5 * _h(x, y, t % 97 + seed): continue
                            zb[y, x] = z; tid[y, x] = t; b1[y, x] = w1; b2[y, x] = w2
    return tid, b1, b2, zb
def dilate(img, mask):
    """push-pull fill of the colour outside the mask. img (h,w,c), mask (h,w) 0..1"""
    lv = [(img * mask[..., None], mask.astype(np.float32))]
    while min(lv[-1][1].shape) > 1:
        c, w = lv[-1]; h2, w2 = c.shape[0] // 2 * 2, c.shape[1] // 2 * 2; c, w = c[:h2, :w2], w[:h2, :w2]; f = lambda a: a[0::2, 0::2] + a[1::2, 0::2] + a[0::2, 1::2] + a[1::2, 1::2]; c2, w2_ = f(c), f(w); s = np.maximum(w2_, 1.); lv.append((c2 / s[..., None], w2_ / s))
    c, w = lv[-1]; cur = c / np.maximum(w, 1e-6)[..., None]
    for c, w in reversed(lv[:-1]):
        up = np.repeat(np.repeat(cur, 2, 0), 2, 1); ph, pw = c.shape[0] - up.shape[0], c.shape[1] - up.shape[1]
        if ph > 0 or pw > 0: up = np.pad(up, ((0, max(0, ph)), (0, max(0, pw)), (0, 0)), 'edge')
        cur = c + up[:c.shape[0], :c.shape[1]] * (1 - np.minimum(w, 1))[..., None]
    return cur
def to_srgb(x): x = np.clip(x, 0, 1); return np.where(x <= .0031308, x * 12.92, 1.055 * np.power(np.maximum(x, 1e-9), 1 / 2.4) - .055)
def to_lin(x): x = np.asarray(x, np.float32); return np.where(x <= .04045, x / 12.92, ((x + .055) / 1.055) ** 2.4).astype(np.float32)
