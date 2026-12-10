"""候选 1 原始模型换几张底色贴图，各出一张斜前方和一张游戏镜头（透明底）。
用法: Blender -b --factory-startup --python 底色方案渲染.py -- <glb> <贴图目录> <输出目录>"""
import bpy, sys, math
from pathlib import Path
from mathutils import Vector
glb, texdir, out = sys.argv[sys.argv.index('--') + 1:]
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
bpy.ops.import_scene.gltf(filepath=glb)
meshes = [o for o in bpy.context.scene.objects if o.type == 'MESH']
pts = [o.matrix_world @ Vector(c) for o in meshes for c in o.bound_box]
mn = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
mx = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
root = bpy.data.objects.new('root', None); bpy.context.scene.collection.objects.link(root)
for o in list(bpy.context.scene.objects):
    if o.parent is None and o is not root: o.parent = root
s = 1.99 / (mx.z - mn.z); c = (mn + mx) / 2
root.scale = (s, s, s); root.location = (-c.x * s, -c.y * s, -mn.z * s)
# 找到底色贴图节点
nodes = []
for m in bpy.data.materials:
    if not m.use_nodes: continue
    for n in m.node_tree.nodes:
        if n.type == 'TEX_IMAGE' and n.image and any(l.to_socket.name == 'Base Color' for l in n.outputs['Color'].links):
            nodes.append(n)
print('底色节点', [(n.image.name, tuple(n.image.size)) for n in nodes])
sc = bpy.context.scene
sc.render.engine = 'BLENDER_WORKBENCH'
sh = sc.display.shading; sh.light = 'STUDIO'; sh.color_type = 'TEXTURE'; sh.show_object_outline = False
sc.view_settings.view_transform = 'Standard'
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
cam.data.type = 'ORTHO'
k = 1.8 / 1.5
off = Vector((-8.0, -9.8, 14.4)) * k
for tex in sorted(Path(texdir).glob('*.png')):
    if tex.stem == '蒙版': continue
    img = bpy.data.images.load(str(tex))
    for n in nodes: n.image = img
    # 斜前方
    root.rotation_euler = (0, 0, 0)
    sc.render.resolution_x, sc.render.resolution_y = 1024, 1536; sc.render.film_transparent = False
    sh.background_type = 'VIEWPORT'; sh.background_color = (1, 1, 1)
    cam.data.ortho_scale = 2.2297
    cam.location = (-7.07, -7.07, 0.99); cam.rotation_euler = [math.radians(v) for v in (90, 0, -45)]
    sc.render.filepath = f'{out}/斜前方_{tex.stem}.png'; bpy.ops.render.render(write_still=True)
    # 游戏镜头：脸朝镜头
    root.rotation_euler = (0, 0, math.atan2(-off.x, off.y) + math.pi)
    sc.render.resolution_x, sc.render.resolution_y = 1280, 720; sc.render.film_transparent = True
    cam.data.ortho_scale = 9.4 * 1280 / 720 * k
    cam.location = off; cam.rotation_euler = (Vector((0, 0, 0)) - off).to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = f'{out}/游戏镜头_{tex.stem}.png'; bpy.ops.render.render(write_still=True)
