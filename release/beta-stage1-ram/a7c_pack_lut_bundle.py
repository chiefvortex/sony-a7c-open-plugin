#!/usr/bin/env python3
"""MIT License — Independent Clean-Room ZVLOOK01 Bundle Packer & .cube Converter for Sony ILCE-7C.

Supports:
  1. `inspect <bundle.bin>`:
     Strictly validates ZVLOOK01 header, file CRC32, per-record CRC32, unique look_id,
     and all zvc_fl4.ko hardware parameter bounds.
  2. `pack --output <out.bin> <input1> ... <inputN>` (1..18 inputs):
     Packs 1-18 looks into a single ZVLOOK01 .bin ready for SD card /ZVC/.
     Each input may be:
       - path/to/look.zvelook[:CustomName]
       - path/to/lut.cube[:CustomName]
       - path/to/bundle.bin#slot[:CustomName]   (1-based slot index)
  3. `convert-cube --input <in.cube> --output <out.zvelook> [--id <id>] [--name <name>]`:
     Converts a standard 3D .cube LUT into a BIONZ X 4-pipeline recipe (.zvelook).
"""
from __future__ import annotations

import argparse
import json
import re
import struct
import sys
import zlib
from pathlib import Path

SCHEMA = "zve10-look/1"
BUNDLE_MAGIC = b"ZVLOOK01"
BUNDLE_VERSION = 1
REC_SIZE = 2156
HDR_SIZE = 20
MIN_SLOTS = 1
MAX_SLOTS = 18
GRID_MASK = 0x007F7F7F

# Baseline 96-point Stock tone curve from MIT zvc_fl4.ko .rodata (STOCK_GAMMA).
STOCK_GAMMA96: tuple[int, ...] = (
    15, 30, 47, 63, 80, 97, 113, 129, 145, 160, 174, 188, 201, 214, 226, 239,
    250, 262, 273, 285, 296, 307, 318, 329, 340, 351, 361, 372, 383, 393, 403, 413,
    431, 448, 464, 479, 493, 506, 518, 531, 542, 554, 565, 577, 588, 599, 609, 620,
    640, 658, 675, 691, 706, 720, 734, 746, 758, 769, 779, 788, 797, 806, 814, 821,
    850, 877, 898, 914, 929, 942, 953, 961, 972, 982, 989, 996, 1003, 1009, 1016, 1023,
    1023, 1023, 1023, 1023, 1023, 1023, 1023, 1023, 1023, 1023, 1023, 1023, 1023, 1023, 1023, 1023,
)


def _clamp_int(v: int, lo: int, hi: int) -> int:
    return lo if v < lo else (hi if v > hi else v)


def _clamp_float(v: float, lo: float = 0.0, hi: float = 1.0) -> float:
    return lo if v < lo else (hi if v > hi else v)


def _s7_encode(d_y: int, d_cb: int, d_cr: int) -> int:
    def enc(x: int) -> int:
        x = _clamp_int(x, -63, 63)
        return x & 0x7F

    return (enc(d_cr) << 16) | (enc(d_cb) << 8) | enc(d_y)


def validate_recipe(obj: dict) -> dict:
    if obj.get("schema") != SCHEMA:
        raise ValueError(f"Unsupported schema {obj.get('schema')!r} (expected {SCHEMA!r})")
    look_id = obj.get("id")
    name = obj.get("name")
    return _validate_recipe_core(obj, look_id, name, clone_lists=True)[0]


def _validate_recipe_with_grid_bytes(obj: dict, clone_lists: bool) -> tuple[dict, bytes]:
    if obj.get("schema") != SCHEMA:
        raise ValueError(f"Unsupported schema {obj.get('schema')!r} (expected {SCHEMA!r})")
    return _validate_recipe_core(obj, obj.get("id"), obj.get("name"), clone_lists=clone_lists)


def _validate_recipe_core(obj: dict, look_id, name, clone_lists: bool) -> tuple[dict, bytes]:
    if not isinstance(look_id, str) or not isinstance(name, str) or "\0" in look_id or "\0" in name:
        raise ValueError("id and name must be strings without embedded NUL")
    look_id = look_id.strip()
    name = name.strip()
    if _CTRL_CHAR_RE.search(look_id) is not None or _CTRL_CHAR_RE.search(name) is not None:
        raise ValueError("id and name must not contain ASCII control characters")
    id_len = len(look_id) if look_id.isascii() else len(look_id.encode("utf-8"))
    if not (1 <= id_len <= 31):
        raise ValueError(f"id {look_id!r} must be 1..31 UTF-8 bytes")
    name_len = len(name) if name.isascii() else len(name.encode("utf-8"))
    if not (1 <= name_len <= 63):
        raise ValueError(f"name {name!r} must be 1..63 UTF-8 bytes")

    rev = obj.get("revision", 1)
    if type(rev) is not int or not (1 <= rev <= 0xFFFFFFFF):
        raise ValueError("revision must be positive uint32")

    mat = obj.get("matrix")
    if not isinstance(mat, list) or len(mat) != 9:
        raise ValueError("matrix must be 9 int16 in [-4096, 4096]")
    for x in mat:
        if type(x) is not int or not (-4096 <= x <= 4096):
            raise ValueError("matrix must be 9 int16 in [-4096, 4096]")

    coef = obj.get("coef")
    if not isinstance(coef, list) or len(coef) != 8:
        raise ValueError("coef must be 8 integers")
    for i in range(4):
        x = coef[i]
        if type(x) is not int or not (-256 <= x <= 255):
            raise ValueError(f"coef[{i}]={x} out of [-256, 255]")
    for i in range(4, 8):
        x = coef[i]
        if type(x) is not int or not (0 <= x <= 255):
            raise ValueError(f"coef[{i}]={x} out of [0, 255]")

    gamma = obj.get("gamma96")
    if not isinstance(gamma, list) or len(gamma) != 96:
        raise ValueError("gamma96 must have 96 integers")
    prev = 0
    for v in gamma:
        if type(v) is not int or not (prev <= v <= 1023):
            for i, gv in enumerate(gamma):
                if type(gv) is not int or not (0 <= gv <= 1023):
                    raise ValueError(f"gamma96[{i}]={gv} out of [0, 1023]")
                if i > 0 and gv < gamma[i - 1]:
                    raise ValueError(f"gamma96 not monotonic at {i}: {gv} < {gamma[i - 1]}")
        prev = v

    grid_enabled = obj.get("grid_enabled", False)
    if type(grid_enabled) is not bool:
        raise ValueError("grid_enabled must be bool")
    grid = obj.get("grid405")
    if grid is None:
        packed_grid = _ZERO_1620B
        grid_out = [0] * 405 if clone_lists else []
    else:
        if not isinstance(grid, list) or len(grid) != 405:
            raise ValueError("grid405 must have 405 uint32 entries")
        packed_grid = b""
        grid_ok = False
        if set(map(type, grid)) == _ONLY_INT_SET:
            try:
                packed_grid = _STRUCT_405I.pack(*grid)
                grid_ok = packed_grid.isascii() and packed_grid[3::4] == _ZERO_405B
            except struct.error:
                grid_ok = False
        if not grid_ok:
            for i, w in enumerate(grid):
                if type(w) is not int or (w & ~GRID_MASK) != 0:
                    raise ValueError(f"grid405[{i}]={w:#x} has invalid bits outside {GRID_MASK:#x}")
            packed_grid = _STRUCT_405I.pack(*grid)
        grid_out = list(grid) if clone_lists else grid

    rec_out = {
        "schema": SCHEMA,
        "id": look_id,
        "name": name,
        "revision": rev,
        "matrix": list(mat) if clone_lists else mat,
        "coef": list(coef) if clone_lists else coef,
        "gamma96": list(gamma) if clone_lists else gamma,
        "grid_enabled": grid_enabled,
        "grid405": grid_out,
    }
    return rec_out, packed_grid


_CTRL_CHAR_RE = re.compile(r"[\x00-\x1f\x7f]")
_ONLY_INT_SET = {int}
_ZERO_405B = b"\x00" * 405
_ZERO_1620B = b"\x00" * 1620
_STRUCT_BUNDLE_HDR = struct.Struct("<8sIII")
_STRUCT_REC_HDR = struct.Struct("<32s64sIIII")
_STRUCT_REC_PREFIX = struct.Struct("<32s64sIIII9h2x8h")
_STRUCT_9H = struct.Struct("<9h")
_STRUCT_8H = struct.Struct("<8h")
_STRUCT_96I = struct.Struct("<96I")
_STRUCT_405I = struct.Struct("<405I")
_STRUCT_U32 = struct.Struct("<I")
_BUNDLE_CACHE_MAX = 64
_BUNDLE_SLOT_CACHE: dict[tuple[str, int, int], tuple[bytes, int, list[dict | None]]] = {}
_BUNDLE_CACHE_PATH_KEY: dict[str, tuple[str, int, int]] = {}
_BUNDLE_RESOLVED_CACHE: dict[tuple[str, int, int], str] = {}


def _encode_validated_recipe(r: dict, packed_grid: bytes) -> bytes:
    id_bytes = r["id"].encode("utf-8").ljust(32, b"\0")
    name_bytes = r["name"].encode("utf-8").ljust(64, b"\0")
    body = (
        _STRUCT_REC_PREFIX.pack(
            id_bytes,
            name_bytes,
            r["revision"],
            1 if r["grid_enabled"] else 0,
            0,
            0xA00,
            *r["matrix"],
            *r["coef"],
        )
        + _STRUCT_96I.pack(*r["gamma96"])
        + packed_grid
    )
    assert len(body) == REC_SIZE - 4
    rec_crc = zlib.crc32(body) & 0xFFFFFFFF
    return body + _STRUCT_U32.pack(rec_crc)


def encode_record(recipe: dict) -> bytes:
    r, packed_grid = _validate_recipe_with_grid_bytes(recipe, clone_lists=False)
    return _encode_validated_recipe(r, packed_grid)


def _decode_record_fast(mv: memoryview) -> dict:
    stored_crc, = _STRUCT_U32.unpack_from(mv, REC_SIZE - 4)
    calc_crc = zlib.crc32(mv[: REC_SIZE - 4]) & 0xFFFFFFFF
    if stored_crc != calc_crc:
        raise ValueError(f"record CRC32 mismatch: stored={stored_crc:#010x} calc={calc_crc:#010x}")
    id_raw, name_raw, rev, has_grid, _pad, _u108 = _STRUCT_REC_HDR.unpack_from(mv, 0)
    look_id = id_raw.split(b"\0", 1)[0].decode("utf-8")
    name = name_raw.split(b"\0", 1)[0].decode("utf-8")
    mat = list(_STRUCT_9H.unpack_from(mv, 112))
    coef = list(_STRUCT_8H.unpack_from(mv, 132))
    gamma = list(_STRUCT_96I.unpack_from(mv, 148))
    grid = list(_STRUCT_405I.unpack_from(mv, 532))
    grid_bytes = mv[532:2152].tobytes()
    if grid_bytes.isascii() and grid_bytes[3::4] == _ZERO_405B:
        look_id_s = look_id.strip()
        name_s = name.strip()
        if (
            _CTRL_CHAR_RE.search(look_id_s) is None
            and _CTRL_CHAR_RE.search(name_s) is None
            and 1 <= (len(look_id_s) if look_id_s.isascii() else len(look_id_s.encode("utf-8"))) <= 31
            and 1 <= (len(name_s) if name_s.isascii() else len(name_s.encode("utf-8"))) <= 63
            and 1 <= rev <= 0xFFFFFFFF
            and all(-4096 <= x <= 4096 for x in mat)
            and all(-256 <= coef[i] <= 255 for i in range(4))
            and all(0 <= coef[i] <= 255 for i in range(4, 8))
        ):
            prev = 0
            mono_ok = True
            for v in gamma:
                if not (prev <= v <= 1023):
                    mono_ok = False
                    break
                prev = v
            if mono_ok:
                return {
                    "schema": SCHEMA,
                    "id": look_id_s,
                    "name": name_s,
                    "revision": rev,
                    "matrix": mat,
                    "coef": coef,
                    "gamma96": gamma,
                    "grid_enabled": bool(has_grid),
                    "grid405": grid,
                }
    return validate_recipe(
        {
            "schema": SCHEMA,
            "id": look_id,
            "name": name,
            "revision": rev,
            "grid_enabled": bool(has_grid),
            "matrix": mat,
            "coef": coef,
            "gamma96": gamma,
            "grid405": grid,
        }
    )


def decode_record(rec: bytes) -> dict:
    if len(rec) != REC_SIZE:
        raise ValueError(f"record size {len(rec)} != {REC_SIZE}")
    return _decode_record_fast(rec if isinstance(rec, memoryview) else memoryview(rec))


def pack_bundle(recipes: list[dict]) -> bytes:
    if not (MIN_SLOTS <= len(recipes) <= MAX_SLOTS):
        raise ValueError(f"bundle must contain {MIN_SLOTS}..{MAX_SLOTS} looks (got {len(recipes)})")
    seen_ids: set[str] = set()
    parts = [_STRUCT_BUNDLE_HDR.pack(BUNDLE_MAGIC, BUNDLE_VERSION, len(recipes), REC_SIZE)]
    for idx, rec in enumerate(recipes, 1):
        norm, packed_grid = _validate_recipe_with_grid_bytes(rec, clone_lists=False)
        if norm["id"] in seen_ids:
            raise ValueError(f"duplicate look_id {norm['id']!r} at slot {idx}")
        seen_ids.add(norm["id"])
        parts.append(_encode_validated_recipe(norm, packed_grid))
    body = b"".join(parts)
    fcrc = zlib.crc32(body) & 0xFFFFFFFF
    return body + _STRUCT_U32.pack(fcrc)


def _validate_bundle_header_and_fcrc(blob: bytes) -> tuple[int, int, int, memoryview]:
    if len(blob) < HDR_SIZE + REC_SIZE + 4:
        raise ValueError(f"bundle too short: {len(blob)} bytes")
    magic, ver, count, rsz = _STRUCT_BUNDLE_HDR.unpack_from(blob, 0)
    if magic != BUNDLE_MAGIC:
        raise ValueError(f"bad bundle magic: {magic!r}")
    if ver != BUNDLE_VERSION or rsz != REC_SIZE:
        raise ValueError(f"unsupported version={ver} rec_size={rsz}")
    if not (MIN_SLOTS <= count <= MAX_SLOTS):
        raise ValueError(f"slot count {count} outside 1..{MAX_SLOTS}")
    body_len = HDR_SIZE + count * REC_SIZE
    if len(blob) != body_len + 4:
        raise ValueError(f"bundle size mismatch: {len(blob)} != {body_len + 4}")
    mv = memoryview(blob)
    stored_fcrc, = _STRUCT_U32.unpack_from(mv, body_len)
    calc_fcrc = zlib.crc32(mv[:body_len]) & 0xFFFFFFFF
    if stored_fcrc != calc_fcrc:
        raise ValueError(f"file CRC32 mismatch: stored={stored_fcrc:#010x} calc={calc_fcrc:#010x}")
    return ver, count, stored_fcrc, mv


def _load_bundle_slot_cached(path_str: str, slot: int) -> dict:
    p = Path(path_str)
    st = p.stat()
    res_key = (path_str, st.st_dev, st.st_ino)
    resolved = _BUNDLE_RESOLVED_CACHE.get(res_key)
    if resolved is None:
        resolved = str(p.resolve())
        if len(_BUNDLE_RESOLVED_CACHE) >= _BUNDLE_CACHE_MAX:
            _BUNDLE_RESOLVED_CACHE.pop(next(iter(_BUNDLE_RESOLVED_CACHE)), None)
        _BUNDLE_RESOLVED_CACHE[res_key] = resolved
    key = (resolved, st.st_mtime_ns, st.st_size)
    entry = _BUNDLE_SLOT_CACHE.get(key)
    if entry is not None:
        _BUNDLE_SLOT_CACHE[key] = _BUNDLE_SLOT_CACHE.pop(key)
        blob, count, slots = entry
    else:
        prev_key = _BUNDLE_CACHE_PATH_KEY.pop(resolved, None)
        if prev_key is not None:
            _BUNDLE_SLOT_CACHE.pop(prev_key, None)
        blob = p.read_bytes()
        if len(blob) != st.st_size:
            st2 = p.stat()
            key = (resolved, st2.st_mtime_ns, len(blob))
        _ver, count, _fcrc, mv = _validate_bundle_header_and_fcrc(blob)
        seen_ids: set[str] = set()
        for i in range(count):
            off = HDR_SIZE + i * REC_SIZE
            stored_rcrc, = _STRUCT_U32.unpack_from(mv, off + REC_SIZE - 4)
            calc_rcrc = zlib.crc32(mv[off : off + REC_SIZE - 4]) & 0xFFFFFFFF
            if stored_rcrc != calc_rcrc:
                raise ValueError(f"record CRC32 mismatch: stored={stored_rcrc:#010x} calc={calc_rcrc:#010x}")
            nul = blob.find(0, off, off + 32)
            raw_id = blob[off : (off + 32 if nul == -1 else nul)]
            look_id = raw_id.decode("utf-8").strip()
            if _CTRL_CHAR_RE.search(look_id) is not None:
                raise ValueError("id and name must not contain ASCII control characters")
            id_len = len(look_id) if look_id.isascii() else len(look_id.encode("utf-8"))
            if not (1 <= id_len <= 31):
                raise ValueError(f"id {look_id!r} must be 1..31 UTF-8 bytes")
            if look_id in seen_ids:
                raise ValueError(f"duplicate look_id {look_id!r}")
            seen_ids.add(look_id)
        slots = [None] * count
        if len(_BUNDLE_SLOT_CACHE) >= _BUNDLE_CACHE_MAX:
            oldest_key = next(iter(_BUNDLE_SLOT_CACHE))
            _BUNDLE_SLOT_CACHE.pop(oldest_key, None)
            if _BUNDLE_CACHE_PATH_KEY.get(oldest_key[0]) == oldest_key:
                _BUNDLE_CACHE_PATH_KEY.pop(oldest_key[0], None)
        _BUNDLE_SLOT_CACHE[key] = (blob, count, slots)
        _BUNDLE_CACHE_PATH_KEY[resolved] = key

    if not (1 <= slot <= count):
        raise ValueError(f"slot {slot} out of 1..{count} in {path_str}")
    idx = slot - 1
    rec = slots[idx]
    if rec is None:
        rec_off = HDR_SIZE + idx * REC_SIZE
        rec = _decode_record_fast(memoryview(blob)[rec_off : rec_off + REC_SIZE])
        slots[idx] = rec
    return {
        "schema": SCHEMA,
        "id": rec["id"],
        "name": rec["name"],
        "revision": rec["revision"],
        "matrix": rec["matrix"].copy(),
        "coef": rec["coef"].copy(),
        "gamma96": rec["gamma96"].copy(),
        "grid_enabled": rec["grid_enabled"],
        "grid405": rec["grid405"].copy(),
    }


def inspect_bundle(blob: bytes) -> dict:
    ver, count, stored_fcrc, mv = _validate_bundle_header_and_fcrc(blob)
    looks: list[dict] = []
    seen_ids: set[str] = set()
    for i in range(count):
        rec = _decode_record_fast(mv[HDR_SIZE + i * REC_SIZE : HDR_SIZE + (i + 1) * REC_SIZE])
        if rec["id"] in seen_ids:
            raise ValueError(f"duplicate look_id {rec['id']!r}")
        seen_ids.add(rec["id"])
        looks.append(rec)
    return {"version": ver, "count": count, "file_crc32": stored_fcrc, "looks": looks}


# ---- Pure-Python 3D .cube LUT parser & BIONZ X 4-pipeline fitter ----

def _solve_3x3(A: list[list[float]], b: list[float]) -> list[float]:
    """Gaussian elimination with partial pivoting for 3x3 linear system."""
    m = [A[r][:] + [b[r]] for r in range(3)]
    for col in range(3):
        piv = max(range(col, 3), key=lambda r: abs(m[r][col]))
        m[col], m[piv] = m[piv], m[col]
        if abs(m[col][col]) < 1e-12:
            return [1.0 if i == col else 0.0 for i in range(3)]
        inv = 1.0 / m[col][col]
        for j in range(col, 4):
            m[col][j] *= inv
        for r in range(3):
            if r == col:
                continue
            f = m[r][col]
            for j in range(col, 4):
                m[r][j] -= f * m[col][j]
    return [m[r][3] for r in range(3)]


def parse_cube(text: str) -> tuple[int, list[float], list[float], list[tuple[float, float, float]]]:
    size = 0
    dmin = [0.0, 0.0, 0.0]
    dmax = [1.0, 1.0, 1.0]
    title = None
    entries: list[tuple[float, float, float]] = []
    for raw in text.splitlines():
        line = raw.split("#", 1)[0].strip()
        if not line:
            continue
        toks = line.split()
        head = toks[0].upper()
        if head == "TITLE":
            title = line[5:].strip().strip('"')
            continue
        if head == "LUT_3D_SIZE":
            size = int(toks[1])
            continue
        if head == "LUT_1D_SIZE":
            raise ValueError("1D .cube LUTs are not supported; please export a 3D .cube LUT")
        if head == "DOMAIN_MIN" and len(toks) == 4:
            dmin = [float(toks[1]), float(toks[2]), float(toks[3])]
            continue
        if head == "DOMAIN_MAX" and len(toks) == 4:
            dmax = [float(toks[1]), float(toks[2]), float(toks[3])]
            continue
        if len(toks) == 3:
            try:
                entries.append((float(toks[0]), float(toks[1]), float(toks[2])))
                continue
            except ValueError:
                pass
    if size < 2:
        raise ValueError("Missing or invalid LUT_3D_SIZE in .cube file")
    if len(entries) != size * size * size:
        raise ValueError(f".cube entry count {len(entries)} != {size}^3 ({size**3})")
    return size, dmin, dmax, entries


def _eval_cube(
    size: int,
    dmin: list[float],
    dmax: list[float],
    entries: list[tuple[float, float, float]],
    r: float,
    g: float,
    b: float,
) -> tuple[float, float, float]:
    s1 = size - 1
    s2 = size - 2
    d0 = dmin[0]
    sp0 = (dmax[0] - d0) if abs(dmax[0] - d0) > 1e-9 else 1.0
    tr = (r - d0) / sp0
    fr = (0.0 if tr < 0.0 else (1.0 if tr > 1.0 else tr)) * s1
    d1 = dmin[1]
    sp1 = (dmax[1] - d1) if abs(dmax[1] - d1) > 1e-9 else 1.0
    tg = (g - d1) / sp1
    fg = (0.0 if tg < 0.0 else (1.0 if tg > 1.0 else tg)) * s1
    d2 = dmin[2]
    sp2 = (dmax[2] - d2) if abs(dmax[2] - d2) > 1e-9 else 1.0
    tb = (b - d2) / sp2
    fb = (0.0 if tb < 0.0 else (1.0 if tb > 1.0 else tb)) * s1

    ir = int(fr)
    r0 = ir if ir < s2 else s2
    dr = fr - r0
    if dr == 1.0:
        r0 += 1
        dr = 0.0
    ig = int(fg)
    g0 = ig if ig < s2 else s2
    dg = fg - g0
    if dg == 1.0:
        g0 += 1
        dg = 0.0
    ib = int(fb)
    b0 = ib if ib < s2 else s2
    db = fb - b0
    if db == 1.0:
        b0 += 1
        db = 0.0

    # .cube standard order: R fastest, then G, then B slowest.
    base = (b0 * size + g0) * size + r0
    if db == 0.0:
        if dg == 0.0:
            p0 = entries[base]
            if dr == 0.0:
                v0, v1, v2 = p0[0] + 0.0, p0[1] + 0.0, p0[2] + 0.0
            else:
                p1 = entries[base + 1]
                omr = 1.0 - dr
                v0 = p0[0] * omr + p1[0] * dr
                v1 = p0[1] * omr + p1[1] * dr
                v2 = p0[2] * omr + p1[2] * dr
        elif dr == 0.0:
            p00 = entries[base]
            p10 = entries[base + size]
            omg = 1.0 - dg
            v0 = p00[0] * omg + p10[0] * dg
            v1 = p00[1] * omg + p10[1] * dg
            v2 = p00[2] * omg + p10[2] * dg
        else:
            p00 = entries[base]
            p01 = entries[base + 1]
            p10 = entries[base + size]
            p11 = entries[base + size + 1]
            omr = 1.0 - dr
            omg = 1.0 - dg
            v0 = (p00[0] * omr + p01[0] * dr) * omg + (p10[0] * omr + p11[0] * dr) * dg
            v1 = (p00[1] * omr + p01[1] * dr) * omg + (p10[1] * omr + p11[1] * dr) * dg
            v2 = (p00[2] * omr + p01[2] * dr) * omg + (p10[2] * omr + p11[2] * dr) * dg
        return (
            0.0 if v0 < 0.0 else (1.0 if v0 > 1.0 else v0),
            0.0 if v1 < 0.0 else (1.0 if v1 > 1.0 else v1),
            0.0 if v2 < 0.0 else (1.0 if v2 > 1.0 else v2),
        )

    b_step = size * size
    if dg == 0.0:
        if dr == 0.0:
            p0 = entries[base]
            p1 = entries[base + b_step]
            omb = 1.0 - db
            v0 = p0[0] * omb + p1[0] * db
            v1 = p0[1] * omb + p1[1] * db
            v2 = p0[2] * omb + p1[2] * db
        else:
            p00 = entries[base]
            p01 = entries[base + 1]
            p10 = entries[base + b_step]
            p11 = entries[base + b_step + 1]
            omr = 1.0 - dr
            omb = 1.0 - db
            v0 = (p00[0] * omr + p01[0] * dr) * omb + (p10[0] * omr + p11[0] * dr) * db
            v1 = (p00[1] * omr + p01[1] * dr) * omb + (p10[1] * omr + p11[1] * dr) * db
            v2 = (p00[2] * omr + p01[2] * dr) * omb + (p10[2] * omr + p11[2] * dr) * db
        return (
            0.0 if v0 < 0.0 else (1.0 if v0 > 1.0 else v0),
            0.0 if v1 < 0.0 else (1.0 if v1 > 1.0 else v1),
            0.0 if v2 < 0.0 else (1.0 if v2 > 1.0 else v2),
        )

    if dr == 0.0:
        p00 = entries[base]
        p10 = entries[base + size]
        p01 = entries[base + b_step]
        p11 = entries[base + b_step + size]
        omg = 1.0 - dg
        omb = 1.0 - db
        v0 = (p00[0] * omg + p10[0] * dg) * omb + (p01[0] * omg + p11[0] * dg) * db
        v1 = (p00[1] * omg + p10[1] * dg) * omb + (p01[1] * omg + p11[1] * dg) * db
        v2 = (p00[2] * omg + p10[2] * dg) * omb + (p01[2] * omg + p11[2] * dg) * db
        return (
            0.0 if v0 < 0.0 else (1.0 if v0 > 1.0 else v0),
            0.0 if v1 < 0.0 else (1.0 if v1 > 1.0 else v1),
            0.0 if v2 < 0.0 else (1.0 if v2 > 1.0 else v2),
        )

    p000 = entries[base]
    p100 = entries[base + 1]
    p010 = entries[base + size]
    p110 = entries[base + size + 1]
    p001 = entries[base + b_step]
    p101 = entries[base + b_step + 1]
    p011 = entries[base + b_step + size]
    p111 = entries[base + b_step + size + 1]
    omr = 1.0 - dr
    out = [0.0, 0.0, 0.0]
    for c_idx in range(3):
        c00 = p000[c_idx] * omr + p100[c_idx] * dr
        c10 = p010[c_idx] * omr + p110[c_idx] * dr
        c01 = p001[c_idx] * omr + p101[c_idx] * dr
        c11 = p011[c_idx] * omr + p111[c_idx] * dr
        c0 = c00 * (1.0 - dg) + c10 * dg
        c1 = c01 * (1.0 - dg) + c11 * dg
        out[c_idx] = _clamp_float(c0 * (1.0 - db) + c1 * db, 0.0, 1.0)
    return out[0], out[1], out[2]


def _srgb_to_ycbcr(r: float, g: float, b: float) -> tuple[float, float, float]:
    y = 0.299 * r + 0.587 * g + 0.114 * b
    cb = -0.168736 * r - 0.331264 * g + 0.5 * b
    cr = 0.5 * r - 0.418688 * g - 0.081312 * b
    return y, cb, cr


def _ycbcr_to_srgb(y: float, cb: float, cr: float) -> tuple[float, float, float]:
    r = _clamp_float(y + 1.402 * cr, 0.0, 1.0)
    g = _clamp_float(y - 0.344136 * cb - 0.714136 * cr, 0.0, 1.0)
    b = _clamp_float(y + 1.772 * cb, 0.0, 1.0)
    return r, g, b


def convert_cube_to_recipe(cube_path: Path, look_id: str | None = None, name: str | None = None) -> dict:
    size, dmin, dmax, entries = parse_cube(cube_path.read_text(encoding="utf-8", errors="replace"))
    stem = cube_path.stem
    if not look_id:
        slug = re.sub(r"[^a-zA-Z0-9_-]+", "-", stem).strip("-").lower() or "cube-look"
        look_id = slug[:31]
    if not name:
        name = stem[:31]

    lattice64, xtx_factors, ycbcr_unique_rgbs, ycbcr_slot_uidx = _get_cube_fit_tables()
    eval_pt = (
        _make_bound_cube_evaluator(size, dmin, dmax, entries)
        if _eval_cube is _ORIG_EVAL_CUBE
        else (lambda r_v, g_v, b_v: _eval_cube(size, dmin, dmax, entries, r_v, g_v, b_v))
    )

    # 1. Fit monotonic 96-point neutral tone curve anchored to STOCK_GAMMA96
    gamma96: list[int] = []
    prev = 0
    eval_memo: dict[tuple[float, float, float], tuple[float, float, float]] = {}
    gamma_raw_memo: dict[int, int] = {}
    for s_val in STOCK_GAMMA96:
        raw_g = gamma_raw_memo.get(s_val)
        if raw_g is None:
            t = s_val / 1023.0
            ro, go, bo = eval_pt(t, t, t)
            eval_memo[(t, t, t)] = (ro, go, bo)
            luma = 0.2126 * ro + 0.7152 * go + 0.0722 * bo
            raw_g = int(round(luma * 1023.0))
            gamma_raw_memo[s_val] = raw_g
        g_int = prev if raw_g < prev else (1023 if raw_g > 1023 else raw_g)
        gamma96.append(g_int)
        prev = g_int

    # 2. Fit 3x3 color matrix over 4x4x4 interior RGB lattice (least-squares with mild ridge)
    xty00 = xty01 = xty02 = 0.0
    xty10 = xty11 = xty12 = 0.0
    xty20 = xty21 = xty22 = 0.0
    for r, g, b, luma_in, is_diag in lattice64:
        ro, go, bo = eval_pt(r, g, b)
        # Remove neutral tone curve shift so matrix captures color/saturation transfer
        if is_diag:
            rn, gn, bn = ro, go, bo
        else:
            rn, gn, bn = eval_pt(luma_in, luma_in, luma_in)
        luma_n = 0.2126 * rn + 0.7152 * gn + 0.0722 * bn
        scale = (luma_in / luma_n) if luma_n > 1e-4 else 1.0
        tr_v = ro * scale
        tr = 0.0 if tr_v < 0.0 else (1.0 if tr_v > 1.0 else tr_v)
        tg_v = go * scale
        tg = 0.0 if tg_v < 0.0 else (1.0 if tg_v > 1.0 else tg_v)
        tb_v = bo * scale
        tb = 0.0 if tb_v < 0.0 else (1.0 if tb_v > 1.0 else tb_v)
        xty00 += r * tr
        xty01 += g * tr
        xty02 += b * tr
        xty10 += r * tg
        xty11 += g * tg
        xty12 += b * tg
        xty20 += r * tb
        xty21 += g * tb
        xty22 += b * tb

    piv0, inv0, f01, f02, piv1, inv1, f10, f12, piv2, inv2, f20, f21 = xtx_factors
    matrix: list[int] = []
    for b0, b1, b2 in ((xty00, xty01, xty02), (xty10, xty11, xty12), (xty20, xty21, xty22)):
        rhs = [b0, b1, b2]
        rhs[0], rhs[piv0] = rhs[piv0], rhs[0]
        rhs[0] *= inv0
        rhs[1] -= f01 * rhs[0]
        rhs[2] -= f02 * rhs[0]
        rhs[1], rhs[piv1] = rhs[piv1], rhs[1]
        rhs[1] *= inv1
        rhs[0] -= f10 * rhs[1]
        rhs[2] -= f12 * rhs[1]
        rhs[2], rhs[piv2] = rhs[piv2], rhs[2]
        rhs[2] *= inv2
        rhs[0] -= f20 * rhs[2]
        rhs[1] -= f21 * rhs[2]
        rsum = sum(rhs)
        norm_scale = 1024.0 / rsum if abs(rsum) > 1e-3 else 1024.0
        for v in rhs:
            iv = int(round(v * norm_scale))
            matrix.append(-4096 if iv < -4096 else (4096 if iv > 4096 else iv))

    # 3. Neutral Sony chroma coefficients (matrix + 3D grid represent hue/saturation shifts)
    coef = [0, 0, 0, 0, 128, 128, 128, 128]

    # 4. Fit 5x9x9 Y/Cb/Cr residual color grid (405 entries, 373 unique clamped RGB triples)
    m0, m1, m2, m3, m4, m5, m6, m7, m8 = matrix
    unique_words: list[int] = []
    has_nonzero_grid = False
    for rgb_in in ycbcr_unique_rgbs:
        r_in, g_in, b_in = rgb_in
        rgb_out = eval_memo.get(rgb_in)
        if rgb_out is None:
            ro, go, bo = eval_pt(r_in, g_in, b_in)
        else:
            ro, go, bo = rgb_out
        pr = (m0 * r_in + m1 * g_in + m2 * b_in) / 1024.0
        pm_r = 0.0 if pr < 0.0 else (1.0 if pr > 1.0 else pr)
        pg = (m3 * r_in + m4 * g_in + m5 * b_in) / 1024.0
        pm_g = 0.0 if pg < 0.0 else (1.0 if pg > 1.0 else pg)
        pb = (m6 * r_in + m7 * g_in + m8 * b_in) / 1024.0
        pm_b = 0.0 if pb < 0.0 else (1.0 if pb > 1.0 else pb)
        y_tgt = 0.299 * ro + 0.587 * go + 0.114 * bo
        cb_tgt = -0.168736 * ro - 0.331264 * go + 0.5 * bo
        cr_tgt = 0.5 * ro - 0.418688 * go - 0.081312 * bo
        y_mat = 0.299 * pm_r + 0.587 * pm_g + 0.114 * pm_b
        cb_mat = -0.168736 * pm_r - 0.331264 * pm_g + 0.5 * pm_b
        cr_mat = 0.5 * pm_r - 0.418688 * pm_g - 0.081312 * pm_b
        dy = int(round((y_tgt - y_mat) * 64.0))
        dy = -63 if dy < -63 else (63 if dy > 63 else dy)
        dcb = int(round((cb_tgt - cb_mat) * 127.0))
        dcb = -63 if dcb < -63 else (63 if dcb > 63 else dcb)
        dcr = int(round((cr_tgt - cr_mat) * 127.0))
        dcr = -63 if dcr < -63 else (63 if dcr > 63 else dcr)
        word = ((dcr & 0x7F) << 16) | ((dcb & 0x7F) << 8) | (dy & 0x7F)
        if word != 0:
            has_nonzero_grid = True
        unique_words.append(word)
    grid405 = [unique_words[i] for i in ycbcr_slot_uidx]

    return validate_recipe(
        {
            "schema": SCHEMA,
            "id": look_id,
            "name": name,
            "revision": 1,
            "matrix": matrix,
            "coef": coef,
            "gamma96": gamma96,
            "grid_enabled": has_nonzero_grid,
            "grid405": grid405,
        }
    )


_ORIG_EVAL_CUBE = _eval_cube


def _make_bound_cube_evaluator(
    size: int,
    dmin: list[float],
    dmax: list[float],
    entries: list[tuple[float, float, float]],
):
    s1 = size - 1
    s2 = size - 2
    b_step = size * size
    s_plus_1 = size + 1
    bs_plus_1 = b_step + 1
    bs_plus_s = b_step + size
    bs_plus_s1 = b_step + size + 1
    d0, d1, d2 = dmin[0], dmin[1], dmin[2]
    sp0 = (dmax[0] - d0) if abs(dmax[0] - d0) > 1e-9 else 1.0
    sp1 = (dmax[1] - d1) if abs(dmax[1] - d1) > 1e-9 else 1.0
    sp2 = (dmax[2] - d2) if abs(dmax[2] - d2) > 1e-9 else 1.0
    unit_domain = d0 == 0.0 and d1 == 0.0 and d2 == 0.0 and sp0 == 1.0 and sp1 == 1.0 and sp2 == 1.0

    def _eval_bound(r: float, g: float, b: float) -> tuple[float, float, float]:
        if unit_domain:
            fr = (0.0 if r < 0.0 else (1.0 if r > 1.0 else r)) * s1
            fg = (0.0 if g < 0.0 else (1.0 if g > 1.0 else g)) * s1
            fb = (0.0 if b < 0.0 else (1.0 if b > 1.0 else b)) * s1
        else:
            tr = (r - d0) / sp0
            fr = (0.0 if tr < 0.0 else (1.0 if tr > 1.0 else tr)) * s1
            tg = (g - d1) / sp1
            fg = (0.0 if tg < 0.0 else (1.0 if tg > 1.0 else tg)) * s1
            tb = (b - d2) / sp2
            fb = (0.0 if tb < 0.0 else (1.0 if tb > 1.0 else tb)) * s1

        ir = int(fr)
        r0 = ir if ir < s2 else s2
        dr = fr - r0
        if dr == 1.0:
            r0 += 1
            dr = 0.0
        ig = int(fg)
        g0 = ig if ig < s2 else s2
        dg = fg - g0
        if dg == 1.0:
            g0 += 1
            dg = 0.0
        ib = int(fb)
        b0 = ib if ib < s2 else s2
        db = fb - b0
        if db == 1.0:
            b0 += 1
            db = 0.0

        base = (b0 * size + g0) * size + r0
        if db != 0.0 and dg != 0.0 and dr != 0.0:
            p000_0, p000_1, p000_2 = entries[base]
            p100_0, p100_1, p100_2 = entries[base + 1]
            p010_0, p010_1, p010_2 = entries[base + size]
            p110_0, p110_1, p110_2 = entries[base + s_plus_1]
            p001_0, p001_1, p001_2 = entries[base + b_step]
            p101_0, p101_1, p101_2 = entries[base + bs_plus_1]
            p011_0, p011_1, p011_2 = entries[base + bs_plus_s]
            p111_0, p111_1, p111_2 = entries[base + bs_plus_s1]
            omr = 1.0 - dr
            omg = 1.0 - dg
            omb = 1.0 - db
            v0 = ((p000_0 * omr + p100_0 * dr) * omg + (p010_0 * omr + p110_0 * dr) * dg) * omb + (
                (p001_0 * omr + p101_0 * dr) * omg + (p011_0 * omr + p111_0 * dr) * dg
            ) * db
            v1 = ((p000_1 * omr + p100_1 * dr) * omg + (p010_1 * omr + p110_1 * dr) * dg) * omb + (
                (p001_1 * omr + p101_1 * dr) * omg + (p011_1 * omr + p111_1 * dr) * dg
            ) * db
            v2 = ((p000_2 * omr + p100_2 * dr) * omg + (p010_2 * omr + p110_2 * dr) * dg) * omb + (
                (p001_2 * omr + p101_2 * dr) * omg + (p011_2 * omr + p111_2 * dr) * dg
            ) * db
        elif db == 0.0:
            if dg == 0.0:
                p0_0, p0_1, p0_2 = entries[base]
                if dr == 0.0:
                    v0, v1, v2 = p0_0 + 0.0, p0_1 + 0.0, p0_2 + 0.0
                else:
                    p1_0, p1_1, p1_2 = entries[base + 1]
                    omr = 1.0 - dr
                    v0 = p0_0 * omr + p1_0 * dr
                    v1 = p0_1 * omr + p1_1 * dr
                    v2 = p0_2 * omr + p1_2 * dr
            elif dr == 0.0:
                p00_0, p00_1, p00_2 = entries[base]
                p10_0, p10_1, p10_2 = entries[base + size]
                omg = 1.0 - dg
                v0 = p00_0 * omg + p10_0 * dg
                v1 = p00_1 * omg + p10_1 * dg
                v2 = p00_2 * omg + p10_2 * dg
            else:
                p00_0, p00_1, p00_2 = entries[base]
                p01_0, p01_1, p01_2 = entries[base + 1]
                p10_0, p10_1, p10_2 = entries[base + size]
                p11_0, p11_1, p11_2 = entries[base + s_plus_1]
                omr = 1.0 - dr
                omg = 1.0 - dg
                v0 = (p00_0 * omr + p01_0 * dr) * omg + (p10_0 * omr + p11_0 * dr) * dg
                v1 = (p00_1 * omr + p01_1 * dr) * omg + (p10_1 * omr + p11_1 * dr) * dg
                v2 = (p00_2 * omr + p01_2 * dr) * omg + (p10_2 * omr + p11_2 * dr) * dg
        elif dg == 0.0:
            if dr == 0.0:
                p0_0, p0_1, p0_2 = entries[base]
                p1_0, p1_1, p1_2 = entries[base + b_step]
                omb = 1.0 - db
                v0 = p0_0 * omb + p1_0 * db
                v1 = p0_1 * omb + p1_1 * db
                v2 = p0_2 * omb + p1_2 * db
            else:
                p00_0, p00_1, p00_2 = entries[base]
                p01_0, p01_1, p01_2 = entries[base + 1]
                p10_0, p10_1, p10_2 = entries[base + b_step]
                p11_0, p11_1, p11_2 = entries[base + bs_plus_1]
                omr = 1.0 - dr
                omb = 1.0 - db
                v0 = (p00_0 * omr + p01_0 * dr) * omb + (p10_0 * omr + p11_0 * dr) * db
                v1 = (p00_1 * omr + p01_1 * dr) * omb + (p10_1 * omr + p11_1 * dr) * db
                v2 = (p00_2 * omr + p01_2 * dr) * omb + (p10_2 * omr + p11_2 * dr) * db
        else:
            p00_0, p00_1, p00_2 = entries[base]
            p10_0, p10_1, p10_2 = entries[base + size]
            p01_0, p01_1, p01_2 = entries[base + b_step]
            p11_0, p11_1, p11_2 = entries[base + bs_plus_s]
            omg = 1.0 - dg
            omb = 1.0 - db
            v0 = (p00_0 * omg + p10_0 * dg) * omb + (p01_0 * omg + p11_0 * dg) * db
            v1 = (p00_1 * omg + p10_1 * dg) * omb + (p01_1 * omg + p11_1 * dg) * db
            v2 = (p00_2 * omg + p10_2 * dg) * omb + (p01_2 * omg + p11_2 * dg) * db
        return (
            0.0 if v0 < 0.0 else (1.0 if v0 > 1.0 else v0),
            0.0 if v1 < 0.0 else (1.0 if v1 > 1.0 else v1),
            0.0 if v2 < 0.0 else (1.0 if v2 > 1.0 else v2),
        )

    return _eval_bound


_CUBE_FIT_TABLES: tuple[
    tuple[tuple[float, float, float, float, bool], ...],
    tuple[int, float, float, float, int, float, float, float, int, float, float, float],
    tuple[tuple[float, float, float], ...],
    tuple[int, ...],
] | None = None


def _get_cube_fit_tables() -> tuple[
    tuple[tuple[float, float, float, float, bool], ...],
    tuple[int, float, float, float, int, float, float, float, int, float, float, float],
    tuple[tuple[float, float, float], ...],
    tuple[int, ...],
]:
    global _CUBE_FIT_TABLES
    if _CUBE_FIT_TABLES is not None:
        return _CUBE_FIT_TABLES
    pts = (0.15, 0.38, 0.62, 0.85)
    xtx = [[0.0, 0.0, 0.0] for _ in range(3)]
    lattice: list[tuple[float, float, float, float, bool]] = []
    for r in pts:
        for g in pts:
            for b in pts:
                vec = (r, g, b)
                luma_in = 0.2126 * r + 0.7152 * g + 0.0722 * b
                lattice.append((r, g, b, luma_in, r == luma_in and g == luma_in and b == luma_in))
                for i in range(3):
                    for j in range(3):
                        xtx[i][j] += vec[i] * vec[j]
    for i in range(3):
        xtx[i][i] += 1e-3

    m = [xtx[r][:] for r in range(3)]
    pivots: list[int] = []
    invs: list[float] = []
    elims: list[float] = []
    for col in range(3):
        piv = max(range(col, 3), key=lambda r_idx: abs(m[r_idx][col]))
        m[col], m[piv] = m[piv], m[col]
        pivots.append(piv)
        inv = 1.0 / m[col][col]
        invs.append(inv)
        for j in range(col, 3):
            m[col][j] *= inv
        for r_idx in range(3):
            if r_idx == col:
                continue
            f = m[r_idx][col]
            elims.append(f)
            for j in range(col, 3):
                m[r_idx][j] -= f * m[col][j]

    factors = (
        pivots[0], invs[0], elims[0], elims[1],
        pivots[1], invs[1], elims[2], elims[3],
        pivots[2], invs[2], elims[4], elims[5],
    )
    unique_rgbs: list[tuple[float, float, float]] = []
    rgb_to_idx: dict[tuple[float, float, float], int] = {}
    slot_uidx: list[int] = []
    for yi in range(5):
        y_in = yi * 0.25
        for cbi in range(-4, 5):
            cb_in = cbi * 0.10
            for cri in range(-4, 5):
                rgb = _ycbcr_to_srgb(y_in, cb_in, cri * 0.10)
                uidx = rgb_to_idx.get(rgb)
                if uidx is None:
                    uidx = len(unique_rgbs)
                    rgb_to_idx[rgb] = uidx
                    unique_rgbs.append(rgb)
                slot_uidx.append(uidx)
    _CUBE_FIT_TABLES = (tuple(lattice), factors, tuple(unique_rgbs), tuple(slot_uidx))
    return _CUBE_FIT_TABLES


def load_input_spec(spec: str) -> dict:
    # Syntax: <path>[#<1based_slot>][:<CustomName>]
    custom_name = None
    base_spec = spec
    # Split optional :CustomName only after drive letter (e.g. C:\...)
    colon_idx = spec.rfind(":")
    if colon_idx > 1:
        base_spec = spec[:colon_idx]
        custom_name = spec[colon_idx + 1 :].strip()

    if "#" in base_spec:
        path_str, slot_str = base_spec.rsplit("#", 1)
        slot = int(slot_str)
        rec = _load_bundle_slot_cached(path_str, slot)
        if not custom_name:
            return rec
        if "\0" in custom_name:
            raise ValueError("id and name must be strings without embedded NUL")
        if _CTRL_CHAR_RE.search(custom_name) is not None:
            raise ValueError("id and name must not contain ASCII control characters")
        cname_len = len(custom_name) if custom_name.isascii() else len(custom_name.encode("utf-8"))
        if not (1 <= cname_len <= 63):
            raise ValueError(f"name {custom_name!r} must be 1..63 UTF-8 bytes")
        rec["name"] = custom_name
        return rec
    p = Path(base_spec)
    if p.suffix.lower() == ".cube":
        return convert_cube_to_recipe(p, name=custom_name)
    if p.suffix.lower() == ".bin":
        raise ValueError(f"Bundle input {base_spec!r} requires '#<slot>' (e.g. default-18.bin#13)")
    rec = validate_recipe(json.loads(p.read_text(encoding="utf-8")))
    if custom_name:
        rec["name"] = custom_name
        return validate_recipe(rec)
    return rec


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Sony ILCE-7C ZVLOOK01 LUT bundle packer & .cube converter (MIT)")
    sub = ap.add_subparsers(dest="cmd", required=True)

    sp_ins = sub.add_parser("inspect", help="Inspect and strictly validate a ZVLOOK01 .bin bundle")
    sp_ins.add_argument("bundle", type=Path)

    sp_pack = sub.add_parser("pack", help="Pack 1..18 recipes/.cube/bundle#slot into a ZVLOOK01 .bin")
    sp_pack.add_argument("--output", "-o", type=Path, required=True)
    sp_pack.add_argument("inputs", nargs="+")

    sp_cube = sub.add_parser("convert-cube", help="Convert a 3D .cube LUT into a .zvelook JSON recipe")
    sp_cube.add_argument("--input", "-i", type=Path, required=True)
    sp_cube.add_argument("--output", "-o", type=Path, required=True)
    sp_cube.add_argument("--id", default=None)
    sp_cube.add_argument("--name", default=None)

    args = ap.parse_args(argv)
    if args.cmd == "inspect":
        info = inspect_bundle(args.bundle.read_bytes())
        print(f"ZVLOOK01 v{info['version']} count={info['count']} file_crc32={info['file_crc32']:#010x}")
        for idx, lk in enumerate(info["looks"], 1):
            print(f"  {idx:02d}  id={lk['id']:<18s} grid={int(lk['grid_enabled'])} name={lk['name']}")
        return 0

    if args.cmd == "pack":
        recipes = [load_input_spec(s) for s in args.inputs]
        blob = pack_bundle(recipes)
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_bytes(blob)
        fcrc = zlib.crc32(blob[:-4]) & 0xFFFFFFFF
        print(f"Wrote {args.output} ({len(blob)} bytes, count={len(recipes)}, crc32={fcrc:#010x})")
        return 0

    if args.cmd == "convert-cube":
        recipe = convert_cube_to_recipe(args.input, look_id=args.id, name=args.name)
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(recipe, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"Converted {args.input} -> {args.output} (id={recipe['id']}, name={recipe['name']})")
        return 0

    return 2


if __name__ == "__main__":
    raise SystemExit(main())
