"""Run a pinned reference-policy pilot on Goal2's stock local watched route."""

import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

from reference_managers import LATE_REVIEW, Manager, command

MANIFEST = json.loads(Path(__file__).with_name("reference-fixtures.json").read_text())


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def validate_inputs(args):
    if sys.implementation.name != "pypy" or sys.version_info[:2] != (3, 11):
        raise SystemExit("Use the pinned Goal2 PyPy 3.11 runtime.")
    revision = subprocess.check_output(["git", "-C", str(args.goal2), "rev-parse", "HEAD"], text=True).strip()
    if revision != MANIFEST["goal2"] or sha(args.dat) != MANIFEST["dat"]:
        raise SystemExit("Goal2 or GOAL.DAT differs from the pilot manifest.")
    sys.path.insert(0, str(args.goal2.resolve()))


def finish_summary(result):
    events = ("substitutions", "injuries", "sendings_off", "bookings")
    return dict(score=result["score"], half_time=result["half_time_score"],
                shots=result["board"]["statistics"]["shots"],
                on_target=result["board"]["statistics"]["on_target"],
                kickoff_budget=result["substitution_budget"],
                **{kind: [sum(event["team"] == slot for event in result[kind]) for slot in (0, 1)]
                   for kind in events})


def stock_trial(host, assignment, profile):
    from goal2.engine.original_match.match import TACTICS

    policy = Manager(profile)
    decisions, requests, changes, actions_by_phase = [], [], [], {}
    trial = dict(route="stock_watched", assignment=assignment, policy=profile, decisions=decisions,
                 requests=requests, cpu_tactic_transitions=changes, exposed_actions=actions_by_phase)
    rank_by_country = {row["number"]: row["world"] for row in host.opponents()["countries"]}
    listing = host.fixtures()["rows"]
    silent = {row["number"] for row in listing if not row["own"] and not row["watch"]}
    initial = next(screen for screen in host.round()["screens"] if screen["screen"] == "round")
    first_view = host.match_view()["view"]
    fixture, slot = (first_view["identity"][key] for key in ("fixture", "slot"))
    if fixture != MANIFEST["fixture"] or slot != MANIFEST["assignments"][assignment]["slot"]:
        raise ValueError(f"Unexpected fixture or ownership {(fixture, slot)}")
    ranks = [rank_by_country[country] for country in fixture[2:]]
    trial.update(fixture=fixture, managed_slot=slot, world_ranks=ranks,
                 initial_eleven=first_view["observation"]["own"]["eleven"],
                 strength_bands=[next(label for label, top in MANIFEST["band_max_world_rank"].items() if rank <= top)
                                 for rank in ranks])
    # Evaluator-only instrumentation. The policy never receives this object or the audit.
    match = host.career._match_engine.engine.worker.session.pending_match
    cpu_address = match._country(fixture[3 - slot]) + TACTICS
    trial["cpu_tactics_initial"] = match.m.read(cpu_address, 1)[0]
    phase = "pre_match"

    def note_tactic(old, new):
        if old != new:
            changes.append(dict(context=phase, before=old[0], after=new[0]))

    match.m.watch(cpu_address, 1, note_tactic)

    def settle_decision():
        nonlocal phase
        failures = set()
        for _ in range(12):
            view = host.match_view()["view"]
            if view is None:
                return
            identity, observation = view["identity"], view["observation"]
            phase = identity["phase"]
            actions_by_phase.setdefault(phase, set()).update(view["actions"])
            choice = policy.choose(view)
            if choice is None:
                return
            revision = (identity["decision"], identity["revision"])
            if revision in failures:
                choice = "hold", None, "fresh_view_fallback"
            action, value, why = choice
            setup = command(view, f"reference-{len(decisions) + 1}", choice)
            receipt = host.match_command(setup)["receipt"]
            decisions.append(dict(phase=phase, minute=observation["minute"], decision=identity["decision"],
                                  revision=identity["revision"], action=action, value=value,
                                  rule=why, status=receipt["status"], reason=receipt["reason"],
                                  effective=receipt["effective"], budget=view["rules"]["substitutions_left"]))
            status = receipt["status"]
            policy.record(view, choice, status)
            if status == "pending":
                requests.append(dict(action_id=setup["action_id"], session=identity["session"]))
            if status not in ("applied", "pending"):
                if action == "hold":
                    raise RuntimeError(f"Default {phase} refused: {receipt['reason']}")
                failures.add(revision)
            elif action in ("hold", "offer"):
                return
        raise RuntimeError("Decision command limit")

    try:
        settle_decision()
        review_queued = review_seen = False
        key = None
        for _ in range(6000):
            phase = "play"
            packet = host.play(128, key)
            key = None
            if packet.get("over"):
                break
            if packet.get("stop"):
                review_seen |= review_queued and packet["stop"]["context"] == "pause"
                settle_decision()
            if not review_queued and any(frame["minute"] >= LATE_REVIEW for frame in packet["frames"]):
                review_queued = True
                key = "bench"
        else:
            raise RuntimeError("Watched frame pull limit")
        result = match.result()
        trial.update(status="completed", late_review=review_seen, official=finish_summary(result),
                     cpu_tactics_final=match.m.read(cpu_address, 1)[0],
                     cpu_changes=[dict(minute=e["minute"], off=e["off"], on=e["on"])
                                  for e in result["substitutions"] if e["team"] != slot])
        screens = host.finish()["screens"]
        published = next((s for s in screens if s["screen"] == "round" and s["after"]), None)
        if published is None or screens[-1]["screen"] != "desk":
            raise RuntimeError("Official round did not publish to the career desk")
        trial["published_score"] = list(reversed(published["match"]["score"]))
        if trial["published_score"] != trial["official"]["score"]:
            raise RuntimeError("Published score differs from the engine result")
        trial["silent_calendar"] = [
            dict(fixture=[row["fixture_id"], row["kind"], row["away"], row["home"]],
                 score=list(reversed(row["score"])), timing=timing)
            for timing, rows in (("before", initial["rows"]), ("after", published["rows"]))
            for row in rows if row["fixture_id"] in silent]
    except (RuntimeError, ValueError) as err:
        trial.update(status="incomplete", cause=str(err))
    for request in requests:
        receipt = host.match_receipt(**request)["receipt"]
        request.pop("session")
        request.update(status=receipt["status"], effective=receipt["effective"])
    trial["exposed_actions"] = {name: sorted(values) for name, values in actions_by_phase.items()}
    trial["action_statuses"] = dict(Counter(item["status"] for item in decisions))
    return trial


def assistant_trial(host):
    campaign = host.career.campaign
    before, initial_hash, revision = host.squad(), campaign.canonical_hash, campaign.revision
    after = host.assistant()
    return dict(route="national_squad_assistant", pre_match=host.day is None, capacity=after["capacity"],
                occupied_before=sum(row is not None for row in before["squad"]),
                occupied_after=sum(row is not None for row in after["squad"]),
                changed_slots=sum(a != b for a, b in zip(before["squad"], after["squad"])),
                published=initial_hash != campaign.canonical_hash, revision_delta=campaign.revision - revision,
                message=after["said"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--goal2", required=True, type=Path)
    parser.add_argument("--dat", required=True, type=Path)
    parser.add_argument("--save", required=True, type=Path)
    parser.add_argument("--assignment", required=True, choices=MANIFEST["assignments"])
    parser.add_argument("--profile", required=True, choices=(*MANIFEST["profiles"], "assistant"))
    args = parser.parse_args()
    validate_inputs(args)
    expected = MANIFEST["assignments"][args.assignment]["save"]
    if sha(args.save) != expected:
        parser.error("Starting save differs from the assignment pin.")
    from goal2.webapp.host import Host

    with TemporaryDirectory() as temporary:
        path = Path(temporary)
        shutil.copyfile(args.dat, path / "GOAL.DAT")
        shutil.copyfile(args.save, path / "save.g2game")
        host = Host(path)
        try:
            host.load()
            host.open()
            trial = (assistant_trial(host) if args.profile == "assistant"
                     else stock_trial(host, args.assignment, args.profile))
        finally:
            host.leave()
    if sha(args.save) != expected or sha(args.dat) != MANIFEST["dat"]:
        raise RuntimeError("The authorized input files changed.")
    print(json.dumps(dict(trial, goal2=MANIFEST["goal2"], input=expected, source_unchanged=True), indent=2, sort_keys=True))
    return trial.get("status") == "incomplete"


if __name__ == "__main__":
    sys.exit(main())
