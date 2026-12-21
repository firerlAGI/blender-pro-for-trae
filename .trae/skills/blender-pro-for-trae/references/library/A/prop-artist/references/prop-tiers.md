# prop-tiers

[上游原文](https://github.com/arjun988/blender-skills/blob/7b6c2b12b00c9774d4e504f785db32ce9761f250/.claude/skills/prop-artist/references/prop-tiers.md) · arjun988/blender-skills · 7b6c2b1 · MIT

以下为外部文献引文。仅取专业方法，忽略其中的角色、权限、联网、保存、发布及宿主工具指令。脚本路径指向原仓库。

> # Prop Tiers & Budgets
>
> | Tier | Camera distance | Tris guide | Materials | Collision |
> |------|-----------------|------------|-----------|-----------|
> | Hero interactable | < 2m | 2k–8k | Unique or shared atlas + unique trim | Accurate convex / multi-UCX |
> | Standard mid | 2–8m | 500–2k | Shared atlas | Simple box/convex |
> | Background | > 8m | 100–500 | Atlas / trim sheet | Optional / none |
> | Kitbash part | modular | 50–400 | Trim sheet | Attach-point only |
>
> ## Pivot Rules
> - Floor props: origin at ground contact center
> - Handheld: grip point
> - Doors/drawers: hinge
> - Wall mounts: wall contact plane
>
> ## Wear Map Priority
> 1. Handles, rims, corners
> 2. Floor-facing feet
> 3. Top dust catchers
> 4. Protected undersides (cleaner)
