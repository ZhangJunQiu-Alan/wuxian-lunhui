"""把 Tripo 按件出的模型摆到第 02 步素体（候选 1）上，检查合身，出图。
用法: Blender -b --factory-startup --python 摆件.py -- '<json>'
json:
  base       素体 GLB
  no_base    true 时不放素体（整套对照用）
  base_tex   素体换用的底色贴图（可省）
  set        这一套的名字（出图文件夹名）
  pieces     [{"name": "身_外衣", "glb": 路径, "inputs": 输入图文件夹(可省)}, ...]
  out        输出目录
  fixed      可省：第 03 步的 摆放.json，按里面的变换摆件，不做头像贴合和前后套合（第 04 步低面数版用）
  export     可省：{"dir": 目录, "base": 素体三角面, "件名": 三角面, ...}；导出每件和整套的减面预览 GLB（贴图 1024），给验收网页用
做法：
  1. 素体按第 02 步归一化（总高 1.99 m，脚底 z=0），再按正面、左侧剪影和素体四视图的最佳平移，对齐到比例模板坐标。
  2. 每件按 检查/目标包围盒.json 缩放（正面宽、高两个比例取平均）、平移到目标包围盒中心。
  3. 每件用自己画框的相机渲染四视图剪影，和输入图比 IoU、残余平移，出对比图（灰=都有，红=只有输入图，蓝=只有模型）。
  2b. 头像按皮肤对齐素体的头；2c. 袴、外衣前后平移、加厚，套在里层外面。
  4. 穿戴：有头像就删掉素体脖子以上，有绑腿草鞋就删掉素体膝下；出模板四视图、斜前方、游戏镜头。
"""
import bpy, bmesh, sys, json, math
from pathlib import Path
import numpy as np
from mathutils import Vector, Matrix

A = json.loads(sys.argv[sys.argv.index('--') + 1])
S3 = Path(__file__).resolve().parents[1]
SW = S3.parent
OUT = Path(A['out']); OUT.mkdir(parents=True, exist_ok=True)
FR = json.load(open(S3 / '输入底图/画框.json', encoding='utf-8'))
TG = json.load(open(S3 / '检查/目标包围盒.json', encoding='utf-8'))
PPM = 688.9
VIEWS = ['1_前', '2_左侧', '3_右侧', '4_后']
FULL = {'x0': 0, 'y0': 0, '宽': 1024, '高': 1536, '输出': [1024, 1536], '放大': 1.0}
stats = {'套': A['set'], '件': {}}

for o in list(bpy.data.objects):
    bpy.data.objects.remove(o)
sc = bpy.context.scene


def import_glb(path, name):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(path))
    new = [o for o in bpy.data.objects if o not in before]
    root = bpy.data.objects.new(name, None); sc.collection.objects.link(root)
    for o in new:
        if o.parent is None:
            o.parent = root
    bpy.context.view_layer.update()
    return root, [o for o in new if o.type == 'MESH']


def world_bbox(meshes):
    bpy.context.view_layer.update()
    pts = [o.matrix_world @ Vector(c) for o in meshes for c in o.bound_box]
    mn = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    mx = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    return mn, mx


def tri_count(meshes):
    n = 0
    dg = bpy.context.evaluated_depsgraph_get()
    for o in meshes:
        me = o.evaluated_get(dg).to_mesh(); me.calc_loop_triangles(); n += len(me.loop_triangles)
        o.evaluated_get(dg).to_mesh_clear()
    return n


# ---------- 渲染设置 ----------
sc.render.engine = 'BLENDER_WORKBENCH'
sh = sc.display.shading
sh.light = 'STUDIO'; sh.color_type = 'TEXTURE'; sh.show_object_outline = False
sc.view_settings.view_transform = 'Standard'
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
cam.data.type = 'ORTHO'
VIEW_ROT = {'1_前': ((0, -10), (90, 0, 0)), '2_左侧': ((10, 0), (90, 0, 90)),
            '3_右侧': ((-10, 0), (90, 0, -90)), '4_后': ((0, 10), (90, 0, 180))}


def frame_cam(view, fr):
    """画框 fr 在模板坐标里；相机正对画框中心。"""
    cx = fr['x0'] + fr['宽'] / 2; cy = fr['y0'] + fr['高'] / 2
    h = (cx - 512) / PPM; z = (1450 - cy) / PPM
    (px, py), rot = VIEW_ROT[view]
    # 画面右方向：前 +X，左侧 +Y，右侧 -Y，后 -X
    right = {'1_前': Vector((1, 0, 0)), '2_左侧': Vector((0, 1, 0)), '3_右侧': Vector((0, -1, 0)), '4_后': Vector((-1, 0, 0))}[view]
    cam.location = Vector((px, py, z)) + right * h
    cam.rotation_euler = [math.radians(r) for r in rot]
    cam.data.ortho_scale = max(fr['宽'], fr['高']) / PPM
    sc.render.resolution_x, sc.render.resolution_y = fr['输出']


def render(path, transparent=False):
    sc.render.film_transparent = transparent
    sh.background_type = 'VIEWPORT'; sh.background_color = (1, 1, 1)
    sc.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)


def alpha_mask(path):
    img = bpy.data.images.load(str(path))
    a = np.array(img.pixels[:], dtype=np.float32).reshape(img.size[1], img.size[0], 4)[::-1, :, 3]
    bpy.data.images.remove(img)
    return a > 0.5


def input_mask(path, size):
    img = bpy.data.images.load(str(path))
    w, h = img.size
    p = np.array(img.pixels[:], dtype=np.float32).reshape(h, w, 4)[::-1, :, :3]
    bpy.data.images.remove(img)
    m = p.min(2) < 235 / 255
    if (w, h) != tuple(size):  # 方图 1254 → 1024：最近邻缩放蒙版
        yi = (np.arange(size[1]) * h / size[1]).astype(int); xi = (np.arange(size[0]) * w / size[0]).astype(int)
        m = m[yi][:, xi]
    return m


def best_shift(inp, mod, rng=120, step=2, vr=0):
    best = (-1, 0, 0)
    for dy in range(-vr, vr + 1, 2) if vr else [0]:
        mv = np.roll(mod, dy, 0)
        for dx in range(-rng, rng + 1, step):
            m2 = np.roll(mv, dx, 1)
            iou = (inp & m2).sum() / max((inp | m2).sum(), 1)
            if iou > best[0]:
                best = (iou, dx, dy)
    return best


def overlay(inp, mod, path):
    img = np.full(inp.shape + (3,), 255, np.uint8)
    img[inp & mod] = (150, 150, 150); img[inp & ~mod] = (220, 40, 40); img[~inp & mod] = (40, 80, 220)
    h, w = inp.shape
    im = bpy.data.images.new('ov', w, h)
    rgba = np.concatenate([img[::-1].astype(np.float32) / 255, np.ones((h, w, 1), np.float32)], 2)
    im.pixels[:] = rgba.ravel(); im.filepath_raw = str(path); im.file_format = 'PNG'; im.save()
    bpy.data.images.remove(im)


# ---------- 1. 素体 ----------
if A.get('no_base'):
    base = bpy.data.objects.new('base', None); sc.collection.objects.link(base); base_meshes = []
else:
    base, base_meshes = import_glb(A['base'], 'base')
if not A.get('no_base') and A.get('base_root'):
    # 第 04 步：素体改过姿势（手臂），剪影变了，不再重新对齐，直接用第 03 步的变换
    base.matrix_world = Matrix(json.load(open(A['base_root'], encoding='utf-8'))['base']['root']); bpy.context.view_layer.update()
    if A.get('base_tex'):
        img = bpy.data.images.load(A['base_tex'])
        for m in bpy.data.materials:
            if m.use_nodes:
                for n in m.node_tree.nodes:
                    if n.type == 'TEX_IMAGE' and n.image and any(l.to_socket.name == 'Base Color' for l in n.outputs['Color'].links):
                        n.image = img
    stats['素体对齐'] = {'沿用': A['base_root']}
elif not A.get('no_base'):
    mn, mx = world_bbox(base_meshes)
    s = 1.99 / (mx.z - mn.z); c = (mn + mx) / 2
    base.scale = (s, s, s); base.location = (-c.x * s, -c.y * s, -mn.z * s)
    bpy.context.view_layer.update()
    if A.get('base_tex'):
        img = bpy.data.images.load(A['base_tex'])
        for m in bpy.data.materials:
            if m.use_nodes:
                for n in m.node_tree.nodes:
                    if n.type == 'TEX_IMAGE' and n.image and any(l.to_socket.name == 'Base Color' for l in n.outputs['Color'].links):
                        n.image = img
    # 第 02 步按「含发髻总高 1.99 m」归一化；Tripo 的发髻比正面输入图矮，素体整体大了约 3%。
    # 这里改成：去掉发髻（模板 y<200 的行）后，按正面、左侧剪影找最佳等比缩放（绕脚底原点）和水平平移，脚底不动。
    masks = {}
    for v in ['1_前', '2_左侧']:
        frame_cam(v, FULL); p = OUT / f'_素体_{v}.png'; render(p, True)
        masks[v] = (input_mask(SW / f'01_美术规范/素体四视图/{v}.png', FULL['输出']), alpha_mask(p)); p.unlink()
    def scaled(m, k):
        h, w = m.shape
        ys = np.clip(np.round(1450 + (np.arange(h) - 1450) / k).astype(int), 0, h - 1)
        xs = np.clip(np.round(512 + (np.arange(w) - 512) / k).astype(int), 0, w - 1)
        return m[ys][:, xs]
    def fit(k):
        tot, shf = 0, {}
        for v, (inp, mod) in masks.items():
            a, b = inp.copy(), scaled(mod, k)
            a[:200] = False; b[:200] = False
            a, b = a[::4, ::4], b[::4, ::4]
            iou, dx, _ = best_shift(a, b, rng=30, step=1)
            tot += iou; shf[v] = (iou, dx * 4)
        return tot, shf
    best = max(((fit(k), k) for k in np.arange(0.92, 1.0501, 0.005)), key=lambda r: r[0][0])
    (_, shf), k = best
    base.scale = tuple(x * k for x in base.scale); base.location = base.location * k
    base.location.x += shf['1_前'][1] / PPM
    base.location.y += shf['2_左侧'][1] / PPM
    bpy.context.view_layer.update()
    mn, mx = world_bbox(base_meshes)
    stats['素体对齐'] = {'缩放(相对第02步)': round(float(k), 3), '含发髻总高m': round(mx.z - mn.z, 3),
                       **{v: {'去发髻IoU(1/4分辨率)': round(float(i), 3), '平移px': int(dx)} for v, (i, dx) in shf.items()}}

# ---------- 2. 摆件 ----------
pieces = []
FIXED = json.load(open(A['fixed'], encoding='utf-8')) if A.get('fixed') else None
for pc in A['pieces']:
    root, meshes = import_glb(pc['glb'], pc['name'])
    mn, mx = world_bbox(meshes)
    t = TG[pc['name']]
    tw = t['x'][1] - t['x'][0]; td = t['y'][1] - t['y'][0]; th = t['z'][1] - t['z'][0]
    size = mx - mn
    r = {'x': tw / size.x, 'y': td / size.y, 'z': th / size.z}
    k = (r['x'] + r['z']) / 2
    root.scale = (k, k, k); bpy.context.view_layer.update()
    mn, mx = world_bbox(meshes)
    cur = (mn + mx) / 2
    tgt = Vector(((t['x'][0] + t['x'][1]) / 2, (t['y'][0] + t['y'][1]) / 2, (t['z'][0] + t['z'][1]) / 2))
    root.location += tgt - cur; bpy.context.view_layer.update()
    if FIXED:   # 第 04 步：按第 03 步存下的变换摆（低面数版和高面数版坐标一样），后面的头像贴合、前后套合都跳过
        root.matrix_world = Matrix(FIXED[pc['name']]['root']); bpy.context.view_layer.update()
    pieces.append((pc, root, meshes))
    stats['件'][pc['name']] = {'文件': Path(pc['glb']).name, '三角面': tri_count(meshes),
                               '各轴比例': {a: round(v, 4) for a, v in r.items()}, '缩放': round(k, 4),
                               '各轴比例差(%)': round((max(r.values()) / min(r.values()) - 1) * 100, 1)}

def hide(objs, flag):
    for o in objs:
        o.hide_render = flag

all_piece_meshes = [o for _, _, ms in pieces for o in ms]

# ---------- 3. 每件和输入图比 ----------
hide(base_meshes, True)
for pc, root, meshes in pieces:
    hide(all_piece_meshes, True); hide(meshes, False)
    fr = FR['件'].get(pc['name'], FULL)
    inputs = Path(pc['inputs']) if pc.get('inputs') else S3 / '上传Tripo用的图' / pc['name']
    d = OUT / f"对比_{pc['name']}"; d.mkdir(exist_ok=True)
    res = {}
    for v in VIEWS:
        frame_cam(v, fr)
        render(d / f'{v}_渲染.png', False)
        p = d / f'_{v}_a.png'; render(p, True)
        mod = alpha_mask(p); p.unlink()
        inp = input_mask(inputs / f'{v}.png', fr['输出'])
        iou0 = (inp & mod).sum() / max((inp | mod).sum(), 1)
        iou, dx, dy = best_shift(inp, mod, rng=60, vr=20)
        overlay(inp, mod, d / f'{v}_叠图.png')
        res[v] = {'IoU': round(float(iou0), 3), '最佳平移后IoU': round(float(iou), 3), '残余平移px': [dx, dy]}
    stats['件'][pc['name']]['对比'] = res
hide(all_piece_meshes, False); hide(base_meshes, False)

# ---------- 2b. 头像贴合素体的头 ----------
# 素体四视图的头比正式四视图大、位置也高，按画框摆的头像接不上素体的脖子。
# 改成按皮肤对齐：素体和头像各自用平光、贴图色渲染正面和左侧头部近景（1 px = 1 mm），按颜色取皮肤（脸、耳、脖子，不含头发胡子），
# 两个视角共用一个缩放（绕头部中心）、各自平移，用 FFT 互相关找重合最大的组合。脖子只比到素体衣领以上。
def skin_mask(path):
    img = bpy.data.images.load(str(path)); w, h = img.size
    a = np.array(img.pixels[:], np.float32).reshape(h, w, 4)[::-1]; bpy.data.images.remove(img)
    R, G, B, A_ = a[..., 0], a[..., 1], a[..., 2], a[..., 3]
    return (A_ > 0.5) & (R > 0.45) & (G > 0.30) & (R > G) & (G > B) & (R - B > 0.15)

def scale_about_center(m, k):
    h, w = m.shape
    ys = np.clip(np.round(h / 2 + (np.arange(h) - h / 2) / k).astype(int), 0, h - 1)
    xs = np.clip(np.round(w / 2 + (np.arange(w) - w / 2) / k).astype(int), 0, w - 1)
    return m[ys][:, xs]

def best_overlap(a, b):
    """返回 (IoU, dx, dy)：b 平移 (dx, dy) 后和 a 重合最大。"""
    H, W = a.shape
    fa = np.fft.rfft2(a.astype(np.float32), (2 * H, 2 * W)); fb = np.fft.rfft2(b.astype(np.float32), (2 * H, 2 * W))
    c = np.fft.irfft2(fa * np.conj(fb), (2 * H, 2 * W))
    iy, ix = np.unravel_index(np.argmax(c), c.shape); ov = c[iy, ix]
    dy = iy if iy < H else iy - 2 * H; dx = ix if ix < W else ix - 2 * W
    return ov / (a.sum() + b.sum() - ov), int(dx), int(dy)

head = [x for x in pieces if x[0]['name'] == '头_头发']
NECK_CUT = 1.52
if head and base_meshes and not FIXED:
    pc, root, meshes = head[0]
    bmn, bmx = world_bbox(meshes)
    C = Vector(((bmn.x + bmx.x) / 2, (bmn.y + bmx.y) / 2, bmn.z + 0.2))   # 头像下巴到头顶之间
    sh.light = 'FLAT'
    sc.render.resolution_x = sc.render.resolution_y = 600
    cam.data.ortho_scale = 0.6
    cams = {'1_前': (Vector((C.x, -10, C.z)), (90, 0, 0)), '2_左侧': (Vector((10, C.y, C.z)), (90, 0, 90))}
    mk = {}
    for who, objs in (('base', base_meshes), ('head', meshes)):
        hide(all_piece_meshes + base_meshes, True); hide(objs, False)
        for v, (loc, rot) in cams.items():
            cam.location = loc; cam.rotation_euler = [math.radians(r) for r in rot]
            p = OUT / f'_皮肤_{who}_{v}.png'; render(p, True); mk[who, v] = skin_mask(p); p.unlink()
    hide(all_piece_meshes + base_meshes, False); sh.light = 'STUDIO'
    for v in cams:   # 素体脖子被衣领挡住的那一行以下都不比
        rows = np.where(mk['base', v][:, 250:350].any(1))[0]
        cut = rows.max() - 5
        mk['base', v][cut:] = False; mk['head_cut', v] = cut
    def rotate_about_center(m, deg):
        # 画面里逆时针转（侧面 2_左侧：画面右 = +Y、上 = +Z，等于绕 +X 轴转）
        h, w = m.shape; th = math.radians(deg)
        r_, c_ = np.mgrid[0:h, 0:w]; u = c_ - w / 2; v = h / 2 - r_
        us = np.cos(th) * u + np.sin(th) * v; vs = -np.sin(th) * u + np.cos(th) * v
        cs = np.clip(np.round(us + w / 2).astype(int), 0, w - 1); rs = np.clip(np.round(h / 2 - vs).astype(int), 0, h - 1)
        return m[rs, cs]
    clipf = np.arange(600)[:, None] < mk['head_cut', '1_前']; clips = np.arange(600)[:, None] < mk['head_cut', '2_左侧']
    best = None
    for k in np.arange(0.90, 1.251, 0.01):
        rf = best_overlap(mk['base', '1_前'], scale_about_center(mk['head', '1_前'], k) & clipf)
        hs = scale_about_center(mk['head', '2_左侧'], k)
        for deg in np.arange(-20, 20.1, 2.5):
            rs = best_overlap(mk['base', '2_左侧'], rotate_about_center(hs, deg) & clips)
            sc_ = rf[0] + rs[0]
            if best is None or sc_ > best[0]: best = (sc_, k, deg, {'1_前': rf, '2_左侧': rs})
    _, k, deg, r = best
    dxf, dyf = r['1_前'][1], r['1_前'][2]; dxs, dys = r['2_左侧'][1], r['2_左侧'][2]
    T = Vector((dxf / 1000, dxs / 1000, -(dyf + dys) / 2 / 1000))
    root.matrix_world = (Matrix.Translation(C + T) @ Matrix.Rotation(math.radians(deg), 4, 'X') @ Matrix.Scale(k, 4)
                         @ Matrix.Translation(-C) @ root.matrix_world)
    bpy.context.view_layer.update()
    mn, mx = world_bbox(meshes)
    stats['件']['头_头发']['贴合素体头部'] = {'缩放': round(float(k), 3), '俯仰度': float(deg), '平移mm': [round(v * 1000, 1) for v in T],
                                         '皮肤IoU': {v: round(float(r[v][0]), 3) for v in cams},
                                         '两视角z差mm': abs(dyf - dys), '脖子底z': round(mn.z, 4)}
    NECK_CUT = mn.z + 0.015

# ---------- 2c. 袴、外衣前后方向套在里层外面 ----------
# 按画框包围盒摆，前后位置会被垂下的腰带、袖子带偏；Tripo 出的衣服也比输入图前后薄，里层会从前后穿出来。
# 层次：素体 < 袴 < 外衣。在躯干中间一条（|x| 小于 xw）每 2 cm 切一层，取里层和这件的前后范围（1%–99% 分位，去掉零星的点），
# 在前后加厚 sy（1.0–1.35）和前后平移 dy（±60 mm）的网格里，找 90% 的切片都包住里层的最小 sy（再取最小 |dy|）。
# 外衣腰以下（z < 1.05 m）正面本来敞开露出袴，只要求后面包住。
def world_pts(meshes):
    out = []
    for o in meshes:
        co = np.empty(len(o.data.vertices) * 3, np.float32); o.data.vertices.foreach_get('co', co)
        M = np.array(o.matrix_world); out.append(co.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3])
    return np.concatenate(out) if out else np.zeros((0, 3), np.float32)

def y_slices(P, zlo, zhi, xw, step=0.02):
    sel = (np.abs(P[:, 0]) < xw) & (P[:, 2] >= zlo) & (P[:, 2] < zhi)
    Q = P[sel]; b = ((Q[:, 2] - zlo) // step).astype(int); out = {}
    for i in np.unique(b):
        q = Q[b == i, 1]
        if len(q) > 20: out[int(i)] = tuple(np.percentile(q, [1, 99]))
    return out

FIT = [('腿_袴', [], 0.75, 0.15), ('身_外衣', ['腿_袴'], 0.60, 0.12)]   # 件、除素体外还要包住的件、切片下限 z、xw
FRONT_FROM = {'身_外衣': 1.05}
by_name = {pc['name']: (pc, root, meshes) for pc, root, meshes in pieces}
if base_meshes and not FIXED:
    BP = world_pts(base_meshes)
    for name, also, zlo, xw in FIT:
        if name not in by_name: continue
        pc, root, meshes = by_name[name]
        mn, mx = world_bbox(meshes); cy = (mn.y + mx.y) / 2
        zhi = min(mx.z - 0.02, 1.40)
        inner = np.concatenate([BP] + [world_pts(by_name[n][2]) for n in also if n in by_name])
        A_ = y_slices(inner, zlo, zhi, xw); B_ = y_slices(world_pts(meshes), zlo, zhi, xw)
        ks = [i for i in A_ if i in B_ and B_[i][0] < (A_[i][0] + A_[i][1]) / 2 < B_[i][1]]
        if len(ks) < 5: continue
        front_from = FRONT_FROM.get(name, -1)   # 这个高度以下只要求后面包住（外衣下半身正面敞开，露出袴）
        def covered(s, d, m=0.005):
            r = []
            for i in ks:
                f = cy + (B_[i][0] - cy) * s + d <= A_[i][0] - m; b = cy + (B_[i][1] - cy) * s + d >= A_[i][1] + m
                r.append(b and (f or zlo + i * 0.02 < front_from))
            return float(np.mean(r))
        cands = [(float(s), float(d), covered(s, d)) for s in np.arange(1.0, 1.3501, 0.025) for d in np.arange(-0.06, 0.0601, 0.002)]
        ok = [r for r in cands if r[2] >= 0.9]
        sy, dy, _ = min(ok, key=lambda r: (r[0], abs(r[1]))) if ok else max(cands, key=lambda r: (r[2], -r[0], -abs(r[1])))
        c0 = covered(1.0, 0.0)
        root.scale.y *= sy; bpy.context.view_layer.update()
        mn, mx = world_bbox(meshes)
        root.location.y += cy - (mn.y + mx.y) / 2 + dy; bpy.context.view_layer.update()
        stats['件'][name]['前后套合'] = {'加厚': round(sy, 3), '平移mm': round(dy * 1000, 1), '切片数': len(ks),
                                         '前后都包住里层的切片比例': {'调整前': round(float(c0), 2), '调整后': round(float(covered(sy, dy)), 2)}}

# 摆放结果存下来：第 04 步把重拓扑后的版本按同样的变换摆回去（各件导入时根节点是单位矩阵）
json.dump({'base': {'glb': A.get('base'), 'root': [list(r) for r in base.matrix_world]},
           **{pc['name']: {'glb': pc['glb'], 'root': [list(r) for r in root.matrix_world]} for pc, root, _ in pieces}},
          open(OUT / '摆放.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

# ---------- 4. 穿戴 ----------
def cut_base(pred):
    for o in base_meshes:
        mw = o.matrix_world
        bm = bmesh.new(); bm.from_mesh(o.data)
        kill = [v for v in bm.verts if pred(mw @ v.co)]
        bmesh.ops.delete(bm, geom=kill, context='VERTS'); bm.to_mesh(o.data); bm.free()

names = {pc['name'] for pc, _, _ in pieces}
# 被衣服盖住的素体删掉（换装角色的常规做法，第 07 步按部位隐藏）：外衣、袴的剪影在正面、侧面、俯视三个方向都盖住的素体顶点删掉。
# 剪影先往里收 4 px，衣服边缘附近的素体保留；手伸出袖口、俯视看不到袖子，所以手留着。
CLOTH = [m for pc, _, ms in pieces if pc['name'] in ('身_外衣', '腿_袴') for m in ms]
if base_meshes and CLOTH:
    def erode(m, r=4):
        out = m.copy()
        for dy_ in range(-r, r + 1, r):
            for dx_ in range(-r, r + 1, r):
                out &= np.roll(np.roll(m, dy_, 0), dx_, 1)
        return out
    others = [o for o in all_piece_meshes if o not in CLOTH]
    hide(base_meshes + others, True)
    cm = {}
    for v in ['1_前', '2_左侧']:
        frame_cam(v, FULL); p = OUT / f'_衣_{v}.png'; render(p, True); cm[v] = erode(alpha_mask(p)); p.unlink()
    cam.location = (0, 0, 10); cam.rotation_euler = (0, 0, 0); cam.data.ortho_scale = 1.6
    sc.render.resolution_x = sc.render.resolution_y = 1024
    p = OUT / '_衣_上.png'; render(p, True); cm['上'] = erode(alpha_mask(p)); p.unlink()
    hide(base_meshes + others, False)
    def look(m, X, Y):
        h, w = m.shape; X = np.round(X).astype(int); Y = np.round(Y).astype(int)
        ok = (X >= 0) & (X < w) & (Y >= 0) & (Y < h)
        r = np.zeros(len(X), bool); r[ok] = m[Y[ok], X[ok]]; return r
    n_del = 0
    for o in base_meshes:
        P = world_pts([o])
        cov = (look(cm['1_前'], 512 + P[:, 0] * PPM, 1450 - P[:, 2] * PPM) & look(cm['2_左侧'], 512 + P[:, 1] * PPM, 1450 - P[:, 2] * PPM)
               & look(cm['上'], 512 + P[:, 0] / 1.6 * 1024, 512 - P[:, 1] / 1.6 * 1024))
        bm = bmesh.new(); bm.from_mesh(o.data); bm.verts.ensure_lookup_table()
        kill = [bm.verts[i] for i in np.where(cov)[0]]; n_del += len(kill)
        bmesh.ops.delete(bm, geom=kill, context='VERTS'); bm.to_mesh(o.data); bm.free()
    # 素体 A-pose 的手臂比外衣袖子抬得高，上臂从袖子上面露出来，投影判断删不掉。外衣的宽袖本来就盖住整条手臂，
    # 所以有外衣时再删掉手臂（|x| > 0.16 m、z > 0.8 m）上不是皮肤颜色的顶点（内衣袖子），只留手。
    if '身_外衣' in {pc['name'] for pc, _, _ in pieces}:
        def vert_rgb(o):
            me = o.data; uvl = me.uv_layers.active
            img = next((n.image for m in me.materials if m and m.use_nodes for n in m.node_tree.nodes
                        if n.type == 'TEX_IMAGE' and n.image and any(l.to_socket.name == 'Base Color' for l in n.outputs['Color'].links)), None)
            if uvl is None or img is None: return None
            im = img.copy(); im.scale(512, 512)
            px = np.array(im.pixels[:], np.float32).reshape(512, 512, 4); bpy.data.images.remove(im)
            vi = np.empty(len(me.loops), np.int32); me.loops.foreach_get('vertex_index', vi)
            uv = np.empty(len(me.loops) * 2, np.float32); uvl.data.foreach_get('uv', uv); uv = uv.reshape(-1, 2)
            vuv = np.zeros((len(me.vertices), 2), np.float32); vuv[vi] = uv
            X = np.clip((vuv[:, 0] % 1) * 511, 0, 511).astype(int); Y = np.clip((vuv[:, 1] % 1) * 511, 0, 511).astype(int)
            return px[Y, X, :3]
        n_arm = 0
        for o in base_meshes:
            rgb = vert_rgb(o)
            if rgb is None: continue
            P = world_pts([o]); R, G, B = rgb[:, 0], rgb[:, 1], rgb[:, 2]
            skin = (R > G) & (G > B) & (R - B > 0.12)
            kill_m = (np.abs(P[:, 0]) > 0.16) & (P[:, 2] > 0.8) & ~skin
            bm = bmesh.new(); bm.from_mesh(o.data); bm.verts.ensure_lookup_table()
            kill = [bm.verts[i] for i in np.where(kill_m)[0]]; n_arm += len(kill)
            bmesh.ops.delete(bm, geom=kill, context='VERTS'); bm.to_mesh(o.data); bm.free()
        n_del += n_arm
    stats['素体隐藏顶点'] = {'删掉': int(n_del), '共': int(len(world_pts(base_meshes))) + int(n_del)}
if '头_头发' in names:
    cut_base(lambda p: p.z > NECK_CUT)
if '脚_绑腿草鞋' in names:
    cut_base(lambda p: p.z < 0.43)
d = OUT / '穿戴'; d.mkdir(exist_ok=True)
for v in VIEWS:
    frame_cam(v, FULL); render(d / f'{v}.png')
sc.render.resolution_x, sc.render.resolution_y = 1024, 1536
cam.data.ortho_scale = 2.2297
for n, (loc, rot) in {'斜前方': ((-7.07, -7.07, 0.99), (90, 0, -45)), '斜后方': ((7.07, 7.07, 0.99), (90, 0, 135))}.items():
    cam.location = loc; cam.rotation_euler = [math.radians(x) for x in rot]; render(d / f'{n}.png')
# 游戏镜头：整套转向镜头
k = 1.8 / 1.5
off = Vector((-8.0, -9.8, 14.4)) * k
world = bpy.data.objects.new('turn', None); sc.collection.objects.link(world)
for o in [base] + [r for _, r, _ in pieces]:
    o.parent = world
world.rotation_euler = (0, 0, math.atan2(-off.x, off.y) + math.pi)
sc.render.resolution_x, sc.render.resolution_y = 1280, 720
cam.data.ortho_scale = 9.4 * 1280 / 720 * k
cam.location = off; cam.rotation_euler = (-off).to_track_quat('-Z', 'Y').to_euler()
render(d / '游戏镜头.png', True)
json.dump(stats, open(OUT / '统计.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('STATS', json.dumps(stats, ensure_ascii=False))

# ---------- 5. 预览 GLB ----------
EX = A.get('export')
if EX:
    from mathutils import Matrix
    exd = Path(EX['dir']); exd.mkdir(parents=True, exist_ok=True)
    world.rotation_euler = (0, 0, 0); bpy.context.view_layer.update()
    def bake_and_decimate(meshes, target):
        total = tri_count(meshes)
        for o in meshes:
            mw = o.matrix_world.copy(); o.parent = None; o.data.transform(mw); o.matrix_world = Matrix.Identity(4)
            if target and total > target:
                md = o.modifiers.new('dec', 'DECIMATE'); md.ratio = target / total
                bpy.context.view_layer.objects.active = o
                bpy.ops.object.modifier_apply(modifier='dec')
    if base_meshes:
        bake_and_decimate(base_meshes, EX.get('base', 40000))
    for pc, root, meshes in pieces:
        bake_and_decimate(meshes, EX.get(pc['name'], 30000))
    for img in bpy.data.images:
        if img.size[0] > 1024:
            img.scale(1024, 1024)
    def export(objs, path):
        bpy.ops.object.select_all(action='DESELECT')
        for o in objs: o.select_set(True)
        bpy.ops.export_scene.gltf(filepath=str(path), export_format='GLB', use_selection=True,
                                  export_image_format='JPEG', export_jpeg_quality=85)
    for pc, root, meshes in pieces:
        export(meshes, exd / f"{pc['name']}_{pc.get('cand', '')}.glb".replace('_.glb', '.glb'))
    export(base_meshes + all_piece_meshes, exd / f"穿戴_{A['set']}.glb")
    print('EXPORTED', exd)

