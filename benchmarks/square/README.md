# 广州花城广场 · TRAE 并行建模

> 下文保留当时的测试指令。当前版本请用 `/blender-pro-for-trae`。

七视角对照页（本地 `dist/square/compare.html`） · 原版模型（本地 `dist/square/A.blend`） · 增强版模型（本地 `dist/square/B.blend`） · [会话事件与哈希](events.json) · [原版测量](A-checked.json) · [增强版测量](B-checked.json)

2026 年 12 月 18 日 17 时 42 分 04 秒，两组在 TRAE CN 中分别以 `/blender 做一个广州花城广场` 和 `/blender-art-studio 做一个广州花城广场` 启动。使用同一模型 deepseek-v4.1-flash-1214 和两个独立的 Blender 4.5.3 空场景。原版结束后由测试程序保存最终场景，增强版直接取其保存的文件。两版均未手工修模。

![广场近景，左为原版，右为增强版](preview/pair-core.png)

## 这轮的差异

| 项目 | 原版 1.0.6 | 增强版 0.4.0 |
|---|---|---|
| 用时，含预览和重试 | 5 分 34 秒 | 14 分 39 秒 |
| 主广场南北长 × 最大宽 | 820 × 360 米 | 1,500 × 320 米 |
| 平面轮廓 | 长方形 | 两端收窄，近似宝瓶形 |
| 东塔与西塔高度比 | 1.252 | 1.227 |
| 可辨认的水景设施 | 喷泉 | 浮岛湖、栈道、喷泉 |
| 基础核对项符合数 | 10/13 | 13/13 |

按[广州日报记录的约 1,500 × 340 米](https://news.dayoo.com/gzrbrmt/202508/06/170614_54857800.htm)和[广州城投的广场介绍](https://www.gzci.net/GroupBusiness/info.aspx?itemid=104&lcid=7)，增强版更接近实景的长宽比例和轮廓。两组都把东西塔、大剧院、图书馆、博物馆、海心沙和广州塔放在相对正确的一侧。原版周边楼群显得更密集，增强版的花坛、树列与水景更突出。

增强版的两段栈道[实测](walk.json)分别为 263.64 和 119.41 米，合计 383.05 米，仅约为广州城投介绍的 2 公里的 19%。核对表只检查设施有无。两版的街区和建筑立面都经过明显简化。每版只生成了一次，不能据此判断稳定性。

## 怎样复核

- [参照资料与容差](reference.json)中，长度允许相差 100 米，宽度 25 米，双塔高度比 0.05。按[天河区政府资料](https://www.thnet.gov.cn/thdt/mtjj/content/post_10602552.html)取东塔约 530 米、西塔约 440 米。
- [测量脚本](measure.py)核验模型哈希，在世界坐标中对[选定物体](parts.json)的包围盒求并集。以 +Y 为北、+X 为东，量主铺装跨度，排除外围绿带和道路。地标按中心相对位置判断，未核对经纬度。轮廓和设施结合几何与俯视图人工判断。[栈道脚本](check_walk.py)取两侧边缘顶点的中点并逐段累加中心线长度。
- [复拍脚本](render.py)按各自广场长度归一化取景，俯视图上北下南。图上像素不共用同一米制比例尺。原场景保留各自的镜头和灯光，其余六个视角统一光照与相对机位。

在仓库根目录用 Blender 4.5.3 运行以下命令即可重新测量。

```sh
for k in A B
do
  blender -b --factory-startup --disable-autoexec "dist/square/$k.blend" --python-exit-code 1 -P benchmarks/square/measure.py -- "$k"
done
blender -b --factory-startup --disable-autoexec dist/square/B.blend --python-exit-code 1 -P benchmarks/square/check_walk.py
```
