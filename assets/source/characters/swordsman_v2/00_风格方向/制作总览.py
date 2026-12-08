from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import numpy as np
import shutil

root=Path(__file__).parent
src=Path('/Users/zhangjunqiu/.codex/generated_images/01a2569f-1d11-7851-8bcc-d2a30bb224ef')
names=['1_浓墨版画','2_泼墨写意','3_浮世绘木刻','4_黑漆描金','5_皮影剪纸','6_青绿重彩']
retry=['9f922248-1ec6-4366-bdbd-b3905c8b3aa8','cbd1d8cb-2dc5-4381-8f31-cb4ff7ece098','1fc5fd36-41c9-4630-bcb1-4484a851168f','5c065377-1257-41c2-9994-2d16d7be1035','b95d4f56-bb9e-431a-b7dc-4a7cb6a16af1','8310400a-676c-4e50-be7b-72cc54f97c5b']
font='/System/Library/Fonts/STHeiti Medium.ttc'
small=ImageFont.truetype(font,13,index=0); large=ImageFont.truetype(font,26,index=0)
base=Image.open(root.parent/'01_换装设计/参考/庭院实机截图.png').convert('RGBA')

def cutout(path):
 im=Image.open(path).convert('RGB');a=np.asarray(im).astype(float)
 corners=np.stack([a[:15,:15].reshape(-1,3),a[-15:,:15].reshape(-1,3),a[:15,-15:].reshape(-1,3),a[-15:,-15:].reshape(-1,3)])
 bg=np.median(corners.reshape(-1,3),axis=0)
 if bg[0]>180 and bg[2]>180 and bg[1]<60:
  # 品红底：用「R、B 里较小的那个比 G 高多少」量背景占了几成。
  # 人身上的颜色这个值都接近 0（肤色、红、蓝、黑、白都是），只有混进品红的边缘才会变大
  spill=lambda c: np.minimum(c[...,0],c[...,2])-c[...,1]
  sb=spill(bg); k=np.clip((0.9*sb-spill(a))/(0.9*sb-24),0,1)
 else:
  distance=np.sqrt(((a-bg)**2).sum(axis=2)); k=np.clip((distance-14)/35,0,1)
 alpha=(k*255).astype('uint8')
 # 边缘收一像素，再把半透明边缘里混进的背景色减掉（否则会留一圈绿边、品红边）
 alpha=np.asarray(Image.fromarray(alpha).filter(ImageFilter.MinFilter(3)))
 af=np.maximum(alpha.astype(float)/255,1e-3)[...,None]
 rgb=np.clip((a-(1-af)*bg)/af,0,255)
 if bg[1]<60:
  # 剩下的品红再压一下：半透明处 R、B 不许比 G 高出太多
  edge=(alpha<250)[...,None]; cap=rgb[...,1:2]+30
  rgb=np.where(edge,np.minimum(rgb,np.concatenate([cap,rgb[...,1:2],cap],axis=2)),rgb)
 out=np.dstack([rgb.astype('uint8'),alpha]); result=Image.fromarray(out,'RGBA')
 bbox=result.getchannel('A').point(lambda x: 255 if x>96 else 0).getbbox()
 return result.crop(bbox)

def longest_run(row):
 d=np.diff(np.concatenate([[0],row.astype(np.int8),[0]]))
 starts,ends=np.where(d==1)[0],np.where(d==-1)[0]
 return (ends-starts).max() if len(starts) else 0

def body_span(person):
 # 只量人本身，刀和飞墨不算：
 # 头顶 = 身体那几列里最高的一行；脚底 = 最低的一行「够宽的实心段」（脚掌宽，刀身窄，飞墨碎）
 m=np.asarray(person.getchannel('A'))>128
 cols=np.convolve(m.sum(axis=0),np.ones(15)/15,mode='same')
 c=int(cols.argmax()); half=max(8,int(m.shape[1]*0.15))
 rows=np.where(m[:,max(0,c-half):c+half].sum(axis=1)>=3)[0]
 top=rows[0]
 need=max(4,int(0.035*(m.shape[0]-top)))
 bottom=max(r for r in range(top,m.shape[0]) if longest_run(m[r])>=need)
 return top,bottom

def torso_x(person,top,height):
 # 水平中心取躯干那一段（身高 25%–65%）的平均位置；取「最满的一列」会落到前脚或袖子上
 m=np.asarray(person.getchannel('A'))>128
 return float(np.where(m[top+int(0.25*height):top+int(0.65*height)])[1].mean())

def add_person(canvas,person,x,y):
 top,bottom=body_span(person); k=K
 c=torso_x(person,top,93/K)
 s=person.resize((round(person.width*k),round(person.height*k)),Image.Resampling.LANCZOS)
 layer=Image.new('RGBA',canvas.size);d=ImageDraw.Draw(layer)
 d.ellipse((x-16,y-4,x+16,y+4),fill=(9,15,26,95));layer=layer.filter(ImageFilter.GaussianBlur(3));canvas.alpha_composite(layer)
 canvas.alpha_composite(s,(round(x-c*k),round(y-bottom*k)))
 return s

def overhang(person):
 # 脚底往下还伸出多少（刀尖、刀鞘），在游戏尺寸下量，只看脚下中间那一窄条
 top,bottom=body_span(person); c=torso_x(person,top,93/K)
 m=np.asarray(person.getchannel('A'))>128
 band=m[bottom:,max(0,int(c-12/K)):int(c+12/K)]
 r=np.where(band.any(axis=1))[0]
 return (r.max() if len(r) else 0)*K

def label(canvas,x,y,txt):
 d=ImageDraw.Draw(canvas); box=d.textbbox((0,0),txt,font=small,stroke_width=1);w=box[2]-box[0]
 d.rounded_rectangle((x-w//2-3,y-1,x+w//2+3,y+17),radius=3,fill=(16,24,36,210))
 d.text((x,y),txt,font=small,fill='white',anchor='ma',stroke_width=1,stroke_fill=(10,15,24))

people=[cutout(root/n/'游戏视角.png') for n in names]
# 六张原图画布一样大，头和肩的大小也一样，所以统一用一个缩放比例，按身高中位数缩到 93 像素。
# 2 的腿画得短一些，按各自身高缩的话会被单独放大约 18%，头肩比别人大一圈
spans=[body_span(p) for p in people]
K=93/float(np.median([b-t for t,b in spans]))
gap=6+int(np.ceil(max(overhang(p) for p in people)))  # 编号放在最低的刀尖下面
# 两排：上排站在小路左上方的雪地上（看浅色衣服会不会融进雪里），下排站在石板路上。
# 都避开右边前景雪松的树梢（约 x=460、y>430）和旧剑士（x≈620）
rows=[[(x,352) for x in (110,174,238,302,366,430)],[(x,490) for x in (50,122,194,266,338,410)]]
allshot=base.copy()
for positions in rows:
 for i,(person,(x,y)) in enumerate(zip(people,positions)):
  add_person(allshot,person,x,y);label(allshot,x,y+gap,names[i].split('_')[0])
legend_y=490+gap+24
label(allshot,250,legend_y,'  '.join(n.replace('_',' ') for n in names))
allshot.convert('RGB').save(root/'实机总览.png')
bottom_edge=legend_y+26
allshot.crop((20,235,680,bottom_edge)).resize((1980,(bottom_edge-235)*3),Image.Resampling.NEAREST).convert('RGB').save(root/'实机总览_放大.png')
# 单人样张站在旧剑士左边，离开他向左下伸出的刀鞘（刀鞘尖约在 x=566）
for i,person in enumerate(people):
 scene=base.copy();add_person(scene,person,505,477);label(scene,505,477+gap,names[i].replace('_',' '));scene.convert('RGB').save(root/names[i]/'实机样张.png')
print('K',round(K,4),'gap',gap,'legend_y',legend_y)
board=Image.new('RGB',(2400,1800),(235,232,225));draw=ImageDraw.Draw(board)
for i,name in enumerate(names):
 im=Image.open(root/name/'立绘.png').convert('RGB'); im=im.resize((round(im.width*800/im.height),800),Image.Resampling.LANCZOS)
 x=(i%3)*800+(800-im.width)//2;y=(i//3)*900+25
 board.paste(im,(x,y));draw.text(((i%3)*800+400,(i//3)*900+865),name.replace('_',' '),font=large,fill=(25,28,35),anchor='mm')
board.save(root/'立绘总览.png')
print('created 3 overview files and 6 samples')
