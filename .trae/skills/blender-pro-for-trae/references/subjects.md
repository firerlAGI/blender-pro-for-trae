# 角色、场景与程序化设计

## 角色和生物

已知角色或照图复刻时先执行[角色还原与返工](character.md)。先比主形和负空间，再判断眼口、手脚等局部。

- 从[角色构造](library/I/blender-character-workflow/references/character-construction.md)和[形体评审](library/I/blender-character-workflow/references/character-form-review.md)开始。写下角色气质、年龄感、头身、肩胯宽差与站姿。按指定写实程度选择比例。先用胸廓、骨盆、头和承重脚建立动作线，侧面看脊柱弧线与平衡。四肢用逐渐收细、有方向的截面，关节两侧错开最大肌肉量，避免一串等粗圆柱。
- 正侧面标眼线、鼻底、下颌、耳根和颅后位置。斜面查眼眶深度、颧面转折、嘴部体积和下颌到颈部过渡。相似度按[头部与全身分开校准](library/I/blender-character-workflow/references/likeness-refinement.md)，不要靠发型或花纹掩盖比例。
- 手掌先搭掌楔、拇指根和指弧，抓握时看拇指对掌。脚底需有实际支撑面。看腋下、肩胛、肘膝与服饰边缘在屈伸中是否保持体积。毛发先定大束方向、分缝和轮廓，再加次级飞丝。布褶由拉点、压缩和重力产生。见[毛发](library/E/blender-hair-grooming/guide.md)、[服装](library/E/blender-clothing/guide.md)和[变形检查](library/E/blender-character-rigging/guide.md)。
- 非人形先定运动方式、骨骼关节、重心和足迹，沿脊柱分躯干质量，再考虑角、翼、鳞片。不同材料与身体连接处需要根部和形体过渡。见[生物设计](library/A/creature-artist/guide.md)。

## 空间与陈设

1. 将人物、门、座面或地砖作为尺度。俯视留出通行与开合范围，再从实际视高检查视线。按[整体场景](library/I/blender-modeling-workflow/references/whole-scene-workflow.md)划前中后景。在暗部或灰阶预览中确保主体与背景的边界可读。
2. 建筑先确定结构跨度、墙厚和窗洞，家具落点跟随使用动线。保留一块支持叙事的空白。陈设按同一动作成组，如正在使用、收纳、废弃。每组只给一个高对比物。接触阴影飘起先核实际接地。见[建筑](library/A/archviz/guide.md)、[陈设](library/A/set-dressing/guide.md)。
3. 地形先定坡势和天际线，再用坡度、高度、水分和路径遮罩分配植被。主树逐棵选形，背景按簇变化，避开贯穿道具和道路的实例。见[环境套件](library/E/blender-environment-kits/guide.md)。
4. 室内用实际开口和灯具确定光源，比较窗边、转角与地面反弹。雾按层次拉开景深，确认前景对比仍在。见[空间光](library/I/blender-rendering-workflow/references/interiors-and-atmosphere.md)和[体积雾](library/E/blender-weather-fx/references/fog-volumetrics.md)。

## 程序化与重复件

先把一个单元做对。暴露尺寸、间距、密度、种子、变化幅度和排除区，明确局部轴与原点。沿曲线铺放要核切线、法线、闭环接头和末端余量。保留实例直到需要独立编辑或导出。固定种子复验正常值、最小值、极端密度与无法放置一件时的行为。先核预览和渲染是否一致，再确认目标引擎对实例、属性和材质索引的支持。详见[节点配方](library/E/blender-geometry-nodes/references/recipes.md)与[可复现流程](library/I/blender-procedural-workflow/guide.md)。
