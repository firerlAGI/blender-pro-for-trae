# 做一个杯子

> 下文保留当时的测试指令。当前版本请用 `/blender-pro-for-trae`。

九视角对照（本地 `dist/cup-061/compare.html`） · 官方版场景（本地 `dist/cup-061/A.blend`） · 增强版场景（本地 `dist/cup-061/B.blend`） · [两组时间与工具调用](events.json)

2026 年 12 月 18 日，在 TRAE CN 两个新项目里并行输入 `/blender 做一个杯子` 和 `/blender-art-studio 做一个杯子`。共用 deepseek-v4.1-flash-1214 和官方 Blender 1.0.6 工具。B 组加载 0.6.1 安装包的项目技能。各用独立 Blender 4.5.3 空场景，一次生成，无追问，无人工修模。计时从提交到会话停止，包含自行检查和重试，复拍另计。增强版有一次测量脚本报错后自行重试。

![两只杯子](preview/pair-angle.png)

两组都做出了青釉杯。官方版用时约 99 秒，杯身较大。增强版用时约 189 秒，把手较扁，杯底有露胎圈足。把手两端都与杯壁相交，未穿入内腔。两边的杯身和把手都保留独立网格，未做防漏、承重或打印实测。这一对样本仅展示单次生成差异。

[官方版测量](A-measure.json) · [增强版测量](B-measure.json)

用 render.py 在副本中复拍，按统一物理尺度设置灯光和相机。export.py 从原场景导出世界坐标三角面，inspect_cup.py 用 NumPy、Trimesh 和 python-fcl 检查网格和把手接触。以各自杯身半高为准，测量水平壁厚和净空。按内腔绕中心轴旋转对称估算容量，水面留出 5 毫米。publish.py 验证模型哈希后嵌入全部视图，生成单文件对照页。
