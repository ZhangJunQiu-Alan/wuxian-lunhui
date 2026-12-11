"""Tripo 原 UV 和新 UV 的接缝对比（验收用）：同一相机、贴图模型上画红色接缝管子，正面和左侧。
用法: Blender -b --factory-startup --python 接缝对比.py -- <输出前缀> <模型1> [<模型2> ...] → <前缀>_<序号>_<正|左|后>.png
相机按第一个模型的包围盒定。"""
import bpy, bmesh, sys, numpy as np
from pathlib import Path
from mathutils import Vector
sys.path.insert(0, str(Path(__file__).resolve().parent)); from 模型文件 import import_any
a = sys.argv[sys.argv.index('--') + 1:]; out = a[0]
sc = bpy.context.scene; sc.render.engine = 'BLENDER_WORKBENCH'; sh = sc.display.shading; sh.light = 'STUDIO'; sh.color_type = 'TEXTURE'
sc.render.resolution_x = sc.render.resolution_y = 900
c = scale = None
for k, src in enumerate(a[1:]):
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    o = [x for x in import_any(src) if x.type == 'MESH'][0]; me = o.data
    if c is None:
        P = np.array([(o.matrix_world @ v.co)[:] for v in me.vertices]); c = Vector((P.min(0) + P.max(0)) / 2); scale = float((P.max(0) - P.min(0)).max()) * 1.05
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5); uvk = bm.loops.layers.uv.active; seam = []
    for e in bm.edges:
        if len(e.link_loops) != 2:
            continue
        l1, l2 = e.link_loops
        a1, b1 = l1[uvk].uv, l1.link_loop_next[uvk].uv
        a2, b2 = (l2[uvk].uv, l2.link_loop_next[uvk].uv) if l2.vert == l1.vert else (l2.link_loop_next[uvk].uv, l2[uvk].uv)
        if (a1 - a2).length > 1e-5 or (b1 - b2).length > 1e-5:
            seam.append((e.verts[0].co.copy(), e.verts[1].co.copy()))
    bm.free()
    sm = bpy.data.meshes.new('seam'); sm.from_pydata([p for ed in seam for p in ed], [(2 * i, 2 * i + 1) for i in range(len(seam))], [])
    so = bpy.data.objects.new('seam', sm); sc.collection.objects.link(so); so.matrix_world = o.matrix_world
    bpy.ops.object.select_all(action='DESELECT'); so.select_set(True); bpy.context.view_layer.objects.active = so
    bpy.ops.object.convert(target='CURVE'); so.data.bevel_depth = scale * 0.0022
    mt = bpy.data.materials.new('接缝'); mt.diffuse_color = (1.0, 0.08, 0.08, 1); so.data.materials.append(mt)
    cam = bpy.data.objects.new('c', bpy.data.cameras.new('c')); sc.collection.objects.link(cam); sc.camera = cam; cam.data.type = 'ORTHO'; cam.data.ortho_scale = scale
    for n, d in {'正': (0, -1, 0), '左': (1, 0, 0), '后': (0, 1, 0)}.items():
        d = Vector(d); cam.location = c + d * 5; cam.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler()
        sc.render.filepath = f'{out}_{k}_{n}.png'; bpy.ops.render.render(write_still=True)
    print('SEAMS', src, len(seam))
