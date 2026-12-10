"""把正式四视图、素体四视图整理成 Tripo 输入：近白底改纯白，脚底对齐 y=1450，躯干中线对齐 x=512。
躯干中线取头顶往下第 2–4 个头（y 519–829）前景像素的中位 x。"""
from pathlib import Path
from PIL import Image
import numpy as np
root = Path(__file__).parent
SOLE, CX = 1450, 512
for s in ('正式四视图', '素体四视图'):
    for v in ('1_前', '2_左侧', '3_右侧', '4_后'):
        p = root / s / f'{v}.png'
        a = np.asarray(Image.open(p).convert('RGB')).copy()
        white = a.min(2) > 240
        a[white] = 255
        fg = ~white
        rows = np.where(fg.sum(1) > 6)[0]
        sole = rows[-1]
        cx = int(np.median(np.where(fg[519:829])[1]))
        dy, dx = SOLE - sole, CX - cx
        out = Image.new('RGB', (1024, 1536), 'white')
        out.paste(Image.fromarray(a), (dx, dy))
        out.save(p)
        o = np.asarray(out); f2 = o.min(2) <= 240; r2 = np.where(f2.sum(1) > 6)[0]
        print(f'{s}/{v}: 移动 dx={dx:+d} dy={dy:+d}，现在发髻尖 y={r2[0]} 脚底 y={r2[-1]}')
