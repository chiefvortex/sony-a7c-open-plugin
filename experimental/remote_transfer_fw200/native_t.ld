/* Layout of the one text/constant image used by NativeT. */
SECTIONS {
    . = 0;
    .text : {
        PROVIDE_HIDDEN(__smod_image = .);
        *(.text .text.*)
        *(.rodata .rodata.*)
        *(.data .data.*)
        . = ALIGN(4);
    }
    PROVIDE_HIDDEN(__smod_bss = .);
    .bss : { *(.bss .bss.*) *(COMMON) }
    ASSERT(SIZEOF(.bss) == 0, "NativeT allocates all mutable state through the loader")
    /DISCARD/ : { *(.ARM.exidx*) *(.ARM.extab*) *(.comment*) *(.note*) *(.got*) }
}
