"""numpy only: read/write survivor.glb. `extract` recovers low_<atlas>_<lod>.npz (V,T,uv,part) from assets/human/orig/survivor.glb, so the body can be edited without the unwrap step."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, json, struct
CT = {5126: np.float32, 5121: np.uint8, 5123: np.uint16, 5125: np.uint32}; NC = dict(SCALAR=1, VEC2=2, VEC3=3, VEC4=4, MAT4=16)
def read(path):
    b = open(path, 'rb').read(); n = struct.unpack('<I', b[12:16])[0]; js = json.loads(b[20:20+n]); B = b[28+n:]; out = {}
    def acc(i): a = js['accessors'][i]; v = js['bufferViews'][a['bufferView']]; c = NC[a['type']]; return np.frombuffer(B, CT[a['componentType']], a['count']*c, v.get('byteOffset', 0)+a.get('byteOffset', 0)).reshape(-1, c).copy()
    for m in js['meshes']: p = m['primitives'][0]; out[m['name']] = dict({k: acc(i) for k, i in p['attributes'].items()}, index=acc(p['indices']).reshape(-1, 3).astype(int))
    return out
def weld(V, T, dec=6): _, f, inv = np.unique(np.round(V, dec), axis=0, return_index=True, return_inverse=True); return V[f], inv.ravel()[T]
def comps(n, T):
    from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
    e = np.concatenate([T[:, [0, 1]], T[:, [1, 2]]]); return connected_components(coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(n, n)), directed=False)[1]
if __name__ == '__main__':
    import human_parts as HP; from human_sdf import evs
    ROOT = HP.ROOT; G = read(f'{ROOT}/assets/human/orig/survivor.glb'); SETS = dict(skin=['head', 'arms', 'eyes'], cloth=['tunic', 'mantle', 'legs', 'boots', 'belt', 'necklace', 'bracer', 'hair'])
    for st, parts in SETS.items():
        tp = [HP.PARTS[p][0]().arr() for p in parts]
        for lod in (0, 1):
            m = G[f'{st}_lod{lod}']; V, T = weld(m['POSITION'].astype(float), m['index']); uv = m['TEXCOORD_0'][m['index']].astype(float); uv[..., 1] = 1-uv[..., 1]; C = comps(len(V), T); D = np.stack([np.abs(evs(t, V)) for t in tp], 1); part = np.zeros(len(T), np.int32); ct = C[T[:, 0]]
            for c in np.unique(ct): k = ct == c; part[k] = np.argmin(np.median(D[np.unique(T[k])], 0))
            ok = (T[:, 0] != T[:, 1]) & (T[:, 1] != T[:, 2]) & (T[:, 0] != T[:, 2]); np.savez(f'{HP.OUT}/low_{st}_{lod}.npz', V=V, T=T[ok], uv=uv[ok], part=part[ok]); print(st, lod, len(V), len(T), len(np.unique(ct)), {p: int((part[ok] == i).sum()) for i, p in enumerate(parts)}, flush=True)
