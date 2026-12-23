#!/usr/bin/env bash
# Compile and pack only. No deploy, camera or SD access.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
if (( $# > 1 )); then
    echo 'Usage: bash build.sh [--test | output.mod]' >&2
    exit 2
fi
tmp="$(mktemp -d)"
trap 'rm -f "$tmp/rt.o" "$tmp/rt.elf" "$tmp/NativeT.mod" "$tmp/reference.mod" "$tmp/test_core"; rmdir "$tmp"' EXIT
export PYTHONDONTWRITEBYTECODE=1
# Sony's USB buffers carry packed fields at offsets such as 14. Do not
# coalesce byte loads/stores into unaligned halfword or word accesses.
clang --target=armv7a-linux-gnueabi -mthumb -mcpu=cortex-a5 -mfloat-abi=soft -mno-unaligned-access \
  -Oz -ffreestanding -fno-builtin -nostdlib -fno-stack-protector \
  -fomit-frame-pointer -fvisibility=hidden -fpic -Wall -Wextra -Werror \
  -c "$here/remote_sd.c" -o "$tmp/rt.o"
clang --target=armv7a-linux-gnueabi -fuse-ld=lld -nostdlib -static \
  -Wl,--build-id=none -Wl,-e,native_t_on \
  -Wl,-T,"$here/native_t.ld" \
  "$tmp/rt.o" -o "$tmp/rt.elf"
LC_ALL=C readelf -A "$tmp/rt.elf" | grep -F 'Tag_CPU_unaligned_access: None' >/dev/null || {
    echo "module does not declare strict ARM alignment" >&2
    exit 1
}
python="${PYTHON:-python3}"
"$python" -B "$here/pack_native.py" "$tmp/rt.elf" "$tmp/NativeT.mod"
if [[ "${CHECK_REFERENCE:-0}" == 1 ]]; then
    # Optional independent check against the Prism SMOD v2 packer.
    (cd "${PRISM_ROOT:?Set PRISM_ROOT to the prism-research checkout}"
     "$python" -B -m tools.research.pack_mod_v2 --elf "$tmp/rt.elf" \
      --name 'Remote T (USB)' --on native_t_on --off native_t_off --bss 3584 \
      --reloc-layout "$here/layout.txt" --out "$tmp/reference.mod" >/dev/null)
    cmp "$tmp/NativeT.mod" "$tmp/reference.mod"
    echo 'PASS byte-for-byte match with reference packer'
fi
if [[ $# == 0 || $1 == --test ]]; then
    cmp "$tmp/NativeT.mod" "$here/NativeT.mod"
    echo 'PASS byte-for-byte match with checked-in NativeT.mod'
    sha256sum "$here/NativeT.mod"
    if [[ ${1:-} == --test ]]; then
        "${CC:-cc}" -std=c11 -Wall -Wextra -Werror -O1 "$here/test_core.c" -o "$tmp/test_core"
        "$tmp/test_core"
        "$python" -B "$here/test_image.py" "$tmp/rt.elf"
    fi
else
    cp -- "$tmp/NativeT.mod" "$1"
    sha256sum -- "$1"
fi
