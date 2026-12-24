"""Tileable bark synthesis: height fields -> albedo / normal / ORM(height in B). python tools/flora/bark.py [names]
Normal green points along +v (image down) so derivative-tangent shaders need normalScale (1,1)."""
import numpy as np, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from core import OUT, ROOT, nrm, smooth, lerp
import raster as R
from scipy import ndimage as nd
N = 1024
Y, X = np.mgrid[0:N, 0:N] / N
def pn(fx, fy, seed, oct=5, gain=.5, ridge=False):
    """periodic gradient-ish noise 0..1: random lattice + cubic interpolation, fx,fy lattice cells"""
    s = np.zeros((N, N)); a = 1.; t = 0
    for o in range(oct):
        gx, gy = int(round(fx * 2 ** o)), int(round(fy * 2 ** o))
        if gx > N // 2 or gy > N // 2: break
        r = np.random.default_rng(seed * 101 + o); L = r.random((gy, gx)); y = np.arange(N) / N * gy; x = np.arange(N) / N * gx; v = nd.map_coordinates(L, np.meshgrid(y, x, indexing='ij'), order=3, mode='grid-wrap'); v = np.abs(v * 2 - 1) if ridge else v; s += a * v; t += a; a *= gain
    s /= t; return np.clip((s - s.min()) / (s.max() - s.min()), 0, 1)
def warp(H, dx, dy): return nd.map_coordinates(H, [(Y * N + dy * N), (X * N + dx * N)], order=1, mode='grid-wrap')
def worley(nx, ny, seed, jit=.85, sx=1., sy=1., wx=0, wy=0):
    """periodic cellular: F1, F2-F1, cell id random. metric stretched by sx,sy"""
    r = np.random.default_rng(seed); jx, jy, idr = r.random((ny, nx)), r.random((ny, nx)), r.random((ny, nx)); x, y = (X + wx) * nx, (Y + wy) * ny; cx, cy = np.floor(x).astype(int), np.floor(y).astype(int); f1 = np.full((N, N), 9.); f2 = f1.copy(); cid = np.zeros((N, N)); dx1 = np.zeros((N, N)); dy1 = np.zeros((N, N))
    for j in range(-2, 3):
        for i in range(-2, 3):
            a, b = (cy + j) % ny, (cx + i) % nx; px = cx + i + .5 + (jx[a, b] - .5) * jit; py = cy + j + .5 + (jy[a, b] - .5) * jit; d = np.hypot((x - px) * sx, (y - py) * sy); m = d < f1; f2 = np.where(m, f1, np.minimum(f2, d)); f1 = np.where(m, d, f1); cid = np.where(m, idr[a, b], cid); dx1 = np.where(m, x - px, dx1); dy1 = np.where(m, y - py, dy1)
    return f1, f2 - f1, cid, dx1, dy1
bl = lambda a, s: nd.gaussian_filter(a, s, mode='wrap')
C = lambda *a: np.array(a, float)
mixc = lambda a, b, t: a + (b - a) * np.clip(t, 0, 1)[..., None]
def finish(name, H, rgb, rough, amp, aow=(3, 10, 28), aok=1.6, extra_ao=1.):
    H = H.astype(np.float64); gx = (np.roll(H, -1, 1) - np.roll(H, 1, 1)) * .5 * N; gy = (np.roll(H, -1, 0) - np.roll(H, 1, 0)) * .5 * N; n = nrm(np.stack([-gx * amp, -gy * amp, np.ones_like(H)], -1)); ao = np.ones_like(H)
    for s in aow: ao *= 1 - np.clip((bl(H, s) - H) * aok, 0, .75)
    ao = np.clip(ao * extra_ao, .12, 1); rgb = rgb * (.55 + .45 * ao)[..., None]; from PIL import Image; sv = lambda a, f, q: Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)).save(f'{OUT}/bark_{name}_{f}.webp', quality=q, method=4)
    sv(R.to_srgb(rgb), 'albedo', 88); sv(n * .5 + .5, 'normal', 90); sv(np.stack([ao, np.clip(rough, 0, 1), np.clip(H, 0, 1)], -1), 'orm', 84); print(name, 'albedo mean', rgb.mean((0, 1)).round(3), 'rough', round(float(np.mean(rough)), 2)); return rgb, n, ao
def lichen(rgb, seed, amt, col=C(.20, .22, .165), f=6):
    n = pn(f, f, seed, 5, .55); d = pn(40, 40, seed + 1, 3); m = smooth(1 - amt, 1 - amt + .14, n) * (.45 + .55 * d); return mixc(rgb, col, m * .75), m
def moss_on(rgb, H, seed, amt, col=C(.036, .056, .014)):
    n = pn(4, 4, seed, 6, .55); m = smooth(.55 - amt, .85 - amt, n * .7 + (1 - H) * .3); f = pn(90, 90, seed + 3, 3); return mixc(rgb, col * (1), m * .85) * lerp(1, .55 + .9 * f, m)[..., None], m, f
def kapok():
    w = pn(3, 2, 1, 4); f = pn(10, 2, 2, 5, .5, True); H = 1 - smooth(.0, .34, warp(f, (w - .5) * .10, 0)); fur = H.copy(); H = 1 - H; H = H * .7 + .3 * pn(26, 7, 3, 5); H -= .10 * smooth(.62, .8, pn(9, 60, 4, 3)) ; g = pn(5, 3, 6, 5); c = mixc(C(.125, .108, .088), C(.235, .215, .185), g); c = mixc(c, C(.045, .034, .026), fur * .9); c *= (.72 + .5 * pn(50, 30, 7, 4))[..., None]; c, m = lichen(c, 8, .36); c, m2 = lichen(c, 18, .26, C(.105, .125, .085), 4); return finish('kapok', H, c, .84 + .1 * fur, .030)
def fig():
    b = pn(3, 3, 11, 5); hr = pn(3, 46, 12, 4, .6); wr = pn(2, 14, 13, 4); H = .5 + .28 * (b - .5) + .16 * (hr - .5) + .14 * (wr - .5); p = worley(26, 40, 14, .95); l = smooth(.30, .12, p[0]) * (p[2] > .62); H = H + .13 * l; c = mixc(C(.150, .128, .100), C(.255, .232, .195), pn(4, 5, 15, 5)); c = mixc(c, C(.085, .066, .048), l * .7); c *= (.8 + .35 * hr)[..., None]; c, _ = lichen(c, 16, .40, C(.27, .28, .23), 5); c, _ = lichen(c, 17, .30, C(.085, .105, .062), 3); return finish('fig', H, c, .66 + .2 * b, .022)
def araucaria():
    wx, wy = (pn(6, 6, 21, 5) - .5) * .13, (pn(6, 6, 22, 5) - .5) * .10; f1, e, cid, dx, dy = worley(6, 15, 23, .9, 1., .75, wx, wy); f1b, e2, cid2, _, _ = worley(15, 34, 27, .9, 1., .8, wx * 1.3, wy * 1.3); gate = .35 + .65 * pn(5, 5, 28, 4); crack = np.maximum((1 - smooth(.0, .13, e)) * gate, .5 * (1 - smooth(.0, .16, e2)) * smooth(.4, .7, pn(4, 6, 29, 4))); pl = pn(20, 30, 24, 5); H = (1 - crack) * (.62 + .25 * cid + .18 * pl + .12 * dy) ; H = np.clip(H, 0, 1); lay = np.abs(np.modf((H * 5))[0] - .5) * .08; H = H * .92 + lay; c = mixc(C(.105, .080, .062), C(.215, .185, .155), cid * .6 + pl * .4); c = mixc(c, C(.030, .020, .015), crack); c *= (.75 + .45 * pn(60, 60, 25, 3))[..., None]; c, _ = lichen(c, 26, .33, C(.22, .235, .19), 7); return finish('araucaria', H, c, .85 + .08 * crack, .040)
def treefern():
    H = np.zeros((N, N)); col = pn(6, 3, 31, 4)
    for k, (fx, fy) in enumerate(((34, 3), (56, 5), (84, 8))): n = pn(fx, fy, 33 + k, 3, .6, True); wq = (pn(6, 5, 36 + k, 4) - .5) * (.11 - .02 * k); H = np.maximum(H, (1 - smooth(0, .38, warp(n, wq, 0))) * (1 - .16 * k))
    wx, wy = (pn(7, 7, 38, 4) - .5) * .05, (pn(7, 7, 39, 4) - .5) * .06; f1, e, cid, dx, dy = worley(4, 5, 37, .7, 1.25, .8, wx, wy); on = cid > .42; sc = smooth(.34, .22, f1) * on; ring = np.exp(-((f1 - .31) / .06) ** 2) * on; H = H * (1 - .8 * sc) * .85 + ring * .28 * (.6 + .6 * pn(30, 30, 40, 3)) + sc * (.10 + .2 * pn(24, 24, 41, 3)); H = np.clip(H, 0, 1); c = mixc(C(.013, .009, .007), C(.080, .050, .032), H * .85 + col * .35 - .15); c = mixc(c, C(.085, .060, .040), sc * .55); c, _ = lichen(c, 42, .24, C(.045, .06, .022), 5); return finish('treefern', H, c, .93 + 0 * H, .034, aok=1.9)
def redwood():
    w = pn(3, 2, 41, 4); st = pn(9, 1, 42, 4, .55, True); fur = 1 - smooth(0, .30, warp(st, (w - .5) * .09, 0)); fib = pn(80, 5, 43, 4, .6); fib2 = pn(30, 3, 44, 4); H = (1 - fur) * (.55 + .28 * fib2 + .22 * fib); c = mixc(C(.090, .048, .030), C(.215, .130, .088), fib2 * .7 + fib * .3); c = mixc(c, C(.022, .013, .010), fur); c = mixc(c, C(.205, .175, .150), smooth(.58, .8, pn(7, 2, 45, 5)) * .55); return finish('redwood', H, c, .90 + 0 * H, .036)
def ridged():
    """generic deciduous / ginkgo: interlaced diamond ridges"""
    a = (pn(4, 3, 51, 4) - .5) * .12; n1 = pn(8, 3, 52, 4, .5, True); n2 = pn(12, 4, 53, 4, .5, True); fur = 1 - smooth(0, .30, warp(np.minimum(n1, n2 * 1.15), a, a * .3)); H = (1 - fur) * (.65 + .35 * pn(30, 16, 54, 5)); c = mixc(C(.082, .068, .052), C(.185, .165, .135), pn(18, 9, 55, 5)); c = mixc(c, C(.026, .020, .015), fur); c, _ = lichen(c, 56, .34, C(.19, .205, .16), 6); c, _ = lichen(c, 57, .28, C(.055, .075, .032), 3); return finish('ridged', H, c, .88 + 0 * H, .036)
def palm():
    """cycad / palm: spiral of old leaf bases"""
    k = 5; m = 8; H = np.zeros((N, N)); idc = np.zeros((N, N)); scar = np.zeros((N, N)); wx, wy = (pn(7, 7, 61, 4) - .5) * .06, (pn(7, 7, 64, 4) - .5) * .06
    for ro in range(-1, 2 * m + 2):
        for co in range(-1, k + 1):
            cx = (co + (ro % 2) * .5 + .5) / k; cy = (ro + .5) / (2 * m); r = np.random.default_rng((ro % (2 * m)) * 31 + co % k); j = r.random(4); x = ((X + wx - cx + .5) % 1 - .5) * k * 2 / (1.0 + .22 * j[0]); y = ((Y + wy - cy + .5) % 1 - .5) * m * 2 / (1.05 + .3 * j[1])
            d = np.abs(x) ** 1.25 + np.abs(y) ** 1.15; h = np.clip(1.06 - d, 0, 1) ** .55 * (.62 + .45 * j[2]) * (1 - .30 * np.clip(y + .3, 0, 1)); t = h > H; H = np.where(t, h, H); idc = np.where(t, j[3], idc); scar = np.where(t, smooth(.42, .22, np.hypot(x * .9, (y + .12) * 1.7)), scar)
    fb = pn(90, 34, 62, 3, .6); H = np.clip(H * .82 + .20 * fb - .10 * scar, 0, 1); c = mixc(C(.022, .015, .011), C(.150, .112, .078), H * .8 + .35 * idc - .15); c = mixc(c, C(.060, .044, .032), scar * .7); c *= (.62 + .7 * fb)[..., None]; c, _ = lichen(c, 63, .28, C(.075, .09, .05), 4); return finish('palm', H, c, .9 + 0 * H, .040)
def rotten():
    """mossy decayed log: cracked soft wood with moss cushions"""
    cr = 1 - smooth(0, .22, warp(pn(5, 14, 71, 4, .5, True), (pn(4, 4, 72, 4) - .5) * .05, 0)); fib = pn(12, 80, 73, 4, .6); H = .30 + .22 * fib - .28 * cr; n = pn(3, 3, 74, 6, .52); tf = pn(110, 110, 75, 3, .65); cu = pn(16, 16, 76, 4); m = smooth(.38, .66, n + .22 * (tf - .5) + .30 * (cu - .5) - .12 * cr); H = H * (1 - m) + m * (.45 + .35 * cu + .25 * tf); c = mixc(C(.040, .026, .017), C(.125, .085, .055), fib); c = mixc(c, C(.014, .010, .008), cr); mc = mixc(C(.012, .020, .006), C(.050, .064, .018), tf * .65 + cu * .45 - .1); c = mixc(c, mc, m); return finish('rotten', np.clip(H, 0, 1), c, .92 + 0 * H, .032)
def moss():
    tf = pn(120, 120, 81, 3, .7); cu = pn(12, 12, 82, 5, .5); st = pn(60, 60, 83, 3, .6, True); H = np.clip(.42 * cu + .40 * tf + .2 * (1 - st), 0, 1); c = mixc(C(.012, .020, .006), C(.054, .069, .019), tf * .6 + cu * .5 - .08); c = mixc(c, C(.066, .054, .024), smooth(.68, .85, pn(9, 9, 84, 5)) * .5); return finish('moss', H, c, .95 + 0 * H, .030)
def deadwood():
    """bleached silver snag wood, twisted grain with checks"""
    w = (pn(3, 2, 91, 4) - .5) * .10; g = warp(pn(70, 3, 92, 4, .6), w, 0); ck = 1 - smooth(0, .12, warp(pn(12, 1, 93, 4, .5, True), w, 0)); kn = worley(3, 4, 94, .9); k = np.exp(-(kn[0] / .10) ** 2) * (kn[2] > .6); H = np.clip(.45 + .35 * g - .5 * ck - .3 * k, 0, 1); c = mixc(C(.085, .074, .062), C(.215, .198, .172), g * .8 + .2 * pn(4, 3, 95, 4)); c = mixc(c, C(.028, .021, .016), ck + k * .7); c = mixc(c, C(.105, .070, .045), smooth(.55, .8, pn(4, 3, 96, 5)) * .5); return finish('deadwood', H, c, .82 + 0 * H, .024)
def greenstem():
    """horsetail / calamites / young green stems: ribs with node rings"""
    rb = .5 + .5 * np.cos(X * 2 * np.pi * 14); nd_ = np.abs(np.modf(Y * 2 + .5)[0] - .5) * 2; ring = smooth(.12, .02, nd_); sh = smooth(.22, .06, nd_) * (Y * 0 + 1); H = np.clip(.45 * rb + .4 * ring + .1 * pn(40, 40, 97, 3), 0, 1); c = mixc(C(.030, .046, .020), C(.075, .098, .044), rb * .7 + .3 * pn(5, 6, 98, 4)); c = mixc(c, C(.040, .028, .018), sh * .8); c = mixc(c, C(.15, .125, .08), ring * smooth(.4, .7, pn(30, 4, 99, 2)) * .5); return finish('greenstem', H, c, .55 + .2 * ring, .020)
ORDER = ['kapok', 'fig', 'araucaria', 'treefern', 'redwood', 'ridged', 'palm', 'rotten', 'moss', 'deadwood', 'greenstem']; TILE = {'kapok': 2.2, 'fig': 2.0, 'araucaria': 1.4, 'treefern': .55, 'redwood': 1.6, 'ridged': 1.2, 'palm': .9, 'rotten': 1.2, 'moss': 1.0, 'deadwood': 1.0, 'greenstem': .30}
if __name__ == '__main__':
    from PIL import Image
    for k in (sys.argv[1:] or ORDER): globals()[k]()
    L = []
    for k in ORDER:
        try: a, n, o = (np.asarray(Image.open(f'{OUT}/bark_{k}_{f}.webp').convert('RGB')).astype(np.float32) / 255 for f in ('albedo', 'normal', 'orm'))
        except FileNotFoundError: continue
        n = n * 2 - 1; l = nrm(np.array([-.6, -.35, .72])); im = R.to_lin(a) * (np.clip((n * l).sum(-1), 0, 1)[..., None] * 5 + .8 * o[..., :1]); im = R.to_srgb(im / (1 + .3 * im)); im = np.tile(im, (1, 1, 1)); L.append(Image.fromarray((im * 255).clip(0, 255).astype(np.uint8)).resize((512, 512), Image.LANCZOS))
    S = Image.new('RGB', (512 * 4, 512 * 3)); [S.paste(i, (j % 4 * 512, j // 4 * 512)) for j, i in enumerate(L)]; S.save(f'{ROOT}/shots/flora/barks.jpg', quality=88)
