from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
P=Path(__file__).parent
font='/System/Library/Fonts/STHeiti Medium.ttc'
def f(n): return ImageFont.truetype(font,n)
def key(im):
    a=np.asarray(im.convert('RGB')).astype(float)
    bg=np.median(a[:10,:10,:].reshape(-1,3),axis=0)
    dist=np.sqrt(((a-bg)**2).sum(axis=2))
    alpha=np.uint8(np.clip((dist-8)/15,0,1)*255)
    return Image.merge('RGBA',(*im.convert('RGB').split(),Image.fromarray(alpha)))
# Source sheets differ in absolute pixel size. Normalize their shoulder-to-sole
# distances to the default figure before applying the common output scaling.
scene=Image.open(P/'参考/庭院实机截图.png').convert('RGBA')
# 五人站位：间距大于展臂宽度，避开右边前景雪松的树梢和旧剑士
X=[95,180,265,350,435]
GROUND=478
default_shoulder=853-180
scale=93/(853-85)
target_shoulder=default_shoulder*scale
items=[('默认服装拆分图_无标注.png',(0,0,545,860),180,853,'默认'),('样张_荆誓骑士_A.png',(0,0,765,1000),220,982,'荆誓 A'),('样张_荆誓骑士_B.png',(0,0,765,1000),215,985,'荆誓 B'),('样张_刑天_A.png',(0,0,765,1000),250,985,'刑天 A'),('样张_刑天_B.png',(0,0,765,1000),245,990,'刑天 B')]
for (name,box,shoulder,foot,label),x in zip(items,X):
    src=Image.open(P/name).crop(box)
    im=key(src)
    ratio=target_shoulder/(foot-shoulder)
    im=im.resize((round(im.width*ratio),round(im.height*ratio)),Image.Resampling.LANCZOS)
    ground=GROUND
    foot_y=round((foot-box[1])*ratio)
    pos=(round(x-im.width/2),ground-foot_y)
    shadow=Image.new('RGBA',scene.size)
    d=ImageDraw.Draw(shadow);d.ellipse((x-19,ground-4,x+19,ground+6),fill=(4,7,15,190))
    scene=Image.alpha_composite(scene,shadow.filter(ImageFilter.GaussianBlur(3)))
    scene.alpha_composite(im,pos)
    d=ImageDraw.Draw(scene);d.text((x,ground+9),label,font=f(12),fill='white',stroke_width=2,stroke_fill=(10,15,25),anchor='ma')
scene.convert('RGB').save(P/'游戏尺寸_对比.png')
scene.convert('RGB').resize((1920,1080),Image.Resampling.LANCZOS).save(P/'游戏尺寸_对比_1080p.png')
import sys
if '--annotate' not in sys.argv:
    raise SystemExit
# Head: the skull crown, excluding bun, and chin define the reference length.
im=Image.open(P/'头部设定.png').convert('RGBA'); d=ImageDraw.Draw(im)
d.text((100,695),'15 像素：头顶至下巴（不含发髻）',font=f(24),fill='#30323a')
for box,headheight,x in [((195,0,465,450),320,560),((600,0,920,450),318,760),((1020,0,1410,450),310,960)]:
    h=key(im.crop(box)); ratio=15/headheight
    h=h.resize((max(1,round(h.width*ratio)),max(1,round(h.height*ratio))),Image.Resampling.LANCZOS)
    im.alpha_composite(h,(x,694))
im.convert('RGB').save(P/'头部设定.png')
# Ruler: measured crown y=112 to chin y=211, 99 px per head.
im=Image.open(P/'身体比例图.png').convert('RGB');d=ImageDraw.Draw(im)
x=160; top=112; unit=99
d.line((x,top,x,top+unit*8),fill='#474951',width=2)
for i in range(9):
 y=top+unit*i; d.line((x-9,y,x+11,y),fill='#474951',width=2)
 if i: d.text((x-27,y-unit/2),str(i),font=f(22),fill='#474951',anchor='mm')
im.save(P/'身体比例图.png')
# Add clear, legible construction labels without asking the generator to render text.
im=Image.open(P/'默认服装拆分图.png').convert('RGB'); d=ImageDraw.Draw(im)
def note(text,pos,target):
 d.line((pos[0],pos[1]+20,*target),fill='#272c32',width=2)
 d.text(pos,text,font=f(20),fill='#20242a',stroke_width=2,stroke_fill='#d0d0d2')
note('头发·底',(1350,5),(1435,53));note('头发·髻',(1530,5),(1605,64))
note('刀鞘挂点：衣服外',(350,550),(352,397))
note('上衣盖住袴腰',(13,540),(235,489))
note('袴脚扎进绑腿',(20,748),(186,704))
note('腰带归身，位于上衣外',(1100,465),(1252,380))
im.save(P/'默认服装拆分图.png')
print('default scale',scale,'target shoulder',target_shoulder)
