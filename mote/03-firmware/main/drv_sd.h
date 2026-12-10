/* microSD on SDMMC 1-bit (pinmap: CLK 41, CMD 42, D0 47, detect 48), FAT at /sdcard.
 * Card VDD is always on (P1 open risk): cards idle at 0.1-0.3 mA. Unmount in standby keeps
 * the card in idle; a load switch on GPIO45 is the fallback if the standby test fails. */
#pragma once
#include <stdbool.h>
#define SD_MOUNT "/sdcard"
bool sd_mount(void);
void sd_unmount(void);
bool sd_ok(void);
