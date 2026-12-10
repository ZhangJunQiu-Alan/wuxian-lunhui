# Tripo 操作记录

操作时间：2026-12-10，新加坡时间。两个候选均已生成，供人工挑选；尚未进行美术验收、绑骨或游戏内测试。生成图本身穿有深色衣服，因此结果也保留衣服和发型，不能视为裸人体网格。

## 输入与生成设置

- 图生 3D：HD Model，多视图模式。Front：`1_前.png`；Left：`2_左侧.png`；Right：`3_右侧.png`；Back：`4_后.png`。按页面格子标签上传，生成前四格均可见。
- AI Model：H3.5 Preview（页面标注 New、True 3D Fidelity）。
- Geometry & Texture：Ultra Mesh Quality 开；Texture 开；Texture Quality 4K；Remove Lighting 开；PBR 开；Polycount 保持页面默认 5,000,000。
- Generate in Parts 关；8K Texture 关（页面显示 Trial ×1，为保证两次一致使用 4K）；Privacy 保持默认 Sharing Only。
- 生成面板未见四边面选项；未执行自动绑骨。两次使用同一组输入和设置。
- 候选 1 和候选 2 每次生成分别扣除 70 积分；余额从 2885 降至 2745。

## 重拓扑与导出

- 对两个候选分别使用 Retopology：Quad、Smart Mesh P1.0 开、目标 10,000 面。各扣除 40 积分，余额最终 2665；本次总计 220 积分。
- Tripo 页面显示：候选 1 原始模型 4,998,070 个三角面，重拓扑后 9,702 个 Quad 面；候选 2 原始模型 4,995,772 个三角面，重拓扑后 9,890 个 Quad 面。GLB 格式通常使用三角形图元，需保留四边面编辑拓扑时优先检查 FBX。
- 导出设置：GLB 或 FBX；贴图 4K Current；FBX 选 Blender 预设；单位 m，页面默认高度 1 m。各模型未经过比例或贴图的实际软件导入验收。
- 候选 2 在重拓扑完成前开始的原始 FBX 导出因页面切换结果未下载；随后从 History 恢复原始三角网格并重新导出成功。四边面版本在历史记录中仍可恢复。

## 文件

以下均位于 `Tripo原始导出/`：

- `候选1.glb`、`候选2.glb`：原始高面数模型，内嵌贴图。
- `候选1.fbx`、`候选2.fbx`：原始高面数 FBX；同目录中保留 Tripo 原名 `.fbm` 贴图文件夹和对应的 `候选1_FBX原包.zip`、`候选2_FBX原包.zip`。导入时若重命名后的 FBX 无法自动找到贴图，可解压原包并使用原始文件名及配套目录。
- `候选1_四边面.glb`、`候选2_四边面.glb`：重拓扑版本，内嵌贴图。
- `候选1_四边面.fbx`、`候选2_四边面.fbx`：重拓扑 FBX；对应 `.fbm` 文件夹及 `候选1_四边面_FBX原包.zip`、`候选2_四边面_FBX原包.zip` 保留原始贴图。
- `候选1_预览.png`、`候选2_预览.png`：Tripo 页面预览截图。

对应贴图文件夹：候选 1 原始 `tripo_convert_ac7656ea-bf25-4d21-ba24-1aa5e035c3bc.fbm`；候选 1 四边面 `tripo_convert_3354696f-307b-431b-a87f-fb95d67d0845.fbm`；候选 2 原始 `tripo_convert_6737e04a-83cb-4c39-bf3a-810331dbd632.fbm`；候选 2 四边面 `tripo_convert_8698cf34-45fd-45d1-854e-fcadd9fbf167.fbm`。

四个 GLB 检查了文件头、长度和内嵌图像，每个均有 3 张内嵌图像；四个 FBX 原包通过 ZIP 完整性检查。以上检查不代表模型拓扑、绑定、外观或引擎兼容性已通过验收。
