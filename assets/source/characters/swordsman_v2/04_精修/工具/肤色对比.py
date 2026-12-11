"""肤色对比特写：打开组装好的 剑士_整套.blend，拍脸、右手、双脚三张（Workbench 棚灯，白底）。
用法: Blender -b <剑士_整套.blend> --python 肤色对比.py -- <输出前缀> → <前缀>_<脸|手|脚>.png"""
import bpy, sys, math
from mathutils import Vector
a=sys.argv[sys.argv.index('--')+1:]; out=a[0]
sc=bpy.context.scene; sc.render.engine='BLENDER_WORKBENCH'; sh=sc.display.shading
sh.light='STUDIO'; sh.color_type='TEXTURE'; sh.show_object_outline=False; sh.background_type='VIEWPORT'; sh.background_color=(1,1,1)
sc.view_settings.view_transform='Standard'
cam=bpy.data.objects.new('c',bpy.data.cameras.new('c')); sc.collection.objects.link(cam); sc.camera=cam; cam.data.type='ORTHO'
sc.render.resolution_x=sc.render.resolution_y=600
V={'脸':((0,0,1.66),0.32,(0.15,-1,0.05)),'手':((0.60,-0.12,1.02),0.30,(0.35,-1,0.1)),'脚':((0,-0.05,0.12),0.55,(0.15,-1,0.35))}
for n,(c,s,d) in V.items():
    d=Vector(d).normalized(); cam.data.ortho_scale=s; cam.location=Vector(c)+d*5; cam.rotation_euler=(-d).to_track_quat('-Z','Y').to_euler()
    sc.render.filepath=f'{out}_{n}.png'; bpy.ops.render.render(write_still=True)
