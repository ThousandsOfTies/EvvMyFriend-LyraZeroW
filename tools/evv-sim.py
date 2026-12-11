"""Run the Lyra face App and rotary on virtual Linux devices."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
from urllib.request import Request, urlopen

from embedded_workbench.linux_sim import build_devices, local_devices
from embedded_workbench.simulation import endpoint, healthy, until

ROOT = Path(__file__).resolve().parents[1]
PRODUCT = json.loads((ROOT / "product.json").read_text(encoding="utf-8"))
TOOLS = ROOT / PRODUCT["components"]["tools"]
APP = ROOT / PRODUCT["components"]["application"]
RUNTIME = TOOLS / "targets/linux-device/runtime"
HARDWARE = ROOT / PRODUCT["hardware"]["simulation"]
OUTPUT = ROOT / "artifacts/evv/simulation"
HEALTH = PRODUCT["evv"]["simulator"]["health_url"]
PANEL = HEALTH.removesuffix("/health")


def call(path, data=None):
    request = PANEL + path
    if data is not None:
        request = Request(request, json.dumps(data).encode(), {"Content-Type": "application/json"})
    with urlopen(request, timeout=3) as response:
        return response.read()


def test_frame():
    frame = call("/api/io/frame")
    if len(frame) != 240 * 240 * 2 or len(set(zip(frame[::2], frame[1::2]))) <= 1:
        raise ValueError("Expected a rendered 240 x 240 RGB565 frame")
    print("Display SHA-256:", hashlib.sha256(frame).hexdigest())


def build():
    subprocess.run([sys.executable, str(ROOT / "tools/product.py"), "hardware",
                    "--environment", "simulation"], check=True)
    OUTPUT.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ, GAR_TOOLS_ROOT=str(TOOLS), GAR_BUILD_DIR=str(OUTPUT))
    subprocess.run(["sh", str(APP / PRODUCT["build"]["script"])], env=env, check=True)
    build_devices(RUNTIME, OUTPUT, HARDWARE)
    print(OUTPUT)


def run():
    if not (OUTPUT / "device-output").is_file():
        raise ValueError("Run evv product build --for simulation first")
    with local_devices(runtime=RUNTIME, hardware=HARDWARE, binaries=OUTPUT, port=8080) as sim:
        sim.start_bridge()
        sim.start_stubs()
        sim.launch(["node", str(ROOT / PRODUCT["launch"]["entrypoint"])],
                   env={"GAR_BIN_DIR": str(OUTPUT), "GAR_FRIEND_LIVE": "0"})
        sim.launch(["node", str(ROOT / "simulation/server.cjs"), "--port", str(endpoint(HEALTH).port)],
                   env={"GAR_SIM_ENVIRONMENT": "evv-wsl", "ROBOT_PANEL_ORIGIN": ""})
        until(lambda: healthy(HEALTH), children=sim.children)
        sim.wait()


def test():
    test_frame()
    state = json.loads(call("/api/state"))
    before = state["rotary"]["counter"]
    call("/api/rotary", {"action": "rotate", "direction": 1})
    until(lambda: json.loads(call("/api/state"))["rotary"]["counter"] != before)
    print("PASS: WebPanel rotary input and native SPI frame")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("build", "run", "test"))
    try:
        {"build": build, "run": run, "test": test}[parser.parse_args().action]()
    except KeyboardInterrupt:
        pass
    except (OSError, KeyError, ValueError, RuntimeError, subprocess.CalledProcessError) as error:
        sys.exit(f"MyFriend simulator: {error}")
