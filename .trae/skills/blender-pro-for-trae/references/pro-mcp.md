# Blender Pro 项目工具

仅在客户端确实提供 blender-pro 工具、用户允许本地处理、文件来自可信项目时使用。工具读项目相对路径，不接管当前 Blender 窗口。只用官方插件的测试、未授权的另存、只读且不允许生成报告的任务都跳过本组。操作原场景仍使用官方插件。所有新文件都在项目 blender-pro-output 的独立子目录中。

1. 创作简单圆角盒体组件时可用 `create_parts` 新建独立模型。parts 含唯一 name、三轴 size_mm、中心 center_mm，可选 radius_mm、segments。Z 向上。先确认这适合用户要的造型，不能把方块草模当成细化成品。
2. 对已保存的单件用 `inspect_model`。model 为相对路径，可传 objects 名称数组限定范围。报告按世界轴测量，轴向尺寸受旋转影响。只有 meters_per_unit 有值时才按单位换算。逐项确认开放边界是否出于设计需要。
3. 有装配要求时用 `check_assembly`。对小组件优先明确指定 objects。间隙阈值 tolerance 默认是所选范围最长轴的 0.0005。先查连接组与最近间距，再结合设计判断。不可把活动间隙一律焊死，也不能把相交当成装配合格。
4. 对单个静态资产用 `render_multiview`，读网格检查的跳过项，查看斜视图和必要的正侧背与剪影。audit_only 为真时只查网格。专门的灯光评审保留原灯光，不能用白模图判定成片质量。
5. 参考图和结果均为同机位、同尺寸、透明背景 PNG 且已经配准时，用 `compare_reference`，传 reference、render 和 registered=true。橙色为缺失、青色为多出。没有独立参考时不计算还原度。
6. 有[事实核查](fact-check.md)格式的两份 JSON 时，向 `verify_facts` 提供 profile 和 observations 路径。这里只比对已有观测，不能把未测项目填成通过。

7. 已保存的角色模型可用 `inspect_character`，model 填项目内 .blend，profile 填[角色还原与返工](character.md)的 plan JSON 文件，previous 可填上次返回的 report 路径。检查含分离网格和表面接触。已锁定的场景会核对内嵌基准。项目输出目录也为同一路径保留首份方案，省略 previous 不能换标准。不会改动 .blend。review 仍需目视检查。

出现错误先报告原因。原场景经授权修正并另存后，按同样范围重测。给出实际文件路径和未核项，不能把接通工具当成自动修模成功。
