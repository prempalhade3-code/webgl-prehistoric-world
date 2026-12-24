#!/usr/bin/env python3
"""Bakes assets/ground/<layer>_a.webp (sRGB albedo + height in alpha) and <layer>_n.webp (normal.xy, roughness, AO), 1024 px, seamless.
  .cache/venv/bin/python tools/ground_bake.py litter mud ...     (no argument = all)      previews: shots/terrain/g_<layer>.jpg
Every layer is a real scattered scene (leaf, twig, stone, blade meshes by formula) z-buffered at 2048 with toroidal wrap; see tools/ground_lib.py."""
import sys, os, json, time, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ground_lib import *
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); OUT = f'{ROOT}/assets/ground'
_N = None
def NN():
    global _N
    if _N is None: _N = noise(24, 5, 6, .62); _N = (_N/np.abs(_N).max()).astype(np.float32)
    return _N
BROWN = [(.150, .082, .040, 5), (.205, .122, .062, 5), (.098, .053, .028, 5), (.265, .180, .100, 2.2), (.060, .034, .021, 4), (.31, .235, .140, .8), (.22, .145, .040, .7), (.150, .052, .026, .6), (.16, .125, .085, 2)]
SOIL = col(.045, .030, .019)
def L_leaves(r, n, S, ln=(.05, .13), ar=(.17, .30), P=BROWN, dark=(1, 1), lift=0., qt=.62, curl=1., holes=.10, tilt=.16, vein=(1.1, 1.45), rough=.66, x=None, y=None, ang=None, sb=(1.0, 1.9)):
    L = np.zeros((n, 32), np.float32); l = np.exp(r.uniform(np.log(ln[0]), np.log(ln[1]), n)); L[:, 0] = r.random(n)*S if x is None else x; L[:, 1] = r.random(n)*S if y is None else y; L[:, 2] = r.random(n)*6.2832 if ang is None else ang
    L[:, 3] = l; L[:, 4] = l*r.uniform(*ar, n); L[:, 5] = r.uniform(.5, 1.05, n); L[:, 6] = r.uniform(*sb, n); L[:, 7] = r.normal(0, .09, n); L[:, 8] = r.normal(.05, .28, n)*curl; L[:, 9] = r.normal(0, .07, n)*curl; L[:, 10] = r.normal(0, tilt, n); L[:, 11] = r.normal(0, tilt, n); L[:, 12] = r.normal(0, .10, n)*curl
    L[:, 13] = r.uniform(7, 15, n); L[:, 14] = lift; L[:, 15] = qt; c = pal(r, P, n); k = np.linspace(dark[0], dark[1], n)[:, None]; c = c*k; L[:, 16:19] = c; L[:, 19:22] = np.clip(c*r.uniform(.42, .9, (n, 1))*(1+r.normal(0, .07, (n, 3))), .008, 1); L[:, 22:25] = np.clip(c*r.uniform(*vein, (n, 1))+.008, 0, .5)
    L[:, 25] = rough+r.normal(0, .07, n); L[:, 26] = r.uniform(.2, .9, n); L[:, 27] = np.where(r.random(n) < .35, holes*r.uniform(.4, 2.4, n), 0); L[:, 28] = r.random(n); L[:, 29] = np.where(r.random(n) < .3, .10, .03); L[:, 30] = r.normal(.06, .14, n)*curl; return L
def L_strokes(r, n, S, ln, rad, c0, c1, qt=.8, arch=0., taper=.5, curve=.5, rough=.8, bark=.3, wob=.5, flat=0., x=None, y=None, ang=None):
    L = np.zeros((n, 20), np.float32); L[:, 0] = r.random(n)*S if x is None else x; L[:, 1] = r.random(n)*S if y is None else y; L[:, 2] = r.random(n)*6.2832 if ang is None else ang; L[:, 3] = r.uniform(*ln, n); L[:, 4] = np.exp(r.uniform(np.log(rad[0]), np.log(rad[1]), n)); L[:, 5] = r.normal(0, curve, n); L[:, 6] = qt; L[:, 7] = arch if np.isscalar(arch) else r.uniform(*arch, n); L[:, 8] = taper
    k = r.uniform(.6, 1.25, (n, 1)); L[:, 9:12] = pal(r, c0, n)*k; L[:, 12:15] = pal(r, c1, n)*k; L[:, 15] = rough; L[:, 16] = bark; L[:, 17] = r.random(n); L[:, 18] = wob; L[:, 19] = flat; return L
def L_stones(r, n, S, rad, P, c=(.45, .85), sq=(2.0, 3.0), bump=.12, qt=.5, sink=.25, rough=.75, facet=0, P2=None, el=(.62, 1.), x=None, y=None, sort=True, power=1.):
    L = np.zeros((n, 20), np.float32); a = np.exp(np.log(rad[0])+(np.log(rad[1])-np.log(rad[0]))*r.random(n)**power); a = np.sort(a)[::-1] if sort else a; L[:, 0] = r.random(n)*S if x is None else x; L[:, 1] = r.random(n)*S if y is None else y; L[:, 2] = a; L[:, 3] = a*r.uniform(*el, n); L[:, 4] = a*r.uniform(*c, n); L[:, 5] = r.random(n)*6.2832; L[:, 6] = r.uniform(*sq, n); L[:, 7] = bump; L[:, 8] = qt; L[:, 9] = sink
    q = pal(r, P, n, .14); L[:, 10:13] = q; L[:, 13:16] = np.clip(q*r.uniform(1.25, 1.7, (n, 1)) if P2 is None else pal(r, P2, n), 0, .8); L[:, 16] = r.choice([0, 1, 2, 3], n, p=[.2, .35, .17, .28]); L[:, 17] = rough+r.normal(0, .06, n); L[:, 18] = r.random(n); L[:, 19] = facet; return L
def draw(t, kind, L, r=None):
    if kind == 'leaf': leaves(t.Z, t.C, t.G, NN(), t.S, L)
    elif kind == 'stroke': strokes(t.Z, t.C, t.G, NN(), t.S, L)
    else: F = np.random.default_rng(int(L[0, 18]*1e6)).random((4096, 6)).astype(np.float32); F[:, :2] = F[:, :2]*2-1; F[:, 3] = .62+.75*F[:, 3]; stones(t.Z, t.C, t.G, NN(), t.S, L, F)
def soil(t, r, c=SOIL, amp=.02, crumb=6000, cr=(.0022, .008), seed=1):
    n = noise(3, seed, 7, .5); f = noise(90, seed+1, 4, .7); t.Z[:] = n*amp+f*.0016; t.C[:] = c*(1+.35*n+.45*f)[..., None]; t.G[:] = .92
    P = [(*(c*k), w) for k, w in ((1., 4), (1.5, 2), (.65, 4), (2.4, .5))]; draw(t, 'stone', L_stones(r, crumb, t.S, cr, P, bump=.3, qt=.5, sink=.3, rough=.92, power=1.8))
def dust(t, c, k, seed=3, hi=.012):
    """fine soil settles in the low places"""
    lo = ndi.gaussian_filter(t.Z, 24, mode='wrap'); d = np.clip((lo-t.Z)/hi+.15, 0, 1)*k*np.clip(.7+noise(20, seed, 5, .6)*1.4, 0, 1); t.C[:] = t.C*(1-d[..., None])+col(*c)*(1+.3*noise(120, seed+2, 3, .7))[..., None]*d[..., None]; t.G[:] = np.maximum(t.G, .9*d)

def litter():
    r = np.random.default_rng(11); t = Tile(2.4); S = t.S; soil(t, r, amp=.035)
    draw(t, 'stroke', L_strokes(r, 7, S, (1.0, 2.2), (.012, .026), [(.105, .078, .055, 1), (.075, .058, .042, 1)], [(.062, .05, .036, 1)], qt=.32, taper=.45, curve=1.1, bark=.35, wob=1.1))
    draw(t, 'leaf', L_leaves(r, 2600, S, (.02, .07), dark=(.30, .5), qt=.5, holes=.2)); draw(t, 'leaf', L_leaves(r, 2300, S, (.05, .13), dark=(.42, .8), holes=.16))
    draw(t, 'stroke', L_strokes(r, 420, S, (.03, .16), (.0009, .0028), [(.13, .09, .058, 2), (.07, .05, .034, 2), (.22, .17, .11, 1)], [(.08, .055, .036, 1)], qt=.72, bark=.25)); draw(t, 'leaf', L_leaves(r, 1500, S, (.055, .155), dark=(.7, 1.05), qt=.66))
    draw(t, 'stroke', L_strokes(r, 60, S, (.10, .42), (.0026, .0068), [(.115, .085, .06, 2), (.075, .058, .044, 2), (.19, .155, .115, 1)], [(.07, .052, .038, 1)], qt=.78, bark=.4, wob=.9))
    draw(t, 'leaf', L_leaves(r, 520, S, (.06, .17), dark=(.95, 1.2), qt=.74, curl=1.5, tilt=.2)); g = [(.050, .085, .022, 3), (.085, .105, .028, 1), (.034, .060, .018, 2)]
    for k in range(26):    # seedlings
        x, y = r.random(2)*S; m = r.integers(3, 7); a = r.random()*6.28+np.arange(m)*6.28/m; l = r.uniform(.022, .05); draw(t, 'leaf', L_leaves(r, m, S, (l*.8, l*1.2), (.2, .32), g, qt=.96, lift=.008, holes=0, vein=(1.5, 1.8), rough=.5, x=x+np.cos(a)*l*.55, y=y+np.sin(a)*l*.55, ang=a))
    draw(t, 'stone', L_stones(r, 60, S, (.004, .012), [(.12, .07, .035, 2), (.05, .032, .02, 2), (.2, .13, .06, 1)], c=(.7, .95), bump=.05, qt=.7, sink=.1, rough=.55)); dust(t, (.040, .028, .018), .55); return finish('litter', t, OUT)
def mud():
    r = np.random.default_rng(21); t = Tile(3.0); S = t.S; n = noise(2, 31, 8, .52); f = noise(64, 32, 5, .66); rd = noise(9, 36, 4, .5, ridged=True); t.Z[:] = n*.045+f*.0022+rd*.006
    X = _g(S); xx, yy = X
    def press(cx, cy, ang, rx, ry, dep, rim=.35):
        dx = (xx-cx+S*1.5) % S-S/2; dy = (yy-cy+S*1.5) % S-S/2; u = (dx*np.cos(ang)+dy*np.sin(ang))/rx; v = (-dx*np.sin(ang)+dy*np.cos(ang))/ry; q = np.sqrt(u*u+v*v)*(1+.12*f); return -dep*sm(1.0, .62, q)+dep*rim*np.exp(-((q-1.16)/.16)**2)
    for k in range(6):    # tridactyl tracks, two walkers and strays
        a = .5+r.normal(0, .15) if k < 5 else r.random()*6.28; cx, cy = ((.3+k*.52, .5+k*.30+(k % 2)*.22) if k < 5 else r.random(2)*S); s = r.uniform(.8, 1.15) if k < 5 else r.uniform(.45, .8); d = .016*s; o = press(cx, cy, a, .050*s, .042*s, d)
        for th in (-.52, 0, .52): L = (.105 if th == 0 else .085)*s; o = np.minimum(o, press(cx+np.cos(a+th)*L, cy+np.sin(a+th)*L, a+th, .072*s, .019*s, d*1.1, .2)) if True else o
        t.Z += o
    F1, F2, ID, P = worley(60, 60, 33, f*3, n*3); pits = sm(.42, .12, F1)*(r.random(3600)[ID] > .45); t.Z -= pits*.0016; F1, F2, ID, P = worley(9, 9, 35, n*60+f*10, rd*22); ck = sm(.055, .0, F2-F1)*sm(.05, .35, noise(3, 38, 4)); t.Z -= ck*.007
    w = sm(.012, -.02, t.Z-ndi.gaussian_filter(t.Z, 140, mode='wrap')); c = mix(col(.076, .056, .037), col(.043, .032, .021), w[..., None])*(1+.22*f+.16*n)[..., None]; t.C[:] = c*(1-.4*ck[..., None]); t.G[:] = mix(.62, .30, w)+.10*f
    draw(t, 'stone', L_stones(r, 900, S, (.002, .012), [(.10, .085, .065, 3), (.06, .05, .04, 2), (.18, .16, .13, 1)], qt=.3, sink=.5, rough=.5, power=2.2)); draw(t, 'leaf', L_leaves(r, 90, S, (.04, .11), dark=(.4, .62), qt=.30, curl=.5, tilt=.05, rough=.45)); draw(t, 'stroke', L_strokes(r, 90, S, (.03, .22), (.001, .004), [(.08, .06, .042, 1)], [(.05, .038, .028, 1)], qt=.42, rough=.55)); return finish('mud', t, OUT)
def _g(S): c = (np.arange(R, dtype=np.float32)+.5)*S/R; return np.meshgrid(c, c)
def moss():
    r = np.random.default_rng(31); t = Tile(2.0); S = t.S; soil(t, r, amp=.03); n = noise(4, 41, 6, .55); cu = noise(13, 42, 4, .5, ridged=False); F1, F2, ID, P = worley(16, 16, 43, n*40, cu*40); hump = np.sqrt(np.clip(1-(F1/.85)**2, 0, 1)); cover = sm(-.32, -.12, n+.25*cu); t.Z += cover*(hump*.022+.012+cu*.007); t.C[:] = t.C*(1-cover[..., None])+col(.030, .042, .010)*(1+.4*cu)[..., None]*cover[..., None]
    draw(t, 'leaf', L_leaves(r, 240, S, (.04, .11), dark=(.5, .9), qt=.5)); M = [(.052, .070, .018, 4), (.076, .092, .025, 3), (.036, .049, .014, 4), (.108, .114, .036, 1), (.095, .080, .030, .9)]
    for ps in range(3):   # shoots: little stars of 5 leaflets
        k = 9500; x, y = r.random(k)*S, r.random(k)*S; m = cover[(y*t.px).astype(int) % R, (x*t.px).astype(int) % R] > .5; x, y = x[m], y[m]; k = len(x); l = r.uniform(.0055, .012, k); c = pal(r, M, k)*(.55+.32*ps)
        for q in range(5): a = r.random(k)*6.28 if q == 0 else a+6.28/5; L = L_strokes(r, k, S, (.005, .01), (.0011, .0017), M, M, qt=.7, taper=.8, curve=.4, bark=.1, rough=.85, flat=1.4, x=x, y=y, ang=a); L[:, 3] = l; L[:, 7] = -.004*(1 if ps else .4); L[:, 9:12] = c*1.25; L[:, 12:15] = c*.8; L[:, 6] = .5; draw(t, 'stroke', L)
    draw(t, 'stroke', L_strokes(r, 70, S, (.04, .22), (.001, .0035), [(.11, .08, .055, 1)], [(.07, .05, .036, 1)], qt=.85)); draw(t, 'leaf', L_leaves(r, 130, S, (.03, .10), dark=(.8, 1.1), qt=.75, curl=1.2)); return finish('moss', t, OUT)
def blades(r, n, S, ln, w, P, P1, tufts, spread, qt=.6, arch=(.004, .02), curve=.9, rough=.7):
    k = r.integers(0, tufts, n); a = r.random(n)*6.2832; d = np.abs(r.normal(0, spread, n)); tx, ty = r.random(tufts)*S, r.random(tufts)*S; L = L_strokes(r, n, S, ln, w, P, P1, qt=qt, arch=arch, taper=.85, curve=curve, bark=.1, rough=rough, flat=1.2, wob=.3, x=tx[k]+np.cos(a)*d, y=ty[k]+np.sin(a)*d, ang=a+r.normal(0, .5, n)); return L
def grass():
    r = np.random.default_rng(41); t = Tile(2.4); S = t.S; soil(t, r, c=col(.072, .050, .031), amp=.03, crumb=9000, cr=(.002, .011), seed=51); G = [(.052, .082, .020, 4), (.080, .108, .028, 3), (.036, .062, .016, 3), (.125, .130, .045, 1)]; D = [(.26, .20, .105, 3), (.185, .135, .072, 3), (.32, .26, .15, 1), (.12, .085, .05, 2)]
    draw(t, 'leaf', L_leaves(r, 260, S, (.025, .08), dark=(.6, 1.0), qt=.5)); draw(t, 'stroke', blades(r, 5200, S, (.03, .11), (.0011, .0021), D, D, 420, .05, qt=.55, arch=(0, .006), rough=.8))
    for q in range(3): draw(t, 'stroke', blades(r, 5200, S, (.03, .10), (.0012, .0026), [(*(np.array(c[:3])*(.62+.25*q)), c[3]) for c in G], G, 520, .035, qt=.6, arch=(.004, .022), rough=.6))
    g = [(.050, .085, .022, 3), (.030, .058, .016, 3), (.075, .100, .030, 1)]
    for k in range(330):   # clover-like rosettes in patches
        c = np.array([(k*7919 % 7)/7*S, (k*104729 % 5)/5*S]); x, y = c+r.normal(0, .13, 2); m = 3; a = r.random()*6.28+np.arange(m)*6.28/m; l = r.uniform(.009, .017); draw(t, 'leaf', L_leaves(r, m, S, (l*.9, l*1.1), (.40, .5), g, qt=.95, lift=.006, holes=0, curl=.5, rough=.55, x=x+np.cos(a)*l*.5, y=y+np.sin(a)*l*.5, ang=a, sb=(.5, .7)))
    draw(t, 'stroke', blades(r, 700, S, (.05, .15), (.001, .0018), D, D, 300, .08, qt=.8, arch=(.002, .012))); draw(t, 'stone', L_stones(r, 120, S, (.004, .02), [(.13, .11, .085, 1), (.09, .075, .06, 1)], qt=.4, sink=.4)); return finish('grass', t, OUT)
def savanna():
    r = np.random.default_rng(51); t = Tile(3.0); S = t.S; n = noise(3, 61, 8, .5); f = noise(80, 62, 5, .68); t.Z[:] = n*.022+f*.0016; F1, F2, ID, P = worley(17, 17, 63, n*70+f*8, noise(5, 64, 5)*60); ck = sm(.07, .0, F2-F1)*sm(-.2, .25, noise(3, 65, 4)); t.Z -= ck*.008; t.Z += (r.random(289)[ID]-.5).astype(np.float32)*.0035*(1-ck)
    t.C[:] = mix(col(.150, .106, .066), col(.215, .162, .106), sm(-.5, .5, n+.4*f)[..., None])*(1+.22*f)[..., None]*(1-.55*ck[..., None]); t.G[:] = .93; ps = [(.17, .125, .085, 3), (.12, .085, .058, 3), (.25, .20, .15, 1), (.15, .08, .05, 1)]
    draw(t, 'stone', L_stones(r, 9000, S, (.0016, .006), ps, bump=.25, qt=.5, sink=.3, rough=.9, power=1.6)); draw(t, 'stone', L_stones(r, 260, S, (.006, .026), ps, bump=.15, qt=.4, sink=.45, rough=.85, power=1.8)); D = [(.30, .225, .118, 3), (.38, .30, .175, 2), (.215, .155, .082, 3), (.15, .105, .06, 1)]
    draw(t, 'stroke', L_strokes(r, 2600, S, (.03, .16), (.0009, .0018), D, D, qt=.62, arch=(0, .004), taper=.7, curve=.6, bark=.1, wob=.4, flat=1.)); m = 21000; q = noise(3, 66, 5, .55); x, y = r.random(m)*S, r.random(m)*S; k = q[(y*t.px).astype(int) % R, (x*t.px).astype(int) % R]+r.normal(0, .16, m) > -.12; x, y = x[k], y[k]; an = noise(2, 67, 3)[(y*t.px).astype(int) % R, (x*t.px).astype(int) % R]*5+r.normal(0, .75, len(x)); draw(t, 'stroke', L_strokes(r, len(x), S, (.06, .21), (.0010, .0021), D, D, qt=.6, arch=(.001, .014), taper=.8, curve=.5, bark=.1, wob=.4, flat=1.1, x=x, y=y, ang=an))
    draw(t, 'stroke', blades(r, 4200, S, (.05, .15), (.0010, .0021), D, D, 95, .055, qt=.6, arch=(.004, .022), curve=.9, rough=.82)); draw(t, 'stroke', blades(r, 1700, S, (.04, .12), (.0010, .0020), [(.17, .165, .06, 1), (.12, .13, .045, 1)], D, 90, .05, qt=.7, arch=(.006, .02)))
    draw(t, 'stroke', L_strokes(r, 1500, S, (.02, .1), (.0008, .0014), D, D, qt=.75, taper=.5, bark=.1, flat=1.)); draw(t, 'leaf', L_leaves(r, 70, S, (.02, .05), P=[(.23, .16, .085, 1), (.15, .1, .06, 1)], qt=.6)); dust(t, (.175, .130, .082), .35, hi=.012); return finish('savanna', t, OUT)
RIVER = [(.150, .135, .118, 4), (.095, .088, .082, 4), (.21, .185, .15, 3), (.062, .058, .057, 2), (.17, .115, .08, 1.6), (.30, .285, .26, .9), (.115, .125, .115, 1.2)]
def gravel():
    r = np.random.default_rng(61); t = Tile(2.4); S = t.S; n = noise(3, 71, 6); f = noise(140, 72, 4, .75); t.Z[:] = n*.03+f*.001; t.C[:] = col(.13, .108, .082)*(1+.5*f+.15*n)[..., None]; t.G[:] = .85
    draw(t, 'stone', L_stones(r, 26000, S, (.002, .007), RIVER, qt=.5, sink=.15, rough=.72, bump=.1)); draw(t, 'stone', L_stones(r, 3600, S, (.007, .024), RIVER, qt=.45, sink=.12, rough=.68, c=(.42, .7), bump=.09)); draw(t, 'stone', L_stones(r, 700, S, (.022, .066), RIVER, qt=.35, sink=.18, rough=.66, c=(.30, .52), sq=(2.0, 3.6), bump=.13, el=(.5, .95), power=1.3)); draw(t, 'stone', L_stones(r, 2600, S, (.004, .017), RIVER, qt=.55, sink=.05, rough=.7, c=(.42, .7), bump=.1)); draw(t, 'stone', L_stones(r, 7000, S, (.0016, .004), RIVER, qt=.4, sink=.1, rough=.75))
    draw(t, 'stroke', L_strokes(r, 24, S, (.05, .22), (.001, .004), [(.15, .115, .08, 1)], [(.1, .075, .055, 1)], qt=.85)); draw(t, 'leaf', L_leaves(r, 22, S, (.04, .09), dark=(.7, 1), qt=.8)); dust(t, (.12, .098, .072), .6, hi=.02); return finish('gravel', t, OUT)
def sand():
    r = np.random.default_rng(71); t = Tile(2.6); S = t.S; n = noise(3, 81, 5, .5); w = noise(4, 82, 4, .5); x, y = _g(S); ph = (y/S*17+w*1.5+n*.4+.35*np.sin(x/S*6.2832+1)) % 1; rp = np.where(ph < .68, sm(0, .68, ph), 1-sm(.68, 1.0, ph)); am = np.clip(.75+.9*noise(3, 84, 3), .15, 1.3); f = noise(256, 85, 3, .9); t.Z[:] = rp*.0095*am+n*.022+f*.00035
    t.C[:] = mix(col(.300, .232, .150), col(.385, .312, .215), np.clip(.5+.6*n+.5*(rp-.5)*am+.45*f, 0, 1)[..., None])*(1+.16*f)[..., None]; t.G[:] = .88+.05*f; P = [(.42, .35, .25, 3), (.16, .13, .10, 3), (.55, .5, .42, 1), (.08, .07, .065, 1.5), (.3, .2, .12, 1.5)]
    draw(t, 'stone', L_stones(r, 26000, S, (.0009, .0017), P, qt=.5, sink=.3, rough=.8, bump=.05)); draw(t, 'stone', L_stones(r, 240, S, (.002, .009), P, qt=.4, sink=.4, rough=.65, power=2)); draw(t, 'stroke', L_strokes(r, 36, S, (.01, .09), (.0007, .002), [(.17, .13, .09, 1)], [(.1, .08, .06, 1)], qt=.7)); return finish('sand', t, OUT, ao_r=.05)
def cliff():
    r = np.random.default_rng(81); t = Tile(5.0); n = noise(2, 91, 7, .55); w = noise(3, 92, 6, .5); w2 = noise(3, 93, 6, .5); f = noise(48, 94, 6, .62); g1 = noise(12, 95, 6, .55); W = 150
    a, ia, ea = env(6, 3, 96, w*W*1.6, w2*W*1.2, tilt=.62, off=.42, k=.30); b, ib, eb = env(13, 8, 97, w2*W+g1*16, w*W, tilt=.62, off=.36, k=.34, sgn=-1.); c, ic, ec = env(31, 21, 98, w*W+f*9, g1*40, tilt=.60, off=.34, k=.4); d, id_, ed_ = env(83, 61, 99, g1*30+f*8, w*60, tilt=.60, off=.3, k=.45, sgn=-1.); e, ie, ee = env(190, 150, 90, f*10, g1*30, tilt=.6, off=.3, k=.5)
    mb = sm(-.45, .25, noise(4, 100, 5)); mc = sm(-.30, .30, noise(5, 102, 5)); h = .150*a+.066*b*(.35+.65*mb)+.026*c*(.2+.8*mc)+.0095*d*(.3+.7*mb)+.0030*e+.055*n+.0052*f
    ck = sm(.030, .0, ea)*sm(.0, .35, noise(4, 103, 5))+.7*sm(.045, 0, eb)*sm(.12, .45, noise(4, 104, 5)); ck = np.clip(ck, 0, 1); led = (y_ := _g(t.S)[1])/t.S*9+w*1.3+n*.5; lf = led % 1; h += .022*(sm(.0, .14, lf)-lf)*sm(-.1, .4, noise(3, 105, 4)); h -= ck*.030; h = mix(h, ndi.gaussian_filter(h, 3.5, mode='wrap'), .6*sm(.0, .5, noise(5, 106, 5))); t.Z[:] = h; ed = h-ndi.gaussian_filter(h, 11, mode='wrap'); ed2 = h-ndi.gaussian_filter(h, 60, mode='wrap')
    ta = r.random(4000)[ib].astype(np.float32); tb = r.random(4000)[ic].astype(np.float32); c = mix(col(.128, .117, .104), col(.225, .206, .180), np.clip(.5+.26*(ta-.5)+.26*(tb-.5)+.62*n+.42*f+1.6*ed2, 0, 1)[..., None]); iron = sm(.10, .55, noise(4, 101, 6, .6)+.12*w); c = mix(c, col(.190, .128, .082)*(1+.35*f)[..., None], .50*iron[..., None])
    st = sm(.06, .55, noise(22, 107, 5, .55, fy=3)+.3*n); c = c*(1-.46*st[..., None]); c *= (1+np.clip(ed*13, -.45, .36))[..., None]; c = mix(c, col(.045, .038, .029), (np.clip(ck*.75+sm(-.008, -.03, ed)*.5, 0, 1)*.8)[..., None]); t.C[:] = c*(1+.28*f+.12*noise(300, 108, 2, .8))[..., None]; t.G[:] = .80+.1*f+.06*ck; lichen(t, r, 150, ed); return finish('cliff', t, OUT, ao_r=.28)
def lichen(t, r, k, ed):
    S = t.S; xx, yy = _g(S); f = noise(70, 107, 5, .7); f2 = noise(18, 108, 5, .6); L = [(.27, .285, .235, 5), (.33, .33, .29, 3), (.235, .19, .055, 1), (.075, .082, .062, 4)]; c = pal(r, L, k, .08); g = sm(-.05, .3, noise(3, 109, 4))
    for q in range(k):
        x, y = r.random(2)*S; i, j = int(y*t.px), int(x*t.px)
        if g[i, j] < .35: continue
        rd = np.exp(r.uniform(np.log(.014), np.log(.11))); b = int(rd*1.5*t.px); I = np.arange(i-b, i+b) % R; J = np.arange(j-b, j+b) % R; ix = np.ix_(I, J); oy, ox = np.mgrid[-b:b, -b:b]/t.px; d = np.hypot(ox, oy)/rd*(1+.5*f2[ix]+.35*f[ix]); m = sm(1.0, .82, d)*sm(-.35, .25, f[ix]+f2[ix]*.6+.15*d)*.62; t.C[ix] = mix(t.C[ix], c[q]*(1+.3*f[ix])[..., None], m[..., None])
def strata():
    r = np.random.default_rng(94); t = Tile(7.0); S = t.S; x, y = _g(S); n = noise(2, 111, 7, .52); f = noise(64, 112, 6, .64); wv = noise(2, 113, 5, .5); g1 = noise(11, 114, 6, .55); w2 = noise(3, 115, 6, .5); yy = (y+wv*.20+n*.10+g1*.020+f*.006) % S; b = [0.]
    while b[-1] < S-.35: b.append(b[-1]+np.clip(np.exp(r.normal(-1.15, .95)), .07, 1.7))
    b[-1] = S; b = np.array(b); K = len(b)-1; id_ = np.clip(np.searchsorted(b, yy, 'right')-1, 0, K-1); u = ((yy-b[id_])/(b[id_+1]-b[id_])).astype(np.float32); th = (b[id_+1]-b[id_]).astype(np.float32); hard = np.where(th[0:1, 0:1]*0+0 == 0, 0, 0); hard = np.clip(r.random(K)*.6+.45*np.minimum(np.diff(b), 1.), 0, 1); prot = ((hard-.5)*.30).astype(np.float32)
    P = [(.275, .195, .135, 5), (.240, .158, .105, 4), (.300, .235, .170, 3), (.175, .115, .080, 1.6), (.215, .180, .145, 3)]; cl = pal(r, P, K, .06); cl = .55*cl+.45*np.stack([np.convolve(np.r_[cl[-1:, q], cl[:, q], cl[:1, q]], np.ones(3)/3, 'valid') for q in range(3)], 1); lam = r.uniform(22, 60, K).astype(np.float32); ph = np.sin((yy*lam[id_]+g1*2.4+f*1.0+n*6)*1.9)
    rd = np.minimum(u, 1-u)*th; undercut = -np.exp(-(rd/.035))*.055-np.exp(-(1-u)*th/.10)*.030*(1-hard[id_])
    a, ia, ea = env(9, 5, 116, wv*170+g1*22, w2*150, tilt=.60, off=.40, k=.30); c, ic, ec = env(21, 27, 117, w2*120+f*8, g1*40, tilt=.62, off=.35, k=.4, sgn=-1.); d, idd, edd = env(70, 85, 118, g1*30+f*8, w2*80, tilt=.6, off=.3, k=.45)
    jt = sm(.024, 0, ea)*sm(-.05, .3, noise(4, 119, 5)); F1, F2, ID, _ = worley(30, 30, 121, n*50+f*8, wv*70, sx=.75); pit = sm(.42, .10, F1)*sm(.18, .55, noise(4, 122, 5)); ms = sm(-.4, .3, noise(4, 123, 5)); h = prot[id_]+undercut+.115*a+.034*c*(.3+.7*ms)+.0085*d+ph*.0026*(1.15-hard[id_])-jt*.035+n*.06+f*.0065-pit*.024
    h = mix(h, ndi.gaussian_filter(h, 4, mode='wrap'), .6*sm(.0, .5, noise(4, 124, 5))); t.Z[:] = h.astype(np.float32); ed = h-ndi.gaussian_filter(h, 14, mode='wrap'); ed2 = h-ndi.gaussian_filter(h, 70, mode='wrap'); tb = r.random(4000)[ic]
    c = cl[id_]*(1+.05*ph+.26*f+.24*n+.16*(tb-.5)+np.clip(ed2*1.2, -.2, .2))[..., None]; st = sm(.02, .55, noise(20, 125, 6, .55, fy=2)+.30*n); c = mix(c, c*.36+col(.040, .034, .029)*.4, (st*.74)[..., None]); c *= (1+np.clip(ed*9, -.45, .32))[..., None]; c = mix(c, col(.055, .040, .029), (np.clip(jt*.7+pit*.35+sm(-.010, -.035, ed)*.4, 0, 1)*.8)[..., None]); t.C[:] = c*(1+.10*noise(300, 126, 2, .8))[..., None]; t.G[:] = .86+.08*f; lichen(t, r, 90, ed); return finish('strata', t, OUT, ao_r=.35)
BAS = [(.050, .046, .044, 5), (.033, .031, .031, 5), (.072, .062, .056, 3), (.095, .056, .042, 1.3), (.11, .10, .092, .8)]
def scree(name, seed, P, base, S=2.8, ash=.5):
    r = np.random.default_rng(seed); t = Tile(S); n = noise(3, seed+1, 6); f = noise(150, seed+2, 4, .75); t.Z[:] = n*.035+f*.0014; t.C[:] = col(*base)*(1+.45*f+.2*n)[..., None]; t.G[:] = .93; q = lambda *a, **k: draw(t, 'stone', L_stones(r, *a, **k)); k = dict(P=P, rough=.86, bump=.10, facet=7, el=(.6, 1.), c=(.45, .85))
    q(24000, S, (.002, .007), qt=.5, sink=.12, **k); q(3800, S, (.007, .024), qt=.45, sink=.15, **k); q(400, S, (.022, .075), qt=.35, sink=.20, power=1.5, **k); q(26, S, (.075, .15), qt=.3, sink=.3, **k); q(2600, S, (.005, .018), qt=.55, sink=.06, **k); q(9000, S, (.0016, .0045), qt=.4, sink=.05, **k); dust(t, base, ash, hi=.028); return t, r
def basalt(): t, r = scree('basalt', 101, BAS, (.040, .037, .036), ash=.75); return finish('basalt', t, OUT)
def talus(): P = [(.165, .150, .132, 5), (.115, .106, .097, 4), (.225, .205, .178, 3), (.16, .115, .08, 1.2), (.075, .07, .066, 1.5)]; t, r = scree('talus', 111, P, (.135, .112, .085), ash=.6); D = [(.21, .17, .09, 1), (.10, .11, .04, 1)]; draw(t, 'stroke', blades(r, 1500, t.S, (.03, .09), (.001, .002), D, D, 40, .03, qt=.6, arch=(.004, .02))); return finish('talus', t, OUT)
def snow():
    r = np.random.default_rng(121); t = Tile(4.0); n = noise(2, 131, 6, .48); s = noise(3, 132, 6, .5, fy=11, ridged=True); w = noise(4, 134, 4); s = warp(s, w*90, n*60); f = noise(230, 133, 3, .85); g = noise(30, 136, 5, .5); t.Z[:] = n*.06+s*.012*sm(-.3, .4, w)+g*.0035+f*.0006; ed = t.Z-ndi.gaussian_filter(t.Z, 20, mode='wrap'); t.C[:] = (col(.80, .83, .87)*(1+.03*n+.05*f)[..., None])*(1+np.clip(ed*5, -.08, .05))[..., None]; t.G[:] = .62+.16*f; return finish('snow', t, OUT, ao_r=.2)
def canopy():
    """rainforest seen from above: crowns made of leaf clumps. 96 m tile"""
    r = np.random.default_rng(131); S = 96.; t = Tile(S); t.C[:] = col(.012, .016, .006); G = [(.030, .050, .012, 6), (.042, .062, .015, 5), (.023, .040, .011, 5), (.058, .074, .020, 2), (.072, .078, .024, .8), (.038, .056, .022, 2)]; k = 560; rad = np.sort(np.exp(r.uniform(np.log(1.9), np.log(7.2), k)))[::-1]; X, Y = r.random(k)*S, r.random(k)*S; hs = 3+rad*1.9+r.normal(0, 1.6, k); base = pal(r, G, k, .12)
    for q in range(k):
        m = int(26+rad[q]**2*3.4); a = r.random(m)*6.283; d = np.sqrt(r.random(m))*rad[q]; lob = 1+.22*np.sin(a*r.integers(3, 6)+r.random()*6); d *= lob; z = hs[q]+np.sqrt(np.clip(1-(d/rad[q]/1.25)**2, 0, 1))*rad[q]*.62+r.normal(0, .22, m); cr = r.uniform(.45, 1.05, m)*(.55+rad[q]*.085); clump(t.Z, t.C, t.G, NN(), S, np.stack([X[q]+np.cos(a)*d, Y[q]+np.sin(a)*d, z, cr, r.random(m)], 1).astype(np.float32), base[q].astype(np.float32))
    return finish('canopy', t, OUT, ao_r=5.0, nstr=.55)
@njit(cache=True, fastmath=True)
def clump(Z, C, G, N, S, L, c):
    R_ = Z.shape[0]; px = R_/S; nN = N.shape[0]
    for k in range(L.shape[0]):
        x, y, z, r, sd = L[k]; so = int(sd*7919) % nN; b = int(r*px*1.2)+1; ci = int(y*px); cj = int(x*px); br = .72+.5*((sd*97) % 1)
        for i in range(ci-b, ci+b+1):
            for j in range(cj-b, cj+b+1):
                n1 = N[(i*7+so) % nN, (j*7+so*3) % nN]; d = np.sqrt(((j-cj)/px)**2+((i-ci)/px)**2)/r*(1+.55*n1)
                if d >= 1: continue
                h = z+np.sqrt(1-d*d)*r*.75+n1*.35*r; a = i % R_; e = j % R_
                if h <= Z[a, e]: continue
                Z[a, e] = h; v = br*(.62+.5*(1-d*d))*(1+.5*n1)
                for q in range(3): C[a, e, q] = c[q]*v
                G[a, e] = .78
def macro():
    """R broad patches, G fine patches, B streaky ridges, A grain. All 0..1, mean .5"""
    from PIL import Image
    a = [noise(4, 201, 7, .55), noise(16, 202, 6, .6), noise(9, 203, 6, .55, ridged=True), noise(60, 204, 4, .75)]; q = [np.clip((down(k)-k.mean())/k.std()*.19+.5, 0, 1) for k in a]; Image.fromarray((np.stack(q, -1)*255+.5).astype(np.uint8), 'RGBA').resize((512, 512), Image.BOX).save(f'{OUT}/macro.webp', lossless=True, exact=True, method=3); return dict(size=1)
ALL = ['litter', 'mud', 'moss', 'grass', 'savanna', 'gravel', 'sand', 'cliff', 'strata', 'basalt', 'talus', 'snow', 'canopy', 'macro']
if __name__ == '__main__':
    for nme in sys.argv[1:] or ALL:
        t0 = time.time(); m = globals()[nme](); p = f'{OUT}/ground.json'; J = json.load(open(p)) if os.path.exists(p) else {}; J[nme] = m; json.dump(J, open(p, 'w'), indent=1); print(f'   {time.time()-t0:.1f}s', flush=True)
