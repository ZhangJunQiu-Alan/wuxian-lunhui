"""外衣后领补洞。
外衣背面输入图没有头，毛领中间画了一个深色领口；正面图另有 V 领。Tripo 两个都做了：
脖子后面毛领顶面突然断开，往下是一道约 7 cm 的断崖和一条约 3 cm 深的沟，贴图是深色，从后上方看像个洞。
做法：从上往下打一张 2 mm 网格的高度图，逐列（沿 x）找断崖，把断崖前 12 mm 到沟后沿之间的表面
压成一个斜坡；斜坡上原来深色的三角面，UV 改投到贴图里一块毛皮上。只动这一块，坐标、朝向不变。
用法: Blender -b --factory-startup --python 补后领.py -- <输入glb> <输出glb> [--只改形状] [--起伏 <米>]
--起伏：斜坡中间往上拱（沿坡 sin 形，左右两端收），再加几毫米的随机高低，看起来像一团毛而不是一个光滑的坑。
（第 04 步给重拓扑的低面数版用 --只改形状：UV 不动，颜色从补好的高面数版烘焙过来；输入输出可以是 .fbx/.blend，保留四边面。）"""
import bpy, sys, numpy as np, mathutils
from mathutils.bvhtree import BVHTree
from mathutils.geometry import barycentric_transform

from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / '04_精修/工具')); from 模型文件 import import_any, save_any
_a = sys.argv[sys.argv.index('--') + 1:]; src, dst = _a[:2]; SHAPE_ONLY = '--只改形状' in _a
BUMP = float(_a[_a.index('--起伏') + 1]) if '--起伏' in _a else 0.0
for ob in list(bpy.data.objects):
    bpy.data.objects.remove(ob)
import_any(src)
ms = [ob for ob in bpy.context.scene.objects if ob.type == 'MESH']
assert len(ms) == 1, len(ms)
o = ms[0]; me = o.data
assert o.matrix_world == mathutils.Matrix.Identity(4)
V = np.array([v.co[:] for v in me.vertices])
zt = V[:, 2].max()
bvh = BVHTree.FromObject(o, bpy.context.evaluated_depsgraph_get())

st = 0.002
xs = np.arange(-0.15, 0.15 + 1e-9, st); ys = np.arange(-0.06, 0.16 + 1e-9, st)
H = np.full((len(ys), len(xs)), np.nan); HF = np.full(H.shape, -1); HL = {}
for j, y in enumerate(ys):
    for i, x in enumerate(xs):
        loc, n, idx, d = bvh.ray_cast(mathutils.Vector((x, y, zt + 0.05)), mathutils.Vector((0, 0, -1)))
        if loc is not None:
            H[j, i] = loc.z; HF[j, i] = idx; HL[j, i] = loc

# 逐列找断崖
T = np.full(H.shape, np.nan); FUR = np.zeros(H.shape, bool); SS = np.zeros(H.shape)
jmin, jmax = np.searchsorted(ys, 0.0), np.searchsorted(ys, 0.14)
for i in range(len(xs)):
    if abs(xs[i]) > 0.1:
        continue
    col = H[:, i]
    ok = ~np.isnan(col) & (col > zt - 0.12)
    start = jmin
    for j in range(jmin, np.searchsorted(ys, 0.07)):
        if not ok[j]:
            start = j + 1  # 领口（脖子穿过的洞）后沿之后才开始找
    best, bj = 0.0, -1
    for j in range(max(start, np.searchsorted(ys, 0.05)), np.searchsorted(ys, 0.12)):
        if ok[j] and ok[j + 1] and col[j] - col[j + 1] > best:
            best, bj = col[j] - col[j + 1], j
    if best < 0.03:
        continue
    seg = col[bj + 1:bj + 21]
    if np.isnan(seg).any():
        continue
    k = bj + 1 + int(np.argmin(seg))
    while k + 1 < len(ys) and ok[k + 1] and col[k + 1] > col[k] + 0.0005:
        k += 1
    ja = max(bj - 6, start)
    za, zb = col[ja], col[k]
    for jj in range(ja, k + 1):
        T[jj, i] = za + (zb - za) * (ys[jj] - ys[ja]) / (ys[k] - ys[ja]); SS[jj, i] = (ys[jj] - ys[ja]) / (ys[k] - ys[ja])
        FUR[jj, i] = jj > bj - 2
R = ~np.isnan(T)
# 沿 x 平滑，避免相邻列斜坡错位
T2 = T.copy()
for j in range(len(ys)):
    for i in range(len(xs)):
        if R[j, i]:
            w = [T[j, ii] for ii in range(max(0, i - 2), min(len(xs), i + 3)) if R[j, ii]]
            T2[j, i] = float(np.mean(w))
T = T2
print('COLS', int(R.any(0).sum()), 'CELLS', int(R.sum()), 'x', xs[R.any(0)].min().round(3), xs[R.any(0)].max().round(3))

# 移动顶点
moved = np.zeros(len(V), bool); fur_v = np.zeros(len(V), bool)
xr = xs[R.any(0)]; rng = np.random.default_rng(7)
gi = np.rint((V[:, 0] - xs[0]) / st).astype(int); gj = np.rint((V[:, 1] - ys[0]) / st).astype(int)
inside = (gi >= 0) & (gi < len(xs)) & (gj >= 0) & (gj < len(ys))
deepest = []
for vi in np.nonzero(inside)[0]:
    j, i = gj[vi], gi[vi]
    if not R[j, i]:
        continue
    t = T[j, i]; z = V[vi, 2]
    if t - 0.085 < z < t + 0.05:
        deepest.append(t - z)
        if BUMP:
            wx = max(0.0, np.sin(np.pi * (xs[i] - xr.min()) / max(xr.max() - xr.min(), 1e-6))) ** 0.5
            t += BUMP * np.sin(np.pi * SS[j, i]) * wx
            if SHAPE_ONLY:          # 低面数版再加几毫米随机高低（高面数版只是烘焙的颜色来源，不加）
                t += float(np.clip(rng.normal(0, 0.003), -0.006, 0.006)) * wx
        me.vertices[vi].co.z = t
        moved[vi] = True; fur_v[vi] = FUR[j, i]
print('MOVED', int(moved.sum()), 'max lift', round(max(deepest), 3), 'max drop', round(-min(deepest), 3))

if SHAPE_ONLY:
    me.update()
    save_any(dst, image_format='JPEG')
    print('DONE', dst, '(只改形状)')
    sys.exit(0)

# 从毛领顶面取一块毛皮贴图，做成单独的平铺材质
mat = o.material_slots[0].material
img = next(nd.image for nd in mat.node_tree.nodes if nd.type == 'TEX_IMAGE' and nd.image and nd.image.colorspace_settings.name != 'Non-Color')
W, Hh = img.size
px = np.array(img.pixels[:], dtype=np.float32).reshape(Hh, W, 4)
uvl = me.uv_layers.active.data
def hit_uv(j, i):
    p = me.polygons[HF[j, i]]
    a, b, c = (me.vertices[me.loops[li].vertex_index].co for li in p.loop_indices[:3])
    ua, ub, uc = (mathutils.Vector((*uvl[li].uv, 0)) for li in p.loop_indices[:3])
    return np.array(barycentric_transform(HL[j, i], a, b, c, ua, ub, uc)[:2])
samples, dens = [], []
for j in range(len(ys) - 1):
    for i in range(len(xs)):
        if 0.045 < ys[j] < 0.075 and abs(xs[i]) < 0.07 and not np.isnan(H[j, i]) and H[j, i] > zt - 0.04:
            u = hit_uv(j, i); samples.append(u)
            if not np.isnan(H[j + 1, i]) and HF[j + 1, i] >= 0:
                du = np.linalg.norm(hit_uv(j + 1, i) - u) * W / st
                if du < 0.02 * W / st:
                    dens.append(du)
ppm = float(np.median(dens))  # 贴图每米像素
cols = np.array([px[min(Hh - 1, int(v * Hh)), min(W - 1, int(u * W)), :3] for u, v in samples])
ref = np.median(cols, 0)
# 只取整块都是毛皮颜色的 24px 小块，随机拼成一张 256px 贴图（区域本身不到 256px，不需要平铺）
K = 24
good = []
for u, v in samples:
    cx, cy = int(u * W), int(v * Hh)
    if K <= cx < W - K and K <= cy < Hh - K:
        blk = px[cy - K // 2:cy + K // 2, cx - K // 2:cx + K // 2, :3]
        if (np.linalg.norm(blk - ref, axis=-1) < 0.25).mean() >= 0.98:
            good.append(blk)
print('FUR ref', ref.round(3), 'px/m', round(ppm), 'blocks', len(good))
assert len(good) >= 8, '纯毛皮小块太少'
rng = np.random.default_rng(7)
N, step = 256, K - 8
acc = np.zeros((N + K, N + K, 3)); wsum = np.zeros((N + K, N + K, 1))
ramp = np.minimum(1, (np.minimum(np.arange(K), K - 1 - np.arange(K)) + 1) / 8.0)
wk = (ramp[:, None] * ramp[None, :])[..., None]
for yy in range(0, N, step):
    for xx in range(0, N, step):
        blk = good[rng.integers(len(good))]
        acc[yy:yy + K, xx:xx + K] += blk * wk; wsum[yy:yy + K, xx:xx + K] += wk
tex = (acc / np.maximum(wsum, 1e-6))[:N, :N]
sw = bpy.data.images.new('毛皮补丁', N, N)
sw.pixels[:] = np.concatenate([tex, np.ones((N, N, 1))], -1).astype(np.float32).ravel()
sw.pack()
S2 = N
fm = bpy.data.materials.new('毛皮补丁'); fm.use_nodes = True
bs = fm.node_tree.nodes['Principled BSDF']; bs.inputs['Roughness'].default_value = 0.85
tx = fm.node_tree.nodes.new('ShaderNodeTexImage'); tx.image = sw; tx.extension = 'REPEAT'
fm.node_tree.links.new(tx.outputs['Color'], bs.inputs['Base Color'])
me.materials.append(fm); fmi = len(me.materials) - 1

# 斜坡上原来深色的面换成毛皮材质，平面投影，密度和原贴图一样
fur_faces = [p for p in me.polygons if sum(moved[v] for v in p.vertices) >= 2 and any(fur_v[v] for v in p.vertices)]
F0 = np.array([me.vertices[v].co[:2] for p in fur_faces for v in p.vertices]).min(0)
for p in fur_faces:
    p.material_index = fmi
    for li in p.loop_indices:
        co = me.vertices[me.loops[li].vertex_index].co
        uvl[li].uv = (0.02 + (co.x - F0[0]) * ppm / S2, 0.02 + (co.y - F0[1]) * ppm / S2)
P = np.array([me.vertices[v].co[:] for p in fur_faces for v in p.vertices])
print('FUR FACES', len(fur_faces), 'x', P[:, 0].min().round(3), P[:, 0].max().round(3), 'y', P[:, 1].min().round(3), P[:, 1].max().round(3))
me.update()
bpy.ops.export_scene.gltf(filepath=dst, export_format='GLB', export_image_format='JPEG', export_jpeg_quality=92)
print('DONE', dst)
