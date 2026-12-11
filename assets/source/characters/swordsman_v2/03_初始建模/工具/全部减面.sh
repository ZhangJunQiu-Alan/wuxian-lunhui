#!/bin/zsh
# 把 Tripo原始导出/ 里的 GLB 减面到 Tripo原始导出/减面/（已存在的跳过）；素体 60 万，其余 40 万。
# 一次只跑一个：8 GB 内存，两个 500 万面的 Blender 同时跑会被系统杀掉。
cd "${0:A:h}/.."
B=/Applications/Blender.app/Contents/MacOS/Blender
one() { [ -f "$2" ] || { $B -b --factory-startup --python 工具/减面.py -- "$1" "$2" "$3" 2>&1 | grep -E "DONE|Error"; }; }
one ../02_标准人体/Tripo原始导出/候选1.glb Tripo原始导出/减面/素体_候选1.glb 600000
for f in Tripo原始导出/*.glb; do
  one "$f" "Tripo原始导出/减面/${f:t}" 400000
done
