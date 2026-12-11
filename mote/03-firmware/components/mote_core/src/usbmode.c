#include "mote_usbmode.h"

void mote_usb_init(mote_usb_t *u, bool vbus, uint32_t now) {
    u->state = MOTE_USB_OFF; u->vbus = vbus; u->since_ms = now; u->unsafe_exit = false;
}

static void go(mote_usb_t *u, mote_usb_state_t s, uint32_t now) { u->state = s; u->since_ms = now; }

bool mote_usb_event(mote_usb_t *u, mote_usb_ev_t ev, int arg, uint32_t now) {
    mote_usb_state_t old = u->state;
    if (ev == MOTE_USBEV_VBUS) u->vbus = arg != 0;
    switch (u->state) {
    case MOTE_USB_OFF:
        if (ev == MOTE_USBEV_REQUEST) go(u, u->vbus ? MOTE_USB_CONFIRM : MOTE_USB_NO_CABLE, now);
        break;
    case MOTE_USB_NO_CABLE:
        if (ev == MOTE_USBEV_VBUS && u->vbus) go(u, MOTE_USB_CONFIRM, now);
        else if (ev == MOTE_USBEV_BACK || ev == MOTE_USBEV_CENTRE) go(u, MOTE_USB_OFF, now);
        else if (ev == MOTE_USBEV_TICK && now - u->since_ms >= 30000) go(u, MOTE_USB_OFF, now);
        break;
    case MOTE_USB_CONFIRM:
        if (ev == MOTE_USBEV_CENTRE) go(u, u->vbus ? MOTE_USB_STARTING : MOTE_USB_NO_CABLE, now);
        else if (ev == MOTE_USBEV_BACK) go(u, MOTE_USB_OFF, now);
        else if (ev == MOTE_USBEV_VBUS && !u->vbus) go(u, MOTE_USB_NO_CABLE, now);
        else if (ev == MOTE_USBEV_TICK && now - u->since_ms >= 30000) go(u, MOTE_USB_OFF, now);
        break;
    case MOTE_USB_STARTING:
        if (ev == MOTE_USBEV_STARTED) go(u, MOTE_USB_ACTIVE, now);
        else if (ev == MOTE_USBEV_START_FAIL) go(u, MOTE_USB_FAILED, now);
        else if (ev == MOTE_USBEV_VBUS && !u->vbus) { u->unsafe_exit = false; go(u, MOTE_USB_RESTART, now); }
        break;
    case MOTE_USB_ACTIVE:
    case MOTE_USB_FORCE_ASK:
        if (ev == MOTE_USBEV_EJECT) go(u, MOTE_USB_EJECTED, now);
        else if (ev == MOTE_USBEV_VBUS && !u->vbus) { u->unsafe_exit = true; go(u, MOTE_USB_RESTART, now); }
        else if (u->state == MOTE_USB_ACTIVE && ev == MOTE_USBEV_BACK) go(u, MOTE_USB_FORCE_ASK, now);
        else if (u->state == MOTE_USB_FORCE_ASK) {
            if (ev == MOTE_USBEV_CENTRE) { u->unsafe_exit = true; go(u, MOTE_USB_RESTART, now); }
            else if (ev == MOTE_USBEV_BACK || (ev == MOTE_USBEV_TICK && now - u->since_ms >= 10000))
                go(u, MOTE_USB_ACTIVE, now);
        }
        break;
    case MOTE_USB_EJECTED:
        if (ev == MOTE_USBEV_CENTRE || ev == MOTE_USBEV_BACK || (ev == MOTE_USBEV_VBUS && !u->vbus))
            go(u, MOTE_USB_RESTART, now);
        break;
    case MOTE_USB_FAILED:
        if (ev == MOTE_USBEV_CENTRE || ev == MOTE_USBEV_BACK || (ev == MOTE_USBEV_TICK && now - u->since_ms >= 5000))
            go(u, MOTE_USB_RESTART, now);   /* the card was unmounted: restart remounts it cleanly */
        break;
    case MOTE_USB_RESTART:
        break;
    }
    return old != u->state;
}

const char *mote_usb_state_str(mote_usb_state_t s) {
    static const char *n[] = {"off", "confirm", "no-cable", "starting", "active", "force-ask", "ejected", "failed", "restart"};
    return (unsigned)s < sizeof n / sizeof n[0] ? n[s] : "?";
}
