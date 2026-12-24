#!/usr/bin/env python3
"""static web build: copies the game to site/, packs large binaries losslessly, recompresses textures.
usage: build_web.py   (output: site/, about 120 mb on disk, 79 mb per first visit)"""
import glob, gzip, io, json, os, shutil
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from PIL import Image
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); os.chdir(ROOT)
if os.path.exists('site'): raise SystemExit('site/ exists: move it away first')
for d in ('src', 'vendor', 'assets'): shutil.copytree(d, f'site/{d}', ignore=shutil.ignore_patterns('.DS_Store', 'dev*.js', 'orig'))
shutil.copy('media/storm.jpg', 'site/preview.jpg')

def height(path, n=4096):
    """2-d gradient predictor, zigzag, split bytes: 33.6 mb -> 10.6 mb after gzip"""
    h = np.fromfile(path, '<u2').reshape(n, n).astype(np.int32); q = h.copy()
    q[1:, 1:] = h[1:, 1:] - h[1:, :-1] - h[:-1, 1:] + h[:-1, :-1]; q[0, 1:] = h[0, 1:] - h[0, :-1]; q[1:, 0] = h[1:, 0] - h[:-1, 0]
    d = (q & 65535).astype(np.uint16).astype(np.int16).astype(np.int32); z = ((d << 1) ^ (d >> 15)).astype(np.uint16)
    return np.concatenate([(z & 255).astype(np.uint8).ravel(), (z >> 8).astype(np.uint8).ravel()]).tobytes()

packed = []
for p in sorted(glob.glob('site/assets/**/*', recursive=True)):
    if not p.endswith(('.bin', '.glb')) or os.path.getsize(p) < 20000: continue
    raw = open(p, 'rb').read(); hm = p.endswith('world/height.bin'); z = gzip.compress(height(p) if hm else raw, 9)
    if hm or len(z) < len(raw) * .92: open(p + '.pak', 'wb').write(z); os.remove(p); packed.append(os.path.relpath(p, 'site'))

def texture(p):
    im = Image.open(p); im.load(); normal = '_n.' in p or 'normal' in p; q = (66 if normal else 70) if '/ground/' in p else 80 if '/human/' in p else 72
    b = io.BytesIO(); im.save(b, 'WEBP', quality=q, alpha_quality=88, method=5, exact=True)   # exact: alpha carries data, not opacity
    if b.tell() < os.path.getsize(p) * .9: open(p, 'wb').write(b.getvalue())
with ThreadPoolExecutor(4) as ex: list(ex.map(texture, [p for p in glob.glob('site/assets/**/*.webp', recursive=True) if os.path.getsize(p) > 150000]))

head = open('tools/web_head.html').read().replace('__PAK__', json.dumps(packed)); s = open('index.html').read(); i = s.index('<script'); open('site/index.html', 'w').write(s[:i] + head + s[i:]); open('site/.nojekyll', 'w').close()
print(len(packed), 'files packed,', sum(os.path.getsize(p) for p in glob.glob('site/**/*', recursive=True) if os.path.isfile(p)) // 10**6, 'mb')
