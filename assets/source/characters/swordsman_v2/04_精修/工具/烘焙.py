"""高面数版的底色烘到低面数版（重拓扑）自己的 UV 上。
高面数版每个材质的底色（贴图或颜色）改接成自发光，Cycles 用 EMIT、selected to active 烘焙：
从低面数面往外推 cage_extrusion，再往里打射线，最远 max_ray_distance。两个版本必须在同一坐标系（都是 Tripo 那件自己的坐标）。
低面数版不改几何（清理、展 UV 在 清理.py、展UV.py 里先做好），只用它当前的 UV。
射线没打到高面数的像素（低面数在那里鼓出来、或高面数那里有洞）会是黑块：另烘一张白色遮罩找出这些像素，
按最近点从高面数贴图取色补上，再自己往外扩 8 像素的边。
--front <d>（头像用）：低面数「皮肤」面里朝前（法线和 −Y 的点积 > d）的面，改成从正前方沿 +Y 打射线到高面数取色，
点积 d → d+0.3 之间和普通烘焙渐变混合。低面数眼眶比高面数平，沿法线投射会把眼线烘歪成一段一段的；
从正前方投射，正面看和高面数一致（Gemini 审核指出眼睛发糊、眼线断）。
低面数有面属性「补洞」= 1 的面（删后袖口.py 补的洞，高面数那里还是原来的小筒）：这些像素不用射线结果。
每个像素先取离它最近的、不是补洞面的低面数表面上已经烘好的颜色，再整块补丁取这些颜色的中位数、涂成一个颜色：
直接用最近点的颜色，洞口上沿米色镶边会在补丁上拉出一条条尖角（用户截图那个角度能看到），中位数是里衬的红。
低面数版换成一个材质：烘出来的底色贴图 + 粗糙度 0.8，导出 GLB（贴图 PNG）。
用法: Blender -b --factory-startup --python 烘焙.py -- <高面数> <低面数（glb/fbx/blend）> <输出 .glb，或 .blend 另出同名 .glb> [--size 1024] [--tex <替换高面数底色贴图png>] [--extrude 0.01] [--dist 0.03] [--front 0.4]"""
import bpy, bmesh, sys, numpy as np
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent)); from 模型文件 import import_any, save_any
argv = sys.argv[sys.argv.index('--') + 1:]
hi_glb, lo_glb, out_glb = argv[:3]
opt = dict(zip(argv[3::2], argv[4::2]))
SIZE = int(opt.get('--size', 1024)); EXT = float(opt.get('--extrude', 0.01)); DIST = float(opt.get('--dist', 0.03))

for o in list(bpy.data.objects):
    bpy.data.objects.remove(o)


def import_joined(path, name):
    new = import_any(path)
    ms = [o for o in new if o.type == 'MESH']
    for o in ms:  # 烘焙前把父节点变换应用到网格上
        mw = o.matrix_world.copy(); o.parent = None; o.matrix_world = mw
    for o in new:
        if o.type != 'MESH':
            bpy.data.objects.remove(o)
    bpy.ops.object.select_all(action='DESELECT')
    for o in ms:
        o.select_set(True)
    bpy.context.view_layer.objects.active = ms[0]
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    if len(ms) > 1:
        bpy.ops.object.join()
    o = bpy.context.view_layer.objects.active; o.name = name
    return o


hi = import_joined(hi_glb, 'hi')
hi_mats = list(hi.data.materials)
lo = import_joined(lo_glb, 'lo')
print('LO', len(lo.data.polygons), 'faces', sum(len(p.vertices) - 2 for p in lo.data.polygons), 'tris')

# 高面数材质：底色 → 自发光
tex_override = bpy.data.images.load(opt['--tex']) if '--tex' in opt else None
for m in hi_mats:
    nt = m.node_tree; out = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL')
    bsdf = next((n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'), None)
    em = nt.nodes.new('ShaderNodeEmission'); em.inputs['Strength'].default_value = 1.0
    src = None
    if bsdf and bsdf.inputs['Base Color'].links:
        src = bsdf.inputs['Base Color'].links[0].from_socket
        if tex_override and src.node.type == 'TEX_IMAGE':
            src.node.image = tex_override
    if src is not None:
        nt.links.new(src, em.inputs['Color'])
    elif bsdf:
        em.inputs['Color'].default_value = bsdf.inputs['Base Color'].default_value
    nt.links.new(em.outputs['Emission'], out.inputs['Surface'])

# 低面数：一个材质，一张新图
img = bpy.data.images.new(Path(out_glb).stem + '_底色', SIZE, SIZE, alpha=False)
mat = bpy.data.materials.new(Path(out_glb).stem); mat.use_nodes = True
nt = mat.node_tree; bs = nt.nodes['Principled BSDF']; bs.inputs['Roughness'].default_value = 0.8
tx = nt.nodes.new('ShaderNodeTexImage'); tx.image = img
nt.links.new(tx.outputs['Color'], bs.inputs['Base Color'])
nt.nodes.active = tx
lo.data.materials.clear(); lo.data.materials.append(mat)

sc = bpy.context.scene
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = 1
sc.render.bake.use_selected_to_active = True
sc.render.bake.cage_extrusion = EXT; sc.render.bake.max_ray_distance = DIST; sc.render.bake.margin = 0
bpy.ops.object.select_all(action='DESELECT'); hi.select_set(True); lo.select_set(True)
bpy.context.view_layer.objects.active = lo
bpy.ops.object.bake(type='EMIT')
px = np.array(img.pixels[:]).reshape(SIZE, SIZE, 4)

# 遮罩：高面数全换成白色自发光再烘一次，没打到的是黑
white = bpy.data.materials.new('白'); white.use_nodes = True; wn = white.node_tree
we = wn.nodes.new('ShaderNodeEmission'); we.inputs['Color'].default_value = (1, 1, 1, 1)
wn.links.new(we.outputs['Emission'], next(n for n in wn.nodes if n.type == 'OUTPUT_MATERIAL').inputs['Surface'])
for i in range(len(hi.data.materials)):
    hi.data.materials[i] = white
mimg = bpy.data.images.new('遮罩', SIZE, SIZE, alpha=False); tx.image = mimg
bpy.ops.object.bake(type='EMIT')
hit = np.array(mimg.pixels[:]).reshape(SIZE, SIZE, 4)[..., 0] > 0.5
for i, m in enumerate(hi_mats):
    hi.data.materials[i] = m
tx.image = img; bpy.data.images.remove(mimg)

# 低面数 UV 三角形光栅化：每个像素中心落在哪个三角形、重心坐标
lme = lo.data; lme.calc_loop_triangles()
luv = np.empty(len(lme.loops) * 2); lme.uv_layers.active.data.foreach_get('uv', luv); luv = luv.reshape(-1, 2)
lco = np.empty(len(lme.vertices) * 3); lme.vertices.foreach_get('co', lco); lco = lco.reshape(-1, 3)
cover = np.zeros((SIZE, SIZE), bool); miss_pos = []; miss_px = []
FRONT = float(opt['--front']) if '--front' in opt else None; front_pos = []; front_px = []; front_w = []
skin = np.zeros(len(lme.polygons), bool); patch = np.zeros(len(lme.polygons), np.int32); patch_pos = []; patch_px = []
comp = {}; patch_id = []
if '补洞' in lme.attributes:
    lme.attributes['补洞'].data.foreach_get('value', patch)
    patch = patch.astype(bool)
    e2f = {}                                                     # 补洞面按共用边连成块（左右袖各一块）
    for f in np.nonzero(patch)[0]:
        for ek in lme.polygons[f].edge_keys:
            e2f.setdefault(ek, []).append(int(f))
    for f0 in map(int, np.nonzero(patch)[0]):
        if f0 in comp:
            continue
        comp[f0] = f0; st = [f0]
        while st:
            f = st.pop()
            for ek in lme.polygons[f].edge_keys:
                for g in e2f[ek]:
                    if g not in comp:
                        comp[g] = f0; st.append(g)
if FRONT is not None and '皮肤' in lme.attributes:
    lme.attributes['皮肤'].data.foreach_get('value', skin)
for t in lme.loop_triangles:
    q = luv[list(t.loops)] * SIZE - 0.5
    x0, y0 = np.floor(q.min(0)).astype(int); x1, y1 = np.ceil(q.max(0)).astype(int)
    x0, y0 = max(x0, 0), max(y0, 0); x1, y1 = min(x1, SIZE - 1), min(y1, SIZE - 1)
    if x1 < x0 or y1 < y0:
        continue
    gx, gy = np.meshgrid(np.arange(x0, x1 + 1), np.arange(y0, y1 + 1)); g = np.stack([gx.ravel(), gy.ravel()], 1).astype(float)
    a, b, c = q; d = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1])
    if abs(d) < 1e-12:
        continue
    w0 = ((b[1] - c[1]) * (g[:, 0] - c[0]) + (c[0] - b[0]) * (g[:, 1] - c[1])) / d
    w1 = ((c[1] - a[1]) * (g[:, 0] - c[0]) + (a[0] - c[0]) * (g[:, 1] - c[1])) / d
    w2 = 1 - w0 - w1; ins = (w0 >= -1e-4) & (w1 >= -1e-4) & (w2 >= -1e-4)
    if not ins.any():
        continue
    gi = g[ins].astype(int); cover[gi[:, 1], gi[:, 0]] = True
    if patch[t.polygon_index]:
        W = np.stack([w0[ins], w1[ins], w2[ins]], 1); patch_pos.append(W @ lco[list(t.vertices)]); patch_px.append(gi)
        patch_id.append(np.full(len(gi), comp[t.polygon_index])); continue
    m = ~hit[gi[:, 1], gi[:, 0]]
    if m.any():
        W = np.stack([w0[ins][m], w1[ins][m], w2[ins][m]], 1)
        miss_pos.append(W @ lco[list(t.vertices)]); miss_px.append(gi[m])
    if skin[t.polygon_index]:
        fd = -lme.polygons[t.polygon_index].normal.y
        if fd > FRONT:
            W = np.stack([w0[ins], w1[ins], w2[ins]], 1)
            front_pos.append(W @ lco[list(t.vertices)]); front_px.append(gi); front_w.append(np.full(len(gi), min((fd - FRONT) / 0.3, 1.0)))

# 补漏：最近点取高面数贴图颜色；--front：正前方投射取色
nmiss = 0; nfront = 0
if miss_pos or front_pos:
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    from mathutils.geometry import barycentric_transform
    hme = hi.data; hme.calc_loop_triangles()
    hco = np.empty(len(hme.vertices) * 3); hme.vertices.foreach_get('co', hco); hco = hco.reshape(-1, 3)
    huv = np.empty(len(hme.loops) * 2); hme.uv_layers.active.data.foreach_get('uv', huv); huv = huv.reshape(-1, 2)
    htris = [tuple(t.vertices) for t in hme.loop_triangles]
    bvh = BVHTree.FromPolygons([Vector(v) for v in hco], htris)

    def base_src(m):
        nt = m.node_tree; bsdf = next((n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'), None)
        if bsdf is None:
            return (0.5, 0.5, 0.5)
        if not bsdf.inputs['Base Color'].links:
            return tuple(bsdf.inputs['Base Color'].default_value[:3])
        st = [bsdf.inputs['Base Color'].links[0].from_node]
        while st:
            n = st.pop()
            if n.type == 'TEX_IMAGE' and n.image:
                im = n.image; return np.array(im.pixels[:]).reshape(im.size[1], im.size[0], im.channels)[..., :3]
            st += [l.from_node for inp in n.inputs for l in inp.links]
        return tuple(bsdf.inputs['Base Color'].default_value[:3])
    srcs = [base_src(m) if m else (0.5, 0.5, 0.5) for m in hi_mats] or [(0.5, 0.5, 0.5)]

    def sample(loc, k):
        lt = hme.loop_triangles[k]; vs = [Vector(hco[v]) for v in lt.vertices]
        b = barycentric_transform(loc, *vs, Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1)))
        uvp = b[0] * huv[lt.loops[0]] + b[1] * huv[lt.loops[1]] + b[2] * huv[lt.loops[2]]
        s_ = srcs[min(lt.material_index, len(srcs) - 1)]
        if isinstance(s_, tuple):
            return np.array(s_)
        h_, w_ = s_.shape[:2]; return s_[int((uvp[1] % 1) * h_) % h_, int((uvp[0] % 1) * w_) % w_]
    if miss_pos:
        P = np.concatenate(miss_pos); Q = np.concatenate(miss_px); nmiss = len(P)
        for p, (i, j) in zip(P, Q):
            loc, nrm, k, dist = bvh.find_nearest(Vector(p))
            if k is not None:
                px[j, i, :3] = sample(loc, k)
    if front_pos:
        P = np.concatenate(front_pos); Q = np.concatenate(front_px); Wf = np.concatenate(front_w); fwd = Vector((0, 1, 0))
        for p, (i, j), w in zip(P, Q, Wf):
            loc, nrm, k, dist = bvh.ray_cast(Vector(p) - 0.03 * fwd, fwd, 0.06)
            if k is not None:
                px[j, i, :3] = w * sample(loc, k) + (1 - w) * px[j, i, :3]; nfront += 1

# 补洞面：取最近的非补洞低面数表面上已经烘好的颜色
npatch = 0
if patch_pos:
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    from mathutils.geometry import barycentric_transform
    P = np.concatenate(patch_pos); Q = np.concatenate(patch_px); npatch = len(P)
    pmask = np.zeros((SIZE, SIZE), bool); pmask[Q[:, 1], Q[:, 0]] = True
    ok = (cover | hit) & ~pmask
    keep = [t for t in lme.loop_triangles if not patch[t.polygon_index]]
    lbvh = BVHTree.FromPolygons([Vector(v) for v in lco], [tuple(t.vertices) for t in keep])
    Ip = np.concatenate(patch_id); got = np.zeros(len(P), bool); col = np.zeros((len(P), 3))
    for n_, (p, (i, j)) in enumerate(zip(P, Q)):
        loc, nrm, k, dist = lbvh.find_nearest(Vector(p))
        if k is None:
            continue
        lt = keep[k]
        b = barycentric_transform(loc, *[Vector(lco[v]) for v in lt.vertices], Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1)))
        x, y = np.clip(np.round((b[0] * luv[lt.loops[0]] + b[1] * luv[lt.loops[1]] + b[2] * luv[lt.loops[2]]) * SIZE - 0.5).astype(int), 0, SIZE - 1)
        for r in range(4):                                  # 落在 UV 岛边上没烘到的像素：往外找一圈有颜色的
            ys, xs = np.nonzero(ok[max(y - r, 0):y + r + 1, max(x - r, 0):x + r + 1])
            if len(ys):
                col[n_] = px[max(y - r, 0) + ys[0], max(x - r, 0) + xs[0], :3]; got[n_] = True; break
    for c_ in np.unique(Ip):                             # 每块补丁：取到颜色的像素（去重）的中位数，整块涂上
        m_ = Ip == c_; v_ = m_ & got; q_ = Q[v_]                 # 先留取到颜色的，再按像素去重
        assert v_.any(), f'补洞块 {c_} 一个颜色都没取到'
        _, first = np.unique(q_[:, 1] * SIZE + q_[:, 0], return_index=True)
        px[Q[m_][:, 1], Q[m_][:, 0], :3] = np.median(col[v_][first], 0)

# 自己扩边 8 像素（射线烘的部分和补的部分一起）
filled = cover | hit
for _ in range(8):
    acc = np.zeros((SIZE, SIZE, 3)); cnt = np.zeros((SIZE, SIZE))
    for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        sh = np.roll(filled, (dy, dx), (0, 1)); acc += np.roll(px[..., :3] * filled[..., None], (dy, dx), (0, 1)); cnt += sh
    new = ~filled & (cnt > 0)
    px[new, :3] = acc[new] / cnt[new][:, None]; filled |= new
px[..., 3] = 1
img.pixels.foreach_set(px.ravel().astype(np.float32))
print('MISS px', nmiss, 'of', int(cover.sum()), 'covered', *(['FRONT px', nfront] if FRONT is not None else []), *(['PATCH px', npatch] if patch.any() else []))
print('BAKED', Path(out_glb).name, 'tris', sum(len(p.vertices) - 2 for p in lo.data.polygons), 'quads', sum(len(p.vertices) == 4 for p in lo.data.polygons), 'faces', len(lo.data.polygons),
      'mean rgb', px[..., :3].mean((0, 1)).round(3))
img.filepath_raw = str(Path(out_glb).with_suffix('.png')); img.file_format = 'PNG'; img.save()
img.pack()
bpy.data.objects.remove(hi)
save_any(out_glb, [lo], glb_too=True)
print('DONE', out_glb)
