/* mote_hal.h: the ONLY interface between mote_ui and the platform (interfaces.md 2).
 * Adopted from the P5 stub (10 Dec 2026): the first four functions are the same, so the P5
 * simulator links unchanged. The rest have weak no-op defaults in mote_hal_weak.c.
 * Firmware: main/hal_esp.c. Simulator: 05-tools/sim/main_headless.c. */
#ifndef MOTE_HAL_H
#define MOTE_HAL_H
#include <stdint.h>
#include <stddef.h>
#include <stdbool.h>
#ifdef __cplusplus
extern "C" {
#endif
#define MOTE_W 128
#define MOTE_H 128

/* Key map (Claude default, review 16 Jan): centre = select, SIDE1 = back/menu,
 * SIDE2 = play/pause, SIDE3 = next track (long press: trip-mode off is handled by the platform). */
typedef enum { MOTE_KEY_NONE, MOTE_KEY_CENTRE, MOTE_KEY_SIDE1, MOTE_KEY_SIDE2, MOTE_KEY_SIDE3,
               MOTE_WHEEL_CW, MOTE_WHEEL_CCW } mote_key_t;

/* ---- P5 stub functions (unchanged) ---- */
void mote_hal_flush(int x1, int y1, int x2, int y2, const uint16_t *px); /* RGB565 area */
mote_key_t mote_hal_poll_key(void);                                       /* next event or NONE */
uint32_t mote_hal_ms(void);
int mote_hal_read_file(const char *path, void *buf, size_t max);          /* bytes, or -1 */

/* ---- added by P3 (weak defaults exist) ---- */
int mote_hal_write_file(const char *path, const void *buf, size_t len);   /* 0 ok, -1 error */
/* Calls cb for each entry name in dir (no path). Returns count, or -1. */
int mote_hal_list_dir(const char *dir, void (*cb)(const char *name, bool is_dir, void *ctx), void *ctx);
int32_t mote_hal_today(void);                                             /* day number (days since 1970) */

typedef enum {
    MOTE_ACT_ACTIVITY,       /* any input: power manager resets the screen timer */
    MOTE_ACT_APP,            /* arg = mote_app_t (mote_power.h) */
    MOTE_ACT_PLAY_PLAYLIST,  /* str = card path of the .m3u8 */
    MOTE_ACT_PLAY_PAUSE, MOTE_ACT_NEXT, MOTE_ACT_PREV,
    MOTE_ACT_VOLUME,         /* arg = 0..30 */
    MOTE_ACT_CONFIG,         /* settings changed: platform reads mote_ui_config() and saves it */
    MOTE_ACT_BROWN_NOISE,    /* arg = 1 on, 0 off */
    MOTE_ACT_HAPTIC,         /* arg = effect id (DRV2605L library) */
    MOTE_ACT_USB_DRIVE,      /* user asked for USB drive mode (E28) */
    MOTE_ACT_USB_KEY,        /* key on the USB screen: arg 0 = centre, 1 = back */
    MOTE_ACT_PAIR_ANSWER     /* BLE numeric comparison: arg 1 = yes, 0 = no */
} mote_action_t;
void mote_hal_action(mote_action_t a, int32_t arg, const char *str);
#ifdef __cplusplus
}
#endif
#endif
