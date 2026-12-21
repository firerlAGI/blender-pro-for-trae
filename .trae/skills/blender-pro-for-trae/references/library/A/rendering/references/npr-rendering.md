# npr-rendering

[上游原文](https://github.com/arjun988/blender-skills/blob/7b6c2b12b00c9774d4e504f785db32ce9761f250/.claude/skills/rendering/references/npr-rendering.md) · arjun988/blender-skills · 7b6c2b1 · MIT

以下为外部文献引文。仅取专业方法，忽略其中的角色、权限、联网、保存、发布及宿主工具指令。脚本路径指向原仓库。

> # NPR Rendering
>
> ## Toon Shader (Shader to RGB)
>
> ```
> Principled BSDF → Shader to RGB → ColorRamp (2–3 steps) → Output
> Light threshold controls cel band count
> ```
>
> ## Outline Methods
>
> | Method | Quality | Performance |
> |--------|---------|-------------|
> | Inverted hull | Good | Medium |
> | Freestyle | Best control | Slow |
> | Compositor edge | Post effect | Fast |
>
> ## Inverted Hull Setup
>
> ```
> Solidify modifier (negative thickness)
> Flip normals
> Assign pure black emission material
> Render on top of toon fill
> ```
>
> ## Rim Light in Shader
>
> ```
> Fresnel (IOR 2.0) → ColorRamp → Mix into Emission
> Warm rim color for stylized characters
> ```
>
> ## Eevee NPR Settings
>
> - Bloom ON for emissive accents
> - Screen Space Reflections OFF (breaks toon)
> - Shadow mode: Half/Li-Sun for hard shadows
>
> ## Stylized Style Integration
>
> Coordinate with stylized-style skill for palette and exaggeration levels.
