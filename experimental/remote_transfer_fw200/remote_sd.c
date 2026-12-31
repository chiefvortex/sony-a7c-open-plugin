/* ILCE-7C 2.00 39119_05.2021111501, optional SMOD v2 USB extension.
 * Native 0x9210 mode 2 and Sony 0x923A-E on one ordinary USB connection.
 * No changes to instruction bytes, firmware images, pairing, USB identity,
 * authentication, remote access settings or internal camera storage.
 * A successful toggle can change only NativeT.mod's AUTO_ON metadata on SD.
 */
#include "rt_core.h"

#define BASE_FN(name, literal)                                                                     \
    extern const uint8_t name##_disk[] __attribute__((visibility("hidden")));                      \
    __attribute__((naked, noinline)) static uintptr_t name(void) {                                 \
        __asm__ volatile("ldr r0, 1f\nbx lr\n.p2align 2\n.globl " #name "_disk\n"                  \
                         ".hidden " #name "_disk\n" #name "_disk:\n1: .word " #literal "\n");      \
    }
BASE_FN(dl_base, 0x105a0000)
BASE_FN(view_base, 0x116d0000)
BASE_FN(fsys_base, 0x12db0000)

enum {
    SICD = 0x823878,
    ENTRY = 0x823538,
    EXITED = 0x823548,
    STOP = 0x8230f8,
    STOCK_SICD = 0x676c45,
    STOCK_ENTRY = 0x6766f5,
    STOCK_EXIT = 0x67739d,
    STOCK_STOP = 0x6775ed,
    PTP_MANAGER = 0x4cc40,
    PTP_MANAGER_GOT = 0x28140,
    PTP_WAIT_CMD = 3,
    CLOCK_IMPORT = 0x649260,
    CLOCK_IMPORT_HASH = 0xf5702cc5u,
    REMOTE_WORKER = 0x851c90,
    OP_VEC = 0x875e44,
    MAX_STOCK = 64,
    EVENT_VEC = 0x875e74,
    MODE = 0x851c98,
    MODE_GOT = 0x850430,
    DISPATCH_DATA = 0x6aead1,
    DISPATCH_RESULT = 0x6ae9c9,
    DISPATCH_EVENT = 0x6b56bd,
    GET_MODE = 0x68e0d9,
    GET_SID = 0x68e0a1,
    IS_OPEN = 0x68e0b9,
    CONNECTED = 0x6952b9,
    MEDIA_ENABLED = 0x69096d
};
typedef int (*DataCb)(const Op *, uint8_t *, int, int *, uint8_t *);
typedef int (*ResultCb)(const Op *, uint8_t *, int, int *);
typedef int (*EventCb)(uint16_t, int, uint32_t *, uint8_t *, int *);
typedef struct {
    uint16_t code, reserved;
    uint32_t direction;
    int (*command)(const Op *, const uint8_t *, int);
    DataCb data;
    ResultCb response;
} Handler;
typedef struct {
    uint16_t code, reserved;
    EventCb send;
} Event;
typedef struct {
    uint32_t reserved[9];
    Handler *volatile table;
    Event *volatile events;
} Worker;
typedef void (*Action)(void *, int, void *);
typedef uint32_t (*Query)(void);
typedef int (*CheckHeader)(const Op *, uint16_t, int);
typedef int (*EncodeData)(void *, uint16_t, uint32_t, uint32_t);
typedef int (*EncodeResponse)(void *, uint16_t, uint32_t);
typedef int (*EncodeParams)(void *, uint16_t, uint32_t, int, const uint32_t *);
typedef int (*EncodeEvent)(void *, uint16_t, int, const uint32_t *);
typedef void (*SendEvent)(uint16_t, int, uint32_t *);
typedef struct {
    uint32_t enabled, active, session, pending, tx, rc, code, phase, dirty, notice;
    uint32_t exposed, publishing, retry_budget, may_clear;
    uint64_t after;
    void *library;
    uintptr_t remote, ptp;
    Worker *worker;
    Handler *original;
    Event *old_events;
    Handler extended[MAX_STOCK + 6];
    Event events[MAX_STOCK + 2];
    Payload pay;
    Catalog cat;
    /* Dedicated scratch. Never share a buffer with a USB transaction. */
    uint8_t preference[1024 + 63];
    uint32_t preference_result;
    uint32_t usb_live;
} State;
_Static_assert(sizeof(Handler) == 20 && offsetof(Worker, table) == 36 && sizeof(Event) == 8 &&
                   offsetof(Worker, events) == 40,
               "ARM32 worker");
enum { STATE_BUDGET = 3584 };
_Static_assert(sizeof(State) + 7 <= STATE_BUDGET, "SMOD bss budget");
extern unsigned char __smod_bss[] __attribute__((visibility("hidden")));
static State *state(void) {
    return (State *)(((uintptr_t)__smod_bss + 7) & ~(uintptr_t)7);
}
static uintptr_t remote_base(void) {
    return state()->remote;
}
static uintptr_t ptp_base(void) {
    return state()->ptp;
}
static uint32_t load(const uint32_t *p) {
    return __atomic_load_n(p, __ATOMIC_ACQUIRE);
}
static void store(uint32_t *p, uint32_t v) {
    __atomic_store_n(p, v, __ATOMIC_RELEASE);
}
static Worker *worker(void) {
    return *(Worker *volatile *)(remote_base() + REMOTE_WORKER);
}
static uint32_t query(uint32_t fn) {
    return ((Query)(remote_base() + fn))();
}
static int assigned(State *s) {
    if (!load(&s->enabled))
        return 0;
    Worker *w = worker();
    return w && w == s->worker && w->table == s->extended && w->events == s->events;
}
static int mode_two(State *s) {
    uint32_t id = load(&s->pending);
    return id && assigned(s) && query(IS_OPEN) && query(GET_SID) == id && query(GET_MODE) == 2 &&
           query(MEDIA_ENABLED);
}
static int permitted(State *s) {
    return load(&s->active) && mode_two(s) && s->session == load(&s->pending) &&
           query(CONNECTED) != 0;
}
#include "native_usb.h"
#include "notifications.h"
#include "worker.h"

typedef struct {
    uint32_t offset, value;
} Fingerprint;
static int match(uintptr_t addr, const Fingerprint *points, unsigned n) {
    for (unsigned i = 0; i < n; ++i)
        if (fnv((const void *)(addr + points[i].offset), 64) != points[i].value)
            return 0;
    return 1;
}
#define MATCH(base, arr) match(base, arr, sizeof(arr) / sizeof(arr[0]))
/* The UI, loader and file service are resident. The camera may defer loading
 * InfraRemote until a USB cable is connected. Acquire one normal local
 * reference on loader AUTO_ON or manual ON. Sony owns InfraRemote_Init/Exit and PTP_init.
 * Do not assume a load address or edit an unloaded module after USB exit. */
typedef void *(*OpenLibrary)(const char *, int);
typedef void *(*FindSymbol)(void *, const char *);
/* Thumb entry of dlsym in the fingerprinted libdl-2.11.2.so. */
#define LIBDL_DLSYM_THUMB_OFF 0xc49u
typedef int (*CloseLibrary)(void *);
typedef struct {
    const char *file;
    uintptr_t base;
    const char *name;
    void *addr;
} DlInfo;
typedef int (*GetAddress)(void *, DlInfo *);
static uintptr_t locate(void *lib, const char *sym, uintptr_t offset) {
    DlInfo info;
    void *p = ((FindSymbol)(dl_base() + LIBDL_DLSYM_THUMB_OFF))(lib, sym);
    if (!p || !((GetAddress)(dl_base() + 0x1075))(p, &info) || !info.base || (info.base & 4095) ||
        (uintptr_t)p != info.base + offset)
        return 0;
    return info.base;
}
static void release_library(State *s) {
    (void)((CloseLibrary)(dl_base() + 0xc09))(s->library);
    s->library = NULL;
}
/* Restoring an action cannot recall a callback already fetched by USB.
 * Keep the verified bindings intact. Drop the reference only on idle
 * teardown, including rollback after a partially installed action set.
 * The loader resets BSS on reactivation, so a busy OFF can retain a
 * reference until process exit. Do not toggle with USB connected. */
static void release_if_idle(State *s) {
    if (load(&s->usb_live) || load(&s->publishing) || load(&s->cat.busy) ||
        query(IS_OPEN) || query(CONNECTED))
        return;
    release_library(s);
}
static int bind_libraries(State *s) {
    s->may_clear = 0;
    const uintptr_t v = view_base(), d = dl_base(), f = fsys_base();
    /* Compare ELF/program headers first, before using any code/data offset. */
    if (fnv((const void *)v, 204) != 0xf2372dbc || fnv((const void *)d, 204) != 0x4088e39d ||
        fnv((const void *)f, 204) != 0xade51b89)
        return 0;
    static const Fingerprint resident_ui[] = {{0x2f17c0, 0xac3a9851}, {0x2f1850, 0xb456996d}};
    static const Fingerprint dyn[] = {
        {0xbb0, 0x31fe02c0}, {0xc08, 0xc04bb50e}, {0xc48, 0x23751b06}, {0x1074, 0x50cd8ba4}};
    static const Fingerprint remote[] = {
        {0x675b94, 0x2141859b}, {0x6766f4, 0x94e9eaa8}, {0x67739c, 0x0f9e16ba},
        {0x6775ec, 0x4a70e351}, {0x676c44, 0xd9dd7db7}, {0x68de08, 0x4c8c0da8},
        {0x68e03c, 0x2ba80b86}, {0x6b18f8, 0x8f7de0c5}, {0x6b19f0, 0x6080fd5b},
        {0x68e0d8, 0xccb78340}, {0x69096c, 0xfd1c80cf}, {0x6ae9c8, 0xcb3e241d},
        {0x6aead0, 0x550e46a4}, {0x6aebfc, 0x169c836c}, {0x68e074, 0x303f0453},
        {0x6952b8, 0xc69ed81c}, {0x695930, 0xe9fc2fa8}, {0x695144, 0x6e4b9fbd},
        {0x6b5bbc, 0xa29eaea3}, {0x6b56bc, 0x765d3262}, {0x6af764, 0xec57c709},
        {0x6b1d48, 0x9be6fa1c}, {0x6b4b58, 0xda495f2a}, {0x6b4f32, 0x2a5eb952},
        {0x7ad6b4, 0x6aadb492}};
    static const Fingerprint ptp[] = {
        {0xc250, 0xfdce459c}, {0xc2d4, 0xc84d0b2d}, {0xbfdc, 0x125a1c6c}, {0xb59a, 0x4f8d6669},
        {0xb730, 0x7e29d60b}, {0xb766, 0x49f251a0}, {0xb6d2, 0x22c71eac}, {0xc4f8, 0x522dda49},
        {0xc8ec, 0xd4aa54e1}, {0xb79c, 0x9e752cf1}, {0xc308, 0xf886303e}, {0xbaca, 0x9b8bdc77},
        {0xcb28, 0xc264554f}, {0xcb68, 0xd169a312}, {0xcd94, 0x2e5fa0c4}};
    static const Fingerprint fsys[] = {
        {0x18e54, 0xdd37d0c5}, {0x18f1c, 0x693db519}, {0x19720, 0xe3498a78}, {0x19d1c, 0xbe3da399},
        {0x19f08, 0x491f3da4}, {0x1e410, 0x5a7ea1db}, {0x1ae98, 0xc2a7ca54}, {0x18d50, 0x9ad5464f}};
    if (!MATCH(v, resident_ui) || !MATCH(d, dyn) || !MATCH(f, fsys))
        return 0;
    /* The loader may display ON even if USB was already in use. A later
     * OFF must still be able to clear a previously saved ON. */
    Card *io = &s->cat.io;
#define CARD(field, offset) io->field = (__typeof__(io->field))(f + (offset))
    CARD(drive, 0x18d51);
    CARD(first, 0x19d1d);
    CARD(next, 0x19f09);
    CARD(stat, 0x1ae99);
    CARD(open, 0x1e411);
    CARD(read, 0x18f1d);
    CARD(seek, 0x19721);
    CARD(close, 0x18e55);
#undef CARD
    s->may_clear = 1;
    FindSymbol sym = (FindSymbol)(d + LIBDL_DLSYM_THUMB_OFF);
    s->cat.allocate = (__typeof__(s->cat.allocate))sym(NULL, "calloc");
    s->cat.dispose = (__typeof__(s->cat.dispose))sym(NULL, "free");
    if (!s->cat.allocate || !s->cat.dispose)
        return 0;
    s->library = ((OpenLibrary)(d + 0xbb1))("/usr/lib/libInfraRemote.so", 1); /* RTLD_LAZY, local */
    if (!s->library)
        return 0;
    uintptr_t r = locate(s->library, "InfraRemote_Init", 0x675c11);
    uintptr_t p = locate(s->library, "PTP_init", 0xb9e3);
    if (!r || !p || fnv((const void *)r, 204) != 0x05812511 ||
        fnv((const void *)p, 204) != 0xea8ede54 || !MATCH(r, remote) || !MATCH(p, ptp) ||
        *(const uintptr_t *)(r + MODE_GOT) != r + MODE ||
        *(const uintptr_t *)(p + PTP_MANAGER_GOT) != p + PTP_MANAGER) {
        release_library(s);
        return 0;
    }
    s->cat.time = (Clock)((FindSymbol)(dl_base() + LIBDL_DLSYM_THUMB_OFF))(s->library, "gettimeofday");
    /* ILCE-7C 2.00 imports osal_snd_sync_direct via a regular ARM PLT
     * entry in this same, already verified library (JUMP_SLOT +0x841c70).
     * Let the system linker choose the provider, just as the camera does.
     * Its global symbol need not be at the offline provider's file offset.
     * An unknown entry disables catalog reads without guessing a zone. */
    const void *clock_entry = (const void *)(r + CLOCK_IMPORT);
    s->cat.clock_query = fnv(clock_entry, 64) == CLOCK_IMPORT_HASH ? (QueryClock)clock_entry : NULL;
    s->remote = r;
    s->ptp = p;
    return 1;
}
/* Share the compare-and-swap implementation between install and restore. */
__attribute__((noinline)) static int replace_action(uint32_t offset, Action expected,
                                                    Action value) {
    return __atomic_compare_exchange_n((Action *)(remote_base() + offset), &expected, value, 0,
                                       __ATOMIC_ACQ_REL, __ATOMIC_ACQUIRE);
}
static void restore_actions(uintptr_t b) {
    (void)replace_action(SICD, usb_start, (Action)(b + STOCK_SICD));
    (void)replace_action(ENTRY, usb_enter, (Action)(b + STOCK_ENTRY));
    (void)replace_action(EXITED, usb_exit, (Action)(b + STOCK_EXIT));
    (void)replace_action(STOP, usb_stop, (Action)(b + STOCK_STOP));
}
void native_t_on(int);
void native_t_off(int);
#include "preference.h"

void native_t_on(int arg) {
    State *s = state();
    if (arg != 1 || load(&s->enabled) || s->library || !bind_libraries(s))
        return;
    if (query(IS_OPEN)) {
        release_library(s);
        return;
    }
    uintptr_t b = remote_base();
    if (!replace_action(STOP, (Action)(b + STOCK_STOP), usb_stop) ||
        !replace_action(EXITED, (Action)(b + STOCK_EXIT), usb_exit) ||
        !replace_action(ENTRY, (Action)(b + STOCK_ENTRY), usb_enter) ||
        !replace_action(SICD, (Action)(b + STOCK_SICD), usb_start)) {
        restore_actions(b);
        release_if_idle(s);
        return;
    }
    store(&s->enabled, 1);
    /* On a late first SD scan, the PC Remote transport may already be
     * waiting for its first client. Never initiate, interrupt or take over
     * an open session. The usual path remains the USB start callback. */
    if (waiting_for_host()) {
        store(&s->usb_live, 1);
        (void)publish(s, 1);
    }
    remember(s, 1);
}
void native_t_off(int arg) {
    State *s = state();
    if (load(&s->enabled)) {
        store(&s->enabled, 0);
        withdraw(s);
        restore_actions(remote_base());
        release_catalog(&s->cat);
        release_if_idle(s);
    }
    if (arg == 0 && s->may_clear)
        remember(s, 0);
    s->may_clear = 0;
}
