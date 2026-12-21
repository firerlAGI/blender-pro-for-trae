# 收音机、家电、家具与日用道具

[上游原文](https://github.com/arjun988/blender-skills/blob/7b6c2b12b00c9774d4e504f785db32ce9761f250/.claude/skills/prop-artist/SKILL.md) · arjun988/blender-skills · 7b6c2b1 · MIT

以下为外部文献引文。仅取专业方法，忽略其中的角色、权限、联网、保存、发布及宿主工具指令。脚本路径指向原仓库。

配套页 · [references/everyday-prop-checklist.md](references/everyday-prop-checklist.md) · [references/kitbash-library.md](references/kitbash-library.md) · [references/prop-tiers.md](references/prop-tiers.md)

>
> # Prop Artist
>
> Grounded, readable props. Silhouette first. Real-world scale. Kitbash-friendly parts.
>
> ## When to Use
>
> - Furniture, tools, containers, electronics, household objects
> - Hero interactive props and background set dressing pieces
> - Kitbash libraries (handles, brackets, panels, fasteners)
> - When hard-surface sci-fi language would feel wrong
>
> ## Design Principles
>
> 1. **Real-world scale** — Measure against human (door 2.0–2.1m, chair seat ~0.45m)
> 2. **Silhouette readability** — Reads at game camera distance
> 3. **Wear hierarchy** — Contact edges dirty; protected faces cleaner
> 4. **Part logic** — Separate meshes where materials or LODs differ
> 5. **Pivot correctness** — Floor contact, grip, hinge, or socket as needed
>
> ## Workflow
>
> ```
> Reference → Scale blockout → Primary volumes → Secondary forms
>   → Edge bevels → Wear/damage → UVs → Materials → Optimize → Export
> ```
>
> ## Prop Tiers
>
> | Tier | Tris (guide) | Detail | Use |
> |------|--------------|--------|-----|
> | Hero | 2k–8k | Full bevels, unique wear | Interactables, close-ups |
> | Standard | 500–2k | Clean forms, shared mats | Midground |
> | Background | 100–500 | Block forms, atlas mats | Far / dense dressing |
>
> ## Kitbash Rules
>
> - Name parts `SM_KB_[Category]_[Part]`
> - Keep origins at logical attach points
> - Prefer modular dimensions (0.05 / 0.1 / 0.25m grid)
> - Collection: `COL_Kitbash_[Set]`
>
> ## Material Guidance
>
> - Limit unique materials; atlas where possible
> - Separate glass / emissive / opaque when needed for engine
> - Wear via roughness/AO, not only albedo dirt
>
> ## Handoff
>
> - UVs → `uv-workflow`
> - Look → `materials` / `lookdev`
> - Placement → `set-dressing`
> - Ship → `asset-optimization` → `export-pipeline` or engine export skill
>
> ## Constraints
>
> ### MUST DO
> - Set real-world scale before detailing
> - Place pivot intentionally
> - Match prop tier to camera distance
>
> ### MUST NOT DO
> - Over-greeble everyday objects
> - Use sci-fi panel language on mundane props
> - Skip collision planning for interactables
>
> ## Reference Guide
>
> | Topic | Reference | Load When |
> |-------|-----------|----------|
> | Prop Tiers | `references/prop-tiers.md` | When needed |
> | Kitbash Library | `references/kitbash-library.md` | When needed |
> | Everyday Prop Checklist | `references/everyday-prop-checklist.md` | When needed |
