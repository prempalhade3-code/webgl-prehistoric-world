"""The other ten species. Same building blocks as audio_voices.py, different anatomy."""
from audio_dsp import *
from audio_voices import voice, breathy, chest, subv, pop, finish, R, seq
SP2 = {}
def sp(name):
    def d(f): SP2[name] = f; return f
    return d
def bank(**kw):
    """name=(fn, count, seed)"""
    return {f'{k}{i}': (lambda f=f, s=s, i=i: f(rg(s + i))) for k, (f, c, s) in kw.items() for i in range(c)}
# ======================================================================= LONGNECK: a nine metre windpipe, whale-slow songs
def ln_phrase(g, dur, base, contour, k=1., chaos=.1):
    n = N(dur); P = env([(0, 0), (R(g, .1, .2), .8), (R(g, .4, .6), 1), (R(g, .74, .85), .6), (1, 0)], n) * tremor(n, g, 1.1, .16); sh = [(0, dict(mouth=.5, bulb=.3)), (.4, dict(mouth=1.6, bulb=.8, tongue=.2)), (1, dict(mouth=.5, bulb=.2))]; f = env([(t, base * v) for t, v in contour], n) * k
    A = voice(n, g, f, 3.6, sh, P, oq=.62, sub=regime(n, g, [(0, .1), (.8, .5), (1, .8)], .5, .1, .06), jit=.35, shim=.3, chaos=regime(n, g, chaos, .4, 0, .05), breath=.05, rough=[(0, .5), (.25, .08), (.8, .2), (1, .7)], rrate=[(0, 13), (1, 9)], rirr=.4, lipfc=300, drift=.35, dhz=1.4)
    B = voice(n, g, f * 2.02, 2.1, sh, P ** 1.5, oq=.7, jit=.3, shim=.25, breath=.08, sub=regime(n, g, .5, .4, 0, .06), lipfc=420, drift=.45, dhz=1.8, rough=.1, rrate=11)
    D = voice(n, g, f * 5.03, .95, sh, P ** 2.4, oq=.8, jit=.4, breath=.15, chaos=regime(n, g, .25, .3, 0, .04), lipfc=700, drift=.7, dhz=2.6)
    return (unit(A) + .8 * unit(B) + .22 * unit(D) + .45 * subv(n, g, f * .5, P, 1.6) + .1 * unit(breathy(n, g, 2.4, sh, P, ((60, -4), (200, 0), (700, -6), (2500, -20), (9000, -40))))) * .5
def ln_song(g):
    m = g.integers(2, 4); parts = []; t = .05; b = R(g, 46, 60)
    CT = [[(0, .62), (.22, .95), (.55, 1.32), (.8, 1.18), (1, .7)], [(0, 1.3), (.15, 1.5), (.5, 1.02), (.85, .8), (1, .55)], [(0, .8), (.3, .84), (.45, 1.4), (.7, 1.46), (1, .9)], [(0, .6), (.6, .72), (1, .5)]]
    for i in range(m): d = R(g, 3.2, 5.2); parts.append((t, ln_phrase(g, d, b * R(g, .92, 1.1), CT[g.integers(4)] if i else CT[g.integers(3)]), 1 - .13 * i)); t += d * R(g, .82, 1.02)
    y = seq(parts, t + 1.); return finish(tilt(chest(y, [26, 41, 63], .6, .5), -5, 500), g, 1.3, .08, -15, .5, 1.8, 14, .25, .05, .3)
def ln_low(g): d = R(g, 3, 4.4); return finish(tilt(chest(ln_phrase(g, d, R(g, 26, 34), [(0, .8), (.35, 1.15), (1, .7)], chaos=.3), [24, 38, 60], .5, .6), -4, 500), g, 1.6, .1, -16, .45, 2, 14)
def ln_cry(g): d = R(g, 1.8, 2.6); return finish(chest(ln_phrase(g, d, R(g, 92, 125), [(0, .7), (.15, 1.5), (.5, 1.25), (1, .55)], chaos=.7), [30, 48, 77], .4, .5), g, 1.9, .12, -14, .4, 2.4, 15)
def ln_death(g): a = ln_phrase(g, 3.2, 96, [(0, .8), (.2, 1.4), (1, .5)], chaos=.8); b = ln_phrase(g, 5., 40, [(0, 1.1), (.4, .9), (1, .45)], chaos=.5); return finish(chest(seq([(0, a, 1), (2.7, b, .7)], 8.), [26, 41, 63], .6, .6), g, 1.6, .1, -14, .45, 2, 14)
def big_breath(g, L=1.6, a=1., lo=.0, dur=None, rat=.4):
    dur = dur or R(g, 2.6, 3.8); n = N(dur); m = R(g, .38, .48); y = breathy(n, g, L, [(0, dict(mouth=.35, tongue=.6))], [(0, 0), (.14, .4), (m - .05, .7), (m, 0), (1, 0)], ((60, -9), (240, 0), (900, -4), (3000, -16), (9000, -34)), flut=.15, frate=11) + 1.4 * breathy(n, g, L * 1.15, [(0, dict(mouth=.5, tongue=.2)), (1, dict(mouth=.3))], [(0, 0), (m, 0), (m + .09, 1), (m + .28, .5), (.95, .04), (1, 0)], ((50, -3), (180, 0), (700, -5), (2600, -17), (9000, -36)), flut=[(0, .1), (1, rat)], frate=[(0, 24), (1, 12)], wet=.08, fr=(250, 1300)); return finish(y, g, 1.2, 0, -21, .4, 2, 18)
@sp('longneck')
def _(g): return bank(call=(ln_song, 4, 200), roar=(ln_song, 1, 215), threat=(ln_low, 3, 220), hurt=(ln_cry, 2, 230), death=(ln_death, 1, 240), idle=(lambda g: big_breath(g, 2.2), 2, 250))
# ======================================================================= DUCKBILL: three metres of looped crest tube, driven like a trombone
def db_horn(g, dur, f0, con, bright=1., rough=.0, chaos=.0, att=.09, P=None):
    n = N(dur); P = P or [(0, 0), (att / dur, .8), (min(.3, 2.2 * att / dur + .05), 1), (.72, .82), (.92, .35), (1, 0)]; p = env(P, n) * tremor(n, g, 4.5, .1); f = env([(t, f0 * v) for t, v in con], n); lag = 1 + .035 * np.exp(-np.arange(n) / SR * 26) * np.sin(np.arange(n) / SR * 2 * np.pi * 23)   # lips searching for the tube mode
    A = voice(n, g, f * lag, 2.35, [(0, dict(mouth=.35, throat=.8, larynx=.6)), (.3, dict(mouth=1.5, throat=.8, larynx=.5)), (1, dict(mouth=.6, throat=.8))], p, oq=.66, sub=regime(n, g, [(0, .5), (.15, .1), (.8, .15), (1, .7)], .2, .1), jit=.5, shim=.35, chaos=regime(n, g, chaos + .02, .12, .0), breath=.12, rough=rough, rrate=31, lipfc=520, lipr=.93, rgl=.9, damp=.6, drift=.3, dhz=3)
    y = steepen(norm(A, 1), [(0, 3 * bright), (.25, 20 * bright), (.7, 14 * bright), (1, 2)]); nas = voice(n, g, f, .85, [(0, dict(mouth=.4, tongue=.6, tpos=.55))], p, oq=.5, sub=.25, jit=.7, breath=.2, chaos=chaos, lipfc=1000); return unit(y) + .4 * unit(nas) + .16 * unit(breathy(n, g, 1.9, [(0, dict(mouth=.7, tongue=.3))], p, ((100, -8), (300, 0), (1200, -5), (4000, -18), (10000, -34)), wet=.15)) + .3 * subv(n, g, f * .5, p, 1.4)
def db_fin(y, g, tg=-13.5, dr=1.5, w=7.): return finish(tilt(chest(y, [58, 92, 145], .22, .3), -w, 900), g, dr, .1, tg, .42, 2.3, 28)
def db_call(g):
    b = R(g, 92, 118); c = [[(0, .86), (.12, 1), (.55, 1.02), (.68, 1.33), (.9, 1.31), (1, 1.05)], [(0, 1.2), (.1, 1.34), (.4, 1.3), (.52, 1.), (.9, .98), (1, .8)], [(0, .75), (.3, 1.), (.8, 1.5), (1, 1.42)]][g.integers(3)]; d = R(g, 2., 3.1); parts = [(.02, db_horn(g, d, b, c), 1)]; 
    if g.random() < .7: parts.append((d * .93, db_horn(g, d * .6, b * R(g, .8, .95), [(0, .9), (.2, 1), (1, .72)], .7), .6))
    return db_fin(seq(parts, d * 1.65 + .15), g)
def db_honk(g):
    m = int(g.integers(1, 4)); t = .01; p = []; b = R(g, 125, 170)
    for i in range(m): d = R(g, .3, .55); p.append((t, db_horn(g, d, b * R(g, .92, 1.08), [(0, .85), (.25, 1.05), (1, .78)], .7, .15, .15, .04), R(g, .7, 1))); t += d + R(g, .04, .22)
    return db_fin(seq(p, t + .05), g, -15)
def db_alarm(g):
    t = .01; p = []; b = R(g, 205, 245)
    for i in range(int(g.integers(3, 6))): d = R(g, .22, .36); p.append((t, db_horn(g, d, b * (1 + .03 * i), [(0, .8), (.3, 1.12), (1, .9)], 1.2, .3, .5, .025), 1)); t += d + R(g, .03, .1)
    return db_fin(seq(p, t + .05), g, -12.5, 1.9, 2.)
def db_hurt(g): d = R(g, .8, 1.3); return db_fin(db_horn(g, d, R(g, 230, 300), [(0, .7), (.12, 1.3), (.45, 1.), (.55, 1.22), (1, .5)], 1.3, .4, .85, .03), g, -13, 2., 2.)
def db_death(g): return db_fin(seq([(0, db_horn(g, 1.3, 250, [(0, .8), (.15, 1.25), (1, .55)], 1.2, .4, .9, .03), 1), (1.1, db_horn(g, 2.6, 112, [(0, 1.1), (.3, .95), (1, .42)], .5, .5, .5, .2), .7)], 3.8), g, -14, 1.7, 3)
def db_threat(g): d = R(g, 1.2, 1.9); return db_fin(db_horn(g, d, R(g, 72, 90), [(0, .9), (.4, 1.08), (1, .7)], .8, .7, .45, .1), g, -14.5, 1.8)
@sp('duckbill')
def _(g): return bank(call=(db_call, 5, 300), roar=(db_call, 1, 310), honk=(db_honk, 4, 320), alarm=(db_alarm, 3, 330), hurt=(db_hurt, 2, 340), death=(db_death, 1, 350), threat=(db_threat, 2, 360), idle=(lambda g: big_breath(g, 1.3), 2, 370))
# ======================================================================= RAPTOR
def rp_clicks(g, dur=None, r0=None, r1=None, hollow=1.):
    """tongue / bill percussion on a resonant mouth cavity"""
    dur = dur or R(g, .7, 1.5); n = N(dur); y = np.zeros(n); t = .01; r0 = r0 or R(g, 8, 14); r1 = r1 or R(g, 18, 34); fr = R(g, 780, 1150)
    while t < dur - .06:
        u = t / dur; m = N(.05); ex = g.standard_normal(m) * np.exp(-np.arange(m) / SR * 2600); ex[0] += 6; o = fr * (1 + .5 * np.sin(u * 5)) * R(g, .93, 1.07); c = modes(ex, [o, o * 2.62, o * 4.4, 210], [.017 * hollow, .008, .005, .012], [1, .6, .35, .5]); i = N(t); y[i:i + m] += c * R(g, .5, 1) * (.4 + .6 * np.sin(np.pi * min(1, u * 1.15 + .1))); t += R(g, .75, 1.3) / (r0 + (r1 - r0) * u)
    return y
def rp_fin(y, g, tg=-15., dr=1.5, lo=90, w=0.): return finish(tilt(y, -w, 1800), g, dr, .1, tg, .4, 2.4, lo, .22, .002, .03)
def rp_voc(g, dur, f0, con, chaos=.3, rough=.4, rr=36., bre=.2, L=.27, P=None, sub=.4):
    n = N(dur); P = P or [(0, 0), (.06, 1), (.5, .8), (1, 0)]; f = env([(t, f0 * v) for t, v in con], n); sh = [(0, dict(mouth=.6, tongue=.4)), (.2, dict(mouth=3.2, tongue=.35, tpos=.62)), (1, dict(mouth=.8, tongue=.5))]; p = env(P, n) * tremor(n, g, 14, .15)
    A = voice(n, g, f, L, sh, p, oq=.6, sub=regime(n, g, sub, .06, .1, .006), sub3=regime(n, g, sub * .6, .07, 0, .006), jit=1.1, shim=.6, chaos=regime(n, g, chaos, .06, .05, .006), breath=bre, rough=rough, rrate=rr, rirr=.5, lipfc=1900, drift=.8, dhz=12, spec=((200, -14), (900, -3), (2200, 0), (4500, -4), (9000, -16), (14000, -28))); B = voice(n, g, f * 1.51, L * .72, sh, p ** 1.5, oq=.7, jit=1, chaos=chaos, breath=bre, rough=rough * .6, rrate=env(rr, n) * 1.5, lipfc=2600, sub=sub * .5); C_ = voice(n, g, f * .5, .55, sh, p, oq=.5, jit=1.2, sub=.4, breath=.1, rough=rough, rrate=rr, lipfc=1000)
    return unit(steepen(norm(A, 1), 2.5)) + .4 * unit(B) + .4 * unit(C_)
def rp_bark(g):
    t = .01; p = []; b = R(g, 330, 470)
    for i in range(int(g.integers(1, 4))): d = R(g, .13, .24); p.append((t, rp_voc(g, d, b * R(g, .92, 1.1), [(0, .75), (.2, 1.25), (1, .6)], .55, .35, 44, .3), R(g, .75, 1))); t += d + R(g, .06, .2)
    return rp_fin(seq(p, t + .04), g, -14, 1.9)
def rp_hiss(g):
    d = R(g, 1.1, 1.9); n = N(d); P = [(0, 0), (.08, 1), (.4, .7), (.7, .9), (1, 0)]; h = breathy(n, g, .3, [(0, dict(mouth=1.2, tongue=.8, tpos=.7)), (.5, dict(mouth=2.2, tongue=.7, tpos=.6)), (1, dict(mouth=1, tongue=.85, tpos=.75))], P, ((150, -22), (700, -7), (2000, 0), (4500, -2), (8000, -9), (14000, -22)), flut=[(0, .15), (.5, .55), (1, .3)], frate=[(0, 42), (1, 30)], ipos=.7, lipfc=2600, wet=.25, fr=(900, 4200)); gr = voice(n, g, [(0, 88), (.5, 112), (1, 76)], .42, [(0, dict(mouth=.8, tongue=.5))], P, oq=.4, sub=.7, jit=2, chaos=.5, breath=.3, rough=.8, rrate=33, lipfc=900); return rp_fin(unit(h) + .5 * unit(gr), g, -17, 1.3)
def rp_scream(g): d = R(g, .8, 1.3); y = rp_voc(g, d, R(g, 620, 800), [(0, .55), (.12, 1.25), (.45, 1.05), (.6, 1.3), (1, .5)], .85, .45, 48, .35, .25, [(0, 0), (.07, .9), (.55, 1), (.85, .4), (1, 0)], .7); return rp_fin(y, g, -12, 2.2, 90, 2.)
def rp_chat(g):
    t = .01; p = []; b = R(g, 480, 640)
    for i in range(int(g.integers(3, 7))):
        if g.random() < .4: c = rp_clicks(g, R(g, .18, .35), 22, 40); p.append((t, unit(c) * .5, 1)); d = len(c) / SR
        else: d = R(g, .09, .2); p.append((t, rp_voc(g, d, b * R(g, .8, 1.3), [(0, .8), (.35, R(g, 1., 1.5)), (1, R(g, .6, 1.1))], .25, .6, R(g, 40, 62), .2, .24), R(g, .5, 1)))
        t += d + R(g, .02, .12)
    return rp_fin(seq(p, t + .04), g, -17, 1.4)
def rp_call(g):
    """assembly call: rising hollow whoop that breaks upward, answered by a rattle"""
    d = R(g, .9, 1.3); y = rp_voc(g, d, R(g, 260, 330), [(0, .7), (.35, 1.), (.62, 1.35), (.66, 2.1), (.9, 2.25), (1, 1.6)], .15, .18, 30, .15, .34, [(0, 0), (.15, .6), (.6, .85), (.7, 1), (.9, .5), (1, 0)], .15); return rp_fin(seq([(0, y, 1), (d * .95, unit(rp_clicks(g, .55, 26, 15)) * .5, 1)], d + .65), g, -14, 1.5)
def rp_death(g): return rp_fin(seq([(0, rp_voc(g, .7, 760, [(0, .7), (.15, 1.2), (1, .4)], .9, .5, 46, .4), 1), (.62, rp_voc(g, 1.1, 210, [(0, 1.2), (1, .4)], .7, .9, [(0, 34), (1, 9)], .5, .34, [(0, 0), (.1, .7), (1, 0)]), .6)], 1.8), g, -14, 1.8)
def rp_idle(g): d = R(g, 1., 1.6); n = N(d); y = breathy(n, g, .4, [(0, dict(mouth=.5, tongue=.5))], [(0, 0), (.2, .6), (.4, .05), (.55, 1), (.9, .1), (1, 0)], ((150, -12), (600, 0), (2000, -4), (6000, -16), (12000, -30)), flut=.6, frate=27); c = np.zeros(n); q = rp_clicks(g, .35, 16, 22); i = N(R(g, .1, .5)); c[i:i + len(q)] = q[:n - i]; return rp_fin(unit(y) + .35 * unit(c), g, -23, 1.1)
@sp('raptor')
def _(g): return bank(roar=(rp_scream, 3, 400), attack=(rp_scream, 2, 408), call=(rp_call, 3, 410), bark=(rp_bark, 4, 420), threat=(rp_hiss, 3, 430), click=(lambda g: rp_fin(rp_clicks(g), g, -18, 1.2, 150), 4, 440), chatter=(rp_chat, 5, 450), hurt=(lambda g: rp_fin(rp_voc(g, R(g, .3, .5), R(g, 700, 900), [(0, .7), (.2, 1.4), (1, .5)], .8, .3, 50, .3), g, -13, 2), 3, 460), death=(rp_death, 1, 470), idle=(rp_idle, 2, 480))
# ======================================================================= THREEHORN: bovine/rhino chest with a beak
def th_bellow(g, dur=None, f0=None, ch=.35, con=None, tg=-13.):
    dur = dur or R(g, 1.7, 2.6); n = N(dur); f0 = f0 or R(g, 78, 104); P = env([(0, 0), (.07, .75), (.3, 1), (.55, .7), (.62, .85), (.9, .25), (1, 0)], n) * tremor(n, g, 6, .16); con = con or [(0, .72), (.18, 1.3), (.42, 1.65), (.7, 1.15), (1, .6)]; sh = [(0, dict(mouth=.35, throat=1.2)), (.25, dict(mouth=2.6, throat=1.3)), (.7, dict(mouth=1.8, tongue=.35)), (1, dict(mouth=.4))]; f = env([(t, f0 * v) for t, v in con], n)
    A = voice(n, g, f, .98, sh, P, oq=.52, sub=regime(n, g, [(0, .4), (.5, .5), (1, .9)], .2, .15), sub3=regime(n, g, .35, .2, 0), jit=1.2, shim=.8, chaos=regime(n, g, ch, .16, .1), breath=.18, rough=[(0, .5), (.3, .25), (1, .8)], rrate=[(0, 26), (.5, 32), (1, 14)], lipfc=620, drift=.6, dhz=5); B = voice(n, g, f * .5, 1.35, sh, P, oq=.45, jit=1.2, sub=.4, breath=.1, rough=.5, rrate=[(0, 26), (1, 14)], lipfc=420); C_ = voice(n, g, f * 3.02, .5, sh, P ** 2.5, oq=.7, jit=1.2, chaos=regime(n, g, .8, .1, .1), sub=.4, breath=.3, lipfc=1200)
    y = unit(steepen(norm(A, 1), 7)) + .7 * unit(B) + .22 * unit(C_) + .16 * unit(breathy(n, g, .9, sh, P, flut=.5, frate=26, wet=.3)); return finish(tilt(chest(y, [44, 70, 112], .25, .5), -5, 900), g, 1.9, .14, tg, .38, 2.5, 22)
def th_snort(g, L=.7, f=22., tg=-16.):
    y = np.zeros(N(1.5)); t = .01
    for i in range(int(g.integers(1, 3))):
        m = N(R(g, .32, .6)); x = breathy(m, g, L, [(0, dict(mouth=.35, tongue=.4)), (1, dict(mouth=.5))], [(0, 0), (.05, 1), (.35, .7), (1, 0)], ((60, -4), (220, 0), (900, -2), (2500, -9), (7000, -22)), flut=[(0, .5), (.4, .9), (1, .95)], frate=[(0, f * 1.5), (1, f * .7)], wet=.35, fr=(300, 2200)) + .12 * unit(voice(m, g, [(0, 72), (1, 44)], .9, [(0, dict(mouth=.4))], [(0, 0), (.1, 1), (1, 0)], sub=.5, jit=2, rough=.6, lipfc=400)) * .3; i0 = N(t); k = min(m, len(y) - i0); y[i0:i0 + k] += x[:k] * R(g, .7, 1); t += m / SR + R(g, .08, .25)
    y = y[:N(min(t, 1.5))]; return finish(y, g, 1.6, .05, tg, .4, 2.4, 30)
@sp('threehorn')
def _(g): return bank(roar=(th_bellow, 4, 500), call=(lambda g: th_bellow(g, R(g, 1.3, 2.1), R(g, 64, 80), .12, [(0, .85), (.3, 1.2), (.75, 1.1), (1, .7)], -15), 3, 510), threat=(lambda g: th_bellow(g, R(g, 1.1, 1.6), R(g, 58, 70), .6, [(0, .9), (.4, 1.15), (1, .7)], -14), 2, 520), snort=(th_snort, 4, 530), hurt=(lambda g: th_bellow(g, R(g, .7, 1.1), R(g, 135, 170), .8, [(0, .7), (.15, 1.5), (.5, 1.2), (1, .5)], -13), 2, 540), death=(lambda g: th_bellow(g, 3.4, 110, .7, [(0, .8), (.12, 1.6), (.4, 1.), (.6, .7), (1, .32)], -13), 1, 550), idle=(lambda g: big_breath(g, 1.), 2, 560))
# ======================================================================= CLUBTAIL: nasal labyrinth, mouth shut
def ct_grunt(g, m=None, f0=None, tg=-16., ch=.25, d=(.16, .34)):
    t = .01; p = []; f0 = f0 or R(g, 62, 86)
    for i in range(m or int(g.integers(2, 6))):
        du = R(g, *d); n = N(du); P = [(0, 0), (.12, 1), (.45, .7), (1, 0)]; sh = [(0, dict(mouth=.12, throat=1.1, bulb=.6)), (.3, dict(mouth=.4, tongue=.3)), (1, dict(mouth=.15))]; con = [(0, f0 * .85), (.25, f0 * R(g, 1.1, 1.35)), (1, f0 * .72)]; A = voice(n, g, con, .95, sh, P, oq=.5, sub=.45, jit=1.6, shim=.9, chaos=ch, breath=.2, rough=.55, rrate=R(g, 26, 38), lipfc=360); B = voice(n, g, [(a, b * 2) for a, b in con], .6, sh, P, oq=.55, sub=.6, jit=1.5, chaos=ch, breath=.3, rough=.6, rrate=34, lipfc=520); q = unit(A) + .5 * unit(B) + .22 * unit(breathy(n, g, .75, sh, P, ((80, -5), (300, 0), (1100, -4), (3500, -18), (9000, -36)), flut=.8, frate=30, wet=.25)); p.append((t, q, R(g, .55, 1))); t += du + R(g, .05, .28)
    return finish(tilt(chest(seq(p, t + .05), [52, 85, 130], .12, .5), -9, 700), g, 1.7, .12, tg, .38, 2.4, 26)
@sp('clubtail')
def _(g): return bank(call=(ct_grunt, 5, 600), threat=(lambda g: ct_grunt(g, 1, R(g, 44, 56), -14, .5, (.9, 1.5)), 3, 610), roar=(lambda g: ct_grunt(g, 1, R(g, 84, 104), -13, .6, (1., 1.6)), 2, 615), snort=(lambda g: th_snort(g, .55, 27, -18), 3, 620), hurt=(lambda g: ct_grunt(g, 1, R(g, 125, 160), -13, .7, (.4, .7)), 2, 630), death=(lambda g: ct_grunt(g, 2, 92, -14, .7, (1., 1.5)), 1, 640), idle=(lambda g: big_breath(g, .8), 2, 650))
# ======================================================================= PLATEBACK: slow, creaking groans
def pb_groan(g, dur=None, f0=None, ch=.2, con=None, tg=-15.5):
    dur = dur or R(g, 2.2, 3.6); n = N(dur); f0 = f0 or R(g, 46, 64); P = env([(0, 0), (.15, .7), (.45, 1), (.7, .75), (.9, .35), (1, 0)], n) * tremor(n, g, 3, .2); con = con or [(0, .8), (.25, 1.05), (.55, 1.32), (.8, .95), (1, .6)]; sh = [(0, dict(mouth=.3, throat=1.1)), (.5, dict(mouth=1.2, tongue=.45, tpos=.45)), (1, dict(mouth=.3, tongue=.3))]; f = env([(t, f0 * v) for t, v in con], n)
    A = voice(n, g, f, 1.45, sh, P, oq=.4, sub=regime(n, g, [(0, .7), (.4, .4), (1, 1)], .3, .15, .03), jit=.9, shim=.8, chaos=regime(n, g, ch, .25, .1, .03), breath=.1, rough=[(0, .7), (.4, .25), (1, .9)], rrate=[(0, 14), (.5, 21), (1, 9)], rirr=.7, lipfc=360, drift=.7, dhz=2.5); B = voice(n, g, f * 2.99, .8, sh, P ** 1.6, oq=.6, sub=regime(n, g, .8, .2, .1), jit=1, chaos=ch, breath=.2, rough=.4, rrate=19, lipfc=700, drift=.9, dhz=3)
    y = unit(A) + .42 * unit(B) + .4 * subv(n, g, f * .5, P, 1.6) + .1 * unit(breathy(n, g, 1.3, sh, P, flut=.7, frate=15)); return finish(tilt(chest(y, [36, 57, 88], .35, .5), -5, 600), g, 1.6, .12, tg, .42, 2.2, 18)
@sp('plateback')
def _(g): return bank(call=(pb_groan, 5, 700), roar=(lambda g: pb_groan(g, R(g, 1.6, 2.2), R(g, 84, 104), .5, None, -13.5), 2, 710), threat=(lambda g: pb_groan(g, R(g, 1.4, 2.), R(g, 38, 46), .6, None, -14), 2, 720), hurt=(lambda g: pb_groan(g, R(g, .9, 1.3), R(g, 130, 160), .7, [(0, .7), (.2, 1.45), (1, .5)], -13.5), 2, 730), death=(lambda g: pb_groan(g, 4.2, 88, .6, [(0, .8), (.15, 1.5), (.5, .9), (1, .35)], -14), 1, 740), snort=(lambda g: th_snort(g, .8, 17, -18), 2, 745), idle=(lambda g: big_breath(g, 1.2), 2, 750))
# ======================================================================= SKYWING: syrinx-like membranes over a metre of toothless bill
def sk_scream(g, dur=None, gam=None, con=None, ch=.5, tg=-13.):
    dur = dur or R(g, .9, 1.6); n = N(dur); fb = gam or R(g, 780, 1080); con = con or [(0, .72), (.1, 1.12), (.35, 1.2), (.7, 1.), (1, .62)]; P = env([(0, 0), (.05, .9), (.4, 1), (.75, .7), (1, 0)], n) * tremor(n, g, 17, .22); f = env([(t, fb * v) for t, v in con], n) * 2 ** (wander(n, 11, g) * .7 / 12); sx = syrinx(n, np.where(P > .06, .22 + .1 * P, -.1), np.clip(.02 + .05 * wander(n, 8, g), -.02, .3), f * 24000 / 2350.); sx = np.diff(sx, prepend=0) * P; sh = [(0, dict(mouth=.8, tongue=.3)), (.15, dict(mouth=2.6, tongue=.3, tpos=.55)), (1, dict(mouth=.9))]
    a = tract(unit(sx), .36, sh, inj=shaped(n, g, ((300, -14), (1200, 0), (3500, -2), (7000, -10), (13000, -26))) * P * .5, ipos=.2, lipfc=1900); B = voice(n, g, f * .497, .42, sh, P, oq=.6, sub=regime(n, g, .7, .08, .1, .006), sub3=regime(n, g, .6, .1, 0, .006), jit=1.4, shim=.9, chaos=regime(n, g, ch * 1.4, .09, .1, .006), breath=.3, rough=.5, rrate=[(0, 60), (.5, 72), (1, 38)], lipfc=1700, drift=.6, dhz=12)
    y = .8 * unit(a) + unit(steepen(norm(B, 1), 3)); return finish(tilt(y, -3, 2200), g, 2., .12, tg, .38, 2.6, 150, .2, .003, .04)
def sk_clat(g): y = rp_clicks(g, R(g, .8, 1.3), 13, 21, 1.6); return finish(y, g, 1.5, 0, -17, .4, 2.2, 120)
@sp('skywing')
def _(g): return bank(roar=(sk_scream, 3, 800), call=(lambda g: sk_scream(g, R(g, .45, .8), R(g, 900, 1250), [(0, .8), (.3, 1.2), (1, .7)], .3, -14), 5, 810), threat=(sk_clat, 3, 820), hurt=(lambda g: sk_scream(g, R(g, .35, .55), R(g, 1200, 1500), [(0, .7), (.2, 1.3), (1, .5)], .8), 2, 830), death=(lambda g: sk_scream(g, 1.9, 1000, [(0, .8), (.1, 1.3), (.5, .8), (1, .3)], .9), 1, 840), idle=(lambda g: rp_fin(breathy(N(1.6), g, .6, [(0, dict(mouth=.5, tongue=.5))], [(0, 0), (.2, .6), (.42, 0), (.55, 1), (.9, .05), (1, 0)], ((120, -8), (500, 0), (1800, -5), (6000, -20)), flut=.4, frate=25), g, -23, 1.1), 1, 850))
# ======================================================================= RUNNER
def rn_chirp(g, m=None, base=None, tg=-17., trill=False):
    t = .005; p = []; b = base or R(g, 1150, 1700); shape = int(g.integers(3))
    for i in range(m or int(g.integers(1, 5))):
        d = R(g, .05, .13) if not trill else R(g, .035, .05); n = N(d); con = [[(0, .75), (.4, 1.25), (1, .85)], [(0, 1.35), (.5, .95), (1, .8)], [(0, .8), (.7, 1.3), (1, 1.4)]][shape]; f = env([(q, b * v * R(g, .96, 1.04)) for q, v in con], n) * 2 ** (wander(n, 40, g) * .25 / 12); P = env([(0, 0), (.18, 1), (.6, .8), (1, 0)], n); sx = syrinx(n, np.where(P > .1, .16 + .12 * P, -.1), .03 + .1 * (1 - P), f * 24000 / 2350.); sx = np.diff(sx, prepend=0) * P; y = tract(unit(sx), .12, [(0, dict(mouth=.8)), (.4, dict(mouth=2.4)), (1, dict(mouth=.8))], inj=shaped(n, g, ((500, -14), (2500, 0), (7000, -6), (14000, -20))) * P * .22, lipfc=3000); lo = voice(n, g, f * .5, .16, [(0, dict(mouth=1.4))], P, oq=.6, sub=.3, jit=1.2, chaos=.2, breath=.2, rough=.4, rrate=90, lipfc=2600); p.append((t, unit(y) + .35 * unit(lo), R(g, .6, 1))); t += d + (R(g, .03, .14) if not trill else R(g, .012, .02))
    return finish(seq(p, t + .03), g, 1.4, .08, tg, .45, 2, 250, .2, .002, .015)
@sp('runner')
def _(g): return bank(call=(rn_chirp, 7, 900), alarm=(lambda g: rn_chirp(g, int(g.integers(8, 14)), R(g, 1700, 2100), -14.5, True), 3, 910), threat=(lambda g: rn_chirp(g, int(g.integers(4, 7)), R(g, 800, 1000), -16), 2, 920), hurt=(lambda g: rp_fin(rp_voc(g, R(g, .18, .32), R(g, 1100, 1500), [(0, .8), (.2, 1.4), (1, .6)], .6, .2, 60, .3, .13), g, -14, 1.8, 200), 3, 930), death=(lambda g: rp_fin(rp_voc(g, .8, 1200, [(0, .8), (.1, 1.4), (1, .35)], .7, .4, 55, .3, .14), g, -15, 1.7, 180), 1, 940), idle=(lambda g: rn_chirp(g, 2, R(g, 700, 900), -24), 2, 950))
# ======================================================================= RIVERJAW: infrasonic back-dance, then the bellow
def rj_bellow(g):
    n = N(R(g, 5.6, 7.2)); D = n / SR; y = np.zeros(n); t = .05; f0 = R(g, 52, 66); first = True
    while t < D - 1.7:
        d = R(g, 1.5, 2.1); m = N(d); P = env([(0, 0), (.1, .8), (.4, 1), (.75, .45), (1, 0)], m); sh = [(0, dict(mouth=.18, bulb=2.6)), (.4, dict(mouth=.7, bulb=1.6)), (1, dict(mouth=.2, bulb=.6))]; q = 18.5 * R(g, .95, 1.05); A = voice(m, g, [(0, f0 * .8), (.3, f0 * 1.22), (1, f0 * .7)], .95, sh, P, oq=.42, sub=.6, sub3=.2, jit=.9, shim=.8, chaos=regime(m, g, .35, .2, .1), breath=.12, rough=.8, rrate=q * 1.5, rirr=.35, rsharp=5, lipfc=330)
        B = voice(m, g, [(0, f0 * 1.6), (.3, f0 * 2.44), (1, f0 * 1.4)], .7, sh, P, oq=.5, sub=.7, jit=1, breath=.25, rough=.75, rrate=q * 1.5, lipfc=520); inf = np.sin(2 * np.pi * q * np.arange(m) / SR) * env([(0, 0), (.08, 1), (.5, .8), (.8, .2), (1, 0)], m); dance = np.clip(inf, 0, 1) ** 2   # the skin throws droplets off its back on every infrasonic cycle
        wat = bp(shaped(m, g, ((400, -20), (1500, 0), (5000, -3), (10000, -14))) * dance, 500, 9000) * .5 + 1.2 * bubbles(m, 260 * dance + 1, (700, 4200), g, .35)
        z = unit(A) + .6 * unit(B) + .9 * inf * .9 + .17 * wat / (np.std(wat) + 1e-9) * np.clip(1.4 - np.arange(m) / m * 1.6, 0, 1) + .08 * unit(breathy(m, g, .8, sh, P, flut=.8, frate=27)); i = N(t); k = min(m, n - i); y[i:i + k] += z[:k] * (1 if not first else .8); t += d + R(g, .18, .4); first = False
    return finish(tilt(chest(y, [38, 60, 94], .3, .6), -9, 700), g, 1.7, .12, -14, .4, 2.3, 15)
def rj_hiss(g): d = R(g, 1.5, 2.4); n = N(d); P = [(0, 0), (.15, .8), (.5, 1), (.85, .5), (1, 0)]; h = breathy(n, g, .75, [(0, dict(mouth=1., tongue=.7, tpos=.3)), (1, dict(mouth=1.6, tongue=.6, tpos=.35))], P, ((100, -14), (400, -3), (1300, 0), (3500, -4), (8000, -15), (14000, -28)), flut=[(0, .3), (.5, .15), (1, .7)], frate=[(0, 24), (1, 15)], wet=.3); r = voice(n, g, [(0, 40), (.5, 48), (1, 34)], .95, [(0, dict(mouth=.6))], P, oq=.4, sub=.6, jit=2, rough=.9, rrate=21, lipfc=400, chaos=.4); return finish(unit(h) + .35 * unit(r), g, 1.4, .05, -16, .4, 2.2, 24)
def rj_snap(g): d = R(g, .7, 1.); n = N(d); y = 1.2 * pop(n, g, .02, 88, 1.) + .7 * pop(n, g, .021, 190, 1.); m = N(.09); ex = g.standard_normal(m) * np.exp(-np.arange(m) / SR * 900); y[N(.02):N(.02) + m] += .5 * modes(ex, [620, 1240, 2300, 3900], [.03, .02, .012, .01], [1, .8, .6, .4]) * .3; gr = voice(n, g, [(0, 90), (.3, 78), (1, 42)], .9, [(0, dict(mouth=1.5)), (1, dict(mouth=.5))], [(0, 0), (.08, 1), (1, 0)], oq=.45, sub=.7, jit=1.8, chaos=.6, breath=.4, rough=.7, rrate=28, lipfc=600); return finish(y + .5 * unit(gr) + .15 * unit(spit(n, [(0, 200), (.3, 30), (1, 4)], g)), g, 1.9, .1, -13, .4, 2.4, 22)
def rj_growl(g, f=1., d=None): d = d or R(g, 1.4, 2.2); n = N(d); P = [(0, 0), (.12, 1), (.6, .7), (1, 0)]; sh = [(0, dict(mouth=.4, bulb=1)), (.4, dict(mouth=1.4, tongue=.4)), (1, dict(mouth=.4))]; A = voice(n, g, [(0, 56 * f), (.3, 74 * f), (1, 40 * f)], .95, sh, P, oq=.42, sub=.7, sub3=.3, jit=1.4, chaos=regime(n, g, .6, .15, .1), breath=.2, rough=.8, rrate=[(0, 30), (1, 14)], lipfc=480); B = voice(n, g, [(0, 150 * f), (.3, 205 * f), (1, 96 * f)], .55, sh, P, oq=.5, sub=.8, jit=1.4, chaos=.6, breath=.4, rough=.7, rrate=30, lipfc=800); return finish(tilt(chest(unit(A) + .5 * unit(B) + .15 * unit(breathy(n, g, .8, sh, P, flut=.8, frate=24, wet=.6)), [42, 68, 104], .2, .5), -5, 800), g, 1.9, .15, -14, .36, 2.6, 20)
@sp('riverjaw')
def _(g): return bank(call=(rj_bellow, 3, 1000), roar=(rj_growl, 3, 1010), threat=(rj_hiss, 3, 1020), attack=(rj_snap, 3, 1030), hurt=(lambda g: rj_growl(g, 1.8, R(g, .5, .8)), 2, 1040), death=(lambda g: rj_growl(g, 1.1, 2.8), 1, 1050), idle=(lambda g: big_breath(g, .8), 1, 1060))
