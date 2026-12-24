"""Ambience beds (seamless, circular) and natural one-shots. audio_ambience.py name[,name] | list"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from audio_dsp import *
import scipy.fft as sf
R = lambda g, a, b: g.uniform(a, b)
SOFT = {}
def snd(name, **meta):
    def d(f): SOFT[name] = (f, meta); return f
    return d
def cn(n, g, pts):
    """circular shaped noise"""
    X = sf.rfft(g.standard_normal(n)); f = np.fft.rfftfreq(n, 1 / SR); hz, db = zip(*pts); w = 10 ** (np.interp(np.log(np.maximum(f, 5)), np.log(hz), db) / 20); w[f < 14] = 0; y = sf.irfft(X * w, n); return y / y.std()
def cw(n, hz, g, floor=0., k=1.):
    """circular slow random curve, unit variance, band-limited near hz"""
    m = max(3, int(n / SR * hz * 2)); j = np.arange(1, m + 1); a = np.exp(-.5 * (j / (m * .5)) ** 2) * g.standard_normal(m) ; b = np.exp(-.5 * (j / (m * .5)) ** 2) * g.standard_normal(m); X = np.zeros(4096 if m < 2000 else 65536, complex)[: ]; L = len(X); X = np.zeros(L // 2 + 1, complex); m2 = min(m, L // 2 - 1); X[1:m2 + 1] = a[:m2] + 1j * b[:m2]; y = sf.irfft(X, L); y /= y.std(); return np.interp(np.arange(n) * L / n, np.arange(L + 1), np.append(y, y[0]))
def am(n, hz, g, depth=.5): return np.exp(depth * cw(n, hz, g) - depth * depth / 2)
def cfilt(f, x):
    """run a causal filter circularly (warm start on one wrap)"""
    k = min(len(x), SR * 2); return f(np.concatenate([x[-k:], x]))[k:]
FIR = {}
def space(kind, g):
    if kind not in FIR: FIR[kind] = {'forest': lambda: ir(1.5, rg(5), 4200, 700, .012, 1.), 'open': lambda: ir(.7, rg(6), 5000, 1200, .02, .5), 'cave': lambda: ir(3.6, rg(7), 5200, 500, .018, 2.)}[kind]()
    return FIR[kind]
class Scene:
    """stereo scene with a shared reverb; everything wraps"""
    def __init__(s, sec, g, kind='forest'): s.n = N(sec); s.b = np.zeros((2, s.n)); s.w = np.zeros((2, s.n)); s.g = g; s.k = kind
    def put(s, x, t, d=10., pan=None, gain=1., wet=1.):
        """d metres: level, air loss and direct/reverberant ratio follow distance"""
        pan = s.g.uniform(-1, 1) if pan is None else pan; x = far(x, d) if d > 8 else x; a = gain / (1 + d / 6.) ; add(s.b, x, t, a, pan * min(1, .35 + 14 / (d + 10))); add(s.w, x, t, gain / (1 + (d / 6.) ** .62) * .32 * wet, pan * .5)
    def bed(s, l, r=None, a=1.): s.b[0] += a * l; s.b[1] += a * (l if r is None else r)
    def out(s, tgt=-24., lo=30., pk=.8):
        r = conv(s.w, space(s.k, s.g)); y = s.b + wrap(r, s.n); y = np.stack([cfilt(lambda q: hp(q, lo), c) for c in y]); i, m = lufs(y); y = y * 10 ** ((tgt - i) / 20); p = np.abs(y).max(); return y if p < pk else np.stack([limit(c, pk) for c in y])
# ---------------------------------------------------------------- insects
def tone_pulse(g, f, d, dirt=.25, sweep=-.03, h2=.12):
    """one wing closure: file teeth striking a harp resonance; slightly noisy phase, never a clean sine"""
    n = N(d); u = np.linspace(0, 1, n); e = np.sin(np.pi * np.clip(u, 0, 1)) ** .8 * (1 - .35 * u); fr = f * (1 + sweep * u + .004 * wander(n, 400, g)); p = 2 * np.pi * np.cumsum(fr) / SR; x = np.sin(p) + h2 * np.sin(2 * p + 1) + .3 * h2 * np.sin(3 * p); tooth = 1 + dirt * np.sign(np.sin(p / 1.)) * wander(n, 900, g) * .5; return e * x * tooth
def cricket(g, dur, f=4600., pulses=4, pr=34., cr=2.2, reg=.05):
    n = N(dur); y = np.zeros(n); t = R(g, 0, .3); P = [tone_pulse(g, f * R(g, .996, 1.004), .55 / pr) for _ in range(6)]
    while t < dur - pulses / pr - .05:
        for k in range(pulses): q = P[g.integers(6)]; i = N(t + k / pr * R(g, .99, 1.01)); y[i:i + len(q)] += q * (.55 + .45 * min(1, k / 2)) * R(g, .85, 1)
        t += 1 / cr * (1 + reg * g.standard_normal()) + (R(g, .3, 2.) if g.random() < .06 else 0)
    return y
def katydid(g, dur, lo=6500., hi=13000., tick=3., burst=.12, tr=190.):
    """broadband rasp: every tooth strike is a damped impulse"""
    n = N(dur); y = np.zeros(n); t = R(g, .1, .6); fr = [R(g, lo, hi) for _ in range(4)]
    while t < dur - burst * 2:
        for b in range(g.integers(1, 4)):
            m = N(burst * R(g, .7, 1.2)); ex = np.zeros(m); k = np.cumsum(1 / tr * (1 + .1 * g.standard_normal(int(burst * tr * 1.4)))) * SR; k = k[(k < m - 1) & (k >= 0)].astype(int); ex[k] = g.uniform(.4, 1, len(k)) * np.linspace(.4, 1, len(k)); q = modes(ex, fr, [.0025, .002, .003, .0018], [1, .7, .5, .6]); i = N(t); mm = min(m, n - i); y[i:i + mm] += q[:mm]; t += burst * 1.25
        t += R(g, .7, 1.4) / tick
    return y
def cicada(g, dur, f=5200., rate=165., swell=None, q=.0045):
    """tymbal: two clicks per muscle cycle ringing an abdominal cavity, with slow swell and rate drift"""
    n = N(dur); r = rate * (1 + .035 * wander(n, .5, g)) * env([(0, .72), (.15, 1), (.85, 1.02), (1, .7)] if swell else 1., n); ph = np.cumsum(r) / SR; k = np.flatnonzero(np.diff(np.floor(ph)) > 0); ex = np.zeros(n); ex[k] = g.uniform(.6, 1, len(k)); k2 = np.minimum(k + (SR / rate * .37 * (1 + .05 * g.standard_normal(len(k)))).astype(int), n - 1); ex[k2] -= g.uniform(.3, .7, len(k2)); y = modes(ex, [f, f * 1.31, f * .62, f * 1.93], [q * 1.4, q, q * .8, q * .6], [1, .6, .25, .25]); y = hp(y, 1500, 4); a = env(swell, n) if swell else 1.; return unit(y + .12 * bp(g.standard_normal(n), f * .7, f * 1.5) * np.abs(lp(y, 300)) * 3) * a
def hopper(g): d = R(g, .5, 1.6); return katydid(g, d + .6, 5200, 11500, 9, .05, 420) * env([(0, .3), (.7, 1), (1, .2)], N(d + .6))
def buzz_fly(g, f0=None, dur=None):
    """beetle or dragonfly passing the ear: wingbeat harmonics, doppler and pan handled by pitch bend"""
    dur = dur or R(g, 1.8, 3.4); n = N(dur); f0 = f0 or R(g, 42, 125); u = np.linspace(-1, 1, n); c = R(g, -.2, .2); dop = 1 - .035 * np.tanh((u - c) * 5); f = f0 * dop * (1 + .03 * wander(n, 5, g)); p = 2 * np.pi * np.cumsum(f) / SR; w = np.maximum(0, np.sin(p)) ** 3 + .5 * np.maximum(0, np.sin(p + 2.4)) ** 5; x = hp(w, 60) + .35 * bp(g.standard_normal(n), 900, 6500) * w; x = x + .4 * steepen(norm(x, 1), 6); return unit(bp(x, 80, 7000, 1)) * (1 / (1 + ((u - c) * 6) ** 2)) * (1 + .2 * wander(n, 9, g))
# ---------------------------------------------------------------- frogs
def frog(g, kind, f=None):
    def pulsed(rate, d, fr, t60, a, up=0., e=((0, 0), (.1, 1), (.8, .8), (1, 0)), irr=.04):
        n = N(d); r = env([(0, rate), (1, rate * (1 + up))], n); ph = np.cumsum(r) / SR; k = np.flatnonzero(np.diff(np.floor(ph)) > 0); k = np.clip(k + (irr * SR / rate * g.standard_normal(len(k))).astype(int), 0, n - 1); ex = np.zeros(n); ex[k] = g.uniform(.7, 1, len(k)); ex = lp(ex, 5000) * 5 + .02 * g.standard_normal(n) * env([(0, 0), (.2, 1), (1, 0)], n); return modes(ex, fr, t60, a) * env(list(e), n)
    s = R(g, .9, 1.12)
    if kind == 'creak': return pulsed(R(g, 28, 46), R(g, .5, 1.1), [1250 * s, 2100 * s, 640 * s], [.02, .012, .02], [1, .5, .4], .5)
    if kind == 'croak': return pulsed(R(g, 62, 92), R(g, .25, .45), [390 * s, 820 * s, 1500 * s, 2400 * s], [.035, .02, .015, .01], [1, .7, .35, .15], -.15)
    if kind == 'bull': n = N(R(g, .7, 1.1)); return pulsed(R(g, 84, 104), n / SR, [175 * s, 260 * s, 690 * s, 1150 * s], [.08, .06, .03, .02], [1, .8, .3, .2], .12, ((0, 0), (.3, .7), (.6, 1), (1, 0)))
    if kind == 'peep': n = N(R(g, .09, .16)); f = (f or R(g, 2300, 3100)); u = np.linspace(0, 1, n); fr = f * (.93 + .1 * u); p = 2 * np.pi * np.cumsum(fr) / SR; return (np.sin(p + .5 * np.sin(p * .5)) + .1 * np.sin(2 * p)) * np.sin(np.pi * u ** .7) * (1 + .15 * wander(n, 90, g))
    if kind == 'bonk': n = N(.16); f = (f or R(g, 420, 760)); ex = np.zeros(n); ex[2] = 1; ex += .05 * g.standard_normal(n) * np.exp(-np.arange(n) / 100); return modes(ex, [f, f * 2.03, f * 3.4], [.07, .04, .02], [1, .3, .15]) * (1 + .0 * f)
    if kind == 'trill': return pulsed(R(g, 16, 24), R(g, 1.4, 3.), [1750 * s, 1840 * s, 3500 * s], [.045, .05, .015], [1, .8, .15], .1, ((0, 0), (.25, .8), (.9, 1), (1, 0)))
    if kind == 'whoop': n = N(R(g, .25, .4)); u = np.linspace(0, 1, n); u_, o = glottis(n, [(0, 190 * s), (.6, 330 * s), (1, 520 * s)], g, .6, jit=.5); return tract(u_ * np.sin(np.pi * u ** 1.4), .11, [(0, dict(mouth=.6)), (1, dict(mouth=1.8))], lipfc=2400) * 3
    if kind == 'snore': return pulsed(R(g, 22, 30), R(g, .8, 1.4), [480 * s, 930 * s, 1650 * s], [.03, .02, .012], [1, .7, .3], -.25, ((0, 0), (.2, .8), (.7, 1), (1, 0)), .12)
# ---------------------------------------------------------------- flyers with unfamiliar songs
def syl(g, d, con, base, rich=.03, br=.12, rough=0., rr=70., L=.055):
    n = N(d); f = env([(t, base * v) for t, v in con], n) * 2 ** (wander(n, 25, g) * .12 / 12); P = env([(0, 0), (.12, 1), (.7, .85), (1, 0)], n); r = 1 - rough + rough * rattle(n, rr, g, .2, 3) * 1.3 if rough else 1.; sx = syrinx(n, np.where(P > .08, .15 + .1 * P * (1 if np.isscalar(r) else np.clip(r, .2, 1)), -.1), np.clip(rich + .25 * (1 - P), 0, .6), f * 24000 / 2380.); sx = np.diff(sx, prepend=0) * P * r; y = tract(unit(sx), L, [(0, dict(mouth=.7)), (.5, dict(mouth=1.8)), (1, dict(mouth=.7))], inj=shaped(n, g, ((400, -20), (base, 0), (base * 3, -6), (15000, -24))) * P * br, lipfc=3800); return fade(unit(y) * P, .002, .006)
def flyer(kind, g):
    p = []; t = .01; A = lambda x, a=1.: p.append((t, x, a)); s = R(g, .93, 1.08)
    if kind == 0:   # hollow bell pair, slightly out of tune with itself
        for v, d in ((1., .42), (1.41, .34), (.94, .7))[:g.integers(2, 4)]: x = syl(g, d, [(0, v * .985), (.2, v), (1, v * .97)], 1080 * s, .12, .08); y2 = syl(g, d, [(0, v * 1.01), (1, v * 1.015)], 1080 * s * 1.498, .3, .05); A(x + .3 * y2); t += d + R(g, .05, .2)
    elif kind == 1:   # wooden ratchet speeding into a whoop
        r = 7.
        while r < 34: m = N(.05); ex = g.standard_normal(m) * np.exp(-np.arange(m) / 30); c = modes(ex, [1450 * s, 2900 * s, 610 * s], [.016, .008, .02], [1, .5, .5]); A(unit(c) * .8, .3 + r / 50); t += 1 / r; r *= 1.13
        A(syl(g, .42, [(0, .5), (.7, 1.25), (1, 1.9)], 700 * s, .05), 1.); t += .45
    elif kind == 2:   # falling drops
        for i in range(g.integers(2, 6)): A(syl(g, R(g, .07, .13), [(0, 3.3), (.25, 1.5), (1, .75)], 1050 * s * R(g, .9, 1.1), .1, .05), R(g, .6, 1)); t += R(g, .09, .22)
        A(syl(g, .5, [(0, 1.6), (.3, .9), (1, .62)], 1000 * s, .02, .1, .5, 44), .8); t += .55
    elif kind == 3:   # rasping trill
        for i in range(g.integers(1, 4)): d = R(g, .35, .8); A(syl(g, d, [(0, .9), (.5, 1.1), (1, .95)], 2050 * s, .0, .3, .85, R(g, 52, 76)), 1); t += d + R(g, .1, .3)
    elif kind == 4:   # deep breathed hoots
        for i in range(g.integers(3, 6)): d = R(g, .28, .5); n = N(d); f = env([(0, 290 * s), (.2, 338 * s), (1, 296 * s)], n); P = env([(0, 0), (.25, 1), (.7, .8), (1, 0)], n); q = 2 * np.pi * np.cumsum(f) / SR; x = (np.sin(q) + .16 * np.sin(2 * q + .4) + .07 * np.sin(3 * q)) * P * (1 + .2 * wander(n, 24, g)) + .1 * unit(bp(g.standard_normal(n), 240, 900)) * P; A(unit(x), [.7, 1, .9, .8, .7, .6][i]); t += d + R(g, .12, .3)
    elif kind == 5:   # descending laugh
        m = g.integers(8, 14); b = 2500 * s
        for i in range(m): u = i / m; d = .075 + .07 * u; A(syl(g, d, [(0, .8), (.35, 1.2), (1, .82)], b * (1 - .52 * u), .03, .15, .2, 90), 1 - .45 * u); t += d + .035 + .08 * u
    elif kind == 6:   # long wire note, then a whip
        d = R(g, 1.1, 1.8); A(syl(g, d, [(0, .97), (.8, 1.0), (1, 1.07)], 1550 * s, .4, .05), .55); t += d - .01; A(syl(g, .11, [(0, 1.1), (.5, 2.4), (1, 4.4)], 1550 * s, .02, .3), 1.3); t += .3
        if g.random() < .6: A(syl(g, .1, [(0, 1), (1, .7)], 2100 * s, .02), .4); t += .14; A(syl(g, .1, [(0, 1), (1, .7)], 1900 * s, .02), .4); t += .14
    elif kind == 7:   # wandering warble
        v = 1.
        for i in range(g.integers(5, 10)): d = R(g, .07, .3); w = np.clip(v * 2 ** (g.choice([-7, -5, -3, -1, 2, 4, 6, 9]) / 12), .6, 1.9); A(syl(g, d, [(0, v), (R(g, .3, .7), w), (1, w * R(g, .95, 1.05))], 1650 * s, R(g, 0, .3), .08, .3 if g.random() < .25 else 0, 60), R(g, .6, 1)); v = w; t += d + (R(g, .0, .03) if g.random() < .6 else R(g, .08, .2))
    elif kind == 8:   # chitter
        for i in range(g.integers(9, 20)): d = R(g, .02, .045); A(syl(g, d, [(0, 1.3), (1, .75)], 4700 * s * R(g, .92, 1.08), .1, .3, 0, 70, .03), R(g, .4, 1)); t += d + R(g, .018, .05)
    elif kind == 9:   # knock and croak
        for i in range(3): m = N(.08); ex = g.standard_normal(m) * np.exp(-np.arange(m) / 40); A(unit(modes(ex, [540 * s, 1300 * s, 2300 * s], [.05, .02, .01], [1, .5, .2])) * .7, .8); t += .13
        d = R(g, .5, .8); A(syl(g, d, [(0, .8), (.4, 1.05), (1, .7)], 520 * s, .0, .3, .9, 38, .12), 1.); t += d
    y = np.zeros(N(t + .12))
    for a, x, k in p: i = N(a); m = min(len(x), len(y) - i); y[i:i + m] += k * x[:m]
    return y
def shot(x, tgt=-18., lo=60., pk=.9): x = fade(dc(np.asarray(x, float), lo), .002, .02); i, m = lufs(x); return limit(x * 10 ** ((tgt - m) / 20), pk)
# ================================================================ BEDS
@snd('forest_day', kbps=128)
def _():
    g = rg(11); S = Scene(30, g); n = S.n
    for i in range(5): f = R(g, 3900, 7400); x = cicada(g, 30.6, f, R(g, 110, 230)) * am(N(30.6), .11, g, .75); L = N(.6); x[:L] = x[:L] * np.linspace(0, 1, L) ** .5; x[-L:] *= np.linspace(1, 0, L) ** .5; S.put(x, R(g, 0, 30), R(g, 45, 110), None, .55)
    for i in range(9): S.put(cricket(g, R(g, 9, 22), R(g, 3300, 6400), g.integers(2, 7), R(g, 24, 60), R(g, 1.1, 3.)), R(g, 0, 30), R(g, 12, 60), None, .5)
    for i in range(5): S.put(katydid(g, R(g, 8, 18), tick=R(g, .8, 2.4), tr=R(g, 130, 260)), R(g, 0, 30), R(g, 14, 50), None, .8)
    for i in range(7): S.put(unit(hopper(g)), R(g, 0, 30), R(g, 18, 50), None, .1)
    for i in range(16): S.put(unit(frog(g, 'peep')), R(g, 0, 30), R(g, 25, 70), None, .16)
    for c in range(2): S.b[c] += .012 * cn(n, g, ((60, -4), (200, 0), (700, -7), (2500, -5), (6000, -7), (12000, -22))) * am(n, .3, g, .4)
    for i in range(80): S.put(shot(bubbles(N(.12), 40, (900, 2600), g) + .2 * bp(clicks(N(.12), 60, g), 600, 5000), -20), R(g, 0, 30), R(g, 4, 30), None, .12)
    return S.out(-27)
@snd('dawn', kbps=128)
def _():
    g = rg(12); S = Scene(30, g); n = S.n; T = {k: [flyer(k, rg(900 + k * 10 + j)) for j in range(3)] for k in range(10)}
    for i in range(46): k = int(g.choice([0, 2, 3, 4, 5, 6, 7, 7, 8, 9])); S.put(unit(T[k][g.integers(3)]), R(g, 0, 30), R(g, 55, 190), None, 1.2, 1.7)
    for i in range(6): S.put(cricket(g, R(g, 8, 18), R(g, 3000, 4800), 3, 28, R(g, .9, 2.)), R(g, 0, 30), R(g, 25, 70), None, .35)
    for i in range(40): S.put(unit(frog(g, 'peep')), R(g, 0, 30), R(g, 40, 90), None, .22)
    for c in range(2): S.b[c] += .012 * cn(n, g, ((60, -2), (200, 0), (800, -9), (2500, -12), (6000, -16), (12000, -30))) * am(n, .3, g, .3)
    return S.out(-28)
def night(g, sec, nc, nk, fr, open_):
    S = Scene(sec, g, 'open' if open_ else 'forest'); n = S.n
    for i in range(nc): S.put(cricket(g, R(g, sec * .5, sec * .95), R(g, 2300, 5400), g.integers(2, 6), R(g, 20, 44), R(g, 1.2, 2.8), .03), R(g, 0, sec), R(g, 6, 75) if i > 2 else R(g, 5, 9), None, .55)
    for i in range(3): f = R(g, 2900, 3900); m = N(sec); x = np.zeros(m); q = [tone_pulse(g, f * R(g, .997, 1.003), .014) for _ in range(8)]; k = 0.; 
    # tree crickets: continuous trills that breathe
    for i in range(4):
        f = R(g, 2500, 3700); r = R(g, 38, 56); d = R(g, 6, 13); m = N(d); x = np.zeros(m); q = [tone_pulse(g, f * R(g, .996, 1.004), .6 / r) for _ in range(8)]
        for t in np.arange(.01, d - .05, 1 / r): j = N(t * (1 + 0)) ; z = q[g.integers(8)]; x[j:j + len(z)] += z * R(g, .85, 1)
        S.put(x * env([(0, 0), (.1, 1), (.9, .9), (1, 0)], m), R(g, 0, sec), R(g, 25, 80), None, .5)
    for i in range(nk): S.put(katydid(g, R(g, 10, sec * .9), R(g, 5200, 7000), R(g, 9000, 13500), R(g, .8, 2.), R(g, .06, .16), R(g, 120, 300)), R(g, 0, sec), R(g, 8, 45), None, .9)
    for kind, c, d0, d1, a in fr:
        v = [unit(frog(g, kind)) for _ in range(4)]; per = R(g, 1.1, 2.6)
        for i in range(c): S.put(v[g.integers(4)] * R(g, .6, 1), R(g, 0, sec), R(g, d0, d1), None, a)
    for c in range(2): S.b[c] += .01 * cn(n, g, ((50, 0), (180, 0), (700, -10), (2500, -18), (6000, -24), (12000, -36))) * am(n, .25, g, .4)
    return S.out(-27)
@snd('forest_night', kbps=128)
def _(): return night(rg(13), 30, 13, 7, [('peep', 60, 15, 70, .22), ('creak', 9, 15, 60, .28), ('bonk', 26, 20, 60, .3), ('trill', 5, 25, 70, .28), ('snore', 5, 35, 80, .3)], False)
@snd('open_night', kbps=112)
def _(): return night(rg(14), 26, 8, 2, [('peep', 12, 60, 140, .3), ('croak', 6, 60, 140, .4)], True)
@snd('open_day', kbps=112)
def _():
    g = rg(15); S = Scene(26, g, 'open'); n = S.n
    for i in range(24): S.put(unit(hopper(g)), R(g, 0, 26), R(g, 6, 50), None, .13)
    for i in range(6): S.put(cricket(g, R(g, 6, 16), R(g, 4800, 7800), g.integers(5, 12), R(g, 50, 90), R(g, .5, 1.4)), R(g, 0, 26), R(g, 14, 60), None, .4)
    for i in range(3): S.put(cicada(g, R(g, 7, 12), R(g, 6200, 8200), R(g, 220, 300), [(0, 0), (.3, 1), (.8, .8), (1, 0)]), R(g, 0, 26), R(g, 60, 140), None, .5)
    for i in range(8): S.put(buzz_fly(g, R(g, 110, 230)), R(g, 0, 26), R(g, 4, 14), None, .05)
    for c in range(2): S.b[c] += .02 * cn(n, g, ((60, -3), (200, 0), (700, -7), (2500, -6), (5000, -5), (9000, -11), (14000, -24))) * am(n, .5, g, .5)
    return S.out(-29)
@snd('swamp', kbps=128)
def _():
    g = rg(16); S = Scene(30, g); n = S.n
    for kind, c, d0, d1, a in [('creak', 26, 8, 50, .3), ('croak', 40, 8, 50, .34), ('bull', 14, 15, 60, .5), ('bonk', 40, 10, 50, .3), ('snore', 12, 14, 60, .32), ('peep', 40, 14, 60, .2), ('whoop', 9, 25, 70, .4)]:
        v = [unit(frog(g, kind)) for _ in range(5)]
        for i in range(c): S.put(v[g.integers(5)] * R(g, .6, 1), R(g, 0, 30), R(g, d0, d1), None, a)
    for i in range(6): S.put(cricket(g, R(g, 9, 20), R(g, 3000, 5200), 3, 30, R(g, 1.2, 2.4)), R(g, 0, 30), R(g, 20, 60), None, .4)
    for i in range(5): S.put(buzz_fly(g, R(g, 330, 560), R(g, 2, 4)), R(g, 0, 30), R(g, 2, 6), None, .035)   # mosquito
    for i in range(30): S.put(bubbles(N(.8), R(g, 6, 22), (160, 900), g, 1, 1.6, 1.5), R(g, 0, 30), R(g, 4, 25), None, .5)   # marsh gas
    for c in range(2): S.b[c] += .012 * cn(n, g, ((50, 0), (180, 0), (700, -8), (2500, -14), (6000, -20), (12000, -34))) * am(n, .3, g, .4)
    return S.out(-27)
def rustle_field(S, g, count, lo, hi, d=(.3, 1.4), a=.3, dist=(4, 30)):
    for i in range(count): m = N(R(g, *d)); c = lo * (hi / lo) ** g.random(); x = bp(g.standard_normal(m), c * .6, min(c * 1.8, 20000)) * np.sin(np.pi * np.linspace(0, 1, m) ** R(g, .5, 1.1)) ** 2 * (1 + .6 * wander(m, 22, g)); S.put(unit(x) * .3, R(g, 0, S.n / SR), R(g, *dist), None, a)
@snd('wind_canopy', kbps=112)
def _():
    g = rg(17); S = Scene(24, g); n = S.n
    for c in range(2): S.b[c] += .05 * cn(n, g, ((60, -6), (250, -2), (800, -1), (2200, 0), (4200, -2), (8000, -9), (14000, -22))) * am(n, .35, g, .35) * am(n, 5, g, .12) + .02 * cn(n, g, ((3000, -20), (5000, 0), (9000, -6), (14000, -20))) * am(n, 1.4, g, .8)
    rustle_field(S, g, 260, 1400, 7500, a=.3); return S.out(-24)
@snd('wind_grass', kbps=112)
def _():
    g = rg(18); S = Scene(20, g, 'open'); n = S.n
    for c in range(2): S.b[c] += .05 * cn(n, g, ((60, -8), (300, -8), (1200, -7), (3200, -1), (5600, 0), (9000, -5), (14000, -16))) * am(n, .5, g, .4) * am(n, 7, g, .18)
    rustle_field(S, g, 220, 3200, 9500, (.15, .8), .22, (2, 16)); return S.out(-25)
@snd('wind_rock', kbps=112)
def _():
    g = rg(19); S = Scene(26, g, 'open'); n = S.n
    for c in range(2): S.b[c] += .09 * cn(n, g, ((30, -4), (90, 0), (260, -3), (700, -8), (2000, -18), (6000, -32))) * am(n, .3, g, .5) * am(n, 3, g, .2)
    for i in range(7):   # aeolian tones: Strouhal shedding off edges, frequency rides the gust
        f0 = R(g, 180, 760); e = am(n, .22, g, .5); f = f0 * e ** .6; x = cn(n, g, ((100, -10), (400, 0), (2000, -6), (8000, -20))); y = cfilt(lambda q: q, tvf(x, f, 22., 'bp')); a = np.clip(e - .75, 0, None) ** 1.3; add(S.b, unit(y) * a, 0, .03, R(g, -.9, .9)); add(S.w, unit(y) * a, 0, .02, R(g, -.9, .9))
    return S.out(-25)
@snd('surf', kbps=128)
def _():
    g = rg(20); S = Scene(34, g, 'open'); n = S.n; t = 0.
    for c in range(2): S.b[c] += .035 * cn(n, g, ((30, -2), (80, 0), (300, -5), (1000, -10), (4000, -20), (10000, -34))) * am(n, .15, g, .35)
    k = 0
    while t < 33:
        big = R(g, .5, 1.); d = R(g, 6.5, 9.); m = N(d); u = np.linspace(0, 1, m); br = R(g, .22, .3); pan = R(g, -.6, .6)
        roll = shaped(m, g, ((30, -3), (90, 0), (300, -4), (900, -14), (3000, -30))) * env([(0, 0), (br * .8, .7), (br + .03, 1), (.55, .25), (1, 0)], m)
        crash = shaped(m, g, ((60, -8), (250, -1), (800, 0), (2200, -3), (6000, -10), (13000, -24))) * env([(0, 0), (br - .05, .03), (br, 1), (br + .1, .55), (.6, .12), (1, 0)], m) * (1 + .3 * wander(m, 9, g))
        wash = tvf(shaped(m, g, ((300, -12), (1500, -2), (4000, 0), (9000, -5), (15000, -16))), env([(0, 6000), (br, 9000), (.6, 5200), (1, 2600)], m), .7) * env([(0, 0), (br, .1), (br + .16, .8), (.7, .4), (1, 0)], m) * (1 + .5 * wander(m, 14, g) * np.linspace(.3, 1, m))
        fizz = .5 * bubbles(m, env([(0, 0), (br, 10), (br + .25, 900), (.75, 500), (1, 0)], m), (1800, 9000), g, .4) + bp(clicks(m, env([(0, 0), (br + .1, 60), (br + .35, 2200), (.8, 900), (1, 0)], m), g, (.0002, .0008)), 2500, 12000) * .5
        for q, (x, a, w) in enumerate(((unit(roll), .11, 0), (unit(crash), .085, .35), (unit(wash), .05, .8), (unit(fizz), .02, .9))):
            add(S.b, x, t, a * big, pan * .5 + w * .5); add(S.b, np.roll(x, N(.021 * (q + 1))), t + .05 * q, a * big, pan * .5 - w * .5)
        t += R(g, 4.2, 6.4); k += 1
    return S.out(-22, 24)
@snd('volcano', kbps=112)
def _():
    g = rg(21); S = Scene(28, g, 'open'); n = S.n
    for c in range(2): S.b[c] += .1 * cn(n, g, ((18, -2), (34, 0), (80, -5), (220, -14), (900, -30), (5000, -50))) * am(n, .4, g, .7) * am(n, 4.5, g, .3) + .012 * cn(n, g, ((200, -14), (800, -3), (2600, 0), (6000, -6), (12000, -20))) * am(n, .5, g, .9)
    for i in range(12): m = N(R(g, 1.5, 3.5)); s = np.arange(m) / SR; x = lp(colored(m, g, -6), R(g, 90, 260)) * np.exp(-s * R(g, 1.2, 2.6)) * np.clip(s / .03, 0, 1); S.put(unit(x) * .6, R(g, 0, 28), R(g, 20, 60), None, R(g, .3, .9))
    for i in range(16): m = N(R(g, .5, 1.6)); x = modes(clicks(m, env([(0, 40), (1, 4)], m), g, (.0004, .002)), [R(g, 300, 700), R(g, 900, 1500), R(g, 1800, 3200)], [.03, .02, .012], [1, .8, .5]); S.put(unit(x) * .1, R(g, 0, 28), R(g, 20, 70), None, .4)
    return S.out(-22, 18)
@snd('cave', kbps=96)
def _():
    g = rg(22); S = Scene(26, g, 'cave'); n = S.n
    for c in range(2): S.b[c] += .03 * cn(n, g, ((25, -3), (55, 0), (140, -6), (500, -20), (2000, -34), (8000, -48))) * am(n, .2, g, .4)
    for f, q, a in ((61, 30, .03), (92.5, 34, .02), (138, 40, .012), (217, 45, .006)):
        for c in range(2): x = cn(n, g, ((20, 0), (400, 0))); y = cfilt(lambda z: tvf(z, float(f * R(g, .99, 1.01)), float(q), 'bp'), x); S.b[c] += a * unit(y) * am(n, .13, g, .6)
    for i in range(20): S.put(unit(drip(g, 1)) * .3, R(g, 0, 26), R(g, 8, 40), None, .35, 2.5)
    return S.out(-31, 24)
def drip(g, kind):
    n = N(.35); y = np.zeros(n); s = np.arange(n) / SR
    if kind == 0: f = R(g, 500, 1700); ex = g.standard_normal(n) * np.exp(-s * 3000); y = modes(ex, [f, f * 1.7, f * 2.9], [.018, .012, .007], [1, .5, .3]) + .3 * bp(ex, 1500, 9000)   # leaf
    else:
        ex = g.standard_normal(n) * np.exp(-s * 2500); y = .12 * bp(ex, 1200, 9000)
        for k in range(g.integers(1, 4)): f = R(g, 700, 2500); t0 = R(g, .008, .045) + .03 * k; u = np.maximum(s - t0, 0); y += np.sin(2 * np.pi * f * (u + 2.2 * u * u)) * np.exp(-u * R(g, 28, 70)) * (s > t0) * R(g, .3, 1) * np.clip(u / .001, 0, 1)
    return y
def rain(g, sec, rate, kinds, bed, tgt, loud=1.):
    S = Scene(sec, g, 'open'); n = S.n
    for c in range(2):
        x = np.zeros(n)
        for (lo, hi, wid, a, r) in kinds: k = clicks(n, rate * r, g, wid, 3.2); x += a * cfilt(lambda z: bp(z, lo, hi, 1), k)
        S.b[c] += x * .5 + bed[1] * cn(n, g, bed[0]) * am(n, .5, g, .12) * am(n, 6, g, .06)
    return S
@snd('rain_leaves', kbps=128)
def _():
    g = rg(23); S = rain(g, 16, 1500, [(900, 5000, (.0004, .003), 1.2, 1.), (350, 1500, (.001, .006), 1.6, .25), (3500, 12000, (.0002, .0007), .7, 2.)], (((100, -16), (500, -6), (1800, 0), (5000, -1), (9000, -6), (15000, -16)), .05), -24)
    D = [unit(drip(g, 0)) for _ in range(24)]
    for i in range(420): S.put(D[g.integers(24)] * g.random() ** 2, R(g, 0, 16), R(g, 2, 14), None, .12)
    return S.out(-23, 80)
@snd('rain_ground', kbps=112)
def _(): g = rg(24); return rain(g, 14, 1900, [(500, 3200, (.0006, .004), 1.1, 1.), (180, 800, (.002, .008), 1.4, .3), (2500, 9000, (.0002, .0008), .5, 1.2)], (((80, -10), (300, -3), (1100, 0), (3000, -4), (7000, -10), (14000, -24)), .06), -24).out(-23, 50)
@snd('rain_water', kbps=112)
def _():
    g = rg(25); S = rain(g, 14, 900, [(1500, 9000, (.0003, .0015), .6, 1.)], (((200, -18), (900, -7), (3000, 0), (8000, -2), (14000, -9)), .035), -24)
    for c in range(2): S.b[c] += .5 * bubbles(S.n, 420, (1100, 9500), g, .5, 1.2, 1.3, 1.1)
    return S.out(-24, 150)
@snd('underwater', kbps=96)
def _():
    g = rg(26); S = Scene(22, g, 'cave'); n = S.n
    for c in range(2): S.b[c] += .06 * cn(n, g, ((22, -3), (60, 0), (180, -7), (500, -20), (1500, -38), (8000, -60))) * am(n, .3, g, .5) + .0015 * cn(n, g, ((300, -10), (900, 0), (2500, -12), (8000, -34))) * am(n, .8, g, .8)
    for i in range(26): m = N(R(g, .5, 2.)); S.put(lp(bubbles(m, R(g, 8, 34), (110, 900), g, 1, 2., 1.8), 1400), R(g, 0, 22), R(g, 2, 14), None, .22)
    for i in range(6): S.put(lp(cw(N(1.6), 30, g) * np.hanning(N(1.6)), 90), R(g, 0, 22), 5, None, .08)
    return S.out(-26, 20)
# mono point sources
def mono(S, t, lo=30.): y = S.out(t, lo); return y
def flow(g, sec, spec, rate, fr, ba, na, mod=(.7, .25), q=1.2, sl=1.5):
    n = N(sec); w = cn(n, g, spec) * am(n, mod[0], g, mod[1]) * am(n, 7, g, .14); b = np.zeros(n)
    for k in range(4): m = bubbles(n, rate / 4 * am(n, 1.3, g, .6), (fr[0] * R(g, .8, 1.3), fr[1]), g, 1, 1.3, q, sl); b += m * am(n, .6, g, .35)
    return na * w + ba * unit(b)
def m_out(y, t, lo=35.): y = cfilt(lambda q: hp(q, lo), y); i, _ = lufs(y); return limit(y * 10 ** ((t - i) / 20), .8)
@snd('river', kbps=80, mono=1)
def _(): g = rg(31); return m_out(flow(g, 18, ((40, -8), (120, -3), (400, 0), (1100, -2), (3000, -7), (8000, -17), (14000, -30)), 700, (260, 3800), .8, 1.), -22)
@snd('stream', kbps=80, mono=1)
def _(): g = rg(32); return m_out(flow(g, 18, ((80, -18), (300, -6), (900, 0), (2500, -4), (7000, -11), (14000, -24)), 300, (420, 4600), 1., .38, (1., .35), 2.2, 1.3), -23, 90)
@snd('fall_near', kbps=80, mono=1)
def _(): g = rg(33); n = N(14); y = flow(g, 14, ((30, -3), (80, 0), (250, -2), (900, -2), (2600, -4), (7000, -9), (14000, -20)), 1600, (500, 7000), .22, 1., (.5, .12)); y += .5 * cn(n, g, ((25, 0), (60, 0), (150, -10), (400, -30))) * am(n, 5, g, .5) + .3 * unit(cfilt(lambda z: bp(z, 900, 9000, 1), clicks(n, 2600, g, (.0004, .003)))); return m_out(y, -20, 24)
@snd('fall_far', kbps=64, mono=1)
def _(): g = rg(34); n = N(14); y = cn(n, g, ((25, -2), (60, 0), (160, -2), (420, -6), (1000, -15), (2500, -28), (8000, -50))) * am(n, .4, g, .22) * am(n, 3, g, .16); return m_out(y, -22, 22)
@snd('lake', kbps=80, mono=1)
def _():
    g = rg(35); sec = 22; n = N(sec); S = Scene(sec, g, 'open'); t = 0.
    while t < sec - .1:
        d = R(g, .7, 1.7); m = N(d); e = env([(0, 0), (.25, 1), (.5, .45), (1, 0)], m); x = .5 * unit(tvf(colored(m, g, -3), env([(0, 300), (.25, 1500), (1, 420)], m), 1.1)) * e + 1.1 * unit(bubbles(m, 90 * e + .5, (210, 1500), g, 1, 1.6, 2., 1.7)) * e ** .5; S.put(x * R(g, .4, 1), t, R(g, 2, 9), None, .4); t += R(g, .5, 1.5)
    y = S.out(-26, 60).mean(0) + .004 * cn(n, g, ((60, 0), (300, -4), (1500, -12), (6000, -26))); return m_out(y, -25, 60)
@snd('fire', kbps=80, mono=1)
def _():
    g = rg(36); sec = 18; n = N(sec); y = .5 * cn(n, g, ((30, -4), (70, 0), (180, -4), (500, -14), (2000, -26), (8000, -40))) * am(n, 2.2, g, .5) * am(n, 9, g, .35) + .1 * cn(n, g, ((500, -12), (2000, -2), (5000, 0), (10000, -6), (15000, -16))) * am(n, 1.1, g, .7); B = np.zeros((2, n))
    for i in range(int(sec * 11)):
        a = g.random() ** 4.5; m = N(.09); s = np.arange(m) / SR; f = R(g, 700, 5200) * (1.2 - .7 * a); ex = g.standard_normal(m) * np.exp(-s * R(g, 1500, 6000)); x = modes(ex, [f, f * 1.83, f * .47], [.012, .006, .02], [1, .6, .8 * a]) + .5 * hp(ex, 2500); add(B, unit(x), R(g, 0, sec), .06 + 2.2 * a, 0)
        if a > .35:
            for j in range(g.integers(2, 9)): add(B, unit(hp(ex * R(g, .2, .6), 3000)), R(g, 0, sec) if g.random() < .2 else (i / 11 + R(g, 0, .3)) % sec, .12, 0)
    return m_out(y + B[0] * .5, -24, 28)
@snd('hotspring', kbps=72, mono=1)
def _(): g = rg(37); n = N(14); y = unit(bubbles(n, 60 * am(n, .8, g, .7), (95, 900), g, 1, 2.2, 1.3, 2.)) + .4 * unit(bubbles(n, 160 * am(n, .6, g, .5), (600, 4000), g, 1, 1.4, 1.)) + .25 * cn(n, g, ((300, -14), (1500, -3), (4500, 0), (9000, -5), (14000, -14))) * am(n, .5, g, .4); return m_out(y, -24, 50)
# ================================================================ ONE-SHOT BANKS
@snd('flyers', kbps=72, bank=1)
def _(): return {f'f{k}_{j}': shot(flyer(k, rg(900 + k * 10 + j)), -18, 180 if k != 4 else 120) for k in range(10) for j in range(3)}
@snd('insects', kbps=80, bank=1)
def _():
    o = {}
    for i in range(3): g = rg(40 + i); d = R(g, 6, 9); o[f'cicada{i}'] = shot(cicada(g, d, [4300, 5600, 3500][i], [140, 205, 96][i], [(0, 0), (.1, .15), (.45, 1), (.8, .85), (1, 0)]), -20, 500)
    for i in range(3): g = rg(50 + i); o[f'cricket{i}'] = shot(cricket(g, 4., [4400, 3500, 5200][i], [4, 3, 6][i], [32, 26, 48][i], [2.3, 1.6, 1.5][i]), -22, 800)
    for i in range(2): g = rg(55 + i); o[f'katydid{i}'] = shot(katydid(g, 3.6, tick=2.4, tr=[160, 240][i]), -23, 1500)
    for i in range(4): g = rg(60 + i); o[f'buzz{i}'] = shot(buzz_fly(g, [38, 52, 96, 150][i]), -20, 60)
    for i in range(3): g = rg(65 + i); o[f'hop{i}'] = shot(hopper(g), -23, 1500)
    return o
@snd('frogs', kbps=72, bank=1)
def _(): return {f'{k}{j}': shot(frog(rg(70 + 10 * i + j), k), -19, 80) for i, k in enumerate(('creak', 'croak', 'bull', 'peep', 'bonk', 'trill', 'whoop', 'snore')) for j in range(3)}
def creak(g):
    """trunk stress: stick-slip pulses through long wooden modes"""
    d = R(g, .9, 2.2); n = N(d); r = env([(0, R(g, 14, 30)), (.5, R(g, 40, 90)), (1, R(g, 12, 26))], n) * 2 ** (wander(n, 5, g) * .3); ph = np.cumsum(r) / SR; k = np.flatnonzero(np.diff(np.floor(ph)) > 0); ex = np.zeros(n); ex[k] = g.uniform(.4, 1, len(k)); f = R(g, 210, 340); return modes(ex + .004 * g.standard_normal(n), [f, f * 1.63, f * 2.7, f * 4.4, f * 6.9], [.05, .04, .03, .018, .01], [1, .9, .7, .5, .3]) * env([(0, 0), (.2, .8), (.6, 1), (1, 0)], n)
def crack(g, big=1.):
    n = N(.5 + .5 * big); s = np.arange(n) / SR; y = np.zeros(n); t = 0.
    for i in range(int(g.integers(2, 5) * (1 + big * 2))):
        m = N(.09); ex = g.standard_normal(m) * np.exp(-np.arange(m) / SR * R(g, 700, 2500)); f = R(g, 500, 2400) / (1 + .7 * big); c = modes(ex, [f, f * 2.1, f * 3.7], [.02, .012, .007], [1, .7, .5]) + .5 * hp(ex, 1200); j = N(t); k = min(m, n - j); y[j:j + k] += unit(c)[:k] * R(g, .3, 1) * (1. if i == 0 else .5)
        t += g.exponential(.03 + .05 * big)
        if t > n / SR - .1: break
    return y
def rocks(g, d=2.6, big=1.):
    n = N(d); y = np.zeros(n)
    for i in range(int(26 * d)): u = g.random() ** 1.5; m = N(.14); f = R(g, 260, 2600) / big ** .5; ex = g.standard_normal(m) * np.exp(-np.arange(m) / SR * 2200); c = modes(ex, [f, f * 1.72, f * 2.9, f * 4.6], [.03, .024, .016, .01], [1, .8, .6, .4]) + .9 * pop_(m, R(g, 60, 130)) * g.random() ** 2; j = N(u * (d - .15)); y[j:j + m] += unit(c) * g.random() ** 2.5 * (1 - u * .7)
    return y + .12 * unit(shaped(n, g, ((80, -4), (300, 0), (1500, -6), (6000, -20)))) * env([(0, .1), (.15, 1), (1, 0)], n)
def pop_(m, f): s = np.arange(m) / SR; return np.sin(2 * np.pi * f * (s + .01 * (1 - np.exp(-s * 60)))) * np.exp(-s * 26)
@snd('nature', kbps=80, bank=1)
def _():
    o = {}
    for i in range(6): o[f'dripleaf{i}'] = shot(drip(rg(200 + i), 0), -22, 150)
    for i in range(6): o[f'dripwater{i}'] = shot(drip(rg(210 + i), 1), -21, 200)
    for i in range(4): o[f'creak{i}'] = shot(creak(rg(220 + i)), -20, 90)
    for i in range(4): o[f'twig{i}'] = shot(crack(rg(230 + i), 0.), -17, 120)
    for i in range(3): o[f'crack{i}'] = shot(crack(rg(240 + i), 1.), -13, 50)
    for i in range(3): g = rg(250 + i); m = N(.7); y = pop_(m, R(g, 90, 150)) + .4 * unit(bp(clicks(m, env([(0, 700), (.25, 90), (1, 0)], m), g), 900, 6000)); o[f'fall{i}'] = shot(y, -20, 50)
    for i in range(4): g = rg(260 + i); d = R(g, .7, 1.5); m = N(d); y = bp(clicks(m, 900 * np.clip(tremor(m, g, 5, .7), 0, 2) * np.sin(np.pi * np.linspace(0, 1, m)), g, (.0004, .003)), 900, 8000) + .15 * bp(g.standard_normal(m), 1500, 6500) * np.sin(np.pi * np.linspace(0, 1, m)) ** 2; o[f'rustle{i}'] = shot(y, -20, 200)
    for i in range(3): o[f'rockfall{i}'] = shot(rocks(rg(270 + i), [2.2, 3., 3.6][i], 1.5), -15, 40)
    for i in range(3): g = rg(280 + i); m = N(R(g, 2, 3.4)); f = env([(0, 280), (.5, R(g, 420, 640)), (1, 250)], m) * 2 ** (wander(m, 2, g) * .2); y = tvf(colored(m, g, -3), f, 24., 'bp') + .4 * tvf(colored(m, g, -3), f * 1.52, 26., 'bp'); o[f'whistle{i}'] = shot(y * env([(0, 0), (.45, 1), (1, 0)], m), -22, 100)
    for i in range(2): g = rg(290 + i); d = 4.6; m = N(d); y = np.zeros(m); a = unit(creak(rg(291 + i))) * .5; y[:len(a)] += a; c = unit(crack(g, 1.)); y[N(1.1):N(1.1) + len(c)] += c * 1.2; sw = unit(bp(clicks(m, env([(0, 0), (.25, 0), (.55, 4200), (.68, 9000), (.8, 1500), (1, 40)], m), g, (.0005, .004)), 400, 7000)) * env([(0, 0), (.25, .02), (.6, .8), (.7, 1), (.85, .2), (1, 0)], m); y += sw; j = N(3.05); q = pop_(N(1.2), 44); y[j:j + len(q)] += 4 * q; y[j:j + N(1.2)] += unit(rocks(g, 1.2, 3.))[:N(1.2)] * .4; o[f'treefall{i}'] = shot(y, -11, 24)
    for i in range(2): g = rg(300 + i); m = N(4.5); y = unit(shaped(m, g, ((80, -8), (400, -2), (1500, 0), (5000, -3), (12000, -14)))) * env([(0, 0), (.12, .4), (.25, 1), (.6, .6), (1, 0)], m) * (1 + .3 * wander(m, 11, g)) + .6 * unit(bubbles(m, env([(0, 90), (.3, 500), (1, 60)], m), (120, 2400), g, 1, 2)) * env([(0, .8), (.3, 1), (1, .1)], m); o[f'geyser{i}'] = shot(y, -14, 40)
    return o
# thunder: Ribner & Roy. every segment of a tortuous channel radiates an N-wave; delays, directivity and air absorption make crack, claps and rumble
def thunder(g, dist, dur, branch=3, height=4500.):
    n = N(dur); segs = []
    def path(p, d, L, w):
        p = np.array(p, float); d = np.array(d, float); s = 0.
        while s < L and p[2] > 0:
            l = g.exponential(9.) + 3; d = d + g.normal(0, .3, 3); d[2] -= .08; d /= np.linalg.norm(d); q = p + d * l; segs.append((*(p + q) / 2, *d, l, w)); p = q; s += l
            if w > .5 and g.random() < .004 * branch: path(p, d + g.normal(0, .8, 3), L * .3, .3)
    path((0, g.uniform(-300, 300), height), (0, 0, -1), 14000, 1.); m_ = [q for q in segs if q[7] == 1.]; sh = m_[-1][:2]; segs[:] = [(q[0] - sh[0] + dist, q[1] - sh[1], *q[2:]) for q in segs]; path((dist, 0, height), (g.normal(), g.normal(), .1), 5000, .5); S_ = np.array(segs); P = S_[:, :3] - np.array([0, 0, 1.7]); P[:, 0] -= P[-1, 0] * 0; r = np.linalg.norm(P, axis=1); cosang = np.abs(np.sum(P * S_[:, 3:6], 1) / r); amp = S_[:, 6] * S_[:, 7] * np.exp(-(cosang / .42) ** 2) / r + .06 * S_[:, 6] * S_[:, 7] / r; t = r / C; t0 = t.min() - .05; y = np.zeros(n)
    edges = np.quantile(r, np.linspace(0, 1, 13)); T = .0035 * (1 + dist / 2500.) ** .5; k = N(T); nw = lambda k: np.interp(np.linspace(-1, 1, 2 * k), [-1, -.94, .94, 1], [0, 1, -1, 0])
    for a, b in zip(edges[:-1], edges[1:]):
        m = (r >= a) & (r <= b); im = np.zeros(n); i = ((t[m] - t0) * SR).astype(int); ok = i < n; np.add.at(im, i[ok], amp[m][ok] * g.uniform(.5, 1.3, ok.sum())); rm = (a + b) / 2; y += lp(lp(ss.fftconvolve(im, nw(int(k * g.uniform(.45, 1.7))))[:n], np.clip(9e5 / rm, 90, 9000), 1), np.clip(3e6 / rm, 200, 18000), 1)
    e = np.zeros(N(3.5)); 
    for q in range(26): j = N(R(g, .15, 3.4)); e[j] += R(g, -1, 1) * np.exp(-j / SR * 1.1) * .4
    e = lp(e, 420, 1) * 3; e[0] += 1; y = ss.fftconvolve(y, e)[:n]; y = y / np.abs(y).max(); return y * env([(0, 1), (.7, 1), (1, 0)], n)
@snd('thunder', kbps=80, bank=1, sr=24000)
def _():
    o = {}
    for i in range(3):
        g = rg(400 + i); x = norm(thunder(g, [160, 320, 520][i], 7.5, 5), 1); n = len(x); T0 = N(.05); m = n - T0; s = np.arange(m) / SR
        tear = bp(clicks(m, env([(0, 0), (.004, 9000), (.05, 2600), (.16, 300), (1, 0)], m), g, (.0002, .003), 2.), 350, 11000) * np.exp(-s * [5, 7, 9][i]); hit = tvf(g.standard_normal(m), 260 + 9000 * np.exp(-s * 14), .6) * np.exp(-s * 9) + 1.4 * np.sin(2 * np.pi * 46 * (s + .03 * (1 - np.exp(-s * 20)))) * np.exp(-s * 6); k = [1., .75, .45][i]; x = .55 * x; x[T0:] += k * (.5 * norm(tear, 1) + .7 * norm(hit, 1)); o[f'near{i}'] = shot(sat(squash(norm(x, 1), .22, 2.4, .001, .12), 1.6), -10, 18, .9)
    for i in range(4): x = thunder(rg(410 + i), [2300, 3600, 5200, 7600][i], [9, 9.5, 10, 9][i], 4); o[f'far{i}'] = shot(squash(norm(x, 1), .22, 2., .01, .2), -16, 16, .92)
    return o
@snd('earth', kbps=72, bank=1, sr=24000)
def _():
    o = {}
    for i in range(2):
        g = rg(420 + i); d = 9.; n = N(d); s = np.arange(n) / SR; y = 2.2 * lp(colored(n, g, -6), 120) * np.exp(-s * .75) * np.clip(s / .015, 0, 1) + 1.6 * np.sin(2 * np.pi * 31 * (s + .03 * (1 - np.exp(-s * 12)))) * np.exp(-s * 2.2); y = unit(y)
        for k in range(8): m = N(2.); q = lp(colored(m, g, -5), R(g, 150, 700)) * np.exp(-np.arange(m) / SR * R(g, 2, 5)); j = N(R(g, .2, 5)); y[j:j + m] += unit(q) * R(g, .2, .7)
        y += .22 * unit(shaped(n, g, ((100, -4), (500, 0), (2000, -5), (7000, -16)))) * env([(0, .4), (.1, 1), (1, 0)], n) + .3 * np.pad(unit(rocks(g, 5., 2.5)), (N(2), N(2)))[:n] * env([(0, 0), (.3, 1), (1, 0)], n); o[f'eruption{i}'] = shot(sat(squash(norm(y, 1), .2, 2.5, .003, .2), 1.8), -10, 17, .95)
    for i in range(2): g = rg(425 + i); n = N(7.); y = colored(n, g, -7) ; y = lp(y, 95) * tremor(n, g, 7, .45) * env([(0, 0), (.15, 1), (.6, .8), (1, 0)], n); y = unit(y) + .12 * unit(rocks(g, 7., 2.)); o[f'quake{i}'] = shot(sat(norm(y, 1), 1.8), -14, 17, .9)
    return o
if __name__ == '__main__':
    import time
    if sys.argv[1] == 'list': print(' '.join(SOFT)); sys.exit()
    for nm in sys.argv[1].split(','):
        t0 = time.time(); f, m = SOFT[nm]; y = f(); m = dict(m); bank = m.pop('bank', 0); mo = m.pop('mono', 0); save(('s_' if bank else 'b_') + nm, y if bank else {'loop': y}, kind='shots' if bank else 'bed', stereo=not (bank or mo), sr=m.pop('sr', 32000), **m); print(f'{nm} {time.time()-t0:.1f}s')
