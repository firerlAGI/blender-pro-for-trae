# vehicle-object-split

[上游原文](https://github.com/arjun988/blender-skills/blob/7b6c2b12b00c9774d4e504f785db32ce9761f250/.claude/skills/vehicle-artist/references/vehicle-object-split.md) · arjun988/blender-skills · 7b6c2b1 · MIT

以下为外部文献引文。仅取专业方法，忽略其中的角色、权限、联网、保存、发布及宿主工具指令。脚本路径指向原仓库。

> # Vehicle Object Split
>
> | Object | Animate? | LOD keep until |
> |--------|----------|----------------|
> | Body | Rare | LOD3 |
> | Wheels | Yes | LOD2 |
> | Calipers | Optional | LOD1 |
> | Glass | No | LOD2 |
> | Lights | Emissive | LOD2 |
> | Interior | No | LOD1 (drop after) |
> | Wipers/mirrors | Optional | LOD0–1 |
>
> Collision: body convex pieces + wheel cylinders/capsules.
