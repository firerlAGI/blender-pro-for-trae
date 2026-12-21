# 广州塔实物核查

2026 年 12 月 18 日用 0.4.0 核查流程复查[上一轮 TRAE 测试](README.md)的两份原始文件。两组都只说了「做一个广州塔」。图中左侧为 A 原版，右侧标注「新版」的是 B 增强版 0.3.0。0.4.0 未参与这次生成。

**这次原版在腰线、外筒斜撑和塔顶设施上更接近实物。** B 的主体高度更准，也保留了开放的外筒。单次对照无法判断哪种流程更稳定。

## 同机位看两处差异

![腰部，左 A 原版，右 B 增强版 0.3.0](preview/pair-waist.png)

[广州市文广旅局的介绍](https://wglj.gz.gov.cn/ztmb/gzhyn/ajjq/5a/content/post_11145951.html)说明外筒本身是镂空的。B 的问题在于缺少斜撑，最窄处也偏高、偏宽。A 有交叉斜撑，其满铺的楼层、连续玻璃和每格双向交叉做法仍需另核。

![塔顶，左 A 原版，右 B 增强版 0.3.0](preview/pair-top.png)

[市文广旅局关于摩天轮的说明](https://www.zc.gov.cn/gk/rdhy/content/post_3848242.html)记载了 16 个透明球舱。A 在轨道旁布置了 16 个球体，B 省略了这项设施。这里只检查数量，未评估材质、轨道坡度和球舱造型。

## 逐项结果

主体、斜撑、环梁倾角和腰部数据采用[香港理工大学工程论文第 2.1 节](https://ira.lib.polyu.edu.hk/bitstream/10397/24216/1/Xia_deformation_monitoring.pdf#page=4)的结构定义。450 米观景平台与 454 米外筒顶部是两处不同的标高。

| 核查项 | 公开资料 | A 原版 | B 增强版 0.3.0 |
| --- | ---: | ---: | ---: |
| 总高 | 600 米 | 600 米 | 600 米 |
| 主体顶部 | 454 米 | 450 米 | 454 米 |
| 外筒立柱 | 24 根 | 24 根 | 24 根 |
| 环梁 | 46 道 | 46 道 | 46 道 |
| 环梁相对水平面的倾角 | 15.5° | 全部 0° | 全部 0° |
| 腰部标高 | 280 米 | 约 280 米 | 约 303 米 |
| 腰部长轴 | 27.50 米 | 约 27.15 米 | 约 30.03 米 |
| 腰部短轴 | 20.65 米 | 约 20.20 米 | 约 24.02 米 |
| 独立斜撑 | 有 | 有 | 无 |
| 塔顶球舱 | 16 个 | 16 个 | 0 个 |

[核对表与项目容差](../../.trae/skills/blender-pro-for-trae/references/canton-tower.json) · [A 测量](A-measured.json) · [A 核对](A-checked.json) · [B 测量](B-measured.json) · [B 核对](B-checked.json) · 其余视角（本地 `dist/tower/compare.html`）

## 测量范围与复现

- Blender 4.5.3 LTS 后台只读。先对照[原始文件哈希](events.json)。以地面为零，按米读取世界坐标，天线顶忽略灯具。两份存档的受测构件均无修改器。A 按曲线路径计数，B 按网格连通分量计数。B 的两项缺失依据人工查看全部 13 个网格、建模脚本和复拍图，仅适用于该存档。
- 环梁按中心线拟合平面。两份存档的椭圆均按参数角等距采样，按奇异值计算长短轴。最上层环梁中心近似主体顶部，面积最小的一道环梁近似腰部。环梁间距约 10 米，腰部位置为离散估计。尺寸未计钢管外径。容差是本次建模评审的选择，不能作为工程公差使用。
- 两椭圆的错心、扭转路径、斜撑的逐节点连接及楼层分布未做完整核验。脚本中的角度变量不足以证明实际立柱轨迹符合设计。这里不计算美术总分。
- 下列命令在仓库根目录运行，要求 PATH 中有 Blender 和 Python 3。[测量脚本](measure_facts.py)仅识别这两份原始文件。新模型按[核查流程](../../.trae/skills/blender-pro-for-trae/references/fact-check.md)另行测量，沿用数值比对脚本。

```sh
set -e
out=$(mktemp -d)
skill=.trae/skills/blender-pro-for-trae
for group in A B; do
  blender -b --factory-startup --disable-autoexec "dist/tower/$group.blend" --python-exit-code 1 -P benchmarks/tower/measure_facts.py -- "$out/$group.json"
  python3 "$skill/scripts/check_facts.py" "$skill/references/canton-tower.json" "$out/$group.json" > "$out/$group-checked.json"
  cmp "$out/$group-checked.json" "benchmarks/tower/$group-checked.json"
done
```
