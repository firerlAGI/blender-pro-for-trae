# 融合记录 · 2026-12-17

0.3.0 的新增内容和验证证据见[全量资料库与实测](art-library.md)及 [TRAE CN 白模对照](../benchmarks/radio-03/README.md)。下表保留 0.2.0 的初次提取记录。

核心技能为 [blender-pro-for-trae](../.trae/skills/blender-pro-for-trae/SKILL.md)。项目只有一个美术入口，官方 Blender 插件继续提供操作工具。

| 固定版本 | 实际取用内容 | 进入本项目的方式 |
| --- | --- | --- |
| [arjun988 / 7b6c2b1](https://github.com/arjun988/blender-skills/tree/7b6c2b12b00c9774d4e504f785db32ce9761f250/.claude/skills) | blender-director、hard-surface | 改写主次形体顺序、按制造逻辑分件和按层级决定倒角的规则，去掉游戏导出和无条件执行要求 |
| [EL4CTEO / 164b01d](https://github.com/EL4CTEO/blender-skills/tree/164b01d081a3a45920402b527c0dddb4b02a3b14/skills) | blender-hardsurface-modeling、blender-asset-qa、blender-lighting-lookdev、blender-pbr-materials | 引入硬表面预设、求值网格检查；将灯光控制、贴图色彩空间与材质层次整合进参考页 |
| [RobLe3 / a2634b5](https://github.com/RobLe3/cc-blender-skill/tree/a2634b588e80265e796aa53f8ab178d75105c2af/plugin/skills) | multiview-fit-loop、reference-analysis-validator | 提取相机锁定、视图冲突与残差复测；改写轮廓验证器，仅接受相同画幅的透明遮罩，不自动拉伸 |
| [ifBars / 3f4fc0a](https://github.com/ifBars/blender-agent-studio/tree/3f4fc0a26825806beee455b7831ca56b3b70f045/plugins/blender-agent-studio/skills) | blender-art-direction-intake、blender-modeling-workflow 及其 references/staged-quality-workflow.md | 把白模与功能连接提前到表面处理之前，按证据复核，区分造型评审与技术验收 |

各上游 MIT 声明随技能保留在 [licenses](../.trae/skills/blender-pro-for-trae/licenses)。scripts/vendor 的三份 Python 文件原样来自 EL4CTEO，分别为 blender-asset-qa/scripts/{_bpyx,qa_check}.py 与 blender-hardsurface-modeling/scripts/apply_stack.py。scripts/fit_masks.py 参考 RobLe3 的 reference-analysis-validator/scripts/render_overlay_validator.py 重写。scripts/review.py 是本项目的评审适配器。

## 验证边界

- 初次试跑用路径指向主技能。VSIX 复测时，两组使用相同的按名称调用提示，只有 B 项目带完整技能包。未对两组作品施加额外修饰符，也未给 B 组预制模型。记录 UI 读取与实际执行分开，插件可见不等于已调用。
- 工艺脚本上游面向 Blender 5.2/5.3。本机 4.5.3 LTS 已单独测试 midpoly 的重复调用与此次样本的网格检查，未验证全部预设。alpha 遮罩测试属于工具自检，不是白模优劣证据。
- 本地服务器按 TRAE 固定版本 2.2.4 启动。使用独立场景，不永久注册 Add-on，不替换 TRAE 的原版插件。离线复拍进程不写回建模文件。
