"""Run each frozen policy through the registered keeper injury and official result."""

import argparse
import json
from pathlib import Path
import sys

from benchmark_references import MANIFEST, finish_summary, sha, validate_inputs
from reference_managers import HOLD, Manager, command

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "evidence" / "issue-15"))
from verify_live import worker


def run(args, profile):
    case = MANIFEST["keeper"]
    manager, choices, pending = Manager(HOLD), [], []
    with worker(args.goal2.resolve(), args.archaeology.resolve(), "lab-6-keeper", ["script", "native"],
                case["rules"], args.case_image.resolve(), extra_options=("--match-contract",)) as ask:
        ask("open_case", fixture=case["fixture"], source_sha256=case["image"], managed=case["managed"],
            seed=case["seed"], delay=case["delay"], frames=False)
        for _ in range(1600):
            packet = ask("next", count=32)
            if packet["exhausted"]:
                result = ask("debug_result")["debug"]["result"]
                final = ask("match_view")["view"]
                assert final["observation"]["score"] == result["score"]
                for row, session, action_id in pending:
                    receipt = ask("match_receipt", session=session, action_id=action_id)["receipt"]
                    row["status"] = receipt["status"]
                ask("discard")
                cover, = [row for row in choices if row["rule"] == "keeper_cover"]
                assert any(row["rule"] == "keeper_emergency" and row["status"] == "applied" for row in choices), choices
                assert cover["status"] == "applied" and cover["budget_after"] == cover["budget_before"] - 1
                assert any([e["off"], e["on"]] == cover["value"] and e["team"] == cover["slot"]
                           for e in result["substitutions"])
                return dict(route="headless_debug_keeper", policy=profile, prefix_policy=HOLD, status="completed", choices=choices,
                            official=finish_summary(result), input=case["image"], source_unchanged=True)
            if packet["decision"] is None:
                continue
            phase = packet["events"][-1]["data"]["context"]
            view = ask("match_view")["view"]
            while view and view["actions"]:
                identity = view["identity"]
                emergency = view["observation"].get("prompt", {}).get("keeper_unavailable")
                if identity["phase"] == "substitution_opportunity" and emergency:
                    manager.profile = profile
                choice = manager.choose(view)
                action, value, why = choice
                action_id = f"reference-{len(choices) + 1}"
                receipt = ask("match_command", command=command(view, action_id, choice))["receipt"]
                assert receipt["status"] in ("applied", "pending"), (identity, choice, receipt)
                manager.record(view, choice, receipt["status"])
                fresh = ask("match_view")["view"]
                row = dict(phase=identity["phase"], slot=identity["slot"], minute=view["observation"]["minute"],
                           action=action, value=value, rule=why, status=receipt["status"])
                if action == "exchange":
                    own = receipt["effective"]["own"]
                    native = ask("debug_observe")["debug"]["teams"][identity["slot"]]
                    assert value[-1] in own["eleven"] and value[0] not in own["eleven"]
                    row.update(budget_before=view["rules"]["substitutions_left"],
                               budget_after=native["substitutions_left"])
                choices.append(row)
                if receipt["status"] == "pending":
                    pending.append((row, identity["session"], action_id))
                if fresh == view:
                    raise RuntimeError(f"Unchanged decision after {action}")
                view = fresh
            if phase == "pre_match":
                ask("answer", decision=packet["decision"], answer={})
            else:
                live = ask("debug_live_view")["debug"]
                ask("debug_advance", decision=packet["decision"], live_decision=live["decision"])
    raise RuntimeError("Keeper scenario did not reach the official result")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--goal2", required=True, type=Path)
    parser.add_argument("--archaeology", required=True, type=Path)
    parser.add_argument("--dat", required=True, type=Path)
    parser.add_argument("--case-image", required=True, type=Path)
    args = parser.parse_args()
    validate_inputs(args)
    expected = MANIFEST["keeper"]["image"]
    if sha(args.case_image) != expected:
        parser.error("Keeper image differs from the private case pin.")
    trials = [run(args, profile) for profile in MANIFEST["profiles"]]
    if sha(args.case_image) != expected or sha(args.dat) != MANIFEST["dat"]:
        raise RuntimeError("The authorized input files changed.")
    print(json.dumps(trials, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
