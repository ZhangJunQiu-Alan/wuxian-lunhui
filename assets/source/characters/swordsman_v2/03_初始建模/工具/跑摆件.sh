#!/bin/zsh
# 用法: 跑摆件.sh <套名> <件名:候选> [<件名:候选> ...]
#   例: 跑摆件.sh 套_候选1 身_外衣:候选1 腿_袴:候选1 脚_绑腿草鞋:候选1 头_头发:候选1
#   整套对照（不放素体，输入图用正式四视图）: 跑摆件.sh 整套 整套:-
# 用 Tripo原始导出/减面/ 里的工作版本（工具/全部减面.sh 生成）。
# 环境变量 EXPORT=<目录> 时导出减面预览 GLB（验收网页用）。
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
    pieces="$pieces{\"name\": \"$n\", \"cand\": \"$c\", \"glb\": \"$R/${n}_${c}.glb\"}"
  fi
done
export_json=""
[ -n "$EXPORT" ] && export_json=", \"export\": {\"dir\": \"$EXPORT\", \"base\": 40000, \"身_外衣\": 40000, \"腿_袴\": 25000, \"脚_绑腿草鞋\": 20000, \"头_头发\": 30000, \"整套\": 80000}"
/Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup --python 工具/摆件.py -- \
  "{\"base\": \"$R/素体_候选1.glb\", \"no_base\": $nobase, \"base_tex\": \"$PWD/../02_标准人体/Tripo原始导出/候选1_basecolor_A中靛.png\", \"set\": \"$set_name\", \"out\": \"$PWD/检查/$set_name\", \"pieces\": [$pieces]$export_json}" \
  > "检查/_log_$set_name.txt" 2>&1
grep -E "Error|Traceback" "检查/_log_$set_name.txt" | head -3
echo "done $set_name"
