# Repository Operating Contract

This repository is the canonical extraction foundation for Gears of War: Judgment. Treat native game data as the authority; viewport alignment is validation, not source proof.

## Start here

1. Read `knowledge/project-status.md`.
2. Read the Xbox 360 contract under `platforms/xbox360-2013/`.
3. Search `knowledge/` and `evidence/` before creating new research.
4. Keep imported and exploratory code in `research/` until promotion requirements are met.
5. Run `python tools/validate_repository.py` before committing.

## Hard boundaries

- Never commit packages, maps, extracted meshes, textures, audio, video, `.blend`, FBX, or decompiled game payloads.
- Never copy Gears 1, Gears 2, Gears 3, PC, or generic UE3 assumptions into Judgment without direct evidence.
- Never infer a world transform from visual fit alone.
- Never label a map complete without denominators for package discovery, actor/component discovery, static/fractured placement, BSP, terrain, skeletal/dynamic actors, asset resolution, materials, and deliberate exclusions.
- Never classify every parsed `Model` as visible BSP; preserve ownership, material, node, and persistent-level evidence.
- Never edit a legacy import to make it look current. Curate corrected conclusions into `knowledge/` and cite the import.
- Never delete or relocate external workspace data during migration without explicit authorization.

## Claim language

Use one of: `hypothesis`, `observed`, `decoded`, `validated`, `rejected`, `unknown`.

Use confidence independently: `low`, `medium`, `high`. A high-confidence observation is not automatically a validated implementation.

