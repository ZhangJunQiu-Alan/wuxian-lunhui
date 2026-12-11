"""外衣后领特写（验收用）：从后上方和正上方、平光（不加高光，只看贴图和形状）渲染几个版本。
用法: Blender -b --factory-startup --python 后领特写.py -- <输出前缀> <模型1> [<模型2> ...] → <前缀>_<序号>_<后上|正上>.png"""
import bpy, sys, mathutils, numpy as np
from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parent)); from 模型文件 import import_any
a=sys.argv[sys.argv.index('--')+1:]; out=a[0]
sc=bpy.context.scene; sc.render.engine='BLENDER_WORKBENCH'; sh=sc.display.shading; sh.light='FLAT'; sh.color_type='TEXTURE'
sc.render.resolution_x=sc.render.resolution_y=700
for j,src in enumerate(a[1:]):
    [bpy.data.objects.remove(x) for x in list(bpy.data.objects)]
    ms=[x for x in import_any(src) if x.type=='MESH']
    P=np.concatenate([np.array([(m.matrix_world@v.co)[:] for v in m.data.vertices]) for m in ms])
    top=P[:,2].max(); c=mathutils.Vector(((P[:,0].min()+P[:,0].max())/2,(P[:,1].min()+P[:,1].max())/2,top-0.08))
    cam=bpy.data.objects.new('c',bpy.data.cameras.new('c')); sc.collection.objects.link(cam); sc.camera=cam; cam.data.type='ORTHO'; cam.data.ortho_scale=0.55
    for n,d in {'后上':(0,1,1.0),'正上':(0,0.15,1)}.items():
        d=mathutils.Vector(d).normalized(); cam.location=c+d*5; cam.rotation_euler=(-d).to_track_quat('-Z','Y').to_euler()
        sc.render.filepath=f'{out}_{j}_{n}.png'; bpy.ops.render.render(write_still=True)
