"""UV 统计（同一口径比 Tripo 原 UV 和成品 UV）：一条边两侧 UV 不连续算接缝；按接缝分出 UV 岛；
UV 面积占比 = 所有面 UV 面积之和；面积拉伸 = UV 面积/3D 面积 偏离中位数 2 倍以上的面占比（头像的脸故意放大 1.6 倍，也算进去了）。
用法: Blender -b --factory-startup --python UV统计.py -- <输出.json> <名字> <模型> [<名字> <模型> ...]"""
import bpy, bmesh, sys, json, numpy as np
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent)); from 模型文件 import import_any
res={}
a=sys.argv[sys.argv.index('--')+1:]; out=a[0]
for name,src in zip(a[1::2],a[2::2]):
    [bpy.data.objects.remove(x) for x in list(bpy.data.objects)]
    o=[x for x in import_any(src) if x.type=='MESH'][0]; me=o.data
    bm=bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=1e-5); uvk=bm.loops.layers.uv.active
    seam=0
    for e in bm.edges:
        if len(e.link_loops)!=2: continue
        l1,l2=e.link_loops
        a1,b1=l1[uvk].uv,l1.link_loop_next[uvk].uv
        a2,b2=(l2[uvk].uv,l2.link_loop_next[uvk].uv) if l2.vert==l1.vert else (l2.link_loop_next[uvk].uv,l2[uvk].uv)
        if (a1-a2).length>1e-5 or (b1-b2).length>1e-5: e.seam=True; seam+=1
    seen=set(); isl=0
    for f in bm.faces:
        if f.index in seen: continue
        isl+=1; st=[f]; seen.add(f.index)
        while st:
            x=st.pop()
            for e in x.edges:
                if e.seam or len(e.link_faces)!=2: continue
                for g in e.link_faces:
                    if g.index not in seen: seen.add(g.index); st.append(g)
    r=[]; tot=0
    for f in bm.faces:
        p=[l[uvk].uv for l in f.loops]; a2=0.5*abs(sum(p[i].x*p[i-1].y-p[i-1].x*p[i].y for i in range(len(p)))); tot+=a2
        if f.calc_area()>1e-12: r.append(a2/f.calc_area())
    r=np.array(r); r/=np.median(r)
    res[name]={'UV岛':isl,'接缝边':seam,'UV面积占比':round(tot,3),'面积拉伸':round(float(((r>2)|(r<0.5)).mean()),3)}
    print('UVS',name,res[name])
json.dump(res,open(out,'w',encoding='utf-8'),ensure_ascii=False,indent=1)
