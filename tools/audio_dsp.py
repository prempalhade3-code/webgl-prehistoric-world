"""Shared DSP toolkit for every sound in the game. Everything is synthesised: no samples.
Physical pieces: glottal pulse source with per-cycle jitter/shimmer/subharmonics/deterministic chaos, Kelly-Lochbaum waveguide
tracts with time-varying area functions, Mindlin syrinx oscillator, modal banks, Minnaert bubbles, stochastic grain clouds."""
import os, json, numpy as np, scipy.signal as ss
from scipy.interpolate import PchipInterpolator, CubicSpline
from numba import njit
SR = 48000; C = 345.0
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); OUT = os.path.join(ROOT, '.cache/audio'); os.makedirs(OUT, exist_ok=True)
def rg(seed): return np.random.default_rng(seed)
def N(sec): return int(round(sec * SR))
# ---------- curves ----------
def env(pts, n):
    """pts [(t 0..1, v)...] monotone-smooth curve"""
    if np.isscalar(pts): return np.full(n, float(pts))
    if isinstance(pts, np.ndarray): return pts if len(pts) == n else np.interp(np.linspace(0, 1, n), np.linspace(0, 1, len(pts)), pts)
    t, v = zip(*sorted(pts, key=lambda p: p[0])); t = np.array(t, float); t = np.maximum.accumulate(t) + np.arange(len(t)) * 1e-6; return np.clip(PchipInterpolator(t, v)(np.clip(np.linspace(0, 1, n), t[0], t[-1])), min(v), max(v)) if len(pts) > 2 else np.interp(np.linspace(0, 1, n), t, v)
def wander(n, hz, g, octs=2, sr=SR):
    """smooth random curve, roughly unit variance"""
    o = np.zeros(n); a = 1.
    for k in range(octs):
        f = hz * 2 ** k; m = int(n * f / sr) + 6; o += a * CubicSpline(np.arange(m), g.standard_normal(m))(np.arange(n) * f / sr + 1 + g.random()); a *= .55
    return o / 1.05
def fade(x, a=.003, b=.01):
    x = np.array(x, float); i, j = min(N(a), len(x) // 2), min(N(b), len(x) // 2)
    w = np.sin(np.linspace(0, np.pi / 2, max(i, 1))) ** 2; v = np.cos(np.linspace(0, np.pi / 2, max(j, 1))) ** 2
    if x.ndim == 1: x[:len(w)] *= w; x[len(x) - len(v):] *= v
    else: x[..., :len(w)] *= w; x[..., x.shape[-1] - len(v):] *= v
    return x
def regime(n, g, pts, seg=.14, lo=.12, tr=.012):
    """voice regimes switch abruptly (bifurcations): random telegraph between lo*curve and curve, with fast transitions"""
    e = env(pts, n); t = 0; v = np.empty(n); on = g.random() < .5
    while t < n: m = max(N(.03), N(seg * g.exponential(1.) + .03)); v[t:t + m] = 1. if on else lo; t += m; on = not on
    k = N(tr); v = np.convolve(np.pad(v, k, mode='edge'), np.hanning(2 * k + 1) / np.hanning(2 * k + 1).sum(), 'valid')[:n]; return e * v
def tremor(n, g, hz=6., depth=.25): return np.clip(1 + depth * wander(n, hz, g, 2), .15, 1.8)
# ---------- noise ----------
def white(n, g): return g.standard_normal(n)
def colored(n, g, slope=-3., lo=15.):
    """noise with a spectral slope in dB/octave"""
    m = ss.next_fast_len(n) if hasattr(ss, 'next_fast_len') else n
    import scipy.fft as sf
    m = sf.next_fast_len(n, real=True); X = sf.rfft(g.standard_normal(m)); f = np.fft.rfftfreq(m, 1 / SR); w = (np.maximum(f, lo) / 1000.) ** (slope / 6.02); w[f < lo * .5] = 0; y = sf.irfft(X * w, m)[:n]; return y / (y.std() + 1e-12)
def shaped(n, g, pts):
    """gaussian noise with spectrum given as [(hz, dB)...] on a log axis"""
    import scipy.fft as sf
    m = sf.next_fast_len(n, real=True); X = sf.rfft(g.standard_normal(m)); f = np.fft.rfftfreq(m, 1 / SR); hz, db = zip(*pts); w = 10 ** (np.interp(np.log(np.maximum(f, 5)), np.log(hz), db) / 20); w[f < 12] = 0; y = sf.irfft(X * w, m)[:n]; return y / (y.std() + 1e-12)
# ---------- filters ----------
def lp(x, f, o=2): return ss.sosfilt(ss.butter(o, min(f, SR * .49), 'low', fs=SR, output='sos'), x)
def hp(x, f, o=2): return ss.sosfilt(ss.butter(o, f, 'high', fs=SR, output='sos'), x)
def bp(x, a, b, o=2): return ss.sosfilt(ss.butter(o, [a, min(b, SR * .49)], 'band', fs=SR, output='sos'), x)
def peak(x, f, q, db):
    A = 10 ** (db / 40); w = 2 * np.pi * f / SR; al = np.sin(w) / 2 / q; b = np.array([1 + al * A, -2 * np.cos(w), 1 - al * A]); a = np.array([1 + al / A, -2 * np.cos(w), 1 - al / A]); return ss.lfilter(b / a[0], a / a[0], x)
def tilt(x, db, f=800.):
    """gentle shelf pair: + brightens"""
    l = ss.sosfilt(ss.butter(1, f, 'low', fs=SR, output='sos'), x); g = 10 ** (db / 40); return l / g + (x - l) * g
@njit(cache=True)
def _svf(x, fc, q, sr, mode):
    n = len(x); y = np.empty(n); a = 0.; b = 0.
    for i in range(n):
        g = np.tan(np.pi * min(fc[i], sr * .47) / sr); k = 1. / q[i]; a1 = 1. / (1. + g * (g + k)); a2 = g * a1; a3 = g * a2; v3 = x[i] - b; v1 = a1 * a + a2 * v3; v2 = b + a2 * a + a3 * v3; a = 2 * v1 - a; b = 2 * v2 - b
        y[i] = v2 if mode == 0 else (v1 * k if mode == 1 else x[i] - k * v1 - v2)
    return y
def tvf(x, fc, q=.7, mode='lp'):
    n = len(x); return _svf(np.asarray(x, float), env(fc, n), env(q, n), float(SR), dict(lp=0, bp=1, hp=2)[mode])
def modes(x, f, t60, a):
    """parallel resonators driven by x"""
    o = np.zeros(len(x))
    for fr, t, g in zip(f, t60, a):
        if fr > SR * .45: continue
        r = 10 ** (-3 / (t * SR)); w = 2 * np.pi * fr / SR; o += g * ss.lfilter([np.sin(w)], [1, -2 * r * np.cos(w), r * r], x)
    return o
# ---------- dynamics / nonlinearity ----------
def sat(x, drive=1., asym=.0):
    """2x oversampled asymmetric saturation"""
    y = ss.resample_poly(x, 2, 1) * drive; y = np.tanh(y + asym) - np.tanh(asym); y = ss.resample_poly(y, 1, 2)[:len(x)]; return y / np.tanh(drive)
@njit(cache=True)
def _steep(x, amt, D):
    n = len(x); y = np.zeros(n)
    for i in range(n):
        p = i - D + amt[i] * x[i]; j = int(np.floor(p)); f = p - j
        if 0 <= j < n - 1: y[i] = x[j] + (x[j + 1] - x[j]) * f
    return y
def steepen(x, amt):
    """finite-amplitude propagation: loud peaks travel faster, the wave steepens and turns brassy. amt in samples at |x|=1"""
    n = len(x); a = env(amt, n) * 2; u = ss.resample_poly(x, 2, 1); a = np.repeat(a, 2)[:len(u)]; D = int(np.max(np.abs(a)) * np.max(np.abs(u))) + 2; y = _steep(u, a, float(D)); return ss.resample_poly(y, 1, 2)[:n]
@njit(cache=True)
def _follow(x, a, r):
    e = 0.; y = np.empty(len(x))
    for i in range(len(x)):
        v = abs(x[i]); c = a if v > e else r; e = v + (e - v) * c; y[i] = e
    return y
def follow(x, att=.004, rel=.08): return _follow(np.asarray(x, float), np.exp(-1 / (att * SR)), np.exp(-1 / (rel * SR)))
def squash(x, th=.3, ratio=3., att=.005, rel=.12):
    e = follow(x, att, rel); g = np.where(e > th, (e / th) ** (1 / ratio - 1), 1.); return x * g
def limit(x, ceil=.89, look=.003):
    a = np.abs(x); m = N(look); from scipy.ndimage import maximum_filter1d, uniform_filter1d
    p = maximum_filter1d(a, 2 * m + 1); g = np.minimum(1., ceil / np.maximum(p, 1e-9)); return x * uniform_filter1d(g, m)
def norm(x, pk=.85): return x * (pk / (np.max(np.abs(x)) + 1e-12))
def unit(x): return x / (np.sqrt(np.mean(np.square(x))) + 1e-12)
def dc(x, f=14.): return ss.sosfiltfilt(ss.butter(2, f, 'high', fs=SR, output='sos'), x)
# ---------- voice ----------
@njit(cache=True)
def _glottis(f0, oq, sub, sub3, jit, shim, chaos, sr, seed):
    np.random.seed(seed); n = len(f0); u = np.zeros(n); op = np.zeros(n); ph = 1.; cyc = 0; amp = 1.; per = 1.; x = .37; o = .6; prev = 0.; dr = 0.
    for i in range(n):
        if ph >= 1.:
            ph -= np.floor(ph); cyc += 1; x = 3.93 * x * (1 - x); e = np.random.randn(); dr = .8 * dr + .6 * np.random.randn()
            alt = 1. if cyc % 2 else -1.; t3 = cyc % 3
            per = 1. + jit[i] * (.02 * e + .02 * dr) + sub[i] * .16 * alt + chaos[i] * (x - .55) * 1.25 + sub3[i] * .1 * (t3 - 1); per = max(per, .3)
            amp = max(.05, (1. + shim[i] * .3 * np.random.randn()) * (1. - .75 * sub[i] * (cyc % 2)) * (1. - .6 * sub3[i] * (1 if t3 == 1 else 0)) * (1. - chaos[i] * .7 * np.random.random()))
            o = min(.95, max(.12, oq[i] * (1. + .15 * chaos[i] * np.random.randn())))
        ph += f0[i] / per / sr; p = ph / o
        if p < .64: v = .5 * (1 - np.cos(np.pi * p / .64))
        elif p < 1.: v = np.cos(.5 * np.pi * (p - .64) / .36)
        else: v = 0.
        v *= amp; u[i] = (v - prev) * sr / max(f0[i], 1.) * .12; prev = v; op[i] = v
    return u, op
def glottis(n, f0, g, oq=.6, sub=0., sub3=0., jit=.5, shim=.4, chaos=0.):
    """returns (flow derivative, opening) at SR; internally 2x"""
    m = 2 * n; a = [np.repeat(env(v, n), 2) for v in (f0, oq, sub, sub3, jit, shim, chaos)]; u, o = _glottis(*a, 2. * SR, int(g.integers(1 << 30))); return ss.resample_poly(u, 1, 2)[:n], ss.resample_poly(o, 1, 2)[:n]
@njit(cache=True)
def _tract(src, inj, ip, K, hop, rg_, lipg, lipa, loss, damp, hf):
    n = len(src); nf, M = K.shape; M += 1; R = np.zeros(M); L = np.zeros(M); R2 = np.zeros(M); L2 = np.zeros(M); y = np.zeros(n); k = K[0].copy(); dk = np.zeros(M - 1); z = 0.; gz = 0.
    for i in range(n):
        h = i % hop
        if h == 0:
            fr = min(i // hop, nf - 2)
            for j in range(M - 1): k[j] = K[fr, j]; dk[j] = (K[fr + 1, j] - K[fr, j]) / hop
        gz += damp * (L[0] - gz); R2[0] = gz * rg_ + src[i]
        for j in range(1, M):
            q = k[j - 1] + dk[j - 1] * h; w = q * (R[j - 1] + L[j]); R2[j] = (R[j - 1] - w) * loss * (1 - hf) + hf * R[j]; L2[j - 1] = (L[j] + w) * loss * (1 - hf) + hf * L[j - 1]
        R2[ip] += inj[i] * .5; L2[ip] += inj[i] * .5
        la = lipa[min(i // hop, len(lipa) - 1)]; z += la * (R[M - 1] - z); L2[M - 1] = -z * lipg; y[i] = R[M - 1] - z * lipg
        R, R2 = R2, R; L, L2 = L2, L
    return y
def area(M, throat=1., mouth=2., tongue=.0, tpos=.6, larynx=.5, bulb=0., bpos=.3):
    """area function along M sections: larynx neck -> throat -> optional tongue constriction -> mouth flare; bulb = inflated gular pouch"""
    s = np.linspace(0, 1, M); a = throat * (larynx + (1 - larynx) * np.clip(s / .12, 0, 1)); a = a * (1 - np.clip((s - .5) / .5, 0, 1) ** 1.6) + mouth * np.clip((s - .5) / .5, 0, 1) ** 1.6; a *= 1 - tongue * np.exp(-((s - tpos) / .09) ** 2); a += bulb * np.exp(-((s - bpos) / .13) ** 2); return np.maximum(a, .02)
def tract(src, L, shapes, inj=None, ipos=.5, rgl=.8, lipr=.85, lipfc=900., loss=None, damp=.45, hf=.016):
    """Kelly-Lochbaum waveguide. L metres, shapes = [(t, dict for area())...]; lipfc scalar or curve: radiation corner (wide mouths radiate lows)"""
    n = len(src); M = max(6, int(L * SR / C)); hop = 32; nf = n // hop + 2; T = np.array([t for t, _ in shapes]); A = np.stack([area(M, **s) for _, s in shapes]); tt = np.linspace(0, 1, nf)
    if len(T) == 1: AF = np.repeat(A, nf, 0)
    else:
        i = np.clip(np.searchsorted(T, tt, side='right') - 1, 0, len(T) - 2); f = np.clip((tt - T[i]) / (T[i + 1] - T[i]), 0, 1); f = (f * f * (3 - 2 * f))[:, None]; AF = A[i] ** (1 - f) * A[i + 1] ** f
    K = (AF[:, 1:] - AF[:, :-1]) / (AF[:, 1:] + AF[:, :-1]); la = 1 - np.exp(-2 * np.pi * env(lipfc, nf) / SR); loss = loss if loss else 1 - .0011 * (60 / M) ** .5
    return _tract(np.asarray(src, float), np.zeros(n) if inj is None else np.asarray(inj, float), int(np.clip(ipos * M, 1, M - 2)), K, hop, rgl, lipr, la, loss, damp, hf * min(1., (225 / M) ** .5))
@njit(cache=True)
def _rattle(rate, irr, sharp, sr, seed):
    np.random.seed(seed); n = len(rate); y = np.empty(n); ph = 1.; a = 1.; p = 1.
    for i in range(n):
        if ph >= 1.: ph -= 1.; a = max(.1, 1 + irr[i] * .5 * np.random.randn()); p = max(.4, 1 + irr[i] * .22 * np.random.randn())
        ph += rate[i] / p / sr; t = ph; y[i] = a * (t / .08 if t < .08 else np.exp(-(t - .08) * sharp[i]))
    return y
def rattle(n, rate, g, irr=.5, sharp=4.): return _rattle(env(rate, n), env(irr, n), env(sharp, n), float(SR), int(g.integers(1 << 30)))
@njit(cache=True)
def _syrinx(al, be, gam, sr, os):
    n = len(al); y = np.zeros(n); x = .01; v = 0.; dt = 1. / sr / os
    for i in range(n):
        G = gam[i]; a = al[i]; b = be[i]; G2 = G * G
        for _ in range(os):
            k1x = v; k1v = -a * G2 - b * G2 * x - G2 * x * x * x - G * x * x * v + G2 * x * x - G * x * v
            xx = x + .5 * dt * k1x; vv = v + .5 * dt * k1v; k2x = vv; k2v = -a * G2 - b * G2 * xx - G2 * xx * xx * xx - G * xx * xx * vv + G2 * xx * xx - G * xx * vv
            xx = x + .5 * dt * k2x; vv = v + .5 * dt * k2v; k3x = vv; k3v = -a * G2 - b * G2 * xx - G2 * xx * xx * xx - G * xx * xx * vv + G2 * xx * xx - G * xx * vv
            xx = x + dt * k3x; vv = v + dt * k3v; k4x = vv; k4v = -a * G2 - b * G2 * xx - G2 * xx * xx * xx - G * xx * xx * vv + G2 * xx * xx - G * xx * vv
            x += dt / 6 * (k1x + 2 * k2x + 2 * k3x + k4x); v += dt / 6 * (k1v + 2 * k2v + 2 * k3v + k4v)
            if not (abs(x) < 50): x = .01; v = 0.
        y[i] = v / G
    return y
def syrinx(n, alpha, beta, gamma): return _syrinx(env(alpha, n), env(beta, n), env(gamma, n), float(SR), 6)
# ---------- grains ----------
@njit(cache=True)
def _bubbles(n, t, f, dec, rise, a, sr):
    y = np.zeros(n)
    for k in range(len(t)):
        i0 = int(t[k]); d = dec[k]; m = min(int(7 / d * sr), n - i0); ph = 0.; w = 2 * np.pi * f[k] / sr
        for j in range(m): s = j / sr; ph += w * (1 + rise[k] * s); y[i0 + j] += a[k] * np.sin(ph) * np.exp(-d * s) * min(1., j / (sr * .0004))
    return y
def bubbles(n, rate, fr, g, amp=1., rise=1., q=1., slope=1.4):
    """population of Minnaert bubbles. rate per s (scalar or curve), fr=(lo,hi) Hz; small bubbles more common, damping follows van den Doel"""
    r = env(rate, n); c = np.cumsum(r) / SR; k = g.poisson(c[-1]); t = np.sort(np.interp(g.random(k) * c[-1], c, np.arange(n))); u = g.random(k); f = fr[0] * (fr[1] / fr[0]) ** (u ** (1 / slope)); d = (.13 * f + .0072 * f ** 1.5) * .35 / q; a = amp * (fr[0] / f) ** .55 * g.random(k) ** 2.2; return _bubbles(n, t, f, d, rise * g.random(k) * d * .12, a, float(SR))
@njit(cache=True)
def _clicks(n, t, a, w):
    y = np.zeros(n)
    for k in range(len(t)):
        i = int(t[k]); m = int(w[k])
        for j in range(m):
            if i + j < n: y[i + j] += a[k] * np.random.randn() * (1 - j / m) ** 2
    return y
def clicks(n, rate, g, wid=(.0002, .002), pw=2.5):
    """poisson cloud of tiny noise impacts (leaf crackle, grit, sparks)"""
    r = np.maximum(env(rate, n), 0); c = np.cumsum(r) / SR; k = g.poisson(max(c[-1], 1e-9)); t = np.interp(g.random(k) * c[-1], c, np.arange(n)) if k else np.zeros(0); a = g.random(k) ** pw * np.sign(g.random(k) - .5); return _clicks(n, t, a, np.maximum(2, g.uniform(wid[0], wid[1], k) * SR))
def spit(n, rate, g, fr=(500, 3800), amp=1.): return bubbles(n, rate, fr, g, amp, 2.5, .8) + .35 * bp(clicks(n, env(rate, n) * 1.3, g, (.0003, .003)), 900, 7000)
# ---------- space ----------
def ir(sec, g, bright=5000., dark=900., pre=.004, dens=1., stereo=True):
    """diffuse outdoor tail: HF dies first"""
    n = N(sec); t = np.arange(n) / SR; o = []
    for _ in range(2 if stereo else 1):
        x = g.standard_normal(n) * (g.random(n) < np.clip(dens * .02 + t * dens * 3, 0, 1)); y = tvf(x, np.geomspace(bright, dark, n), .6) * 10 ** (-3 * t / sec) * np.clip(t / .012, 0, 1); y = np.concatenate([np.zeros(N(pre + .002 * g.random())), y])[:n]; o.append(y / np.sqrt(np.sum(y * y)))
    return np.array(o) if stereo else o[0]
def conv(x, h):
    if h.ndim == 1: return ss.fftconvolve(x, h)[:len(x) + len(h) - 1]
    if x.ndim == 1: return np.stack([ss.fftconvolve(x, k) for k in h])
    return np.stack([ss.fftconvolve(a, k) for a, k in zip(x, h)])
def add(buf, x, t, gain=1., pan=0., itd=True):
    """mix mono/stereo x into (2,n) buffer at t seconds; wraps around so beds stay seamless"""
    n = buf.shape[-1]; i = int(t * SR) % n
    if x.ndim == 1:
        a = (pan + 1) * np.pi / 4; d = int(abs(pan) * .0006 * SR) if itd else 0; ch = [(x * np.cos(a) * gain, d if pan > 0 else 0), (x * np.sin(a) * gain, d if pan < 0 else 0)]
    else: ch = [(x[0] * gain, 0), (x[1] * gain, 0)]
    for c, (y, d) in enumerate(ch):
        k = i + d; 
        while len(y): m = min(len(y), n - k % n); buf[c, k % n:k % n + m] += y[:m]; y = y[m:]; k += m
    return buf
def far(x, dist, g=None):
    """air absorption + ground effect for a source at dist metres (no gain change)"""
    return lp(x, float(np.clip(22000 / (1 + dist / 45.), 250, 20000)), 1) if dist > 5 else x
def wrap(x, n):
    """fold the tail back to the head: circular signal of n samples"""
    y = np.array(x[..., :n]); r = x[..., n:]
    while r.shape[-1]: m = min(n, r.shape[-1]); y[..., :m] += r[..., :m]; r = r[..., m:]
    return y
# ---------- measurement ----------
def kweight(x, sr=SR):
    if sr == 48000: b1, a1, b2, a2 = [1.53512485958697, -2.69169618940638, 1.19839281085285], [1, -1.69065929318241, .73248077421585], [1, -2, 1], [1, -1.99004745483398, .99007225036621]; return ss.lfilter(b2, a2, ss.lfilter(b1, a1, x))
    return kweight(ss.resample_poly(x, 48000 // 1000, sr // 1000))
def lufs(x, win=.4):
    """(integrated gated, max momentary) in LUFS"""
    x = np.atleast_2d(x); y = np.sum([kweight(c) ** 2 for c in x], 0); w = min(N(win), len(y)); c = np.concatenate([[0], np.cumsum(y)]); h = max(1, w // 4); i = np.arange(0, len(y) - w + 1, h); m = (c[i + w] - c[i]) / w; l = -.691 + 10 * np.log10(m + 1e-12); k = m[l > -70]
    if not len(k): return -90., -90.
    r = -.691 + 10 * np.log10(k.mean()) - 10; k2 = m[(l > -70) & (l > r)]; return float(-.691 + 10 * np.log10(k2.mean())), float(l.max())
# ---------- bank io ----------
def save(bank, items, sr=32000, kbps=80, kind='', stereo=False, **meta):
    """items: {name: array (n) or (2,n)}; writes .cache/audio/<bank>.npz for audio_pack.py. Each item keeps 48 kHz float"""
    np.savez(os.path.join(OUT, bank + '.npz'), **{k: np.asarray(v, np.float32) for k, v in items.items()}); json.dump(dict(sr=sr, kbps=kbps, kind=kind, stereo=stereo, **meta), open(os.path.join(OUT, bank + '.json'), 'w'))
    for k, v in items.items(): i, m = lufs(v); print(f'  {bank}/{k:16s} {np.shape(v)[-1]/SR:6.2f}s pk {np.max(np.abs(v)):.2f} lufs {i:6.1f} max {m:6.1f}')
