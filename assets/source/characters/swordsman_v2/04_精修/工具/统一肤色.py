"""把一件的肤色调成和另一件一样（头像、素体的手、绑腿草鞋露出来的脚面三处肤色统一）。
- 目标件上哪些像素算皮肤：有「皮肤」面属性（展UV head 模式记下的）就只看这些面的 UV 范围；给了 --zmax 就只看世界坐标面心
  低于 zmax 的面（绑腿草鞋：红脚踝带以下的脚面，z < 0.125 m）；都没有就整张贴图。范围里再按颜色挑：偏暖、不太暗不太亮、不是红绳。
- 参考件同样取皮肤像素的中位数。
- 目标件的像素整体加上「参考中位数 − 目标中位数」（加差值不乘系数：乘系数会把色斑放大）。权重按像素和目标肤色中位数的
  RGB 距离：0.15 以内全调，0.3 以外不调，所以胡子、虹膜、眼白、嘴唇、绑腿花纹基本不动；权重模糊 2 px。
- 第一版只统计 R−G < 0.25 的像素，把头像真正的脸排除了，统计到的是阴影和脖子（中位数偏暗 0.3），整张脸被加亮冲白、
  眼睛发灰（Gemini 审核指出），已改成上面的做法。
用法: Blender -b --factory-startup --python 统一肤色.py -- <目标件> <参考件> <输出.blend（另出同名 .glb、.png）>
      [--zmax 0.125 --摆放 <摆放.json> --件 <目标件名>]"""
import bpy, sys, json, numpy as np
from pathlib import Path
from mathutils import Matrix
sys.path.insert(0, str(Path(__file__).resolve().parent)); from 模型文件 import import_any, save_any

a = sys.argv[sys.argv.index('--') + 1:]
tgt_path, ref_path, dst = a[:3]
opt = dict(zip(a[3::2], a[4::2]))


def load(path):
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    o = next(o for o in import_any(path) if o.type == 'MESH')
    bs = next(n for n in o.data.materials[0].node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    img = bs.inputs['Base Color'].links[0].from_node.image
    W, H = img.size
    return o, img, np.array(img.pixels[:], dtype=np.float32).reshape(H, W, 4)


def raster(me, faces, shape):
    """faces（面索引）的 UV 三角形画到 shape 大小的遮罩上，往外扩 4 px 盖住烘焙留边。"""
    Hh, Wh = shape; mask = np.zeros((Hh, Wh), bool); uvd = me.uv_layers.active.data
    yy, xx = np.mgrid[0:Hh, 0:Wh]
    for i in faces:
        p = me.polygons[i]
        q = np.array([uvd[li].uv[:] for li in p.loop_indices]) * [Wh - 1, Hh - 1]
        for k in range(1, len(q) - 1):
            a_, b_, c_ = q[0], q[k], q[k + 1]
            x0, y0 = np.floor(np.minimum(np.minimum(a_, b_), c_)).astype(int) - 1; x1, y1 = np.ceil(np.maximum(np.maximum(a_, b_), c_)).astype(int) + 2
            x0, y0 = max(x0, 0), max(y0, 0); X = xx[y0:y1, x0:x1]; Y = yy[y0:y1, x0:x1]
            d = (b_[1] - c_[1]) * (a_[0] - c_[0]) + (c_[0] - b_[0]) * (a_[1] - c_[1])
            if abs(d) < 1e-12:
                continue
            l1 = ((b_[1] - c_[1]) * (X - c_[0]) + (c_[0] - b_[0]) * (Y - c_[1])) / d
            l2 = ((c_[1] - a_[1]) * (X - c_[0]) + (a_[0] - c_[0]) * (Y - c_[1])) / d
            mask[y0:y1, x0:x1] |= (l1 >= -0.02) & (l2 >= -0.02) & (1 - l1 - l2 >= -0.02)
    for _ in range(4):
        mask = mask | np.roll(mask, 1, 0) | np.roll(mask, -1, 0) | np.roll(mask, 1, 1) | np.roll(mask, -1, 1)
    return mask


def region(o, px, zmax=None, piece=None):
    me = o.data
    if '皮肤' in me.attributes:
        sk = np.zeros(len(me.polygons), bool); me.attributes['皮肤'].data.foreach_get('value', sk)
        return raster(me, np.where(sk)[0], px.shape[:2]), '皮肤面'
    if zmax is not None:
        M = Matrix(json.load(open(opt['--摆放'], encoding='utf-8'))[piece]['root']) @ o.matrix_world
        fs = [p.index for p in me.polygons if (M @ p.center).z < zmax]
        return raster(me, fs, px.shape[:2]), f'z<{zmax}'
    return np.ones(px.shape[:2], bool), '整张'


def warm(px):
    r, g, b = px[..., 0], px[..., 1], px[..., 2]; lum = (r + g + b) / 3
    return (r > g) & (g > b) & (r - b > 0.12) & (lum > 0.35) & (lum < 0.97) & (g > 0.6 * r)


ro, _, rp = load(ref_path)
rm, rhow = region(ro, rp)
ref = np.median(rp[rm & warm(rp)][:, :3], 0)
o, img, px = load(tgt_path)
zmax = float(opt['--zmax']) if '--zmax' in opt else None
m, how = region(o, px, zmax, opt.get('--件'))
cand = m & warm(px)
cur = np.median(px[cand][:, :3], 0)
dist = np.linalg.norm(px[..., :3] - cur, axis=-1)
w = m * np.clip((0.3 - dist) / 0.15, 0, 1)
for _ in range(2):   # 3x3 模糊两次
    p_ = np.pad(w, 1, mode='edge')
    w = sum(p_[1 + dy:1 + dy + w.shape[0], 1 + dx:1 + dx + w.shape[1]] for dy in (-1, 0, 1) for dx in (-1, 0, 1)) / 9
shift = ref - cur
print('SKIN', Path(tgt_path).name, '范围', how, '肤色', cur.round(3), '→ 参考', Path(ref_path).name, '(', rhow, ')', ref.round(3),
      '加', shift.round(3), '皮肤像素', int(cand.sum()), '调了', int((w > 0.5).sum()))
px[..., :3] = np.clip(px[..., :3] + shift * w[..., None], 0, 1)
img.pixels[:] = px.ravel()
png = str(Path(dst).with_suffix('.png'))
img.filepath_raw = png; img.file_format = 'PNG'; img.save()
# 导入的贴图是打包的，直接导出会用回旧数据：先存 PNG，换成读这个文件
img.unpack(method='REMOVE') if img.packed_file else None
img.filepath = png; img.source = 'FILE'; img.reload()
chk = np.array(img.pixels[:], dtype=np.float32).reshape(px.shape)
print('CHECK max diff after reload', float(np.abs(chk - px).max().round(4)))
save_any(dst, glb_too=True)
print('DONE', dst)
