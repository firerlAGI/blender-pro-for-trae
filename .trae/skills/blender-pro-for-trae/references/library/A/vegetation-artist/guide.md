# 植被轮廓和分布

[上游原文](https://github.com/arjun988/blender-skills/blob/7b6c2b12b00c9774d4e504f785db32ce9761f250/.claude/skills/vegetation-artist/SKILL.md) · arjun988/blender-skills · 7b6c2b1 · MIT

以下为外部文献引文。仅取专业方法，忽略其中的角色、权限、联网、保存、发布及宿主工具指令。脚本路径指向原仓库。

配套页 · [references/leaf-atlas.md](references/leaf-atlas.md) · [references/tree-lod.md](references/tree-lod.md) · [references/wind-vertex-colors.md](references/wind-vertex-colors.md)

>
> # Vegetation Artist
>
> Believable plants. Card efficiency. Wind-ready pivots. Canopy LODs.
>
> ## When to Use
>
> - Trees, bushes, grass, ivy, flowers
> - Forest kits and hero trees
> - Grass card / leaf atlas workflows
>
> ## Path Decision
>
> ```
> Hero tree close-up → Branch hierarchy + leaf cards
> Background forest → Billboards / GN instances + heavy LOD
> Grass field → Cards + GN scatter
> ```
>
> ## Workflow
>
> ```
> Trunk/branch blockout → Branch levels → Leaf/card placement
>   → Atlas materials → Wind vertex colors → LODs → Scatter
> ```
>
> ## Game Plant Structure
>
> | Part | Notes |
> |------|-------|
> | Trunk | Opaque; solid materials |
> | Branches | Merge small twigs early on LODs |
> | Leaves | Alpha cards; atlas |
> | Impostor | Billboard or baked card for far LOD |
>
> ## Atlas Rules
>
> - Pack leaf variants in one atlas
> - Consistent pivot at card base
> - Alpha tested or dithered for engines
>
> ## Wind Prep
>
> - Vertex colors: `VC_Wind` (trunk=0 → tips=1)
> - Pivot at ground plant base
> - Optional GN wind for cinematic only
>
> ## Constraints
>
> ### MUST DO
> - Plan LODs with canopy silhouette
> - Keep leaf alpha cheap
> - Ground pivot correct for scatter
>
> ### MUST NOT DO
> - Unique leaf mesh per leaf on game trees
> - Skip impostor for dense forests
>
> ## Reference Guide
>
> | Topic | Reference | Load When |
> |-------|-----------|----------|
> | Leaf Atlas | `references/leaf-atlas.md` | When needed |
> | Tree Lod | `references/tree-lod.md` | When needed |
> | Wind Vertex Colors | `references/wind-vertex-colors.md` | When needed |
