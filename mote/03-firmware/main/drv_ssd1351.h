/* SSD1351 128 x 128 RGB OLED over SPI2 (20 MHz). The panel keeps its image in its own RAM,
 * so the CPU can sleep while the screen shows a card (processor notes, lever 1). */
#pragma once
#include <stdbool.h>
#include <stdint.h>
#include "esp_err.h"
esp_err_t ssd1351_init(void);
void ssd1351_draw(int x1, int y1, int x2, int y2, const uint16_t *px); /* px: RGB565, swapped in place */
void ssd1351_power(bool on);          /* panel sleep + 13 V boost off (R3.1) */
void ssd1351_brightness(uint8_t master, uint8_t contrast_g);
bool ssd1351_present(void);
