"""Final stage (venv python). bake skin|cloth: 2048 albedo/normal/orm from the SDFs. cards: hair+fur atlas. glb: weights, cards, survivor.glb"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, math, json, struct
from PIL import Image, ImageDraw, ImageFilter
from scipy import ndimage
from numba import njit
from human_skel import P, HAND, ROOT, IDX, NAMES, PARENT, POS
from human_sdf import *
import human_parts as HP
D = HP.OUT; AS = f'{ROOT}/assets/human'; N = 2048; A = lambda *v: np.array(v, float)
SETS = dict(skin=['head','arms','eyes'], cloth=['tunic','mantle','legs','boots','belt','necklace','bracer','hair'])
ss = lambda a, b, x: (lambda t: t*t*(3-2*t))(np.clip((x-a)/(b-a), 0, 1)); mix = lambda a, b, t: a+(b-a)*(t[:,None] if np.ndim(a) == 2 or np.ndim(b) == 2 or np.shape(a) == (3,) else t)
nrm = lambda v: v/(np.linalg.norm(v, axis=-1, keepdims=True)+1e-12)
def vnormals(V, T): n = np.cross(V[T[:,1]]-V[T[:,0]], V[T[:,2]]-V[T[:,0]]); o = np.zeros_like(V); [np.add.at(o, T[:,k], n) for k in range(3)]; return nrm(o)
@njit(fastmath=True)
def raster(uv, n):
    ti = np.full((n, n), -1, np.int32); B = np.zeros((n, n, 2), np.float32); E = np.full((n, n), -9., np.float32)
    for t in range(len(uv)):
        ax, ay = uv[t,0]*n-.5; bx, by = uv[t,1]*n-.5; cx, cy = uv[t,2]*n-.5; d = (bx-ax)*(cy-ay)-(cx-ax)*(by-ay)
        if abs(d) < 1e-9: continue
        for y in range(max(0,int(min(ay,by,cy))-1), min(n-1,int(max(ay,by,cy))+2)+1):
            for x in range(max(0,int(min(ax,bx,cx))-1), min(n-1,int(max(ax,bx,cx))+2)+1):
                v = ((x-ax)*(cy-ay)-(cx-ax)*(y-ay))/d; w = ((bx-ax)*(y-ay)-(x-ax)*(by-ay))/d; m = min(v, w, 1-v-w)
                if m > -.0001 or (m*math.sqrt(abs(d)) > -1.2 and m > E[y,x] and m > -.5):
                    if m > E[y,x]: E[y,x] = m; ti[y,x] = t; B[y,x,0] = v; B[y,x,1] = w
    return ti, B
def small(t): # tape without cords and lashings
    return np.array([r for r in t if not ((r[0] == CONE and max(r[16], r[17]) < .0062) or (r[0] == TOR and r[17] < .0052))])
def polyd(Q, L):
    b = np.full(len(Q), 9.); L = [A(*l) for l in L]; s = np.zeros(len(Q)); acc = 0
    for a, c in zip(L[:-1], L[1:]): d = c-a; l = np.linalg.norm(d); h = np.clip((Q-a)@d/l**2, 0, 1); e = np.linalg.norm(Q-a-h[:,None]*d, axis=1); m = e < b; b[m] = e[m]; s[m] = acc+h[m]*l; acc += l
    return b, s
def stitch(dist, along, pitch=.0085): # returns (thread mask, puckered seam groove)
    p = (along/pitch)%1; return ss(.0025,.0016,dist)*ss(.12,.24,p)*ss(.9,.78,p), ss(.008,.0,dist)
# ---- surface recipes: Q rest position, n normal, returns albedo(lin), rough, height(m)
def skin_head(Q, n, T):
    x, y, z = Q.T; ax = abs(x); M = Q*A(1,1,1); f = noise(Q,38,4,seed=1); g = noise(Q,140,4,seed=2); c = cells(Q,820,3); a = np.tile(A(.292,.170,.113),(len(Q),1)); front = ss(0,.05,z)
    red = np.exp(-(((ax-.043)/.020)**2+((y-1.590)/.018)**2))*front+1.1*np.exp(-((x/.012)**2+((y-1.593)/.012)**2))*ss(.08,.1,z)+ss(.070,.076,ax)*ss(1.57,1.58,y)*ss(.012,.0,z)*.6
    a = mix(a, A(.320,.135,.090), np.clip(red*(.25+.5*f),0,.42)); a = mix(a, A(.235,.118,.070), ss(.45,.7,f)*.6); a *= (.82+.36*g)[:,None]
    sun = ss(.2,.9,n[:,1])*ss(1.58,1.66,y); a *= (1-.16*sun)[:,None]; fr = ss(.24,.12,c[:,0])*0; spots = cells(Q,150,9); a = mix(a, A(.15,.07,.038), ss(.30,.16,spots[:,0])*(spots[:,2] > .92)*.45*front)
    lip = np.maximum(ss(.0066,.0034,polyd(Q,[(-.0235,1.5670,.081),(-.0130,1.5698,.091),(-.0048,1.5718,.096),(0,1.5710,.0965),(.0048,1.5718,.096),(.0130,1.5698,.091),(.0235,1.5670,.081)])[0]), ss(.0074,.0042,polyd(Q,[(-.0225,1.5660,.081),(-.0120,1.5620,.091),(0,1.5606,.0945),(.0120,1.5620,.091),(.0225,1.5660,.081)])[0])); a = mix(a, A(.225,.098,.072), lip*.62)
    ed = np.linalg.norm(Q*A(1,1,1)-np.stack([np.sign(x)*HP.EYE[0]+0*x,0*x+HP.EYE[1],0*x+HP.EYE[2]],1),axis=1); lid = ss(.0146,.0128,ed); a = mix(a, A(.150,.060,.045), lid*.65); a = mix(a, A(.205,.100,.068), ss(.023,.015,ed)*.40)
    # stubble, brows, scalp shadow
    beard = HP.beardmask(Q)*(1-lip); bs = noise(Q*A(1,.20,.7),2600,2,seed=5); a = mix(a, A(.040,.027,.020), beard*(.52+.40*ss(.30,.70,bs)))
    brow = ss(.0046,.0016,polyd(np.stack([ax,y,0*x],1),[(.0125,1.6440,0),(.026,1.6502,0),(.042,1.6485,0),(.052,1.641,0)])[0])*front; hs = noise(Q*A(1.0,.32,1),1100,2,seed=6); a = mix(a, A(.022,.015,.012), brow*(.30+.22*ss(.2,.7,hs)))
    hm = HP.hairmask(Q); hl = noise(Q*A(1.6,.5,.5),900,2,seed=7); scalp = ss(-.003,.010,hm+.010*(hl-.5))*ss(.0765,.0745,ax); a = mix(a, A(.030,.021,.016), scalp*.93)
    pt = 0.
    dirt = ss(.5,.75,noise(Q,22,5,seed=11))*.45+ss(1.53,1.47,y)*.35*f; a = mix(a, A(.095,.058,.036), np.clip(dirt,0,.6)); r = .50+.12*f+.10*(g-.5)-.10*np.exp(-((x/.02)**2+((y-1.62)/.05)**2))-.10*lip-.22*ss(.0150,.0134,ed)+.1*beard
    c2 = cells(Q,1350,5); h = -(.00010+.00009*front)*ss(.46,.08,c[:,0])*(1-lip)-.00005*ss(.45,.1,c2[:,0])*(1-lip)+.00010*(noise(Q,420,3,seed=3)-.5)+.00016*(noise(Q*A(.5,1.6,.5),300,2,seed=4)-.5)*ss(1.66,1.68,y); crow = ss(.046,.052,ax)*ss(.068,.060,ax)*ss(.02,.0,abs(y-1.629))*front; h = h-.00030*crow*ss(.62,.9,noise(Q*A(.2,1,.2),420,2,seed=14,ridged=True))-.00025*lip*ss(.6,.95,noise(Q*A(1,.12,.4),620,2,seed=15,ridged=True))+.00012*brow*hs+.00012*beard*bs; return a, r, h
def skin_arms(Q, n, T):
    s = np.sign(Q[:,0]); f = noise(Q,34,4,seed=1); g = noise(Q,150,4,seed=2); a = np.tile(A(.285,.150,.090),(len(Q),1)); a = mix(a, A(.22,.11,.064), ss(.4,.7,f)*.6); a *= (.80+.40*g)[:,None]; kn = np.zeros(len(Q)); nail = kn.copy(); fold = kn.copy(); vein = kn.copy()
    for S in 'LR':
        m = (s > 0) == (S == 'L'); hn = A(*HAND[S]['n']); wr = P['hand_'+S]
        for fn in ('index','middle','ring','pinky','thumb'):
            for k in (1,2,3):
                d = np.linalg.norm(Q-(P[f'{fn}{k}_{S}']-hn*.007),axis=1); kn += m*np.exp(-(d/.010)**2)*(.9 if k < 3 else .7)
            q3, q4 = P[f'{fn}3_{S}'], P[f'{fn}4_{S}']; dd = (q4-q3)/np.linalg.norm(q4-q3); nn = hn if fn != 'thumb' else hn*.6-A(*HAND[S]['t'])*.8; nn = nn-dd*nn.dot(dd); nn /= np.linalg.norm(nn); c = q4-dd*(.0085 if fn != 'thumb' else .0095)-nn*.0075; w = np.cross(dd,nn); R = Q-c; e = ((R@dd)/.0072)**2+((R@w)/.0068)**2; nail = np.maximum(nail, m*ss(1.15,.85,e)*(n@-nn > .45))
        t = A(*HAND[S]['t']); u = A(*HAND[S]['u']); R = Q-wr; palm = m*(n@hn > .3)*ss(-.02,.02,R@u); fold = np.maximum(fold, palm); vein = np.maximum(vein, m*(n@hn < -.1)*ss(-.24,-.18,R@u)*ss(.10,.06,R@u))
    a = mix(a, A(.31,.125,.082), np.clip(kn,0,1)*.5); a = mix(a, A(.34,.185,.125), fold*.55); dirt = np.clip(ss(.42,.7,noise(Q,30,5,seed=11))*.55+np.clip(kn,0,1)*.35*g,0,.7); a = mix(a, A(.085,.052,.032), dirt); a = mix(a, A(.30,.19,.135), nail*.8); v = noise(Q,60,2,seed=21,ridged=True); c = cells(Q,560,3)
    h = .00016*(noise(Q,380,3,seed=3)-.5)-.00010*ss(.4,.1,c[:,0])+.0005*vein*ss(.86,.97,v)-.0005*np.clip(kn,0,1)*ss(.65,.95,noise(Q,520,2,seed=5,ridged=True))-.0004*fold*ss(.86,.97,noise(Q,70,2,seed=9,ridged=True)); band = np.zeros(len(Q)); return a, .60+.12*f-.25*nail, h
def skin_eyes(Q, n, T):
    c = np.stack([np.sign(Q[:,0])*HP.EYE[0],0*Q[:,0]+HP.EYE[1],0*Q[:,0]+HP.EYE[2]],1); R = Q-c; rr = np.hypot(R[:,0],R[:,1]); an = np.arctan2(R[:,1],R[:,0]); fr = R[:,2] > 0; a = np.tile(A(.40,.335,.285),(len(Q),1)); a = mix(a, A(.42,.13,.09), ss(.78,.95,noise(Q,420,3,seed=2,ridged=True))*ss(.005,.011,rr)*.6); st = noise(np.stack([np.cos(an)*3,np.sin(an)*3,rr*200],1),4,3,seed=1); ir = A(.060,.029,.013)*(.55+1.0*st)[:,None]*(1+1.2*ss(.0045,.0025,rr))[:,None]; a = mix(a, ir, ss(.0058,.0053,rr)*fr); a = mix(a, A(.012,.007,.005), ss(.0045,.0055,rr)*ss(.0063,.0057,rr)*fr*.8); a = mix(a, A(.003,.003,.003), ss(.0025,.0021,rr)*fr); return a*((1-.62*ss(.0005,.0046,R[:,1]))*(1-.30*ss(.008,.0135,rr)))[:,None], np.full(len(Q),.06), np.zeros(len(Q))
def leather(Q, base, dark, light, seed, wear):
    f = noise(Q,9,5,seed=seed); g = noise(Q,55,4,seed=seed+1); k = noise(Q,420,3,seed=seed+2); a = mix(np.tile(A(*base),(len(Q),1)), A(*dark), ss(.42,.72,f)*.8); a = mix(a, A(*light), np.clip(ss(.55,.8,g)*.35+wear*.8,0,.85)); a *= (.66+.68*k)[:,None]; oil = ss(.52,.70,noise(Q,6,4,seed=seed+9)); a *= (1-.28*oil)[:,None]; cr = ss(.90,.985,noise(Q*A(1,.55,1),46,3,seed=seed+7,ridged=True))*ss(.35,.6,f); a *= (1-.45*cr)[:,None]; sc = ss(.93,.985,noise(Q*A(1,.35,1),75,2,seed=seed+4,ridged=True)); a = mix(a, A(*light), sc*.4); c = cells(Q,330,seed); h = .00022*np.minimum(c[:,1],.35)/.35+.0009*(g-.5)+.0005*(noise(Q,190,3,seed=seed+5)-.5)-.0003*sc-.0009*cr; return a, .80+.14*(k-.5)-.16*wear-.16*oil+.06*cr, h, f, g
def c_tunic(Q, n, T):
    x, y, z = Q.T; cv = curv(T,Q,n); a, r, h, f, g = leather(Q,(.112,.069,.041),(.052,.032,.020),(.215,.146,.092),30,ss(.05,.28,cv)); st = np.zeros(len(Q)); gr = st.copy()
    side = (y < 1.24)*(abs(x) > .1); d = np.where(side, abs(z+.012+.006*np.sin(y*30)), 9.); s1, g1 = stitch(d,y,.013); d2 = np.where((z > 0)*(y > 1.30)*(y < 1.45), abs(abs(x)-(.012+(y-1.30)*.40)), 9.); s2, g2 = stitch(d2,y,.011)
    sl = []
    for S in 'LR': sh, el = P['upperarm_'+S], P['forearm_'+S]; ar = (el-sh)/np.linalg.norm(el-sh); t = (Q-sh)@ar; m = (np.sign(x) == (1 if S == 'L' else -1))*(y > 1.1); q = np.where(m*(abs(x) > .12), abs(t-.022), 9.); s, gg = stitch(q, np.arctan2((Q-sh)[:,2], (Q-sh)@np.cross(ar,A(0,0,1)))*.075); st = np.maximum(st,s); gr = np.maximum(gr,gg)
    for (cx,cy,w,hh,zs) in ((-.075,.845,.040,.036,1),(.07,1.13,.030,.034,-1),(.11,.80,.032,.030,-1)): # sewn patches
        dx = abs(x-cx+.12*(y-cy))-w; dy = abs(y-cy)-hh; e = np.maximum(dx,dy)+.0022*(noise(Q,120,2,seed=40)-.5); m = (z*zs > 0)&(abs(y-cy) < .1); s, gg = stitch(np.where(m,abs(e+.0055),9.), np.where(dx > dy,y,x)); st = np.maximum(st,s); h = h+m*.0016*ss(.0008,-.0008,e); a = np.where((m&(e < 0))[:,None], a*A(.62,.58,.55), a)
    st = np.maximum(st,np.maximum(s1,s2)); gr = np.maximum(gr,np.maximum(g1,g2)); h = h-.0022*gr+.0024*st; a *= (1-.55*gr)[:,None]; a = mix(a, A(.21,.15,.09), st*.85); hem = ss(.80,.69,y); a = mix(a, A(.062,.046,.031), np.clip(hem*(.4+.8*f),0,.8)); a = mix(a, A(.055,.035,.022), ss(.55,.75,noise(Q,14,4,seed=44))*.5); return a, r, h
def c_legs(Q, n, T):
    cv = curv(T,Q,n); a, r, h, f, g = leather(Q,(.090,.057,.035),(.050,.032,.021),(.15,.098,.06),50,ss(.05,.25,cv)); x, y, z = Q.T; kn = np.abs(x)-.099; s, gg = stitch(np.where(abs(x) > .11,abs(z-.002-.02*(.5-y)*0),9.),y); h = h-.0014*gg+.0014*s; a = mix(a*(1-.4*gg)[:,None], A(.19,.13,.08), s*.8); a = mix(a, A(.075,.057,.040), ss(.42,.12,y)*(.35+.7*f)); return a, r, h
def c_boots(Q, n, T):
    b = small(T); d = evs(b,Q); cord = ss(.0010,.0022,d); a, r, h, f, g = leather(Q,(.072,.046,.029),(.036,.024,.016),(.13,.085,.052),60,ss(.05,.3,curv(T,Q,n))); a = mix(a, A(.165,.112,.066)*(.6+.8*noise(Q,700,2,seed=61))[:,None], cord); a = mix(a, A(.082,.062,.043), np.clip(ss(.075,.01,Q[:,1])*(.55+.7*g),0,.92)); fur = ss(.268,.276,Q[:,1])*ss(.32,.305,Q[:,1]); a = mix(a, A(.085,.06,.04), fur); return a, r+.05, h*(1-cord)+cord*.0005*noise(Q,900,2,seed=62)
def c_belt(Q, n, T):
    x, y, z = Q.T; b = small(T); d = evs(b,Q); cord = ss(.0008,.0020,d); cv = curv(T,Q,n); a, r, h, f, g = leather(Q,(.060,.036,.022),(.030,.019,.013),(.12,.074,.044),70,ss(.05,.3,cv)); pouch = ss(1.0,.99,y)*(abs(x) > .09); p2 = leather(Q,(.135,.080,.044),(.075,.045,.026),(.20,.13,.078),75,ss(.05,.25,cv)); a = np.where((pouch > .5)[:,None],p2[0],a); a = mix(a, A(.17,.115,.066)*(.6+.8*noise(Q,700,2,seed=71))[:,None], cord); hd = (x < -.172)&(y > 1.034)&(z < -.02); a[hd] = A(.36,.27,.17)*(.55+.7*noise(Q[hd]*A(1,.2,1),300,3,seed=72))[:,None]; return a, r-.08*(1-cord), h
def c_neck(Q, n, T):
    d = polyd(Q,[(.0,1.452,-.088),(.052,1.470,-.062),(.073,1.462,-.012),(.066,1.428,.048),(.040,1.383,.094),(0,1.352,.110),(-.040,1.383,.094),(-.066,1.428,.048),(-.073,1.462,-.012),(-.052,1.470,-.062),(0,1.452,-.088)])[0]; g = noise(Q*A(1,.25,1),260,3,seed=80); f = noise(Q,90,3,seed=81); a = A(.47,.375,.245)*(.55+.75*g)[:,None]; a = mix(a, A(.16,.095,.05), ss(.5,.75,f)*.6); cord = ss(.0075,.0055,d); a = mix(a, A(.06,.038,.024), cord); return a, .42+.4*cord, .0003*(g-.5)
def c_bracer(Q, n, T): b = small(T); cord = ss(.0008,.0020,evs(b,Q)); a, r, h, f, g = leather(Q,(.105,.062,.036),(.055,.034,.021),(.18,.115,.068),90,ss(.05,.3,curv(T,Q,n))); return mix(a, A(.19,.13,.078)*(.6+.8*noise(Q,700,2,seed=91))[:,None], cord), r, h
def c_fur(Q, n, T): s = noise(Q*A(1,.16,1),330,3,seed=95); f = noise(Q,16,4,seed=96); a = mix(A(.058,.040,.027)*np.ones((len(Q),1)), A(.095,.066,.043), ss(.35,.75,f*.6+s*.4)); ins = n[:,1] < -.55; a[ins] = A(.12,.08,.05); return a*(.4+1.1*s)[:,None], .88+0*s, .0022*(s-.5)
def c_hair(Q, n, T): s = noise(Q*A(1,.07,1),520,3,seed=99); return A(.026,.0180,.0130)*(.35+1.3*s)[:,None], .88+.08*s, .0016*(s-.5)
RE = dict(head=skin_head,arms=skin_arms,eyes=skin_eyes,tunic=c_tunic,mantle=c_fur,legs=c_legs,boots=c_boots,belt=c_belt,necklace=c_neck,bracer=c_bracer,hair=c_hair)
def tb(n): t = nrm(np.cross(n, np.where(abs(n[:,1:2]) < .9, [[0,1.,0]], [[1.,0,0]]))); return t, np.cross(n,t)
def curv(T, Q, n, e=.006): t, b = tb(n); return sum(evs(T,Q+v*e) for v in (t,-t,b,-b))/(4*e)
NEAR = dict(head=['hair','mantle'],arms=['bracer','tunic'],tunic=['belt','mantle'],mantle=['hair'],legs=['tunic','boots'],boots=[],belt=['tunic'],necklace=['tunic'],bracer=[],hair=['mantle'],eyes=['head'])
def bake(st):
    z = np.load(f'{D}/low_{st}_0.npz'); V, T, uv, part = z['V'], z['T'], z['uv'].copy(), z['part']; uv[...,1] = 1-uv[...,1]; VN = vnormals(V,T); ti, B = raster(uv, N); yy, xx = np.nonzero(ti >= 0); alb = np.zeros((N,N,3),np.uint8); nm = np.zeros((N,N,3),np.uint8); orm = np.zeros((N,N,3),np.uint8); tapes = {p: HP.PARTS[p][0]().arr() for p in set(SETS[st]+sum((NEAR[p] for p in SETS[st]),[]))}; order = part[ti[yy,xx]]
    for i, p in enumerate(SETS[st]):
        sel = np.nonzero(order == i)[0]
        for ch in np.array_split(sel, max(1,len(sel)//500000)):
            y, x = yy[ch], xx[ch]; t = ti[y,x]; b = B[y,x].astype(float); w = np.stack([1-b.sum(1),b[:,0],b[:,1]],1); tr = T[t]; Q0 = (V[tr]*w[...,None]).sum(1); n0 = nrm((VN[tr]*w[...,None]).sum(1)); Tp = tapes[p]; Q = project(Tp,Q0); nh = grads(Tp,Q); bad = (nh*n0).sum(1) < .15; nh[bad] = n0[bad]
            a, r, h = RE[p](Q,nh,Tp); tt, bt = tb(nh); e = .00045; hx = RE[p](Q+tt*e,nh,Tp)[2]; hy = RE[p](Q+bt*e,nh,Tp)[2]; nd = nrm(nh-tt*np.clip((hx-h)/e,-1.2,1.2)[:,None]-bt*np.clip((hy-h)/e,-1.2,1.2)[:,None])
            e1, e2 = V[tr[:,1]]-V[tr[:,0]], V[tr[:,2]]-V[tr[:,0]]; U = uv[t]; d1, d2 = U[:,1]-U[:,0], U[:,2]-U[:,0]; det = d1[:,0]*d2[:,1]-d2[:,0]*d1[:,1]; fn = np.cross(e1,e2); fa = (fn**2).sum(1)[:,None]+1e-20; g1 = np.cross(e2,fn)/fa; g2 = np.cross(fn,e1)/fa; gu = g1*d1[:,0:1]+g2*d2[:,0:1]; gv = g1*d1[:,1:2]+g2*d2[:,1:2]
            gu -= n0*(gu*n0).sum(1)[:,None]; gv -= n0*(gv*n0).sum(1)[:,None]; k = 1/np.sqrt(np.maximum((gu**2).sum(1),(gv**2).sum(1))+1e-20)[:,None]; gu *= k; gv *= k
            uu, vv, uvd = (gu*gu).sum(1), (gv*gv).sum(1), (gu*gv).sum(1); du, dv = (nd*gu).sum(1), (nd*gv).sum(1); dd = uu*vv-uvd**2+1e-6; m = np.stack([(du*vv-dv*uvd)/dd,(dv*uu-du*uvd)/dd,np.maximum((nd*n0).sum(1),.12)],1); m = nrm(m)
            o = ao(Tp,Q,nh); occ = np.ones(len(Q))
            for q in NEAR[p]: occ = np.minimum(occ, np.clip(.30+.7*np.minimum(evs(tapes[q],Q+nh*.010)/.012, evs(tapes[q],Q+nh*.03)/.03),.30,1))
            o = np.clip(o*occ,.12,1); cav = np.clip(.5+h*600,0,1); alb[y,x] = np.clip(np.where(a <= .0031308, a*12.92, 1.055*np.maximum(a,1e-6)**(1/2.4)-.055),0,1)*255+.5; nm[y,x] = np.clip(m*.5+.5,0,1)*255+.5; orm[y,x] = np.stack([o,np.clip(r,.05,1),cav],1)*255+.5
        print(p, len(sel), flush=True)
    idx = ndimage.distance_transform_edt(ti < 0, return_distances=False, return_indices=True); iy, ix = idx
    for k, im, q in (('albedo',alb,90),('normal',nm,94),('orm',orm,88)):
        Image.fromarray(im[iy,ix]).save(f'{D}/tmp.webp', quality=q, method=4); os.replace(f'{D}/tmp.webp', f'{AS}/{st}_{k}.webp')
# ------------------------------------------------------------------ hair + fur atlas: top half 6 long locks, below 8 fur tufts, bottom row 8 short coarse tufts
def cards_tex():
    S = 4096; rng = np.random.default_rng(3); im = Image.new('L',(S,S),0); al = Image.new('L',(S,S),0); hd = Image.new('L',(S,S),128); d1, d2, d3 = ImageDraw.Draw(im), ImageDraw.Draw(al), ImageDraw.Draw(hd)
    def strands(x0,y0,w,h,n,wid,conv,curl,lenv):
        ks = rng.normal(size=3)
        for i in range(n):
            u = rng.random(); c = .5+(rng.random()-.5)*.5; l = lenv+(1-lenv)*rng.random(); ph = rng.random()*6; q = []; wv = rng.normal()*curl; st0 = .09*rng.random()**2
            for t in np.linspace(0,1,14): e = conv*t**1.4; xx = (u*(1-e)+c*e)+(wv*math.sin(t*4+ph)+.05*ks[0]*math.sin(t*5+ks[1]))*t; q.append((x0+w*(.07+.86*np.clip(xx,0,1)),y0+h*(.004+st0+(.975-st0)*t*l)))
            v = int(np.clip(rng.normal(150,45),40,255)*(.6+.4*i/n)); ww = wid*(.6+.8*rng.random()); hv = int(np.clip(60+190*i/n,0,255))
            for k in range(13): W = max(1,int(round(ww*(1-(k/13)**2.2*.75)))); s = [q[k],q[k+1]]; d1.line(s,fill=v,width=W); d2.line(s,fill=255,width=W); d3.line(s,fill=hv,width=W)
    for i in range(6): strands(i*S/6,0,S/6,S*.5,(120,105,95,80,46,26)[i],3.4,(.30,.38,.45,.5,.5,.3)[i],.05,.5)
    for i in range(8): strands(i*S/8,S*.5,S/8,S*.3,120,4.6,.35,.12,.45)
    for i in range(2): strands(i*S/8,S*.8,S/8,S*.2,48,8,.1,.10,.5)
    for i in range(2,6): strands(i*S/8,S*.8,S/8,S*.2,15+3*(i-2),9.5,.12,.13,.45)
    strands(6*S/8,S*.8,S/8,S*.2,26,7,.30,.10,.5); strands(7*S/8,S*.8,S/8,S*.2,14,9,.12,.05,.7)
    im, al, hd = (q.resize((2048,2048),Image.LANCZOS) for q in (im,al,hd)); v = np.asarray(im)/255.; a = np.asarray(al)/255.; H = ndimage.gaussian_filter(np.asarray(hd)/255.,.6); w = ndimage.gaussian_filter(a,6)+1e-3; v = np.where(a > .4, v, ndimage.gaussian_filter(v*a,6)/w); gx = np.gradient(H,axis=1)*5; n = nrm(np.stack([-gx,0*gx,1+0*gx],-1)); Image.fromarray((np.dstack([v,n[...,0]*.5+.5,n[...,2]*.5+.5,a])*255).clip(0,255).astype(np.uint8),'RGBA').save(f'{D}/tmph.webp',quality=88,method=4); os.replace(f'{D}/tmph.webp',f'{AS}/hair.webp')
# ------------------------------------------------------------------ skin weights
def W0(n): return np.zeros((n,len(NAMES)))
def w_torso(V, W, m):
    y = V[:,1]; J = [('hips',None),('spine1',1.045),('spine2',1.165),('spine3',1.295),('neck',1.468)]; c = [np.ones(len(V))]+[ss(j-.05,j+.05,y) for _, j in J[1:]]+[np.zeros(len(V))]
    for k, (n, _) in enumerate(J): W[:,IDX[n]] += m*(c[k]-c[k+1] if k < 4 else c[k])
def w_arm(V, W, S, m, cl=True):
    sh, el, wr = P['upperarm_'+S], P['forearm_'+S], P['hand_'+S]; a = (el-sh)/np.linalg.norm(el-sh); f = (wr-el)/np.linalg.norm(wr-el); t1 = (V-el)@nrm(a+f); t2 = (V-wr)@f; L = np.linalg.norm(wr-el); lo = ss(-.032,.032,t1); hd = ss(-.022,.014,t2); tw = ss(.25,.85,((V-el)@f)/L); W[:,IDX['upperarm_'+S]] += m*(1-lo); W[:,IDX['forearm_'+S]] += m*lo*(1-hd)*(1-tw); W[:,IDX['forearmtwist_'+S]] += m*lo*(1-hd)*tw; h = m*hd
    if h.max() > 0:
        best = np.full(len(V),9.); who = np.zeros(len(V),int); fs = ('index','middle','ring','pinky','thumb')
        for i, fn in enumerate(fs):
            for k in (1,2,3): p, q = P[f'{fn}{k}_{S}'], P[f'{fn}{k+1}_{S}']; d = q-p; u = np.clip((V-p)@d/d.dot(d),0,1); e = np.linalg.norm(V-p-u[:,None]*d,axis=1); g = e < best; best[g] = e[g]; who[g] = i
        ac = np.zeros(len(V))
        for i, fn in enumerate(fs):
            g = who == i; c = []; 
            for k in (1,2,3): p, q = P[f'{fn}{k}_{S}'], P[f'{fn}{k+1}_{S}']; pr = p-(wr if k == 1 else P[f'{fn}{k-1}_{S}']); d = nrm(nrm(q-p)+nrm(pr)); b = .009 if k == 1 else .006; c.append(ss(-b,b,(V-p)@d+(0 if k > 1 else .001)))
            c[1] = np.minimum(c[1],c[0]); c[2] = np.minimum(c[2],c[1]); W[:,IDX[f'{fn}1_{S}']] += h*g*(c[0]-c[1]); W[:,IDX[f'{fn}2_{S}']] += h*g*(c[1]-c[2]); W[:,IDX[f'{fn}3_{S}']] += h*g*c[2]; ac += g*c[0]
        W[:,IDX['hand_'+S]] += h*(1-ac)
def armmask(V, S): sh, el = P['upperarm_'+S], P['forearm_'+S]; a = (el-sh)/np.linalg.norm(el-sh); s = 1 if S == 'L' else -1; R = V-sh; pd = np.linalg.norm(R-np.clip(R@a,0,9)[:,None]*a,axis=1); return ss(-.055,.060,R@nrm(a*A(1,.65,1)))*ss(.10,.15,V[:,0]*s)*ss(.145,.100,pd)
def w_upper(V, W, m):
    am = {S: armmask(V,S) for S in 'LR'}; rest = m*(1-am['L']-am['R'])
    for S, s in (('L',1),('R',-1)): w_arm(V,W,S,m*am[S]); c = rest*ss(.05,.13,V[:,0]*s)*ss(1.33,1.42,V[:,1])*.75; W[:,IDX['clavicle_'+S]] += c; rest = rest-c
    w_torso(V,W,rest)
def w_leg(V, W, m):
    x, y, z = V.T; th = ss(.985,.83,y); w_torso(V,W,m*(1-th))
    for S, s in (('L',1),('R',-1)):
        g = m*th*(ss(-.018,.018,x*s)); kn, an, to = P['shin_'+S], P['foot_'+S], P['toe_'+S]; a = ss(.045,-.045,y-kn[1]); b = ss(.035,-.022,y-an[1]-.02); t = ss(-.022,.018,z-to[2])*b; W[:,IDX['thigh_'+S]] += g*(1-a); W[:,IDX['shin_'+S]] += g*a*(1-b); W[:,IDX['foot_'+S]] += g*b*(1-t); W[:,IDX['toe_'+S]] += g*b*t
def chain(V, W, m, names, ys, w=.05):
    y = V[:,1]; c = [np.ones(len(V))]+[ss(j+w,j-w,y) for j in ys[1:]]+[np.zeros(len(V))]
    for k, n in enumerate(names): W[:,IDX[n]] += m*(c[k]-c[k+1])
def weights(p, V):
    n = len(V); W = W0(n); x, y, z = V.T; o = np.ones(n)
    if p in ('head','brow'): q = y+(z+.01)*.5; h = ss(1.512,1.556,q); h = np.maximum(h, ss(1.57,1.59,y)); W[:,IDX['head']] += h; nk = (1-h)*ss(1.425,1.49,y); W[:,IDX['neck']] += nk; w_upper(V,W,1-h-nk)
    elif p == 'eyes': W[:,IDX['eye_L']] = x > 0; W[:,IDX['eye_R']] = x <= 0
    elif p in ('arms','bracer'): [w_arm(V,W,S,(x > 0) == (S == 'L')) for S in 'LR']
    elif p == 'tunic':
        sk = ss(.985,.76,y); w_upper(V,W,1-sk); g = sk*.70
        for S, s in (('L',1),('R',-1)): W[:,IDX['thigh_'+S]] += g*ss(-.11,.11,x*s)*.86; W[:,IDX['hips']] += g*ss(-.11,.11,x*s)*.14
        r = sk-g; an = np.arctan2(x/1.2,z); lo = ss(.86,.76,y)
        for nm, c in (('F',0),('B',math.pi),('L',math.pi/2),('R',-math.pi/2)): k = np.maximum(0,np.cos(an-c))**2; b = ('skirtF%d','skirtB%d')[nm == 'B'] if nm in 'FB' else 'skirtS%d_'+nm; W[:,IDX[b%1]] += r*k*(1-lo); W[:,IDX[b%2]] += r*k*lo
    elif p == 'mantle':
        bk = ss(-.02,-.09,z)*ss(1.40,1.28,y)*ss(.24,.15,abs(x)); chain(V,W,bk*.8,['mantleB1','mantleB2','mantleB3'],[1.42,1.25,1.12]); r = 1-bk*.8; q = W0(n); w_upper(V,q,o)
        for S, s in (('L',1),('R',-1)): u = IDX['upperarm_'+S]; k = q[:,u]*.45; q[:,u] -= k; W[:,IDX['mantle1_'+S]] += r*k*.6; W[:,IDX['mantle2_'+S]] += r*k*.4
        W += q*r[:,None]
    elif p in ('legs','boots'): w_leg(V,W,o)
    elif p == 'belt':
        pc = ss(1.0,.98,y)*(abs(x) > .085)*(z > .0); fr = ss(1.0,.97,y)*(abs(x) < .085); W[:,IDX['pouch_L']] += pc*(x > 0); W[:,IDX['pouch_R']] += pc*(x < 0); W[:,IDX['skirtF1']] += fr; W[:,IDX['hips']] += ss(1.0,.98,y)*(1-pc-fr > .5)*(1-pc-fr); r = 1-W.sum(1); w_torso(np.stack([x,np.maximum(y,1.02),z],1),W,np.maximum(r,0))
    elif p == 'necklace': k = ss(1.44,1.38,y)*ss(0,.05,z)*.75; W[:,IDX['necklace']] += k; W[:,IDX['spine3']] += (1-k)*.75; W[:,IDX['neck']] += (1-k)*.25
    elif p == 'hair':
        lk = ss(-.035,.0,z)*ss(1.61,1.57,y)*ss(.05,.065,abs(x)); bk = ss(1.645,1.56,y)*(1-lk); chain(V,W,bk,['hairB1','hairB2','hairB3','hairB4'],[1.6,1.50,1.38,1.25]); 
        for S, s in (('L',1),('R',-1)): chain(V,W,lk*(x*s > 0),[f'hair{k}_{S}' for k in (1,2,3,4)],[1.6,1.49,1.375,1.25])
        W[:,IDX['head']] += 1-lk-bk
    return W
def top4(W): i = np.argsort(-W,1)[:,:4]; w = np.take_along_axis(W,i,1); w = np.maximum(w,0); w /= w.sum(1,keepdims=True); q = np.round(w*255).astype(int); q[:,0] += 255-q.sum(1); i[q == 0] = 0; return i.astype(np.uint8), q.astype(np.uint8)
def smoothw(W, T, V, it):
    from scipy.sparse import coo_matrix
    _, inv = np.unique(np.round(V,5),axis=0,return_inverse=True); e = np.concatenate([T[:,[0,1]],T[:,[1,2]],T[:,[2,0]]]); n = len(V); M = coo_matrix((np.ones(len(e)*2),(np.r_[e[:,0],e[:,1]],np.r_[e[:,1],e[:,0]])),shape=(n,n)).tocsr(); dg = np.maximum(np.asarray(M.sum(1)).ravel(),1)
    for _ in range(it): W = .5*W+.5*(M@W)/dg[:,None]
    return W
# ------------------------------------------------------------------ cards
class Cards:
    def __init__(s): s.v=[]; s.n=[]; s.uv=[]; s.c=[]; s.w=[]; s.t=[]; s.k=0
    def add(s, Q, Nn, width, uv, tint, part, taper=.75):
        """ribbon along points Q with surface normals Nn"""
        m = len(Q); T = nrm(np.gradient(Q,axis=0)); B = nrm(np.cross(Nn,T)); u0,v0,u1,v1 = uv; W = weights(part,Q); b = s.k
        for i in range(m):
            t = i/(m-1); w = width*(1-(1-taper)*t)*.5
            for sg in (-1,1): s.v.append(Q[i]+B[i]*sg*w-Nn[i]*w*.22); s.n.append(nrm(Nn[i]+B[i]*sg*.45)); s.uv.append((u0 if sg < 0 else u1, v0+(v1-v0)*t)); s.c.append((*tint,t)); s.w.append(W[i])
        for i in range(m-1): a = b+i*2; s.t += [(a,a+1,a+2),(a+1,a+3,a+2)]
        s.k += 2*m
def build_cards():
    C = Cards(); rng = np.random.default_rng(11); th = HP.hair().arr(); tm = HP.mantle().arr(); hd = HP.head().arr(); LK = lambda i: (i/6+.004,.002,(i+1)/6-.004,.496); FU = lambda i: (i/8+.003,.503,(i+1)/8-.003,.797); CO = lambda i: (i/8+.003,.803,(i+1)/8-.003,.998); down = A(0,-1,0)
    def flow(T, p, L, m, off, comb, wob=0.):
        Q = []; Nn = []; p = project(T,p[None],8,.08)[0]; d = L/(m-1); sub = 3
        for i in range(m):
            n = grads(T,p[None])[0]; Q.append(p+n*off*((.25,.8)[i] if i < 2 else 1+.9*i/m)); Nn.append(n)
            for _ in range(sub): g = comb(p); g = g-n*g.dot(n); g = nrm(g+rng.normal(size=3)*wob); p = project(T,(p+g*d/sub)[None],4,.05)[0]; n = grads(T,p[None])[0]
        return np.array(Q), np.array(Nn)
    def comb(p, sp=0.):
        if p[2] < -.070 and p[1] < 1.615: return nrm(A(sp*.25-p[0]*.8,-1,-.12))
        t = nrm(A(p[0]*.45+sp*.02,1.583,-.112)-p); k = np.clip((p[1]-1.68)/.03,0,1)*np.clip((p[2]-.02)/.03,0,1); return nrm(t+k*A(np.sign(p[0])*.28,.10,-.5))
    def scalp_pt(el0, el1):
        while True:
            u = rng.normal(size=3); u /= np.linalg.norm(u); q = project(th,(A(0,1.655,-.012)+u*A(.078,.092,.104))[None],14,.05)[0]; m = HP.hairmask(q[None])[0]
            if el0 < m < el1: return q
    def tint(k, warm=0.): return (.060*k*(1+.25*warm),.040*k,.0280*k*(1-.15*warm))
    #        count offset length        width         atlas  start band
    for cnt, off, Lr, Wr, lk, el in ((170,.0030,(.22,.36),(.024,.034),(0,2),(.002,.10)),(150,.0050,(.24,.40),(.020,.030),(1,4),(.006,.11)),(110,.0072,(.22,.42),(.013,.022),(3,5),(.010,.12)),(60,.0095,(.18,.40),(.010,.018),(4,6),(.010,.12)),(110,.0040,(.16,.30),(.020,.030),(0,3),(.006,.075))):
        for i in range(cnt):
            sp = rng.normal(); r0 = scalp_pt(*el)
            while cnt == 110 and (r0[2] < -.03 or abs(r0[0]) > .055): r0 = scalp_pt(*el)
            Q, Nn = flow(th,r0,rng.uniform(*Lr),9,off,lambda p: comb(p,sp),.10); C.add(Q,Nn,rng.uniform(*Wr),LK(rng.integers(*lk)),tint(.72+.75*rng.random()**1.5,rng.random()),'hair',.65)
    for i in range(230): # hairline: fine locks rooted in the skin, the front edge is a gradient of strands
        q = scalp_pt(-.0035,.010)
        if q[2] < -.02: continue
        Q, Nn = flow(th,q,rng.uniform(.05,.13),6,.0035,lambda p: comb(p,rng.normal()),.16); q0 = project(hd,q[None],10,.05)[0]; Q[0] = q0-grads(hd,q0[None])[0]*.0004; Q[1] = Q[1]*.6+project(hd,Q[1][None],10,.05)[0]*.4; C.add(Q,Nn,rng.uniform(.010,.018),LK(rng.integers(3,6)),tint(.8+.7*rng.random(),rng.random()),'hair',.8)
    for i in range(34): # loose strands that escaped at the temples and hang beside the face
        s = 1 if i%2 else -1; z0 = rng.uniform(.004,.036); q0 = project(hd,A(s*.075,rng.uniform(1.650,1.690),z0)[None],16,.05)[0]; n = grads(hd,q0[None])[0]; L = rng.uniform(.07,.17); w = rng.uniform(.004,.013); bow = rng.normal(size=2)*.010
        Q = np.array([q0+n*(.001+.011*math.sin(min(t*3.2,1.57)))+A(s*(w*t+bow[0]*t*t),-L*t,.016*math.sin(t*2.2)+bow[1]*math.sin(t*4)) for t in np.linspace(0,1,8)]); C.add(Q,np.tile(nrm(n*A(1,.2,1)),(8,1)),rng.uniform(.004,.010),LK(5),tint(.9+.6*rng.random(),rng.random()),'hair',.45)
    # mantle fur, laid like shingles from the bottom up
    z = np.load(f'{D}/low_cloth_0.npz'); V, T, pa = z['V'], z['T'], z['part']; F = T[pa == 1]; fn = np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]); ar = np.linalg.norm(fn,axis=1); ns = 5200; pick = rng.choice(len(F),ns,p=ar/ar.sum()); r1 = np.sqrt(rng.random(ns)); r2 = rng.random(ns); pp = V[F[pick]]; pt = (1-r1)[:,None]*pp[:,0]+(r1*(1-r2))[:,None]*pp[:,1]+(r1*r2)[:,None]*pp[:,2]; pt = project(tm,pt); gn = grads(tm,pt); inner = evs(tm,pt-gn*.05); body = HP.Tape(); HP.torso(body,.0,.05); out = (gn*nrm(pt-A(0,1.30,-.02)*A(0,1,1)-np.stack([.55*pt[:,0],0*pt[:,0],0*pt[:,0]],1))).sum(1) > .05; pt, gn = pt[out], gn[out]
    keep = []; occ = {} # poisson-ish thinning
    for i in range(len(pt)):
        c = tuple(np.floor(pt[i]/.0150).astype(int)); 
        if occ.get(c,0) < 1: occ[c] = 1; keep.append(i)
    keep = keep[:1500]; mot = noise(pt,11,3,seed=5)
    for i in keep:
        n = gn[i]; g = down+A(np.sign(pt[i][0])*.25,0,0)+rng.normal(size=3)*.22; g = nrm(g-n*g.dot(n)); L = rng.uniform(.030,.052); tilt = .16+.16*rng.random(); Q = np.array([pt[i]-n*.004,pt[i]+g*L*.5+n*L*tilt*.55,pt[i]+g*L+n*L*tilt*.62]); k = .55+1.0*mot[i]+.25*rng.random(); C.add(Q,np.array([n,nrm(n+g*.1),nrm(n+g*.25)]),rng.uniform(.024,.036),FU(rng.integers(8)),(.095*k,.064*k,.041*k),'mantle',.9)
    for S in 'LR': # boot cuffs
        an = P['foot_'+S]
        for i in range(44): t = i/44*6.283+rng.random()*.1; n = A(math.sin(t),.1,math.cos(t)); p = an+A(0,.215-rng.random()*.016,-.002)+n*.060; g = nrm(down+n*.45); L = .030+.014*rng.random(); k = .7+.6*rng.random(); C.add(np.array([p,p+g*L]),np.array([n,n]),.022,CO(rng.integers(2)),(.095*k,.066*k,.043*k),'boots',1.)
    # beard and moustache: short strands rooted in the skin
    n0 = 0
    while n0 < 1550:
        P0 = np.stack([(rng.random(400)-.5)*.14,1.500+rng.random(400)*.11,rng.random(400)*.10-.005],1); q = project(hd,P0,14,.05); ok = (np.linalg.norm(q-P0,axis=1) > 1e-6)&(np.abs(evs(hd,q)) < 1e-4)&(rng.random(400) < HP.beardmask(q)); q = q[ok]; ns = grads(hd,q)
        for p, n in zip(q,ns):
            if n[1] < -.90 or n0 >= 1550: continue
            ax = abs(p[0]); sg = np.sign(p[0]); mo = p[1] > 1.5715-.25*max(ax-.012,0) and ax < .036 and p[2] > .066; chin = ax < .022 and p[1] < 1.548; g = A(sg*.95,-.75,0) if mo else A(-sg*.10,-1,.10) if chin else A(0,-1,-.16)
            g = nrm(g+rng.normal(size=3)*.20); g = nrm(g-n*g.dot(n)); L = rng.uniform(.008,.013) if mo else rng.uniform(.015,.024) if chin else rng.uniform(.008,.015); lift = rng.uniform(.10,.30); k = .42+.62*rng.random(); n0 += 1
            C.add(np.array([p-n*.0006,p+g*L*.55+n*L*lift*.62,p+g*L+n*L*lift*.62]),np.array([n,n,nrm(n+g*.25)]),rng.uniform(.0055,.0085),CO(rng.integers(2,6)),tint(k,rng.random()*1.6),'head',.6)
    for s in (1,-1): # brows and lashes
        for i in range(100):
            t = rng.random(); x = .0125+.0385*t; y = np.interp(x,[.0125,.026,.042,.052],[1.6438,1.6498,1.6487,1.6415])+rng.normal()*.0013*(1-.5*t); q = project(hd,A(x*s,y,.090-.024*t*t)[None],12,.05)[0]; n = grads(hd,q[None])[0]; g = nrm(A(s*(.35+.75*t),.75-1.0*t,-.2*t)+rng.normal(size=3)*.13); g = nrm(g-n*g.dot(n)); L = rng.uniform(.0060,.0095); C.add(np.array([q-n*.0003,q+g*L*.6+n*.0009,q+g*L+n*.0007]),np.array([n,n,n]),.0050,CO(6),tint(.26+.16*rng.random()),'head',.6)
        for up in (1,0):
            w = .0152; h = .0049 if up else .0040; Rr = (w*w+h*h)/(2*h); c = A(.0322,1.6280); sg = 1 if up else -1
            for x in np.linspace(-.0125,.0140,15 if up else 11):
                y = c[1]+sg*(math.sqrt(Rr*Rr-x*x)-(Rr-h))+x*.07; r = .0136; dx = c[0]+x-HP.EYE[0]; dy = y-HP.EYE[1]; zz = HP.EYE[2]+math.sqrt(max(r*r-dx*dx-dy*dy,1e-6)); q = A((c[0]+x)*s,y,zz); n = nrm(A(dx*s,dy,zz-HP.EYE[2])); L = (.0068+.0022*x/.014) if up else .0038; out = nrm(n+A(s*x*22,.25*sg,0)); C.add(np.array([q-n*.0006,q+out*L*.55+A(0,-.0006*sg,0),q+out*L+A(0,.0024*sg,0)]),np.tile(nrm(A(0,sg*1.,.4)),(3,1)),.0036,CO(7),(.012,.009,.008),'head',.8)
    print('card tris', len(C.t), 'fur', len(keep)); return C
def glb():
    MS = []
    for lod in (0,1):
        for st in ('skin','cloth'):
            z = np.load(f'{D}/low_{st}_{lod}.npz'); V, T, uv, part = z['V'], z['T'], z['uv'].copy(), z['part']; uv[...,1] = 1-uv[...,1]; VN = vnormals(V,T); W = np.zeros((len(V),len(NAMES)))
            for i, p in enumerate(SETS[st]):
                ids = np.unique(T[part == i]); w = weights(p,V[ids]); W[ids] = w
            W = smoothw(W,T,V,3 if lod == 0 else 1); 
            key = np.concatenate([T.reshape(-1,1),np.round(uv.reshape(-1,2)*8192)],1).astype(np.int64); _, first, inv = np.unique(key,axis=0,return_index=True,return_inverse=True); vi = T.reshape(-1)[first]; j, w = top4(W[vi]); MS.append((f'{st}_lod{lod}',V[vi],VN[vi],uv.reshape(-1,2)[first],j,w,inv.reshape(-1,3),None))
    C = build_cards(); v = np.array(C.v); j, w = top4(np.array(C.w)); T = np.array(C.t); col = np.clip(np.array(C.c),0,1); MS.append(('hair_lod0',v,np.array(C.n),np.array(C.uv),j,w,T,col)); np.savez(f'{D}/cards.npz',v=v)
    B = bytearray(); views=[]; acc=[]; 
    def put(a, ct, ty, tgt, norm=False, mm=False):
        while len(B)%4: B.append(0)
        views.append(dict(buffer=0,byteOffset=len(B),byteLength=a.nbytes,**({'target':tgt} if tgt else {}))); B.extend(a.tobytes()); d = dict(bufferView=len(views)-1,componentType=ct,count=len(a) if ty != 'SCALAR' else a.size,type=ty)
        if norm: d['normalized'] = True
        if mm: d['min'] = [float(x) for x in a.min(0)]; d['max'] = [float(x) for x in a.max(0)]
        acc.append(d); return len(acc)-1
    nodes = [dict(name=n,translation=[float(x) for x in (POS[i]-(POS[PARENT[i]] if PARENT[i] >= 0 else 0))]) for i, n in enumerate(NAMES)]
    for i, p in enumerate(PARENT):
        if p >= 0: nodes[p].setdefault('children',[]).append(i)
    ib = np.tile(np.eye(4,dtype=np.float32),(len(NAMES),1,1)); ib[:,3,:3] = -POS; ibm = put(ib.reshape(-1,16),5126,'MAT4',None); meshes = []; roots = [0]
    for nm, V, NN, U, j, w, T, col in MS:
        pr = dict(attributes=dict(POSITION=put(V.astype(np.float32),5126,'VEC3',34962,mm=True),NORMAL=put(NN.astype(np.float32),5126,'VEC3',34962),TEXCOORD_0=put(U.astype(np.float32),5126,'VEC2',34962),JOINTS_0=put(j,5121,'VEC4',34962),WEIGHTS_0=put(w,5121,'VEC4',34962,True)),indices=put((T.astype(np.uint16) if len(V) < 65536 else T.astype(np.uint32)).ravel(),5123 if len(V) < 65536 else 5125,'SCALAR',34963))
        if col is not None: pr['attributes']['COLOR_0'] = put((col*65535).astype(np.uint16),5123,'VEC4',34962,True)
        meshes.append(dict(name=nm,primitives=[pr])); nodes.append(dict(name=nm,mesh=len(meshes)-1,skin=0)); roots.append(len(nodes)-1); print(nm,len(V),len(T))
    js = json.dumps(dict(asset=dict(version='2.0',generator='human_bake.py'),scene=0,scenes=[dict(nodes=roots)],nodes=nodes,meshes=meshes,skins=[dict(joints=list(range(len(NAMES))),inverseBindMatrices=ibm,skeleton=0)],accessors=acc,bufferViews=views,buffers=[dict(byteLength=len(B))]),separators=(',',':')).encode(); js += b' '*(-len(js)%4); B.extend(b'\0'*(-len(B)%4)); open(f'{D}/tmp.glb','wb').write(struct.pack('<III',0x46546C67,2,28+len(js)+len(B))+struct.pack('<II',len(js),0x4E4F534A)+js+struct.pack('<II',len(B),0x004E4942)+bytes(B)); os.replace(f'{D}/tmp.glb',f'{AS}/survivor.glb'); print('glb',(28+len(js)+len(B))//1024,'KB')
if __name__ == '__main__':
    for a in sys.argv[1:]: bake(a) if a in SETS else cards_tex() if a == 'cards' else glb()
