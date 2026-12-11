/* F1 fast charge (Samrat, 11 Dec 2026): pick the BQ25186 charge and input current from the
 * USB-C source current level (Rp on CC, read as CC_SENSE on GPIO3) and the temperature.
 * Pure logic; main/drv_i2c_dev.c writes the registers. Planned software. Not yet built on hardware.
 * CC_SENSE = K x V(active CC), K = (100k + 5.1k) / (200k + 5.1k) = 0.512 (01-schematic R42/R43).
 * Sink thresholds from the USB Type-C spec vRd ranges: 0.2 V (attached), 0.66 V (Default / 1.5 A),
 * 1.23 V (1.5 A / 3.0 A). */
#ifndef MOTE_CHARGE_H
#define MOTE_CHARGE_H
#include <stdbool.h>
#include <stdint.h>
#ifdef __cplusplus
extern "C" {
#endif
typedef enum { MOTE_CC_NONE, MOTE_CC_DEFAULT, MOTE_CC_1A5, MOTE_CC_3A0 } mote_cc_t;

#define MOTE_CC_K_NUM   1051          /* K = 1051 / 2051 */
#define MOTE_CC_K_DEN   2051
#define MOTE_CC_HYST_MV 12            /* at CC_SENSE */
#define MOTE_CHG_NORMAL_MA   550      /* CR-7: 0.5C */
#define MOTE_CHG_NORMAL_ILIM 500      /* USB 2.0 default: safe on any port */
#define MOTE_CHG_FAST_ILIM   1050     /* BQ25186 max step; IN abs max 1.1 A DC */
#define MOTE_CHG_FAST_MAX_MA 1000     /* BQ25186 ICHG max */
#define MOTE_CHG_T_LOW_C10   100      /* fast only at 10.0-40.0 C (cell "quick charge" range) */
#define MOTE_CHG_T_HIGH_C10  400
#define MOTE_CHG_T_BACK_C10  370      /* fast again below 37.0 C */
#define MOTE_TEMP_UNKNOWN    INT32_MIN

typedef struct { mote_cc_t cc; bool hot; } mote_chg_state_t;   /* zero = start state */
typedef struct { uint16_t ichg_ma, ilim_ma; bool fast; } mote_chg_set_t;

mote_cc_t mote_cc_classify(int sense_mv, mote_cc_t prev);
/* fast_ma: wanted fast charge current (Kconfig MOTE_CHG_FAST_MA), clamped to 550-1000. */
mote_chg_set_t mote_chg_pick(mote_chg_state_t *s, int sense_mv, int32_t temp_c10, int fast_ma);
uint8_t mote_bq_ichg_code(int ma);    /* ICHG_CTRL bits 6:0 (DS SLUSF69A table 6-14) */
uint8_t mote_bq_ilim_bits(int ma);    /* TMR_ILIM bits 2:0, largest step <= ma */
#ifdef __cplusplus
}
#endif
#endif
