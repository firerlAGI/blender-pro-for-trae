# 同一条回纹的三种做法

Blender 4.5.3 LTS，Cycles。每块木板宽 80 mm、厚 7 mm，共用 [ambientCG Wood049](https://ambientcg.com/a/Wood049)（CC0）和同一条程序化回纹路径。左侧混合青色印花，中间由高度图驱动 Bump，右侧把顶点沿 Z 轴抬高最多 2.4 mm。尺寸为试验设定。三块板同时拍摄，距灯不同，比较换灯前后的局部表现，不能直接以亮度高低判优。

![左侧掠射光下的印花、凹凸贴图和浮雕](left.png)

[右侧来光](right.png)时，印花仍保持青色，中间和右侧亮边与暗边对调。仅凭明暗随灯变化无法确认有实体深度。

![去掉表面材质后只剩几何浮雕](clay.png)

[低角度复拍](edge.png)和脚本中的顶点高度检查都能区分几何与着色。使用材质节点的真位移要单独复核，替换为统一灰模时该节点也会消失。

## 从读数回到表面

[木板报告](texture.json)中，两块平板的方向拉伸比为 1。第三块木板保留平面投影，起伏斜面拉伸比的第 95 百分位为 1.734，最大 2.327。脚本另检查三倍非均匀缩放、UV 塌缩和底部细长三角面，防止数值误差制造极端值。

对既有龙纹青花瓷做离线复查，[增强组](dragon-B.json)的 10,880 个退化或无效 UV 三角面均属白釉材质。青花材质有 70,720 个三角面，未发现退化 UV，仍要看局部变形。[原版](dragon-A.json)仅有一个瓶体材质槽，部分区域接近退化，不能按最大值推断整件图案失真。两份复查都没有改动作品。本试验验证检测方法，未比较大模型生成质量。

## 复现

从仓库根目录运行，先将 CC0 包放在 dist/BlenderPro-CC0。输出文件与目录必须尚未存在。

```sh
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P tests/texture_study.py -- work/spiral.blend
blender -b --factory-startup --disable-autoexec work/spiral.blend --python-exit-code 1 -P .trae/skills/blender-pro-for-trae/scripts/texture_review.py -- work/spiral-check --axis top
```

[建模流程与限制](../../.trae/skills/blender-pro-for-trae/references/texture.md) · [样片生成脚本](../../tests/texture_study.py)
