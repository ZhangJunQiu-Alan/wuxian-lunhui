"""生成第 1 步（美术规范）验收网页用的图，输出到 docs/剑士人物重做/验收/media/s1n/。"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
root = Path(__file__).parent
repo = root.parents[4]
out = repo / 'docs/剑士人物重做/验收/media/s1n'
out.mkdir(parents=True, exist_ok=True)
font = ImageFont.truetype('/System/Library/Fonts/Hiragino Sans GB.ttc', 30)
small = ImageFont.truetype('/System/Library/Fonts/Hiragino Sans GB.ttc', 22)
VIEWS = [('1_前', '正面'), ('2_左侧', '左侧（脸朝左）'), ('3_右侧', '右侧（脸朝右）'), ('4_后', '背面')]

def row(folder, lines=False):
    W, H = 512, 768
    sheet = Image.new('RGB', (W * 4, H + 50), 'white')
    d = ImageDraw.Draw(sheet)
    for i, (v, name) in enumerate(VIEWS):
        im = Image.open(root / folder / f'{v}.png').convert('RGB')
        if lines:
            dr = ImageDraw.Draw(im)
            for k in range(9):
                y = 1450 - k * 155
                dr.line([(0, y), (1024, y)], fill=(215, 50, 40), width=3)
        sheet.paste(im.resize((W, H), Image.LANCZOS), (i * W, 0))
        d.text((i * W + W // 2, H + 22), name, font=font, fill=(30, 30, 40), anchor='mm')
    return sheet

row('正式四视图').save(out / '正式四视图.webp', quality=90)
row('素体四视图').save(out / '素体四视图.webp', quality=90)

# 头身比对照：原稿正面 / 比例模板 / 正式正面 / 素体正面，各画 8 等分线
orig = Image.open(root / '参考/用户四视图_原图.png').convert('RGB').crop((34, 0, 441, 1086))
H = 900
o = orig.resize((round(orig.width * H / orig.height), H), Image.LANCZOS)
od = ImageDraw.Draw(o)
k = H / 1086
crown, sole, head = 80 * k, 1018 * k, 90 * k
for i in range(11):
    y = crown + i * head
    if y <= sole + 2:
        od.line([(0, y), (o.width, y)], fill=(215, 50, 40), width=2)
panels = [(o, '你的原稿：约 10.4 头身')]
for folder, name in (('比例模板', '比例模板：8 头身'), ('正式四视图', '正式服装'), ('素体四视图', '素体')):
    im = Image.open(root / folder / '1_前.png').convert('RGB')
    dr = ImageDraw.Draw(im)
    for i in range(9):
        y = 1450 - i * 155
        dr.line([(0, y), (1024, y)], fill=(215, 50, 40), width=4)
    im = im.crop((112, 0, 912, 1536)).resize((round(800 * H / 1536), H), Image.LANCZOS)
    panels.append((im, name))
sheet = Image.new('RGB', (sum(p.width for p, _ in panels) + 30 * 3, H + 60), 'white')
d = ImageDraw.Draw(sheet); x = 0
for p, name in panels:
    sheet.paste(p, (x, 0)); d.text((x + p.width // 2, H + 30), name, font=font, fill=(30, 30, 40), anchor='mm'); x += p.width + 30
sheet.save(out / '头身比对照.webp', quality=90)

Image.open(root / '参考/用户四视图_原图.png').convert('RGB').save(out / '原稿.webp', quality=90)
for n in ('游戏尺寸_放大3倍', '游戏尺寸_1080p原大'):
    Image.open(root / f'{n}.png').convert('RGB').save(out / f'{n}.webp', quality=92)
print('ok', sorted(p.name for p in out.iterdir()))
