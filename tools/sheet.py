#!/usr/bin/env python3
"""contact sheet: sheet.py out.jpg cols width img1 img2 ...  (saves tokens when reviewing several shots at once)"""
import sys
from PIL import Image
o, c, w = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); L = [Image.open(p).convert('RGB') for p in sys.argv[4:]]; L = [i.resize((w, round(i.height*w/i.width)), Image.LANCZOS) for i in L]; h = max(i.height for i in L); r = -(-len(L)//c); S = Image.new('RGB', (c*w, r*h))
for k, i in enumerate(L): S.paste(i, (k % c*w, k//c*h))
S.save(o, quality=88)
