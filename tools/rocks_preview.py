#!/usr/bin/env python3
"""CPU look-dev of the sculpts: rocks_preview.py id[,id...] out.png [cols] [size]"""
import sys, numpy as np, time
from PIL import Image
from rocks_lib import *
from rocks_specs import S, ORDER
ids = ORDER if sys.argv[1] == 'all' else sys.argv[1].split(','); cols = int(sys.argv[3]) if len(sys.argv) > 3 else 4; W = int(sys.argv[4]) if len(sys.argv) > 4 else 420; tiles = []
for i in ids:
    t = time.time(); d = S[i]; lo, hi_ = np.array(d['lo'], float), np.array(d['hi'], float); h = (hi_-lo).max()/90; n = np.ceil((hi_-lo)/h).astype(int)+1; Q, p = np.ascontiguousarray(d['Q'], dtype=np.float64), d['p'].astype(float); G = grid_eval(d['kind'], lo, h, n, Q, p, d['s'])
    off = 0.
    bone = d['mat'] in ('bone', 'egg') or i == 'stalactite'; c = (lo+hi_)/2; r = np.linalg.norm(hi_-lo)/2
    e = c+np.array([.62, .30, .92])/1.15*r*2.0; fov = .78 if not bone else .74
    if bone: lo2 = lo.copy(); im = trace(d['kind'], Q, p, d['s'], lo, hi_, W, W, e, c, fov, G, lo, h, dirs(48), lo[1]-.02*r)
    else: e[1] = max(e[1], .8); im = trace(d['kind'], Q, p, d['s'], lo, hi_, W, W, e, c, fov, G, lo, h, dirs(48))
    tiles.append(Image.fromarray(tonemap(im))); print(i, n, f'{time.time()-t:.1f}s', flush=True)
r = -(-len(tiles)//cols); sh = Image.new('RGB', (cols*W, r*W)); [sh.paste(t, (k % cols*W, k//cols*W)) for k, t in enumerate(tiles)]; sh.save(sys.argv[2])
