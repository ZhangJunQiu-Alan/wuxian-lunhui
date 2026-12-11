"""低面数版（Tripo 重拓扑）烘焙、展 UV 之前的清理：
- 合并重合顶点（1e-5 m）、删掉退化的面和边；
- 删掉离高面数版 1.5 cm（件自己的坐标）以外的面：高面数版那里没有表面，烘焙会打空变黑；
- 非流形边（一条边连 3 个以上面）只统计：试过删掉多出来的面，会在表面上开洞，所以留着；
- 朝向：按连通块整体和高面数版比（每个面和最近高面数面的法线点积，按面积加权投票），多数朝里就整块翻过来。
  不能逐面翻：Tripo 的 FBX 绕序本来完全一致，逐面按最近高面数面翻会把相邻面翻成相反（实测外衣 20% 的边两侧朝向相反）；
- 清掉导入带的自定义法线（动过顶点就不对了），全部平滑着色。
用法: Blender -b --factory-startup --python 清理.py -- <高面数> <低面数> <输出.blend>"""
import bpy, bmesh, sys
from pathlib import Path
from mathutils.bvhtree import BVHTree
sys.path.insert(0, str(Path(__file__).resolve().parent)); from 模型文件 import import_any, save_any

hi_p, lo_p, dst = sys.argv[sys.argv.index('--') + 1:][:3]
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o)


def joined(path, name):
    ms = [o for o in import_any(path) if o.type == 'MESH']
    for o in ms:
        mw = o.matrix_world.copy(); o.parent = None; o.matrix_world = mw
    for o in [x for x in bpy.data.objects if x.type != 'MESH']:
        bpy.data.objects.remove(o)
    bpy.ops.object.select_all(action='DESELECT')
    for o in ms:
        o.select_set(True)
    bpy.context.view_layer.objects.active = ms[0]
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    if len(ms) > 1:
        bpy.ops.object.join()
    o = bpy.context.view_layer.objects.active; o.name = name
    return o


hi = joined(hi_p, 'hi')
lo = joined(lo_p, Path(dst).stem)
hb = BVHTree.FromPolygons([v.co.copy() for v in hi.data.vertices], [list(p.vertices) for p in hi.data.polygons])
bm = bmesh.new(); bm.from_mesh(lo.data)
nv, nf = len(bm.verts), len(bm.faces)
bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
bmesh.ops.dissolve_degenerate(bm, dist=1e-6, edges=bm.edges)
bm.normal_update(); bm.faces.ensure_lookup_table()
# 离高面数版太远的面删掉（中心和所有顶点都在 FAR 以外）：高面数版那里没有表面，烘焙时射线打空会变黑（外衣删前挡板时低面数版少删的面）
FAR = 0.015
far = [f for f in bm.faces if all(hb.find_nearest(p)[3] > FAR for p in [f.calc_center_median()] + [v.co for v in f.verts])]
bmesh.ops.delete(bm, geom=far, context='FACES'); n_far = len(far)
bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
n_nm = sum(1 for e in bm.edges if len(e.link_faces) > 2)   # 非流形边只统计不处理：试过删多出来的面，会在表面上开洞（袴删 25 个面开出 57 条边界边）
bm.faces.ensure_lookup_table(); bm.normal_update()
seen = set(); flipped = comps = 0
for f0 in bm.faces:
    if f0.index in seen:
        continue
    comp = []; st = [f0]; seen.add(f0.index)
    while st:
        f = st.pop(); comp.append(f)
        for e in f.edges:
            for g in e.link_faces:
                if g.index not in seen:
                    seen.add(g.index); st.append(g)
    vote = 0.0
    for f in comp:
        q, n, _, _ = hb.find_nearest(f.calc_center_median())
        if n is not None:
            vote += f.calc_area() * f.normal.dot(n)
    comps += 1
    if vote < 0:
        bmesh.ops.reverse_faces(bm, faces=comp); flipped += len(comp)
bad = 0
for e in bm.edges:
    if len(e.link_loops) == 2 and e.link_loops[0].vert == e.link_loops[1].vert:
        bad += 1
bm.to_mesh(lo.data); bm.free(); lo.data.update()
with bpy.context.temp_override(object=lo, active_object=lo, selected_objects=[lo]):
    bpy.ops.mesh.customdata_custom_splitnormals_clear()
lo.data.shade_smooth()
bpy.data.objects.remove(hi)
print('CLEAN merged', nv - len(lo.data.vertices), 'faces', nf, '->', len(lo.data.polygons), 'far deleted', n_far, 'nonmanifold edges', n_nm, 'components', comps,
      'flipped faces', flipped, 'inconsistent edges', bad)
save_any(dst, [lo])
print('DONE', dst)
