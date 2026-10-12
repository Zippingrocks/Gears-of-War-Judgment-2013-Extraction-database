# Gears of War: Judgment (2013) Extraction Database

An evidence-driven extraction foundation for reconstructing Gears of War: Judgment maps and assets from the Xbox 360 release in Blender.

Native package data is the source of truth. A plausible viewport is useful validation, but it does not prove package membership, actor transforms, mesh payloads, material binding, streaming relationships, or scene completeness.

## Scope

| Platform | Release | Native package family | Proven anchors |
| --- | --- | --- | --- |
| Xbox 360 | 2013 retail | `GearGame/CookedXbox360/*.xxx`, `.tfc` caches | University, Museum, `MP_Skyline` |
| Xbox 360 | 2012-04-23 Jack build | pre-release cooked package tree | package and map-family inventory only |

This repository does not automatically inherit assumptions from Gears 1, Gears 2, Gears 3, PC builds, or other UE3 games. Cross-title behavior must be proved against a named Judgment build and package.

## Repository map

| Path | Purpose |
| --- | --- |
| `src/` | Maintained readers, decoders, scene builders, and exporters |
| `platforms/` | Xbox 360 build contracts and adapters |
| `knowledge/` | Curated conclusions and honest status |
| `evidence/` | Small machine-readable claims and proof summaries |
| `research/` | Imported tools and historical knowledge awaiting promotion |
| `inventory/` | Hash manifests for migrated and external-only evidence |
| `schemas/` | Contracts for claims and game metadata |
| `tests/` | Repository and evidence regression tests |
| `docs/` | Architecture, policy, workflow, and roadmap |

Large reports, packages, extracted assets, decoded textures, `.blend`, FBX, audio, and video remain external. Git stores source code, hashes, native identifiers, compact findings, and the validated `MP_Skyline` mip index needed by the targeted extractor.

## Current state

This is a strong research foundation, not a finished universal extractor.

- University demonstrates package reconstruction, static and fractured mesh decoding, placement extraction, instanced export, and decal-card accounting across 20,697 clean static rows.
- Museum independently exercises the same path across 59 packages, 22,869 clean static rows, 645 unique meshes, and 23,004 model instances.
- `MP_Skyline` proves exact package-table reconstruction, 55 compressed chunks, external `.tfc` mip addressing, Xbox 360 detiling, endian conversion, and tested BC1/BC3 output.
- The 2012 Jack build is preserved as a separate prototype inventory and must not be treated as retail map membership.
- BSP, terrain, skeletal scenes, complete material graphs, lightmaps, streaming closure, and title-wide transform validation are not yet complete.

See [Project Status](knowledge/project-status.md), [Architecture](docs/architecture.md), and [Evidence Standard](docs/evidence-standard.md).

## Working rules

1. Preserve native package, object, and component names.
2. Separate observation, interpretation, and implementation.
3. Record build, package hash, object identity, byte range, and tool revision.
4. Make coordinate conversion and transform composition executable tests.
5. Account for every scene layer independently; static-row coverage is not map completeness.
6. Report unresolved references and deliberate exclusions instead of silently dropping them.
7. Keep generated exports reproducible and disposable.

## Legal boundary

This repository does not distribute proprietary game data. Users must provide legally obtained files locally. The bundled libmspack-derived decoder source retains its LGPL-2.1 terms. See [Asset Policy](docs/asset-policy.md), [Notice](NOTICE.md), and [Third-Party Notices](THIRD_PARTY_NOTICES.md).
