# Asset Policy

## Allowed in Git

- original source code and documentation;
- schemas, tests, and synthetic fixtures;
- hashes, sizes, native paths, counts, and identifiers;
- compact proof excerpts that do not reconstruct proprietary content;
- metadata-only reports reviewed for embedded payloads and personal paths.

## External only

- game executables and packages;
- extracted meshes, textures, materials, animation, audio, and video;
- `.blend`, FBX, GLTF, and UE projects containing game assets;
- expanded binary or JSON geometry caches;
- screenshots unless redistribution is clearly lawful and necessary.

External items are represented through `inventory/` records. Paths may use environment-variable roots so another researcher can reproduce the layout without inheriting one machine's absolute paths.

