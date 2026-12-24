"""Encode .cache/audio/*.npz to assets/audio/*.m4a + audio.json, then decode every file again and measure it.
Bank layout: 50 ms silence, a sync burst, 200 ms silence, slices with 80 ms gaps. The engine finds the burst after decoding, so encoder priming never matters."""
import sys, os, glob, json, subprocess, numpy as np; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from audio_dsp import *
A = os.path.join(ROOT, 'assets/audio'); MF = os.path.join(A, 'audio.json'); only = sys.argv[1].split(',') if len(sys.argv) > 1 else None
man = json.load(open(MF)) if os.path.exists(MF) else {'banks': {}}; man['syncAt'] = .05; B = man['banks']; bad = []
b_ = N(.004); BURST = .6 * np.hanning(2 * b_ + 1) * np.cos(2 * np.pi * 2500 * np.arange(-b_, b_ + 1) / SR)
for f in sorted(glob.glob(OUT + '/[vsbm]_*.npz')):
    nm = os.path.basename(f)[:-4]
    if only and not any(nm.startswith(o) for o in only): continue
    m = json.load(open(f[:-4] + '.json')); z = np.load(f); ch = 2 if m['stereo'] else 1; parts = [np.zeros((ch, N(.25)))]; c = N(.05); parts[0][:, c - b_:c + b_ + 1] = BURST; t = N(.25); cues = {}
    for k in z.files:
        x = np.atleast_2d(np.asarray(z[k], float)); x = x[:ch]; assert np.isfinite(x).all(), (nm, k)
        if m['kind'] == 'bed': cues[k] = [round(t / SR, 4), round(x.shape[1] / SR, 4)]; parts.append(x)   # circular: engine crossfades between random offsets
        else:   # trim silence, keep gentle ends
            e = np.abs(x).max(0); w = np.flatnonzero(e > 10 ** (-58 / 20)); a, b = max(0, w[0] - N(.002)), min(x.shape[1], w[-1] + N(.02)); x = fade(x[:, a:b], .0015, .015); x = x * min(1., .84 / np.abs(x).max()); cues[k] = [round(t / SR, 4), round(x.shape[1] / SR, 4)]; parts += [x, np.zeros((ch, N(.08)))]; t += N(.08)
        t += x.shape[1]
    y = np.concatenate(parts, 1).T.astype(np.float32); out = os.path.join(A, nm + '.m4a'); r = subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', str(ch), '-i', '-', '-ar', str(m['sr']), '-c:a', 'aac_at', '-b:a', f"{m['kbps']}k", '-movflags', '+faststart', '-map_metadata', '-1', out], input=y.tobytes(), capture_output=True)
    if r.returncode: print(nm, r.stderr.decode()[:300]); bad.append(nm); continue
    d = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', out, '-f', 'f32le', '-'], capture_output=True).stdout, np.float32).reshape(-1, ch).T; sr = m['sr']; s0 = np.argmax(np.abs(d[0, :int(.2 * sr)])) / sr - .05; pk = np.abs(d).max(); dcv = np.abs(d.mean(1)).max(); L = {}
    for k, (a, n) in cues.items(): q = d[:, int((a + s0) * sr):int((a + s0 + n) * sr)]; up = ss.resample_poly(q, 48000 // 8000, sr // 8000, axis=1); L[k] = lufs(up)[0 if m['kind'] == 'bed' else 1]
    v = np.array(list(L.values())); B[nm] = dict(sr=sr, ch=ch, dur=round(d.shape[1] / sr, 3), kind=m['kind'], cues=cues); print(f"{nm:18s} {len(cues):3d} cues {d.shape[1]/sr:6.1f}s {os.path.getsize(out)/1e6:5.2f} MB ram {d.size*4/1e6:5.1f} MB sync {s0*1000:+5.1f}ms pk {pk:.2f} dc {dcv:.4f} lufs {v.min():.1f}..{v.max():.1f}" + ('  CLIP' if pk > 1 else '') + ('  DC' if dcv > .004 else ''))
json.dump(man, open(MF, 'w'), separators=(',', ':')); print(f"{len(B)} banks, {sum(os.path.getsize(p) for p in glob.glob(A+'/*'))/1e6:.2f} MB, all decoded {sum(b['dur']*b['sr']*b['ch']*4 for b in B.values())/1e6:.0f} MB", 'BAD ' + str(bad) if bad else '')
