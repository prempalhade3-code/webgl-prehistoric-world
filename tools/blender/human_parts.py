"""The survivor as SDF tapes, one per part. python human_parts.py preview <name> part,part cam...  |  mesh <part> (writes .cache/human/<part>.npz)"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, math
from human_skel import P, HAND, ROOT
from human_sdf import *
A = lambda *v: np.array(v, float); OUT = f'{ROOT}/.cache/human'; os.makedirs(OUT, exist_ok=True); M3 = A(-1, 1, 1); EYE = A(.0318, 1.6285, .0745); EYER = .0121
def neck(t):
    t.cone((0,1.44,-.032),(0,1.565,-.014),.054,.050,k=.02,flat=(1,1.04)); t.tube([(.050,1.572,-.026),(.036,1.51,.010),(.013,1.436,.030)],[.011,.0098,.0075],k=.016,sym=True); t.ell((0,1.507,.030),(.0095,.013,.0105),k=.014); t.cone((.028,1.532,-.050),(.128,1.430,-.036),.022,.018,k=.03,sym=True)
    t.tube([(.014,1.431,.034),(.07,1.440,.030),(.15,1.440,-.006)],[.0085,.0068,.0085],k=.014,sym=True)
def torso(t, g=0., k=.05):
    t.ell((0,1.275,-.014),A(.146,.18,.104)+g,k=k); t.cone((-.115,1.395,-.024),(.115,1.395,-.024),.064+g,.064+g,k=k); t.ell((.062,1.325,.052),A(.072,.055,.036)+g,k=.03,sym=True); t.cone((0,1.0,-.004),(0,1.19,-.01),.108+g,.112+g,k=k,flat=(1.16,.82)); t.ell((0,.95,-.01),A(.160,.115,.106)+g,k=k); t.ell((.068,.915,-.052),A(.080,.085,.070)+g,k=.03,sym=True)
def head():
    t = Tape(); t.ell((0,1.652,-.010),(.0725,.0875,.0995)); t.ell((0,1.669,.0345),(.0565,.052,.0550),k=.035); t.ell((0,1.608,.026),(.0510,.062,.0540),k=.03)
    # jaw: narrow ramus, clear angle, tapering body, defined chin
    t.tube([(.0520,1.604,-.004),(.0468,1.5655,.004),(.0330,1.5410,.040),(.0100,1.5290,.0735)],[.0110,.0115,.0108,.0110],k=.026,sym=True,sub=14); t.ell((0,1.5300,.0785),(.0150,.0118,.0115),k=.014); t.ell((.0070,1.5280,.0815),(.0075,.0075,.0070),k=.010,sym=True)
    t.tube([(.0330,1.6035,.0690),(.0490,1.6095,.0565),(.0585,1.6130,.0290),(.0620,1.6140,.0)],[.0095,.0112,.0085,.0070],k=.022,sym=True); t.ell((0,1.571,.0565),(.0320,.035,.0365),k=.022); t.ell((.032,1.583,.040),(.0245,.038,.0305),k=.02,sym=True)
    # brow: soft, not a shelf
    t.tube([(.010,1.6440,.0850),(.024,1.6500,.0838),(.040,1.6495,.0715),(.0510,1.6410,.0535)],[.0060,.0072,.0074,.0062],k=.016,sym=True)
    t.ell((.0335,1.6275,.0925),(.0180,.0122,.0150),rot(0,20,0),k=.012,op=SUB,sym=True); t.bump((.0165,1.6330,.0860),(.006,.009,.009),-.0022,sym=True)
    t.ell(EYE,(.0142,)*3,k=.006,sym=True)
    # nose: long straight bridge, planar sides, small tip, tucked wings
    t.tube([(0,1.6430,.0865),(0,1.6300,.0920),(0,1.6140,.1010),(0,1.6000,.1090)],[.0058,.0052,.0054,.0060],k=.011,flat=(1.0,1.15),hint=(0,0,1)); t.cone((0,1.627,.0850),(0,1.5960,.0950),.0085,.0100,k=.012); t.ell((0,1.5965,.1105),(.0066,.0062,.0072),k=.007); t.ell((.0030,1.5958,.1110),(.0042,.0046,.0056),k=.004,sym=True); t.ell((.0112,1.5920,.0985),(.0046,.0062,.0088),rot(0,-16,0),k=.007,sym=True); t.cone((0,1.5915,.1095),(0,1.5870,.0965),.0036,.0034,k=.005); t.bump((0,1.6190,.1000),(.006,.008,.01),.0010); t.bump((.0007,1.609,.1050),(.006,.007,.01),.0005)
    t.ell((.0062,1.5872,.1035),(.0030,.0040,.0060),rot(14,-14,0),k=.0022,op=SUB,sym=True); t.stroke([(.0135,1.6005,.0990),(.0172,1.5940,.0935),(.0155,1.5872,.0910)],.0020,-.0013,sym=True)
    # lips: shorter upper lip, fuller vermilion with a real cupid's bow
    t.tube([(-.0245,1.5670,.0795),(-.0130,1.5700,.0893),(-.0048,1.5722,.0940),(0,1.5712,.0945),(.0048,1.5722,.0940),(.0130,1.5700,.0893),(.0245,1.5670,.0795)],[.0010,.0029,.0035,.0032,.0035,.0029,.0010],k=.0055,sub=3)
    t.tube([(-.0232,1.5660,.0795),(-.0120,1.5622,.0892),(0,1.5608,.0928),(.0120,1.5622,.0892),(.0232,1.5660,.0795)],[.0010,.0035,.0042,.0035,.0010],k=.0060,sub=3); t.bump((.0062,1.5610,.0980),(.005,.004,.005),.0006,sym=True)
    t.stroke([(-.0268,1.5655,.0785),(-.013,1.5664,.0915),(-.004,1.5673,.0966),(0,1.5666,.0969),(.004,1.5673,.0966),(.013,1.5664,.0915),(.0268,1.5655,.0785)],[.0018,.0013,.0012,.0012,.0012,.0013,.0018],[-.0016,-.0019,-.0021,-.0020,-.0021,-.0019,-.0016])
    t.ell((0,1.5690,.0660),(.0290,.0190,.0150),k=.010)
    t.stroke([(0,1.5845,.0970),(0,1.5765,.0985)],.0026,-.0010); t.stroke([(.0042,1.584,.0970),(.0050,1.577,.098)],.0016,.0006,sym=True); t.bump((0,1.5495,.0890),(.017,.0050,.012),-.0030); t.bump((.0285,1.5650,.0770),(.0045,.006,.007),-.0012,sym=True)
    t.stroke([(.0175,1.5960,.0905),(.0265,1.5800,.0820),(.0315,1.5640,.0720)],[.0036,.0044,.0050],[-.0013,-.0013,-.0005],sym=True); t.bump((.0465,1.578,.048),(.016,.020,.020),-.0028,sym=True); t.bump((.0640,1.654,.040),(.018,.024,.024),-.0038,sym=True); t.bump((.0505,1.572,.012),(.014,.022,.016),.0018,sym=True)
    # lids
    t.begin(2); c = A(.0322,1.6280,.082); Rz = rot(0,0,4)
    for h, s in ((.0049, -1), (.0040, 1)): w = .0152; R = (w*w+h*h)/(2*h); q = c + Rz @ A(0, s*(R-h), 0); t.ell(q,(R,R,.08),k=0,op=UN if s < 0 else INT)
    t.plane((.0322,1.6280,.0745),(0,0,-1),k=0,op=INT); t.reg = 0
    m = Tape(); m.rows = [r.copy() for r in t.rows[-3:]]
    for r in m.rows:
        if r[0] == ELL: ce = r[24:27]*M3; r[24:27] = ce; r[13:16] = -r[4:13].reshape(3,3) @ ce
    t.merge(2,0,SUB,.0010); t.begin(3)
    for r in m.rows: r[3] = 3; t.rows.append(r)
    t.merge(3,0,SUB,.0010); t.ell(EYE,(EYER,)*3,k=.0004,op=SUB,sym=True)
    t.stroke([(.0180,1.6310,.0850),(.0250,1.6375,.0890),(.0360,1.6390,.0860),(.0480,1.6330,.0750)],[.0010,.0012,.0013,.0014],-.0014,sym=True); t.stroke([(.0215,1.6400,.0880),(.0350,1.6420,.0860),(.0470,1.6375,.0760)],.0026,.0010,sym=True) # crease + fold above it
    t.stroke([(.0195,1.6200,.083),(.030,1.6155,.0840),(.0425,1.6185,.0765)],.0030,-.0009,sym=True); t.stroke([(.0205,1.6232,.084),(.031,1.6200,.0855),(.0420,1.6225,.0785)],.0018,.0005,sym=True)
    for a, b in ((1.6280,1.6250),(1.6300,1.6310),(1.6262,1.6200)): t.stroke([(.0500,a,.0710),(.0575,b,.0600)],.0012,-.0005,sym=True)
    for y, a in ((1.674,.0004),(1.686,.0004)): t.stroke([(-.034,y-.002,.082),(-.015,y+.001,.091),(.015,y,.091),(.036,y-.003,.082)],.0024,-a)
    t.stroke([(.0052,1.641,.095),(.0066,1.651,.094)],.0016,-.0006,sym=True)
    t.bump((-.030,1.650,.083),(.012,.006,.01),.0008); t.bump((.026,1.5665,.082),(.006,.004,.006),.0005); t.bump((-.02,1.527,.075),(.01,.01,.01),.0007) # nobody is symmetric
    # ears
    Re = rot(-12,24,-8); c = A(.0755,1.6140,-.010); E = lambda *v: c + Re @ A(*v); t.begin(1); t.ell(c,(.0055,.0300,.0170),Re,k=0); t.ell(E(.0055,-.001,.002),(.0055,.0165,.0095),Re,k=.004,op=SUB); t.tube([E(.004,-.006,.013),E(.005,.013,.014),E(.0055,.027,.005),E(.0055,.026,-.008),E(.005,.010,-.0155),E(.004,-.012,-.0115)],[.0022,.0026,.0028,.0028,.0026,.0024],k=.002); t.tube([E(.004,.018,-.004),E(.0045,.006,-.0075),E(.004,-.011,-.005)],.0021,k=.003); t.ell(E(.002,-.025,.003),(.0042,.0085,.0075),Re,k=.005); t.ell(E(.005,-.003,.013),(.003,.0055,.0035),Re,k=.003)
    ear = t.rows[-1:]; i0 = max(i for i, r in enumerate(t.rows) if r[0] == RESET); src = t.rows[i0+1:]; t.merge(1,0,UN,.005); t.begin(1)
    for r in src:
        q = r.copy(); R = MIR @ q[4:13].reshape(3,3) @ MIR; ce = q[24:27]*M3; o = -np.linalg.inv(q[4:13].reshape(3,3)) @ q[13:16]; q[4:13] = R.ravel(); q[13:16] = -R @ (o*M3); q[24:27] = ce; t.rows.append(q)
    t.merge(1,0,UN,.005); neck(t); return t
def arm(t, S='L', skin=True):
    s = 1 if S == 'L' else -1; sh, el, wr = P['upperarm_'+S], P['forearm_'+S], P['hand_'+S]; a = (el-sh)/np.linalg.norm(el-sh); f = (wr-el)/np.linalg.norm(wr-el); h = HAND[S]; u, th, n = A(*h['u']), A(*h['t']), A(*h['n']); W = lambda x, y, z: wr+u*x+th*y+n*z
    t.cone(sh+a*.02,el,.044,.0345,k=.02); t.ell(sh+a*.15+A(0,0,.012),(.037,.085,.036),frame(a),k=.03); t.ell(sh+a*.16-A(0,0,.016),(.036,.09,.034),frame(a),k=.03); t.cone(el,wr,.0350,.0245,k=.02,flat=(.96,1.06),hint=n); t.ell(el+f*.065+n*.004,(.040,.085,.037),frame(f),k=.03); t.ell(el-th*.028,(.012,.016,.012),frame(a),k=.012); t.ell(W(-.012,-.021,-.012),(.008,.012,.008),frame(u,n),k=.008)
    t.cone(W(-.03,0,0),W(.016,.0,.002),.0245,.0255,k=.015,flat=(1.05,.74),hint=n)
    # palm + fingers
    t.box(W(.046,-.006,.001),(.0395,.044,.0135),np.stack([th*s,u,n],1) if np.linalg.det(np.stack([th*s,u,n],1)) > 0 else np.stack([-th*s,u,n],1),.0125,k=.014); t.cone(W(.020,.016,.012),W(.054,.044,.018),.0165,.0125,k=.014); t.cone(W(.022,-.030,.008),W(.062,-.036,.006),.0125,.0110,k=.012)
    for nm, r0 in (('index',.0092),('middle',.0095),('ring',.0089),('pinky',.0077)):
        q = [P[f'{nm}{k}_{S}'] for k in (1,2,3,4)]; t.reg = 0; rr = [r0*1.12,r0*.98,r0*.90,r0*.78]
        t.begin(1)
        for k in range(3): t.cone(q[k],q[k+1]-(q[k+1]-q[k])*(.25 if k == 2 else 0),rr[k],rr[k+1],k=.003)
        for k in (1,2): t.ell(q[k]-n*rr[k]*.35,(rr[k]*.98,rr[k]*.9,rr[k]*.85),frame(u,n),k=.004)
        d = (q[3]-q[2])/np.linalg.norm(q[3]-q[2]); nn = n-d*n.dot(d); nn /= np.linalg.norm(nn); t.ell(q[3]-d*.0085-nn*rr[3]*.80,(rr[3]*.72,.0062,.0022),frame(d,nn),k=.0010); t.merge(1,0,UN,.0055); t.ell(q[0]-n*.0045,(.0085,.0095,.0070),frame(u,n),k=.008); t.stroke([q[0]-n*.012,W(.02,(q[0]-wr).dot(th)*.35,-.013)],.0024,.0011)
    q = [P[f'thumb{k}_{S}'] for k in (1,2,3,4)]; t.begin(1); t.cone(q[0],q[1],.0140,.0112,k=.005); t.cone(q[1],q[2],.0112,.0104,k=.004); t.cone(q[2],q[3]-(q[3]-q[2])*.28,.0104,.0088,k=.004); d = (q[3]-q[2])/np.linalg.norm(q[3]-q[2]); nn = n*.6-th*.8; nn -= d*nn.dot(d); nn /= np.linalg.norm(nn); t.ell(q[2]-nn*.005,(.0098,.009,.008),frame(d,nn),k=.004); t.ell(q[3]-d*.0095-nn*.0072,(.0066,.0072,.0024),frame(d,nn),k=.0010); t.merge(1,0,UN,.009)
    return t
def leg(t, S, g=0., k=.03):
    s = 1 if S == 'L' else -1; h, kn, an = P['thigh_'+S], P['shin_'+S], P['foot_'+S]; t.cone(h+A(s*.004,-.02,0),kn,.078+g,.052+g,k=k); t.ell(h*.62+kn*.38+A(0,0,.018),A(.066,.15,.055)+g,k=k); t.cone(kn,an,.050+g,.034+g,k=k); t.ell(kn*.70+an*.30+A(s*.004,0,-.022),A(.044,.10,.040)+g,k=k); t.ell(kn+A(0,0,.030),A(.032,.036,.022)+g,k=.02)
# ---------- clothing: solid outer volume, hollowed only near its openings so hems show real thickness
def folds(t, rnd, n, box, L, rad, amp, dirn=(0,-1,0), sym=False):
    lo, hi = A(*box[0]), A(*box[1])
    for _ in range(n): p = lo+(hi-lo)*rnd.random(3); d = A(*dirn)+rnd.normal(size=3)*.35; d /= np.linalg.norm(d); l = L*(.6+.8*rnd.random()); w = np.cross(d,(0,0,1))*l*.12*rnd.normal(); t.stroke([p,p+d*l*.5+w,p+d*l],[rad*.6,rad,rad*.5],[amp*.3,amp*rnd.choice([-1,1,.8]),amp*.2])
def tunic():
    t = Tape(); rnd = np.random.default_rng(4)
    def vol(g):
        torso(t,g,.06); t.cone((0,.93,-.012),(0,.690,-.004),.150+g,.196+g,k=.05,flat=(1.10,.80))
        for S in 'LR': sh, el = P['upperarm_'+S], P['forearm_'+S]; a = (el-sh)/np.linalg.norm(el-sh); t.cone(sh-a*.01+A(0,-.007,0),sh+a*.225,.051+g,.054+g,k=.045); t.ell(sh+a*.02+A(0,.004,0),A(.050,.049,.052)+g,k=.03)
    vol(.008); t.ell((0,1.04,0),(.165,.030,.125),k=.05,op=UN)
    for y, a in ((1.022,-.012),): t.tor((0,y,-.004),.17,.02,k=.03,op=SUB,sq=(1.0,.80))
    folds(t,rnd,30,((-.15,.74,.09),(.15,.96,.15)),.26,.012,.0085); folds(t,rnd,30,((-.15,.74,-.16),(.15,.96,-.11)),.26,.012,.0085); folds(t,rnd,16,((.14,.74,-.09),(.20,.95,.09)),.24,.012,.0080); folds(t,rnd,16,((-.20,.74,-.09),(-.14,.95,.09)),.24,.012,.0080)
    folds(t,rnd,16,((-.13,1.08,.06),(.13,1.2,.11)),.16,.010,.0070,(.8,-.7,0)); folds(t,rnd,16,((-.13,1.08,-.13),(.13,1.24,-.09)),.18,.010,.0070,(.6,-.8,0))
    folds(t,rnd,34,((-.16,1.045,-.14),(.16,1.075,.13)),.055,.0065,.0050); folds(t,rnd,26,((-.16,.96,-.14),(.16,.985,.14)),.07,.0065,.0050)
    for s in (1,-1): t.stroke([(.115*s,1.40,.055),(.085*s,1.27,.105),(.03*s,1.14,.115)],[.010,.013,.008],[.002,.0055,.002]); t.stroke([(.125*s,1.36,.045),(.115*s,1.22,.085),(.07*s,1.09,.105)],[.010,.012,.008],[-.002,-.0050,-.002])
    for S, s in (('L',1),('R',-1)):
        sh, el = P['upperarm_'+S], P['forearm_'+S]; a = (el-sh)/np.linalg.norm(el-sh)
        for q in (.05,.10,.145,.19): c = sh+a*q; o = rnd.normal()*.3; t.stroke([c+A(-.035*s,.0,.06),c+A(.055*s,.02+o*.02,.02),c+A(.05*s,.03,-.045)],.009,-.0045)
    # hems: jagged cut
    t.begin(1); t.plane((0,.700,0),(0,-1,0),k=0)
    for i in range(34): an = i/34*2*math.pi+rnd.normal()*.05; r = .025+.035*rnd.random(); c = A(math.sin(an)*.215,.694+.010*rnd.random(),math.cos(an)*.165); t.ell(c,(r*.55,r*.6,.05),rot(0,math.degrees(an),0),k=.004,op=SUB if rnd.random() < .55 else UN)
    t.merge(1,0,INT,.004)
    for S in 'LR': sh, el = P['upperarm_'+S], P['forearm_'+S]; a = (el-sh)/np.linalg.norm(el-sh); t.ell(sh+a*.300,(.085,.075,.085),frame(a),k=.004,op=SUB)
    t.ell((0,1.455,-.010),(.078,.058,.075),k=.006,op=SUB); t.begin(2); t.plane((0,1.32,0),(0,0,-1),k=0); t.plane((.0,1.300,0),(1.0,-.34,0),k=.0,op=INT); t.plane((0,1.300,0),(-1.0,-.34,0),k=.0,op=INT); t.merge(2,0,SUB,.005) # neck slit
    t.stroke([(.004,1.30,.13),(.05,1.44,.08)],.010,.0022,sym=True)
    # hollow under the hem, in the sleeves and at the neck
    t.begin(1); vol(.003); t.begin(2); t.plane((0,.775,0),(0,1,0),k=0)
    for S in 'LR': sh, el = P['upperarm_'+S], P['forearm_'+S]; a = (el-sh)/np.linalg.norm(el-sh); t.ell(sh+a*.27,(.09,.10,.09),frame(a),k=.004)
    t.ell((0,1.44,.02),(.10,.075,.105),k=.01); t.merge(2,1,INT,.01); t.reg = 0; t.merge(1,0,SUB,.003); return t
def legs():
    t = Tape(); rnd = np.random.default_rng(7); torso(t,.004); t.plane((0,.98,0),(0,1,0),k=.01,op=INT)
    for S, s in (('L',1),('R',-1)):
        leg(t,S,.008,.022); h = P['thigh_'+S]; kn, an = P['shin_'+S], P['foot_'+S]
        for q in range(9): y = .56-.012*q*4+rnd.normal()*.01; t.stroke([(kn[0]-.05*s,y,.05),(kn[0]+.02*s,y-.012,.075),(kn[0]+.06*s,y+.01,.03)],.0075,-.0042)
        for q in range(8): y = .53-.03*q; t.stroke([(kn[0]-.045*s,y,-.05),(kn[0]+.05*s,y+rnd.normal()*.015,-.055)],.008,-.004)
        for q in range(10): y = .9-.035*q; t.stroke([(kn[0]-.07*s,y,.06),(kn[0]+.07*s,y-.03,.075)],.012,.0035*rnd.choice([-1,1]))
        t.stroke([(h[0]+.088*s,.9,.0),(kn[0]+.063*s,.5,.005),(an[0]+.05*s,.16,-.02)],.0035,.0035)
    t.plane((0,.10,0),(0,-1,0),k=.004,op=INT); return t
def boots():
    t = Tape(); rnd = np.random.default_rng(9)
    for S, s in (('L',1),('R',-1)):
        an, to, te = P['foot_'+S], P['toe_'+S], P['toeEnd_'+S]; t.cone(an+A(0,.02,0),an+A(0,.215,-.002),.0465,.0575,k=.02); t.cone(an+A(0,-.035,-.018),an+A(.0,.01,-.004),.040,.043,k=.02); t.tube([an+A(0,-.030,-.010),an+A(.004*s,-.022,.05),to+A(0,.014,0),te+A(-.002*s,.012,.002)],[.045,.044,.044,.031],k=.022,flat=(1.06,.86),hint=(0,1,0))
        for y in (.125,.155,.185,.215,.245): t.tor(an+A(0,y-.084,-.002),.052+.012*(y-.12)/.13,.0042,rot(rnd.normal()*7,0,rnd.normal()*7),k=.003)
        for q in range(7): z = -.03+.024*q; t.stroke([(an[0]-.045*s,.035,an[2]+z),(an[0],.09-.0*q,an[2]+z+.012),(an[0]+.05*s,.03,an[2]+z)],.007,-.0035)
        t.tor(an+A(0,.205,-.002),.054,.014,rot(4,0,3),k=.01)
        t.tube([an+A(-.045*s,.012,.02),an+A(0,.030,.055),an+A(.05*s,-.01,.075)],.0042,k=.003); t.tube([an+A(.047*s,.012,.02),an+A(0,.028,.060),an+A(-.042*s,-.01,.080)],.0042,k=.003)
    t.plane((0,.003,0),(0,-1,0),k=.012,op=INT); t.plane((0,.302,0),(0,1,0),k=.01,op=INT); return t
def mantle():
    t = Tape(); rnd = np.random.default_rng(12); t.cone((-.125,1.400,-.030),(.125,1.400,-.030),.0755,.0755,k=.035,flat=(1,1.06)); 
    for S in 'LR': sh, el = P['upperarm_'+S], P['forearm_'+S]; a = (el-sh)/np.linalg.norm(el-sh); t.cone(sh-a*.01+A(0,-.010,0),sh+a*.105,.0665,.0700,k=.035)
    t.ell((0,1.29,-.094),(.160,.195,.046),k=.05); t.cone((-.095,1.40,.044),(.095,1.40,.044),.040,.040,k=.05); t.ell((0,1.462,-.040),(.078,.028,.060),k=.03)
    folds(t,rnd,22,((-.16,1.18,-.17),(.16,1.36,-.13)),.14,.018,.008); t.ell((0,1.485,.006),(.062,.074,.062),k=.012,op=SUB); t.tor((0,1.466,-.026),.079,.024,rot(-15,0,0),k=.016,sq=(1.06,.92))
    t.begin(1); t.plane((0,1.115,0),(0,-1,0),k=0)
    for i in range(16): c = A(-.2+.4*i/15,1.11+.012*rnd.random(),-.14); r = .02+.03*rnd.random(); t.ell(c,(r*.6,r*.8,.06),k=.006,op=SUB if rnd.random() < .5 else UN)
    t.merge(1,0,INT,.01); t.begin(2); t.plane((0,1.355,0),(0,1,0),k=0); t.plane((0,0,.0),(0,0,-1),k=0,op=INT); t.merge(2,0,SUB,.02) if False else None; t.reg = 0
    t.begin(2); t.plane((0,1.33,0),(0,.93,-.35),k=0); t.plane((0,0,.005),(0,0,-1),k=0,op=INT); t.merge(2,0,SUB,.02)
    t.begin(2); t.plane((.018,1.37,0),(.90,-.42,0),k=0); t.plane((.018,1.37,0),(-.90,-.42,0),k=.0,op=INT); t.plane((0,0,.02),(0,0,-1),k=0,op=INT); t.merge(2,0,SUB,.012)
    t.begin(1); torso(t,.0105,.05); 
    for S in 'LR': sh, el = P['upperarm_'+S], P['forearm_'+S]; a = (el-sh)/np.linalg.norm(el-sh); t.cone(sh-a*.01,sh+a*.25,.0590,.0615,k=.04)
    t.reg = 0; t.merge(1,0,SUB,.004); return t
def belt():
    t = Tape(); rnd = np.random.default_rng(5); t.begin(1); torso(t,.022,.06); t.begin(2); t.plane((0,1.046,0),(0,1,0),k=0); t.plane((0,.998,0),(0,-1,0),k=0,op=INT); t.merge(2,1,INT,.006); t.reg = 0; t.merge(1,0,UN,0); t.stroke([(-.18,1.022,.0),(-.13,1.022,.09),(0,1.022,.13),(.13,1.022,.09),(.18,1.022,0)],.006,.004)
    t.tube([(-.17,1.032,.07),(-.05,1.028,.125),(.05,1.018,.125),(.17,1.03,.07)],.0052,k=.003); t.ell((.012,1.022,.130),(.016,.019,.012),k=.004); t.tube([(.012,1.015,.135),(.022,.955,.142),(.018,.895,.150)],[.0045,.0042,.0035],k=.004); t.tube([(.006,1.015,.135),(-.010,.97,.142),(-.008,.925,.148)],[.0045,.0042,.0035],k=.004)
    for s, sc in ((1,1.),(-1,.82)):
        c = A(.152*s,.958,.082); R = rot(0,58*s,0); t.box(c,A(.044,.050,.024)*sc,R,.022,k=.004); t.ell(c+A(0,-.026,0)*sc,A(.046,.034,.029)*sc,R,k=.015); n = R @ A(0,0,1); t.box(c+n*.022*sc+A(0,.020,0)*sc,A(.047,.030,.0065)*sc,R @ rot(6,0,0),.0062,k=.003); t.cone(c+n*.031*sc+A(-.011,.0,0)*sc,c+n*.031*sc+A(.011,.0,0)*sc,.0042,.0042,k=.001); t.tube([c+A(.0,.045,0)*sc,c+A(0,.075,-.004)],.010,k=.006)
    t.cone((-.186,1.03,-.045),(-.196,.875,-.055),.014,.010,k=.003,flat=(.8,1.5)); t.cone((-.186,1.075,-.043),(-.186,1.03,-.045),.0115,.0095,k=.003); return t
def necklace():
    t = Tape(); L = [(.0,1.452,-.088),(.052,1.470,-.062),(.073,1.462,-.012),(.066,1.428,.048),(.040,1.383,.094),(0,1.352,.110)]; Q = [tuple(A(*q)*M3) for q in L[::-1]]+L[1:-1][::-1] if False else None; pts = [A(*q) for q in L]; loop = pts+[q*M3 for q in pts[-2:0:-1]]+[pts[0]]; t.tube(loop,.0024,k=.001,sub=4); rnd = np.random.default_rng(2)
    for i, x in enumerate((-.060,-.046,-.032,-.017,0,.017,.032,.046,.060)):
        ax = abs(x); xs = [q[0] for q in pts[3:]][::-1]; y = np.interp(ax,xs,[q[1] for q in pts[3:]][::-1]); z = np.interp(ax,xs,[q[2] for q in pts[3:]][::-1]); l = .036-.24*ax+rnd.random()*.006; c = A(x,y,z+.004); b = c+A(rnd.normal()*.003,-l,.004); t.tube([c+A(0,.002,0),(c+b)/2+A(.003,0,.002),b],[.0055,.0044,.0009],k=.001,sub=3); t.ell(c+A(.0085,.002,0),(.0036,.0042,.0036),k=.0005)
    return t
def bracer():
    t = Tape(); rnd = np.random.default_rng(3)
    for S in 'LR':
        el, wr = P['forearm_'+S], P['hand_'+S]; f = (wr-el)/np.linalg.norm(wr-el); n = A(*HAND[S]['n']); a, b = el+f*.075, wr-f*.022; t.cone(a,b,.0440,.0320,k=.004,flat=(1.0,1.04),hint=n); t.plane(a,-f,k=.002,op=INT) if False else None
        for q in np.linspace(.04,.96,6): r = .0445*(1-q)+.0325*q; t.tor(a+(b-a)*q,r+.0008,.0030,frame(f+rnd.normal(size=3)*.09,n),k=.0025)
        for q in np.linspace(.1,.9,5): r = .0445*(1-q)+.0325*q; c = a+(b-a)*q; t.stroke([c+n*r+f*.01,c+np.cross(f,n)*r],.005,-.002)
    return t
def hair():
    t = Tape(); t.ell((0,1.652,-.010),(.0770,.0920,.1040)); t.ell((0,1.669,.0345),(.0605,.0565,.0590),k=.035); t.tube([(0,1.640,-.058),(0,1.565,-.086),(0,1.490,-.116),(0,1.400,-.146),(0,1.315,-.156)],[.064,.055,.045,.034,.012],k=.03,flat=(1.36,.62),hint=(0,0,1)); return t
AZ = [0,15,30,42,55,62,67,70,80,86,100,110,130,180]; HY = [1.7030,1.7040,1.7070,1.7040,1.690,1.668,1.640,1.606,1.604,1.640,1.642,1.605,1.582,1.565]
def azim(Q): return np.degrees(np.arctan2(np.abs(Q[:,0]), Q[:,2]+.010))
_hy = lambda y: .093*np.arcsin(np.clip((y-1.655)/.093,0,.999))+np.minimum(y-1.655,0) # arc length over the skull, so the top of the head counts too
def hairmask(Q, j=.0045): return _hy(Q[:,1])-_hy(np.interp(azim(Q),AZ,HY))+j*2*(noise(Q,110,3,seed=31)-.5)
def beardmask(Q):
    """0..1 density of beard and moustache on the skin"""
    x, y, z = Q.T; ax = np.abs(x); st = lambda a, b, v: (lambda t: t*t*(3-2*t))(np.clip((v-a)/(b-a),0,1)); az = azim(Q); n = noise(Q,120,3,seed=33)-.5
    top = np.interp(az,[0,14,20,27,36,48,60,70,80],[1.5500,1.5505,1.5560,1.5700,1.5650,1.5680,1.5800,1.5990,1.6040])+n*.007; jaw = st(.004,-.005,y-top)*st(1.496,1.512,y+.25*(.03-np.clip(z,-.02,.03)))*st(84,76,az)
    my = 1.5795-.28*np.maximum(ax-.010,0); hw = np.interp(ax,[0,.004,.018,.030,.036],[.0028,.0042,.0046,.0045,.0030]); mo = st(hw+.0025,hw-.0012,np.abs(y-my)+n*.002)*st(.037,.031,ax)*(z > .06)*(.55+.45*st(.0005,.0045,ax)); soul = st(.0060,.0030,ax)*st(.0062,.0036,np.abs(y-1.5510))*(z > .07)*.8
    return np.maximum(np.maximum(jaw,mo),soul)
def eyes(): t = Tape(); t.ell(EYE,(EYER,)*3,sym=True); t.ell(EYE+A(.0006,0,.0052),(.0078,)*3,k=.001,sym=True); return t
def arms(): t = Tape(); arm(t,'L'); arm(t,'R'); return t
PARTS = dict(head=(head,(-.10,1.37,-.13),(.10,1.76,.135),.0012), arms=(arms,(-.74,.72,-.10),(.74,1.36,.14),.0016), eyes=(eyes,(-.05,1.61,.05),(.05,1.645,.092),.0012), tunic=(tunic,(-.45,.64,-.24),(.45,1.49,.24),.004), legs=(legs,(-.21,.09,-.19),(.21,1.0,.17),.004), boots=(boots,(-.20,-.01,-.13),(.20,.32,.24),.0028), mantle=(mantle,(-.36,1.05,-.22),(.36,1.54,.13),.0042), belt=(belt,(-.25,.84,-.18),(.25,1.10,.19),.0026), necklace=(necklace,(-.09,1.29,-.11),(.09,1.49,.14),.0016), bracer=(bracer,(-.60,.98,-.10),(.60,1.24,.10),.002), hair=(hair,(-.14,1.18,-.235),(.14,1.78,.14),.0028))
COL = dict(head=(.42,.25,.17),arms=(.42,.25,.17),eyes=(.8,.8,.78),tunic=(.30,.20,.12),legs=(.22,.15,.10),boots=(.16,.11,.07),mantle=(.10,.07,.05),belt=(.12,.075,.045),necklace=(.75,.68,.52),bracer=(.17,.11,.07),hair=(.03,.024,.02))
@njit(parallel=True, fastmath=True)
def march(T, O, D, mx):
    o = np.full(len(D), 1e9)
    for i in prange(len(D)):
        t = 0.
        for _ in range(110):
            v = ev(T, O[0]+D[i,0]*t, O[1]+D[i,1]*t, O[2]+D[i,2]*t)
            if v < 2e-4: o[i] = t; break
            t += min(v*.8,.05)
            if t > mx: break
    return o
def preview(out, names, views, w=360, h=480):
    from PIL import Image
    ims = []; T = {n: PARTS[n][0]().arr() for n in names}
    for (tx,ty,tz,yaw,pit,size) in views: # orthographic
        a, p = math.radians(yaw), math.radians(pit); d = -A(math.sin(a)*math.cos(p),math.sin(p),math.cos(a)*math.cos(p)); r = A(math.cos(a),0,-math.sin(a)); up = np.cross(-d,r); jj, ii = np.mgrid[0:h,0:w]; O = A(tx,ty,tz)-d*.6; px = ((ii.ravel()-w/2)/h*size)[:,None]*r+((h/2-jj.ravel())/h*size)[:,None]*up; best = np.full(w*h,1e8); col = np.full((w*h,3),.55)
        for n in names:
            o = np.empty(w*h); t = march_off(T[n],O+px,d,1.4); m = t < best
            if not m.any(): continue
            best[m] = t[m]; Q = (O+px)[m]+d*t[m][:,None]; N = grads(T[n],Q); ao_ = ao(T[n],Q,N,n=4); key = A(-.45,.6,.66)@np.stack([r,up,-d]); key /= np.linalg.norm(key); c = A(*COL[n]); col[m] = c*((np.clip(N@key,0,1)**1.)[:,None]*2.0+(.35+.3*N[:,1:2])*A(.8,.9,1.1))*ao_[:,None]
        ims.append((np.clip(col.reshape(h,w,3),0,1)**(1/2.2)*255).astype(np.uint8))
    Image.fromarray(np.concatenate(ims,1)).save(out)
@njit(parallel=True, fastmath=True)
def march_off(T, O, D, mx):
    o = np.full(len(O), 1e9)
    for i in prange(len(O)):
        t = 0.
        for _ in range(140):
            v = ev(T, O[i,0]+D[0]*t, O[i,1]+D[1]*t, O[i,2]+D[2]*t)
            if v < 2e-4: o[i] = t; break
            t += min(v*.8,.08)
            if t > mx: break
    return o
if __name__ == '__main__':
    if sys.argv[1] == 'mesh':
        for n in sys.argv[2].split(','): f, lo, hi, h = PARTS[n]; V, F = mesh(f().arr(), lo, hi, h); np.savez(f'{OUT}/{n}.npz', V=V, F=F); print(n, len(V), len(F), V.min(0).round(3), V.max(0).round(3))
    else:
        views = [tuple(float(x) for x in a.split(',')) for a in sys.argv[4:]]; preview(sys.argv[2], sys.argv[3].split(','), views)
