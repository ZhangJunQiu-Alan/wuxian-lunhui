"""Tripo 输入图收尾：尺寸归一到画框输出尺寸（ImageGen 方图 1254 → 1024），RGB 最小值 > 240 的像素改纯白。
用法: python3 整理输入图.py <件名> [<件名> ...]"""
import json, sys
from pathlib import Path
import numpy as np
from PIL import Image
root = Path(__file__).parents[1]
fr = json.load(open(root / '输入底图/画框.json', encoding='utf-8'))['件']
for name in sys.argv[1:]:
    size = tuple(fr[name]['输出'])
    for v in ['1_前', '2_左侧', '3_右侧', '4_后']:
        p = root / '上传Tripo用的图' / name / f'{v}.png'
        im = Image.open(p).convert('RGB')
        if im.size != size:
            im = im.resize(size, Image.LANCZOS)
        a = np.asarray(im).copy()
        n = int(((a.min(2) > 240) & (a.min(2) < 255)).sum())
        a[a.min(2) > 240] = 255
        Image.fromarray(a).save(p)
        print(name, v, im.size, '改白像素', n)
