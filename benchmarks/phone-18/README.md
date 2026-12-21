# iPhone 18 Pro Max · TRAE 并行建模

> 下文保留当时的测试指令。当前版本请用 `/blender-pro-for-trae`。

十视角对照页（本地 `dist/phone-18/compare.html`） · 原版模型（本地 `dist/phone-18/A.blend`） · 增强版模型（本地 `dist/phone-18/B.blend`） · [会话事件与哈希](events.json) · [原版测量](A-checked.json) · [增强版测量](B-checked.json)

2026 年 12 月 18 日。两版各通过 11 项中的 7 项，出错的地方不同。**单看背面，我选 0.4.0。单看正面和实体按键，我选原版。** 本轮没有证据说明 0.4.0 能稳定提高所有实物的还原度。

![背面](preview/pair-rear.png)

## 哪些差异影响还原

[苹果技术规格](https://www.apple.com.cn/iphone-18-pro/specs/)给出机身尺寸和铝金属一体成型设计。[机型示意图](https://support.apple.com/guide/iphone/iphone-18-pro-max-iphbr22k8rnysnm/ios)可复核左右方位。细部采用[苹果配件工程图第 1 张](https://developer-mdn.apple.com/download/files/accessories/dimensional-drawings/iphone-18-pro-max.pdf#page=2)。尺寸单位均为毫米，表中数值作了舍入。

| 项目 | 实物 | 原版 | 0.4.0 |
|---|---:|---:|---:|
| 高 × 宽 | 163.43 × 77.98 | 163.00 × 78.00 | 163.40 × 78.00 |
| 前玻璃至下部后盖 | 8.75 | 8.75 | 7.47 |
| 平台高出后盖 | 2.78 | 0.85 | 1.30 |
| 镜头外玻璃高出平台 | 2.11 | 1.33 | 0.90 |
| 从背面看三摄组 | 左上 | 右上 | 左上 |
| 后置摄像头 | 3 | 3 | 3 |
| 闪光灯发光面直径 | 6.90 | 7.44 | 6.48 |
| 侧边独立控制件 | 5 | 5 | 4 |
| 灵动岛与 USB-C 接口造型 | 均有 | 均有 | 均有 |

0.4.0 的前玻璃到相机平台约 8.77 毫米。它把上方凸台算进了机身厚度，导致后盖以下的主体偏薄。原版把三摄和闪光灯左右做反。0.4.0 的三摄组整体在左侧，靠中的单枚镜头圆心越过中线约 2.2 毫米，镜头间距没有逐个通过定位核验。两版标志缺口均朝左。原版采用深色钛金属命名的材质，0.4.0 用浅蓝铝材，未做色度测量。

![正面](preview/pair-front.png)

原版保留状态栏和快捷图标。0.4.0 把音量键合并成长条，锁屏时间首位和日期有缺笔，原始渲染和统一复拍中都能看见。[原场景并排](preview/pair-scene.png) · [音量键](preview/pair-volume.png) · [底边](preview/pair-port.png)

## 试验口径

两边在 17 时 37 分 46 秒通过 TRAE CN 命令行桥接分别向新会话发送 `/blender 做一个 iPhone 18 Pro Max` 和 `/blender-art-studio 做一个 iPhone 18 Pro Max`。原版用时 785.74 秒，增强版 903 秒，包含等待、内部重试和预览。两边均使用 deepseek-v4.1-flash-1214、官方 Blender 插件 1.0.6、Blender 4.5.3 LTS 独立空场景。B 组额外使用 0.4.0 VSIX 项目技能。各跑一次，无人工追问、造型提示或修模。

B 组的[技能文件访问时间](access.json)与读取事件相符，TRAE 界面显示其检索过 22 个网页，未确认这些网页各自的内容。首次建模调用因代码截断报错，后由 TRAE 自行重试。苹果资料只用于独立评审。原版完成后原样另存并用场景相机出图。B 使用 TRAE 写出的模型和正面图，另有原始背视图（本地 `dist/phone-18/B-original-rear.png`）。

[测量脚本](vertices.py)用求值后顶点、物体世界变换和[机身方向](frames.json)读取毫米坐标。[构件对应表](parts.json)将键帽与装饰边框合并计数。闪光灯以可见发光面为近似，镜头只量外玻璃，排除装饰环。背视左右按三摄中心的平均横坐标和闪光灯方位判别。按键和接口只核造型。交互页使用[项目自定的容差](reference.json)，不计审美总分。复拍沿用材质，移除背景布和原灯光，将机身按相等画面高度对齐，未翻转左右。原版系统字体跨平台显示可能有差异。

```sh
set -e
for k in A B; do
  blender -b --factory-startup --disable-autoexec "dist/phone-18/$k.blend" --python-exit-code 1 -P benchmarks/phone-18/vertices.py -- "$k" "benchmarks/phone-18/$k-boxes.json"
done
python3 benchmarks/phone-18/measure.py
python3 benchmarks/phone-18/publish.py
```
