/* Property and event portions of the Sony interface for slot 1 only.
 * A successful stock data callback always precedes any appended fields. */
static uint8_t *put16(uint8_t *p, uint16_t x) {
    p[0] = (uint8_t)x;
    p[1] = (uint8_t)(x >> 8);
    return p + 2;
}
static uint8_t *time_property(uint8_t *p, uint16_t code, uint64_t value) {
    p = put16(p, code);
    p = put16(p, 8); /* UINT64, read-only */
    *p++ = 0;
    *p++ = 1;
    p = put64(p, 0);
    p = put64(p, value);
    *p++ = 1; /* range */
    p = put64(p, 0);
    p = put64(p, UINT64_MAX);
    return put64(p, 1);
}
static int property_code(uint16_t code) {
    return code == 0xd1d4 || code == 0xd1d6 || code == 0xe0d9;
}
/* version, two counted UINT16 arrays. Add the slot status to the property
 * array. Leave the control codes and all original version/response data. */
static int extend_codes(uint8_t *b, int bytes, int cap) {
    if (bytes < 22 || bytes + 6 >= cap)
        return bytes;
    uint16_t version = u16(b + 12, 0);
    if (version != 200 && version != 300)
        return bytes;
    uint32_t n = word(b + 14);
    if (n > (unsigned)(bytes - 22) / 2)
        return bytes;
    unsigned end = 18 + n * 2;
    uint32_t controls = word(b + end);
    if (controls > (unsigned)(bytes - 22) / 2 || end + 4 + 2 * controls != (unsigned)bytes)
        return bytes;
    for (unsigned i = 0; i < n; ++i)
        if (property_code(u16(b + 18 + i * 2, 0)))
            return bytes;
    for (unsigned i = (unsigned)bytes; i > end; --i)
        b[i + 5] = b[i - 1];
    put32(b + 14, n + 3);
    put16(b + end, 0xd1d4);
    put16(b + end + 2, 0xd1d6);
    put16(b + end + 4, 0xe0d9);
    put32(b, (uint32_t)(bytes + 6));
    return bytes + 6;
}
static int content_event(uint16_t code, int n, uint32_t *args, uint8_t *out, int *len) {
    if (!out || !len || !args || code != RT_CHANGED || n != 2 || args[0] != 1 || !args[1] ||
        args[1] > 3)
        return PTP_ERROR;
    *len = ((EncodeEvent)(ptp_base() + 0xb79d))(out, code, n, args);
    return *len == 20 ? 0 : PTP_ERROR;
}
/* Original object/store events remain intact. Only mark the catalogue for
 * refresh. No I/O or recursive event send on the event producer thread. */
static int observe(uint16_t code, int n, uint32_t *args, uint8_t *buf, int *used) {
    int rc = ((EventCb)(remote_base() + DISPATCH_EVENT))(code, n, args, buf, used);
    if (!rc && load(&state()->active)) {
        if (code == 0xc206)
            store(&state()->exposed, 1);
        else
            __atomic_fetch_or(&state()->dirty, code == 0x4004 || code == 0x4005 ? 2u : 1u,
                              __ATOMIC_RELEASE);
    }
    return rc;
}
static void notify(State *s) {
    if (!s->notice || !permitted(s))
        return;
    uint32_t args[2] = {1, s->notice};
    s->notice = 0;
    ((SendEvent)(remote_base() + 0x695931))(RT_CHANGED, 2, args);
}
static int properties(const Op *op, uint8_t *buf, int cap, int *used, uint8_t *dma) {
    int rc = ((DataCb)(remote_base() + DISPATCH_DATA))(op, buf, cap, used, dma);
    State *s = state();
    if (rc || !op || !buf || !used || *used < 20 || *used >= cap || word(buf) != (uint32_t)*used ||
        word(buf + 4) != (((uint32_t)op->code << 16) | 2u) || word(buf + 8) != op->tx ||
        !mode_two(s))
        return rc;
    if (op->code == 0x9202) {
        *used = extend_codes(buf, *used, cap);
        return rc;
    }
    if (op->code != 0x9209 || !permitted(s) || cap - *used <= 109 || word(buf + 16) != 0 ||
        word(buf + 12) > 65532)
        return rc;
    if (!take_catalog(&s->cat))
        return rc;
    if (!permitted(s)) {
        drop_catalog(&s->cat);
        return rc;
    }
    int v3 = ((uint16_t(*)(int))(remote_base() + 0x695145))(1) == 300;
    int changed = 0;
    /* Exposure start is not write completion. Coalesce a burst and schedule
     * one check on a later property poll. Never sleep or start a thread. */
    int exposed = __atomic_exchange_n(&s->exposed, 0, __ATOMIC_ACQ_REL);
    if (exposed || s->after) {
        uint64_t now = now_ms(&s->cat);
        if (exposed && now)
            s->after = now + 2000;
        if (s->after && now >= s->after) {
            s->after = 0;
            __atomic_fetch_or(&s->dirty, 1, __ATOMIC_RELEASE);
        }
    }
    uint32_t updates = __atomic_exchange_n(&s->dirty, 0, __ATOMIC_ACQ_REL);
    if (updates) {
        int before = s->cat.ready;
        if (updates & 2)
            forget(&s->cat);
        int result = refresh(&s->cat, &changed);
        /* A cold RTC service or temporary allocation failure may precede
         * the first list. At most two further host polls. Never rewalk a
         * full or over-limit card, sleep, or start a background task. */
        if (result == PTP_BUSY && !s->cat.steps && s->retry_budget) {
            --s->retry_budget;
            __atomic_fetch_or(&s->dirty, 1, __ATOMIC_RELEASE);
        }
        if (result == PTP_OK)
            s->cat.reuse = 1;
        if (result != PTP_OK && before)
            changed = 3;
        if (changed)
            s->notice = changed;
    }
    if (!permitted(s)) {
        drop_catalog(&s->cat);
        return rc;
    }
    /* A differential property request without an update stays untouched. */
    if (v3 && op->count && op->p[0] == 1 && !s->notice) {
        drop_catalog(&s->cat);
        return rc;
    }
    uint8_t *p = buf + *used;
    p = put16(p, 0xd1d4);
    p = put16(p, 2); /* UINT8 enum, slot list availability */
    *p++ = 0;
    *p++ = 1;
    *p++ = 0;
    *p++ = (uint8_t)s->cat.ready;
    *p++ = 2;
    p = put16(p, 2);
    *p++ = 0;
    *p++ = 1;
    if (v3)
        p = put16(p, 0);
    p = time_property(p, 0xd1d6, s->cat.generated);
    p = time_property(p, 0xe0d9, s->cat.updated);
    *used = (int)(p - buf);
    put32(buf + 12, word(buf + 12) + 3);
    put32(buf, (uint32_t)*used);
    drop_catalog(&s->cat);
    notify(s);
    return rc;
}
