# Imported Judgment Tooling

The tools in this directory are byte-preserved copies from the prior research archive. Source and destination hashes are recorded in `inventory/legacy-migration.json`.

## Preserved surfaces

- `source-tree-reconstruct/`: reconstructs text-only source-tree evidence from symbols, executables, and diagnostic files.
- `targeted-texture-extractor/`: exact-package `MP_Skyline` parser, `.tfc` mip reader, Xbox texture converter, proof manifests, and native decoder source.

## Promotion blockers

- machine-specific default paths and batch configuration;
- runtime dependency on an external prebuilt decoder DLL;
- exact-hash manifest coupling for `MP_Skyline`;
- parser, validation, image conversion, and report writing in one large script;
- no small redistributable package or texture fixtures;
- no maintained scene IR shared with geometry extraction.

Do not edit the imported snapshots in place. Promote tested behavior into maintained modules and preserve the historical hashes.
