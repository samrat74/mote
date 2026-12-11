#include "mtest.h"
#include "mote_blemsg.h"
int main(void) {
    mote_ble_np_t a = {"Weightless", "Marconi Union", "Ambient 1", 480, 61, true}, b;
    uint8_t buf[256];
    int n = mote_ble_np_build(&a, buf, sizeof buf); CHECK(n > 0);
    CHECK_EQ(mote_ble_np_parse(buf, (size_t)n, &b), 0);
    CHECK_STR(b.title, "Weightless"); CHECK_STR(b.artist, "Marconi Union"); CHECK_STR(b.album, "Ambient 1");
    CHECK_EQ(b.dur_s, 480); CHECK_EQ(b.pos_s, 61); CHECK(b.playing);
    /* short message: title only */
    CHECK_EQ(mote_ble_np_parse((const uint8_t *)"Only", 4, &b), 0); CHECK_STR(b.title, "Only"); CHECK_EQ(b.dur_s, 0); CHECK(!b.playing);
    /* extra fields from a newer app are ignored */
    const char x[] = "T\x1f" "A\x1f" "B\x1f" "10\x1f" "5\x1f" "0\x1f" "extra";
    CHECK_EQ(mote_ble_np_parse((const uint8_t *)x, sizeof x - 1, &b), 0); CHECK_EQ(b.pos_s, 5); CHECK(!b.playing);
    /* long UTF-8 title is cut on a character boundary (63 bytes max) */
    uint8_t lu[200]; size_t k = 0;
    for (int i = 0; i < 40; i++) { lu[k++] = 0xC3; lu[k++] = 0xA9; }   /* "é" x 40 = 80 bytes */
    CHECK_EQ(mote_ble_np_parse(lu, k, &b), 0); CHECK_EQ(strlen(b.title), 62);
    CHECK_EQ(mote_ble_np_parse(buf, 300, &b), -1);                    /* too long */
    /* clock */
    uint8_t c[10] = {0}; int64_t t; int16_t tz;
    int64_t when = 1797000000LL; for (int i = 0; i < 8; i++) c[i] = (uint8_t)(when >> (8 * i));
    c[8] = 60; c[9] = 0;
    CHECK_EQ(mote_ble_clock_parse(c, 10, &t, &tz), 0); CHECK(t == when); CHECK_EQ(tz, 60);
    c[8] = 0x88; c[9] = 0xFF;  /* -120 */
    CHECK_EQ(mote_ble_clock_parse(c, 10, &t, &tz), 0); CHECK_EQ(tz, -120);
    CHECK_EQ(mote_ble_clock_parse(c, 9, &t, &tz), -1);
    memset(c, 0, 8); CHECK_EQ(mote_ble_clock_parse(c, 10, &t, &tz), -1);   /* 1970: rejected */
    DONE();
}
