"""Reproduce the live Goal2 worker acceptance on pinned local fixture sources."""

import argparse
from contextlib import contextmanager
import hashlib
import json
from pathlib import Path
from queue import Queue
import subprocess
import sys
from threading import Thread


CASE_SHA = "e0afff6751747233f6ab8b9ba73dab0790b7509f15257ed7ae24f528b935657d"
DAT_SHA = "bc5e5c04434d31f350eb7803afc3810333393e049d50dde559797a5b068c60ca"
CASES = {
    "keeper": ([7, 19, 21, 1], 45009, "original"),
    "dismissal": ([7, 19, 40, 200], 1, "original"),
    "extra-time": ([7, 19, 39, 200], None, "owner"),
    "shootout": ([7, 19, 42, 200], None, "owner"),
    "once": (None, None, "original"),
    "fixed": (None, None, "original"),
}


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def stable(value):
    return json.dumps(value, separators=(",", ":"), sort_keys=True, allow_nan=False).encode()


@contextmanager
def worker(goal2, archaeology, run_id, owners, rules, case_image=None, *, extra_options=()):
    command = [sys.executable, "-m", "tools.headless_debug_worker", "--archaeology", str(archaeology),
               "--run-id", run_id, "--controllers", *owners, "--live", "--rules", rules, *extra_options]
    if case_image:
        command.extend(("--case-image", str(case_image)))
    with subprocess.Popen(command, cwd=goal2, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                          text=True, encoding="utf-8") as child:
        messages = Queue()

        def read():
            for line in child.stdout:
                messages.put(line)
            messages.put(None)

        reader = Thread(target=read, daemon=True)
        reader.start()
        serial = 0

        def ask(action, *, refused=False, **fields):
            nonlocal serial
            serial += 1
            query = dict(op="season", action=action, request=serial, **fields)
            child.stdin.write(stable(query).decode() + "\n")
            child.stdin.flush()
            line = messages.get(timeout=60)
            if line is None:
                raise RuntimeError(f"worker stopped during {action}")
            reply = json.loads(line)
            if reply.get("request") != serial:
                raise RuntimeError("response belongs to a different request")
            if refused:
                assert reply.get("status") == "refused", reply
            elif not reply.get("ok"):
                raise RuntimeError(f"{action} failed: {reply}")
            return reply

        try:
            yield ask
        finally:
            if child.poll() is None:
                child.stdin.close()
                try:
                    child.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    child.kill()
                    child.wait(timeout=5)
            reader.join(timeout=5)


def legal_pair(team, *, keeper=False):
    players = {p["player"]: p for p in team["players"]}
    for out in team["eleven"]:
        outgoing = players[out]
        if keeper and (outgoing["position"] != 0 or outgoing["available"]):
            continue
        if not keeper and (not outgoing["position"] or not outgoing["available"]):
            continue
        for on in team["bench"]:
            if on and players[on]["available"] and players[on]["position"] == outgoing["position"]:
                return [out, on]
    return None


def choose(case, view, event):
    team, actions = view["team"], view["actions"]
    phase = view["phase"]
    if "offer" in actions:
        value = "accept" if actions["offer"]["keeper_unavailable"] else "timeout"
        return dict(action="offer", value=value)
    if case == "dismissal" and phase == "set_piece" and actions["set_piece"]["available"]:
        return dict(action="set_piece", value=actions["set_piece"]["available"][0])
    if phase == "shootout_order" and actions["shootout_order"]["available"]:
        return dict(action="shootout_order", value=actions["shootout_order"]["available"][:2])
    if "exchange" in actions and ((case == "keeper" and phase == "substitution")
                                  or (case == "extra-time" and phase == "extra_time" and event["data"]["half"] == 1)):
        pair = legal_pair(team, keeper=case == "keeper")
        if pair:
            return dict(action="exchange", value=pair)
    if team["team"] == 8 and phase == "half_time":
        if case == "once":
            return dict(action="edit", value={"defence_system": "full_pitch"})
        if case == "fixed":
            return dict(action="fixed_defence_system",
                        value={"value": "full_pitch", "minutes": [45, 93], "stops": ["half_time", "pause"]})
    return dict(action="hold")


def run(args, case, state):
    fixture, seed, rules = CASES[case]
    pauses = [65, 80] if fixture is None else []
    prefix = hashlib.sha256()
    trace, interventions, stops, refusals = [], [], [], []
    exchanged = {}
    owners = ["script", "script"]
    with worker(args.goal2, args.archaeology, case, owners, rules, args.case_image if fixture else None) as ask:
        if fixture:
            fields = dict(fixture=fixture, source_sha256=CASE_SHA, managed=7, seed=seed, delay=0, frames=False)
            ask("open_case", refused=True, **dict(fields, source_sha256="0" * 64))
            opened = ask("open_case", **fields)
        else:
            opened = ask("open", state=state)
            assert ask("advance")["observation"]["status"] == "match"
            ask("configure", frames=True)
        for _ in range(1200):
            packet = ask("next")
            for event in packet["events"]:
                prefix.update(stable(event) + b"\n")
                if event["kind"] in {"injury", "sending_off", "substitution", "shootout_kick"}:
                    keys = ("team", "player", "off", "on", "scored", "shootout_score")
                    trace.append(dict(kind=event["kind"], minute=event["minute"],
                                      **{k: event["data"][k] for k in keys if k in event["data"]}))
            decision = packet["decision"]
            if decision is not None:
                event = packet["events"][-1]
                phase = event["data"]["context"]
                if phase == "pre_match":
                    while (identity := ask("debug_view")["debug"]["identity"]):
                        ask("debug_submit", command=dict(identity, action="hold", action_id=f"setup-{identity['slot']}"))
                    ask("answer", decision=decision, answer={})
                    continue
                view = ask("debug_live_view")["debug"]
                while (identity := view["identity"]):
                    team = view["team"]
                    slot = identity["slot"]
                    own = choose(case, view, event)
                    command = dict(identity, action_id=f"live-{decision}-{slot}", **own)
                    if case == "extra-time" and phase == "extra_time" and event["data"]["half"] == 2:
                        if slot in exchanged and "exchange" in view["actions"]:
                            rejected = dict(command, action="exchange", value=exchanged[slot][::-1])
                            refused = ask("debug_live_submit", refused=True, command=rejected)
                            assert "eligible" in refused["error"]
                            assert ask("debug_live_view")["debug"] == view
                            refusals.append(dict(kind="re-entry", slot=slot, reason=refused["error"]))
                        if not team["substitutions_left"]:
                            assert "exchange" not in view["actions"]
                    if case == "dismissal" and phase == "half_time":
                        red = [p for p in team["players"] if p["dismissed"]]
                        if red:
                            off = red[0]["player"]
                            assert off == 131
                            candidate = legal_pair(team)
                            if candidate:
                                refused = ask("debug_live_submit", refused=True,
                                              command=dict(command, action="exchange", value=[off, candidate[1]]))
                                assert ask("debug_live_view")["debug"] == view
                                refusals.append(dict(kind="dismissed", slot=slot, reason=refused["error"]))
                    receipt = ask("debug_live_submit", command=command)["debug"]
                    assert ask("debug_live_submit", command=command)["debug"] == receipt
                    if command["action"] != "hold":
                        interventions.append(dict(phase=phase, minute=event["minute"], slot=slot, input=own,
                                                  prefix_sha256=prefix.hexdigest(), status=receipt["status"],
                                                  remaining=receipt["after"]["substitutions_left"],
                                                  effective=receipt["after"]["defence_system"]))
                    if command["action"] == "exchange":
                        exchanged[slot] = command["value"]
                    if phase in ("pause", "half_time", "extra_time"):
                        stops.append(dict(phase=phase, minute=event["minute"], half=event["data"].get("half"),
                                          slot=slot, score=event["score"], before=team["defence_system"],
                                          remaining=team["substitutions_left"]))
                    view = ask("debug_live_view")["debug"]
                ask("debug_advance", decision=decision, live_decision=view["decision"])
            if packet["exhausted"]:
                break
            if decision is None and pauses and packet["frames"] and packet["frames"][-1]["minute"] >= pauses[0]:
                if ask("pause")["paused"]:
                    pauses.pop(0)
        else:
            raise RuntimeError("match exceeded the bounded event budget")
        completed = ask("debug_result")["debug"]
        result = completed["result"]
        if fixture:
            ask("discard")
        else:
            published = ask("resume")["observation"]
            official, = [row for row in published["played_fixtures"] if row["fixture"] == 9]
            assert official["score"] == result["score"]
    return dict(case=case, fixture=fixture or [8, 20, 9, 1], seed=seed, rules=rules,
                engine=opened["engine_revision"], source_sha256=CASE_SHA if fixture else DAT_SHA,
                status="official_result", event_sha256=prefix.hexdigest(), draws_sha256=digest(stable(completed["draws"])),
                result={key: result[key] for key in ("score", "winner", "extra_time", "substitution_budget")},
                shootout_score=result["shootout"]["score"] if result["shootout"] else None,
                trace=trace, stops=stops, interventions=interventions, refusals=refusals,
                native_changes=completed["native_changes"], fixed=completed["fixed_applications"])


def verify(rows):
    results = {row["case"]: row for row in rows}
    keeper = results.get("keeper")
    if keeper:
        assert any(e["kind"] == "injury" and e.get("player") == 121 for e in keeper["trace"])
        assert any(e["kind"] == "substitution" and (e.get("off"), e.get("on")) == (121, 132)
                   for e in keeper["trace"])
        assert any(row["input"] == {"action": "offer", "value": "timeout"} for row in keeper["interventions"])
    dismissal = results.get("dismissal")
    if dismissal:
        assert any(e["kind"] == "sending_off" and e.get("player") == 131 for e in dismissal["trace"])
        assert any(e["kind"] == "dismissed" for e in dismissal["refusals"])
        assert not any(e.get("off") == 131 for e in dismissal["trace"])
    extra = results.get("extra-time")
    if extra:
        assert extra["result"]["extra_time"] and extra["result"]["substitution_budget"] == [5, 5]
        halves = [s for s in extra["stops"] if s["phase"] == "extra_time"]
        assert [(s["half"], s["slot"], s["remaining"]) for s in halves] == [
            (1, 0, 5), (1, 1, 1), (2, 0, 4), (2, 1, 0)
        ]
        assert any(e["kind"] == "re-entry" for e in extra["refusals"])
    shootout = results.get("shootout")
    if shootout:
        assert shootout["shootout_score"] == [4, 3]
        assert any(row["input"] == {"action": "shootout_order", "value": [121, 123]}
                   for row in shootout["interventions"])
        assert [row["player"] for row in shootout["trace"]
                if row["kind"] == "shootout_kick" and row["team"] == 0][:2] == [121, 123]
    if "fixed" in results and "once" in results:
        fixed, once = results["fixed"], results["once"]
        assert fixed["interventions"][0]["prefix_sha256"] == once["interventions"][0]["prefix_sha256"]
        assert len(fixed["fixed"]) >= 2 and not once["fixed"]
        assert all(row["effective"] == "full_pitch" and row["phase"] in ("half_time", "pause")
                   for row in fixed["fixed"])
        assert [(row["minute"], row["before"]) for row in fixed["fixed"]] == [
            (46, "half_pitch"), (65, "full_pitch"), (80, "half_pitch")
        ]
        for row in (once, fixed):
            assert any(change["country"] == 8 and change["minute"] == 67
                       and change["before"] & 16 and not change["after"] & 16
                       for change in row["native_changes"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--goal2", required=True, type=Path)
    parser.add_argument("--archaeology", required=True, type=Path)
    parser.add_argument("--dat", required=True, type=Path)
    parser.add_argument("--case-image", required=True, type=Path)
    parser.add_argument("--case", choices=CASES, action="append")
    if sys.implementation.name != "pypy" or sys.version_info[:2] != (3, 11):
        parser.error("run the proof under PyPy 3.11")
    args = parser.parse_args()
    args.goal2 = args.goal2.resolve()
    args.archaeology = args.archaeology.resolve()
    args.case_image = args.case_image.resolve()
    source = args.dat.read_bytes()
    assert digest(source) == DAT_SHA and digest(args.case_image.read_bytes()) == CASE_SHA
    sys.path[0:0] = [str(args.archaeology / "runtime")]
    from original_match import route
    from original_match.port.tables import load

    tables = load(args.archaeology / "static/goal-exe/tables")
    state = route.new_game(source, tables, date="1990-12-25", time=(8, 0, 0, 0), country=20, manager_name="K Ees")
    state_hash = digest(stable(state))
    receipt = [run(args, case, state) for case in (args.case or CASES)]
    verify(receipt)
    assert digest(stable(state)) == state_hash
    assert digest(args.dat.read_bytes()) == DAT_SHA and digest(args.case_image.read_bytes()) == CASE_SHA
    print(json.dumps(receipt, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
