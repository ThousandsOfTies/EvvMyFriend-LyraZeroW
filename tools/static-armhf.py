"""Cross-build the pinned application for the Lyra Zero W without a vendor sysroot."""
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "sources/gar-tools/composition"))
from product import Product
from package import verify_binaries


def main():
    product = Product(ROOT).validate()
    profile = product.profile
    if (profile["board"], profile["architecture"], profile["abi"]) != (
            "lyra-zero-w", "armv7l", "gnueabihf"):
        raise ValueError("Expected Lyra Zero W ARMv7 hard-float")
    # build-native.sh accepts single executable paths for CC and CXX.
    # Add -static without changing shared sources or the selected board definition.
    with tempfile.TemporaryDirectory(prefix="evv-armhf-") as folder:
        compilers = {}
        for key, driver in (("cc", "gcc"), ("cxx", "g++")):
            name = "arm-linux-gnueabihf-" + driver
            if not shutil.which(name):
                raise ValueError(f"Missing cross compiler: {name}")
            wrapper = Path(folder) / driver
            wrapper.write_text(f'#!/bin/sh\nexec {name} -static "$@"\n', encoding="ascii")
            wrapper.chmod(0o700)
            compilers[key] = str(wrapper)
            os.environ.pop(key.upper(), None)
        profile["toolchain"] = compilers
        out = product.build()
    # Reuse the same ABI check and packaging path as the SDK build.
    verify_binaries(product)
    for name in product.data["build"]["outputs"]:
        info = subprocess.check_output(["arm-linux-gnueabihf-readelf", "-l", "-d", "-A",
                                        str(out / name)], text=True, env=dict(os.environ, LC_ALL="C"))
        if "INTERP" in info or "NEEDED" in info or "Tag_CPU_arch: v7" not in info:
            raise ValueError(f"Expected a static ARMv7 executable: {name}")
        print(f"ARMv7 static: {name}")


if __name__ == "__main__":
    main()
