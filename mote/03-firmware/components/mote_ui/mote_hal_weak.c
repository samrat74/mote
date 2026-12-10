/* Weak defaults for the hal functions that P3 added, so older platforms (the P5 sim) still link. */
#include "mote_hal.h"
#define WEAK __attribute__((weak))
WEAK int mote_hal_write_file(const char *p, const void *b, size_t n) { (void)p; (void)b; (void)n; return -1; }
WEAK int mote_hal_list_dir(const char *d, void (*cb)(const char *, bool, void *), void *x) { (void)d; (void)cb; (void)x; return -1; }
WEAK int32_t mote_hal_today(void) { return 20797; /* demo day: 10 Dec 2026 */ }
WEAK void mote_hal_action(mote_action_t a, int32_t arg, const char *s) { (void)a; (void)arg; (void)s; }
