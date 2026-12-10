#!/bin/sh
# Fetch pinned third-party components into ext/ (not stored in the repo).
#   LVGL 9.2.2 (MIT)            - same version as the P5 simulator
#   micro-opus 0.4.1 (Apache-2.0 wrapper, BSD-3 libopus, includes micro-ogg-demuxer)
set -e
cd "$(dirname "$0")/.."
mkdir -p ext
[ -d ext/lvgl ] || git clone -q --depth 1 -b v9.2.2 https://github.com/lvgl/lvgl.git ext/lvgl
[ -d ext/micro-opus ] || git clone -q --depth 1 -b v0.4.1 --recursive --shallow-submodules https://github.com/esphome-libs/micro-opus.git ext/micro-opus
echo "ext/ ready"
