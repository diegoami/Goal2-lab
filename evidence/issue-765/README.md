# Goal2 headless debug · Retained opponent tactic

The engine proof reproduced on PyPy 3.11.11 with the registered local Goal2 data. Each pair regenerated the same kind-1 friendly at calendar index 9 with the same clock, managed country and random inputs. The parent stock, candidate stock and Holland debug-hold runs matched through the official result, including the complete event and 192,438-draw digests. The local paired receipt matched the published receipt apart from its interpreter version. [Engine candidate](https://github.com/diegoami/goal2-archaeology/pull/766) · [Published paired traces](https://github.com/diegoami/goal2-archaeology/tree/fd815c8f568441bebc2d8acb1ad53edcce80fda0/evidence/issue-765)

| Managed side | Target | Held setting | First live read | First native restoration | Official Eire–Holland score, hold / treatment |
| --- | --- | --- | --- | --- | --- |
| Holland (20) | Eire (8) | Half → full, 71 → 87 | Full at minute 0 | Half at minute 39 | 0–1 / 0–3 |
| Eire (8) | Holland (20) | Full → half, 241 → 225 | Half at minute 1 | Full at minute 36 | 0–2 / 2–0 |

Each treatment made one write and preserved the other side’s lineup, tactics and pending Play answer. The engine accepted the same captain in both arms of each pair. The atomic-refusal checks included wrong side, wrong phase, stale revision, invalid value and contradictory duplicate. An identical retry retrieved the first receipt. [Engine test and reproduction](https://github.com/diegoami/goal2-archaeology/blob/fd815c8f568441bebc2d8acb1ad53edcce80fda0/evidence/issue-765/README.md)

## Goal2 worker candidate

Goal2 `1fa37766840e34e1f51c42ebf2a73b66e76168ea` has a local PyPy worker using the existing native SeasonWorker to hold and drive the route. The candidate loads `match.py` and `headless_debug.py` from upstream `eac15c7110b0585d984a177c91abdb9e05305b97` into the child’s temporary package directory and checks their digests. This keeps the release engine files bound to their existing Rust proof. The test read Eire’s edit back at the first pitch frame, recorded a native overwrite during play, and reconciled the official published fixture with the completed match result. The ordinary worker refused the debug fields and actions. [Goal2 draft PR](https://github.com/diegoami/goal2/pull/1293)

```sh
export GOAL2_ARCHAEOLOGY=/absolute/path/to/goal2-archaeology
export GOAL2_ENGINE_PYTHON=/absolute/path/to/pypy3.11
export GOAL2_DEBUG_DAT=/absolute/path/to/GOAL.DAT
python -m unittest -v goal2.tests.test_headless_debug_765 goal2.tests.test_season_worker_t170o.Worker goal2.tests.test_rust_match_t430.Files goal2.tests.test_rust_match_t430.Adapter
```

## Paired worker replay

The worker replay completed four arms and a repeat of the Holland-managed treatment. Each hold and treatment reached the same held prefix within its assignment, and the worker read back the same changes and official scores as the engine experiment. The repeated arm had identical first-frame, event, random-draw and output-state digests. The driver generated disposable inputs from the registered data and verified the source digest after the runs. The receipt contains digests, tactic values and official scores. [Driver](verify_worker.py) · [Normalized receipt](worker-pairs.json)

From the Goal2 checkout at the adapter revision above, with the same environment variables as the test command, run:

```sh
export GOAL2_LAB=/absolute/path/to/Goal2-lab
PYTHONPATH="$PWD" python "$GOAL2_LAB/evidence/issue-765/verify_worker.py" > /tmp/goal2-765-worker-pairs.json
cmp /tmp/goal2-765-worker-pairs.json "$GOAL2_LAB/evidence/issue-765/worker-pairs.json"
```

This checkpoint exercises one pre-kickoff team tactic on the managed Python route. Upstream CI at the current candidate and approved Goal2 adoption are pending. Stock/debug-hold parity is verified in the upstream engine experiment. Rust and Wasm debug coverage, two-sided setup, live intervention and factorial batch coverage require their own evidence. [Current upstream CI](https://github.com/diegoami/goal2-archaeology/actions/runs/53026268516) · [Goal2 debug tracker](https://github.com/diegoami/Goal2-lab/issues/13)
