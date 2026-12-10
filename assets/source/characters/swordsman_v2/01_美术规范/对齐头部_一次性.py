"""一次性：正式四视图的正面、右侧下巴约 y=340，左侧约 360（模板 364），头偏高约 20 px。
以 (512, 1450) 为中心等比缩小 0.982，下巴落到约 360，和左侧一致。只跑一次（已于 2026-12-10 跑过）。"""
from pathlib import Path
from PIL import Image
root = Path(__file__).parent
F, CX, SOLE = 0.982, 512, 1450
for v in ('1_前', '3_右侧'):
    p = root / '正式四视图' / f'{v}.png'
    im = Image.open(p).convert('RGB')
    w, h = round(1024 * F), round(1536 * F)
    small = im.resize((w, h), Image.LANCZOS)
    out = Image.new('RGB', (1024, 1536), 'white')
    out.paste(small, (round(CX - CX * F), round(SOLE - SOLE * F)))
    out.save(p)
    print(v, 'scaled', F)
