"""袴加横向的环：Tripo 重拓扑出来的袴大多是从腰拉到下摆的竖长条，中间只有几圈横线，绑骨骼后抬腿会在长条上折断。
在几个高度（世界坐标，按第 03 步 摆放.json 换算）用水平面切开跨过这个高度的长面：面的最高、最低点都离切面 1.5 cm 以上才切，
切口离已有的横线太近就不切（免得出碎面）。只切开不移动顶点，形状不变；新顶点的 UV 按边插值，所以 UV 也不变。
没切的相邻面边上会多出顶点、变成五边以上的面，最后拆成四边面 + 三角面（模型文件.split_ngons）。
用法: Blender -b --factory-startup --python 加环.py -- <摆放.json> <件名> <输入.blend> <输出.blend> <z1> [<z2> ...]"""
import bpy, bmesh, sys, json
from pathlib import Path
from mathutils import Matrix, Vector
sys.path.insert(0, str(Path(__file__).resolve().parent)); from 模型文件 import import_any, save_any, split_ngons
a = sys.argv[sys.argv.index('--') + 1:]
P = json.load(open(a[0], encoding='utf-8')); name, src, dst = a[1:4]; ZS = [float(z) for z in a[4:]]
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o)
o = [x for x in import_any(src) if x.type == 'MESH'][0]; me = o.data
M = Matrix(P[name]['root']) @ o.matrix_world; inv = M.inverted()
no = (M.to_3x3().transposed() @ Vector((0, 0, 1))).normalized()
bm = bmesh.new(); bm.from_mesh(me)
f0 = len(bm.faces); t0 = sum(len(f.verts) - 2 for f in bm.faces)
for zc in ZS:
    def wz(v):
        return (M @ v.co).z
    cut = [f for f in bm.faces if min(wz(v) for v in f.verts) < zc - 0.015 and max(wz(v) for v in f.verts) > zc + 0.015]
    geom = list({e for f in cut for e in f.edges}) + cut + list({v for f in cut for v in f.verts})
    bmesh.ops.bisect_plane(bm, geom=geom, plane_co=inv @ Vector((0, 0, zc)), plane_no=no, dist=1e-5)
    print('RING z', zc, 'faces cut', len(cut))
nng = split_ngons(bm)   # 没切的相邻面边上多了顶点，变成五边、六边面（Gemini 第二轮审核指出 132 个），拆成四边 + 三角
bm.to_mesh(me); bm.free()
t1 = sum(len(p.vertices) - 2 for p in me.polygons)
print('LOOPS', name, 'faces', f0, '->', len(me.polygons), 'tris', t0, '->', t1, 'quads', sum(len(p.vertices) == 4 for p in me.polygons),
      'ngons split', nng, 'left', sum(len(p.vertices) > 4 for p in me.polygons))
save_any(dst)
