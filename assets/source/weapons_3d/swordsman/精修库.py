# 照设定图精修武器（2026-12-08）：轮廓从设定图里描，设定图本身投影成贴图，图上的明暗起浮雕。
# 只用 Blender 自带的 numpy，在 Blender 里运行。坐标和旧版一样：+Y 刀身方向，+Z 刃口一侧，单位米。
# 设定图像素：u 向右、v 向下；侧视图里柄在左、刃口朝下，看的方向是从 -X 往 +X。
import bpy, bmesh, math, os, shutil, subprocess
import numpy as np
from mathutils import Matrix, Vector

LUMA = np.array([0.299, 0.587, 0.114], np.float32)


def _box(a, r):
    if r < 1:
        return a
    k = 2 * r + 1
    p = np.pad(a, ((r + 1, r), (0, 0)), mode="edge")
    c = np.cumsum(p, 0)
    a = (c[k:] - c[:-k]) / k
    p = np.pad(a, ((0, 0), (r + 1, r)), mode="edge")
    c = np.cumsum(p, 1)
    return (c[:, k:] - c[:, :-k]) / k


def blur(a, r):
    return _box(_box(_box(a, r), r), r)


def erode(m, n=1):
    for _ in range(n):
        p = np.pad(m, 1)
        m = p[1:-1, 1:-1] & p[:-2, 1:-1] & p[2:, 1:-1] & p[1:-1, :-2] & p[1:-1, 2:]
    return m


def dilate(m, n=1):
    for _ in range(n):
        p = np.pad(m, 1)
        m = p[1:-1, 1:-1] | p[:-2, 1:-1] | p[2:, 1:-1] | p[1:-1, :-2] | p[1:-1, 2:]
    return m


def distance(m, limit=400):
    """到轮廓的距离（像素，八边形近似欧氏距离）"""
    d = np.zeros(m.shape, np.float32)
    cur = m.copy()
    for i in range(limit):
        if not cur.any():
            break
        d[cur] += 1.0
        p = np.pad(cur, 1)
        e = p[1:-1, 1:-1] & p[:-2, 1:-1] & p[2:, 1:-1] & p[1:-1, :-2] & p[1:-1, 2:]
        if i % 2:
            e &= p[:-2, :-2] & p[:-2, 2:] & p[2:, :-2] & p[2:, 2:]
        cur = e
    return d * 1.08


def outside(N):
    """N 是背景色像素；返回从图边连通得到的那部分（逐行、逐列整段传播，几轮就收敛）"""
    reach = np.zeros_like(N)
    reach[0, :], reach[-1, :], reach[:, 0], reach[:, -1] = N[0, :], N[-1, :], N[:, 0], N[:, -1]
    for _ in range(60):
        before = int(reach.sum())
        for T in (False, True):
            A = N.T if T else N
            R = reach.T if T else reach
            start = A & ~np.pad(A, ((0, 0), (1, 0)))[:, :-1]
            rid = np.cumsum(start.ravel()).reshape(A.shape) * A
            hit = np.zeros(int(rid.max()) + 1, bool)
            hit[rid[R & A]] = True
            hit[0] = False
            R2 = hit[rid] & A
            reach = R2.T if T else R2
        if int(reach.sum()) == before:
            break
    return reach


def fill_thin_holes(fg, keep=2):
    """刀身上很亮的反光和背景同色，会在前景里留下细缝（贴图被填色盖掉、出方块）。
    被前景围住、又细（宽不到 2*keep 像素）的缝补成前景；挂环内圈、镂空这类大孔保留"""
    N = ~fg
    holes = N & ~outside(N)
    thick = dilate(erode(holes, keep), keep + 1) & holes
    return fg | (holes & ~thick)


def sample(a, u, v):
    """双线性取值：u、v 是像素坐标（像素中心在 +0.5）"""
    H, W = a.shape[:2]
    x = np.clip(np.asarray(u, np.float64) - 0.5, 0, W - 1.001)
    y = np.clip(np.asarray(v, np.float64) - 0.5, 0, H - 1.001)
    x0, y0 = np.floor(x).astype(int), np.floor(y).astype(int)
    fx, fy = x - x0, y - y0
    if a.ndim == 3:
        fx, fy = fx[..., None], fy[..., None]
    return (a[y0, x0] * (1 - fx) * (1 - fy) + a[y0, x0 + 1] * fx * (1 - fy)
            + a[y0 + 1, x0] * (1 - fx) * fy + a[y0 + 1, x0 + 1] * fx * fy)


class Sheet:
    """一张设定图：颜色、前景（和背景灰色的差）、亮度高频（做浮雕）"""

    def __init__(self, path, thr=18):
        img = bpy.data.images.load(path, check_existing=True)
        W, H = img.size
        px = np.empty(W * H * 4, np.float32)
        img.pixels.foreach_get(px)
        a = px.reshape(H, W, 4)[::-1, :, :3].copy()
        self.rgb, self.W, self.H, self.path = a, W, H, path
        b = np.concatenate([a[:4].reshape(-1, 3), a[-4:].reshape(-1, 3), a[:, :4].reshape(-1, 3), a[:, -4:].reshape(-1, 3)])
        self.bg = np.median(b, 0)
        self.fg = fill_thin_holes(np.sqrt(((a - self.bg) ** 2).sum(-1)) * 255 > thr)
        self.lum = (a @ LUMA).astype(np.float32)
        self.hp = blur(self.lum, 1) - blur(self.lum, 4)          # 浮雕用：先去掉单像素噪点
        self.hp_fine = blur(self.lum, 1) - blur(self.lum, 2)
        self.image = None

    def texture(self, path):
        """贴图：前景往外扩 24 像素盖住背景，轮廓边上不会采到灰底"""
        fg = erode(self.fg, 1)
        col = np.where(fg[..., None], self.rgb, 0.0).astype(np.float32)
        filled = fg.copy()
        for _ in range(24):
            s = np.zeros_like(col)
            n = np.zeros(filled.shape, np.float32)
            for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                s += np.roll(np.roll(col * filled[..., None], dy, 0), dx, 1)
                n += np.roll(np.roll(filled, dy, 0), dx, 1)
            new = (~filled) & (n > 0)
            col[new] = s[new] / n[new][:, None]
            filled |= new
        col[~filled] = self.bg
        img = bpy.data.images.new(os.path.basename(path), self.W, self.H, alpha=False)
        rgba = np.concatenate([col, np.ones((self.H, self.W, 1), np.float32)], 2)[::-1]
        img.pixels.foreach_set(rgba.ravel())
        img.filepath_raw = path
        img.file_format = "PNG"
        img.save()
        self.image = img
        return img

    def convex_fill(self, box):
        """刀身这类每列只有一段的部件：每列从最上到最下的前景之间填实。
        刀身上的亮面和灰底几乎一样亮，会被当成背景，贴图外扩时被拉成条纹"""
        u0, v0, u1, v1 = box
        m = self.fg[v0:v1, u0:u1]
        any_ = m.any(0)
        top = np.argmax(m, 0)
        bot = m.shape[0] - 1 - np.argmax(m[::-1], 0)
        rows = np.arange(m.shape[0])[:, None]
        self.fg[v0:v1, u0:u1] = m | (any_[None] & (rows >= top[None]) & (rows <= bot[None]))

    def uv(self, u, v):
        return np.stack([np.asarray(u) / self.W, 1.0 - np.asarray(v) / self.H], -1)

    def paint_holes(self, box, rgb=(0.035, 0.032, 0.03), depth=0.35):
        """box 里被前景围住的大孔（镂空的窗）：贴图涂成深色（看进去是暗的），浮雕往里压，前景补上（轮廓不受影响）"""
        u0, v0, u1, v1 = box
        N = ~self.fg
        holes = N & ~outside(N)
        sel = np.zeros_like(holes)
        sel[v0:v1, u0:u1] = holes[v0:v1, u0:u1]
        edge = dilate(sel, 1) & ~sel
        px = np.empty(self.W * self.H * 4, np.float32)
        self.image.pixels.foreach_get(px)
        a = px.reshape(self.H, self.W, 4)[::-1]
        a[sel, :3] = rgb
        a[edge, :3] = 0.5 * a[edge, :3] + 0.5 * np.asarray(rgb)
        self.image.pixels.foreach_set(a[::-1].ravel())
        self.image.save()
        self.fg |= sel
        self.hp = np.where(sel, -depth, self.hp)
        self.hp_fine = np.where(sel, -depth, self.hp_fine)

    def swatch(self, rgb):
        """在贴图右下角的空地上涂一小块纯色，返回它的像素中心（板件侧壁用：不拉丝）"""
        k = getattr(self, "_swatches", 0)
        self._swatches = k + 1
        size = 8
        u0, v0 = self.W - 12 - (k % 40) * (size + 4), self.H - 12 - (k // 40) * (size + 4)
        px = np.empty(self.W * self.H * 4, np.float32)
        self.image.pixels.foreach_get(px)
        a = px.reshape(self.H, self.W, 4)
        r0 = self.H - 1 - v0                       # Blender 图像是自下而上
        a[r0 - size // 2:r0 + size // 2, u0 - size // 2:u0 + size // 2, :3] = rgb
        self.image.pixels.foreach_set(a.ravel())
        self.image.save()
        return u0 + 0.0, v0 + 0.0


class Frame:
    """设定图像素 → 模型米。侧视：Y = y0 + (u-u0)*su，Z = z0 + (v-v0)*sv"""

    def __init__(self, u0, v0, su, sv=None, y0=0.0, z0=0.0):
        self.u0, self.v0, self.su = u0, v0, su
        self.sv = su if sv is None else sv
        self.y0, self.z0 = y0, z0

    def Y(self, u):
        return self.y0 + (np.asarray(u, np.float64) - self.u0) * self.su

    def Z(self, v):
        return self.z0 + (np.asarray(v, np.float64) - self.v0) * self.sv

    def u(self, Y):
        return self.u0 + (np.asarray(Y, np.float64) - self.y0) / self.su

    def v(self, Z):
        return self.v0 + (np.asarray(Z, np.float64) - self.z0) / self.sv


def closeup_proj(fr, a0, v0, cu0, cv0, ratio):
    """lathe 的 proj：侧视里 (a0, v0) 对应特写里 (cu0, cv0)，ratio = 侧视像素 / 特写像素（特写更清楚，用它的图）"""
    return lambda a, P: (np.full(len(P), cu0 + (a - a0) / ratio), cv0 + (fr.v(P[:, 2]) - v0) / ratio)


def closeup_place(fr, box_side, box_close, x0=0.0, eh=(-1, 0, 0), rot=False):
    """特写里的板件（剑格、护手）按侧视里的外框摆：特写外框 → 侧视外框（可以不等比），厚度朝 X。
    rot=True：特写是转了 90° 画的（特写横向 = 侧视竖向，特写竖向 = 侧视横向）"""
    su0, sv0, su1, sv1 = box_side
    cu0, cv0, cu1, cv1 = box_close
    if rot:
        ku, kv = (su1 - su0) / (cv1 - cv0), (sv1 - sv0) / (cu1 - cu0)
    else:
        ku, kv = (su1 - su0) / (cu1 - cu0), (sv1 - sv0) / (cv1 - cv0)
    def place(u, v, h):
        if rot:
            U = su0 + (v - cv0) * ku
            V = sv0 + (u - cu0) * kv
        else:
            U = su0 + (u - cu0) * ku
            V = sv0 + (v - cv0) * kv
        return (x0 + h * eh[0], float(fr.Y(U)) + h * eh[1], float(fr.Z(V)) + h * eh[2])
    return place


def flip_inside_out(me):
    """镜像摆放的板件、圆环、竖着转的旋转体建出来面是反的：每个连通的部件单独判断，朝里就整块翻面。
    封闭的部件看有向体积；不封闭的（开口的柄、管、和侧壁分开的板件）看各面法线是否背离部件中心（按面积加权）。
    不用 bmesh 的 recalc_face_normals：它对开口的管子会猜反"""
    n = len(me.polygons)
    if not n:
        return
    C = np.empty(n * 3); me.polygons.foreach_get("center", C); C = C.reshape(-1, 3)
    N = np.empty(n * 3); me.polygons.foreach_get("normal", N); N = N.reshape(-1, 3)
    Ar = np.empty(n); me.polygons.foreach_get("area", Ar)
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.faces.ensure_lookup_table()
    seen = np.zeros(n, bool)
    flips = []
    for f0 in bm.faces:
        if seen[f0.index]:
            continue
        comp, stack, closed = [], [f0], True
        seen[f0.index] = True
        while stack:
            f = stack.pop()
            comp.append(f)
            for e in f.edges:
                lf = e.link_faces
                if len(lf) != 2:
                    closed = False
                for g in lf:
                    if not seen[g.index]:
                        seen[g.index] = True
                        stack.append(g)
        idx = np.array([f.index for f in comp])
        c = (C[idx] * Ar[idx, None]).sum(0) / max(Ar[idx].sum(), 1e-20)
        if closed:
            vol = 0.0
            for f in comp:
                vs = [np.asarray(v.co) - c for v in f.verts]
                for i in range(1, len(vs) - 1):
                    vol += np.dot(vs[0], np.cross(vs[i], vs[i + 1]))
            inside_out = vol < 0
        else:
            d = ((C[idx] - c) * N[idx]).sum(1)
            inside_out = (Ar[idx] * (d > 0)).sum() < (Ar[idx] * (d < 0)).sum()
        if inside_out:
            flips += comp
    if flips:
        bmesh.ops.reverse_faces(bm, faces=flips)
    bm.to_mesh(me)
    bm.free()


class Mesh:
    """攒顶点、面、每个顶点的贴图坐标，最后一次建成物体"""

    def __init__(self):
        self.P, self.UV, self.F, self.M = [], [], [], []
        self.n = 0

    def verts(self, P, UV):
        P = np.asarray(P, np.float64).reshape(-1, 3)
        UV = np.asarray(UV, np.float64).reshape(-1, 2)
        base = self.n
        self.P.append(P)
        self.UV.append(UV)
        self.n += len(P)
        return base

    def faces(self, F, mat=0):
        F = [tuple(int(i) for i in f) for f in F]
        self.F += F
        self.M += [mat] * len(F)

    def build(self, name, materials, matrix=None):
        P = np.concatenate(self.P) if self.P else np.zeros((0, 3))
        UV = np.concatenate(self.UV) if self.UV else np.zeros((0, 2))
        if matrix is not None:
            m = np.array(matrix)
            P = P @ m[:3, :3].T + m[:3, 3]
        me = bpy.data.meshes.new(name)
        me.from_pydata(P.tolist(), [], self.F)
        for m in materials:
            me.materials.append(m)
        me.polygons.foreach_set("material_index", np.array(self.M, np.int32))   # 先设材质再清理：清掉坏面后材质号还对得上
        uvl = me.uv_layers.new(name="UVMap")
        vi = np.empty(len(me.loops), np.int64)
        me.loops.foreach_get("vertex_index", vi)
        uvl.data.foreach_set("uv", UV[vi].astype(np.float32).ravel())
        removed = len(me.polygons)
        me.validate(clean_customdata=False)
        removed -= len(me.polygons)
        if removed:
            print(name, "validate removed", removed, "faces")
        flip_inside_out(me)
        me.polygons.foreach_set("use_smooth", np.ones(len(me.polygons), bool))
        ob = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(ob)
        return ob


def ring_faces(base_a, base_b, n, closed=True):
    out = []
    for k in range(n if closed else n - 1):
        k2 = (k + 1) % n
        out.append((base_a + k, base_a + k2, base_b + k2, base_b + k))
    return out


# ———— 轮廓 ————

def extents(mask, a, lo, hi, axis="u"):
    """沿 a（列 u 或行 v）取前景在 [lo, hi) 内的上下（左右）边界"""
    line = mask[lo:hi, int(a)] if axis == "u" else mask[int(a), lo:hi]
    idx = np.nonzero(line)[0]
    if len(idx) == 0:
        return None
    return lo + idx[0], lo + idx[-1] + 1


def soften(x, win, breaks=()):
    """滑动平均，靠近两端和 breaks（下标）时窗口变小（刀尖、柄头、鞘上金属件的台阶不被抹圆）"""
    if win < 1:
        return x
    c = np.concatenate([[0.0], np.cumsum(x)])
    out = x.copy()
    n = len(x)
    br = np.array(sorted(breaks), np.float64)
    for i in range(n):
        w = min(win, i, n - 1 - i)
        if len(br):
            w = min(w, int(np.min(np.abs(br - i))))
        out[i] = (c[i + w + 1] - c[i - w]) / (2 * w + 1)
    return out


def profile(sheet, a0, a1, step, lo, hi, axis="u", mask=None, skip=(), smooth=2, fix_lo=None, fix_hi=None, fit=None, soft=0,
            breaks=()):
    """返回 a、上边界、下边界（像素）。skip 里的区段（例如鞘上的绳结）用两边插值；fix_lo/fix_hi 是函数，强制某条边"""
    m = sheet.fg if mask is None else mask
    A = np.arange(a0, a1 + 1e-6, step, dtype=np.float64)
    lo_a, hi_a, ok = np.zeros(len(A)), np.zeros(len(A)), np.zeros(len(A), bool)
    for i, a in enumerate(A):
        if any(s0 <= a <= s1 for s0, s1 in skip):
            continue
        e = extents(m, min(max(a, 0), (m.shape[1] if axis == "u" else m.shape[0]) - 1), lo, hi, axis)
        if e:
            lo_a[i], hi_a[i], ok[i] = e[0], e[1], True
    if not ok.any():
        raise ValueError("profile: nothing found")
    lo_a = np.interp(A, A[ok], lo_a[ok])
    hi_a = np.interp(A, A[ok], hi_a[ok])
    if smooth:
        k = 2 * smooth + 1
        pad = lambda x: np.pad(x, smooth, mode="edge")
        lo_a = np.array([np.median(pad(lo_a)[i:i + k]) for i in range(len(A))])
        hi_a = np.array([np.median(pad(hi_a)[i:i + k]) for i in range(len(A))])
        ker = np.ones(3) / 3
        lo_a[1:-1] = np.convolve(lo_a, ker, "valid")
        hi_a[1:-1] = np.convolve(hi_a, ker, "valid")
    if fit:  # 长而简单的件（鞘身、杆）：多项式拟合，去掉一像素的台阶
        t = (A - A[0]) / max(A[-1] - A[0], 1e-9)
        lo_a = np.polyval(np.polyfit(t, lo_a, fit), t)
        hi_a = np.polyval(np.polyfit(t, hi_a, fit), t)
    if soft:
        bi = [int(round((b - a0) / step)) for b in breaks]
        lo_a, hi_a = soften(lo_a, soft, bi), soften(hi_a, soft, bi)
    if fix_lo:
        lo_a = np.array([fix_lo(a) for a in A])
    if fix_hi:
        hi_a = np.array([fix_hi(a) for a in A])
    return A, lo_a, hi_a


# ———— 旋转体：握柄、刀铐、鞘、杆、柄头、葫芦 ————

def lathe(mesh, sheet, fr, prof, n=32, aspect=1.0, radial=1.0, xr=None, relief=0.0, mat=0, cap=(True, True), axis="u",
          center=None, rmin=0.0, inset=1.2, proj=None, arc=0.5):
    """prof = (a, lo, hi) 像素。截面是椭圆：Z 方向半径按轮廓，X 方向 = aspect 倍（或固定 xr 米）。
    relief：按设定图亮度高频往外推（米/单位亮度），方向是曲面法线（带坡度）。axis='v' 时沿竖直方向转（穗子头、葫芦）。
    mat 可以是函数 a → 材质号（一根柄上的绳和金属箍不分开建，接缝不会裂）。
    proj(a, P) → (像素 u 数组, 像素 v 数组) 或 None：这一圈改用别处的图（例如剑首正面特写正对着投上去）"""
    A, lo, hi = prof
    Rs = np.array([max((h - l) / 2, rmin) for l, h in zip(lo, hi)]) * (abs(fr.sv) if axis == "u" else abs(fr.su)) * radial
    Ys = np.array([float(fr.Y(a)) if axis == "u" else float(fr.Z(a)) for a in A])
    slope = np.gradient(Rs, Ys) if len(A) > 2 else np.zeros(len(A))
    slope = np.clip(slope, -4, 4)
    th = 2 * math.pi * np.arange(n) / n
    c_, s_ = np.cos(th), np.sin(th)
    rings = []
    for a, l, h in zip(A, lo, hi):
        c = (l + h) / 2 if center is None else center(a)
        r = max((h - l) / 2, rmin)
        # 投影到图上的位置（往里收一点，不采到轮廓边上的亮边）。正投影（sin）在圆柱的上下沿会把轮廓边的几个像素
        # 拉成一大条；arc 按比例混进按角度均分的映射，上下沿不再有一道发白的条
        img_b = c + max(r - inset, 0.0) * ((1 - arc) * s_ + arc * np.arcsin(np.clip(s_, -1, 1)) * 2 / math.pi)
        if axis == "u":
            R = r * abs(fr.sv) * radial
            Rx = (xr(a) if callable(xr) else xr) if xr is not None else R * aspect
            X = -Rx * c_
            Y = np.full(n, float(fr.Y(a)))
            Z = float(fr.Z(c)) + R * s_ * np.sign(fr.sv)
            uu, vv = np.full(n, a), img_b
        else:
            R = r * abs(fr.su) * radial
            Rx = (xr(a) if callable(xr) else xr) if xr is not None else R * aspect
            X = -Rx * c_
            Y = float(fr.Y(c)) + R * s_ * np.sign(fr.su)
            Z = np.full(n, float(fr.Z(a)))
            uu, vv = img_b, np.full(n, a)
        P = np.stack([X, Y, Z], -1)
        if proj is not None:
            pp = proj(a, P)
            if pp is not None:
                uu, vv = pp
        if relief and r > 0.5:
            i_ = len(rings)
            if axis == "u":
                nrm = np.stack([-c_, np.full(n, -slope[i_] * np.sign(fr.su)), s_], -1)
            else:
                nrm = np.stack([-c_, s_, np.full(n, -slope[i_] * np.sign(fr.sv))], -1)
            nrm /= np.linalg.norm(nrm, axis=1, keepdims=True)
            P = P + nrm * (relief * sample(sheet.hp, uu, vv))[:, None]
        rings.append((P, sheet.uv(uu, vv), (a, c)))
    bases = [mesh.verts(P, UV) for P, UV, _ in rings]
    mat_at = mat if callable(mat) else (lambda a: mat)
    for i in range(len(bases) - 1):
        mesh.faces(ring_faces(bases[i], bases[i + 1], n), mat_at((A[i] + A[i + 1]) / 2))
    for end, idx in ((0, 0), (1, -1)):
        if not cap[end]:
            continue
        P, UV, (a, c) = rings[idx]
        ctr = P.mean(0)
        uvc = sheet.uv(a, c) if axis == "u" else sheet.uv(c, a)
        if proj is not None and proj(a, P) is not None:
            uvc = UV.mean(0)
        b = mesh.verts(ctr[None], np.asarray(uvc)[None])
        fs = []
        for k in range(n):
            k2 = (k + 1) % n
            fs.append((bases[idx] + k2, bases[idx] + k, b) if end == 0 else (bases[idx] + k, bases[idx] + k2, b))
        mesh.faces(fs, mat_at(a))
    return rings


# ———— 刀身 ————

def blade(mesh, sheet, fr, prof, kind="jp", thick=(0.007, 0.004), mat=0, edge_mat=None, fuller=None, ridge=0.5, tip_close=True,
          body_win=0, body_to=None):
    """prof = (u, 刀背/上刃, 刃口/下刃)。kind='jp' 日本刀（镐造）；'jian' 双刃（中脊菱形）；'flat' 宽刃平身（偃月刀）。
    fuller=(起点 u, 终点 u)：血槽（只给 jian）。body_to：齿只长到这一列，往后 10 像素过渡回普通刃背"""
    A, top, bot = prof
    body = np.asarray(top, np.float64)
    if body_win:   # 刀背有锯齿：截面线用齿根连成的平滑线（滑动最大值 = 齿根，再平滑），只有最外一圈跟着齿尖
        k = max(int(body_win / max(A[1] - A[0], 1e-9)), 1)
        pad = np.pad(body, k, mode="edge")
        body = np.array([pad[i:i + 2 * k + 1].max() for i in range(len(body))])
        pad = np.pad(body, k, mode="edge")
        body = np.convolve(pad, np.ones(2 * k + 1) / (2 * k + 1), "valid")
        body = np.clip(body, np.asarray(top), np.asarray(top) + 0.6 * (np.asarray(bot) - np.asarray(top)))
        if body_to is not None:
            w = np.clip((np.asarray(A) - body_to) / 10.0, 0, 1)
            body = body + w * (np.asarray(top) - body)
    rings = []
    t0, t1 = thick
    for i, (a, tp, bt) in enumerate(zip(A, top, bot)):
        f = (a - A[0]) / max(A[-1] - A[0], 1e-9)
        w = max(bt - body[i], 0.0)
        wm = w * abs(fr.sv)
        t = min(t0 + (t1 - t0) * f, 0.30 * wm) if wm > 0 else 0.0
        if kind == "jp":
            #           刀背   肩      镐       平地     刃边      刃口
            zf = [0.0, 0.06, 0.28, 0.60, 0.90, 1.0]
            xf = [0.0, 0.34, 0.50, 0.40, 0.13, 0.0]
        elif kind == "flat":
            zf = [0.0, 0.05, 0.30, 0.70, 0.92, 1.0]
            xf = [0.0, 0.40, 0.50, 0.42, 0.12, 0.0]
        else:
            in_fuller = fuller is not None and fuller[0] <= a <= fuller[1]
            if in_fuller:
                zf = [0.0, 0.10, 0.30, 0.42, 0.50, 0.58, 0.70, 0.90, 1.0]
                xf = [0.0, 0.16, 0.44, 0.30, 0.26, 0.30, 0.44, 0.16, 0.0]
            else:
                zf = [0.0, 0.10, 0.30, ridge, 0.70, 0.90, 1.0]
                xf = [0.0, 0.16, 0.40, 0.50, 0.40, 0.16, 0.0]
        rings.append((a, tp, bt, t, zf, xf, body[i]))
    # 不同截面点数（有血槽 / 无血槽）不能直接相连：统一重采样成 2*(K-1) 个点
    K = 9
    zq = np.linspace(0, 1, K)
    out = []
    for a, tp, bt, t, zf, xf, bd in rings:
        xq = np.interp(zq, zf, xf) * t
        vv = bd + zq * (bt - bd)
        vv[0] = tp                                                  # 最外一圈（刀背或齿尖）照轮廓
        ins = min(1.5, 0.15 * (bt - tp))
        vt = vv + ins * (1 - 2 * zq)                                # 贴图往里收一点，不采到轮廓上的亮边和填色
        front = [(-xq[k], vv[k], vt[k]) for k in range(K)]                 # 看的一面（-X）从刀背到刃口
        back = [(xq[k], vv[k], vt[k]) for k in range(K - 2, 0, -1)]        # 背面从刃口回到刀背
        pts = front + back
        X = np.array([p[0] for p in pts])
        V = np.array([p[1] for p in pts])
        Vt = np.array([p[2] for p in pts])
        P = np.stack([X, np.full(len(pts), float(fr.Y(a))), fr.Z(V)], -1)
        out.append((P, sheet.uv(np.full(len(pts), a), Vt)))
    n = 2 * (K - 1)
    bases = [mesh.verts(P, UV) for P, UV in out]
    for i in range(len(bases) - 1):
        mesh.faces(ring_faces(bases[i], bases[i + 1], n), mat)
    P0, UV0 = out[0]
    b = mesh.verts(P0.mean(0)[None], UV0.mean(0)[None])
    mesh.faces([(bases[0] + (k + 1) % n, bases[0] + k, b) for k in range(n)], mat)
    if tip_close:
        P1, UV1 = out[-1]
        b = mesh.verts(P1.mean(0)[None], UV1.mean(0)[None])
        mesh.faces([(bases[-1] + k, bases[-1] + (k + 1) % n, b) for k in range(n)], mat)


# ———— 板件：剑格、刀镡、龙头、绳结（从轮廓鼓起来） ————

def plate(mesh, sheet, box, thick, place, shape="round", edge=3.0, relief=0.0, step=1, mask=None, mat=0, fine=False,
          power=0.5, keep_holes=True, smooth=8, min_h=0.0, relax=2, uv_inset=0.0, wall=0.0):
    """box=(u0, v0, u1, v1) 像素。thick：最厚处的总厚度（米）。
    place(u, v, h) → 顶点坐标，h 是离中面的距离（正负两面各调用一次）。
    shape：round 边上倒圆、中间平（刀镡、剑格）；dome 越往中间越厚（龙头、绳结）"""
    u0, v0, u1, v1 = box
    m = sheet.fg[v0:v1, u0:u1].copy()
    if mask is not None:
        m &= mask[v0:v1, u0:u1]
    if not keep_holes:
        inv = ~m
        # 去掉小孔：从边框灌水，灌不到的背景就是孔
        reach = np.zeros_like(inv)
        reach[0, :], reach[-1, :], reach[:, 0], reach[:, -1] = inv[0, :], inv[-1, :], inv[:, 0], inv[:, -1]
        for _ in range(4000):
            nxt = dilate(reach, 1) & inv
            if (nxt == reach).all():
                break
            reach = nxt
        m |= inv & ~reach
    d = distance(m)
    d = np.where(m, blur(d, 2), 0.0)
    dmax = max(d.max(), 1.0)
    H = thick / 2
    if shape == "round":
        x = np.clip(d / edge, 0, 1)
        hmap = H * (1 - (1 - x) ** 3)        # 边上倒圆，到平面时斜率为零，不留一道折线
    else:
        hmap = H * np.clip(d / dmax, 0, 1) ** power
    hmap = np.maximum(hmap, min_h * (d > 0))
    if relief:
        hp = (sheet.hp_fine if fine else sheet.hp)[v0:v1, u0:u1]
        fade = np.clip((d - 0.5 * edge) / max(0.5 * edge, 2.0), 0, 1)   # 倒圆的边上不加浮雕，侧面轮廓不起毛
        hmap = hmap + relief * hp * fade
    ys = np.arange(0, m.shape[0], step)
    xs = np.arange(0, m.shape[1], step)
    S = m[np.ix_(ys, xs)]
    ny, nx = S.shape
    corners = (S[:-1, :-1], S[:-1, 1:], S[1:, 1:], S[1:, :-1])     # 方格的四个角：左上、右上、右下、左下
    count = sum(c.astype(int) for c in corners)
    qi, qj = np.nonzero(count >= 3)                                 # 缺一个角的方格补成三角形，轮廓是斜边而不是台阶
    if len(qi) == 0:
        return
    offs = ((0, 0), (0, 1), (1, 1), (1, 0))
    vid = -np.ones((ny, nx), np.int64)
    used = np.zeros((ny, nx), bool)
    for i, j in zip(qi, qj):
        for di, dj in offs:
            if S[i + di, j + dj]:
                used[i + di, j + dj] = True
    ui, uj = np.nonzero(used)
    vid[ui, uj] = np.arange(len(ui))
    # 边界：只被一个面用到的边
    from collections import defaultdict
    cnt = defaultdict(int)
    quads = []
    for i, j in zip(qi, qj):
        f = tuple(vid[i + di, j + dj] for di, dj in offs if S[i + di, j + dj])
        quads.append(f)
        for k in range(len(f)):
            p, q = f[k], f[(k + 1) % len(f)]
            cnt[(min(p, q), max(p, q))] += 1
    nb = defaultdict(list)
    for (p, q), k in cnt.items():
        if k == 1:
            nb[p].append(q)
            nb[q].append(p)
    border = np.zeros(len(ui), bool)
    border[list(nb.keys())] = True
    U = (u0 + xs[uj] + 0.5).astype(np.float64)
    V = (v0 + ys[ui] + 0.5).astype(np.float64)
    h = hmap[ys[ui], xs[uj]].astype(np.float64)
    h[border] = 0.0
    # 轮廓去锯齿：只平滑边界点的平面位置
    keys = list(nb.keys())
    for _ in range(smooth):
        U2, V2 = U.copy(), V.copy()
        for p in keys:
            q = nb[p]
            U2[p] = 0.5 * U[p] + 0.5 * np.mean(U[q])
            V2[p] = 0.5 * V[p] + 0.5 * np.mean(V[q])
        U, V = U2, V2
    # 再把靠近轮廓的几圈顶点一起抹平（按方格连接），刀镡外缘不再有像素台阶
    dd = d[ys[ui], xs[uj]]
    near = dd < max(edge, 3) + 2 * step
    ia = np.array([f[k] for f in quads for k in range(len(f))])
    ib = np.array([f[(k + 1) % len(f)] for f in quads for k in range(len(f))])
    for it in range(max(smooth, 2) * 2):
        su, sv, sh, sc = np.zeros(len(U)), np.zeros(len(U)), np.zeros(len(U)), np.zeros(len(U))
        for x, y in ((ia, ib), (ib, ia)):
            np.add.at(su, x, U[y])
            np.add.at(sv, x, V[y])
            np.add.at(sh, x, h[y])
            np.add.at(sc, x, 1.0)
        m2 = near & ~border & (sc > 0)
        if it < smooth:
            U[m2] = 0.5 * U[m2] + 0.5 * su[m2] / sc[m2]
            V[m2] = 0.5 * V[m2] + 0.5 * sv[m2] / sc[m2]
        h[m2] = 0.5 * h[m2] + 0.5 * sh[m2] / sc[m2]   # 边上一圈的厚度也抹平：像素格上距离忽大忽小会出锯齿
        if it < relax:  # 浮雕斜着穿过网格的地方会有锯齿：整片厚度轻轻抹几遍
            m3 = ~border & (sc > 0)
            h[m3] = 0.6 * h[m3] + 0.4 * sh[m3] / sc[m3]
    front = np.array([place(u, v, hh) for u, v, hh in zip(U, V, h)])
    # 侧壁（离轮廓不到 uv_inset 像素）的贴图坐标沿距离场的梯度往里收，不把轮廓线上的杂色拉成条纹
    gy, gx = np.gradient(blur(d, 2))
    pi_ = np.clip(np.round(V - v0).astype(int), 0, m.shape[0] - 1)
    pj_ = np.clip(np.round(U - u0).astype(int), 0, m.shape[1] - 1)
    g = np.stack([gx[pi_, pj_], gy[pi_, pj_]], -1)
    g /= np.maximum(np.linalg.norm(g, axis=1, keepdims=True), 1e-6)
    push = np.maximum(uv_inset - d[pi_, pj_], 0.0)
    uv = sheet.uv(U + g[:, 0] * push, V + g[:, 1] * push)
    base_f = mesh.verts(front, uv)
    inner = np.nonzero(~border)[0]
    back = np.array([place(U[k], V[k], -h[k]) for k in inner]) if len(inner) else np.zeros((0, 3))
    base_b = mesh.verts(back, uv[inner]) if len(inner) else mesh.n
    remap = np.arange(len(U)) + base_f
    remap_b = remap.copy()
    remap_b[inner] = base_b + np.arange(len(inner))
    fq = [tuple(remap[list(q)]) for q in quads]
    bq = [tuple(remap_b[list(q)][::-1]) for q in quads]
    if wall > 0:
        # 侧壁（整个面都离轮廓不到 wall 像素）改用边缘一圈的平均色，不用投影贴图（投影在侧壁上会拉成条纹）
        ring = m & (d > 2) & (d < max(wall, 4) + 4)
        col = np.median(sheet.rgb[v0:v1, u0:u1][ring], 0) if ring.any() else sheet.bg
        su_, sv_ = sheet.swatch(col)
        isw = dd < wall
        wf = np.array([all(isw[list(q)]) for q in quads])
        P_all = np.concatenate([front, back]) if len(back) else front
        for faces_, is_back in ((fq, False), (bq, True)):
            sel = [i for i in range(len(faces_)) if wf[i]]
            if not sel:
                continue
            vs = sorted({v for i in sel for v in faces_[i]})
            newid = {v: mesh.n + k for k, v in enumerate(vs)}
            mesh.verts(P_all[np.array(vs) - base_f], np.tile(sheet.uv(su_, sv_), (len(vs), 1)))
            for i in sel:
                faces_[i] = tuple(newid[v] for v in faces_[i])
    mesh.faces(fq, mat)
    mesh.faces(bq, mat)


def side_place(fr, x0=0.0):
    """侧视板件：h 往 -X（看的一面）为正"""
    return lambda u, v, h: (x0 - h, float(fr.Y(u)), float(fr.Z(v)))


def face_place(uc, vc, s, y0, flip_v=False, x_sign=1.0):
    """正对刀身方向看的板件（刀镡、太极剑格）：u→X，v→Z，h 沿 Y。
    特写的上方是刀背一侧（-Z），从刀尖往柄看和设定图一样"""
    return lambda u, v, h: (x_sign * (u - uc) * s, y0 + h, (-(v - vc) if flip_v else (v - vc)) * s)


def affine_place(origin, uc, vc, eu, ev, eh):
    """任意朝向的板件：P = origin + (u-uc)·eu + (v-vc)·ev + h·eh（eu、ev 是每像素的米向量，eh 是单位向量）"""
    o, eu, ev, eh = (np.asarray(x, np.float64) for x in (origin, eu, ev, eh))
    return lambda u, v, h: tuple(o + (u - uc) * eu + (v - vc) * ev + h * eh)


def front_proj(uc, vc, k, zc=0.0, x_sign=1.0):
    """lathe 的 proj：把正面特写（圆心 uc, vc，每像素 k 米）正对着投到这一圈"""
    return lambda a, P: (uc + x_sign * P[:, 0] / k, vc + (P[:, 2] - zc) / k)


def torus(mesh, sheet, fr, cu, cv, R, r, axis="x", mat=0, n=40, m=12, x0=0.0, proj=None):
    """圆环（剑首挂环、太刀的足金物环）。cu, cv 是侧视里的圆心像素；R、r 米。axis='x' 环在侧视里看是圆，'y' 看是一条竖杠。
    proj(A, B) → (像素 u, 像素 v)：A 绕环一圈、B 绕管子一圈的角度。不给就按侧视正投影"""
    a = 2 * math.pi * np.arange(n) / n
    b = 2 * math.pi * np.arange(m) / m
    A, B = np.meshgrid(a, b, indexing="ij")
    ring = R + r * np.cos(B)
    c = np.array([x0, float(fr.Y(cu)), float(fr.Z(cv))])
    if axis == "x":
        P = np.stack([r * np.sin(B), ring * np.cos(A), ring * np.sin(A)], -1)
    elif axis == "y":
        P = np.stack([ring * np.cos(A), r * np.sin(B), ring * np.sin(A)], -1)
    else:  # z：环绕竖直方向（葫芦腰上的绳）
        P = np.stack([ring * np.cos(A), ring * np.sin(A), r * np.sin(B)], -1)
    P = (P + c).reshape(-1, 3)
    pu, pv = proj(A.ravel(), B.ravel()) if proj else (fr.u(P[:, 1]), fr.v(P[:, 2]))
    base = mesh.verts(P, sheet.uv(pu, pv))
    F = []
    for i in range(n):
        for j in range(m):
            i2, j2 = (i + 1) % n, (j + 1) % m
            F.append((base + i * m + j, base + i2 * m + j, base + i2 * m + j2, base + i * m + j2))
    mesh.faces(F, mat)


# ———— 穗子：一束细绳 ————

def strands(mesh, sheet, fr, box, n=40, r=0.0006, depth=0.8, mat=0, seed=7, mask=None, sides=5, step=2, x0=0.0):
    """box 内的前景按行取左右边界，n 根细绳从上垂到下，排成圆的一束"""
    u0, v0, u1, v1 = box
    m = sheet.fg if mask is None else (sheet.fg & mask)
    rows = []
    for v in range(v0, v1, step):
        e = extents(m, v, u0, u1, axis="v")
        if e:
            rows.append((v + 0.5, e[0], e[1]))
    if len(rows) < 2:
        return
    rng = np.random.default_rng(seed)
    th = 2 * math.pi * np.arange(sides) / sides
    for i in range(n):
        f = rng.uniform(0.04, 0.96)
        g = rng.uniform(-1, 1)
        end = rng.uniform(0.92, 1.0)
        pts, uvs = [], []
        last = int(len(rows) * end)
        for v, l, rr in rows[:max(last, 2)]:
            u = l + f * (rr - l)
            half = (rr - l) / 2 * abs(fr.su)
            x = x0 - g * half * depth * math.sqrt(max(0.0, 1 - (2 * f - 1) ** 2))
            pts.append((x, float(fr.Y(u)), float(fr.Z(v))))
            uvs.append((u, v))
        pts = np.array(pts)
        bases = []
        for k, (p, (u, v)) in enumerate(zip(pts, uvs)):
            t = k / max(len(pts) - 1, 1)
            rad = r * (1.0 - 0.5 * t)
            P = np.stack([p[0] + rad * np.cos(th), np.full(sides, p[1]) + rad * np.sin(th), np.full(sides, p[2])], -1)
            bases.append(mesh.verts(P, sheet.uv(np.full(sides, u), np.full(sides, v))))
        for a, b in zip(bases[:-1], bases[1:]):
            mesh.faces(ring_faces(a, b, sides), mat)


# ———— 材质、合并、导出、渲染 ————

def material(name, image, metallic=0.0, roughness=0.5, tint=None):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = image
    tex.interpolation = "Linear"
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    if metallic < 0.2 and roughness >= 0.7:   # 绳、布、穗子：高光压低，不然黑绳在灯下发白
        for key in ("Specular IOR Level", "Specular"):
            if key in bsdf.inputs:
                bsdf.inputs[key].default_value = 0.12
                break
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return m


def finish(ob, angle=40):
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.mesh.remove_doubles(threshold=1e-6)
    bpy.ops.object.mode_set(mode="OBJECT")
    bpy.ops.object.shade_smooth_by_angle(angle=math.radians(angle))
    return ob


def game_copy(ob, faces):
    """游戏用：复制一份减面到 faces 个三角面左右"""
    cp = ob.copy()
    cp.data = ob.data.copy()
    cp.name = ob.name + "_game"
    bpy.context.scene.collection.objects.link(cp)
    tris = sum(len(p.vertices) - 2 for p in cp.data.polygons)
    if tris > faces:
        mod = cp.modifiers.new("decimate", "DECIMATE")
        mod.ratio = faces / tris
        mod.use_collapse_triangulate = True
        bpy.ops.object.select_all(action="DESELECT")
        cp.select_set(True)
        bpy.context.view_layer.objects.active = cp
        bpy.ops.object.modifier_apply(modifier=mod.name)
    if cp.data.validate(verbose=False, clean_customdata=False):
        print(cp.name, "game copy had invalid geometry, cleaned")
    return cp


def export_glb(ob, path):
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    keep = ob.name
    ob.name = os.path.splitext(os.path.basename(path))[0]
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", use_selection=True, export_image_format="JPEG",
                              export_jpeg_quality=92, export_apply=True)
    ob.name = keep
    # Blender 写的 JPEG Godot 解不开，用系统 python3 的 PIL 重新编码（见 glb贴图转码.py）
    py = shutil.which("python3") or "/opt/homebrew/bin/python3"
    subprocess.run([py, os.path.join(os.path.dirname(os.path.abspath(__file__)), "glb贴图转码.py"), path], check=True)


def tris(ob):
    return sum(len(p.vertices) - 2 for p in ob.data.polygons)
