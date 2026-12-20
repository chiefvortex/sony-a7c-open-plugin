/* Read-only, single-session catalogue for Sony 0x923B..0x923E.
 * All host selectors are numeric. The only paths used come from a mounted
 * SD drive and vetted DCF / M4ROOT directory entries. No persistent state.
 */
#ifndef NATIVE_T_CORE_H
#define NATIVE_T_CORE_H
#include <stdint.h>
#include <stddef.h>

enum { RT_DESC = 0x923a, RT_DATES, RT_INFO, RT_DATA, RT_PREVIEW, RT_CHANGED = 0xc234 };
enum {
    PTP_OK = 0x2001,
    PTP_ERROR = 0x2002,
    PTP_CLOSED = 0x2003,
    PTP_UNSUPPORTED = 0x2005,
    PTP_PARAM = 0x2006,
    PTP_NO_ITEM = 0x2009,
    PTP_NO_THUMB = 0x2010,
    PTP_NO_CARD = 0x2013,
    PTP_DENIED = 0x200f,
    PTP_BUSY = 0x2019,
    PTP_BAD = 0x201d
};
enum { FOLDERS, FILES, CLIPS };
enum { DIRECTORY = 1, JPEG, RAW, MP4 };
enum {
    MAX_FILES = 2048,
    CHUNK = 32768,
    PAGE_BYTES = 65536,
    WALK_STEPS = 16384,
    MAX_PREVIEW = 2097152
};
/* ILCE-7C 2.00 read-only RTC query, same ABI as PsmGetGenuineTime().
 * That routine combines signed minute fields at +32 and +34. Its
 * gettimeofday wrapper returns a zero tz, and Fsys discards the offset. */
typedef struct {
    uint32_t bytes, reserved[3];
    uint16_t command;
    int16_t result;
    uint16_t year;
    uint8_t month, day, hour, minute, second, pad[3];
    uint16_t quality;
    int16_t zone, daylight;
    uint32_t tail[2];
} CameraClock;
_Static_assert(sizeof(CameraClock) == 44 && offsetof(CameraClock, command) == 16 &&
                   offsetof(CameraClock, quality) == 30 && offsetof(CameraClock, zone) == 32 &&
                   offsetof(CameraClock, daylight) == 34,
               "2.00 clock layout");
typedef int (*QueryClock)(uint32_t, CameraClock *);
typedef struct {
    uint64_t local;
    uint32_t lo, hi, created, written, id;
    char name[13], folder[9];
    uint8_t kind, attr;
    uint16_t second; /* index+1 of a paired file */
    uint16_t group;  /* index of this representative in ascending ID order */
} Item;

typedef struct {
    uint32_t id, metadata;
    uint16_t rank;
} History;

typedef struct {
    uint32_t (*drive)(const char *);
    int (*first)(const char *, uint32_t, void *);
    int (*next)(void *);
    int (*stat)(const char *, void *);
    int (*open)(const char *, uint32_t *, int);
    int (*read)(uint32_t, void *, int32_t);
    int (*seek)(uint32_t, int64_t, int, uint64_t *);
    int (*close)(uint32_t);
} Card;

typedef struct {
    Item row[MAX_FILES];
    uint16_t by_id[MAX_FILES], order[MAX_FILES];
    _Alignas(8) uint8_t roots[2112], leaf[2112];
    uint8_t scratch[CHUNK + 63];
    History previous[MAX_FILES];
    union {
        uint8_t page[PAGE_BYTES];
        History next[MAX_FILES]; /* only while rebuilding the index */
    };
} CatalogWork;
_Static_assert(sizeof(CatalogWork) <= 262144, "single transfer workspace");
typedef int (*Clock)(int32_t *, void *); /* arm EABI gettimeofday(tv, NULL) */
typedef struct {
    Card io;
    Clock time;
    QueryClock clock_query;
    int32_t offset_ms;
    uint64_t generated, updated, scanned;
    uint32_t count, files, steps, digest, db, ready;
    char letter;
    uint8_t have_zone;
    uint8_t reuse; /* 1 just reported status, 2 just sent dates */
    CatalogWork *work;
    void *(*allocate)(size_t, size_t);
    void (*dispose)(void *);
    uint32_t busy;
} Catalog;
typedef struct {
    const Item *file;
    const uint8_t *data;
    uint64_t start, stamp;
    uint32_t length, sent;
    uint32_t next, end, pos, staged; /* streamed ContentInfoList */
} Payload;
typedef struct {
    uint32_t count;
    uint16_t code, reserved;
    uint32_t tx, p[5];
} Op;

static void copy_bytes(void *dst, const void *src, uint32_t size) {
    uint8_t *d = dst;
    const uint8_t *s = src;
    while (size--)
        *d++ = *s++;
}
static void zero_bytes(void *dst, uint32_t size) {
    uint8_t *d = dst;
    while (size--)
        *d++ = 0;
}
static uint32_t word(const uint8_t *p) {
    return (uint32_t)p[0] | ((uint32_t)p[1] << 8) | ((uint32_t)p[2] << 16) | ((uint32_t)p[3] << 24);
}
static uint32_t fnv_continue(uint32_t value, const void *p, uint32_t n) {
    const uint8_t *b = p;
    while (n--)
        value = (value ^ *b++) * 16777619u;
    return value;
}
static uint32_t fnv(const void *p, uint32_t n) {
    return fnv_continue(2166136261u, p, n);
}
static int digit(char c) {
    return c >= '0' && c <= '9';
}
static char upper(char c) {
    return (c >= 'a' && c <= 'z') ? (char)(c - 32) : c;
}
static int stem(char c) {
    return digit(c) || (upper(c) >= 'A' && upper(c) <= 'Z') || c == '_';
}
static uint32_t classify(uint32_t action, const char *name, uint8_t attr) {
    if (!name || (attr & (0x02u | 0x04u | 0x08u)))
        return 0;
    unsigned n = 0;
    while (n < 13 && name[n])
        ++n;
    if (action == FOLDERS) {
        if (!(attr & 0x10) || n != 8 || name[0] == '0')
            return 0;
        for (unsigned i = 0; i < 8; ++i)
            if (i < 3 ? !digit(name[i]) : !stem(name[i]))
                return 0;
        return DIRECTORY;
    }
    if (attr & 0x10)
        return 0;
    if (action == CLIPS) {
        if (n != 9 || upper(name[0]) != 'C' || name[5] != '.' || upper(name[6]) != 'M' ||
            upper(name[7]) != 'P' || name[8] != '4')
            return 0;
        for (unsigned i = 1; i <= 4; ++i)
            if (!digit(name[i]))
                return 0;
        return MP4;
    }
    if (action != FILES || n != 12 || name[8] != '.')
        return 0;
    for (unsigned i = 0; i < 8; ++i)
        if (i < 4 ? !stem(name[i]) : !digit(name[i]))
            return 0;
    char a = upper(name[9]), b = upper(name[10]), c = upper(name[11]);
    if (a == 'J' && b == 'P' && c == 'G')
        return JPEG;
    if (a == 'A' && b == 'R' && c == 'W')
        return RAW;
    return 0;
}
static int join(char *dest, uint32_t cap, const char *prefix, const char *name) {
    uint32_t n = 0;
    for (int pass = 0; pass < 2; ++pass) {
        const char *p = pass ? name : prefix;
        while (*p) {
            if (n + 1 >= cap)
                return 0;
            dest[n++] = *p++;
        }
    }
    dest[n] = 0;
    return 1;
}

static int equal(const char *a, const char *b, unsigned n) {
    while (n--)
        if (*a++ != *b++)
            return 0;
    return 1;
}
static uint64_t pair64(uint32_t lo, uint32_t hi) {
    return lo | ((uint64_t)hi << 32);
}
/* All accepted values are in [-720,840]. No division runtime in SMOD. */
static int quarter_hour(int minutes) {
    unsigned shifted = (unsigned)(minutes + 720);
    /* ceil(2^16 / 15) gives the exact quotient for 0..1560. */
    unsigned quarters = (shifted * 4370u) >> 16;
    return quarters * 15u == shifted;
}
/* Keep a single offset for all the pages and file responses in a session.
 * No query at boot, on the UI thread, or for a regular Remote connection. */
static int read_zone(Catalog *c) {
    if (c->have_zone)
        return 1;
    _Alignas(8) CameraClock msg;
    zero_bytes(&msg, sizeof(msg));
    msg.bytes = sizeof(msg);
    msg.command = 2;
    if (!c->clock_query || c->clock_query(0x0090013du, &msg) || msg.result || msg.quality > 1 ||
        msg.year < 1980 || msg.year > 2107 || !msg.month || msg.month > 12 || !msg.day ||
        msg.day > 31 || msg.hour > 23 || msg.minute > 59 || msg.second > 59 || msg.zone < -720 ||
        msg.zone > 840 || msg.daylight < -120 || msg.daylight > 120 || !quarter_hour(msg.zone) ||
        !quarter_hour(msg.daylight))
        return 0;
    c->offset_ms = (msg.zone + msg.daylight) * 60000;
    c->have_zone = 1;
    return 1;
}
static uint64_t utc(const Catalog *c, uint64_t local) {
    return (uint64_t)((int64_t)local - c->offset_ms);
}
static uint64_t now_ms(Catalog *c) {
    int32_t t[2];
    if (!c->time || c->time(t, NULL) || t[0] <= 0 || t[1] < 0 || t[1] >= 1000000)
        return 0;
    return (uint64_t)(uint32_t)t[0] * 1000u +
           (((uint64_t)(uint32_t)t[1] * 274877907u) >> 38) /* usec/1000 */;
}
/* 2.00 Fsys: date in low halfword, local time in high halfword. */
static uint64_t fat_ms(uint32_t v) {
    static const uint16_t start[13] = {0, 31, 59, 90, 120, 151, 181, 212, 243, 273, 304, 334, 365};
    uint32_t y = (v >> 9) & 127, m = (v >> 5) & 15, d = v & 31;
    uint32_t h = v >> 27, min = (v >> 21) & 63, sec = (v >> 16 & 31) * 2;
    int leap = !(y & 3) && y != 120; /* 1980..2107, except 2100 */
    if (!m || m > 12 || !d || h > 23 || min > 59 || sec > 59 ||
        d > (unsigned)(start[m] - start[m - 1] + (leap && m == 2)))
        return 0;
    uint32_t days =
        3652 + y * 365 + ((y + 3) >> 2) - (y > 120) + start[m - 1] + (m > 2 && leap) + d - 1;
    return (uint64_t)days * 86400000u + ((h * 60 + min) * 60 + sec) * 1000u;
}
static uint32_t digits(const char *p, unsigned n) {
    uint32_t v = 0;
    while (n--)
        v = v * 10 + (*p++ - '0');
    return v;
}
static int make_path(char *dest, const Item *row, char drive) {
    if (row->kind == MP4) {
        if (!join(dest, 64, "A:/PRIVATE/M4ROOT/CLIP/", row->name))
            return 0;
    } else {
        char dir[24];
        if (!join(dir, sizeof(dir), "A:/DCIM/", row->folder))
            return 0;
        dir[16] = '/';
        dir[17] = 0;
        if (!join(dest, 64, dir, row->name))
            return 0;
    }
    dest[0] = drive;
    return 1;
}
static uint32_t hash_id(const Item *r) {
    /* Match a .JPG/.ARW pair in one directory. Never use a hash collision
     * as proof of equality. Refuse ambiguous file identities during indexing. */
    return (fnv(r->folder, 8) ^ fnv(r->name, 8) * 0x9e3779b1u) | 1u;
}
static void forget(Catalog *c) {
    c->ready = c->files = c->count = c->digest = c->db = 0;
    c->generated = c->updated = c->scanned = 0;
    c->have_zone = 0;
    c->offset_ms = 0;
    c->reuse = 0;
    c->letter = 0;
}
/* The module stays loaded across ordinary Remote sessions. Only a T catalogue
 * needs the large buffer. USB callbacks do not wait for an in-flight reader.
 * A stop racing a reader leaves the buffer for the next stop or user OFF. */
static int take_catalog(Catalog *c) {
    return !__atomic_exchange_n(&c->busy, 1, __ATOMIC_ACQUIRE);
}
static void drop_catalog(Catalog *c) {
    __atomic_store_n(&c->busy, 0, __ATOMIC_RELEASE);
}
static void release_catalog(Catalog *c) {
    if (!take_catalog(c))
        return;
    forget(c);
    if (c->work) {
        c->dispose(c->work);
        c->work = NULL;
    }
    drop_catalog(c);
}
static int earlier(Catalog *c, uint16_t a, uint16_t b, int chronological) {
    const Item *u = &c->work->row[a], *v = &c->work->row[b];
    if (chronological) {
        if (u->local != v->local)
            return u->local < v->local;
        /* Preserve the relative order of an existing burst. New files from
         * the same 2s FAT interval must come after the last published one. */
        unsigned x = c->work->next[u->group].rank, y = c->work->next[v->group].rank;
        if (x != y)
            return x < y;
    }
    if (u->id != v->id)
        return u->id < v->id;
    return u->kind < v->kind;
}
/* Index only, iterative heap sort. Constant stack, O(n log n). */
static void sift(Catalog *c, uint16_t *a, unsigned i, unsigned n, int chrono) {
    uint16_t root = a[i];
    for (unsigned k = 2 * i + 1; k < n; k = 2 * i + 1) {
        if (k + 1 < n && earlier(c, a[k], a[k + 1], chrono))
            ++k;
        if (!earlier(c, root, a[k], chrono))
            break;
        a[i] = a[k];
        i = k;
    }
    a[i] = root;
}
static void sort(Catalog *c, uint16_t *a, unsigned n, int chrono) {
    for (unsigned i = n / 2; i > 0;)
        sift(c, a, --i, n, chrono);
    while (n > 1) {
        uint16_t tmp = a[0];
        a[0] = a[--n];
        a[n] = tmp;
        sift(c, a, 0, n, chrono);
    }
}
static int collect(Catalog *c, const char *folder) {
    char pattern[40];
    int photos = folder != NULL;
    if (photos) {
        if (!join(pattern, sizeof(pattern), "A:/DCIM/", folder))
            return PTP_ERROR;
        pattern[16] = '/';
        pattern[17] = '*';
        pattern[18] = 0;
    } else if (!join(pattern, sizeof(pattern), "A:/PRIVATE/M4ROOT/CLIP/", "*"))
        return PTP_ERROR;
    pattern[0] = c->letter;
    uint8_t *fb = c->work->leaf;
    int res = c->io.first(pattern, 0x80, fb);
    for (; !res; res = c->io.next(fb)) {
        if (++c->steps > WALK_STEPS)
            return PTP_BUSY;
        const char *name;
        copy_bytes(&name, fb, sizeof(name));
        uint32_t kind = classify(photos ? FILES : CLIPS, name, fb[0x26]);
        if (!kind || !(word(fb + 8) | word(fb + 12)))
            continue;
        if (c->files >= MAX_FILES)
            return PTP_BUSY;
        Item *r = c->work->row + c->files;
        zero_bytes(r, sizeof(*r));
        r->kind = (uint8_t)kind;
        r->attr = fb[0x26];
        r->lo = word(fb + 8);
        r->hi = word(fb + 12);
        r->created = word(fb + 16);
        r->written = word(fb + 20);
        r->local = fat_ms(r->created);
        if (!r->local)
            r->local = fat_ms(r->written);
        if (!r->local || r->hi >= 0x80000000u)
            return PTP_ERROR;
        copy_bytes(r->name, name, photos ? 12 : 9);
        if (photos)
            copy_bytes(r->folder, folder, 8);
        r->id = hash_id(r);
        c->work->by_id[c->files] = (uint16_t)c->files;
        ++c->files;
    }
    return res == 2 ? PTP_OK : PTP_ERROR;
}
static int index_card(Catalog *c, unsigned old, int *change) {
    char pattern[16];
    if (!join(pattern, sizeof(pattern), "A:/DCIM/", "*"))
        return PTP_ERROR;
    pattern[0] = c->letter;
    uint8_t *fb = c->work->roots;
    int res = c->io.first(pattern, 0x80, fb);
    for (; !res; res = c->io.next(fb)) {
        if (++c->steps > WALK_STEPS)
            return PTP_BUSY;
        const char *folder;
        copy_bytes(&folder, fb, sizeof(folder));
        if (classify(FOLDERS, folder, fb[0x26]) != DIRECTORY)
            continue;
        char saved[9];
        copy_bytes(saved, folder, 9);
        int rc = collect(c, saved);
        if (rc != PTP_OK)
            return rc;
    }
    if (res != 2)
        return PTP_ERROR;
    int rc = collect(c, NULL);
    if (rc != PTP_OK)
        return rc;
    if (c->io.drive("/dev/mmca") != (uint32_t)c->letter)
        return PTP_NO_CARD;
    sort(c, c->work->by_id, c->files, 0);
    uint32_t h = 2166136261u;
    for (unsigned i = 0; i < c->files; ++i) {
        uint16_t pos = c->work->by_id[i];
        Item *r = &c->work->row[pos];
        uint32_t metadata = fnv(r, sizeof(*r)); /* before assigning group/second */
        h = (h ^ metadata) * 16777619u;
        if (i && r->id == c->work->row[c->work->by_id[i - 1]].id) {
            Item *first = &c->work->row[c->work->by_id[i - 1]];
            if (first->kind != JPEG || r->kind != RAW || !equal(r->folder, first->folder, 8) ||
                !equal(r->name, first->name, 8))
                return PTP_ERROR;
            first->second = pos + 1;
            History *group = &c->work->next[first->group];
            group->metadata = (group->metadata ^ metadata) * 16777619u;
        } else {
            r->group = c->count;
            c->work->next[c->count] = (History){r->id, metadata, UINT16_MAX};
            c->work->order[c->count++] = pos;
        }
    }
    unsigned matched = 0;
    for (unsigned i = 0, j = 0; i < c->count; ++i) {
        History *current = c->work->next + i;
        while (j < old && c->work->previous[j].id < current->id)
            ++j;
        if (j < old && c->work->previous[j].id == current->id &&
            c->work->previous[j].metadata == current->metadata) {
            current->rank = c->work->previous[j].rank;
            ++matched;
        }
    }
    *change = matched == old ? (c->count > old ? 1 : 0) : (matched == c->count ? 2 : 3);
    sort(c, c->work->order, c->count, 1);
    /* FAT has two-second resolution. Make strictly increasing cursors, so
     * pages never lose a burst at a shared timestamp. Not EXIF precision. */
    uint64_t prev = 0;
    for (unsigned i = 0; i < c->count; ++i) {
        Item *r = &c->work->row[c->work->order[i]];
        History *entry = c->work->next + r->group;
        /* A backdated insertion before published rows invalidates cursors. */
        if (*change == 1 && entry->rank != UINT16_MAX && entry->rank != i)
            *change = 3;
        entry->rank = i;
        if (r->local <= prev)
            r->local = prev + 1;
        prev = r->local;
    }
    copy_bytes(c->work->previous, c->work->next, c->count * sizeof(History));
    c->digest = h;
    return PTP_OK;
}
static int refresh(Catalog *c, int *change) {
    uint32_t drive = c->io.drive("/dev/mmca");
    uint32_t old = c->count, valid = c->ready;
    *change = 0;
    c->steps = 0;
    if (drive < 'A' || drive > 'Z') {
        forget(c);
        return PTP_NO_CARD;
    }
    if (!read_zone(c)) {
        forget(c);
        return PTP_BUSY;
    }
    if (!c->work) {
        c->work = c->allocate(1, sizeof(*c->work));
        if (!c->work) {
            forget(c);
            return PTP_BUSY;
        }
    }
    if (drive != (uint32_t)c->letter)
        valid = 0;
    c->letter = (char)drive;
    c->ready = c->files = c->count = 0;
    int rc = index_card(c, valid ? old : 0, change);
    if (rc != PTP_OK) {
        forget(c);
        return rc;
    }
    c->scanned = now_ms(c);
    c->reuse = 0;
    if (!valid)
        *change = 3;
    if (*change) {
        uint64_t now = c->scanned;
        if (!now && c->count)
            now = utc(c, c->work->row[c->work->order[c->count - 1]].local);
        if (now <= c->updated)
            now = c->updated + 1;
        c->updated = now;
        if (*change != 1) {
            c->generated = now;
            c->db = c->digest;
        }
    }
    c->ready = 1;
    return PTP_OK;
}
static unsigned fid(const Item *r) {
    return r->kind == RAW ? 2 : 1;
}
static const Item *lookup(const Catalog *c, uint32_t id, uint32_t file) {
    if (!c->ready || !id)
        return NULL;
    unsigned lo = 0, hi = c->files;
    while (lo < hi) {
        unsigned mid = lo + ((hi - lo) >> 1);
        if (c->work->row[c->work->by_id[mid]].id < id)
            lo = mid + 1;
        else
            hi = mid;
    }
    for (; lo < c->files; ++lo) {
        const Item *r = &c->work->row[c->work->by_id[lo]];
        if (r->id != id)
            break;
        if (fid(r) == file)
            return r;
    }
    return NULL;
}
static uint32_t same_file(Catalog *c, const char *path, const Item *row) {
    _Alignas(8) uint8_t st[64];
    zero_bytes(st, sizeof(st));
    return (c->io.drive("/dev/mmca") == (uint32_t)c->letter && c->io.stat(path, st) == 0 &&
            !(st[30] & 0x1e) && word(st) == row->lo && word(st + 4) == row->hi &&
            word(st + 8) == row->created && word(st + 12) == row->written);
}

static int read_bytes(Catalog *c, const Item *row, uint64_t off, uint8_t *out, uint32_t n) {
    uint64_t size = pair64(row->lo, row->hi);
    if (!n || off >= size || n > size - off || off > INT64_MAX)
        return PTP_BAD;
    char path[64];
    if (!make_path(path, row, c->letter) || !same_file(c, path, row))
        return PTP_NO_ITEM;
    uint32_t handle = 0;
    if (c->io.open(path, &handle, 1) != 0)
        return PTP_BUSY; /* read-only */
    uint64_t pos = 0;
    uint8_t *scratch = (uint8_t *)(((uintptr_t)c->work->scratch + 63) & ~(uintptr_t)63);
    int ok = !off || (c->io.seek(handle, (int64_t)off, 0, &pos) == 0 && pos == off);
    while (ok && n) {
        uint32_t take = n > CHUNK ? CHUNK : n;
        ok = c->io.read(handle, scratch, (int32_t)take) == (int)take;
        if (ok) {
            copy_bytes(out, scratch, take);
            out += take;
            n -= take;
        }
    }
    if (c->io.close(handle) || !ok)
        return PTP_ERROR;
    return same_file(c, path, row) ? PTP_OK : PTP_NO_ITEM;
}
static uint8_t *put32(uint8_t *p, uint32_t x) {
    p[0] = (uint8_t)x;
    p[1] = (uint8_t)(x >> 8);
    p[2] = (uint8_t)(x >> 16);
    p[3] = (uint8_t)(x >> 24);
    return p + 4;
}
static uint8_t *put64(uint8_t *p, uint64_t x) {
    return put32(put32(p, (uint32_t)x), (uint32_t)(x >> 32));
}
static uint64_t modified(const Item *r) {
    uint64_t t = fat_ms(r->written);
    return t ? t : r->local;
}
static void dates(Catalog *c, Payload *pay) {
    uint8_t *p = put32(c->work->page, c->count);
    for (unsigned i = 0; i < c->count; ++i)
        p = put64(p, c->work->row[c->work->order[i]].local);
    pay->data = c->work->page;
    pay->length = (uint32_t)(p - c->work->page);
}
#define CLIP_PREFIX "A:/PRIVATE/M4ROOT/CLIP/"
static unsigned wire_path_len(const Item *r) {
    return r->kind == MP4 ? sizeof(CLIP_PREFIX "C0000.MP4")
                          : sizeof("A:/DCIM/100MSDCF/DSC00000.JPG");
}
static const Item *other(Catalog *c, const Item *r) {
    return r->second ? c->work->row + (r->second - 1) : NULL;
}
static uint32_t record_len(Catalog *c, const Item *r) {
    const Item *pair = other(c, r);
    return 80 + 64 + wire_path_len(r) + (pair ? 64 + wire_path_len(pair) : 0);
}
static uint8_t *file_info(Catalog *c, uint8_t *p, const Item *r) {
    char path[64];
    if (!make_path(path, r, c->letter))
        return NULL;
    uint32_t n = wire_path_len(r);
    if (path[n - 1])
        return NULL;
    p = put32(p, fid(r)); /* UINT16 ID and two reserved bytes */
    p = put32(p, n);
    copy_bytes(p, path, n);
    p += n;
    p = put32(p, r->kind == JPEG ? 0x3801 : r->kind == RAW ? 0xb101 : 0xb982);
    p = put64(p, pair64(r->lo, r->hi));
    /* 32-byte local identity. No MAC, serial or real Sony UMID is exposed. */
    p = put32(p, 0x31545243);
    p = put32(p, r->id);
    p = put32(p, fnv(path, n));
    p = put32(p, r->kind);
    p = put32(p, r->created);
    p = put32(p, r->written);
    p = put64(p, pair64(r->lo, r->hi));
    zero_bytes(p, 12); /* no optional image/video/audio descriptors */
    return p + 12;
}
static uint32_t emit_record(Catalog *c, const Item *r) {
    const Item *pair = other(c, r);
    int photo = r->kind != MP4;
    uint8_t *p = c->work->page;
    p = put32(p, photo ? 1 : 4);
    p = put32(p, r->id);
    p = put32(p, photo ? digits(r->folder, 3) : 0);
    p = put32(p, photo ? digits(r->name + 4, 4) : 0);
    p = put32(p, 0);
    p = put32(p, 0);
    p = put32(p, 1);
    p = put64(p, utc(c, r->local));
    p = put64(p, utc(c, modified(r)));
    p = put64(p, r->local);
    p = put64(p, modified(r));
    p = put32(p, 0xffffffffu);
    p = put32(p, (r->attr | (pair ? pair->attr : 0)) & 1);
    p = put32(p, 0);
    p = put32(p, 0);
    p = put32(p, pair ? 2 : 1);
    p = file_info(c, p, r);
    if (p && pair)
        p = file_info(c, p, pair);
    return p && (uint32_t)(p - c->work->page) == record_len(c, r) ? (uint32_t)(p - c->work->page)
                                                                  : 0;
}
static void info_list(Catalog *c, Payload *pay, const Op *op) {
    const uint32_t *p = op->p;
    uint64_t cursor = pair64(p[0], p[1]);
    unsigned first = 0;
    while (first < c->count) {
        uint64_t t = c->work->row[c->work->order[first]].local;
        if ((p[4] ? t : utc(c, t)) > cursor)
            break;
        ++first;
    }
    unsigned n = c->count - first;
    if (p[2] && n > p[2])
        n = p[2];
    uint8_t *buf = c->work->page;
    zero_bytes(buf, 148);
    put32(buf, 100);
    put64(buf + 4, c->generated);
    /* Identifier scoped to this read-only index, no camera serial. */
    copy_bytes(buf + 12, "ILCE-7C/SD1", 11);
    put32(buf + 76, c->db);
    put64(buf + 80, c->generated);
    put32(buf + 140, 1);
    put32(buf + 144, n);
    pay->next = first;
    pay->end = first + n;
    pay->staged = pay->length = 148;
    for (unsigned i = first; i < first + n; ++i)
        pay->length += record_len(c, &c->work->row[c->work->order[i]]);
}
static int emit(Catalog *c, Payload *p, uint8_t *out, uint32_t n) {
    if (!n)
        return PTP_OK;
    if (p->file)
        return read_bytes(c, p->file, p->start + p->sent, out, n);
    if (p->data) {
        copy_bytes(out, p->data + p->sent, n);
        return PTP_OK;
    }
    while (n) {
        if (p->pos == p->staged) {
            if (p->next >= p->end)
                return PTP_ERROR;
            p->staged = emit_record(c, &c->work->row[c->work->order[p->next++]]);
            if (!p->staged)
                return PTP_ERROR;
            p->pos = 0;
        }
        uint32_t take = p->staged - p->pos;
        if (take > n)
            take = n;
        copy_bytes(out, c->work->page + p->pos, take);
        p->pos += take;
        out += take;
        n -= take;
    }
    return PTP_OK;
}

/* Extract only an existing EXIF/TIFF JPEG. Do not decode an image or follow
 * arbitrary offsets outside the selected file. The IFD must fit the prefix. */
static uint16_t u16(const uint8_t *p, int big) {
    return big ? (uint16_t)(p[0] * 256u + p[1]) : (uint16_t)(p[1] * 256u + p[0]);
}
static uint32_t u32(const uint8_t *p, int big) {
    return big ? ((uint32_t)u16(p, 1) << 16) | u16(p + 2, 1) : word(p);
}
static int preview(Catalog *c, Payload *pay, const Item *r, uint32_t which) {
    if (r->kind == MP4)
        return PTP_NO_THUMB;
    uint64_t size = pair64(r->lo, r->hi), bound = size;
    uint32_t n = size > PAGE_BYTES ? PAGE_BYTES : (uint32_t)size;
    if (n < 16)
        return PTP_NO_THUMB;
    int rc = read_bytes(c, r, 0, c->work->page, n);
    if (rc != PTP_OK)
        return rc;
    const uint8_t *b = c->work->page;
    unsigned base = 0;
    if (r->kind == JPEG) {
        if (which != 1 || u16(b, 1) != 0xffd8)
            return PTP_NO_THUMB;
        for (unsigned p = 2; p + 10 <= n && b[p] == 0xff;) {
            unsigned tag = b[p + 1], len = u16(b + p + 2, 1);
            if (tag == 0xda || tag == 0xd9 || len < 2 || len > size - p - 2)
                break;
            if (tag == 0xe1 && len >= 16 && equal((const char *)b + p + 4, "Exif\0\0", 6)) {
                base = p + 10;
                bound = p + 2 + len;
                break;
            }
            p += 2 + len;
        }
        if (!base)
            return PTP_NO_THUMB;
    }
    if (n < base + 8)
        return PTP_NO_THUMB;
    b += base;
    n -= base;
    bound -= base;
    if (bound < n)
        n = (unsigned)bound;
    int big = b[0] == 'M';
    if ((!big && b[0] != 'I') || b[1] != b[0] || u16(b + 2, big) != 42)
        return PTP_NO_THUMB;
    uint32_t pos = u32(b + 4, big);
    for (unsigned i = 0; i < 2 && pos >= 8 && pos <= n - 6; ++i) {
        unsigned fields = u16(b + pos, big);
        if (fields > 1024 || fields * 12 > n - pos - 6)
            return PTP_NO_THUMB;
        pos += 2;
        uint32_t off = 0, len = 0;
        for (unsigned k = 0; k < fields; ++k, pos += 12) {
            const uint8_t *q = b + pos;
            if (u16(q + 2, big) != 4 || u32(q + 4, big) != 1)
                continue;
            if (u16(q, big) == 0x201)
                off = u32(q + 8, big);
            if (u16(q, big) == 0x202)
                len = u32(q + 8, big);
        }
        if (i == (which == 1 ? 1u : 0u) && off >= 8 && len >= 4 && len <= MAX_PREVIEW &&
            off < bound && len <= bound - off) {
            uint8_t marker[2];
            uint64_t start = (uint64_t)base + off;
            rc = read_bytes(c, r, start, marker, 2);
            if (rc != PTP_OK)
                return rc;
            if (u16(marker, 1) != 0xffd8)
                return PTP_NO_THUMB;
            rc = read_bytes(c, r, start + len - 2, marker, 2);
            if (rc != PTP_OK)
                return rc;
            if (u16(marker, 1) != 0xffd9)
                return PTP_NO_THUMB;
            pay->file = r;
            pay->start = start;
            pay->length = len;
            return PTP_OK;
        }
        pos = u32(b + pos, big);
    }
    return PTP_NO_THUMB;
}
static int prepare_card(Catalog *c, Payload *pay, const Op *op, int *change, int force) {
    const uint32_t *p = op->p;
    if (op->code == RT_DATES || op->code == RT_INFO) {
        int is_dates = op->code == RT_DATES;
        if (is_dates ? p[0] != 1 : (p[3] != 1 || p[4] > 1))
            return PTP_PARAM;
        uint64_t now = c->reuse && c->scanned ? now_ms(c) : 0;
        int just_scanned = c->ready && c->reuse && now >= c->scanned && now &&
                           now - c->scanned <= 1500 && (!is_dates || c->reuse == 1);
        if (force || !c->ready || (!just_scanned && (is_dates || !(p[0] | p[1])))) {
            int rc = refresh(c, change);
            if (rc != PTP_OK)
                return rc;
        } else if (c->io.drive("/dev/mmca") != (uint32_t)c->letter) {
            forget(c);
            return PTP_NO_CARD;
        }
        c->reuse = is_dates ? 2 : 0;
        if (is_dates)
            dates(c, pay);
        else
            info_list(c, pay, op);
        return PTP_OK;
    }
    if ((p[1] >> 16) != 0x0100)
        return PTP_PARAM;
    const Item *r = lookup(c, p[0], (uint16_t)p[1]);
    if (!r)
        return PTP_NO_ITEM;
    if (op->code == RT_PREVIEW) {
        if (p[2] != 1 && p[2] != 2)
            return PTP_PARAM;
        return preview(c, pay, r, p[2]);
    }
    if (op->code != RT_DATA)
        return PTP_UNSUPPORTED;
    uint64_t off = pair64(p[2], p[3]), size = pair64(r->lo, r->hi);
    uint32_t n = p[4] & 0x7fffffffu;
    if (!n || off >= size || off > INT64_MAX)
        return PTP_BAD;
    pay->file = r;
    pay->start = off;
    pay->length = size - off < n ? (uint32_t)(size - off) : n;
    pay->stamp = utc(c, modified(r));
    return PTP_OK;
}
#endif
