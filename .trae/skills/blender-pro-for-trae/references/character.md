# 角色还原与返工

用户点名某个角色、吉祥物、玩偶或要求像给定角色时使用。只读评审仅调用 audit_scene，不锁定场景、不保存。先看[主体与环境](subjects.md)的角色段。结构检查和独立看图都要做，任何一项失败都不进入下一阶段。

## 建模前锁定依据

1. 使用用户给的版本或核对同一版本的公开角色图。确认参考中真实可见的正面、侧面、姿势和遮挡。记录来源、头顶、眼线、下巴、肩、腹部最高凸点、髋和足底，标出必须有和不应出现的部件。不要凭类别添加角、耳朵、鼻子、尾巴等。只有单张图时按[照片流程](photo.md)处理，侧面没依据就标推断。不能查看参考时只做明确标注的草稿。
2. 在首次建模前按参考锁定检查项、高度、可接受范围，保存为本轮独立的 plan。按参考中实际可见的转折选点。直筒角色可以要求直边，不套用通用头身比、角色名或以往测例。未配准透视图只能支持定性判断或保守的造型约束，不能声称实测精度。
3. 先塑造头、颊、下颌、胸腹、骨盆等主要体积。需要分层时用相互错开的体块或有前后偏移的截面，检查下巴能否遮挡胸口、腹部是否前凸。连续曲面同样要表达转折。先看去掉五官、颜色和配饰的正面、侧面、斜面。表情和手势不能补救轮廓。

## 在 Blender 里实测

可信项目中用官方 execute_blender_code 和随包的 scripts/character_guard.py。无须安装依赖。plan 仅含以下字段。每个检查都按当前参考单独填写，不能从生成结果倒推目标。

- objects 是显式的头和躯干主体网格名列表。合并测量，排除地面、眼睛、鼻子、独立四肢和遮挡物。主体若与附肢合并且检查层被遮挡，先在主形阶段单测，后续按分区或配准轮廓复核，不能拿附肢宽充当体宽。
- 第一个主体对象应是连接主干。所有可见的渲染网格都会检查是否通过真实表面接触连回它，包含同一对象内的分离网格。不要让辅助地面或支架形成错误连接。可在建模前用可选的 exclude 字典列出背景、布景或设计上明确悬浮的部件，键是准确对象名，值是依据。不要把手爪、五官或配件加入排除表。
- facing 指定水平朝向 -Y、+Y、-X 或 +X，世界 Z 向上。所有高度和差值用选中主体高度归一化。0 为最低点，1 为最高点。
- checks 中每项填唯一 name、source（依据和观察部位）、metric、at、min 或 max。width 是正面左右跨度，depth 是侧面前后跨度，forward 与 rear 是朝前或朝后的最外点。at 为从低到高三个高度，取中间值减两端线性插值。正数是凸出，负数是内收。比如参考显示两体块间的收窄至少占主体高度的 4%，则 width 的 max 为 -0.04。这个数字只解释单位，禁止作为默认要求。单个高度的 width 或 depth 可另验绝对比例。
- 必须包含反映身份特征的正面和侧面三点检查。可以用多组高度，分别测下颌转折、额头、腹部等。两处一样宽不代表中间形状一致。参考不足一面时保留未核，不填虚构目标。

按实际路径替换 skill_dir。以下变量跨调用需要随任务保留，不能把测得的值写回 plan。

```python
import runpy
# 变量均取自本次已核对的参考。此示例适用于正面和侧面均有内收的情况。
plan = dict(objects=body_names, facing=facing, checks=[
    dict(name='front_span', source=front_note, metric='width',
         at=front_levels, max=-front_recess),
    dict(name='side_profile', source=side_note, metric='forward',
         at=side_levels, max=-side_recess)])
guard = runpy.run_path(skill_dir + '/scripts/character_guard.py')
inspect_scene, require_scene = guard['inspect_scene'], guard['require_scene']
lock_plan, save_reviewed = guard['lock_plan'], guard['save_reviewed']
lock_plan(plan)  # 在本次授权建模的场景开始塑形前调用
# 建好主体和肢体后再测量
report = inspect_scene(plan)  # 返工后传入第二个参数 previous
print(report)
```

**先按 decision 分流。** rework 时依次处理 failed，correction 为目标减实际的归一化差值。width 负值要收窄，forward 正值要向前。先动截面、厚度或相对位置，再同机位重测。保存上一份报告作为 previous，用 inspect_scene(plan, previous) 重算。unchanged 表示失败项没有改善，回到主体重建。regressed 表示有退步，复核并保留较好版本。严禁用替换目标、换镜头或调色过关。unverified 或缺项时补证据，不能进入已还原状态。

**锁定与返工。** 基准随场景保存。inspect_scene 首次调用也会锁定，省略 previous 不会重置。不要清理检查器的场景属性。若参考冲突，报告依据和原方案的失败项。只有用户重新确认的独立任务才可在新场景重建标准。

**连接检查。** contacts.detached 列出未接上主体的对象，disconnected 细分到网格中的独立部分。等价的 failed 条目以 detached/ 开头。先查手脚、指尖、尾巴、牙齿和眼睛等附属体的根部。将根部接合到正确表面并复核斜侧角度。不能只设父级或合并对象。连接检查要求几何表面相接，不判断接在了哪个解剖部位。最多检查 512 个网格分区、200 万三角面，实例需在工作副本实体化。不能完成检测时标明未核。

## 独立看图后才放行

review 仅表示可以看图。暂时放下生成说明，逐一对照参考与实际正面 front、侧面 side、斜面 three_quarter，分别记录主体转折、前后遮挡和识别特征，再检查不该有的部件、五官位置和关节。不能只按网格数量或自己写的代码判断。对能配准的透明蒙版用[多视图校准](fit.md)核对关键区，优先修局部偏差。看不清、偏差未修或依据缺失都不能填通过。

**细化前调用 require_scene，完成全部改动后重新测量并复拍。**reviewed 是与本轮看图对应的 report，evidence 用三个视图名为键，每项含布尔 match 和具体 observation。任何可见改动都要重新测量、看图和记录，包含五官、附肢和颜色。

```python
evidence = {v: dict(match=matches[v], observation=notes[v])
            for v in ('front', 'side', 'three_quarter')}
require_scene(plan, reviewed, evidence)
# 通过后再细化。定稿时以最后一次测量和对应三视图生成 final_report 与 final_evidence。
# 仅在用户允许保存新文件时调用，传入不存在的绝对路径
save_reviewed(new_blend_path, plan, final_report, final_evidence)
```

保存副本由 save_reviewed 在写入前立刻重验，禁止替换成直接保存。其他格式导出前紧接着执行 require_scene，期间不再编辑。异常时停止本次后续操作，不捕获异常继续保存。只在授权范围内返工。限定官方工具且不能运行随包脚本时，用同一次允许的代码在实际求值三角面上切片并按相同规则检查。没有能力测量或预算耗尽时说明偏差，交付草稿及未核项，不宣布还原完成。明确要保存阶段稿时可另存标注为草稿的文件。检查器只验证所选几何与已记录的评审，没有独立识图能力。
