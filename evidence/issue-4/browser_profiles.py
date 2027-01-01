"""Read the four ordinary registration profiles through the Goal2 browser host."""

import argparse
import hashlib
import json
from pathlib import Path
import sys


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--goal2', type=Path, required=True)
    parser.add_argument('--dat', type=Path, required=True)
    args = parser.parse_args()
    sys.path.insert(0, str(args.goal2.resolve()))
    from goal2.tests.test_webapp_bench_contract import browser_bench

    before = hashlib.sha256(args.dat.read_bytes()).digest()
    cases = [browser_bench(str(args.dat), capacity, extras, times)
             for capacity, extras, times in ((20, 0, 6), (22, 0, 1), (22, 1, 1), (22, 2, 2))]
    assert hashlib.sha256(args.dat.read_bytes()).digest() == before
    print(json.dumps(cases, indent=2, sort_keys=True))


if __name__ == '__main__':
    main()
