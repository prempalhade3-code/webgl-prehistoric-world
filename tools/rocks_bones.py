"""Bones, eggs. x = towards the head, y up, z lateral. metres at the size of a 26 m longneck / 12 m tyrant."""
import math, numpy as np
from numba import njit
from rocks_lib import F, gn, fbm, sst, smax, smin, scal, worley, capsule, ell, ridge
BONES = dict(cervical=20, dorsal=21, caudal=22, rib=23, femur=24, skull_long=25, skull_tyrant=26, jaw_tyrant=27, scapula=28, pelvis=29, egg=31)
@njit(**F)
def lin(x, X, Y):
    if x <= X[0]: return Y[0]
    for i in range(X.size-1):
        if x < X[i+1]: t = (x-X[i])/(X[i+1]-X[i]); t = t*t*(3-2*t)*.6+t*.4; return Y[i]+(Y[i+1]-Y[i])*t
    return Y[-1]
@njit(**F)
def spool(x, y, z, L, r, waist):
    """vertebral centrum along x"""
    t = min(1., abs(x)/(L*.5)); q = math.sqrt(y*y+z*z); return smax(q-r*(waist+(1-waist)*t*t*t), abs(x)-L*.5, .03)
@njit(**F)
def plate(x, y, z, ax, ay, bx, by, wa, wb, th):
    """flat blade in the xy plane from a to b with half widths, thickness th in z"""
    ex = bx-ax; ey = by-ay; L = ex*ex+ey*ey; t = ((x-ax)*ex+(y-ay)*ey)/L; tc = min(1., max(0., t)); dx = x-ax-ex*tc; dy = y-ay-ey*tc; w = wa+(wb-wa)*tc; d = math.sqrt(dx*dx+dy*dy)-w; return smax(d, abs(z)-th*(1-.35*max(0., 1+d/w)*0.)-0., .02)
@njit(**F)
def vert_cerv(x, y, z):
    a = abs(z); c = spool(x, y, z, .78, .135, .58); c = smin(c, ell(x-.40, y, z, .10, .125, .125), .04); c = smax(c, -(ell(x+.42, y, z, .10, .10, .10)), .02)
    pl = ell(x-.03, y+.005, a-.125, .20, .055, .065); c = smax(c, -pl, .02)
    arch = capsule(x, y, a, -.22, .10, .06, .16, .20, .07, .055, .05); sp = plate(x, y, a-.05-.10*max(0., y-.22), -.20, .22, .05, .36, .10, .07, .025); pre = capsule(x, y, a, .10, .17, .09, .50, .22, .13, .05, .028); post = capsule(x, y, a, -.15, .22, .07, -.42, .28, .11, .05, .03)
    dia = capsule(x, y, a, .08, .02, .09, .10, -.10, .20, .05, .035); rib = capsule(x, y, a, .24, -.13, .21, -.62, -.20, .17, .035, .010); lam = plate(x, y, a-.085, -.36, .26, .42, .20, .02, .02, .018)
    return smin(smin(smin(smin(c, arch, .06), smin(sp, lam, .03), .05), smin(pre, post, .03), .04), smin(dia, rib, .04), .04)
@njit(**F)
def vert_dors(x, y, z):
    a = abs(z); c = spool(x, y, z, .30, .19, .72); c = smax(c, -ell(x-.02, y+.02, a-.17, .085, .06, .07), .02)
    ped = capsule(x, y, a, 0., .12, .09, -.01, .34, .10, .07, .06); arch = capsule(x, y, a, .02, .38, 0., -.03, .40, .0, .09, .08); ns = smax(abs(x+.03+.10*(y-.4))-.055-.03*sst(.7, 1.05, y), abs(z)-(.075+.09*sst(.55, 1.05, y)-.02*sst(.4, .55, y)), .03); ns = smax(smax(ns, y-1.05-.015*gn(x*20, y, z*20, 3), .05), .27-y, .02)
    tp = capsule(x, y, a, -.01, .36, .08, -.03, .50, .47, .065, .045); tip = ell(x+.03, y-.51, a-.48, .06, .045, .06); lam = plate(a, y, x+.02, .07, .22, .36, .44, .035, .02, .014); lam2 = plate(a, y, x+.03, .10, .55, .02, .92, .05, .06, .013); zy = capsule(x, y, a, .05, .38, .07, .19, .40, .09, .045, .03); zp = capsule(x, y, a, -.06, .42, .06, -.19, .46, .08, .04, .03); hyp = plate(x, y, z, -.14, .42, -.10, .80, .05, .03, .012)
    d = smin(smin(smin(c, ped, .06), arch, .06), smin(ns, lam2, .04), .05); d = smin(d, smin(smin(tp, tip, .04), lam, .04), .05); d = smin(d, smin(smin(zy, zp, .02), hyp, .02), .035); return smax(d, -(math.sqrt((y-.245)**2+z*z)-.045), .02)
@njit(**F)
def vert_caud(x, y, z):
    a = abs(z); c = spool(x, y, z, .27, .15, .70); ns = plate(x, y, z, .0, .16, -.13, .46, .06, .075, .022); tp = capsule(x, y, a, .01, .05, .12, -.03, .04, .30, .045, .02); z1 = capsule(x, y, a, .04, .19, .05, .18, .24, .06, .035, .022); ch = capsule(x, y, a, -.14, -.12, .07, -.20, -.26, .0, .024, .022); c2 = plate(x, y, z, -.20, -.26, -.30, -.52, .03, .045, .014); return smin(smin(smin(c, ns, .05), tp, .04), smin(smin(ch, c2, .03), z1, .02), .025)
@njit(**F)
def rib(x, y, z):
    P = ((0., 0.), (-.02, .20), (-.16, .47), (-.55, .73), (-1.05, .84), (-1.6, .74), (-2.1, .46)); d = 1e9
    for i in range(6):
        ay, az = P[i]; by, bz = P[i+1]; ey = by-ay; ez = bz-az; L = ey*ey+ez*ez; t = min(1., max(0., ((y-ay)*ey+(z-az)*ez)/L)); q = math.sqrt((y-ay-ey*t)**2+(z-az-ez*t)**2); u = (i+t)/6.; wx = .035+.045*sst(.1, .45, u)-.028*sst(.7, 1., u); wr = .042-.016*u; v = math.sqrt(((x+.10*u*u)/wx)**2+(q/wr)**2); d = min(d, (v-1)*min(wx, wr))
    tub = capsule(x, y, z, 0., -.03, .30, 0., .07, .34, .045, .035); return smin(d, tub, .03)
@njit(**F)
def femur(x, y, z):
    s = capsule(x*.82, y, z, 0., .22, 0., 0., 1.72, .015, .125, .135); s = min(s, 9.); m = abs(y-.95)/.8; s += .022*(1-m*m); head = ell(x, y-1.88, z-.17, .135, .125, .15); neck = capsule(x, y, z, 0., 1.72, .0, 0., 1.86, .12, .13, .12); tr = ell(x, y-1.76, z+.11, .12, .17, .09); c1 = ell(x+.04, y-.13, z-.105, .16, .16, .095); c2 = ell(x+.04, y-.12, z+.105, .17, .16, .10); fourth = ell(x+.12, y-1.05, z-.05, .05, .16, .035); d = smin(smin(smin(s, neck, .10), head, .05), tr, .10); d = smin(d, smin(c1, c2, .02), .12); return smin(d, fourth, .05)
@njit(**F)
def skull(x, y, z, k):
    """k=0 tyrant, 1 longneck"""
    a = abs(z)
    if k == 0:
        X = np.array([-.60, -.45, -.30, -.10, .08, .30, .50, .62, .70]); top = lin(x, X, np.array([.27, .33, .345, .385, .345, .285, .225, .165, .06])); bot = lin(x, X, np.array([-.12, -.06, .02, .015, -.035, -.045, -.02, .0, .03])); w = lin(x, X, np.array([.17, .225, .235, .20, .15, .115, .10, .082, .02])); x0, x1 = -.56, .70
    else:
        X = np.array([-.36, -.28, -.18, -.05, .06, .16, .26, .36, .42]); top = lin(x, X, np.array([.20, .26, .29, .34, .35, .26, .15, .10, .03])); bot = lin(x, X, np.array([-.09, -.05, .02, .01, -.02, -.03, -.03, -.01, .0])); w = lin(x, X, np.array([.10, .135, .145, .14, .125, .115, .115, .10, .03])); x0, x1 = -.34, .42
    u = (y-bot)/max(.03, top-bot); wy = w*(1-.42*sst(.45, 1., u))+.01; d2 = smax(smax(y-top, bot-y, .02), max(x0-x, x-x1), .05); sol = smax(d2, a-wy, .045); th = .030 if k == 0 else .022; inn = smax(max(y-top+th*1.3, -1.), a-wy+th, .02); inn = max(inn, max(x0+.05-x, x-x1+.06)); d = smax(sol, -inn, .012)
    wob = .012*gn(x*7, y*7, 0., 5)
    if k == 0:
        f = math.sqrt(((x-.565)/.060)**2+((y-.125)/.034)**2)-1; h = f*.034; f = math.sqrt(((x-.215-.12*(y-.12))/.150)**2+((y-.125)/(.088+.18*max(0., .10-x)*0.))**2)-1; h = min(h, f*.088); f = math.sqrt(((x-.415)/.036)**2+((y-.095)/.030)**2)-1; h = min(h, f*.03); f = math.sqrt(((x+.075+.10*(y-.2))/(.052+.10*max(0., y-.17)))**2+((y-.185)/.120)**2)-1; h = min(h, f*.055); f = math.sqrt(((x+.30-.25*(y-.15))/.062)**2+((y-.145)/.120)**2)-1; h = min(h, f*.062); st = ell(x+.33, y-.36, a-.085, .10, .09, .062)
    else:
        f = math.sqrt(((x-.085)/.075)**2+((y-.225)/.075)**2)-1; h = f*.075; f = math.sqrt(((x-.13)/.036)**2+((y-.075)/.040)**2)-1; h = min(h, f*.036); f = math.sqrt(((x+.075)/.068)**2+((y-.175)/.078)**2)-1; h = min(h, f*.068); f = math.sqrt(((x+.205)/.034)**2+((y-.105)/.085)**2)-1; h = min(h, f*.034); st = ell(x+.20, y-.27, a-.055, .045, .06, .04)
    d = smax(d, -max(h+wob, .018-a), .022); d = smax(d, -st, .02)
    br = smax(max(abs(x-(x0+.03))-.028, max(y-top, bot+.08-y)), a-wy, .02); br = smax(br, -(math.sqrt((y-.17)**2+z*z)-.035), .01); d = smin(d, br, .02); d = smin(d, capsule(x, y, a, x0+.01, .02, w*.9, x0-.01, -.13 if k == 0 else -.09, w*.85, .035, .03), .03)
    pal = max(abs(y-(bot+.05))-.010, max(a-w*.8, max(x0+.1-x, x-x1+.08))); d = min(d, smax(pal, -(ell(x-.05, y-.03, a-.07, .15, .2, .035)), .01))
    if k == 0: d = smin(d, ell(x-.005, y-.385, a-.10, .055, .035, .035), .03); d = smin(d, ell(x+.13, y-.375, a-.125, .05, .03, .032), .03); d -= .008*max(0., gn(x*22, y*9, z*22, 9))*sst(.20, .30, y)
    # teeth
    sp = .052 if k == 0 else .030; i0 = np.floor(x/sp)
    for m in range(-1, 2):
        i = i0+m; tx = (i+.5)*sp+.006*math.sin(i*5.1)
        if k == 0:
            if tx < .02 or tx > .685: continue
        elif tx < .20 or tx > .405: continue
        b = lin(tx, X, np.array([-.12, -.06, .02, .015, -.035, -.045, -.02, .0, .03]) if k == 0 else np.array([-.09, -.05, .02, .01, -.02, -.03, -.03, -.01, .0])); wt = lin(tx, X, np.array([.17, .225, .235, .20, .15, .115, .10, .082, .02]) if k == 0 else np.array([.10, .135, .145, .14, .125, .115, .115, .10, .03]))-.018; ii = int(i)
        if ii % 7 == 3: continue
        L = (.075+.045*math.sin(i*2.3)*.6+.03*sst(.1, .3, tx)*sst(.62, .45, tx)) if k == 0 else .045; t = min(1., max(0., (b+.012-y)/(L+.012))); bx = tx-.030*t*t if k == 0 else tx; r = ((.021 if k == 0 else .0135)*(1-t**1.6)**.6)+.001; q = math.sqrt(((x-bx)/(1.25 if k == 0 else .9))**2+((a-wt+.01*t)*1.25)**2)-r; q = max(q, max(b-L-y, y-b-.02)); d = min(d, q)
    return d
@njit(**F)
def jaw(x, y, z):
    X = np.array([-.60, -.50, -.30, -.05, .20, .45, .62]); c = abs(z)-lin(x, X, np.array([.205, .215, .20, .155, .11, .075, .03])); top = lin(x, X, np.array([-.02, .02, .075, .02, -.02, -.015, .02])); bot = lin(x, X, np.array([-.09, -.14, -.17, -.16, -.135, -.12, -.06])); d = smax(smax(y-top, bot-y, .03), max(-.60-x, x-.63), .04); d = smax(d, abs(c)-.026-.012*sst(.1, -.1, abs((y-.5*(top+bot))/(top-bot))), .025); f = math.sqrt(((x+.24)/.09)**2+((y+.055)/.032)**2)-1; d = smax(d, -f*.032, .015); d = smin(d, ell(x-.60, y+.02, z, .05, .055, .06), .03); d = smin(d, ell(x+.555, y+.05, abs(z)-.21, .05, .05, .045), .03)
    sp = .056; i0 = np.floor(x/sp)
    for m in range(-1, 2):
        i = i0+m; tx = (i+.5)*sp
        if tx < .0 or tx > .62 or int(i) % 6 == 2: continue
        b = lin(tx, X, np.array([-.02, .02, .075, .02, -.02, -.015, .02])); wt = lin(tx, X, np.array([.205, .215, .20, .155, .11, .075, .03])); L = .070+.02*math.sin(i*3.1); t = min(1., max(0., (y-b+.01)/(L+.01))); r = .019*(1-t**1.6)**.6+.001; q = math.sqrt(((x-tx+.022*t*t)/1.25)**2+((abs(z)-wt)*1.25)**2)-r; d = min(d, max(q, max(y-b-L, b-.02-y)))
    return d
@njit(**F)
def pelvis(x, y, z):
    a = abs(z); il = plate(x, y-.12*0., a-.42-.10*(y-.5)+.12*x*x, -.55, .62, .60, .66, .20, .30, .035); il = smin(il, capsule(x, y, a, -.02, .42, .40, .02, .20, .42, .13, .15), .08); ac = ell(x-.02, y-.12, a-.46, .15, .15, .12); pu = capsule(x, y, a, .16, .10, .38, .62, -.85, .07, .10, .055); pu = smin(pu, ell(x-.66, y+.90, a-.06, .15, .06, .06), .06); isc = capsule(x, y, a, -.16, .08, .36, -.75, -.75, .06, .085, .045); sac = 1e9
    for i in range(5): sac = smin(sac, spool(x-(i-2)*.25, y-.42, z, .25, .15, .75), .03); sac = smin(sac, capsule(x, y, a, (i-2)*.25, .46, .1, (i-2)*.25, .50, .40, .05, .05), .05); sac = smin(sac, plate(x, y, z, (i-2)*.25, .55, (i-2)*.25-.05, .98, .05, .075, .03), .05)
    d = smin(smin(il, sac, .05), smin(pu, isc, .05), .07); return smax(d, -ac, .03)
@njit(**F)
def f_bone(kind, x, y, z, s):
    if kind == 31:
        e = (x*x+z*z)/((.098-.016*y/.13)**2)+(y/.135)**2; q = math.sqrt(e); d = (q-1)*.098; r = gn(x*60, y*60, z*60, s)*.5+gn(x*110, y*60, z*110, s+1)*.5; return (d-.0016*r)*.8, .5+.5*gn(x*22, y*22, z*22, s+3)
    wx = x+.012*gn(x*4, y*4, z*4, s+1); wy = y+.012*gn(x*4+5, y*4, z*4, s+2); wz = z+.010*gn(x*4, y*4, z*4+5, s+3); L = 1.
    if kind == 20: d = vert_cerv(wx, wy, wz)
    elif kind == 21: d = vert_dors(wx, wy, wz)
    elif kind == 22: d = vert_caud(wx, wy, wz)
    elif kind == 23: d = rib(wx, wy, wz)
    elif kind == 24: d = femur(wx, wy, wz)
    elif kind == 25: d = skull(wx, wy, wz, 1)
    elif kind == 26: d = skull(wx, wy, wz, 0)
    elif kind == 27: d = jaw(wx, wy, wz)
    elif kind == 28: d = smin(smin(plate(x, y+.10*(x*x), z+.10*x*x, -.85, 0., .45, .0, .20-.0, .11, .030), plate(x, y, z+.02, .45, .02, .85, .10, .14, .30, .045), .10), ell(x-.92, y+.12, z, .13, .11, .07), .06)
    else: d = pelvis(wx, wy, wz)
    if d > .25: return d*.75, .5
    # weathered fossil bone: grain cracks along the long axis, spalled flakes, pores
    gx, gy = (y, x) if kind in (23, 24) else (x, y); cr = abs(gn(gx*3.0, gy*17, z*17, s+20)); g = math.exp(-(cr/.055)**2)*sst(-.05, .3, gn(x*2.3, y*2.3, z*2.3, s+21)); fl = sst(.10, .22, gn(x*4.5, y*4.5, z*4.5, s+22)+.25*gn(x*17, y*17, z*17, s+23)); f1, bd, h = worley(x*30, y*30, z*30, s+24); hole = sst(.16, .30, gn(x*3.1+7, y*3.1, z*3.1, s+25))
    wk = .38 if kind in (25, 26, 27) else 1.
    d += wk*(.009*g+.007*fl+.012*max(0., .52-f1)*(.25+fl*1.2)+.03*hole*hole*(.5+.5*gn(x*12, y*12, z*12, s+26))); d -= .0035*fbm(x*24, y*24, z*24, 3, s+27); return d*.7, min(1., max(0., .62-.35*g-.22*fl+.25*gn(x*1.9, y*1.9, z*1.9, s+28)))
