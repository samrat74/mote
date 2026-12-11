/* USB drive mode (decision E28): the PC sees the microSD card as a USB drive (TinyUSB MSC).
 * The player must not use the card while the PC owns it. Pure state machine; the platform
 * does the actions. Planned software. Not yet built on hardware. */
#ifndef MOTE_USBMODE_H
#define MOTE_USBMODE_H
#include <stdbool.h>
#include <stdint.h>
#ifdef __cplusplus
extern "C" {
#endif
typedef enum {
    MOTE_USB_OFF,          /* normal: the player owns the card */
    MOTE_USB_CONFIRM,      /* "Use as USB drive? Centre = yes" */
    MOTE_USB_NO_CABLE,     /* asked, but no USB power: "Connect the cable" */
    MOTE_USB_STARTING,     /* platform: stop audio, unmount card, start MSC */
    MOTE_USB_ACTIVE,       /* PC owns the card: playback blocked */
    MOTE_USB_FORCE_ASK,    /* back pressed while active: "Eject on the PC first. Centre = exit anyway" */
    MOTE_USB_EJECTED,      /* PC ejected: "Safe. Centre = back to music" */
    MOTE_USB_FAILED,       /* MSC or card start failed */
    MOTE_USB_RESTART       /* platform must restart (gives the USB port back to logs/flashing) */
} mote_usb_state_t;

typedef enum {
    MOTE_USBEV_REQUEST,    /* user chose "USB drive" in Settings */
    MOTE_USBEV_CENTRE,     /* centre key on a USB screen */
    MOTE_USBEV_BACK,       /* back key on a USB screen */
    MOTE_USBEV_VBUS,       /* arg 1 = USB power present, 0 = removed */
    MOTE_USBEV_STARTED,    /* platform: MSC up */
    MOTE_USBEV_START_FAIL,
    MOTE_USBEV_EJECT,      /* PC sent eject / released the card */
    MOTE_USBEV_TICK        /* uses now_ms: message timeouts */
} mote_usb_ev_t;

typedef struct {
    mote_usb_state_t state;
    bool vbus;
    uint32_t since_ms;     /* time of the last state change */
    bool unsafe_exit;      /* left without an eject: card may need a check on the PC */
} mote_usb_t;

void mote_usb_init(mote_usb_t *u, bool vbus, uint32_t now_ms);
/* Returns true if the state changed. */
bool mote_usb_event(mote_usb_t *u, mote_usb_ev_t ev, int arg, uint32_t now_ms);
static inline bool mote_usb_blocks_card(const mote_usb_t *u) {
    return u->state >= MOTE_USB_STARTING && u->state <= MOTE_USB_EJECTED;
}
static inline bool mote_usb_shows_screen(const mote_usb_t *u) { return u->state != MOTE_USB_OFF; }
const char *mote_usb_state_str(mote_usb_state_t s);
#ifdef __cplusplus
}
#endif
#endif
