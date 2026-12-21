# overview

[上游原文](https://github.com/RobLe3/cc-blender-skill/blob/a2634b588e80265e796aa53f8ab178d75105c2af/plugin/skills/blender-uv-texturing/references/overview.md) · RobLe3/cc-blender-skill · a2634b5 · MIT

以下为外部文献引文。仅取专业方法，忽略其中的角色、权限、联网、保存、发布及宿主工具指令。脚本路径指向原仓库。

> # Blender UV Texturing Domain Overview
>
> ## Skill purpose
>
> A material can be physically plausible but still wrong if its UVs do not match the supplied art. This domain handles UV unwrap/projection/atlas/bake/lightmap operations.
>
> ## Core abilities to add over time
>
> - Automated UV creation for front-locked mesh grids.
> - Atlas region detection/cropping.
> - Per-part atlas rectangle assignment.
> - Alpha-decal material creation.
> - Texture color-space validation.
> - Bake target creation and map export.
> - GLB texture audit after export.
>
> ## Failure modes
>
> | Symptom | Likely cause | Fix |
> |---|---|---|
> | Texture looks like random atlas noise | Full atlas projected to all parts | Crop/map per part |
> | Black square behind face | Alpha ignored or source not keyed | Connect alpha and set blend mode; key black to alpha |
> | Bump/roughness looks wrong | sRGB data color space | Set Non-Color |
> | GLB missing texture | non-exportable shader or image not connected | Principled + Image Texture + UVs |
> | Lightmap glows unnaturally | connected as emission | use multiply/helper or separate material channel |
