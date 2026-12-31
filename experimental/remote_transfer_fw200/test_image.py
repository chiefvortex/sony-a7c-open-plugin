"""Run ARM teardown and in-memory preference checks via build.sh --test."""

import hashlib
import struct
import sys
from pathlib import Path

from elftools.elf.elffile import ELFFile
from unicorn import UC_ARCH_ARM, UC_HOOK_CODE, UC_HOOK_MEM_WRITE, UC_MODE_THUMB, Uc
from unicorn.arm_const import (
    UC_ARM_REG_LR,
    UC_ARM_REG_PC,
    UC_ARM_REG_R0,
    UC_ARM_REG_R1,
    UC_ARM_REG_R2,
    UC_ARM_REG_R3,
    UC_ARM_REG_SP,
)

HERE = Path(__file__).resolve().parent
OFF = "907e526c0c12eec9da272fca86107d06523558754073e22a2a95ef2ecf8ce369"
CODE, CARD, BUFFER, READ, STOP = 0x200000, 0x300000, 0x301000, 0x302000, 0x303000


def check(ok, message):
    if not ok:
        raise AssertionError(message)


def check_teardown(code, symbols):
    # Start with validated ARM32 bindings. No firmware, USB device or SD I/O.
    remote, ptp = 0x10000000, 0x12000000
    state = (CODE + len(code) + 7) & ~7
    cpu = Uc(UC_ARCH_ARM, UC_MODE_THUMB)
    cpu.mem_map(CODE, 0x5000)
    cpu.mem_write(CODE, bytes(code))
    cpu.mem_map(CARD, 0x10000)
    cpu.mem_map(remote, 0x880000)
    cpu.mem_map(ptp, 0x50000)
    cpu.mem_write(state, struct.pack("<I", 1))  # enabled
    bindings = struct.pack("<3I", 1, remote, ptp)
    cpu.mem_write(state + 64, bindings)  # library, remote, ptp
    actions = (
        (0x823878, "usb_start", 0x676C45),
        (0x823538, "usb_enter", 0x6766F5),
        (0x823548, "usb_exit", 0x67739D),
        (0x8230F8, "usb_stop", 0x6775ED),
    )
    stock_calls = {name: 0 for _, name, _ in actions}

    def count_stock(uc, address, size, name):
        stock_calls[name] += 1

    for slot, name, stock in actions:
        cpu.mem_write(remote + slot, struct.pack("<I", CODE + symbols[name]))
        cpu.mem_write(remote + stock - 1, b"\x70\x47")  # bx lr
        target = remote + stock - 1
        cpu.hook_add(UC_HOOK_CODE, count_stock, name, begin=target, end=target)

    def call(name, *args):
        for reg, arg in zip((UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3), args):
            cpu.reg_write(reg, arg)
        cpu.reg_write(UC_ARM_REG_SP, CARD + 0xF000)
        cpu.reg_write(UC_ARM_REG_LR, STOP | 1)
        cpu.emu_start(CODE + symbols[name], STOP, count=100_000)
        check(cpu.reg_read(UC_ARM_REG_PC) == STOP, name)

    # USB started but no host session yet. A dlclose here would hit unmapped libdl.
    stored_ones = set()

    def watch(uc, access, address, size, value, _):
        if size == 4 and value == 1:
            stored_ones.add(address)

    hook = cpu.hook_add(UC_HOOK_MEM_WRITE, watch, begin=state, end=state + 3583)
    call("usb_start", 0, 0, 0)
    cpu.hook_del(hook)
    # usb_live is the word usb_start leaves at 1 (the publishing lock is released to 0).
    live = [a for a in stored_ones if cpu.mem_read(a, 4) == struct.pack("<I", 1)]
    check(len(live) == 1, "usb_start did not set usb_live")
    check(stock_calls["usb_start"] == 1, "STOCK_SICD not called")
    call("native_t_off", 0)
    check(cpu.mem_read(state, 4) == bytes(4), "OFF still enabled")
    check(cpu.mem_read(state + 64, 12) == bindings, "live USB bindings released")
    for slot, _, stock in actions:
        check(cpu.mem_read(remote + slot, 4) == struct.pack("<I", remote + stock), "action")

    # Dispatch callbacks fetched before OFF. Exercise both retained library bases.
    call("usb_exit", 0, 0, 0)
    check(stock_calls["usb_exit"] == 1, "STOCK_EXIT not called")
    cpu.mem_write(ptp + 0xB6D2, b"\x0c\x20\x70\x47")  # EncodeParams returns 12
    call("response", CARD, BUFFER, 12, CARD + 64)
    check(cpu.reg_read(UC_ARM_REG_R0) == 0, "late PTP response status")
    check(cpu.mem_read(CARD + 64, 4) == struct.pack("<I", 12), "late PTP response")
    call("usb_stop", 0, 0, 0)
    check(stock_calls["usb_stop"] == 1, "STOCK_STOP not called")
    check(cpu.mem_read(live[0], 4) == bytes(4), "usb_live still set after usb_stop")
    print("PASS ARM OFF during USB, action restoration and late Remote/PTP callbacks")


def run(path):
    off = (HERE / "NativeT.mod").read_bytes()
    on = off[:8] + b"\x0c" + off[9:]
    check(hashlib.sha256(off).hexdigest() == OFF and off[8] == 4, "default OFF image")

    with path.open("rb") as stream:
        elf = ELFFile(stream)
        symbols = {s.name: s["st_value"] for s in elf.get_section_by_name(".symtab").iter_symbols()}
        entry = symbols["check_image"]
        code = bytearray(elf.get_section_by_name(".text").data())
    check(code == off[68:-120] and entry & 1 and entry < len(code), "linked Thumb image")

    # Supply unrelated runtime addresses for all three library literals, as the loader does.
    trailer = off[-120:]
    check(struct.unpack_from("<4sHH", trailer) == (b"RLC1", 3, 3), "relocation counts")
    for i, reloc in enumerate(struct.unpack_from("<3I", trailer, 104)):
        pos = reloc & 0xFFFFFF
        original = struct.unpack_from("<I", trailer, 8 + i * 32)[0]
        check(
            reloc >> 24 == i and code[pos : pos + 4] == struct.pack("<I", original), "literal"
        )
        struct.pack_into("<I", code, pos, 0x50000000 + i * 0x01000000)

    check_teardown(code, symbols)

    def accepts(image, expected_flag):
        cpu = Uc(UC_ARCH_ARM, UC_MODE_THUMB)
        cpu.mem_map(CODE, 0x5000)
        cpu.mem_write(CODE, bytes(code))
        cpu.mem_map(CARD, 0x10000)
        cpu.mem_write(CARD + 5 * 4, struct.pack("<I", READ | 1))  # Card.read on ARM32
        cpu.mem_write(READ, b"\x70\x47")  # bx lr
        cursor = 0

        def read(uc, address, size, _):
            nonlocal cursor
            dst, count = uc.reg_read(UC_ARM_REG_R1), uc.reg_read(UC_ARM_REG_R2)
            check(dst == BUFFER and 0 < count <= 1024, "read buffer")
            data = image[cursor : cursor + count]
            if data:
                uc.mem_write(dst, data)
            cursor += len(data)
            uc.reg_write(UC_ARM_REG_R0, len(data))

        cpu.hook_add(UC_HOOK_CODE, read, begin=READ, end=READ)
        for reg, value in (
            (UC_ARM_REG_R0, CARD),
            (UC_ARM_REG_R1, 1),
            (UC_ARM_REG_R2, BUFFER),
            (UC_ARM_REG_R3, expected_flag),
            (UC_ARM_REG_SP, CARD + 0x10000),
            (UC_ARM_REG_LR, STOP | 1),
        ):
            cpu.reg_write(reg, value)
        cpu.emu_start(CODE + entry, STOP, count=2_000_000)
        check(cpu.reg_read(UC_ARM_REG_PC) == STOP, "validator did not return")
        ok = cpu.reg_read(UC_ARM_REG_R0)
        check(ok == 0 or (ok == 1 and cursor == len(off)), "partial validation")
        return ok

    check(accepts(off, 4) and accepts(on, 12), "valid images")
    check(not accepts(off, 12) and not accepts(on, 4), "unexpected saved selection")
    for pos in (0, 8, 12, 44, 48, 56, 68, 1024, len(off) - 120, len(off) - 1):
        changed = off[:pos] + bytes([off[pos] ^ 1]) + off[pos + 1 :]
        check(not accepts(changed, 4), f"accepted change at {pos}")
    check(not accepts(off[:-1], 4), "short read")
    print(
        "PASS ARM check_image on relocated code, OFF/ON, stale flags, changed and short files"
    )


if __name__ == "__main__":
    run(Path(sys.argv[1]))
