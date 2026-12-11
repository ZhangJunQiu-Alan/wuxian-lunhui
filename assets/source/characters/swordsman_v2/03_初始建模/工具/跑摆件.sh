#!/bin/zsh
# 用法: 跑摆件.sh <套名> <件名:候选> [<件名:候选> ...]
#   例: 跑摆件.sh 套_候选1 身_外衣:候选1 腿_袴:候选1 脚_绑腿草鞋:候选1 头_头发:候选1
#   整套对照（不放素体，输入图用正式四视图）: 跑摆件.sh 整套 整套:-
# 用 Tripo原始导出/减面/ 里的工作版本（工具/全部减面.sh 生成）。
# 环境变量 EXPORT=<目录> 时导出减面预览 GLB（验收网页用）。
# 第 04 步：BASE_GLB=<素体glb> BASE_ROOT=<摆放.json> 换素体并沿用第 03 步的素体变换（不重新对齐）；
#   FIXED=<摆放.json> 各件也按第 03 步的变换摆；GLB_DIR=<目录> GLB_SUFFIX=<后缀> 换各件文件（<目录>/<件名><后缀>.glb）；
#   NO_BASE_TEX=1 不换素体贴图（低面数素体已经烘了 A 中靛）；CHECK_DIR=<目录> 检查图和日志放别处（默认 03_初始建模/检查）。
cd "${0:A:h}/.."
R=$PWD/Tripo原始导出/减面
set_name=$1; shift
pieces=""; nobase=false
for pc in "$@"; do
  n=${pc%%:*}; c=${pc##*:}
  [ -n "$pieces" ] && pieces="$pieces,"
  if [ "$n" = "整套" ]; then
    nobase=true
    pieces="$pieces{\"name\": \"整套\", \"glb\": \"$R/整套.glb\", \"inputs\": \"$PWD/../01_美术规范/正式四视图\"}"
  else
    g="$R/${n}_${c}.glb"; [ -n "$GLB_DIR" ] && g="$GLB_DIR/${n}${GLB_SUFFIX}.glb"
    pieces="$pieces{\"name\": \"$n\", \"cand\": \"$c\", \"glb\": \"$g\"}"
  fi
done
base_glb=${BASE_GLB:-$R/素体_候选1.glb}
chk=${CHECK_DIR:-$PWD/检查}; mkdir -p "$chk"
base_root=""
[ -n "$BASE_ROOT" ] && base_root=", \"base_root\": \"$BASE_ROOT\""
[ -n "$FIXED" ] && base_root="$base_root, \"fixed\": \"$FIXED\""
base_tex="$PWD/../02_标准人体/Tripo原始导出/候选1_basecolor_A中靛.png"; [ -n "$NO_BASE_TEX" ] && base_tex=""
export_json=""
[ -n "$EXPORT" ] && export_json=", \"export\": {\"dir\": \"$EXPORT\", \"base\": 40000, \"身_外衣\": 40000, \"腿_袴\": 25000, \"脚_绑腿草鞋\": 20000, \"头_头发\": 30000, \"整套\": 80000}"
/Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup --python 工具/摆件.py -- \
  "{\"base\": \"$base_glb\"$base_root, \"no_base\": $nobase, \"base_tex\": \"$base_tex\", \"set\": \"$set_name\", \"out\": \"$chk/$set_name\", \"pieces\": [$pieces]$export_json}" \
  > "$chk/_log_$set_name.txt" 2>&1
grep -E "Error|Traceback" "$chk/_log_$set_name.txt" | head -3
echo "done $set_name"
