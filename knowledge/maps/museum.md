# Museum

Museum is the independent scale test for the Judgment static-scene pipeline.

## Preserved result

| Measure | Count |
| --- | ---: |
| Packages scanned | 59 |
| Extracted placement rows | 22,916 |
| Clean/static rows | 22,869 |
| Static render rows | 22,861 |
| Fallback box rows | 8 |
| Decal cards | 135 |
| Unique static meshes | 645 |
| Render source meshes used | 644 |
| Model instances | 23,004 |
| Instanced render triangles | 11,365,456 |

Only `BasicCubeModel` remained as the named fallback mesh. The result strongly supports reusable static/fractured decoding and placement logic beyond University, but it does not prove BSP, terrain, skeletal, material, lighting, or runtime-streaming completeness.
