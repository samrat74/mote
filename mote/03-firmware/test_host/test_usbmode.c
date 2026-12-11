#include "mtest.h"
#include "mote_usbmode.h"
int main(void) {
    mote_usb_t u;
    /* happy path: cable in, confirm, start, PC ejects, centre -> restart */
    mote_usb_init(&u, true, 0);
    CHECK(!mote_usb_blocks_card(&u)); CHECK(!mote_usb_shows_screen(&u));
    CHECK(mote_usb_event(&u, MOTE_USBEV_REQUEST, 0, 1)); CHECK_EQ(u.state, MOTE_USB_CONFIRM);
    CHECK(!mote_usb_blocks_card(&u));
    mote_usb_event(&u, MOTE_USBEV_CENTRE, 0, 2); CHECK_EQ(u.state, MOTE_USB_STARTING); CHECK(mote_usb_blocks_card(&u));
    mote_usb_event(&u, MOTE_USBEV_STARTED, 0, 3); CHECK_EQ(u.state, MOTE_USB_ACTIVE);
    mote_usb_event(&u, MOTE_USBEV_TICK, 0, 999999); CHECK_EQ(u.state, MOTE_USB_ACTIVE);   /* no timeout while active */
    mote_usb_event(&u, MOTE_USBEV_EJECT, 0, 1000000); CHECK_EQ(u.state, MOTE_USB_EJECTED); CHECK(mote_usb_blocks_card(&u));
    mote_usb_event(&u, MOTE_USBEV_CENTRE, 0, 1000001); CHECK_EQ(u.state, MOTE_USB_RESTART); CHECK(!u.unsafe_exit);
    /* no cable: wait for it, then confirm */
    mote_usb_init(&u, false, 0);
    mote_usb_event(&u, MOTE_USBEV_REQUEST, 0, 1); CHECK_EQ(u.state, MOTE_USB_NO_CABLE);
    mote_usb_event(&u, MOTE_USBEV_VBUS, 1, 2); CHECK_EQ(u.state, MOTE_USB_CONFIRM);
    mote_usb_event(&u, MOTE_USBEV_VBUS, 0, 3); CHECK_EQ(u.state, MOTE_USB_NO_CABLE);
    mote_usb_event(&u, MOTE_USBEV_TICK, 0, 30003); CHECK_EQ(u.state, MOTE_USB_OFF);        /* gives up after 30 s */
    /* cancel at confirm */
    mote_usb_init(&u, true, 0); mote_usb_event(&u, MOTE_USBEV_REQUEST, 0, 0);
    mote_usb_event(&u, MOTE_USBEV_BACK, 0, 1); CHECK_EQ(u.state, MOTE_USB_OFF);
    /* back while active: ask; back again: stay; centre: unsafe exit */
    mote_usb_init(&u, true, 0); mote_usb_event(&u, MOTE_USBEV_REQUEST, 0, 0); mote_usb_event(&u, MOTE_USBEV_CENTRE, 0, 0);
    mote_usb_event(&u, MOTE_USBEV_STARTED, 0, 0);
    mote_usb_event(&u, MOTE_USBEV_BACK, 0, 5); CHECK_EQ(u.state, MOTE_USB_FORCE_ASK);
    mote_usb_event(&u, MOTE_USBEV_BACK, 0, 6); CHECK_EQ(u.state, MOTE_USB_ACTIVE);
    mote_usb_event(&u, MOTE_USBEV_BACK, 0, 7); mote_usb_event(&u, MOTE_USBEV_TICK, 0, 10007); CHECK_EQ(u.state, MOTE_USB_ACTIVE);
    mote_usb_event(&u, MOTE_USBEV_BACK, 0, 10008); mote_usb_event(&u, MOTE_USBEV_CENTRE, 0, 10009);
    CHECK_EQ(u.state, MOTE_USB_RESTART); CHECK(u.unsafe_exit);
    /* cable pulled while active: unsafe exit */
    mote_usb_init(&u, true, 0); mote_usb_event(&u, MOTE_USBEV_REQUEST, 0, 0); mote_usb_event(&u, MOTE_USBEV_CENTRE, 0, 0);
    mote_usb_event(&u, MOTE_USBEV_STARTED, 0, 0); mote_usb_event(&u, MOTE_USBEV_VBUS, 0, 9);
    CHECK_EQ(u.state, MOTE_USB_RESTART); CHECK(u.unsafe_exit);
    /* start failure: restart after 5 s */
    mote_usb_init(&u, true, 0); mote_usb_event(&u, MOTE_USBEV_REQUEST, 0, 0); mote_usb_event(&u, MOTE_USBEV_CENTRE, 0, 0);
    mote_usb_event(&u, MOTE_USBEV_START_FAIL, 0, 1); CHECK_EQ(u.state, MOTE_USB_FAILED);
    mote_usb_event(&u, MOTE_USBEV_TICK, 0, 4000); CHECK_EQ(u.state, MOTE_USB_FAILED);
    mote_usb_event(&u, MOTE_USBEV_TICK, 0, 5001); CHECK_EQ(u.state, MOTE_USB_RESTART);
    /* events that do not apply change nothing */
    mote_usb_init(&u, true, 0);
    CHECK(!mote_usb_event(&u, MOTE_USBEV_EJECT, 0, 1)); CHECK(!mote_usb_event(&u, MOTE_USBEV_STARTED, 0, 1));
    CHECK(!mote_usb_event(&u, MOTE_USBEV_CENTRE, 0, 1)); CHECK_EQ(u.state, MOTE_USB_OFF);
    CHECK_STR(mote_usb_state_str(MOTE_USB_FORCE_ASK), "force-ask");
    DONE();
}
