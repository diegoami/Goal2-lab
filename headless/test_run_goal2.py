"""Small regressions for the paired comparison and policy boundary."""

import json
from pathlib import Path
import unittest

from run_goal2 import first_draw_difference, setup_policy, team_projection, uncertainty


class TestManifestPolicies(unittest.TestCase):
    def test_projection_excludes_experiment_state(self):
        team = dict(team=8, eleven=[12, 14], bench=[15], defence_system="half_pitch", substitutions_left=5,
                    players=[dict(player=12, position=0, available=True, seed=42),
                             dict(player=14, position=2, available=True, raw_player_record="hidden"),
                             dict(player=15, position=2, available=True)],
                    rng=[1, 2], pool=[25], alternate_result=[1, 2], opponent={"tactics": 86})
        projected = team_projection(team)
        self.assertEqual(set(projected), {"team", "eleven", "bench", "defence_system", "substitutions_left", "players"})
        self.assertEqual(set(projected["players"][0]), {"player", "position", "available"})
        change, pair = setup_policy(projected, ("personnel", "tactic"))
        self.assertEqual(pair, [14, 15])
        self.assertEqual(change, dict(action="configure_team", setup=dict(eleven=[12, 15], defence_system="full_pitch")))
        self.assertEqual(team["eleven"], [12, 14])

    def test_random_suffix_and_independent_start_groups(self):
        self.assertEqual(first_draw_difference([[1], [2]], [[1]]),
                         dict(draw=2, shared=1, hold=[2], treatment=None))
        pairs = [dict(start="one", goal_difference_effect=1), dict(start="one", goal_difference_effect=3),
                 dict(start="two", goal_difference_effect=0), dict(start="two", goal_difference_effect=2)]
        effects = uncertainty(pairs)
        self.assertEqual(effects["effects_by_start"], {"one": 2, "two": 1})
        self.assertEqual((effects["pairs"], effects["independent_starts"], effects["mean"],
                          effects["two_sided_sign_flip_p"]), (4, 2, 1.5, 0.5))


    def test_published_pilot_pairs_and_stock_hold(self):
        evidence = Path(__file__).resolve().parents[1] / "evidence/issue-16"
        batch = json.loads((evidence / "paired.json").read_bytes())
        self.assertEqual(batch["totals"], dict(attempted=16, completed=16, refused=0, timed_out=0,
                                                unsupported=0, incomplete=0, offer_expiries=0))
        for arm, pairs in batch["pairs"].items():
            self.assertEqual(len(pairs), 4)
            self.assertEqual(uncertainty(pairs), batch["uncertainty"][arm])
            self.assertTrue(all(pair["first_random_divergence"]["draw"] for pair in pairs))
        for trial in batch["runs"].values():
            self.assertTrue(trial["source_files_unchanged"])
            self.assertFalse(trial["career_published"])
        stock = json.loads((evidence / "stock-parity.json").read_bytes())
        hold = batch["runs"]["holland-0-hold"]
        self.assertEqual([stock[k] for k in ("event_sha256", "draws_sha256", "result")],
                         [hold[k] for k in ("event_sha256", "draws_sha256", "result")])


if __name__ == "__main__":
    unittest.main()
