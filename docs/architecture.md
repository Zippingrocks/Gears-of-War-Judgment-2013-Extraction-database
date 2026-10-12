# Architecture

The repository uses a promotion pipeline modeled after mature binary-format research projects while remaining specific to Gears of War: Judgment.

```text
external owned files
        |
        v
inventory -> package rebuild -> object decode -> evidence claim
                                      |
                                      v
                 geometry layers -> scene IR -> Blender adapter
                    |                    |
                    +-- coverage ledger-+
```

## Geometry layers

GOWJ reconstruction must account for each layer independently:

- StaticMesh and FracturedStaticMesh render geometry;
- StaticMeshCollectionActor and direct actor placements;
- BSP `Model` geometry and ModelComponent ownership;
- terrain and TerrainComponent geometry;
- skeletal meshes and animation-driven actors;
- SpeedTree, decals, water/FX helpers, and other specialized render systems.

A static-mesh coverage percentage is not a map-completeness percentage.

## Repository layers

`inventory/` identifies external files without storing payloads. `research/` contains hypotheses, imported tools, and preserved legacy evidence. `evidence/` stores compact claims with exact scope and provenance. `src/` contains only behavior covered by deterministic fixtures.

The future scene IR must preserve native package/object identity, attachment hierarchy, transforms, render layer, geometry sections, materials, visibility classification, and unresolved references before Blender conversion.

Cross-title or historically named support modules do not enter maintained source merely because a Judgment prototype imports them.

## Promotion gate

Research moves into maintained source when native scope is named, a claim cites evidence, a fixture reproduces the behavior, failure handling is explicit, coverage effects are measured, and curated knowledge is updated.

