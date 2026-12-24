"""Spectrogram contact sheet: audio_sheet.py out.png bank[:name,name] ... [--cols 4] [--fmax 12000] [--w 420] [--h 190]
Reads .cache/audio/<bank>.npz (or .wav/.m4a paths). Log frequency 20 Hz..fmax, 80 dB range, waveform strip and RMS line below."""
import sys, os, numpy as np, subprocess
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PIL import Image, ImageDraw
import scipy.signal as ss
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); a = sys.argv[1:]; o = dict(cols=4, fmax=12000, w=420, h=190, maxs=0)
i = 0; L = []
while i < len(a):
    if a[i].startswith('--'): o[a[i][2:]] = int(a[i + 1]); i += 2
    else: L.append(a[i]); i += 1
out = L.pop(0); items = []
for s in L:
    if s.endswith(('.wav', '.m4a')): x = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', s, '-f', 'f32le', '-ac', '1', '-ar', '48000', '-'], capture_output=True).stdout, np.float32); items.append((os.path.basename(s), x)); continue
    b, _, n = s.partition(':'); z = np.load(f'{R}/.cache/audio/{b}.npz'); 
    for k in (n.split(',') if n else z.files): items.append((f'{b}/{k}', z[k]))
stops = np.array([[0, 0, 4], [40, 11, 84], [101, 21, 110], [159, 42, 99], [212, 72, 66], [245, 125, 21], [250, 193, 39], [252, 255, 164]], float); lut = np.stack([np.interp(np.linspace(0, 7, 256), range(8), stops[:, c]) for c in range(3)], 1).astype(np.uint8)
W, H = o['w'], o['h']; S = 46; cells = []
for name, x in items:
    x = x.mean(0) if x.ndim == 2 else x; 
    if o['maxs']: x = x[:o['maxs'] * 48000]
    x = np.asarray(x, float); im = np.zeros((H + S + 14, W, 3), np.uint8); nf = 4096; x2 = np.pad(x, nf // 2); hop = max(1, (len(x2) - nf) / (W - 1)); idx = (np.arange(W) * hop).astype(int)
    P = np.zeros((W, nf // 2 + 1))
    sub = max(1, int(hop // 1024)); w = np.hanning(nf); ws = np.pad(np.hanning(1024), 1536)
    for k in range(min(sub, 6)): j = np.minimum(idx + int(k * hop / min(sub, 6)), len(x2) - nf); fr = x2[j[:, None] + np.arange(nf)]; P += np.abs(np.fft.rfft(fr * w)) ** 2 + 0; 
    Q = np.abs(np.fft.rfft(x2[np.minimum(idx, len(x2) - nf)[:, None] + np.arange(nf)] * ws)) ** 2 * 16
    f = np.geomspace(20, o['fmax'], H)[::-1]; b = f / (48000 / nf); b0 = np.floor(b).astype(int); t = b - b0; mix = np.clip(np.log2(f / 300) / 2, 0, 1)   # long window low, short window high
    A = (P[:, b0] * (1 - t) + P[:, b0 + 1] * t); B = (Q[:, b0] * (1 - t) + Q[:, b0 + 1] * t); D = 10 * np.log10((A * (1 - mix) + B * mix) * (f / 200) ** .6 + 1e-12); D -= D.max(); im[14:14 + H] = lut[np.clip((D.T + 75) / 75 * 255, 0, 255).astype(int)]
    e = np.linspace(0, len(x), W + 1).astype(int); mx = [np.max(np.abs(x[e[q]:e[q + 1] + 1])) for q in range(W)]
    for q in range(W): h = int(mx[q] * (S - 4) / 2); im[14 + H + S // 2 - h:14 + H + S // 2 + h + 1, q] = (90, 170, 150)
    I = Image.fromarray(im); d = ImageDraw.Draw(I); d.text((3, 1), f'{name}  {len(x)/48000:.2f}s  pk {np.max(np.abs(x)):.2f}', fill=(230, 230, 230))
    for fq in (50, 100, 200, 500, 1000, 2000, 5000, 10000):
        if fq < o['fmax']: y = 14 + int(np.interp(-np.log(fq), -np.log(f), np.arange(H))); d.line((0, y, 5, y), fill=(255, 255, 255)); d.text((7, y - 5), str(fq), fill=(170, 170, 170))
    cells.append(I)
c = o['cols']; r = -(-len(cells) // c); SH = Image.new('RGB', (c * (W + 4), r * (H + S + 18)), (30, 30, 30))
for k, I in enumerate(cells): SH.paste(I, (k % c * (W + 4), k // c * (H + S + 18)))
os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True); SH.save(out); print(out, SH.size)
