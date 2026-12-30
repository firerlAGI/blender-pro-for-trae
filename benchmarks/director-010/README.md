# 影视编导实测 · 月亮是镜头

在 TRAE CN 新项目使用 MiniMax M4，加载官方 Blender 技能和 0.10.0 的编导技能，通过官方 Blender MCP 2.2.4 操作 Blender 4.5.3。要求制作 6 秒、24 fps 的概念发布会片头，先让观众误判，到下一镜揭晓。只用几何替身，模型自行决定故事、景别和时机。

![第 40、41、70、100、101 帧，从月亮到背面镜头再到亮屏](key.jpg)

[分镜原稿](director.json)由 TRAE 会话编写。会话调用 build 和 key 预演，生成五张关键帧。[审片意见](review.json)由独立 AI 助手复看片段后另写。模型没有交付单独的审片文件。第 41 帧的圆盘还缺少让人认出镜片的细节，意见中保留了补拍建议。图中是原稿预演。

用最终 VSIX 内的脚本在本机后台重放原稿，得到 480 × 270 的 144 帧无声预演和可重开的独立场景。对照第 40、41、70、100、101 帧，重放与 TRAE 现场输出的 RGB 像素一致。这个结果验证分镜可复现，单次实验无法说明观众是否理解揭晓。

## 复测

在仓库根目录运行下面的命令核对镜头与审片范围。预期只有 lens 建议补拍。

```sh
python3 .trae/skills/blender-pro-for-trae/scripts/director.py benchmarks/director-010/director.json --review benchmarks/director-010/review.json
```

安装新版扩展后，右键本目录的 director.json，选择「用分镜文件预演」。选择「关键剪点」可查看上图五帧，选择「全片连续预演」可看完整节奏。将复制的指令粘贴到连接 Blender 的 TRAE 对话。示例仅使用基础几何体，可在空场景试拍。不同设备和采样设置可能产生细微像素差异。
