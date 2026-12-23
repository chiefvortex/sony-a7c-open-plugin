/* Keep the real command check and normal Remote connection policy. Mode 2
 * has Remote as its control half. Only a new successful Remote open can own
 * this extra transfer state. The firmware closes both with CloseSession. */
static int open_result(const Op *op, uint8_t *buf, int cap, int *used) {
    State *s = state();
    ResultCb original = (ResultCb)(remote_base() + DISPATCH_RESULT);
    if (!op || !buf || !used || cap < 12)
        return PTP_ERROR;
    if (op->code != 0x9210 || op->count != 2 || !op->p[0] || op->p[1] != 2 || !assigned(s) ||
        !query(MEDIA_ENABLED) || query(IS_OPEN) || query(GET_MODE))
        return original(op, buf, cap, used);
    Op remote;
    copy_bytes(&remote, op, sizeof(remote));
    remote.p[1] = 0;
    int res = original(&remote, buf, cap, used);
    if (res || *used != 12 || word(buf) != 12 || word(buf + 4) != 0x20010003u ||
        word(buf + 8) != op->tx)
        return res;
    uint32_t expected = 0;
    if (assigned(s) && query(IS_OPEN) && query(GET_SID) == op->p[0] &&
        __atomic_compare_exchange_n((uint32_t *)(remote_base() + MODE), &expected, 2, 0,
                                    __ATOMIC_ACQ_REL, __ATOMIC_ACQUIRE)) {
        /* CloseSession and a new open can reuse an ID on one cable. The
         * next activation must be observed before any transfer is valid. */
        store(&s->active, 0);
        forget(&s->cat);
        store(&s->pending, op->p[0]);
        return 0;
    }
    *used = ((EncodeResponse)(ptp_base() + 0xb731))(buf, PTP_BUSY, op->tx);
    return *used == 12 ? 0 : PTP_ERROR;
}

static int description(Payload *p, uint32_t kind) {
    static const uint8_t device[] =
        "<?xml version=\"1.0\" encoding=\"UTF-8\"?>"
        "<root xmlns=\"urn:schemas-upnp-org:device-1-0\">"
        "<specVersion><major>1</major><minor>0</minor></specVersion><device>"
        "<deviceType>urn:schemas-upnp-org:device:Basic:1</deviceType>"
        "<friendlyName>ILCE-7C</friendlyName><manufacturer>Sony Corporation</manufacturer>"
        "<modelDescription>SonyRemoteCamera</modelDescription><modelName>SonyImagingDevice</"
        "modelName>"
        "<serviceList><service>"
        "<serviceType>urn:schemas-sony-com:service:DigitalImaging:1</serviceType>"
        "<serviceId>urn:schemas-sony-com:serviceId:DigitalImaging</serviceId>"
        "<SCPDURL>/DigitalImagingDesc.xml</SCPDURL>"
        "</service></serviceList></device></root>";
    static const uint8_t imaging[] =
        "<?xml version=\"1.0\" encoding=\"UTF-8\"?>"
        "<scpd xmlns=\"urn:schemas-upnp-org:service-1-0\">"
        "<specVersion><major>1</major><minor>0</minor></specVersion>"
        "<serviceStateTable><stateVariable sendEvents=\"no\">"
        "<name>X_DigitalImagingDeviceInfo</name><dataType>string</dataType>"
        "</stateVariable></serviceStateTable><X_DigitalImagingDeviceInfo>"
        "<X_DeviceInfo><X_ModelName>ILCE-7C</X_ModelName>"
        "<X_FirmwareVersion>2.00</X_FirmwareVersion><X_ServerType>PC Remote</X_ServerType>"
        "</X_DeviceInfo><X_PTP_Information>"
        "<X_PTP_Versions>3.00</X_PTP_Versions>"
        "<X_PTP_RemoteControlSupport>Enable</X_PTP_RemoteControlSupport>"
        "<X_PTP_MediaServerSupport>Enable</X_PTP_MediaServerSupport>"
        "<X_PTP_ContentsTransferSupport>Enable</X_PTP_ContentsTransferSupport>"
        "</X_PTP_Information></X_DigitalImagingDeviceInfo></scpd>";
    if (kind != 1 && kind != 2)
        return PTP_PARAM;
    p->data = kind == 1 ? device : imaging;
    p->length = kind == 1 ? sizeof(device) - 1 : sizeof(imaging) - 1;
    return PTP_OK;
}
static int allowed(State *s, uint16_t code) {
    if (code == RT_DESC)
        return assigned(s) && query(MEDIA_ENABLED) ? PTP_OK : PTP_UNSUPPORTED;
    if (permitted(s))
        return PTP_OK;
    return query(IS_OPEN) ? PTP_DENIED : PTP_CLOSED;
}
static int command(const Op *op, const uint8_t *packet, int size) {
    State *s = state();
    zero_bytes(&s->pay, sizeof(s->pay));
    s->phase = 1;
    s->tx = op ? op->tx : 0;
    s->code = op ? op->code : 0;
    s->rc = PTP_BAD;
    if (!op || !packet || op->code < RT_DESC || op->code > RT_PREVIEW)
        return 0;
    unsigned n = op->code == RT_PREVIEW ? 3 : (op->code < RT_INFO ? 1 : 5);
    if (op->count != n || size != (int)(12 + 4 * n) || word(packet) != (uint32_t)size ||
        word(packet + 4) != (((uint32_t)op->code << 16) | 1u) || word(packet + 8) != op->tx)
        return 0;
    for (unsigned i = 0; i < n; ++i)
        if (word(packet + 12 + 4 * i) != op->p[i])
            return 0;
    s->rc = allowed(s, op->code);
    if (s->rc == PTP_OK && op->code != RT_DESC)
        s->rc = ((CheckHeader)(ptp_base() + 0xb59b))(op, (uint16_t)s->session, n);
    return 0;
}
/* Sony's USB engine calls data again iff the previous buffer was full.
 * Framing is emitted once for the whole requested byte range. */
static int data_locked(const Op *op, uint8_t *buf, int cap, int *used, uint8_t *dma) {
    (void)dma;
    State *s = state();
    if (!op || !buf || !used || cap < 12 || (s->phase != 1 && s->phase != 2))
        return PTP_ERROR;
    int first = s->phase == 1;
    if (s->tx != op->tx || s->code != op->code)
        s->rc = PTP_BAD;
    if (s->rc == PTP_OK)
        s->rc = allowed(s, op->code);
    Payload *p = &s->pay;
    if (first && s->rc == PTP_OK) {
        int change = 0;
        int list = op->code == RT_DATES || op->code == RT_INFO;
        uint32_t updates = list ? __atomic_exchange_n(&s->dirty, 0, __ATOMIC_ACQ_REL) : 0;
        int before = s->cat.ready;
        if (updates & 2)
            forget(&s->cat);
        s->rc = op->code == RT_DESC ? description(p, op->p[0])
                                    : prepare_card(&s->cat, p, op, &change, updates != 0);
        if (s->rc != PTP_OK && updates)
            __atomic_fetch_or(&s->dirty, updates, __ATOMIC_RELEASE);
        if (before && !s->cat.ready)
            change = 3;
        if (change)
            s->notice = change;
    }
    unsigned header = first ? 12 : 0, room = (uint32_t)cap - header;
    unsigned n = p->length - p->sent;
    if (n > room)
        n = room;
    if (s->rc == PTP_OK && op->code != RT_DESC && (load(&s->dirty) & 2))
        s->rc = PTP_NO_ITEM;
    if (s->rc == PTP_OK)
        s->rc = emit(&s->cat, p, buf + header, n);
    if (s->rc == PTP_OK && op->code != RT_DESC && (load(&s->dirty) & 2))
        s->rc = PTP_NO_ITEM;
    if (s->rc == PTP_OK)
        s->rc = allowed(s, op->code);
    if (s->rc != PTP_OK) {
        /* A failure after the header ends the data phase short. The result
         * code requires the client to discard the whole transaction. */
        n = 0;
        if (first)
            p->length = 0;
    }
    *used = (int)(header + n);
    p->sent += n;
    s->phase = *used == cap ? 2 : 3;
    if (first && ((EncodeData)(ptp_base() + 0xb767))(buf, op->code, p->length + 12, op->tx) != 12)
        return PTP_ERROR;
    return 0;
}
static int data_phase(const Op *op, uint8_t *buf, int cap, int *used, uint8_t *dma) {
    Catalog *c = &state()->cat;
    if (!take_catalog(c))
        return PTP_BUSY;
    int rc = data_locked(op, buf, cap, used, dma);
    drop_catalog(c);
    return rc;
}
static int response(const Op *op, uint8_t *buf, int cap, int *used) {
    if (!op || !buf || !used || cap < 12)
        return PTP_ERROR;
    State *s = state();
    int rc = s->rc;
    if (s->tx != op->tx || s->code != op->code || s->phase != 3 || !rc)
        rc = PTP_ERROR;
    if (rc == PTP_OK && s->pay.sent != s->pay.length)
        rc = PTP_ERROR;
    if (rc == PTP_OK)
        rc = allowed(s, op->code);
    if (rc == PTP_OK && op->code != RT_DESC && (load(&s->dirty) & 2))
        rc = PTP_NO_ITEM;
    uint32_t stamp[2] = {(uint32_t)s->pay.stamp, (uint32_t)(s->pay.stamp >> 32)};
    int n = rc == PTP_OK && op->code == RT_DATA ? 2 : 0;
    if (cap < 12 + 4 * n) {
        rc = PTP_ERROR;
        n = 0;
    }
    *used = ((EncodeParams)(ptp_base() + 0xb6d3))(buf, (uint16_t)rc, op->tx, n, stamp);
    s->phase = s->tx = s->code = s->rc = 0;
    return *used == 12 + 4 * n ? 0 : PTP_ERROR;
}
