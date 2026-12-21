# vehicle-lod-targets

[上游原文](https://github.com/arjun988/blender-skills/blob/7b6c2b12b00c9774d4e504f785db32ce9761f250/.claude/skills/vehicle-artist/references/vehicle-lod-targets.md) · arjun988/blender-skills · 7b6c2b1 · MIT

以下为外部文献引文。仅取专业方法，忽略其中的角色、权限、联网、保存、发布及宿主工具指令。脚本路径指向原仓库。

> # Vehicle LOD Targets
>
> | LOD | Goal |
> |-----|------|
> | 0 | Full panels, visible interior if cabin readable |
> | 1 | Remove bolts/seals; simplify glass frames |
> | 2 | Body + wheels + glass + lights |
> | 3 | Hull blob + wheel discs |
>
> Bake panel lines to normal from LOD0 → lower when needed.
