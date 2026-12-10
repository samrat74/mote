/* Tiny test helper: no external framework, so the tests build anywhere. */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
static int mt_fail, mt_n;
#define CHECK(c) do { mt_n++; if (!(c)) { mt_fail++; printf("FAIL %s:%d: %s\n", __FILE__, __LINE__, #c); } } while (0)
#define CHECK_EQ(a, b) do { long long _a = (long long)(a), _b = (long long)(b); mt_n++; if (_a != _b) { mt_fail++; \
    printf("FAIL %s:%d: %s == %s (%lld != %lld)\n", __FILE__, __LINE__, #a, #b, _a, _b); } } while (0)
#define CHECK_STR(a, b) do { mt_n++; if (strcmp((a), (b))) { mt_fail++; printf("FAIL %s:%d: \"%s\" != \"%s\"\n", __FILE__, __LINE__, (a), (b)); } } while (0)
#define DONE() do { printf("%s: %d checks, %d failed\n", __FILE__, mt_n, mt_fail); return mt_fail ? 1 : 0; } while (0)
