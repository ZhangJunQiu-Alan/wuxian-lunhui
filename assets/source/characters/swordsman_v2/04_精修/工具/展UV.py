"""重新展 UV（替换 Tripo 自动 UV：几百块碎片、利用率 50–62%、脸上有接缝）。
三种做法（第 04 步用素体 body、头像 head；布料不重展，保留 Tripo 的 UV：同一口径比，Tripo 布料 UV 的块数、接缝、拉伸
和自动重展差不多甚至更好，Blender 重新打包后利用率反而更低）：
- 自动重展（auto，试过没用上）：布料是平布折出来的，内在形状接近平面，褶子可以留在块里一起摊平。法线在 5 cm 内平均（抹掉褶子、毛尖、发丝），
  按前、后、左、右、上、下六个方向分块，接缝落在侧面轮廓线上；小块并进邻块，非流形边也切开；Blender 最小拉伸展开。
  （试过 xatlas：它按法线偏差分块，是给硬表面用的，这些褶皱多的网格每块只有 5 个面左右，700 多块。）
- 头像（head）：皮肤（脸、脖子、耳朵）按底色认出来连成一块，眼睛、嘴、眉毛这些被皮肤围住的小块并进去；
  后颈用最短路径从发际线切到脖子下沿（越朝后越便宜）；脸单独放大 1.6 倍密度。头发、胡子、发绳沿用 Tripo 的 UV（自动重展会更碎）。
  接缝都在发际线、胡子边、后颈这些颜色本来就断开或看不到的地方。
- 素体（body）：按 A-pose 部位切：躯干前后两片（侧缝 + 肩缝），左右手臂、手（手背 / 手心）、腿、脚（脚面 / 脚底）；
  手臂在下侧、腿在内侧、脚面在脚跟用最短路径切开。手放大 1.3 倍。
每块展开后检查：面积偏离本块中位数 2 倍以上的面超过 15%、翻面超过 3%、展爆或塌成细线（沿主轴的包围框超过面积 50 倍），
展爆的先换保角展开再试，还不合格就沿最长轴切两半重展（最多 8 轮）；最后还展爆的块按平均法线平面投影兜底。
最后统一各块密度、旋转打包（块间留 8 px），换掉原来的 UV 层。
用法: Blender -b --factory-startup --python 展UV.py -- <输入> <输出.blend> <auto|head|body> [--摆放 <摆放.json>] [--hi <高面数> [--tex <png>]] [--size 1024]
素体用 --摆放 换到角色坐标判断部位；头像、素体按颜色认皮肤：--hi 给同坐标系的高面数版（素体再加 --tex 换成 A 中靛底色），不给就用自己的贴图。"""
import bpy, bmesh, sys, json, heapq, numpy as np
from pathlib import Path
from collections import defaultdict, Counter
from mathutils import Vector, Matrix
sys.path.insert(0, str(Path(__file__).resolve().parent)); from 模型文件 import import_any, save_any

argv = sys.argv[sys.argv.index('--') + 1:]
src, dst, MODE = argv[:3]
opt = dict(zip(argv[3::2], argv[4::2]))
SIZE = int(opt.get('--size', 1024)); MARGIN = int(opt.get('--margin', 8))   # 贴图边长，块间留 MARGIN px
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o)
o = [x for x in import_any(src) if x.type == 'MESH'][0]
me = o.data
bpy.context.view_layer.objects.active = o; o.select_set(True)
M = Matrix(json.load(open(opt['--摆放'], encoding='utf-8'))['base']['root']) @ o.matrix_world if '--摆放' in opt else o.matrix_world

bm = bmesh.new(); bm.from_mesh(me)
bm.faces.ensure_lookup_table(); bm.verts.ensure_lookup_table(); bm.edges.ensure_lookup_table()
NF = len(bm.faces)
P = np.array([(M @ v.co)[:] for v in bm.verts])                     # 世界坐标（素体用角色坐标）
C = np.array([P[[v.index for v in f.verts]].mean(0) for f in bm.faces])
R3 = M.to_3x3().normalized()
FN = np.array([(R3 @ f.normal).normalized()[:] for f in bm.faces])
VN = np.array([(R3 @ v.normal).normalized()[:] for v in bm.verts])


def base_image(mat):
    """材质 Base Color 往上游找第一张贴图（Tripo 的材质中间可能隔着 MIX 节点）。"""
    if not mat or not mat.use_nodes:
        return None
    bs = next((n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
    st = [l.from_node for l in bs.inputs['Base Color'].links] if bs else []
    while st:
        n = st.pop()
        if n.type == 'TEX_IMAGE' and n.image:
            return n.image
        st += [l.from_node for i in n.inputs for l in i.links]
    return None


def face_colors():
    """每个低面数面中心的底色：有 --hi 就从高面数版取（最近点、按重心坐标插值 UV 采样它的贴图，--tex 可替换贴图），
    否则用自己当前的贴图。"""
    from mathutils.bvhtree import BVHTree
    from mathutils.geometry import barycentric_transform
    if '--hi' not in opt:
        uvk = bm.loops.layers.uv.active
        img = next(base_image(m) for m in me.materials if base_image(m))
        W, H = img.size; px = np.array(img.pixels[:], np.float32).reshape(H, W, 4)
        uvs = np.array([np.mean([l[uvk].uv[:] for l in f.loops], 0) for f in bm.faces])
        return px[(np.clip(uvs[:, 1], 0, 1) * (H - 1)).astype(int), (np.clip(uvs[:, 0], 0, 1) * (W - 1)).astype(int), :3]
    before = set(bpy.data.objects)
    hs = [x for x in import_any(opt['--hi']) if x.type == 'MESH']
    tex = bpy.data.images.load(opt['--tex']) if '--tex' in opt else None
    V, T, TL, TM = [], [], [], []
    cache = {}
    for h in hs:
        hm = h.data; hm.calc_loop_triangles(); mw = h.matrix_world; off = len(V)
        V += [(mw @ v.co) for v in hm.vertices]
        uvd = hm.uv_layers.active.data
        for t in hm.loop_triangles:
            T.append([off + i for i in t.vertices])
            TL.append([Vector((*uvd[li].uv, 0)) for li in t.loops])
            img = tex or base_image(hm.materials[t.material_index] if hm.materials else None)
            if img and img.name not in cache:
                W, H = img.size; cache[img.name] = np.array(img.pixels[:], np.float32).reshape(H, W, 4)
            TM.append(img.name if img else None)
    tree = BVHTree.FromPolygons(V, T)
    out = np.zeros((NF, 3))
    for f in bm.faces:
        q, n, ti, d = tree.find_nearest(o.matrix_world @ f.calc_center_median())
        if q is None or TM[ti] is None:
            continue
        a_, b_, c_ = (V[i] for i in T[ti])
        uv = barycentric_transform(q, a_, b_, c_, *TL[ti])
        px = cache[TM[ti]]; H, W = px.shape[:2]
        out[f.index] = px[int(np.clip(uv.y % 1, 0, 1) * (H - 1)), int(np.clip(uv.x % 1, 0, 1) * (W - 1)), :3]
    for x in [x for x in bpy.data.objects if x not in before]:
        bpy.data.objects.remove(x)
    return out


def smooth_label(lab, iters=3):
    """每个面取自己和邻面里的多数。"""
    lab = lab.copy()
    for _ in range(iters):
        new = lab.copy()
        for f in bm.faces:
            ns = [g.index for e in f.edges for g in e.link_faces if g is not f]
            if ns:
                c = Counter(lab[ns].tolist() + [lab[f.index]]).most_common(1)[0][0]; new[f.index] = c
        lab = new
    return lab


def components(mask):
    """mask 里的面按共边连通分组，返回 [索引数组]。"""
    seen = np.zeros(NF, bool); out = []
    for s in np.where(mask)[0]:
        if seen[s]:
            continue
        st = [s]; seen[s] = True; comp = []
        while st:
            i = st.pop(); comp.append(i)
            for e in bm.faces[i].edges:
                for g in e.link_faces:
                    if mask[g.index] and not seen[g.index]:
                        seen[g.index] = True; st.append(g.index)
        out.append(np.array(comp))
    return out


def label_seams(lab):
    """相邻两面 label 不同的边、非流形边（三个面以上共边）标成接缝。"""
    n = 0
    for e in bm.edges:
        fs = e.link_faces
        if (len(fs) == 2 and lab[fs[0].index] != lab[fs[1].index]) or len(fs) > 2:
            e.seam = True; n += 1
    return n


def view_labels(mask, base, radius=0.05, min_faces=12):
    """mask 里的面按大尺度朝向分块：法线在 radius 内按面积平均（抹掉褶子、毛尖、发丝的小起伏），
    归到前、后、右、左、上、下六个方向里最接近的一个（前后稍微优先，侧缝往两边靠）；
    同方向连通的面是一块，少于 min_faces 的块并进共边最多的邻块。返回每面块号（base 起），mask 外 -1。"""
    from mathutils.kdtree import KDTree
    idx = np.where(mask)[0]
    area = np.array([bm.faces[i].calc_area() for i in range(NF)])
    kd = KDTree(len(idx))
    for j, i in enumerate(idx):
        kd.insert(Vector(C[i]), j)
    kd.balance()
    SN = np.zeros((NF, 3))
    for i in idx:
        nb = [idx[j] for _, j, _ in kd.find_range(Vector(C[i]), radius)]
        v = (FN[nb] * area[nb, None]).sum(0); SN[i] = v / (np.linalg.norm(v) + 1e-9)
    D = np.array([(0, -1, 0), (0, 1, 0), (1, 0, 0), (-1, 0, 0), (0, 0, 1), (0, 0, -1)], float)
    Wt = np.array([1.15, 1.15, 1, 1, 1, 1])
    d = -np.ones(NF, int); d[idx] = np.argmax((SN[idx] @ D.T) * Wt, 1)
    d[idx] = smooth_label(d, 3)[idx]
    lab = -np.ones(NF, int); k = base
    for dd in range(6):
        for comp in components(d == dd):
            lab[comp] = k; k += 1
    for _ in range(6):   # 小块并进邻块
        cnt = Counter(lab[idx].tolist()); small = [L for L, n in cnt.items() if n < min_faces]
        if not small:
            break
        for L in small:
            fs = np.where(lab == L)[0]
            nb = Counter(lab[g.index] for i in fs for e in bm.faces[i].edges for g in e.link_faces if lab[g.index] not in (L, -1))
            if nb:
                lab[fs] = nb.most_common(1)[0][0]
    return lab


def dijkstra_seam(region, starts, goals, hidden, k=8.0):
    """region 内（面集合）的边上找 starts→goals 的最短路，边长 ×(1 + k·朝外程度)，朝 hidden 方向的边便宜。标成接缝。"""
    rv = set(v.index for i in region for v in bm.faces[i].verts)
    goals = set(goals) & rv; starts = set(starts) & rv
    both = starts & goals; starts -= both; goals -= both   # 起点终点碰在一个顶点上（两块只隔一个点）时路长为 0，切不开
    if not starts or not goals:
        return 0
    hd = np.asarray(hidden, float); hd /= np.linalg.norm(hd)
    dist = {s: 0.0 for s in starts}; prev = {}; pq = [(0.0, s) for s in starts]; heapq.heapify(pq); end = None
    rset = set(int(i) for i in region)
    while pq:
        d, v = heapq.heappop(pq)
        if d > dist.get(v, 1e9):
            continue
        if v in goals:
            end = v; break
        for e in bm.verts[v].link_edges:
            if not any(f.index in rset for f in e.link_faces):
                continue
            w = e.other_vert(bm.verts[v]).index
            vis = 1 - (np.dot((VN[v] + VN[w]) / 2, hd) + 1) / 2
            nd = d + np.linalg.norm(P[v] - P[w]) * (1 + k * vis)
            if nd < dist.get(w, 1e9):
                dist[w] = nd; prev[w] = (v, e); heapq.heappush(pq, (nd, w))
    n = 0
    while end in prev:
        v, e = prev[end]; e.seam = True; end = v; n += 1
    return n


def border_verts(region):
    rset = set(int(i) for i in region); out = set()
    for i in region:
        for e in bm.faces[i].edges:
            inside = [g for g in e.link_faces if g.index in rset]
            if len(inside) == 1:
                out.update(v.index for v in e.verts)
    return out


for e in bm.edges:
    e.seam = False
scale_up = {}   # label -> 放大倍数
stats = {'模式': MODE}

ACT = np.ones(NF, bool)        # 要重新展开的面；其余面沿用原来的 UV
NOSPLIT = set()                # 不切的块（label）
if MODE == 'auto':
    lab = view_labels(np.ones(NF, bool), 0)
elif MODE == 'head':
    col = face_colors(); r, g, b = col.T
    skin = (r > g) & (g > b) & (r - b > 0.15) & (g > 0.3) & (g / np.maximum(r, 1e-3) > 0.55) & ((r + g + b) / 3 > 0.4)
    skin = smooth_label(skin.astype(int), 3).astype(bool)
    skl = -np.ones(NF, int); k = 0
    for comp in sorted(components(skin), key=len, reverse=True):   # 皮肤块（脸被胡子、鬓角、发际线围成单独一块，脖子+耳朵一块）
        if len(comp) >= 30:
            skl[comp] = k; k += 1
    for hole in components(skl < 0):          # 被同一块皮肤围住的小块（眼、嘴、眉）并进去
        nb = {g.index for i in hole for e in bm.faces[i].edges for g in e.link_faces} - set(hole.tolist())
        owners = {int(skl[j]) for j in nb}
        if len(hole) < 150 and len(owners) == 1 and -1 not in owners:
            skl[hole] = owners.pop()
    caps = {}
    for L in range(k):                         # Tripo 把脖子下口封了个平盖：底盖单独一块（藏在毛领里），脖子才是能切开摊平的管子
        m = skl == L; zl = C[m, 2].min()
        cap = m & (FN[:, 2] < -0.7) & (C[:, 2] < zl + 0.03)
        if cap.sum() >= 4:
            skl[cap] = k + len(caps); caps[L] = k + len(caps)
    main = skl >= 0
    lab = -np.ones(NF, int); lab[main] = skl[main]; ACT = main.copy()   # 只重展皮肤，头发、胡子、发绳沿用 Tripo 的 UV
    for L in range(k):
        reg = np.where(skl == L)[0]; bv = border_verts(reg)
        zlow = P[list({v.index for i in reg for v in bm.faces[i].verts}), 2].min()
        if L in caps:                           # 脖子下沿 = 和底盖的交界
            bot = {v.index for i in np.where(skl == caps[L])[0] for v in bm.faces[i].verts} & bv
        else:
            bot = {v for v in bv if any(len(e.link_faces) == 1 for e in bm.verts[v].link_edges) and P[v, 2] < zlow + 0.03}
        cand = [v for v in bv if P[v, 1] > 0 and abs(P[v, 0]) < 0.04 and v not in bot]   # 后中线上最高的边界点（后脑发际线）
        back_top = {max(cand, key=lambda v: P[v, 2])} if cand else set()
        stats[f'皮肤块{L}后侧切缝边'] = dijkstra_seam(reg, back_top, bot, (0, 1, 0))
    front = [L for L in range(k) if FN[skl == L][:, 1].mean() < -0.3]
    for L in front:
        scale_up[L] = 1.6
    NOSPLIT.update(range(k + len(caps)))        # 皮肤块不切（切了脸上就有缝），只要不大面积翻面就接受
    stats['皮肤块面数'] = [int((skl == L).sum()) for L in range(k)]; stats['脸(放大)'] = front
elif MODE == 'body':
    col = face_colors(); r, g, b = col.T
    skin = smooth_label(((r > g) & (g > b) & (r - b > 0.12) & (g > 0.3)).astype(int), 2).astype(bool)
    x, y, z = C.T
    crotch = P[np.abs(P[:, 0]) < 0.015, 2]; crotch = float(crotch[crotch < 1.0].min())
    lab = np.zeros(NF, int); side = np.where(x >= 0, 1, -1)
    arm = np.zeros(NF, bool); stats['腋下z'] = {}
    for s_ in (1, -1):                                       # 腋下以下：和手连着、不碰躯干中间的那一块是手臂；腋下以上按 |x|>0.18 m 竖直切（肩缝）
        sd = (x * s_ > 0); seed = sd & skin & (np.abs(x) > 0.35) & (z > crotch + 0.15)
        for zc in np.arange(1.45, 0.95, -0.01):
            hc = [c for c in components(sd & (z < zc)) if seed[c].any()]
            if hc and all(np.abs(x[c]).min() > 0.1 for c in hc):
                arm[np.concatenate(hc)] = True; arm |= sd & (np.abs(x) > 0.18) & (z >= zc); stats['腋下z'][s_] = round(float(zc), 2); break
        else:
            arm |= sd & (np.abs(x) > 0.18) & (z > crotch + 0.15)
    hand = arm & skin                                        # 袖口以外是手（衣服深蓝、手是肤色，腕缝落在袖口上）
    leg = (z < crotch + 0.02) & ~arm
    foot = leg & skin & (z < 0.2)                            # 裤脚以下是脚
    tor = ~arm & ~leg
    zb = np.round(z / 0.02).astype(int); ymid = {}           # 躯干前后：每 2 cm 高度按 y 中点分
    for k_ in np.unique(zb[tor]):
        yy = y[tor & (zb == k_)]; ymid[k_] = (yy.min() + yy.max()) / 2
    tfront = tor & (y < np.array([ymid.get(k_, 0) for k_ in zb]))
    lab[tfront] = 1; lab[tor & ~tfront] = 2
    for s, base in ((1, 10), (-1, 20)):
        lab[arm & (side == s) & ~hand] = base
        lab[leg & (side == s) & ~foot] = base + 1
        hs = hand & (side == s)
        if hs.any():
            Q = P[list({v.index for i in np.where(hs)[0] for v in bm.faces[i].verts})]
            th = np.linalg.svd(Q - Q.mean(0))[2][2]; th = th * (1 if th[2] >= 0 else -1)   # 手掌厚度方向，朝上为手背
            back = (FN @ th) > 0
            lab[hs & back] = base + 2; lab[hs & ~back] = base + 3
            scale_up[base + 2] = scale_up[base + 3] = 1.3
        fs = foot & (side == s); sole = fs & (FN[:, 2] < -0.5)
        lab[fs & ~sole] = base + 4; lab[fs & sole] = base + 5
    lab = smooth_label(lab, 2)
    label_seams(lab)

    def shared(L, others):
        """L 部位和 others 部位交界上的顶点。"""
        return {v.index for i in np.where(lab == L)[0] for v in bm.faces[i].verts
                if any(lab[g.index] in others for g in v.link_faces)}
    for s, base in ((1, 10), (-1, 20)):
        tube = [('手臂', base, (1, 2), (base + 2, base + 3), (-s * 0.3, 0.2, -1)),     # 肩→腕，切在手臂下侧
                ('腿', base + 1, (1, 2), (base + 4, base + 5), (-s, 0.3, 0)),           # 胯→踝，切在腿内侧
                ('脚面', base + 4, (base + 1,), (base + 5,), (0, 1, 0))]                # 踝→脚底，切在脚跟
        for name, L, A_, B_, hid in tube:
            a = np.where(lab == L)[0]
            if len(a):
                stats[f'{name}切缝{s}'] = dijkstra_seam(a, shared(L, A_), shared(L, B_), hid)
    stats['裆z'] = round(float(crotch), 3)
    stats['各部位面数'] = {int(k): int(v) for k, v in Counter(lab.tolist()).items()}
if MODE != 'body':
    label_seams(lab)
stats['块(分区)'] = int(len(set(lab.tolist())))
LAB = lab; LAB0 = lab.copy()
bm.to_mesh(me); bm.free()
if MODE == 'head':   # 记下皮肤面，统一肤色只调这些面对应的贴图区域
    at = me.attributes.new('皮肤', 'BOOLEAN', 'FACE'); at.data.foreach_set('value', main)

# ---------- 展开：按块展开，不合格的块沿最长轴切两半再展，直到都合格 ----------
old = [u.name for u in me.uv_layers]
OLDUV = np.empty(len(me.loops) * 2); me.uv_layers.active.data.foreach_get('uv', OLDUV)
uvn = me.uv_layers.new(name='UVMap'); me.uv_layers.active = uvn; uvn.active_render = True
uvn.data.foreach_set('uv', OLDUV)
for n in old:
    me.uv_layers.remove(me.uv_layers[n])
bpy.context.scene.tool_settings.use_uv_select_sync = True
CUT = np.empty(len(me.edges), bool); me.edges.foreach_get('use_seam', CUT)   # 最短路径切的缝（在块内部），每轮都保留
nl = len(me.loops); ls = np.empty(NF, np.int32); lt = np.empty(NF, np.int32)
me.polygons.foreach_get('loop_start', ls); me.polygons.foreach_get('loop_total', lt)
A3 = np.empty(NF); me.polygons.foreach_get('area', A3)
EV = np.empty(len(me.edges) * 2, np.int32); me.edges.foreach_get('vertices', EV); EV = EV.reshape(-1, 2)
bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table(); bm.edges.ensure_lookup_table()
EF = [[f.index for f in e.link_faces] for e in bm.edges]
FNB = [[g.index for e in f.edges for g in e.link_faces if g is not f] for f in bm.faces]
bm.free()


def select_faces(mask):
    """编辑模式里按面选择（面选择模式，顶点、边跟着面走）。"""
    bpy.context.view_layer.objects.active = o
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.context.tool_settings.mesh_select_mode = (False, False, True)
    eb = bmesh.from_edit_mesh(me)
    for v in eb.verts:
        v.select = False
    for e in eb.edges:
        e.select = False
    eb.faces.ensure_lookup_table()
    for f in eb.faces:
        f.select = False
    for f in eb.faces:
        if mask[f.index]:
            f.select_set(True)
    eb.select_flush_mode(); bmesh.update_edit_mesh(me)


def islands(lab):
    """同 label 且共边连通的面是一个岛，返回岛号数组。"""
    isl = -np.ones(NF, int); k = 0
    for s0 in range(NF):
        if isl[s0] >= 0:
            continue
        st = [s0]; isl[s0] = k
        while st:
            i = st.pop()
            for j in FNB[i]:
                if isl[j] < 0 and lab[j] == lab[i]:
                    isl[j] = k; st.append(j)
        k += 1
    return isl


def unwrap(isl, method):
    seam = np.array([len(f) != 2 or isl[f[0]] != isl[f[1]] for f in EF])
    seam &= np.array([len(f) >= 2 for f in EF])
    seam |= CUT
    me.edges.foreach_set('use_seam', seam)
    o.select_set(True); select_faces(ACT)
    bpy.ops.uv.unwrap(method=method, fill_holes=False, margin=0.0)
    bpy.ops.object.mode_set(mode='OBJECT')
    uv = np.empty(nl * 2); me.uv_layers.active.data.foreach_get('uv', uv); return uv.reshape(-1, 2)


def face_uv_area(uv):
    out = np.empty(NF)
    for i in range(NF):
        q = uv[ls[i]:ls[i] + lt[i]]
        out[i] = 0.5 * (q[:, 0] * np.roll(q[:, 1], -1) - np.roll(q[:, 0], -1) * q[:, 1]).sum()
    return out


EXPL = set()


def bad_islands(isl, uv):
    sa = face_uv_area(uv); bad = []; EXPL.clear()
    for k in np.unique(isl[ACT]):
        f = np.where(isl == k)[0]
        lp = np.concatenate([np.arange(ls[i], ls[i] + lt[i]) for i in f]); q = uv[lp]
        if not np.isfinite(q).all():
            bad.append(k); EXPL.add(int(k)); continue
        qc = q - q.mean(0); ax = np.linalg.svd(qc, full_matrices=False)[2] if len(q) > 2 else np.eye(2)
        qr = qc @ ax.T; box = np.ptp(qr[:, 0]) * np.ptp(qr[:, 1]); ar = np.abs(sa[f]).sum()
        if len(f) >= 4 and box > 50 * max(ar, 1e-12):          # 展爆、塌成细线（沿块主轴的包围框比面积大太多）
            bad.append(k); EXPL.add(int(k)); continue
        if len(f) < 4:
            continue
        sg = np.sign(sa[f]); maj = 1 if (sg * A3[f]).sum() >= 0 else -1
        flip = (sg != maj).mean()
        r = np.abs(sa[f]) / np.maximum(A3[f], 1e-12); r = r / max(np.median(r), 1e-12)
        off = ((r > 2) | (r < 0.5)).mean()
        if flip > 0.03 or (off > 0.15 and LABK.get(int(k)) not in NOSPLIT):
            bad.append(k)
    return bad


def rewrap(isl, ks, method):
    """只重展 ks 这几个岛。"""
    select_faces(np.isin(isl, list(ks)))
    bpy.ops.uv.unwrap(method=method, fill_holes=False, margin=0.0)
    bpy.ops.object.mode_set(mode='OBJECT')
    uv = np.empty(nl * 2); me.uv_layers.active.data.foreach_get('uv', uv); return uv.reshape(-1, 2)


def planar(isl, ks):
    """兜底：沿岛的平均法线平面投影。"""
    uvd = me.uv_layers.active.data
    for k in ks:
        f = np.where(isl == k)[0]; n = (FN[f] * A3[f, None]).sum(0); n /= np.linalg.norm(n) + 1e-12
        a = np.cross(n, [0, 0, 1] if abs(n[2]) < 0.9 else [1, 0, 0]); a /= np.linalg.norm(a); b_ = np.cross(n, a)
        for i in f:
            for li in range(ls[i], ls[i] + lt[i]):
                p_ = P[me.loops[li].vertex_index]; uvd[li].uv = (float(p_ @ a), float(p_ @ b_))
    uv = np.empty(nl * 2); uvd.foreach_get('uv', uv); return uv.reshape(-1, 2)


LABK = {}
lab = LAB.copy(); nxt = lab.max() + 1; isl = islands(lab); rounds = 0; bad = []
LABK.update({int(isl[i]): int(LAB0[i]) for i in range(NF)})
for rounds in range(1, 9):
    uv = unwrap(isl, 'MINIMUM_STRETCH')
    bad = bad_islands(isl, uv)
    if EXPL:                                   # 最小拉伸展爆的块换保角展开再试
        uv = rewrap(isl, set(EXPL), 'ANGLE_BASED'); bad = bad_islands(isl, uv)
    if not bad or rounds == 8:
        break
    for k in bad:
        f = np.where(isl == k)[0]
        if len(f) < 8:
            continue
        X = C[f] - C[f].mean(0); ax = np.linalg.svd(X, full_matrices=False)[2][0]
        t = X @ ax; lab[f[t > np.median(t)]] = nxt; nxt += 1
    isl = islands(lab); LABK.clear(); LABK.update({int(isl[i]): int(LAB0[i]) for i in range(NF)})
if EXPL:
    uv = planar(isl, EXPL)
stats['展开轮数'] = rounds; stats['剩下不合格的岛'] = len(bad); stats['平面投影兜底的岛'] = len(EXPL)
stats['展开'] = 'MINIMUM_STRETCH（不合格的块保角展开）'
LAB = lab
select_faces(np.ones(NF, bool))
bpy.ops.uv.average_islands_scale()
bpy.ops.object.mode_set(mode='OBJECT')
if scale_up:
    uvd = me.uv_layers.active.data
    for L, s_ in scale_up.items():
        for k in np.unique(isl[np.isin(LAB, [L]) | np.isin(LAB0, [L])]):
            loops = [li for i in np.where(isl == k)[0] for li in range(ls[i], ls[i] + lt[i])]
            A = np.array([uvd[li].uv[:] for li in loops]); cen = A.mean(0)
            for li in loops:
                uvd[li].uv = Vector(cen + (np.array(uvd[li].uv[:]) - cen) * s_)
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.uv.pack_islands(rotate=True, rotate_method='ANY', scale=True, margin_method='FRACTION', margin=MARGIN / SIZE, shape_method='CONCAVE')
bpy.ops.object.mode_set(mode='OBJECT')

# ---------- 统计 ----------
uv = np.empty(nl * 2); me.uv_layers.active.data.foreach_get('uv', uv); uv = uv.reshape(-1, 2)
sa = face_uv_area(uv); r = np.abs(sa) / np.maximum(A3, 1e-12)
for L, s_ in scale_up.items():
    r[(LAB0 == L) | (LAB == L)] /= s_ ** 2          # 有意放大的（脸、手）不算拉伸
r /= np.median(r)
bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5); uvk = bm.loops.layers.uv.active
nseam = 0
for e in bm.edges:                              # 和 Tripo 原 UV 同一口径：一条边两侧 UV 不连续算接缝
    if len(e.link_loops) != 2:
        continue
    l1, l2 = e.link_loops
    a1, b1 = l1[uvk].uv, l1.link_loop_next[uvk].uv
    a2, b2 = (l2[uvk].uv, l2.link_loop_next[uvk].uv) if l2.vert == l1.vert else (l2.link_loop_next[uvk].uv, l2[uvk].uv)
    if (a1 - a2).length > 1e-5 or (b1 - b2).length > 1e-5:
        e.seam = True; nseam += 1
seen = set(); nisl = 0
for f in bm.faces:
    if f.index in seen:
        continue
    nisl += 1; st = [f]; seen.add(f.index)
    while st:
        x_ = st.pop()
        for e in x_.edges:
            if e.seam or len(e.link_faces) != 2:
                continue
            for g in e.link_faces:
                if g.index not in seen:
                    seen.add(g.index); st.append(g)
bm.free()
stats.update({'UV岛': nisl, '接缝边': nseam,
              'UV面积占比': round(float(np.abs(sa).sum()), 3),
              '面积拉伸(偏离中位数超过2倍的面占比)': round(float(((r > 2) | (r < 0.5)).mean()), 3)})
save_any(dst, [o])
json.dump(stats, open(Path(dst).with_suffix('.uv.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('UVSTATS', json.dumps(stats, ensure_ascii=False))
