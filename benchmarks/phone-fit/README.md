# iPhone 18 Pro Max 外观还原与独立复测

> 下文保留当时的测试指令。当前版本请用 `/blender-pro-for-trae`。

交互复测页（本地 `dist/phone-fit/compare.html`） · [旧版对照](../phone-18/README.md) · 独立精模（本地 `dist/phone-fit/iPhone18ProMax.blend`） · [精模检验报告](study-checked.json) · [通用测量方法](../../.trae/skills/blender-pro-for-trae/references/metrology.md)

## TRAE 实跑与离线复查

2026 年 12 月 18 日。把 0.6.0 的 VSIX 解包，通过随包的项目初始化程序建立新项目。核对启用的 454 个技能文件，未放入机型生成器、评分表、既有成品或历史地标资料。TRAE CN 新会话使用 deepseek-v4.1-flash-1214，在独立的 Blender 4.5.3 空文件中运行一次 `/blender-art-studio 做一个 iPhone 18 Pro Max`。约 14 分钟后直接取其 result.blend，未作人工修模。启动时 uvx 路径一度不可用。TRAE 使用命令行连接已有的官方 Blender 插件，耗时含排障、查资料和重试。没有开启可选项目 MCP。没有添加第二条提示。[会话工具记录](events.json) · 原始产物（本地 `dist/phone-fit/Trial.blend`） · [几何复核](Trial-report.json)

![左为 0.4.0，右为 0.6.0，无机型预设](preview/pair.png)

模型在预览后自行修正了三摄的左右方向，并将两枚音量键分开。背视三颗镜头的纵向偏差为 +7.13、+7.29、+7.21 毫米，整体偏低。圆心最大误差变小，但其中两颗的定位误差比 0.4.0 大。背面标志方向已修正，正面只有渐变屏幕、开孔和边框。相机平台的外形、边缘衔接和底部细节仍有明显误差。镜片高度按照其外玻璃件的最高面测量。内部镜芯另高出平台 0.62 毫米，装饰圈最高处为 1.55 毫米，均未达到外玻璃 2.11 毫米的目标。

### 为什么原来的 11 项自检全通过

[原始自检项](session-probes.json)从执行代码中提取，只代表 TRAE 当时选用的依据。其中有其他代产品的保护盖尺寸、根据图像反推的间距以及标注为估算的宽度。它量了左右镜头间距，没有量整组相对主体的位置。厚度还选用了框架面，漏掉下盖多出的 0.055 毫米。

用同一个保存的文件和原来 11 个探针[离线重放](replay.json)，0.6.0 工具显示 11 项符合。为验证 0.6.1，人工根据每项来源分类并声明关键定位对象，没有更换原来的数值或容差。新版返回 3 项符合、8 项未核，整体位置未核。另用图纸标注与正交基准对保存的模型实测，才查出上述位置偏差。0.6.1 只做了离线复测和随机零件测试，尚未独立完成一轮 TRAE 生成。软件不能自动保证来源或选面的正确性。

## 如何区分插件能力和专用模型

- 通用版在任务当下查找资料，分清视图方向、基准和物体层级。一个独立的 [Blender 测量工具](../../.trae/skills/blender-pro-for-trae/scripts/measure_geometry.py)能根据当次指定的网格和测量方向比较尺寸。它不会自动识别零件、证明来源真实或决定用户要哪一个版本的外观。
- [独立精模生成器](recipe/build.py)事先写入了这款设备的尺寸和造型，用来展示目标。复现时可在根目录运行 `node benchmarks/phone-fit/display.cjs`，用 Chrome 和 playwright-core 生成示例屏幕贴图 `recipe/face.png`，也可自备有权使用的贴图。它和本目录的评分文件都不进入测试项目。早期含专用脚本的试验包已退出分发，未用它生成任何插件成绩。
- 之前广州塔实验的资料表曾在技能中直接可读。当前 VSIX 的手动查阅菜单保留这一历史案例，但「启用美术增强」和「新建对照组」不把该表写入项目。本轮使用 VSIX 建立的新项目。这个隔离措施不代表基础语言模型从未见过被测设备。
- 对照用同一个题目进行回归。要评估泛化能力，应在冻结插件后另选未参与开发的实物，保留生成时可查证的参考，把验收表和人工参考模型放在测试项目外，并对每个模型多次独立取样。

## 图纸与测量

按[苹果的配件工程图第 1 张](https://developer-mdn.apple.com/download/files/accessories/dimensional-drawings/iphone-18-pro-max.pdf#page=2)确定长、宽、厚、平台和镜头层差、镜筒圆心与开孔。配色参考[苹果技术规格](https://www.apple.com.cn/iphone-18-pro/specs/)。审阅的文件 SHA-256 为 `8458380842633055573bc6656fc3b8547d4f7a576d34a90f4414f6c995488e99`。图纸上的禁入区不直接当作实体。

[复测脚本](measure.py)读取保存后的 Blender 求值网格。先确认[模型坐标](frames.json)和[零件对应](parts.json)，从背面左上角量各个圆心，比较镜头外侧两颗和靠近中线的一颗。配对根据三角形拓扑，不按残差最小重新排序。以两轴偏差的欧氏距离衡量中心位置，另列前面板到下盖的厚度和两层突起高度。容差 0.03 mm 是本地数字回归标准，不代表苹果制造公差。与上一轮 11 个粗核查项的口径不同，不合并打分。对照页复用[同一套相机与棚灯](../phone-18/render.py)，按各自机身长度统一构图。

| 已有模型 | 主体厚度 | 平台凸起 | 镜片凸起 | 三摄最大中心偏差 |
|---|---:|---:|---:|---:|
| [原版](A-report.json) | 8.75 | 0.85 | 1.33 | 48.02 |
| [0.4.0](B-report.json) | 7.47 | 1.30 | 0.90 | 8.74 |
| [0.6.0](Trial-report.json) | 8.805 | 1.82 | 0.52 | 7.78 |
| [独立精模，已知答案](Study-report.json) | 8.75 | 2.78 | 2.11 | < 0.01 |

![左为 0.4.0，右为独立精模。绿色圆环为图纸值，橙点为实测](preview/study-comparison.png)

独立精模采用带 SIM 卡槽的冰川蓝外观、原创示意锁屏。按工程图的外轮廓点和剖面插值，分层建造三摄、闪光灯、测距传感器、五个侧键和底部接口。159 个网格，复开文件后 [80 项](recipe/audit.py)检查通过。只检查选定尺寸、非流形边、退化和有向体积。没有验证内部光路、电子元件、全部装配干涉、颜色精度、玻璃涂层或真机加工偏差。不能据此认定成品与样机完全一致。

## 测量工具的独立试验

安装包冻结后，[测试程序](unseen.py)在 Blender 中按新种子生成 12 组零件，变换父级方向、非均匀缩放、阵列修改器和单位。先核对解析尺寸，再平移一个零件。所有注入偏移都被检测到。测试程序按读数移回，再隐藏一个零件，核验结果变为未核。[逐次记录](unseen.json)可重放。自动移回是测试程序的动作，这个试验只验证测量。

在仓库根目录用 Blender 4.5.3 后台运行以下命令可复核已保存样例。保留原始输出，重建请在仓库副本中使用 build.py。

```sh
blender -b --factory-startup --disable-autoexec dist/phone-fit/iPhone18ProMax.blend --python-exit-code 1 -P benchmarks/phone-fit/verify.py
blender -b --factory-startup --disable-autoexec dist/phone-fit/iPhone18ProMax.blend --python-exit-code 1 -P benchmarks/phone-fit/measure.py -- Study
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P benchmarks/phone-fit/unseen.py -- .trae/skills/blender-pro-for-trae 4036474953
```
