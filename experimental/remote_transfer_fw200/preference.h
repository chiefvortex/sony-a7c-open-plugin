/* Optional SMOD v2 menu setting for ILCE-7C 2.00, loader v1.0.1.
 * No USB handler calls this file. The flag in the 68-byte header is the
 * loader's own switch. Never create a file, truncate it or write code.
 */
extern const uint8_t __smod_image[] __attribute__((visibility("hidden")));
enum {
    PREF_OFF = 4,
    PREF_ON = 12,
    HEADER = 68,
    TRAILER = 120,
    FLAG_POS = 8,
    PREF_SKIP = 1,
    PREF_SAME,
    PREF_ERROR,
    PREF_SAVED
};
typedef int (*WriteExisting)(uint32_t, const void *, int32_t);
typedef int (*FlushExisting)(uint32_t);

static int loader_running(void) {
    /* v1.0.1 also delivers off(0) to every active module on a global
     * SD stop. This is a lifecycle event, never a choice to save.
     * Do not write if the stop marker cannot be checked reliably. */
    typedef int (*Access)(const char *, int);
    typedef int *(*ErrnoPtr)(void);
    FindSymbol sym = (FindSymbol)(dl_base() + LIBDL_DLSYM_THUMB_OFF);
    Access exists = (Access)sym(NULL, "access");
    ErrnoPtr error_ptr = (ErrnoPtr)sym(NULL, "__errno_location");
    if (!exists || !error_ptr)
        return 0;
    int *err = error_ptr();
    if (!err)
        return 0;
    int saved = *err;
    *err = 0;
    int running = exists("/tmp_bt/mlv2/sd-disabled", 0) == -1 && *err == 2; /* ENOENT */
    *err = saved;
    return running;
}
static uint32_t image_pos(const void *p) {
    return (uint32_t)((uintptr_t)p - (uintptr_t)__smod_image);
}
static int storage_ready(uintptr_t f) {
    static const Fingerprint setting_io[] = {
        {0x19138, 0x3ad5fbe1}, {0x19bcc, 0xa9676a37}, {0x17400, 0x6bd64b0d},
        {0x1c988, 0xb5692d6a}, {0x1ca24, 0x4ee4d7b3}, {0x1ca70, 0x89df3e2c},
        {0x215f8, 0xc7795805}, {0x21cc4, 0x21d2d869}, {0x222f0, 0x88d2e95b}};
    /* Only on the verified, initialised 2.00 service, with both expected
     * open modes resolved. 1 = r, 3 = r+ (must already exist). */
    return (*(const volatile uint16_t *)(f + 0x702b0) & 1) &&
           *(const uintptr_t *)(f + 0x700c4) == f + 0x5b614 &&
           *(const uintptr_t *)(f + 0x700dc) == f + 0x61f14 &&
           equal((const char *)(f + 0x5b614), "r+", 3) &&
           equal((const char *)(f + 0x61f14), "r", 2) && MATCH(f, setting_io);
}
static int expected_header(const uint8_t *p) {
    static const char title[32] = "Remote T (USB)";
    return word(p) == 0x444f4d53 && word(p + 4) == 2 &&
           (word(p + 8) == PREF_OFF || word(p + 8) == PREF_ON) &&
           equal((const char *)p + 12, title, sizeof(title)) &&
           word(p + 44) == image_pos(__smod_bss) && word(p + 52) == STATE_BUDGET &&
           word(p + 56) == image_pos(native_t_on) && word(p + 60) == image_pos(native_t_off) &&
           !word(p + 64);
}
static int check_image(Card *io, uint32_t h, uint8_t *p, uint8_t flag) {
    /* Compare with this image byte for byte, allowing exactly its three
     * linker-labelled relocations. Also verify the original checksums and
     * the complete RLC1 table. No file-provided offsets are dereferenced. */
    /* Match the disk word by its high half. Align entries so none of
     * the expected values itself looks like a relocation to the packer. */
    static const struct __attribute__((aligned(4))) {
        uint16_t prefix;
        char name[24];
    } lib[] = {
        {0x105a, "libdl-2.11.2.so"}, {0x116d, "viewUnified2.so"}, {0x12db, "libInfraFsys.so"}};
    const uint32_t pos[] = {image_pos(dl_base_disk), image_pos(view_base_disk),
                            image_pos(fsys_base_disk)};
    if (io->read(h, p, HEADER) != HEADER || !expected_header(p) || p[FLAG_POS] != flag)
        return 0;
    uint32_t n = image_pos(__smod_bss), checksum = word(p + 48), hash = 2166136261u;
    for (uint32_t at = 0; at < n;) {
        uint32_t part = n - at < 1024 ? n - at : 1024;
        if (io->read(h, p, (int32_t)part) != (int32_t)part)
            return 0;
        hash = fnv_continue(hash, p, part);
        for (unsigned i = 0; i < 3; ++i) {
            uint32_t off = pos[i] - at;
            if (off >= part)
                continue;
            if (off + 4 > part || word(p + off) != ((uint32_t)lib[i].prefix << 16))
                return 0;
            copy_bytes(p + off, __smod_image + pos[i], 4);
        }
        if (!equal((const char *)p, (const char *)__smod_image + at, part))
            return 0;
        at += part;
    }
    if (checksum != hash || io->read(h, p, TRAILER) != TRAILER || word(p) != 0x31434c52 ||
        word(p + 4) != 0x00030003 || word(p + 116) != fnv(p, 116))
        return 0;
    uint32_t prev = 0;
    for (unsigned j = 0; j < 3; ++j) {
        const uint8_t *d = p + 8 + 32 * j;
        uint32_t ref = word(p + 104 + 4 * j), offset = ref & 0xffffffu;
        unsigned i = 0;
        while (i < 3 && offset != pos[i])
            ++i;
        if (i == 3 || offset <= prev || (ref >> 24) != j ||
            word(d) != ((uint32_t)lib[i].prefix << 16) || word(d + 4) != word(d) + 4096 ||
            !equal((const char *)d + 8, lib[i].name, 24))
            return 0;
        prev = offset;
    }
    return 1;
}
static int seek_flag(Card *io, uint32_t h) {
    uint64_t at = 0;
    return !io->seek(h, FLAG_POS, 0, &at) && at == FLAG_POS;
}
static int setting_file(Card *io, const char *path, uint8_t *p) {
    zero_bytes(p, 64);
    return io->drive("/dev/mmca") == (uint32_t)path[0] && !io->stat(path, p) && !(p[30] & ~0x20u) &&
           !word(p + 4) && word(p) == HEADER + image_pos(__smod_bss) + TRAILER;
}
static uint32_t save_selection(State *s, int on) {
    const uintptr_t f = fsys_base();
    if (!storage_ready(f) || !loader_running())
        return PREF_SKIP;
    Card *io = &s->cat.io;
    uint32_t drive = io->drive("/dev/mmca");
    if (drive < 'A' || drive > 'Z')
        return PREF_SKIP;
    char path[sizeof("B:/MODS/NativeT.mod")];
    copy_bytes(path, "B:/MODS/NativeT.mod", sizeof(path));
    path[0] = (char)drive;
    uint8_t *p = (uint8_t *)(((uintptr_t)s->preference + 63) & ~(uintptr_t)63);
    uint8_t desired = on ? PREF_ON : PREF_OFF;
    uint32_t h = 0;
    /* Both automatic and manual ON receive argument 1. A normal restore
     * reads one header and never opens for update. */
    if (!setting_file(io, path, p) || io->open(path, &h, 1))
        return PREF_SKIP;
    int ok = io->read(h, p, HEADER) == HEADER && expected_header(p);
    if (io->close(h) || !ok)
        return PREF_ERROR;
    if (p[FLAG_POS] == desired)
        return PREF_SAME;

    if (!setting_file(io, path, p) || io->open(path, &h, 3))
        return PREF_ERROR;
    ok = check_image(io, h, p, desired ^ 8) && io->drive("/dev/mmca") == drive && seek_flag(io, h);
    if (ok) {
        p[0] = desired;
        ok = ((WriteExisting)(f + 0x19139))(h, p, 1) == 1 && !((FlushExisting)(f + 0x19bcd))(h);
    }
    if (io->close(h) || !ok)
        return PREF_ERROR;
    /* Reopen read-only and check the whole file, including the first
     * sector. A failed or uncertain write must never trigger a retry. */
    if (!setting_file(io, path, p) || io->open(path, &h, 1))
        return PREF_ERROR;
    ok = check_image(io, h, p, desired);
    return !io->close(h) && ok ? PREF_SAVED : PREF_ERROR;
}
static void remember(State *s, int on) {
    store(&s->preference_result, save_selection(s, on));
}
