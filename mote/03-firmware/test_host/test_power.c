#include "mtest.h"
#include "mote_power.h"
int main(void) {
    mote_pwr_t p; uint32_t t = 1000;
    mote_pwr_init(&p, NULL, t);
    CHECK_EQ(p.state, MOTE_PWR_ACTIVE); CHECK(p.pol.screen_on); CHECK(!p.pol.wifi_on);
    /* flashcards: 10 s timeout, then standby with light sleep at 80 MHz */
    mote_pwr_event(&p, MOTE_EV_APP, MOTE_APP_FLASHCARDS, t);
    mote_pwr_event(&p, MOTE_EV_TICK, 0, t + 9999); CHECK_EQ(p.state, MOTE_PWR_ACTIVE);
    CHECK(mote_pwr_event(&p, MOTE_EV_TICK, 0, t + 10000)); CHECK_EQ(p.state, MOTE_PWR_STANDBY);
    CHECK(!p.pol.screen_on); CHECK(p.pol.light_sleep_ok); CHECK_EQ(p.pol.cpu_max_mhz, 80);
    /* key wakes */
    t += 20000; mote_pwr_event(&p, MOTE_EV_INPUT, 0, t); CHECK(p.pol.screen_on);
    /* card music: 5 s timeout in the music app, screen off but audio on, no Wi-Fi */
    mote_pwr_event(&p, MOTE_EV_APP, MOTE_APP_MUSIC, t);
    mote_pwr_event(&p, MOTE_EV_AUDIO, 1, t);
    CHECK_EQ(p.pol.cpu_max_mhz, 160); CHECK(!p.pol.light_sleep_ok); CHECK(!p.pol.wifi_on);
    mote_pwr_event(&p, MOTE_EV_TICK, 0, t + 5000); CHECK_EQ(p.state, MOTE_PWR_SCREEN_OFF);
    mote_pwr_event(&p, MOTE_EV_AUDIO, 0, t + 6000); CHECK_EQ(p.state, MOTE_PWR_STANDBY);
    mote_pwr_event(&p, MOTE_EV_AUDIO, 1, t + 7000); CHECK_EQ(p.state, MOTE_PWR_SCREEN_OFF);
    /* Spotify source turns Wi-Fi on (R6.1: only then) */
    mote_pwr_event(&p, MOTE_EV_SOURCE, MOTE_SRC_SPOTIFY, t + 8000);
    CHECK(p.pol.wifi_on); CHECK_EQ(p.pol.cpu_max_mhz, 240);
    mote_pwr_event(&p, MOTE_EV_SOURCE, MOTE_SRC_CARD, t + 9000); CHECK(!p.pol.wifi_on);
    /* battery */
    mote_pwr_event(&p, MOTE_EV_BATTERY, 15, t); CHECK(p.pol.low_batt_alert);
    mote_pwr_event(&p, MOTE_EV_USB, 1, t); CHECK(!p.pol.low_batt_alert);
    mote_pwr_event(&p, MOTE_EV_BATTERY, 2, t); CHECK(p.state != MOTE_PWR_OFF);  /* on USB: stay on */
    mote_pwr_event(&p, MOTE_EV_USB, 0, t);
    mote_pwr_event(&p, MOTE_EV_BATTERY, 3, t); CHECK_EQ(p.state, MOTE_PWR_OFF);
    CHECK(p.pol.deep_off); CHECK(!p.pol.wifi_on); CHECK(!p.pol.screen_on); CHECK(!p.audio);
    /* OFF ignores input (the platform resets on wake) */
    mote_pwr_event(&p, MOTE_EV_INPUT, 0, t); CHECK_EQ(p.state, MOTE_PWR_OFF);
    /* trip mode key */
    mote_pwr_init(&p, NULL, 0); mote_pwr_event(&p, MOTE_EV_OFF_KEY, 0, 1); CHECK(p.pol.deep_off);
    /* timer wrap-around at 2^32 ms */
    mote_pwr_init(&p, NULL, 0xFFFFF000u); mote_pwr_event(&p, MOTE_EV_TICK, 0, 0x00001000u);
    CHECK_EQ(p.state, MOTE_PWR_ACTIVE);  /* only 8.2 s passed */
    mote_pwr_event(&p, MOTE_EV_TICK, 0, 0x00002000u); CHECK_EQ(p.state, MOTE_PWR_STANDBY);
    CHECK_STR(mote_pwr_state_str(MOTE_PWR_SCREEN_OFF), "screen-off");
    /* E25: card power cut after 60 s of standby, back on at wake */
    mote_pwr_init(&p, NULL, 0);
    CHECK(p.pol.card_power);
    mote_pwr_event(&p, MOTE_EV_TICK, 0, 10000); CHECK_EQ(p.state, MOTE_PWR_STANDBY); CHECK(p.pol.card_power);
    CHECK(mote_pwr_event(&p, MOTE_EV_TICK, 0, 70000)); CHECK(!p.pol.card_power);
    mote_pwr_event(&p, MOTE_EV_INPUT, 0, 80000); CHECK(p.pol.card_power);
    /* music with the screen off keeps the card on */
    mote_pwr_event(&p, MOTE_EV_AUDIO, 1, 80000); mote_pwr_event(&p, MOTE_EV_TICK, 0, 200000);
    CHECK_EQ(p.state, MOTE_PWR_SCREEN_OFF); CHECK(p.pol.card_power);
    /* E28: USB drive mode stops audio, keeps the card and the CPU awake */
    mote_pwr_event(&p, MOTE_EV_USB_DRIVE, 1, 200000);
    CHECK(!p.audio); CHECK(!p.pol.light_sleep_ok); CHECK(p.pol.card_power); CHECK_EQ(p.pol.cpu_max_mhz, 160);
    mote_pwr_event(&p, MOTE_EV_TICK, 0, 900000); CHECK(p.pol.card_power);
    /* phone remote source: BLE on, Wi-Fi off; not in USB drive mode */
    mote_pwr_event(&p, MOTE_EV_SOURCE, MOTE_SRC_PHONE, 900000); CHECK(!p.pol.ble_on);
    mote_pwr_event(&p, MOTE_EV_USB_DRIVE, 0, 900000); CHECK(p.pol.ble_on); CHECK(!p.pol.wifi_on);
    mote_pwr_event(&p, MOTE_EV_OFF_KEY, 0, 900001); CHECK(!p.pol.ble_on); CHECK(!p.pol.card_power);
    DONE();
}
