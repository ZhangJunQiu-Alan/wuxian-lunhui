"""第 05 步验收图：从 检查/blender（着色.py）和 检查/godot（tools/review_swordsman_v2.gd）拼图，存成 webp。
用法: python3 制作验收图.py <输出目录>（一般是 docs/剑士人物重做/验收/media/s5）"""
import sys, json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

D = Path(__file__).resolve().parents[1] / '检查'
OUT = Path(sys.argv[1]); OUT.mkdir(parents=True, exist_ok=True)
FONT = ImageFont.truetype('/System/Library/Fonts/Hiragino Sans GB.ttc', 30)
PAPER = (236, 232, 222)
V = ['A_艳调', 'B_冷调', 'C_版画']
NAME = {'A_艳调': 'A 艳调', 'B_冷调': 'B 冷调', 'C_版画': 'C 版画', 'C_版画_侧光': 'C 版画 · 侧光'}
BOX = json.load(open(D / 'godot/框.json'))


def save(im, name):
    im.convert('RGB').save(OUT / f'{name}.webp', quality=90, method=6); print('OK', name, im.size)


def blender_png(p):
    im = Image.open(p).convert('RGBA'); bg = Image.new('RGBA', im.size, PAPER + (255,))
    bg.alpha_composite(im); return bg.convert('RGB')


def blender(v, view):
    return blender_png(D / f'blender/{v}/{view}.png')


def godot(v, shot):
    return Image.open(D / f'godot/{v}_{shot}.png').convert('RGB')


def grid(cells, cols, labels, top=50):
    """cells 一行一行排；labels 是每格左上角的字（可为空）"""
    w, h = cells[0].size; rows = (len(cells) + cols - 1) // cols
    c = Image.new('RGB', (cols * w, rows * (h + top)), 'white'); d = ImageDraw.Draw(c)
    for i, (im, t) in enumerate(zip(cells, labels)):
        x, y = (i % cols) * w, (i // cols) * (h + top)
        c.paste(im, (x, y + top)); d.text((x + 12, y + 8), t, fill='black', font=FONT)
    return c


def around(v, shot, pad):
    """两个角色合起来的框，四周留 pad 像素"""
    b = BOX[f'{v}_{shot}.png']; o, n = b['old'], b['new']
    return (min(o[0], n[0]) - pad, min(o[1], n[1]) - pad, max(o[2], n[2]) + pad, max(o[3], n[3]) + pad)


# 1. 游戏镜头 1080p 原大：新剑士（左）和旧剑士（右）并排
cells = [godot(v, '并排').crop(around(v, '并排', 60)) for v in V]
save(grid(cells, 3, [NAME[v] for v in V]), '游戏镜头_原大')     # 每格右边是现在游戏里的剑士

# 2. 游戏镜头放大 3 倍：新剑士站在旧剑士的位置
cells = [godot(v, '替换').crop(around(v, '替换', 25)) for v in V]
cells = [c.resize((c.width * 3, c.height * 3), Image.NEAREST) for c in cells]
save(grid(cells, 3, [NAME[v] for v in V]), '游戏镜头_放大3倍')

# 3. 整个画面（每个方案一张，1920 宽）
for v in V + ['C_版画_侧光']:
    save(godot(v, '并排'), f'全画面_{v}')

# 4. 四视图（Blender）：每行一个方案，正面 / 斜前方 / 左侧 / 背面
views = ['正面', '斜前方', '左侧', '背面']
cells = [blender(v, x).crop((112, 40, 912, 1480)).resize((400, 720), Image.LANCZOS) for v in V for x in views]
save(grid(cells, 4, [f'{NAME[v]} · {x}' for v in V for x in views]), '四视图')

# 5. 近景（Blender，1 像素墨线）
cells = [blender(v, '近景').crop((0, 0, 1024, 1300)).resize((640, 812), Image.LANCZOS) for v in V + ['C_版画_侧光']]
save(grid(cells, 4, [NAME[v] for v in V + ['C_版画_侧光']]), '近景')

# 6. 光的方向：C 跟太阳 / C 侧光；游戏镜头放大 3 倍 + Blender 斜前方
g = [godot(v, '替换').crop(around(v, '替换', 25)) for v in ('C_版画', 'C_版画_侧光')]
g = [c.resize((c.width * 3, c.height * 3), Image.NEAREST) for c in g]
b = [blender(v, '斜前方').crop((112, 40, 912, 1480)) for v in ('C_版画', 'C_版画_侧光')]
b = [x.resize((round(x.width * g[0].height / x.height), g[0].height), Image.LANCZOS) for x in b]
cells = [g[0], b[0], g[1], b[1]]
w = max(c.width for c in cells)
cells = [(lambda bg: (bg.paste(c, ((w - c.width) // 2, 0)), bg)[1])(Image.new('RGB', (w, c.height), 'white')) for c in cells]
save(grid(cells, 4, ['跟庭院太阳 · 游戏镜头', '跟庭院太阳 · 斜前方', '侧光 · 游戏镜头', '侧光 · 斜前方']), '光的方向')

# 7. 描边：壳不往后推 / 往后推 2 cm（近景局部放大 2 倍；图由 工具/描边对比.py 出，存在 检查/描边）
boxes = [(170, 820, 370, 1020), (580, 780, 780, 980)]
cells = [blender_png(D / f'描边/偏{mm}mm.png').crop(bx).resize((400, 400), Image.NEAREST) for mm in (0, 20) for bx in boxes]
save(grid(cells, 4, ['日轮 · 不往后推', '衣领 · 不往后推', '日轮 · 往后推 2 cm', '衣领 · 往后推 2 cm']), '描边')

# 8. 定稿（用户选的 B 冷调 + 侧光）：游戏镜头放大 3 倍 / 斜前方 / 近景
if (D / 'godot/定稿_替换.png').exists():
    g = godot('定稿', '替换').crop(around('定稿', '替换', 25)); g = g.resize((g.width * 3, g.height * 3), Image.NEAREST)
    b = [blender('定稿', x).crop((112, 40, 912, 1480)) for x in ('斜前方', '背面')] + [blender('定稿', '近景').crop((0, 0, 1024, 1300))]
    b = [x.resize((round(x.width * g.height / x.height), g.height), Image.LANCZOS) for x in b]
    cells = [g] + b; w = max(c.width for c in cells)
    cells = [(lambda bg: (bg.paste(c, ((w - c.width) // 2, 0)), bg)[1])(Image.new('RGB', (w, c.height), 'white')) for c in cells]
    save(grid(cells, 4, ['定稿 · 游戏镜头', '定稿 · 斜前方', '定稿 · 背面', '定稿 · 近景']), '定稿')
    save(godot('定稿', '并排'), '全画面_定稿')
