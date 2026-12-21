# Blender Pro for TRAE 0.3.0 · 提取与实测

[统一入口](../.trae/skills/blender-pro-for-trae/SKILL.md) · [中文检索](../.trae/skills/blender-pro-for-trae/references/library/index.md) · [原文与脚本清单](art-sources.json)

## 覆盖范围

本次按四个固定提交的下列技能根目录盘点。每个一级专业目录的 SKILL.md 算一篇主文，配套文档、上游自测与脚本不重复算作专业模块。arjun988 的 .cursor 对应目录与 .claude 的 270 个文件对象逐个相同。RobLe3 以 plugin/skills 为准，不另计旧版单发线框包。ifBars 以插件技能目录为准。

| 来源 | 固定提交 | 技能根目录 | 主文 | 全部 Markdown | Python 文件 |
|---|---|---|---:|---:|---:|
| arjun988 | 7b6c2b1 | .claude/skills | 95 | 270 | 0 |
| EL4CTEO | 164b01d | skills | 28 | 47 | 78 |
| RobLe3 | a2634b5 | plugin/skills | 30 | 57 | 28 |
| ifBars | 3f4fc0a | plugins/blender-agent-studio/skills | 12 | 49 | 36 |
| 合计 | | | 165 | 423 | 142 |

- **直接使用**。在 TRAE 新对话中调用 `/blender-pro-for-trae`。入口根据任务选择中文流程。产品、风格、角色、环境、动作、工艺、材质、参考、返修均有对应的检查依据。做产品白模时先读产品页，第一轮只建立大形和功能区。确认体块与连接后再做细节，复拍在保存前完成。
- **按需查阅**。13 类中文索引可通过命令面板「Blender Pro for TRAE: 查阅美术方法」搜索。资料库索引覆盖 423 篇 Markdown。其中 416 篇保留正文引文，另有 7 篇宿主配置或上游评测资料改用中文摘要，原文均链接到固定提交。移除上游技能的宿主元数据，改为带出处的引文，主文改名 guide.md。正文主要是英文。文献中的外部服务、MCP、路径、发布流程和上游测试结论不能视作当前插件能力。
- **离线研究**。原始归档保留上述目录的 Markdown、Python、JSON、TXT、TOML 共 581 个源文件及 MIT 声明，逐件 SHA-256 见[清单](art-sources.json)。Python 数量包含重复依赖、示例和上游测试。归档无需安装。未引入媒体、宿主配置、TS 运行器、附加服务器或其他插件。未经适配的脚本未挂入自动执行流程。

## 接入的工具与证据

| 能力 | 来源和改动 | 本轮验证 |
|---|---|---|
| 截面回转 | ifBars 的 lathe_mesh 原文件 | 生成杯壁、内腔、足圈与碟，检查闭合与方向 |
| 相机覆盖 | EL4CTEO 的 camera_frame 原文件，共用同版 _bpyx | 正交取景、裁切反例、成片透视取景 |
| 材质 | EL4CTEO 的 build_pbr_material，仅在 Blender 4.x 缺少节点树时启用节点 | 喷漆、铜、玻璃节点属性及杯具陶瓷和黄铜色材质 |
| 多视图与定位点 | 参考 RobLe3 的共享轴、拟合和定位点流程，新增 fit_views.py | 合成遮罩的共享高度冲突、偏移方向、未测点、非法输入。需要 Pillow 与预先配准的遮罩 |
| 原有硬表面与复查 | EL4CTEO 的 apply_stack、qa_check 和本地 review.py | midpoly 重复调用，隔离进程重开杯具并对可见主体执行网格检查 |

[操作示例](../.trae/skills/blender-pro-for-trae/references/helpers.md) · [参考还原](../.trae/skills/blender-pro-for-trae/references/fit.md) · [独立评审](../.trae/skills/blender-pro-for-trae/references/critique.md)

## 杯具集成样例

用[复现脚本](../tests/cup_study.py)生成可编辑场景、取景数据与渲染图。下图来自后续的[视口实测](../benchmarks/live-07/README.md)。

![杯具视口预览](../benchmarks/live-07/preview/auto.png)

Blender 4.5.3 LTS 本地离线样例。杯身、杯把、碟分别保留为可编辑对象。白模看握持负空间和杯底落点，调整杯把端部以贴合弯曲杯壁，着色后核对口沿亮带与内外釉分界。以相同最终机位输出白模和成片，复查排除布景地面。三件均无开边、退化面、零长边和非流形边。检测器提示足圈与碟面有 384 对背向贴合三角面，保留独立器物的接触。杯把采用嵌入式分件，未做单一实体的制造验证。

杯具由本地 Python 构造，未使用 TRAE 生成。测试覆盖扩展命令模拟、A/B 目录隔离、链接、两套打包内容、归档校验和部分 Blender 工具。

另有 [TRAE CN 收音机白模对照](../benchmarks/radio-03/README.md)。第二轮增强组的工具详情确认调用了 0.3.0 项目技能，读取了产品与造型指导，并在预览后改动了旋钮和刻度。统一题目明确提及技能名称。本次没有验证不点名时的自动调用、跨题材稳定性或全部上游脚本。

## 复现

日常构建不依赖联网或上游检出。重新提取时将固定提交的四个 Git 仓库放在 work/repos 下，以作者名作目录名。运行 `python3 tools/extract_art.py` 生成库、适配的三个助手、清单和原文包。中文标题维护在 tools/art_topics.txt。若上游目录集合变化，脚本会拒绝漏项。发布前按顺序执行下列检查。示例输出目录必须不存在。

```sh
python3 tools/package.py
python3 -m unittest discover -s tests -p 'test_*.py'
node --test tests/extension.test.js
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P tests/stack_smoke.py
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P tests/art_smoke.py
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P tests/cup_study.py -- work/new-cup --clay
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P tests/cup_study.py -- work/new-cup-color
```
