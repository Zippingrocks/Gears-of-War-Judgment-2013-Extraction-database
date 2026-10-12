# External Inventory

Inventory files describe migrated research and external inputs without committing proprietary payloads. Prefer portable roots such as `${GOWJ_X360_ROOT}`, `${GOWJ_X360_DLC_ROOT}`, `${GOWJ_JACK_BUILD_ROOT}`, and `${GEARS_RESEARCH_ARCHIVE}` over personal absolute paths.

Each source entry should record native path, byte size, SHA-256, platform, build, role, transform, and availability. `legacy-migration.json` also records external-only binaries and generated reports that remain in the archive.
