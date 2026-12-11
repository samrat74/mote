/* Board pins. Mote V1: 00-requirements/pinmap.md with P1 CR-2 (MCLK removed, GPIO39 = AUDIO_PWR_EN).
 * pinmap.md is NOT yet checked against data sheets (P1). DevKitC: only what the current test needs. */
#pragma once
#include "sdkconfig.h"
#define PIN_NC (-1)

#if CONFIG_MOTE_BOARD_V1
#define BOARD_NAME        "Mote V1"
#define PIN_OLED_SCLK     12
#define PIN_OLED_MOSI     11
#define PIN_OLED_CS       10
#define PIN_OLED_DC       9
#define PIN_OLED_RES      8
#define PIN_OLED_BOOST_EN 13   /* TPS61046 13 V, pull-down: off at reset */
#define PIN_I2C_SDA       1
#define PIN_I2C_SCL       2
#define PIN_TOUCH_INT     4    /* AT42QT2120 CHANGE, active low */
#define PIN_CHG_INT       5    /* BQ25186 */
#define PIN_GAUGE_ALRT    6    /* MAX17260 */
#define PIN_KEY_CENTRE    7    /* RTC pins: wake from sleep */
#define PIN_KEY_SIDE1     15
#define PIN_KEY_SIDE2     16
#define PIN_KEY_SIDE3     17
#define PIN_HAPTIC_EN     18
#define PIN_I2S_BCLK      14
#define PIN_I2S_WS        21
#define PIN_I2S_DOUT      38
#define PIN_I2S_MCLK      PIN_NC  /* CR-2: removed, codec PLL runs from BCLK */
/* Jack detect: codec GPIO1 (CR-P4-6), LOW = plug in. Read over I2C, no ESP pin. */
#define PIN_AUDIO_PWR_EN  39      /* CR-2: codec LDOs on/off, 100k pull-down */
#define PIN_CODEC_RESET   40
#define PIN_SD_CLK        41
#define PIN_SD_CMD        42
#define PIN_SD_D0         47
#define PIN_SD_DET        48      /* CR-P4-6 (rev 11 Dec): LOW = card in (DM3CS switch open without a card, closed to GND with a card; Hirose drawing p1 note 2) */
#define PIN_SD_PWR_EN     45      /* E25: HIGH = card powered. Strap pin: low at reset = card off */
#define PIN_CC_SENSE      3       /* F1: ADC1_CH2, 0.512 x active CC voltage. Never burn EFUSE_STRAP_JTAG_SEL */
#define PIN_PDM_CLK       43
#define PIN_PDM_DATA      44
#define BOARD_HAS_I2C     1
#define BOARD_HAS_AUDIO   1
#elif CONFIG_MOTE_BOARD_DEVKITC
/* ESP32-S3-DevKitC-1 N16R8. An SSD1351 breakout may be wired to the same SPI pins (optional:
 * the current test runs without a panel). BOOT key (GPIO0) = centre. Power the board from the
 * 3V3 pin through the meter, not from USB, or USB keeps the chip awake. */
#define BOARD_NAME        "DevKitC-1"
#define PIN_OLED_SCLK     12
#define PIN_OLED_MOSI     11
#define PIN_OLED_CS       10
#define PIN_OLED_DC       9
#define PIN_OLED_RES      8
#define PIN_OLED_BOOST_EN PIN_NC
#define PIN_I2C_SDA       1
#define PIN_I2C_SCL       2
#define PIN_TOUCH_INT     PIN_NC
#define PIN_CHG_INT       PIN_NC
#define PIN_GAUGE_ALRT    PIN_NC
#define PIN_KEY_CENTRE    0
#define PIN_KEY_SIDE1     PIN_NC
#define PIN_KEY_SIDE2     PIN_NC
#define PIN_KEY_SIDE3     PIN_NC
#define PIN_HAPTIC_EN     PIN_NC
#define PIN_I2S_BCLK      PIN_NC
#define PIN_I2S_WS        PIN_NC
#define PIN_I2S_DOUT      PIN_NC
#define PIN_I2S_MCLK      PIN_NC
#define PIN_AUDIO_PWR_EN  PIN_NC
#define PIN_CODEC_RESET   PIN_NC
#define PIN_SD_CLK        PIN_NC
#define PIN_SD_CMD        PIN_NC
#define PIN_SD_D0         PIN_NC
#define PIN_SD_DET        PIN_NC
#define PIN_SD_PWR_EN     PIN_NC
#define PIN_CC_SENSE      PIN_NC
#define BOARD_HAS_I2C     0
#define BOARD_HAS_AUDIO   0
#endif

/* I2C 7-bit addresses (pinmap.md; MAX17260 and BQ25186 checked by P1 CR-5) */
#define I2C_ADDR_DAC3100  0x18
#define I2C_ADDR_QT2120   0x1C
#define I2C_ADDR_LTR303   0x29
#define I2C_ADDR_MAX17260 0x36
#define I2C_ADDR_DRV2605L 0x5A
#define I2C_ADDR_BQ25186  0x6A
