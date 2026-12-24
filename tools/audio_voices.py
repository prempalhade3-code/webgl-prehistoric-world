"""Creature voices by source-filter modelling. audio_voices.py species [type]  -> .cache/audio/v_<species>.npz
Each layer is a glottal (or syrinx) source with cycle-level irregularity driving a waveguide tract scaled to the animal's body."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from audio_dsp import *
def voice(n, g, f0, L, shapes, press=1., oq=.55, sub=0., sub3=0., jit=.6, shim=.5, chaos=0., breath=.12, rough=0., rrate=24., rirr=.5, rsharp=4., lipfc=700., lipr=.85, drift=.35, dhz=3., spec=((60, -8), (250, 0), (900, -1), (2500, -8), (6000, -18), (12000, -30)), ipos=.12, rgl=.82, damp=.45, bamp=None):
    """pressure-driven voice. breath = turbulence gated by the glottis, rough = depth of the throat-flutter AM"""
    f = env(f0, n) * 2 ** (wander(n, dhz, g) * drift / 12); p = env(press, n); u, o = glottis(n, f, g, oq, sub, sub3, jit, shim, chaos); ro = env(rough, n); r = 1 - ro + ro * rattle(n, rrate, g, rirr, rsharp) * 1.25 if np.any(ro) else 1.
    nz = shaped(n, g, spec) * env(breath, n) * (.35 + .9 * np.clip(o, 0, 1.2)) * r * (p if bamp is None else env(bamp, n)); return tract(u * p * r + .25 * nz, L, shapes, inj=nz * .6, ipos=ipos, lipfc=lipfc, lipr=lipr, rgl=rgl, damp=damp)
def breathy(n, g, L, shapes, amp, spec=((80, -10), (400, 0), (2500, -2), (7000, -10), (14000, -24)), flut=0., frate=18., ipos=.35, lipfc=1500., wet=0., fr=(500, 3500)):
    a = env(amp, n); f = env(flut, n); r = 1 - f + f * rattle(n, frate, g, .7, 3.) * 1.3; x = shaped(n, g, spec) * a * r * (1 + .18 * wander(n, 9, g)); y = unit(tract(x * .3, L, shapes, inj=x, ipos=ipos, lipfc=lipfc, rgl=.35, damp=.3, lipr=.7, hf=.03)); 
    if wet: y = y + wet * spit(n, 60 * a ** 1.5 + 1, g, fr) * 1.5
    return y * .3
def chest(x, f, t60=.25, amt=.5):
    """body cavity modes excited by the voice itself"""
    return x + amt * unit(modes(x, f, [t60 * (f[0] / k) ** .5 for k in f], [1 / (1 + i * .5) for i in range(len(f))])) * np.sqrt(np.mean(x * x))
def subv(n, g, f, a, drive=2.2): p = 2 * np.pi * np.cumsum(env(f, n) * 2 ** (wander(n, 4, g) * .5 / 12)) / SR; return np.tanh(drive * np.sin(p) * env(a, n)) / np.tanh(drive)
def pop(n, g, t, f=70., a=1.):
    """glottal release / jaw thump"""
    y = np.zeros(n); i = N(t); m = min(N(.35), n - i); s = np.arange(m) / SR; y[i:i + m] = a * (np.sin(2 * np.pi * f * (s + .012 * (1 - np.exp(-s * 40)))) * np.exp(-s * 16) + .3 * bp(g.standard_normal(m), 200, 2500) * np.exp(-s * 60)); return y
def slap(x, g, amt=.2):
    """ground bounce and first scatter so the voice sits outdoors"""
    y = x.copy()
    for d, a in ((.0061, .5), (.013, -.3), (.021, .35), (.034, -.22), (.047, .2), (.071, .13)): k = N(d * g.uniform(.85, 1.2)); y[k:] += amt * a * lp(x, 2500, 1)[:-k]
    return y
def finish(x, g, drive=1.6, asym=.12, tgt=-13., th=.35, ratio=2.5, lo=16., sl=.2, a=.004, b=.06, warm=0.):
    x = norm(dc(x, lo), 1.); x = squash(x, th, ratio, .004, .09); x = sat(norm(x, 1.), drive, asym); x = dc(slap(x, g, sl), lo)
    if warm: x = tilt(x, -warm)
    x = fade(x, a, b); i, m = lufs(x); x = x * 10 ** ((tgt - m) / 20); return limit(x, .92)
def R(g, a, b): return g.uniform(a, b)
SP = {}
def sp(name): 
    def d(f): SP[name] = f; return f
    return d
def seq(parts, total):
    y = np.zeros(N(total))
    for t, x, a in parts: i = N(t); m = min(len(x), len(y) - i); y[i:i + m] += a * x[:m]
    return y
# ======================================================================= TYRANT
def ty_roar(g, dur=5.2, king=0., short=False):
    """inhale -> glottal burst -> swelling body (chest pulse, torn mid voice, biphonic upper voice switching regimes) -> second surge -> subharmonic collapse -> rattling growl tail"""
    k = 1 - .15 * king; ti = 0. if short else R(g, .62, .85); n = N(dur); T = lambda s: min(s / dur, 1.); on = ti + .02; pk = on + (R(g, .1, .16) if short else R(g, .5, .8)); e1 = pk + (dur - pk) * R(g, .42, .52); br = pk + (e1 - pk) * R(g, .4, .55); e2 = e1 + (dur - e1) * .42
    P = [(0, 0), (T(on), 0), (T(on + .05), .5), (T(on + (pk - on) * .5), .55), (T(pk), 1), (T(br - .1), .8), (T(br), .42), (T(br + .16), .95), (T(e1), .5), (T(e2), .22), (.92, .1), (1, 0)]
    jaw = [(0, dict(mouth=1.2, throat=.8)), (T(on), dict(mouth=.45, throat=.9, tongue=.3)), (T(pk), dict(mouth=6.5, throat=1.5, larynx=.3)), (T(br), dict(mouth=3.2, throat=1.2, tongue=.35, tpos=.45)), (T(br + .2), dict(mouth=5.5, throat=1.4, tongue=.1)), (T(e1), dict(mouth=2.6, throat=1.2, tongue=.45)), (T(e2), dict(mouth=1.1, throat=1., tongue=.6)), (1, dict(mouth=.5, throat=.8, tongue=.5))]
    f = R(g, .92, 1.1) * k; tr = tremor(n, g, 5.5, .2); Pt = env(P, n) * tr; bend = 2 ** (wander(n, 2.2, g) * 1.1 / 12)
    A = voice(n, g, env([(0, 34 * f), (T(on), 34 * f), (T(pk), 60 * f), (T(br), 47 * f), (T(br + .2), 55 * f), (T(e1), 42 * f), (T(e2), 30 * f), (1, 21 * f)], n) * bend, 1.75, jaw, Pt, oq=.5, sub=[(0, .2), (T(pk), .3), (T(e1), .7), (1, .5)], jit=1.2, shim=.8, chaos=regime(n, g, [(0, 0), (T(pk), .2), (T(e1), .4), (1, .5)]), breath=.15, rough=[(0, .3), (T(pk), .35), (T(e1), .75), (1, .97)], rrate=[(0, 27), (T(pk), 30), (T(e1), 22), (T(e2), 14), (1, 6)], rirr=.8, lipfc=380)
    fb = env([(0, 84 * f), (T(on), 92 * f), (T(on + .1), 128 * f), (T(pk), 236 * f), (T(br - .08), 205 * f), (T(br), 132 * f), (T(br + .18), 214 * f), (T(e1), 112 * f), (T(e2), 66 * f), (1, 44 * f)], n) * bend
    B = voice(n, g, fb, 1.12, jaw, Pt ** 1.2, oq=.6, sub=regime(n, g, [(0, .1), (T(pk), .6), (T(e1), .95), (1, .8)], .2, .1), sub3=regime(n, g, [(0, 0), (T(pk), .2), (T(e1), .6), (1, 0)], .15, 0), jit=1.3, shim=.8, chaos=regime(n, g, [(0, .1), (T(on + .1), .25), (T(pk), .6), (T(br), .8), (T(e1), .6), (1, .3)], .16, .08), breath=[(0, .06), (T(pk), .22), (T(e1), .3), (1, .25)], rough=[(0, .1), (T(pk), .25), (T(e1), .6), (1, .9)], rrate=[(0, 34), (T(e1), 24), (1, 8)], lipfc=[(0, 700), (T(pk), 420), (1, 900)], drift=.7, dhz=7)
    hf = R(g, 2.55, 2.95); up = env([(0, 0), (T(on), 0), (T(on + .16), .12), (T(pk), .8), (T(pk + .25), 1), (T(br - .05), .5), (T(br), .1), (T(br + .2), .85), (T(e1 - .1), .2), (T(e2), 0), (1, 0)], n) * tr
    Cc = voice(n, g, fb * hf, .46, [(0, dict(mouth=.8)), (T(pk), dict(mouth=3.4, tongue=.55, tpos=.62)), (T(br), dict(mouth=1.4, tongue=.5)), (T(br + .2), dict(mouth=3, tongue=.4, tpos=.7)), (1, dict(mouth=1))], up, oq=.72, sub=regime(n, g, .8, .12, .1), sub3=regime(n, g, .5, .12, 0), jit=1.6, shim=.8, chaos=regime(n, g, [(0, .3), (T(pk), .5), (T(br), 1), (1, .8)], .11, .05), breath=.25, rough=.35, rrate=[(0, 38), (1, 24)], lipfc=1100, drift=1.4, dhz=8)
    hiss = breathy(n, g, .8, [(0, dict(mouth=1, tongue=.6)), (T(pk), dict(mouth=5, tongue=.4)), (1, dict(mouth=1, tongue=.7))], Pt ** 1.3, ((90, -10), (350, 0), (900, 0), (2200, -7), (5000, -15), (12000, -30)), flut=[(0, .2), (T(e1), .7), (1, .97)], frate=[(0, 30), (T(e1), 22), (1, 7)], wet=.4)
    S = subv(n, g, [(0, 24 * f), (T(on), 26 * f), (T(pk), 36 * f), (T(e1), 28 * f), (1, 19 * f)], [(0, 0), (T(on), 0), (T(pk), 1), (T(br), .5), (T(br + .2), .9), (T(e1), .6), (T(e2), .3), (1, 0)])
    y = 1.05 * unit(A) + 1.25 * unit(steepen(norm(B, 1), [(0, 2), (T(pk), 13), (T(e1), 7), (1, 1)])) + (.72 + .15 * king) * unit(steepen(norm(Cc, 1), 4)) + .3 * unit(hiss) + .55 * S * (1 + .3 * king) + 1.3 * pop(n, g, on, 52 * k, 1.)
    if not short:
        m = N(ti); inh = breathy(m, g, 1.4, [(0, dict(mouth=.5, tongue=.75, tpos=.5)), (1, dict(mouth=2.2, tongue=.55, tpos=.35))], [(0, 0), (.25, .35), (.8, 1), (1, .15)], ((80, -8), (260, 0), (800, -1), (2500, -9), (8000, -24)), flut=[(0, .3), (1, .7)], frate=[(0, 12), (1, 22)], wet=.35); y[:m] += 1.3 * inh * (1 + .15 * king)
    y += .4 * unit(spit(n, [(0, 0), (T(on), 2), (T(on + .05), 160), (T(pk), 50), (T(e1), 40), (T(e2), 45), (1, 8)], g, (300, 2200))) * env(P, n) ** .5
    y = chest(y, [31 * k, 47 * k, 78 * k, 124 * k], .35, .5); y = peak(peak(tilt(y, -5, 2600), 420 * k, .8, 3), 1150 * k, 1., 3.); return finish(y, g, 2.0, .16, -11.5, .4, 2.4, 15)
def ty_boom(g, k=1.):
    """closed-mouth territorial boom: pulse train through an inflating throat (crocodilian / cassowary mechanism)"""
    dur = R(g, 3.6, 4.8); n = N(dur); f = R(g, .9, 1.1) * k; np_ = int(R(g, 2, 3.99)); P = [(0, 0)]
    for i in range(np_): c = (i + .12) / np_; w = 1 / np_; P += [(c, 1 - .12 * i), (c + .5 * w, .75 - .1 * i), (min(c + .8 * w, .985), .06)]
    P += [(1, 0)]; sh = [(0, dict(mouth=.25, throat=1.2, bulb=.5)), (.5, dict(mouth=.35, throat=1.4, bulb=3.)), (1, dict(mouth=.25, throat=1.1, bulb=1.))]
    A = voice(n, g, [(0, 40 * f), (.3, 52 * f), (1, 34 * f)], 1.7, sh, P, oq=.7, sub=.35, jit=.8, breath=.1, rough=.55, rrate=[(0, 22), (1, 17)], rirr=.5, rsharp=3., lipfc=260); B = voice(n, g, [(0, 78 * f), (.35, 104 * f), (1, 66 * f)], 1.2, sh, P, oq=.6, sub=[(0, .2), (1, .7)], jit=1., chaos=.15, breath=.25, rough=.6, rrate=[(0, 22), (1, 17)], lipfc=420)
    y = unit(A) + .7 * unit(B) + .8 * subv(n, g, [(0, 21 * f), (.4, 27 * f), (1, 19 * f)], P) + .08 * unit(breathy(n, g, 1.2, sh, P, flut=.8, frate=19, wet=.3)); y = tilt(chest(y, [27, 42, 66, 110], .4, .7), -9, 420); return finish(y, g, 1.7, .1, -14, .4, 2.2, 15)
def ty_growl(g, dur=None, k=1.):
    dur = dur or R(g, 2.2, 3.4); n = N(dur); f = R(g, .88, 1.15) * k; P = [(0, 0), (.12, .7), (.35, 1), (.6, .75), (.8, .85), (.94, .3), (1, 0)]; sh = [(0, dict(mouth=.6, throat=1)), (.4, dict(mouth=2.2, throat=1.1, tongue=.5, tpos=.4)), (1, dict(mouth=.6, throat=.8, tongue=.3))]
    A = voice(n, g, [(0, 30 * f), (.4, 43 * f), (.8, 35 * f), (1, 25 * f)], 1.6, sh, P, oq=.42, sub=.6, jit=1.4, shim=1., chaos=regime(n, g, .5, .25, .1), breath=.12, rough=.85, rrate=[(0, 14), (.4, 25), (1, 12)], rirr=.9, rsharp=5, lipfc=420); B = voice(n, g, [(0, 74 * f), (.4, 112 * f), (1, 62 * f)], 1.05, sh, P, oq=.5, sub=.85, sub3=.3, jit=1.4, chaos=regime(n, g, .7, .2, .1), breath=.2, rough=.85, rrate=[(0, 14), (.4, 25), (1, 12)], lipfc=600)
    y = unit(A) + .75 * unit(B) + .2 * unit(breathy(n, g, .9, sh, P, flut=.9, frate=[(0, 14), (.4, 25), (1, 12)], wet=.7)) + .3 * unit(spit(n, 26, g, (300, 1900))) * env(P, n); y = peak(tilt(chest(y, [33, 52, 86], .3, .5), -9, 700), 330, .8, 3); return finish(y, g, 1.8, .2, -14, .35, 2.6, 16)
def ty_hurt(g, k=1.):
    dur = R(g, 1.1, 1.7); n = N(dur); f = R(g, .9, 1.2) * k; P = [(0, 0), (.05, 1), (.3, .85), (.6, .4), (1, 0)]; sh = [(0, dict(mouth=2)), (.1, dict(mouth=6, larynx=.3)), (.6, dict(mouth=2.5, tongue=.4)), (1, dict(mouth=.8))]
    B = voice(n, g, [(0, 150 * f), (.1, 340 * f), (.3, 215 * f), (.42, 262 * f), (.7, 116 * f), (1, 52 * f)], 1.0, sh, P, oq=.6, sub=regime(n, g, [(0, .3), (1, 1)], .1), jit=1.4, chaos=regime(n, g, [(0, .3), (.2, .8), (1, .5)], .1, .06), breath=.25, rough=.4, rrate=[(0, 34), (1, 16)], lipfc=600, drift=1.2, dhz=8); Cc = voice(n, g, [(0, 420 * f), (.1, 960 * f), (.3, 610 * f), (.42, 740 * f), (1, 240 * f)], .44, sh, [(0, 0), (.06, 1), (.35, .5), (.6, .1), (1, 0)], oq=.7, sub=regime(n, g, .8, .08), jit=1.6, chaos=regime(n, g, .9, .08, .05), breath=.25, rough=.3, rrate=36, lipfc=1500, drift=2, dhz=9)
    y = unit(steepen(norm(B, 1), 9)) + .7 * unit(Cc) + .4 * subv(n, g, [(0, 45 * f), (1, 24 * f)], P) + .22 * unit(breathy(n, g, .8, sh, P, flut=.5, wet=.6)) + pop(n, g, .01, 62, 1.); return finish(tilt(chest(y, [38, 61, 95], .25, .4), -4, 2600), g, 2.0, .15, -12, .35, 2.6, 18)
def ty_idle(g, k=1.):
    dur = R(g, 2.6, 3.8); n = N(dur); m = R(g, .36, .46); ex = [(0, 0), (.02, 0), (m, .02), (m + .1, 1), (m + .3, .5), (.95, .05), (1, 0)]; inn = [(0, 0), (.12, .4), (m - .06, .8), (m, .05), (1, 0)]
    y = 1.0 * breathy(n, g, 1.5, [(0, dict(mouth=.35, tongue=.6))], inn, ((60, -8), (220, 0), (900, -3), (3000, -14), (9000, -32)), flut=.25, frate=11) + 1.3 * breathy(n, g, 1.7, [(0, dict(mouth=.5, tongue=.2)), (1, dict(mouth=.3))], ex, ((50, -2), (180, 0), (700, -5), (2600, -16), (9000, -34)), flut=[(0, .2), (1, .7)], frate=[(0, 22), (1, 9)], wet=.12, fr=(250, 1400))
    A = voice(n, g, [(0, 34 * k), (m, 36 * k), (1, 26 * k)], 1.7, [(0, dict(mouth=.3, bulb=1))], ex, oq=.5, sub=.6, jit=2, chaos=.3, breath=.1, rough=.95, rrate=[(0, 20), (m, 19), (1, 8)], rirr=.8, lipfc=300); return finish(y + .22 * unit(A), g, 1.4, .1, -20, .4, 2, 16)
def ty_bark(g, k=1.): return ty_roar(g, R(g, 1.5, 1.9), 0., True)
def ty_sniff(g):
    y = np.zeros(N(R(g, 1.3, 1.8))); t = .03
    while t < len(y) / SR - .35: m = N(R(g, .16, .3)); x = breathy(m, g, 1., [(0, dict(mouth=.3, tongue=.7)), (1, dict(mouth=.6, tongue=.4))], [(0, 0), (.3, 1), (.8, .7), (1, 0)], ((100, -10), (500, 0), (2000, -2), (6000, -14), (12000, -30)), flut=.35, frate=30, wet=.15); y[N(t):N(t) + m] += x * R(g, .6, 1); t += m / SR + R(g, .06, .16)
    return finish(y, g, 1.2, 0, -21, .4, 2, 40)
def ty_death(g):
    n = N(7.4); a = ty_roar(g, 3.6, 0, True); y = np.zeros(n); y[:len(a)] += a; b = ty_growl(g, 2.6, .86); i = N(2.9); y[i:i + len(b)] += .8 * b * np.linspace(1, .4, len(b)); m = N(2.4); x = breathy(m, g, 1.7, [(0, dict(mouth=.8, tongue=.3)), (1, dict(mouth=.3))], [(0, 0), (.12, .9), (.4, .5), (1, 0)], ((50, -2), (180, 0), (700, -5), (2600, -14), (9000, -30)), flut=[(0, .5), (1, .97)], frate=[(0, 16), (1, 4)], wet=.4, fr=(250, 1500)); y[-m:] += .5 * unit(x) * .3; return finish(y, g, 1.2, .05, -12, .5, 2, 16)
@sp('tyrant')
def _(g): return {**{f'roar{i}': (lambda i=i: ty_roar(rg(100 + i), [5.4, 4.7, 6.1, 5.][i])) for i in range(4)}, 'king0': lambda: ty_roar(rg(121), 7.4, 1.), 'king1': lambda: ty_roar(rg(122), 6.6, 1.), **{f'call{i}': (lambda i=i: ty_boom(rg(130 + i))) for i in range(3)}, **{f'threat{i}': (lambda i=i: ty_growl(rg(140 + i))) for i in range(3)}, **{f'hurt{i}': (lambda i=i: ty_hurt(rg(150 + i))) for i in range(3)}, **{f'attack{i}': (lambda i=i: ty_bark(rg(160 + i))) for i in range(3)}, 'death0': lambda: ty_death(rg(170)), **{f'idle{i}': (lambda i=i: ty_idle(rg(180 + i))) for i in range(3)}, **{f'sniff{i}': (lambda i=i: ty_sniff(rg(190 + i))) for i in range(2)}}
if __name__ == '__main__':
    import time; from audio_voices2 import SP2; SP.update(SP2)
    who = sys.argv[1]; only = sys.argv[2].split(',') if len(sys.argv) > 2 else None; f = os.path.join(OUT, f'v_{who}.npz'); L = SP[who](None); old = dict(np.load(f)) if only and os.path.exists(f) else {}; it = {}; t0 = time.time()
    for k, v in L.items(): it[k] = v() if (not only or any(k.startswith(o) for o in only) or k not in old) else old[k]
    save('v_' + who, it, sr=24000 if who in ('tyrant', 'longneck', 'plateback', 'clubtail', 'riverjaw', 'threehorn', 'duckbill') else 32000, kbps=72, kind='voice'); print(f'{who}: {sum(len(v) for v in it.values())/SR:.1f}s of audio in {time.time()-t0:.1f}s')
