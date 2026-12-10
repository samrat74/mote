/* Deck file parser: /DECKS/<deck>.tsv, UTF-8, "front<TAB>back<TAB>tags".
 * "#" lines are comments. Empty lines are skipped. CRLF and a UTF-8 BOM are accepted.
 * The parser does not copy text: it gives pointers + lengths into the buffer. */
#ifndef MOTE_DECK_H
#define MOTE_DECK_H
#include <stddef.h>
#ifdef __cplusplus
extern "C" {
#endif
typedef struct { const char *s; int len; } mote_str_t;
typedef struct { mote_str_t front, back, tags; int line; } mote_card_t;
/* Calls cb for each card. cb returns 0 to go on, other value to stop. Returns cards found, or -1. */
typedef int (*mote_card_cb)(const mote_card_t *card, void *ctx);
int mote_deck_parse(const char *buf, size_t len, mote_card_cb cb, void *ctx);
#ifdef __cplusplus
}
#endif
#endif
