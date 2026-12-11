"""五件成品按第 03 步 摆放.json 的位置放好，存成一个 .blend（第 05–07 步从这里接着做）。
- 每件导入成品 .blend（四边面），乘上第 03 步存下的变换，再应用变换：所有件都在角色坐标里（脚底 z=0，面朝 −Y，单位米），物体变换都是单位矩阵。
- 素体上标出被各件盖住的顶点（顶点组 藏_<件>），加反选的 Mask 修改器，穿着时看不到素体穿模：
  和第 03 步一样按剪影判断：过素体顶点沿前后、左右、上下三条直线，每条都碰到这件衣服就算盖住（穿出衣服一点的顶点也算，
  藏掉后露出的是衣服本身）；四周偏 8 mm 的四条平行线也要碰到，衣服边缘附近的素体保留（相当于剪影往里收 8 mm）。
  外衣另外加上 z>0.8 m 所有不是肤色的顶点（衬衫）：外衣自带内衬，穿上后素体衬衫哪里都不该露；A-pose 上臂比袖子高、领口边缘
  素体会从内衬穿出来，按剪影判断不全。手臂（|x|>0.16 m、z>0.8 m）上的肤色顶点（手）一律保留，
  离手 3 cm 以内的衬衫袖口也保留（手腕在外衣袖口小筒里，从筒口看进去是深蓝的衬衫袖口，不是切口）。
- 素体形态键「穿外衣_袖口收紧」（值 1）：筒里的手腕、衬衫袖口往筒轴收，不穿出筒壁（袖口收紧.py，筒的位置读 成品/袖口筒.json）。
  素体本身是不穿外衣的样子，第 07 步把这个形态键接到外衣槽：穿外衣开、不穿关。
- 袴从外衣腰带等处穿出来：袴上顶点组 藏_身_外衣 = 在外衣外侧（最近外衣面法线一侧）、离外衣 1.5 cm 内，且那个外衣面朝外（法线和
  从身体中轴往外的水平方向同向，排除内衬）的顶点，穿外衣时藏掉，露出的就是后面的外衣。
  绑腿草鞋：小腿肚比绑腿粗、竖直线也碰不到草鞋，按剪影判断不出来，和第 03 步一样把绑腿上沿（再往下 5 mm）以下的素体全藏掉。
用法: Blender -b --factory-startup --python 组装.py -- <摆放.json> <成品目录> <输出.blend>"""
import bpy, sys, json, numpy as np
from pathlib import Path
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
sys.path.insert(0, str(Path(__file__).resolve().parent)); from 模型文件 import import_any
from 袖口收紧 import squeeze

argv = sys.argv[sys.argv.index('--') + 1:]
P = json.load(open(argv[0], encoding='utf-8')); SRC = Path(argv[1]); DST = argv[2]
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o)
col = bpy.data.collections.new('剑士'); bpy.context.scene.collection.children.link(col)
ROOTS = {'素体': 'base', '身_外衣': '身_外衣', '腿_袴': '腿_袴', '脚_绑腿草鞋': '脚_绑腿草鞋', '头_头发': '头_头发'}
obj = {}
for name, key in ROOTS.items():
    ms = [o for o in import_any(SRC / f'{name}.blend') if o.type == 'MESH']
    assert len(ms) == 1, (name, len(ms))
    o = ms[0]; o.name = name; o.data.name = name
    for c in o.users_collection:
        c.objects.unlink(o)
    col.objects.link(o)
    o.matrix_world = Matrix(P[key]['root']) @ o.matrix_world
    obj[name] = o
bpy.ops.object.select_all(action='DESELECT')
for o in obj.values():
    o.select_set(True)
bpy.context.view_layer.objects.active = obj['素体']
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

body = obj['素体']; me = body.data
V = np.array([v.co[:] for v in me.vertices])
AXES = [(Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))), (Vector((0, 1, 0)), Vector((1, 0, 0)), Vector((0, 0, 1))),
        (Vector((0, 0, 1)), Vector((1, 0, 0)), Vector((0, 1, 0)))]   # 直线方向、两个垂直方向
MARGIN = 0.008


def bvh_of(o):
    m = o.data
    return BVHTree.FromPolygons([v.co.copy() for v in m.vertices], [list(p.vertices) for p in m.polygons])


def skin_mask():
    uvl = me.uv_layers.active.data
    img = next(n.image for n in me.materials[0].node_tree.nodes if n.type == 'TEX_IMAGE' and n.image)
    W, H = img.size; px = np.array(img.pixels[:], np.float32).reshape(H, W, 4)
    vi = np.empty(len(me.loops), np.int32); me.loops.foreach_get('vertex_index', vi)
    uv = np.empty(len(me.loops) * 2, np.float32); uvl.foreach_get('uv', uv); uv = uv.reshape(-1, 2)
    vuv = np.zeros((len(V), 2), np.float32); vuv[vi] = uv
    rgb = px[np.clip((vuv[:, 1] % 1) * (H - 1), 0, H - 1).astype(int), np.clip((vuv[:, 0] % 1) * (W - 1), 0, W - 1).astype(int), :3]
    R, G, B = rgb.T
    return (R > G) & (G > B) & (R - B > 0.12)


stats = {'三角面': {n: sum(len(p.vertices) - 2 for p in o.data.polygons) for n, o in obj.items()}}
stats['三角面']['合计'] = sum(stats['三角面'].values())
stats['藏'] = {}
skin = skin_mask()
for name in ('身_外衣', '腿_袴', '脚_绑腿草鞋'):
    t = bvh_of(obj[name])
    def line_hits(p, d):
        return t.ray_cast(p, d, 2.0)[0] is not None or t.ray_cast(p, -d, 2.0)[0] is not None
    cov = np.array([all(line_hits(Vector(p) + o, d) for d, a, b in AXES
                        for o in (Vector(), a * MARGIN, -a * MARGIN, b * MARGIN, -b * MARGIN)) for p in V])
    if name == '身_外衣':
        arm = (np.abs(V[:, 0]) > 0.16) & (V[:, 2] > 0.8)
        cov = (cov | ((V[:, 2] > 0.8) & ~skin)) & ~(arm & skin)
        # 手腕上方 3 cm 的衬衫袖口也留着：手腕放在外衣袖口小筒里，袖口全藏的话，从筒口看进去是手腕的切口、透空
        H = V[arm & skin & (np.abs(V[:, 0]) > 0.4)]; c_ = np.where(arm & ~skin & (np.abs(V[:, 0]) > 0.35))[0]
        cuff = c_[np.min(np.linalg.norm(V[c_][:, None] - H[None], axis=2), axis=1) < 0.03] if len(H) and len(c_) else c_[:0]
        cov[cuff] = False; stats['留着的衬衫袖口顶点'] = int(len(cuff))
    if name == '脚_绑腿草鞋':
        top = max(v.co.z for v in obj[name].data.vertices); stats['绑腿上沿z'] = round(top, 3)
        cov |= V[:, 2] < top - 0.005
    vg = body.vertex_groups.new(name=f'藏_{name}')
    vg.add([int(i) for i in np.where(cov)[0]], 1.0, 'REPLACE')
    md = body.modifiers.new(f'藏_{name}', 'MASK'); md.vertex_group = vg.name; md.invert_vertex_group = True
    stats['藏'][name] = int(cov.sum())
stats['素体顶点'] = len(V)
coat = obj['身_外衣']; ct = bvh_of(coat); hk = obj['腿_袴']
TUBE = Path(__file__).resolve().parents[1] / '成品/袖口筒.json'   # 手臂对袖口.py 写的
assert TUBE.is_file(), f'缺 {TUBE}：先跑 跑精修.sh 素体（手臂对袖口.py 写）'
X = V.copy()
for side, tb in json.load(open(TUBE, encoding='utf-8')).items():
    X = squeeze(X, tb, ct)
body.shape_key_add(name='Basis', from_mix=False); sk = body.shape_key_add(name='穿外衣_袖口收紧', from_mix=False)
sk.data.foreach_set('co', X.ravel().astype(np.float32)); sk.value = 1.0
d = np.linalg.norm(X - V, axis=1); stats['穿外衣_袖口收紧'] = {'动的顶点': int((d > 1e-5).sum()), '最多(cm)': round(float(d.max()) * 100, 2)}
HV = np.array([v.co[:] for v in hk.data.vertices]); poke = np.zeros(len(HV), bool)
for i, p in enumerate(HV):
    q, n, fi, d = ct.find_nearest(Vector(p), 0.015)
    if q is None:
        continue
    radial = Vector((p[0], p[1], 0))
    if radial.length > 1e-6 and n.dot(radial.normalized()) > 0.2 and (Vector(p) - q).dot(n) > 0:
        poke[i] = True
vg = hk.vertex_groups.new(name='藏_身_外衣'); vg.add([int(i) for i in np.where(poke)[0]], 1.0, 'REPLACE')
md = hk.modifiers.new('藏_身_外衣', 'MASK'); md.vertex_group = vg.name; md.invert_vertex_group = True
stats['袴藏_身_外衣'] = int(poke.sum()); stats['袴顶点'] = len(HV)
for im in bpy.data.images:
    if im.users and not im.packed_file and im.source in ('FILE', 'GENERATED'):
        im.pack()
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=DST, compress=True)
json.dump(stats, open(Path(DST).with_suffix('.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('STATS', json.dumps(stats, ensure_ascii=False))
print('DONE', DST)
