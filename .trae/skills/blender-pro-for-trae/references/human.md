# 原创人物 · 独立工程

在当前项目根目录执行一次，保留原项目。只需已安装 Blender（Windows 5.3.0 验证），使用 Blender 内置 Python 和 NumPy。无远程请求、无额外依赖。路径带空格时用引号。若命令不在 PATH，Windows PowerShell 示例为

```powershell
& "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe" -b --factory-startup --disable-autoexec --python-exit-code 1 -P ".trae/skills/blender-pro-for-trae/scripts/human/figure.py" -- --out "human.blend"
```

按本机实际路径选择 Blender。使用项目技能的实际绝对路径也可以。用户未指定名称时使用 human.blend，若重名则使用新的文件名。指定的输出已存在时，保留原文件，询问用户或另建版本。用户指定只用官方接口时不能运行此命令。失败应报告真实错误，不以其他模型冒充结果。

脚本输出同名前缀的 -full.png、-angle.png、-rear.png、-face.png、.audit.json 和可编辑 .blend。检查退出码、HUMAN_SAVED、重开检查 reopened 及四张图。复核手脚、发际线、接缝、嘴眼。报告真实文件路径及未验项。任务只要求生成时到此为止，不在当前场景重复导入。用户要求在 Blender 中打开时先保护其他未保存工作。

## 人物库 0.16 RC1

用户明确说出下列模板名时使用对应 --look。仅有描述时选择最接近的体型和造型，逐项用显式参数覆盖。没有任何偏好时使用 studio。要求多名不同角色时使用不同脸型，每个角色单独保存。已有角色只换装时从其 audit.json 取 look 和 recipe，保留 face、skin、pants、frame、tone、eyes、hair、style、glasses，覆盖明确要求的项目。若旧角色使用自定义配方，请保留原配方。不得把同脸换色称作独立人物。

| --look | 默认体型 | 脸型 | 发型与发色 | 服装 | 配饰 |
| --- | --- | --- | --- | --- | --- |
| maple | 标准 | fern | 栗色双辫 | 松绿连帽衫、宽松长裤 | 雀斑 |
| jet | 宽肩 | jet | 黑色上梳短发 | 铁锈红绗缝外套、宽松长裤 | 无 |
| sol | 高挑 | clay | 深棕短卷发 | 亮黄圆领短袖、短裤 | 无 |
| alpine | 厚实 | alder | 银灰短发 | 深蓝绗缝外套、宽松长裤 | 圆框眼镜 |
| pearl | 纤细 | luna | 蜂蜜金双辫 | 酒红翻领短袖、修身长裤 | 雀斑 |
| court | 宽肩 | bay | 黑色短卷发 | 象牙白翻领短袖、短裤 | 无 |
| mist | 紧凑 | jade | 黑色齐肩发 | 紫色连帽衫、宽松长裤 | 圆框眼镜 |
| dune | 高挑 | ash | 灰棕上梳短发 | 鼠尾草绿圆领短袖、修身长裤 | 雀斑 |
| breeze | 紧凑 | arc | 黑色马尾 | 象牙白海魂衫 | 无 |
| forge | 宽肩 | stone | 黑色寸头 | 铁锈红工装 | 无 |
| lilac | 纤细 | heart | 铜红波浪发 | 紫色毛衣 | 圆框眼镜 |
| atlas | 厚实 | ridge | 银灰短发 | 松绿工装 | 圆框眼镜 |
| cove | 高挑 | oval | 深棕波浪发 | 亮黄拼色衫 | 无 |
| ink | 高挑 | reed | 灰棕齐肩发 | 深蓝海魂衫 | 圆框眼镜 |
| harbor | 紧凑 | flint | 栗色短发 | 蓝绿海魂衫 | 无 |
| sun | 标准 | dawn | 蜂蜜金盘发 | 沙色工装 | 无 |
| pulse | 厚实 | ember | 深棕寸头 | 冰蓝拼色衫 | 无 |
| studio | 标准 | auto | 深棕盘发 | 蓝绿夹克 | 无 |
| field | 宽肩 | auto | 黑色短发 | 深蓝夹克 | 无 |
| city | 纤细 | auto | 栗色齐肩发 | 酒红毛衣 | 无 |

命令中写英文小写值。替换发型和衣服无需改变体型和脸型。例如「保留 Atlas 的脸，改成高挑身材，穿象牙白海魂衫，去掉眼镜」用 --look atlas --frame tall --outfit sailor --color ivory --glasses none。

- --pants fitted 修身长裤、straight 宽松长裤、shorts 及膝上方短裤。运动鞋沿用原版。--skin natural 自然、freckles 雀斑、classic 旧版材质。未指定时按各模板取值，旧模板默认 natural。
- 同一角色只换装时，保留 --look 并覆盖服装。例如 “把 Lilac 换成松绿色连帽衫、宽松长裤、双辫和雀斑” 使用 --look lilac --outfit hoodie --color pine --pants straight --style braids --skin freckles。生成时指定新的 --out 路径。
- --face fern 柔和笑脸、jet 宽颌窄眼、clay 高颧圆脸、alder 直鼻方颌、luna 椭圆脸、bay 丰唇、jade 细长眼、ash 清晰下颌。旧版选项同样可用。
- --face arc 柔和颧颊、ridge 深鼻梁方颌、heart 心形、stone 宽颌、oval 椭圆、ember 宽鼻丰唇、reed 窄长、dawn 饱满笑脸、flint 长下巴、auto 沿用体型默认。指定十七种命名脸型时脸部混合与身材独立，局部五官变化可另用配方。
- --frame classic 标准、broad 宽肩、slim 纤细、compact 紧凑、solid 厚实、tall 高挑。没有独立年龄、性别或精确身高滑杆。
- --style bun 盘发、crop 侧梳短发、bob 齐肩直发、buzz 寸头、wave 波浪短发、pony 马尾、coils 短卷发、braids 双辫、crest 上梳短发。
- --hair espresso 深棕、black 黑、chestnut 栗、silver 银灰、copper 铜红、honey 蜂蜜金、ash 灰棕。
- --tone sienna 暖棕、porcelain 浅色、golden 金调、umber 深棕、cocoa 可可、rose 玫瑰调。--eyes brown 棕、hazel 榛、slate 灰蓝、jade 绿。--glasses round 圆框、none 无。眼镜只建镜框。
- --outfit jacket 运动夹克、knit 圆领毛衣、utility 双贴袋工装、sailor 海魂衫、collegiate 拼色衫、hoodie 连帽衫、puffer 绗缝外套、polo 翻领短袖、tee 圆领短袖。海魂衫和拼色衫主要改图案。连帽衫的帽子放在背后。
- --color teal 蓝绿、navy 深蓝、wine 酒红、sage 鼠尾草绿、sand 沙色、black 黑、ivory 象牙白、rust 铁锈红、iris 紫、ice 冰蓝、pine 松绿、lemon 亮黄。


- --viewport lite 用于轻量、低配等要求。编辑时隐藏密集发丝与睫毛，渲染仍有完整细节。默认 full。两种模式均保留形态键和骨骼。检查 .audit.json 内 probes 的 full 与 lite，表示视口求值可见面数。不能以此推断实际帧率或显存。

需要微调五官时复制 scripts/human/studio.json 后通过 --recipe 传入。配方优先于 --look 的默认值，显式单项命令行选项优先于配方。配方使用完整 edit 和 sculpt 项，前者绝对值不超过 0.65，后者不超过 1。gaze 是两轴视线角，绝对值不超过 12 度。不要修改原配方。

所有角色均为成人比例。有 49 根 FK 骨骼和初步权重，无 IK、布料模拟、完整口腔或动作捕捉保证。检查静止姿势、逐个骨骼绕局部 X 轴旋转后的皮肤与四件衣鞋相交情况。检查不涵盖头发、拉链、衣物之间的接触或复杂组合动作。内部对象 Track jacket 泛指上衣，Garment 属性记录实际款式。头发、眉睫按生成时定位，极端形变另行检查。

## 数据来源

人体、UV、服装辅助面与关节来自 [MakeHuman HM08 / MPFB2 base.obj](https://github.com/makehumancommunity/mpfb2/blob/master/src/mpfb/data/3dobjs/base.obj)（Git blob d26635e9326e3cca30778fd7b9c00062b03cce09）。形变文件来自 [MakeHuman](https://github.com/makehumancommunity/makehuman)，清单见 scripts/human/sources.json。源数据标记 CC0 1.0，作者包括 Manuel Bastioni、Data Collection AB、Joel Palmius、Jonas Hauquier。figure.npz 为四种成年形态按 0.14、0.13、0.46、0.27 混合后的重排坐标、UV、面和关节，hm08.npz 保存四种成年头部与形变。宽肩与纤细款对头部重新混合，对颈部平滑衔接，同步调整身体、衣物和关节。studio.json 含 [MediaPipe 标准脸](https://github.com/google-ai-edge/mediapipe/blob/master/mediapipe/modules/face_geometry/data/canonical_face_model.obj) 的八项比例测量值。没有附带推理模型或该标准脸网格。

逐文件归属、原始许可与版本见 [NOTICE.md](../NOTICE.md) 和 [provenance.json](../scripts/human/provenance.json)。0.15 新增九种命名脸型，沿用原四组成人基型和目标数据。未引入额外模型权重。新建的贴袋、镜框和发丝只做静态造型，无头发物理或口袋碰撞检测。

0.16 增加八种脸型。短袖以大臂、短裤以大腿验证权重，短裤下沿应在大腿区间并与鞋分离。发辫随头骨刚性移动，帽子随衣身移动，不含动力学模拟。
