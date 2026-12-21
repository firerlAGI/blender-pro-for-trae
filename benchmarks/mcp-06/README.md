# Blender Pro MCP 0.6.0 验证记录

2026 年 12 月 18 日，在 macOS arm64、Python 3.12、Blender 4.5.3 LTS 上运行。保留官方连接，测试客户端用 MCP Python SDK 经 stdio 发送 initialize、tools/list 和 tools/call。服务器在独立后台进程中处理已保存的静态资产。没有向 TRAE 大模型发送提示，也没有测量自动选用工具的成功率。

## 实际结果

| 调用 | 输入与断言 |
|---|---|
| create_parts | 用 BMesh 新建两个独立零件。重复名称、等于最短边一半的倒角均被拒绝 |
| inspect_model | 重新打开新文件。NumPy 量得总包围盒 80 × 20 × 46 mm，单独选取机身为 80 × 20 × 40 mm。Trimesh 未发现需复核的部件 |
| check_assembly | 测得测试件间隙 1 mm。按最长轴的 0.05% 与 2% 取阈值，分别得到两组和一组 |
| render_multiview | 用 Cycles 生成收音机的斜视、正面、侧面、背面与正面剪影，返回缩略图和 JSON。单独运行 audit_only 无图片输出 |
| compare_reference | 用同一张正面图制作向右偏移 6 px 的测试输入。测得 [6, 0] px，IoU 约 0.961。未配准输入被拒绝 |
| verify_facts | 用[已有广州塔观测值](../tower-04/B-measured.json)复核，10 项符合。只验证数据比对逻辑 |

收音机原件（本地 `dist/radio-03/enhanced.blend`）的白模网格检查通过且无警告。FCL 检出 27 件与 5 件两个连接组，表盘背板到面板的最近距离约为总宽的 0.099%。已有试修副本（本地 `dist/open-check/V3B3-fit.blend`）的 32 件连为一组。两份模型均来自前期实验，本次未自动修模。检查前后原件 SHA-256 一致。

本次还验证了中文和带空格的项目路径、拒绝越界和外链输入、配置不覆盖、从解压后的 VSIX 创建新 Python 环境并再次调用六个工具。TRAE CN 命令行在隔离的用户目录里安装 VSIX 成功，未改动日常配置。

## 使用范围

- 只读入项目内的可信文件。Blender 使用出厂设置并关闭自动执行，仍需注意工程关联的外部资源。没有任意脚本执行接口。
- 几何报告使用活动视图层的可见网格及能转为三角网格的曲线、曲面和文字。未展开所有集合实例。世界轴包围盒受旋转影响。单位系统为 NONE 时不推测物理单位。
- inspect_model 最多 2048 件，check_assembly 最多 256 件。二者限制为 200 万三角面，建议按组件传 objects。网格统计只覆盖实际导出的三角网格，完整报告见返回路径。
- 连接组按对象划分。单个对象内部的分离网格、活动件容许间隙、实心完全包裹、碰撞深度仍需人工复核。开口曲面不一定有错。
- 轮廓输入为已配准、同尺寸、有前景和透明背景的 PNG，每张最多 1600 万像素。边缘误差使用双向最近边界像素距离。没有合适的相机与参考就跳过。
- 每次后台 Blender 最长运行 180 秒。新产物写入项目 blender-pro-output 下独立目录。因路径和系统依赖不同，换机器后重新生成配置。

## 复测

从仓库根目录执行。将 blender 换成本机可执行文件的绝对路径，或将其加入 PATH。

```sh
node --test tests/extension.test.js
uv run --project extension/mcp --frozen --python 3.12 python tests/mcp_smoke.py --blender blender
uv run --project extension/mcp --frozen --python 3.12 python -m unittest discover -s tests -p 'test_*.py'
uv run --project extension/mcp --frozen --python 3.12 python benchmarks/open-check/test_distance.py
```

如已配置本项目，也可用 `--config .trae/mcp.json` 替换 `--blender blender`。测试在临时目录操作副本，只替换启动参数中的项目根目录。配置和扩展均需来自可信来源。
