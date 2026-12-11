"""从正式四视图按件切出 ImageGen 编辑用的底图，并记下每件的画框。
画框都在比例模板坐标里（1024×1536，脚底 y=1450，688.9 px/m）：模板像素 (x, y) → 底图像素 ((x-x0)*s, (y-y0)*s)。
四个视角用同一个画框，Tripo 出模后按画框换算回米，摆到素体上。"""
import json
from pathlib import Path
from PIL import Image
root = Path(__file__).parents[1]
src = root.parent / '01_美术规范/正式四视图'
VIEWS = ['1_前', '2_左侧', '3_右侧', '4_后']
FRAMES = {
    # 件: (x0, y0, 宽, 高, 输出宽, 输出高)
    '身_外衣': (0, 0, 1024, 1536, 1024, 1536),
    '腿_袴': (256, 545, 512, 768, 1024, 1536),
    '脚_绑腿草鞋': (512 - 1024 / 2.4 / 2, 1040, 1024 / 2.4, 1024 / 2.4, 1024, 1024),
    '头_头发': (312, 60, 400, 400, 1024, 1024),
}
info = {'模板': {'宽': 1024, '高': 1536, '脚底y': 1450, '中线x': 512, '每米像素': 688.9}, '件': {}}
for name, (x0, y0, w, h, ow, oh) in FRAMES.items():
    d = root / '输入底图' / name; d.mkdir(parents=True, exist_ok=True)
    for v in VIEWS:
        im = Image.open(src / f'{v}.png').convert('RGB')
        im.resize((ow, oh), Image.LANCZOS, box=(x0, y0, x0 + w, y0 + h)).save(d / f'{v}.png')
    info['件'][name] = {'x0': x0, 'y0': y0, '宽': w, '高': h, '输出': [ow, oh], '放大': ow / w}
json.dump(info, open(root / '输入底图/画框.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print(json.dumps(info, ensure_ascii=False))
