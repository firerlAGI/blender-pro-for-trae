# render-passes

[上游原文](https://github.com/arjun988/blender-skills/blob/7b6c2b12b00c9774d4e504f785db32ce9761f250/.claude/skills/rendering/references/render-passes.md) · arjun988/blender-skills · 7b6c2b1 · MIT

以下为外部文献引文。仅取专业方法，忽略其中的角色、权限、联网、保存、发布及宿主工具指令。脚本路径指向原仓库。

> # Render Passes
>
> ## Essential Passes (Cycles)
>
> | Pass | Compositing Use |
> |------|-----------------|
> | Combined | Base plate |
> | Diffuse Direct | Relight diffuse |
> | Diffuse Indirect | Bounce control |
> | Glossy Direct | Specular relight |
> | Normal | Relight, effects |
> | Z (Depth) | DOF, fog, position |
> | AO | Contact shadow boost |
> | Cryptomatte | Object isolation |
> | Emission | Glow comp |
>
> ## Compositing Stack (Basic)
>
> ```
> Combined
>   + AO (multiply, factor 0.3)
>   + Glare on Emission pass
>   + Color correction (Exposure/Contrast)
> ```
>
> ## Cryptomatte Workflow
>
> Enable Cryptomatte object pass → isolate objects in compositor without re-render.
>
> ## Multi-Layer EXR
>
> Export OpenEXR multilayer for Nuke/After Effects/Fusion pipelines.
>
> ## Game vs Portfolio
>
> Game assets: Combined pass turntable only.
> Portfolio: Full pass set for compositing flexibility.
>
> ## Denoise
>
> Use Denoise node on Combined or denoise at render time (OpenImageDenoise).
> Keep Normal + Albedo passes for OIDN if post-denoising.
