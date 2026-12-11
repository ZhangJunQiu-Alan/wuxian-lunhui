"""外衣删掉袖子后下角多出来的袖口小筒。
Tripo 按输入图的正面、背面各做了一个袖口：前下角一个（单独一块，手从这里出来），后下角一个（长在袖子下沿的末端，
截面是个 Y：下沿的厚边往上分成两片，中间是约 3.5 cm 深的杯形空腔）。正式四视图侧面看手是从袖子前面出来的，用户验收时也指出
「衣服这里有两个袖口」。删掉后面那个：
1. 角色坐标（摆放.json，面朝 −Y，+x 是左手）里两边各给一个小筒的轴心 c、轴向 a（朝筒口），左右不完全对称，分开给。
2. 低面数版：种子是离轴 5 cm 内、轴向位置 > 2.5 cm、法线和轴向接近（|n·a| > 0.5）的面（筒口那一圈）；沿边往外扩，只扩到
   离轴 5 cm 内、轴向位置 > −4 cm、法线朝着轴或背着轴（筒壁，|n·径向| > 0.7）的面。不加法线条件会扩到旁边袖子下沿的镶边上，
   洞口绕着袖角拧成一团，补不平。删完后小筒附近挂着的碎片也删掉（见 drop_dangling），直到没有。
3. 加 --补洞：每边正好一个洞口（不是就报错）。洞口不在一个平面上，整个补一个面会对折、穿出旁边的镶边，所以先在窄口
   （不相邻、还没有边相连的两个洞口点 < 2.5 cm）连边把洞分成几块：4 个点以内补一个面；再多就往里加一圈点 + 中心点，里面的点反复取邻点平均，
   得到顺着洞口弯的曲面。都拆成三角面。UV 整块一个岛（洞口按弧长摆在圆上，里面取邻点平均，三角面不会翻），放在贴图空着的地方；
   面属性「补洞」= 1，烘焙.py 给这块取洞边袖子烘好颜色的中位数。补完检查：没有洞、和不相邻的面不穿插、UV 不翻。
高面数版（烘焙来源）不动：它太密、法线太碎，同样的办法删会留下半个筒、撕破内衬；补洞面又不从它取色，删了没用。
用法: Blender -b --factory-startup --python 删后袖口.py -- <摆放.json> <输入> <输出> [--补洞]"""
import bpy, bmesh, sys, json, numpy as np
from pathlib import Path
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
sys.path.insert(0, str(Path(__file__).resolve().parent)); from 模型文件 import import_any, save_any

argv = sys.argv[sys.argv.index('--') + 1:]
P = json.load(open(argv[0], encoding='utf-8')); SRC, DST = argv[1], argv[2]; FILL = '--补洞' in argv
TUBES = {'左': ((0.504, 0.132, 1.062), (0.496, 0.142, -0.856)), '右': ((-0.491, 0.132, 1.069), (-0.571, 0.112, -0.813))}
RMAX, TMIN, TLIP, RAD = 0.05, -0.04, 0.025, 0.7
ROOT = Matrix(P['身_外衣']['root'])
stats = {}


def faces_world(o):
    M = ROOT @ o.matrix_world; n = len(o.data.polygons)
    F = np.empty((n, 3)); o.data.polygons.foreach_get('center', F.ravel())
    Nl = np.empty((n, 3)); o.data.polygons.foreach_get('normal', Nl.ravel())
    A4 = np.array(M); F = F @ A4[:3, :3].T + A4[:3, 3]
    Nw = Nl @ np.array(M.to_3x3().inverted().transposed()).T; Nw /= np.linalg.norm(Nw, axis=1, keepdims=True) + 1e-12
    return M, F, Nw


def zone_of(F, pad=0.0):
    z = np.zeros(len(F), bool)
    for c, a in TUBES.values():
        c = np.array(c); a = np.array(a) / np.linalg.norm(a); R = F - c; t = R @ a
        z |= (np.linalg.norm(R - np.outer(t, a), axis=1) < RMAX + pad) & (t > TMIN - pad) & (t < 0.08 + pad)
    return z


def drop_dangling(bm, zf, spike=np.radians(60)):
    """挂着的碎片删掉，直到没有。返回删了几个。碎片有两种：
    两条以上边露在洞口的面；洞口上的尖角（一个洞口点上所有面的角加起来 < 60°，左袖原来连着小筒的两片细三角面
    删完小筒后就是这样，补洞会把它封成一根往下垂的刺）。"""
    n = 0
    while True:
        zs = [f for f in zf if f.is_valid]; zset = set(zs)
        dang = {f for f in zs if sum(e.is_boundary for e in f.edges) >= 2}
        for v in {v for f in zs for v in f.verts if v.is_boundary}:
            if sum(l.calc_angle() for l in v.link_loops) < spike and all(g in zset for g in v.link_faces):
                dang |= set(v.link_faces)
        if not dang:
            return n
        n += len(dang); bmesh.ops.delete(bm, geom=list(dang), context='FACES')


def cup_faces(o, bm, F, Nw):
    """小筒的面（布尔数组）。"""
    n = len(bm.faces)
    sel = np.zeros(n, bool)
    for side, (c, a) in TUBES.items():
        c = np.array(c); a = np.array(a) / np.linalg.norm(a)
        R = F - c; t = R @ a; Rp = R - np.outer(t, a); r = np.linalg.norm(Rp, axis=1)
        nr = np.abs((Nw * Rp).sum(1)) / np.maximum(r, 1e-9)          # 法线朝轴（或背离轴）的程度：筒壁接近 1
        ok = (r < RMAX) & (t > TMIN) & (t < 0.08) & ((nr > RAD) | (t > TLIP))
        seed = np.nonzero(ok & (t > TLIP) & (np.abs(Nw @ a) > 0.5))[0]
        got = np.zeros(n, bool); got[seed] = True; st = list(seed)
        while st:
            f = bm.faces[st.pop()]
            for e in f.edges:
                for g in e.link_faces:
                    if not got[g.index] and ok[g.index]:
                        got[g.index] = True; st.append(g.index)
        stats[f'{o.name}:{side}'] = int(got.sum()); sel |= got
    return sel


def rings_near(bm, W, c):
    """离 c 6 cm 内的边界环。沿旁边面的绕向走（洞口有的点被两段边界共用，按无向边走会断开）。
    外衣别处有 Tripo 带的非流形边，那里的边界走不通，跳过；走不通的地方在 c 附近就报错。"""
    starts = {}
    for e in bm.edges:
        if e.is_boundary:
            l = e.link_loops[0]; starts.setdefault(l.vert, []).append(l)
    used = set(); out = []
    for l0 in [l for ls in starts.values() for l in ls]:
        if l0 in used:
            continue
        ring = [l0.vert]; l = l0; used.add(l0)
        while True:
            w = l.link_loop_next.vert
            if w is l0.vert:
                break
            nx = [x for x in starts.get(w, []) if x not in used]
            if not nx:
                assert min(np.linalg.norm(W(v) - np.array(c)) for v in ring) > 0.08, '小筒附近的边界走不通'
                ring = None; break
            l = nx[0]; used.add(l); ring.append(w)
        if ring and np.linalg.norm(np.mean([W(v) for v in ring], 0) - np.array(c)) < 0.06:
            out.append(ring)
    return out


def split_ring(ring, W, d0=0.025):
    """洞口在窄口（不相邻、两边各隔至少 2 个点、距离 < d0 的两个点）处分开，递归，返回几个小环（绕向不变）。"""
    P = np.array([W(v) for v in ring]); k = len(ring); best = None
    for i in range(k):
        for j in range(i + 3, k):
            if k - (j - i) >= 3:
                d = np.linalg.norm(P[i] - P[j])
                if d < d0 and (best is None or d < best[0]) and not any(e.other_vert(ring[i]) is ring[j] for e in ring[i].link_edges):
                    best = (d, i, j)
    if best is None:
        return [ring]
    _, i, j = best
    return split_ring(ring[i:j + 1], W, d0) + split_ring(ring[j:] + ring[:i + 1], W, d0)


def cross2(p, q):
    return p[0] * q[1] - p[1] * q[0]


def uv_occupancy(bm, uvl, G):
    """UV 三角形光栅化到 G×G 格（2048 贴图上每格 8 像素），再往外扩一圈（3×3）。"""
    occ = np.zeros((G, G), bool); gx, gy = np.meshgrid(np.arange(G) + 0.5, np.arange(G) + 0.5)
    for f in bm.faces:
        uv = np.array([l[uvl].uv[:] for l in f.loops]) * G
        for i in range(1, len(uv) - 1):
            a_, b_, c_ = uv[0], uv[i], uv[i + 1]; x0, y0 = np.floor(np.minimum(np.minimum(a_, b_), c_)).astype(int); x1, y1 = np.ceil(np.maximum(np.maximum(a_, b_), c_)).astype(int)
            x0, y0, x1, y1 = max(x0, 0), max(y0, 0), min(x1, G), min(y1, G)
            if x1 <= x0 or y1 <= y0:
                continue
            X = gx[y0:y1, x0:x1]; Y = gy[y0:y1, x0:x1]
            d = (b_[1] - c_[1]) * (a_[0] - c_[0]) + (c_[0] - b_[0]) * (a_[1] - c_[1])
            if abs(d) < 1e-12:
                continue
            w0 = ((b_[1] - c_[1]) * (X - c_[0]) + (c_[0] - b_[0]) * (Y - c_[1])) / d
            w1 = ((c_[1] - a_[1]) * (X - c_[0]) + (a_[0] - c_[0]) * (Y - c_[1])) / d
            occ[y0:y1, x0:x1] |= (w0 >= 0) & (w1 >= 0) & (1 - w0 - w1 >= 0)
        for x, y in uv.astype(int):
            occ[min(max(y, 0), G - 1), min(max(x, 0), G - 1)] = True
    pad = np.pad(occ, 1); out = np.zeros_like(occ)
    for dy in range(3):
        for dx in range(3):
            out |= pad[dy:dy + G, dx:dx + G]
    return out


for o in list(bpy.data.objects):
    bpy.data.objects.remove(o)
ms = [o for o in import_any(SRC) if o.type == 'MESH']
for o in ms:
    M, F, Nw = faces_world(o); Mi = M.inverted()
    bm = bmesh.new(); bm.from_mesh(o.data); bm.faces.ensure_lookup_table(); bm.verts.ensure_lookup_table()
    sel = cup_faces(o, bm, F, Nw)
    if not sel.any():
        bm.free(); continue
    zf = [bm.faces[i] for i in np.nonzero(zone_of(F, 0.015) & ~sel)[0]]
    bmesh.ops.delete(bm, geom=[bm.faces[i] for i in np.nonzero(sel)[0]], context='FACES')
    stats[f'{o.name}:碎面'] = drop_dangling(bm, zf)
    loose = [v for v in bm.verts if not v.link_faces]
    if loose:
        bmesh.ops.delete(bm, geom=loose, context='VERTS')
    if FILL:
        bm.verts.ensure_lookup_table(); bm.faces.ensure_lookup_table()
        uvl = bm.loops.layers.uv.active
        attr = bm.faces.layers.int.get('补洞') or bm.faces.layers.int.new('补洞')
        W = lambda v: np.array((M @ v.co)[:])
        loops = []
        for side, (c, a) in TUBES.items():
            got = rings_near(bm, W, c)
            assert len(got) == 1, f'{side}边应该正好一个洞口，找到 {len(got)} 个'
            assert len(set(got[0])) == len(got[0]), f'{side}边洞口有重复点（8 字形），补不了'
            loops.append((side, got[0][::-1]))         # 反过来走，新面和旁边的面绕向一致
        G = 256; occ = uv_occupancy(bm, uvl, G)
        # 贴图密度（UV 每米）和 UV 朝向（有向面积的正负），取洞口旁边的面
        dens, sgn = [], []
        for side, ring in loops:
            for v in ring:
                for f in v.link_faces:
                    p = [M @ x.co for x in f.verts]; uv = [l[uvl].uv for l in f.loops]
                    a3 = sum((p[i] - p[0]).cross(p[i + 1] - p[0]).length / 2 for i in range(1, len(p) - 1))
                    au = sum((uv[i] - uv[0]).cross(uv[i + 1] - uv[0]) / 2 for i in range(1, len(uv) - 1))
                    if a3 > 1e-9:
                        dens.append(np.sqrt(abs(au) / a3)); sgn.append(np.sign(au))
        dens = float(np.median(dens)); want = 1.0 if np.sum(sgn) >= 0 else -1.0
        used = occ.copy()
        for side, ring in loops:
            lf = next(e for e in ring[0].link_edges if e.other_vert(ring[0]) is ring[1]).link_faces[0]
            k = len(ring); Pw = np.array([W(v) for v in ring]); C = Pw.mean(0)
            _u, _s, _vt = np.linalg.svd(Pw - C); _d = (Pw - C) @ _vt[2]; _p2 = np.stack([(Pw - C) @ _vt[0], (Pw - C) @ _vt[1]], 1)
            _ang = np.unwrap(np.arctan2(_p2[:, 1], _p2[:, 0])); stats.setdefault('洞口形状', []).append({'边': side, '点': k, '半径cm': round(float(np.linalg.norm(_p2, axis=1).mean()) * 100, 1),
                '离平面最多cm': round(float(np.abs(_d).max()) * 100, 1), '绕圈': round(float((_ang[-1] - _ang[0]) / (2 * np.pi)), 2)})
            # 几何：洞口有几处窄口（不相邻的两个洞口点离得近，< 2.5 cm），先在窄口连一条边把洞分成几块；
            # 每块：4 个点以内直接补一个面；再多就往里加一圈点 + 中心一个点（四边面一圈 + 三角面一圈），
            # 里面的点反复取邻点平均（洞口不动），得到一张顺着洞口弯的曲面。洞口不在一个平面上，
            # 整个洞补一个面会对折、穿出旁边的镶边（Gemini 指出）。最后都拆成三角面，导出时不会再换对角线。
            new = []; subs = split_ring(ring, W)
            for sr in subs:
                P_ = np.array([W(v) for v in sr]); C_ = P_.mean(0); k_ = len(sr)
                if k_ <= 4:
                    new += bmesh.ops.triangulate(bm, faces=[bm.faces.new(sr)], quad_method='BEAUTY')['faces']; continue
                mid = [bm.verts.new(Mi @ Vector((p + C_) / 2)) for p in P_]; cen = bm.verts.new(Mi @ Vector(C_))
                quads, tris = [], []
                for i in range(k_):
                    j = (i + 1) % k_
                    quads.append(bm.faces.new((sr[i], sr[j], mid[j], mid[i]))); tris.append(bm.faces.new((mid[i], mid[j], cen)))
                Mw = np.array([W(v) for v in mid])
                for _ in range(300):
                    Mw = (P_ + np.roll(Mw, 1, 0) + np.roll(Mw, -1, 0) + Mw.mean(0)) / 4
                for v, p in zip(mid, Mw):
                    v.co = Mi @ Vector(p)
                cen.co = Mi @ Vector(Mw.mean(0))
                new += tris + bmesh.ops.triangulate(bm, faces=quads, quad_method='BEAUTY')['faces']
            # UV：整块补丁一个岛。洞口按弧长摆在圆上，里面的点取 UV 邻点平均（Tutte 嵌入，三角面不会翻）
            Pw = np.array([W(v) for v in ring]); L = np.linalg.norm(np.roll(Pw, -1, 0) - Pw, axis=1)
            th = 2 * np.pi * np.concatenate([[0], np.cumsum(L)[:-1]]) / L.sum()
            uvmap = {v: np.array([np.cos(t), np.sin(t)]) for v, t in zip(ring, th)}
            inner = list({v for f in new for v in f.verts} - set(ring)); nb = {v: set() for v in inner}
            for f in new:
                for e in f.edges:
                    a_, b_ = e.verts
                    if a_ in nb: nb[a_].add(b_)
                    if b_ in nb: nb[b_].add(a_)
            for v in inner:
                uvmap[v] = np.zeros(2)
            for _ in range(500):
                for v in inner:
                    uvmap[v] = np.mean([uvmap[w] for w in nb[v]], 0)
            area = sum(f.calc_area() for f in new) * float(np.linalg.det(np.array(M.to_3x3()))) ** (2 / 3)
            R0 = np.sqrt(area / np.pi) * dens                  # 圆盘面积和补的面一样大（贴图密度和旁边一样）
            f0 = new[0]; u3 = [uvmap[l.vert] for l in f0.loops]; ar = cross2(u3[1] - u3[0], u3[2] - u3[0])
            if np.sign(ar) != want:
                uvmap = {v: q * np.array([-1, 1]) for v, q in uvmap.items()}
            spot = None
            for scale in (1, 0.75, 0.5, 0.35):              # 放不下就缩小（补的地方整块一个颜色，密度低一点没关系）
                R = R0 * scale; cells = int(np.ceil(2 * R * G)) + 2
                for gy in range(G - cells + 1):
                    for gx in range(G - cells + 1):
                        if not used[gy:gy + cells, gx:gx + cells].any():
                            spot = (gx, gy); break
                    if spot:
                        break
                if spot:
                    break
            assert spot, f'贴图上没有空位放补洞的 UV：{side} 最小也要 {cells} 格'
            uvmap = {v: q * R for v, q in uvmap.items()}
            used[spot[1]:spot[1] + cells, spot[0]:spot[0] + cells] = True
            off = (np.array(spot) + 1) / G + R
            for f in new:
                f[attr] = 1; f.material_index = lf.material_index; f.smooth = True
                for l in f.loops:
                    l[uvl].uv = Vector(uvmap[l.vert] + off)
                u3 = [np.array(l[uvl].uv[:]) for l in f.loops]
                assert np.sign(cross2(u3[1] - u3[0], u3[2] - u3[0])) == want, f'{side}边补洞 UV 翻了'
            # 检查：补的面之间、和旁边的面的折角；和不相邻的面穿插
            bm.normal_update()
            ns = set(new)
            din = [np.degrees(e.calc_face_angle(0)) for f in new for e in f.edges if len(e.link_faces) == 2 and all(g in ns for g in e.link_faces)]
            dbd = [np.degrees(e.calc_face_angle(0)) for f in new for e in f.edges if len(e.link_faces) == 2 and not all(g in ns for g in e.link_faces)]
            stats.setdefault(f'补洞{side}', []).append({'洞口点': k, '分成几块(点数)': [len(x) for x in subs], '新三角面': len(new), '最大折角(补丁里面)': round(max(din), 1), '最大折角(和洞边)': round(max(dbd), 1), 'UV格': list(map(int, spot)), 'UV缩放': scale})
        bm.verts.index_update(); bm.faces.index_update()
        newf = [f for f in bm.faces if f[attr]]
        V_ = [M @ v.co for v in bm.verts]
        A_ = BVHTree.FromPolygons(V_, [[v.index for v in f.verts] for f in newf])
        others = [f for f in bm.faces if not f[attr]]
        B_ = BVHTree.FromPolygons(V_, [[v.index for v in f.verts] for f in others])
        hit = [(newf[x], others[y]) for x, y in A_.overlap(B_) if not (set(newf[x].verts) & set(others[y].verts))]
        stats['补洞穿插'] = len(hit)
        assert not hit, f'补洞和旁边的面穿插 {len(hit)} 处'
        for side, (c, a) in TUBES.items():
            assert not rings_near(bm, W, c), f'{side}边补完还有洞'
    bm.to_mesh(o.data); bm.free(); o.data.update()
print('DELETED', json.dumps(stats, ensure_ascii=False))
save_any(DST, ms)
print('DONE', DST)
