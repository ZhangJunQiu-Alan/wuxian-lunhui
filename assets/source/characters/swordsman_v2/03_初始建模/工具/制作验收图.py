"""第 03 步验收网页的图 → docs/剑士人物重做/验收/media/s3/。
用到：上传Tripo用的图/、检查/套_候选1、检查/套_候选2、检查/整套、02_标准人体 的渲染、庭院截图。"""
import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
S3 = Path(__file__).resolve().parents[1]; SW = S3.parent
OUT = SW.parents[3] / 'docs/剑士人物重做/验收/media/s3'; OUT.mkdir(parents=True, exist_ok=True)
F = ImageFont.truetype('/System/Library/Fonts/Hiragino Sans GB.ttc', 26)
FS = ImageFont.truetype('/System/Library/Fonts/Hiragino Sans GB.ttc', 20)
VIEWS = ['1_前', '2_左侧', '3_右侧', '4_后']
VN = {'1_前': '正面', '2_左侧': '左侧', '3_右侧': '右侧', '4_后': '背面'}
PIECES = ['身_外衣', '腿_袴', '脚_绑腿草鞋', '头_头发']
PN = {'身_外衣': '身（外衣、毛领、内衣、腰带）', '腿_袴': '袴', '脚_绑腿草鞋': '绑腿草鞋', '头_头发': '头像（头发）'}
SETS = {'候选1': S3 / '检查/套_候选1', '候选2': S3 / '检查/套_候选2'}


def save(im, name):
    im.convert('RGB').save(OUT / f'{name}.webp', quality=88)


def grid(rows, labels, col_labels, tw, th, pad=40, left=120):
    W = left + tw * len(col_labels); H = pad + th * len(rows)
    im = Image.new('RGB', (W, H), 'white'); d = ImageDraw.Draw(im)
    for j, c in enumerate(col_labels):
        d.text((left + j * tw + 10, 8), c, fill='black', font=F)
    for i, (row, lab) in enumerate(zip(rows, labels)):
        d.text((8, pad + i * th + th // 2 - 14), lab, fill='black', font=F)
        for j, t in enumerate(row):
            if t is not None:
                im.paste(t.convert('RGB').resize((tw, th), Image.LANCZOS), (left + j * tw, pad + i * th))
    return im


# 1. 输入图
rows = [[Image.open(S3 / '上传Tripo用的图' / p / f'{v}.png') for v in VIEWS] for p in PIECES]
im = Image.new('RGB', (120 + 4 * 240, 40 + 300 + 300 + 240 + 240), 'white'); d = ImageDraw.Draw(im); y = 40
for j, v in enumerate(VIEWS):
    d.text((120 + j * 240 + 10, 8), VN[v], fill='black', font=F)
for p, row in zip(PIECES, rows):
    h = 300 if row[0].height > row[0].width else 240
    d.text((8, y + h // 2 - 14), p.split('_')[1], fill='black', font=F)
    for j, t in enumerate(row):
        t = t.convert('RGB'); t = t.resize((240 if h == 240 else 200, h), Image.LANCZOS)
        im.paste(t, (120 + j * 240 + (240 - t.width) // 2, y))
    y += h
save(im, '输入图')

# 2. 每件：输入 / 候选1 / 候选2 / 两个叠图
stats = {c: json.load(open(s / '统计.json', encoding='utf-8')) for c, s in SETS.items()}
for p in PIECES:
    sq = p in ('脚_绑腿草鞋', '头_头发')
    tw, th = (240, 240) if sq else (200, 300)
    rows = [[Image.open(S3 / '上传Tripo用的图' / p / f'{v}.png') for v in VIEWS]]
    for c, s in SETS.items():
        rows.append([Image.open(s / f'对比_{p}' / f'{v}_渲染.png') for v in VIEWS])
    for c, s in SETS.items():
        rows.append([Image.open(s / f'对比_{p}' / f'{v}_叠图.png') for v in VIEWS])
    labs = ['输入图', '候选 1', '候选 2', '候选 1 叠图', '候选 2 叠图']
    save(grid(rows, labs, [VN[v] for v in VIEWS], tw, th, left=150), f'件_{p}')

# 3. 穿戴对比：套候选1 / 套候选2 / 整套对照
shots = ['斜前方', '1_前', '2_左侧', '4_后', '斜后方']
cols = {'套候选 1': SETS['候选1'], '套候选 2': SETS['候选2'], '整套对照': S3 / '检查/整套'}
rows = []
for lab, s in cols.items():
    rows.append([Image.open(s / '穿戴' / f'{x}.png').crop((112, 40, 912, 1480)) for x in shots])
save(grid(rows, list(cols), ['斜前方', '正面', '左侧', '背面', '斜后方'], 250, 450, left=220), '穿戴对比')

# 4. 头发：第 02 步素体 vs 新头像
old = SW / '02_标准人体/检查/候选1'
pairs = [('第 02 步素体', Image.open(old / '四分之三.png'), Image.open(old / '模板_2_左侧.png'), Image.open(old / '模板_1_前.png'))]
for c, s in SETS.items():
    pairs.append((f'新头像 {c}', Image.open(s / '穿戴/斜前方.png'), Image.open(s / '穿戴/2_左侧.png'), Image.open(s / '穿戴/1_前.png')))
rows = [[a.crop((280, 20, 720, 460)), b.crop((300, 20, 740, 460)), f.crop((292, 20, 732, 460))] for _, a, b, f in pairs]
save(grid(rows, [x[0] for x in pairs], ['斜前方', '左侧', '正面'], 400, 400, left=200), '头发对比')

# 5. 游戏镜头：素体（A 中靛）/ 套候选1 / 套候选2 / 整套，放进庭院截图（K 同第 02 步：旧剑士 93→94 px）
K = 94 / 93
base_img = Image.open(SW / '01_换装设计/参考/庭院实机截图.png').convert('RGBA')
scene = base_img.copy()
figs = [SW / '02_标准人体/底色方案/游戏镜头_A_中靛.png', SETS['候选1'] / '穿戴/游戏镜头.png',
        SETS['候选2'] / '穿戴/游戏镜头.png', S3 / '检查/整套/穿戴/游戏镜头.png']
for j, f in enumerate(figs):
    r = Image.open(f).convert('RGBA'); r = r.crop(r.getbbox())
    r = r.resize((round(r.width * K), round(r.height * K)), Image.LANCZOS)
    scene.alpha_composite(r, (240 + j * 85, 477 - r.height))
scene = scene.convert('RGB')
c = scene.crop((210, 330, 690, 500))
save(c.resize((c.width * 3, c.height * 3), Image.NEAREST), '游戏镜头_放大3倍')
save(c.resize((round(c.width * 1.5), round(c.height * 1.5)), Image.LANCZOS), '游戏镜头_1080p原大')
print('OK', sorted(x.name for x in OUT.iterdir()))
