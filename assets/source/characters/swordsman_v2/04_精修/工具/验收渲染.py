"""第 04 步验收用的渲染和数字（Blender 部分，拼图在 制作验收图.py）。
每件（成品/ 里的低面数版）：
- 剪影保留：和第 03 步高面数版在同一个正交相机下渲染正、左、后、右四张剪影，算重合度（IoU）。
- 布线：成品 .blend 里的四边面网格，用 Wireframe 修改器画青色线，叠在贴图模型上渲染正面、背面。
- 接缝：UV 接缝（一条边两侧面的 UV 不连续）转成红色管子，叠在贴图模型上渲染四个方向。
- 贴图对比：第 03 步高面数和成品同一相机渲染四个方向。
- UV：导出每个面的 UV 多边形（JSON）和贴图，给 制作验收图.py 画 UV 布局。
用法: Blender -b --factory-startup --python 验收渲染.py -- <输出目录>"""
import bpy, bmesh, sys, json, math, numpy as np
from pathlib import Path
from mathutils import Vector
sys.path.insert(0, str(Path(__file__).resolve().parent)); from 模型文件 import import_any

S4 = Path(__file__).resolve().parents[1]; SW = S4.parent
OUT = Path(sys.argv[sys.argv.index('--') + 1]); OUT.mkdir(parents=True, exist_ok=True)
HI = SW / '03_初始建模/Tripo原始导出/减面'
PIECES = {'身_外衣': S4 / '工作/身_外衣_高面数_删挡板.glb', '腿_袴': HI / '腿_袴_候选1.glb',
          '脚_绑腿草鞋': HI / '脚_绑腿草鞋_候选1.glb', '头_头发': HI / '头_头发_候选1.glb',
          '素体': S4 / '工作/素体_候选1_手臂对袖口.glb'}
sc = bpy.context.scene
sc.render.engine = 'BLENDER_WORKBENCH'; sh = sc.display.shading
cam = None


def reset():
    global cam
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
    cam.data.type = 'ORTHO'


def load(path):
    ms = [o for o in import_any(path) if o.type == 'MESH']
    return ms


def bbox(ms):
    P = np.concatenate([np.array([(o.matrix_world @ v.co)[:] for v in o.data.vertices]) for o in ms])
    return P.min(0), P.max(0)


VIEWS = {'正': (0, -1, 0), '左': (1, 0, 0), '后': (0, 1, 0), '右': (-1, 0, 0)}


def aim(d, c, scale):
    d = Vector(d).normalized(); cam.location = Vector(c) + d * 10
    cam.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler(); cam.data.ortho_scale = scale


def alpha(path):
    im = bpy.data.images.load(str(path)); W, H = im.size
    a = np.array(im.pixels[:], dtype=np.float32).reshape(H, W, 4)[..., 3] > 0.5
    bpy.data.images.remove(im); return a


stats = {}
for name, hi_path in PIECES.items():
    lo_path = S4 / '成品' / f'{name}.blend'
    reset()
    lo = load(lo_path); hi = load(hi_path)
    if name == '素体':   # 高面数素体带头，低面数已去头：按低面数的最高点截掉高面数的头再比
        zmax = bbox(lo)[1][2]
        for o in hi:
            bm = bmesh.new(); bm.from_mesh(o.data)
            bmesh.ops.delete(bm, geom=[v for v in bm.verts if (o.matrix_world @ v.co).z > zmax + 0.002], context='VERTS')
            bm.to_mesh(o.data); bm.free()
    mn, mx = bbox(lo); c = (mn + mx) / 2; scale = float((mx - mn).max()) * 1.1
    sc.render.resolution_x = sc.render.resolution_y = 600
    sc.render.film_transparent = True; sh.light = 'FLAT'; sh.color_type = 'SINGLE'
    iou = {}
    for v, d in VIEWS.items():
        aim(d, c, scale); m = {}
        for who, objs, other in (('hi', hi, lo), ('lo', lo, hi)):
            for o in objs: o.hide_render = False
            for o in other: o.hide_render = True
            p = OUT / f'_a_{who}.png'; sc.render.filepath = str(p); bpy.ops.render.render(write_still=True); m[who] = alpha(p); p.unlink()
        iou[v] = round(float((m['hi'] & m['lo']).sum() / (m['hi'] | m['lo']).sum()), 3)
    # 贴图对比：第 03 步高面数 / 成品，同一相机
    sc.render.film_transparent = False; sh.light = 'STUDIO'; sh.color_type = 'TEXTURE'
    for v, d in VIEWS.items():
        aim(d, c, scale)
        for who, objs, other in (('03', hi, lo), ('04', lo, hi)):
            for o in objs: o.hide_render = False
            for o in other: o.hide_render = True
            sc.render.filepath = str(OUT / f'对比_{name}_{who}_{v}.png'); bpy.ops.render.render(write_still=True)
    for o in lo: o.hide_render = False
    for o in hi:
        bpy.data.objects.remove(o)
    # 线框
    o = lo[0]; me = o.data
    tris = sum(len(p.vertices) - 2 for p in me.polygons)
    quads = sum(len(p.vertices) == 4 for p in me.polygons); others = len(me.polygons) - quads
    wire = me.copy()
    wo = bpy.data.objects.new('wire', wire); sc.collection.objects.link(wo); wo.matrix_world = o.matrix_world
    md = wo.modifiers.new('w', 'WIREFRAME'); md.thickness = scale * 0.0022; md.use_replace = True
    wm = bpy.data.materials.new('线'); wm.diffuse_color = (0.0, 0.95, 1.0, 1); wire.materials.clear(); wire.materials.append(wm)
    sc.render.film_transparent = False; sh.light = 'STUDIO'; sh.color_type = 'TEXTURE'
    sc.render.resolution_x = sc.render.resolution_y = 1000
    for v in VIEWS:
        aim(VIEWS[v], c, scale)
        sc.render.filepath = str(OUT / f'布线_{name}_{v}.png'); bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(wo)
    # UV 接缝
    bm = bmesh.new(); bm.from_mesh(me); uvk = bm.loops.layers.uv.active
    seam = []
    for e in bm.edges:
        if len(e.link_loops) != 2:
            continue
        l1, l2 = e.link_loops
        a1, b1 = l1[uvk].uv, l1.link_loop_next[uvk].uv
        if l2.vert == l1.vert:
            a2, b2 = l2[uvk].uv, l2.link_loop_next[uvk].uv
        else:
            a2, b2 = l2.link_loop_next[uvk].uv, l2[uvk].uv
        if (a1 - a2).length > 1e-5 or (b1 - b2).length > 1e-5:
            seam.append((e.verts[0].index, e.verts[1].index))
    bm.free()
    used = sorted({i for ed in seam for i in ed}); remap = {i: k for k, i in enumerate(used)}
    sm = bpy.data.meshes.new('seam'); sm.from_pydata([me.vertices[i].co[:] for i in used], [(remap[a], remap[b]) for a, b in seam], [])
    so = bpy.data.objects.new('seam', sm); sc.collection.objects.link(so); so.matrix_world = o.matrix_world
    bpy.ops.object.select_all(action='DESELECT'); so.select_set(True); bpy.context.view_layer.objects.active = so
    bpy.ops.object.convert(target='CURVE'); so.data.bevel_depth = scale * 0.0025
    smat = bpy.data.materials.new('接缝'); smat.diffuse_color = (1.0, 0.08, 0.08, 1); so.data.materials.append(smat)
    for v in VIEWS:
        aim(VIEWS[v], c, scale)
        sc.render.filepath = str(OUT / f'接缝_{name}_{v}.png'); bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(so)
    # UV 和贴图
    me = o.data; uvl = me.uv_layers.active.data
    polys = [[list(uvl[li].uv) for li in p.loop_indices] for p in me.polygons]
    json.dump(polys, open(OUT / f'UV_{name}.json', 'w'))
    bs = next(n for n in me.materials[0].node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    img = bs.inputs['Base Color'].links[0].from_node.image
    img.filepath_raw = str(OUT / f'贴图_{name}.png'); img.file_format = 'PNG'; img.save()
    stats[name] = {'三角面': tris, '接缝边': len(seam), '面': {'四边面': quads, '三角面': others, '四边面占比': round(quads / (quads + others), 3)}, '贴图': list(img.size), '剪影重合度(和第03步高面数比)': iou}
    print('PIECE', name, json.dumps(stats[name], ensure_ascii=False))
json.dump(stats, open(OUT / '统计.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('DONE')
