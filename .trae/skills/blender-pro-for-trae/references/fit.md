# 多视图校准

已知实物先按[事实核查](fact-check.md)确认版本与尺寸口径，再做视图校准。

记录输入视图、画幅、主体包围框、基准尺寸、必须对应的轮廓与定位点。把看不见的背面标成推断。没有参考图时只做形体与装配评审，不编造相似度。

1. 用平行线汇聚和同尺寸物体的远近变化判断透视。先匹配机位、视角、焦距或正交尺度，再锁定画幅。正侧视图用共同高度，正顶视图用共同宽度，侧顶视图用共同深度。若矛盾，优先可信尺寸并报告剩余冲突。
2. 去除背景、标注、投影和遮挡物，分别检查主体和关键部件的轮廓。只有相同投影、对应朝向、有效遮罩时才量交并比。计算交集像素数除以并集像素数，空并集记为不可用。质心偏移以参考框宽高分别归一。薄杆、孔洞和左右不对称需单独看。
3. 若所有部件同向平移，先核相机和构图；外框正确但局部错位，改局部锚点；正面正确但侧面过重，调整厚度或截面。每次改一个原因，使用相同机位复测已通过的视图。
4. 保留本轮最好的版本。达到用户要求、两视图彼此冲突、继续修改无收益或耗尽预算时停止，报告最明显的残差和未看到的区域。二维轮廓吻合无法证明背面几何或着色正确。

已配准、同画幅、带透明背景的两张 PNG 可用 Python 3 与 Pillow 运行 `python3 scripts/fit_masks.py ref.png render.png`。脚本拒绝全空、全实、无透明通道或尺寸不匹配的输入。返回的框是左、上、右、下，右下边界不包含在内。正偏移指右或下。没有指定参考时，不要用两个自由创作的作品互相计算相似度来评价优劣。

## 从参考分解到局部复测

按[视图配准](library/R/orthographic-registration/guide.md)、[约束](library/R/multiview-constraint-solver/guide.md)、[定位点](library/R/landmark-fit-repair/guide.md)拆开处理。给关键尖端、开孔中心、轮廓拐点命名。先在每个画幅记录同一组点，再调整源截面控制点。只有颜色错位就检查[图集](library/R/atlas-uv-fitting/guide.md)，不要推歪网格。线稿见[线框重建](library/R/wireframe-to-3d/guide.md)。正面遮住的接头改看侧面，轮廓与局部标记分开复验。

允许本地 Python 和 Pillow 时从技能根目录运行 `python3 scripts/fit_views.py job.json`。路径相对任务 JSON。每个视图须人工确认已配准，参考与结果使用相同投影、方向、画幅和像素比例。仅在所有视图同一像素尺度且主体范围相同才设 common_pixel_scale 为 true。支持 front、back、right、left、top。容差根据项目设定。

```json
{
  "tolerance_px": 3,
  "common_pixel_scale": true,
  "views": {
    "front": {
      "registered": true, "reference": "front-ref.png", "render": "front.png",
      "landmarks": {"pivot": {"reference": [80,100], "render": [84,98]}}
    },
    "right": {"registered": true, "reference": "side-ref.png", "render": "side.png"}
  }
}
```

上例应将投影位置向左 4、向下 2 像素。correction_px 是参考减结果，与报告中 drift_pixels 的方向相反。缺失的结果定位点记为未验。共享轴有冲突先校准参考，其次看相机和整体轮廓，最后看局部。未比较的轴不算通过。脚本不估计相机、自动变形或给审美打分。

即使外框相同、整体交并比接近 1，也要检查 local_edges。它逐行比较左右边，逐列比较上下边，并在容差内查找邻近边缘。local_silhouette 表示存在超差的局部轮廓。worst 给出最严重的行或列，从 0 起算。先在对应部位看图，检查遮挡或配准问题，再决定如何改形。
