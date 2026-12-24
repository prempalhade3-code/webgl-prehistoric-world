"""Blender stage: decimate the SDF surfaces, unwrap, pack two atlases (skin, cloth), make lod1. Reads .cache/human/<part>.npz -> writes low_<atlas>_<lod>.npz"""
import bpy, numpy as np, os, sys, math
D = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), '.cache/human')
SETS = dict(skin=[('head',7600,2.1),('arms',6600,1.0),('eyes',500,2.0)], cloth=[('tunic',4600,1.0),('mantle',1700,.75),('legs',2300,.8),('boots',4600,1.1),('belt',2600,1.35),('necklace',1500,1.7),('bracer',1300,1.25),('hair',1200,.7)])
def sel(o):
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
def dec(o, n):
    t = sum(p.loop_total - 2 for p in o.data.polygons); m = o.modifiers.new('d', 'DECIMATE'); m.ratio = min(1, n / t); m.use_collapse_triangulate = True; sel(o); bpy.ops.object.modifier_apply(modifier='d')
def dump(o, f):
    me = o.data; me.calc_loop_triangles(); nt = len(me.loop_triangles); co = np.empty(len(me.vertices)*3); me.vertices.foreach_get('co', co); T = np.empty(nt*3, np.int32); me.loop_triangles.foreach_get('vertices', T); L = np.empty(nt*3, np.int32); me.loop_triangles.foreach_get('loops', L); uv = np.empty(len(me.loops)*2); me.uv_layers.active.data.foreach_get('uv', uv); pi = np.empty(nt, np.int32); me.loop_triangles.foreach_get('polygon_index', pi); pa = np.empty(len(me.polygons), np.int32); me.attributes['part'].data.foreach_get('value', pa); np.savez(f, V=co.reshape(-1,3), T=T.reshape(-1,3), uv=uv.reshape(-1,2)[L].reshape(-1,3,2), part=pa[pi]); print(os.path.basename(f), len(co)//3, nt)
bpy.ops.wm.read_factory_settings(use_empty=True)
for name, parts in SETS.items():
    obs = []
    for i, (p, n, sc) in enumerate(parts):
        z = np.load(f'{D}/{p}.npz'); V, F = z['V'], z['F']; me = bpy.data.meshes.new(p); me.from_pydata(V.tolist(), [], F.tolist()); me.validate(); o = bpy.data.objects.new(p, me); bpy.context.collection.objects.link(o); q = 2*len(F)
        if q > n*8: # light smoothing removes surface-net terraces before collapse
            m = o.modifiers.new('s', 'SMOOTH'); m.factor = .5; m.iterations = 2; sel(o); bpy.ops.object.modifier_apply(modifier='s')
        dec(o, n); a = o.data.attributes.new('part', 'INT', 'FACE'); a.data.foreach_set('value', np.full(len(o.data.polygons), i, np.int32)); obs.append(o)
    bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in obs]; bpy.context.view_layer.objects.active = obs[0]; bpy.ops.object.join(); o = bpy.context.view_layer.objects.active; o.data.polygons.foreach_set('use_smooth', np.ones(len(o.data.polygons), bool))
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.smart_project(angle_limit=math.radians(74), island_margin=.002, area_weight=.3); bpy.ops.uv.select_all(action='SELECT'); bpy.ops.uv.average_islands_scale(); bpy.ops.object.mode_set(mode='OBJECT')
    me = o.data; uv = np.empty(len(me.loops)*2); me.uv_layers.active.data.foreach_get('uv', uv); uv = uv.reshape(-1,2); pa = np.empty(len(me.polygons), np.int32); me.attributes['part'].data.foreach_get('value', pa); lt = np.empty(len(me.polygons), np.int32); me.polygons.foreach_get('loop_total', lt); lp = np.repeat(pa, lt); uv *= np.array([p[2] for p in parts])[lp][:,None]; me.uv_layers.active.data.foreach_set('uv', uv.ravel())
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.select_all(action='SELECT'); bpy.ops.uv.pack_islands(rotate=True, scale=True, margin_method='FRACTION', margin=.0028); bpy.ops.object.mode_set(mode='OBJECT')
    dump(o, f'{D}/low_{name}_0.npz'); dec(o, len(o.data.polygons)*.30); dump(o, f'{D}/low_{name}_1.npz')
