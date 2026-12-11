"""第 04 步验收网页的图 → docs/剑士人物重做/验收/media/s4/。
用到：检查/验收渲染（验收渲染.py 出的对比、布线、接缝、UV、贴图）、检查/整套（整套渲染.py）、第 03 步套候选 1、庭院截图。"""
import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
S4 = Path(__file__).resolve().parents[1]; SW = S4.parent
OUT = SW.parents[3] / 'docs/剑士人物重做/验收/media/s4'; OUT.mkdir(parents=True, exist_ok=True)
R = S4 / '检查/验收渲染'
F = ImageFont.truetype('/System/Library/Fonts/Hiragino Sans GB.ttc', 26)
VIEWS = ['正', '左', '后', '右']
VN = {'正': '正面', '左': '左侧', '后': '背面', '右': '右侧'}
PIECES = ['身_外衣', '腿_袴', '脚_绑腿草鞋', '头_头发', '素体']


def save(im, name):
    im.convert('RGB').save(OUT / f'{name}.webp', quality=88)


def grid(rows, labels, col_labels, tw, th, pad=40, left=150):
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


# 1. 每件：第 03 步 / 第 04 步 / 布线 / 接缝
for p in PIECES:
    rows = [[Image.open(R / f'对比_{p}_03_{v}.png') for v in VIEWS],
            [Image.open(R / f'对比_{p}_04_{v}.png') for v in VIEWS],
            [Image.open(R / f'布线_{p}_{v}.png') for v in VIEWS],
            [Image.open(R / f'接缝_{p}_{v}.png') for v in VIEWS]]
    save(grid(rows, ['第 03 步', '第 04 步', '布线', 'UV 接缝'], [VN[v] for v in VIEWS], 380, 380), f'件_{p}')

# 2. UV 布局叠在贴图上
for p in PIECES:
    tex = Image.open(R / f'贴图_{p}.png').convert('RGB').resize((1024, 1024), Image.LANCZOS)
    ov = Image.new('RGBA', tex.size, (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
    for poly in json.load(open(R / f'UV_{p}.json')):
        d.polygon([(u * 1024, (1 - v) * 1024) for u, v in poly], outline=(255, 255, 255, 110))
    im = tex.convert('RGBA'); im.alpha_composite(ov); save(im, f'UV_{p}')

# 3. 整套：六个方向
shots = ['斜前方', '1_前', '2_左侧', '3_右侧', '4_后', '斜后方']
names = ['斜前方', '正面', '左侧', '右侧', '背面', '斜后方']
old = SW / '03_初始建模/检查/套_候选1/穿戴'
rows = [[Image.open(old / f'{x}.png').crop((112, 40, 912, 1480)) for x in shots],
        [Image.open(S4 / '检查/整套' / f'{x}.png').crop((112, 40, 912, 1480)) for x in shots]]
save(grid(rows, ['第 03 步', '第 04 步'], names, 250, 450), '整套')

# 4. 游戏镜头：第 03 步套候选 1 / 第 04 步，放进庭院截图（K 同第 03 步）
K = 94 / 93
scene = Image.open(SW / '01_换装设计/参考/庭院实机截图.png').convert('RGBA')
for j, f in enumerate([old / '游戏镜头.png', S4 / '检查/整套/游戏镜头.png']):
    r = Image.open(f).convert('RGBA'); r = r.crop(r.getbbox())
    r = r.resize((round(r.width * K), round(r.height * K)), Image.LANCZOS)
    scene.alpha_composite(r, (280 + j * 95, 477 - r.height))
scene = scene.convert('RGB')
c = scene.crop((210, 330, 690, 500))
save(c.resize((c.width * 3, c.height * 3), Image.NEAREST), '游戏镜头_放大3倍')
save(c.resize((round(c.width * 1.5), round(c.height * 1.5)), Image.LANCZOS), '游戏镜头_1080p原大')
print('OK', sorted(x.name for x in OUT.iterdir()))

# 5. 外衣后领：第 03 步补洞后 / 第 04 步高面数加起伏 / 第 04 步成品（平光）
D = S4 / '检查/后领'
rows = [[Image.open(D / f'后领_{k}_{v}.png').crop((0, 150, 700, 600)) for k in range(3)] for v in ('后上', '正上')]
save(grid(rows, ['后上方', '正上方'], ['第 03 步（补洞后）', '第 04 步 高面数加起伏', '第 04 步 成品'], 560, 360, left=130), '外衣后领')
print('OK 后领')

# 6. 重展 UV 的两件：Tripo 原 UV / 新 UV 的接缝
D = S4 / '检查/接缝对比'
for p, lab in (('头', '头像'), ('素体', '素体')):
    rows = [[Image.open(D / f'{p}_{k}_{v}.png') for v in ('正', '左', '后')] for k in range(2)]
    save(grid(rows, ['Tripo 原 UV', '新 UV'], ['正面', '左侧', '背面'], 420, 420, left=190), f'接缝对比_{lab}')
print('OK 接缝对比')

# 7. 肤色：原色（各件烘焙出来的样子）/ 统一成头像色 / 统一成素体色（检查/肤色对比，肤色对比.py 出图）
D = S4 / '检查/肤色对比'
if D.exists():
    rows = [[Image.open(D / f'{k}_{v}.png') for k in ('原色', '头像色', '素体色')] for v in ('脸', '手', '脚')]
    save(grid(rows, ['脸', '左手', '脚'], ['原色（没统一）', '统一成头像色', '统一成素体色'], 400, 400, left=90), '肤色对比')
    print('OK 肤色对比')

# 8. 手和外衣袖口（袖口特写.py 出图）
D = S4 / '检查/袖口'
if D.exists():
    V5 = ['后', '外', '前', '前近', '上近']
    rows = [[Image.open(D / f'袖口_{s}_{v}.png') for v in V5] for s in ('R', 'L')]
    save(grid(rows, ['右手', '左手'], ['背面', '外侧', '正面', '正面（近）', '上方（近）'], 340, 340, left=110), '袖口特写')
    print('OK 袖口特写')

# 9. 外衣两个袖口：改前 / 改后（袖口改前改后.py 出图；改前是删后袖口之前的成品）
if (D / '改前改后_改后_L_整套背面.png').exists():
    V4 = ['背面', '背面偏下', '正下方', '整套背面']
    rows = [[Image.open(D / f'改前改后_{k}_{s}_{v}.png') for v in V4] for s in ('R', 'L') for k in ('改前', '改后')]
    save(grid(rows, ['右袖 改前', '右袖 改后', '左袖 改前', '左袖 改后'], ['外衣 背面', '外衣 背面偏下', '外衣 正下方', '穿好整套 背面'], 340, 340, left=150), '袖口改前改后')
    print('OK 袖口改前改后')
