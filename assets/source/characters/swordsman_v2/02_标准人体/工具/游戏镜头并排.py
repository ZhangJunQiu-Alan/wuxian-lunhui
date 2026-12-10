"""旧剑士（idle 第 1 帧）和候选放进同一个场景，用庭院游戏镜头一起渲染，保证同一比例。
用法: Blender -b --factory-startup --python 游戏镜头并排.py -- <输出png> <候选glb>...
候选按包围盒总高 1.99 m 缩放（头顶 1.8 m + 发髻），旧剑士用原尺寸（1.8 m）。模型 1.8 m = 游戏里 1.5 世界单位。
左到右：候选…，旧剑士；沿镜头的水平方向排开，间距 1.1 m。输出 1280×720 透明底，镜头正交 size 9.4。"""
import bpy, sys, math
from mathutils import Vector
args = sys.argv[sys.argv.index('--') + 1:]
out, cands = args[0], args[1:]
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o)
sc = bpy.context.scene
k = 1.8 / 1.5
cam_loc = Vector((-8.0, -9.8, 14.4)) * k
fwd = (-cam_loc).normalized()
right = fwd.cross(Vector((0, 0, 1))).normalized()

def load(path):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    new = [o for o in bpy.data.objects if o not in before]
    root = bpy.data.objects.new('root', None); sc.collection.objects.link(root)
    for o in new:
        if o.name.startswith('Icosphere'):
            bpy.data.objects.remove(o); continue
        if o.parent is None:
            o.parent = root
    return root, [o for o in bpy.data.objects if o not in before and o is not root]

def bbox(objs):
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
    pts = []
    for o in objs:
        if o.type != 'MESH' or o.hide_render: continue
        eo = o.evaluated_get(dg); me = eo.to_mesh()
        pts += [eo.matrix_world @ v.co for v in me.vertices]
    return (Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts))),
            Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts))))

n = len(cands) + 1
slots = [(i - (n - 1) / 2) * 1.1 for i in range(n)]
for path, off in zip(cands, slots):
    root, objs = load(path)
    mn, mx = bbox(objs); s = 1.99 / (mx.z - mn.z); c = (mn + mx) / 2
    root.scale = (s, s, s)
    root.location = Vector((-c.x * s, -c.y * s, -mn.z * s)) + right * off
    root.name = 'root_cand'
root, objs = load('/Users/zhangjunqiu/Desktop/无限恐怖/assets/models/characters/swordsman/swordsman.glb')
for a in [o for o in objs if o.type == 'ARMATURE']:
    a.animation_data_create(); a.animation_data.action = bpy.data.actions.get('idle')
sc.frame_set(1)
mn, mx = bbox(objs)
root.location = Vector((-(mn.x + mx.x) / 2, -(mn.y + mx.y) / 2, -mn.z)) + right * slots[-1]
# 都面向镜头：候选正面朝 -Y，旧剑士正面朝 +Y
face = math.atan2(-fwd.x, fwd.y)
for o in sc.objects:
    if o.name.startswith('root'):
        o.rotation_euler = (0, 0, face + (math.pi if o is root else 0))
sc.render.engine = 'BLENDER_WORKBENCH'
sh = sc.display.shading; sh.light = 'STUDIO'; sh.color_type = 'TEXTURE'
sc.view_settings.view_transform = 'Standard'
sc.render.resolution_x, sc.render.resolution_y = 1280, 720
sc.render.film_transparent = True
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
cam.data.type = 'ORTHO'; cam.data.ortho_scale = 9.4 * 1280 / 720 * k
cam.location = cam_loc; cam.rotation_euler = fwd.to_track_quat('-Z', 'Y').to_euler()
sc.render.filepath = out
bpy.ops.render.render(write_still=True)
print('DONE', slots)
