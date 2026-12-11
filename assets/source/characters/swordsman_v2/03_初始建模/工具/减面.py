"""Tripo 原始 GLB（约 500 万三角面）减面成检查、渲染用的工作版本，贴图缩到 2048。不改变坐标和朝向。
用法: Blender -b --factory-startup --python 减面.py -- <输入glb> <输出glb> <目标三角面>"""
import bpy, sys
src, dst, target = sys.argv[sys.argv.index('--') + 1:]
target = int(target)
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o)
bpy.ops.import_scene.gltf(filepath=src)
ms = [o for o in bpy.context.scene.objects if o.type == 'MESH']
total = sum(len(o.data.polygons) for o in ms)  # Tripo 网格全是三角形
for o in ms:
    if total > target:
        md = o.modifiers.new('dec', 'DECIMATE'); md.ratio = target / total
        bpy.context.view_layer.objects.active = o
        bpy.ops.object.modifier_apply(modifier='dec')
for img in bpy.data.images:
    if img.size[0] > 2048:
        img.scale(2048, 2048)
bpy.ops.export_scene.gltf(filepath=dst, export_format='GLB', export_image_format='JPEG', export_jpeg_quality=92)
print('DONE', dst, total, '->', sum(len(o.data.polygons) for o in ms))
