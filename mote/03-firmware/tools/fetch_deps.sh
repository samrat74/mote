#!/bin/sh
# Fetch pinned third-party components into ext/ (not stored in the repo).
#   LVGL 9.2.2 (MIT)            - same version as the P5 simulator
#   micro-opus 0.4.1 (Apache-2.0 wrapper, BSD-3 libopus, includes micro-ogg-demuxer)
#   esp_tinyusb 3.0.1 from espressif/esp-usb (Apache-2.0; TinyUSB MIT) for USB drive mode (E28)
set -e
cd "$(dirname "$0")/.."
mkdir -p ext
[ -d ext/lvgl ] || git clone -q --depth 1 -b v9.2.2 https://github.com/lvgl/lvgl.git ext/lvgl
[ -d ext/micro-opus ] || git clone -q --depth 1 -b v0.4.1 --recursive --shallow-submodules https://github.com/esphome-libs/micro-opus.git ext/micro-opus
if [ ! -d ext/esp-usb ]; then
  git clone -q https://github.com/espressif/esp-usb.git ext/esp-usb
  git -C ext/esp-usb checkout -q 09eae69e13af69dcfc966ac2732fbe8d8bbfe88c
  git -C ext/esp-usb submodule update -q --init --depth 1 device/esp_tinyusb/tinyusb
fi
echo "ext/ ready"
