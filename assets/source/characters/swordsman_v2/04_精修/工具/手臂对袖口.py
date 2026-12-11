"""素体小臂掰直，手腕放进外衣袖口。
素体 A-pose 手肘弯 32–39°，小臂朝前伸，手腕在身体前面约 17–20 cm；外衣宽袖垂直挂着，袖口（袖子外端前下角的卷边筒）在侧面，
所以侧面看手飘在袖口前面。做法：
1. 关节：肩 = |x|≈0.21 m 处、z>1.36 的顶点中心；从肩出发每 1.5 cm 一圈取手臂顶点中心，第一圈以肤色为主的是手腕；
   肩—腕连线上偏离最大的那圈是肘。
2. 袖口（用第 04 步低面数外衣成品 成品/身_外衣.blend 算，没有就报错，先跑外衣）：外衣大袖子前下角有一截空心小筒（内袖的袖口，内半径约 3 cm、长约 10 cm），手应该从筒口伸出来。
   先取袖子最外 5 cm、前半边、最下 8 cm 的顶点中心当初值；筒附近 5 cm 内的面法线做加权协方差，最小特征向量就是筒轴（圆筒侧面法线
   都和轴垂直），再用法线所在直线求最近点得到轴心；沿轴往外每 5 mm 向四周打 16 条射线，四周打不到外衣（< 12 条）的地方就是筒口。
   目标：手腕放在筒口附近：在筒口往外 1.5 cm 到往里 3.5 cm、离轴心 0–8 mm 的范围里试（深度 5 mm 一档、偏移 4 mm 一档），每个位置
   按下面的 IK 摆好手，数手和手腕上方 3 cm 衬衫袖口（组装时这截不藏）有多少点插进外衣里，取最少的（一样多取离筒口、轴心最近的）。
   手掌比筒口宽，手掌卡在筒口时筒口的边会锯齿状地切进手背；手腕伸出筒口一点，筒口卡在细一些的衬衫袖口上，像内衣袖口露出来。
   衬衫袖口比筒的内径粗，又斜着进筒，会穿出筒壁：试位置时按穿外衣的样子把筒里的手腕往轴心收（袖口收紧.py）再数。
   收紧不写进素体：素体是不穿外衣的样子，组装.py 给素体加形态键「穿外衣_袖口收紧」，穿外衣时开。筒的位置存到 成品/袖口筒.json。
3. 两节骨头的 IK（上臂、小臂长度都不变）：手腕正好落在目标；肩、腕距离定了以后，小臂只能在一个圆锥上转，取圆锥上离筒轴最近的
   方向（小臂顺着筒出来），由此定肘的位置。上臂绕肩转（离肩心 2–10 cm、且 |x| 0.24–0.30 m 平滑过渡），
   小臂和手绕新的肘转（肘前后 4 cm 平滑过渡）。
   第三版目标是那截筒的顶点中心往里收 3 cm、肘朝「手臂往下压 12°、往后摆 5°」那一侧，小臂和筒轴差了约 26°，手背从筒上面的
   米色滚边穿了出去（用户验收时指出，左右手都是），已改成上面的做法。
   第一版不做 IK：小臂比肘到目标长，就把小臂和手往回平移 4.7–7 cm，平移集中在肘前后 8 cm 里，肘部被压出一圈折痕、小臂短了
   17–25%（Gemini 审核指出），已改掉。
   第二版肩部权重只按离肩心的距离算，手臂范围却在 |x|=0.24 一刀切，腋下离肩心 8–10 cm 的顶点在切线外侧已经转了大半、内侧不动，
   肩外侧出了台阶，边最多拉长 13 倍（Gemini 第二轮审核指出）；现在权重同时按 |x| 从 0.24 到 0.30 渐变。
   袖子里的手臂仍会穿出袖子一部分，穿外衣时这段手臂藏起来（第 07 步按部位隐藏），只留手。
按第 03 步 摆放.json 的变换在世界坐标里算，再变回各 GLB 自己的坐标，所以同一坐标系的高面数版和四边面版都能用。
用法: Blender -b --factory-startup --python 手臂对袖口.py -- <摆放.json> <输出目录> <输入glb/fbx/blend> [...]
输入是 .fbx/.blend 时输出 .blend（保留四边面），否则输出 .glb。"""
import bpy, sys, json, numpy as np
from pathlib import Path
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parent)); from 模型文件 import import_any, save_any
from 袖口收紧 import squeeze as 收紧
argv = sys.argv[sys.argv.index('--') + 1:]
P = json.load(open(argv[0], encoding='utf-8')); OUT = Path(argv[1]); OUT.mkdir(parents=True, exist_ok=True)
INPUTS = argv[2:]
BASE_M = Matrix(P['base']['root'])


def clear():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)


def load(glb, M):
    new = import_any(glb)
    root = bpy.data.objects.new('root', None); bpy.context.scene.collection.objects.link(root)
    for o in new:
        if o.parent is None:
            o.parent = root
    root.matrix_world = M; bpy.context.view_layer.update()
    return root, [o for o in new if o.type == 'MESH']


def world(o):
    mw = np.array(o.matrix_world)
    co = np.array([v.co[:] for v in o.data.vertices])
    return co @ mw[:3, :3].T + mw[:3, 3]


def skin_mask(o):
    me = o.data
    img = next(n.image for m in me.materials for n in m.node_tree.nodes
               if n.type == 'TEX_IMAGE' and n.image and any(l.to_socket.name == 'Base Color' for l in n.outputs['Color'].links))
    W, H = img.size; px = np.array(img.pixels[:], dtype=np.float32).reshape(H, W, 4)
    uv = np.zeros((len(me.vertices), 2))
    for l in me.loops:
        uv[l.vertex_index] = me.uv_layers.active.data[l.index].uv
    c = px[np.clip((uv[:, 1] * H).astype(int), 0, H - 1), np.clip((uv[:, 0] * W).astype(int), 0, W - 1), :3]
    return (c[:, 0] > c[:, 1]) & (c[:, 1] > c[:, 2]) & (c[:, 0] - c[:, 2] > 0.12)


def coat_faces(objs):
    """外衣所有面的世界坐标面心、法线、面积，和一棵世界坐标的 BVH（打射线找筒口用）。"""
    Fc, Fn, Fa, V, T, off = [], [], [], [], [], 0
    for o in objs:
        me = o.data; n = len(me.polygons); mw = np.array(o.matrix_world); R = mw[:3, :3]
        c = np.empty(n * 3); me.polygons.foreach_get('center', c)
        nn = np.empty(n * 3); me.polygons.foreach_get('normal', nn)
        a = np.empty(n); me.polygons.foreach_get('area', a)
        Fc.append(c.reshape(-1, 3) @ R.T + mw[:3, 3])
        nw = nn.reshape(-1, 3) @ np.linalg.inv(R); Fn.append(nw / np.linalg.norm(nw, axis=1)[:, None]); Fa.append(a)
        V += [Vector(v) for v in world(o)]; T += [tuple(i + off for i in p.vertices) for p in me.polygons]; off += len(me.vertices)
    return np.concatenate(Fc), np.concatenate(Fn), np.concatenate(Fa), BVHTree.FromPolygons(V, T)


def cuff_tube(seed, sgn):
    """袖口小筒：轴心、朝外的轴向、筒口离轴心的距离、内半径。seed 和返回值都在 x 翻到正侧的坐标里。"""
    m3 = np.array([sgn, 1, 1]); c = seed * m3
    for _ in range(2):
        m = np.linalg.norm(CF - c, axis=1) < 0.05
        w, v = np.linalg.eigh((CN[m] * CA[m, None]).T @ CN[m]); a = v[:, 0] * (1 if v[0, 0] * sgn > 0 else -1)
        Am = np.zeros((3, 3)); b = np.zeros(3)
        for f, n, wt in zip(CF[m], CN[m], CA[m]):
            q = n - (n @ a) * a; q /= np.linalg.norm(q) + 1e-12; Pm = np.eye(3) - np.outer(q, q) - np.outer(a, a)
            Am += wt * Pm; b += wt * Pm @ f
        k = CA[m].sum(); c = np.linalg.solve(Am + k * np.outer(a, a), b + k * np.outer(a, a) @ c)
    av = Vector(a); p1 = av.orthogonal().normalized(); p2 = av.cross(p1); tm, rin = None, []
    for t in np.arange(0, 0.15, 0.005):
        q = Vector(c + t * a); hits = [CB.ray_cast(q, p1 * np.cos(g) + p2 * np.sin(g), 0.06) for g in np.linspace(0, 2 * np.pi, 17)[:-1]]
        d = [h[3] for h in hits if h[0] is not None]
        if len(d) < 12:
            tm = t - 0.0025; break
        rin.append(np.median(d))
    assert tm is not None and len(rin) >= 3, f'袖口小筒没找到（筒口 {tm}，量到 {len(rin)} 段）'
    return c * m3, a * m3, tm, float(np.median(rin))


def inside_coat(P):
    """P 里每个点是不是在外衣里面（最近面的法线背对这个点），只看离外衣 3 cm 以内的点。"""
    out = np.zeros(len(P), bool)
    for i, p in enumerate(P):
        loc, nrm, k, d = CB.find_nearest(Vector(p), 0.03)
        if k is not None and (Vector(p) - loc).dot(nrm) < 0:
            out[i] = True
    return out


def squeeze(X, tb):
    """X 是 x 翻到正侧的坐标；翻回世界坐标交给 袖口收紧.squeeze。"""
    tc, ta, tm, rin, sgn = tb; m3 = np.array([sgn, 1, 1])
    return 收紧(X * m3, dict(c=tc * m3, a=ta * m3, mouth=tm, rin=rin), CB) * m3


def ik(S, E, Wr, T, ta):
    """两节 IK：手腕到 T，小臂取离筒轴最近的方向。返回新肘、两段旋转、小臂方向。"""
    L1, L2 = float(np.linalg.norm(E - S)), float(np.linalg.norm(Wr - E)); D = float(np.linalg.norm(T - S))
    if D > L1 + L2 - 0.005:                     # 够不着：目标往肩收到刚好够着
        T = S + (T - S) * (L1 + L2 - 0.005) / D; D = L1 + L2 - 0.005
    u = (T - S) / D; cb = (L2 * L2 + D * D - L1 * L1) / (2 * L2 * D)
    w_ = ta - (ta @ u) * u; w_ /= np.linalg.norm(w_)
    f = cb * u + np.sqrt(max(0.0, 1 - cb * cb)) * w_
    En = T - L2 * f
    k1, a1 = axis_angle(E - S, En - S)
    f1 = rodrigues((Wr - E)[None], k1, np.array([a1]))[0]
    k2, a2 = axis_angle(f1, T - En)
    return T, En, k1, a1, k2, a2, f


def axis_angle(a, b):
    a = a / np.linalg.norm(a); b = b / np.linalg.norm(b); k = np.cross(a, b); n = np.linalg.norm(k)
    return (k / n if n > 1e-9 else np.array([1.0, 0, 0])), float(np.arctan2(n, a @ b))


def rodrigues(P, k, ang):
    """P (n,3) 绕单位轴 k 转 ang (n,) 弧度。"""
    c, s_ = np.cos(ang)[:, None], np.sin(ang)[:, None]
    return P * c + np.cross(k, P) * s_ + np.outer(P @ k, k) * (1 - c)


# ---------- 关节和目标（用第 03 步的高面数素体和外衣） ----------
clear()
_, bm = load(P['base']['glb'], BASE_M); _, cm = load(P['身_外衣']['glb'], Matrix(P['身_外衣']['root']))
B = world(bm[0]); SK = skin_mask(bm[0])
C = np.concatenate([world(o) for o in cm])
# 袖口小筒、收紧、穿插检查用第 04 步的低面数外衣（穿在身上看到的是它，筒口边比高面数粗糙）；没有就报错
S4 = Path(__file__).resolve().parents[1]
LO_COAT = S4 / '成品/身_外衣.blend'
if not LO_COAT.is_file():
    sys.exit(f'缺 {LO_COAT}：先跑 跑精修.sh 外衣（袖口小筒要用第 04 步的低面数外衣找）')
_, lm = load(str(LO_COAT), Matrix(P['身_外衣']['root'])); CF, CN, CA, CB = coat_faces(lm); print('COAT 低面数', LO_COAT)
J = {}
for sgn in (1, -1):
    X = B * [sgn, 1, 1]
    arm = (X[:, 0] > 0.24) & (X[:, 2] > 0.85)
    S = X[(np.abs(X[:, 0] - 0.21) < 0.01) & (X[:, 2] > 1.36)].mean(0)
    A = X[arm]; d = np.linalg.norm(A - S, axis=1); sk = SK[arm]
    rings = []
    for r in np.arange(0.02, 0.75, 0.015):
        m = np.abs(d - r) < 0.0075
        if m.sum() > 20:
            rings.append((A[m].mean(0), sk[m].mean() > 0.5))
    wi = next(i for i, (c, s) in enumerate(rings) if s); Wr = rings[wi][0]
    pts = np.array([c for c, s in rings[:wi + 1]]); u = (Wr - S) / np.linalg.norm(Wr - S)
    dev = np.linalg.norm((pts - S) - np.outer((pts - S) @ u, u), axis=1); E = pts[int(np.argmax(dev))]
    Cx = C * [sgn, 1, 1]
    outer = Cx[(Cx[:, 0] > Cx[:, 0].max() - 0.05) & (Cx[:, 1] < np.median(Cx[Cx[:, 0] > Cx[:, 0].max() - 0.05][:, 1]))]
    tube = outer[outer[:, 2] < outer[:, 2].min() + 0.08].mean(0)
    tc, ta, tm, rin = cuff_tube(tube, sgn)
    hand = A[sk & (d > np.linalg.norm(Wr - S) - 0.01)]; hand = hand[::max(1, len(hand) // 1500)]   # 手（肤色、从手腕往外）
    nsk = A[~sk & (d > np.linalg.norm(Wr - S) - 0.08)]; nsk = nsk[::max(1, len(nsk) // 3000)]
    band = nsk[np.min(np.linalg.norm(nsk[:, None] - hand[None], axis=2), axis=1) < 0.03]          # 手腕上方 3 cm 的衬衫袖口
    hand = np.concatenate([hand, band])
    p1 = np.cross(ta, [0, 0, 1.0]); p1 /= np.linalg.norm(p1); p2 = np.cross(ta, p1); best = None
    for dep in np.arange(-0.015, 0.036, 0.005):
        for o1 in (-0.008, -0.004, 0, 0.004, 0.008):
            for o2 in (-0.008, -0.004, 0, 0.004, 0.008):
                if o1 * o1 + o2 * o2 > 0.0081 ** 2:
                    continue
                Tc = tc + (tm - dep) * ta + o1 * p1 + o2 * p2
                Tq, En, k1, a1, k2, a2, f = ik(S, E, Wr, Tc, ta)
                h = S + rodrigues(hand - S, k1, np.full(len(hand), a1)); h = En + rodrigues(h - En, k2, np.full(len(hand), a2))
                h = squeeze(h, (tc, ta, tm, rin, sgn))
                n_in = int(inside_coat(h * [sgn, 1, 1]).sum())
                key = (n_in, abs(dep) + np.hypot(o1, o2))
                if best is None or key < best[0]:
                    best = (key, dep, o1, o2, Tq, En, k1, a1, k2, a2, f)
    (n_in, _), dep, o1, o2, T, En, k1, a1, k2, a2, f = best
    L1, L2 = float(np.linalg.norm(E - S)), float(np.linalg.norm(Wr - E))
    J[sgn] = dict(S=S, E=En, dE=L1, k1=k1, a1=a1, k2=k2, a2=a2, tube=(tc, ta, tm, rin, sgn))
    bend0 = np.degrees(np.arccos(np.dot(E - S, Wr - E) / L1 / L2))
    bend1 = np.degrees(np.arccos(np.dot(En - S, T - En) / L1 / L2))
    print('TUBE', '左手' if sgn > 0 else '右手', '轴心', tc.round(3), '轴向', ta.round(3), '筒口', round(float(tm), 3), '内半径', round(rin, 3),
          '手腕在筒口往里', round(float(dep), 3), '偏移', (o1, o2), '手和袖口插进外衣的点', n_in, '/', len(hand),
          '小臂和筒轴夹角', round(float(np.degrees(np.arccos(np.clip(f @ ta, -1, 1)))), 1))
    print('JOINTS', '左手' if sgn > 0 else '右手', 'S', S.round(3), 'E', E.round(3), '->', En.round(3), 'W', Wr.round(3), '->', T.round(3), '袖口', tube.round(3),
          '上臂长', round(L1, 3), '小臂长', round(L2, 3), '肘弯', round(float(bend0), 1), '->', round(float(bend1), 1))


def deform(Xw):
    out = Xw.copy()
    for sgn, j in J.items():
        X = Xw * [sgn, 1, 1]
        arm = (X[:, 0] > 0.24) & (X[:, 2] > 0.85)
        d = np.linalg.norm(X - j['S'], axis=1)
        t = np.clip((d - 0.02) / 0.08, 0, 1); ws = t * t * (3 - 2 * t)
        t = np.clip((X[:, 0] - 0.24) / 0.06, 0, 1); ws = ws * t * t * (3 - 2 * t)   # 手臂范围 |x|>0.24 的边界上权重也要是 0
        t = np.clip((d - (j['dE'] - 0.04)) / 0.08, 0, 1); we = t * t * (3 - 2 * t)
        idx = np.nonzero(arm & (ws > 0))[0]
        p = j['S'] + rodrigues(X[idx] - j['S'], j['k1'], j['a1'] * ws[idx])
        p = j['E'] + rodrigues(p - j['E'], j['k2'], j['a2'] * we[idx])
        out[idx] = p * [sgn, 1, 1]
    return out


TUBE_JSON = S4 / '成品/袖口筒.json'   # 组装.py 用它做「穿外衣_袖口收紧」形态键；L/R 是角色自己的左右（面朝 −Y，+x 是左手）
json.dump({('L' if sg > 0 else 'R'): dict(c=(j['tube'][0] * [sg, 1, 1]).round(5).tolist(), a=(j['tube'][1] * [sg, 1, 1]).round(5).tolist(),
                                          mouth=round(float(j['tube'][2]), 5), rin=round(float(j['tube'][3]), 5)) for sg, j in J.items()},
          open(TUBE_JSON, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

# ---------- 变形每个输入 ----------
for src in INPUTS:
    clear()
    root, ms = load(src, BASE_M)
    n = 0
    for o in ms:
        Xw = world(o); Xn = deform(Xw); n += int((np.abs(Xn - Xw).sum(1) > 1e-6).sum())
        inv = np.array(o.matrix_world.inverted())
        loc = Xn @ inv[:3, :3].T + inv[:3, 3]
        o.data.vertices.foreach_set('co', loc.ravel().astype(np.float32)); o.data.update()
    root.matrix_world = Matrix.Identity(4); bpy.context.view_layer.update()
    # 根节点放回单位矩阵导出，坐标和输入 GLB 一致
    for o in list(root.children):
        o.parent = None
    bpy.data.objects.remove(root)
    dst = OUT / (Path(src).stem + '_手臂对袖口' + ('.blend' if Path(src).suffix.lower() in ('.fbx', '.blend') else '.glb'))
    save_any(dst, image_format='JPEG')
    print('DONE', dst.name, '动了', n, '个顶点')
