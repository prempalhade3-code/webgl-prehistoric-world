"""numpy only: fits the existing low meshes (low0_*.npz, recovered from the original GLB) to the current sculpt. Face triangles are split where features need them; UV layout is kept."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, human_parts as HP
from human_sdf import *
from scipy.sparse import coo_matrix
D = HP.OUT; A = HP.A; CL = ['tunic','mantle','legs','boots','belt','necklace','bracer','hair']
def target(M): # wanted edge length at a point of the head
    x, y, z = M.T; ax = np.abs(x); h = np.full(len(M), 1.); front = z > .028; h[front & (y > 1.512) & (y < 1.70)] = .0042
    e = np.hypot((ax-.0322)/1.0, (y-1.628)/.75); h[front & (e < .024)] = .0026; rim = np.abs(np.hypot((ax-.0322)/.0155, (y-1.6283)/.0052)-1); h[front & (z > .055) & (rim < .42)] = .00105
    h[(z > .078) & (ax < .021) & (y > 1.582) & (y < 1.612)] = .0021; l = np.hypot(ax/.029, (y-1.5665)/.0115); h[(z > .066) & (l < 1.)] = .0017; return h
def split(V, T, uv, part, pid, it=5):
    V = list(map(tuple, V))
    for _ in range(it):
        P = np.array(V); mk = {}; E = np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]); E = np.unique(np.sort(E[np.tile(part == pid, 3)], 1), axis=0); m = (P[E[:, 0]]+P[E[:, 1]])/2; L = np.linalg.norm(P[E[:, 0]]-P[E[:, 1]], axis=1); hit = L > target(m)*1.35
        if not hit.any(): break
        for (a, b), q in zip(E[hit], m[hit]): mk[(a, b)] = len(V); V.append(tuple(q))
        nT, nU, nP = [], [], []
        for t, u, p in zip(T, uv, part):
            k = [mk.get((min(t[i], t[(i+1)%3]), max(t[i], t[(i+1)%3]))) if p == pid else None for i in range(3)]; c = sum(q is not None for q in k); um = [(u[i]+u[(i+1)%3])/2 for i in range(3)]; out = None
            if c == 0: out = [((t[0], t[1], t[2]), u)]
            elif c == 3: out = [((t[0], k[0], k[2]), (u[0], um[0], um[2])), ((k[0], t[1], k[1]), (um[0], u[1], um[1])), ((k[2], k[1], t[2]), (um[2], um[1], u[2])), ((k[0], k[1], k[2]), um)]
            else:
                r = [i for i in range(3) if k[i] is not None][0] if c == 1 else [i for i in range(3) if k[i] is None][0]; a, b, d = r, (r+1)%3, (r+2)%3
                if c == 1: out = [((t[a], k[a], t[d]), (u[a], um[a], u[d])), ((k[a], t[b], t[d]), (um[a], u[b], u[d]))]
                else: out = [((t[a], t[b], k[b]), (u[a], u[b], um[b])), ((t[a], k[b], k[d]), (u[a], um[b], um[d])), ((k[d], k[b], t[d]), (um[d], um[b], u[d]))]
            for q, w in out: nT.append(q); nU.append(np.array(w)); nP.append(p)
        T, uv, part = np.array(nT), np.array(nU), np.array(nP, np.int32)
    return np.array(V), T, uv, part
def relax(V, T, ids, tape, it=8):
    n = len(V); e = np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]); M = coo_matrix((np.ones(len(e)*2), (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), shape=(n, n)).tocsr(); M.data[:] = 1; dg = np.maximum(np.asarray(M.sum(1)).ravel(), 1)[:, None]
    for _ in range(it): d = ((M@V)/dg-V)[ids]; g = grads(tape, V[ids]); d -= g*(d*g).sum(1)[:, None]; V[ids] = project(tape, V[ids]+d*.45, 10, .03)
    return V
if __name__ == '__main__':
    tp = {p: HP.PARTS[p][0]().arr() for p in ('head', 'tunic', 'mantle', 'hair')}
    for lod in (0, 1):
        z = np.load(f'{D}/low0_skin_{lod}.npz'); V, T, uv, part = z['V'].copy(), z['T'], z['uv'], z['part']; ids = np.unique(T[part == 0]); V[ids] = project(tp['head'], V[ids], 24, .04); V = relax(V, T, ids, tp['head'], 4)
        if lod == 0: V, T, uv, part = split(V, T, uv, part, 0); ids = np.unique(T[part == 0]); V[ids] = project(tp['head'], V[ids], 16, .03); V = relax(V, T, ids, tp['head'], 10)
        
        for k in range(12): # unfold triangles that turned over while the lids and nostrils moved
            F = T[part == 0]; fn = np.cross(V[F[:, 1]]-V[F[:, 0]], V[F[:, 2]]-V[F[:, 0]]); g = grads(tp['head'], V[F].mean(1)); bad = (fn*g).sum(1) < -.2*np.linalg.norm(fn, axis=1); w = np.unique(F[bad])
            if not len(w): break
            w = np.unique(F[np.isin(F, w).any(1)]); V = relax(V, T, w, tp['head'], 6)
        print('folded tris left', int(bad.sum()), V[F[bad]].mean(1).round(3)[:6].tolist()); r = np.abs(evs(tp['head'], V[ids])); print('skin', lod, len(V), len(T), 'off surface >0.3mm', int((r > 3e-4).sum())); np.savez(f'{D}/low_skin_{lod}.npz', V=V, T=T, uv=uv, part=part)
        z = np.load(f'{D}/low0_cloth_{lod}.npz'); V, T, uv, part = z['V'].copy(), z['T'], z['uv'], z['part']; h = part == 7; c = V[T].mean(1); drop = h & (c[:, 2] > .0) & (c[:, 1] < 1.625); T, uv, part = T[~drop], uv[~drop], part[~drop]
        for i, p in ((0, 'tunic'), (1, 'mantle'), (7, 'hair')):
            ids = np.unique(T[part == i]); V[ids] = project(tp[p], V[ids], 40, .09); V = relax(V, T, ids, tp[p], 3); print(p, 'off', int((np.abs(evs(tp[p], V[ids])) > 1e-3).sum()), len(ids))
        ids = np.unique(T[part == 5]); Q = V[ids]; dd = evs(tp['head'], Q); V[ids] = Q+grads(tp['head'], Q)*np.clip(.0042-dd, 0, .02)[:, None] # the cord lies on the neck, not in it
        ids = np.unique(T[part == 7]); Q = V[ids]; H = HP.hairmask(Q); sk = project(tp['head'], Q, 40, .06); nh = grads(tp['head'], sk); up = (Q[:, 1] > 1.58) | (Q[:, 2] > -.05); th = np.clip((H-.003)/.020, 0, 1); f = np.where(up, th, 1.)[:, None]; Q = Q+grads(tp['hair'], Q)*.0022; V[ids] = Q*f+(sk-nh*.004)*(1-f)
        print('cloth', lod, len(np.unique(T)), len(T)); used, inv = np.unique(T, return_inverse=True); np.savez(f'{D}/low_cloth_{lod}.npz', V=V[used], T=inv.reshape(-1, 3), uv=uv, part=part)
