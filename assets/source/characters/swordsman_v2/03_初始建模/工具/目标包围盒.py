"""从输入图的剪影算出每件在世界坐标里该占的包围盒（米）。
世界坐标同第 02 步：脚底在 z=0，正面朝 -Y；正面图画面右 = +X，2_左侧 画面右 = +Y（背后）。
模板像素 (X, Y) → x = (X-512)/688.9，z = (1450-Y)/688.9；侧面 y = (X-512)/688.9。
用法: python3 目标包围盒.py  → 检查/目标包围盒.json"""
import json
from pathlib import Path
import numpy as np
from PIL import Image
root = Path(__file__).parents[1]
fr = json.load(open(root / '输入底图/画框.json', encoding='utf-8'))
PPM = fr['模板']['每米像素']

def bbox(path, frame):
    a = np.asarray(Image.open(path).convert('RGB'))
    if a.shape[1] != frame['输出'][0]:  # ImageGen 方图 1254 → 1024
        a = np.asarray(Image.open(path).convert('RGB').resize(tuple(frame['输出']), Image.LANCZOS))
    m = a.min(2) < 235
    ys, xs = np.where(m)
    s = frame['放大']
    X0, X1 = frame['x0'] + xs.min() / s, frame['x0'] + (xs.max() + 1) / s
    Y0, Y1 = frame['y0'] + ys.min() / s, frame['y0'] + (ys.max() + 1) / s
    return X0, X1, Y0, Y1

def target(folder, frame):
    fx0, fx1, fy0, fy1 = bbox(folder / '1_前.png', frame)
    sx0, sx1, sy0, sy1 = bbox(folder / '2_左侧.png', frame)
    bx0, bx1, _, _ = bbox(folder / '4_后.png', frame)
    rx0, rx1, _, _ = bbox(folder / '3_右侧.png', frame)
    return {
        'x': [(fx0 - 512) / PPM, (fx1 - 512) / PPM],
        'y': [(sx0 - 512) / PPM, (sx1 - 512) / PPM],
        'z': [(1450 - fy1) / PPM, (1450 - fy0) / PPM],
        '核对': {'背面x(镜像)': [(512 - bx1) / PPM, (512 - bx0) / PPM], '右侧y(镜像)': [(512 - rx1) / PPM, (512 - rx0) / PPM],
                 '侧面z': [(1450 - sy1) / PPM, (1450 - sy0) / PPM]},
    }

full = {'x0': 0, 'y0': 0, '放大': 1.0, '输出': [1024, 1536]}
out = {'素体': target(root.parent / '01_美术规范/素体四视图', full),
       '整套': target(root.parent / '01_美术规范/正式四视图', full)}
for name, f in fr['件'].items():
    d = root / '上传Tripo用的图' / name
    if all((d / f'{v}.png').exists() for v in ['1_前', '2_左侧', '3_右侧', '4_后']):
        out[name] = target(d, f)
def rnd(o):
    if isinstance(o, dict): return {k: rnd(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)): return [rnd(v) for v in o]
    return round(float(o), 4)
(root / '检查').mkdir(exist_ok=True)
json.dump(rnd(out), open(root / '检查/目标包围盒.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print(json.dumps(rnd(out), ensure_ascii=False, indent=1))
