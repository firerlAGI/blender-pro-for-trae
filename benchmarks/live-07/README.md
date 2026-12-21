# Blender Pro Live 0.7.0 视口实测

2026 年 12 月 18 日，macOS arm64、Apple M4 十核 GPU、Blender 4.5.3 LTS。测试在独立图形窗口中打开杯具工程（本地 `dist/cup-study/cup.blend`）。用场景原来的摄影机和照明，隐藏叠加层以便看清接触阴影。以下均为实际 3D 区域截图，右侧是 Pro Live 面板。

移动前（本地 `dist/live-07/auto.png`） · 移动后（本地 `dist/live-07/moved.png`） · 快速预览（本地 `dist/live-07/fast.png`） · 精看（本地 `dist/live-07/fine.png`）

![场景灯光与自动光追](preview/auto.png)

## 验收

- AUTO 首次进入 Cycles，视口采样上限 16。报告设备为 METAL，MetalRT 偏好为 AUTO，Cycles 日志显示 Using METAL layout。未更改用户的设备偏好。
- 在同一机位连续八次把碟子沿 X 移动 2.25 mm，检查到着色模式为 MATERIAL。停手后再次检查为 RENDERED。光追图里能看到碟子相对杯身移动了 18 mm。测试后归位。
- 棚拍环境下分别切换快速、造型、材质和精看。确认三个持续光追档的采样上限为 8、32、128。截图只表示截取当时的进度。首轮测试发现 Metal 的 POST_PIXEL 缓冲只含遮罩，发布版改用 Blender 视口区域截图。
- Live 开启期间保存副本，随后界面恢复精看。另起 Blender 打开副本，核对原引擎、设备、采样、降噪、预览像素大小和实体视图。手动切线框时会退出 Live，保留线框。另在出厂 EEVEE 空场景加载独立插件，关闭 GPU 后确认回退 CPU，关闭 Live 后恢复 EEVEE。
- TRAE CN 在隔离目录安装 VSIX 成功。用本地官方 Blender 插件的 execute_code 方法调用安装包中的脚本，实测 MODEL、SNAPSHOT、STOP。用 MCP SDK 客户端从打包服务的 read_live_frame 读回四张测试图和一次官方执行接口的截图。未使用付费模型跑完整 TRAE 对话，未测持续帧率。

## 复测

从仓库根目录运行。需要桌面会话与可见窗口。脚本只适合新启动的测试实例，完成后会退出该实例。在 macOS 上可把 blender 替换为 Blender 可执行文件绝对路径。

```sh
out=$(mktemp -d)
mkdir "$out/tmp"
TMPDIR="$out/tmp/" BLENDER_USER_CONFIG="$out/config" blender --factory-startup --disable-autoexec \
  -p 120 100 1270 780 "$PWD/dist/cup-study/cup.blend" --debug-cycles \
  --python-expr "import bpy; bpy.context.preferences.view.show_splash=False" \
  -P "$PWD/tests/live_window.py" -- "$out"
cat "$out/pass"
```

测试会在临时目录中生成截图、截图元数据与 saved.blend。脚本对这个明亮场景检查了亮像素比例，以免把灰屏当成完成图。首轮编译较久时可在预热后复测。
