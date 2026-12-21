# 离线 CC0 建模素材

用户需要现成模型、通用配景、PBR 材质或 HDRI 时，可以检索独立素材包。确认使用者允许使用外部素材。原创限定、白模对照、实物基准和要求从零建模的任务不要引入现成模型。不得将素材库模型算作当次自主建模成果。

先找当前项目的 `dist/BlenderPro-CC0/assets.json`、`BlenderPro-CC0/assets.json` 或用户明确提供的清单。也可用扩展命令「Blender Pro for TRAE: 检索建模素材」。仅在可信本机使用。未安装时说明缺少素材包，继续可独立完成的工作。无需遍历其他用户目录或联网。

在允许 Python 的环境用本技能的脚本只读检索。支持中文分类、关键词、英文名和唯一 ID。

```python
import runpy
api = runpy.run_path("/技能目录/scripts/assets.py")
index = "/素材目录/assets.json"
print(api["search"](index, "家具 椅子", limit=5))
```

用户授权插入时先核对目标 Blender 窗口、单位和放置位置。将上述路径换为实际绝对路径，通过官方 execute_blender_code 在同一段代码里载入脚本并调用。集合原点为导入时包围盒底面中心。返回的 size 是源尺寸乘缩放系数，按场景单位换算，检查落地和碰撞。

```python
print(api["insert"](index, "furniture-kit/chair", location=(0,0,0), scale=2))
```

材质示例 `pbr/Wood049`，环境示例 `hdri/venice_sunset`。这两类只追加数据块，按返回的实际名称获取。用户明确指定目标后再应用，保留原有配置。报告来源与素材 ID，说明改动及尚未核对的内容。不要擅自另存、覆盖工程或修改偏好设置。
