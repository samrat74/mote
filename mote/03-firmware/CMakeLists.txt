# Mote firmware (ESP-IDF 5.5, ESP32-S3-WROOM-1-N16R8). Planned software. Not yet built on hardware.
# Fetch the pinned libraries first: sh tools/fetch_deps.sh   (needs git; the cloud blocks the IDF registry)
# Mote board:  idf.py build
# DevKitC:     idf.py -B build_devkitc -D SDKCONFIG=build_devkitc/sdkconfig -D SDKCONFIG_DEFAULTS="sdkconfig.defaults;sdkconfig.devkitc" build
cmake_minimum_required(VERSION 3.16)
set(EXTRA_COMPONENT_DIRS ${CMAKE_CURRENT_LIST_DIR}/ext/lvgl ${CMAKE_CURRENT_LIST_DIR}/ext/micro-opus
                         ${CMAKE_CURRENT_LIST_DIR}/ext/esp-usb/device/esp_tinyusb)
include($ENV{IDF_PATH}/tools/cmake/project.cmake)
project(mote)
