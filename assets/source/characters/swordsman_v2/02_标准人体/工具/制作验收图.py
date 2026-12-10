"""第 02 步验收网页的图，输出到 docs/剑士人物重做/验收/media/s2/。"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import numpy as np
root = Path(__file__).parents[1]; d = root / '检查'
out = root.parents[4] / 'docs/剑士人物重做/验收/media/s2'; out.mkdir(parents=True, exist_ok=True)
F = ImageFont.truetype('/System/Library/Fonts/Hiragino Sans GB.ttc', 28)
def label(im, text):
    c = Image.new('RGB', (im.width, im.height + 44), 'white'); c.paste(im, (0, 44))
    ImageDraw.Draw(c).text((im.width // 2, 22), text, font=F, fill=(30, 30, 40), anchor='mm'); return c
def hstack(ims, gap=16):
    s = Image.new('RGB', (sum(i.width for i in ims) + gap * (len(ims) - 1), max(i.height for i in ims)), 'white'); x = 0
    for i in ims: s.paste(i, (x, 0)); x += i.width + gap
    return s
def vstack(ims, gap=16):
    s = Image.new('RGB', (max(i.width for i in ims), sum(i.height for i in ims) + gap * (len(ims) - 1)), 'white'); y = 0
    for i in ims: s.paste(i, (0, y)); y += i.height + gap
    return s
inp = root.parent / '01_美术规范/素体四视图/1_前.png'
def head(p): return Image.open(p).convert('RGB').crop((392, 60, 632, 420)).resize((360, 540), Image.LANCZOS)
# 1 候选对比：输入 / 候选1 / 候选2，平光正面 + ¾ + 头部
rows = []
for name, front, q in (('输入图', inp, None), ('候选 1', d / '候选1/底色_前.png', d / '候选1/四分之三.png'), ('候选 2', d / '候选2/底色_前.png', d / '候选2/四分之三.png')):
    f = Image.open(front).convert('RGB').resize((360, 540), Image.LANCZOS)
    parts = [label(f, f'{name} · 正面'), label(head(front), f'{name} · 头部')]
    if q: parts.insert(1, label(Image.open(q).convert('RGB').resize((360, 540), Image.LANCZOS), f'{name} · 斜前方'))
    else: parts.insert(1, label(Image.new('RGB', (360, 540), 'white'), ''))
    rows.append(hstack(parts))
vstack(rows, 30).save(out / '候选对比.webp', quality=90)
# 2 原始 vs 四边面：头部贴图
hs = [label(head(d / f'{n}/底色_前.png'), t) for n, t in (('候选1', '候选 1 原始'), ('候选1_四边面', '候选 1 四边面'), ('候选2', '候选 2 原始'), ('候选2_四边面', '候选 2 四边面'))]
hstack(hs).save(out / '原始与四边面.webp', quality=90)
# 3 剪影对比
for n in ('候选1', '候选2'):
    Image.open(d / n / '对比.png').convert('RGB').save(out / f'剪影_{n}.webp', quality=90)
# 4 手脚
tiles = []
for n, t in (('候选1', '候选 1'), ('候选2', '候选 2')):
    a = Image.open(d / n / '底色_前.png').convert('RGB')
    tiles.append(label(a.crop((850, 631, 1024, 791)).resize((348, 320), Image.LANCZOS), f'{t} · 左手'))
    tiles.append(label(a.crop((330, 1330, 700, 1460)).resize((740, 260), Image.LANCZOS), f'{t} · 脚'))
hstack(tiles).save(out / '手和脚.webp', quality=90)
for n in ('游戏镜头_放大3倍', '游戏镜头_1080p原大'):
    Image.open(d / f'{n}.png').convert('RGB').save(out / f'{n}.webp', quality=92)
print(sorted(p.name for p in out.iterdir()))
