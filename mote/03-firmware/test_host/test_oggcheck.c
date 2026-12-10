#include "mtest.h"
#include "mote_oggcheck.h"
static size_t load(const char *name, uint8_t *b, size_t cap) {
    char p[512]; snprintf(p, sizeof p, "%s/%s", DATA_DIR, name);
    FILE *f = fopen(p, "rb"); if (!f) { printf("missing %s\n", p); return 0; }
    size_t n = fread(b, 1, cap, f); fclose(f); return n;
}
int main(void) {
    static uint8_t b[16384]; mote_opus_info_t inf;
    size_t n = load("tone.opus", b, sizeof b);         /* made by ffmpeg libopus */
    CHECK(n > 0);
    CHECK_EQ(mote_ogg_check(b, n, &inf), MOTE_OGG_OK);
    CHECK_EQ(inf.channels, 2); CHECK_EQ(inf.input_rate, 48000); CHECK_EQ(inf.pre_skip, 312);
    CHECK_EQ(mote_ogg_check(b, 512, NULL), MOTE_OGG_OK);   /* 512 bytes is enough */
    CHECK_EQ(mote_ogg_check(b, 20, NULL), MOTE_OGG_SHORT);
    b[40] ^= 1; CHECK_EQ(mote_ogg_check(b, n, NULL), MOTE_OGG_BAD_CRC); b[40] ^= 1;
    b[0] = 'X'; CHECK_EQ(mote_ogg_check(b, n, NULL), MOTE_OGG_NO_CAPTURE); b[0] = 'O';
    b[5] = 0; CHECK_EQ(mote_ogg_check(b, n, NULL), MOTE_OGG_NOT_BOS);
    n = load("tone.ogg", b, sizeof b);                  /* Ogg Vorbis: not Opus */
    CHECK_EQ(mote_ogg_check(b, n, NULL), MOTE_OGG_NOT_OPUS);
    CHECK_EQ(mote_ogg_check((const uint8_t *)"ID3\x04 not ogg at all, an mp3 with tags....", 40, NULL), MOTE_OGG_NO_CAPTURE);
    CHECK_STR(mote_ogg_result_str(MOTE_OGG_BAD_CRC), "bad page CRC");
    DONE();
}
