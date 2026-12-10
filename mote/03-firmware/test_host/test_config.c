#include "mtest.h"
#include "mote_config.h"
#include "mote_dsp.h"
#include <math.h>
int main(void) {
    mote_config_t c, d; mote_config_defaults(&c);
    CHECK_EQ(c.volume, 12); CHECK_EQ(c.crossfeed, 1); CHECK_EQ(c.focus_min, 25);
    c.bright_offset = -2; c.hrtf = 1; c.volume = 30; c.source = 1;
    char buf[256]; int n = mote_config_write(&c, buf, sizeof buf); CHECK(n > 0);
    mote_config_defaults(&d); mote_config_parse(buf, (size_t)n, &d);
    CHECK(!memcmp(&c, &d, sizeof c));
    const char odd[] = "{ \"volume\" : 99, \"unknown_key_that_is_long\": 5, \"focus_min\":1, \"bright_offset\": -9 }";
    mote_config_defaults(&d); mote_config_parse(odd, sizeof odd - 1, &d);
    CHECK_EQ(d.volume, 30); CHECK_EQ(d.focus_min, 5); CHECK_EQ(d.bright_offset, -3); CHECK_EQ(d.crossfeed, 1);
    mote_config_defaults(&d); mote_config_parse("garbage\"", 8, &d); CHECK_EQ(d.volume, 12);
    CHECK_EQ(mote_config_write(&c, buf, 10), -1);
    /* brown noise: bounded and not silent */
    mote_brown_t b; mote_brown_init(&b, 1); static int16_t s[96000]; mote_brown_fill(&b, s, 48000, 256);
    int pk = 0; long long e = 0; for (int i = 0; i < 96000; i++) { if (abs(s[i]) > pk) pk = abs(s[i]); e += (long long)s[i] * s[i]; }
    printf("brown: peak %d rms %.0f\n", pk, sqrt((double)e / 96000));
    CHECK(pk < 32767); CHECK(e / 96000 > 1000 * 1000);
    DONE();
}
