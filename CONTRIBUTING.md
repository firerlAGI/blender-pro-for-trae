# 参与 Blender Pro for TRAE

欢迎提交可复现的问题、建模对照或代码改进。报告问题时请说明系统、Blender 和 TRAE 版本、使用的命令、预期和实际结果。请用最小场景复现，提交前删除本机路径、凭据、私有项目和未经授权的素材。

## 从源码构建

在仓库根目录运行。以下命令使用 Node.js 24（含 npm）、Python 3.12、Pillow 和 NumPy。首次安装依赖需要联网。Windows 可以用 `.venv\Scripts\python.exe` 替换下方虚拟环境的 Python 路径。

```sh
python3 -m venv .venv
.venv/bin/python -m pip install Pillow numpy
npm exec --yes --package=@vscode/vsce@4.1.1 -- python3 tools/package.py
node --test tests/*.test.js
.venv/bin/python -m unittest discover -s tests -p 'test_*.py'
```

本机装有 Blender 时可用 `blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P tests/character_smoke.py` 验证角色检查与保存前中止。

已有 vsce 时可直接运行 `python3 tools/package.py`，或在后面传入 vsce 可执行文件的路径。打包会重建 `dist/` 中的同版本产物。VSIX 供 TRAE CN 安装，独立 Live 压缩包请解压后安装其中的 Python 文件。Agent 压缩包供研究，尚未验证本地市场导入。

扩展源码位于 `extension/`。技能只维护 [.trae 中的源目录](.trae/skills/blender-pro-for-trae/)。打包时会复制技能、项目许可证和装配检查脚本。请保留[第三方声明](.trae/skills/blender-pro-for-trae/NOTICE.md)，更新上游资料时同步提交来源版本与校验清单。

默认构建无需下载四个上游仓库。没有 `dist/blender-art-sources.zip` 时仅跳过原文归档校验，仍会核对文献版本、索引、许可和打包内容。要验证原文，请按[资料提取说明](research/art-library.md)在独立副本重新提取后再次运行测试。

## 发布更新包

完整构建同时生成 `blender-pro-for-trae-X.Y.Z.vsix` 和 `blender-pro-skills-api1-X.Y.Z.json.gz`。在本仓库以 `vX.Y.Z` 创建 GitHub Release 并上传两份附件及 SHA-256 清单。体验版勾选 Pre-release，保留现有 Latest。版本使用递增的三段数字，同一版本号的技能内容必须一致。

只更新技能时，先完整构建并运行测试，再用 `BLENDER_PRO_SKILLS_VERSION=X.Y.Z python3 tools/package.py` 生成独立包，标签使用 `skills-vX.Y.Z`。将 X.Y.Z 替换为高于已发技能的版本号。仅上传技能包与校验清单，不将技能专用发布设为 Latest。后续完整发布使用更高的版本号。

API 1 仅用于向后兼容的技能目录。保持现有文件、命令行接口、技能入口和资料索引兼容。变更扩展代码、MCP 服务或需要新宿主接口时，单独发 VSIX，勿把不兼容的脚本发到旧接口。客户端只接受当前仓库最近 100 个发布里符合命名约定且带 SHA-256 摘要的附件。

## Blender 验证

在 Blender 4.5 LTS 的后台进程检查修改器、材质、取景和网格。最后两条命令的输出目录须尚未存在。短片测试会移除测试场景相机和灯光，检查自动取景、取消、重复启动和 300 帧视频重载。用可信的带材质 .blend 路径作为短片测试的 --python-exit-code 前一个参数可同时检查片名和音轨。最后一条命令创建杯具场景和渲染图。

```sh
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P tests/stack_smoke.py
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P tests/art_smoke.py
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P tests/photo_smoke.py
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P tests/director_smoke.py
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P tests/breakdown_smoke.py -- work/new-breakdown
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P tests/cup_study.py -- work/new-cup
```

[Live 视口测试](benchmarks/live-07/README.md)需要桌面会话，可用上一步的 `work/new-cup/cup.blend` 替换历史路径。[MCP 集成测试](benchmarks/mcp-06/README.md)还依赖两份原始收音机工程。历史对照图生成脚本（`.cjs`）另需 `playwright-core` 和浏览器。历史实验中的 `dist/` 文件、导出的网格缓存和旧版安装包不随源码提供。旧版技能快照中的相对链接按当时的安装目录保留。

## 一键成片测试

用 `python3 tests/film_smoke.py --blender /path/to/blender --ffmpeg /path/to/ffmpeg` 复测短表提交、最后一镜启动、真实编码和重开工程。使用测试虚拟环境，普通 Python 启动该测试。加 `--skill 解包目录/extension/skills/blender-pro-for-trae` 可测 VSIX 内容。POSIX 下会在测试子进程生成四张图后主动中止它，确认后台能接续、已有帧修改时间不变、同一视频重复请求不会重新制作。只操作临时目录。普通单测还覆盖顺序错误、回执丢失、半份素材、中途换稿、损坏帧、进程锁与无效安装路径。

TRAE 验证另用全新的本地项目和单次对话。核对当前模型、只发送一次创意、核查磁盘记录顺序和视频时钟。模型服务停止、手工续发或另写动画调度都须单独注明。不要把本地短表回归算成模型实测。

## 影视编导测试

用普通 Python 复核选稿和生成分镜表头。候选阶段去掉 ranking 和 contrasts 后运行第一条 Python 命令，可以查看待比较的故事对。输出目录须尚未存在。

```sh
skill=.trae/skills/blender-pro-for-trae
python3 "$skill/scripts/director.py" "$skill/references/stories.example.json"
python3 "$skill/scripts/director.py" "$skill/references/stories.example.json" --out work/selection-01
```

示例应选中 place，名次和为 5。未排名的候选加 `--out` 只输出候选和空评选表，填好后用 `--ballot` 继续。评选表不能修改候选或指定赢家。二版分镜须保留选稿记录，beats 对应 stop、gap、together。普通 Python 可运行 `python3 .trae/skills/blender-pro-for-trae/scripts/director.py .trae/skills/blender-pro-for-trae/references/director.example.json`。使用 `--previous 上一版.json` 校验改稿、`--review 审片.json` 汇总修改意见、`--out 新目录` 输出分镜与后期时间表。上方 Blender 测试还会实际渲染不同帧、核对已求值网格与场景隔离、另存后重载。用 `-- 绝对技能目录` 可复测 VSIX 中的版本。

## 人物库测试

安装 NumPy 后，运行 `python tests/test_human.py` 核对人物数据的来源清单、许可文件和形变参数。安装 Blender 5.3 后，运行 `python tests/human_smoke.py --blender blender --out work/maple --only maple` 验证 102 组脸型与体型参数，并渲染和重开一份 Maple 工程。移除 `--only maple` 可复测全套造型。每次请指定新的输出目录。

## 提交改动

- 说明解决的问题、运行过的测试和未覆盖的平台。涉及视觉变化时附同机位对照图，标明样本数量、预算和失败情况。
- 请检查 Git 待提交清单和图片元数据。保留 `.trae/mcp.json`、本地研究副本、构建产物、原始场景和社区发布草稿在本机。
- 贡献的原创代码及文档沿用项目的 [GPL-3.0-or-later](LICENSE)。引用他人材料时请标明原作者、来源、变更和许可。
