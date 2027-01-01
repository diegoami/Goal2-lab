"""Run disposable Goal2 trials through the pinned local Python worker."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
import hashlib
from itertools import product, zip_longest
import json
from pathlib import Path
from queue import Empty
import statistics
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "evidence/issue-15"))
from verify_live import digest, legal_pair, stable, worker


SCHEMA = "goal2/headless-debug/1"
ARMS = {
    "hold": (),
    "personnel": ("personnel",),
    "tactic": ("tactic",),
    "combined": ("personnel", "tactic"),
}
TRACE_EVENTS = {"goal", "goal_disallowed", "injury", "sending_off", "substitution",
                "extra_time", "shootout_kick", "full_time"}


class Unsupported(ValueError):
    """The selected fixture and controller cannot execute a requested arm."""


def team_projection(team):
    """Keep the policy input independent of the experiment and the other side."""
    return dict(team=team["team"], eleven=list(team["eleven"]), bench=list(team["bench"]),
                defence_system=team["defence_system"], substitutions_left=team["substitutions_left"],
                players=[{key: p[key] for key in ("player", "position", "available", "dismissed", "withdrawn")
                          if key in p} for p in team["players"]])


def effective_team(team):
    return dict(team=team["team"], eleven=team["eleven"], defence_system=team["defence_system"],
                tactics=team["tactics"], substitutions_left=team["substitutions_left"],
                pitch=[post[0] for post in team["posts"]])


def setup_policy(team, instructions):
    change = {}
    personnel = None
    if set(instructions) - {"personnel", "tactic", "full_pitch", "first_captain"}:
        raise Unsupported("unknown setup policy")
    if "personnel" in instructions:
        personnel = legal_pair(team)
        if not personnel:
            raise Unsupported("no eligible same-role exchange in this registered squad")
        off, on = personnel
        change["eleven"] = [on if player == off else player for player in team["eleven"]]
    if "tactic" in instructions:
        change["defence_system"] = "half_pitch" if team["defence_system"] == "full_pitch" else "full_pitch"
    if "full_pitch" in instructions:
        change["defence_system"] = "full_pitch"
    if "first_captain" in instructions:
        change["captain"] = team["eleven"][0]
    command = dict(action="configure_team", setup=change) if change else dict(action="hold")
    return command, personnel


def live_policy(team, phase, actions, policy):
    if phase == "substitution_opportunity" and policy == "keeper-cover":
        value = "accept" if actions["offer"]["keeper_unavailable"] else "timeout"
        return dict(action="offer", value=value)
    if phase == "substitution" and policy == "keeper-cover" and "exchange" in actions:
        pair = legal_pair(team, keeper=True)
        if pair:
            return dict(action="exchange", value=pair)
    if phase == "pause" and policy == "late-defence":
        return dict(action="edit", value={"defence_system": "half_pitch"})
    return dict(action="hold")


def first_draw_difference(left, right):
    for index, (baseline, treatment) in enumerate(zip_longest(left, right), start=1):
        if baseline != treatment:
            return dict(draw=index, shared=index - 1, hold=baseline, treatment=treatment)
    return dict(draw=None, shared=len(left), hold=None, treatment=None)


def git_bytes(root, *args):
    return subprocess.check_output(["git", "-C", str(root), *args])


def require_revision(root, revision, files):
    if type(revision) is not str or len(revision) != 40 or any(c not in "0123456789abcdef" for c in revision):
        raise ValueError(f"{root.name} requires a full lowercase Git revision")
    if git_bytes(root, "rev-parse", "--verify", revision).decode().strip() != revision:
        raise ValueError(f"unavailable pinned revision {revision} in {root.name}")
    check = subprocess.run(["git", "-C", str(root), "diff", "--quiet", revision, "--", *files])
    if check.returncode:
        raise ValueError(f"{root.name} source differs from its manifest pin")


class Fixtures:
    def __init__(self, args, manifest):
        self.goal2 = args.goal2.resolve()
        self.archaeology = args.archaeology.resolve()
        self.dat = args.dat
        self.image = args.case_image.resolve() if args.case_image else None
        self.pins = manifest["pins"]
        require_revision(self.goal2, self.pins["goal2"], ("goal2", "tools/headless_debug_worker.py"))
        require_revision(self.archaeology, self.pins["engine"], ("runtime/original_match", "static/goal-exe/tables"))
        self.before = {}
        self.starts = manifest["starts"]
        for path, key in ((self.dat, "dat"), (self.image, "image")):
            if path:
                self.before[path] = digest(path.read_bytes())
                if self.before[path] != self.pins[key]:
                    raise ValueError(f"{key} SHA-256 differs from the manifest")
        self.states = {}

    def prepare(self, names):
        sys.path.insert(0, str(self.archaeology / "runtime"))
        from original_match import route
        from original_match.port.tables import load

        tables = None
        for name in sorted(set(names)):
            source = self.starts[name]
            if source["kind"] == "synthetic":
                if self.image is None:
                    raise ValueError("the synthetic scenario needs --case-image")
                self.states[name] = None
                continue
            if self.dat is None:
                raise ValueError("the career fixture needs --dat")
            if tables is None:
                tables = load(self.archaeology / "static/goal-exe/tables")
            clock = datetime.fromisoformat(source["clock"])
            self.states[name] = route.new_game(self.dat.read_bytes(), tables, date=clock.date().isoformat(),
                                               time=(clock.hour, clock.minute, clock.second, 0),
                                               country=source["managed"], manager_name=source["manager"])

    def unchanged(self):
        for path, expected in self.before.items():
            if digest(path.read_bytes()) != expected:
                raise RuntimeError(f"source file changed during the experiment: {path.name}")
        return True

    def open(self, ask, name, frames):
        source = self.starts[name]
        state = self.states[name]
        if state is None:
            opened = ask("open_case", fixture=source["fixture"], source_sha256=self.pins["image"],
                         managed=source["managed"], seed=source["seed"], delay=source["delay"], frames=frames)
            state_sha = self.pins["image"]
        else:
            state_sha = digest(stable(state))
            opened = ask("open", state=state)
            if ask("advance")["observation"]["status"] != "match":
                raise Unsupported("the start did not reach a managed fixture")
            ask("configure", frames=frames)
        if opened["engine_revision"] != self.pins["engine"]:
            raise ValueError("worker engine differs from the manifest pin")
        return state_sha


def run_trial(fixtures, name, trial):
    source = fixtures.starts[trial["start"]]
    owners = trial["controllers"]
    source_sha = fixtures.pins["image"] if source["kind"] == "synthetic" else fixtures.pins["dat"]
    case_image = fixtures.image if source["kind"] == "synthetic" else None
    journal, trace = [], []
    counters = dict(refused=0, timed_out=0, incomplete=0, offer_expiries=0)
    prefix = hashlib.sha256()
    checkpoint = None
    tactics = []
    draws = []
    lineup_edits = {}
    handled_keeper = False
    pause_requested = False
    frame = None
    source_state_sha = None
    fixture_identity = None
    first_live = None
    status, reason = "incomplete", None
    result = None
    try:
        if len(owners) != 2 or any(owner not in ("native", "script") for owner in owners):
            raise Unsupported("controller assignments require two fixture slots")
        if any(slot not in ("0", "1") or owners[int(slot)] != "script" for slot in trial.get("setup", {})):
            raise Unsupported("setup policy must address a scripted slot")
        if trial.get("live") not in (None, "keeper-cover", "late-defence"):
            raise Unsupported("unknown live policy")
        with worker(fixtures.goal2, fixtures.archaeology, name, owners, source["rules"], case_image) as ask:
            source_state_sha = fixtures.open(ask, trial["start"], bool(trial.get("pause")))
            for _ in range(6500):
                pause = trial.get("pause")
                count = 1 if pause and not pause_requested and frame and frame["minute"] >= pause["minute"] - 1 else 32
                if fixture_identity is not None and first_live is None:
                    count = 1
                packet = ask("next", count=count)
                if fixture_identity is not None and first_live is None:
                    readback = ask("debug_observe")["debug"]
                    if all(team["posts"] for team in readback["teams"]):
                        first_live = [effective_team(team) for team in readback["teams"]]
                for event in packet["events"]:
                    prefix.update(stable(event) + b"\n")
                    if event["kind"] in TRACE_EVENTS:
                        data = {k: v for k, v in event["data"].items()
                                if k in {"team", "country", "player", "off", "on", "scored", "shootout_score"}}
                        trace.append(dict(kind=event["kind"], minute=event["minute"], score=event["score"], **data))
                if packet.get("frames"):
                    frame = packet["frames"][-1]
                native = packet["decision"]
                if native is None and not packet["exhausted"]:
                    if pause and not pause_requested and frame and frame["minute"] >= pause["minute"]:
                        leading = source["fixture"][:2].index(pause["leading_team"])
                        if frame["score"][leading] > frame["score"][1 - leading]:
                            pause_requested = ask("pause")["paused"]
                    continue
                if packet["exhausted"]:
                    audit = ask("debug_result")["debug"]
                    actual = audit["result"]
                    if [actual[k] for k in ("first", "second", "index", "kind")] != source["fixture"]:
                        raise Unsupported("the official result belongs to a different fixture")
                    result = {k: actual[k] for k in ("score", "winner", "substitution_budget", "extra_time")}
                    result["shootout_score"] = actual["shootout"]["score"] if actual["shootout"] else None
                    draws = audit["draws"]
                    tactics = audit["native_changes"]
                    ask("discard")
                    if pause and not checkpoint:
                        raise Unsupported("the declared late-lead checkpoint was not reached")
                    if pause:
                        leading = source["fixture"][:2].index(pause["leading_team"])
                        if (checkpoint["minute"] < pause["minute"]
                                or checkpoint["score"][leading] <= checkpoint["score"][1 - leading]):
                            raise Unsupported("the held decision no longer has the declared late lead")
                    if trial.get("live") == "keeper-cover" and not handled_keeper:
                        raise Unsupported("the injured keeper exchange was not reached")
                    if trial.get("dismissal") and not any(
                            e["kind"] == "sending_off" and e.get("player") == trial["dismissal"] for e in trace):
                        raise Unsupported("the declared dismissal was not reached")
                    if first_live is None or any(
                            on not in first_live[slot]["pitch"] or off in first_live[slot]["pitch"]
                            for slot, (off, on) in lineup_edits.items()):
                        raise Unsupported("the first live pitch did not retain the requested personnel")
                    status = "official_result"
                    break
                event = packet["events"][-1]
                phase = event["data"]["context"]
                current_prefix = prefix.hexdigest()
                if phase == "pre_match":
                    view = ask("debug_view")["debug"]
                    readback = view["readback"]
                    teams = [row["team"] for row in readback["teams"]]
                    if teams != source["fixture"][:2]:
                        raise Unsupported("the held fixture sides differ from the manifest")
                    fixture_identity = source["fixture"]
                    start = dict(phase=phase, native_decision=native, prefix_sha256=current_prefix, minute=event["minute"],
                                 score=event["score"], ticks=readback["ticks"])
                    journal.append(dict(checkpoint=start))
                    while (identity := view["identity"]):
                        slot = identity["slot"]
                        if identity["fixture"] != [source["fixture"][2], source["fixture"][3], *teams]:
                            raise Unsupported("the held fixture index or rule kind differs from the manifest")
                        own = team_projection(view["readback"]["teams"][slot])
                        instructions = trial.get("setup", {}).get(str(slot), [])
                        plan, swap = setup_policy(own, instructions)
                        command = dict(identity, action_id=f"setup-{slot}", **plan)
                        receipt = ask("debug_submit", command=command)["debug"]
                        if swap:
                            lineup_edits[slot] = swap
                        before, after = receipt["before"]["teams"][slot], receipt["after"]["teams"][slot]
                        journal.append(dict(command=command, status=receipt["status"], prefix_sha256=current_prefix,
                                            before=effective_team(before), after=effective_team(after)))
                        view = ask("debug_view")["debug"]
                    ask("answer", decision=native, answer={})
                    continue
                view = ask("debug_live_view")["debug"]
                if phase == "pause" and pause_requested:
                    current = ask("debug_observe")["debug"]
                    checkpoint = dict(phase=phase, decision=view["decision"], native_decision=native,
                                      minute=event["minute"], score=event["score"], ticks=current["ticks"],
                                      prefix_sha256=current_prefix)
                    journal.append(dict(checkpoint=checkpoint))
                while (identity := view["identity"]):
                    own = team_projection(view["team"])
                    if set(view["opponent"]) != {"team", "eleven", "posts"} or "pool" in view["team"]:
                        raise RuntimeError("opponent or pool diagnostics escaped into the live policy view")
                    policy = trial.get("live") if trial.get("live_team", own["team"]) == own["team"] else None
                    plan = live_policy(own, phase, view["actions"], policy)
                    command = dict(identity, action_id=f"live-{native}-{identity['slot']}", **plan)
                    receipt = ask("debug_live_submit", command=command)["debug"]
                    handled_keeper |= plan["action"] == "exchange" and phase == "substitution"
                    if plan.get("value") == "timeout":
                        counters["offer_expiries"] += 1
                    journal.append(dict(command=command, status=receipt["status"], prefix_sha256=current_prefix,
                                        before=effective_team(receipt["before"]), after=effective_team(receipt["after"])))
                    view = ask("debug_live_view")["debug"]
                ask("debug_advance", decision=native, live_decision=view["decision"])
            else:
                reason = "event budget exceeded"
    except Empty:
        status, reason = "timeout", "worker reply deadline exceeded"
        counters["timed_out"] += 1
    except Unsupported as exc:
        status, reason = "unsupported", str(exc)
    except (OSError, RuntimeError) as exc:
        status, reason = "failed", str(exc)
        counters["refused"] += int("'status': 'refused'" in reason)
    if status != "official_result":
        counters["incomplete"] += 1
    if fixtures.states[trial["start"]] is not None and source_state_sha is not None:
        assert source_state_sha == digest(stable(fixtures.states[trial["start"]]))
    receipt = dict(mode="debug", backend="python-port", runtime="PyPy " + ".".join(map(str, sys.version_info[:3])),
                   name=name, start=trial["start"], fixture=fixture_identity,
                   controllers=owners, rules=source["rules"], pins=fixtures.pins, source_sha256=source_sha,
                   start_sha256=source_state_sha, status=status, reason=reason, result=result,
                   event_sha256=prefix.hexdigest(), draws_sha256=digest(stable(draws)), draw_count=len(draws),
                   journal=journal, trace=trace, native_changes=tactics, checkpoint=checkpoint, first_live=first_live,
                   personnel={str(k): v for k, v in lineup_edits.items()}, counters=counters,
                   source_files_unchanged=fixtures.unchanged(), career_published=False)
    return receipt, draws


def compare(hold, treatment):
    baseline, left_draws = hold
    variant, right_draws = treatment
    if baseline["status"] != "official_result" or variant["status"] != "official_result":
        return None
    identity = ("start_sha256", "fixture", "controllers", "rules", "pins")
    if any(baseline[key] != variant[key] for key in identity):
        raise ValueError("paired runs do not have the same admitted input")
    first = baseline["journal"][0]["checkpoint"]
    if first != variant["journal"][0]["checkpoint"]:
        raise ValueError("paired runs reached different retained starting decisions")
    if baseline["checkpoint"] != variant["checkpoint"]:
        raise ValueError("paired runs reached different live checkpoints")
    slot = variant["controllers"].index("script") if variant["controllers"].count("script") == 1 else 1
    scores = [row["result"]["score"] for row in (baseline, variant)]
    effect = (scores[1][slot] - scores[1][1 - slot]) - (scores[0][slot] - scores[0][1 - slot])
    return dict(start=variant["start"], controllers=variant["controllers"], scripted_slot=slot,
                checkpoint=baseline["checkpoint"] or first, goal_difference_effect=effect,
                first_random_divergence=first_draw_difference(left_draws, right_draws))


def uncertainty(pairs):
    by_start = {}
    for pair in pairs:
        by_start.setdefault(pair["start"], []).append(pair["goal_difference_effect"])
    effects_by_start = {start: statistics.mean(effects) for start, effects in by_start.items()}
    means = list(effects_by_start.values())
    if not means:
        return dict(pairs=0, independent_starts=0, mean=None, effects_by_start={}, two_sided_sign_flip_p=None)
    estimate = statistics.mean(means)
    distribution = [statistics.mean(sign * value for sign, value in zip(signs, means))
                    for signs in product((-1, 1), repeat=len(means))]
    p = sum(abs(value) >= abs(estimate) for value in distribution) / len(distribution)
    return dict(pairs=len(pairs), independent_starts=len(means), mean=estimate, effects_by_start=effects_by_start,
                two_sided_sign_flip_p=p)


def batch(fixtures, design, jobs):
    specifications = {}
    groups = []
    for start, controllers in product(design["starts"], design["controller_assignments"]):
        slot = controllers.index("script")
        prefix = f"{start}-{slot}"
        group = {}
        for arm in design["arms"]:
            name = f"{prefix}-{arm}"
            specifications[name] = dict(start=start, controllers=controllers, setup={str(slot): ARMS[arm]})
            group[arm] = name
        groups.append(group)
    with ThreadPoolExecutor(max_workers=jobs) as pool:
        futures = {name: pool.submit(run_trial, fixtures, name, trial) for name, trial in specifications.items()}
        runs = {name: future.result() for name, future in futures.items()}
    paired = {arm: [] for arm in design["arms"] if arm != "hold"}
    for group in groups:
        for arm, pairs in paired.items():
            if result := compare(runs[group["hold"]], runs[group[arm]]):
                pairs.append(result)
    receipts = {name: run[0] for name, run in runs.items()}
    totals = {key: sum(row["counters"][key] for row in receipts.values())
              for key in ("refused", "timed_out", "incomplete", "offer_expiries")}
    totals.update(attempted=len(receipts), completed=sum(row["status"] == "official_result" for row in receipts.values()),
                  unsupported=sum(row["status"] == "unsupported" for row in receipts.values()))
    return dict(mode="debug", runs=receipts, pairs=paired, totals=totals,
                uncertainty={arm: uncertainty(pairs) for arm, pairs in paired.items()})


def fork(fixtures, scenarios, names, jobs):
    fixtures.prepare(scenarios[name]["start"] for name in names)
    with ThreadPoolExecutor(max_workers=jobs) as pool:
        tasks = [pool.submit(run_trial, fixtures, name, scenarios[name]) for name in names]
        baseline, treatment = [task.result() for task in tasks]
    paired = compare(baseline, treatment)
    if paired is None:
        return dict(mode="debug", pair=None, runs=[baseline[0], treatment[0]]), False
    return dict(mode="debug", pair=paired, runs=[baseline[0], treatment[0]]), True


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--goal2", required=True, type=Path)
    parser.add_argument("--archaeology", required=True, type=Path)
    parser.add_argument("--manifest", required=True, type=Path)
    parser.add_argument("--dat", type=Path)
    parser.add_argument("--case-image", type=Path)
    parser.add_argument("--out", type=Path)
    commands = parser.add_subparsers(dest="action", required=True)
    for name in ("scenario", "replay", "batch"):
        command = commands.add_parser(name)
        command.add_argument("name")
        if name == "replay":
            command.add_argument("receipt", type=Path)
        if name == "batch":
            command.add_argument("--jobs", type=int, default=2)
    args = parser.parse_args()
    if sys.implementation.name != "pypy" or sys.version_info[:2] != (3, 11):
        parser.error("run the Goal2 debug runner with PyPy 3.11")
    try:
        manifest = json.loads(args.manifest.read_bytes())
        if manifest.get("schema") != SCHEMA:
            raise ValueError("unsupported manifest schema")
        fixtures = Fixtures(args, manifest)
        check_target = args.out.resolve() if args.out else None
        protected = {p.resolve() for p in (*fixtures.before, args.manifest)}
        if args.action == "replay":
            protected.add(args.receipt.resolve())
        if check_target and (check_target in protected or check_target.exists()
                             and any(path.exists() and check_target.samefile(path) for path in protected)):
            raise ValueError("receipt output must differ from source inputs")
        if args.action == "batch":
            if args.jobs < 1:
                raise ValueError("--jobs must be positive")
            design = manifest["batches"][args.name]
            if "fork" in design:
                result, success = fork(fixtures, manifest["scenarios"], design["fork"], args.jobs)
            else:
                fixtures.prepare(design["starts"])
                result = batch(fixtures, design, args.jobs)
                success = result["totals"]["incomplete"] == 0
        else:
            trial = manifest["scenarios"][args.name]
            fixtures.prepare([trial["start"]])
            result, _ = run_trial(fixtures, args.name, trial)
            success = result["status"] == "official_result"
            if args.action == "replay":
                expected = json.loads(args.receipt.read_bytes())
                if result != expected:
                    raise ValueError("replay differs from the recorded actions, checkpoints or official result")
        output = json.dumps(result, indent=2, sort_keys=True) + "\n"
        if args.out:
            args.out.write_text(output, encoding="utf-8")
        else:
            print(output, end="")
        return 0 if success else 1
    except (KeyError, OSError, TypeError, ValueError, subprocess.CalledProcessError) as exc:
        parser.exit(2, f"{exc}\n")


if __name__ == "__main__":
    sys.exit(main())
