"""Single source of truth for the survivor's skeleton. Run with the venv python to (re)write assets/human/skeleton.json.
Model space: +x = character's left, +y up, +z forward, metres, feet on y=0, 1.74 m tall (7.5 heads). Rest = A-pose (arms 40 deg from vertical).
Every joint has an IDENTITY rest rotation (its axes are the model axes); bones are pure offsets. That keeps the JS animation readable."""
import json, os, math
import numpy as np
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
V = lambda *a: np.array(a, float)
nz = lambda v: v / np.linalg.norm(v)
J = []           # (name, parent, pos)
def j(name, parent, p): J.append((name, parent, np.array(p, float))); return J[-1][2]
j('root', None, (0, 0, 0)); j('hips', 'root', (0, .955, -.005)); j('spine1', 'hips', (0, 1.045, -.012)); j('spine2', 'spine1', (0, 1.165, -.016)); j('spine3', 'spine2', (0, 1.295, -.026))
j('neck', 'spine3', (0, 1.462, -.03)); j('head', 'neck', (0, 1.553, -.004)); j('jaw', 'head', (0, 1.572, .022))
ARM = 40 * math.pi / 180; UP, FO = .288, .254
hand = {}
for s, S in ((1, 'L'), (-1, 'R')):
    m = V(s, 1, 1)
    j('eye_' + S, 'head', V(.0318, 1.6285, .0745) * m)
    j('clavicle_' + S, 'spine3', V(.022, 1.428, .022) * m); sh = j('upperarm_' + S, 'clavicle_' + S, V(.178, 1.416, -.022) * m)
    a = V(math.sin(ARM), -math.cos(ARM), 0); f = nz(a + V(0, 0, .15)); n = V(-math.cos(ARM), -math.sin(ARM), 0); t = nz(V(0, 0, 1) - f * f[2])
    el = j('forearm_' + S, 'upperarm_' + S, sh + a * UP * m); j('forearmtwist_' + S, 'forearm_' + S, el + f * FO * .55 * m); wr = j('hand_' + S, 'forearm_' + S, el + f * FO * m)
    H = lambda u, th, pn: wr + (f * u + t * th + n * pn) * m
    hand[S] = dict(wrist=wr.tolist(), u=(f * m).tolist(), t=(t * m).tolist(), n=(n * m).tolist())
    j('handSocket_' + S, 'hand_' + S, H(.078, .004, .026))
    for nm, base, ln, side, curl in (('index', (.088, .025, -.003), (.043, .026, .022), .07, (10, 16, 10)), ('middle', (.091, .003, -.005), (.047, .030, .023), .01, (13, 18, 11)), ('ring', (.085, -.018, -.003), (.043, .028, .023), -.06, (16, 20, 12)), ('pinky', (.075, -.037, .002), (.034, .021, .020), -.14, (18, 21, 13))):
        p = V(*base); c = 0; par = 'hand_' + S
        for k in range(3):
            j(f'{nm}{k+1}_{S}', par, H(*p)); par = f'{nm}{k+1}_{S}'; c += math.radians(curl[k]); d = nz(V(math.cos(c), side * math.cos(c), math.sin(c))); p = p + d * ln[k]
        j(f'{nm}4_{S}', par, H(*p))        # tip (no weights)
    p = V(.016, .024, .012); par = 'hand_' + S
    for k, (d, ln) in enumerate((((.70, .60, .30), .046), ((.86, .40, .22), .034), ((.93, .24, .20), .028))):
        j(f'thumb{k+1}_{S}', par, H(*p)); par = f'thumb{k+1}_{S}'; p = p + nz(V(*d)) * ln
    j(f'thumb4_{S}', par, H(*p))
for s, S in ((1, 'L'), (-1, 'R')):
    m = V(s, 1, 1); j('thigh_' + S, 'hips', V(.090, .925, -.002) * m); j('shin_' + S, 'thigh_' + S, V(.099, .500, .012) * m); j('foot_' + S, 'shin_' + S, V(.104, .084, -.022) * m); j('toe_' + S, 'foot_' + S, V(.116, .026, .108) * m); j('toeEnd_' + S, 'toe_' + S, V(.121, .02, .182) * m)
j('backSocket', 'spine3', (-.02, 1.36, -.19))
# secondary motion (spring) bones
j('hairB1', 'head', (0, 1.60, -.095)); j('hairB2', 'hairB1', (0, 1.50, -.125)); j('hairB3', 'hairB2', (0, 1.38, -.155)); j('hairB4', 'hairB3', (0, 1.25, -.165))
for s, S in ((1, 'L'), (-1, 'R')):
    j('hair1_' + S, 'head', (s * .080, 1.60, .0)); j('hair2_' + S, 'hair1_' + S, (s * .092, 1.49, .035)); j('hair3_' + S, 'hair2_' + S, (s * .098, 1.375, .085)); j('hair4_' + S, 'hair3_' + S, (s * .095, 1.25, .115))
    j('mantle1_' + S, 'spine3', (s * .15, 1.46, -.03)); j('mantle2_' + S, 'mantle1_' + S, (s * .245, 1.33, -.03))
    j('skirtS1_' + S, 'hips', (s * .165, .95, 0)); j('skirtS2_' + S, 'skirtS1_' + S, (s * .195, .80, 0))
    j('pouch_' + S, 'hips', (s * .165, .985, .055))
j('mantleB1', 'spine3', (0, 1.42, -.12)); j('mantleB2', 'mantleB1', (0, 1.25, -.165)); j('mantleB3', 'mantleB2', (0, 1.10, -.175))
j('skirtF1', 'hips', (0, .95, .115)); j('skirtF2', 'skirtF1', (0, .80, .135)); j('skirtB1', 'hips', (0, .95, -.115)); j('skirtB2', 'skirtB1', (0, .80, -.145))
j('necklace', 'spine3', (0, 1.40, .10))
NAMES = [a[0] for a in J]; PARENT = [NAMES.index(a[1]) if a[1] else -1 for a in J]; POS = np.array([a[2] for a in J]); IDX = {n: i for i, n in enumerate(NAMES)}
P = {a[0]: a[2] for a in J}; HAND = hand; HEIGHT = 1.74
if __name__ == '__main__':
    os.makedirs(f'{ROOT}/assets/human', exist_ok=True)
    json.dump(dict(height=HEIGHT, joints=[dict(n=n, p=p, x=[round(float(v), 5) for v in q]) for n, p, q in zip(NAMES, PARENT, POS)], hand=hand), open(f'{ROOT}/assets/human/skeleton.json', 'w'), separators=(',', ':')); print(len(J), 'joints')
