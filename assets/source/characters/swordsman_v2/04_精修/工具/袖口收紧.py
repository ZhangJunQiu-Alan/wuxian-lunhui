"""穿外衣时，手腕和衬衫袖口往外衣袖口小筒的轴心收，不穿出筒壁（手臂对袖口.py 摆手时、组装.py 做形态键时共用）。
衬衫袖口比筒的内径（约 5.7 cm，不是正圆，有的方向只有 4.8 cm）粗，又斜着进筒。筒里那一段（筒口往里 7 cm 到筒口往外 3 mm，
两头各有 2 cm / 1.7 cm 渐变；离筒轴 7 cm 以外不动）的顶点，沿它所在的方向从筒轴往外打射线量到内壁的距离，超过这个距离 70%
的部分往轴心收，最多收到内壁往里 2 mm（软收：tanh），像袖口收紧。筒口往外 3 mm 还全收，免得手背擦到筒口的边。
tube: dict(c=轴心, a=轴向(朝筒口), mouth=筒口在轴上的位置, rin=平均内半径)，世界坐标；bvh: 外衣（同一坐标）的 BVHTree。"""
import numpy as np
from mathutils import Vector


def squeeze(X, tube, bvh):
    tc, ta, tm, rin = np.asarray(tube['c'], float), np.asarray(tube['a'], float), float(tube['mouth']), float(tube['rin'])
    R = X - tc; t = R @ ta; Rp = R - np.outer(t, ta); r = np.linalg.norm(Rp, axis=1)
    s1 = np.clip((t - (tm - 0.09)) / 0.02, 0, 1); s2 = np.clip((tm + 0.02 - t) / 0.017, 0, 1)
    s3 = np.clip((rin + 0.045 - r) / 0.01, 0, 1)
    w = (s1 * s1 * (3 - 2 * s1)) * (s2 * s2 * (3 - 2 * s2)) * s3
    rw = np.full(len(X), rin)
    for i in np.nonzero((w > 0) & (r > 1e-6))[0]:
        h = bvh.ray_cast(Vector(tc + t[i] * ta), Vector(Rp[i] / r[i]), 0.06)
        if h[0] is not None:
            rw[i] = min(max(h[3], 0.012), 0.045)
    rmax = rw - 0.002; k = 0.7 * rmax
    rn = np.where(r > k, k + (rmax - k) * np.tanh((r - k) / (rmax - k)), r)
    sc = np.where(r > 1e-9, rn / np.maximum(r, 1e-9), 1.0); sc = 1 + w * (sc - 1)
    return tc + np.outer(t, ta) + Rp * sc[:, None]
