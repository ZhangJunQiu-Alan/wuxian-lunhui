"""把正式四视图·前和素体·前缩到游戏大小，放进庭院实机截图（1280×720），旁边是现在的剑士。
缩放：头顶到脚底（不算发髻，模板 y 209–1450，1241 px）缩到 93 px，和第 0 步的合成一致（1080p 下约 140 px）。
注意：这是正面图，游戏里是斜俯视，只能看大色块和剪影认不认得出。"""
from pathlib import Path
from PIL import Image, ImageFilter
import numpy as np
root = Path(__file__).parent
base = Image.open(root.parent / '01_换装设计/参考/庭院实机截图.png').convert('RGBA')
K = 93 / 1241

def cutout(p):
    im = Image.open(p).convert('RGBA'); a = np.asarray(im).copy()
    white = a[..., :3].min(2) > 240
    a[..., 3] = np.where(white, 0, 255)
    im = Image.fromarray(a)
    w, h = im.size
    return im.resize((round(w * K), round(h * K)), Image.LANCZOS)

def place(scene, fig, cx, feet):
    # 画面里脚底在 y=1450，中线 x=512
    x = round(cx - 512 * K); y = round(feet - 1450 * K)
    scene.alpha_composite(fig, (x, y))

scene = base.copy()
place(scene, cutout(root / '正式四视图/1_前.png'), 505, 477)
place(scene, cutout(root / '素体四视图/1_前.png'), 440, 470)
scene = scene.convert('RGB')
scene.save(root / '游戏尺寸_庭院.png')
box = (380, 330, 700, 500)
crop = scene.crop(box)
crop.resize((crop.width * 3, crop.height * 3), Image.NEAREST).save(root / '游戏尺寸_放大3倍.png')
crop.resize((round(crop.width * 1.5), round(crop.height * 1.5)), Image.LANCZOS).save(root / '游戏尺寸_1080p原大.png')
print('ok')
