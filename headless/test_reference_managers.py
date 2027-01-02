import unittest

from reference_managers import HOLD, ROLE_FIT, Manager, command


def player(word, role, energy, available=True):
    return dict(player=word, position=role, energy_bar=energy, available=available)


def view(phase, minute, *, decision=1, starters=(), bench=(), **actions):
    own = dict(eleven=[p["player"] for p in starters], bench=[p["player"] for p in bench],
               players=[*starters, *bench])
    return dict(identity=dict(phase=phase, decision=decision), observation=dict(own=own, minute=minute),
                actions=dict(hold=dict(default="native_default"), **actions))


class ReferenceManagers(unittest.TestCase):
    def test_default_xi_and_native_prompts(self):
        for profile in (HOLD, ROLE_FIT):
            for phase in ("pre_match", "set_piece", "shootout_order", "extra_time", "post_match"):
                with self.subTest(profile=profile, phase=phase):
                    self.assertEqual(Manager(profile).choose(view(phase, 0)), ("hold", None, "native_default"))

    def test_wales_cross_role_candidate_and_fresh_offer(self):
        # Italy IV, Wales. Energy 3 vs. 13 did not make a natural CF a like-for-like replacement.
        manager = Manager(ROLE_FIT)
        starter, forward, like = player(10, 7, 3), player(20, 13, 13), player(22, 7, 13)
        request = dict(request_substitution=dict(values=[False, True], pending=False))
        self.assertEqual(manager.choose(view("pause", 76, starters=[starter], bench=[forward], **request))[0], "hold")
        pause = view("pause", 76, starters=[starter], bench=[forward, like], **request)
        choice = manager.choose(pause)
        self.assertEqual(choice, ("request_substitution", True, "late_review"))
        manager.record(pause, choice, "pending")
        offer = view("substitution_opportunity", 79, offer=dict(values=["accept", "timeout"]))
        self.assertEqual(manager.choose(offer), ("offer", "accept", "requested_review"))
        swap = dict(exchange=dict(outgoing=[10], incoming=[20, 22]))
        fatigued_only = view("substitution", 79, starters=[starter],
                             bench=[forward, dict(like, available=False)], **swap)
        self.assertEqual(manager.choose(fatigued_only)[0], "hold")

    def test_exchange_uses_current_legal_ids_and_spends_only_after_readback(self):
        manager = Manager(ROLE_FIT)
        starter = player(10, 7, 4)
        swap = dict(exchange=dict(outgoing=[10], incoming=[21, 22]))
        bench = [player(20, 7, 14), player(22, 7, 10), player(21, 7, 10)]
        half = view("half_time", 45, starters=[starter], bench=bench, **swap)
        choice = manager.choose(half)
        self.assertEqual(choice, ("exchange", [10, 21], "role_fit"))
        self.assertEqual(command(half, "test-1", choice)["identity"], half["identity"])
        manager.record(half, choice, "refused")
        self.assertEqual(manager.spent, 0)
        fresh = view("half_time", 45, starters=[starter], bench=bench,
                     exchange=dict(outgoing=[10], incoming=[22]))
        choice = manager.choose(fresh)
        self.assertEqual(choice[1], [10, 22])
        manager.record(fresh, choice, "applied")
        self.assertEqual(manager.choose(fresh)[0], "hold")
        next_stop = view("substitution", 81, decision=2, starters=[starter], bench=bench, **swap)
        manager.record(next_stop, manager.choose(next_stop), "applied")
        self.assertEqual(manager.spent, 2)
        self.assertEqual(manager.choose(dict(next_stop, identity=dict(phase="substitution", decision=3)))[0], "hold")

    def test_keeper_cover_works_after_outfield_cap(self):
        for profile in (HOLD, ROLE_FIT):
            manager = Manager(profile, spent=2)
            offer = view("substitution_opportunity", 81, offer=dict(values=["accept", "timeout"]))
            offer["observation"]["prompt"] = dict(keeper_unavailable=True)
            self.assertEqual(manager.choose(offer), ("offer", "accept", "keeper_emergency"))
            choices = view("substitution", 81, starters=[player(121, 0, 0, False)],
                           bench=[player(132, 0, 14), player(133, 2, 14)],
                           exchange=dict(outgoing=[121], incoming=[132, 133]))
            choice = manager.choose(choices)
            self.assertEqual(choice, ("exchange", [121, 132], "keeper_cover"))
            manager.record(choices, choice, "applied")
            self.assertEqual(manager.spent, 2)
            self.assertEqual(manager.choose(choices)[0], "hold")
