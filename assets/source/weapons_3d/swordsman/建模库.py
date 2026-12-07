# 剑士武器建模的共用函数（太刀以外的 10 把用）。坐标照太刀：挂点本地空间，+Y 是刀身方向，+Z 是刃口一侧，握把中心在原点，单位米。
import bpy, bmesh, math
from mathutils import Vector, Matrix

_mats = {}


def srgb(h):
    h = h.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c)


def mat(name, hex_color, metallic=0.0, rough=0.5):
    """只有底色的材质（游戏里的墨意着色器只读底色）；同名的复用"""
    if name in _mats:
        return _mats[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    p = m.node_tree.nodes["Principled BSDF"]
    color = srgb(hex_color)
    p.inputs["Base Color"].default_value = (*color, 1.0)
    p.inputs["Metallic"].default_value = metallic
    p.inputs["Roughness"].default_value = rough
    m.diffuse_color = (*color, 1.0)  # Workbench 预览图用
    m.metallic = 0.0  # 预览图只看底色
    m.roughness = rough
    _mats[name] = m
    return m


def obj(name, bm, mats, matrix=None):
    me = bpy.data.meshes.new(name)
    bm.normal_update()
    bm.to_mesh(me)
    bm.free()
    for m in mats:
        me.materials.append(m)
    ob = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(ob)
    if matrix is not None:
        ob.matrix_world = matrix
    return ob


def loft(bm, sections, mat_of=lambda i, j: 0, cap=(True, True)):
    """sections：每节一圈点（数量相同），依次连成管子；mat_of(节, 段) 给材质序号"""
    rings = [[bm.verts.new(p) for p in sec] for sec in sections]
    n = len(sections[0])
    for i in range(len(rings) - 1):
        for j in range(n):
            f = bm.faces.new((rings[i][j], rings[i][(j + 1) % n], rings[i + 1][(j + 1) % n], rings[i + 1][j]))
            f.material_index = mat_of(i, j)
    if cap[0]:
        f = bm.faces.new(list(reversed(rings[0])))
        f.material_index = mat_of(-1, -1) if cap[0] == "mat" else mat_of(0, 0)
    if cap[1]:
        f = bm.faces.new(rings[-1])
        f.material_index = mat_of(len(rings) - 2, 0)
    return rings


def ellipse(y, rx, rz, n=16, z0=0.0, phase=0.0, x0=0.0):
    return [Vector((x0 + rx * math.cos(2 * math.pi * (k + phase) / n), y, z0 + rz * math.sin(2 * math.pi * (k + phase) / n))) for k in range(n)]


def tube(name, y0, y1, rx, rz, material, n=16, segs=1, rx1=None, rz1=None, z0=0.0, z1=None, mats=None, mat_of=None, matrix=None):
    """沿 Y 的椭圆管，可渐变粗细、可整体偏到 z0→z1；matrix 把它摆到别的方向"""
    bm = bmesh.new()
    secs = []
    rx1 = rx if rx1 is None else rx1
    rz1 = rz if rz1 is None else rz1
    z1 = z0 if z1 is None else z1
    for s in range(segs + 1):
        t = s / segs
        secs.append(ellipse(y0 + (y1 - y0) * t, rx + (rx1 - rx) * t, rz + (rz1 - rz) * t, n, z0 + (z1 - z0) * t))
    loft(bm, secs, mat_of or (lambda i, j: 0))
    return obj(name, bm, mats or [material], matrix)


def sphere(name, center, radius, material, scale=(1, 1, 1), segs=16):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=segs, v_segments=max(6, segs // 2), radius=radius)
    bmesh.ops.scale(bm, vec=Vector(scale), verts=bm.verts)
    bmesh.ops.translate(bm, vec=Vector(center), verts=bm.verts)
    return obj(name, bm, [material])


def plate(name, outline, thickness, body, edge=None, band=0.0, plane="YZ", offset=0.0, matrix=None):
    """平板：outline 是一圈二维点。plane="YZ" 时点是 (y, z)、沿 X 加厚（刀刃、偃月刀头）；
    plane="XZ" 时点是 (x, z)、沿 Y 加厚（刀镡）。band>0 时边缘留一圈薄刃（用 edge 材质），中间鼓到 thickness"""
    bm = bmesh.new()
    def p3(a, b, d):
        return Vector((d, a, b)) if plane == "YZ" else Vector((a, offset + d, b))
    thin = 0.0006 if band > 0 else thickness * 0.5
    front = [bm.verts.new(p3(a, b, thin)) for a, b in outline]
    back = [bm.verts.new(p3(a, b, -thin)) for a, b in outline]
    n = len(outline)
    ff = bm.faces.new(front)
    fb = bm.faces.new(list(reversed(back)))
    for k in range(n):
        f = bm.faces.new((front[(k + 1) % n], front[k], back[k], back[(k + 1) % n]))
        f.material_index = 1 if edge else 0
    if band > 0:
        for f, sign in ((ff, 1), (fb, -1)):
            res = bmesh.ops.inset_region(bm, faces=[f], thickness=band, depth=0.0, use_even_offset=True)
            for g in res["faces"]:
                g.material_index = 1 if edge else 0
            for v in f.verts:
                if plane == "YZ":
                    v.co.x = sign * thickness * 0.5
                else:
                    v.co.y = offset + sign * thickness * 0.5
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return obj(name, bm, [body] + ([edge] if edge else []), matrix)


def along(axis_from, axis_to, origin=(0, 0, 0)):
    """把沿 +Y 建的东西转到 axis_to 方向（axis_from 默认 +Y）"""
    q = Vector(axis_from).rotation_difference(Vector(axis_to))
    return Matrix.Translation(Vector(origin)) @ q.to_matrix().to_4x4()


# ———— 刀身 ————

def single_blade(name, steel, edge_mat, y0, length, width, thick, sori=0.0, sori_pow=1.6, hamon=lambda t: 0.5,
                 kissaki=0.1, steps=60, back_curve=None):
    """单刃刀身（日本刀、中国刀）：截面是刀背、两侧镐线、刃文线、刃口。width(t)、thick(t)、hamon(t) 的 t 从刀根 0 到刀尖 1；
    刃文线以下用 edge 材质。sori 是刀尖相对刀根往刀背方向偏的距离"""
    bm = bmesh.new()
    sections = []
    for i in range(steps + 1):
        t = i / steps
        y = y0 + length * t
        w, th = width(t), thick(t)
        if t > 1 - kissaki:  # 切先：刃口一侧向刀背收拢
            k = (t - (1 - kissaki)) / kissaki
            w *= 1.0 - 0.94 * k ** 1.3
            th *= 1.0 - 0.7 * k
        zc = -sori * (t ** sori_pow)
        back, e = zc - w * 0.5, zc + w * 0.5
        shin = back + w * 0.30
        q = min(0.92, max(0.08, hamon(t)))
        ham = shin + (e - shin) * q
        xh = th * 0.5 * (1 - q * 0.85)
        sections.append([Vector(p) for p in (
            (0.0, y, back), (th * 0.5, y, shin), (xh, y, ham), (0.0004, y, e),
            (-0.0004, y, e), (-xh, y, ham), (-th * 0.5, y, shin))])
    loft(bm, sections, mat_of=lambda i, j: 1 if j in (2, 3, 4) else 0)
    return obj(name, bm, [steel, edge_mat])


def double_blade(name, body_mats, edge_mat, y0, length, width, thick, tip=0.12, steps=40, fuller=None,
                 cols=1, pattern=None):
    """双刃剑身：截面是两侧刃口、两侧斜面、中脊（或血槽）。body_mats 是剑身材质（可多种，用 pattern 排花纹），
    pattern(节, 列, 侧) → body_mats 的序号，cols 是每侧斜面分几列（奇数节错开半列，排出斜格）；fuller(t) 给血槽半宽"""
    bm = bmesh.new()
    sections, kinds = [], None
    for i in range(steps + 1):
        t = i / steps
        y = y0 + length * t
        w, th = width(t), thick(t)
        if t > 1 - tip:
            k = (t - (1 - tip)) / tip
            w = max(0.0016, w * (1 - k) ** 0.75)
            th = max(0.0012, th * (1 - 0.8 * k))
        hw, bevel = w * 0.5, w * 0.5 * 0.68
        f = min(fuller(t), bevel * 0.6) if fuller else 0.0
        upper = []
        for c in range(cols):  # 刃口斜面以内到中脊之间的点（不含中脊）
            s = c / cols
            if c > 0 and i % 2:
                s = min(0.97, s + 0.5 / cols)
            upper.append((th * 0.22 + th * 0.28 * s, bevel * (1 - s)))
        side = [(0.0004, hw)] + upper
        seg = ["edge"] + [("body", c) for c in range(cols)]
        if fuller:  # 血槽到头时三个点收拢回中脊，点数不变
            side += [(th * 0.5, f), (th * (0.5 - 0.2 * min(1.0, f / 0.003)), 0.0), (th * 0.5, -f)]
            seg += [("body", cols), ("body", cols), ("body", cols)]
        else:
            side += [(th * 0.5, 0.0)]
            seg += [("body", cols)]
        side += [(x, -z) for x, z in reversed(upper)] + [(0.0004, -hw)]
        seg += [("body", c) for c in reversed(range(cols))] + ["edge"]
        # seg[k] 是 side[k] → side[k+1] 那一段；最后一个 "edge" 是 +X 刃口到 -X 刃口那条窄边
        ring = side + [(-x, z) for x, z in reversed(side)]
        if kinds is None:
            kinds = [(s_, 0) for s_ in seg] + [(s_, 1) for s_ in reversed(seg[:-1])] + [("edge", 1)]
        sections.append([Vector((x, y, z)) for x, z in ring])
    n_body = len(body_mats)
    def mat_of(i, j):
        kind, sidx = kinds[j]
        if kind == "edge":
            return n_body
        return pattern(max(i, 0), kind[1], sidx) if pattern else 0
    loft(bm, sections, mat_of, cap=(True, False))
    bm.verts.new(Vector((0, y0 + length + 0.002, 0)))
    return _close(obj(name, bm, list(body_mats) + [edge_mat]), len(sections[-1]))


def _close(ob, n):
    """把 loft 末端那圈点和最后加的尖点连成扇形"""
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bm.verts.ensure_lookup_table()
    tipv = bm.verts[-1]
    ring = [bm.verts[len(bm.verts) - 1 - n + k] for k in range(n)]
    for k in range(n):
        try:
            f = bm.faces.new((ring[k], ring[(k + 1) % n], tipv))
            f.material_index = len(ob.data.materials) - 1
        except ValueError:
            pass
    bm.to_mesh(ob.data)
    bm.free()
    return ob


# ———— 日本刀的刀装（照太刀）————

def jp_mounts(prefix, M, tsuka_len=0.245, tsuba=(0.036, 0.040), tsuba_n=32, wrap_phase=True, tsuka_curve=0.0):
    """M 要有 habaki、tsuba、fuchi、wrap、same、kashira 六种材质"""
    parts = []
    parts.append(tube(prefix + "_habaki", 0.056, 0.080, 0.0062, 0.0175, M["habaki"]))
    parts.append(tube(prefix + "_tsuba", 0.047, 0.056, tsuba[0], tsuba[1], M["tsuba"], n=tsuba_n))
    parts.append(tube(prefix + "_fuchi", 0.030, 0.047, 0.0135, 0.0175, M["fuchi"]))
    bm = bmesh.new()
    n, segs = 16, int(26 * tsuka_len / 0.245)
    secs = []
    for s in range(segs + 1):
        t = s / segs
        y = 0.030 - tsuka_len * t
        swell = 1.0 + 0.06 * math.sin(math.pi * t)
        secs.append(ellipse(y, 0.0125 * swell, 0.0160 * swell, n, z0=-tsuka_curve * t * t, phase=0.5 * (s % 2) if wrap_phase else 0))
    loft(bm, secs, mat_of=lambda i, j: 1 if (i % 2 == 0 and j % 2 == (i // 2) % 2) else 0, cap=(False, False))
    parts.append(obj(prefix + "_tsuka", bm, [M["wrap"], M["same"]]))
    ye = 0.030 - tsuka_len
    parts.append(tube(prefix + "_kashira", ye + 0.015, ye - 0.005, 0.0135, 0.0170, M["kashira"], rx1=0.010, rz1=0.013,
                      z0=-tsuka_curve * 0.88, z1=-tsuka_curve))
    return parts


def jp_saya(prefix, M, length, sori, sori_pow=1.6, start=-0.15, rx=0.0125, rz=0.0215, extra=None):
    """空刀鞘：鞘口在原点附近，沿刀身同样的弧度，鞘尾包金属。M 要有 lacquer、koiguchi、kojiri"""
    def z(y):
        t = max(0.0, (y - start) / length)
        return -sori * (t ** sori_pow)
    bm = bmesh.new()
    secs = []
    for s in range(25):
        t = s / 24
        y = start + length * t
        secs.append(ellipse(y, rx - 0.002 * t, rz - 0.004 * t, 16, z(y)))
    loft(bm, secs)
    parts = [obj(prefix + "_body", bm, [M["lacquer"]])]
    parts.append(tube(prefix + "_koiguchi", start - 0.004, start + 0.022, rx + 0.001, rz + 0.0013, M["koiguchi"], z0=z(start), z1=z(start + 0.022)))
    ye = start + length
    bm = bmesh.new()
    loft(bm, [ellipse(ye - 0.045, rx - 0.0017, rz - 0.0038, 16, z(ye - 0.045)), ellipse(ye + 0.004, rx - 0.0013, rz - 0.0035, 16, z(ye))])
    parts.append(obj(prefix + "_kojiri", bm, [M["kojiri"]]))
    return parts, z


def tassel(prefix, top, cord, color, length=0.11):
    """穗子：从 top 往 -Y 垂下（握把末端的绳圈 + 一束流苏）"""
    x, y, z = top
    parts = [tube(prefix + "_cord", y, y - 0.03, 0.0025, 0.0025, cord, n=8, z0=z, z1=z + 0.004)]
    parts.append(tube(prefix + "_knot", y - 0.03, y - 0.042, 0.007, 0.007, color, n=10, z0=z + 0.004, z1=z + 0.005))
    parts.append(tube(prefix + "_fringe", y - 0.042, y - 0.042 - length, 0.006, 0.006, color, n=10, rx1=0.013, rz1=0.013,
                      segs=3, z0=z + 0.005, z1=z + 0.012))
    return parts


def join(parts, name):
    bpy.ops.object.select_all(action="DESELECT")
    for p in parts:
        p.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    bpy.ops.object.join()
    ob = bpy.context.active_object
    ob.name = name
    ob.data.name = name
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    for p in ob.data.polygons:
        p.use_smooth = True
    ob.data.set_sharp_from_angle(angle=math.radians(38))
    return ob
