# Gears Judgment Jack Xbox360 Build - Initial Crack

## Identity

- Original folder: `${GOWJ_JACK_ORIGINAL_ROOT}`
- Current evidence path: `${GOWJ_JACK_BUILD_ROOT}`
- First observed top-level write date: `2012-12-25`
- Primary layout/build file dates: `2012-04-23`
- BVT timestamp from `Binaries\build.properties`: `2012-04-13_19.36.25`
- Changelist from `Binaries\build.properties`: `183825`
- Engine version from `Binaries\build.properties`: `9580`

## What This Appears To Be

This is not a conventional source-code checkout with `.cpp`, `.h`, `.uc`, or solution files. It is a UE3/GearGame Xbox360 development/cooked tree: executables, PDB/XDB symbols, config/build metadata, Xbox layout files, TFC texture caches, and cooked `.xxx` packages.

## Why It Matters

The build is useful as source-backed evidence for package naming, cooked content membership, executable/symbol identity, Xbox360 layout grouping, and pre-release/cut Judgment content. It also carries inherited Gears 3 naming in layout groups, which is valuable for tracing transitional asset organization.

## Counts

- Total files: 1404
- Total bytes: 5.263 GB
- Cooked `.xxx` packages: 1288
- Xbox layout `.XGD` files: 8
- XEX/PDB/XDB hashes recorded: 32

## Top Cooked Package Prefixes

- SP: 437
- GUDHD: 146
- GUDSP: 126
- GUD: 111
- GUDSG: 110
- GUDMP: 110
- MPCH: 95
- AIDE: 52
- MP: 39
- HORDESET: 7
- Prefab: 6
- GEARGAMETDM: 4
- GEARGAMESP: 4
- POC: 4
- GearGame: 3
- Startup: 2
- GearStart: 2
- GEARGAMEWINGMAN: 2
- AID: 2
- GEARGAMEHORDE: 2

## Report Files

- `jack_initial_crack_summary.json`
- `jack_file_extension_counts.csv`
- `jack_cooked_package_inventory.csv`
- `jack_package_prefix_counts.csv`
- `jack_xex_pdb_xdb_hashes.csv`
- `jack_xgd_layout_files.csv`
- `jack_vs_retail_package_diff.csv` when a retail Judgment cooked folder was found

## Immediate Next Uses

- Mine `UnrealDVDLayout.Project.xml` for SP/MP/DLC grouping evidence.
- Compare Jack-only maps and packages against retail Judgment to identify cut or renamed content.
- Use PDB/XDB presence as symbol evidence while building extraction and material rules.
- Feed cooked package inventory into our map export selection workflow.
