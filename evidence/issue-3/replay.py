"""Reproduce the redacted side-contract receipts on pinned local Goal2 fixtures."""

import argparse
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "issue-15"))
from verify_live import CASE_SHA, CASES, DAT_SHA, digest, legal_pair, stable, worker

COMMAND = "goal2/match-command/1"


def command(view, action_id, action="hold", value=None):
    return dict(schema=COMMAND, identity=dict(view["identity"]), action_id=action_id, action=action, value=value)


def redact(view):
    return dict(view, identity=dict(view["identity"], session="local-session"))


def check_view(view):
    assert view["schema"] == "goal2/match-view/1"
    assert set(view) == {"schema", "identity", "observation", "rules", "actions"}
    assert set(view["identity"]) == {"session", "fixture", "phase", "decision", "revision", "slot", "team"}
    observation = view["observation"]
    assert not (set(observation) - {"minute", "score", "shootout_score", "events", "own", "opponent", "prompt"})
    assert set(observation["opponent"]) <= {"team", "eleven"}
    for row in observation["opponent"].get("eleven", ()):
        assert row is None or set(row) <= {"player", "position"}
    for row in observation["own"].get("players", ()):
        assert set(row) == {"player", "position", "available", "energy_bar", "tactics", "marking", "marking_current"}
        assert set(row["tactics"]) == {"defaults", "overrides", "effective"}
    assert all(set(event) == {"kind", "minute", "score"} for event in observation["events"])
    assert not view["rules"]["direct_player_input"]


def choose(case, view):
    phase, actions, own = view["identity"]["phase"], view["actions"], view["observation"]["own"]
    if phase == "pre_match" and case == "browser-start":
        marker, targets = next((w, ts) for w, ts in actions["set_marking"]["targets"].items() if len(ts) > 2)
        default = not own["tactics"][4]
        return "configure_team", dict(defence_system="full_pitch" if default else "half_pitch",
                                      marking=[[int(marker), targets[-1]]], own_tactics=[[int(marker), [True, None, False, None]]])
    if "offer" in actions and actions["offer"]["keeper_unavailable"]:
        return "offer", "accept"
    if "exchange" in actions and case == "keeper":
        pair = legal_pair(own, keeper=True)
        if pair:
            return "exchange", pair
    if "taker" in actions and case == "browser-start":
        return "taker", actions["taker"]["available"][0]
    if "shootout_order" in actions:
        return "shootout_order", actions["shootout_order"]["available"][:2]
    return "hold", None


def run(args, case, owners, state):
    fixture, seed, rules = CASES.get(case, (None, None, "original"))
    input_path = args.case_image if fixture else None
    edits, samples, statuses, sessions = [], {}, {}, {}
    dismissed_target = None
    stale_target = None
    dismissals = set()
    with worker(args.goal2, args.archaeology, "lab-3", owners, rules, input_path,
                extra_options=("--opponent-choices", "--match-contract")) as ask:
        if fixture:
            ask("open_case", fixture=fixture, source_sha256=CASE_SHA, managed=7, seed=seed, delay=0, frames=False)
        else:
            ask("open", state=state)
            assert ask("advance")["observation"]["status"] == "match"
            ask("configure", frames=True)
        action_count = 0
        for _ in range(1600):
            packet = ask("next", count=32)
            dismissals.update(event["data"]["player"] for event in packet["events"] if event["kind"] == "sending_off")
            if packet["exhausted"]:
                final = ask("match_view")["view"]
                check_view(final)
                official = ask("debug_result")["debug"]["result"]
                assert final["observation"]["score"] == official["score"], (case, final["observation"]["score"], official["score"])
                assert final["observation"].get("shootout_score") == (official["shootout"]["score"] if official["shootout"] else None)
                assert not final["actions"] and final["identity"]["phase"] == "post_match"
                assert ask("match_view")["view"] == final
                for edit in edits:
                    stored = ask("match_receipt", session=sessions[edit["action_id"]], action_id=edit["action_id"])["receipt"]
                    assert ask("match_receipt", session="other-session", action_id=edit["action_id"])["receipt"] is None
                    statuses[edit["action_id"]] = stored["status"]
                ask("discard")
                if case == "dismissal":
                    assert stale_target and stale_target["target"] == dismissed_target == 131
                return dict(controllers=owners, samples=list(samples.values()), edits=edits, statuses=statuses,
                            stale_target=stale_target, end=redact(final))
            if packet["decision"] is None:
                continue
            event = packet["events"][-1]
            phase = event["data"]["context"]
            current = ask("match_view")["view"]
            while current:
                check_view(current)
                samples.setdefault(phase, redact(current))
                action_count += 1
                side = current["identity"]["slot"]
                action, value = choose(case, current)
                requested = command(current, f"action-{action_count}", action, value)
                invalid = dict(requested, identity=dict(requested["identity"], slot=1 - side))
                wrong = ask("match_command", command=invalid)["receipt"]
                assert wrong["status"] == "refused" and wrong["reason"] == "wrong_side"
                invalid = dict(requested, identity=dict(requested["identity"], revision=0))
                assert ask("match_command", command=invalid)["receipt"]["status"] == "expired"
                invalid = dict(requested, identity=dict(requested["identity"], phase="post_match"))
                assert ask("match_command", command=invalid)["receipt"]["status"] == "expired"
                if current["actions"].get("set_marking", {}).get("targets"):
                    targets = current["actions"]["set_marking"]["targets"]
                    marker = int(next(iter(targets)))
                    if case == "dismissal" and side == 1 and phase == "pre_match" and 131 in targets[str(marker)]:
                        dismissed_target = 131
                    gone = case == "dismissal" and side == 1 and phase != "pre_match" and dismissed_target in dismissals
                    target = dismissed_target if gone else 65535
                    assert target not in targets[str(marker)], (phase, side, target, dismissals, targets[str(marker)])
                    invalid = command(current, "no-longer-visible-target", "set_marking", [marker, target])
                    denied = ask("match_command", command=invalid)["receipt"]
                    assert denied["status"] == "refused"
                    if gone and stale_target is None:
                        stale_target = dict(phase=phase, target=target, receipt=denied)
                assert ask("match_view")["view"] == current
                applied = ask("match_command", command=requested)["receipt"]
                assert applied["status"] in ("applied", "pending"), (case, current["identity"], action, applied)
                if action != "hold":
                    sessions[requested["action_id"]] = current["identity"]["session"]
                    edits.append(dict(receipt=applied, action_id=requested["action_id"], action=action, value=value, phase=phase, side=side))
                duplicate = ask("match_command", command=requested)["receipt"]
                assert duplicate["status"] == "refused", duplicate
                current = ask("match_view")["view"]
            if phase == "pre_match":
                ask("answer", decision=packet["decision"], answer={})
            else:
                live = ask("debug_live_view")["debug"]
                ask("debug_advance", decision=packet["decision"], live_decision=live["decision"])
    raise AssertionError(f"{case} did not reach the official result")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--goal2", type=Path, required=True)
    parser.add_argument("--archaeology", type=Path, required=True)
    parser.add_argument("--dat", type=Path, required=True)
    parser.add_argument("--case-image", type=Path, required=True)
    parser.add_argument("--case", action="append", choices=("browser-start", "keeper", "dismissal", "extra-time", "shootout"))
    args = parser.parse_args()
    assert sys.implementation.name == "pypy" and sys.version_info[:2] == (3, 11)
    source = args.dat.read_bytes()
    assert digest(source) == DAT_SHA and digest(args.case_image.read_bytes()) == CASE_SHA
    sys.path.insert(0, str(args.archaeology / "runtime"))
    from original_match import route
    from original_match.port.tables import load

    tables = load(args.archaeology / "static/goal-exe/tables")
    state = route.new_game(source, tables, date="1990-12-25", time=(8, 0, 0, 0), country=20, manager_name="K Ees")
    start = digest(stable(state))
    results = {}
    for case in args.case or ("browser-start", "keeper", "dismissal", "extra-time", "shootout"):
        owners = (["script", "native"], ["native", "script"]) if case == "browser-start" else (["script", "script"],)
        results[case] = [run(args, case, pair, state) for pair in owners]
    assert digest(stable(state)) == start
    assert digest(args.dat.read_bytes()) == DAT_SHA and digest(args.case_image.read_bytes()) == CASE_SHA
    print(json.dumps(results, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
