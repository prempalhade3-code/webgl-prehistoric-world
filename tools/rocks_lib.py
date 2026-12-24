"""Signed-distance rock kit (numba). Shared by rocks_sdf / rocks_bake / rocks_caves / rocks_big.  negative = inside, metres, y up."""
import numpy as np, os, json, time, math
from numba import njit, prange
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); CACHE = os.path.join(ROOT, '.cache/rocks'); OUT = os.path.join(ROOT, 'assets/rocks'); os.makedirs(CACHE, exist_ok=True); os.makedirs(OUT, exist_ok=True)
F = dict(cache=True, fastmath=True, error_model='numpy')
M32 = 0xffffffff
@njit(**F)
def hi(i, j, k, s):
    h = (i*374761393 ^ j*668265263 ^ k*1440670441 ^ s*1274126177) & M32
    h = ((h ^ (h >> 15))*2246822519) & M32; h = ((h ^ (h >> 13))*3266489917) & M32
    return h ^ (h >> 16)
@njit(**F)
def hf(i, j, k, s): return hi(i, j, k, s)/4294967296.0
@njit(**F)
def sst(a, b, x):
    t = (x-a)/(b-a); t = 0. if t < 0 else 1. if t > 1 else t
    return t*t*(3-2*t)
@njit(**F)
def smax(a, b, k):
    if k <= 0: return max(a, b)
    h = max(k-abs(a-b), 0.)/k; return max(a, b)+h*h*k*.25
@njit(**F)
def smin(a, b, k): return -smax(-a, -b, k)
@njit(**F)
def gn(x, y, z, s):
    i = int(np.floor(x)); j = int(np.floor(y)); k = int(np.floor(z)); fx = x-i; fy = y-j; fz = z-k
    u = fx*fx*fx*(fx*(fx*6-15)+10); v = fy*fy*fy*(fy*(fy*6-15)+10); w = fz*fz*fz*(fz*(fz*6-15)+10); r = 0.
    for a in range(2):
        wa = u if a else 1-u
        for b in range(2):
            wb = wa*(v if b else 1-v)
            for c in range(2):
                h = hi(i+a, j+b, k+c, s); r += wb*(w if c else 1-w)*(((h & 1023)-511.5)*(fx-a)+((h >> 10 & 1023)-511.5)*(fy-b)+((h >> 20 & 1023)-511.5)*(fz-c))
    return r*.0029
@njit(**F)
def n1(x, s): i = int(np.floor(x)); f = x-i; f = f*f*(3-2*f); return hf(i, 0, 0, s)*(1-f)+hf(i+1, 0, 0, s)*f
@njit(**F)
def fbm(x, y, z, o, s):
    a = 1.; r = 0.; t = 0.
    for i in range(o): r += a*gn(x, y, z, s+i); t += a; a *= .5; x = x*2.03+17.1; y = y*2.03-9.7; z = z*2.03+5.3
    return r/t
@njit(**F)
def ridge(x, y, z, o, s):
    a = 1.; r = 0.; t = 0.; w = 1.
    for i in range(o): n = 1-min(1., abs(gn(x, y, z, s+i))*1.7); n = n*n*w; w = min(1., n*1.7); r += a*n; t += a; a *= .5; x = x*2.03+17.1; y = y*2.03-9.7; z = z*2.03+5.3
    return r/t
@njit(**F)
def scal(x, y, z, s, kap, tilt, off):
    """facetted chips: lower envelope of tilted paraboloids. sharp outward ridges between scooped or flat facets. mean about .3"""
    i = int(np.floor(x)); j = int(np.floor(y)); k = int(np.floor(z)); best = 1e9
    for a in range(-1, 2):
        for b in range(-1, 2):
            for c in range(-1, 2):
                h = hi(i+a, j+b, k+c, s); dx = i+a+(h & 1023)/1023.-x; dy = j+b+(h >> 10 & 1023)/1023.-y; dz = k+c+(h >> 20 & 1023)/1023.-z; q = kap*(dx*dx+dy*dy+dz*dz)
                if q-tilt*1.6 > best: continue
                g = hi(i+a, j+b, k+c, s+91); v = q+off*((g & 255)/255.)+tilt*(((g >> 8 & 255)/127.5-1)*dx+((g >> 16 & 255)/127.5-1)*dy+((g >> 24 & 255)/127.5-1)*dz)
                if v < best: best = v
    return best
@njit(**F)
def worley(x, y, z, s):
    """returns F1, border distance (exact-ish), id hash"""
    i = int(np.floor(x)); j = int(np.floor(y)); k = int(np.floor(z)); f1 = 1e9; mx = my = mz = 0.; idh = 0
    for a in range(-1, 2):
        for b in range(-1, 2):
            for c in range(-1, 2):
                h = hi(i+a, j+b, k+c, s); dx = i+a+(h & 1023)/1023.-x; dy = j+b+(h >> 10 & 1023)/1023.-y; dz = k+c+(h >> 20 & 1023)/1023.-z; q = dx*dx+dy*dy+dz*dz
                if q < f1: f1 = q; mx, my, mz = dx, dy, dz; idh = h
    bd = 1e9
    for a in range(-2, 3):
        for b in range(-2, 3):
            for c in range(-2, 3):
                if abs(a)+abs(b)+abs(c) > 4: continue
                h = hi(i+a, j+b, k+c, s); dx = i+a+(h & 1023)/1023.-x; dy = j+b+(h >> 10 & 1023)/1023.-y; dz = k+c+(h >> 20 & 1023)/1023.-z
                ex = dx-mx; ey = dy-my; ez = dz-mz; L = ex*ex+ey*ey+ez*ez
                if L > 1e-6: bd = min(bd, (.5*(dx+mx)*ex+.5*(dy+my)*ey+.5*(dz+mz)*ez)/math.sqrt(L))
    return math.sqrt(f1), bd, idh
@njit(**F)
def vor2(x, z, s, jit):
    """2D voronoi: border distance, id hash, centre x,z"""
    i = int(np.floor(x)); k = int(np.floor(z)); f1 = 1e9; mx = mz = 0.; idh = 0
    for a in range(-1, 2):
        for c in range(-1, 2):
            h = hi(i+a, 5, k+c, s); ox = .5*(k+c & 1); dx = i+a+ox+.5+jit*((h & 1023)/1023.-.5)-x; dz = k+c+.5+jit*((h >> 10 & 1023)/1023.-.5)-z; q = dx*dx+dz*dz
            if q < f1: f1 = q; mx, mz = dx, dz; idh = h
    bd = 1e9
    for a in range(-3, 4):
        for c in range(-2, 3):
            h = hi(i+a, 5, k+c, s); ox = .5*(k+c & 1); dx = i+a+ox+.5+jit*((h & 1023)/1023.-.5)-x; dz = k+c+.5+jit*((h >> 10 & 1023)/1023.-.5)-z; ex = dx-mx; ez = dz-mz; L = ex*ex+ez*ez
            if L > 1e-6: bd = min(bd, (.5*(dx+mx)*ex+.5*(dz+mz)*ez)/math.sqrt(L))
    return bd, idh, x+mx, z+mz
@njit(**F)
def poly(x, y, z, Q, a, b, k):
    d = -1e9
    for i in range(a, b):
        v = Q[i, 0]*x+Q[i, 1]*y+Q[i, 2]*z-Q[i, 3]; d = v if i == a else smax(d, v, k)
    return d
@njit(**F)
def capsule(x, y, z, ax, ay, az, bx, by, bz, ra, rb):
    ex = bx-ax; ey = by-ay; ez = bz-az; L = ex*ex+ey*ey+ez*ez; t = ((x-ax)*ex+(y-ay)*ey+(z-az)*ez)/L; t = 0. if t < 0 else 1. if t > 1 else t
    return math.sqrt((x-ax-ex*t)**2+(y-ay-ey*t)**2+(z-az-ez*t)**2)-(ra+(rb-ra)*t)
@njit(**F)
def ell(x, y, z, a, b, c):
    q = math.sqrt((x/a)**2+(y/b)**2+(z/c)**2); g = math.sqrt((x/a/a)**2+(y/b/b)**2+(z/c/c)**2)+1e-9; return q*(q-1)/g
# ------------------------------------------------------------------ rock kinds. p = parameters, Q = planes / sub parts, s = seed. each returns (distance, tone 0..1)
@njit(**F)
def bedding(x, y, z, p, s):
    """p[8..10]=bed normal, p[11]=thickness, p[12]=amp. returns displacement outward, tone"""
    q = p[8]*x+p[9]*y+p[10]*z+.09*gn(x*.6, y*.6, z*.6, s+70)+.02*gn(x*2.5, y*2.5, z*2.5, s+71); t = q/p[11]+1.1*n1(q*.43/p[11]+7, s+72)*1.; i = int(np.floor(t)); f = t-i
    h0 = hf(i, 1, 0, s+73); hm = hf(i-1, 1, 0, s+73); e = sst(0., .16, f); set_ = hm+(h0-hm)*e; g = math.exp(-(min(f, 1-f)/.07)**2)
    hard = hf(i, 2, 0, s+74); fine = gn(q*31, x*.7, z*.7, s+75)*.5+gn(q*70, x*1.1, z*1.1, s+76)*.35; local = gn(x*1.3+i*7.7, y*.2, z*1.3-i*3.1, s+77)
    o = p[12]*(set_-.5+.55*local*(1-.5*hard))-g*p[12]*.35+fine*.007*(1.4-hard)
    return o, min(1., max(0., .5+.55*(h0-.5)+.18*fine-.25*g))
@njit(**F)
def f_block(x, y, z, Q, p, s):
    """jointed crystalline rock: planes + chips + cracks. p: k,A1,f1,A2,f2,A3,f3,crack | bedding 8..12 | 13 fine | 14 warp | 15 nplanes"""
    w = p[14]; wx = x+w*gn(x*.9, y*.9, z*.9, s+1); wy = y+w*gn(x*.9+9, y*.9, z*.9, s+2); wz = z+w*gn(x*.9, y*.9+9, z*.9, s+3); n = int(p[15]); d = poly(wx, wy, wz, Q, 0, n, p[0]); tone = .5+.5*fbm(x*.8, y*.8, z*.8, 3, s+5)
    if d > .6: return d*.8, tone
    vx = wx+.10*gn(x*3, y*3, z*3, s+11); vy = wy+.10*gn(x*3+5, y*3, z*3, s+12); vz = wz+.10*gn(x*3, y*3+5, z*3, s+13)
    if p[1] > 0: d -= p[1]*(scal(vx*p[2], vy*p[2], vz*p[2], s+20, .55, .5, .7)-.32)
    if p[3] > 0:
        m = .35+.65*sst(-.25, .35, gn(x*1.1, y*1.1, z*1.1, s+31)); d -= p[3]*m*(scal(vx*p[4], vy*p[4], vz*p[4], s+30, .8, .6, .5)-.3)
        if p[5] > 0: d -= p[5]*(.25+.75*m)*(scal(vx*p[6]*1.1, vy*p[6]*.9, vz*p[6], s+40, .9, .7, .4)-.3)
    if p[12] > 0: o, tone = bedding(x, y, z, p, s); d -= o
    if p[7] > 0:
        for i in range(n, Q.shape[0]):
            q = Q[i, 0]*x+Q[i, 1]*y+Q[i, 2]*z-Q[i, 3]+.13*gn(x*1.4, y*1.4, z*1.4, s+50+i)+.05*gn(x*5, y*5, z*5, s+60+i)+.015*gn(x*17, y*17, z*17, s+65+i); m = sst(-.1, .3, gn(x*.9+i*3, y*.9, z*.9, s+55)+.10); g = math.exp(-abs(q)/(.005+.011*m*m))*m; d += p[7]*g+p[7]*.55*m*(q/math.sqrt(q*q+.0004)); tone -= .3*g
    d -= p[13]*(fbm(x*9, y*9, z*9, 3, s+80)+.45*gn(x*55, y*55, z*55, s+84)*.6)
    return d*.72, min(1., max(0., tone))
@njit(**F)
def f_cluster(x, y, z, Q, p, s):
    """many stones: Q rows: header [cx,cy,cz,r] followed by p[1] planes (unit scale). p0 = smooth k"""
    m = int(p[1]); n = Q.shape[0]//(m+1); d = 1e9; id_ = 0
    for i in range(n):
        b = i*(m+1); cx, cy, cz, r = Q[b, 0], Q[b, 1], Q[b, 2], Q[b, 3]; q = math.sqrt((x-cx)**2+(y-cy)**2+(z-cz)**2)
        if q-1.5*r > d: continue
        if q > 2.2*r: v = q-1.5*r
        else: v = r*poly((x-cx)/r, (y-cy)/r, (z-cz)/r, Q, b+1, b+1+m, p[0]); v -= r*p[2]*(scal(x*2.6/r+i, y*2.6/r, z*2.6/r, s+20, .8, .6, .5)-.3) if v < .3*r else 0.
        if v < d: d = v; id_ = i
    if d < .1: d -= p[13]*(fbm(x*16, y*16, z*16, 3, s+80))
    return d*.75, hf(id_, 3, 0, s)
@njit(**F)
def f_columns(x, y, z, Q, p, s):
    """basalt columns. p0 radius(cell size), p1 outline rx, p2 rz, p3 hmax, p4 lean, p5 = wall mode"""
    c = p[0]; lx = x-p[4]*y+.10*gn(y*.35, x*.2, z*.2, s+4); lz = z+.10*gn(y*.35, x*.2+9, z*.2, s+5); bd, h, cx, cz = vor2(lx/c, lz/c*1.1547, s, .42); cx *= c; cz *= c/1.1547; bd *= c*.93
    r1 = (h >> 20 & 255)/255.; r2 = (h >> 4 & 255)/255.; q = math.sqrt((cx/p[1])**2+(cz/p[2])**2)+.25*gn(cx*.7, 3., cz*.7, s+6); tone = .35+.4*r1
    if p[5] > 0: top = p[3]*(.74+.30*gn(cx*.23, 1., cz*.23, s+7)+.16*(r2-.5)) - max(0., cz)*1.9 - max(0., abs(cx)/p[1]-.55)*p[3]*1.0; top = -1. if cz > p[2] or abs(cx) > p[1] else top
    else: top = p[3]*(1.05-.75*q*q)*(.82+.36*r2) if q < 1 else -1.
    top += .10*((r1-.5)*(lx-cx)+(r2-.5)*(lz-cz))/c*2-.05*((lx-cx)**2+(lz-cz)**2)/(c*c)
    if top <= -.6: return max(.03, bd*.6), tone
    seg = .55+.5*r1; jy = y/seg+r2*5+.05*gn(lx*3, y, lz*3, s+8); ji = np.floor(jy); jf = jy-ji; jh = hf(int(ji), int(h & 65535), 2, s); jg = math.exp(-(min(jf, 1-jf)*seg/.022)**2)
    side = -(bd-.022-.014*jh)+.024*jg; tp = y-top; d = smax(side, tp, .05); d -= .030*(scal(lx*3.6, y*3.6, lz*3.6, s+30, .8, .6, .5)-.3)+.012*(scal(lx*11, y*11, lz*11, s+40, .9, .7, .4)-.3)
    d -= .006*fbm(x*11, y*11, z*11, 3, s+80); d = min(d, max(bd, .015)) if d > 0 else d; return d*.75, min(1., max(0., tone+.25*(jh-.5)-.3*jg))
@njit(**F)
def f_karst(x, y, z, Q, p, s):
    """fluted limestone. Q rows: spikes x,z,height,radius. p0 blend, p1 flute amp, p2 flute freq, p3 pits"""
    d = 1e9; wx = x+.14*gn(x*1.1, y*.8, z*1.1, s+1); wz = z+.14*gn(x*1.1+7, y*.8, z*1.1, s+2); rn = 1.; dn = 1e9
    for i in range(Q.shape[0]):
        h = Q[i, 2]; t = min(1., max(0., y/h)); r = Q[i, 3]*(1-t)**.85*(1+.16*gn(y*1.7, i*3.3, 0., s+3))+.03; q = math.sqrt((wx-Q[i, 0]-.12*t*math.sin(i*2.1))**2+(wz-Q[i, 1]-.12*t*math.cos(i*1.7))**2); v = max((q-r)*.8, y-h)
        if v < dn: dn = v; rn = min(1., r/.42)
        d = smin(d, v, p[0])
    if d > .7: return d*.8, .5
    st = y*.16; a = abs(gn(wx*p[2], st, wz*p[2], s+10)); b = abs(gn(wx*p[2]*2.3, st*2, wz*p[2]*2.3, s+11)); up = .5+.5*sst(.1, 1.2, y)
    d -= rn*p[1]*up*(1-2.6*min(a, .38))+rn*p[1]*.42*(1-2.6*min(b, .38)); 
    if p[3] > 0:
        f1, bd, h = worley(x*2.1, y*2.6, z*2.1, s+20); r = .16+.26*((h >> 12 & 255)/255.); pit = max(0., r-f1)/r; d += p[3]*pit*pit*(1. if (h >> 5 & 7) < 4 else 0.)
        f1, bd, h = worley(x*7, y*7, z*7, s+21); d += p[3]*.22*max(0., .42-f1)
    o, tone = bedding(x, y, z, p, s); d -= o
    d -= .022*(scal(x*5, y*5, z*5, s+30, .8, .6, .5)-.3)+.008*fbm(x*14, y*14, z*14, 3, s+80); return d*.6, tone
@njit(**F)
def f_bomb(x, y, z, Q, p, s):
    """volcanic bomb with bread crust (p3) / jagged clinker (p4)"""
    d = ell(x, y-p[1]*.72, z, p[0], p[1], p[2])
    if d > .5: return d*.8, .4
    wx = x+.08*gn(x*3, y*3, z*3, s+1); wy = y+.08*gn(x*3, y*3+5, z*3, s+2); wz = z+.08*gn(x*3+5, y*3, z*3, s+3); d -= .10*fbm(x*1.7, y*1.7, z*1.7, 2, s+4); tone = .4+.4*gn(x*1.5, y*1.5, z*1.5, s+9)
    if p[3] > 0:
        f1, bd, h = worley(wx*4.2, wy*4.2, wz*4.2, s+5); g = math.exp(-(bd/.075)**2); d += p[3]*g-.02*min(bd, .3); f2, b2, h2 = worley(wx*11, wy*11, wz*11, s+6); d += .012*math.exp(-(b2/.09)**2)*(1-g); tone -= .3*g
    if p[4] > 0:
        d -= p[4]*(scal(wx*1.6, wy*1.6, wz*1.6, s+30, .6, .9, .9)-.3)+p[4]*.55*(ridge(wx*2.6, wy*2.6, wz*2.6, 3, s+10)-.42)+p[4]*.30*(scal(wx*5, wy*5, wz*5, s+31, .9, .9, .5)-.3)
    f1, bd, h = worley(x*16, y*16, z*16, s+20); d += .030*max(0., .5-f1)*(1. if h & 1 else .2); f1, bd, h = worley(x*38, y*38, z*38, s+21); d += .011*max(0., .5-f1)
    d -= .008*fbm(x*18, y*18, z*18, 3, s+80); return d*.6, min(1., max(0., tone))
@njit(**F)
def f_obs(x, y, z, Q, p, s):
    """obsidian: large conchoidal scoops with ripples"""
    d = poly(x+.05*gn(x, y, z, s), y, z, Q, 0, int(p[15]), .01)
    if d > .5: return d*.8, .5
    v = scal(x*p[2], y*p[2], z*p[2], s+20, 1.5, .35, .6); d -= p[1]*(v-.35); v2 = scal(x*p[4], y*p[4], z*p[4], s+30, 1.6, .5, .5); m = sst(.0, .3, gn(x*1.6, y*1.6, z*1.6, s+3)); d -= p[3]*m*(v2-.35)
    d -= .0011*math.sin(v*62+5*gn(x*2, y*2, z*2, s+5))*(1-m*.6)*sst(-.1, .3, gn(x*1.2, y*1.2, z*1.2, s+4)); d -= .0010*gn(x*40, y*40, z*40, s+7); band = gn(x*.9, y*5+1.4*gn(x*1.3, y*1.3, z*1.3, s+8), z*.9, s+9); return d*.7, .5+.5*band
@njit(**F)
def f_cliff(x, y, z, Q, p, s):
    """dressing slab: rock mass filling z<front(x,y). p0 hx, p1 h, p2 depth, p3 block w, p4 bed h, p5 setback, p6 overhang, p7 crack, p15 mode"""
    hx, H, D = p[0], p[1], p[2]; wx = x+.75*gn(x*.23, y*.23, z*.3, s+1)+.22*gn(x*.9, y*.9, z*.9, s+2)+.05*gn(x*4, y*4, z*4, s+13); wy = y+.65*gn(x*.23, y*.23+7, z*.3, s+3)+.20*gn(x*.9, y*.9+7, z*.9, s+4)+.05*gn(x*4, y*4+7, z*4, s+14)+p[14]*x
    tb = wy/p[4]+1.3*n1(wy*.31/p[4]+3, s+5); bi = int(np.floor(tb)); bf = tb-bi; ofs = hf(bi, 0, 1, s+6); w = p[3]*(.7+.7*hf(bi, 1, 1, s+6)); tc = wx/w+ofs*7+.5*n1(wx*.4/w+bi*3.1, s+7); ci = int(np.floor(tc)); cf = tc-ci
    bh = hf(bi, 5, 0, s+8); h0 = hf(ci, bi, 2, s+8); ey = min(bf, 1-bf)*p[4]; ex = min(cf, 1-cf)*w; set_ = p[5]*((bh-.5)*1.1+(h0-.5)*1.0+.6*gn(x*.21, y*.16, 0., s+9)); tilt = .12*((hf(ci, bi, 3, s)-.5)*(cf-.5)*w+(hf(ci, bi, 4, s)-.5)*(bf-.5)*p[4])
    e = max(0., 1-abs(x)/hx); fall = 1.1*(1-sst(0., .38, e+.10*gn(x*.5, y*.5, 3., s+10)))+1.0*(1-sst(0., .22, (H-y)/H+.06*gn(x*.4, 1., z*.4, s+11)))*(1-p[6])+.8*(1-sst(-.02, .16, y/H)); over = p[6]*1.1*sst(.45, .9, y/H)*sst(1.02, .93, y/H)*sst(.05, .4, e)
    ft = 1.1+set_+tilt+over*D*.45-fall*D*.62; cm = sst(-.25, .25, gn(x*.35, y*.35, 9., s+15)); g = (math.exp(-ex/.045)*cm+math.exp(-ey/.045)*(.35+.65*cm))*p[7]; rnd = .10*(math.exp(-ex/.10)+math.exp(-ey/.10)); d = (z-ft)*.7; d = smax(d, y-H-.5*gn(x*.4, 0., z*.4, s+12)*1.0, .3); d = max(d, -y-1.); d = max(d, abs(x)-hx); d = max(d, -z-D)
    if d > 1.4: return d*.7, .5
    d += g+rnd; d -= p[8]*(scal(x*.62, y*.62, z*.62, s+20, .55, .6, .8)-.32)+.13*(scal(wx*2.1, wy*2.1, z*2.1, s+30, .8, .6, .5)-.3)+.035*(scal(wx*7, wy*7, z*7, s+40, .9, .7, .4)-.3)+.03*fbm(x*2.5, y*2.5, z*2.5, 4, s+80); fine = gn(wy*9, x*.4, z*.4, s+75)
    if p[15] > 0: d -= .05*fine+.02*gn(wy*23, x*.6, z*.6, s+76)
    return d*.62, min(1., max(0., .5+.5*(bh-.5)+.25*(h0-.5)+.15*fine-.3*g))
@njit(**F)
def f_root(x, y, z, Q, p, s):
    """boulder gripped by roots. planes first (p15), then capsules rows pairs"""
    n = int(p[15]); d, tone = f_block(x, y, z, Q[:n], p, s); r = 1e9; wx = x+.05*gn(x*2.3, y*2.3, z*2.3, s+90); wy = y+.05*gn(x*2.3, y*2.3+4, z*2.3, s+91); wz = z+.05*gn(x*2.3+4, y*2.3, z*2.3, s+92)
    for i in range(n, Q.shape[0]-1, 2): r = smin(r, capsule(wx, wy, wz, Q[i, 0], Q[i, 1], Q[i, 2], Q[i+1, 0], Q[i+1, 1], Q[i+1, 2], Q[i, 3], Q[i+1, 3]), .05)
    r -= .012*gn(x*14, y*4, z*14, s+93)+.007*gn(x*30, y*9, z*30, s+94)
    return (smin(d, r*.8, .015), 2.) if r*.8 < d else (d, tone)
@njit(**F)
def f_spele(x, y, z, Q, p, s):
    """speleothems: Q rows x,z,ybase,ytip,rbase. p0 = ripple amp, p1 = blend, p2 = bell"""
    d = 1e9; id_ = 0
    for i in range(Q.shape[0]):
        a, b = Q[i, 2], Q[i, 3]; t = min(1., max(0., (y-a)/(b-a))); r = Q[i, 4]*((1-t)**p[2]*(1+.10*gn(y*2.3, i*5.5, 0., s+1))+.03); wob = .05*Q[i, 4]*5*t; q = math.sqrt((x-Q[i, 0]-wob*gn(y*.9, i*9., 1., s+2))**2+(z-Q[i, 1]-wob*gn(y*.9, i*9., 4., s+3))**2); v = q-r; e = (b-y)*(1 if b > a else -1); v = max(v, -e) if e < 0 else v
        if v < d: id_ = i
        d = smin(d, v, p[1])
    if d > .4: return d*.7, .5
    ang = math.atan2(z-Q[id_, 1], x-Q[id_, 0]); rip = math.sin(y*28+6*gn(y*1.7, x*2, z*2, s+4)+2.5*gn(x*5, y, z*5, s+5)); d -= p[0]*(.5*rip+.9*(1-2.4*min(.42, abs(gn(math.cos(ang)*2.1+id_*7, y*.35, math.sin(ang)*2.1, s+6)))))+.004*fbm(x*20, y*20, z*20, 2, s+8); return d*.6, .5+.3*rip*.5+.25*gn(y*3, x, z, s+7)
@njit(**F)
def f_arch(x, y, z, Q, p, s):
    a, b = 12., 9.5; wx = x+.9*gn(x*.16, y*.16, z*.16, s+1); wz = z+.9*gn(x*.16+5, y*.16, z*.16, s+2)+.05*x; yy = max(y, 0.); q = math.sqrt((wx/a)**2+(yy/b)**2); top = sst(3., 9., y); tr = (3.3-1.5*top)*(1+.25*(1. if x > 0 else -.4)*(1-top)); tz = 3.2-1.3*top; d = (math.sqrt(((q-1)*10.4/tr)**2+(wz/tz)**2)-1)*min(tr, tz)
    if d > 2: return d*.7, .5
    o, tone = bedding(x*.4, y*.4, z*.4, p, s); d -= o*2.5; d -= .55*(scal(x*.35, y*.42, z*.35, s+20, .6, .6, .7)-.32)+.14*(scal(x*1.4, y*1.6, z*1.4, s+30, .8, .6, .5)-.3)+.05*fbm(x*3, y*3, z*3, 3, s+80); return d*.6, tone
@njit(**F)
def f_terrace(x, y, z, Q, p, s):
    r = math.sqrt(x*x+z*z); w = r+1.6*gn(x*.22, 0., z*.22, s)+.8*gn(x*.6, 1., z*.6, s+1)+.22*gn(x*2., 2., z*2., s+2); H = 3.3; v = H*(1-sst(1.0, 12.5, w))/.36; i = np.floor(v); f = v-i; rim = math.exp(-((f-.13)/.07)**2)*.07; pool = sst(.16, .24, f) if v > .8 else 0.
    h = .36*(i+sst(0., .13, f))+rim-(.36*0.) if v > .35 else .36*v*1.
    if w < 1.6: h = .36*np.floor(H/.36)-.02; pool = 1.
    if y < h and pool < .5: h += .025*(gn(x*6, y*2.5, z*6, s+5)+.6*gn(x*15, y*4, z*15, s+6))
    return (y-h)*.55, 3. if pool > .5 else .45+.3*gn(x*2, y*6, z*2, s+7)
@njit(**F)
def f_geyser(x, y, z, Q, p, s):
    r = math.sqrt(x*x+z*z)*(1+.10*gn(x*1.2, y*1.2, z*1.2, s)); h = 1.75*math.exp(-(r/1.35)**1.5)+.30*math.exp(-(r/3.2)**2); d = (y-h)*.6; d = smax(d, -(r-.34-.10*max(0., y-1.)), .12); d -= .07*(1-2.4*min(.42, abs(gn(x*3, y*1.2, z*3, s+3))))+.05*(scal(x*3, y*3, z*3, s+4, .8, .5, .5)-.3)+.02*gn(x*14, y*14, z*14, s+5); return d*.7, .45+.35*gn(x*1.5, y*4, z*1.5, s+7)
@njit(**F)
def f_nest(x, y, z, Q, p, s):
    r = math.sqrt(x*x+z*z)*(1+.08*gn(x, 0., z, s)); h = .52*math.exp(-((r-1.35)/.42)**2)+.10*sst(1.2, .9, r); d = (y-h)*.6; a = math.atan2(z, x); t = abs(gn(x*7+gn(x*2, y*9, z*2, s+8)*2, y*11, z*7, s+1)); d += .05*(t*2.2-.5)*sst(.7, 1., r)*sst(2.2, 1.8, r)+.012*gn(x*21, y*21, z*21, s+2); return max(d, -y-.2), 2.
@njit(**F)
def f_track(x, y, z, Q, p, s):
    """tilted bedding plane with a line of three toed prints (x along the walk)"""
    e = max(abs(x)-9.5-.8*gn(z*.5, 0., 0., s), abs(z)-4.6-.7*gn(x*.5, 3., 0., s+1)); st = .16*sst(.0, .12, gn(x*.4, 0., z*.4, s+2)); h = 1.0+st+.015*math.sin(x*9+3*gn(x*.6, 0., z*.6, s+3))+.02*gn(x*1.6, 0., z*1.6, s+4); dip = 0.
    for k in range(9):
        cx = -8.2+k*2.05; cz = (.55 if k & 1 else -.55)-1.2; u = x-cx; v = z-cz; pr = min(ell(u+.12, v, 0., .28, .24, 1.), min(capsule(u, v, 0., .05, 0., 0., .62, .02, 0., .13, .05), min(capsule(u, v, 0., 0., .08, 0., .42, .36, 0., .12, .045), capsule(u, v, 0., 0., -.08, 0., .42, -.36, 0., .12, .045)))); dip = max(dip, sst(.05, -.08, pr)*.13); h += .045*math.exp(-((pr-.08)/.05)**2)
    for k in range(5):
        cx = -7.4+k*3.7; cz = 2.2+(.6 if k & 1 else -.6); pr = math.sqrt((x-cx)**2*.8+(z-cz)**2)-.52; dip = max(dip, sst(.05, -.12, pr)*.17); h += .06*math.exp(-((pr-.10)/.07)**2)
    d = (y-h+dip)*.7; d = smax(d, e*.7-.12*(scal(x*1.2, y*2.4, z*1.2, s+9, .8, .5, .6)-.3), .06); return max(d, -y-.8), .5+.3*gn(x*.8, y, z*.8, s+5)-1.2*dip
from rocks_bones import f_bone, BONES  # noqa: E402
@njit(**F)
def sdf(kind, x, y, z, Q, p, s):
    if kind == 0: return f_block(x, y, z, Q, p, s)
    if kind == 1: return f_cluster(x, y, z, Q, p, s)
    if kind == 2: return f_columns(x, y, z, Q, p, s)
    if kind == 3: return f_karst(x, y, z, Q, p, s)
    if kind == 4: return f_bomb(x, y, z, Q, p, s)
    if kind == 5: return f_obs(x, y, z, Q, p, s)
    if kind == 6: return f_cliff(x, y, z, Q, p, s)
    if kind == 7: return f_root(x, y, z, Q, p, s)
    if kind == 8: return f_spele(x, y, z, Q, p, s)
    if kind == 9: return f_arch(x, y, z, Q, p, s)
    if kind == 10: return f_terrace(x, y, z, Q, p, s)
    if kind == 11: return f_geyser(x, y, z, Q, p, s)
    if kind == 12: return f_nest(x, y, z, Q, p, s)
    if kind == 13: return f_track(x, y, z, Q, p, s)
    return f_bone(kind, x, y, z, s)
# ------------------------------------------------------------------ grids, surface nets, sampling
@njit(cache=True, fastmath=True, parallel=True)
def grid_eval(kind, lo, h, n, Q, p, s):
    G = np.empty((n[0], n[1], n[2]), np.float32)
    for i in prange(n[0]):
        for j in range(n[1]):
            for k in range(n[2]): G[i, j, k] = sdf(kind, lo[0]+i*h, lo[1]+j*h, lo[2]+k*h, Q, p, s)[0]
    return G
@njit(cache=True)
def surface_nets(G):
    nx, ny, nz = G.shape; idx = np.full((nx-1, ny-1, nz-1), -1, np.int32); n = 0
    for i in range(nx-1):
        for j in range(ny-1):
            for k in range(nz-1):
                m = (G[i, j, k] < 0)+(G[i+1, j, k] < 0)+(G[i, j+1, k] < 0)+(G[i+1, j+1, k] < 0)+(G[i, j, k+1] < 0)+(G[i+1, j, k+1] < 0)+(G[i, j+1, k+1] < 0)+(G[i+1, j+1, k+1] < 0)
                if 0 < m < 8: idx[i, j, k] = n; n += 1
    V = np.empty((n, 3), np.float32); T = np.empty((n*2+n, 6), np.int32); q = 0
    for i in range(nx-1):
        for j in range(ny-1):
            for k in range(nz-1):
                v = idx[i, j, k]
                if v < 0: continue
                sx = sy = sz = 0.; c = 0
                for a in range(2):
                    for b in range(2):
                        A = G[i, j+a, k+b]; B = G[i+1, j+a, k+b]
                        if (A < 0) != (B < 0): t = A/(A-B); sx += t; sy += a; sz += b; c += 1
                        A = G[i+a, j, k+b]; B = G[i+a, j+1, k+b]
                        if (A < 0) != (B < 0): t = A/(A-B); sx += a; sy += t; sz += b; c += 1
                        A = G[i+a, j+b, k]; B = G[i+a, j+b, k+1]
                        if (A < 0) != (B < 0): t = A/(A-B); sx += a; sy += b; sz += t; c += 1
                V[v, 0] = i+sx/c; V[v, 1] = j+sy/c; V[v, 2] = k+sz/c
    Tq = np.empty((3*n, 4), np.int32)
    for i in range(nx-1):
        for j in range(ny-1):
            for k in range(nz-1):
                a = G[i, j, k] < 0
                if j > 0 and k > 0 and i < nx-1 and a != (G[i+1, j, k] < 0):
                    w = (idx[i, j-1, k-1], idx[i, j, k-1], idx[i, j, k], idx[i, j-1, k]); Tq[q, 0] = w[0]; Tq[q, 1] = w[1 if a else 3]; Tq[q, 2] = w[2]; Tq[q, 3] = w[3 if a else 1]; q += 1
                if i > 0 and k > 0 and a != (G[i, j+1, k] < 0):
                    w = (idx[i-1, j, k-1], idx[i-1, j, k], idx[i, j, k], idx[i, j, k-1]); Tq[q, 0] = w[0]; Tq[q, 1] = w[1 if a else 3]; Tq[q, 2] = w[2]; Tq[q, 3] = w[3 if a else 1]; q += 1
                if i > 0 and j > 0 and a != (G[i, j, k+1] < 0):
                    w = (idx[i-1, j-1, k], idx[i, j-1, k], idx[i, j, k], idx[i-1, j, k]); Tq[q, 0] = w[0]; Tq[q, 1] = w[1 if a else 3]; Tq[q, 2] = w[2]; Tq[q, 3] = w[3 if a else 1]; q += 1
    T = np.empty((q*2, 3), np.int32)
    for i in range(q):
        a, b, c, d = Tq[i]; e = V[a]-V[c]; f = V[b]-V[d]
        if (e*e).sum() < (f*f).sum(): T[2*i] = (a, b, c); T[2*i+1] = (a, c, d)
        else: T[2*i] = (a, b, d); T[2*i+1] = (b, c, d)
    return V, T
@njit(**F)
def tri(G, x, y, z):
    """trilinear sample in grid units, clamped"""
    x = min(max(x, 0.), G.shape[0]-1.001); y = min(max(y, 0.), G.shape[1]-1.001); z = min(max(z, 0.), G.shape[2]-1.001); i = int(x); j = int(y); k = int(z); u = x-i; v = y-j; w = z-k
    a = (G[i, j, k]*(1-u)+G[i+1, j, k]*u)*(1-v)+(G[i, j+1, k]*(1-u)+G[i+1, j+1, k]*u)*v; b = (G[i, j, k+1]*(1-u)+G[i+1, j, k+1]*u)*(1-v)+(G[i, j+1, k+1]*(1-u)+G[i+1, j+1, k+1]*u)*v; return a*(1-w)+b*w
def dirs(n):
    i = np.arange(n)+.5; t = np.arccos(1-2*i/n); f = np.pi*(1+5**.5)*i; return np.stack([np.cos(f)*np.sin(t), np.cos(t), np.sin(f)*np.sin(t)], 1)
# ------------------------------------------------------------------ CPU preview (sphere tracing) so shapes can be judged without the GPU
@njit(cache=True, fastmath=True, parallel=True)
def trace(kind, Q, p, s, lo, hi_, W, H, eye, tgt, fov, G, glo, gh, dd, gy=0.):
    im = np.zeros((H, W, 3), np.float32); f = tgt-eye; f /= np.sqrt((f*f).sum()); r = np.array([-f[2], 0., f[0]]); r /= np.sqrt((r*r).sum()); u = np.array([r[1]*f[2]-r[2]*f[1], r[2]*f[0]-r[0]*f[2], r[0]*f[1]-r[1]*f[0]]); sun = np.array([.55, .62, .56]); sun /= np.sqrt((sun*sun).sum()); tn = math.tan(fov*.5)
    for j in prange(H):
        for i in range(W):
            a = (2*(i+.5)/W-1)*tn*W/H; b = (1-2*(j+.5)/H)*tn; d = f+r*a+u*b; d /= np.sqrt((d*d).sum()); t0 = 0.; t1 = 1e9
            for c in range(3):
                if abs(d[c]) > 1e-9: q0 = (lo[c]-eye[c])/d[c]; q1 = (hi_[c]-eye[c])/d[c]; t0 = max(t0, min(q0, q1)); t1 = min(t1, max(q0, q1))
            t = t0; hit = False
            if t0 < t1:
                for _ in range(260):
                    v = sdf(kind, eye[0]+d[0]*t, eye[1]+d[1]*t, eye[2]+d[2]*t, Q, p, s)[0]
                    if v < .0006*t: hit = True; break
                    t += v*.9
                    if t > t1: break
            tg = (gy-eye[1])/d[1] if d[1] < 0 else 1e9
            if hit and t < tg:
                x = eye+d*t; e = max(.0012, t/H*tn*1.2); n = np.zeros(3)
                for c in range(3): o = np.zeros(3); o[c] = e; n[c] = sdf(kind, x[0]+o[0], x[1]+o[1], x[2]+o[2], Q, p, s)[0]-sdf(kind, x[0]-o[0], x[1]-o[1], x[2]-o[2], Q, p, s)[0]
                n /= np.sqrt((n*n).sum())+1e-12; tone = sdf(kind, x[0], x[1], x[2], Q, p, s)[1]; alb = np.array([.25, .235, .215])*(.6+.8*tone) if tone < 1.5 else np.array([.10, .07, .045])
            elif tg < 1e8: x = eye+d*tg; n = np.array([0., 1., 0.]); alb = np.array([.10, .085, .06])
            else: im[j, i] = (.5, .6, .75); continue
            sh = 1.; tt = .02
            for _ in range(70):
                q = (x+n*.01+sun*tt-glo)/gh
                if q[0] < 0 or q[1] < 0 or q[2] < 0 or q[0] > G.shape[0]-1 or q[1] > G.shape[1]-1 or q[2] > G.shape[2]-1: break
                v = tri(G, q[0], q[1], q[2])
                if v < 0: sh = 0.; break
                tt += max(v, gh*.5)
            ao = 0.; w = 0.
            for m in range(dd.shape[0]):
                nd = (n*dd[m]).sum()
                if nd <= 0: continue
                w += nd; tt = .03; ok = 1.
                for _ in range(24):
                    q = x+n*.012+dd[m]*tt
                    if q[1] < gy: ok = .25; break
                    q = (q-glo)/gh
                    if q[0] < 0 or q[1] < 0 or q[2] < 0 or q[0] > G.shape[0]-1 or q[1] > G.shape[1]-1 or q[2] > G.shape[2]-1: break
                    v = tri(G, q[0], q[1], q[2])
                    if v < -.004: ok = .12; break
                    tt += max(v, gh)
                ao += nd*ok
            im[j, i] = alb*(np.array([5.2, 4.6, 3.8])*max(0., (n*sun).sum())*sh/3.14*1.7+np.array([.62, .72, .9])*ao/max(w, 1e-6))
    return im
def tonemap(im): x = im*.5; x = np.clip((x*(2.51*x+.03))/(x*(2.43*x+.59)+.14), 0, 1); return (np.clip(x, 0, 1)**(1/2.2)*255).astype(np.uint8)

# ------------------------------------------------------------------ quadric simplification (threshold passes, after S. Forstmann)
@njit(cache=True)
def _err(q, x, y, z): return q[0]*x*x+2*q[1]*x*y+2*q[2]*x*z+2*q[3]*x+q[4]*y*y+2*q[5]*y*z+2*q[6]*y+q[7]*z*z+2*q[8]*z+q[9]
@njit(cache=True)
def _best(q, a, b, out):
    d = q[0]*(q[4]*q[7]-q[5]*q[5])-q[1]*(q[1]*q[7]-q[5]*q[2])+q[2]*(q[1]*q[5]-q[4]*q[2]); L = ((a-b)**2).sum()
    if abs(d) > 1e-7:
        rx, ry, rz = -q[3], -q[6], -q[8]; x = (rx*(q[4]*q[7]-q[5]*q[5])-q[1]*(ry*q[7]-q[5]*rz)+q[2]*(ry*q[5]-q[4]*rz))/d; y = (q[0]*(ry*q[7]-rz*q[5])-rx*(q[1]*q[7]-q[5]*q[2])+q[2]*(q[1]*rz-ry*q[2]))/d; z = (q[0]*(q[4]*rz-q[5]*ry)-q[1]*(q[1]*rz-ry*q[2])+rx*(q[1]*q[5]-q[4]*q[2]))/d
        if (x-.5*(a[0]+b[0]))**2+(y-.5*(a[1]+b[1]))**2+(z-.5*(a[2]+b[2]))**2 < L*1.2: out[0] = x; out[1] = y; out[2] = z; return _err(q, x, y, z)+1e-5*L*q[10]
    e = 1e30
    for t in (0., .5, 1.):
        x, y, z = a[0]+(b[0]-a[0])*t, a[1]+(b[1]-a[1])*t, a[2]+(b[2]-a[2])*t; v = _err(q, x, y, z)
        if v < e: e = v; out[0] = x; out[1] = y; out[2] = z
    return e+1e-5*L*q[10]
@njit(cache=True, inline='always')
def _tq(ax, ay, az, bx, by, bz, cx, cy, cz):
    ux, uy, uz, vx, vy, vz = bx-ax, by-ay, bz-az, cx-ax, cy-ay, cz-az; nx, ny, nz = uy*vz-uz*vy, uz*vx-ux*vz, ux*vy-uy*vx; wx, wy, wz = vx-ux, vy-uy, vz-uz
    return nx, ny, nz, math.sqrt(nx*nx+ny*ny+nz*nz), max(ux*ux+uy*uy+uz*uz, max(vx*vx+vy*vy+vz*vz, wx*wx+wy*wy+wz*wz))
@njit(cache=True)
def simplify(V, T, target):
    """returns (V, T). open borders are kept in place by heavy edge planes"""
    V = V.astype(np.float64).copy(); T = T.copy(); n = V.shape[0]; Q = np.zeros((n, 11)); alive = np.ones(T.shape[0], np.bool_); nt = T.shape[0]
    size = 0.
    for a in range(3): size = max(size, V[:, a].max()-V[:, a].min())
    V /= size; bord = np.zeros(n, np.bool_)
    for i in range(nt):
        a, b, c = T[i]; u = V[b]-V[a]; w = V[c]-V[a]; nx = u[1]*w[2]-u[2]*w[1]; ny = u[2]*w[0]-u[0]*w[2]; nz = u[0]*w[1]-u[1]*w[0]; L = math.sqrt(nx*nx+ny*ny+nz*nz)
        if L < 1e-20: continue
        nx /= L; ny /= L; nz /= L; d = -(nx*V[a, 0]+ny*V[a, 1]+nz*V[a, 2]); k = L*1e4
        for v in (a, b, c): Q[v] += np.array([nx*nx, nx*ny, nx*nz, nx*d, ny*ny, ny*nz, ny*d, nz*nz, nz*d, d*d, 1.])*k
    cnt = nt; stuck = 0; last = nt
    for it in range(120):
        if cnt <= target or stuck > 5: break
        if it > 50 and cnt > last*.998: stuck += 1
        last = cnt
        st = np.zeros(n+1, np.int64)
        for i in range(nt):
            if alive[i]:
                for k in range(3): st[T[i, k]+1] += 1
        st = np.cumsum(st); fill = st[:-1].copy(); ref = np.empty(st[-1], np.int64)
        for i in range(nt):
            if alive[i]:
                for k in range(3): ref[fill[T[i, k]]] = i; fill[T[i, k]] += 1
        if it == 0:
            for v in range(n):   # border vertices: some neighbour is seen once
                for r in range(st[v], st[v+1]):
                    for k in range(3):
                        o = T[ref[r], k]; c = 0
                        if o == v: continue
                        for r2 in range(st[v], st[v+1]):
                            for k2 in range(3): c += T[ref[r2], k2] == o
                        if c == 1: bord[v] = True
        dirty = np.zeros(n, np.bool_); thr = 1e-10*(it+3)**5.5; p = np.zeros(3); fl = .25 if it < 45 else -.1; sl = .04 if it < 45 else .004
        for i in range(nt):
            if not alive[i]: continue
            for k in range(3):
                a = T[i, k]; b = T[i, (k+1) % 3]
                if dirty[a] or dirty[b] or bord[a] or bord[b]: continue
                q = Q[a]+Q[b]; e = _best(q, V[a], V[b], p)
                if e > thr: continue
                ok = True; rem = 0
                for v, o in ((a, b), (b, a)):
                    for r in range(st[v], st[v+1]):
                        t = ref[r]
                        if not alive[t]: continue
                        x0, x1, x2 = T[t]
                        if x0 == o or x1 == o or x2 == o: rem += v == a; continue
                        s1 = _tq(V[x0, 0], V[x0, 1], V[x0, 2], V[x1, 0], V[x1, 1], V[x1, 2], V[x2, 0], V[x2, 1], V[x2, 2]); A = (p[0], p[1], p[2]) if x0 == v else (V[x0, 0], V[x0, 1], V[x0, 2]); B = (p[0], p[1], p[2]) if x1 == v else (V[x1, 0], V[x1, 1], V[x1, 2]); C = (p[0], p[1], p[2]) if x2 == v else (V[x2, 0], V[x2, 1], V[x2, 2]); s2 = _tq(A[0], A[1], A[2], B[0], B[1], B[2], C[0], C[1], C[2])
                        if s1[0]*s2[0]+s1[1]*s2[1]+s1[2]*s2[2] < fl*s1[3]*s2[3] or s2[3] < 1e-14 or s2[3] < sl*s2[4]: ok = False; break
                    if not ok: break
                if not ok or rem != 2: continue
                V[a] = p; Q[a] = q
                for r in range(st[b], st[b+1]):
                    t = ref[r]
                    if not alive[t]: continue
                    if T[t, 0] == a or T[t, 1] == a or T[t, 2] == a: alive[t] = False; cnt -= 1; continue
                    for j in range(3):
                        if T[t, j] == b: T[t, j] = a
                    for j in range(3): dirty[T[t, j]] = True
                for r in range(st[a], st[a+1]):
                    t = ref[r]
                    if alive[t]:
                        for j in range(3): dirty[T[t, j]] = True
                dirty[a] = dirty[b] = True; break
            if cnt <= target: break
    mp = np.full(n, -1, np.int64); m = 0; O = np.empty((n, 3)); R = np.empty((cnt, 3), np.int32); c = 0
    for i in range(nt):
        if not alive[i]: continue
        for k in range(3):
            v = T[i, k]
            if mp[v] < 0: mp[v] = m; O[m] = V[v]*size; m += 1
            R[c, k] = mp[v]
        c += 1
    return O[:m].astype(np.float32), R[:c]
