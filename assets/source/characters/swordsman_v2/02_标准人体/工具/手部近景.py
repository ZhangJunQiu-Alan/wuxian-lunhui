"""左手近景：按总高 1.99 m 缩放后，从前、外侧、下、后四个方向正交渲染左手（单色，看几何）。
用法: Blender -b --factory-startup --python 手部近景.py -- <glb> <输出前缀>"""
import bpy, sys, math
from mathutils import Vector
src, out = sys.argv[sys.argv.index('--')+1:]
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
bpy.ops.import_scene.gltf(filepath=src)
ms=[o for o in bpy.context.scene.objects if o.type=='MESH']
root=bpy.data.objects.new('r',None); bpy.context.scene.collection.objects.link(root)
for o in list(bpy.context.scene.objects):
    if o.parent is None and o is not root: o.parent=root
bpy.context.view_layer.update()
pts=[o.matrix_world@v.co for o in ms for i,v in enumerate(o.data.vertices) if i%50==0]
mn=Vector((min(p.x for p in pts),min(p.y for p in pts),min(p.z for p in pts))); mx=Vector((max(p.x for p in pts),max(p.y for p in pts),max(p.z for p in pts)))
s=1.99/(mx.z-mn.z); c=(mn+mx)/2
root.scale=(s,s,s); root.location=(-c.x*s,-c.y*s,-mn.z*s); bpy.context.view_layer.update()
# 左手（画面右侧）= +X 端最远的点附近
pts=[o.matrix_world@v.co for o in ms for i,v in enumerate(o.data.vertices) if i%20==0]
tip=max(pts,key=lambda p:p.x); hand=[p for p in pts if (p-tip).length<0.22]
hc=sum(hand,Vector())/len(hand)
sc=bpy.context.scene; sc.render.engine='BLENDER_WORKBENCH'
sh=sc.display.shading; sh.light='STUDIO'; sh.color_type='SINGLE'; sh.single_color=(0.8,0.7,0.62); sh.show_cavity=True
sh.background_type='VIEWPORT'; sh.background_color=(1,1,1)
sc.render.resolution_x=sc.render.resolution_y=700
cam=bpy.data.objects.new('c',bpy.data.cameras.new('c')); sc.collection.objects.link(cam); sc.camera=cam
cam.data.type='ORTHO'; cam.data.ortho_scale=0.3
for name,d in (('前',Vector((0,-1,0))),('外侧',Vector((1,0,0))),('下',Vector((0.3,-0.3,-1)).normalized()),('后',Vector((0,1,0)))):
    cam.location=hc+d*2; cam.rotation_euler=(-d).to_track_quat('-Z','Y' if abs(d.z)<0.9 else 'X').to_euler()
    sc.render.filepath=f'{out}_{name}.png'; bpy.ops.render.render(write_still=True)
print('DONE',tuple(round(x,3) for x in hc))
