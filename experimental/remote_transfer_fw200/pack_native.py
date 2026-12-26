"""Package only NativeT's two entry points and three relocated library literals."""

import struct
import sys
from pathlib import Path

_EHDR_32LE = struct.Struct("<HHIIIIIHHHHHH")
_SHDR_32LE = struct.Struct("<10I")
_SYM_32LE = struct.Struct("<IIIBBH")
_U32_LE = struct.Struct("<I")
_E_TYPE = {0: "ET_NONE", 1: "ET_REL", 2: "ET_EXEC", 3: "ET_DYN", 4: "ET_CORE"}
_E_MACHINE = {
    0: "EM_NONE",
    3: "EM_386",
    8: "EM_MIPS",
    40: "EM_ARM",
    62: "EM_X86_64",
    183: "EM_AARCH64",
    243: "EM_RISCV",
}
_SH_TYPE = {
    0: "SHT_NULL",
    1: "SHT_PROGBITS",
    2: "SHT_SYMTAB",
    3: "SHT_STRTAB",
    4: "SHT_RELA",
    5: "SHT_HASH",
    6: "SHT_DYNAMIC",
    7: "SHT_NOTE",
    8: "SHT_NOBITS",
    9: "SHT_REL",
    10: "SHT_SHLIB",
    11: "SHT_DYNSYM",
    14: "SHT_INIT_ARRAY",
    15: "SHT_FINI_ARRAY",
    16: "SHT_PREINIT_ARRAY",
    17: "SHT_GROUP",
    18: "SHT_SYMTAB_SHNDX",
    0x70000001: "SHT_ARM_EXIDX",
    0x70000003: "SHT_ARM_ATTRIBUTES",
}
_SHN_SPECIAL = {0: "SHN_UNDEF", 0xFFF1: "SHN_ABS", 0xFFF2: "SHN_COMMON"}
_REQUIRED_SYMS = tuple(
    (name, name.encode() + b"\0")
    for name in (
        "native_t_on",
        "native_t_off",
        "__smod_bss",
        "__smod_image",
        "dl_base_disk",
        "view_base_disk",
        "fsys_base_disk",
    )
)


class _ELF32Symbol:
    __slots__ = ("name", "_st_name", "_st_value", "_st_size", "_st_info", "_st_other", "_st_shndx")

    def __init__(self, name, st_name, st_value, st_size, st_info, st_other, st_shndx):
        self.name = name
        self._st_name = st_name
        self._st_value = st_value
        self._st_size = st_size
        self._st_info = st_info
        self._st_other = st_other
        self._st_shndx = _SHN_SPECIAL.get(st_shndx, st_shndx)

    def __getitem__(self, key):
        if key == "st_value":
            return self._st_value
        if key == "st_shndx":
            return self._st_shndx
        return {
            "st_name": self._st_name,
            "st_size": self._st_size,
            "st_info": self._st_info,
            "st_other": self._st_other,
        }[key]


class _ELF32Section:
    __slots__ = ("name", "_buf", "_hdr", "_type", "_off", "_size", "_entsize", "stringtable")

    def __init__(self, name, buf, fields):
        sh_name, sh_type, sh_flags, sh_addr, sh_off, sh_size, sh_link, sh_info, sh_align, sh_ent = (
            fields
        )
        self.name = name
        self._buf = buf
        self._type = sh_type
        self._off = sh_off
        self._size = sh_size
        self._entsize = sh_ent
        self.stringtable = None
        self._hdr = {
            "sh_name": sh_name,
            "sh_type": _SH_TYPE.get(sh_type, sh_type),
            "sh_flags": sh_flags,
            "sh_addr": sh_addr,
            "sh_offset": sh_off,
            "sh_size": sh_size,
            "sh_link": sh_link,
            "sh_info": sh_info,
            "sh_addralign": sh_align,
            "sh_entsize": sh_ent,
        }

    def __getitem__(self, key):
        return self._hdr[key]

    def data(self):
        if self._type == 8:
            return b"\0" * self._size
        return self._buf[self._off : self._off + self._size]

    def get_string(self, offset):
        raw = self.data()
        if offset < 0 or offset >= len(raw):
            return ""
        end = raw.find(b"\0", offset)
        return "" if end < 0 else raw[offset:end].decode("utf-8", "replace")

    def iter_symbols(self):
        raw = self.data()
        strtab = self.stringtable.data() if self.stringtable is not None else b""
        step = self._entsize or 16
        if step < 16:
            return
        limit = (len(raw) // step) * step
        unpack_sym = _SYM_32LE.unpack_from
        for off in range(0, limit, step):
            st_name, st_val, st_size, st_info, st_other, st_shndx = unpack_sym(raw, off)
            if 0 <= st_name < len(strtab):
                end = strtab.find(b"\0", st_name)
                sname = "" if end < 0 else strtab[st_name:end].decode("utf-8", "replace")
            else:
                sname = ""
            yield _ELF32Symbol(sname, st_name, st_val, st_size, st_info, st_other, st_shndx)


class ELFFile:
    elfclass = 32
    little_endian = True

    def __new__(cls, stream):
        if hasattr(stream, "seek"):
            try:
                stream.seek(0)
            except OSError:
                pass
        buf = stream.read()
        if isinstance(buf, (bytearray, memoryview)):
            buf = bytes(buf)
        if not isinstance(buf, bytes) or len(buf) < 52 or buf[:6] != b"\x7fELF\x01\x01":
            return cls._fallback(stream)
        (
            e_type,
            e_machine,
            e_version,
            e_entry,
            e_phoff,
            e_shoff,
            e_flags,
            e_ehsize,
            e_phentsize,
            e_phnum,
            e_shentsize,
            e_shnum,
            e_shstrndx,
        ) = _EHDR_32LE.unpack_from(buf, 16)
        if (
            ((e_shnum or e_shoff or e_shentsize) and e_shentsize != 40)
            or (e_shnum == 0 and e_shoff != 0)
            or e_shstrndx == 0xFFFF
            or (e_shnum and (e_shoff + e_shnum * 40 > len(buf) or e_shstrndx >= e_shnum))
        ):
            return cls._fallback(stream)
        unpack_shdr = _SHDR_32LE.unpack_from
        raw_shdrs = [unpack_shdr(buf, e_shoff + i * 40) for i in range(e_shnum)]
        for fields in raw_shdrs:
            if (fields[2] & 0x800) or (
                fields[1] not in (0, 8) and fields[4] + fields[5] > len(buf)
            ):
                return cls._fallback(stream)
        shstr = b""
        if e_shnum and raw_shdrs[e_shstrndx][1] != 8:
            sh_off, sh_size = raw_shdrs[e_shstrndx][4], raw_shdrs[e_shstrndx][5]
            shstr = buf[sh_off : sh_off + sh_size]
        sections = []
        by_name = {}
        for fields in raw_shdrs:
            noff = fields[0]
            if noff < len(shstr):
                end = shstr.find(b"\0", noff)
                name = "" if end < 0 else shstr[noff:end].decode("utf-8", "replace")
            else:
                name = ""
            sec = _ELF32Section(name, buf, fields)
            sections.append(sec)
            by_name.setdefault(name, sec)
        for sec, fields in zip(sections, raw_shdrs):
            link = fields[6]
            if 0 <= link < e_shnum and (fields[1] in (2, 11) or raw_shdrs[link][1] == 3):
                sec.stringtable = sections[link]
        self = super().__new__(cls)
        self.stream = stream
        self.header = {
            "e_ident": {
                "EI_MAG": list(buf[:4]),
                "EI_CLASS": "ELFCLASS32",
                "EI_DATA": "ELFDATA2LSB",
                "EI_VERSION": "EV_CURRENT" if buf[6] == 1 else buf[6],
                "EI_OSABI": buf[7],
                "EI_ABIVERSION": buf[8],
            },
            "e_type": _E_TYPE.get(e_type, e_type),
            "e_machine": _E_MACHINE.get(e_machine, e_machine),
            "e_version": "EV_CURRENT" if e_version == 1 else e_version,
            "e_entry": e_entry,
            "e_phoff": e_phoff,
            "e_shoff": e_shoff,
            "e_flags": e_flags,
            "e_ehsize": e_ehsize,
            "e_phentsize": e_phentsize,
            "e_phnum": e_phnum,
            "e_shentsize": e_shentsize,
            "e_shnum": e_shnum,
            "e_shstrndx": e_shstrndx,
        }
        self._sections = sections
        self._by_name = by_name
        return self

    @staticmethod
    def _fallback(stream):
        from elftools.elf.elffile import ELFFile as _PyELFFile

        if hasattr(stream, "seek"):
            try:
                stream.seek(0)
            except OSError:
                pass
        return _PyELFFile(stream)

    def __getitem__(self, key):
        return self.header[key]

    def num_sections(self):
        return len(self._sections)

    def get_section(self, n):
        return self._sections[n]

    def iter_sections(self):
        return iter(self._sections)

    def get_section_by_name(self, name):
        return self._by_name.get(name)


BSS = 3584
BASES = {
    0x105A0000: b"libdl-2.11.2.so",
    0x116D0000: b"viewUnified2.so",
    0x12DB0000: b"libInfraFsys.so",
}


def check(valid, message):
    if not valid:
        raise ValueError(message)


def checksum(block):
    h = 2166136261
    for byte in block:
        h = ((h ^ byte) * 16777619) & 0xFFFFFFFF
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
    symtab = elf.get_section_by_name(".symtab")
    strtab_sec = getattr(symtab, "stringtable", None)
    try:
        sym_entsize = symtab["sh_entsize"] if symtab is not None else None
    except (KeyError, TypeError):
        sym_entsize = None
    sym_raw = symtab.data() if sym_entsize == 16 and hasattr(symtab, "data") else None
    str_raw = (
        strtab_sec.data()
        if sym_raw is not None and strtab_sec is not None and hasattr(strtab_sec, "data")
        else None
    )
    if isinstance(sym_raw, memoryview):
        sym_raw = sym_raw.tobytes()
    if isinstance(str_raw, memoryview):
        str_raw = str_raw.tobytes()
    if isinstance(sym_raw, (bytes, bytearray)) and isinstance(str_raw, (bytes, bytearray)):
        sym_limit = (len(sym_raw) // 16) * 16
        hits = []
        pack_u32 = _U32_LE.pack
        unpack_sym = _SYM_32LE.unpack_from
        for sname, needle in _REQUIRED_SYMS:
            spos = str_raw.find(needle)
            while spos != -1:
                if spos <= 0xFFFFFFFF:
                    key4 = pack_u32(spos)
                    off = sym_raw.find(key4, 0, sym_limit)
                    while off != -1:
                        if (off & 15) == 0:
                            _, st_val, _, _, _, st_shndx = unpack_sym(sym_raw, off)
                            if st_shndx != 0:
                                hits.append((off, sname, st_val))
                        off = sym_raw.find(key4, (off & ~15) + 16, sym_limit)
                spos = str_raw.find(needle, spos + len(needle))
        hits.sort()
        symbols = {sname: st_val for _, sname, st_val in hits}
    else:
        symbols = {
            s.name: s["st_value"]
            for s in symtab.iter_symbols()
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
    table = struct.pack("<4sHH", b"RLC1", 3, 3)
    for _, base in refs:
        table += struct.pack("<II24s", base, base + 4096, BASES[base])
    for i, (pos, _) in enumerate(refs):
        table += struct.pack("<I", i << 24 | pos)
    return header + code + table + struct.pack("<I", checksum(table))


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("Usage: pack_native.py rt.elf NativeT.mod")
    with Path(sys.argv[1]).open("rb") as src:
        blob = pack(ELFFile(src))
    Path(sys.argv[2]).write_bytes(blob)
