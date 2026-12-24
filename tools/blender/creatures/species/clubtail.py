"""CLUBTAIL: 6.5 m armoured tank, hip 1.5 m. Very wide and low, ochre hide crossed by rust bands, rows of cream keeled armour, flank spikes and a bone-pale tail club."""
from species.base import *
ROWS = ((11, .92, 1.), (34, 1., 1.05), (58, .96, .95))
def armour(b):
    o = []; f = b.f
    for r, (an, off, sc) in enumerate(ROWS):
        for i, z in enumerate(np.arange(1.86-.10*(r % 2), -1.9, -.285)):
            if r == 2 and z < -1.3: continue
            w = float(b.prof(z*f)[1])/f; s = sc*lerp(.42, 1., sstep(.12, .85, w)); p = b.at(z*f, an, .985); n = nrm(b.at(z*f, an, 1.05)-b.at(z*f, an, .95)); o.append((p, n, .125*s*f, .070*s*f))
    return o
def spikes(b):
    o = []; f = b.f
    for i, z in enumerate(np.linspace(1.82, -1.55, 13)):
        w = float(b.prof(z*f)[1])/f; L = (.34 if i < 3 else .27)*lerp(.45, 1, sstep(.15, .8, w)); p = b.at(z*f, 84, .93); d = nrm(A(1, .16, .30 if i < 2 else -.42)); o.append((p, d, L*f, .105*f*lerp(.5, 1, sstep(.15, .8, w))))
    return o
def extra(b, s, o):
    m = dict(mirror=True, tag='axial'); f = b.f
    for p, n, r, h in b.ARM: s.ell(p, (r*.82, h, r*1.12), axis=n, up=(0, 0, 1), k=.035, **m)
    for p, d, L, r in b.SPK: s.muscle([p-d*.05, p+d*L*.35, p+d*L*.72+A(0, .02, 0), p+d*L+A(0, .05, 0)], [(0, r*1.15), (.35, r*.85), (.75, r*.40), (1, r*.08)], .62, (0, 1, 0), k=.05, spindle=False, **m)
    c = b.tail[-1]; s.ell(c+A(.21, 0, .16)*f, (.20*f, .125*f, .27*f), k=.05, **m); s.ell(c+A(0, .02, .02)*f, (.17*f, .13*f, .20*f), k=.05, tag='axial'); s.ell(c+A(.08, .06, .38)*f, (.12*f, .09*f, .14*f), k=.06, **m)
def head_extra(b, o, U, D):
    m = dict(mirror=True); o.muscle([(.34, .13, .10), (.47, .17, -.04), (.57, .20, -.22)], [(0, .12), (.5, .085), (1, .015)], .75, (0, 1, 0), k=.05, spindle=False, **U, **m); o.muscle([(.36, -.10, .20), (.49, -.16, .10), (.58, -.20, -.03)], [(0, .11), (.5, .08), (1, .015)], .75, (0, 1, 0), k=.05, spindle=False, **U, **m)
    for x, z, r in ((.0, .72, .12), (.17, .60, .11), (.0, .44, .13), (.17, .32, .10), (0, .16, .12), (.14, .90, .09)): o.ell((x, float(b.DOR(z))-.03, z), (r, .045, r*.95), k=.02, **U, **(m if x else {}))
def armm(b, P):
    a = P*np.where(P[:, :1] > 0, 1, M3); m = np.zeros(len(P))
    for p, n, r, h in b.ARM: d = np.linalg.norm(a-p, axis=1); m = np.maximum(m, sstep(1.12, .92, d/r))
    for p, d, L, r in b.SPK: v = a-p; t = np.clip(v@d, 0, L); e = np.linalg.norm(v-t[:, None]*d, axis=1); m = np.maximum(m, sstep(r*1.25, r*.95, e)*sstep(.02, .10, v@d/L))
    return np.maximum(m, sstep(-2.88, -2.96, P[:, 2]/b.f+.02*N3(P, 5, 2, 3)))
def keratin(b, q, P): n = N3(P, 9, 2, 4)*.02; return np.maximum(sstep(1.10, 1.16, q[:, 2]+n)*(np.abs(q[:, 0]) < .4)*(q[:, 2] < 1.7)*(np.abs(q[:, 1]+.15) < .7), .5*armm(b, P)*(q[:, 2] < -.2))
def scale_extra(b, P, N, q, r, asp, am): m = armm(b, P); return lerp(r, .034, m), lerp(asp, 1., m), lerp(am, .35, m)
def pattern(b, T): P = T['P']; z = P[:, 2]/b.f; return sstep(.0, .35, np.sin(z*2*np.pi/.57+.8*T['n1'])+.5*T['n2'])*sstep(-.55, .0, T['up']+.2*T['n1'])*(1-T['hd'])
def paint_extra(b, T, base, mix):
    P, q, n2, n3 = T['P'], T['q'], T['n2'], T['n3']; T['arm'] = m = armm(b, P); hd = T['hd']; a = q*np.where(q[:, :1] > 0, 1, M3); hn = hd*sstep(.40, .47, a[:, 0]); top = hd*sstep(.0, .5, T['up'])*sstep(1.1, 1.0, q[:, 2]); return mix(base, np.array((.50, .40, .22)), np.maximum(hn, top*sstep(-.3, .3, n2)*.8))
class CT(Beast):
    def paint(b, T): c, r, t = Beast.paint(b, T); k = T['arm']*(1-T['hd']); n = T['n3']; ao = np.clip(T['ao'], 0, 1); col = (.62+.38*ao)*(1+.22*n+.10*T['n2']); return c*(1-k[:, None]*.92)+np.outer(col*k*.92, (.53, .455, .30)), lerp(r, .62, k), t
b = CT(ID='clubtail', SCALE=.54, headlen=.58, PITCH=17, OPEN=13, WALL=1., eye=(.372, .125, .50), eye_r=.042, eye_dir=(.93, .10, .33), nostril=(.175, .02, 1.22), nostril_r=.040, lips=False, corner=.62, brow=.036, HEADWARP=1.9, limb_k=2.6, VOX=.0195, FACES=14000, LOD=(5000, 1350), row=0, ribs=0,
    spine=[(1.30, -.05), (1.33, .45), (1.32, .92), (1.28, 1.35), (1.20, 1.74)], neck=[(1.20, 1.74), (1.11, 2.08), (1.05, 2.34), (1.03, 2.58)], tail=[(1.24, -.48), (1.13, -1.00), (1.05, -1.50), (1.01, -2.00), (.99, -2.52), (.98, -2.98), (.97, -3.28)],
    hind=[(.56, 1.20, 0), (.68, .78, .24), (.66, .36, -.03), (.66, .11, .08), (.67, .04, .34)], fore=[(.60, 1.00, 1.62), (.78, .64, 1.40), (.70, .30, 1.56), (.70, .095, 1.62), (.71, .04, 1.82)],
    trunk=[(.97, -3.44, .03, .03, .03, 2, 2, 0), (.97, -3.2, .10, .08, .08, 2, 2, 0), (.985, -2.6, .108, .095, .10, 2, 2, 0), (1.0, -2.1, .145, .125, .145, 2, 2, 0), (1.05, -1.6, .220, .180, .220, 2, 2, 0), (1.13, -1.1, .360, .260, .330, 2, 2, 0), (1.22, -.6, .590, .360, .480, 2, 2, 0), (1.28, -.05, .870, .430, .660, 2.1, 2.1, -.05), (1.32, .55, 1.03, .455, .770, 2.15, 2.2, -.1), (1.31, 1.10, 1.02, .450, .750, 2.15, 2.2, -.1), (1.24, 1.60, .830, .410, .630, 2, 2.1, 0), (1.15, 1.98, .540, .330, .440, 2, 2, 0), (1.09, 2.20, .22, .18, .22, 2, 2, 0)],
    neckloft=[(1.23, 1.52, .72, .40, .56, 2, 2), (1.14, 1.88, .56, .34, .45, 2, 2), (1.08, 2.14, .44, .29, .37, 2, 2), (1.05, 2.38, .345, .24, .30, 2, 2), (1.04, 2.54, .27, .20, .24, 2, 2), (1.04, 2.66, .14, .11, .13, 2, 2)],
    hr=dict(top=.34, knee=.165, calf=.175, ankle=.130, ball=.150), fr=dict(top=.255, knee=.140, calf=.150, ankle=.110, ball=.128), hind_toes=[(-22, .19, .058), (4, .21, .062), (30, .19, .058)], fore_toes=[(-40, .15, .046), (-13, .18, .050), (13, .18, .050), (40, .15, .046)], claw_kind='hoof', cuts=(-1.7, -.35, 1.45),
    lip=[(-.2, -.02), (.1, -.06), (.4, -.10), (.7, -.11), (1.0, -.105), (1.2, -.12), (1.34, -.15), (1.45, -.17)], dor=[(-.2, .20), (0, .27), (.2, .30), (.4, .30), (.6, .28), (.8, .25), (1.0, .205), (1.15, .155), (1.27, .09), (1.35, .025), (1.41, -.055), (1.452, -.14)], wid=[(-.2, .30), (0, .42), (.2, .455), (.4, .42), (.6, .36), (.8, .315), (1.0, .28), (1.15, .25), (1.27, .21), (1.35, .165), (1.41, .11), (1.456, .02)], chin=[(-.1, -.24), (0, -.30), (.2, -.345), (.5, -.335), (.8, -.31), (1.0, -.295), (1.15, -.285), (1.27, -.27), (1.34, -.245), (1.395, -.20)],
    teeth=dict(up=(10, .58, 1.0, .036, .012, .05, .035), lo=(10, .58, .98, .034, .012, .05, .035), blunt=.5), feat=900, feat_r=(.032, .058), scale=.0205, head_scale=.0135, headdens=1.6,
    pal=dict(back=(.30, .185, .062), side=(.37, .255, .10), belly=(.50, .43, .28), dark=(.125, .045, .020), warm=(.42, .22, .055), ash=(.34, .28, .18), head=(.30, .20, .085), beak=(.090, .068, .046), bands=.85, mask=.6), parts=dict(iris_in=(.50, .22, .03), iris_out=(.20, .07, .01), sclera=(.045, .032, .024), pupil_slit=1., pupil_r=.19, tooth=(.36, .30, .20), claw=(.11, .085, .055), claw_tip=(.22, .175, .115)),
    extra=extra, head_extra=head_extra, keratin=keratin, scale_extra=scale_extra, pattern=pattern, paint_extra=paint_extra, spec=dict(length=6.5, hipHeight=1.5, shoulderHeight=1.35, mass=4800, biped=False, walkSpeed=1.0, trotSpeed=1.9, runSpeed=3.4, turnRate=.75, bodyRadius=1.0))
b.ARM = armour(b); b.SPK = spikes(b); b.export(globals())
