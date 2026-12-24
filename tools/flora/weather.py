"""Ages the big smooth leaves of the fern atlas: insect holes, browned edges, blotches, stronger veins, uneven gloss. numpy only.
usage: weather.py [--write]   (reads the pristine copies in .cache/leaf0, writes a preview or the atlas)"""
import sys, os, shutil
import numpy as np
from PIL import Image
from scipy import ndimage as nd
D, O = 'assets/flora/', '.cache/leaf0/'; os.makedirs(O, exist_ok=True)
for k in ('albedo', 'normal', 'orm'):
    f = f'leaf_ferns_{k}.webp'
    if not os.path.exists(O + f): shutil.copy(D + f, O + f)
A = np.asarray(Image.open(O + 'leaf_ferns_albedo.webp').convert('RGBA')).astype(np.float32) / 255
N = np.asarray(Image.open(O + 'leaf_ferns_normal.webp').convert('RGB')).astype(np.float32) / 255
M = np.asarray(Image.open(O + 'leaf_ferns_orm.webp').convert('RGB')).astype(np.float32) / 255
A, N, M = A.copy(), N.copy(), M.copy(); rs = np.random.RandomState(7); S = A.shape[0]; q = S // N.shape[0]
def noise(h, w, s):
    n = nd.gaussian_filter(rs.randn(h, w).astype(np.float32), s); n -= n.min(); r = np.argsort(np.argsort(n[::4, ::4].ravel())); return np.interp(n, np.sort(n[::4, ::4].ravel()), np.linspace(0, 1, r.size)).astype(np.float32)
ss = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
for (x, y, w, h, holes) in [(1568, 0, 480, 470, .985), (1568, 510, 480, 440, .994), (1568, 960, 480, 480, .98)]:
    a = A[y:y+h, x:x+w]; al = a[..., 3]; rgb = a[..., :3]; dist = nd.distance_transform_edt(al > .5)
    n1, n2, n3, n4 = noise(h, w, 26), noise(h, w, 7), noise(h, w, 2.2), noise(h, w, 45)
    # veins: exaggerate the painted relief at two scales
    lum = rgb.mean(2); d = (lum - nd.gaussian_filter(lum, 5)) * 2.6 + (lum - nd.gaussian_filter(lum, 16)) * 1.4; rgb = np.clip(rgb * (1 + np.clip(d / (lum + .04), -.45, .8)[..., None]), 0, 1)
    rgb = rgb * (.72 + .56 * n1)[..., None]
    yel = ss(.70, .95, n4 * .6 + n2 * .4)[..., None]; rgb = rgb * (1 - yel * .75) + rgb.mean(2, keepdims=True) * np.array([2.0, 1.65, .5]) * yel * .75
    spot = ss(.9, .97, n3)[..., None] * ss(.45, .7, n1)[..., None]; rgb = rgb * (1 - .6 * spot)
    hf = n2 * .55 + n1 * .45; thr = np.quantile(hf[al > .5], holes); hole = hf > thr; rim = nd.distance_transform_edt(~hole)
    e = np.minimum(dist * (.35 + 1.9 * n1), rim * 1.3 + 0); br = (1 - ss(1, 9 if y != 510 else 4, e))[..., None]; rgb = rgb * (1 - br) + np.array([.21, .125, .05]) * (.6 + .8 * n3)[..., None] * br
    bite = (dist < 34 * ss(.80, 1., n2)) & (n1 > .35); al = np.where(hole | bite, 0, al); a[..., :3] = np.clip(rgb, 0, 1); a[..., 3] = al
    def cut(T):
        k = S // T.shape[0]; v = T[y // k:(y + h) // k, x // k:(x + w) // k]; return v, lambda t: t[::k, ::k][:v.shape[0], :v.shape[1]]
    nn, f = cut(N); nn[..., :2] = np.clip(.5 + (nn[..., :2] - .5) * 1.9, 0, 1)
    m, f = cut(M); m[..., 1] = np.clip(m[..., 1] * .82 + .34 * (f(n2) - .4) + .25 * f(br[..., 0]), .3, 1); m[..., 2] *= 1 - .7 * f(br[..., 0])
P = Image.fromarray((A * 255 + .5).astype(np.uint8), 'RGBA'); b = Image.new('RGB', (480, 1440), (150, 150, 160)); c = P.crop((1568, 0, 2048, 1440)); b.paste(c.convert('RGB'), (0, 0), c.split()[3]); b.save('shots/veg/_w.png')
if '--write' in sys.argv:
    P.save(D + 'leaf_ferns_albedo.webp', quality=93, exact=True); Image.fromarray((N * 255 + .5).astype(np.uint8)).save(D + 'leaf_ferns_normal.webp', quality=94); Image.fromarray((M * 255 + .5).astype(np.uint8)).save(D + 'leaf_ferns_orm.webp', quality=92)
