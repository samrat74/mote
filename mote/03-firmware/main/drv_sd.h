/* microSD on SDMMC 1-bit (CLK 41, CMD 42, D0 47), FAT at /sdcard.
 * E25: card power switch on GPIO45 (HIGH = on). CR-P4-6 (rev 11 Dec): detect GPIO48, LOW = card in.
 * The card is powered off after 60 s of standby and in OFF (power manager), and is mounted
 * again on the next file access (sd_ensure). */
#pragma once
#include <stdbool.h>
#include "sdmmc_cmd.h"
#define SD_MOUNT "/sdcard"
bool sd_mount(void);            /* power on (10 ms settle, CR-9), init, mount FAT */
void sd_unmount(void);          /* unmount FAT, free the host; power stays */
void sd_power(bool on);         /* off: unmount first, then lines to input, then power off */
bool sd_ensure(void);           /* mount if needed; false if blocked or no card */
void sd_block(bool blocked);    /* USB drive mode: player and UI may not touch the card */
bool sd_ok(void);
bool sd_card_present(void);
/* USB drive mode: power + init the card without FAT, for TinyUSB MSC. NULL on error. */
sdmmc_card_t *sd_card_raw(void);
