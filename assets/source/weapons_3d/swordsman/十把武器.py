# 剑士另外 10 把武器（太刀见 katana/建模.py）。形制照 assets/source/taskS_swordsman_weapons_2026-11-06 的设定和像素图标的配色。
# 用法：blender -b --python 十把武器.py -- [武器 id ...]（不写就全做）
# 每把输出：<id>/<id>.blend、<id>/侧视.png，游戏用的 glb 放 assets/models/weapons/swordsman/<id>/
import bpy, math, os, sys
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import importlib, 建模库 as L
importlib.reload(L)
from 建模库 import mat, tube, sphere, plate, along, single_blade, double_blade, jp_mounts, jp_saya, tassel, join

REPO = os.path.abspath(os.path.join(HERE, "../../../.."))
OUT = os.path.join(REPO, "assets/models/weapons/swordsman")


def ellipse2(r, n, rz=None, z0=0.0):
    rz = r if rz is None else rz
    return [(r * math.cos(2 * math.pi * k / n), z0 + rz * math.sin(2 * math.pi * k / n)) for k in range(n)]


def torus(name, center, R, r, material, axis=(1, 0, 0)):
    bpy.ops.mesh.primitive_torus_add(major_radius=R, minor_radius=r, major_segments=20, minor_segments=8)
    ob = bpy.context.active_object
    ob.name = name
    ob.data.materials.append(material)
    q = Vector((0, 0, 1)).rotation_difference(Vector(axis))  # 圆环默认绕 Z
    ob.matrix_world = Matrix.Translation(Vector(center)) @ q.to_matrix().to_4x4()
    return ob


def lathe(name, profile, material, n=16, mats=None, mat_of=None):
    """profile：(y, 半径) 一串点，绕 Y 转一圈"""
    import bmesh
    bm = bmesh.new()
    L.loft(bm, [L.ellipse(y, max(r, 0.0004), max(r, 0.0004), n) for y, r in profile], mat_of or (lambda i, j: 0))
    return L.obj(name, bm, mats or [material])


# ———— 中国剑的剑格、剑柄、剑首 ————

def wing_guard(w, d, n=20):
    """如意形剑格的外形（x 厚、z 宽）：两端翘起的长菱"""
    pts = []
    for k in range(n):
        a = 2 * math.pi * k / n
        c, s = math.cos(a), math.sin(a)
        z = w * s * (1 + 0.12 * abs(s) ** 6)
        x = d * c * (0.55 + 0.45 * (1 - abs(s)))
        pts.append((x, z))
    return pts


def jian_hilt(prefix, guard, grip, wire, pommel, guard_outline=None, grip_len=0.165, y_guard=0.050, pommel_z=0.02):
    parts = [plate(prefix + "_guard", guard_outline or wing_guard(0.042, 0.016), 0.016, guard, plane="XZ", offset=y_guard)]
    parts.append(tube(prefix + "_collar", y_guard + 0.008, y_guard + 0.016, 0.0058, 0.020, guard))
    y_end = y_guard - 0.008 - grip_len
    parts.append(tube(prefix + "_grip", y_guard - 0.008, y_end, 0.0105, 0.0135, grip, n=12, segs=14, rx1=0.0115, rz1=0.0145,
                      mats=[grip, wire], mat_of=lambda i, j: 1 if i % 3 == 0 else 0))
    parts.append(tube(prefix + "_pommel", y_end, y_end - 0.022, 0.0125, 0.0165, pommel, n=12, rx1=0.0145, rz1=pommel_z))
    return parts, y_end - 0.022


# ———— 1 村正：千子村正打刀，互目乱刃纹，黑漆鞘 ————

def muramasa():
    M = dict(habaki=mat("mura_habaki", "#a9773f", 0.9, 0.35), tsuba=mat("mura_iron", "#2a2826", 0.7, 0.6),
             fuchi=mat("mura_iron", "#2a2826"), wrap=mat("mura_wrap", "#151416", 0.0, 0.8), same=mat("mura_same", "#6e1c20", 0.0, 0.7),
             kashira=mat("mura_iron", "#2a2826"), lacquer=mat("mura_lacquer", "#121012", 0.1, 0.25),
             koiguchi=mat("mura_horn", "#1e1a18", 0.0, 0.4), kojiri=mat("mura_horn", "#1e1a18"))
    steel, edge = mat("mura_steel", "#b4bcc6", 0.9, 0.28), mat("mura_edge", "#f3f5f7", 0.9, 0.16)
    gunome = lambda t: 0.40 + 0.22 * (0.5 + 0.5 * math.sin(2 * math.pi * 13 * t)) ** 0.5 + 0.06 * math.sin(2 * math.pi * 31 * t)
    blade = single_blade("muramasa_blade", steel, edge, 0.072, 0.70, lambda t: 0.031 - 0.008 * t, lambda t: 0.0074 - 0.0024 * t,
                         sori=0.017, hamon=gunome, steps=130)
    sword = join([blade] + jp_mounts("muramasa", M, tsuba=(0.035, 0.038)), "muramasa")
    parts, z = jp_saya("muramasa_saya", M, 0.78, 0.017)
    parts.append(tube("muramasa_sageo", -0.09, -0.07, 0.0128, 0.0218, mat("mura_sageo", "#8c1c1e", 0.0, 0.7), z0=z(-0.09), z1=z(-0.07)))
    parts.append(sphere("muramasa_kurikata", (0.0, -0.08, z(-0.08) - 0.021), 0.006, M["koiguchi"], scale=(0.8, 1.2, 0.8), segs=10))
    return {"muramasa": sword, "saya": join(parts, "muramasa_saya")}


# ———— 2 物干竿：三尺长刀，背在背上 ————

def monohoshizao():
    M = dict(habaki=mat("mono_habaki", "#b48f4e", 0.9, 0.38), tsuba=mat("mono_tsuba", "#3a3631", 0.7, 0.55),
             fuchi=mat("mono_fuchi", "#5a4a32", 0.85, 0.45), wrap=mat("mono_wrap", "#26304a", 0.0, 0.8),
             same=mat("mono_same", "#d8d2c0", 0.0, 0.7), kashira=mat("mono_fuchi", "#5a4a32"),
             lacquer=mat("mono_lacquer", "#2a221c", 0.05, 0.4), koiguchi=mat("mono_fuchi", "#5a4a32"), kojiri=mat("mono_fuchi", "#5a4a32"))
    steel, edge = mat("mono_steel", "#bfc8d0", 0.9, 0.26), mat("mono_edge", "#eef2f5", 0.9, 0.16)
    suguha = lambda t: 0.56 + 0.04 * math.sin(2 * math.pi * 7 * t)
    blade = single_blade("mono_blade", steel, edge, 0.072, 0.91, lambda t: 0.032 - 0.008 * t, lambda t: 0.0076 - 0.0024 * t,
                         sori=0.026, hamon=suguha, steps=70, kissaki=0.08)
    sword = join([blade] + jp_mounts("mono", M, tsuka_len=0.30, tsuba=(0.040, 0.043)), "monohoshizao")
    parts, z = jp_saya("mono_saya", M, 0.99, 0.026)
    for y in (-0.06, 0.14):  # 背负用的绳结
        parts.append(tube("mono_band%d" % int(y * 100 + 50), y, y + 0.016, 0.0132, 0.0226, M["wrap"], z0=z(y), z1=z(y + 0.016)))
    return {"monohoshizao": sword, "saya": join(parts, "monohoshizao_saya")}


# ———— 3 断水：越王勾践剑形制，青铜黑菱纹，蓝绿剑格 ————

def duanshui():
    bronze, dark = mat("ds_bronze", "#b0924f", 0.85, 0.4), mat("ds_diamond", "#2e2b24", 0.6, 0.5)
    edge = mat("ds_edge", "#e3c98a", 0.9, 0.22)
    width = lambda t: 0.044 - 0.008 * t - 0.008 * math.sin(math.pi * min(t / 0.82, 1.0))
    blade = double_blade("ds_blade", [bronze, dark], edge, 0.062, 0.56, width, lambda t: 0.0095 - 0.004 * t, tip=0.13,
                         steps=44, cols=3, pattern=lambda i, c, s: 1 if (i // 2 + c) % 2 == 0 and c < 3 else 0)
    turq, lapis = mat("ds_turquoise", "#2f9488", 0.2, 0.35), mat("ds_lapis", "#203f63", 0.2, 0.35)
    guard = tube("ds_guard", 0.042, 0.064, 0.0175, 0.034, turq, n=8, rx1=0.012, rz1=0.030, mats=[turq, lapis], mat_of=lambda i, j: j % 2)
    silk, hoop = mat("ds_silk", "#2b2a2e", 0.0, 0.8), mat("ds_bronze", "#b0924f")
    parts = [blade, guard, tube("ds_grip", 0.042, -0.15, 0.0105, 0.0105, silk, n=14)]
    for y in (-0.015, -0.085):
        parts.append(tube("ds_hoop%d" % int(-y * 1000), y + 0.007, y - 0.007, 0.0135, 0.0135, hoop, n=14))
    for k, r in enumerate((0.027, 0.021, 0.015, 0.009)):  # 剑首：一圈套一圈的同心圆
        parts.append(tube("ds_ring%d" % k, -0.150, -0.158 - 0.002 * k, r, r, hoop if k % 2 == 0 else dark, n=24))
    sword = join(parts, "duanshui")
    M = dict(lacquer=mat("ds_lacquer", "#17130f", 0.1, 0.3), koiguchi=hoop, kojiri=hoop)
    sparts, z = jp_saya("ds_sheath", M, 0.64, 0.0, rx=0.0110, rz=0.0262)
    sparts.append(tube("ds_sheath_band", 0.02, 0.034, 0.0117, 0.0270, turq, n=16))
    return {"duanshui": sword, "sheath": join(sparts, "duanshui_sheath")}


# ———— 4 髭切：平安太刀，腰反深，毛拔形透雕金属柄 ————

def higekiri():
    import bmesh
    steel, edge = mat("hige_steel", "#b9c1c9", 0.9, 0.28), mat("hige_edge", "#f2f4f6", 0.9, 0.16)
    komidare = lambda t: 0.45 + 0.10 * math.sin(2 * math.pi * 19 * t) + 0.05 * math.sin(2 * math.pi * 47 * t)
    blade = single_blade("hige_blade", steel, edge, 0.064, 0.80, lambda t: 0.032 - 0.013 * t, lambda t: 0.0076 - 0.003 * t,
                         sori=0.030, sori_pow=0.75, hamon=komidare, steps=120, kissaki=0.07)
    silver, hollow, gold = mat("hige_silver", "#c9c7c1", 0.9, 0.35), mat("hige_hollow", "#211e1c", 0.2, 0.7), mat("hige_gold", "#b89448", 0.9, 0.35)
    # 柄和刀身一体打出来，往刀背方向弯；两侧镂空出毛拔形（细长的蕨手形孔）
    bm = bmesh.new()
    secs, segs = [], 14
    for s in range(segs + 1):
        t = s / segs
        y = 0.040 - 0.25 * t
        secs.append(L.ellipse(y, 0.0105, 0.0150 - 0.002 * t, 16, z0=0.012 * t * t * 2.0 - 0.0))
    for s, sec in enumerate(secs):
        t = s / segs
        for p in sec:
            p.z = p.z - 0.024 * t * t
    window = lambda i, j: 1 if 2 <= i <= segs - 3 and (j in (15, 0) or j in (7, 8)) else 0
    L.loft(bm, secs, window)
    parts = [blade, L.obj("hige_tsuka", bm, [silver, hollow])]
    aoi = [((0.017 + 0.005 * math.cos(4 * a)) * math.cos(a), (0.024 + 0.006 * math.cos(4 * a)) * math.sin(a))
           for a in (2 * math.pi * k / 32 for k in range(32))]
    parts.append(plate("hige_tsuba", aoi, 0.008, gold, plane="XZ", offset=0.050))
    parts.append(tube("hige_habaki", 0.054, 0.072, 0.0062, 0.0175, gold))
    parts.append(tube("hige_kabuto", -0.21, -0.225, 0.0112, 0.0135, gold, rx1=0.009, rz1=0.011, z0=-0.022, z1=-0.026))
    parts.append(torus("hige_ring", (0.0, -0.232, -0.034), 0.008, 0.0018, gold, axis=(1, 0, 0)))
    sword = join(parts, "higekiri")
    M = dict(lacquer=mat("hige_lacquer", "#18161a", 0.1, 0.28), koiguchi=gold, kojiri=gold)
    sparts, z = jp_saya("hige_saya", M, 0.86, 0.030, sori_pow=0.75, start=-0.15)
    for y in (-0.10, 0.06):  # 太刀鞘的两个足金物
        sparts.append(tube("hige_ashi%d" % int(y * 100 + 50), y, y + 0.022, 0.0135, 0.0228, gold, z0=z(y), z1=z(y + 0.022)))
        sparts.append(torus("hige_ashi_ring%d" % int(y * 100 + 50), (0.0, y + 0.011, z(y) - 0.028), 0.006, 0.0016, gold))
    sparts.append(tube("hige_seme", 0.50, 0.512, 0.0112, 0.0188, gold, z0=z(0.50), z1=z(0.512)))
    return {"higekiri": sword, "saya": join(sparts, "higekiri_saya")}


# ———— 5 干将莫邪：阳剑龟文（暗钢六角纹），阴剑漫理（亮钢水波纹）————

def ganjiang_moye():
    out = {}
    width = lambda t: 0.040 - 0.010 * t
    thick = lambda t: 0.0082 - 0.003 * t
    g1, g2, ge = mat("gj_steel", "#858c93", 0.9, 0.35), mat("gj_shell", "#5c636a", 0.9, 0.4), mat("gj_edge", "#e4e7ea", 0.9, 0.2)
    blade = double_blade("gj_blade", [g1, g2], ge, 0.062, 0.62, width, thick, steps=36, cols=2,
                         pattern=lambda i, c, s: (i // 2 + c + s) % 2)
    parts, end = jian_hilt("gj", mat("gj_gold", "#b08a45", 0.9, 0.35), mat("gj_grip", "#2b2523", 0.0, 0.8),
                           mat("gj_gold", "#b08a45"), mat("gj_gold", "#b08a45"))
    out["ganjiang"] = join([blade] + parts, "ganjiang")
    m1, m2, me = mat("my_steel", "#d2d9df", 0.9, 0.22), mat("my_wave", "#a9b6c2", 0.9, 0.28), mat("my_edge", "#f6f8fa", 0.9, 0.14)
    blade = double_blade("my_blade", [m1, m2], me, 0.062, 0.60, lambda t: 0.036 - 0.008 * t, thick, steps=48, cols=3,
                         pattern=lambda i, c, s: ((i + (c if s == 0 else 3 - c)) // 3) % 2)
    parts, end = jian_hilt("my", mat("my_silver", "#c9ccd0", 0.9, 0.3), mat("my_grip", "#d9d3c4", 0.0, 0.8),
                           mat("my_silver", "#c9ccd0"), mat("my_silver", "#c9ccd0"),
                           guard_outline=ellipse2(0.013, 24, rz=0.036))
    parts += tassel("my", (0.0, end, 0.0), mat("my_silver", "#c9ccd0"), mat("my_tassel", "#e7e2d6", 0.0, 0.9), length=0.08)
    out["moye"] = join([blade] + parts, "moye")
    return out


# ———— 6 诛仙四剑：诛（金、阔身重剑）、戮（血红）、陷（紫、缠符）、绝（白、细长）————

def zhuxian():
    out = {}
    specs = {
        "zhu": dict(body="#c9a04a", edge="#f7e3a6", guard="#3a2e1e", grip="#1d1a17", L=0.66, w=(0.050, 0.038), th=0.010),
        "lu": dict(body="#a8343a", edge="#f0a0a2", guard="#4a1517", grip="#1f1416", L=0.66, w=(0.036, 0.026), th=0.0078),
        "xian": dict(body="#7f63b0", edge="#ddd0f5", guard="#2c2340", grip="#1c1826", L=0.66, w=(0.038, 0.028), th=0.008),
        "jue": dict(body="#dfe4ea", edge="#ffffff", guard="#d2d5da", grip="#1e1e22", L=0.74, w=(0.031, 0.023), th=0.0072),
    }
    for key, s in specs.items():
        body, dark = mat(key + "_body", s["body"], 0.85, 0.3), mat(key + "_ridge", s["guard"], 0.8, 0.4)
        blade = double_blade(key + "_blade", [body, dark], mat(key + "_edge", s["edge"], 0.9, 0.18), 0.062, s["L"],
                             lambda t, w=s["w"]: w[0] + (w[1] - w[0]) * t, lambda t, th=s["th"]: th - 0.003 * t, steps=32, cols=2,
                             pattern=lambda i, c, side: 1 if c == 2 and i < 14 else 0)
        guard = mat(key + "_guard", s["guard"], 0.85, 0.35)
        gold = mat("zx_gold", "#b89448", 0.9, 0.35)
        parts, end = jian_hilt(key, guard, mat(key + "_grip", s["grip"], 0.0, 0.8), gold, guard,
                               guard_outline=wing_guard(0.048 if key == "zhu" else 0.040, 0.017))
        parts += tassel(key, (0.0, end, 0.0), gold, mat(key + "_tassel", s["body"], 0.0, 0.9), length=0.07)
        if key == "xian":  # 剑身根部缠着一道符
            paper, ink = mat("xian_talisman", "#d9b64a", 0.0, 0.9), mat("xian_ink", "#a22a22", 0.0, 0.8)
            parts.append(plate("xian_talisman", [(0.085, -0.019), (0.20, -0.017), (0.20, 0.017), (0.085, 0.019)], 0.0102, paper))
            parts.append(plate("xian_mark", [(0.10, -0.004), (0.18, -0.004), (0.18, 0.004), (0.10, 0.004)], 0.0108, ink))
        out[key] = join([blade] + parts, "zhuxian_" + key)
    return out


# ———— 7 青龙偃月刀：龙头吞口，新月阔刃，长杆 ————

def qinglong():
    steel, edge = mat("ql_steel", "#b9c6c2", 0.9, 0.3), mat("ql_edge", "#eef4f2", 0.9, 0.16)
    raw = [(1.00, 0.060), (1.10, 0.105), (1.22, 0.130), (1.34, 0.136), (1.45, 0.122), (1.54, 0.088), (1.61, 0.040), (1.66, -0.022),
           (1.60, -0.036), (1.50, -0.046), (1.43, -0.042), (1.40, -0.080), (1.35, -0.088), (1.33, -0.046), (1.20, -0.040),
           (1.08, -0.040), (1.00, -0.036)]
    outline = [(0.935 + (y - 1.0) * 0.85, z * 0.95) for y, z in raw]
    parts = [plate("ql_blade", outline, 0.010, steel, edge, band=0.010)]
    green, gold = mat("ql_green", "#2f6b55", 0.75, 0.4), mat("ql_gold", "#b89448", 0.9, 0.35)
    shaft, red = mat("ql_shaft", "#5b1f18", 0.1, 0.45), mat("ql_tassel", "#a3231d", 0.0, 0.85)
    # 龙头：张口吞住刀根
    parts.append(tube("ql_snout", 0.80, 0.94, 0.024, 0.036, green, n=14, segs=4, rx1=0.020, rz1=0.054, z1=0.006))
    parts.append(tube("ql_lip", 0.935, 0.950, 0.020, 0.056, gold, n=14, z0=0.006, z1=0.006))
    for sx in (1, -1):
        parts.append(sphere("ql_eye%d" % sx, (sx * 0.022, 0.875, -0.018), 0.0075, gold, segs=10))
        d = Vector((sx * 0.010, -0.07, -0.05))
        parts.append(tube("ql_horn%d" % sx, 0.0, d.length, 0.0065, 0.0065, gold, n=8, rx1=0.0015, rz1=0.0015,
                          matrix=along((0, 1, 0), d, (sx * 0.012, 0.885, -0.030))))
    mane = [(0.80, -0.030), (0.84, -0.062), (0.86, -0.046), (0.89, -0.074), (0.91, -0.050), (0.93, -0.064), (0.94, -0.040), (0.93, -0.020)]
    parts.append(plate("ql_mane", mane, 0.008, green))
    parts.append(tube("ql_collar", 0.765, 0.80, 0.020, 0.020, gold, n=14, rx1=0.024, rz1=0.030))
    parts.append(tube("ql_shaft", -0.70, 0.765, 0.0158, 0.0158, shaft, n=14, segs=2))
    for y in (-0.62, 0.40, 0.70):
        parts.append(tube("ql_band%d" % int(y * 100 + 100), y, y + 0.03, 0.0175, 0.0175, gold, n=14))
    parts.append(tube("ql_zun", -0.70, -0.82, 0.018, 0.018, gold, n=12, rx1=0.003, rz1=0.003))
    parts += tassel("ql", (0.0, 0.775, 0.026), gold, red, length=0.12)
    return {"qinglong": join(parts, "qinglong")}


# ———— 8 湖中剑：十字护手长剑，血槽，蓝皮金饰的剑鞘 ————

def excalibur():
    steel, edge, gold = mat("ex_steel", "#d4dade", 0.95, 0.2), mat("ex_edge", "#f6f8fa", 0.95, 0.12), mat("ex_gold", "#c9a24c", 0.95, 0.3)
    blade = double_blade("ex_blade", [steel], edge, 0.075, 0.80, lambda t: 0.050 - 0.016 * t, lambda t: 0.0085 - 0.0035 * t,
                         tip=0.10, steps=40, fuller=lambda t: 0.007 * max(0.0, 1 - t / 0.7) ** 0.3 if t < 0.7 else 0.0)
    parts = [blade]
    parts.append(tube("ex_cross", -0.105, 0.105, 0.0075, 0.0085, gold, n=12, segs=6, matrix=along((0, 1, 0), (0, 0, 1), (0, 0.062, 0))))
    for zz in (-0.108, 0.108):
        parts.append(sphere("ex_knob%d" % (zz > 0), (0, 0.062, zz), 0.0105, gold, segs=12))
    parts.append(sphere("ex_ecusson", (0, 0.068, 0), 0.017, gold, scale=(0.75, 0.9, 1.2), segs=14))
    leather, blue = mat("ex_leather", "#1f2f57", 0.0, 0.7), mat("ex_gem", "#3557c9", 0.3, 0.1)
    parts.append(tube("ex_grip", 0.054, -0.112, 0.0115, 0.0135, leather, n=12, segs=15, mats=[leather, gold],
                      mat_of=lambda i, j: 1 if i % 3 == 0 else 0))
    parts.append(tube("ex_wheel", -0.009, 0.009, 0.027, 0.027, gold, n=24, matrix=along((0, 1, 0), (1, 0, 0), (0, -0.138, 0))))
    for sx in (1, -1):
        parts.append(sphere("ex_gem%d" % sx, (sx * 0.0095, -0.138, 0), 0.0085, blue, scale=(0.55, 1, 1), segs=12))
    parts.append(tube("ex_neck", -0.112, -0.112 - 0.004, 0.013, 0.015, gold, n=12))
    sword = join(parts, "excalibur")
    M = dict(lacquer=mat("ex_scabbard", "#23386b", 0.1, 0.45), koiguchi=gold, kojiri=gold)
    sparts, z = jp_saya("ex_sheath", M, 0.88, 0.0, rx=0.0125, rz=0.034)
    bpy.data.objects.remove(sparts[1])
    sparts[1] = tube("ex_locket", -0.155, -0.085, 0.0142, 0.0352, gold, n=16)  # 鞘口金饰更长
    sparts.append(tube("ex_band", 0.25, 0.27, 0.0134, 0.0336, gold, n=16))
    for k, y in enumerate((-0.12, 0.26, 0.66)):
        for sx in (1, -1):
            sparts.append(sphere("ex_sgem%d%d" % (k, sx), (sx * 0.0142, y, 0), 0.0065, blue if k != 1 else mat("ex_ruby", "#b52a2f", 0.3, 0.1),
                                 scale=(0.5, 1, 1), segs=10))
    return {"excalibur": sword, "sheath": join(sparts, "excalibur_sheath")}


# ———— 9 日月双刀：日刀金色日轮护手、红柄红穗；月刀银色新月护手、蓝柄白穗 ————

def crescent(R, r, d, n=40):
    """新月：半径 R 的圆挖掉一个往 +Z 偏 d、半径 r 的圆"""
    outer = [(R * math.cos(a), R * math.sin(a)) for a in (2 * math.pi * k / n for k in range(n))]
    # 从缺口一侧绕回来：外圈（逆时针，去掉被挖的部分）+ 内圈（顺时针）
    start = next(k for k in range(n) if outer[k][0] ** 2 + (outer[k][1] - d) ** 2 > r * r and
                 outer[k - 1][0] ** 2 + (outer[k - 1][1] - d) ** 2 <= r * r)
    ring = [outer[(start + k) % n] for k in range(n)]
    ring = [p for p in ring if p[0] ** 2 + (p[1] - d) ** 2 > r * r]
    a0 = math.atan2(ring[-1][1] - d, ring[-1][0])
    a1 = math.atan2(ring[0][1] - d, ring[0][0])
    while a1 > a0:  # 内圈走靠圆心的那一侧（往下绕）
        a1 -= 2 * math.pi
    inner = [(r * math.cos(a), d + r * math.sin(a)) for a in (a0 + (a1 - a0) * k / 16 for k in range(1, 16))]
    return ring + inner


def riyue():
    out = {}
    sun_steel, sun_edge = mat("sun_steel", "#cfc6b4", 0.9, 0.26), mat("sun_edge", "#fbf0cf", 0.9, 0.14)
    gold, red = mat("sun_gold", "#d1a33f", 0.95, 0.3), mat("sun_red", "#8a2b20", 0.0, 0.8)
    widen = lambda t: 0.032 + 0.014 * t ** 1.4
    blade = single_blade("sun_blade", sun_steel, sun_edge, 0.058, 0.62, widen, lambda t: 0.0072 - 0.0025 * t,
                         sori=0.022, sori_pow=2.2, hamon=lambda t: 0.62, steps=40, kissaki=0.16)
    rays = []
    for k in range(32):
        a = 2 * math.pi * k / 32
        rr = 0.040 if k % 2 == 0 else 0.030
        rays.append((rr * math.cos(a) * 0.55, rr * math.sin(a)))
    parts = [blade, plate("sun_guard", rays, 0.007, gold, plane="XZ", offset=0.050),
             tube("sun_collar", 0.046, 0.060, 0.0065, 0.019, gold)]
    parts.append(tube("sun_grip", 0.046, -0.135, 0.0110, 0.0140, red, n=12, segs=12, mats=[red, gold], mat_of=lambda i, j: 1 if i % 4 == 0 else 0))
    parts.append(tube("sun_pommel", -0.135, -0.150, 0.0125, 0.0155, gold, n=12, rx1=0.0095, rz1=0.012))
    parts.append(torus("sun_ring", (0, -0.160, 0), 0.0085, 0.0022, gold))
    parts += tassel("sun", (0, -0.166, 0), gold, mat("sun_tassel", "#b3261c", 0.0, 0.85), length=0.10)
    out["sun"] = join(parts, "riyue_sun")
    moon_steel, moon_edge = mat("moon_steel", "#c3ccd8", 0.9, 0.24), mat("moon_edge", "#eef5ff", 0.9, 0.12)
    silver, blue = mat("moon_silver", "#c7ced8", 0.9, 0.3), mat("moon_blue", "#24304a", 0.0, 0.8)
    blade = single_blade("moon_blade", moon_steel, moon_edge, 0.058, 0.64, lambda t: 0.030 + 0.006 * t, lambda t: 0.0068 - 0.0024 * t,
                         sori=0.034, sori_pow=1.4, hamon=lambda t: 0.6, steps=40, kissaki=0.2)
    moon_outline = [(x * 0.5, z) for x, z in crescent(0.040, 0.034, 0.022)]
    parts = [blade, plate("moon_guard", moon_outline, 0.007, silver, plane="XZ", offset=0.050),
             tube("moon_collar", 0.046, 0.060, 0.0065, 0.019, silver)]
    parts.append(tube("moon_grip", 0.046, -0.135, 0.0110, 0.0140, blue, n=12, segs=12, mats=[blue, silver], mat_of=lambda i, j: 1 if i % 4 == 0 else 0))
    parts.append(tube("moon_pommel", -0.135, -0.150, 0.0125, 0.0155, silver, n=12, rx1=0.0095, rz1=0.012))
    parts.append(torus("moon_ring", (0, -0.160, 0), 0.0085, 0.0022, silver))
    parts += tassel("moon", (0, -0.166, 0), silver, mat("moon_tassel", "#e8e6e0", 0.0, 0.9), length=0.10)
    out["moon"] = join(parts, "riyue_moon")
    return out


# ———— 10 纯阳剑：道家长剑，北斗七星嵌金，太极剑格，黄穗；剑鞘背在背上，腰间挂酒葫芦 ————

def taiji(R, cy, n=24):
    """太极的两半（白、黑），在 YZ 平面上，圆心 (cy, 0)"""
    def arc(c, r, a0, a1, k):
        return [(cy + c[0] + r * math.cos(a), c[1] + r * math.sin(a)) for a in (a0 + (a1 - a0) * i / k for i in range(k + 1))]
    s = R / 2
    white = arc((0, 0), R, math.pi / 2, 3 * math.pi / 2, n)[:-1] + arc((0, -s), s, -math.pi / 2, -3 * math.pi / 2, n // 2)[:-1] + \
        arc((0, s), s, -math.pi / 2, math.pi / 2, n // 2)[:-1]
    black = arc((0, 0), R, -math.pi / 2, math.pi / 2, n)[:-1] + arc((0, s), s, math.pi / 2, 3 * math.pi / 2, n // 2)[:-1] + \
        arc((0, -s), s, math.pi / 2, -math.pi / 2, n // 2)[:-1]
    return white, black


def chunyang():
    steel, edge, gold = mat("cy_steel", "#d0d6da", 0.9, 0.24), mat("cy_edge", "#f5f7f9", 0.9, 0.14), mat("cy_gold", "#c9a24c", 0.95, 0.3)
    blade = double_blade("cy_blade", [steel], edge, 0.068, 0.72, lambda t: 0.036 - 0.008 * t, lambda t: 0.0072 - 0.0024 * t, steps=36)
    parts = [blade]
    stars = [(0.110, 0.0075), (0.112, -0.0055), (0.150, -0.0065), (0.150, 0.0060), (0.195, 0.0030), (0.240, 0.0050), (0.285, 0.0)]
    for k, (y, z) in enumerate(stars):
        t = (y - 0.068) / 0.72
        th, bevel = 0.0072 - 0.0024 * t, (0.036 - 0.008 * t) * 0.34
        x = th * 0.5 * (1 - 0.55 * abs(z) / bevel)
        for sx in (1, -1):
            parts.append(sphere("cy_star%d%d" % (k, sx), (sx * x, y, z), 0.0026, gold, scale=(0.5, 1, 1), segs=8))
    white, black = taiji(0.030, 0.050)
    w, b = mat("cy_yang", "#ecebe4", 0.0, 0.5), mat("cy_yin", "#1a1a1c", 0.0, 0.5)
    parts += [plate("cy_taiji_w", white, 0.020, w), plate("cy_taiji_b", black, 0.020, b)]
    for c, m in (((0.050, 0.015), b), ((0.050, -0.015), w)):
        parts.append(tube("cy_dot%d" % (m == w), -0.0103, 0.0103, 0.0045, 0.0045, m, n=12, matrix=along((0, 1, 0), (1, 0, 0), (0, c[0], c[1]))))
    parts.append(tube("cy_rim", -0.0099, 0.0099, 0.0305, 0.0305, gold, n=32, matrix=along((0, 1, 0), (1, 0, 0), (0, 0.050, 0))))
    wood = mat("cy_wood", "#5a3a22", 0.0, 0.6)
    parts.append(tube("cy_grip", 0.022, -0.150, 0.0105, 0.0135, wood, n=12, segs=12))
    for y in (0.022, -0.065, -0.150):
        parts.append(tube("cy_ring%d" % int(-y * 1000), y + 0.006, y - 0.006, 0.0125, 0.0152, gold, n=12))
    parts.append(tube("cy_pommel", -0.156, -0.176, 0.0135, 0.0165, gold, n=12, rx1=0.010, rz1=0.012))
    parts += tassel("cy", (0, -0.176, 0), gold, mat("cy_tassel", "#d8b040", 0.0, 0.85), length=0.12)
    sword = join(parts, "chunyang")
    M = dict(lacquer=mat("cy_rosewood", "#3a1d16", 0.1, 0.4), koiguchi=gold, kojiri=gold)
    sparts, z = jp_saya("cy_sheath", M, 0.80, 0.0, rx=0.0115, rz=0.0225)
    sparts.append(tube("cy_sband", 0.20, 0.215, 0.0122, 0.0232, gold, n=16))
    gourd_mat = mat("cy_gourd", "#c08a3a", 0.05, 0.35)
    gourd = lathe("cy_gourd_body", [(-0.012, 0.004), (-0.016, 0.012), (-0.026, 0.022), (-0.046, 0.033), (-0.064, 0.028), (-0.074, 0.017),
                                    (-0.086, 0.026), (-0.108, 0.050), (-0.138, 0.058), (-0.168, 0.048), (-0.186, 0.026), (-0.193, 0.004)],
                  gourd_mat, n=18)
    cord = mat("cy_cord", "#9a2a20", 0.0, 0.85)
    gparts = [gourd, tube("cy_stopper", 0.0, -0.016, 0.006, 0.006, mat("cy_cork", "#6b4a2a", 0.0, 0.8), n=10),
              tube("cy_waist", -0.068, -0.080, 0.0195, 0.0195, cord, n=14)]
    return {"chunyang": sword, "sheath": join(sparts, "chunyang_sheath"), "gourd": join(gparts, "chunyang_gourd")}


BUILDERS = dict(muramasa=muramasa, monohoshizao=monohoshizao, duanshui=duanshui, higekiri=higekiri, ganjiang_moye=ganjiang_moye,
                zhuxian=zhuxian, qinglong=qinglong, excalibur=excalibur, riyue=riyue, chunyang=chunyang)


def render(objs, path):
    """侧视预览：刃口朝下、刀尖朝右，一件一行"""
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.display.shading.light = "STUDIO"
    scene.display.shading.color_type = "MATERIAL"
    scene.display.shading.show_specular_highlight = True
    scene.world = bpy.data.worlds.new("bg")
    scene.world.color = (0.36, 0.36, 0.36)
    gap, z, lo, hi = 0.03, 0.0, 9.0, -9.0
    for ob in objs:
        bb = [ob.matrix_world @ Vector(c) for c in ob.bound_box]
        zmin, zmax = min(v.z for v in bb), max(v.z for v in bb)
        ob.location.z = z - zmax  # 刃口朝下：画面上方是 -Z
        z = z - (zmax - zmin) - gap
        lo, hi = min(lo, min(v.y for v in bb)), max(hi, max(v.y for v in bb))
    bpy.context.view_layer.update()
    height = -z
    cam_data = bpy.data.cameras.new("cam")
    cam_data.type = "ORTHO"
    cam = bpy.data.objects.new("cam", cam_data)
    scene.collection.objects.link(cam)
    width = (hi - lo) * 1.06
    cam_data.ortho_scale = max(width, height * 1.06 * 2400 / 900)
    scene.render.resolution_x = 2400
    scene.render.resolution_y = max(300, int(2400 * height * 1.12 / width))
    cam_data.ortho_scale = width
    cam.matrix_world = Matrix(((0, 0, -1, -2), (1, 0, 0, (lo + hi) / 2), (0, -1, 0, -height / 2), (0, 0, 0, 1)))
    scene.camera = cam
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)


def build(wid):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    L._mats.clear()
    objs = BUILDERS[wid]()
    folder = os.path.join(HERE, wid)
    os.makedirs(folder, exist_ok=True)
    os.makedirs(os.path.join(OUT, wid), exist_ok=True)
    for key, ob in objs.items():
        print(wid, key, "faces", len(ob.data.polygons), "dims", tuple(round(d, 3) for d in ob.dimensions))
        bpy.ops.object.select_all(action="DESELECT")
        ob.select_set(True)
        bpy.context.view_layer.objects.active = ob
        bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, wid, key + ".glb"), export_format="GLB", use_selection=True)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(folder, wid + ".blend"))
    render(list(objs.values()), os.path.join(folder, "侧视.png"))


ids = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
for wid in ids or list(BUILDERS):
    build(wid)
