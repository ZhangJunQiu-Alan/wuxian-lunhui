"""导入一个 GLB，统计网格，按比例模板缩放，出图。
用法: Blender -b --factory-startup --python 检查模型.py -- '<json>'
json: {"glb": 路径, "out": 输出目录, "height": 缩放后包围盒总高(米，0=不缩放), "turn": 绕 Z 额外旋转(度), "fast": 跳过碎块和非流形统计}
出图：
  模板_1_前/2_左侧/3_右侧/4_后.png  —— 与比例模板同一台正交相机（1024×1536，ortho 2.2297，相机 z 0.99），白底
  四分之三.png                      —— 斜前方 45°
  游戏镜头.png                      —— 庭院镜头（正交 size 9.4、偏移 (-8,14.4,9.8)），1280×720 透明底，原点在画面中心；模型 1.8 m = 1.5 世界单位
  统计.json
"""
import bpy, sys, json, math, bmesh
from mathutils import Vector
A = json.loads(sys.argv[sys.argv.index('--') + 1])
out = A['out']
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o)
bpy.ops.import_scene.gltf(filepath=A['glb'])
meshes = [o for o in bpy.context.scene.objects if o.type == 'MESH']
arm = [o for o in bpy.context.scene.objects if o.type == 'ARMATURE']
stats = {'文件': A['glb'], '网格物体数': len(meshes), '骨架数': len(arm)}
dg = bpy.context.evaluated_depsgraph_get()
pts = []
tris = verts = 0
nonmanifold = 0
islands = 0
for o in meshes:
    me = o.evaluated_get(dg).to_mesh()
    me.calc_loop_triangles()
    tris += len(me.loop_triangles); verts += len(me.vertices)
    pts += [o.matrix_world @ v.co for v in me.vertices]
    if A.get('fast'):
        continue
    bm = bmesh.new(); bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)  # glTF 在 UV 接缝处拆开顶点，先合并再数
    bm.verts.index_update()
    nonmanifold += sum(1 for e in bm.edges if not e.is_manifold)
    seen = set()
    for v in bm.verts:
        if v.index in seen: continue
        islands += 1; stack = [v]
        while stack:
            x = stack.pop()
            if x.index in seen: continue
            seen.add(x.index)
            stack += [e.other_vert(x) for e in x.link_edges]
    bm.free()
mn = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
mx = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
stats.update({'三角面': tris, '顶点': verts, '非流形边': nonmanifold, '独立块': islands,
              '原始尺寸': [round(v, 4) for v in (mx - mn)],
              '材质': sorted({s.material.name for o in meshes for s in o.material_slots if s.material}),
              '贴图': sorted({f'{i.name} {i.size[0]}x{i.size[1]}' for i in bpy.data.images if i.size[0]})})
# 归一化：放进一个空物体下，脚底到原点，xy 居中，缩放到指定总高
root = bpy.data.objects.new('root', None); bpy.context.scene.collection.objects.link(root)
for o in list(bpy.context.scene.objects):
    if o.parent is None and o is not root:
        o.parent = root
s = A['height'] / (mx.z - mn.z) if A.get('height') else 1.0
c = (mn + mx) / 2
root.scale = (s, s, s)
root.location = (-c.x * s, -c.y * s, -mn.z * s)
root.rotation_euler = (0, 0, math.radians(A.get('turn', 0)))
bpy.context.view_layer.update()
stats['缩放'] = round(s, 5); stats['缩放后总高'] = round((mx.z - mn.z) * s, 4)
sc = bpy.context.scene
sc.render.engine = 'BLENDER_WORKBENCH'
sh = sc.display.shading
sh.light = 'STUDIO'; sh.color_type = 'TEXTURE'
sh.show_object_outline = False
sh.background_type = 'VIEWPORT'; sh.background_color = (1, 1, 1)
sc.view_settings.view_transform = 'Standard'
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
cam.data.type = 'ORTHO'

def shot(name, loc, rot=None, look=None):
    cam.location = loc
    if look is not None:
        d = Vector(look) - Vector(loc)
        cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    else:
        cam.rotation_euler = [math.radians(r) for r in rot]
    sc.render.filepath = f'{out}/{name}.png'
    bpy.ops.render.render(write_still=True)

sc.render.resolution_x, sc.render.resolution_y = 1024, 1536
cam.data.ortho_scale = 2.2297
for n, (loc, rot) in {'模板_1_前': ((0, -10, 0.99), (90, 0, 0)), '模板_2_左侧': ((10, 0, 0.99), (90, 0, 90)),
                      '模板_3_右侧': ((-10, 0, 0.99), (90, 0, -90)), '模板_4_后': ((0, 10, 0.99), (90, 0, 180))}.items():
    shot(n, loc, rot)
shot('四分之三', (-7.07, -7.07, 0.99), (90, 0, -45))
sh.light = 'FLAT'
shot('底色_前', (0, -10, 0.99), (90, 0, 0))
sh.light = 'STUDIO'
# 游戏镜头
sc.render.resolution_x, sc.render.resolution_y = 1280, 720
sc.render.film_transparent = True
k = 1.8 / 1.5
cam.data.ortho_scale = 9.4 * 1280 / 720 * k
off = Vector((-8.0, -9.8, 14.4)) * k   # Godot (x, y, z) → Blender (x, -z, y)
shot('游戏镜头', tuple(off), look=(0, 0, 0))
json.dump(stats, open(f'{out}/统计.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('STATS', json.dumps(stats, ensure_ascii=False))
