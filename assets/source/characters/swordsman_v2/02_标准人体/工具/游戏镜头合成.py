"""把「游戏镜头并排.png」（候选…+旧剑士，同一台游戏镜头渲染）放进庭院实机截图。
缩放 K 让渲染里的旧剑士和截图里的旧剑士（约 94 px 高）一样高；Blender 用普通光照，不是游戏里的墨意着色器。"""
from pathlib import Path
from PIL import Image
import numpy as np
root = Path(__file__).parents[1]; d = root / '检查'
r = Image.open(d / '游戏镜头并排.png').convert('RGBA')
a = np.asarray(r)[..., 3] > 20
cols = np.where(a.any(0))[0]
gaps = np.where(np.diff(cols) > 3)[0]
old = (cols[gaps[-1] + 1], cols[-1])
ys = np.where(a[:, old[0]:old[1] + 1].any(1))[0]
old_h = ys[-1] - ys[0]
K = 94 / old_h
print('旧剑士渲染高', old_h, 'K', round(K, 3))
bb = r.getbbox(); r = r.crop(bb)
r = r.resize((round(r.width * K), round(r.height * K)), Image.LANCZOS)
base = Image.open(root.parent / '01_换装设计/参考/庭院实机截图.png').convert('RGBA')
scene = base.copy()
x0, y0 = 250, 477 - r.height   # 放在石板路左段，脚底约在 y=477
scene.alpha_composite(r, (x0, y0))
scene = scene.convert('RGB'); scene.save(d / '游戏镜头_庭院.png')
box = (x0 - 30, y0 - 30, 700, 500)
c = scene.crop(box)
c.resize((c.width * 3, c.height * 3), Image.NEAREST).save(d / '游戏镜头_放大3倍.png')
c.resize((round(c.width * 1.5), round(c.height * 1.5)), Image.LANCZOS).save(d / '游戏镜头_1080p原大.png')
