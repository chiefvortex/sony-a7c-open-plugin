/* Private copies of both PTP worker vectors. Restore before Sony unregisters
 * the worker. Refuse other providers, incompatible layouts and duplicate codes. */
static int vector_count(uintptr_t addr, uintptr_t data, uint32_t stride) {
    const uintptr_t *v = (const uintptr_t *)addr;
    if (!data || v[0] != data || v[1] <= data || v[1] > v[2] ||
        v[1] - data > (MAX_STOCK + 1) * stride)
        return -1;
    for (int i = 0; i <= MAX_STOCK; ++i)
        if (v[1] - data == (uint32_t)(i + 1) * stride)
            return i;
    return -1;
}
static int waiting_for_host(void) {
    const uint32_t *manager = (const uint32_t *)(ptp_base() + PTP_MANAGER);
    uint32_t owner = load(manager + 4);
    return owner && load(manager + 2) && load(manager) == PTP_WAIT_CMD &&
           owner == (uintptr_t)worker() && !query(IS_OPEN) && !query(GET_MODE) &&
           !query(CONNECTED) && query(MEDIA_ENABLED);
}
static int install_tables(State *s, int late) {
    uintptr_t b = remote_base();
    Worker *w = worker();
    if (!load(&s->enabled) || !w)
        return 0;
    Handler *tab = w->table;
    Event *events = w->events;
    if (tab == s->extended || events == s->events)
        return assigned(s);
    int n = vector_count(b + OP_VEC, (uintptr_t)tab, sizeof(Handler));
    int m = vector_count(b + EVENT_VEC, (uintptr_t)events, sizeof(Event));
    if (n < 5 || m < 1 || tab[n].code || events[m].code)
        return 0;
    unsigned seen = 0;
    for (int i = 0; i < n; ++i) {
        const Handler *h = tab + i;
        if (!h->code || (h->code >= RT_DESC && h->code <= RT_PREVIEW) || h->direction > 2 ||
            (uintptr_t)h->command != b + 0x6aebfd ||
            (uintptr_t)h->response != b + DISPATCH_RESULT ||
            (uintptr_t)h->data != (h->direction ? b + DISPATCH_DATA : 0))
            return 0;
        if (h->code == 0x1001 && h->direction == 2)
            seen |= 1;
        if (h->code == 0x9207 && h->direction == 1)
            seen |= 2;
        if (h->code == 0x9209 && h->direction == 2)
            seen |= 4;
        if (h->code == 0x9210 && h->direction == 0)
            seen |= 8;
        if (h->code == 0x9202 && h->direction == 2)
            seen |= 16;
    }
    if (seen != 31)
        return 0;
    for (int i = 0; i < m; ++i)
        if (!events[i].code || events[i].code == RT_CHANGED ||
            (uintptr_t)events[i].send != b + DISPATCH_EVENT)
            return 0;
    copy_bytes(s->extended, tab, n * sizeof(Handler));
    for (int i = 0; i < n; ++i) {
        Handler *h = s->extended + i;
        if (h->code == 0x9210)
            h->response = open_result;
        if (h->code == 0x9209 || h->code == 0x9202)
            h->data = properties;
    }
    for (int j = 0; j < 5; ++j) {
        Handler *h = s->extended + n + j;
        h->code = RT_DESC + j;
        h->reserved = 0;
        h->direction = 2;
        h->command = command;
        h->data = data_phase;
        h->response = response;
    }
    zero_bytes(s->extended + n + 5, sizeof(Handler));
    copy_bytes(s->events, events, m * sizeof(Event));
    for (int i = 0; i < m; ++i) {
        Event *e = s->events + i;
        if (e->code == 0x4004 || e->code == 0x4005 || e->code == 0xc201 || e->code == 0xc202 ||
            e->code == 0xc206)
            e->send = observe;
    }
    s->events[m].code = RT_CHANGED;
    s->events[m].reserved = 0;
    s->events[m].send = content_event;
    zero_bytes(s->events + m + 1, sizeof(Event));
    if (!load(&s->enabled) || (late && (!waiting_for_host() || w != worker())))
        return 0;
    s->worker = w;
    s->original = tab;
    s->old_events = events;
    Event *expected = events;
    if (!__atomic_compare_exchange_n(&w->events, &expected, s->events, 0, __ATOMIC_ACQ_REL,
                                     __ATOMIC_ACQUIRE))
        return 0;
    Handler *expected_op = tab;
    if (__atomic_compare_exchange_n(&w->table, &expected_op, s->extended, 0, __ATOMIC_ACQ_REL,
                                    __ATOMIC_ACQUIRE))
        return 1;
    expected = s->events;
    (void)__atomic_compare_exchange_n(&w->events, &expected, events, 0, __ATOMIC_ACQ_REL,
                                      __ATOMIC_ACQUIRE);
    return 0;
}
static int publish(State *s, int late) {
    if (__atomic_exchange_n(&s->publishing, 1, __ATOMIC_ACQUIRE))
        return 0;
    int rc = install_tables(s, late);
    store(&s->publishing, 0);
    return rc;
}
static void withdraw(State *s) {
    store(&s->active, 0);
    store(&s->pending, 0);
    if (!s->worker || !s->original)
        return;
    Worker *w = worker();
    if (w && w == s->worker) {
        Handler *expected = s->extended;
        (void)__atomic_compare_exchange_n(&w->table, &expected, s->original, 0, __ATOMIC_RELEASE,
                                          __ATOMIC_RELAXED);
        Event *ee = s->events;
        (void)__atomic_compare_exchange_n(&w->events, &ee, s->old_events, 0, __ATOMIC_RELEASE,
                                          __ATOMIC_RELAXED);
    }
    s->worker = NULL;
    s->original = NULL;
    s->old_events = NULL;
}
static void usb_start(void *fsm, int event, void *ctx) {
    State *s = state();
    store(&s->usb_live, 1);
    store(&s->active, 0);
    store(&s->pending, 0);
    (void)publish(s, 0);
    ((Action)(remote_base() + STOCK_SICD))(fsm, event, ctx);
}
static void usb_enter(void *fsm, int event, void *ctx) {
    State *s = state();
    store(&s->active, 0);
    ((Action)(remote_base() + STOCK_ENTRY))(fsm, event, ctx);
    if (mode_two(s)) {
        forget(&s->cat);
        s->session = query(GET_SID);
        s->tx = s->rc = s->phase = s->notice = 0;
        s->retry_budget = 2;
        s->after = 0;
        store(&s->exposed, 0);
        store(&s->dirty, 1);
        store(&s->active, 1);
    }
}
static void usb_exit(void *fsm, int event, void *ctx) {
    /* A host may close and open again on the same physical USB link.
     * End access now. Keep GetDeviceInfo accurate until USB actually stops.
     * usb_enter() discards the index and requires a fresh activation. */
    State *s = state();
    store(&s->active, 0);
    store(&s->pending, 0);
    ((Action)(remote_base() + STOCK_EXIT))(fsm, event, ctx);
}
static void usb_stop(void *fsm, int event, void *ctx) {
    State *s = state();
    store(&s->usb_live, 1);
    withdraw(s);
    ((Action)(remote_base() + STOCK_STOP))(fsm, event, ctx);
    release_catalog(&s->cat);
    store(&s->usb_live, 0);
}
