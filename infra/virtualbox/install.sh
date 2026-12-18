#!/bin/sh
set -eu
cd /home/gar/GarMyFriend-LyraZeroW
mkdir -p build /home/gar/.config/garmyfriend-lyra-zero-w
make -B -C repos/tools/targets/linux-device/runtime/gc9a01-stub CC=gcc BIN=/home/gar/GarMyFriend-LyraZeroW/build/cuse_spi_gc9a01
GAR_TOOLS_ROOT="$PWD/repos/tools" GAR_BUILD_DIR="$PWD/build" CC=gcc CXX=g++ sh repos/app/tools/build-native.sh
sudo install -m 0644 infra/virtualbox/garmyfriend-lyra-zero-w.service /etc/systemd/system/
sudo install -m 0644 infra/virtualbox/garmyfriend-lyra-zero-w-panel.service /etc/systemd/system/
sudo install -m 0644 infra/virtualbox/garmyfriend-lyra-zero-w-devices.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable garmyfriend-lyra-zero-w.service garmyfriend-lyra-zero-w-panel.service
# Remove obsolete Product modules and the old actuator configuration on upgrades.
rm -f simulation/runtime.cjs simulation/linux-devices.cjs simulation/rotary-input.cjs hardware/i2c.csv build/cuse_i2c
rm -f hardware/modules.json hardware/pin-plan.json
sudo systemctl restart garmyfriend-lyra-zero-w-devices.service
sudo systemctl restart garmyfriend-lyra-zero-w.service
sudo systemctl restart garmyfriend-lyra-zero-w-panel.service
sudo systemctl --no-pager --full status garmyfriend-lyra-zero-w.service garmyfriend-lyra-zero-w-panel.service garmyfriend-lyra-zero-w-devices.service
