# Project Status

Updated: 2026-10-12

## Honest state

Judgment has two strong static-scene reconstruction proofs and one unusually strong texture-cache proof. Those results are real, but they do not yet form a title-wide, push-button map exporter.

| Field | State | Primary blocker |
| --- | --- | --- |
| Package headers/tables | Validated for `MP_Skyline` v846 | Cross-package version fixtures |
| Package LZX/XMem reconstruction | Validated for 55 `MP_Skyline` chunks | Reproducible decoder build and broader corpus |
| Static/fractured geometry | Strong prototype on University and Museum | Promotion into maintained modules and fixtures |
| Model placement | Strong prototype on University and Museum | Transform hierarchy and independent spatial validation |
| Normals/UVs/sections | Demonstrated by rendered static output | Exact regression fixtures and fallback elimination |
| Texture2D and `.tfc` mips | Validated for `MP_Skyline` | Generalized manifest generation and external-package closure |
| Materials | Partial | MaterialInstance graph and shader semantics |
| BSP/terrain | Unproven in curated Judgment evidence | Native payload and placement integration |
| Skeletal/dynamic actors | Unproven title-wide | Payload, skinning, animation, and runtime selection |
| Lighting/lightmaps | Partial evidence only | Native binding and reconstruction semantics |
| Streaming closure | Observed suffix roles | Explicit dependency graph and runtime selection |
| Blender reconstruction | Demonstrated for static scenes | Unified layer accounting and reproducible exporter |

## Strong current scopes

- University: 20,697 clean static rows, 20,634 render-covered rows, 63 fallbacks, 9,674,543 instanced triangles, and 525 decal cards.
- Museum: 59 packages, 22,869 clean/static rows, 22,861 static render rows, 8 fallbacks, 645 unique static meshes, 23,004 model instances, and 11,365,456 instanced triangles.
- `MP_Skyline`: exact package hash, v846 tables, 55 compressed chunks, 256 Texture2D exports, 234 `Textures.tfc` users, and 635 indexed external mip ranges.
- Jack build: 1,404 files and 1,288 cooked packages inventoried as pre-release evidence, never silently merged with retail membership.

## Immediate objective

Turn the proven package, mesh, placement, and texture behavior into small maintained modules with deterministic fixtures. Then run a coverage-led reconstruction of an unrelated retail map family and use discrepancies to refine the parser rather than adding visual guesses.
