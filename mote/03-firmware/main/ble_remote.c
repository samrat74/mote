/* BLE phone remote, device side (R6.2). GATT service as in docs/ble-remote.md.
 * NimBLE (Apache-2.0). Planned software. Not yet built on hardware. */
#include "ble_remote.h"
#include "esp_log.h"
#include "freertos/FreeRTOS.h"
#include "freertos/semphr.h"
#include "host/ble_hs.h"
#include "host/util/util.h"
#include "nimble/nimble_port.h"
#include "nimble/nimble_port_freertos.h"
#include "services/gap/ble_svc_gap.h"
#include "services/gatt/ble_svc_gatt.h"
#include <string.h>
#include <sys/time.h>

void ble_store_config_init(void);   /* NimBLE bond store in NVS (no public header) */

static const char *TAG = "ble";

/* 4d4f5445-xxxx-4b8c-8c3b-602e6e0a0ef2, little-endian for NimBLE */
#define MOTE_UUID(lo) BLE_UUID128_INIT(0xf2, 0x0e, 0x0a, 0x6e, 0x2e, 0x60, 0x3b, 0x8c, 0x8c, 0x4b, lo, 0x00, 0x45, 0x54, 0x4f, 0x4d)
static const ble_uuid128_t k_svc = MOTE_UUID(0x01), k_np = MOTE_UUID(0x02), k_cmd = MOTE_UUID(0x03),
                           k_vol = MOTE_UUID(0x04), k_clock = MOTE_UUID(0x05), k_ver = MOTE_UUID(0x06);

static uint16_t s_cmd_h, s_vol_h, s_conn = BLE_HS_CONN_HANDLE_NONE;
static uint8_t s_own_addr_type, s_volume = 50;
static SemaphoreHandle_t s_mx;
static mote_ble_np_t s_np;
static bool s_np_new, s_running, s_synced;
static volatile uint32_t s_pair_code;
static volatile bool s_pair_pending;
static uint16_t s_pair_conn;

static int chr_access(uint16_t conn, uint16_t attr, struct ble_gatt_access_ctxt *ctxt, void *arg);

static const struct ble_gatt_svc_def k_svcs[] = {
    {
        .type = BLE_GATT_SVC_TYPE_PRIMARY,
        .uuid = &k_svc.u,
        .characteristics = (struct ble_gatt_chr_def[]){
            {.uuid = &k_np.u, .access_cb = chr_access, .flags = BLE_GATT_CHR_F_WRITE | BLE_GATT_CHR_F_WRITE_NO_RSP | BLE_GATT_CHR_F_WRITE_ENC},
            {.uuid = &k_cmd.u, .access_cb = chr_access, .flags = BLE_GATT_CHR_F_NOTIFY | BLE_GATT_CHR_F_READ | BLE_GATT_CHR_F_READ_ENC, .val_handle = &s_cmd_h},
            {.uuid = &k_vol.u, .access_cb = chr_access, .flags = BLE_GATT_CHR_F_READ | BLE_GATT_CHR_F_WRITE | BLE_GATT_CHR_F_NOTIFY | BLE_GATT_CHR_F_READ_ENC | BLE_GATT_CHR_F_WRITE_ENC, .val_handle = &s_vol_h},
            {.uuid = &k_clock.u, .access_cb = chr_access, .flags = BLE_GATT_CHR_F_WRITE | BLE_GATT_CHR_F_WRITE_ENC},
            {.uuid = &k_ver.u, .access_cb = chr_access, .flags = BLE_GATT_CHR_F_READ},
            {0},
        },
    },
    {0},
};

static int chr_access(uint16_t conn, uint16_t attr, struct ble_gatt_access_ctxt *ctxt, void *arg) {
    (void)conn; (void)attr; (void)arg;
    const ble_uuid_t *u = ctxt->chr->uuid;
    uint8_t buf[MOTE_BLE_NP_MAX];
    uint16_t len = 0;
    if (ctxt->op == BLE_GATT_ACCESS_OP_WRITE_CHR) {
        if (ble_hs_mbuf_to_flat(ctxt->om, buf, sizeof buf, &len) != 0) return BLE_ATT_ERR_INVALID_ATTR_VALUE_LEN;
        if (ble_uuid_cmp(u, &k_np.u) == 0) {
            mote_ble_np_t np;
            if (mote_ble_np_parse(buf, len, &np) != 0) return BLE_ATT_ERR_INVALID_ATTR_VALUE_LEN;
            xSemaphoreTake(s_mx, portMAX_DELAY); s_np = np; s_np_new = true; xSemaphoreGive(s_mx);
        } else if (ble_uuid_cmp(u, &k_vol.u) == 0) {
            if (len != 1 || buf[0] > 100) return BLE_ATT_ERR_INVALID_ATTR_VALUE_LEN;
            s_volume = buf[0];
        } else if (ble_uuid_cmp(u, &k_clock.u) == 0) {
            int64_t t; int16_t tz;
            if (mote_ble_clock_parse(buf, len, &t, &tz) != 0) return BLE_ATT_ERR_INVALID_ATTR_VALUE_LEN;
            struct timeval tv = {.tv_sec = (time_t)(t + tz * 60), .tv_usec = 0};   /* device clock = local time */
            settimeofday(&tv, NULL);
            ESP_LOGI(TAG, "clock set from phone");
        }
        return 0;
    }
    if (ctxt->op == BLE_GATT_ACCESS_OP_READ_CHR) {
        uint8_t v = 0;
        if (ble_uuid_cmp(u, &k_ver.u) == 0) v = MOTE_BLE_PROTO_VERSION;
        else if (ble_uuid_cmp(u, &k_vol.u) == 0) v = s_volume;
        return os_mbuf_append(ctxt->om, &v, 1) == 0 ? 0 : BLE_ATT_ERR_INSUFFICIENT_RES;
    }
    return BLE_ATT_ERR_UNLIKELY;
}

static void advertise(void);

static int gap_event(struct ble_gap_event *ev, void *arg) {
    (void)arg;
    switch (ev->type) {
    case BLE_GAP_EVENT_CONNECT:
        if (ev->connect.status == 0) {
            s_conn = ev->connect.conn_handle;
            ble_gap_security_initiate(s_conn);      /* bond + encrypt at once */
            /* Slow link to save power: 500-1000 ms, latency 4 (docs/ble-remote.md) */
            struct ble_gap_upd_params p = {.itvl_min = 400, .itvl_max = 800, .latency = 4,
                                           .supervision_timeout = 600, .min_ce_len = 0, .max_ce_len = 0};
            ble_gap_update_params(s_conn, &p);
        } else if (s_running) advertise();
        break;
    case BLE_GAP_EVENT_DISCONNECT:
        s_conn = BLE_HS_CONN_HANDLE_NONE;
        s_pair_pending = false;
        if (s_running) advertise();
        break;
    case BLE_GAP_EVENT_ADV_COMPLETE:
        ESP_LOGI(TAG, "advertising stopped (60 s, no phone)");
        break;
    case BLE_GAP_EVENT_PASSKEY_ACTION:
        if (ev->passkey.params.action == BLE_SM_IOACT_NUMCMP) {
            s_pair_conn = ev->passkey.conn_handle;
            s_pair_code = ev->passkey.params.numcmp;
            s_pair_pending = true;                    /* UI shows the code; centre = yes */
        }
        break;
    case BLE_GAP_EVENT_REPEAT_PAIRING: {
        /* The phone forgot the bond: delete the old one and pair again. */
        struct ble_gap_conn_desc d;
        if (ble_gap_conn_find(ev->repeat_pairing.conn_handle, &d) == 0) ble_store_util_delete_peer(&d.peer_id_addr);
        return BLE_GAP_REPEAT_PAIRING_RETRY;
    }
    default:
        break;
    }
    return 0;
}

static void advertise(void) {
    if (!s_synced) return;
    struct ble_hs_adv_fields f = {0};
    f.flags = BLE_HS_ADV_F_DISC_GEN | BLE_HS_ADV_F_BREDR_UNSUP;
    f.uuids128 = &k_svc; f.num_uuids128 = 1; f.uuids128_is_complete = 1;
    f.name = (uint8_t *)"Mote"; f.name_len = 4; f.name_is_complete = 1;
    if (ble_gap_adv_set_fields(&f) != 0) return;
    struct ble_gap_adv_params p = {.conn_mode = BLE_GAP_CONN_MODE_UND, .disc_mode = BLE_GAP_DISC_MODE_GEN,
                                   .itvl_min = 1600, .itvl_max = 1600};   /* 1 s */
    ble_gap_adv_start(s_own_addr_type, NULL, 60000, &p, gap_event, NULL);
}

static void on_sync(void) {
    ble_hs_util_ensure_addr(0);
    ble_hs_id_infer_auto(0, &s_own_addr_type);
    s_synced = true;
    advertise();
}

static void host_task(void *arg) {
    (void)arg;
    nimble_port_run();
    nimble_port_freertos_deinit();
}

bool ble_remote_start(void) {
    if (s_running) return true;
    if (!s_mx) s_mx = xSemaphoreCreateMutex();
    if (nimble_port_init() != ESP_OK) { ESP_LOGE(TAG, "nimble init failed"); return false; }
    ble_hs_cfg.sync_cb = on_sync;
    ble_hs_cfg.store_status_cb = ble_store_util_status_rr;
    ble_hs_cfg.sm_io_cap = BLE_HS_IO_DISPLAY_YESNO;   /* numeric comparison: Mote shows, centre = yes */
    ble_hs_cfg.sm_bonding = 1;
    ble_hs_cfg.sm_mitm = 1;
    ble_hs_cfg.sm_sc = 1;
    ble_hs_cfg.sm_our_key_dist = BLE_SM_PAIR_KEY_DIST_ENC | BLE_SM_PAIR_KEY_DIST_ID;
    ble_hs_cfg.sm_their_key_dist = BLE_SM_PAIR_KEY_DIST_ENC | BLE_SM_PAIR_KEY_DIST_ID;
    ble_svc_gap_init();
    ble_svc_gatt_init();
    ble_svc_gap_device_name_set("Mote");
    if (ble_gatts_count_cfg(k_svcs) != 0 || ble_gatts_add_svcs(k_svcs) != 0) { ESP_LOGE(TAG, "gatt"); return false; }
    ble_store_config_init();
    s_running = true;
    nimble_port_freertos_init(host_task);
    ESP_LOGI(TAG, "phone remote on");
    return true;
}

void ble_remote_stop(void) {
    if (!s_running) return;
    s_running = false;
    s_synced = false;
    if (s_conn != BLE_HS_CONN_HANDLE_NONE) ble_gap_terminate(s_conn, BLE_ERR_REM_USER_CONN_TERM);
    ble_gap_adv_stop();
    if (nimble_port_stop() == 0) nimble_port_deinit();
    s_conn = BLE_HS_CONN_HANDLE_NONE;
    ESP_LOGI(TAG, "phone remote off");
}

bool ble_remote_connected(void) { return s_conn != BLE_HS_CONN_HANDLE_NONE; }

void ble_remote_send_cmd(mote_blecmd_t c) {
    if (s_conn == BLE_HS_CONN_HANDLE_NONE) return;
    uint8_t v = (uint8_t)c;
    struct os_mbuf *om = ble_hs_mbuf_from_flat(&v, 1);
    if (om) ble_gatts_notify_custom(s_conn, s_cmd_h, om);
}

bool ble_remote_now_playing(mote_ble_np_t *out) {
    if (!s_mx) return false;
    xSemaphoreTake(s_mx, portMAX_DELAY);
    bool n = s_np_new;
    *out = s_np;
    s_np_new = false;
    xSemaphoreGive(s_mx);
    return n;
}

bool ble_remote_pair_pending(uint32_t *code) {
    if (s_pair_pending && code) *code = s_pair_code;
    return s_pair_pending;
}

void ble_remote_pair_answer(bool yes) {
    if (!s_pair_pending) return;
    struct ble_sm_io io = {.action = BLE_SM_IOACT_NUMCMP, .numcmp_accept = yes};
    ble_sm_inject_io(s_pair_conn, &io);
    s_pair_pending = false;
}
