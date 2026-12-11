/* TLV320DAC3100 setup (decision E19, P1 CR-1/CR-2). Clock: no MCLK. PLL_CLKIN = BCLK.
 * I2S: 16-bit data in 32-bit slots, so BCLK = 64 x fs.
 *   48 kHz:   BCLK 3.072 MHz  x J=32 -> PLL 98.304 MHz; NDAC 8, MDAC 2, DOSR 128 -> 48 kHz
 *   44.1 kHz: BCLK 2.8224 MHz x J=32 -> PLL 90.317 MHz; same dividers           -> 44.1 kHz
 * Both PLL outputs are inside 80-110 MHz (data sheet PLL limits). Same register values for
 * both rates: only the I2S clock changes. Register sequence: NOT yet checked on hardware. */
#pragma once
#include <stdbool.h>
#include <stdint.h>
#include "esp_err.h"
#include "driver/i2c_master.h"
#ifdef __cplusplus
extern "C" {
#endif
typedef struct { i2c_master_bus_handle_t bus; int pwr_en_gpio; int reset_gpio; } codec_cfg_t;
esp_err_t codec_init(const codec_cfg_t *c);   /* powers up, resets, programs clocks and outputs */
void codec_power(bool on);                    /* AUDIO_PWR_EN (GPIO39) */
void codec_volume(int vol_0_30);              /* DAC digital volume */
void codec_route(bool speaker);               /* speaker or headphones */
/* Jack detect on codec GPIO1 (CR-P4-6): LOW = plug in. *ok = false if the codec does not answer. */
bool codec_jack_plugged(bool *ok);
#ifdef __cplusplus
}
#endif
