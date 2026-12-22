"""Build the optional English UI for the public v1.0 modules, offline.

Source: https://github.com/waisiwei17/sony-a7c-open-plugin
See ../../NOTICE and ../../LICENSE. All output goes to dist/.
"""

import struct
from hashlib import sha256
from pathlib import Path

import labels
from en_studio import translate_studio

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "release/v0.3-sd-boot"
OUT = ROOT / "dist/english-ui-v1"
HEADER = struct.Struct("<4sII32s6I")
# The same stored bytes also supply shorter labels, including the page separator.
SHARED = {
    "AspectCrop": [
        (25310, "遮罩开", "Mask On"),
        (25323, "遮罩关", "Mask Off"),
        (25705, "/", "/"),
    ],
    "LookPicker": [(24192, "关闭", "Off"), (24317, "内存不足", "Low memory")],
    "ShutterSound": [(12619, "关闭", "Off"), (12728, "咔嚓", "Click")],
    "ScreenCal": [(16142, "对比", "A/B")],
}


def original(name):
    if name == "OpenGate32":
        return ROOT / "experimental/open_gate_fw200/en/OpenGate32.mod"
    if name == "SoftSkinMenu":
        return ROOT / "experimental/soft_skin_menu_fw200/SoftSkinMenu.mod"
    return SOURCE / "sd_card_files/mods" / (name + ".mod")


def checksum(payload):
    value = 2166136261
    for b in payload:
        value = (value ^ b) * 16777619 & 0xFFFFFFFF
    return value


def bounds(data):
    if len(data) < HEADER.size:
        raise ValueError("Incomplete SMOD header")
    magic, version, _, _, length, expected, _, _, _, entries = HEADER.unpack_from(data)
    start = HEADER.size + 40 * entries
    end = start + length
    if (
        magic != b"SMOD"
        or version != 2
        or entries > 8
        or not length
        or length % 4
        or end > len(data)
    ):
        raise ValueError("Unexpected SMOD v2 layout")
    if checksum(data[start:end]) != expected:
        raise ValueError("SMOD checksum mismatch")
    return start, end


def apply_fields(name, data, catalog, shared):
    if sha256(data).hexdigest() != catalog.INPUT_SHA256.get(name):
        raise ValueError(f"{name}: expected the v1.0 original")
    start, end = bounds(data)
    result = bytearray(data)
    last = 0
    for pos, width, old, new in catalog.LABELS[name]:
        stop = pos + width
        title = (pos, width) == (12, 32)
        if pos < last or not (title or start <= pos < stop <= end):
            raise ValueError(f"{name}: invalid or overlapping label at {pos}")
        if data[pos:stop] != (old.encode() + b"\0").ljust(width, b"\0"):
            raise ValueError(f"{name}: unexpected text at {pos}")
        # Two count suffixes move in front of the number in English.
        if not new.strip() and not (
            name == "LookPicker" and pos in (23923, 24513) and new == ""
        ):
            raise ValueError(f"{name}: empty label at {pos}")
        parts = new.split("\0")
        if len(parts) > 1 and (name, pos, parts) != (
            "ShutterSound",
            12722,
            ["Click", "Click"],
        ):
            raise ValueError(f"{name}: extra terminator at {pos}")
        if not all(p.isprintable() for p in parts):
            raise ValueError(f"{name}: invalid label at {pos}")
        value = new.encode() + b"\0"
        if len(value) > width:
            raise ValueError(f"{name}: text too long at {pos}")
        result[pos:stop] = value.ljust(width, b"\0")
        last = stop
    for pos, old, new in shared.get(name, ()):
        if not data.startswith(old.encode() + b"\0", pos) or not result.startswith(
            new.encode() + b"\0", pos
        ):
            raise ValueError(f"{name}: shared label mismatch at {pos}")
    struct.pack_into("<I", result, 48, checksum(result[start:end]))
    if len(result) != len(data) or bounds(result) != (start, end):
        raise ValueError(f"{name}: inconsistent output")
    return bytes(result)


def build():
    files = {}
    for name, rows in labels.LABELS.items():
        if any(not new.isascii() for _, _, _, new in rows):
            raise ValueError(f"{name}: expected an ASCII label")
        data = apply_fields(name, original(name).read_bytes(), labels, SHARED)
        subdir = "optional/mods" if name in {"OpenGate32", "SoftSkinMenu"} else "mods"
        files[f"{subdir}/{name}.mod"] = data
    files["a7c_sound_studio.html"] = translate_studio(
        (SOURCE / "a7c_sound_studio.html").read_bytes()
    )
    files["optional/README_OpenGate32.md"] = (
        ROOT / "experimental/open_gate_fw200/README.md"
    ).read_bytes()
    files["optional/README_SoftSkinMenu.md"] = (
        ROOT / "experimental/soft_skin_menu_fw200/README.md"
    ).read_bytes()
    files["README.md"] = Path(__file__).with_name("README.md").read_bytes()
    for item in ("LICENSE", "NOTICE", "THIRD_PARTY_NOTICES.md"):
        files[item] = (ROOT / item).read_bytes()
    files["upstream/MANIFEST.sha256"] = (SOURCE / "MANIFEST.sha256").read_bytes()
    files["SHA256SUMS.txt"] = "".join(
        f"{sha256(files[n]).hexdigest()}  {n}\n" for n in sorted(files)
    ).encode()
    return files


def main():
    for name, data in build().items():
        path = OUT / name
        path.parent.mkdir(exist_ok=True, parents=True)
        path.write_bytes(data)
        if path.read_bytes() != data:
            raise OSError(f"Could not verify {name}")
        print(path.relative_to(ROOT))


if __name__ == "__main__":
    main()
