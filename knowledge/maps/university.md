# University

University is the first strong Judgment static-scene reconstruction anchor.

## Preserved result

| Measure | Count |
| --- | ---: |
| Clean static rows | 20,697 |
| Render-covered rows | 20,634 |
| Fallback rows | 63 |
| Instanced render triangles | 9,674,543 |
| Decal cards | 525 |

The run demonstrates package decompression, object parsing, clean actor filtering, StaticMesh render-buffer v3 decoding, FracturedStaticMesh render buffers, placement extraction, and instanced FBX export.

The two named unresolved external mesh references are `Ammopickup_Case` and `BasicCubeModel`. They were not present as local StaticMesh exports in the tested uploaded package set.

This is static-scene coverage, not whole-map completeness. BSP, terrain, skeletal/dynamic actors, materials, lightmaps, runtime visibility, and full dependency closure remain outside the denominator until separately measured.
