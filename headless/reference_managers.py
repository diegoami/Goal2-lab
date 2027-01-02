"""Frozen v1 policies for the public goal2/match-view/1 decision contract."""

from dataclasses import dataclass, field

HOLD = "hold/default-xi@1"
ROLE_FIT = "role-fit@1"
LATE_REVIEW = 70
ENERGY_GAIN = 3
OUTFIELD_LIMIT = 2


@dataclass
class Manager:
    profile: str
    spent: int = 0
    requested: bool = False
    exchanged_at: set = field(default_factory=set)

    def choose(self, view):
        if self.profile not in (HOLD, ROLE_FIT):
            raise ValueError(f"Unknown reference profile {self.profile}")
        actions = view["actions"]
        if not actions:
            return None
        identity = view["identity"]
        phase = identity["phase"]
        observation = view["observation"]
        if phase == "substitution_opportunity":
            if "accept" in actions.get("offer", {}).get("values", ()):
                if observation.get("prompt", {}).get("keeper_unavailable"):
                    return "offer", "accept", "keeper_emergency"
                if self.requested and self.spent < OUTFIELD_LIMIT:
                    return "offer", "accept", "requested_review"
        elif phase in ("substitution", "half_time") and "exchange" in actions:
            if identity["decision"] not in self.exchanged_at:
                pair = exchange(observation["own"], actions["exchange"], keeper=True)
                if pair:
                    return "exchange", pair, "keeper_cover"
                if self.profile == ROLE_FIT and self.spent < OUTFIELD_LIMIT:
                    pair = exchange(observation["own"], actions["exchange"])
                    if pair:
                        return "exchange", pair, "role_fit"
        elif (phase == "pause" and self.profile == ROLE_FIT and not self.requested
              and self.spent < OUTFIELD_LIMIT and observation["minute"] >= LATE_REVIEW):
            request = actions.get("request_substitution", {})
            own = observation["own"]
            if (True in request.get("values", ()) and not request["pending"]
                    and exchange(own, {"outgoing": own["eleven"], "incoming": own["bench"]})):
                return "request_substitution", True, "late_review"
        return "hold", None, actions["hold"]["default"]

    def record(self, view, choice, status):
        action, _, reason = choice
        if status in ("applied", "pending") and action == "request_substitution":
            self.requested = True
        if status == "applied" and action == "exchange":
            self.exchanged_at.add(view["identity"]["decision"])
            if reason == "role_fit":
                self.spent += 1


def exchange(own, limits, *, keeper=False):
    """Choose from the advertised IDs, using only availability, role and visible energy."""
    rows = {row["player"]: row for row in own["players"]}
    candidates = []
    for off in limits["outgoing"]:
        if off not in own["eleven"] or off not in rows:
            continue
        starter = rows[off]
        if keeper != (starter["position"] == 0) or starter["available"] == keeper:
            continue
        for on in limits["incoming"]:
            if on not in own["bench"] or on not in rows:
                continue
            reserve = rows[on]
            if not reserve["available"] or reserve["position"] != starter["position"]:
                continue
            if keeper:
                candidates.append((0, off, on))
            elif type(starter["energy_bar"]) is int and type(reserve["energy_bar"]) is int:
                gain = reserve["energy_bar"] - starter["energy_bar"]
                if gain >= ENERGY_GAIN:
                    candidates.append((-gain, off, on))
    if candidates:
        _, outgoing, incoming = min(candidates)
        return [outgoing, incoming]
    return None


def command(view, action_id, choice):
    action, value, _ = choice
    return dict(schema="goal2/match-command/1", identity=view["identity"],
                action_id=action_id, action=action, value=value)
