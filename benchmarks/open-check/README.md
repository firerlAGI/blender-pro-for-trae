# 开源方案核验 · 2026-12-17

**优先把装配连接检查放到保存前，同时给第四次执行留出保存机会。** 这次用[上一轮收音机对照](../radio-03/README.md)的四个保存件与两个回放件做离线实验。没有重跑 TRAE、替换官方插件、改动 0.3.0 技能或原有模型。修正副本不能计入原试验评分。

## 1. 量出间隙，再检查整个组件能否接到主体

[FCL](https://github.com/flexible-collision-library/fcl) 提供三角网格最短距离和碰撞查询。本次通过 [python-fcl](https://github.com/BerkeleyAutomation/python-fcl) 0.7.0.11 在独立 Python 环境运行。[FCL 许可](https://github.com/flexible-collision-library/fcl/blob/master/LICENSE)和 [Python 绑定许可](https://github.com/BerkeleyAutomation/python-fcl/blob/master/LICENSE)均为 BSD 系列。未打包第三方二进制。

[检测脚本](../../tools/check_assembly.py)用 Blender 4.5.3 LTS 后台导出求值后的世界坐标三角网格。以对象为节点，表面间距不超过整机最长轴尺寸的 0.05% 就连边，取对象数最多的一组作为主体候选。记录每个对象的最近邻和各组到主体的距离。可检查多个零件彼此连接却整体离开机身的情形。容差沿用前测的相对比例，距离以实际顶点跨度归一化。碰撞距离记零，不区分合理嵌入与过度穿插。

| 样本 | 原始连接组大小 | 核验与试修结果 |
|---|---|---|
| 首轮 V3A1、V3B2 回放 | 40、35，各一组 | 连接检查不能替代共面检查，V3B2 仍有 8 项共面冲突 |
| 第二轮 V3A2 | 48，一组 | 另用 ifBars 脚本定位到 Dial_Face 的 20 个退化面和 20 条零长边 |
| 第二轮 V3B3 | 27 + 5 | 旧网格检查零警告，表盘的 5 个对象自成一组。背板到面板最近间距约为机宽的 0.099%。调整后 32 个对象连为一组，零错误、零警告 |
| 第三轮 V3A3 | 18，一组 | 提手内部的非流形边和共面问题仍需原网格检查 |
| 第三轮 V3B4 | 49 + 5 个单件 | 5 根格栅各自距扬声器悬边约为机宽的 0.219% 至 0.239%。饰圈存在 0.026% 间隙，低于本次容差。调整后 54 个对象连为一组，原网格检查的 6 项悬空错误消失，仍有 3 条背向贴面警告 |

[原始距离数据](before.json) · [调整后数据](after.json) · [定向试修脚本](fit_trial.py) · 第二轮修正副本（本地 `dist/open-check/V3B3-fit.blend`） · 第三轮修正副本（本地 `dist/open-check/V3B4-fit.blend`）

试修使用人工确定的方向与位移。V3B3 整组表盘沿 Y 移动 −0.00065，V3B4 格栅与饰圈分别沿 Y 移动 +0.0015 和 +0.00032，单位为场景坐标。两件均保留独立可编辑零件。重新打开后，第三轮五根格栅均测到与悬边相交，格栅中央截面后方的间距中位数从机宽的 2.05% 降到 1.75%。两份正面剪影的透明度通道与原件逐像素一致。结果只验证这两个渲染白模的连接，不证明可制造性或通用自动修模能力。

**使用限制**　悬浮式设计、应有活动间隙的机构、多主体场景需要指定预期连接与例外。单个对象中包含多个独立网格岛时，对象级图可能漏报。原有 EL4CTEO 网格检查、目视评审和装配图应一起保留。当前脚本面向小型道具，对象数增长时最坏情况下需要两两检查。

## 2. 复用已归档的专用工具

- [ifBars 的拓扑定位脚本](https://github.com/ifBars/blender-agent-studio/blob/3f4fc0a26825806beee455b7831ca56b3b70f045/plugins/blender-agent-studio/skills/blender-asset-validation/scripts/diagnose_topology.py) 已在项目源归档内，[MIT](https://github.com/ifBars/blender-agent-studio/blob/main/LICENSE)。本次直接运行原脚本，取得 40 项[带位置的诊断](ifbars.json)。索引属于求值后网格，不能直接按该索引删除原始顶点。
- 同项目的 [inspect_attachments.py](https://github.com/ifBars/blender-agent-studio/blob/3f4fc0a26825806beee455b7831ca56b3b70f045/plugins/blender-agent-studio/skills/blender-asset-validation/scripts/inspect_attachments.py) 需要预先定义顶点锚点，适合跨帧跟踪。它没有计算任意静态零件间的最小距离，因此本轮选用 FCL。

## 3. 在 165 个模块中选择相关指导

[Skill Selection Assistant](https://github.com/lhz1315937650/skill-selection-assistant) 采用分级筛选、按需读取与检索回退，[MIT](https://github.com/lhz1315937650/skill-selection-assistant/blob/main/LICENSE)。参照这种方法，用 [SQLite FTS5](https://sqlite.org/fts5.html) 对本项目的 165 个中文标题做了[独立小试](route_trial.py)。按相邻汉字对检索，要求预定目标全在前三条。六条示例中仅标题命中 3 条，为四个模块补充任务词后命中 6 条。[原始排序](route.json)里仍有无关条目。

这些标签是针对同一批例子手写的，不能当作独立准确率，也没有运行上游完整路由器。建议给主文补充适用场景、失败表现和排除词，按阶段只送入一两篇，再用没有参与编写标签的新题测试。

## 4. 预留保存次数

[LangChain 工具限次中间件](https://github.com/langchain-ai/langchain/blob/master/libs/langchain_v1/langchain/agents/middleware/tool_call_limit.py)提供按工具和会话计数的实现，[MIT](https://github.com/langchain-ai/langchain/blob/master/LICENSE)。[Blender Asset MCP 的保存实现](https://github.com/yi00it/blender-asset-mcp/blob/0fb15af9243c529c8d67e3f88fee67772af78a8d/blender_extension/handlers/files.py)采用工作区检查点副本，[MIT](https://github.com/yi00it/blender-asset-mcp/blob/main/LICENSE)。可参考两者的机制，继续使用官方 Blender 插件。

[历史调用回查](route.json)显示 V3A2、V3B4 在第 5 次执行才出现保存代码。直接截断第 5 次会丢掉这两件成果。可按 [TRAE 项目 Hook 文档](https://docs.trae.cn/ide_hook-configuration-reference)在 PreToolUse 匹配目标 MCP 工具，按任务计数，第三次前提醒合并检查和修正，第四次预留给最终核验与保存。需要预先定义可靠的保存动作，不能靠搜索脚本中的保存函数名断定落盘。最后检查新文件能否重开。首轮两组超时只执行两次，另需按剩余时间提前收尾。以上是方案设计，本次没有写入 Hook，尚未实测能提高交付率。

## 复核步骤

在仓库根目录准备 Blender 和独立 Python 环境。本次使用 macOS arm64、Python 3.9.6、NumPy 2.0.2、python-fcl 0.7.0.11。原件目录可从原始实验包（本地 `dist/radio-03/radio-models.zip`）解压得到。示例中目录为 work/trials。新输出目录需不存在。

```sh
python3 -m venv work/fcl-check
work/fcl-check/bin/python -m pip install python-fcl==0.7.0.11 numpy==2.0.2
work/fcl-check/bin/python benchmarks/open-check/test_distance.py
work/fcl-check/bin/python tools/check_assembly.py --blender blender work/trials/V3B3/result.blend work/trials/V3B4/result.blend
python3 benchmarks/open-check/route_trial.py
blender -b --factory-startup --disable-autoexec work/trials/V3B4/result.blend --python-exit-code 1 -P benchmarks/open-check/fit_trial.py -- work/recheck/V3B4
blender -b --factory-startup --disable-autoexec work/recheck/V3B4/result.blend --python-exit-code 1 -P .trae/skills/blender-pro-for-trae/scripts/review.py -- work/recheck/V3B4/review
work/fcl-check/bin/python tools/check_assembly.py --blender blender work/recheck/V3B4/result.blend
```
