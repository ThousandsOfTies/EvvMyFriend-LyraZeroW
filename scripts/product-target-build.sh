#!/bin/sh
set -eu
ROOT=$(CDPATH= cd -- "$(dirname "$0")/.." && pwd)
if [ "${EVV_ARMHF_STATIC:-0}" = 1 ]; then
    python3 "$ROOT/tools/static-armhf.py"
else
    python3 "$ROOT/tools/product.py" build
fi
python3 "$ROOT/tools/product.py" package --output artifacts/from-codespace
