/* USB drive mode (E28): TinyUSB MSC shows the microSD card to the PC. The S3 has one USB PHY:
 * while this mode runs, USB logs and USB flashing are off. Leaving the mode restarts the chip,
 * which gives the port back to USB-Serial/JTAG (logs, idf.py flash) and remounts the card.
 * Planned software. Not yet built on hardware. */
#pragma once
#include <stdbool.h>
bool usb_drive_start(void);       /* card must be released by the player first */
bool usb_drive_ejected(void);     /* true once the PC has ejected (released) the card */
bool usb_vbus_present(void);      /* USB power present (from the charger VIN_PGOOD) */
