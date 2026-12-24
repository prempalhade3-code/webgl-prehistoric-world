"""THREEHORN: 7.5 m horned grazer, hip 2.3 m. Barrel body on pillar legs, parrot beak, two long brow horns (right one worn short), scalloped rust and umber frill."""
from species.base import *
HL = [(.165, .30, .40), (.205, .47, .50), (.265, .66, .70), (.300, .80, .98), (.290, .87, 1.26)]; HRt = [(.165, .30, .40), (.205, .47, .50), (.262, .65, .69), (.292, .76, .90), (.294, .80, 1.02)]
HRAD = [(0, .112), (.25, .098), (.6, .066), (.88, .032), (1, .010)]; HRADR = [(0, .112), (.3, .097), (.7, .068), (.92, .044), (1, .026)]; NOSE = [(0, .20, .98), (0, .34, 1.02), (0, .45, 1.10), (0, .52, 1.20)]; NRAD = [(0, .095), (.4, .075), (.8, .038), (1, .010)]
FD = nrm(A(0, .62, -1.)); FC = A(0, .30, .0)
def edge(t):      # frill rim: t 0 (cheek) .. 1 (midline top), left side, head units
    a = np.radians(lerp(112, 0, t)); return FC+A(np.sin(a)*.74, 0, 0)+FD*(np.cos(a)*.86+.06)+nrm(A(0, 1, .62))*(.04-.33*max(np.sin(a)*.74-.27, 0))
def head_extra(b, o, U, D):
    m = dict(mirror=True); up = np.cross(A(1, 0, 0), FD); up = up*np.sign(up[1])
    for c, r in (((.27, 0, .38), (.45, .52, .058)), ((.33, 0, .10), (.40, .42, .062)), ((.14, 0, .52), (.34, .42, .055))): o.ell(FC+A(c[0], 0, 0)+FD*c[2]+up*(.05-.18*c[0]), r, axis=FD, up=nrm(up+A(.32, 0, 0)), k=.07, **U, **m)
    o.muscle([FC+FD*.0+up*.02, FC+FD*.45+up*.085, FC+FD*.90+up*.05], [(0, .11), (.5, .065), (1, .035)], .7, up, k=.08, spindle=False, **U)      # midline bar
    for i, t in enumerate(np.linspace(.03, .93, 8)):     # rim scallops
        p, q = edge(t), edge(min(t+.04, 1.)); d = nrm(p-FC); r = .070*(1+.18*(-1)**i); o.ell(p-d*.045, (r*1.25, r*1.1, .044), axis=d, up=up, k=.035, **U, **m)
    o.ell(edge(1.)-FD*.02, (.085, .085, .04), axis=FD, up=up, k=.02, **U)
    for a in (.35, .62): o.bump(FC+A(.62*a+.05, 0, 0)+FD*.38+up*.05, (.17, .2, .2), -.022, **D)       # fenestra hollows
    o.muscle(HL, HRAD, 1., (0, 1, 0), k=.045, spindle=False, n=30, **U); o.muscle(np.array(HRt)*M3, HRADR, 1., (0, 1, 0), k=.045, spindle=False, n=30, **U); o.muscle(NOSE, NRAD, .8, (1, 0, 0), k=.05, spindle=False, **U)
    o.muscle([(.30, .02, .34), (.40, -.12, .28), (.455, -.27, .20)], [(0, .10), (.5, .075), (1, .018)], .8, (1, .3, 0), k=.05, spindle=False, **U, **m)      # cheek horn
    o.stroke([(0, .02, 1.40), (0, -.12, 1.455)], .05, .012, 1, layer='upper'); o.stroke([(.16, -.12, 1.12), (.14, .02, 1.14), (.09, .13, 1.15)], .035, -.012, 0, **D)   # edge of the beak sheath
def near(q, P, r, mir=1): L = spline(np.array(P)*A(mir, 1, 1), 16); rr = curve(r)(np.linspace(0, 1, 16)); v = np.full(len(q), 9.); m = np.linalg.norm(q-L.mean(0), axis=1) < 1.; v[m] = np.min(np.stack([np.linalg.norm(q[m]-L[i], axis=1)-rr[i] for i in range(16)]), 0) if m.any() else 9.; return v
def horn(q): z = q[:, 2]; h = np.minimum(near(q, HL, HRAD), near(q, HRt, HRADR, -1)); base = sstep(.36, .43, q[:, 1]); nb = sstep(.25, .31, q[:, 1]); return np.maximum(sstep(.03, .0, h)*base, sstep(.03, .0, near(q, NOSE, NRAD))*nb)
def keratin(b, q, P):
    n = N3(P, 9, 2, 4)*.02; bk = sstep(1.12, 1.17, q[:, 2]+n)*(np.abs(q[:, 0]) < .3)*(q[:, 1] < .2)*(q[:, 1] > -1.1)*(q[:, 2] < 1.7); k = np.maximum(horn(q), bk); a = q*np.where(q[:, :1] > 0, 1, M3); return np.maximum(k, .75*sstep(-.10, -.18, q[:, 1])*sstep(.10, .06, np.linalg.norm(a-A(.45, -.24, .21), axis=1)))
def rim(q): a = q*np.where(q[:, :1] > 0, 1, M3); E = np.stack([edge(t) for t in np.linspace(0, 1, 24)]); return np.min(np.stack([np.linalg.norm(a-e, axis=1) for e in E]), 0)
def frill(q): d = q-FC; return sstep(.10, .22, d@FD+.35*np.abs(d[:, 0])-.02)*sstep(.12, -.02, q[:, 2])*(q[:, 1] > -.15)*(np.linalg.norm(d, axis=1) < 1.15)*sstep(-.20, -.08, d@nrm(A(0, 1, .62)))
def label_extra(b, q, n, L):
    h = horn(q) > .5; f = frill(q) > .5; ax = np.abs(q[:, 0]); lf = q[:, 0] < 0; up = nrm(A(0, 1, .62)); front = n@up > 0; hy = h & (ax > .1); out = (n[:, 0]*np.sign(q[:, 0])) > 0; ok = (L >= 0) & (L < 2)
    L = np.where(ok & f, np.where(front, 6, 8)+lf, L); L = np.where(ok & hy, np.where(out, 10, 12)+lf, L); return L, ['frill_L', 'frill_R', 'frillback_L', 'frillback_R', 'horn_L', 'horn_R', 'hornin_L', 'hornin_R']
def wrinkle_extra(b, a):
    for P, m in ((HL, 1), (HRt, -1)):
        L = spline(np.array(P)*A(m, 1, 1), 5)
        for i in range(1, 4): a(b.h(L[i]), b.HR@(L[i+1]-L[i-1]), .22, .16, 30, .10, .0024)
def scale_extra(b, P, N, q, r, asp, am): f = frill(q)*(np.linalg.norm(q-FC, axis=1) < 1.2); return lerp(r, .020, f), asp, am
def pattern(b, T): return sstep(.15, .65, .9*T['n2']+.5*T['n1']+.35*T['up'])*sstep(-.6, .2, T['up'])*(1-T['hd'])*.9
def paint_extra(b, T, base, mix):
    q = T['q']; f = frill(q); a = q*np.where(q[:, :1] > 0, 1, M3); d = a-FC; rad = np.hypot(d[:, 0]/.74, (d@FD)/.92); n2, n3 = T['n2'], T['n3']; base = mix(base, np.array((.155, .066, .030)), f*.85); base = mix(base, np.array((.032, .024, .020)), f*sstep(.10, .5, np.sin(rad*17+1.3*n2))*sstep(.35, .55, rad)*.85)
    e = np.linalg.norm(np.stack([d[:, 0]-.34, d@FD-.45], 1), axis=1)+.02*n3; base = mix(base, np.array((.30, .235, .150)), f*sstep(.19, .16, e)); base = mix(base, np.array((.020, .017, .015)), f*sstep(.115, .095, e)); base = mix(base, np.array((.20, .160, .110)), sstep(.10, .05, rim(q))*T['hd']*.6)
    h = horn(q); tip = np.clip(sstep(.45, .95, q[:, 1])+sstep(.35, .55, q[:, 1])*sstep(1.0, 1.15, q[:, 2]), 0, 1); T['tip'] = tip*h; return base
class TH(Beast):
    def paint(b, T):
        c, r, t = Beast.paint(b, T); k = T['tip']*np.clip(T['crest'], 0, 1); n = T['n3']; c = c*(1-k[:, None])+np.outer((.75+.25*np.clip(T['ao'], 0, 1))*(1+.2*n)*k, (.215, .172, .115)); return c, r, t
b = TH(ID='threehorn', SCALE=.62, headlen=1.40, PITCH=20, OPEN=14, WALL=.9, eye=(.262, .160, .46), eye_r=.038, eye_dir=(.93, .06, .34), nostril=(.125, .03, 1.02), nostril_r=.046, lips=False, corner=.70, brow=.034, HEADWARP=1.9, nt=2.0, limb_k=2.6, VOX=.0197, FACES=15500, ribs=.003,
    spine=[(1.98, -.05), (2.05, .40), (2.04, .85), (1.98, 1.28), (1.90, 1.70)], neck=[(1.90, 1.70), (1.87, 2.06), (1.86, 2.40), (1.88, 2.70)], tail=[(1.92, -.40), (1.80, -.85), (1.62, -1.32), (1.42, -1.80), (1.22, -2.30), (1.05, -2.82), (.93, -3.40)],
    hind=[(.40, 1.86, .02), (.55, 1.14, .38), (.53, .50, -.04), (.54, .15, .12), (.55, .05, .42)], fore=[(.50, 1.46, 1.88), (.66, .96, 1.62), (.60, .42, 1.84), (.61, .14, 1.93), (.62, .05, 2.17)],
    trunk=[(.92, -3.42, .012, .02, .02, 2, 2, 0), (.95, -3.2, .04, .05, .05, 2, 2, 0), (1.05, -2.8, .085, .10, .11, 2, 2, 0), (1.21, -2.3, .14, .16, .19, 2, 2, 0), (1.41, -1.8, .21, .23, .29, 2, 2, 0), (1.62, -1.3, .31, .32, .42, 2, 2, 0), (1.80, -.85, .44, .40, .58, 2, 2, 0), (1.94, -.4, .60, .43, .74, 2, 2, 0), (2.0, .1, .77, .46, .90, 2, 2.05, -.05), (2.02, .6, .91, .47, 1.03, 2, 2.15, -.12), (1.99, 1.05, .94, .47, 1.05, 2, 2.15, -.12), (1.94, 1.45, .86, .47, .97, 2, 2.1, -.08), (1.89, 1.80, .70, .46, .82, 2, 2, 0), (1.86, 2.1, .50, .40, .62, 2, 2, 0), (1.86, 2.35, .20, .2, .3, 2, 2, 0)],
    neckloft=[(1.90, 1.45, .55, .45, .62, 2, 2), (1.88, 1.80, .56, .46, .64, 2, 2), (1.86, 2.1, .48, .40, .55, 2, 2), (1.86, 2.36, .40, .34, .45, 2, 2), (1.87, 2.60, .33, .27, .36, 2, 2), (1.88, 2.78, .20, .18, .22, 2, 2)],
    hr=dict(top=.60, knee=.215, calf=.265, ankle=.178, ball=.215), fr=dict(top=.44, knee=.178, calf=.205, ankle=.142, ball=.175), hind_toes=[(-32, .24, .078), (-8, .29, .084), (16, .28, .082), (42, .22, .072)], fore_toes=[(-34, .20, .070), (0, .24, .078), (32, .20, .070)], claw_kind='hoof', cuts=(-1.7, -.35, 1.45),
    lip=[(-.2, -.02), (.1, -.10), (.4, -.155), (.7, -.175), (1.0, -.165), (1.2, -.185), (1.34, -.235), (1.45, -.27)], dor=[(-.2, .22), (0, .29), (.2, .32), (.4, .325), (.6, .30), (.8, .275), (1.0, .235), (1.15, .165), (1.27, .065), (1.35, -.02), (1.41, -.11), (1.452, -.23)],
    wid=[(-.2, .22), (0, .325), (.2, .345), (.4, .295), (.6, .238), (.8, .205), (1.0, .180), (1.15, .140), (1.27, .105), (1.35, .080), (1.41, .055), (1.456, .012)], chin=[(-.1, -.30), (0, -.38), (.2, -.45), (.5, -.44), (.8, -.42), (1.0, -.41), (1.15, -.40), (1.27, -.385), (1.34, -.355), (1.395, -.29)],
    teeth=dict(up=(11, .50, .94, .045, .015, .05, .035), lo=(11, .50, .92, .042, .014, .05, .035), blunt=.5), feat=900, feat_r=(.032, .060), scale=.0215, head_scale=.0145, row=.7, headdens=1.7, dens={'frill_L': 1.35, 'frill_R': 1.35, 'frillback_L': .8, 'frillback_R': .8, 'horn_L': 1.5, 'horn_R': 1.5, 'hornin_L': 1.2, 'hornin_R': 1.2},
    pal=dict(back=(.066, .052, .037), side=(.118, .092, .062), belly=(.200, .168, .120), dark=(.031, .025, .020), warm=(.130, .070, .034), ash=(.110, .103, .086), head=(.112, .080, .052), beak=(.062, .050, .037), bands=.6, mask=.45), parts=dict(iris_in=(.16, .075, .02), iris_out=(.05, .02, .008), sclera=(.045, .032, .024), pupil_slit=1., pupil_r=.18, tooth=(.36, .30, .20), claw=(.055, .044, .033), claw_tip=(.115, .092, .064)),
    head_extra=head_extra, keratin=keratin, label_extra=label_extra, wrinkle_extra=wrinkle_extra, scale_extra=scale_extra, pattern=pattern, paint_extra=paint_extra, spec=dict(length=7.5, hipHeight=2.3, shoulderHeight=2.1, mass=7000, biped=False, walkSpeed=1.4, trotSpeed=3.6, runSpeed=8.6, turnRate=.8, bodyRadius=1.05))
b.export(globals())
