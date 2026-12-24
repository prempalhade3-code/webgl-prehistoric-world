"""Sparse adaptive score: bone flute (jet-drive waveguide), frame drums, throat drone, bone horn, stone bars. audio_music.py group[,group]"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from audio_dsp import *
from audio_voices import voice, breathy, R
from audio_ambience import shot, cn, am, m_out
from audio_foley import skin, litho, put, T, RT, nz
@njit(cache=True)
def _flute(f, p, noise, sr):
    """breath jet -> cubic jet nonlinearity -> bore with a lossy open end (Cook/Verge style)"""
    n = len(f); B = np.zeros(4096); J = np.zeros(4096); y = np.zeros(n); lpz = 0.; dx = 0.; dy = 0.; last = 0.; ap = 0.
    for i in range(n):
        L = sr / f[i] - 1.55; k = i % 4096
        def_ = i - L; j = int(np.floor(def_)); fr = def_ - j; b = (B[j % 4096] * (1 - fr) + B[(j + 1) % 4096] * fr) if j >= 0 else 0.
        lpz += .52 * (b - lpz); r = -lpz; x = r - dx + .995 * dy; dx = r; dy = x   # end reflection, DC blocked
        pd = p[i] * (1 + noise[i]) - .5 * x; J[k] = pd; dj = i - L * .32; q = int(np.floor(dj)); w = dj - q; u = (J[q % 4096] * (1 - w) + J[(q + 1) % 4096] * w) if q >= 0 else 0.
        u = max(-1., min(1., u * (u * u - 1.))); B[k] = u + .5 * x; y[i] = .3 * B[k]
    return y
def pitch(x):
    x = x * np.hanning(len(x)); X = np.abs(np.fft.rfft(x, 1 << 18)); f = np.fft.rfftfreq(1 << 18, 1 / SR); m = (f > 120) & (f < 2400); return f[m][np.argmax(X[m])]
CAL = {}
def tune(f0):
    """measure the model's sounding pitch and correct the bore"""
    k = round(np.log2(f0 / 440) * 24)
    if k not in CAL:
        c = 1.
        for _ in range(4): n = N(.7); s = pitch(_flute(np.full(n, f0 * c), np.full(n, .86), .02 * rg(1).standard_normal(n), float(SR))[N(.3):]); c *= np.clip(f0 / s, .5, 2.) if .45 < s / f0 < 2.4 else 1.
        CAL[k] = c
    return CAL[k]
def phrase(g, root, notes):
    """notes: (scale ratio, seconds, gap). slurs glide, tails fall, breath leads the tone"""
    n = N(sum(d + q for _, d, q in notes) + 1.2); f = np.zeros(n); p = np.zeros(n); t = N(.12); pf = None
    for r, d, q in notes:
        m = N(d); F = root * r * tune(root * r); u = np.linspace(0, 1, m); c = F * (1 - .035 * np.exp(-u * d * 13)) * (1 - .02 * np.clip((u - .85) / .15, 0, 1)); vib = np.clip((u * d - .5) / .8, 0, 1) * .006 * np.sin(2 * np.pi * (4.3 + .4 * g.random()) * u * d + g.random() * 6)
        f[t:t + m] = c * (1 + vib + .0016 * wander(m, 6, g)); a = env([(0, .0 if pf is None or q > .02 else .6), (min(.25, .09 / d), .98), (.5, .88), (.88, .8), (1, .0 if q > .02 else .6)], m); p[t:t + m] = a * (1 + 6 * vib); t += m + N(q); pf = F
    i = np.flatnonzero(f); f = np.interp(np.arange(n), i, f[i]); f = lp(np.concatenate([np.full(2000, f[0]), f]), 28, 1)[2000:]; p = np.maximum(lp(p, 30, 1), 0); no = .055 * bp(g.standard_normal(n), 300, 6000) + .02 * g.standard_normal(n); y = _flute(f, p, no, float(SR)); air = unit(bp(g.standard_normal(n), 900, 6500, 1)) * p ** 1.5; y = dc(y, 80) * np.clip(p / .85, 0, 1) ** 1.4; y = unit(y) + .09 * air + .12 * unit(peak(lp(g.standard_normal(n), 3000), float(root * 2), 6, 14) * p); return fade(y, .01, .2)
G = {}
def grp(f): G[f.__name__] = f; return f
@grp
def flute():
    A = [[(0, 1.6, .02), (2, .7, 0), (3, 2.4, .5), (1, 2.0, .1)], [(3, 1.2, 0), (4, .5, 0), (3, 1.9, .4), (0, 2.6, .1)], [(5, 2.2, 0), (4, .6, 0), (2, 2.6, .1)], [(1, .4, 0), (2, 2.4, .6), (1, .5, 0), (0, 2.8, .1)], [(0, .8, .15), (3, .8, .15), (5, 3., .1)], [(4, 2.6, .5), (3, .4, 0), (1, 2.4, .1)]]
    return {f'flute{i}': shot(phrase(rg(5000 + i), 587.33 if i % 2 else 440.5, [(RT[k], d, q) for k, d, q in a]), -20, 90) for i, a in enumerate(A)}
@grp
def drums():
    o = {}
    for i in range(3): g = rg(5100 + i); m = N(2.2); y = 1.3 * skin(g, m, 58, .5, 3.6) + .45 * skin(g, m, 58 * 1.593, .4, 7) + .28 * skin(g, m, 58 * 2.136, .3, 10) + .16 * skin(g, m, 58 * 2.65, .3, 13) + .1 * unit(nz(m, g, 250, 2600, [(0, 1), (.02, .2), (1, 0)])); o[f'low{i}'] = shot(y, -17, 32)
    for i in range(3): g = rg(5110 + i); m = N(1.1); y = skin(g, m, 104, .3, 8) + .5 * skin(g, m, 166, .2, 13) + .25 * unit(nz(m, g, 700, 4200, [(0, 1), (.03, .15), (1, 0)])); o[f'tap{i}'] = shot(y, -21, 60)
    for i in range(2): g = rg(5120 + i); m = N(.9); o[f'brush{i}'] = shot(unit(nz(m, g, 500, 5200, [(0, 0), (.3, 1), (1, 0)]) * np.clip(1 + .5 * wander(m, 30, g), 0, 2)), -28, 150)
    for i in range(6): o[f'stone{i}'] = shot(litho(rg(5130 + i), 440.5 * RT[i], 3.2, 1.2), -23, 150)
    return o
@grp
def drone():
    o = {}; g = rg(5200)
    def throat(g, d, f0, hi, ch=.03, L=.19): n = N(d); P = env([(0, 0), (.22, .8), (.5, 1), (.75, .8), (1, 0)], n); s = [(i / 8, dict(mouth=.7 + .8 * g.random(), tongue=R(g, .45, .85), tpos=R(g, .4, .75))) for i in range(9)]; a = voice(n, g, f0, L, s, P, oq=.36, sub=[(0, .1), (.5, .45), (1, .15)], jit=.35, shim=.25, chaos=ch, breath=.08, lipfc=1900, drift=.12, dhz=.8); w = tvf(a, env([(i / 6, f0 * k) for i, k in enumerate(hi)], n), 26., 'bp'); return unit(a) + .55 * unit(w) * P
    o['calm0'] = shot(throat(g, 16, 73.4, (8, 9, 10, 8, 12, 9, 8)), -23, 45); o['calm1'] = shot(throat(rg(5201), 15, 73.4, (6, 8, 9, 12, 10, 8, 6)), -23, 45)
    n = N(16); g = rg(5202); o['breath0'] = shot(sum(unit(tvf(colored(n, g, -3), f, 14., 'bp')) * am(n, .3, g, .6) for f in (146.8, 220.2, 293.7, 440.5)) * env([(0, 0), (.3, 1), (.7, .8), (1, 0)], n), -25, 60)
    g = rg(5203); n = N(14); y = unit(throat(g, 14, 55., (5, 6, 5, 7, 6, 5, 5), .25, .32)) + .8 * unit(throat(g, 14, 58.3, (4, 5, 6, 5, 4, 5, 4), .3, .3)) + .7 * unit(lp(colored(n, g, -5), 90) * am(n, .8, g, .5)) * env([(0, 0), (.4, 1), (1, 0)], n); o['dread0'] = shot(y, -21, 28)
    for i in range(3): g = rg(5210 + i); d = [5.5, 6.5, 7.5][i]; n = N(d); f = [(0, 49), (.12, 55), (.5, 55 * [1, 7 / 6, .943][i]), (.85, 55 * [1.5, 1, .89][i]), (1, 48)]; P = [(0, 0), (.12, .7), (.55, 1), (.85, .7), (1, 0)]; a = voice(n, g, f, 1.9, [(0, dict(mouth=.5)), (.5, dict(mouth=1.8)), (1, dict(mouth=.6))], P, oq=.6, sub=.12, jit=.4, chaos=.06, breath=.15, lipfc=520, lipr=.93, rgl=.9, damp=.6); o[f'horn{i}'] = shot(unit(steepen(norm(a, 1), [(0, 3), (.55, 22), (1, 3)])) + .4 * np.tanh(2 * np.sin(2 * np.pi * np.cumsum(env(f, n)) / 2 / SR)) * env(P, n), -18, 24)
    return o
if __name__ == '__main__':
    import time
    for k in sys.argv[1].split(','): t0 = time.time(); y = G[k](); save('m_' + k, y, kind='music', sr=32000 if k != 'drone' else 24000, kbps=72); print(f'{k} {time.time()-t0:.1f}s', CAL if k == 'flute' else '')
