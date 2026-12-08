# 剑士武器精修版（2026-12-08）：照通过验收的设定图（<id>/参考图.png）建模。
# 用法：Blender -b --python 精修武器.py -- <武器 id> [--no-render]
# 每把输出：<id>/<id>.blend、<id>/贴图.png、<id>/预览/*.png；游戏用的 glb 覆盖 assets/models/weapons/swordsman/<id>/
import bpy, math, os, sys
import numpy as np
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import importlib, 精修库 as K
importlib.reload(K)
from 精修库 import Sheet, Frame, Mesh, profile, lathe, blade, plate, strands, side_place, face_place, affine_place, front_proj, \
    closeup_proj, closeup_place, torus

REPO = os.path.abspath(os.path.join(HERE, "../../../.."))
OUT = os.path.join(REPO, "assets/models/weapons/swordsman")
GAME_TRIS = {"saya": 12000, "sheath": 12000, "gourd": 8000, "qinglong": 18000, "lu": 8000, "xian": 8000, "jue": 8000,
             "default": 12000}   # 游戏用副本的三角面数


def setup(wid, convex=()):
    """convex：刀身的外框，每列填实再做贴图（见 Sheet.convex_fill）"""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sheet = Sheet(os.path.join(HERE, wid, "参考图.png"))
    for box in convex:
        sheet.convex_fill(box)
    img = sheet.texture(os.path.join(HERE, wid, "贴图.png"))
    return sheet, img


def end_dome(fr, a0, depth, vc, R_px):
    """柄头圆顶（侧面投影在这里会拉成放射条纹）：把柄头侧面那块图正对着投上去，看起来是带纹样的端面"""
    k = abs(fr.su)
    return lambda a, P: (a0 + R_px + P[:, 0] / k, vc + (P[:, 2] - float(fr.Z(vc))) / k) if a < a0 + depth else None


def mats(img, **kinds):
    """kinds: 名字 → (金属度, 粗糙度)"""
    return {k: K.material(f"{img.name}_{k}", img, *v) for k, v in kinds.items()}


def assemble(name, mesh, materials):
    ob = mesh.build(name, materials)
    return K.finish(ob)


# ———— 物干竿 ————

def monohoshizao():
    sheet, img = setup("monohoshizao", convex=[(472, 80, 1829, 165)])
    M = mats(img, steel=(0.75, 0.28), metal=(0.6, 0.45), gold=(0.7, 0.32), cord=(0.0, 0.85), wood=(0.0, 0.45))
    order = [M["steel"], M["metal"], M["gold"], M["cord"], M["wood"]]
    STEEL, METAL, GOLD, CORD, WOOD = range(5)
    s = 0.91 / (1828 - 468)                      # 刃长 0.91 米
    fr = Frame(397, 117, s, y0=0.047)            # 刀镡背面在 y=0.047（和旧版一样，手握的位置不变）
    hilt = 0.77                                  # 设定图的柄偏粗，截面缩到 3.3 cm 高

    sword = Mesh()
    lathe(sword, sheet, fr, profile(sheet, 22, 76, 1, 70, 165), n=40, aspect=0.78, radial=hilt, relief=0.004, mat=METAL,
          cap=(True, False), proj=end_dome(fr, 22, 6, 117, 22))                    # 柄头
    lathe(sword, sheet, fr, profile(sheet, 76, 371, 1, 70, 165, smooth=3, soft=10), n=48, aspect=0.78, radial=hilt, relief=0.003,
          mat=CORD, cap=(False, False))                                           # 卷柄
    lathe(sword, sheet, fr, profile(sheet, 371, 403, 1, 70, 165), n=40, aspect=0.78, radial=hilt, relief=0.004, mat=METAL,
          cap=(False, True))                                                      # 缘
    # 刀镡：用左下的正面特写，直径缩到和柄一致的比例
    tb = (36, 448, 376, 812)
    dia_px = tb[3] - tb[1]
    sc = (203 - 32) * s * hilt / dia_px
    plate(sword, sheet, tb, 0.0062, face_place((tb[0] + tb[2]) / 2, (tb[1] + tb[3]) / 2, sc, float(fr.Y(403)) + 0.0031),
          shape="round", edge=5, relief=0.0035, step=2, mat=METAL, uv_inset=3, wall=4)
    lathe(sword, sheet, fr, profile(sheet, 412, 470, 1, 80, 160, skip=[(412, 428)]), n=24, xr=0.0062, relief=0.002, mat=GOLD)   # 刀铐
    blade(sword, sheet, fr, profile(sheet, 470, 1829, 2, 80, 165, smooth=2, soft=12), kind="jp", thick=(0.0074, 0.0048), mat=STEEL)
    sword_ob = assemble("monohoshizao", sword, order)

    # 鞘：下排。鞘口在 y=-0.15，鞘身沿 +Y；绳结和穗子另外做
    fs = Frame(404, 270, s, y0=-0.15)
    knots = [(484, 590), (1280, 1368)]
    saya = Mesh()
    body = profile(sheet, 404, 1828, 2, 236, 300, skip=[(510, 562), (1305, 1343)], smooth=3, soft=20)
    rings = lathe(saya, sheet, fs, body, n=40, aspect=0.62, relief=0.002, mat=WOOD)
    blue = (sheet.rgb[..., 2] - sheet.rgb[..., 0]) * 255 > 8
    half_x = lambda u: 0.62 * (np.interp(u, body[0], body[2] - body[1]) / 2) * s
    for (ka, kb), band in zip(knots, [(509, 562), (1305, 1343)]):
        bp = profile(sheet, band[0], band[1], 1, 236, 300, mask=blue | sheet.fg, smooth=0,
                     fix_lo=lambda a: np.interp(a, body[0], body[1]) - 2.5, fix_hi=lambda a: np.interp(a, body[0], body[2]) + 2.5)
        lathe(saya, sheet, fs, bp, n=40, aspect=0.66, relief=0.004, mat=CORD)          # 缠在鞘上的绳
        x0 = -half_x((ka + kb) / 2) - 0.003
        plate(saya, sheet, (ka, 276, kb, 349), 0.010, side_place(fs, x0), shape="dome", power=0.45, relief=0.004,
              mask=blue, step=1, mat=CORD)                                          # 蝴蝶结和穗子头
        mid = (ka + kb) // 2 + (1 if ka < 1000 else 0)
        for a0, a1, seed in ((ka, mid, 1), (mid, kb, 2)):
            strands(saya, sheet, fs, (a0, 347, a1, 428), n=46, r=0.00055, depth=0.9, mat=CORD, mask=blue, seed=seed, x0=x0)
    saya_ob = assemble("monohoshizao_saya", saya, order)
    return {"monohoshizao": sword_ob, "saya": saya_ob}, {"saya": "sheath"}


# ———— 断水：越王勾践剑形制 ————

def duanshui():
    sheet, img = setup("duanshui", convex=[(464, 60, 1833, 175)])
    M = mats(img, bronze=(0.85, 0.34), cord=(0.0, 0.85), inlay=(0.45, 0.38), lacquer=(0.1, 0.3))
    order = [M["bronze"], M["cord"], M["inlay"], M["lacquer"]]
    BRONZE, CORD, INLAY, LACQ = range(4)
    s = 0.56 / (1832 - 462)                      # 刃长 0.56 米（和旧版一样）
    fr = Frame(386, 116, s, y0=0.042)            # 剑格靠柄的一面在 y=0.042
    sword = Mesh()
    # 剑首：侧面是一圈圈的同心环，正面特写投到圆顶上
    k = (107 / 2) * s / 174
    lathe(sword, sheet, fr, profile(sheet, 21, 84, 1, 50, 185, smooth=1), n=56, aspect=1.0, relief=0.0025, mat=BRONZE,
          cap=(True, False), proj=lambda a, P: front_proj(910, 600, k, zc=float(fr.Z(116)))(a, P) if a < 45 else None)
    band = lambda a: BRONZE if (180 <= a <= 207 or 283 <= a <= 307 or a >= 371) else CORD
    lathe(sword, sheet, fr, profile(sheet, 84, 384, 1, 60, 175, smooth=1), n=40, aspect=0.86, relief=0.0018, mat=band,
          cap=(False, True))                                                     # 握把、两道箍、剑格前的颈
    # 剑格：左下的特写（剑身竖着穿过），竖向 → 沿剑身，横向 → 刃宽方向，厚度朝 X
    gy0, gy1 = float(fr.Y(384)), float(fr.Y(462))
    sy = (gy1 - gy0) / (700 - 470)
    sz = (float(fr.Z(204)) - float(fr.Z(28))) / (616 - 128)
    plate(sword, sheet, (128, 470, 617, 701), 0.026,
          affine_place((0, (gy0 + gy1) / 2, float(fr.Z(116))), 372, 585, (0, 0, sz), (0, -sy, 0), (-1, 0, 0)),
          shape="round", edge=16, relief=0.0045, step=2, mat=INLAY, uv_inset=7, wall=14)
    blade(sword, sheet, fr, profile(sheet, 456, 1833, 2, 60, 175, smooth=2, soft=6, skip=[(456, 464)]), kind="jian", thick=(0.0095, 0.0055),
          mat=BRONZE, ridge=0.5)
    sword_ob = assemble("duanshui", sword, order)

    # 剑鞘：中间一行。鞘口在 y=-0.15
    fs = Frame(380, 305, s, y0=-0.15)
    sh = Mesh()
    part = lambda a: INLAY if (a < 462 or 1044 <= a <= 1118 or a >= 1667) else LACQ
    lathe(sh, sheet, fs, profile(sheet, 379, 1814, 1, 236, 378, smooth=2, soft=30, breaks=(388, 462, 1044, 1118, 1667, 1790)),
          n=48, aspect=0.5, relief=0.0012,
          mat=part, cap=(True, True))
    sheath_ob = assemble("duanshui_sheath", sh, order)
    return {"duanshui": sword_ob, "sheath": sheath_ob}, {}


# ———— 干将莫邪：阳剑金装龟文，阴剑银装水纹 ————

def ganjiang_moye():
    sheet, img = setup("ganjiang_moye", convex=[(506, 80, 1826, 160), (507, 270, 1826, 350)])
    M = mats(img, gold=(0.85, 0.3), silver=(0.85, 0.3), cord=(0.0, 0.8), dark=(0.8, 0.4), bright=(0.9, 0.22), tassel=(0.0, 0.85))
    order = [M[k] for k in ("gold", "silver", "cord", "dark", "bright", "tassel")]
    GOLD, SILVER, CORD, DARK, BRIGHT, TASSEL = range(6)
    s = 0.62 / (1825 - 505)                      # 刃长 0.62 米
    out = {}

    # 干将（上排）
    fr = Frame(404, 118, s, y0=0.042)
    g = Mesh()
    lathe(g, sheet, fr, profile(sheet, 38, 97, 1, 60, 175, smooth=1), n=48, aspect=0.86, relief=0.003, mat=GOLD, cap=(True, False),
          proj=end_dome(fr, 38, 9, 118, 30))
    lathe(g, sheet, fr, profile(sheet, 97, 401, 1, 70, 165, smooth=1, soft=6, breaks=(97, 401)), n=44, aspect=0.86,
          relief=0.0022, mat=CORD, cap=(False, True))
    plate(g, sheet, (176, 452, 321, 816), 0.016, closeup_place(fr, (403, 31, 474, 202), (174, 457, 320, 811)),
          shape="round", edge=10, relief=0.0045, step=2, mat=GOLD, uv_inset=5, wall=8)
    lathe(g, sheet, fr, profile(sheet, 472, 505, 1, 80, 160, smooth=1), n=36, aspect=0.62, relief=0.003, mat=GOLD,
          proj=closeup_proj(fr, 475, 119, 320, 642, 0.46))
    blade(g, sheet, fr, profile(sheet, 500, 1826, 2, 80, 160, smooth=2, soft=8, skip=[(500, 506)]), kind="jian", thick=(0.0082, 0.0052), mat=DARK)
    out["ganjiang"] = assemble("ganjiang", g, order)

    # 莫邪（第二排），剑首挂环和白穗子
    fr = Frame(410, 310, s, y0=0.042)
    m = Mesh()
    lathe(m, sheet, fr, profile(sheet, 70, 129, 1, 268, 346, smooth=1), n=48, aspect=0.86, relief=0.003, mat=SILVER, cap=(True, False),
          proj=end_dome(fr, 70, 8, 307, 26))
    lathe(m, sheet, fr, profile(sheet, 129, 409, 1, 270, 346, smooth=1, soft=6, breaks=(129, 409)), n=44, aspect=0.86,
          relief=0.0022, mat=CORD, cap=(False, True))
    plate(m, sheet, (1081, 452, 1211, 816), 0.016, closeup_place(fr, (411, 231, 468, 395), (1080, 457, 1212, 811)),
          shape="round", edge=10, relief=0.003, step=2, mat=SILVER, uv_inset=5, wall=8)
    lathe(m, sheet, fr, profile(sheet, 466, 506, 1, 270, 350, smooth=1), n=36, aspect=0.62, relief=0.003, mat=SILVER,
          proj=closeup_proj(fr, 468, 312, 1212, 641, 0.44))
    blade(m, sheet, fr, profile(sheet, 501, 1826, 2, 270, 350, smooth=2, soft=8, skip=[(501, 507)]), kind="jian", thick=(0.008, 0.005), mat=BRIGHT)
    torus(m, sheet, fr, 55, 309, 11 * s, 3.2 * s, axis="x", mat=SILVER)                     # 挂环
    torus(m, sheet, fr, 54, 327, 11 * s, 2.6 * s, axis="y", mat=SILVER)                     # 小环
    lathe(m, sheet, Frame(410, 310, s, y0=0.042), profile(sheet, 339, 370, 1, 36, 76, axis="v", smooth=1), n=24,
          relief=0.0015, mat=TASSEL, axis="v")                                              # 穗子头
    strands(m, sheet, fr, (26, 366, 88, 463), n=70, r=0.0007, depth=0.9, mat=TASSEL, seed=3)
    out["moye"] = assemble("moye", m, order)
    return out, {}


# ———— 湖中剑：十字护手长剑，轮形剑首嵌蓝宝石；蓝皮剑鞘金饰 ————

def excalibur():
    sheet, img = setup("excalibur", convex=[(372, 105, 1812, 200)])
    M = mats(img, gold=(0.85, 0.32), leather=(0.0, 0.62), steel=(0.6, 0.32), gem=(0.15, 0.08))
    order = [M["gold"], M["leather"], M["steel"], M["gem"]]
    GOLD, LEATHER, STEEL, GEM = range(4)
    s = 0.80 / (1811 - 366)                      # 刃长 0.80 米
    fr = Frame(331, 151, s, y0=0.050)            # 护手靠柄的一面在 y=0.05
    rgb = sheet.rgb
    blue = (rgb[..., 2] - rgb[..., 0]) > 0.12
    red = (rgb[..., 0] - rgb[..., 1]) > 0.25
    sw = Mesh()
    # 剑首：轮形，正面朝 X，用中间的正面特写；蓝宝石另外鼓出来
    pom_side, pom_close = (38, 107, 114, 194), (818, 472, 1045, 702)
    Vp, Up = np.mgrid[0:sheet.H, 0:sheet.W]
    disc = (Up - 931.0) ** 2 + (Vp - 586.0) ** 2 <= 114.5 ** 2                 # 特写里轮下面紧接着颈，框到 703 行会切出一道平底
    plate(sw, sheet, (816, 468, 1048, 703), 0.017, closeup_place(fr, pom_side, pom_close), shape="round", edge=12,
          relief=0.0035, step=1, mat=GOLD, uv_inset=4, wall=9, mask=disc)
    for side in (1, -1):
        plate(sw, sheet, (880, 530, 985, 650), 0.009, closeup_place(fr, pom_side, pom_close, x0=-side * 0.0062, eh=(-side, 0, 0)),
              shape="dome", power=0.55, step=1, mask=blue, mat=GEM, relief=0.001, smooth=4)
    lathe(sw, sheet, fr, profile(sheet, 115, 129, 1, 120, 185, smooth=0), n=36, aspect=0.9, relief=0.002, mat=GOLD,
          cap=(True, True))                                                      # 剑首下的金箍（114 列以前是轮的边，量进来会多出两片薄翅）
    lathe(sw, sheet, fr, profile(sheet, 127, 332, 1, 115, 190, smooth=1, soft=5, breaks=(127, 315, 332)), n=44, aspect=0.88,
          relief=0.0022, mat=lambda a: GOLD if a >= 315 else LEATHER, cap=(False, False), inset=3.0)   # 蓝皮握把缠金丝，靠护手是金箍
    # 十字护手：两条横臂（绕竖直轴转出来，用下排特写的贴图），中间方块用特写
    # 横臂在特写里横着放，粗细占 604–639 行：每一圈按绕臂的角度均匀铺满这 35 行（按位置截断会让朝柄、朝刃的两面重复取边上一行，拉成白条）
    def arm(cu0, a0, k):
        def proj(a, P):
            d = P[:, 1] - P[:, 1].mean()
            t = np.clip(d / max(np.abs(d).max(), 1e-9), -1, 1)
            return np.full(len(P), cu0 + (a - a0) / k), 621.5 + 15.0 * (0.5 * t + np.arcsin(t) / math.pi)
        return proj
    def arm_prof(a0, a1, frozen):   # 靠中间方块的几行会量进方块本身（变成一圈银色的檐）：那几行用方块外的宽度
        A_, lo_, hi_ = profile(sheet, a0, a1, 1, 322, 380, axis="v", smooth=3)
        f = (A_ > frozen) if a0 < 150 else (A_ < frozen)
        lo_[f], hi_[f] = np.interp(frozen, A_, lo_), np.interp(frozen, A_, hi_)
        return A_, lo_, hi_
    lathe(sw, sheet, fr, arm_prof(10, 133, 120), n=28, aspect=1.0, relief=0.0012, mat=GOLD,
          axis="v", cap=(True, False), proj=arm(82, 10, 0.46))
    lathe(sw, sheet, fr, arm_prof(168, 290, 182), n=28, aspect=1.0, relief=0.0012, mat=GOLD,
          axis="v", cap=(False, True), proj=arm(478, 168, 0.48))
    plate(sw, sheet, (360, 574, 455, 668), 0.024, closeup_place(fr, (331, 130, 368, 171), (362, 576, 452, 666), rot=True),
          shape="round", edge=8, relief=0.003, step=1, mat=GOLD, uv_inset=3, wall=6)
    blade(sw, sheet, fr, profile(sheet, 362, 1812, 2, 110, 195, smooth=2, soft=24, skip=[(362, 373)]), kind="jian", thick=(0.0085, 0.0045),
          mat=STEEL, fuller=(440, 1470))
    sword_ob = assemble("excalibur", sw, order)

    # 剑鞘：中间一行，鞘口在 y=-0.15
    fs = Frame(298, 365, s, y0=-0.15)
    sh = Mesh()
    part = lambda a: GOLD if (a < 422 or 920 <= a <= 1034 or a >= 1614) else LEATHER
    lathe(sh, sheet, fs, profile(sheet, 298, 1806, 1, 292, 432, smooth=2, soft=24, skip=[(964, 994)],
                                 breaks=(298, 422, 920, 1034, 1614, 1806)),
          n=48, aspect=0.42, relief=0.0016, mat=part, cap=(True, True),
          proj=lambda a, P: closeup_proj(fs, 1614, 365, 1268, 630, 0.38)(a, P) if a >= 1614 else None)
    half_x = 0.42 * 44 * s
    plate(sh, sheet, (962, 340, 996, 392), 0.012, side_place(fs, -half_x - 0.001), shape="dome", power=0.6, mask=red | sheet.fg,
          step=1, mat=GEM, smooth=3)                                              # 鞘中间金箍上的红宝石
    sheath_ob = assemble("excalibur_sheath", sh, order)
    return {"excalibur": sword_ob, "sheath": sheath_ob}, {}


# ———— 纯阳剑：太极剑格、北斗七星，黄穗；红木鞘；酒葫芦 ————

def chunyang():
    sheet, img = setup("chunyang", convex=[(482, 80, 1826, 175)])
    M = mats(img, gold=(0.85, 0.32), wood=(0.05, 0.42), steel=(0.6, 0.32), guard=(0.55, 0.35), tassel=(0.0, 0.85),
             gourd=(0.05, 0.45), cord=(0.0, 0.85))
    order = [M[k] for k in ("gold", "wood", "steel", "guard", "tassel", "gourd", "cord")]
    GOLD, WOOD, STEEL, GUARD, TASSEL, GOURD, CORD = range(7)
    rgb = sheet.rgb
    yellow = (rgb[..., 0] - rgb[..., 2]) > 0.3
    red = ((rgb[..., 0] - rgb[..., 1]) > 0.22) & (rgb[..., 0] > 0.35)
    s = 0.72 / (1825 - 481)                      # 刃长 0.72 米
    fr = Frame(428, 125, s, y0=0.042)            # 剑格（圆盘）靠柄的一面在 y=0.042
    hilt = 0.82                                  # 设定图的柄偏粗
    sw = Mesh()
    lathe(sw, sheet, fr, profile(sheet, 56, 118, 1, 75, 172, smooth=1), n=48, aspect=0.9, radial=0.86, relief=0.003, mat=GOLD,
          cap=(True, False), proj=end_dome(fr, 56, 6, 125, 28))                  # 剑首
    band = lambda a: GOLD if (185 <= a <= 216 or 289 <= a <= 322 or a >= 362) else WOOD
    lathe(sw, sheet, fr, profile(sheet, 118, 433, 1, 80, 172, smooth=1, soft=5, skip=[(378, 433)], breaks=(118, 186, 216, 289, 322, 362)),
          n=44, aspect=0.9, radial=hilt, relief=0.002, mat=band, cap=(False, True),
          proj=lambda a, P: (np.full(len(P), 362 + (a - 362) * 15 / 71), fr.v(P[:, 2])) if a > 362 else None)
          # 柄尾的金箍（设定图里被剑格挡住的一段）用金箍本身的图拉长
    # 太极圆盘：左下正面特写，正对刀身方向
    n0 = len(sw.UV)
    plate(sw, sheet, (52, 400, 436, 796), 0.010, face_place(244, 598, (213 - 35) * s / 376, float(fr.Y(437))),
          shape="round", edge=10, relief=0.003, step=2, mat=GUARD, uv_inset=4, wall=7)
    # 太极图（特写里半径 100 像素）中心一大块被柄和金箍挡住：把整幅太极（连同两个鱼眼）沿半径压进露在外面的那一圈
    for i in range(n0, len(sw.UV)):
        du, dv = sw.UV[i][:, 0] * sheet.W - 245, (1 - sw.UV[i][:, 1]) * sheet.H - 598
        r = np.hypot(du, dv)
        rt = np.where(r < 56, r * 20 / 56, 20 + (r - 56) * 80 / 44)
        f = np.where(r < 100, rt / np.maximum(r, 1e-6), 1.0)
        sw.UV[i] = sheet.uv(245 + du * f, 598 + dv * f)
    lathe(sw, sheet, fr, profile(sheet, 444, 482, 1, 80, 172, smooth=1), n=36, aspect=0.6, radial=0.8, relief=0.003,
          mat=GOLD)                                                                # 剑格前的金箍（比设定图细一点，露出太极）
    blade(sw, sheet, fr, profile(sheet, 478, 1826, 2, 80, 175, smooth=2, soft=20), kind="jian", thick=(0.0075, 0.0045), mat=STEEL)
    # 剑首挂环、绳、珠子、盘长结、黄穗
    torus(sw, sheet, fr, 37.5, 124.5, 9.3 * s, 4.2 * s, axis="x", mat=GOLD)
    A_ = np.arange(46.0, 59.0)                                                   # 剑首尾上挂环的钮
    lathe(sw, sheet, fr, (A_, np.full(len(A_), 121.0), np.full(len(A_), 129.0)), n=16, mat=GOLD, cap=(False, False))
    V_, U_ = np.mgrid[0:sheet.H, 0:sheet.W]
    no_ring = (U_ - 37.5) ** 2 + (V_ - 124.5) ** 2 > 15.0 ** 2
    no_pommel = ~((U_ >= 49) & (V_ < 149))                                       # 149 行以上 49 列往右是剑首本身，量进来绳头会宽出一圈平台
    lathe(sw, sheet, fr, profile(sheet, 136, 181, 1, 28, 54, axis="v", mask=sheet.fg & no_ring & no_pommel, skip=[(136, 141)],
                                 smooth=3), n=16, relief=0.001, mat=TASSEL, axis="v")   # 136–141 行被挂环挡住，接着下面的粗细
    lathe(sw, sheet, fr, profile(sheet, 179, 203, 1, 26, 60, axis="v", smooth=0), n=24, relief=0.0015, mat=GOLD, axis="v")
    lathe(sw, sheet, fr, profile(sheet, 205, 219, 1, 30, 56, axis="v", smooth=0), n=20, relief=0.001, mat=GOLD, axis="v")
    plate(sw, sheet, (18, 214, 78, 247), 0.013, side_place(fr, 0.0), shape="dome", power=0.5, relief=0.002, mask=yellow,
          step=1, mat=TASSEL, smooth=3)
    strands(sw, sheet, fr, (18, 243, 88, 405), n=90, r=0.00065, depth=0.9, mat=TASSEL, mask=yellow, seed=5)
    sword_ob = assemble("chunyang", sw, order)

    # 剑鞘
    fs = Frame(384, 302, s, y0=-0.15)
    sh = Mesh()
    part = lambda a: GOLD if (a < 448 or a > 1707) else WOOD
    lathe(sh, sheet, fs, profile(sheet, 384, 1826, 1, 240, 365, smooth=2, soft=25, breaks=(384, 448, 1707, 1826)), n=48,
          aspect=0.5, relief=0.0014, mat=part, cap=(True, True))
    sheath_ob = assemble("chunyang_sheath", sh, order)

    # 酒葫芦：竖着转出来，塞子朝 +Y（y=0），身子往 -Y
    c = 1634.0
    fg_ = Frame(c, 378, s)
    gd = Mesh()
    body = profile(sheet, 445, 791, 1, 1500, 1775, axis="v", mask=sheet.fg & ~red, skip=[(575, 607)], smooth=2, soft=3)
    A, lo, hi = body
    R_px = lambda v: np.interp(v, A, c - lo)
    lathe(gd, sheet, fg_, (A, lo, 2 * c - lo), n=56, relief=0.0015, mat=GOURD, axis="v", center=lambda a: c, cap=(True, True))
    lathe(gd, sheet, fg_, profile(sheet, 378, 446, 1, 1600, 1680, axis="v", smooth=1), n=36, relief=0.0012, mat=WOOD, axis="v",
          cap=(True, True))                                                      # 木塞
    for v in (587, 598):                                                         # 腰上两股红绳（设定图里在 582–605 行）
        # 正投影时环的左右两头落在轮廓外，取到的是外扩的葫芦色：改成只在绳那几行里取
        cord_uv = lambda A, B, v=v: (c + float(R_px(v)) * 0.85 * (0.5 * np.sin(A) + np.arcsin(np.sin(A)) / math.pi),
                                     v + 4.0 * np.sin(B))
        torus(gd, sheet, fg_, c, v, float(R_px(v)) * s + 0.002, 0.0028, axis="z", mat=CORD, n=56, proj=cord_uv)
    front = lambda u, v, h: (-math.sqrt(max(float(R_px(min(max(v, 446), 790))) ** 2 - (u - c) ** 2, 0.0)) * s - 0.003 - h,
                             float(fg_.Y(u)), float(fg_.Z(v)))
    plate(gd, sheet, (1678, 574, 1764, 742), 0.0065, front, shape="dome", power=0.5, relief=0.0015, mask=red, step=1,
          mat=CORD, smooth=4)                                                    # 打结垂下的两股绳
    for box, seed in (((1680, 735, 1720, 809), 1), ((1722, 735, 1760, 809), 2)):
        x0 = -math.sqrt(max(float(R_px(760)) ** 2 - ((box[0] + box[2]) / 2 - c) ** 2, 0.0)) * s - 0.006
        strands(gd, sheet, fg_, box, n=40, r=0.0006, depth=0.8, mat=CORD, mask=red, seed=seed, x0=x0)
    gourd_ob = gd.build("chunyang_gourd", order, matrix=[[1, 0, 0, 0], [0, 0, -1, 0], [0, 1, 0, 0], [0, 0, 0, 1]])
    K.finish(gourd_ob)
    return {"chunyang": sword_ob, "sheath": sheath_ob, "gourd": gourd_ob}, {}


# ———— 髭切：平安太刀，毛拔形镂空金属柄，葵形镡；黑漆金莳绘太刀鞘，两个足金物 ————

def higekiri():
    sheet, img = setup("higekiri", convex=[(482, 50, 1863, 220)])
    sheet.paint_holes((130, 520, 870, 680))                          # 柄的镂空窗
    sheet.paint_holes((95, 60, 375, 140))
    M = mats(img, gold=(0.85, 0.32), silver=(0.85, 0.3), steel=(0.65, 0.28), lacquer=(0.1, 0.25))
    order = [M[k] for k in ("gold", "silver", "steel", "lacquer")]
    GOLD, SILVER, STEEL, LACQ = range(4)
    s = 0.80 / (1862 - 480)                      # 刃长约 0.80 米
    fr = Frame(414, 104, s, y0=0.047)            # 镡靠柄的一面在 y=0.047
    hilt = 0.8
    k = 0.437                                    # 柄部特写像素 → 侧视像素
    fh = Frame(950, 600, s * k, y0=float(fr.Y(414)), z0=float(fr.Z(104)))   # 特写里柄的轴心在 v=600
    hw = Mesh()
    lathe(hw, sheet, fh, profile(sheet, 100, 228, 1, 515, 672, smooth=1), n=44, aspect=0.8, radial=hilt, relief=0.004, mat=GOLD,
          cap=(True, False), proj=end_dome(fh, 100, 8, 600, 55))                # 兜金
    lathe(hw, sheet, fh, profile(sheet, 226, 951, 1, 515, 690, smooth=1, soft=4, breaks=(226, 862)), n=48, aspect=0.8,
          radial=hilt, relief=0.0045, mat=lambda a: GOLD if a > 862 else SILVER, cap=(False, True))   # 镂空柄 + 缘
    plate(hw, sheet, (40, 560, 104, 700), 0.012, side_place(fh, 0.0), shape="dome", power=0.5, relief=0.003, step=1,
          mat=GOLD, smooth=4)                                                    # 兜金尖上挂环的钮
    torus(hw, sheet, fh, 86, 712, 36 * s * k, 8 * s * k, axis="x", mat=GOLD)     # 挂环
    plate(hw, sheet, (1044, 426, 1404, 794), 0.007, face_place(1224, 610, 174 * s / 360, float(fr.Y(420))),
          shape="round", edge=8, relief=0.0028, step=2, mat=GOLD, uv_inset=4, wall=6)                  # 葵形镡
    lathe(hw, sheet, fr, profile(sheet, 426, 482, 1, 70, 165, smooth=1, skip=[(426, 452)]), n=28, aspect=0.5, relief=0.002,
          mat=GOLD, cap=(True, True))                                           # 刀铐
    blade(hw, sheet, fr, profile(sheet, 478, 1863, 2, 55, 215, smooth=2, soft=10), kind="jp", thick=(0.0074, 0.0045), mat=STEEL)
    sword_ob = assemble("higekiri", hw, order)

    # 太刀鞘：中间一行，弯的，鞘口在 y=-0.15
    fs = Frame(392, 278, s, y0=-0.15)
    sh = Mesh()
    ashi = [(532, 614), (1358, 1434)]
    body = profile(sheet, 392, 1879, 1, 225, 425, skip=ashi, smooth=2, soft=16, breaks=(392, 442, 1792, 1879))
    lathe(sh, sheet, fs, body, n=48, aspect=0.5, relief=0.0015, mat=lambda a: GOLD if (a < 442 or a > 1792) else LACQ,
          cap=(True, True))
    for (a0, a1), band, ring_c in zip(ashi, [(545, 597), (1367, 1418)], [(568, 381), (1392, 391)]):
        bp = profile(sheet, band[0], band[1], 1, 225, 425, smooth=0,
                     fix_lo=lambda a: np.interp(a, body[0], body[1]) - 2.5, fix_hi=lambda a: np.interp(a, body[0], body[2]) + 2.5)
        lathe(sh, sheet, fs, bp, n=48, aspect=0.54, relief=0.003, mat=GOLD)                     # 足金物的箍
        top = int(np.interp((a0 + a1) / 2, body[0], body[2])) - 1
        plate(sh, sheet, (band[0], top, band[1], ring_c[1] - 18), 0.008, side_place(fs, 0.0), shape="dome", power=0.5,
              relief=0.002, step=1, mat=GOLD, smooth=3)                          # 吊环的座
        torus(sh, sheet, fs, ring_c[0], ring_c[1], 21 * s, 4.5 * s, axis="x", mat=GOLD)
    saya_ob = assemble("higekiri_saya", sh, order)
    return {"higekiri": sword_ob, "saya": saya_ob}, {}


# ———— 诛仙四剑：诛（金）、戮（红）、陷（紫，缠符纸）、绝（银），四行 ————

def zhuxian():
    sheet, img = setup("zhuxian", convex=[(514, 45, 1813, 155), (480, 210, 1809, 305), (572, 350, 1793, 445), (422, 485, 1809, 557)])
    M = mats(img, gold=(0.85, 0.32), silver=(0.85, 0.3), cord=(0.0, 0.85), blade=(0.65, 0.3), tassel=(0.0, 0.85),
             paper=(0.0, 0.75))
    order = [M[k] for k in ("gold", "silver", "cord", "blade", "tassel", "paper")]
    GOLD, SILVER, CORD, BLADE, TASSEL, PAPER = range(6)
    rgb = sheet.rgb
    sat = rgb.max(-1) - rgb.min(-1)
    yellow = (rgb[..., 0] - rgb[..., 2]) > 0.3
    color = dict(zhu=yellow, lu=((rgb[..., 0] - rgb[..., 1]) > 0.25), xian=((rgb[..., 2] - rgb[..., 1]) > 0.08) & (sat > 0.1),
                 jue=(sat < 0.12) & (rgb.mean(-1) > 0.55))
    s = 0.70 / 1330
    # 每把：轴心 v、柄头、柄、两道箍、剑格、金箍、刃、穗子（挂环圆心、穗子头的行、穗子的框）、刃厚
    spec = dict(
        zhu=dict(vc=97, metal=GOLD, pommel=(50, 116, 55, 140), grip=(116, 391), bands=((181, 199), (283, 301), (364, 391)),
                 guard=(386, 10, 480, 186), collar=(476, 514, 55, 145), blade=(510, 1813, 50, 150), thick=(0.010, 0.006),
                 ring=(40, 99, 8.5), head=(108, 121, 151, 15, 53), strands=(15, 149, 66, 220), radial=0.88),
        lu=dict(vc=257, metal=GOLD, pommel=(66, 123, 215, 300), grip=(123, 371), bands=((178, 194), (263, 280), (338, 371)),
                guard=(366, 182, 446, 330), collar=(440, 480, 220, 300), blade=(476, 1809, 215, 300), thick=(0.0078, 0.0048),
                ring=(54, 253, 6.5), head=(260, 271, 302, 34, 65), strands=(28, 299, 76, 364), radial=1.0),
        xian=dict(vc=396, metal=GOLD, pommel=(80, 133, 355, 440), grip=(133, 353), bands=((185, 200), (262, 277), (325, 353)),
                  guard=(348, 328, 436, 462), collar=(430, 463, 360, 435), blade=(460, 1793, 355, 440), thick=(0.008, 0.005),
                  ring=(70, 397, 6), head=(403, 409, 440, 48, 79), strands=(44, 437, 90, 490), radial=1.0),
        jue=dict(vc=520, metal=SILVER, pommel=(90, 135, 485, 560), grip=(135, 338), bands=((178, 193), (245, 258), (310, 338)),
                 guard=(334, 462, 399, 562), collar=(394, 422, 490, 552), blade=(418, 1809, 490, 552), thick=(0.0072, 0.0045),
                 ring=(81, 523, 6), head=(529, 535, 566, 60, 89), strands=(58, 562, 101, 617), radial=1.12),
    )
    out = {}
    for key, p in spec.items():
        fr = Frame(p["grip"][1] - 2, p["vc"], s, y0=0.042)
        m = Mesh()
        metal = p["metal"]
        u0, u1, lo, hi = p["pommel"]
        vc = p["vc"]
        top = profile(sheet, u0, u1, 1, lo, vc, smooth=1)    # 柄头下面挂着环和穗子：只量上边，下边按轴对称
        lathe(m, sheet, fr, profile(sheet, u0, u1, 1, lo, vc, smooth=1, fix_hi=lambda a: 2 * vc - np.interp(a, top[0], top[1])),
              n=44, aspect=0.9, radial=p["radial"], relief=0.003, mat=metal, cap=(True, False),
              proj=end_dome(fr, u0, 7, vc, (u1 - u0) * 0.45))
        g0, g1 = p["grip"]
        bands = p["bands"]
        lathe(m, sheet, fr, profile(sheet, g0, g1, 1, p["vc"] - 45, p["vc"] + 45, smooth=1, soft=4,
                                    breaks=[x for b in bands for x in b] + [g0]),
              n=40, aspect=0.9, radial=p["radial"], relief=0.002, mat=lambda a: metal if any(b0 <= a <= b1 for b0, b1 in bands) else CORD,
              cap=(False, True))
        plate(m, sheet, p["guard"], 0.017 if key == "zhu" else 0.015, side_place(fr, 0.0), shape="round", edge=6, relief=0.003,
              step=1, mat=metal, uv_inset=3, wall=4)
        c0, c1, lo, hi = p["collar"]
        lathe(m, sheet, fr, profile(sheet, c0, c1, 1, lo, hi, smooth=1), n=36, aspect=0.6, relief=0.0025, mat=metal)
        b0, b1, lo, hi = p["blade"]
        blade(m, sheet, fr, profile(sheet, b0, b1, 2, lo, hi, smooth=2, soft=20, skip=[(b0, b0 + 4)]), kind="jian", thick=p["thick"], mat=BLADE)
        if key == "xian":   # 刃根缠的黄符纸：用右下特写（更清楚）的图
            bp = profile(sheet, 462, 572, 1, 360, 440, mask=sheet.fg & yellow, smooth=1)
            lathe(m, sheet, fr, bp, n=28, xr=0.0046, relief=0.0008, mat=PAPER,
                  proj=lambda a, P: (np.full(len(P), 1050 + (a - 462) / 0.424), 705 + (fr.v(P[:, 2]) - 397) / 0.424))
        cu, cv, R = p["ring"]
        torus(m, sheet, fr, cu, cv, R * s, 2.6 * s, axis="x", mat=metal)
        h0, hm, h1, hl, hh = p["head"]     # h0 起是穿过挂环的小扣（和环相接），hm 起是穗子头
        V_, U_ = np.mgrid[0:sheet.H, 0:sheet.W]
        no_ring = ((U_ - cu) ** 2 + (V_ - cv) ** 2 > (R + 3.5) ** 2) & ~((U_ >= u0 - 1) & (V_ < hm + 4))   # 也不要柄头的边
        lathe(m, sheet, fr, profile(sheet, h0, h1, 1, hl, hh, axis="v", mask=sheet.fg & no_ring, smooth=1), n=20,
              relief=0.0012, mat=lambda a: metal if a < hm else TASSEL, axis="v")
        strands(m, sheet, fr, p["strands"], n=60, r=0.0006, depth=0.9, mat=TASSEL, mask=color[key], seed=len(key))
        out[key] = assemble("zhuxian_" + key, m, order)
    return out, {}


# ———— 日月双刀：日刀金色日轮护手、红柄红穗；月刀银色新月护手、蓝柄白穗 ————

def riyue():
    sheet, img = setup("riyue", convex=[(598, 10, 1816, 205), (576, 220, 1801, 405)])
    M = mats(img, gold=(0.85, 0.3), silver=(0.85, 0.3), cord=(0.0, 0.85), steel=(0.6, 0.3), tassel=(0.0, 0.85))
    order = [M[k] for k in ("gold", "silver", "cord", "steel", "tassel")]
    GOLD, SILVER, CORD, STEEL, TASSEL = range(5)
    rgb = sheet.rgb
    sat = rgb.max(-1) - rgb.min(-1)
    red = ((rgb[..., 0] - rgb[..., 1]) > 0.22) & (rgb[..., 0] > 0.3)
    white = (sat < 0.1) & (rgb.mean(-1) > 0.62)
    s = 0.62 / (1815 - 594)
    V, U = np.mgrid[0:sheet.H, 0:sheet.W]
    out = {}

    # 日刀（上排）：日轮和设定图一样朝侧面（X），用左下特写
    fr = Frame(385, 122, s, y0=0.042)
    m = Mesh()
    torus(m, sheet, fr, 72, 121, 25.5 * s, 7.5 * s, axis="x", mat=GOLD, n=48, m=14)              # 柄头大环
    torus(m, sheet, fr, 76, 151, 10 * s, 3 * s, axis="y", mat=GOLD, n=24, m=10)                  # 穿过大环挂穗子的小扣
    # 柄头箍：从大环右边开始量（再往左会量进大环，箍口变成喇叭），端面用箍侧面的图正对着投上去
    lathe(m, sheet, fr, profile(sheet, 104, 150, 1, 88, 160, smooth=1), n=40, aspect=0.85, relief=0.003, mat=GOLD,
          proj=end_dome(fr, 104, 4, 122, 20))
    lathe(m, sheet, fr, profile(sheet, 148, 396, 1, 88, 160, smooth=1, soft=5, skip=[(386, 396)], breaks=(148,)), n=44,
          aspect=0.85, relief=0.002, mat=lambda a: GOLD if a > 379 else CORD, cap=(False, True))
    sun = sheet.fg & ((U - 372) ** 2 + (V - 615) ** 2 <= 208 ** 2) & ~((V > 562) & (V < 662) & (np.abs(U - 372) > 150))
    k = 0.53
    plate(m, sheet, (160, 404, 586, 826), 0.022, affine_place((0, float(fr.Y(483)), float(fr.Z(119))), 372, 615,
                                                              (0, k * s, 0), (0, 0, k * s), (-1, 0, 0)),
          shape="dome", power=0.5, relief=0.004, step=2, mask=sun, mat=GOLD, smooth=6)
    # 穿过日轮的金管（特写里横穿日轮的那段）：接上柄尾的金箍和刃前的金箍，不然日轮两边是空的
    A_ = np.arange(392.0, 561.0)
    lathe(m, sheet, fr, (A_, np.full(len(A_), 122.0 - 26), np.full(len(A_), 122.0 + 26)), n=40, relief=0.002, mat=GOLD,
          cap=(False, False), proj=lambda a, P: (np.full(len(P), 372 + (a - 483) / 0.53), 612 + (fr.v(P[:, 2]) - 122) / 0.53))
    lathe(m, sheet, fr, profile(sheet, 556, 596, 1, 92, 160, smooth=1, skip=[(556, 580)]), n=40, aspect=0.6, relief=0.003, mat=GOLD)
    blade(m, sheet, fr, profile(sheet, 592, 1816, 2, 15, 200, smooth=2, soft=12), kind="jp", thick=(0.0074, 0.0045), mat=STEEL)
    lathe(m, sheet, fr, profile(sheet, 160, 192, 1, 45, 100, axis="v", smooth=1), n=24, relief=0.0015,
          mat=lambda a: GOLD if a < 181 else TASSEL, axis="v")
    strands(m, sheet, fr, (48, 188, 102, 266), n=70, r=0.0006, depth=0.9, mat=TASSEL, mask=red, seed=11)
    out["sun"] = assemble("riyue_sun", m, order)

    # 月刀（第二排）：新月护手，用中间偏右的特写（去掉穿过去的两截箍）
    fr = Frame(405, 336, s, y0=0.042)
    m = Mesh()
    torus(m, sheet, fr, 73, 336, 25.8 * s, 6.5 * s, axis="x", mat=SILVER, n=48, m=14)
    torus(m, sheet, fr, 77, 364, 9.5 * s, 3 * s, axis="y", mat=SILVER, n=24, m=10)
    lathe(m, sheet, fr, profile(sheet, 107, 150, 1, 300, 372, smooth=1), n=40, aspect=0.85, relief=0.003, mat=SILVER,
          proj=end_dome(fr, 107, 4, 336, 20))
    lathe(m, sheet, fr, profile(sheet, 148, 422, 1, 300, 372, smooth=1, soft=5, breaks=(148, 394)), n=44, aspect=0.85,
          relief=0.002, mat=lambda a: SILVER if a > 394 else CORD, cap=(False, True))
    moon = sheet.fg & ~((V > 552) & (V < 654) & ((U < 1043) | (U > 1138)))
    plate(m, sheet, (1026, 426, 1330, 804), 0.011, closeup_place(fr, (418, 240, 536, 423), (1030, 430, 1326, 800)),
          shape="round", edge=7, relief=0.003, step=2, mask=moon, mat=SILVER, uv_inset=3, wall=5)
    A_ = np.arange(415.0, 483.0)          # 穿过月牙的银管
    lathe(m, sheet, fr, (A_, np.full(len(A_), 336.0 - 25), np.full(len(A_), 336.0 + 25)), n=40, relief=0.002, mat=SILVER,
          cap=(False, False), proj=lambda a, P: (np.full(len(P), 1030 + (a - 418) / 0.3986), 603 + (fr.v(P[:, 2]) - 336) / 0.4946))
    lathe(m, sheet, fr, profile(sheet, 478, 532, 1, 300, 372, smooth=1), n=40, aspect=0.6, relief=0.003, mat=SILVER)
    blade(m, sheet, fr, profile(sheet, 528, 1801, 2, 225, 400, smooth=2, soft=12, skip=[(528, 574)]), kind="jp",
          thick=(0.007, 0.0042), mat=STEEL)
    lathe(m, sheet, fr, profile(sheet, 372, 422, 1, 50, 110, axis="v", smooth=1), n=24, relief=0.0015, mat=SILVER, axis="v")
    strands(m, sheet, fr, (48, 418, 110, 504), n=70, r=0.0006, depth=0.9, mat=TASSEL, mask=white, seed=12)
    out["moon"] = assemble("riyue_moon", m, order)
    return out, {}


# ———— 村正：蜈蚣镂空镡、蜈蚣头柄头带环和红绳、黑皮缠柄红鲛皮；暗红木纹鞘，鞘尾是蜈蚣尾节和两根尾须 ————

def muramasa():
    sheet, img = setup("muramasa", convex=[(478, 65, 1820, 205)])
    M = mats(img, steel=(0.65, 0.28), iron=(0.7, 0.45), wrap=(0.0, 0.7), cord=(0.0, 0.85), wood=(0.1, 0.38))
    order = [M[k] for k in ("steel", "iron", "wrap", "cord", "wood")]
    STEEL, IRON, WRAP, CORD, WOOD = range(5)
    rgb = sheet.rgb
    red = K.dilate(K.erode(sheet.fg & ((rgb[..., 0] - rgb[..., 1]) > 0.1) & (rgb[..., 0] > 0.15)
                           & (rgb[..., 0] > rgb[..., 2] + 0.05), 1), 1)
    s = 0.76 / (1820 - 476)                      # 刃长 0.76 米
    fr = Frame(378, 121, s, y0=0.042)            # 镡靠柄的一面在 y=0.042
    k = (378 - 22) / (1162 - 446)                # 下排柄部特写像素 → 侧视像素
    fh = Frame(1162, 585, s * k, y0=float(fr.Y(378)), z0=float(fr.Z(121)))
    grip_r = 1.06
    hw = Mesh()
    lathe(hw, sheet, fh, profile(sheet, 446, 600, 1, 505, 700, smooth=1,
                                 fix_hi=lambda a: np.interp(a, [446, 452, 470, 500, 536, 600], [622, 634, 642, 646, 648, 651])),
          n=48, aspect=0.85, radial=grip_r, relief=0.004, mat=IRON, cap=(True, False), 
          proj=lambda a, P: (515 + P[:, 0] / (s * k), 585 + (P[:, 2] - float(fh.Z(603))) / (s * k)) if a < 456 else None)  # 蜈蚣头柄头
    lathe(hw, sheet, fh, profile(sheet, 600, 1090, 1, 505, 700, smooth=1, soft=4, breaks=(600,)), n=52, aspect=0.85,
          radial=grip_r, relief=0.003, mat=WRAP, cap=(False, False))                        # 缠柄
    lathe(hw, sheet, fh, profile(sheet, 1090, 1162, 1, 500, 690, smooth=1), n=48, aspect=0.85, radial=grip_r, relief=0.004,
          mat=IRON, cap=(False, True))                                                       # 缘
    torus(hw, sheet, fh, 489, 644, 32 * s * k, 8 * s * k, axis="x", mat=IRON)                # 柄头挂环
    torus(hw, sheet, fh, 496, 612, 11 * s * k, 5 * s * k, axis="y", mat=IRON)
    plate(hw, sheet, (456, 660, 542, 834), 0.007, side_place(fh, 0.0), shape="dome", power=0.5, relief=0.002, step=1,
          mask=red, mat=CORD, smooth=3)                                                      # 红绳
    plate(hw, sheet, (12, 392, 412, 824), 0.018, face_place(215, 609, s * 0.485, float(fr.Y(395))), shape="dome", power=0.6,
          relief=0.004, step=2, mat=IRON, smooth=6)                                          # 蜈蚣镡（左下正面特写）
    lathe(hw, sheet, fr, profile(sheet, 410, 478, 1, 70, 190, smooth=1, skip=[(410, 449)]), n=28, xr=0.0065, relief=0.002,
          mat=IRON, cap=(True, True))                                                       # 刀铐
    blade(hw, sheet, fr, profile(sheet, 476, 1820, 2, 70, 200, smooth=2, soft=10), kind="jp", thick=(0.0074, 0.0045), mat=STEEL)
    sword_ob = assemble("muramasa", hw, order)

    # 鞘：第二排，鞘口在 y=-0.15
    fs = Frame(366, 309, s, y0=-0.15)
    sh = Mesh()
    body = profile(sheet, 366, 1774, 1, 245, 380, skip=[(426, 506)], smooth=2, soft=16, breaks=(366, 410, 1632, 1774))
    lathe(sh, sheet, fs, body, n=48, aspect=0.55, relief=0.0018, mat=lambda a: IRON if (a < 410 or a > 1652) else WOOD,
          cap=(True, True))
    bp = profile(sheet, 427, 505, 1, 245, 380, smooth=0, fix_lo=lambda a: np.interp(a, body[0], body[1]) - 2.5,
                 fix_hi=lambda a: np.interp(a, body[0], body[2]) + 2.5)
    lathe(sh, sheet, fs, bp, n=48, aspect=0.58, relief=0.003, mat=CORD)                       # 交叉缠的黑绳
    plate(sh, sheet, (1768, 252, 1845, 336), 0.005, side_place(fs, 0.0), shape="dome", power=0.5, relief=0.001, step=1,
          mat=IRON, smooth=2)                                                                # 两根尾须
    saya_ob = assemble("muramasa_saya", sh, order)
    return {"muramasa": sword_ob, "saya": saya_ob}, {}


# ———— 青龙偃月刀：龙头吞口、锯齿刀背的偃月刃、红漆长杆、铜镦 ————

def qinglong():
    sheet, img = setup("qinglong")
    M = mats(img, bronze=(0.8, 0.38), lacquer=(0.15, 0.3), steel=(0.75, 0.3), tassel=(0.0, 0.85))
    order = [M[k] for k in ("bronze", "lacquer", "steel", "tassel")]
    BRONZE, LACQ, STEEL, TASSEL = range(4)
    rgb = sheet.rgb
    red = ((rgb[..., 0] - rgb[..., 1]) > 0.25) & (rgb[..., 0] > 0.35)
    s = 2.3 / (1836 - 14)                        # 全长 2.3 米（和旧版一样）
    fr = Frame(760, 199, s, y0=0.0)              # 右手握在杆上 y=0 处（离铜镦 0.94 米，避开金箍）
    shaft_r = 0.82                               # 杆粗 2.7 厘米，手握得住
    q = Mesh()
    # 铜镦：用左下的特写（更清楚），特写里的像素按 0.32 倍换到侧视
    fb = Frame(35, 550, s * 0.32, y0=float(fr.Y(14)), z0=0.0)
    lathe(q, sheet, fb, profile(sheet, 35, 436, 1, 450, 650, smooth=1, soft=2, breaks=(366, 436)), n=56, radial=shaft_r,
          relief=0.004, mat=BRONZE, cap=(True, False),
          proj=None)
    bands = ((283, 312), (643, 670), (1110, 1137))
    part = lambda a: BRONZE if any(b0 <= a <= b1 for b0, b1 in bands) else LACQ
    lathe(q, sheet, fr, profile(sheet, 145, 1216, 1, 160, 240, smooth=2, soft=30, breaks=[x for b in bands for x in b] + [145, 1216]),
          n=40, radial=shaft_r, relief=0.0015, mat=part, cap=(False, False))
    # 龙头：右上特写里的龙头按 0.355 倍放到侧视的位置，整块鼓起来（细的须、角自然薄）
    fd = Frame(914, 344, s * 0.355, y0=float(fr.Y(1236)), z0=float(fr.Z(131)))
    lathe(q, sheet, fd, profile(sheet, 846, 918, 1, 480, 625, smooth=1), n=40, radial=shaft_r * 1.05, relief=0.003, mat=BRONZE,
          cap=(False, False))                                                   # 龙头后的金箍
    plate(q, sheet, (912, 336, 1434, 637), 0.095, side_place(fd, 0.0), shape="dome", power=0.55, relief=0.006, step=2,
          mask=sheet.fg & ~red, mat=BRONZE, smooth=6, relax=3)
    # 刃：从龙嘴里伸出
    A_, top_, bot_ = profile(sheet, 1404, 1835, 1, 20, 320, smooth=1)
    bot_ = np.convolve(np.pad(bot_, 6, mode="edge"), np.ones(13) / 13, "valid")    # 刃口逐列有 1–2 像素的抖动，会在刃面上拉出竖条
    # 刀尖往回勾：1790–1798 列在 47–66 行多一小段勾回去的尖，逐列量会把尖和刃身之间的空白填成一块平面。
    # 这几列从 70 行往下量（刃身在这几列从 83 行以下开始），勾尖那一小截不要；1799 列起尖和刃身连成一片
    for i, a in enumerate(A_):
        if 1786 <= a <= 1798:
            f = np.nonzero(sheet.fg[70:320, int(a)])[0]
            if len(f):
                top_[i] = 70 + f[0]
    top_[-1] = bot_[-1] = (top_[-1] + bot_[-1]) / 2                     # 最右一列收成一点，不留一个竖着的平头
    blade(q, sheet, fr, (A_, top_, bot_), kind="flat", thick=(0.012, 0.006), mat=STEEL, body_win=40, body_to=1705)
    # 龙下巴挂的红穗：环、珠、穗子（特写坐标）
    torus(q, sheet, fd, 1240, 627, 16 * s * 0.355, 4.5 * s * 0.355, axis="x", mat=BRONZE)
    lathe(q, sheet, fd, profile(sheet, 644, 657, 1, 1229, 1251, axis="v", mask=red, smooth=1), n=20, relief=0.001, mat=TASSEL,
          axis="v")                                                             # 环下面的红绳结，连到珠子（641–643 行透出环孔里的灰底）
    lathe(q, sheet, fd, profile(sheet, 656, 700, 1, 1200, 1280, axis="v", smooth=1), n=28, relief=0.002, mat=BRONZE, axis="v")
    strands(q, sheet, fd, (1190, 698, 1290, 832), n=110, r=0.0011, depth=0.9, mat=TASSEL, mask=red, seed=4)
    return {"qinglong": assemble("qinglong", q, order)}, {}


BUILDERS = dict(monohoshizao=monohoshizao, duanshui=duanshui, ganjiang_moye=ganjiang_moye, excalibur=excalibur, chunyang=chunyang,
                qinglong=qinglong, higekiri=higekiri, zhuxian=zhuxian, riyue=riyue, muramasa=muramasa)


# ———— 预览渲染 ————

def world(strength=0.2, hdri="studio.exr"):
    """浅灰环境 + 三盏面光（主光、补光、轮廓光）"""
    scene = bpy.context.scene
    w = bpy.data.worlds.new("w")
    w.use_nodes = True
    nt = w.node_tree
    nt.nodes.clear()
    env = nt.nodes.new("ShaderNodeTexEnvironment")
    path = os.path.join(bpy.utils.system_resource("DATAFILES", path="studiolights/world"), hdri)
    env.image = bpy.data.images.load(path)
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = strength
    out = nt.nodes.new("ShaderNodeOutputWorld")
    nt.links.new(env.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])
    scene.world = w
    scene.render.film_transparent = True
    # 贴图本身就是设定图（已经带了光影），灯不能太亮，不然颜色发白（湖中剑的深蓝皮会变成浅灰蓝）
    for name, loc, power, size in (("key", (-1.6, -0.6, -1.4), 105, 1.2), ("fill", (-1.2, 1.6, 0.6), 36, 1.6),
                                   ("rim", (1.4, 0.4, -1.2), 64, 1.0), ("top", (0.0, 0.4, -2.2), 28, 2.0)):
        ld = bpy.data.lights.new(name, "AREA")
        ld.energy = power
        ld.size = size
        lo = bpy.data.objects.new(name, ld)
        scene.collection.objects.link(lo)
        lo.location = loc
        lo.rotation_euler = (Vector((0, 0.4, 0)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        lo["base"] = loc


def rig_at(aim):
    """灯原来按一把 0.8 米、中心在 y=0.4 的刀摆：拍别处（青龙刀的刀头、柄头）时整组灯跟着平移过去，亮度才一致"""
    aim = Vector(aim)
    for lo in bpy.context.scene.objects:
        if lo.type == "LIGHT" and "base" in lo:
            lo.location = Vector(lo["base"]) + aim - Vector((0, 0.4, 0))
            lo.rotation_euler = (aim - lo.location).to_track_quat("-Z", "Y").to_euler()


def _look(loc, target):
    """相机朝向 target，画面上方是 -Z（和设定图一样刃口朝下）"""
    f = (Vector(target) - Vector(loc)).normalized()
    up = Vector((0, 0, -1))
    r = f.cross(up).normalized()
    u = r.cross(f)
    return Matrix((r, u, -f)).transposed().to_euler()


def camera(name, loc, target, lens=50, ortho=None):
    cd = bpy.data.cameras.new(name)
    if ortho:
        cd.type = "ORTHO"
        cd.ortho_scale = ortho
    else:
        cd.lens = lens
    cd.clip_start = 0.005
    cam = bpy.data.objects.new(name, cd)
    bpy.context.scene.collection.objects.link(cam)
    cam.location = loc
    d = Vector(target) - Vector(loc)
    cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    cam.rotation_euler = _look(loc, target)
    return cam


def shot(cam, path, w, h, samples=64, aim=None):
    scene = bpy.context.scene
    if aim is not None:
        rig_at(aim)
    scene.camera = cam
    scene.render.resolution_x, scene.render.resolution_y = w, h
    scene.render.filepath = path
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    bpy.ops.render.render(write_still=True)


def bounds(objs):
    pts = [o.matrix_world @ Vector(c) for o in objs for c in o.bound_box]
    lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    return lo, hi


def previews(wid, objs, folder, hilts=None):
    """侧视（全部排成几行）+ 每件的 3/4 整体；带柄的件再加柄、护手、柄头特写。hilts：哪些件有柄（默认除鞘、葫芦以外都算）"""
    scene = bpy.context.scene
    for eng in ("BLENDER_EEVEE", "BLENDER_EEVEE_NEXT"):
        try:
            scene.render.engine = eng
            break
        except TypeError:
            pass
    try:
        scene.eevee.taa_render_samples = 64
    except AttributeError:
        pass
    scene.view_settings.view_transform = "Standard"
    world()
    os.makedirs(folder, exist_ok=True)
    for f in os.listdir(folder):
        if f.endswith(".png"):
            os.remove(os.path.join(folder, f))
    main = list(objs.values())
    keys = list(objs.keys())
    if hilts is None:
        hilts = [k for k in keys if k not in ("saya", "sheath", "gourd")]
    # 侧视：和设定图一样排成几行（刃口朝下、刀尖朝右）
    gap, z = 0.04, 0.0
    saved = {o.name: o.location.copy() for o in main}
    for o in main:
        bpy.context.view_layer.update()
        lo, hi = bounds([o])
        o.location.z += z - lo.z
        z += (hi.z - lo.z) + gap
    bpy.context.view_layer.update()
    lo, hi = bounds(main)
    width = hi.y - lo.y
    height = hi.z - lo.z
    W = 2400
    Hh = int(W * height / width * 1.08) + 40
    cam = camera("side", (-3, 0, 0), (0, 0, 0), ortho=max(width * 1.04, height * 1.08 * W / Hh))
    cam.location = Vector((-3, (lo.y + hi.y) / 2, (lo.z + hi.z) / 2))
    cam.rotation_euler = Matrix(((0, 0, -1), (1, 0, 0), (0, -1, 0))).to_euler()
    shot(cam, os.path.join(folder, "侧视.png"), W, Hh, aim=(lo + hi) / 2)
    for o in main:
        o.location = saved[o.name]
    bpy.context.view_layer.update()

    def only(ob):
        for o in main:
            o.hide_render = o is not ob

    for key, ob in objs.items():
        only(ob)
        lo, hi = bounds([ob])
        c = (lo + hi) / 2
        L = hi.y - lo.y
        d = Vector((-0.55, -0.30, -0.62)).normalized() * 1.7 * L
        tag = "" if key == keys[0] else key + "_"
        shot(camera("hero_" + key, c + d, c, lens=50), os.path.join(folder, tag + ("整把.png" if key in hilts else "整体.png")), 2000, 1100,
             aim=c)
        if key not in hilts:
            continue
        y_end = lo.y
        hl = 0.07 - y_end                                  # 柄头到护手前一点
        g = Vector((0, y_end + hl * 0.5, 0))
        shot(camera("hilt_" + key, g + Vector((-0.62, -0.38, -0.40)).normalized() * hl * 1.55, g, lens=55),
             os.path.join(folder, tag + "柄.png"), 1600, 1100, aim=g)
        shot(camera("tsuba_" + key, (-0.06, 0.25, -0.05), Vector((0, 0.05, 0)), lens=70), os.path.join(folder, tag + "护手.png"), 1400, 1100,
             aim=(0, 0.05, 0))
        shot(camera("pommel_" + key, (-0.05, y_end - 0.12, -0.04), Vector((0, y_end + 0.02, 0)), lens=70),
             os.path.join(folder, tag + "柄头.png"), 1400, 1100, aim=(0, y_end + 0.02, 0))
    for name, key, target, offset, lens in EXTRA_VIEWS.get(wid, []):
        only(objs[key])
        t = Vector(target)
        shot(camera("x_" + name, t + Vector(offset), t, lens=lens), os.path.join(folder, name + ".png"), 1600, 1100, aim=t)
    for o in main:
        o.hide_render = False


# 特殊的件（长杆、浮剑）另加的特写：文件名、件、看向哪里、镜头相对位置、焦距
EXTRA_VIEWS = {
    "qinglong": [("龙头", "qinglong", (0, 0.72, -0.03), (-0.34, -0.18, -0.24), 50),
                 ("龙头_正侧", "qinglong", (0, 0.72, -0.03), (-0.48, 0.0, 0.0), 50),
                 ("刃", "qinglong", (0, 1.06, -0.04), (-0.60, -0.30, -0.45), 45),
                 ("铜镦", "qinglong", (0, -0.86, 0), (-0.14, -0.16, -0.10), 50)],
}
HILTS = {"qinglong": []}


def build(wid, render=True):
    objs, rename = BUILDERS[wid]()
    folder = os.path.join(HERE, wid)
    os.makedirs(os.path.join(OUT, wid), exist_ok=True)
    for key, ob in objs.items():
        game = K.game_copy(ob, GAME_TRIS.get(key, GAME_TRIS["default"]))
        print(wid, key, "tris", K.tris(ob), "game", K.tris(game), "dims", tuple(round(d, 3) for d in ob.dimensions))
        K.export_glb(game, os.path.join(OUT, wid, key + ".glb"))
        game.hide_render = True
        game.hide_set(True)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(folder, wid + ".blend"))
    if render:
        previews(wid, objs, os.path.join(folder, "预览"), HILTS.get(wid))


args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
render = "--no-render" not in args
for wid in [a for a in args if not a.startswith("--")] or list(BUILDERS):
    build(wid, render)
