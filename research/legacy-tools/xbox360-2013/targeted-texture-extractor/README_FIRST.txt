GOW Judgment MP_Skyline targeted high-resolution texture extractor
==================================================================

WHAT TO RUN
-----------
Double-click:

  RUN_GOWJ_TARGETED_ASSET_DUMP.bat

The BAT is already configured for:

  D:\Game Extraction Database\Gears of War Franchise 2027\04_SOURCE_EVIDENCE\Xbox360\GOWJ_2013_Xbox360_USA_Europe_Extracted\GearGame\CookedXbox360

The required files are:

  MP_Skyline.xxx
  Textures.tfc

Keep every file from this extractor folder together. In particular, do not
separate the Python script from GOWJ_LZX_X64.dll.

WHAT IT DOES
------------
1. Verifies MP_Skyline.xxx.
2. Uses the bundled, already-validated mip manifest for the exact known map
   package, avoiding another blind scan of Textures.tfc.
3. Reads only the 635 exact external mip ranges referenced by the 234 local
   Texture2D exports that use Textures.tfc.
4. Decompresses UE3 bulk LZX and Xbox XMem frames.
5. Untiles Xbox 360 texture blocks using the XGAddress2DTiledOffset-equivalent
   layout used by UE Viewer.
6. Performs the required 16-bit or 32-bit endian conversion.
7. Decodes BC1/DXT1, BC2/DXT3, BC3/DXT5, A8R8G8B8, and V8U8 data to PNG.
8. Saves separate Blender-ready normal maps with the green channel inverted.
9. Decodes embedded fallback mips and records comparison metrics.
10. Writes complete extraction, offset, hash, and failure reports.

OUTPUT
------
Everything is written under:

  CookedXbox360\textures_dump

Important folders:

  PNG_BEST
      One highest-quality recovered PNG per texture.

  PNG_MIPS
      Every available external high-resolution mip.

  PNG_BLENDER_NORMALS
      Blender/OpenGL-ready variants of normal maps.

  PNG_EMBEDDED_FALLBACKS
      Package-resident fallback mips used for validation.

  RAW_MIPS\COMPRESSED_TFC_RANGES
      Exact untouched byte ranges read from Textures.tfc.

  Reports
      JSON reports and the complete run log.

The extractor never copies, modifies, or deletes Textures.tfc. It reads the
cache in place and saves only referenced ranges and decoded images.

KNOWN, PRE-VALIDATED MP_SKYLINE FACTS
------------------------------------
MP_Skyline.xxx SHA-256:

  c7f6220b432a3db95edf32d508bddbad9c44247bcf5afb76b68a333e1bf61bfd

Package version: 0x34E / 846
Names:          5,456
Imports:        885
Exports:        24,439
Compressed chunks: 55
Texture2D exports: 256
Texture2D exports using Textures.tfc: 234
External Textures.tfc mip ranges: 635
Compressed bytes read from Textures.tfc: 39,786,766
Expected decompressed Xbox tiled bytes: 59,990,016
Highest required Textures.tfc address: 0x203F214B

The package table boundaries, all 55 package chunks, the Xbox detiling routine,
word swapping, DXT1 decode, DXT5 decode, and TFC bulk-LZX path have been tested.
The known embedded 64x64 barrel and tank-container PNGs reproduced pixel-for-
pixel. A 1024x1024 mip was also recovered through the same path from Lighting.tfc.

MISSING EXTERNAL PACKAGES
-------------------------
The extractor inventories and collects these if they exist, but they were not
present in the available Skyline archive:

  Effects_Materials.xxx
  Effects_Materials2.xxx
  FX_Flamethrower.xxx
  Gear_Blood.xxx
  UN_DetailTex.xxx
  GOW_Machines_TrafficLights.xxx
  Engine_MI_Shaders.xxx
  UI_Multiplayer.xxx
  AA_Test.xxx
  AmmoPickups.xxx

Their absence does not prevent extraction of the 234 local Skyline textures
from Textures.tfc. They remain a separate missing-package problem.

EXIT CODES
----------
0  All selected mip ranges decoded.
1  Dump completed but one or more assets were unresolved; inspect reports.
2+ Setup, package, cache, decoder, or dependency failure.

