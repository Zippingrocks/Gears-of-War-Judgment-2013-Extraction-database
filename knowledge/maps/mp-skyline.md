# MP_Skyline Texture Proof

`MP_Skyline.xxx` is the exact-package anchor for Judgment texture extraction.

## Package proof

- SHA-256: `c7f6220b432a3db95edf32d508bddbad9c44247bcf5afb76b68a333e1bf61bfd`
- Package version: `0x34E` / 846
- Names/imports/exports: 5,456 / 885 / 24,439
- Compressed chunks: 55, all reconstructed to exact declared sizes
- Texture2D exports: 256
- Texture2D exports using `Textures.tfc`: 234
- External indexed mip ranges: 635

## Pixel and cache proof

An embedded 64x64 DXT1 barrel texture and an embedded 64x64 DXT5 tank-container texture reproduced pixel-for-pixel against prior validated PNGs. A separate `Lighting.tfc` test recovered a 1024x1024 DXT1 mip from 207,056 compressed bytes to 524,288 tiled bytes through four outer UE3 LZX blocks, then detiled and decoded it.

The preserved manifest is bound to the exact package hash. It must not be reused for a different `MP_Skyline.xxx` revision without rebuilding and validating offsets.
