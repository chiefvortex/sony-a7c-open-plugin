/* Host-side test of rt_core.h. All directory entries and file data live in memory. */
#include "rt_core.h"
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

enum { SIZE = 65541, DATE = (20 << 9) | (1 << 5) | 1 }; /* 2000-01-01, local */
static const uint64_t midnight = UINT64_C(946684800000);
static unsigned file_count = 3, index_in_dir, position, opens;
static int zone = 540, daylight, changed;
static char filename[16];
static void *root;

/* Independent little-endian encoder/decoder: mocks and assertions must not share
 * the code under test's put32/word, or a consistent byte-order bug stays green. */
static void put_le32(uint8_t *p, uint32_t x) {
    for (int i = 0; i < 4; ++i)
        p[i] = (uint8_t)(x >> (8 * i));
}
static uint32_t get_le32(const uint8_t *p) {
    uint32_t x = 0;
    for (int i = 3; i >= 0; --i)
        x = (x << 8) | p[i];
    return x;
}

static int rtc(uint32_t command, CameraClock *msg) {
    assert(command == 0x0090013d && msg->bytes == sizeof(*msg) && msg->command == 2);
    msg->year = 2000;
    msg->month = msg->day = 1;
    msg->zone = zone;
    msg->daylight = daylight;
    return 0;
}

static uint32_t drive(const char *path) {
    assert(!strcmp(path, "/dev/mmca"));
    return 'B';
}

static int next(void *fb) {
    if (fb == root || index_in_dir >= file_count)
        return 2;
    /* The first two files are a RAW+JPEG pair. All rows share a FAT timestamp. */
    unsigned i = index_in_dir++;
    assert(i <= MAX_FILES);
    snprintf(filename, sizeof(filename), "DSC0%04u.%s", i ? i : 1, i ? "JPG" : "ARW");
    const char *name = filename;
    memcpy(fb, &name, sizeof(name));
    uint8_t *p = fb;
    put_le32(p + 8, SIZE);
    put_le32(p + 12, 0);
    put_le32(p + 16, DATE);
    put_le32(p + 20, DATE);
    p[0x26] = 0x20;
    return 0;
}

static int first(const char *path, uint32_t flags, void *fb) {
    assert(flags == 0x80);
    if (!strcmp(path, "B:/DCIM/*")) {
        root = fb;
        const char *dir = "100MSDCF";
        memcpy(fb, &dir, sizeof(dir));
        ((uint8_t *)fb)[0x26] = 0x10;
        return 0;
    }
    if (!strcmp(path, "B:/PRIVATE/M4ROOT/CLIP/*"))
        return 2;
    assert(!strcmp(path, "B:/DCIM/100MSDCF/*"));
    index_in_dir = 0;
    return next(fb);
}

static int file_stat(const char *path, void *out) {
    assert(!strcmp(path, "B:/DCIM/100MSDCF/DSC00001.ARW"));
    uint8_t *p = out;
    put_le32(p, SIZE);
    put_le32(p + 8, DATE);
    put_le32(p + 12, DATE + changed);
    return 0;
}

static int file_open(const char *path, uint32_t *handle, int mode) {
    assert(!strcmp(path, "B:/DCIM/100MSDCF/DSC00001.ARW") && mode == 1 && !opens);
    *handle = 7;
    position = 0;
    ++opens;
    return 0;
}

static int seek(uint32_t handle, int64_t offset, int origin, uint64_t *out) {
    assert(handle == 7 && opens && origin == 0 && offset >= 0 && offset < SIZE);
    *out = position = (unsigned)offset;
    return 0;
}

static int read_data(uint32_t handle, void *out, int32_t bytes) {
    assert(handle == 7 && opens && bytes > 0 && bytes <= CHUNK && position + bytes <= SIZE);
    assert(!((uintptr_t)out & 63));
    for (int32_t i = 0; i < bytes; ++i)
        ((uint8_t *)out)[i] = (uint8_t)position++;
    return bytes;
}

static int file_close(uint32_t handle) {
    assert(handle == 7 && opens);
    --opens;
    return 0;
}

static uint64_t get64(const uint8_t *p) {
    return get_le32(p) | ((uint64_t)get_le32(p + 4) << 32);
}

int main(void) {
    Catalog c = {.io = {drive, first, next, file_stat, file_open, read_data, seek, file_close},
                 .clock_query = rtc,
                 .allocate = calloc,
                 .dispose = free};
    assert(classify(CLIPS, "C0001.MP4", 0x20) == MP4);
    assert(!classify(FILES, "DSC00001.JPG", 2));
    assert(!classify(FILES, "DSC00001.TXT", 0));
    assert(fat_ms(DATE) == midnight && !fat_ms((120u << 9) | (2u << 5) | 29u));

    int change;
    Payload pay = {0};
    Op op = {.code = RT_DATES, .p = {1}};
    assert(prepare_card(&c, &pay, &op, &change, 0) == PTP_OK);
    assert(c.files == 3 && c.count == 2 && get_le32(pay.data) == 2 && pay.length == 20);
    assert(get64(pay.data + 4) == midnight && get64(pay.data + 12) == midnight + 1);
    assert(utc(&c, midnight) == midnight - 540 * 60000);

    /* Split the metadata stream across both header and record boundaries. */
    op = (Op){.code = RT_INFO, .p = {0, 0, 0, 1, 1}};
    pay = (Payload){0};
    assert(prepare_card(&c, &pay, &op, &change, 0) == PTP_OK);
    uint8_t buffer[CHUNK + 13];
    assert(pay.length <= sizeof(buffer));
    while (pay.sent < pay.length) {
        uint32_t part = pay.length - pay.sent;
        if (part > 35)
            part = 35;
        assert(emit(&c, &pay, buffer + pay.sent, part) == PTP_OK);
        pay.sent += part;
    }
    assert(get_le32(buffer + 144) == 2 && get64(buffer + 148 + 28) == midnight - 540 * 60000);
    assert(get64(buffer + 148 + 44) == midnight);
    uint32_t id = get_le32(buffer + 148 + 4); /* first record's serialized id */
    assert(lookup(&c, id, 1)->kind == JPEG && lookup(&c, id, 2)->kind == RAW);
    assert(!lookup(&c, id, 3));
    op.p[0] = (uint32_t)midnight;
    op.p[1] = (uint32_t)(midnight >> 32);
    pay = (Payload){0};
    assert(prepare_card(&c, &pay, &op, &change, 0) == PTP_OK && get_le32(c.work->page + 144) == 1);

    op = (Op){.code = RT_DATA, .p = {id, 0x01000002, 17, 0, sizeof(buffer)}};
    pay = (Payload){0};
    assert(prepare_card(&c, &pay, &op, &change, 0) == PTP_OK && pay.length == sizeof(buffer));
    assert(emit(&c, &pay, buffer, pay.length) == PTP_OK && !opens);
    for (unsigned i = 0; i < sizeof(buffer); ++i)
        assert(buffer[i] == (uint8_t)(i + 17));
    changed = 1;
    assert(emit(&c, &pay, buffer, 1) == PTP_NO_ITEM && !opens);
    changed = 0;
    op.p[2] = SIZE - 1;
    assert(prepare_card(&c, &pay, &op, &change, 0) == PTP_OK && pay.length == 1);
    op.p[2] = SIZE;
    assert(prepare_card(&c, &pay, &op, &change, 0) == PTP_BAD);

    forget(&c);
    zone = -300;
    daylight = 60;
    file_count = MAX_FILES;
    assert(refresh(&c, &change) == PTP_OK && c.files == MAX_FILES);
    assert(utc(&c, midnight) == midnight + 240 * 60000);
    ++file_count;
    assert(refresh(&c, &change) == PTP_BUSY && !c.ready && !c.count);
    zone = 1;
    assert(refresh(&c, &change) == PTP_BUSY && !c.ready && !c.steps);
    release_catalog(&c);
    assert(!c.work && !opens);
    puts("PASS paired files, date cursors, streamed metadata, ranged reads, time zones and file "
         "limit");
    return 0;
}
