# 用法: Blender -b --factory-startup --python 渲染比例模板.py -- <输出目录>
# 渲染后两张侧面按躯干（头顶往下第 2–4 个头）中位 x 平移到画面中线 512（左侧 +37 px，右侧 -36 px）。
import bpy, addon_utils, sys, json, math, numpy as np
addon_utils.enable('bl_ext.blender_org.mpfb', default_set=True)
from bl_ext.blender_org.mpfb.services.humanservice import HumanService
from bl_ext.blender_org.mpfb.services.targetservice import TargetService
out=sys.argv[sys.argv.index('--')+1]
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
d=TargetService.get_default_macro_info_dict()
d.update({"gender":1.0,"muscle":0.65,"height":0.63,"proportions":1.0})
h=HumanService.create_human(macro_detail_dict=d)
bpy.context.view_layer.update()
dg=bpy.context.evaluated_depsgraph_get(); me=h.evaluated_get(dg).to_mesh()
z=np.array([(h.matrix_world@v.co).z for v in me.vertices]); H=float(z.max()-z.min())
h.scale=[s*1.8/H for s in h.scale]; bpy.context.view_layer.update()
me=h.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
co=np.array([tuple(h.matrix_world@v.co) for v in me.vertices]); print('DIMS',np.ptp(co,0).round(3).tolist(),'zmin',round(float(co[:,2].min()),4))
sc=bpy.context.scene
sc.render.engine='BLENDER_WORKBENCH'
sh=sc.display.shading
sh.light='STUDIO'; sh.color_type='SINGLE'; sh.single_color=(0.62,0.62,0.64)
sh.show_object_outline=True; sh.object_outline_color=(0.15,0.15,0.17)
sh.show_cavity=True; sh.cavity_type='WORLD'
sh.background_type='VIEWPORT'; sh.background_color=(1,1,1)
sc.display_settings.display_device='sRGB'; sc.view_settings.view_transform='Standard'
sc.render.resolution_x=1024; sc.render.resolution_y=1536; sc.render.resolution_percentage=100
sc.render.film_transparent=False
cam_data=bpy.data.cameras.new('cam'); cam_data.type='ORTHO'; cam_data.ortho_scale=2.2297
cam=bpy.data.objects.new('cam',cam_data); sc.collection.objects.link(cam); sc.camera=cam
views={'1_前':((0,-10,0.99),(90,0,0)),'2_左侧':((10,0,0.99),(90,0,90)),'3_右侧':((-10,0,0.99),(90,0,-90)),'4_后':((0,10,0.99),(90,0,180))}
for n,(loc,rot) in views.items():
    cam.location=loc; cam.rotation_euler=[math.radians(r) for r in rot]
    sc.render.filepath=f'{out}/{n}.png'; bpy.ops.render.render(write_still=True)
print('DONE')
