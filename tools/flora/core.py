"""Shared geometry kit: vectors, noise, mesh buffers, tubes, cards, GLB writer. y up, metres."""
import numpy as np, json, struct, os
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, 'assets', 'flora')
UP = np.array([0., 1., 0.])
def nrm(v, axis=-1): v = np.asarray(v, float); return v / np.maximum(np.linalg.norm(v, axis=axis, keepdims=True), 1e-9)
def lerp(a, b, t): return a + (b - a) * t
def smooth(a, b, x): t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def rotv(v, axis, ang):
    """rotate vectors v (…,3) about unit axis (…,3) by ang"""
    v = np.asarray(v, float); axis = np.broadcast_to(nrm(axis), v.shape); c = np.cos(ang)[..., None] if np.ndim(ang) else np.cos(ang); s = np.sin(ang)[..., None] if np.ndim(ang) else np.sin(ang)
    return v * c + np.cross(axis, v) * s + axis * (np.sum(axis * v, -1, keepdims=True)) * (1 - c)
def perp(d, ref=None):
    d = nrm(d); r = np.broadcast_to(UP if ref is None else ref, d.shape).copy(); bad = np.abs(np.sum(d * r, -1)) > .97; r[bad] = [1., 0, .1]; return nrm(np.cross(d, r))
def rand_dir(rng, n): v = rng.normal(size=(n, 3)); return nrm(v)
def noise1(x, seed=0):
    """smooth value noise, -1..1, vectorised"""
    x = np.asarray(x, float) + seed * 37.17; i = np.floor(x); f = x - i; f = f * f * (3 - 2 * f)
    h = lambda k: np.modf(np.abs(np.sin(k * 127.1 + 311.7) * 43758.5453))[0] * 2 - 1
    return h(i) * (1 - f) + h(i + 1) * f
def noise3(p, seed=0):
    p = np.asarray(p, float) + seed * 17.31; i = np.floor(p); f = p - i; f = f * f * (3 - 2 * f); s = 0
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                q = i + [dx, dy, dz]; h = np.modf(np.abs(np.sin(q[..., 0] * 127.1 + q[..., 1] * 311.7 + q[..., 2] * 74.7) * 43758.5453))[0]
                s = s + h * (f[..., 0] if dx else 1 - f[..., 0]) * (f[..., 1] if dy else 1 - f[..., 1]) * (f[..., 2] if dz else 1 - f[..., 2])
    return s * 2 - 1

class Mesh:
    """triangle soup buffers. C = (flex, phase, ao, leaf), M = (moss, dead) stored as uv1"""
    def __init__(s): s.p, s.n, s.u, s.c, s.m, s.f, s.nv = [], [], [], [], [], [], 0
    def add(s, P, N, U, C, F, M=None):
        P = np.asarray(P, np.float32).reshape(-1, 3); k = len(P); s.p.append(P); s.n.append(np.asarray(N, np.float32).reshape(-1, 3)); s.u.append(np.asarray(U, np.float32).reshape(-1, 2)); C = np.asarray(C, np.float32); s.c.append(np.broadcast_to(C, (k, 4)).copy() if C.ndim == 1 else C)
        M = np.zeros((k, 2), np.float32) if M is None else np.asarray(M, np.float32); s.m.append(np.broadcast_to(M, (k, 2)).copy() if M.ndim == 1 else M); s.f.append(np.asarray(F, np.int64).reshape(-1, 3) + s.nv); s.nv += k; return s
    def arrays(s):
        if not s.p: return None
        return [np.concatenate(x) for x in (s.p, s.n, s.u, s.c, s.m, s.f)]
    def set(s, A): s.p, s.n, s.u, s.c, s.m, s.f = [[a] for a in A]; s.nv = len(A[0])
    @property
    def tris(s): return int(sum(len(f) for f in s.f))
    def merge(s, o):
        A = o.arrays()
        if A: s.add(*A[:4], A[5], A[4])
        return s
    def xform(s, R=np.eye(3), t=(0, 0, 0), k=1.):
        """rotate/scale/translate in place"""
        s.p = [np.asarray(p @ np.asarray(R).T * k + np.asarray(t), np.float32) for p in s.p]; s.n = [np.asarray(n @ np.asarray(R).T, np.float32) for n in s.n]; return s

def vnormals(P, F):
    """smooth normals, welding coincident vertices"""
    P = np.asarray(P, float); fn = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]]); _, inv = np.unique(np.round(P * 2000).astype(np.int64), axis=0, return_inverse=True); inv = inv.ravel()
    A = np.zeros((inv.max() + 1, 3))
    for k in range(3): np.add.at(A, inv[F[:, k]], fn)
    return nrm(A[inv])
def frames(path):
    """parallel transport frames: tangent, side, up' per point"""
    path = np.asarray(path, float); T = np.gradient(path, axis=0) if len(path) > 2 else np.repeat(path[1:2] - path[:1], len(path), 0); T = nrm(T); S = np.zeros_like(T); S[0] = perp(T[:1])[0]
    for i in range(1, len(T)): v = S[i - 1] - T[i] * np.dot(S[i - 1], T[i]); S[i] = v / max(np.linalg.norm(v), 1e-9)
    return T, S, np.cross(T, S)
def tube(m, path, rad, sides, tile=1., flex=(0, 0), phase=0., ao=1., moss=0., dead=0., vphase=0., cap=False, reps=None, rfun=None, twist=0.):
    """swept tube. tile = metres covered by one texture repeat. rfun(theta, i)-> radius multiplier. returns nothing"""
    path = np.asarray(path, float); n = len(path); rad = np.broadcast_to(np.asarray(rad, float), (n,)).copy(); T, S, B = frames(path); th = np.linspace(0, 2 * np.pi, sides + 1); c, s = np.cos(th), np.sin(th)
    if twist: th2 = th[None] + twist * np.linspace(0, 1, n)[:, None]; c, s = np.cos(th2), np.sin(th2)
    else: c, s = np.repeat(c[None], n, 0), np.repeat(s[None], n, 0)
    R = np.repeat(rad[:, None], sides + 1, 1)
    if rfun is not None: R = R * np.stack([rfun(th, i) for i in range(n)]); R[:, -1] = R[:, 0]
    D = c[..., None] * S[:, None] + s[..., None] * B[:, None]; P = path[:, None] + D * R[..., None]
    seg = np.r_[0, np.linalg.norm(np.diff(path, axis=0), axis=1)]
    if reps is None: reps = max(1, round(2 * np.pi * rad[:max(1, n // 3)].mean() / tile))
    loc = np.maximum(2 * np.pi * rad / reps, tile * .3); v = np.cumsum(seg / loc) + vphase; U = np.stack([np.repeat((th / (2 * np.pi) * reps)[None], n, 0), np.repeat(v[:, None], sides + 1, 1)], -1)
    i = np.arange(n - 1)[:, None]; j = np.arange(sides)[None]; a = i * (sides + 1) + j; F = np.stack([np.stack([a, a + sides + 1, a + 1], -1), np.stack([a + 1, a + sides + 1, a + sides + 2], -1)], 2).reshape(-1, 3)
    P2 = P.reshape(-1, 3); fl = np.repeat(np.linspace(flex[0], flex[1], n)[:, None] if np.ndim(flex) and len(flex) == 2 else np.asarray(flex, float)[:, None], sides + 1, 1).ravel()
    N = vnormals(P2, F) if (rfun is not None) else nrm(D - T[:, None] * np.gradient(rad, np.maximum(np.cumsum(seg), np.arange(n) * 1e-6))[:, None, None] if n > 1 else D).reshape(-1, 3)
    if np.sum(np.cross(P2[F[0, 1]] - P2[F[0, 0]], P2[F[0, 2]] - P2[F[0, 0]]) * N[F[0, 0]]) < 0: F = F[:, ::-1]
    if rfun is not None and np.mean(np.sum(N * D.reshape(-1, 3), -1)) < 0: N = -N; F = F[:, ::-1]  # flip the triangles too, or the wall is back-facing
    g = lambda x: np.broadcast_to(np.asarray(x, float).reshape(-1, 1) if np.ndim(x) == 1 else np.asarray(x, float), (n, sides + 1)).ravel()
    C = np.stack([fl, np.full(len(P2), phase), g(ao), np.zeros(len(P2))], -1); M = np.stack([g(moss), g(dead)], -1); m.add(P2, N, U.reshape(-1, 2), C, F, M)
    if cap:
        k = sides; cc = path[-1] + T[-1] * rad[-1] * .25; ring = P[-1]; PP = np.vstack([ring, cc[None]]); FF = np.array([[a, a + 1, k + 1] for a in range(k)]); fn = np.cross(PP[1] - PP[0], cc - PP[0]);
        if np.dot(fn, T[-1]) < 0: FF = FF[:, ::-1]
        UU = np.vstack([np.stack([c[-1], s[-1]], -1) * rad[-1] / tile + .5, [[.5, .5]]]); m.add(PP, np.repeat(nrm(T[-1:]), k + 2, 0), UU, [fl[-1], phase, float(np.ravel(ao)[-1]), 0], FF, [float(np.ravel(moss)[-1]), max(.8, float(np.ravel(dead)[-1]))])
def stitch(A, B, ia, ib):
    """triangulate between closed rings of different vertex counts (both sorted by angle, first vertex duplicated at end)"""
    F = []; i = j = 0; na, nb = A - 1, B - 1
    while i < na or j < nb:
        if j >= nb or (i < na and (i + 1) / na <= (j + 1) / nb): F.append([ia + i, ib + j, ia + i + 1]); i += 1
        else: F.append([ia + i, ib + j, ib + j + 1]); j += 1
    return np.array(F)
def bezier(p0, p1, p2, n): t = np.linspace(0, 1, n)[:, None]; return (1 - t) ** 2 * np.asarray(p0) + 2 * t * (1 - t) * np.asarray(p1) + t * t * np.asarray(p2)
def catmull(P, n):
    P = np.asarray(P, float); Q = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]]); t = np.linspace(0, len(P) - 1 - 1e-9, n); i = t.astype(int); f = (t - i)[:, None]; a, b, c, d = Q[i], Q[i + 1], Q[i + 2], Q[i + 3]
    return .5 * (2 * b + (c - a) * f + (2 * a - 5 * b + 4 * c - d) * f ** 2 + (3 * b - a - 3 * c + d) * f ** 3)

# ---------------------------------------------------------------- GLB
def write_glb(path, nodes, extras=None):
    """nodes: {name: {'bark':Mesh|None,'leaf':Mesh|None}}. Materials carry no textures (shared atlases, see flora.json)."""
    J = {'asset': {'version': '2.0', 'generator': 'tools/flora'}, 'scene': 0, 'scenes': [{'nodes': []}], 'nodes': [], 'meshes': [], 'accessors': [], 'bufferViews': [], 'buffers': [], 'extras': extras or {},
         'materials': [{'name': 'bark', 'pbrMetallicRoughness': {'baseColorFactor': [.18, .15, .12, 1], 'metallicFactor': 0, 'roughnessFactor': .9}}, {'name': 'leaf', 'doubleSided': True, 'alphaMode': 'MASK', 'alphaCutoff': .4, 'pbrMetallicRoughness': {'baseColorFactor': [.07, .1, .035, 1], 'metallicFactor': 0, 'roughnessFactor': .6}}]}
    B = bytearray()
    def acc(a, typ, ct, target, norm=False, mm=False):
        while len(B) % 4: B.append(0)
        J['bufferViews'].append({'buffer': 0, 'byteOffset': len(B), 'byteLength': a.nbytes, 'target': target}); B.extend(a.tobytes()); d = {'bufferView': len(J['bufferViews']) - 1, 'componentType': ct, 'count': len(a), 'type': typ}
        if norm: d['normalized'] = True
        if mm: d['min'] = a.min(0).tolist(); d['max'] = a.max(0).tolist()
        J['accessors'].append(d); return len(J['accessors']) - 1
    for name, parts in nodes.items():
        pr = []
        for mi, k in enumerate(('bark', 'leaf')):
            m = parts.get(k); A = m.arrays() if m is not None else None
            if A is None: continue
            P, N, Uv, C, M, F = A; used = np.unique(F); mp = np.full(len(P), -1, np.int64); mp[used] = np.arange(len(used)); P, N, Uv, C, M = P[used], N[used], Uv[used], C[used], M[used]; F = mp[F]
            at = {'POSITION': acc(P.astype('<f4'), 'VEC3', 5126, 34962, mm=True), 'NORMAL': acc(nrm(N).astype('<f4'), 'VEC3', 5126, 34962), 'TEXCOORD_0': acc(Uv.astype('<f4'), 'VEC2', 5126, 34962), 'COLOR_0': acc(np.round(np.clip(C, 0, 1) * 255).astype(np.uint8), 'VEC4', 5121, 34962, True)}
            if k == 'bark': at['TEXCOORD_1'] = acc(M.astype('<f4'), 'VEC2', 5126, 34962)
            idx = F.ravel(); ia = acc(idx.astype('<u2') if len(P) < 65535 else idx.astype('<u4'), 'SCALAR', 5123 if len(P) < 65535 else 5125, 34963); pr.append({'attributes': at, 'indices': ia, 'material': mi, 'mode': 4})
        J['meshes'].append({'name': name, 'primitives': pr}); J['nodes'].append({'name': name, 'mesh': len(J['meshes']) - 1}); J['scenes'][0]['nodes'].append(len(J['nodes']) - 1)
    while len(B) % 4: B.append(0)
    J['buffers'] = [{'byteLength': len(B)}]; js = json.dumps(J, separators=(',', ':')).encode(); js += b' ' * (-len(js) % 4)
    with open(path, 'wb') as f: f.write(struct.pack('<III', 0x46546C67, 2, 12 + 8 + len(js) + 8 + len(B)) + struct.pack('<II', len(js), 0x4E4F534A) + js + struct.pack('<II', len(B), 0x004E4942) + bytes(B))
def read_glb(path):
    """minimal reader for our own files -> {node:{mat:(P,N,U,C,F)}}"""
    d = open(path, 'rb').read(); n = struct.unpack('<I', d[12:16])[0]; J = json.loads(d[20:20 + n]); b = d[20 + n + 8:]; ty = {5126: '<f4', 5121: np.uint8, 5123: '<u2', 5125: '<u4'}; cn = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}
    def g(i): a = J['accessors'][i]; v = J['bufferViews'][a['bufferView']]; x = np.frombuffer(b, ty[a['componentType']], a['count'] * cn[a['type']], v['byteOffset']); return x.reshape(-1, cn[a['type']]) if cn[a['type']] > 1 else x
    out = {}
    for nd in J['nodes']:
        o = out[nd['name']] = {}
        for p in J['meshes'][nd['mesh']]['primitives']: at = p['attributes']; o[J['materials'][p['material']]['name']] = (g(at['POSITION']), g(at['NORMAL']), g(at['TEXCOORD_0']), g(at['COLOR_0']) / 255., g(p['indices']).reshape(-1, 3).astype(np.int64))
    return out
