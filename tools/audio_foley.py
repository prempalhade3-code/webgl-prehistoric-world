"""Foley: footsteps, body, water, tools, combat, fire, interface. audio_foley.py bank[,bank]   (foot beast foley water ui)"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from audio_dsp import *
from audio_voices import voice, breathy, R
from audio_ambience import shot, drip, crack, pop_, creak, rocks
SETS = {}
def snd(n, **m):
    def d(f): SETS[n] = (f, m); return f
    return d
def T(m): return np.arange(m) / SR
def put(y, x, t, a=1.): i = N(t); k = min(len(x), len(y) - i); y[i:i + k] += a * x[:k] if k > 0 else 0; return y
def cloud(m, g, pts, wid=(.0003, .002), lo=800, hi=7000, pw=2.5): return bp(clicks(m, env(pts, m), g, wid, pw), lo, hi)
def nz(m, g, lo, hi, pts): return bp(g.standard_normal(m), lo, hi) * env(pts, m)
def knock(g, m, f, t60, a, dec=2500, hard=1.): ex = g.standard_normal(m) * np.exp(-T(m) * dec) * hard; ex[1] += 3; return unit(modes(ex, f, t60, a))
def stone(g, m, f, br=1.): f = f * R(g, .92, 1.08); return knock(g, m, [f, f * 1.61, f * 2.53, f * 3.87, f * 5.4], [.045 * br, .035 * br, .022 * br, .014 * br, .009], [1, .8, .7, .5, .35], 5000)
def wood(g, m, f, br=1.): f = f * R(g, .92, 1.08); return knock(g, m, [f, f * 2.4, f * 4.1, f * 6.9], [.07 * br, .04 * br, .02 * br, .012], [1, .7, .45, .25], 1800)
def skin(g, m, f=85., bend=.35, dec=22): s = T(m); return np.sin(2 * np.pi * f * (s + bend / 40 * (1 - np.exp(-s * 40)))) * np.exp(-s * dec) * np.clip(s / .002, 0, 1)
# ---------------------------------------------------------------- human steps: heel, roll, toe
def step(g, surf):
    d = R(g, .26, .36); m = N(d); h = R(g, .06, .1); u = h / d; y = np.zeros(m); heel = skin(g, m, R(g, 70, 95), .3, 34); toe = put(np.zeros(m), skin(g, m - N(h) if m > N(h) else 1, R(g, 95, 125), .2, 45), h)
    two = lambda a, b, tail=.25: [(0, 0), (.02, a), (u * .7, a * .25), (u, b), (min(.95, u + tail), b * .2), (1, 0)]
    if surf == 'grass': y = .5 * heel + .3 * toe + .55 * unit(cloud(m, g, two(900, 1500, .4), lo=1300, hi=7500)) + .5 * unit(nz(m, g, 1800, 7000, two(.4, 1, .45)) * (1 + .5 * wander(m, 40, g)))
    elif surf == 'leaves': y = .5 * heel + .3 * toe + .9 * unit(cloud(m, g, two(700, 1500, .5), (.0004, .004), 900, 8500, 4)) + .35 * unit(cloud(m, g, two(120, 260, .5), (.002, .008), 500, 3000, 3)) + .2 * unit(nz(m, g, 1500, 6500, two(.4, 1, .4)))
    elif surf == 'mud': q = tvf(g.standard_normal(m), env([(0, 260), (u, 700), (1, 1500)], m), 2.5, 'bp') * env(two(.6, 1, .5), m) * (1 + .7 * wander(m, 50, g)); y = .8 * heel + .7 * unit(q) + .8 * unit(bubbles(m, env(two(60, 160, .5), m), (190, 1500), g, 1, 2.5, 1.2, 1.7))
    elif surf == 'rock': y = .8 * heel + .5 * toe + .35 * knock(g, m, [330, 760, 1500, 2900], [.025, .018, .01, .006], [1, .8, .5, .3], 1500) + .22 * unit(cloud(m, g, two(120, 420, .3), (.0002, .001), 2200, 10000, 3)) + .16 * unit(nz(m, g, 700, 3500, two(1, .7, .2)))
    elif surf == 'gravel':
        y = .5 * heel + .3 * toe + .3 * unit(cloud(m, g, two(500, 900, .45), (.0004, .002), 900, 6000, 2))
        for i in range(26): t = abs(g.normal(0 if g.random() < .45 else h, .025)); y = put(y, stone(g, N(.05), R(g, 1100, 3600), .35), min(t, d - .06), .3 * g.random() ** 2)
    elif surf == 'sand': y = .55 * heel + .3 * toe + .8 * unit(nz(m, g, 700, 5200, two(.6, 1, .5)) * (1 + .35 * wander(m, 90, g))) + .2 * unit(cloud(m, g, two(2500, 4500, .5), (.0001, .0004), 2500, 10000, 2))
    elif surf == 'snow': sq = np.zeros(m); k = np.cumsum(g.exponential(1 / 420., 300)) * SR; k = k[k < m].astype(int); sq[k] = g.random(len(k)); y = .5 * heel + .8 * unit(modes(sq * env(two(.5, 1, .5), m), [620 * R(g, .9, 1.1), 1150, 2100, 3400], [.012, .009, .006, .004], [1, .8, .6, .4])) + .4 * unit(nz(m, g, 900, 6000, two(.5, 1, .4)))
    elif surf == 'ash': y = .6 * heel + .3 * toe + .7 * unit(nz(m, g, 250, 2200, two(.6, 1, .5))) + .25 * unit(cloud(m, g, two(500, 900, .5), (.0002, .001), 1800, 7000, 3))
    elif surf == 'water': q = tvf(g.standard_normal(m), env([(0, 900), (.15, 3200), (.5, 1500), (1, 600)], m), .8, 'bp') * env([(0, 0), (.04, 1), (.3, .5), (.6, .35), (1, 0)], m); y = .4 * heel + .7 * unit(q) + .8 * unit(bubbles(m, env([(0, 60), (.1, 420), (.6, 160), (1, 10)], m), (320, 4200), g, 1, 1.8, 1.2))
    elif surf == 'wood': y = .7 * heel + .3 * toe + .7 * wood(g, m, R(g, 150, 200)) * env([(0, 1), (1, .2)], m) + .12 * unit(cloud(m, g, two(60, 160, .3), lo=1500, hi=6000))
    return y
SURF = ('grass', 'leaves', 'mud', 'rock', 'gravel', 'sand', 'snow', 'ash', 'water', 'wood')
LV = dict(grass=-23, leaves=-21, mud=-21, rock=-22, gravel=-20, sand=-24, snow=-22, ash=-25, water=-19, wood=-20)
@snd('foot', kbps=80)
def _(): return {f'{s}{j}': shot(step(rg(3000 + i * 10 + j), s), LV[s], 45) for i, s in enumerate(SURF) for j in range(6)}
# ---------------------------------------------------------------- beasts: ground shock layered in the engine with the surface step above, played slower
@snd('beast', kbps=72, sr=24000)
def _():
    o = {}
    for i in range(4):   # many tonnes: the ground flexes, then debris settles
        g = rg(3200 + i); m = N(1.15); s = T(m); f = R(g, 27, 34); y = 1.6 * np.sin(2 * np.pi * f * (s + .02 * (1 - np.exp(-s * 26)))) * np.exp(-s * 5.5) * np.clip(s / .006, 0, 1) + .9 * skin(g, m, R(g, 52, 66), .5, 15) + .35 * unit(lp(g.standard_normal(m), 260)) * np.exp(-s * 20) + .16 * unit(cloud(m, g, [(0, 900), (.12, 500), (.5, 60), (1, 0)], (.0006, .005), 300, 4200, 3)) + .06 * unit(bp(g.standard_normal(m), 200, 1500)) * env([(0, 0), (.08, 1), (1, 0)], m); o[f'heavy{i}'] = shot(sat(norm(y, 1), 2.4), -14, 20)
    for i in range(4): g = rg(3210 + i); m = N(.6); s = T(m); y = 1.2 * skin(g, m, R(g, 50, 64), .5, 13) + .5 * skin(g, m, R(g, 95, 120), .3, 28) + .2 * unit(lp(g.standard_normal(m), 420)) * np.exp(-s * 30) + .16 * unit(cloud(m, g, [(0, 700), (.2, 260), (1, 0)], (.0005, .004), 400, 5000, 3)); o[f'mid{i}'] = shot(sat(norm(y, 1), 2.), -17, 28)
    for i in range(4): g = rg(3220 + i); m = N(.2); y = .7 * skin(g, m, R(g, 110, 150), .3, 40) + .3 * unit(cloud(m, g, [(0, 900), (.3, 200), (1, 0)], (.0003, .002), 1200, 8000, 3)) + .22 * stone(g, m, R(g, 1500, 2100), .3); o[f'light{i}'] = shot(y, -23, 60)
    for i in range(3): g = rg(3230 + i); m = N(1.3); s = T(m); y = 1.1 * skin(g, m, R(g, 42, 55), .5, 9) + .9 * unit(tvf(g.standard_normal(m), env([(0, 500), (.1, 2200), (.4, 900), (1, 300)], m), .7, 'bp') * env([(0, 0), (.06, 1), (.35, .4), (1, 0)], m)) + .8 * unit(bubbles(m, env([(0, 80), (.12, 500), (.6, 120), (1, 5)], m), (130, 2400), g, 1, 2, 1.3, 1.7)); o[f'wade{i}'] = shot(y, -15, 26)
    for i in range(2): g = rg(3240 + i); m = N(2.6); s = T(m); y = 1.8 * skin(g, m, 38, .8, 5) + 1. * put(np.zeros(m), skin(g, N(1.5), 47, .6, 8), .33) + .5 * put(np.zeros(m), skin(g, N(1.), 66, .4, 12), .72) + .35 * unit(cloud(m, g, [(0, 1400), (.15, 1500), (.4, 260), (1, 0)], (.0006, .005), 300, 4500, 3)) + .2 * unit(lp(g.standard_normal(m), 500)) * np.exp(-s * 4); o[f'bodyfall{i}'] = shot(sat(norm(y, 1), 2.2), -12, 20)
    for i in range(3): g = rg(3250 + i); m = N(.55); y = unit(tvf(colored(m, g, -3), env([(0, 160), (.4, 620), (1, 140)], m), .9, 'bp') * env([(0, 0), (.4, 1), (1, 0)], m)) + .3 * unit(nz(m, g, 900, 3800, [(0, 0), (.42, 1), (.6, .2), (1, 0)])); o[f'wing{i}'] = shot(y, -20, 50)
    for i in range(3): g = rg(3260 + i); m = N(.5); y = 1. * skin(g, m, R(g, 105, 135), .4, 24) + .8 * knock(g, m, [430, 910, 1700, 3100], [.03, .02, .012, .008], [1, .9, .6, .4], 900) + .3 * unit(cloud(m, g, [(0, 0), (.08, 900), (.4, 80), (1, 0)], (.0005, .003), 700, 6000, 3)) ; o[f'jaw{i}'] = shot(sat(norm(y, 1), 2.), -14, 35)
    for i in range(3): g = rg(3270 + i); m = N(R(g, .5, .8)); y = np.zeros(m); 
    for i in range(4):
        g = rg(3280 + i); m = N(R(g, .6, .95)); y = .5 * unit(bubbles(m, 70, (180, 1700), g, 1, 2.5, 1., 1.7) * np.clip(tremor(m, g, 7, .8), 0, 2)); 
        for k in range(g.integers(2, 5)): y = put(y, unit(crack(g, 0.))[:N(.12)] * np.exp(-T(N(.12)) * 30), R(g, 0, m / SR - .15), R(g, .3, .9)); y = put(y, skin(g, N(.15), 95, .3, 30), R(g, 0, m / SR - .2), .7)
        o[f'chew{i}'] = shot(y, -20, 60)
    for i in range(2): g = rg(3290 + i); m = N(1.5); y = unit(cloud(m, g, 1500 * np.clip(np.abs(wander(m, 9, g)), 0, 2) * np.sin(np.pi * np.linspace(0, 1, m)), (.0008, .006), 250, 3500, 2)) + .5 * unit(tvf(colored(m, g, -3), 260 + 160 * np.sin(2 * np.pi * 8 * T(m)), .8, 'bp') * np.sin(np.pi * np.linspace(0, 1, m)) * (1 + .8 * np.sin(2 * np.pi * 8 * T(m)))); o[f'shake{i}'] = shot(y, -20, 50)
    return o
def tremor(n, g, hz, d): return np.clip(1 + d * wander(n, hz, g, 2), 0, 2)
def whoosh(g, d, f0, f1, tight=.8, low=0.): m = N(d); p = R(g, .5, .62); e = env([(0, 0), (p * .6, .25), (p, 1), (p + .15, .35), (1, 0)], m); y = tvf(colored(m, g, -1.5), f0 + (f1 - f0) * e, tight, 'bp') * e ** 1.6; return unit(y) + low * unit(lp(g.standard_normal(m), 160) * e)
def hum(g, d, f0, shp, P, ch=.1, br=.5, **k): return voice(N(d), g, [(t, f0 * v) for t, v in shp], .168, [(0, dict(mouth=.9, throat=1.)), (.4, dict(mouth=2., throat=1.2, tongue=.2)), (1, dict(mouth=.9))], P, oq=.62, jit=.9, shim=.5, chaos=ch, breath=br, lipfc=2600, spec=((150, -16), (600, -4), (1500, 0), (4000, -7), (9000, -20)), **k)
def breath(g, d, P, inn=False, L=.17): return breathy(N(d), g, L, [(0, dict(mouth=1.1 if not inn else .7, tongue=.35, tpos=.6))], P, ((200, -10), (700, -2), (1700, 0), (4000, -6), (9000, -20)) if not inn else ((300, -14), (1200, -2), (2600, 0), (5500, -5), (11000, -18)), lipfc=3000)
def strokes(g, d, k, lo, hi, grit=.3, per=None):
    m = N(d); y = np.zeros(m); per = per or d / k
    for i in range(k): q = N(per * .85); e = np.sin(np.pi * np.linspace(0, 1, q)) ** .7; x = unit(tvf(g.standard_normal(q), env([(0, lo), (.5, hi), (1, lo)], q), .9, 'bp') * e) + grit * unit(cloud(q, g, 900 * e + 1, (.0003, .002), 1200, 8000, 3)); y = put(y, x, i * per, R(g, .6, 1))
    return y
@snd('foley', kbps=80)
def _():
    o = {}; S = lambda k, c, f, lv, lo=60, s0=0: o.update({f'{k}{i}': shot(f(rg(s0 + i)), lv, lo) for i in range(c)})
    S('hit_flesh', 4, lambda g: .9 * skin(g, N(.36), R(g, 75, 100), .4, 20) + .5 * unit(nz(N(.36), g, 500, 2600, [(0, 0), (.02, 1), (.15, .15), (1, 0)])) + .5 * unit(bubbles(N(.36), env([(0, 700), (.3, 120), (1, 0)], N(.36)), (240, 1900), g, 1, 2.5)), -15, 45, 3300)
    S('hit_blunt', 3, lambda g: 1.2 * skin(g, N(.4), R(g, 58, 78), .5, 16) + .4 * knock(g, N(.4), [260, 540, 1100], [.03, .02, .01], [1, .7, .4], 900) + .15 * unit(nz(N(.4), g, 300, 1800, [(0, 1), (.1, .1), (1, 0)])), -14, 38, 3310)
    S('hit_stone', 3, lambda g: stone(g, N(.4), R(g, 1500, 2300), 1.6) + .4 * skin(g, N(.4), 120, .3, 40) + .4 * unit(cloud(N(.4), g, [(0, 0), (.05, 900), (.3, 90), (1, 0)], (.0002, .001), 2500, 11000, 3)), -15, 80, 3320)
    S('chop', 4, lambda g: 1. * wood(g, N(.5), R(g, 170, 230), 1.4) + .5 * skin(g, N(.5), 88, .3, 26) + .5 * unit(crack(g, 0.))[:N(.5)] + .25 * unit(cloud(N(.5), g, [(0, 0), (.1, 500), (.6, 60), (1, 0)], (.0003, .002), 1500, 8000, 3)), -14, 55, 3330)
    S('knap', 5, lambda g: put(stone(g, N(.45), R(g, 2100, 3400), 1.8) + .5 * unit(hp(g.standard_normal(N(.45)) * np.exp(-T(N(.45)) * 700), 3000)), stone(g, N(.18), R(g, 3800, 5600), 1.2), R(g, .05, .18), .3) + .2 * unit(cloud(N(.45), g, [(0, 0), (.15, 260), (.6, 90), (1, 0)], (.0002, .0008), 4000, 13000, 3)), -16, 200, 3340)
    S('swing', 4, lambda g: whoosh(g, R(g, .32, .42), 260, 1100, .8, .25), -21, 60, 3350); S('throw', 3, lambda g: whoosh(g, R(g, .25, .33), 420, 1900, .9), -21, 90, 3355)
    S('bow_draw', 2, lambda g: unit(creak(g)[:N(.7)] * env([(0, 0), (.2, 1), (1, .2)], N(.7))) + .4 * unit(nz(N(.7), g, 900, 4200, [(0, 0), (.5, 1), (1, 0)])), -25, 120, 3360)
    def release(g): m = N(.4); f = R(g, 118, 140); ex = np.zeros(m); ex[:N(.003)] = g.standard_normal(N(.003)); return unit(modes(ex, [f * k for k in (1, 2.01, 3.03, 4.07, 5.12)], [.12, .08, .06, .04, .03], [1, .8, .6, .4, .3])) * .7 + .6 * wood(g, m, 240, .7) + .6 * np.pad(whoosh(g, .28, 700, 3200, 1.), (0, m - N(.28)))
    S('arrow_release', 3, release, -18, 70, 3365); S('sling_release', 2, lambda g: whoosh(g, .3, 380, 2100, .9) + .4 * np.pad(knock(g, N(.1), [900, 2100], [.01, .008], [1, .6]), (N(.12), N(.3) - N(.22))), -19, 90, 3370)
    def spin(g): m = N(1.); s = T(m); w = (.5 + .5 * np.sin(2 * np.pi * 3.2 * s + 4.7)) ** 3; return unit(tvf(colored(m, g, -2), 260 + 620 * w, 1.1, 'bp') * w)
    S('sling_spin', 2, spin, -23, 80, 3375)
    S('arrow_wood', 2, lambda g: wood(g, N(.45), R(g, 260, 330), 1.1) + .4 * np.sin(2 * np.pi * R(g, 62, 75) * T(N(.45))) * np.exp(-T(N(.45)) * 9) * .5 + .3 * unit(hp(g.standard_normal(N(.45)) * np.exp(-T(N(.45)) * 500), 1500)), -17, 60, 3380); S('arrow_ground', 2, lambda g: skin(g, N(.3), 130, .3, 40) + .5 * unit(cloud(N(.3), g, [(0, 1500), (.2, 200), (1, 0)], lo=700, hi=6000)), -20, 60, 3385)
    S('butcher', 4, lambda g: .8 * unit(strokes(g, .55, 1, 900, 3200, .5)) + .8 * unit(bubbles(N(.55), 260 * np.clip(tremor(N(.55), g, 9, .8), 0, 2), (260, 2600), g, 1, 2.2)) + .5 * unit(cloud(N(.55), g, [(0, 0), (.3, 300), (.7, 700), (1, 0)], (.001, .005), 400, 3200, 3)), -19, 90, 3390)
    S('work', 4, lambda g: put(strokes(g, .6, 2, 700, 2600, .4), wood(g, N(.2), R(g, 350, 520), .6), R(g, .2, .4), .5), -24, 90, 3400); S('scrape', 4, lambda g: strokes(g, R(g, .4, .55), 1, 900, 3800, .6), -21, 200, 3410)
    S('drill', 3, lambda g: strokes(g, .9, 6, 500, 1900, .25) + .3 * unit(modes(clicks(N(.9), 300, g), [820, 1430, 2300], [.02, .015, .01], [1, .6, .4])) * np.abs(np.sin(np.pi * 6 / .9 * T(N(.9)))), -22, 150, 3420)
    S('build', 3, lambda g: put(put(wood(g, N(.8), R(g, 140, 190), 1.3) + .4 * skin(g, N(.8), 80, .3, 24), wood(g, N(.4), R(g, 180, 240), 1.), .24, .8), strokes(g, .3, 1, 800, 2600, .4), .46, .3), -17, 55, 3430)
    S('dig', 3, lambda g: .7 * unit(strokes(g, .6, 1, 500, 2400, .9)) + .4 * put(np.zeros(N(.6)), skin(g, N(.3), 100, .3, 30), .02) + .5 * unit(cloud(N(.6), g, [(0, 200), (.4, 900), (.7, 500), (1, 0)], (.0005, .004), 500, 5000, 3)), -20, 60, 3440)
    S('pickup', 4, lambda g: unit(nz(N(.26), g, 900, 4200, [(0, 0), (.3, 1), (1, 0)]) * tremor(N(.26), g, 30, .5)) * .6 + put(np.zeros(N(.26)), wood(g, N(.15), R(g, 420, 640), .5), .09, .6), -24, 120, 3450)
    S('forage', 4, lambda g: unit(cloud(N(.5), g, [(0, 200), (.35, 1600), (.5, 2400), (.62, 200), (1, 0)], (.0004, .003), 900, 8000, 3)) + .5 * unit(crack(g, 0.))[:N(.5)] * .5, -21, 150, 3460)
    S('break', 2, lambda g: unit(crack(g, .3))[:N(.6)] + .4 * skin(g, N(.6), 110, .3, 30), -15, 70, 3470)
    S('snare', 1, lambda g: put(release(g), unit(crack(g, 0.))[:N(.2)], .05, .7), -16, 80, 3480); S('paint', 3, lambda g: unit(strokes(g, .6, 1, 700, 2300, .2)) + .15 * unit(cloud(N(.6), g, 300, lo=2000, hi=9000)), -26, 200, 3485)
    S('cloth', 5, lambda g: unit(tvf(g.standard_normal(N(.34)), env([(0, 600), (.4, 1900), (1, 700)], N(.34)), .7, 'bp') * env([(0, 0), (.3, 1), (.6, .4), (1, 0)], N(.34)) * tremor(N(.34), g, 26, .6)), -31, 150, 3490); S('gear', 4, lambda g: sum((put(np.zeros(N(.3)), wood(g, N(.1), R(g, 600, 1600), .4), R(g, 0, .18), R(g, .2, 1)) for _ in range(4)), np.zeros(N(.3))), -31, 200, 3500)
    S('drink', 3, lambda g: sum((put(np.zeros(N(1.3)), fade(np.sin(2 * np.pi * np.cumsum(env([(0, 190), (.5, 330), (1, 520)], N(.12)) * R(g, .9, 1.1)) / SR) * np.sin(np.pi * np.linspace(0, 1, N(.12))) ** .6), .18 + .38 * i, .5) for i in range(3)), np.zeros(N(1.3))) + .18 * unit(nz(N(1.3), g, 900, 4200, [(0, 0), (.08, 1), (.16, .1), (1, 0)])) + .3 * unit(bubbles(N(1.3), 24, (350, 2600), g)), -22, 110, 3510)
    def eat(g): 
        y = np.zeros(N(1.1))
        for i in range(3): y = put(y, unit(cloud(N(.18), g, [(0, 200), (.3, 1400), (1, 60)], (.0006, .004), 500, 4200, 3)) + .5 * unit(bubbles(N(.18), 120, (260, 1800), g, 1, 2)), .02 + .34 * i + R(g, 0, .05), R(g, .6, 1))
        return y
    S('eat', 3, eat, -22, 120, 3520)
    S('sizzle', 2, lambda g: unit(nz(N(1.8), g, 2500, 11000, [(0, 0), (.08, 1), (.4, .5), (1, 0)]) * tremor(N(1.8), g, 22, .4)) + .5 * unit(cloud(N(1.8), g, [(0, 40), (.2, 160), (1, 10)], (.0002, .0012), 2000, 11000, 4)), -25, 400, 3530)
    S('fire_ignite', 2, lambda g: unit(tvf(colored(N(1.4), g, -4), env([(0, 90), (.18, 700), (.5, 260), (1, 120)], N(1.4)), .6) * env([(0, 0), (.14, 1), (.4, .4), (1, 0)], N(1.4)) * tremor(N(1.4), g, 13, .4)) + .4 * unit(cloud(N(1.4), g, [(0, 10), (.15, 90), (.6, 30), (1, 4)], (.0003, .002), 1200, 9000, 5)), -17, 40, 3540); S('fire_feed', 2, lambda g: put(wood(g, N(.9), R(g, 190, 260), 1.) + .3 * skin(g, N(.9), 90, .3, 26), .7 * unit(cloud(N(.7), g, [(0, 0), (.1, 160), (.5, 50), (1, 5)], (.0003, .002), 1500, 10000, 5)), .1), -18, 50, 3545)
    # the body: breath and effort, gender-neutral, more air than tone
    S('exhale', 4, lambda g: breath(g, R(g, .55, .75), [(0, 0), (.15, 1), (.5, .5), (1, 0)]), -29, 150, 3550); S('inhale', 4, lambda g: breath(g, R(g, .45, .6), [(0, 0), (.6, 1), (.9, .4), (1, 0)], True), -31, 200, 3555)
    S('effort', 4, lambda g: hum(g, R(g, .16, .26), R(g, 150, 185), [(0, .9), (.2, 1.08), (1, .75)], [(0, 0), (.08, 1), (.5, .5), (1, 0)], .1, .9, sub=.15), -23, 90, 3560); S('hurt', 4, lambda g: hum(g, R(g, .28, .45), R(g, 185, 235), [(0, .85), (.15, 1.25), (.6, 1.), (1, .65)], [(0, 0), (.06, 1), (.4, .7), (1, 0)], .35, .8, sub=.3, rough=.25, rrate=40), -18, 90, 3570)
    S('gasp', 2, lambda g: breath(g, .7, [(0, 0), (.3, 1), (.55, .8), (.7, .1), (1, 0)], True) + .3 * np.pad(breath(g, .3, [(0, 0), (.3, 1), (1, 0)]), (N(.4), 0))[:N(.7)], -22, 150, 3580); S('die', 1, lambda g: np.concatenate([hum(g, .5, 210, [(0, .9), (.2, 1.2), (1, .7)], [(0, 0), (.08, 1), (.6, .6), (1, .15)], .4, .9, sub=.4), breath(g, 1.6, [(0, .1), (.15, .8), (.5, .3), (1, 0)])]), -20, 90, 3590)
    def heart(g): m = N(.62); y = np.zeros(m); y = put(y, skin(g, N(.3), 47, .5, 17), .01, 1.); y = put(y, skin(g, N(.25), 61, .4, 24), .27, .62); return sat(lp(y, 190), 2.4)
    S('heart', 2, heart, -20, 26, 3595)
    return o
@snd('water', kbps=80)
def _():
    o = {}
    def splash(g, d, lo, hi, thud, br): m = N(d); return thud * skin(g, m, 70, .6, 12) + unit(tvf(g.standard_normal(m), env([(0, 700), (.06, hi), (.3, hi * .5), (1, lo)], m), .6, 'bp') * env([(0, 0), (.03, 1), (.18, .5), (.4, .3), (1, 0)], m)) + br * unit(bubbles(m, env([(0, 80), (.1, 900), (.45, 260), (1, 10)], m), (150 if d > 1 else 380, 4200), g, 1, 2, 1.3, 1.5)) + .3 * unit(bubbles(m, env([(0, 0), (.25, 60), (.6, 160), (1, 10)], m), (1200, 6500), g))
    for i in range(3): o[f'small{i}'] = shot(splash(rg(3600 + i), .55, 700, 3800, .1, .9), -21, 120); o[f'med{i}'] = shot(splash(rg(3610 + i), 1.2, 500, 3200, .7, .9), -16, 50); o[f'big{i}'] = shot(splash(rg(3620 + i), 2.3, 320, 2800, 1.5, 1.), -12, 30)
    for i in range(5): g = rg(3630 + i); d = R(g, .8, 1.1); m = N(d); o[f'swim{i}'] = shot(unit(tvf(g.standard_normal(m), env([(0, 400), (.3, 1500), (1, 500)], m), .8, 'bp') * env([(0, 0), (.3, 1), (.6, .4), (1, 0)], m)) * .7 + unit(bubbles(m, env([(0, 40), (.35, 300), (1, 20)], m), (220, 2600), g, 1, 1.8, 1.3)), -21, 70)
    for i in range(4): g = rg(3640 + i); m = N(R(g, .8, 1.5)); o[f'bub{i}'] = shot(lp(bubbles(m, env([(0, 10), (.2, 60), (1, 8)], m), (150, 1100), g, 1, 2.2, 1.8, 1.6), 1500), -23, 70)
    g = rg(3650); m = N(1.5); o['dive0'] = shot(unit(lp(splash(g, 1.5, 200, 1200, 1.4, 1.), 900)) + .5 * unit(bubbles(m, env([(0, 200), (.4, 160), (1, 10)], m), (110, 900), g, 1, 2, 1.8)), -16, 30); m = N(.9); o['surface0'] = shot(splash(g, .9, 700, 3600, .2, .8), -18, 90)
    return o
RT = (1., 7 / 6, 4 / 3, 3 / 2, 7 / 4, 2.)
def litho(g, f, d=2.4, br=1.):
    """struck stone bar: free-free beam partials, slight beating"""
    m = N(d); ex = g.standard_normal(m) * np.exp(-T(m) * 3500) * .25; ex[1] += 2.5; f = f * R(g, .997, 1.003); return unit(modes(ex, [f, f * 1.004, f * 2.756, f * 5.404, f * 8.93], [1.1 * br, 1.3 * br, .45 * br, .16, .06], [1, .5, .42, .22, .12])) + .05 * unit(stone(g, m, 2600, .5))
@snd('ui', kbps=80)
def _():
    o = {}
    for i in range(3): g = rg(3700 + i); o[f'ui_tick{i}'] = shot(knock(g, N(.09), [1900 * R(g, .95, 1.05), 4300, 7100], [.012, .007, .004], [1, .5, .3], 6000) + .3 * wood(g, N(.09), 620, .4), -30, 250)
    for i in range(2): g = rg(3710 + i); o[f'ui_select{i}'] = shot(stone(g, N(.25), 1250, 1.2) + .5 * skin(g, N(.25), 170, .2, 30), -25, 100)
    g = rg(3720); o['ui_open0'] = shot(skin(g, N(.7), 92, .3, 9) + .45 * np.pad(unit(strokes(g, .45, 1, 500, 1900, .4)), (0, N(.7) - N(.45))), -21, 60); o['ui_close0'] = shot(skin(g, N(.4), 122, .25, 16) + .35 * np.pad(unit(strokes(g, .3, 1, 1700, 600, .4)), (0, N(.4) - N(.3))), -23, 70); o['deny0'] = shot(put(skin(g, N(.4), 98, .15, 26), skin(g, N(.25), 82, .15, 26), .11, .9), -22, 55)
    y = np.zeros(N(4.2)); 
    for k, (t, r) in enumerate(((0, 1.), (.17, 1.5), (.42, 7 / 4), (.8, 7 / 3))): y = put(y, litho(rg(3730 + k), 587.3 * r, 3.2), t, .8 - .1 * k)
    y = put(y, skin(g, N(1.4), 73.4, .3, 5), 0, 1.6); o['discover0'] = shot(y, -19, 50); y = np.zeros(N(3.2)); 
    for k, (t, r) in enumerate(((0, 4 / 3), (.22, 2.))): y = put(y, litho(rg(3740 + k), 440 * r, 2.8), t, .8)
    o['objective0'] = shot(put(y, skin(g, N(1.), 98, .3, 8), 0, 1.2), -21, 60)
    y = np.zeros(N(5.5)); 
    for t, a in ((0, 1.), (.5, .6), (1.05, 1.2)): y = put(y, skin(g, N(1.6), 65, .35, 4.5) + .2 * unit(nz(N(1.6), g, 200, 1500, [(0, 1), (.03, .1), (1, 0)])), t, 1.6 * a)
    for k, (t, r) in enumerate(((1.05, 1.), (1.3, 1.5), (1.62, 2.), (2.1, 7 / 3))): y = put(y, litho(rg(3750 + k), 293.7 * r, 3.2), t, .7)
    v = voice(N(4.2), rg(3760), [(0, 72), (.2, 73.4), (1, 73.4)], .175, [(0, dict(mouth=.4)), (.5, dict(mouth=1.7, tongue=.5, tpos=.5)), (1, dict(mouth=.5))], [(0, 0), (.25, .8), (.7, .7), (1, 0)], oq=.4, sub=.35, jit=.4, breath=.1, lipfc=2200); o['named0'] = shot(put(y, unit(v) * .5, 1.05), -18, 45)
    g = rg(3770); o['skill0'] = shot(put(litho(g, 440, 1.6) * .7, litho(g, 660, 1.4), .13, .6)[:N(1.6)], -23, 100); o['omen0'] = shot(unit(lp(colored(N(5.), g, -5), 140) * env([(0, 0), (.3, 1), (1, 0)], N(5.))) + .5 * unit(voice(N(5.), g, [(0, 55), (.5, 58), (1, 52)], .5, [(0, dict(mouth=.4)), (.5, dict(mouth=1.4, tongue=.6))], [(0, 0), (.4, 1), (1, 0)], sub=.5, jit=.5, breath=.3, lipfc=700)), -22, 28)
    return o
if __name__ == '__main__':
    import time
    for nm in sys.argv[1].split(','): t0 = time.time(); f, m = SETS[nm]; y = f(); m = dict(m); save('s_' + nm, y, kind='shots', sr=m.pop('sr', 32000), **m); print(f'{nm} {len(y)} slices {sum(len(v) for v in y.values())/SR:.1f}s of audio, {time.time()-t0:.1f}s')
