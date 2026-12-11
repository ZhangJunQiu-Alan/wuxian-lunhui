"""手和外衣袖口的特写：打开组装好的 剑士_整套.blend（带 Mask，穿着状态），左右手各拍五张（L/R 是角色自己的左右：面朝 −Y，+x 是左手）：
后、外侧、前（中景，看手是不是从袖口出来），前、上（近景，看筒口和手腕的交界）。Workbench 棚灯，白底。
用法: Blender -b <剑士_整套.blend> --python 袖口特写.py -- <输出前缀> → <前缀>_<R|L>_<视角>.png"""
import bpy, sys
from mathutils import Vector

out = sys.argv[sys.argv.index('--') + 1:][0]
sc = bpy.context.scene; sc.render.engine = 'BLENDER_WORKBENCH'; sh = sc.display.shading
sh.light = 'STUDIO'; sh.color_type = 'TEXTURE'; sh.show_object_outline = False; sh.background_type = 'VIEWPORT'; sh.background_color = (1, 1, 1)
sc.view_settings.view_transform = 'Standard'
cam = bpy.data.objects.new('c', bpy.data.cameras.new('c')); sc.collection.objects.link(cam); sc.camera = cam; cam.data.type = 'ORTHO'
sc.render.resolution_x = sc.render.resolution_y = 500
for s in (1, -1):
    for n, (c, scale, d) in {'后': ((0.58, -0.08, 1.02), 0.45, (0.25, 1, 0.25)), '外': ((0.58, -0.08, 1.02), 0.45, (1, 0, 0.1)),
                             '前': ((0.58, -0.08, 1.02), 0.45, (0.25, -1, 0.25)), '前近': ((0.56, -0.11, 1.03), 0.22, (0.25, -1, 0.25)),
                             '上近': ((0.56, -0.11, 1.03), 0.22, (0.3, -0.6, 1))}.items():
        d = Vector((d[0] * s, d[1], d[2])).normalized(); cam.data.ortho_scale = scale
        cam.location = Vector((c[0] * s, c[1], c[2])) + d * 5; cam.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler()
        sc.render.filepath = f'{out}_{"L" if s > 0 else "R"}_{n}.png'; bpy.ops.render.render(write_still=True)
