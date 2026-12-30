# Blender Pro for TRAE · 授权与来源

Copyright © 2026 Blender Pro for TRAE contributors

项目原创代码和文档（含技能指引）采用 GNU General Public License 第 3 版或任何后续版本（SPDX `GPL-3.0-or-later`），按许可证条款提供，不附带任何担保。完整条款见仓库根目录及项目技能的 `LICENSE`，或 VSIX 中的 `extension/LICENSE.txt`。项目源码见 [Blender Pro for TRAE](https://github.com/firerlAGI/blender-pro-for-trae)。

## 第三方材料与改动记录

以下版权行依照各项目所附许可证列出，仓库账号与版权人名称可能不同。

- A · Copyright (c) 2026 blender-skills contributors
- E · Copyright (c) 2026 EL4CTEO
- R · Copyright (c) 2026 RobLe3
- I · Copyright (c) 2026 Bars

`references/library/` 中的上游文献和 `scripts/vendor/` 中的上游代码保留各自的 MIT 许可。每篇文献注明原文链接和提交版本。分发相关材料时请保留相应的版权及许可声明。

| 索引 | 来源与固定版本 | 采用的材料 | 许可原文 |
| --- | --- | --- | --- |
| A | [arjun988/blender-skills](https://github.com/arjun988/blender-skills/tree/7b6c2b12b00c9774d4e504f785db32ce9761f250) | 美术指导、造型等参考文献 | [MIT](licenses/arjun988.txt) |
| E | [EL4CTEO/blender-skills](https://github.com/EL4CTEO/blender-skills/tree/164b01d081a3a45920402b527c0dddb4b02a3b14) | 参考文献、`_bpyx.py`、`apply_stack.py`、`qa_check.py`、`camera_frame.py`、`build_pbr_material.py`（含 Blender 4.x 节点兼容改动） | [MIT](licenses/EL4CTEO.txt) |
| R | [RobLe3/cc-blender-skill](https://github.com/RobLe3/cc-blender-skill/tree/a2634b588e80265e796aa53f8ab178d75105c2af) | 参考文献、多视角拟合与轮廓比对方法 | [MIT](licenses/RobLe3.txt) |
| I | [ifBars/blender-agent-studio](https://github.com/ifBars/blender-agent-studio/tree/3f4fc0a26825806beee455b7831ca56b3b70f045) | 参考文献、`lathe_mesh.py` | [MIT](licenses/ifBars.txt) |

### 改动与文件对应关系

- 文献按专业重新编索引，移除技能元数据，调整文件名和相对链接。416 篇采用引文格式，7 篇宿主配置与上游评测资料以标明来源的中文摘要呈现。原始文件的 SHA-256 见[源文件清单](https://github.com/firerlAGI/blender-pro-for-trae/blob/v0.9.2/research/art-sources.json)。
- E 的 `_bpyx.py`、`qa_check.py`、`apply_stack.py` 和 `camera_frame.py` 以及 I 的 `lathe_mesh.py` 原样保留。E 的 `build_pbr_material.py` 仅增加 Blender 4.x 缺少节点树时的初始化逻辑。详见[脚本来源](scripts/vendor/README.md)。
- `scripts/fit_masks.py` 参考 R 的 `reference-analysis-validator/scripts/render_overlay_validator.py` 改写，要求输入相同画幅且已配准的透明遮罩。`scripts/fit_views.py` 借鉴 R 的共享轴、定位点与拟合流程。参考资料在[融合记录](https://github.com/firerlAGI/blender-pro-for-trae/blob/v0.9.2/research/integration.md)中列明。

外部软件、依赖、品牌标识和引用的第三方资料各自遵循原有条款。实验图片和模型不在上述原创代码和文档的授权范围内。本项目独立维护，与 Blender 和 TRAE 官方无隶属关系。

## 人物库 0.15.0 RC1 · 2026-12-30

- [MakeHuman 与 MPFB 的资产说明](https://static.makehumancommunity.org/about/license.html)及[CC0 1.0 全文](licenses/MakeHuman-ASSETS.md)。底模来自 MPFB2 内的 MakeHuman HM08，另有 MakeHuman 的 17 个形变目标。只提取图形资产。四组成年样本做线性混合，重排顶点、整理拓扑、UV、关节与辅助衣面，合并双侧颧骨目标。保留原持有人信息见下。未引入 MakeHuman 程序代码。
- [MediaPipe](https://github.com/google-ai-edge/mediapipe) 仅作为测量参照。标准脸的坐标通过眼角归一化，只保留八个比值，见 studio.json。附[上游仓库许可原文](licenses/MediaPipe-Apache-2.0.txt)。没有分发其标准脸网格、程序或模型权重。
- [逐文件来源、Git blob 标识和派生数据校验值](scripts/human/provenance.json)。上游链接可随分支改变，文件版本用 blob 核对。项目 GPL 声明不改变第三方资料各自的许可。
- 相对 0.14 RC1 修改 character.py、figure.py、hair.py、finish.py、SKILL.md 和 references/human.md，新增 collection15.py、wardrobe15.py、来源记录与包说明。新增配方、参数化形变、材质、发丝、镜框与服装细节由项目代码生成。每个工程在 Blender 文本区内含 Sources.txt。

Blender Pro for TRAE 0.15.0 RC1 | Character sources | 2026-12-30
Original program and procedural additions: Blender Pro for TRAE contributors, GPL-3.0-or-later.
https://github.com/firerlAGI/blender-pro-for-trae
MakeHuman HM08 mesh, helpers, UV and joints via MPFB2, plus MakeHuman target data. CC0-1.0.
https://creativecommons.org/publicdomain/zero/1.0/
https://github.com/makehumancommunity/mpfb2/blob/master/src/mpfb/data/3dobjs/base.obj
Git blob d26635e9326e3cca30778fd7b9c00062b03cce09
Targets https://github.com/makehumancommunity/makehuman/tree/master/makehuman/data/targets
Original copyright (C) 2014 Manuel Bastioni (targets)
Copyright (C) 2020 Data Collection AB, https://www.datacollection.se
Copyright (C) 2020 Joel Palmius
Copyright (C) 2020 Jonas Hauquier
Modifications: extracted, mixed and reindexed mesh data, fitted body and face, custom hair,
materials, clothing, accessories and skeleton. Local inputs: figure.npz and hm08.npz.
MediaPipe Authors, canonical face geometry, Apache-2.0 project. Eight measured ratios only.
https://github.com/google-ai-edge/mediapipe/blob/master/mediapipe/modules/face_geometry/data/canonical_face_model.obj
Git blob 0e666d1c4e75949d1639c2bcf347a38da4834164. No MediaPipe mesh, code or model weights included.
See NOTICE.md, scripts/human/provenance.json and licenses/ in the accompanying source.


## 0.16.0 RC1 · 2026-12-31

本版在 0.15 RC1 上新增 collection16.py、detail16.py 与 tailor16.py，修改 character.py、figure.py、hair.py、rig.py、audit.py、credits.txt、provenance.json、指引和版本说明。新增的面部配方、程序化皮肤、发丝、裁片和细节采用项目的 GPL-3.0-or-later。没有重新分发新的第三方模型、权重、代码或贴图。旧版 CC0 人物图形数据、测量参考和第三方声明均沿用，逐文件来源、许可原文和版权归属见上文。每个新增工程在 Blender 的 Sources.txt 文本数据块保留来源摘要。工程样例与预览沿用原项目的样例范围，未另行变更许可。
