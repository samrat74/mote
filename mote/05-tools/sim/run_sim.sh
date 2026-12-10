#!/bin/sh
# Build the simulator and save PNG screenshots to ../screenshots. Needs: gcc, cmake, python3 + Pillow.
set -e
HERE=$(cd "$(dirname "$0")" && pwd)
LVGL=${LVGL_DIR:-/tmp/lvgl}
[ -d "$LVGL" ] || git clone --depth 1 --branch v9.2.2 https://github.com/lvgl/lvgl.git "$LVGL"
cmake -S "$HERE" -B /tmp/mote_sim_build -DLVGL_DIR="$LVGL" >/dev/null
cmake --build /tmp/mote_sim_build -j4 >/dev/null
OUT="$HERE/../screenshots"; mkdir -p "$OUT"
/tmp/mote_sim_build/mote_sim "$OUT"
python3 -I - "$OUT" <<'PY'
import sys, glob
from PIL import Image
for p in glob.glob(sys.argv[1] + "/*.ppm"):
    im = Image.open(p); im.save(p[:-4] + ".png"); im.resize((384, 384), Image.NEAREST).save(p[:-4] + "_x3.png")
    import os; os.remove(p)
PY
echo "Screenshots in $OUT"
