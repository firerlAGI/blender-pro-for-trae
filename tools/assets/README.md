# 构建 Blender Pro CC0 素材包

[使用与许可说明](USAGE.md) · [下载清单](sources.json)

素材包与 VSIX 分开构建。以下命令在仓库根目录执行，需要 Git、curl、Python 3、Blender 4.5 LTS 和约 2 GB 空间。第一步联网，之后可离线运行。缓存目录可自行指定。重新构建请使用专用输出目录，避免覆盖自己的素材或分类。

```sh
python3 tools/assets/fetch.py work/assets-08
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P tools/assets/models.py -- work/assets-08/kenney work/assets-08/built
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P tools/assets/surfaces.py -- work/assets-08 work/assets-08/built
python3 tools/assets/assemble.py work/assets-08 dist/BlenderPro-CC0
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P tools/assets/verify.py -- dist/BlenderPro-CC0
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P tests/assets_smoke.py -- dist/BlenderPro-CC0/assets.json
```

固定版本中有 142 条模型记录的 size 与 GLB 实际长度不一致。转换器检查固定提交、工作区、GLB 文件头和资源引用，再按实际文件记录 SHA-256。资产数量以 catalog.json 中的 50 个三维包为准，不读取另列的二维素材。更新来源时需要复查许可、数量、映射表、下载校验值及导入结果。

打包输出 `dist/BlenderPro-CC0.zip`。原始材质压缩包只取需要的 JPG 通道，不加载上游的 Blender 工程或脚本。模型以未链接到场景的集合保存，保留源文件层级。含动画的标记来自 GLB 声明，测试仅检查静态导入、贴图、资产标记和预览存在性。
