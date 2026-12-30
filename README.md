# Blender Pro for TRAE

**[下载人物版 0.16 RC1（VSIX）](https://github.com/firerlAGI/blender-pro-for-trae/releases/download/v0.16.0-rc.1/blender-pro-for-trae-0.16.0-rc.1.vsix)** · [版本说明与 SHA-256](https://github.com/firerlAGI/blender-pro-for-trae/releases/tag/v0.16.0-rc.1) · [稳定版 0.12.1（不含人物库）](https://github.com/firerlAGI/blender-pro-for-trae/releases/tag/v0.12.1) · [从源码构建](CONTRIBUTING.md)

Blender Pro for TRAE 是一款独立开发的 **TRAE CN 桌面端 IDE 扩展**。在 TRAE 里输入创意，扩展可配合当前模型完成选稿、分镜和三维动画，输出 MP4 和可编辑的 Blender 工程。它也能帮助你按照片拆分模型、检查轮廓与装配间隙，并从多个角度复查白模。TRAE 官方 Blender 插件负责连接和操作当前场景。

## 0.16 RC1 · 在 TRAE CN 创建可编辑人物

在空项目里生成穿着服装的成人全身模型，保留 49 根 FK 骨骼、20 个面部控制和四视图。可从 20 套造型开始，单独选择脸型、身材、发型、衣裤和肤质。生成器使用本机 Blender 自带的 Python 与 NumPy，无需下载推理权重。TRAE 对话仍需可用的模型服务。

![人物库新增造型](benchmarks/human-016/full.jpg)

安装人物版并启用项目技能后，在 TRAE CN 新建 Agent 对话，选择 `/blender-pro-for-trae`，试试下面这句话。也可[下载候选版源码](https://github.com/firerlAGI/blender-pro-for-trae/archive/refs/tags/v0.16.0-rc.1.zip)，解压后直接打开含 `.trae` 的仓库根目录。

> 做一个扎栗色双辫、有雀斑、穿松绿连帽衫的成年人，用 Maple 模板，另存为新工程。

本地验证环境为 Windows 和 Blender 5.3.0。20 套预设和 1 个换装样例已生成并重开。没有测试所有动作、搭配或 TRAE 自动选参。尚无 IK、完整口腔、布料与发丝动力学。

[全部人物与命令行参数](.trae/skills/blender-pro-for-trae/references/human.md) · [近景、换装对比和验证方法](benchmarks/human-016/README.md) · [源数据与许可](.trae/skills/blender-pro-for-trae/NOTICE.md)

## 在 TRAE CN 中安装

1. 下载上方的 **0.16 RC1**，在 TRAE CN 的 IDE 窗口选择「扩展 → ··· → 从 VSIX 安装」，选择下载的文件，按提示重新加载窗口。扩展管理器显示 0.16.0，描述中标明 RC1。
2. 打开新的可信本地项目，运行命令 **Blender Pro for TRAE: 为当前项目启用美术增强**。已有同名项目技能不会被覆盖。旧项目请先备份并移走原来的 `.trae/skills/blender-pro-for-trae` 目录，再启用新版。
3. 在新对话里选择技能并发送上方示例。需要操作当前场景时，请连接官方 Blender 插件。[更多安装与升级说明](extension/README.md)

也可以把下面这句话发给 TRAE。

```text
请安装 https://github.com/firerlAGI/blender-pro-for-trae/releases/tag/v0.16.0-rc.1 的人物版 VSIX，在当前项目中启用它，保留已有自定义技能。
```

## 一键成片 · 0.12.1

在 TRAE 打开可信的本地项目，选 **MiniMax-M4**。安装 0.12.1 VSIX 后，运行 **Blender Pro for TRAE: 一键成片** 命令，填写创意并把复制的指令发送一次。已有模型时，可以右键可信的 .blend 选择「一键成片」。也可以在已有本版项目技能的新对话直接输入

> /blender-pro-for-trae 一键成片。用一颗橙球和两扇蓝门拍 8 秒无对白动画，讲一个关于信任的故事。你自主选稿、分镜并在当前项目新目录制作 MP4 和可编辑工程。

在创意里写明 **纯画面**，模型会在启动时加 `--visual-only`。构图不为字幕留空，插件跳过标题和字卡，验收时确认 MP4 只有一条视频轨。模型自带的标识和纹理保持原样。仅要求无配音时仍可指定字幕。

TRAE 里的模型分别提交三套故事、差异与排名、入选分镜和逐镜动作。每步都记在项目里。随包工具计算帧号、驱动相机和演员、合成标题，在独立的后台 Blender 进程制作动画，核实 MP4 帧数与时长。不会改动打开的场景。已有静态模型请提供可信、贴图已打包的独立 .blend，并说明需要排除的地面等网格。没有素材时可用基本几何体。默认输出静音视频。

需要本机 Python 3.9+、Blender 4.5、带 libx264 的 FFmpeg 和同目录的 ffprobe。模型由 TRAE 选择，扩展不单独请求模型服务。遇到模型服务中止可从已提交的步骤继续。后台已启动时渲染可独立完成。[MiniMax-M4 单指令成片记录](benchmarks/director-012/README.md) · [成片指南](.trae/skills/blender-pro-for-trae/references/film-run.md) · [故障恢复与限制](extension/README.md) · [测试方法](CONTRIBUTING.md)

## 影视编导与预演

在命令面板选择 **Blender Pro for TRAE: 影视编导**，选择工作范围，填入一句创意，粘贴到 TRAE 对话。当前项目已启用新版技能时也可以直接输入下面这句话。

> /blender-pro-for-trae 给一台分拣机器人拍一段 8 秒无对白短片，让人相信它有自己的心事。故事由你决定，先做到预演。

从零创作时，当前模型先写三套故事，拿掉灯光、运镜和口号，再逐对互换关键动作，仍能讲通的重写。它按切题、因果、记忆点和可拍性分别排名，工具汇总名次，只把入选故事交给分镜。给定剧本、分镜或只改片时会保留原意。

官方 Blender 插件把关键剪点拍进独立场景。已有分镜可右键 `director.json` 选择「用分镜文件预演」。打开预演目录的 `index.html` 可查看各案和取舍，从故事的铺垫、转折、结果跳到具体镜头，标记补拍并导出意见。改稿时保留原稿并校验锁定镜头。抽帧预览适合判断构图，连续预演才能复核动作节奏。

[使用方法](.trae/skills/blender-pro-for-trae/references/film-direction.md) · [MiniMax M4 选稿实测](benchmarks/director-011/iphone17/README.md) · [三案评选与五秒预演](benchmarks/director-011/README.md) · [TRAE 实测《月亮是镜头》](benchmarks/director-010/README.md) · [可运行分镜](.trae/skills/blender-pro-for-trae/references/director.example.json) · [构建与测试](CONTRIBUTING.md)

## 同题对照 · iPhone 17

![青雾蓝色 iPhone 17 正面和背面斜视图，左侧仅用 TRAE 官方 Blender 插件，右侧加用 Blender Pro for TRAE 并追加精修](benchmarks/iphone17/preview/overview.png)

两组都用 MiniMax-M4，参考同一张产品照和同一份尺寸图，从空场景制作青雾蓝色 iPhone 17。左侧只用 TRAE 官方 Blender 插件，右侧加用 **Blender Pro for TRAE** 并追加精修。两组渲染时使用相同的机位和灯光。

两个模型的机身尺寸相同，后置镜头环外径却相差 **1.20 毫米**，左侧为 14.80 毫米，右侧为 16.00 毫米。[查看双摄特写](benchmarks/iphone17/preview/lenses.png)

两组的提示词和返工次数有细微的不同。

## 0.9.2 角色验收与悬空部件检查

同一场景保留首次建模标准。省略上一份报告、重新加载脚本或重开带基准的文件，都要沿用原方案。检查还会追踪每块可见网格与主体之间的表面接触，指出悬空部件。获准另存成品时，技能通过 save_reviewed 复测并写入新副本。只读评审使用 audit_scene。

该流程不会接管 Blender 的其他保存操作。检查范围为当前视图层中参与渲染的几何，连接通过后仍需看图判断五官、位置、材质与角色相似度。已有项目技能保留原样。 [查看实测记录](benchmarks/character-092/README.md)

## 0.9.1 角色还原与返工

用 `/blender-pro-for-trae` 点名角色时，先依据同一版本的参考图确定正侧轮廓，再在白模和交付前两次切取主体网格。偏差超出约定范围时先修形，复测时沿用原来的目标。网格通过后还要对照正面、侧面和斜面。缺少依据或检查没通过时只能标为草稿。

检查在项目技能调用时生效，不会接管 Blender 全局保存。新启用的项目带有此流程，升级扩展会保留已有项目里的技能副本。 [查看回归测试](benchmarks/character-091/README.md)

## 单张照片建模 0.9.0

连接官方 Blender 插件，在支持看图的 TRAE 对话中附上一张照片，输入「/blender-pro-for-trae 按这张照片建模，给我看原角度和侧面」。已知总高度时一并告诉助手。也可以在项目里右键图片，选择「Blender Pro for TRAE: 按照片建模」，把复制的指令粘贴到对话。扩展不会安装或下载模型。

助手识别部件和视角，通过 Blender 脚本生成可编辑网格、核对投影偏差。干净背景下的正拍瓶罐可直接提取轮廓。单图无法核实背面和纵深，未给尺寸时只恢复相对比例。[单图建模方法与限制](.trae/skills/blender-pro-for-trae/references/photo.md)

## 纹理还原与浮雕建模 0.8.1

在「Blender Pro for TRAE: 查阅美术方法」中搜索「纹理还原与浮雕建模」。用同一条纹样比较印花、凹凸贴图和几何起伏。后台脚本可按材质槽检查渲染 UV，并生成左右换光、灰模和低角度对照。

[回纹样片与青花瓷复查](benchmarks/texture-081/README.md) · [建模与验证方法](.trae/skills/blender-pro-for-trae/references/texture.md)

## 离线建模素材库 0.8.0

独立 CC0 素材包收录 4,764 个 Kenney 低多边形模型集合、46 套 ambientCG 材质和 15 套 Poly Haven 环境光。按源文件统计，包含同系列变体。按[构建说明](tools/assets/README.md)生成或解压 `BlenderPro-CC0.zip`，打开其中的 `index.html` 可查看缩略图并复制 ID。

- 在 Blender 4.5 LTS 的偏好设置中将解压目录添加为资产库，可浏览 52 个分类。
- 在 TRAE CN 中运行「Blender Pro for TRAE: 检索建模素材」，选择该目录中的 `assets.json`。尝试搜索「椅子」、`pbr/Wood049` 或 `hdri/venice_sunset`。
- VSIX 仅含检索与调用工具。素材来源、授权和版本详见[素材包说明](tools/assets/USAGE.md)。[技能调用示例](.trae/skills/blender-pro-for-trae/references/assets.md)

## Blender Pro Live 0.8.0

**一键导出制作过程**　在 Blender 4.5 LTS 安装并启用 [blender_pro_live.py](.trae/skills/blender-pro-for-trae/scripts/blender_pro_live.py)。回到物体模式，在 3D 视口按 `N`，选择 **Pro Live → 制作过程 → 一键导出 MP4**。插件用当前帧制作 10 秒短片，依次展示线框、灰模、环境布光、色彩和材质成品。可以改片名、关闭中文说明或音效，首次建议用 540 像素预览。[了解取景、输出与适用范围](.trae/skills/blender-pro-for-trae/references/live.md#制作过程短片)

[视口实测](benchmarks/live-07/README.md) · [模式与截图说明](.trae/skills/blender-pro-for-trae/references/live.md)

连接官方 Blender 插件后，输入「/blender-pro-for-trae 开启持续光追造型模式，使用场景灯光」。也可用扩展命令「Blender Pro for TRAE: 复制实时光追指令」，将指令粘贴到目标 TRAE 对话。直接使用 Blender 可从磁盘安装并启用 blender_pro_live.py。在 3D 视口按 N，打开 Pro Live。

想一直看光追就选「造型」「材质」或「精看」。选「自动切换」时，连续改动几何或位置会暂用 EEVEE，停下约 1.6 秒后回到 Cycles。建模过程要分段交还界面刷新。正式渲染前点击「关闭并还原」。新 MCP 工具 read_live_frame 可按需读回视口截图。

## 项目级 MCP 工具 0.6.0

[配置说明](extension/README.md) · [调用指南](.trae/skills/blender-pro-for-trae/references/pro-mcp.md) · [六项工具验证与复测](benchmarks/mcp-06/README.md)

安装 VSIX 后执行「Blender Pro for TRAE: 配置项目 MCP 工具」。使用 uv 和 Blender 4.5 LTS，按 [TRAE 说明](https://docs.trae.cn/ide_add-mcp-servers) 启用项目级 MCP。只在可信项目中使用。独立 Agent 技能压缩包不包含服务器。

可以直接提问「用 blender-pro 检查 项目里的 radio.blend 的网格和装配，列出表盘离机身最近的距离，再生成五视角白模图。」

工具通过 stdio 提供参数化圆角盒体、求值网格测量、FCL 装配检测、Cycles 白模复拍、OpenCV 轮廓误差图和实物核对表比对。服务读取已保存的文件，结果另存到 blender-pro-output。当前窗口的交互编辑继续由官方插件负责。

## 按图还原与独立复测 0.6.1

[方法](.trae/skills/blender-pro-for-trae/references/metrology.md) · [iPhone 外形复测](benchmarks/phone-fit/README.md)

新建项目使用通用测量方法。0.6.0 实跑后，0.6.1 增加了位置基准和估算项检查，已在同一成品上离线复测。独立精模和评审用的机型几何数据留在基准测试目录。下面的 0.4.0 记录保留当时的实验条件。

## 实物事实核查 0.4.0

[花城广场](benchmarks/square/README.md) · [iPhone 18 Pro Max](benchmarks/phone-18/README.md) · [广州塔](benchmarks/tower-04/README.md)

点名具体实物时，技能会引导助手先查证关键比例、结构和部件，建模后逐项核对。用 `/blender-pro-for-trae 做一个广州塔` 即可试用。在「查阅美术方法」中搜索「事实核查」能打开说明和示例。已启用旧版技能的项目不会被覆盖。

[核查流程](.trae/skills/blender-pro-for-trae/references/fact-check.md) · [广州塔资料](.trae/skills/blender-pro-for-trae/references/canton-tower.json) · [原版与 0.3.0 的模型实测](benchmarks/tower/facts.md)

## 美术工作室 0.3.0

[TRAE 收音机实测](benchmarks/radio-03/README.md) · [提取范围与实测](research/art-library.md) · [13 类中文索引](.trae/skills/blender-pro-for-trae/references/library/index.md) · [杯具对照](benchmarks/cup-061/README.md) · [龙纹青花瓷](benchmarks/dragon-061/README.md)

[开源方案核验与两份试修副本](benchmarks/open-check/README.md)记录了装配间隙检测、拓扑定位、资料检索和执行预算回查。离线试验独立于已打包的 0.3.0。

在命令面板选择「Blender Pro for TRAE: 查阅美术方法」即可检索 165 篇专业主文。项目中仍只启用一个技能，按当前任务读取中文流程和配套参考。

## 对照实验与升级

1. 要做对照，选「新建官方 / 增强对照组」。在独立窗口分别打开 A-Official 和 B-Pro。使用「复制统一测试题」并为每组准备独立目录下的空场景 `empty.blend`。两边都用官方 Blender，只有 B 项目带美术技能。不要同时启用全局同名技能。
2. 扩展保留已有同名目录，不能直接覆盖升级。若已启用旧版，请先备份自定义内容，或新建一组项目测试。停用扩展后已写入的项目技能仍保留。

[扩展说明](extension/README.md) · [开源项目研究索引](research/sources.md) · [四个项目的融合记录](research/integration.md) · [白模试验](research/001-radio.md)

[Releases](https://github.com/firerlAGI/blender-pro-for-trae/releases) 提供安装包。源码仓库附精选预览、脚本和测量记录，原始场景与交互对照页保存在本地 `dist/`。历史实验涉及的部分原始文件需要另行准备，见[构建与验证](CONTRIBUTING.md)。

## 研究路线

| 阶段 | 研究问题 | 产出 |
| --- | --- | --- |
| 01 造型 | 先定轮廓与比例，再做细节，能否改善形体？ | 白模对照图、比例与结构评审 |
| 02 美术指导 | 怎样把风格描述转成具体的形状、节奏与留白？ | 设计简报、风格案例 |
| 03 参考图还原 | 怎样区分相机偏差、轮廓偏差和部件错位？ | 同视角叠图、局部修正记录 |
| 04 材质与光影 | 材质与灯光能否清楚表达形体和材质差异？ | 固定机位的材质与布光对照 |
| 05 视觉评审 | 哪些问题能被稳定识别和修复？ | 盲评记录、失败案例、Skill 草案 |

当前沿用官方 Blender Add-on 和 MCP。美术指导覆盖造型、参考还原、场景、灯光、材质、动作与验收。

## 许可与致谢

项目原创代码与文档采用 [GPL-3.0-or-later](LICENSE)。人物底模与形变使用 [MakeHuman](https://github.com/makehumancommunity/makehuman) 和 [MPFB2](https://github.com/makehumancommunity/mpfb2) 的 CC0 图形数据。参考 [MediaPipe](https://github.com/google-ai-edge/mediapipe) 标准脸的八项测量比例，未分发其网格和权重。详见[人物数据清单](.trae/skills/blender-pro-for-trae/scripts/human/provenance.json)。

感谢以下项目的作者。引入的文献和代码保留各自的 MIT 许可。

| 上游项目 | 本项目采用的内容 |
| --- | --- |
| [arjun988/blender-skills](https://github.com/arjun988/blender-skills) | 美术指导、造型与风格参考 |
| [EL4CTEO/blender-skills](https://github.com/EL4CTEO/blender-skills) | 硬表面、网格检查、相机取景和材质脚本 |
| [RobLe3/cc-blender-skill](https://github.com/RobLe3/cc-blender-skill) | 多视图拟合和轮廓校验方法 |
| [ifBars/blender-agent-studio](https://github.com/ifBars/blender-agent-studio) | 分阶段评审、建模方法和截面回转脚本 |

[版权声明与固定版本](.trae/skills/blender-pro-for-trae/NOTICE.md) · [引用、改写与测试记录](research/art-library.md) · [上游文件校验清单](research/art-sources.json)

本项目与 TRAE 和 Blender 官方无隶属关系。实验图片、模型及第三方品牌不在上述原创代码许可范围内。独立素材库的[来源与许可](tools/assets/USAGE.md)另列。
