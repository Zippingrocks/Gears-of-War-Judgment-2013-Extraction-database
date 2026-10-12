# Xbox 360 Adapter

This directory owns Judgment package identity, big-endian table handling, XMem/LZX reconstruction, package-version gates, Xbox texture tiling, and platform-specific native layouts.

No other Gears title is an automatic fallback. Unsupported variants must fail with observed magic, version, flags, native path, object identity, and byte offset.

Maintained implementation moves here only after deterministic fixtures exist. The current package, texture, and source-tree prototypes remain under `research/legacy-tools/xbox360-2013/` with migration hashes and license status.
