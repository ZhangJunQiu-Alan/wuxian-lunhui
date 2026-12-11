"""描边壳沿视线往后推多少：近景各渲一张（0 / 5 / 10 / 20 mm），在 着色.py 之后接着跑（着色.py 的最后一张游戏镜头先跳过）。
用法: Blender -b --factory-startup <剑士_整套.blend> --python <着色.py 去掉四视图和游戏镜头的版本> --python 描边对比.py -- <方案.json> <方案名> <输出目录>
2026-12-11 用 A_艳调 跑的，结果存在 检查/描边（只留了 0 和 20 mm）。"""
import bpy, sys, math
from mathutils import Vector
sc = bpy.context.scene; out = sys.argv[sys.argv.index('--') + 3]
turn = bpy.data.objects['turn']; turn.rotation_euler = (0, 0, 0); bpy.context.view_layer.update()
cam = sc.camera; cam.location = (-7.07, -7.07, 1.45); cam.rotation_euler = [math.radians(x) for x in (90, 0, -45)]
sc.render.resolution_x, sc.render.resolution_y = 1024, 1536; cam.data.ortho_scale = 0.9
bpy.context.view_layer.update()
fwd = cam.matrix_world.to_3x3() @ Vector((0, 0, -1))
shells = [o for o in sc.objects if o.name.endswith('_墨线')]
for o in shells:
    o.modifiers['外推'].strength = 0.9 / 1536
for b in (0.0, 0.005, 0.01, 0.02):
    for o in shells:
        o.location = turn.matrix_world.inverted().to_3x3() @ (fwd * b)
    sc.render.filepath = f'{out}/偏{int(b*1000)}mm.png'; bpy.ops.render.render(write_still=True)
