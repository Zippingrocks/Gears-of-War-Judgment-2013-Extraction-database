#!/usr/bin/env python3
"""
Gears of War: Judgment (Xbox 360) targeted streamed texture extractor.

Purpose
-------
* Read MP_Skyline.xxx (UE3 v846, big-endian, Xbox package compression).
* Resolve Texture2D mip metadata.
* Read only the referenced ranges from Textures.tfc (never copies the cache).
* Decompress UE3 bulk LZX -> Xbox tiled texture bytes.
* Untile and endian-convert Xbox 360 textures.
* Decode supported formats directly to PNG.

The bundled MP_Skyline manifest is preferred when the package SHA-256 matches,
so the expensive package reverse engineering does not have to be repeated.
The package parser remains available for proof/rebuild and changed packages.
"""
from __future__ import annotations

import argparse
import ctypes
import hashlib
import io
import json
import math
import os
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import time
import traceback
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable

try:
    from PIL import Image, ImageChops, ImageStat
except Exception as exc:  # pragma: no cover
    raise SystemExit(
        "Pillow is required. Run: py -3 -m pip install Pillow\n" + repr(exc)
    )

try:
    import numpy as np
except Exception:
    np = None

PACKAGE_MAGIC = 0x9E2A83C1
EXPECTED_SKYLINE_SHA256 = "c7f6220b432a3db95edf32d508bddbad9c44247bcf5afb76b68a333e1bf61bfd"
DEFAULT_ROOT = Path(
    r"D:\Game Extraction Database\Gears of War Franchise 2027\04_SOURCE_EVIDENCE\Xbox360\GOWJ_2013_Xbox360_USA_Europe_Extracted\GearGame\CookedXbox360"
)
REQUIRED_EXTERNAL_PACKAGES = [
    "Effects_Materials.xxx",
    "Effects_Materials2.xxx",
    "FX_Flamethrower.xxx",
    "Gear_Blood.xxx",
    "UN_DetailTex.xxx",
    "GOW_Machines_TrafficLights.xxx",
    "Engine_MI_Shaders.xxx",
    "UI_Multiplayer.xxx",
    "AA_Test.xxx",
    "AmmoPickups.xxx",
]
EXPLICIT_MISSING_ASSETS = [
    "Effects_Materials.Energy.T_Web",
    "Effects_Materials.Mask.T_Flamethrower_Scorch_Blast_01",
    "Effects_Materials.Smoke.T_Smoke_Overlay",
    "Effects_Materials.Fire.T_Tile_Fire1_5",
    "Effects_Materials.Explo.T_Color_Explo",
    "Effects_Materials2.Ink.T_Ink_Splat_01",
    "Effects_Materials2.Ramps.T_Ramp_Tall",
    "Effects_Materials2.Smoke.T_Blowing_Smoke_Pattern2_Tile",
    "Effects_Materials2.Tile.T_ground_displace_Particles",
    "FX_Flamethrower.Textures.T_FX_FlameWhip_MainFlameBreakup",
    "Gear_Blood.Materials.BloodSmearDecal_01",
    "UN_DetailTex.Materials.UN_DetailTex_Crackle3_N",
    "UN_DetailTex.Materials.UN_DetailTex_Crackle4_N",
    "UN_DetailTex.Materials.UN_DetailTex_Crackle7_N",
    "UN_DetailTex.Materials.UN_DetailTex_Crackle8_N",
    "GOW_Machines_TrafficLights.SM.Materials.T_GOW_Deco_SM_PowerGenerator01_D",
    "GOW_Machines_TrafficLights.SM.Materials.T_GOW_Deco_SM_PowerGenerator01_N",
    "Engine_MI_Shaders.T_Cubemap_01_tex",
    "Engine_MI_Shaders.T_Emissive",
    "Engine_MI_Shaders.T_Normal",
    "Engine_MI_Shaders.T_Reflection",
    "UI_Multiplayer.Noise",
    "AA_Test.Textures.T_Rescue_Blowing_Smoke_1",
    "AmmoPickups.Mesh.Ammopickup_Permanent",
]

# FourCC, block width, block height, bytes/block, Xbox align X, Xbox align Y.
FORMAT_INFO: dict[str, tuple[bytes | None, int, int, int, int, int]] = {
    "PF_DXT1": (b"DXT1", 4, 4, 8, 128, 128),
    "PF_DXT3": (b"DXT3", 4, 4, 16, 128, 128),
    "PF_DXT5": (b"DXT5", 4, 4, 16, 128, 128),
    "PF_A8R8G8B8": (None, 1, 1, 4, 32, 32),
    "PF_V8U8": (None, 1, 1, 2, 64, 32),
    "PF_G8": (None, 1, 1, 1, 64, 64),
}


def now_iso() -> str:
    import datetime
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path, chunk_size: int = 8 * 1024 * 1024) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        while True:
            b = f.read(chunk_size)
            if not b:
                break
            h.update(b)
    return h.hexdigest()


def write_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False), encoding="utf-8")


def sanitize_component(text: str) -> str:
    text = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", text)
    text = text.rstrip(" .")
    return text or "unnamed"


def asset_path(root: Path, object_path: str, suffix: str = "") -> Path:
    parts = [sanitize_component(p) for p in object_path.split(".")]
    leaf = parts[-1] + suffix
    candidate = root.joinpath(*parts[:-1], leaf)
    # The requested Windows root is already long. Keep source names whenever safe,
    # but avoid legacy MAX_PATH failures by falling back to a flat, deterministic
    # name. The JSON reports always retain the complete package-qualified path.
    if len(str(candidate)) > 230:
        digest = hashlib.sha1(object_path.encode("utf-8")).hexdigest()[:10]
        candidate = root / f"{parts[-1]}__{digest}{suffix}"
    return candidate


def align(value: int, alignment: int) -> int:
    return (value + alignment - 1) & ~(alignment - 1)


def u32be(data: bytes | bytearray, offset: int) -> int:
    return struct.unpack_from(">I", data, offset)[0]


def i32be(data: bytes | bytearray, offset: int) -> int:
    return struct.unpack_from(">i", data, offset)[0]


def u64be(data: bytes | bytearray, offset: int) -> int:
    return struct.unpack_from(">Q", data, offset)[0]


def find_case_insensitive(root: Path, name: str, exclude: Path | None = None) -> Path | None:
    direct = root / name
    if direct.is_file():
        return direct
    wanted = name.casefold()
    excluded = None
    try:
        excluded = exclude.resolve() if exclude else None
    except Exception:
        pass
    for base, dirs, files in os.walk(root):
        bp = Path(base)
        if excluded:
            try:
                if bp.resolve() == excluded or excluded in bp.resolve().parents:
                    dirs[:] = []
                    continue
            except Exception:
                pass
        for f in files:
            if f.casefold() == wanted:
                return bp / f
    return None


class LZXError(RuntimeError):
    pass


class XboxLZXBackend:
    """Single-threaded Xbox XMem/LZX decoder backend."""

    def __init__(self, script_dir: Path):
        self.script_dir = script_dir
        self.kind = ""
        self.dll = None
        self.helper: Path | None = None
        self._discover()

    def _discover(self) -> None:
        if os.name == "nt":
            dll_path = self.script_dir / "GOWJ_LZX_X64.dll"
            if not dll_path.is_file():
                raise LZXError(f"Missing native decoder: {dll_path}")
            try:
                dll = ctypes.CDLL(str(dll_path))
                fn = dll.GOWJLZXDecompress
                fn.argtypes = [
                    ctypes.POINTER(ctypes.c_ubyte), ctypes.c_uint,
                    ctypes.POINTER(ctypes.c_ubyte), ctypes.c_uint,
                    ctypes.POINTER(ctypes.c_uint), ctypes.POINTER(ctypes.c_uint),
                ]
                fn.restype = ctypes.c_int
                self.dll = dll
                self.fn = fn
                self.kind = "GOWJ_LZX_X64.dll"
                return
            except Exception as exc:
                raise LZXError(f"Could not load {dll_path}: {exc}") from exc

        # Developer/test backend for Linux/macOS. Not required by the Windows BAT.
        candidates = [
            self.script_dir / "gowj_lzx_helper",
            Path(os.environ.get("GOWJ_LZX_HELPER", "")) if os.environ.get("GOWJ_LZX_HELPER") else None,
            Path("/mnt/data/gowj_takeover/gowj_lzx_helper"),
        ]
        for p in candidates:
            if p and p.is_file():
                self.helper = p
                self.kind = str(p)
                return
        raise LZXError("No compatible Xbox XMem/LZX decoder was found")

    def decompress(self, compressed: bytes, expected_size: int) -> tuple[bytes, dict[str, Any]]:
        if expected_size <= 0:
            raise LZXError(f"Invalid expected output size: {expected_size}")
        if self.dll is not None:
            src = (ctypes.c_ubyte * len(compressed)).from_buffer_copy(compressed)
            dst = (ctypes.c_ubyte * expected_size)()
            written = ctypes.c_uint(0)
            consumed = ctypes.c_uint(0)
            rc = self.fn(
                src, len(compressed), dst, expected_size,
                ctypes.byref(written), ctypes.byref(consumed),
            )
            if rc != 0 or written.value != expected_size:
                raise LZXError(
                    f"GOWJLZXDecompress failed: rc={rc}, consumed={consumed.value}/{len(compressed)}, "
                    f"written={written.value}/{expected_size}"
                )
            return bytes(dst), {
                "backend": self.kind,
                "status": rc,
                "consumed": consumed.value,
                "input_size": len(compressed),
                "written": written.value,
                "expected_size": expected_size,
            }

        assert self.helper is not None
        with tempfile.TemporaryDirectory() as td:
            td_path = Path(td)
            inp = td_path / "input.xmem"
            out = td_path / "output.bin"
            inp.write_bytes(compressed)
            cp = subprocess.run(
                [str(self.helper), str(inp), str(out), str(expected_size), "17"],
                capture_output=True, text=True,
            )
            if cp.returncode != 0 or not out.is_file():
                raise LZXError(
                    f"Native helper failed rc={cp.returncode}: stdout={cp.stdout!r}, stderr={cp.stderr!r}"
                )
            data = out.read_bytes()
            if len(data) != expected_size:
                raise LZXError(f"Native helper wrote {len(data)}, expected {expected_size}")
            return data, {
                "backend": self.kind,
                "status": cp.returncode,
                "input_size": len(compressed),
                "written": len(data),
                "expected_size": expected_size,
                "stderr": cp.stderr.strip(),
            }


def decompress_ue3_lzx_blob(blob: bytes, expected_size: int, backend: XboxLZXBackend) -> tuple[bytes, dict[str, Any]]:
    if len(blob) < 16:
        raise LZXError("UE3 compressed blob is shorter than 16 bytes")
    magic, block_size, compressed_total, uncompressed_total = struct.unpack_from(">4I", blob, 0)
    if magic != PACKAGE_MAGIC:
        raise LZXError(f"Bad UE3 LZX blob magic: 0x{magic:08X}")
    if uncompressed_total != expected_size:
        raise LZXError(
            f"UE3 LZX output-size mismatch: header={uncompressed_total}, metadata={expected_size}"
        )
    block_count = (uncompressed_total + block_size - 1) // block_size
    table_end = 16 + block_count * 8
    if table_end > len(blob):
        raise LZXError("UE3 LZX block table exceeds stored range")
    pairs: list[tuple[int, int]] = []
    p = 16
    for _ in range(block_count):
        comp_size, uncomp_size = struct.unpack_from(">2I", blob, p)
        p += 8
        pairs.append((comp_size, uncomp_size))
    if sum(c for c, _ in pairs) != compressed_total:
        raise LZXError(
            f"Compressed block-size sum {sum(c for c, _ in pairs)} != header {compressed_total}"
        )
    if table_end + compressed_total != len(blob):
        raise LZXError(
            f"Stored range size mismatch: table+payload={table_end + compressed_total}, actual={len(blob)}"
        )
    output = bytearray()
    blocks = []
    p = table_end
    for index, (comp_size, uncomp_size) in enumerate(pairs):
        comp = blob[p:p + comp_size]
        p += comp_size
        dec, result = backend.decompress(comp, uncomp_size)
        output.extend(dec)
        blocks.append({
            "index": index,
            "compressed_size": comp_size,
            "uncompressed_size": uncomp_size,
            "compressed_sha256": sha256_bytes(comp),
            "uncompressed_sha256": sha256_bytes(dec),
            "decoder": result,
        })
    if len(output) != expected_size:
        raise LZXError(f"Combined output is {len(output)}, expected {expected_size}")
    return bytes(output), {
        "magic": f"0x{magic:08X}",
        "block_size": block_size,
        "compressed_total": compressed_total,
        "uncompressed_total": uncompressed_total,
        "block_count": block_count,
        "blocks": blocks,
        "output_sha256": sha256_bytes(output),
    }


class UE3Package:
    def __init__(self, path: Path, backend: XboxLZXBackend):
        self.path = path
        self.backend = backend
        self.physical = path.read_bytes()
        self.header = self._parse_header(self.physical)
        self.virtual: bytes | None = None
        self.names: list[str] = []
        self.imports: list[dict[str, Any]] = []
        self.exports: list[dict[str, Any]] = []
        self.chunk_reports: list[dict[str, Any]] = []

    @staticmethod
    def _parse_header(raw: bytes) -> dict[str, Any]:
        if len(raw) < 0x75 or u32be(raw, 0) != PACKAGE_MAGIC:
            raise ValueError("Not a supported big-endian UE3 package")
        result = {
            "tag": f"0x{u32be(raw, 0):08X}",
            "version": u32be(raw, 4),
            "total_header_size": u32be(raw, 8),
            "name_count": u32be(raw, 0x19),
            "name_offset": u32be(raw, 0x1D),
            "export_count": u32be(raw, 0x21),
            "export_offset": u32be(raw, 0x25),
            "import_count": u32be(raw, 0x29),
            "import_offset": u32be(raw, 0x2D),
            "depends_offset": u32be(raw, 0x31),
            "compression_flags": u32be(raw, 0x6D),
            "compressed_chunk_count": u32be(raw, 0x71),
            "chunk_table_offset": 0x75,
        }
        chunks = []
        p = result["chunk_table_offset"]
        for index in range(result["compressed_chunk_count"]):
            uoff, usize, coff, csize = struct.unpack_from(">4I", raw, p + index * 16)
            chunks.append({
                "index": index,
                "uncompressed_offset": uoff,
                "uncompressed_size": usize,
                "compressed_offset": coff,
                "compressed_size": csize,
            })
        result["chunks"] = chunks
        return result

    def rebuild(self, progress: bool = True) -> bytes:
        if self.virtual is not None:
            return self.virtual
        chunks = self.header["chunks"]
        if not chunks:
            self.virtual = self.physical
            return self.virtual
        total = max(c["uncompressed_offset"] + c["uncompressed_size"] for c in chunks)
        virtual = bytearray(max(total, self.header["total_header_size"]))
        first_uoff = min(c["uncompressed_offset"] for c in chunks)
        virtual[:first_uoff] = self.physical[:first_uoff]
        reports = []
        for num, chunk in enumerate(chunks, 1):
            start = chunk["compressed_offset"]
            stop = start + chunk["compressed_size"]
            if stop > len(self.physical):
                raise ValueError(f"Chunk {chunk['index']} exceeds physical package")
            blob = self.physical[start:stop]
            dec, report = decompress_ue3_lzx_blob(blob, chunk["uncompressed_size"], self.backend)
            uoff = chunk["uncompressed_offset"]
            virtual[uoff:uoff + len(dec)] = dec
            reports.append({**chunk, **report})
            if progress:
                print(f"  package chunk {num:02d}/{len(chunks):02d}: {len(dec):,} bytes")
        self.virtual = bytes(virtual)
        self.chunk_reports = reports
        return self.virtual

    @staticmethod
    def _read_fstring(data: bytes, offset: int) -> tuple[str, int]:
        n = i32be(data, offset)
        offset += 4
        if n == 0:
            return "", offset
        if n < 0:
            chars = -n
            raw = data[offset:offset + chars * 2]
            offset += chars * 2
            text = raw[:-2].decode("utf-16-be", "replace") if chars else ""
        else:
            raw = data[offset:offset + n]
            offset += n
            text = raw[:-1].decode("latin1", "replace") if n else ""
        return text, offset

    def parse_tables(self) -> None:
        data = self.rebuild(progress=False)
        h = self.header
        names = []
        p = h["name_offset"]
        for _ in range(h["name_count"]):
            text, p = self._read_fstring(data, p)
            p += 8  # name flags
            names.append(text)
        name_end = p

        def fname(offset: int) -> tuple[str, int, int]:
            idx = i32be(data, offset)
            num = i32be(data, offset + 4)
            base = names[idx] if 0 <= idx < len(names) else f"<name:{idx}>"
            return (base if num == 0 else f"{base}_{num - 1}", idx, num)

        imports = []
        p = h["import_offset"]
        for index in range(h["import_count"]):
            cp = fname(p)
            cn = fname(p + 8)
            outer = i32be(data, p + 16)
            obj = fname(p + 20)
            p += 28
            imports.append({
                "index": -(index + 1),
                "class_package": cp[0],
                "class_name": cn[0],
                "outer_index": outer,
                "object_name": obj[0],
            })
        import_end = p

        exports = []
        p = h["export_offset"]
        for index in range(h["export_count"]):
            start = p
            class_idx = i32be(data, p)
            super_idx = i32be(data, p + 4)
            outer_idx = i32be(data, p + 8)
            obj = fname(p + 12)
            archetype_idx = i32be(data, p + 20)
            object_flags = u64be(data, p + 24)
            serial_size = i32be(data, p + 32)
            p += 36
            serial_offset = 0
            if serial_size > 0:
                serial_offset = i32be(data, p)
                p += 4
            export_flags = u32be(data, p)
            p += 4
            net_count = u32be(data, p)
            p += 4
            net_objects = []
            for _ in range(net_count):
                net_objects.append(i32be(data, p))
                p += 4
            guid = data[p:p + 16].hex()
            p += 16
            package_flags = u32be(data, p)
            p += 4
            exports.append({
                "index": index + 1,
                "class_index": class_idx,
                "super_index": super_idx,
                "outer_index": outer_idx,
                "object_name": obj[0],
                "archetype_index": archetype_idx,
                "object_flags": f"0x{object_flags:016X}",
                "serial_size": serial_size,
                "serial_offset": serial_offset,
                "export_flags": f"0x{export_flags:08X}",
                "generation_net_object_counts": net_objects,
                "package_guid": guid,
                "package_flags": f"0x{package_flags:08X}",
                "table_offset": start,
                "entry_size": p - start,
            })
        export_end = p

        def object_leaf(index: int) -> str:
            if index == 0:
                return "None"
            if 0 < index <= len(exports):
                return exports[index - 1]["object_name"]
            j = -index - 1
            if 0 <= j < len(imports):
                return imports[j]["object_name"]
            return f"<object:{index}>"

        def full_path(index: int, seen: set[int] | None = None) -> str:
            if index == 0:
                return ""
            if seen is None:
                seen = set()
            if index in seen:
                return "<cycle>"
            seen.add(index)
            rec = exports[index - 1] if index > 0 else imports[-index - 1]
            parent = full_path(rec["outer_index"], seen)
            return (parent + "." if parent else "") + rec["object_name"]

        for imp in imports:
            imp["full_path"] = full_path(imp["index"])
        for exp in exports:
            exp["full_path"] = full_path(exp["index"])
            exp["class_name"] = object_leaf(exp["class_index"])

        self.names = names
        self.imports = imports
        self.exports = exports
        self.table_bounds = {
            "name_end": name_end,
            "expected_import_offset": h["import_offset"],
            "import_end": import_end,
            "expected_export_offset": h["export_offset"],
            "export_end": export_end,
            "expected_depends_offset": h["depends_offset"],
        }

    def fname(self, offset: int) -> str:
        assert self.virtual is not None
        idx = i32be(self.virtual, offset)
        num = i32be(self.virtual, offset + 4)
        base = self.names[idx] if 0 <= idx < len(self.names) else f"<name:{idx}>"
        return base if num == 0 else f"{base}_{num - 1}"

    def object_path(self, index: int) -> str | None:
        if index == 0:
            return None
        if 0 < index <= len(self.exports):
            return self.exports[index - 1]["full_path"]
        j = -index - 1
        if 0 <= j < len(self.imports):
            return self.imports[j]["full_path"]
        return f"<object:{index}>"

    def parse_properties(self, export: dict[str, Any]) -> tuple[dict[str, Any], list[dict[str, Any]], int]:
        assert self.virtual is not None
        data = self.virtual
        p = export["serial_offset"] + 4  # UObject net index
        end = export["serial_offset"] + export["serial_size"]
        values: dict[str, Any] = {}
        rows = []
        while p + 8 <= end:
            start = p
            prop_name = self.fname(p)
            p += 8
            if prop_name == "None":
                return values, rows, p
            prop_type = self.fname(p)
            p += 8
            size = i32be(data, p)
            array_index = i32be(data, p + 4)
            p += 8
            extra: dict[str, Any] = {}
            if prop_type == "StructProperty":
                extra["struct"] = self.fname(p)
                p += 8
            elif prop_type == "BoolProperty":
                extra["bool"] = bool(data[p])
                p += 1
            elif prop_type == "ByteProperty":
                extra["enum"] = self.fname(p)
                p += 8
            if size < 0 or p + size > end:
                raise ValueError(
                    f"Property {prop_name}/{prop_type} size {size} overruns export {export['index']}"
                )
            raw_value = data[p:p + size]
            p += size
            value: Any = None
            if prop_type == "IntProperty" and size == 4:
                value = struct.unpack(">i", raw_value)[0]
            elif prop_type == "FloatProperty" and size == 4:
                value = struct.unpack(">f", raw_value)[0]
            elif prop_type == "BoolProperty":
                value = extra["bool"]
            elif prop_type == "NameProperty" and size == 8:
                idx, num = struct.unpack(">ii", raw_value)
                base = self.names[idx] if 0 <= idx < len(self.names) else f"<name:{idx}>"
                value = base if num == 0 else f"{base}_{num - 1}"
            elif prop_type == "ByteProperty":
                if size == 1:
                    value = raw_value[0]
                elif size == 8:
                    idx, num = struct.unpack(">ii", raw_value)
                    base = self.names[idx] if 0 <= idx < len(self.names) else f"<name:{idx}>"
                    value = base if num == 0 else f"{base}_{num - 1}"
            elif prop_type in ("ObjectProperty", "ComponentProperty", "InterfaceProperty") and size == 4:
                value = self.object_path(struct.unpack(">i", raw_value)[0])
            values[prop_name] = value
            rows.append({
                "offset": start,
                "name": prop_name,
                "type": prop_type,
                "size": size,
                "array_index": array_index,
                "extra": extra,
                "value": value,
                "raw_hex": raw_value.hex() if size <= 64 else None,
            })
        raise ValueError(f"No property terminator in export {export['index']}")

    def parse_texture_mips(self, export: dict[str, Any], native_offset: int) -> dict[str, Any]:
        assert self.virtual is not None
        data = self.virtual
        end = export["serial_offset"] + export["serial_size"]
        p = native_offset
        prefix = data[p:p + 12]
        p += 12
        resource_offset = u32be(data, p)
        p += 4
        mip_count = i32be(data, p)
        p += 4
        if not 0 <= mip_count <= 32:
            raise ValueError(f"Implausible mip count {mip_count} in export {export['index']}")
        mips = []
        for mip_index in range(mip_count):
            record_offset = p
            flags = u32be(data, p)
            uncompressed_size = i32be(data, p + 4)
            stored_size = i32be(data, p + 8)
            file_offset = i32be(data, p + 12)
            p += 16
            external = bool(flags & 0x01)
            unused = bool(flags & 0x20)
            compressed_lzx = bool(flags & 0x80)
            inline_offset = None
            inline_sha256 = None
            if not external and stored_size > 0:
                inline_offset = p
                inline_data = data[p:p + stored_size]
                inline_sha256 = sha256_bytes(inline_data)
                p += stored_size
            width = i32be(data, p)
            height = i32be(data, p + 4)
            p += 8
            mips.append({
                "mip_index": mip_index,
                "record_offset": record_offset,
                "bulk_flags": flags,
                "bulk_flags_hex": f"0x{flags:08X}",
                "external": external,
                "unused": unused,
                "compressed_lzx": compressed_lzx,
                "uncompressed_size": uncompressed_size,
                "stored_size": stored_size,
                "file_offset": file_offset,
                "inline_offset": inline_offset,
                "inline_sha256": inline_sha256,
                "width": width,
                "height": height,
            })
        return {
            "prefix_hex": prefix.hex(),
            "resource_offset": resource_offset,
            "mip_count": mip_count,
            "mips": mips,
            "native_end": p,
            "trailing_size": end - p,
            "trailing_hex": data[p:end].hex(),
        }

    def texture_inventory(self) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
        if not self.exports:
            self.parse_tables()
        textures = []
        errors = []
        for export in self.exports:
            if export["class_name"] not in (
                "Texture2D", "LightMapTexture2D", "ShadowMapTexture2D"
            ):
                continue
            try:
                properties, property_rows, native = self.parse_properties(export)
                native_data = self.parse_texture_mips(export, native)
                textures.append({
                    "export_index": export["index"],
                    "class_name": export["class_name"],
                    "object_path": export["full_path"],
                    "serial_offset": export["serial_offset"],
                    "serial_size": export["serial_size"],
                    "properties": properties,
                    "property_rows": property_rows,
                    "native_offset": native,
                    "native": native_data,
                })
            except Exception as exc:
                errors.append({
                    "export_index": export["index"],
                    "class_name": export["class_name"],
                    "object_path": export["full_path"],
                    "error": repr(exc),
                })
        return textures, errors


def get_tiled_offset(x: int, y: int, width: int, log_bpb: int) -> int:
    aligned_width = align(width, 32)
    macro = ((x >> 5) + (y >> 5) * (aligned_width >> 5)) << (log_bpb + 7)
    micro = ((x & 7) + ((y & 0xE) << 2)) << log_bpb
    offset = macro + ((micro & ~0xF) << 1) + (micro & 0xF) + ((y & 1) << 4)
    return (
        ((offset & ~0x1FF) << 3)
        + ((y & 16) << 7)
        + ((offset & 0x1C0) << 2)
        + (((((y & 8) >> 2) + (x >> 3)) & 3) << 6)
        + (offset & 0x3F)
    ) >> log_bpb


def untile_xbox360(data: bytes, width: int, height: int, pixel_format: str) -> bytes:
    if pixel_format not in FORMAT_INFO:
        raise ValueError(f"Unsupported Xbox texture format: {pixel_format}")
    _, block_x, block_y, bytes_per_block, align_x, align_y = FORMAT_INFO[pixel_format]
    tiled_width = align(width, align_x)
    tiled_height = align(height, align_y)
    tiled_block_width = tiled_width // block_x
    tiled_block_height = tiled_height // block_y
    original_block_width = (width + block_x - 1) // block_x
    original_block_height = (height + block_y - 1) // block_y
    log_bpb = bytes_per_block.bit_length() - 1
    sx_offset = original_block_width if (
        tiled_block_width >= original_block_width * 2 and width == 16
    ) else 0
    total_blocks = tiled_block_width * tiled_block_height
    out = bytearray(original_block_width * original_block_height * bytes_per_block)
    for dy in range(original_block_height):
        for dx in range(original_block_width):
            swizzled = get_tiled_offset(dx + sx_offset, dy, tiled_block_width, log_bpb)
            if swizzled >= total_blocks:
                raise ValueError(
                    f"Tiled address {swizzled} outside {total_blocks} blocks for {width}x{height}"
                )
            src = swizzled * bytes_per_block
            dst = (dy * original_block_width + dx) * bytes_per_block
            if src + bytes_per_block > len(data):
                raise ValueError(
                    f"Tiled source block {src}+{bytes_per_block} exceeds {len(data)} bytes"
                )
            out[dst:dst + bytes_per_block] = data[src:src + bytes_per_block]

    # Xbox 360 texture data is big-endian at the texture word/dword level.
    if pixel_format == "PF_A8R8G8B8":
        unit = 4
    elif bytes_per_block > 1:
        unit = 2
    else:
        unit = 1
    if unit > 1:
        for p in range(0, len(out), unit):
            out[p:p + unit] = reversed(out[p:p + unit])
    return bytes(out)


def build_dds(data: bytes, width: int, height: int, fourcc: bytes) -> bytes:
    # DDS_HEADER with a legacy FOURCC pixel format.
    flags = 0x00021007  # CAPS | HEIGHT | WIDTH | PIXELFORMAT | LINEARSIZE
    header = bytearray(b"DDS ")
    header += struct.pack("<I", 124)
    header += struct.pack("<I", flags)
    header += struct.pack("<I", height)
    header += struct.pack("<I", width)
    header += struct.pack("<I", len(data))
    header += struct.pack("<I", 0)  # depth
    header += struct.pack("<I", 1)  # mip count
    header += b"\0" * 44
    header += struct.pack("<I", 32)
    header += struct.pack("<I", 0x4)  # DDPF_FOURCC
    header += fourcc
    header += b"\0" * 20
    header += struct.pack("<I", 0x1000)  # DDSCAPS_TEXTURE
    header += b"\0" * 16
    if len(header) != 128:
        raise AssertionError(f"Bad DDS header length {len(header)}")
    return bytes(header) + data


def is_normal_texture(texture: dict[str, Any]) -> bool:
    props = texture.get("properties", {})
    compression = str(props.get("CompressionSettings") or "")
    path = texture.get("object_path", "")
    leaf = path.rsplit(".", 1)[-1].lower()
    return "normal" in compression.lower() or leaf.endswith("_n") or "normal" in leaf


def decode_linear_texture(linear: bytes, width: int, height: int, pixel_format: str) -> Image.Image:
    info = FORMAT_INFO.get(pixel_format)
    if not info:
        raise ValueError(f"Unsupported PNG decode format: {pixel_format}")
    fourcc, _, _, _, _, _ = info
    if fourcc:
        return Image.open(io.BytesIO(build_dds(linear, width, height, fourcc))).convert("RGBA")
    if pixel_format == "PF_A8R8G8B8":
        need = width * height * 4
        if len(linear) < need:
            raise ValueError(f"BGRA image requires {need} bytes, got {len(linear)}")
        # UE3 PF_A8R8G8B8 is represented as BGRA8 in UE Viewer's generic format map.
        return Image.frombytes("RGBA", (width, height), linear[:need], "raw", "BGRA")
    if pixel_format == "PF_G8":
        need = width * height
        return Image.frombytes("L", (width, height), linear[:need]).convert("RGBA")
    if pixel_format == "PF_V8U8":
        need = width * height * 2
        if len(linear) < need:
            raise ValueError(f"V8U8 image requires {need} bytes, got {len(linear)}")
        rgba = bytearray(width * height * 4)
        for i in range(width * height):
            # Matches UE Viewer's TPF_V8U8 conversion after 16-bit byte swapping.
            u = (linear[i * 2] + 128) & 0xFF
            v = (linear[i * 2 + 1] + 128) & 0xFF
            uf = (u - 128) / 127.5
            vf = (v - 128) / 127.5
            z = math.sqrt(max(0.0, 1.0 - uf * uf - vf * vf))
            b = int(round((z * 0.5 + 0.5) * 255.0))
            j = i * 4
            rgba[j:j + 4] = bytes((u, v, max(0, min(255, b)), 255))
        return Image.frombytes("RGBA", (width, height), bytes(rgba))
    raise ValueError(f"Unsupported decode format: {pixel_format}")


def blender_normal_variant(image: Image.Image) -> Image.Image:
    rgba = image.convert("RGBA")
    if np is not None:
        array = np.array(rgba, copy=True)
        array[:, :, 1] = 255 - array[:, :, 1]
        return Image.fromarray(array, "RGBA")
    r, g, b, a = rgba.split()
    g = g.point(lambda x: 255 - x)
    return Image.merge("RGBA", (r, g, b, a))


def image_validation(high: Image.Image, low: Image.Image) -> dict[str, Any]:
    high = high.convert("RGBA")
    low = low.convert("RGBA")
    resized = high.resize(low.size, Image.Resampling.LANCZOS)
    direct = ImageChops.difference(resized, low)
    flipped = ImageChops.difference(resized.transpose(Image.Transpose.FLIP_TOP_BOTTOM), low)
    ds = ImageStat.Stat(direct)
    fs = ImageStat.Stat(flipped)
    direct_mean = list(ds.mean)
    flipped_mean = list(fs.mean)
    return {
        "fallback_size": list(low.size),
        "direct_mean_abs_error_rgba": direct_mean,
        "direct_rms_rgba": list(ds.rms),
        "vertical_flip_mean_abs_error_rgba": flipped_mean,
        "direct_is_better_than_vertical_flip": sum(direct_mean[:3]) <= sum(flipped_mean[:3]),
    }


def load_bundled_manifest(script_dir: Path) -> dict[str, Any] | None:
    path = script_dir / "MP_Skyline_TEXTURE_MIP_MANIFEST.json"
    if not path.is_file():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def build_inventory_from_package(package_path: Path, backend: XboxLZXBackend, reports: Path) -> tuple[dict[str, Any], UE3Package]:
    print(f"Reconstructing and parsing {package_path.name} ...")
    package = UE3Package(package_path, backend)
    package.rebuild(progress=True)
    package.parse_tables()
    textures, errors = package.texture_inventory()
    proof = {
        "generated_utc": now_iso(),
        "source": str(package_path),
        "source_size": package_path.stat().st_size,
        "source_sha256": sha256_file(package_path),
        "header": {k: v for k, v in package.header.items() if k != "chunks"},
        "table_bounds": package.table_bounds,
        "first_30_names": package.names[:30],
        "first_20_imports": package.imports[:20],
        "first_20_exports": package.exports[:20],
        "class_counts": dict(Counter(e["class_name"] for e in package.exports).most_common()),
        "chunks": package.chunk_reports,
        "texture_parse_errors": errors,
    }
    write_json(reports / "MP_Skyline_virtual_package_proof.json", proof)
    manifest = {
        "schema": "GOWJ_MP_SKYLINE_TEXTURE_MIPS_V1",
        "generated_utc": now_iso(),
        "source_package": package_path.name,
        "source_sha256": proof["source_sha256"],
        "header": proof["header"],
        "textures": textures,
        "errors": errors,
    }
    return manifest, package


def select_textures(manifest: dict[str, Any], cache_name: str) -> list[dict[str, Any]]:
    return [
        t for t in manifest.get("textures", [])
        if t.get("class_name") in ("Texture2D", "LightMapTexture2D", "ShadowMapTexture2D")
        and str(t.get("properties", {}).get("TextureFileCacheName") or "").casefold() == cache_name.casefold()
    ]


def collect_file_inventory(root: Path, output: Path) -> dict[str, Any]:
    names = ["MP_Skyline.xxx", "MP_Skyline_LOC_INT.xxx", "Textures.tfc", "CharTextures.tfc"] + REQUIRED_EXTERNAL_PACKAGES
    rows = []
    missing = []
    for name in names:
        path = find_case_insensitive(root, name, output)
        if path:
            rows.append({
                "name": name,
                "found": True,
                "path": str(path),
                "size": path.stat().st_size,
            })
        else:
            rows.append({"name": name, "found": False})
            if name not in ("CharTextures.tfc",):
                missing.append(name)
    return {"generated_utc": now_iso(), "root": str(root), "files": rows, "missing": missing}


def ensure_packages_collected(root: Path, output: Path, inventory: dict[str, Any]) -> None:
    packages_dir = output / "PACKAGES"
    packages_dir.mkdir(parents=True, exist_ok=True)
    for row in inventory["files"]:
        if not row.get("found") or not row["name"].lower().endswith(".xxx"):
            continue
        src = Path(row["path"])
        dst = packages_dir / src.name
        if dst.exists():
            continue
        try:
            os.link(src, dst)
            row["collection_method"] = "hardlink"
        except Exception:
            try:
                shutil.copy2(src, dst)
                row["collection_method"] = "copy"
            except Exception as exc:
                row["collection_error"] = repr(exc)


def extract_texture_set(
    textures: list[dict[str, Any]],
    cache_path: Path,
    package: UE3Package | None,
    output: Path,
    backend: XboxLZXBackend,
    best_only: bool,
    save_raw: bool,
    save_tiled: bool,
    limit: int | None,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    results: list[dict[str, Any]] = []
    failures: list[dict[str, Any]] = []
    png_mips = output / "PNG_MIPS"
    png_best = output / "PNG_BEST"
    png_blender = output / "PNG_BLENDER_NORMALS"
    fallback_root = output / "PNG_EMBEDDED_FALLBACKS"
    raw_root = output / "RAW_MIPS" / "COMPRESSED_TFC_RANGES"
    tiled_root = output / "RAW_MIPS" / "DECOMPRESSED_XBOX_TILED"
    for d in (png_mips, png_best, png_blender, fallback_root, raw_root, tiled_root):
        d.mkdir(parents=True, exist_ok=True)

    selected = textures[:limit] if limit else textures
    cache_size = cache_path.stat().st_size
    with cache_path.open("rb") as cache:
        for texture_index, texture in enumerate(selected, 1):
            object_path = texture["object_path"]
            pixel_format = texture.get("properties", {}).get("Format")
            mips = texture["native"]["mips"]
            external = [
                m for m in mips
                if m.get("external") and not m.get("unused")
                and m.get("stored_size", -1) > 0 and m.get("file_offset", -1) >= 0
            ]
            if best_only and external:
                external = external[:1]
            print(
                f"[{texture_index:03d}/{len(selected):03d}] {object_path} "
                f"({pixel_format}, {len(external)} external mip{'s' if len(external) != 1 else ''})"
            )
            decoded_by_mip: dict[int, Image.Image] = {}
            texture_successes = []
            for mip in external:
                base_record = {
                    "object_path": object_path,
                    "export_index": texture["export_index"],
                    "pixel_format": pixel_format,
                    "cache": str(cache_path),
                    **mip,
                }
                try:
                    offset = mip["file_offset"]
                    stored_size = mip["stored_size"]
                    if offset + stored_size > cache_size:
                        raise ValueError(
                            f"Range 0x{offset:X}+0x{stored_size:X} exceeds cache size 0x{cache_size:X}"
                        )
                    cache.seek(offset)
                    compressed_blob = cache.read(stored_size)
                    if len(compressed_blob) != stored_size:
                        raise IOError(f"Read {len(compressed_blob)} of {stored_size} bytes")
                    suffix = f"__mip{mip['mip_index']:02d}_{mip['width']}x{mip['height']}"
                    raw_path = asset_path(raw_root, object_path, suffix + ".lzxblob")
                    if save_raw:
                        raw_path.parent.mkdir(parents=True, exist_ok=True)
                        raw_path.write_bytes(compressed_blob)
                    if mip.get("compressed_lzx"):
                        tiled, lzx_report = decompress_ue3_lzx_blob(
                            compressed_blob, mip["uncompressed_size"], backend
                        )
                    else:
                        tiled = compressed_blob
                        lzx_report = {"compressed": False}
                    if len(tiled) != mip["uncompressed_size"]:
                        raise ValueError(
                            f"Tiled output is {len(tiled)}, expected {mip['uncompressed_size']}"
                        )
                    tiled_path = asset_path(tiled_root, object_path, suffix + ".tiled")
                    if save_tiled:
                        tiled_path.parent.mkdir(parents=True, exist_ok=True)
                        tiled_path.write_bytes(tiled)
                    linear = untile_xbox360(tiled, mip["width"], mip["height"], pixel_format)
                    image = decode_linear_texture(linear, mip["width"], mip["height"], pixel_format)
                    png_path = asset_path(png_mips, object_path, suffix + ".png")
                    png_path.parent.mkdir(parents=True, exist_ok=True)
                    image.save(png_path, "PNG")
                    decoded_by_mip[mip["mip_index"]] = image
                    record = {
                        **base_record,
                        "status": "decoded",
                        "compressed_sha256": sha256_bytes(compressed_blob),
                        "tiled_sha256": sha256_bytes(tiled),
                        "linear_sha256": sha256_bytes(linear),
                        "png_path": str(png_path),
                        "png_sha256": sha256_file(png_path),
                        "raw_path": str(raw_path) if save_raw else None,
                        "tiled_path": str(tiled_path) if save_tiled else None,
                        "lzx": lzx_report,
                    }
                    results.append(record)
                    texture_successes.append(record)
                except Exception as exc:
                    failure = {
                        **base_record,
                        "status": "failed",
                        "stage": "extract_decompress_untile_decode",
                        "error": repr(exc),
                        "traceback": traceback.format_exc(),
                    }
                    failures.append(failure)
                    print(f"    ERROR mip {mip['mip_index']}: {exc}")

            # Write a convenient highest-quality PNG without a mip suffix.
            if texture_successes:
                best = min(texture_successes, key=lambda r: r["mip_index"])
                best_image = decoded_by_mip[best["mip_index"]]
                best_path = asset_path(png_best, object_path, ".png")
                best_path.parent.mkdir(parents=True, exist_ok=True)
                best_image.save(best_path, "PNG")
                best["best_png_path"] = str(best_path)
                if is_normal_texture(texture):
                    blender_path = asset_path(png_blender, object_path, ".png")
                    blender_path.parent.mkdir(parents=True, exist_ok=True)
                    blender_normal_variant(best_image).save(blender_path, "PNG")
                    best["blender_normal_png_path"] = str(blender_path)

            # Decode first useful embedded fallback and compare orientation/features.
            if package is not None and package.virtual is not None and texture_successes:
                inline = [
                    m for m in mips
                    if not m.get("external") and m.get("stored_size", -1) > 0
                    and m.get("inline_offset") is not None and m.get("width", 0) >= 32
                ]
                if inline:
                    fallback = inline[0]
                    try:
                        start = fallback["inline_offset"]
                        tiled = package.virtual[start:start + fallback["stored_size"]]
                        linear = untile_xbox360(
                            tiled, fallback["width"], fallback["height"], pixel_format
                        )
                        low_image = decode_linear_texture(
                            linear, fallback["width"], fallback["height"], pixel_format
                        )
                        low_suffix = (
                            f"__mip{fallback['mip_index']:02d}_"
                            f"{fallback['width']}x{fallback['height']}.png"
                        )
                        low_path = asset_path(fallback_root, object_path, low_suffix)
                        low_path.parent.mkdir(parents=True, exist_ok=True)
                        low_image.save(low_path, "PNG")
                        best_result = min(texture_successes, key=lambda r: r["mip_index"])
                        best_result["embedded_fallback_png"] = str(low_path)
                        best_result["fallback_validation"] = image_validation(
                            decoded_by_mip[best_result["mip_index"]], low_image
                        )
                    except Exception as exc:
                        failures.append({
                            "object_path": object_path,
                            "export_index": texture["export_index"],
                            "pixel_format": pixel_format,
                            "stage": "embedded_fallback_validation",
                            "error": repr(exc),
                            "traceback": traceback.format_exc(),
                        })
    return results, failures


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=DEFAULT_ROOT)
    parser.add_argument("--output", type=Path, default=None)
    parser.add_argument("--cache", default="Textures", help="Texture cache base name, normally Textures")
    parser.add_argument("--package", default="MP_Skyline.xxx")
    parser.add_argument("--best-only", action="store_true", help="Extract only the largest available external mip")
    parser.add_argument("--no-raw", action="store_true", help="Do not save compressed TFC ranges")
    parser.add_argument("--save-tiled", action="store_true", help="Also save decompressed Xbox tiled payloads")
    parser.add_argument("--limit", type=int, default=None, help="Developer test: process only N textures")
    parser.add_argument("--force-package-parse", action="store_true")
    parser.add_argument("--manifest-only", action="store_true", help="Generate reports without reading a TFC")
    args = parser.parse_args()

    script_dir = Path(__file__).resolve().parent
    root = args.root.resolve()
    output = (args.output or (root / "textures_dump")).resolve()
    reports = output / "Reports"
    reports.mkdir(parents=True, exist_ok=True)
    log_path = reports / "RUN_LOG.txt"

    class Tee:
        def __init__(self, *streams): self.streams = streams
        def write(self, data):
            for stream in self.streams:
                stream.write(data); stream.flush()
            return len(data)
        def flush(self):
            for stream in self.streams: stream.flush()

    log_file = log_path.open("a", encoding="utf-8")
    sys.stdout = Tee(sys.__stdout__, log_file)
    sys.stderr = Tee(sys.__stderr__, log_file)

    started = time.time()
    print("=" * 78)
    print("GOW Judgment MP_Skyline targeted texture extractor")
    print("Started:", now_iso())
    print("Root:   ", root)
    print("Output: ", output)
    print("=" * 78)

    if not root.is_dir():
        print("ERROR: source root does not exist")
        return 2

    inventory = collect_file_inventory(root, output)
    ensure_packages_collected(root, output, inventory)
    write_json(reports / "FILE_INVENTORY.json", inventory)
    write_json(reports / "MISSING_FILES.json", {
        "missing_files": inventory["missing"],
        "explicit_assets_still_requested": EXPLICIT_MISSING_ASSETS,
    })

    package_path = find_case_insensitive(root, args.package, output)
    cache_filename = args.cache if args.cache.lower().endswith(".tfc") else args.cache + ".tfc"
    cache_path = find_case_insensitive(root, cache_filename, output)
    if not package_path:
        print(f"ERROR: {args.package} was not found")
        return 3

    backend = XboxLZXBackend(script_dir)
    print("LZX backend:", backend.kind)
    package_sha = sha256_file(package_path)
    bundled = load_bundled_manifest(script_dir)
    manifest = None
    package = None

    if (
        not args.force_package_parse
        and bundled
        and bundled.get("source_sha256") == package_sha
    ):
        manifest = bundled
        print("Using bundled, pre-validated MP_Skyline mip manifest.")
        # Rebuild package only for embedded fallback validation. Failure is nonfatal.
        try:
            package = UE3Package(package_path, backend)
            package.rebuild(progress=False)
            print("Package reconstruction passed for fallback validation.")
        except Exception as exc:
            package = None
            print("WARNING: package fallback reconstruction failed; high-resolution extraction will continue:", exc)
    else:
        manifest, package = build_inventory_from_package(package_path, backend, reports)

    assert manifest is not None
    write_json(reports / "PACKAGE_PARSE_RESULTS.json", {
        "source_package": str(package_path),
        "source_sha256": package_sha,
        "expected_known_sha256": EXPECTED_SKYLINE_SHA256,
        "used_bundled_manifest": manifest is bundled,
        "manifest_schema": manifest.get("schema"),
        "texture_count": len(manifest.get("textures", [])),
        "texture_errors": manifest.get("errors", []),
    })

    textures = select_textures(manifest, args.cache.removesuffix(".tfc"))
    mip_rows = []
    ranges = []
    for texture in textures:
        for mip in texture["native"]["mips"]:
            row = {
                "export_index": texture["export_index"],
                "object_path": texture["object_path"],
                "pixel_format": texture.get("properties", {}).get("Format"),
                "cache_name": texture.get("properties", {}).get("TextureFileCacheName"),
                **mip,
            }
            mip_rows.append(row)
            if mip.get("external") and not mip.get("unused") and mip.get("stored_size", -1) > 0:
                ranges.append(row)
    write_json(reports / "SKYLINE_REFERENCED_TEXTURES.json", textures)
    write_json(reports / "TEXTURE_MIP_TABLE.json", mip_rows)
    write_json(reports / "TFC_EXTRACTION_RANGES.json", ranges)

    print(f"Selected Texture2D objects for cache {args.cache!r}: {len(textures)}")
    print(f"External mip ranges: {len(ranges)}")
    if ranges:
        print(f"Compressed bytes to read: {sum(r['stored_size'] for r in ranges):,}")
        print(f"Decompressed tiled bytes: {sum(r['uncompressed_size'] for r in ranges):,}")
        print(f"Highest required TFC byte: 0x{max(r['file_offset'] + r['stored_size'] for r in ranges):X}")

    if args.manifest_only:
        print("Manifest-only mode complete.")
        return 0
    if not cache_path:
        print(f"ERROR: {cache_filename} was not found")
        return 4

    print("Cache:", cache_path, f"({cache_path.stat().st_size:,} bytes)")
    results, failures = extract_texture_set(
        textures=textures,
        cache_path=cache_path,
        package=package,
        output=output,
        backend=backend,
        best_only=args.best_only,
        save_raw=not args.no_raw,
        save_tiled=args.save_tiled,
        limit=args.limit,
    )
    write_json(reports / "TEXTURE_DECODE_RESULTS.json", results)
    write_json(reports / "FAILED_OR_UNRESOLVED_TEXTURES.json", failures)

    successful_objects = sorted({r["object_path"] for r in results if r.get("status") == "decoded"})
    failed_objects = sorted({f.get("object_path") for f in failures if f.get("object_path")})
    summary = {
        "generated_utc": now_iso(),
        "elapsed_seconds": round(time.time() - started, 3),
        "source_root": str(root),
        "output": str(output),
        "package": str(package_path),
        "package_sha256": package_sha,
        "cache": str(cache_path),
        "cache_size": cache_path.stat().st_size,
        "lzx_backend": backend.kind,
        "selected_texture_count": len(textures),
        "selected_external_mip_count": len(ranges),
        "decoded_mip_count": len(results),
        "successful_texture_count": len(successful_objects),
        "failure_count": len(failures),
        "failed_texture_count": len(failed_objects),
        "successful_objects": successful_objects,
        "failed_objects": failed_objects,
        "missing_external_packages": [
            name for name in REQUIRED_EXTERNAL_PACKAGES
            if not find_case_insensitive(root, name, output)
        ],
        "important_output_folders": {
            "best_pngs": str(output / "PNG_BEST"),
            "all_external_mip_pngs": str(output / "PNG_MIPS"),
            "blender_ready_normal_maps": str(output / "PNG_BLENDER_NORMALS"),
            "embedded_validation_mips": str(output / "PNG_EMBEDDED_FALLBACKS"),
            "raw_tfc_ranges": str(output / "RAW_MIPS" / "COMPRESSED_TFC_RANGES"),
            "reports": str(reports),
        },
    }
    write_json(reports / "FINAL_SUMMARY.json", summary)
    print("=" * 78)
    print("Finished:", now_iso())
    print(f"Decoded mips:     {len(results)}")
    print(f"Textures decoded: {len(successful_objects)} / {len(textures)}")
    print(f"Failures:         {len(failures)}")
    print("Best PNGs:       ", output / "PNG_BEST")
    print("Reports:         ", reports)
    print("=" * 78)
    return 0 if not failures else 1


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except KeyboardInterrupt:
        print("Interrupted.")
        raise SystemExit(130)
    except Exception:
        traceback.print_exc()
        raise SystemExit(99)

