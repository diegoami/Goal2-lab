"""[designed: Goal2 Lab #7] Scripted browser demonstration policy, version 1."""

from time import monotonic

VERSION = "browser-demo@1"


def choose(view, applied_actions, deadline):
    def check_time():
        if monotonic() >= deadline:
            raise TimeoutError

    check_time()
    phase = view["identity"]["phase"]
    own = view["observation"]["own"]
    actions = view["actions"]
    if phase == "pre_match" and 5 in actions.get("set_team_tactic", {}).get("elements", ()):
        return "set_team_tactic", [5, not own["tactics"][4]]
    if phase == "half_time" and "exchange" not in applied_actions and "exchange" in actions:
        limits = actions["exchange"]
        players = {row["player"]: row for row in own["players"] if row["available"]}
        candidates = []
        for off in limits["outgoing"]:
            check_time()
            starter = players.get(off)
            if not starter or not starter["position"] or starter["energy_bar"] is None:
                continue
            for on in limits["incoming"]:
                reserve = players.get(on)
                if reserve and reserve["position"] == starter["position"] and reserve["energy_bar"] is not None:
                    candidates.append((starter["energy_bar"] - reserve["energy_bar"], off, on))
        if candidates:
            _, off, on = min(candidates)
            return "exchange", [off, on]
    return "hold", None
