"""素体内衬（深靛蓝）改色：按色相+饱和度做软蒙版，保留明暗起伏，整体换成目标色。
用法: python3 内衬改色.py <basecolor.jpg> <输出目录>
输出 <方案>.png（4096 贴图）和 蒙版.png。"""
import sys
from pathlib import Path
import numpy as np
from PIL import Image
OPTIONS = {  # 方案名: 目标平均色
    '原色': None,
    'A_中靛': '#46557E',
    'B_缥色': '#3E6A9A',
    'C_蓝鼠': '#5F7489',
}
src, out = Path(sys.argv[1]), Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True)
a = np.asarray(Image.open(src).convert('RGB')).astype(np.float32) / 255
mx, mn = a.max(2), a.min(2); d = np.maximum(mx - mn, 1e-6)
r, g, b = a[..., 0], a[..., 1], a[..., 2]
h = np.where(mx == r, ((g - b) / d) % 6, np.where(mx == g, (b - r) / d + 2, (r - g) / d + 4)) * 60
s = np.where(mx > 0, (mx - mn) / np.maximum(mx, 1e-6), 0)
def ramp(x, lo, hi): return np.clip((x - lo) / (hi - lo), 0, 1)
m = ramp(s, 0.10, 0.18) * np.clip(1 - np.abs(h - 235) / 45, 0, 1) * 2 * (1 - ramp(mx, 0.45, 0.6))
m = np.clip(m, 0, 1)
v_med = float(np.median(mx[m > 0.9]))
Image.fromarray((m * 255).astype(np.uint8)).save(out / '蒙版.png')
for name, hexc in OPTIONS.items():
    if hexc is None:
        Image.fromarray((a * 255).astype(np.uint8)).save(out / f'{name}.png'); continue
    t = np.array([int(hexc[i:i + 2], 16) for i in (1, 3, 5)], np.float32) / 255
    ratio = np.clip(mx / v_med, 0.4, 1.8)[..., None]
    new = np.clip(t * ratio, 0, 1)
    res = a * (1 - m[..., None]) + new * m[..., None]
    Image.fromarray((res * 255 + 0.5).astype(np.uint8)).save(out / f'{name}.png')
print('v_med', v_med, 'mask>0.5', float((m > 0.5).mean()))
