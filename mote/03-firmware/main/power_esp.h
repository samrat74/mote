#pragma once
#include "mote_power.h"
void power_esp_init(void);
void power_esp_apply(const mote_pwr_policy_t *p, const mote_pwr_policy_t *old);
