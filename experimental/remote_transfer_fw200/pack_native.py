"""Package only NativeT's two entry points and three relocated library literals."""

import struct
import sys
from pathlib import Path

from elftools.elf.elffile import ELFFile

BSS = 3584
BASES = {
    0x105A0000: b"libdl-2.11.2.so",
    0x116D0000: b"viewUnified2.so",
    0x12DB0000: b"libInfraFsys.so",
}


def check(valid, message):
    if not valid:
        raise ValueError(message)


_CHECKSUM_CACHE = {}
_CHECKSUM_CACHE_MAX = 32
_CHECKSUM_MAX_BYTES = 65536
_RLC1_HEADER = struct.Struct("<4sHH")
_RLC1_ENTRY = struct.Struct("<II24s")
_RLC1_UINT32 = struct.Struct("<I")


def checksum(block):
    cacheable = type(block) is bytes and len(block) <= _CHECKSUM_MAX_BYTES
    if cacheable:
        cached = _CHECKSUM_CACHE.get(block)
        if cached is not None:
            return cached
    h = 2166136261
    for byte in block:
        h = ((h ^ byte) * 16777619) & 0xFFFFFFFF
    if cacheable:
        while len(_CHECKSUM_CACHE) >= _CHECKSUM_CACHE_MAX:
            _CHECKSUM_CACHE.pop(next(iter(_CHECKSUM_CACHE)))
        _CHECKSUM_CACHE[block] = h
    return h


def pack(elf):
    check(
        elf.elfclass == 32
        and elf.little_endian
        and elf["e_machine"] == "EM_ARM"
        and elf["e_type"] == "ET_EXEC",
        "expected ARM executable",
    )
    text = elf.get_section_by_name(".text")
    check(text and text["sh_addr"] == 0, "expected origin zero")
    code = text.data()
    check(0 < len(code) < 32768 and len(code) % 4 == 0, "unexpected module size")
    for sec in elf.iter_sections():
        if sec.name != ".text" and sec["sh_size"]:
            check(
                not sec["sh_flags"] & 2 and sec["sh_type"] not in ("SHT_REL", "SHT_RELA"),
                f"unexpected loadable section or relocations: {sec.name}",
            )
    symbols = {
        s.name: s["st_value"]
        for s in elf.get_section_by_name(".symtab").iter_symbols()
        if s["st_shndx"] != "SHN_UNDEF"
    }
    on, off = symbols["native_t_on"], symbols["native_t_off"]
    check(len(code) == symbols["__smod_bss"], "unexpected state location")
    check(len(code) + BSS <= 5 * 4096, "must fit in the existing five loader pages")
    check(
        elf["e_entry"] == on
        and on != off
        and all(0 < n < len(code) and n % 2 for n in (on, off)),
        "expected ARM Thumb entry points",
    )
    refs = []
    for i, (x,) in enumerate(struct.iter_unpack("<I", code)):
        for base in BASES:
            if base <= x < base + 4096:
                check(x == base, "unexpected literal in a relocation range")
                refs.append((i * 4, base))
    check(
        len(refs) == 3 and {v for _, v in refs} == BASES.keys(), "expected 3 unique references"
    )
    check(
        symbols["__smod_image"] == 0
        and all(
            (symbols[key + "_disk"], base) in refs
            for key, base in zip(("dl_base", "view_base", "fsys_base"), BASES)
        ),
        "identity literal mismatch",
    )
    # A new copy has RELOC but no AUTO_ON. Only the menu can opt in.
    header = struct.pack(
        "<4sII32s6I",
        b"SMOD",
        2,
        4,
        b"Remote T (USB)",
        len(code),
        checksum(code),
        BSS,
        on,
        off,
        0,
    )
    table_buf = bytearray(116)
    _RLC1_HEADER.pack_into(table_buf, 0, b"RLC1", 3, 3)
    offset = 8
    for _, base in refs:
        _RLC1_ENTRY.pack_into(table_buf, offset, base, base + 4096, BASES[base])
        offset += 32
    for i, (pos, _) in enumerate(refs):
        _RLC1_UINT32.pack_into(table_buf, offset, i << 24 | pos)
        offset += 4
    check(offset == 116, "unexpected relocation table size")
    table = bytes(table_buf)
    return b"".join((header, code, table, _RLC1_UINT32.pack(checksum(table))))


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("Usage: pack_native.py rt.elf NativeT.mod")
    with Path(sys.argv[1]).open("rb") as src:
        blob = pack(ELFFile(src))
    Path(sys.argv[2]).write_bytes(blob)
