idf_component_register(
    SRCS player.cpp codec_tlv320dac3100.c
    INCLUDE_DIRS include
    REQUIRES mote_core esp_driver_i2s esp_driver_i2c esp_driver_gpio esp_pm
    PRIV_REQUIRES micro-opus esp_timer)
