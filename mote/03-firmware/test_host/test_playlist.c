#include "mtest.h"
#include "mote_playlist.h"
static char paths[8][MOTE_PATH_MAX]; static int np, skips[8], ns; static char title[64]; static int dur;
static int cb(const mote_pl_entry_t *e, void *x) { (void)x;
    if (np == 0 && e->title) { memcpy(title, e->title, (size_t)e->title_len); title[e->title_len] = 0; dur = e->duration_s; }
    strcpy(paths[np++], e->path); return 0; }
static void sk(int line, mote_pl_skip_t w, void *x) { (void)x; (void)line; skips[ns++] = w; }
int main(void) {
    char o[MOTE_PATH_MAX];
    CHECK_EQ(mote_path_join("/PLAYLISTS", "../MUSIC/a/b.opus", 17, o), 0); CHECK_STR(o, "/MUSIC/a/b.opus");
    CHECK_EQ(mote_path_join("/", "./x//y/./z.opus", 15, o), 0); CHECK_STR(o, "/x/y/z.opus");
    CHECK_EQ(mote_path_join("/A", "../../x", 7, o), -1);
    CHECK_EQ(mote_path_join("/A", "/B/c", 4, o), 0); CHECK_STR(o, "/B/c");
    const char pl[] = "\xEF\xBB\xBF#EXTM3U\r\n#EXTINF:215,Artist - Song One\r\n"
        "../MUSIC/Artist/Album/01 Song One.opus\r\n"
        "..\\MUSIC\\Artist\\Album\\02 Two.OPUS\r\n"
        "https://example.com/stream.opus\n"
        "../../../etc/x.opus\n"
        "../MUSIC/Artist/Album/cover.png\n"
        "   /MUSIC/abs.opus   \n"
        "#EXTINF:10,Ignored title for a skipped line\n"
        "song.mp3\n";
    int n = mote_playlist_parse("/PLAYLISTS/bus.m3u8", pl, sizeof pl - 1, cb, sk, NULL);
    CHECK_EQ(n, 3);
    CHECK_STR(paths[0], "/MUSIC/Artist/Album/01 Song One.opus");
    CHECK_STR(paths[1], "/MUSIC/Artist/Album/02 Two.OPUS");
    CHECK_STR(paths[2], "/MUSIC/abs.opus");
    CHECK_STR(title, "Artist - Song One"); CHECK_EQ(dur, 215);
    CHECK_EQ(ns, 4);
    CHECK_EQ(skips[0], MOTE_PL_SKIP_URL); CHECK_EQ(skips[1], MOTE_PL_SKIP_ESCAPE);
    CHECK_EQ(skips[2], MOTE_PL_SKIP_NOT_OPUS); CHECK_EQ(skips[3], MOTE_PL_SKIP_NOT_OPUS);
    /* playlist in the card root */
    np = 0; ns = 0;
    CHECK_EQ(mote_playlist_parse("/root.m3u8", "MUSIC/x.opus\n", 13, cb, sk, NULL), 1);
    CHECK_STR(paths[0], "/MUSIC/x.opus");
    CHECK_EQ(mote_playlist_parse("rel.m3u8", "a.opus", 6, cb, sk, NULL), -1);
    DONE();
}
