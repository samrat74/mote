/* Keys (GPIO, active low, RTC-capable for wake) + wheel (QT2120 CHANGE line) -> key event queue.
 * ISR only gives a semaphore; the input task reads I2C. Times each wake for R1.4 (< 0.3 s). */
#pragma once
#include <stdbool.h>
#include <stdint.h>
#include "mote_hal.h"
void input_init(void);
mote_key_t input_get(void);                 /* non-blocking */
bool input_wait(uint32_t timeout_ms);       /* blocks until any input or timeout; true if input */
int64_t input_last_irq_us(void);            /* time of the last key/touch edge (esp_timer) */
void input_inject(mote_key_t k);            /* DevKitC auto-press */
void input_sleep_wake_enable(void);         /* GPIO wake for light sleep */
