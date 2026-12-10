/* Shared I2C bus and the small I2C chips: wheel (AT42QT2120), light (LTR-303ALS),
 * gauge (MAX17260), haptic (DRV2605L). Register maps from data sheets; NOT checked on
 * hardware. Codec is in components/mote_audio. Charger (BQ25186) setup: TODO (CR-7, CR-8). */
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
bool  gauge_init(void);
int   gauge_soc(void);                      /* %, -1 on error */
bool  haptic_init(void);
void  haptic_play(uint8_t effect);
