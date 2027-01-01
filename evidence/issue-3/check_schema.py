"""Validate complete conformance receipts and their redaction boundaries."""

import argparse
import json
from pathlib import Path

from jsonschema import Draft202012Validator, ValidationError


def packets(value):
    if isinstance(value, dict):
        if str(value.get("schema", "")).startswith("goal2/match-"):
            yield value
        else:
            for child in value.values():
                yield from packets(child)
    elif isinstance(value, list):
        for child in value:
            yield from packets(child)


def check(paths):
    schema = json.loads(Path(__file__).with_name("match-contract.schema.json").read_bytes())
    Draft202012Validator.check_schema(schema)
    validate = Draft202012Validator(schema).validate
    views = []
    for path in paths:
        count = 0
        for packet in packets(json.loads(path.read_bytes())):
            validate(packet)
            count += 1
            if packet["schema"] == "goal2/match-view/1":
                views.append(packet)
        assert count, f"No match contract packets in {path}"
    target = next(view for view in views if "eleven" in view["observation"]["opponent"])
    intent = dict(schema="goal2/match-command/1", identity=target["identity"], action_id="schema-check",
                  action="set_team_tactic", value=[5, True])
    validate(intent)
    try:
        validate(dict(intent, value=[5, "toggle"]))
    except ValidationError:
        pass
    else:
        raise AssertionError("Schema admitted a toggle in place of a desired boolean")
    for field in ("memory", "rng", "future_frames", "hidden_ratings", "opponent_plans", "evaluation"):
        private = dict(target, observation=dict(target["observation"], **{field: 1}))
        try:
            validate(private)
        except ValidationError:
            continue
        raise AssertionError(f"Schema admitted the private field {field}")
    assert {view["rules"]["profile"] for view in views} >= {"browser_owner", "browser_proof", "original", "owner"}
    phases = {view["identity"]["phase"] for view in views}
    assert phases >= {"pre_match", "pause", "half_time", "substitution_opportunity", "substitution", "set_piece",
                      "extra_time", "shootout_order", "post_match"}, phases


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("receipt", nargs="*", type=Path)
    args = parser.parse_args()
    root = Path(__file__).resolve().parent
    check(args.receipt or (root / "headless-contract.json", root / "browser-contract.json"))


if __name__ == "__main__":
    main()
