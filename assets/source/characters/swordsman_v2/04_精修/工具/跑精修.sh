#!/bin/bash
# 第 04 步低面数版整条流程（从 Tripo 重拓扑的 FBX 开始，保留四边面）：
#   外衣：删前挡板 → 补后领(只改形状) → 清理 → 删后袖口(补洞) → 烘焙（布料保留 Tripo 的 UV）
#   袴：清理 → 加环（横向切 6 圈）→ 烘焙；绑腿草鞋：清理 → 烘焙（布料都保留 Tripo 的 UV）
#   素体：手臂对袖口 → 清理 → 去头 → 展UV(素体) → 烘焙(A 中靛)
#   头像：清理 → 展UV(皮肤重展、头发沿用 Tripo) → 烘焙(脸正面从前方投射)
#   肤色：头像、素体的手、绑腿草鞋的脚面统一成一种肤色。SKIN_TO=头像（默认：素体和脚面调成头像的暖铜色）
#         或 SKIN_TO=素体（头像和脚面调成素体的浅肤色）；SKIN_OUT=<目录> 输出到别处（做对比用）
# 贴图：外衣、袴 2048（布料花纹多，README 允许胸甲、护腿 2048），其他 1024。
# 成品放 04_精修/成品/<件>.blend（四边面）+ .glb + .png。在 swordsman_v2 目录下运行；可以只跑某几件：跑精修.sh 外衣 头像
set -e
B=/Applications/Blender.app/Contents/MacOS/Blender
run() { local out; out=$($B -b --factory-startup --python "$@" 2>&1); echo "$out" | grep -E "^(TUBE|JOINTS|COAT|CLEAN|BAKED|MISS|LOOPS|DELETED|MOVED|CUT|SKIN|SHIFT|CHECK|DONE|PACK|UVSTATS|LO)|Error|Traceback|line [0-9]" || true
  if echo "$out" | grep -q Traceback; then echo "!! 出错，停在 $1"; exit 1; fi; }
T=04_精修/工具; R=04_精修/Tripo重拓扑; W=04_精修/工作/四边面; O=04_精修/成品; HI=03_初始建模/Tripo原始导出/减面
P=03_初始建模/检查/套_候选1/摆放.json; TEX=02_标准人体/Tripo原始导出/候选1_basecolor_A中靛.png
mkdir -p $W $O
want() { [ -z "$ARGS" ] || [[ " $ARGS " == *" $1 "* ]]; }
ARGS="$*"
if want 外衣; then echo "== 外衣"; COAT_HI=04_精修/工作/身_外衣_高面数_删挡板.glb
  if [ ! -f $COAT_HI ] || [ -n "$REDO_HI" ]; then   # 高面数版（烘焙来源）：补后领带起伏 → 删前挡板，约 2 分钟
    run 03_初始建模/工具/补后领.py -- $HI/身_外衣_候选1_补领前.glb 04_精修/工作/身_外衣_高面数_补领.glb --起伏 0.025
    run $T/删前挡板.py -- 04_精修/工作/身_外衣_高面数_补领.glb $COAT_HI; fi
  run $T/删前挡板.py -- $R/FBX_身_外衣/身_外衣_四边面.fbx $W/身_外衣_删挡板.blend
  run 03_初始建模/工具/补后领.py -- $W/身_外衣_删挡板.blend $W/身_外衣_补领.blend --只改形状 --起伏 0.025
  run $T/清理.py -- $COAT_HI $W/身_外衣_补领.blend $W/身_外衣_清理.blend
  run $T/删后袖口.py -- $P $W/身_外衣_清理.blend $W/身_外衣_删后袖口.blend --补洞
  run $T/烘焙.py -- $COAT_HI $W/身_外衣_删后袖口.blend $O/身_外衣.blend --size 2048; fi
for n in 腿_袴 脚_绑腿草鞋; do if want ${n#*_}; then echo "== $n"; S=1024; [ $n = 腿_袴 ] && S=2048
  run $T/清理.py -- $HI/${n}_候选1.glb $R/FBX_$n/${n}_四边面.fbx $W/${n}_清理.blend
  L=$W/${n}_清理.blend
  if [ $n = 腿_袴 ]; then run $T/加环.py -- $P 腿_袴 $W/腿_袴_清理.blend $W/腿_袴_加环.blend 0.92 0.82 0.72 0.62 0.52 0.42; L=$W/腿_袴_加环.blend; fi
  D=$O; [ $n = 脚_绑腿草鞋 ] && D=$W   # 绑腿草鞋烘焙完还要调脚面肤色
  run $T/烘焙.py -- $HI/${n}_候选1.glb $L $D/${n}$([ $n = 脚_绑腿草鞋 ] && echo _烘焙).blend --size $S; fi; done
if want 素体; then echo "== 素体"; BHI=04_精修/工作/素体_候选1_手臂对袖口.glb
  run $T/手臂对袖口.py -- $P $W 02_标准人体/Tripo原始导出/FBX_四边面/素体_四边面.fbx
  run $T/手臂对袖口.py -- $P 04_精修/工作 $HI/素体_候选1.glb   # 高面数版（烘焙来源）同样变形
  run $T/清理.py -- $BHI $W/素体_四边面_手臂对袖口.blend $W/素体_清理.blend
  run $T/素体去头.py -- $P $W/素体_清理.blend $W/素体_去头.blend
  run $T/展UV.py -- $W/素体_去头.blend $W/素体_UV.blend body --摆放 $P --hi $BHI --tex $TEX
  run $T/烘焙.py -- $BHI $W/素体_UV.blend $W/素体_烘焙.blend --tex $TEX; fi
if want 头像; then echo "== 头像"
  run $T/清理.py -- $HI/头_头发_候选1.glb $R/FBX_头_头发/头_头发_四边面.fbx $W/头_头发_清理.blend
  run $T/展UV.py -- $W/头_头发_清理.blend $W/头_头发_UV.blend head --hi $HI/头_头发_候选1.glb --margin 4
  run $T/烘焙.py -- $HI/头_头发_候选1.glb $W/头_头发_UV.blend $W/头_头发_烘焙.blend --front 0.4
  fi
if want 素体 || want 头像 || want 绑腿草鞋 || want 肤色; then SK=${SKIN_TO:-头像}; SO=${SKIN_OUT:-$O}; mkdir -p $SO; echo "== 肤色 → $SK"
  cpb() { for x in blend glb png; do cp $W/$1_烘焙.$x $SO/$1.$x; done; }
  FEET="--zmax 0.125 --摆放 $P --件 脚_绑腿草鞋"
  if [ $SK = 头像 ]; then
    run $T/统一肤色.py -- $W/素体_烘焙.blend $W/头_头发_烘焙.blend $SO/素体.blend
    run $T/统一肤色.py -- $W/脚_绑腿草鞋_烘焙.blend $W/头_头发_烘焙.blend $SO/脚_绑腿草鞋.blend $FEET; cpb 头_头发
  else
    run $T/统一肤色.py -- $W/头_头发_烘焙.blend $W/素体_烘焙.blend $SO/头_头发.blend
    run $T/统一肤色.py -- $W/脚_绑腿草鞋_烘焙.blend $W/素体_烘焙.blend $SO/脚_绑腿草鞋.blend $FEET; cpb 素体
  fi; fi
ls -la $O
