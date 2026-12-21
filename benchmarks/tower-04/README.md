# 广州塔复测 · 2026 年 12 月 18 日

> 下文保留当时的测试指令。当前版本请用 `/blender-pro-for-trae`。

四份模型交互对照（本地 `dist/tower-04/compare.html`） · 本轮原版（本地 `dist/tower-04/A.blend`） · 本轮增强版（本地 `dist/tower-04/B.blend`） · [本轮事件](events.json) · [上轮记录](../tower/README.md)

这次增强版的腰线、环梁和观光设施更接近实物。原版的夜景表现更完整，广场有树、铺装、入口和灯光，上轮原版还做了这轮遗漏的斜撑和球舱。每组只有一次生成，不足以估计稳定胜率。广州塔资料已经随 0.4.0 打包，这一轮能检验内置资料的使用，不能说明陌生题材的查证能力。

![同机位对比](preview/pair-angle.png)

| 实物依据 | 本轮原版 | 0.4.0 | 上轮原版 | 0.3.0 |
|---|---:|---:|---:|---:|
| 总高 600 米 | 600 | 600 | 600 | 600 |
| 主体高 454 米 | 454 | 454 | 450 | 454 |
| 24 柱、46 环 | 24、46 | 24、46 | 24、46 | 24、46 |
| 环梁倾角 15.5° | 0° | 15.5° | 0° | 0° |
| 腰部标高约 280 米 | 279.5 | 280.5 | 278.5 | 298 |
| 腰部截面约 27.5 × 20.65 米 | 32.01 × 22.00 | 27.39 × 20.54 | 27.14 × 20.20 | 30.02 × 24.01 |
| 外筒有斜撑 | 无 | 上下两段 | 有 | 无 |
| 塔顶 16 个球舱 | 0 | 16 | 16 | 0 |
| 通过项目核对表的项数 | 5/10 | 10/10 | 8/10 | 4/10 |

## 核对表之外的三处偏差

- [工程论文第 2.1 节](https://ira.lib.polyu.edu.hk/bitstream/10397/24216/1/Xia_deformation_monitoring.pdf#page=4)描述了连接柱和环梁各节点的斜撑。0.4.0 建了 336 条斜撑，端点对准节点，但约 153.3 至 307.7 米间无独立斜撑。仅检查有无会漏掉这一段。
- [广州市文广旅局](https://wglj.gz.gov.cn/ztmb/gzhyn/ajjq/5a/content/post_11145951.html)描述了错心的两个椭圆和 135° 扭转。0.4.0 的底、顶截面同心，沿底部正长轴上的立柱追踪到顶部，其方位变化约 129.5°。模型的场景备注说明为匹配腰部尺寸做了近似。
- [官方说明](https://www.zc.gov.cn/gk/rdhy/content/post_3848242.html)描述了环绕观景平台的透明球舱。0.4.0 用了 16 个球体，轨道在屋顶内侧，半径为 15.5 米，屋面半短轴约 20.3 米。球舱的透明度和外围位置都欠准确。

![塔顶部件](preview/pair-top.png)

## 条件与复核

17 时 29 分 11 秒，TRAE CN 两个独立项目通过命令行桥接向新会话发出 `/blender 做一个广州塔` 和 `/blender-art-studio 做一个广州塔`，耗时分别为 322.53 和 371.83 秒。均使用 deepseek-v4.1-flash-1214、官方插件 1.0.6、独立的 Blender 4.5.3 LTS 空场景。B 组用 0.4.0 VSIX 内的技能。两组均记录 Skill 调用，B 组的 Read 时间与[两份资料访问时间](access.json)一致。没有追加提示或人工修模。A 组未单独保存文件，结束后原样另存现场。B 组使用 TRAE 写出的文件和原图。

[测量脚本](measure_facts.py)只接受记录在案的四个文件哈希。为兼容斜环梁，四份模型均以立柱中心线在水平面上的截点拟合椭圆，每 0.25 米取样，面积最小处近似腰部。上一轮按最近环梁估计，故此处重测值略有差异。主体取立柱共同上端，倾角逐环拟合。斜撑和球舱缺失另用场景清单、脚本和复拍图核对。容差见[资料表](../../.trae/skills/blender-pro-for-trae/references/canton-tower.json)，项数不代表整体相似度。

[原版数据](A-checked.json) · [增强版数据](B-checked.json) · [上轮原版重测](prior-A-checked.json) · [上轮增强版重测](prior-B-checked.json)

同机位图沿用[原复拍脚本](../tower/render.py)，按 0 至 600 米取景，B 隐藏延伸大地面 GT_Ground。原场景图保留各自机位和灯光，A 使用保存的场景另拍。运行以下命令可比较本轮数据，复拍图备齐后运行 python3 benchmarks/tower-04/publish.py 可重建页面。

```sh
set -e
tmp=$(mktemp -d)
skill=.trae/skills/blender-pro-for-trae
for k in A B; do
  blender -b --factory-startup --disable-autoexec "dist/tower-04/$k.blend" --python-exit-code 1 -P benchmarks/tower-04/measure_facts.py -- "$tmp/$k.json"
  python3 "$skill/scripts/check_facts.py" "$skill/references/canton-tower.json" "$tmp/$k.json" > "$tmp/$k-checked.json"
  cmp "$tmp/$k-checked.json" "benchmarks/tower-04/$k-checked.json"
done
```
