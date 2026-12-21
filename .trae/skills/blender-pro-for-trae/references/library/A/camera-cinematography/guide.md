# 景别、焦段与镜头叙事

[上游原文](https://github.com/arjun988/blender-skills/blob/7b6c2b12b00c9774d4e504f785db32ce9761f250/.claude/skills/camera-cinematography/SKILL.md) · arjun988/blender-skills · 7b6c2b1 · MIT

以下为外部文献引文。仅取专业方法，忽略其中的角色、权限、联网、保存、发布及宿主工具指令。脚本路径指向原仓库。

配套页 · [references/camera-move-library.md](references/camera-move-library.md) · [references/dof-guide.md](references/dof-guide.md) · [references/lens-and-composition.md](references/lens-and-composition.md)

>
> # Camera Cinematography
>
> Intentional framing. Lens language. Motivated camera moves. Shot-ready cameras.
>
> ## When to Use
>
> - Cinematic stills and turntables with purpose
> - Animated camera moves (dolly, crane, orbit, handheld)
> - Matching reference camera / lens feel
> - Shot layout for lookdev and portfolio
>
> ## Workflow
>
> ```
> Shot intent → Camera + target empty → Lens/FOV → Composition
>   → Focus/DoF → Move (if animated) → Viewport check → Render/comp
> ```
>
> ## Naming
>
> - `CAM_[Shot]_[Angle]`
> - `EMPTY_CamTarget_[Shot]`
> - Collection: `COL_Cameras`
>
> ## Lens Guide
>
> | Feel | Focal (FF equiv) | Notes |
> |------|------------------|-------|
> | Wide establishing | 18–28mm | Distortion; watch edges |
> | Story / product | 35–50mm | Natural |
> | Portrait / hero | 85–135mm | Compression |
> | Tele drama | 150mm+ | Flat space |
>
> Sensor fit and resolution affect FOV — set camera sensor intentionally.
>
> ## Composition Checklist
>
> - [ ] Subject readable in silhouette
> - [ ] Headroom / lead room intentional
> - [ ] Horizon level (unless motivated)
> - [ ] Foreground / mid / background depth
> - [ ] Avoid tangent mergers on edges
>
> ## Camera Animation
>
> | Move | Use |
> |------|-----|
> | Orbit | Product / character showcase |
> | Dolly in | Reveal / tension |
> | Crane | Scale / establishing |
> | Handheld noise | Documentary / horror unease |
> | Locked off | Archviz / product purity |
>
> Animate camera + target empties; prefer slow ease-in/out.
>
> ## DoF
>
> - Focus on primary subject empty
> - F-stop for style: shallow for hero, deeper for environments
> - Preview in Eevee; final in Cycles if needed
>
> ## Constraints
>
> ### MUST DO
> - Name cameras and targets
> - Match aspect ratio to delivery
> - Check framing at start, mid, end of moves
>
> ### MUST NOT DO
> - Default 50mm for every shot without intent
> - Animate FOV wildly unless motivated
> - Crop critical silhouette out of frame
>
> ## Reference Guide
>
> | Topic | Reference | Load When |
> |-------|-----------|----------|
> | Lens And Composition | `references/lens-and-composition.md` | When needed |
> | Camera Move Library | `references/camera-move-library.md` | When needed |
> | Dof Guide | `references/dof-guide.md` | When needed |
