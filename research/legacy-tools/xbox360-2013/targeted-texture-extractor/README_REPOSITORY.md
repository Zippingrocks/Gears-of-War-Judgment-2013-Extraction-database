# Repository Notes

This directory preserves the proven `MP_Skyline` targeted texture extractor and the exact mip manifest it consumes. It is research code, not yet the maintained public interface.

`GOWJ_LZX_X64.dll` is intentionally absent. Build-equivalent source and the libmspack LGPL-2.1 license are retained under `native_source/`; the historical DLL SHA-256 is tracked in `inventory/legacy-migration.json`.

The checked-in mip manifest contains metadata, hashes, native identifiers, and offsets, not decoded texture payloads. It is valid only when the input package matches the expected SHA-256 in `VERSION.json`.
