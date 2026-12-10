/* .m3u8 playlist parser. Paths are RELATIVE to the playlist file (interfaces.md 1).
 * Accepts: UTF-8 BOM, CRLF, "#EXTM3U", "#EXTINF:<sec>,<title>", "\" separators (fixed to "/"),
 * "./" and "../". Rejects: URLs (no web on Mote), paths that climb above the card root,
 * and files that are not .opus. Absolute card paths ("/MUSIC/...") are accepted as they are. */
#ifndef MOTE_PLAYLIST_H
#define MOTE_PLAYLIST_H
#include <stddef.h>
#ifdef __cplusplus
extern "C" {
#endif
#define MOTE_PATH_MAX 256
typedef struct {
    char path[MOTE_PATH_MAX]; /* absolute card path, normalised */
    const char *title;        /* from #EXTINF, points into the buffer, or NULL */
    int title_len;
    int duration_s;           /* from #EXTINF, -1 if not known */
    int line;
} mote_pl_entry_t;
typedef enum { MOTE_PL_SKIP_URL = 1, MOTE_PL_SKIP_ESCAPE, MOTE_PL_SKIP_NOT_OPUS, MOTE_PL_SKIP_TOO_LONG } mote_pl_skip_t;
typedef int (*mote_pl_cb)(const mote_pl_entry_t *e, void *ctx);
typedef void (*mote_pl_skip_cb)(int line, mote_pl_skip_t why, void *ctx);
/* playlist_path: card path of the .m3u8, for example "/PLAYLISTS/bus.m3u8".
 * Returns entries accepted, or -1 on bad arguments. skip_cb may be NULL. */
int mote_playlist_parse(const char *playlist_path, const char *buf, size_t len,
                        mote_pl_cb cb, mote_pl_skip_cb skip_cb, void *ctx);
/* Joins base dir + rel and normalises "." and "..". Returns 0, or -1 if the result
 * climbs above "/" or is too long. out must hold MOTE_PATH_MAX. */
int mote_path_join(const char *base_dir, const char *rel, int rel_len, char *out);
#ifdef __cplusplus
}
#endif
#endif
