"""素体删掉脖子以上（头像单独一件，头像脖子最低点 z≈1.503 m，和素体重叠约 1.7 cm 盖住接缝）。
切线和第 03 步穿戴一样：摆好后世界坐标 z = 1.52 m，沿这个平面切开、删掉上面（切口是平的一圈）。在世界坐标里算，导出时还是素体自己的坐标。
用法: Blender -b --factory-startup --python 素体去头.py -- <摆放.json> <输入> <输出.glb 或 .blend（另出同名 .glb）>"""
import bpy, bmesh, sys, json
from pathlib import Path
from mathutils import Matrix, Vector
sys.path.insert(0, str(Path(__file__).resolve().parent)); from 模型文件 import import_any, save_any, split_ngons
argv = sys.argv[sys.argv.index('--') + 1:]
P = json.load(open(argv[0], encoding='utf-8')); src, dst = argv[1:3]
NECK_CUT = 1.52
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o)
import_any(src)
M = Matrix(P['base']['root'])
for o in [o for o in bpy.context.scene.objects if o.type == 'MESH']:
    mw = M @ o.matrix_world
    bm = bmesh.new(); bm.from_mesh(o.data); n0 = len(bm.faces)
    inv = mw.inverted(); no = (mw.to_3x3().transposed() @ Vector((0, 0, 1))).normalized()
    bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=inv @ Vector((0, 0, NECK_CUT)),
                           plane_no=no, clear_outer=True)   # 沿平面切开再删上面，切口是平的一圈，不是锯齿
    nng = split_ngons(bm)   # 切掉一个角的四边面剩五边面（Gemini 第二轮审核指出 19 个），拆成四边 + 三角
    bm.to_mesh(o.data); bm.free()
    print('CUT', o.name, n0, '->', len(o.data.polygons), 'tris', sum(len(p.vertices) - 2 for p in o.data.polygons), 'ngons split', nng)
save_any(dst, glb_too=True)
print('DONE', dst)
