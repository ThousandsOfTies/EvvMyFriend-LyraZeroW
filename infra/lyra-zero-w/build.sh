#!/bin/sh
set -eu
ROOT=$(CDPATH= cd -- "$(dirname "$0")/../.." && pwd)
export EVV_BOARD_SDK="${EVV_BOARD_SDK:-${EVV_LYRA_SDK:-}}"
exec python3 "$ROOT/tools/product.py" build
