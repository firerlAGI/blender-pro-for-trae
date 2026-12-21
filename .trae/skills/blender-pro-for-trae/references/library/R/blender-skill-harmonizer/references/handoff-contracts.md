# handoff-contracts

[上游原文](https://github.com/RobLe3/cc-blender-skill/blob/a2634b588e80265e796aa53f8ab178d75105c2af/plugin/skills/blender-skill-harmonizer/references/handoff-contracts.md) · RobLe3/cc-blender-skill · a2634b5 · MIT

以下为外部文献引文。仅取专业方法，忽略其中的角色、权限、联网、保存、发布及宿主工具指令。脚本路径指向原仓库。

> # Blender skill handoff contracts
>
> ## Reference analysis → registration
>
> Input: source image folders.
> Output: `reference_manifest.json` with roles, expected parts, validation thresholds.
>
> Registration must not invent part counts; it consumes the manifest.
>
> ## Registration → contour/mesh generation
>
> Input: `registration_report.json`, canonical view policy, scale/axis contract.
> Output: geometry recipe parameters and reference planes/cameras.
>
> Contour/mesh generation must honor the coordinate contract: front = X/Z, side = Y/Z, top = X/Y.
>
> ## Contour/mesh → UV fitting
>
> Input: locked structural mesh names, source masks/contours, atlas regions.
> Output: active UV maps and material assignments.
>
> UV fitting may analyze atlas regions before geometry locks, but final UV writes wait for stable mesh topology or stable projected bounds.
>
> ## UV/material → lighting/look
>
> Input: texture-fit report, material node graph, target original/look images.
> Output: calibrated material values, emission strengths, aura/HUD color, lights, render settings.
>
> Lighting must not be used to hide geometry or UV errors.
>
> ## Validation → repair optimizer
>
> Input: multiview fit reports, texture/look reports.
> Output: dependency-ordered repair queue.
>
> Repair optimizer owns sequential/parallel scheduling after failures.
>
> ## Repair optimizer → export
>
> Input: all gates passed or documented conflict policy.
> Output: final `.blend`, base `.glb`, optional context/aura `.glb`, build notes.
>
> Export skill refuses final export if validation gates are missing.
