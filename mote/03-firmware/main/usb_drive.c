#include "usb_drive.h"
#include "drv_i2c_dev.h"
#include "drv_sd.h"
#include "esp_log.h"
#include "tinyusb.h"
#include "tinyusb_default_config.h"
#include "tinyusb_msc.h"

static const char *TAG = "usbdrive";
static volatile bool s_ejected;
static tinyusb_msc_storage_handle_t s_store;

static void msc_cb(tinyusb_msc_storage_handle_t h, tinyusb_msc_event_t *e, void *arg) {
    (void)h; (void)arg;
    /* The driver gives the card back to the app ("APP" mount point) when the PC ejects it or
     * the cable goes. Mote treats that as "released". */
    if (e->id == TINYUSB_MSC_EVENT_MOUNT_COMPLETE && e->mount_point == TINYUSB_MSC_STORAGE_MOUNT_APP) {
        s_ejected = true;
        ESP_LOGI(TAG, "PC released the card");
    }
}

bool usb_drive_start(void) {
    s_ejected = false;
    sd_block(true);                         /* UI and player may not touch the card now */
    sdmmc_card_t *card = sd_card_raw();
    if (!card) { ESP_LOGE(TAG, "no card"); return false; }
    tinyusb_msc_storage_config_t sc = {
        .medium.card = card,
        .mount_point = TINYUSB_MSC_STORAGE_MOUNT_USB,
        .fat_fs = {.base_path = SD_MOUNT, .config = {.max_files = 4}},
    };
    if (tinyusb_msc_new_storage_sdmmc(&sc, &s_store) != ESP_OK) return false;
    tinyusb_msc_set_storage_callback(msc_cb, NULL);
    tinyusb_config_t tc = TINYUSB_DEFAULT_CONFIG();
    if (tinyusb_driver_install(&tc) != ESP_OK) return false;
    ESP_LOGI(TAG, "USB drive on (logs over USB are off until restart)");
    return true;
}

bool usb_drive_ejected(void) { return s_ejected; }
bool usb_vbus_present(void) { return charger_vin_good(); }
