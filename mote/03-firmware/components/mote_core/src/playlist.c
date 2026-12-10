#include "mote_playlist.h"
#include <ctype.h>
#include <stdlib.h>
#include <string.h>

int mote_path_join(const char *base_dir, const char *rel, int rel_len, char *out) {
    char tmp[MOTE_PATH_MAX * 2];
    size_t n = 0;
    if (rel_len > 0 && (rel[0] == '/' || rel[0] == '\\')) {
        tmp[n++] = '/';
    } else {
        size_t bl = strlen(base_dir);
        if (bl >= sizeof tmp - 2) return -1;
        memcpy(tmp, base_dir, bl); n = bl;
        tmp[n++] = '/';
    }
    if (n + (size_t)rel_len >= sizeof tmp) return -1;
    for (int i = 0; i < rel_len; i++) tmp[n++] = rel[i] == '\\' ? '/' : rel[i];
    tmp[n] = 0;
    /* normalise segment by segment */
    size_t o = 0;
    out[o++] = '/';
    const char *p = tmp;
    while (*p) {
        while (*p == '/') p++;
        const char *s = p;
        while (*p && *p != '/') p++;
        size_t sl = (size_t)(p - s);
        if (sl == 0 || (sl == 1 && s[0] == '.')) continue;
        if (sl == 2 && s[0] == '.' && s[1] == '.') {
            if (o <= 1) return -1;          /* above the root */
            o--;                             /* drop trailing '/' */
            while (o > 1 && out[o - 1] != '/') o--;
            continue;
        }
        if (o + sl + 1 >= MOTE_PATH_MAX) return -1;
        memcpy(out + o, s, sl); o += sl;
        out[o++] = '/';
    }
    if (o > 1) o--; /* no trailing '/' */
    out[o] = 0;
    return 0;
}

static int ends_opus(const char *s, int len) {
    static const char ext[] = ".opus";
    if (len < 5) return 0;
    for (int i = 0; i < 5; i++) if (tolower((unsigned char)s[len - 5 + i]) != ext[i]) return 0;
    return 1;
}

static int is_url(const char *s, int len) {
    for (int i = 0; i + 2 < len && i < 12; i++) {
        if (s[i] == ':' && s[i + 1] == '/' && s[i + 2] == '/') return 1;
        if (!isalnum((unsigned char)s[i]) && s[i] != '+' && s[i] != '-' && s[i] != '.') return 0;
    }
    return 0;
}

int mote_playlist_parse(const char *pl_path, const char *buf, size_t len,
                        mote_pl_cb cb, mote_pl_skip_cb skip_cb, void *ctx) {
    if (!pl_path || !buf || pl_path[0] != '/') return -1;
    char dir[MOTE_PATH_MAX];
    size_t dl = strlen(pl_path);
    if (dl >= sizeof dir) return -1;
    memcpy(dir, pl_path, dl + 1);
    char *slash = strrchr(dir, '/');
    if (slash == dir) dir[1] = 0; else *slash = 0;

    size_t i = 0;
    if (len >= 3 && (unsigned char)buf[0] == 0xEF && (unsigned char)buf[1] == 0xBB && (unsigned char)buf[2] == 0xBF) i = 3;
    int n = 0, line = 0;
    const char *title = NULL; int title_len = 0, dur = -1;
    while (i < len) {
        size_t s = i;
        while (i < len && buf[i] != '\n') i++;
        size_t e = i;
        if (i < len) i++;
        line++;
        if (e > s && buf[e - 1] == '\r') e--;
        while (s < e && (buf[s] == ' ' || buf[s] == '\t')) s++;
        while (e > s && (buf[e - 1] == ' ' || buf[e - 1] == '\t')) e--;
        if (s == e) continue;
        int l = (int)(e - s);
        const char *t = buf + s;
        if (t[0] == '#') {
            if (l > 8 && memcmp(t, "#EXTINF:", 8) == 0) {
                dur = atoi(t + 8);
                const char *c = memchr(t, ',', (size_t)l);
                if (c) { title = c + 1; title_len = (int)(t + l - title); }
            }
            continue;
        }
        mote_pl_skip_t why = 0;
        mote_pl_entry_t ent;
        if (is_url(t, l)) why = MOTE_PL_SKIP_URL;
        else if (!ends_opus(t, l)) why = MOTE_PL_SKIP_NOT_OPUS;
        else if (l >= MOTE_PATH_MAX) why = MOTE_PL_SKIP_TOO_LONG;
        else if (mote_path_join(dir, t, l, ent.path) != 0) why = MOTE_PL_SKIP_ESCAPE;
        if (why) {
            if (skip_cb) skip_cb(line, why, ctx);
        } else {
            ent.title = title; ent.title_len = title_len; ent.duration_s = dur; ent.line = line;
            n++;
            if (cb && cb(&ent, ctx)) break;
        }
        title = NULL; title_len = 0; dur = -1;
    }
    return n;
}
