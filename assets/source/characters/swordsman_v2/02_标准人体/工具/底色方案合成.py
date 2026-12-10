"""底色方案：斜前方四张并排；游戏镜头四个并排放进庭院截图（K 同第 02 步，旧剑士 93→94 px）。"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
root = Path(__file__).parents[1]; d = root / '底色方案'
names = ['原色', 'A_中靛', 'B_缥色', 'C_蓝鼠']
font = ImageFont.truetype('/System/Library/Fonts/Hiragino Sans GB.ttc', 40)
ims = [Image.open(d / f'斜前方_{n}.png').convert('RGB') for n in names]
ims = [i.crop((180, 60, 844, 1500)) for i in ims]
sheet = Image.new('RGB', (sum(i.width for i in ims), ims[0].height + 70), 'white'); x = 0
dr = ImageDraw.Draw(sheet)
for n, i in zip(names, ims):
    sheet.paste(i, (x, 70)); dr.text((x + 20, 10), n.replace('_', ' '), fill='black', font=font); x += i.width
sheet.save(d / '斜前方对比.png')
K = 94 / 93
base = Image.open(root.parent / '01_换装设计/参考/庭院实机截图.png').convert('RGBA')
scene = base.copy()
for j, n in enumerate(names):
    r = Image.open(d / f'游戏镜头_{n}.png').convert('RGBA'); r = r.crop(r.getbbox())
    r = r.resize((round(r.width * K), round(r.height * K)), Image.LANCZOS)
    scene.alpha_composite(r, (250 + j * 75, 477 - r.height))
scene = scene.convert('RGB')
c = scene.crop((220, 330, 600, 500))
c.resize((c.width * 3, c.height * 3), Image.NEAREST).save(d / '游戏镜头_放大3倍.png')
c.resize((round(c.width * 1.5), round(c.height * 1.5)), Image.LANCZOS).save(d / '游戏镜头_1080p原大.png')
print(r.size)
