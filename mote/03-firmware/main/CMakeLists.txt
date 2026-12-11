idf_component_register(
    SRCS app_main.c hal_esp.c power_esp.c drv_ssd1351.c drv_input.c drv_i2c_dev.c drv_sd.c
         usb_drive.c ble_remote.c
    INCLUDE_DIRS .
    REQUIRES mote_core mote_ui mote_audio mote_spotify lvgl
             esp_driver_spi esp_driver_gpio esp_driver_i2c esp_driver_sdmmc sdmmc fatfs
             esp_pm esp_timer esp_adc nvs_flash bt esp_tinyusb)
