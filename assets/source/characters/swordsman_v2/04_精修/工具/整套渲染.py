"""渲染 剑士_整套.blend（带 Mask 修改器，穿着状态）：四视图、斜前方、斜后方、游戏镜头，相机和第 03 步 摆件.py 一样。
同时导出整套预览 GLB（应用 Mask，看不到的素体去掉）给验收页面的 3D 查看器。
用法: Blender -b --factory-startup <剑士_整套.blend> --python 整套渲染.py -- <输出目录> [<整套glb>]"""
import bpy, sys, math
from pathlib import Path
from mathutils import Vector

argv = sys.argv[sys.argv.index('--') + 1:]
OUT = Path(argv[0]); OUT.mkdir(parents=True, exist_ok=True)
sc = bpy.context.scene
sc.render.engine = 'BLENDER_WORKBENCH'; sh = sc.display.shading
sh.light = 'STUDIO'; sh.color_type = 'TEXTURE'; sh.show_object_outline = False
sh.background_type = 'VIEWPORT'; sh.background_color = (1, 1, 1)
sc.view_settings.view_transform = 'Standard'
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
cam.data.type = 'ORTHO'


def render(name, transparent=False):
    sc.render.film_transparent = transparent
    sc.render.filepath = str(OUT / f'{name}.png'); bpy.ops.render.render(write_still=True)


sc.render.resolution_x, sc.render.resolution_y = 1024, 1536
cam.data.ortho_scale = 2.2297
zc = 0.99
for n, (loc, rot) in {'1_前': ((0, -10, zc), (90, 0, 0)), '2_左侧': ((10, 0, zc), (90, 0, 90)),
                      '3_右侧': ((-10, 0, zc), (90, 0, -90)), '4_后': ((0, 10, zc), (90, 0, 180)),
                      '斜前方': ((-7.07, -7.07, zc), (90, 0, -45)), '斜后方': ((7.07, 7.07, zc), (90, 0, 135))}.items():
    cam.location = loc; cam.rotation_euler = [math.radians(x) for x in rot]; render(n)
k = 1.8 / 1.5
off = Vector((-8.0, -9.8, 14.4)) * k
turn = bpy.data.objects.new('turn', None); sc.collection.objects.link(turn)
ms = [o for o in sc.objects if o.type == 'MESH']
for o in ms:
    o.parent = turn
turn.rotation_euler = (0, 0, math.atan2(-off.x, off.y) + math.pi)
sc.render.resolution_x, sc.render.resolution_y = 1280, 720
cam.data.ortho_scale = 9.4 * 1280 / 720 * k
cam.location = off; cam.rotation_euler = (-off).to_track_quat('-Z', 'Y').to_euler()
render('游戏镜头', True)
if len(argv) > 1:
    turn.rotation_euler = (0, 0, 0); bpy.context.view_layer.update()
    bpy.ops.object.select_all(action='DESELECT')
    for o in ms:
        o.select_set(True)
    for o in ms:                      # 形态键（穿外衣_袖口收紧）按当前值并进网格，导出时才能应用 Mask
        if o.data.shape_keys:
            bpy.context.view_layer.objects.active = o; bpy.ops.object.shape_key_remove(all=True, apply_mix=True)
    bpy.ops.export_scene.gltf(filepath=argv[1], export_format='GLB', use_selection=True, export_apply=True, export_image_format='AUTO')
    print('GLB', argv[1])
print('DONE')
