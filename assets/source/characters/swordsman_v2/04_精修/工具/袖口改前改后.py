"""外衣两个袖口的改前改后对比图（用户验收截图：每只袖子前下角、后下角各有一个袖口）。
外衣单独：左右袖子各拍背面、背面偏下、正下方；整套（带手）：左右袖子各拍一张背面偏上（用户截图的角度）。L/R 是角色自己的左右（面朝 −Y，+x 是左手）。
外衣 glb 在 Tripo 那件自己的坐标，按摆放.json 摆到角色坐标；整套 glb 已经是角色坐标。Workbench 棚灯，白底。
用法: Blender -b --factory-startup --python 袖口改前改后.py -- <摆放.json> <改前外衣.glb> <改后外衣.glb> <改前整套.glb> <改后整套.glb> <输出前缀>
→ <前缀>_<改前|改后>_<L|R>_<视角>.png（视角：背面、背面偏下、正下方、整套背面）"""
import bpy, sys, json
from pathlib import Path
from mathutils import Matrix, Vector

a = sys.argv[sys.argv.index('--') + 1:]
P = json.load(open(a[0], encoding='utf-8')); coats = {'改前': a[1], '改后': a[2]}; sets = {'改前': a[3], '改后': a[4]}; out = a[5]
sc = bpy.context.scene; sc.render.engine = 'BLENDER_WORKBENCH'; sh = sc.display.shading
sh.light = 'STUDIO'; sh.color_type = 'TEXTURE'; sh.show_object_outline = False; sh.background_type = 'VIEWPORT'; sh.background_color = (1, 1, 1)
sc.view_settings.view_transform = 'Standard'; sc.render.resolution_x = sc.render.resolution_y = 500
cam = bpy.data.objects.new('c', bpy.data.cameras.new('c')); sc.collection.objects.link(cam); sc.camera = cam; cam.data.type = 'ORTHO'


def shoot(c, d, scale, path):
    d = Vector(d).normalized(); cam.data.ortho_scale = scale
    cam.location = Vector(c) + d * 5; cam.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = path; bpy.ops.render.render(write_still=True)


def load(path, root=None):
    for o in list(bpy.data.objects):
        if o is not cam:
            bpy.data.objects.remove(o)
    bpy.ops.import_scene.gltf(filepath=path)
    if root is not None:
        r = bpy.data.objects.new('root', None); sc.collection.objects.link(r); r.matrix_world = root
        for o in list(sc.objects):
            if o not in (r, cam) and o.parent is None:
                o.parent = r


for k in ('改前', '改后'):
    load(coats[k], Matrix(P['身_外衣']['root']))
    for s in (1, -1):
        for n, d in {'背面': (0.25, 1, 0.2), '背面偏下': (0.45, 0.8, -0.55), '正下方': (0.25, 0.1, -1)}.items():
            shoot((0.5 * s, 0.05, 1.06), (d[0] * s, d[1], d[2]), 0.42, f'{out}_{k}_{"L" if s > 0 else "R"}_{n}.png')
    load(sets[k])
    for s in (1, -1):
        shoot((0.5 * s, 0.03, 1.06), (0.3 * s, 1, 0.35), 0.55, f'{out}_{k}_{"L" if s > 0 else "R"}_整套背面.png')
