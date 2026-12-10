"""模板相机渲染 vs 素体四视图：剪影重合度（IoU）和头顶、脚底、左右边界的像素差，并拼一张对比图。
用法: python3 对比输入图.py <检查目录> <输出图>"""
import sys
from pathlib import Path
from PIL import Image, ImageDraw
import numpy as np
d = Path(sys.argv[1]); inp = Path(__file__).parents[2] / '01_美术规范/素体四视图'
tiles, rows = [], []
for v in ('1_前', '2_左侧', '3_右侧', '4_后'):
    r = Image.open(d / f'模板_{v}.png').convert('RGB'); i = Image.open(inp / f'{v}.png').convert('RGB')
    mr = np.asarray(r).min(2) < 235; mi = np.asarray(i).min(2) < 235
    best = (0, 0)
    for dx in range(-120, 121, 2):
        m2 = np.roll(mr, dx, axis=1)
        v_ = (m2 & mi).sum() / (m2 | mi).sum()
        if v_ > best[0]: best = (v_, dx)
    iou, shift = best
    mr = np.roll(mr, shift, axis=1); r = Image.fromarray(np.roll(np.asarray(r), shift, axis=1))
    def box(m):
        ys, xs = np.where(m); return ys.min(), ys.max(), xs.min(), xs.max()
    br, bi = box(mr), box(mi)
    rows.append(f'{v}: IoU {iou:.3f}（平移 {shift:+d}）  顶 {br[0]-bi[0]:+d}  底 {br[1]-bi[1]:+d}  左 {br[2]-bi[2]:+d}  右 {br[3]-bi[3]:+d}')
    ov = np.full((*mr.shape, 3), 255, np.uint8); ov[mi & ~mr] = (230, 80, 60); ov[mr & ~mi] = (60, 110, 230); ov[mr & mi] = (170, 170, 170)
    for im in (i, r, Image.fromarray(ov)):
        tiles.append(im.resize((256, 384)))
sheet = Image.new('RGB', (256 * 3 * 4 + 30, 384), 'white')
for k, t in enumerate(tiles):
    sheet.paste(t, (k * 256 + (k // 3) * 10, 0))
sheet.save(sys.argv[2]); print('\n'.join(rows))
