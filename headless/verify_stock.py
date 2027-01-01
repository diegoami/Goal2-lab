"""Compare the release season worker with a completed explicit-hold trial."""

import argparse
import hashlib
import json
from pathlib import Path
import sys

from run_goal2 import Fixtures, digest, stable


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--goal2", required=True, type=Path)
    parser.add_argument("--archaeology", required=True, type=Path)
    parser.add_argument("--manifest", required=True, type=Path)
    parser.add_argument("--dat", required=True, type=Path)
    parser.add_argument("batch_receipt", type=Path)
    args = parser.parse_args()
    args.case_image = None
    fixtures = Fixtures(args, json.loads(args.manifest.read_bytes()))
    fixtures.prepare(["holland"])
    sys.path.insert(0, str(args.goal2.resolve()))
    from goal2.game.season_worker import SeasonRequestError, SeasonWorker

    worker = SeasonWorker()
    serial = 0

    def request(action, **fields):
        nonlocal serial
        serial += 1
        return worker.dispatch(dict(op="season", action=action, request=serial, **fields))

    original = fixtures.states["holland"]
    request("open", state=original)
    request("advance")
    try:
        request("debug_live_view")
    except SeasonRequestError:
        pass
    else:
        raise AssertionError("debug authority entered the stock worker")
    request("configure")
    hasher = hashlib.sha256()
    for _ in range(1024):
        packet = request("next")
        for event in packet["events"]:
            hasher.update(stable(event) + b"\n")
        if packet["decision"] is not None:
            phase = packet["events"][-1]["data"]["context"]
            answer = {"opportunity": "timeout"} if phase == "substitution_opportunity" else {}
            request("answer", decision=packet["decision"], answer=answer)
        if packet["exhausted"]:
            break
    else:
        raise RuntimeError("stock match exceeded the bounded event budget")
    match = worker.session.pending_match
    result = match.result()
    stock = dict(event_sha256=hasher.hexdigest(), draws_sha256=digest(stable(match.st["draws"])),
                 result={k: result[k] for k in ("score", "winner", "substitution_budget", "extra_time")})
    stock["result"]["shootout_score"] = result["shootout"]["score"] if result["shootout"] else None
    trial = json.loads(args.batch_receipt.read_bytes())["runs"]["holland-0-hold"]
    assert stock == {k: trial[k] for k in stock}
    assert digest(stable(original)) == trial["start_sha256"] and fixtures.unchanged()
    request("discard")
    print(json.dumps(dict(mode="debug", comparison="stock with explicit debug hold", **stock),
                     indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
