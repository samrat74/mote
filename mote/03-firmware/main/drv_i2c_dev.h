/* Shared I2C bus and the small I2C chips: wheel (AT42QT2120), light (LTR-303ALS),
 * gauge (MAX17260), haptic (DRV2605L). Register maps from data sheets; NOT checked on
 * hardware. Codec is in components/mote_audio. */
#pragma once
#include <stdbool.h>
#include <stdint.h>
#include "esp_err.h"
#include "driver/i2c_master.h"

esp_err_t i2cd_init(void);
i2c_master_bus_handle_t i2cd_bus(void);
esp_err_t i2cd_add(uint8_t addr, i2c_master_dev_handle_t *out);   /* probes, then adds */
esp_err_t i2cd_wr8(i2c_master_dev_handle_t d, uint8_t reg, uint8_t v);
esp_err_t i2cd_rd(i2c_master_dev_handle_t d, uint8_t reg, uint8_t *buf, size_t n);

bool  wheel_init(void);
int   wheel_read_steps(bool *touching);    /* +cw / -ccw steps since last call */
bool  light_init(void);
float light_read_lux(void);                 /* -1 on error */
bool  gauge_init(void);                     /* MAX17260 EZ config on power-on reset (CR-7, CR-8) */
int   gauge_soc(void);                      /* %, -1 on error */
int   gauge_temp_c10(void);                 /* gauge die temp (cell NTC on TH when D9 is done), 0.1 C; INT32_MIN on error */
/* BQ25186 (CR-7, CR-8, F1): starts at ICHG 550 mA / input 500 mA, 4.20 V, JEITA 0-45 C on TS, watchdog off. */
bool  charger_init(void);
bool  charger_set_current(int ichg_ma, int ilim_ma, bool fast);   /* F1: from mote_chg_pick() */
bool  charger_vin_good(void);               /* USB power present; true if no charger (DevKitC) */
int   charger_state(void);                  /* 0 not charging, 1 CC, 2 CV, 3 done; -1 error */
void  charger_ship_mode(void);              /* lowest drain; wakes on USB power */
bool  haptic_init(void);
void  haptic_play(uint8_t effect);
