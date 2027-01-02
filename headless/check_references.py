"""Check the reference pilot receipts without proprietary game inputs."""

import argparse
import hashlib
import json
from pathlib import Path

from benchmark_references import MANIFEST
from reference_managers import HOLD, OUTFIELD_LIMIT, ROLE_FIT


def fingerprint(trial):
    fields = ("fixture", "managed_slot", "decisions", "requests", "cpu_tactic_transitions", "official", "cpu_changes")
    payload = json.dumps({key: trial[key] for key in fields}, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(payload).hexdigest()


def validate(receipt):
    trials = receipt["watched"]
    expected = {(side, profile) for side in MANIFEST["assignments"] for profile in MANIFEST["profiles"]}
    assert {(trial["assignment"], trial["policy"]) for trial in trials} == expected
    assert len(trials) == len(expected)
    for trial in trials:
        assignment = MANIFEST["assignments"][trial["assignment"]]
        slot = assignment["slot"]
        assert trial["route"] == "stock_watched" and trial["status"] == "completed", trial
        assert trial["fixture"] == MANIFEST["fixture"] and trial["managed_slot"] == slot
        assert trial["goal2"] == MANIFEST["goal2"] and trial["input"] == assignment["save"] and trial["source_unchanged"]
        assert trial["published_score"] == trial["official"]["score"]
        assert trial["late_review"] and set(trial["action_statuses"]) <= {"applied", "pending"}
        edits = [row for row in trial["decisions"] if row["rule"] == "role_fit"]
        assert len(edits) <= OUTFIELD_LIMIT
        if trial["policy"] == HOLD:
            assert not edits
        else:
            assert edits
        for edit in edits:
            off, on = edit["value"]
            eleven = edit["effective"]["eleven"]
            assert edit["status"] == "applied" and off not in eleven and on in eleven
        assert len(trial["cpu_changes"]) == trial["official"]["substitutions"][1 - slot]
        assert all(row["fixture"] != trial["fixture"] for row in trial["silent_calendar"])
        key = f'{trial["assignment"]}/{trial["policy"]}'
        assert receipt["initial_run_fingerprints"][key] == fingerprint(trial)
    for assignment in MANIFEST["assignments"]:
        hold, role = (next(row for row in trials if row["assignment"] == assignment and row["policy"] == profile)
                      for profile in (HOLD, ROLE_FIT))
        assert hold["initial_eleven"] == role["initial_eleven"]
        assert hold["silent_calendar"] == role["silent_calendar"] and hold["silent_calendar"]
        assert hold["world_ranks"] == role["world_ranks"]
        assert len(hold["strength_bands"]) == 2

    assert any(trial["cpu_changes"] for trial in trials)
    assert any(trial["cpu_tactic_transitions"] for trial in trials)
    assistant = receipt["assistant"]
    assert assistant["route"] == "national_squad_assistant" and assistant["pre_match"] and assistant["source_unchanged"]
    assert assistant["published"] and assistant["revision_delta"] == 1
    assert assistant["capacity"] == assistant["occupied_after"] > assistant["occupied_before"]
    keeper = receipt["keeper"]
    assert [trial["policy"] for trial in keeper] == MANIFEST["profiles"]
    for trial in keeper:
        assert trial["status"] == "completed" and trial["source_unchanged"] and trial["input"] == MANIFEST["keeper"]["image"]
        assert trial["prefix_policy"] == HOLD
        offer, = [row for row in trial["choices"] if row["rule"] == "keeper_emergency"]
        cover, = [row for row in trial["choices"] if row["rule"] == "keeper_cover"]
        assert offer["status"] == cover["status"] == "applied"
        assert cover["value"] == [121, 132] and cover["budget_after"] == cover["budget_before"] - 1
    assert keeper[0]["official"]["score"] == keeper[1]["official"]["score"]


def assemble(directory):
    def read(name):
        return json.loads((directory / f"{name}.json").read_text())

    pilot = dict(watched=[], assistant=read("assistant"), keeper=read("keeper"), initial_run_fingerprints={})
    for side in MANIFEST["assignments"]:
        for profile in MANIFEST["profiles"]:
            tag = profile.replace("/", "_")
            initial = read(f"{side}-{tag}-1")
            repeat = read(f"{side}-{tag}-2")
            pilot["initial_run_fingerprints"][f"{side}/{profile}"] = fingerprint(initial)
            pilot["watched"].append(repeat)
    return pilot


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("receipt", type=Path, nargs="?")
    parser.add_argument("--assemble", type=Path, metavar="PILOT_DIR")
    args = parser.parse_args()
    if (args.receipt is None) == (args.assemble is None):
        parser.error("Pass either a receipt or --assemble PILOT_DIR.")
    pilot = assemble(args.assemble) if args.assemble else json.loads(args.receipt.read_text())
    validate(pilot)
    if args.assemble:
        print(json.dumps(pilot, indent=2, sort_keys=True))
    else:
        print("Validated both paired reference assignments, keeper cover, and the separate squad assistant receipt.")


if __name__ == "__main__":
    main()
