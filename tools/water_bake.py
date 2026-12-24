#!/usr/bin/env python3
"""Water data derived from assets/world (rerun after bake_world.py). Usage: water_bake.py [fields|maps|caustics|all]
(all .gz) fields.bin 1024^2 RGBA16F : signed shore distance m (+ inside water), dir to shore xz, sheet coverage 0..1
level.bin    1024^2 R16 (same encoding as world water.bin): level of the nearest lake/ocean, valid everywhere
type.bin     1024^2 RGBA8  : tannin, silt, algae, wave exposure
maps.bin     512^2 x4 RGBA8: tileable: 0 ripple slopes xz, slope^2, bubble foam | 1 stream slopes xz, slope^2, lace foam | 2 fall strands, foam streaks, smooth noise, duckweed cover | 3 duckweed shade, puff, fine strands, blotch
caustics.bin 256^2 x8 RGBA8: 32 looping frames of a photon-mapped caustic, sqrt(v/8), 4 frames per layer"""
import numpy as np, json, os, sys, time
from scipy import ndimage as ndi
from scipy.spatial import cKDTree
from numba import njit
import gzip
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); W_ = f'{ROOT}/assets/world'; OUT = f'{ROOT}/assets/water'; os.makedirs(OUT, exist_ok=True); T0 = time.time()
def log(*a): print(f'[{time.time()-T0:5.1f}]', *a, flush=True)
def put(name, a):   # gzip (browser: DecompressionStream)
    b = gzip.compress(a.tobytes(), 9, mtime=0); open(f'{OUT}/{name}.gz', 'wb').write(b); log(name, a.nbytes, '->', len(b))
def sm(a, b, x): t = np.clip((x-a)/(b-a), 0, 1); return t*t*(3-2*t)

@njit(cache=True)
def fetch_(m, dirs, step, maxn):
    n = m.shape[0]; o = np.zeros((n, n), np.float32)
    for i in range(n):
        for j in range(n):
            if not m[i, j]: continue
            s = 0.0
            for k in range(dirs.shape[0]):
                y, x = float(i), float(j); c = 0
                while c < maxn:
                    y += dirs[k, 0]; x += dirs[k, 1]; a, b = int(y+.5), int(x+.5)
                    if a < 0 or b < 0 or a >= n or b >= n: c = maxn; break
                    if not m[a, b]: break
                    c += 1
                s += (c*step)**.5
            o[i, j] = s/dirs.shape[0]
    return o

def fields():
    m = json.load(open(f'{W_}/world.json')); lo, hi = m['heightMin'], m['heightMax']; n = 2048
    H = np.fromfile(f'{W_}/height.bin', '<u2').reshape(4096, 4096)*((hi-lo)/65535)+lo; F = H.reshape(n, 2, n, 2).mean((1, 3)).astype(np.float32); Fmin = H.reshape(n, 2, n, 2).min((1, 3)); W = np.fromfile(f'{W_}/water.bin', '<u2').reshape(n, n); ws = (m['waterMax']-m['waterMin'])/65534; L = np.where(W > 0, (W.astype(np.float32)-1)*ws+m['waterMin'], -999)
    body = np.zeros((n, n), bool); lev = np.zeros((n, n), np.float32); core = np.zeros((n, n), bool)
    disk = lambda r: np.hypot(*np.mgrid[-r:r+1, -r:r+1]) <= r+.3
    for l in m['lakes']+[dict(level=0.0, sea=True)]:
        z = np.abs(L-l['level']) < .06; wet = z & (Fmin < l['level']); lab, k = ndi.label(wet)
        if l.get('sea'): cnt = np.bincount(lab.ravel()); keep = cnt > 900; keep[0] = False; b = keep[lab]
        else:
            a, c = int((l['z']+4096)/4), int((l['x']+4096)/4); r = int(1.3*l['area']**.5/4)+20; sub = lab[max(0, a-r):a+r, max(0, c-r):c+r]; cnt = np.bincount(sub.ravel(), minlength=k+1); cnt[0] = 0; b = lab == cnt.argmax()
        body |= b; lev[b] = l['level']; core |= ndi.binary_opening(b, disk(3))
    # river channels leaving / entering are the ribbon's job
    ch = np.zeros((n, n), bool); yy, xx = np.mgrid[-6:7, -6:7]
    for r in m['rivers']:
        for x, z, lv, w, sp, il in r:
            if il > .5: continue
            i, j = (z+4096)/4-.5, (x+4096)/4-.5; a, c = int(round(i)), int(round(j)); q = np.hypot(yy+a-i, xx+c-j)*4 < w*.5+5; p, s = (a+yy[q]).clip(0, n-1), (c+xx[q]).clip(0, n-1); ch[p, s] = True
    M = body & ~(ch & ~ndi.binary_dilation(core, disk(1))); lab, k = ndi.label(M); cnt = np.bincount(lab.ravel()); cnt[0] = 0; M = (cnt > 60)[lab]
    sd = ndi.distance_transform_edt(M)*4; so, (iy, ix) = ndi.distance_transform_edt(~M, return_indices=True); so *= 4; d = np.where(M, sd-2, 2-so).astype(np.float32); LV = lev[iy, ix]; log('bodies', M.mean())
    sea = M & (lev == 0)
    ds = ndi.gaussian_filter(np.clip(d, -80, 600), 2.0); gy, gx = np.gradient(ndi.gaussian_filter(np.clip(d, -80, 600), 5.0)); gl = np.hypot(gx, gy)+1e-6
    cov = sm(-13, -6, ndi.gaussian_filter(d, .8)); dn = lambda a: a.reshape(1024, 2, 1024, 2).mean((1, 3))
    q8 = lambda a, k: np.round(a*k)/k; far = np.abs(dn(ds)) > 140; fld = np.stack([q8(np.clip(dn(ds), -40, 400), 16), np.where(far, 0, q8(dn(-gx/gl), 64)), np.where(far, 0, q8(dn(-gy/gl), 64)), q8(dn(cov), 64)], -1).astype(np.float16); put('fields.bin', fld)
    lv1 = LV[::2, ::2]; put('level.bin', (1+(lv1-m['waterMin'])/(m['waterMax']-m['waterMin'])*65534+.5).astype('<u2'))
    # exposure: sqrt(fetch) averaged over directions
    m8 = M.reshape(256, 8, 256, 8).mean((1, 3)) > .5; ang = np.arange(24)*2*np.pi/24; fe = fetch_(m8, np.stack([np.sin(ang), np.cos(ang)], 1), 32., 90); ex = np.clip(ndi.gaussian_filter(fe, 1)/np.maximum(ndi.gaussian_filter(m8.astype(np.float32), 1), .05)/52, 0, 1); ex = ndi.zoom(ex, 4, order=1, grid_mode=True, mode='nearest'); log('exposure', ex.max())
    A = np.fromfile(f'{W_}/maskA.bin', 'u1').reshape(1024, 1024, 4)/255.; B = np.fromfile(f'{W_}/maskB.bin', 'u1').reshape(1024, 1024, 4)/255.; wl = L[::2, ::2]; h1 = F.reshape(1024, 2, 1024, 2).mean((1, 3)); dry = ~((wl > -900) & (wl > h1-.3)); g = lambda a, s=7: ndi.gaussian_filter(np.where(dry, a, 0), s)/np.maximum(ndi.gaussian_filter(dry.astype(float), s), 1e-3)
    fo, mo, gr, sw, vo = g(A[..., 0]), g(A[..., 1]), g(B[..., 2]), g(B[..., 1]), g(B[..., 0]); alt = ndi.gaussian_filter(h1, 6)
    tan = np.clip(fo*1.15*sm(230, 90, alt)*sm(.35, .7, mo), 0, 1); silt = np.clip(gr*.75*sm(260, 120, alt)+vo*.5+.10*sm(120, 30, alt), 0, 1); alg = np.clip(sw*1.5, 0, 1)
    dep = {round(l['level'], 2): l for l in m['lakes']}; big = M[::2, ::2]
    for l in m['lakes']:   # each lake is one well-mixed body
        q = (np.abs(lv1-l['level']) < .02) & (d[::2, ::2] > -30); shallow = l['depth'] < 3.5; t = (.55, .15, .75) if shallow else (.02, .0, .0) if l['level'] > 60 else (.10, .05, .05)
        k = ndi.gaussian_filter(q.astype(float), 3.5); k = np.clip(k*1.6, 0, 1)
        for a, v in zip((tan, silt, alg), t): a += (v-a)*k
    s1 = sea[::2, ::2]; k = np.clip(ndi.gaussian_filter(s1.astype(float), 6)*1.5, 0, 1); near = sm(220, 20, ds[::2, ::2])
    tan += (.05*near-tan)*k; silt += (.16*near*near-silt)*k; alg += (0-alg)*k
    u8 = lambda a: (np.clip(a, 0, 1)*255+.5).astype('u1'); put('type.bin', np.stack([u8(tan), u8(silt), u8(alg), u8(ex)], -1)); json.dump(dict(rivers=sum(len(r) for r in m['rivers']), seed=m['seed'], heightMax=m['heightMax']), open(f'{OUT}/water.json', 'w')); log('fields done')
    from PIL import Image; Image.fromarray(np.concatenate([u8(np.stack([tan, silt, alg], -1)), u8(np.stack([cov[::2, ::2], ex*big, np.clip(ds[::2, ::2]/200, 0, 1)], -1))], 1)[::2, ::2]).save(f'{ROOT}/shots/water/_fields.png')

# ---------- tileable textures ----------
def spectral(n, L, amp, seed):
    """periodic real field with amplitude spectrum amp(kx,ky)"""
    r = np.random.default_rng(seed); k = np.fft.fftfreq(n, 1/n)*2*np.pi/L; kx, ky = np.meshgrid(k, k); K = np.hypot(kx, ky); K[0, 0] = 1; a = amp(kx, ky, K); a[0, 0] = 0
    f = np.fft.ifft2(a*np.exp(2j*np.pi*r.random((n, n)))).real; return (f/f.std()).astype(np.float32)
def warp(a, dx, dy): n = a.shape[0]; y, x = np.mgrid[:n, :n]; return ndi.map_coordinates(a, [y+dy, x+dx], order=3, mode='grid-wrap')
def grad(a, tex): return (np.roll(a, -1, 1)-np.roll(a, 1, 1))/(2*tex), (np.roll(a, -1, 0)-np.roll(a, 1, 0))/(2*tex)
def voro(n, k, seed, wx=0, wy=0):
    r = np.random.default_rng(seed); p = r.random((k, 2)); y, x = np.mgrid[:n, :n]/n; d, i = cKDTree(p, boxsize=1.0000001).query(np.stack([(x+wx) % 1, (y+wy) % 1], -1).reshape(-1, 2), k=2); s = 1/k**.5; return (d[:, 0]/s).reshape(n, n), ((d[:, 1]-d[:, 0])/s).reshape(n, n), i[:, 0].reshape(n, n)
def nz(a, lo=1, hi=99): p, q = np.percentile(a, [lo, hi]); return np.clip((a-p)/(q-p), 0, 1)
@njit(cache=True)
def stamp_leaves(n, X, Y, R, A, S, hgt, shd):
    for k in range(X.size):
        r = int(R[k]*1.3)+2; ca, sa = np.cos(A[k]), np.sin(A[k])
        for i in range(-r, r+1):
            for j in range(-r, r+1):
                u, v = (j*ca+i*sa)/(R[k]*1.18), (-j*sa+i*ca)/(R[k]*.92); d = (u*u+v*v)**.5
                if d < 1: a, b = (int(Y[k])+i) % n, (int(X[k])+j) % n; q = 1-d**3; hgt[a, b] = max(hgt[a, b], min(1., q*2.2)); shd[a, b] = S[k]*(1-.35*max(0., 1-abs(v)*7)*(1 if u > 0 else 0))*(.72+.28*q)
def maps():
    n = 512; o = np.zeros((4, n, n, 4), np.float32); enc = lambda sx, sy: np.stack([sx*.5+.5, sy*.5+.5, np.clip(sx*sx+sy*sy, 0, 1)], -1)
    # 0: wind ripples, 2 m tile. broad directional spread around +x, sharpened crests
    L = 2.; am = lambda kx, ky, K: K**-2.15*np.exp(-(K/330)**2)*(1-np.exp(-(K/9)**4))*(.35+np.maximum(kx/K, 0)**2+.35*(ky/K)**2)
    h = spectral(n, L, am, 1); sx, sy = grad(h, L/n); e = np.hypot(sx, sy).std(); h2 = warp(h, -sx/e*1.1, -sy/e*1.1); sx, sy = grad(h2, L/n); q = .26/np.sqrt((sx*sx+sy*sy).mean()); o[0, ..., :3] = enc(np.clip(sx*q, -1, 1), np.clip(sy*q, -1, 1))
    b = np.zeros((n, n), np.float32)   # bubble foam: rafts of bubbles at three sizes
    for k, (c, w) in enumerate(((220, .5), (1500, .8), (9000, 1.))): f1, f2, _ = voro(n, c, 20+k); b = np.maximum(b, w*sm(.42, .06, f2)*(1-.35*sm(0, .5, f1))) if k else w*sm(.36, .05, f2)
    clump = nz(spectral(n, 1, lambda x, y, K: K**-1.6*np.exp(-(K/260)**2), 31)); o[0, ..., 3] = np.clip(.62*clump+.5*b*clump+.12*b, 0, 1)
    # 1: running-water turbulence (x = downstream), 3 m tile: boils, creases, stretched
    L = 3.; am = lambda kx, ky, K: (np.hypot(kx*1.7, ky*.8)+1.5)**-2.0*np.exp(-(K/210)**2)
    a, bb, c = (spectral(n, L, am, s) for s in (41, 42, 43)); f1 = warp(a, bb*9, c*9); r1 = (1-np.abs(np.tanh(f1*1.1)))**2; f2 = warp(spectral(n, L, lambda kx, ky, K: K**-2.2*np.exp(-(K/330)**2)*(1-np.exp(-(K/22)**4)), 44), bb*7, c*7); h = .8*f1+.55*r1+.33*f2; sx, sy = grad(h, L/n); q = .27/np.sqrt((sx*sx+sy*sy).mean()); o[1, ..., :3] = enc(np.clip(sx*q, -1, 1), np.clip(sy*q, -1, 1))
    w1, w2 = (spectral(n, 1, lambda x, y, K: K**-2.4*(K > 5), s)*.055+spectral(n, 1, lambda x, y, K: K**-1.7*(K > 40), s+100)*.007 for s in (51, 52)); _, e1, _ = voro(n, 46, 53, w1, w2); _, e2, _ = voro(n, 260, 54, w1*.8, w2*.8); _, e3, _ = voro(n, 1500, 55, w1*.5, w2*.5)
    lace = np.maximum.reduce([sm(.26, .0, e1), .8*sm(.26, .0, e2)*(.35+.65*clump), .6*sm(.34, .0, e3)*sm(.55, .05, e1)]); o[1, ..., 3] = np.clip(lace*(.55+.6*clump), 0, 1)
    # 2: strands for falling water (y = down), streaks, noise, duckweed
    st = spectral(n, 1, lambda kx, ky, K: (np.abs(kx)+14)**-.85*np.exp(-(ky/26)**2)*np.exp(-(kx/900)**2), 61); st2 = spectral(n, 1, lambda kx, ky, K: (np.abs(kx)+40)**-.6*np.exp(-(ky/70)**2), 62); wob = spectral(n, 1, lambda kx, ky, K: K**-2.2*(K < 90), 63)*5; o[2, ..., 0] = nz(warp(st*.75+st2*.45, wob, 0*wob), 2, 99.3)
    s1 = spectral(n, 1, lambda kx, ky, K: (np.abs(ky)+10)**-1.05*np.exp(-(kx/34)**2)*np.exp(-(ky/500)**2), 64); s1 = warp(s1, 0*wob, wob*2.4); o[2, ..., 1] = np.clip(nz(s1, 30, 99.5)*(.55+.6*b), 0, 1); o[2, ..., 2] = nz(spectral(n, 1, lambda x, y, K: K**-2.0*np.exp(-(K/140)**2), 65), .2, 99.8)
    hg = np.zeros((n, n), np.float32); sh = np.zeros((n, n), np.float32); r = np.random.default_rng(66); k = 14500; ang = r.random(k)*6.283; X = r.random(k)*n; Y = r.random(k)*n; R = r.uniform(2.1, 3.9, k); S = np.clip(r.normal(.62, .17, k), .2, 1)
    for t in range(1, k):                    # plantlets come in groups of two or three
        if r.random() < .6: X[t] = (X[t-1]+np.cos(ang[t-1])*R[t]*1.5) % n; Y[t] = (Y[t-1]+np.sin(ang[t-1])*R[t]*1.5) % n; S[t] = S[t-1]*r.uniform(.9, 1.1); ang[t] = ang[t-1]+r.normal(2.1, .4)
    stamp_leaves(n, X, Y, R, ang, S, hg, sh); o[2, ..., 3] = hg; o[3, ..., 0] = sh
    o[3, ..., 1] = nz(warp(spectral(n, 1, lambda x, y, K: K**-1.75*np.exp(-(K/300)**2), 71), bb*10, c*10)); o[3, ..., 2] = nz(spectral(n, 1, lambda kx, ky, K: (np.abs(kx)+90)**-.4*np.exp(-(ky/60)**2), 72), 1, 99.5); o[3, ..., 3] = nz(spectral(n, 1, lambda x, y, K: K**-1.1*np.exp(-(K/90)**2), 73))
    put('maps.bin', (np.clip(o, 0, 1)*255+.5).astype('u1')); log('maps')
    from PIL import Image; Image.fromarray((np.clip(np.concatenate([np.concatenate([o[k, ..., c] for c in range(4)], 1) for k in range(4)], 0), 0, 1)[::2, ::2]*255).astype('u1')).save(f'{ROOT}/shots/water/_maps.png')

@njit(cache=True)
def splat(dx, dy, n, up_):
    o = np.zeros((n, n), np.float32); N = dx.shape[0]; w = 1/(up_*up_)
    for i in range(N):
        for j in range(N):
            x = (j/up_+dx[i, j]) % n; y = (i/up_+dy[i, j]) % n; a, b = int(y), int(x); fy, fx = y-a, x-b; a %= n; b %= n; c, d = (a+1) % n, (b+1) % n
            o[a, b] += w*(1-fx)*(1-fy); o[a, d] += w*fx*(1-fy); o[c, b] += w*(1-fx)*fy; o[c, d] += w*fx*fy
    return o
def caustics():
    n, up_, FR, T, L = 256, 5, 32, 5.2, 2.6; N = n*up_; r = np.random.default_rng(8); k = np.fft.fftfreq(n, 1/n)*2*np.pi/L; kx, ky = np.meshgrid(k, k); K = np.hypot(kx, ky); K[0, 0] = 1
    A = K**-2.3*np.exp(-(K/26)**2)*(1-np.exp(-(K/3.5)**4)); A[0, 0] = 0; ph = np.exp(2j*np.pi*r.random((n, n))); dw = 2*np.pi/T; w = np.round(.62*np.sqrt(9.81*K)/dw)*dw; sg = np.where(r.random((n, n)) < .75, 1, -1); out = np.zeros((FR, n, n), np.float32); sc = None
    for f in range(FR):
        S = A*ph*np.exp(-1j*w*sg*f*T/FR); g = [np.fft.ifft2(1j*q*S).real for q in (kx, ky)]
        if sc is None: lap = np.fft.ifft2(-K*K*S).real; sc = 1.15/lap.std()*(n/L)
        gx, gy = (ndi.zoom(np.pad(q, 2, mode='wrap'), up_, order=1, grid_mode=True, mode='nearest')[2*up_:-2*up_, 2*up_:-2*up_].astype(np.float32)*sc for q in g); out[f] = ndi.gaussian_filter(splat(gx, gy, n, up_), .55, mode='wrap')
    out /= out.mean(); log('caustic max', out.max(), 'p99', np.percentile(out, 99)); e = np.sqrt(np.clip(out/8, 0, 1)); put('caustics.bin', (e.reshape(8, 4, n, n).transpose(0, 2, 3, 1)*255+.5).astype('u1'))
    from PIL import Image; Image.fromarray((np.concatenate([np.tile(e[0], (1, 2)), np.tile(e[3], (1, 2))], 0)*255).astype('u1')).save(f'{ROOT}/shots/water/_caustics.png')
a = sys.argv[1] if len(sys.argv) > 1 else 'all'
for k in ('fields', 'maps', 'caustics'):
    if a in (k, 'all'): globals()[k]()
