# ![Blender Pro for TRAE](docs/images/cover.jpg)

<p align="center">
  <strong>在 TRAE CN 里用中文建模、编排镜头，导出 MP4 和可编辑的 Blender 工程。</strong>
</p>

<p align="center">
  <a href="https://github.com/firerlAGI/blender-pro-for-trae/releases/download/v0.16.1/blender-pro-for-trae-0.16.1.vsix"><img src="docs/images/download-rc.svg" alt="下载预发布版 0.16.1（VSIX）"></a>
  <a href="https://github.com/firerlAGI/blender-pro-for-trae/releases/download/v0.12.1/blender-pro-for-trae-0.12.1.vsix"><img src="docs/images/download-stable.svg" alt="下载稳定版 0.12.1（VSIX）"></a>
</p>

<p align="center">
  <a href="#在-trae-cn-中安装">安装</a> ·
  <a href="#人物造型">人物</a> ·
  <a href="#动画与分镜">动画</a> ·
  <a href="#按照片建模">建模</a> ·
  <a href="#更多工具">工具</a> ·
  <a href="CONTRIBUTING.md">构建</a>
</p>

## 在 TRAE CN 中安装

Blender Pro for TRAE 是独立开发的 **TRAE CN 桌面端 IDE 扩展**。需要人物库和热更新选 [0.16.1 预发布版](https://github.com/firerlAGI/blender-pro-for-trae/releases/tag/v0.16.1)。建模、预演和一键成片可选 [0.12.1 稳定版](https://github.com/firerlAGI/blender-pro-for-trae/releases/tag/v0.12.1)，该版不含人物库和更新器。两个发布页都提供 SHA-256 校验值。

1. **安装扩展**　下载 VSIX，在 TRAE CN 选择「扩展 → ··· → 从 VSIX 安装」，选中文件并重新加载窗口。
2. **启用技能**　打开一个可信的本地项目，在命令面板运行 **Blender Pro for TRAE: 为当前项目启用美术增强**。
3. **开始创作**　新建 Agent 对话，发送下方任一示例。操作当前场景或单独预演时，先连接 TRAE 官方 Blender 插件。

<details>
<summary>让 TRAE 帮你安装 0.16.1，或下载源码</summary>

把下面的指令发给 TRAE 即可。

```text
请从以下发布页安装 0.16.1 VSIX，在当前项目中启用它，保留已有自定义技能。
https://github.com/firerlAGI/blender-pro-for-trae/releases/tag/v0.16.1
```

也可以[下载预发布版源码](https://github.com/firerlAGI/blender-pro-for-trae/archive/refs/tags/v0.16.1.zip)，解压后在 TRAE CN 打开含 `.trae` 的仓库根目录。[更多安装与升级说明](extension/README.md)

</details>

### 技能热更新

旧版用户先手动安装一次 **0.16.1**。以后在命令面板选择 **Blender Pro for TRAE: 检查更新**，可单独更新技能和 Python 脚本。新命令立即生效，已有任务继续使用原文件。插件本体升级可能需要重新加载窗口。

- **选择更新渠道**　默认每天检查稳定版。想收到预发布提示，改选「体验版」。下载前会询问。
- **管理项目热更新**　已有项目无需重复启用技能。选择「备份并开启同步」，再新建对话使用斜杠技能。检测到自定义改动时会暂停同步。
- **回退技能版本**　切回上一份本地技能。也可以在项目管理中单独恢复原入口。[更新与备份说明](extension/README.md#技能热更新)

## 人物造型

从 **20 套成人造型**中选一套，再调整脸型、身材、发型、服装和肤质。人物版会生成全身模型和四视图，工程保留 **49 根 FK 骨骼**和 **20 个面部控制**。

```text
/blender-pro-for-trae 用 Maple 模板
创建一位扎栗色双辫、有雀斑的成年人，
穿松绿连帽衫，另存为新工程。
```

[![人物库新增的八套造型，左上角是穿松绿连帽衫的 Maple](benchmarks/human-016/full.jpg)](benchmarks/human-016/README.md)

[全部造型与参数](.trae/skills/blender-pro-for-trae/references/human.md) · [面部近景](benchmarks/human-016/face.jpg) · [同一角色换装](benchmarks/human-016/lilac.jpg) · [验证记录](benchmarks/human-016/README.md)

<details>
<summary>人物版的运行环境和已知限制</summary>

生成器在本机使用 Blender 自带的 Python 与 NumPy，无需下载推理权重。TRAE 对话仍需可用的模型服务。

已在 Windows 和 Blender 5.3.0 上生成并重新打开 20 套预设和 1 个换装样例。尚未覆盖所有动作、搭配或 TRAE 自动选参。暂不支持 IK、完整口腔、布料和发丝动力学。

</details>

## 动画与分镜

**直接拍一段短片**　选择 MiniMax-M4，运行 **Blender Pro for TRAE: 一键成片**，填入创意并把生成的指令发到对话里。已启用项目技能时，可以直接发送这条指令。

```text
/blender-pro-for-trae 一键成片。
用一颗橙球和两扇蓝门拍 8 秒无对白动画，
讲一个关于信任的故事。自主选稿、分镜，
在新目录输出 MP4 和可编辑工程。
```

当前模型提出三套故事，选出一套再编排分镜和动作。工具在独立的 Blender 后台进程渲染，保留创作记录、`output/film.blend` 和 `output/film.mp4`，不会改动打开的场景。默认静音。写明 **纯画面** 可跳过标题和字卡。

需要本机 Python 3.9+、Blender 4.5、支持 libx264 的 FFmpeg 和同目录的 ffprobe。已有素材时，可右键贴图已打包的可信静态 `.blend` 选择「一键成片」，并说明要排除的网格。此流程仅支持静态网格整体运动和基本几何体。

[成片指南](.trae/skills/blender-pro-for-trae/references/film-run.md) · [MiniMax-M4 实测](benchmarks/director-012/README.md) · [断点续作与故障恢复](extension/README.md)

**先看分镜再拍**　运行 **Blender Pro for TRAE: 影视编导**，或右键 `director.json` 选择「用分镜文件预演」。在预演目录打开 `index.html`，可以逐镜查看、标记补拍并导出意见。

[![《月亮是镜头》的五个关键帧，圆月逐渐显露为手机镜头](benchmarks/director-010/key.jpg)](benchmarks/director-010/README.md)

*《月亮是镜头》原稿预演。第 41 帧的圆盘还缺少镜片细节，审片时标记了这处补拍。*

<details>
<summary>试写导演稿，查看选稿过程和分镜文件</summary>

```text
/blender-pro-for-trae 给分拣机器人拍短片。
用 8 秒无对白动画，让人相信它有自己的心事。
故事由你决定，先做到预演。
```

从零创作时，模型逐对互换故事的关键动作，重写雷同方案，再按切题、因果、记忆点和可拍性排名。已有剧本或分镜时会保留原意。改稿时保留原稿并校验锁定镜头。抽帧适合判断构图，连续预演用于检查节奏。

[编导指南](.trae/skills/blender-pro-for-trae/references/film-direction.md) · [可运行分镜](.trae/skills/blender-pro-for-trae/references/director.example.json) · [选稿实测](benchmarks/director-011/iphone17/README.md) · [三案评选与五秒预演](benchmarks/director-011/README.md) · [《月亮是镜头》复测](benchmarks/director-010/README.md)

</details>

## 按照片建模

在支持看图的对话中附上照片，或右键项目里的图片选择 **Blender Pro for TRAE: 按照片建模**。如果知道实物高度，也写进指令里。

```text
/blender-pro-for-trae 按照片分件建模。
给我看原角度和侧面的白模，再检查轮廓偏差。
```

助手识别部件和视角，生成可编辑网格并核对投影。单张照片看不到的背面和纵深只能估算，缺少尺寸时只恢复相对比例。[单图建模方法与限制](.trae/skills/blender-pro-for-trae/references/photo.md)

### 同题对照 · iPhone 17

[![青雾蓝色 iPhone 17 正反面，左侧仅用官方插件，右侧加用 Blender Pro 并追加精修](benchmarks/iphone17/preview/overview.png)](benchmarks/iphone17/preview/lenses.png)

两组都用 MiniMax-M4、同一张产品照和尺寸图，从空场景建模，渲染机位和灯光一致。**左侧**只用 TRAE 官方 Blender 插件，**右侧**加用 Blender Pro 并追加精修。两组提示词和返工次数略有不同。

机身尺寸相同，后置镜头环外径却相差 **1.20 毫米**，左侧为 14.80 毫米，右侧为 16.00 毫米。[放大看双摄](benchmarks/iphone17/preview/lenses.png) · [外形复测](benchmarks/phone-fit/README.md) · [测量方法](.trae/skills/blender-pro-for-trae/references/metrology.md)

## 更多工具

[![同一条回纹在木板上的三种做法，从左到右依次是印花、凹凸贴图和几何浮雕](benchmarks/texture-081/left.png)](benchmarks/texture-081/README.md)

*同一条回纹，从左到右依次是印花、凹凸贴图和几何浮雕。[换个方向打光](benchmarks/texture-081/right.png) · [去掉材质看灰模](benchmarks/texture-081/clay.png)*

<details>
<summary>材质与浮雕 · 检查纹样、渲染 UV 和几何起伏</summary>

在「Blender Pro for TRAE: 查阅美术方法」中搜索「纹理还原与浮雕建模」。用同一条纹样比较印花、凹凸贴图和几何起伏。后台脚本可按材质槽检查渲染 UV，并生成左右换光、灰模和低角度对照。

[回纹样片与青花瓷复查](benchmarks/texture-081/README.md) · [建模与验证方法](.trae/skills/blender-pro-for-trae/references/texture.md)

</details>

<details>
<summary>角色验收 · 检查轮廓、悬空部件与返工结果</summary>

用 `/blender-pro-for-trae` 点名角色时，先依据同一版本的参考图确定正侧轮廓，再在白模和交付前两次切取主体网格。偏差超出约定范围时先修形，复测时沿用原来的目标。网格通过后还要对照正面、侧面和斜面。缺少依据或检查没通过时只能标为草稿。

检查在项目技能调用时生效，不会接管 Blender 全局保存。新启用的项目带有此流程，升级扩展会保留已有项目里的技能副本。 [查看回归测试](benchmarks/character-091/README.md)

同一场景保留首次建模标准。省略上一份报告、重新加载脚本或重开带基准的文件，都要沿用原方案。检查还会追踪每块可见网格与主体之间的表面接触，指出悬空部件。获准另存成品时，技能通过 `save_reviewed` 复测并写入新副本。只读评审使用 `audit_scene`。

该流程不会接管 Blender 的其他保存操作。检查范围为当前视图层中参与渲染的几何，连接通过后仍需看图判断五官、位置、材质与角色相似度。已有项目技能保留原样。 [查看实测记录](benchmarks/character-092/README.md)

</details>

<details>
<summary>离线素材库 · 检索 CC0 模型、材质与环境光</summary>

独立 CC0 素材包收录 4,764 个 Kenney 低多边形模型集合、46 套 ambientCG 材质和 15 套 Poly Haven 环境光。按源文件统计，包含同系列变体。按[构建说明](tools/assets/README.md)生成或解压 `BlenderPro-CC0.zip`，打开其中的 `index.html` 可查看缩略图并复制 ID。

- 在 Blender 4.5 LTS 的偏好设置中将解压目录添加为资产库，可浏览 52 个分类。
- 在 TRAE CN 中运行「Blender Pro for TRAE: 检索建模素材」，选择该目录中的 `assets.json`。尝试搜索「椅子」、`pbr/Wood049` 或 `hdri/venice_sunset`。
- VSIX 仅含检索与调用工具。素材来源、授权和版本详见[素材包说明](tools/assets/USAGE.md)。[技能调用示例](.trae/skills/blender-pro-for-trae/references/assets.md)

</details>

<details>
<summary>Blender Pro Live · 在视口看光追，导出制作过程短片</summary>

**一键导出制作过程**　在 Blender 4.5 LTS 安装并启用 [blender_pro_live.py](.trae/skills/blender-pro-for-trae/scripts/blender_pro_live.py)。回到物体模式，在 3D 视口按 `N`，选择 **Pro Live → 制作过程 → 一键导出 MP4**。插件用当前帧制作 10 秒短片，依次展示线框、灰模、环境布光、色彩和材质成品。可以改片名、关闭中文说明或音效，首次建议用 540 像素预览。[了解取景、输出与适用范围](.trae/skills/blender-pro-for-trae/references/live.md#制作过程短片)

[视口实测](benchmarks/live-07/README.md) · [模式与截图说明](.trae/skills/blender-pro-for-trae/references/live.md)

连接官方 Blender 插件后，输入「/blender-pro-for-trae 开启持续光追造型模式，使用场景灯光」。也可用扩展命令「Blender Pro for TRAE: 复制实时光追指令」，将指令粘贴到目标 TRAE 对话。直接使用 Blender 可从磁盘安装并启用 blender_pro_live.py。在 3D 视口按 N，打开 Pro Live。

想一直看光追就选「造型」「材质」或「精看」。选「自动切换」时，连续改动几何或位置会暂用 EEVEE，停下约 1.6 秒后回到 Cycles。建模过程要分段交还界面刷新。正式渲染前点击「关闭并还原」。MCP 工具 `read_live_frame` 可按需读回视口截图。

</details>

<details>
<summary>项目级 MCP · 测量网格、检查装配间隙与多视角复拍</summary>

[配置说明](extension/README.md) · [调用指南](.trae/skills/blender-pro-for-trae/references/pro-mcp.md) · [六项工具验证与复测](benchmarks/mcp-06/README.md)

安装 VSIX 后执行「Blender Pro for TRAE: 配置项目 MCP 工具」。使用 uv 和 Blender 4.5 LTS，按 [TRAE 说明](https://docs.trae.cn/ide_add-mcp-servers) 启用项目级 MCP。只在可信项目中使用。独立 Agent 技能压缩包不包含服务器。

可以直接提问「用 blender-pro 检查项目里的 radio.blend 的网格和装配，列出表盘离机身最近的距离，再生成五视角白模图。」

工具通过 stdio 提供参数化圆角盒体、求值网格测量、FCL 装配检测、Cycles 白模复拍、OpenCV 轮廓误差图和实物核对表比对。服务读取已保存的文件，结果另存到 `blender-pro-output`。当前窗口的交互编辑继续由官方插件负责。

</details>

<details>
<summary>实物核查与美术工作室 · 查比例、结构和 165 篇美术参考</summary>

[花城广场](benchmarks/square/README.md) · [iPhone 18 Pro Max](benchmarks/phone-18/README.md) · [广州塔](benchmarks/tower-04/README.md)

点名具体实物时，技能会引导助手先查证关键比例、结构和部件，建模后逐项核对。用 `/blender-pro-for-trae 做一个广州塔` 即可试用。在「查阅美术方法」中搜索「事实核查」能打开说明和示例。已启用旧版技能的项目不会被覆盖。

[核查流程](.trae/skills/blender-pro-for-trae/references/fact-check.md) · [广州塔资料](.trae/skills/blender-pro-for-trae/references/canton-tower.json) · [原版与 0.3.0 的模型实测](benchmarks/tower/facts.md)

[TRAE 收音机实测](benchmarks/radio-03/README.md) · [提取范围与实测](research/art-library.md) · [13 类中文索引](.trae/skills/blender-pro-for-trae/references/library/index.md) · [杯具对照](benchmarks/cup-061/README.md) · [龙纹青花瓷](benchmarks/dragon-061/README.md)

[开源方案核验与两份试修副本](benchmarks/open-check/README.md)记录了装配间隙检测、拓扑定位、资料检索和执行预算回查。离线试验独立于已打包的 0.3.0。

在命令面板选择「Blender Pro for TRAE: 查阅美术方法」即可检索 165 篇专业主文。项目中仍只启用一个技能，按当前任务读取中文流程和配套参考。

</details>

## 构建与实验

[构建与测试](CONTRIBUTING.md) · [扩展手册](extension/README.md) · [全部版本](https://github.com/firerlAGI/blender-pro-for-trae/releases)

源码仓库附精选预览、脚本和测量记录。原始场景与交互对照页保存在本地 `dist/`，部分历史实验需要另行准备原始文件。

<details>
<summary>如何用同一道题比较官方插件和增强技能</summary>

选择「新建官方 / 增强对照组」。在独立窗口分别打开 A-Official 和 B-Pro。使用「复制统一测试题」并为每组准备独立目录下的空场景 `empty.blend`。两边都用官方 Blender，只有 B 项目带美术技能。不要同时启用全局同名技能。

新建项目使用通用测量方法。0.6.1 增加了位置基准和估算项检查，并在同一成品上离线复测。独立精模和评审所用的机型几何数据留在基准测试目录。

[扩展说明](extension/README.md) · [开源项目研究索引](research/sources.md) · [四个项目的融合记录](research/integration.md) · [白模试验](research/001-radio.md)

</details>

<details>
<summary>研究路线 · 从造型、参考图还原到视觉评审</summary>

| 阶段 | 研究问题 | 产出 |
| --- | --- | --- |
| 01 造型 | 先定轮廓与比例，再做细节，能否改善形体？ | 白模对照图、比例与结构评审 |
| 02 美术指导 | 怎样把风格描述转成具体的形状、节奏与留白？ | 设计简报、风格案例 |
| 03 参考图还原 | 怎样区分相机偏差、轮廓偏差和部件错位？ | 同视角叠图、局部修正记录 |
| 04 材质与光影 | 材质与灯光能否清楚表达形体和材质差异？ | 固定机位的材质与布光对照 |
| 05 视觉评审 | 哪些问题能被稳定识别和修复？ | 盲评记录、失败案例、Skill 草案 |

当前沿用官方 Blender Add-on 和 MCP。美术指导覆盖造型、参考还原、场景、灯光、材质、动作与验收。

</details>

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
