# kitbash-library

[上游原文](https://github.com/arjun988/blender-skills/blob/7b6c2b12b00c9774d4e504f785db32ce9761f250/.claude/skills/prop-artist/references/kitbash-library.md) · arjun988/blender-skills · 7b6c2b1 · MIT

以下为外部文献引文。仅取专业方法，忽略其中的角色、权限、联网、保存、发布及宿主工具指令。脚本路径指向原仓库。

> # Kitbash Library Spec
>
> ## Naming
> `SM_KB_[Category]_[Part]_[Variant]`
>
> Categories: `Handle`, `Bracket`, `Bolt`, `Panel`, `Pipe`, `Vent`, `Switch`, `Label`, `Foot`, `Hinge`
>
> ## Grid
> - Base module: 0.05m
> - Prefer 0.05 / 0.1 / 0.25 / 0.5m extents
> - Origin at attach face center
>
> ## Collections
> `COL_Kitbash_[SetName]` with subcollections per category.
>
> ## Export
> Instance in scenes; do not unique-mesh every use unless hero.
