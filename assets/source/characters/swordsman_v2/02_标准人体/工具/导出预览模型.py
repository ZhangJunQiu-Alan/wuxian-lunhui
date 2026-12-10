"""给验收网页做轻量预览模型：导入 GLB，按总高 1.99 m 缩放、脚底到原点，贴图缩到 1024，再导出 GLB。
用法: Blender -b --factory-startup --python 导出预览模型.py -- <输入glb> <输出glb>"""
import bpy, sys
from mathutils import Vector
src, dst = sys.argv[sys.argv.index('--') + 1:]
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o)
bpy.ops.import_scene.gltf(filepath=src)
ms = [o for o in bpy.context.scene.objects if o.type == 'MESH']
bpy.ops.object.select_all(action='DESELECT')
for o in ms:
    o.select_set(True)
bpy.context.view_layer.objects.active = ms[0]
bpy.ops.object.parent_clear(type='CLEAR_KEEP_TRANSFORM')
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
pts = [o.matrix_world @ v.co for o in ms for v in o.data.vertices]
mn = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
mx = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
s = 1.99 / (mx.z - mn.z); c = (mn + mx) / 2
for o in ms:
    for v in o.data.vertices:
        p = (v.co - Vector((c.x, c.y, mn.z))) * s
        v.co = p
for o in [o for o in bpy.context.scene.objects if o.type != 'MESH']:
    bpy.data.objects.remove(o)
for img in bpy.data.images:
    if img.size[0] > 1024:
        img.scale(1024, 1024)
bpy.ops.export_scene.gltf(filepath=dst, export_format='GLB', export_image_format='JPEG', export_jpeg_quality=88)
print('DONE', dst)
