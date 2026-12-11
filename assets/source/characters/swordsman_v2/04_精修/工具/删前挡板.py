"""外衣删前挡板。
输入图里外衣腰带以下前面是敞开的（露出袴），Tripo 把两片米色衣襟之间补成了一块深蓝薄板（约 8 mm 厚），
穿上后挡在袴后面，腿一动就会和袴穿插。做法：
1. 从正面打 4 mm 网格的射线，取第一层面的贴图颜色，分成 深蓝 / 米色 / 红 / 其他。
2. 从正中下摆（x=0，z=底+8 cm）开始，在深蓝格子里四邻连通找挡板区域，碰到米色衣襟、红腰带就停；只在腰带以下找。
3. 删掉面心落在这个区域（外扩 1 格）、在前半边（y<-0.02）、颜色是深蓝的面（薄板前后两面都删）。
坐标是 Tripo 外衣自己的坐标（原始、减面、重拓扑版本都一样）。
用法: Blender -b --factory-startup --python 删前挡板.py -- <输入glb> <输出glb>"""
from pathlib import Path
import bpy, bmesh, sys, numpy as np
from collections import deque
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.geometry import barycentric_transform

sys.path.insert(0, str(Path(__file__).resolve().parent)); from 模型文件 import import_any, save_any
argv = sys.argv[sys.argv.index('--') + 1:]
src, dst = argv[:2]
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o)
import_any(src)
ms = [o for o in bpy.context.scene.objects if o.type == 'MESH']
assert len(ms) == 1, len(ms)
o = ms[0]; me = o.data
mw = o.matrix_world.copy()
V = np.array([(mw @ v.co)[:] for v in me.vertices])
lo, hi = V.min(0), V.max(0)
bvh = BVHTree.FromPolygons([Vector(v) for v in V], [list(p.vertices) for p in me.polygons])
uvl = me.uv_layers.active.data


def base_image(mat):
    """沿 Base Color 往上游找第一张贴图（Tripo 重拓扑版中间可能隔着别的节点）。"""
    bs = next(n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    todo = [l.from_node for l in bs.inputs['Base Color'].links]
    while todo:
        n = todo.pop(0)
        if n.type == 'TEX_IMAGE' and n.image:
            return n.image
        todo += [l.from_node for i in n.inputs for l in i.links]


imgs = {}
def pixels(mi):
    if mi not in imgs:
        im = base_image(me.materials[mi]); W, H = im.size
        imgs[mi] = (np.array(im.pixels[:], dtype=np.float32).reshape(H, W, 4)[..., :3], W, H)
    return imgs[mi]


def color_at(fi, p):
    poly = me.polygons[fi]; li = list(poly.loop_indices)
    a, b, c = (Vector(V[me.loops[k].vertex_index]) for k in li[:3])
    ua, ub, uc = (Vector((*uvl[k].uv, 0)) for k in li[:3])
    u, v, _ = barycentric_transform(p, a, b, c, ua, ub, uc)
    px, W, H = pixels(poly.material_index)
    return px[int(np.clip(v * H, 0, H - 1)), int(np.clip(u * W, 0, W - 1))]


def classify(c):
    r, g, b = c
    if r > 0.55 and g > 0.45 and b > 0.3:
        return 2  # 米色
    if r > 0.35 and r > 1.8 * b and g < 0.35:
        return 3  # 红
    if b >= r and (r + g + b) / 3 < 0.4:
        return 1  # 深蓝
    return 0


st = 0.004
xs = np.arange(-0.25, 0.25 + 1e-9, st); zs = np.arange(lo[2], hi[2] * 0.75, st)
CL = np.zeros((len(zs), len(xs)), int)
for j, z in enumerate(zs):
    for i, x in enumerate(xs):
        loc, n, fi, d = bvh.ray_cast(Vector((x, lo[1] - 0.5, z)), Vector((0, 1, 0)))
        if loc is not None and loc.y < 0:
            CL[j, i] = classify(color_at(fi, loc))
# 腰带：x=0 一列从上往下第一段红色的下沿
i0 = int(np.argmin(np.abs(xs)))
red = np.nonzero(CL[:, i0] == 3)[0]
belt_lo = zs[red.max()] if len(red) else hi[2] * 0.6
seed = (int(np.searchsorted(zs, lo[2] + 0.08)), i0)
mask = np.zeros(CL.shape, bool)
if CL[seed] == 1:
    q = deque([seed]); mask[seed] = True
    while q:
        j, i = q.popleft()
        for dj, di in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            a, b = j + dj, i + di
            if 0 <= a < len(zs) and 0 <= b < len(xs) and not mask[a, b] and CL[a, b] == 1 and zs[a] < belt_lo:
                mask[a, b] = True; q.append((a, b))
big = mask.copy()
big[1:] |= mask[:-1]; big[:-1] |= mask[1:]; big[:, 1:] |= mask[:, :-1]; big[:, :-1] |= mask[:, 1:]
print('BELT z', round(float(belt_lo), 3), 'PANEL cells', int(mask.sum()),
      'x', (xs[mask.any(0)].min().round(3), xs[mask.any(0)].max().round(3)) if mask.any() else None,
      'z', (zs[mask.any(1)].min().round(3), zs[mask.any(1)].max().round(3)) if mask.any() else None)
assert mask.sum() > 50, '没找到挡板'

kill = []
for p in me.polygons:
    c = V[list(p.vertices)].mean(0)
    i = int(round((c[0] - xs[0]) / st)); j = int(round((c[2] - zs[0]) / st))
    if 0 <= i < len(xs) and 0 <= j < len(zs) and big[j, i] and c[1] < -0.02:
        if classify(color_at(p.index, Vector(c))) == 1:
            kill.append(p.index)
bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table()
bmesh.ops.delete(bm, geom=[bm.faces[k] for k in kill], context='FACES')
bm.to_mesh(me); bm.free(); me.update()
print('DELETED faces', len(kill), 'of', len(me.polygons) + len(kill))
save_any(dst, image_format='JPEG')
print('DONE', dst)
