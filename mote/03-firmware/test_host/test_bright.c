#include "mtest.h"
#include "mote_bright.h"
int main(void) {
    CHECK_EQ(mote_bright_curve(0), 8); CHECK_EQ(mote_bright_curve(10), 32);
    CHECK_EQ(mote_bright_curve(100), 54); CHECK_EQ(mote_bright_curve(1e6f), 100); CHECK_EQ(mote_bright_curve(-5), 8);
    for (int l = 1; l < 100000; l *= 3) CHECK(mote_bright_curve((float)l * 3) >= mote_bright_curve((float)l)); /* monotonic */
    mote_bright_t b; mote_bright_init(&b, 0);
    CHECK_EQ(mote_bright_update(&b, 100), 54);
    CHECK_EQ(mote_bright_update(&b, 110), 54);           /* hysteresis: small change, no step */
    int v = 0; for (int i = 0; i < 30; i++) v = mote_bright_update(&b, 10000);
    CHECK(v >= 97);
    mote_bright_init(&b, -3); CHECK_EQ(mote_bright_update(&b, 0), 1);   /* floor 1 */
    mote_bright_init(&b, 9); CHECK_EQ(b.user_offset, 3);
    uint8_t m, c; mote_bright_to_ssd1351(0, &m, &c); CHECK_EQ(m, 1); CHECK_EQ(c, 60);
    mote_bright_to_ssd1351(100, &m, &c); CHECK_EQ(m, 15); CHECK_EQ(c, 255);
    float lux = mote_ltr303_lux(1000, 200, 1, 100); CHECK(lux > 1990 && lux < 2000);
    CHECK(mote_ltr303_lux(0, 0, 1, 100) == 0); CHECK(mote_ltr303_lux(100, 900, 1, 100) == 0);
    DONE();
}
