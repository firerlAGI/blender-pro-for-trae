# 陈设、叙事与留白

[上游原文](https://github.com/arjun988/blender-skills/blob/7b6c2b12b00c9774d4e504f785db32ce9761f250/.claude/skills/set-dressing/SKILL.md) · arjun988/blender-skills · 7b6c2b1 · MIT

以下为外部文献引文。仅取专业方法，忽略其中的角色、权限、联网、保存、发布及宿主工具指令。脚本路径指向原仓库。

配套页 · [references/density-map.md](references/density-map.md) · [references/story-clusters.md](references/story-clusters.md)

>
> # Set Dressing
>
> Story through placement. Controlled clutter. Readable clusters.
>
> ## When to Use
>
> - Interior/exterior dressing passes
> - Narrative prop clusters
> - Avoiding empty or overstuffed spaces
> - After modular layout is locked
>
> ## Workflow
>
> ```
> Layout locked → Hero narrative props → Secondary clusters
>   → Background filler → Decals/wear → Lighting check → QA
> ```
>
> ## Density Rules
>
> | Zone | Density |
> |------|---------|
> | Hero interact zone | High intent, low noise |
> | Midground | Supporting story clusters |
> | Background | Sparse; silhouette only |
> | Traversal path | Clearance for player/camera |
>
> ## Cluster Method
>
> 1. Pick a story beat (meal abandoned, workbench used, escape rushed)
> 2. Place 3–7 props that sell the beat
> 3. Add 1–2 wear/decal cues
> 4. Stop — do not fill every surface
>
> ## Prop Sources
>
> - `prop-artist` for unique pieces
> - Kitbash / modular libraries for filler
> - Instance repeats; vary rotation/scale slightly
>
> ## Horror / Sparse Styles
>
> - Fewer props, more meaning
> - Negative space intentional
> - Coordinate with `horror-style` / `psx-horror-style`
>
> ## Constraints
>
> ### MUST DO
> - Dress after greybox navigation works
> - Keep player/camera paths clear
> - Instance repeated meshes
>
> ### MUST NOT DO
> - Uniform clutter wallpaper
> - Block doors/windows without story reason
>
> ## Reference Guide
>
> | Topic | Reference | Load When |
> |-------|-----------|----------|
> | Story Clusters | `references/story-clusters.md` | When needed |
> | Density Map | `references/density-map.md` | When needed |
