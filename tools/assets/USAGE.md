# Blender Pro for TRAE · CC0 素材库

解压整个文件夹，用浏览器打开 `index.html` 即可离线检索 4,825 项资产。卡片可复制唯一 ID。按名称、包名和中文标签搜索，模型含同系列的尺寸、颜色、构件和造型变体。资产数量按源文件计，不代表独立设计数量。

## 在 Blender 4.5 LTS 中使用

1. 在「编辑 → 偏好设置 → 文件路径 → 资产库」中添加含 `blender_assets.cats.txt` 的文件夹，命名为 Blender Pro CC0。
2. 将一个区域切换为「资产浏览器」，选择刚添加的库。按分类和名称找到素材。首次索引需要一些时间。文件是素材容器，直接双击打开可能只看到空场景。
3. 模型以集合导入，实例原点放在源模型包围盒底面中心。需要单独编辑时可将实例独立化。坐标尺寸为导入时的 Blender 单位，使用前核对真实比例、落点和朝向。
4. 拖放材质前检查网格的 UV。PBR 采用 1K 颜色、粗糙度、OpenGL 法线及可用的金属度和透明度贴图。未连接位移和 AO。环境光以世界数据块提供，使用 1K HDR 图。检查环境时开启渲染视图和场景世界。

## 在 TRAE CN 中使用

安装 Blender Pro for TRAE 0.8.0 后运行「Blender Pro for TRAE: 检索建模素材」，选择本目录的 `assets.json`，按关键词或 ID 筛选。命令将指令复制到剪贴板，发送到已连接官方 Blender 插件的对话后执行。模型在 3D 游标处创建实例，材质和环境只追加到当前文件，需明确指定目标后再应用。建议先保存场景副本，只使用可信的素材包。扩展不会自动修改 Blender 偏好设置。

## 来源及许可

- Kenney 低多边形模型和缩略图来自 [Hidencod/tge-assets 固定版本](https://github.com/Hidencod/tge-assets/tree/910146fb1a9e598f9eafd3bf0fa6ef8294d5f693)，许可原文见 Kenney-CC0.txt。按 glTF 文件转换为 50 个 Blender 集合库。部分源文件包含动画，未逐一验证动作、骨骼或物理效果。
- 46 组 [ambientCG](https://docs.ambientcg.com/license/) 贴图重建为 Principled BSDF 材质，15 张 [Poly Haven](https://polyhaven.com/license) HDRI 重建为世界节点。球形预览由本项目使用 Cycles 渲染。
- 此包中的模型、贴图、环境和缩略图按 [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) 提供。扩展及构建脚本的许可证另见源码仓库。建议保留来源记录，商标等其他权利需另行确认。
- `assets.json` 逐项记录作者、来源页、源文件 SHA-256、库文件及数据块名。材质的源文件哈希对应原始 1K JPG 压缩包。下载地址见 `sources.json`。本地校验可在本目录运行 `shasum -a 256 -c SHA256SUMS`。
