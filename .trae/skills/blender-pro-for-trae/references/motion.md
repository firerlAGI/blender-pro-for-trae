# 动作、模拟与交付

## 先讲清动力

写明驱动、支点、约束、跟随件、受力结果和结束状态。确定帧率、时长、拍摄角度和循环要求。用接触、预备、发力、最大位移、缓冲和停稳几个姿势测试节奏。先锁主体的位移和重心弧线，再错开末端动作。确认速度变化有原因，匀速机械转轴不套用人体缓入缓出。

- [机械](library/I/blender-animation-workflow/references/mechanical-animation.md)按真实转轴或滑轨设置原点。转动一整圈看最小间隙。齿轮转角随齿数成反比，外啮合时方向相反。查驱动件与从动件的连接，不仅看首尾姿态。
- [角色](library/I/blender-animation-workflow/references/humanoid-motion.md)在支撑期锁足，查脚跟、脚掌、脚尖依次受力，髋部先移向支撑侧。肩胯相对转动，手脚弧线要连续。全速看重量感，逐帧看打滑、关节翻转、衣物和配件穿插。
- [模拟](library/I/blender-simulation-workflow/guide.md)先确认单位、缩放、重力、碰撞形状和初始交叠。短段低成本测试，物体穿透优先查每步位移与有效厚度，再调子步和迭代。源参数变化后单独生成新缓存，保留既有成果。毛发和布料先核绑定点和静止下垂。
- [循环评审](library/R/animation-quality-gate/guide.md)检查起点、极值、接触、最差帧前后与跨界速度。周期 N 的重复姿势放在起始帧加 N，输出 N 张，避免末帧重复。镜头运动与主体分开检查。单帧不能证明运动自然。

## 根据交付目标裁剪

白模到此无需展开或导出。实时资产先定距离和平台预算。优先保留轮廓、关节和交互点，再简化平坦处。确认法线、UV、烘焙切线、碰撞代理和细节层切换，检查远近跳变。只执行用户要求的输出。

导出前记录单位、轴向、变换、层级、原点、动作范围、贴图依赖。另开干净场景或隔离进程重导入新产物，对照尺寸、材质、部件数量、相机与关键帧。原工程保留编辑能力。无法重载时明确标为未验。目标细则见[交付验证](library/E/blender-export-pipelines/references/verify-delivery.md)、[游戏优化](library/E/blender-game-optimization/guide.md)、[碰撞代理](library/A/collision-proxy/guide.md)、[标牌](library/I/blender-signage-workflow/guide.md)。
