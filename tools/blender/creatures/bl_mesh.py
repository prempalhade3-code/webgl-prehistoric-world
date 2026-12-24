"""Blender side of the kit (run through tools/blend.py):  -- SPECIES retopo | uv | lod
 retopo: .cache/creatures/ID_hi.npz (P,Q in warped space) -> ID_low.npz   uv: ID_seam.npz -> ID_uv.npz   lod: ID_lodin.npz -> ID_lod.npz"""
import bpy, sys, os, time, numpy as np
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))); C = os.path.join(ROOT, '.cache', 'creatures'); ID, STAGE = sys.argv[sys.argv.index('--')+1:][:2]; t0 = time.time()
bpy.ops.wm.read_factory_settings(use_empty=True)
def mesh(P, F):
    me = bpy.data.meshes.new('m'); k = F.shape[1]; me.vertices.add(len(P)); me.vertices.foreach_set('co', np.asarray(P, np.float32).ravel()); me.loops.add(F.size); me.loops.foreach_set('vertex_index', F.astype(np.int32).ravel()); me.polygons.add(len(F)); me.polygons.foreach_set('loop_start', np.arange(len(F), dtype=np.int32)*k); me.update(calc_edges=True)
    o = bpy.data.objects.new('m', me); bpy.context.scene.collection.objects.link(o); bpy.context.view_layer.objects.active = o; o.select_set(True); return o
def get(o):
    me = o.data; P = np.empty(len(me.vertices)*3, np.float32); me.vertices.foreach_get('co', P); n = np.empty(len(me.polygons), np.int32); me.polygons.foreach_get('loop_total', n); s = np.empty(len(me.polygons), np.int32); me.polygons.foreach_get('loop_start', s); v = np.empty(len(me.loops), np.int32); me.loops.foreach_get('vertex_index', v); return P.reshape(-1, 3), n, s, v
def as4(n, s, v):   # polygons -> index array with triangles repeated in the last column
    F = np.empty((len(n), 4), np.int32); F[:, :3] = v[s[:, None]+np.arange(3)]; F[:, 3] = np.where(n > 3, v[np.minimum(s+3, len(v)-1)], F[:, 2]); return F
if STAGE == 'retopo':
    d = np.load(f'{C}/{ID}_hi.npz'); o = mesh(d['P'], d['Q']); target = int(d['faces']); n0 = len(o.data.polygons)
    if int(d['quadriflow']):
        try: r = bpy.ops.object.quadriflow_remesh(mode='FACES', target_faces=target, use_mesh_symmetry=False, use_preserve_sharp=False, use_preserve_boundary=False, smooth_normals=False, seed=3)
        except Exception as e: r = str(e)
        print('quadriflow', r, n0, '->', len(o.data.polygons), f'{time.time()-t0:.1f}s')
    if len(o.data.polygons) > target*1.6:
        m = o.modifiers.new('d', 'DECIMATE'); m.ratio = target*2/(len(o.data.polygons)*2); m.use_collapse_triangulate = True; bpy.ops.object.modifier_apply(modifier='d'); print('decimated ->', len(o.data.polygons), f'{time.time()-t0:.1f}s')
    P, n, s, v = get(o); np.savez(f'{C}/{ID}_low.npz', P=P, F=as4(n, s, v)); print('low', len(P), len(n), 'quads', int((n == 4).sum()))
if STAGE == 'uv':
    d = np.load(f'{C}/{ID}_seam.npz'); F = d['F'].astype(np.int32); Pv = d['P'].astype(np.float64); comp = d['comp']; reg = d['region']; dens = d['density']; o = mesh(Pv, F); me = o.data; assert len(me.polygons) == len(F), 'validate() dropped faces'; me.uv_layers.new(name='uv'); nc = comp.max()+1; bpy.context.scene.tool_settings.use_uv_select_sync = True
    def op(f): bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); f(); bpy.ops.object.mode_set(mode='OBJECT')
    sg = lambda t: ((t[:, 1, 0]-t[:, 0, 0])*(t[:, 2, 1]-t[:, 0, 1])-(t[:, 2, 0]-t[:, 0, 0])*(t[:, 1, 1]-t[:, 0, 1]))/2; best = np.zeros((len(F), 3, 2)); rng = np.random.default_rng(2)
    def solve(Pv, F, comp, methods):
        """unwrap every component, keep the least distorted method per component; returns uv at true scale, score"""
        global o, me
        bpy.data.objects.remove(o); X = Pv[F]; el = np.median(np.linalg.norm(X[:, 1]-X[:, 0], axis=1)); o = mesh(Pv+rng.normal(size=Pv.shape)*el*2e-3, F.astype(np.int32)); me = o.data; assert len(me.polygons) == len(F); me.uv_layers.new(name='uv'); nc = comp.max()+1; a3 = np.linalg.norm(np.cross(X[:, 1]-X[:, 0], X[:, 2]-X[:, 0]), axis=1)/2; acc = lambda v: np.bincount(comp, v, nc); best = None; score = np.full(nc, 1e9)
        for method, kw in methods:
            op(lambda: bpy.ops.uv.unwrap(method=method, fill_holes=True, margin=.001, **kw)); u = np.empty(F.size*2, np.float32); me.uv_layers[0].data.foreach_get('uv', u); u = np.nan_to_num(u.reshape(-1, 3, 2).astype(np.float64)); s_ = sg(u); k = np.sqrt(acc(a3)/np.maximum(acc(np.abs(s_)), 1e-14)); ra = np.log(np.maximum(np.abs(s_)*k[comp]**2, 1e-12)/np.maximum(a3, 1e-12)); flip = np.minimum(acc((s_ > 0)*a3), acc((s_ < 0)*a3))/np.maximum(acc(a3), 1e-12); sc = np.sqrt(acc(np.clip(ra, -4, 4)**2*a3)/np.maximum(acc(a3), 1e-12))+flip*6; sc[acc(np.abs(s_)) < 1e-10] = 1e8; st = (u.max(1)-u.min(1)).max(1)*k[comp]/np.maximum(np.linalg.norm(X-np.roll(X, 1, 1), axis=2).max(1), 1e-9); mx = np.zeros(nc); np.maximum.at(mx, comp, st); sc += np.where(mx > 9, 3, 0); u = u*k[comp][:, None, None]; best = u if best is None else np.where((sc < score)[comp][:, None, None], u, best); score = np.minimum(sc, score)
        return best, score
    M_ = (('MINIMUM_STRETCH', dict(iterations=14)), ('ANGLE_BASED', {}), ('CONFORMAL', {})); idx = np.arange(len(F)); lab = d['label']
    for rnd in range(5):   # islands that will not flatten are sliced across their long axis and tried again
        b_, sc = solve(Pv, F[idx], np.unique(comp[idx], return_inverse=True)[1], M_); cu = np.unique(comp[idx]); best[idx] = b_; full = np.zeros(comp.max()+1); full[cu] = sc; bad = [c for c in cu if full[c] > .75+.45*((comp == c).sum() < 400) and (comp == c).sum() > 120]; score = full if rnd == 0 else np.r_[score, np.zeros(max(0, len(full)-len(score)))]; score[cu] = sc; print('round', rnd, 'median', round(float(np.median(sc)), 3), 'bad', [(int(lab[comp == c][0]), int((comp == c).sum()), round(float(full[c]), 2)) for c in bad], f'{time.time()-t0:.1f}s')
        if not bad or rnd == 4: break
        nxt = []
        for c in bad:
            m = np.nonzero(comp == c)[0]; q = Pv[F[m]].mean(1); q = q-q.mean(0); a = np.linalg.eigh(q.T@q)[1][:, 2]; B = m[q@a > np.median(q@a)]; vb = np.unique(F[B]); F[B] = np.searchsorted(vb, F[B])+len(Pv); Pv = np.vstack([Pv, Pv[vb]])
            for S in (B, np.setdiff1d(m, B)):   # connected pieces
                par = {}
                def find(x):
                    while par.setdefault(x, x) != x: par[x] = par[par[x]]; x = par[x]
                    return x
                for f in F[S].tolist(): r0 = find(f[0]); par[find(f[1])] = r0; par[find(f[2])] = r0
                rt = np.array([find(f[0]) for f in F[S].tolist()])
                for r in np.unique(rt): k_ = comp.max()+1; comp[S[rt == r]] = k_; nxt.append(S[rt == r])
        idx = np.sort(np.concatenate(nxt))
    X = Pv[F]
    for c in np.nonzero(score > 1.6)[0]:   # hopeless islands: planar projection
        m = comp == c
        if not m.any(): continue
        Q = X[m].reshape(-1, 3); q = Q-Q.mean(0); w, V = np.linalg.eigh(q.T@q); best[m] = (q@V[:, [2, 1]]).reshape(-1, 3, 2); 
        if m.sum() > 60: print('planar fallback', c, int(m.sum()), 'score', score[c])
    best = best*dens[:, None, None]; best = best-np.stack([np.array([np.bincount(comp, best[:, :, a].mean(1))/np.bincount(comp) for a in (0, 1)]).T[comp]], 1); out = np.zeros_like(best)
    for r in range(int(reg.max())+1):
        sel = reg == r; bpy.data.objects.remove(o); ix = np.unique(F[sel]); mp = np.full(len(Pv), -1); mp[ix] = np.arange(len(ix)); o = mesh(Pv[ix], mp[F[sel]].astype(np.int32)); me = o.data; me.uv_layers.new(name='uv'); q = best[sel]; me.uv_layers[0].data.foreach_set('uv', (q/10).astype(np.float32).ravel())
        op(lambda: bpy.ops.uv.pack_islands(rotate=True, rotate_method='ANY', scale=True, margin_method='FRACTION', margin=.003, shape_method='CONCAVE')); u = np.empty(q.size, np.float32); me.uv_layers[0].data.foreach_get('uv', u); u = u.reshape(-1, 3, 2); lo, hi = u.min((0, 1)), u.max((0, 1)); u = (u-lo)/(hi-lo).max(); out[sel] = u; print('packed', r, 'extent', u.max((0, 1)).round(3), 'fill', float(np.abs(sg(u.astype(float))).sum().round(3)), f'{time.time()-t0:.1f}s')
    np.savez(f'{C}/{ID}_uv.npz', UV=out.astype(np.float32))
if STAGE == 'lod':
    d = np.load(f'{C}/{ID}_lodin.npz'); res = {}
    for i, t in enumerate(d['targets']):
        o = mesh(d['P'], d['F']); me = o.data; l = me.uv_layers.new(name='uv'); l.data.foreach_set('uv', d['UV'].astype(np.float32).ravel()); m = o.modifiers.new('d', 'DECIMATE'); m.ratio = float(t)/len(me.polygons); m.use_collapse_triangulate = True; bpy.ops.object.modifier_apply(modifier='d'); P, n, s, v = get(o); uv = np.empty(len(v)*2, np.float32); o.data.uv_layers[0].data.foreach_get('uv', uv); res[f'P{i}'] = P; res[f'F{i}'] = v.reshape(-1, 3); res[f'UV{i}'] = uv.reshape(-1, 3, 2); print('lod', i+1, len(n), 'tris'); o.select_set(False); bpy.data.objects.remove(o)
    np.savez(f'{C}/{ID}_lod.npz', **res)
print(f'done {time.time()-t0:.1f}s')
