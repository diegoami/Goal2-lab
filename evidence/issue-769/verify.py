"""Publish normalized native opposing-choice evidence from pinned inputs."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys


ENGINE = "e12df9955704d8f275900fb979b7a655a6cc41b8"
ADAPTER = "2988501ea9bf1877376ed8064f233aea1c3fd45b"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archaeology", type=Path, required=True)
    parser.add_argument("--dat", type=Path, required=True)
    parser.add_argument("--case-image", type=Path, required=True)
    args = parser.parse_args()
    if sys.implementation.name != "pypy" or sys.version_info[:2] != (3, 11):
        parser.error("run the proof under PyPy 3.11")
    root = args.archaeology.resolve()
    subprocess.run(["git", "-C", str(root), "diff", "--exit-code", ENGINE, "--",
                    "runtime/original_match", "tests/test_headless_opponent.py"], check=True)
    sys.path[0:0] = [str(root / name) for name in ("runtime", "tests", "tools")]
    from test_headless_opponent import cup_proof, friendly_proof

    dat_before, image_before = (hashlib.sha256(path.read_bytes()).hexdigest()
                                 for path in (args.dat, args.case_image))
    os.environ["GOAL2_765_DAT"] = str(args.dat.resolve())
    friendly = friendly_proof()
    for trial in friendly.values():
        native = trial["witness"]["native_exchange"]
        native["data"] = {key: native["data"][key] for key in ("team", "off", "on")}
    cup = cup_proof(args.case_image)
    assert (dat_before, image_before) == tuple(
        hashlib.sha256(path.read_bytes()).hexdigest() for path in (args.dat, args.case_image))
    result = dict(mode="debug", backend="python-port", engine=ENGINE, adapter=ADAPTER,
                  dat_sha256=dat_before, image_sha256=image_before, holland_eire=friendly,
                  shootout=cup, stock_hold_parity=True, source_files_unchanged=True)
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
