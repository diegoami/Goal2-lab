# Goal2 headless debug

Run with PyPy 3.11 and local, authorized fixture sources. The manifest pins
the Goal2 worker, the archaeology engine and the expected input hashes.
The worker uses the same retained Goal2 season entry for career fixtures.
The synthetic cases open disposable images through the local adapter.
Each trial reads the official engine result and discards the in-memory
session. The CLI refuses to write a receipt over a source file, manifest
or replay input.

## Commands

From the Goal2 Lab checkout, with both repositories available locally:

```sh
export GOAL2=/path/to/goal2
export ARCHAEOLOGY=/path/to/goal2-archaeology
export GOAL_DAT=/local/GOAL.DAT
export CASE_IMAGE=/local/E006-r0001.sav

pypy3.11 -B headless/run_goal2.py --goal2 "$GOAL2" --archaeology "$ARCHAEOLOGY" \
  --manifest headless/goal2-debug.json --dat "$GOAL_DAT" --out /tmp/goal2-late.json \
  scenario late-lead

pypy3.11 -B headless/run_goal2.py --goal2 "$GOAL2" --archaeology "$ARCHAEOLOGY" \
  --manifest headless/goal2-debug.json --dat "$GOAL_DAT" --out /tmp/goal2-replay.json \
  replay late-lead /tmp/goal2-late.json
cmp /tmp/goal2-late.json /tmp/goal2-replay.json

pypy3.11 -B headless/run_goal2.py --goal2 "$GOAL2" --archaeology "$ARCHAEOLOGY" \
  --manifest headless/goal2-debug.json --dat "$GOAL_DAT" --out /tmp/goal2-fork.json \
  batch late-lead-fork

pypy3.11 -B headless/run_goal2.py --goal2 "$GOAL2" --archaeology "$ARCHAEOLOGY" \
  --manifest headless/goal2-debug.json --dat "$GOAL_DAT" --out /tmp/goal2-paired.json \
  batch paired --jobs 3

for case in keeper dismissal; do
  pypy3.11 -B headless/run_goal2.py --goal2 "$GOAL2" --archaeology "$ARCHAEOLOGY" \
    --manifest headless/goal2-debug.json --case-image "$CASE_IMAGE" --out "/tmp/goal2-$case.json" \
    scenario "$case"
done

pypy3.11 -B headless/verify_stock.py --goal2 "$GOAL2" --archaeology "$ARCHAEOLOGY" \
  --manifest headless/goal2-debug.json --dat "$GOAL_DAT" /tmp/goal2-paired.json
```

The E006-r0001 image is identified by the upstream fixture registration.
Only its hash and the scenario parameters are in this repository. [Input provenance](https://github.com/diegoami/goal2-archaeology/blob/e54b7d85fd6890f035b4d82c1ee7513e2072d5d8/tests/test_watch_other_match_t146.py)

## Scenario checkpoints

| Recipe | Starting conditions and verified stop |
| --- | --- |
| `late-lead` / `late-lead-change` | Holland's career opens Holland–Eire at fixture 9. Use the first eligible Holland captain and set Eire to full pitch during setup. Hold through play until the first legal pause at or after 75 minutes with Holland ahead. The paired batch forks at that same observed decision by replaying the complete prefix. |
| `keeper` | E006-r0001 synthetic fixture 21, Denmark–Northern Ireland, original friendly rules, seed 45009. Accept the managed keeper injury offer and use the registered reserve keeper. |
| `dismissal` | E006-r0001 synthetic fixture 40, Denmark–Northern Ireland, original cup rules, seed 1. Hold and observe the native dismissal of player 131, then finish the match. |

The journal binds each command to the side, fixture and decision. It records
the prefix hash, effective controls and first live pitch. A replay reruns
the entire admitted start and checks the requested commands, confirmations,
checkpoints, event and draw hashes and official outcome. The paired batch
records the ordinal and both engine records at the first differing random
draw. Native tactic changes are visible throughout the match.

## Coverage

| Route | Current scope |
| --- | --- |
| Retained season worker under PyPy | Independent script or native ownership in fixture order, ordinary friendly setup and supported live commands. The factorial pilot treats the scripted side in each assignment. |
| Pinned E006-r0001 under PyPy | Original friendly and cup trials. The managed injury offer and reserve keeper exchange are explicit actions. The native dismissal remains in effect. |
| Replay | Deterministic reconstruction from the source with the same commands and prefix. The two late-lead runs use the same actual pause and retain separate continuations. |
| Policy projection | Setup and live policies receive the acting side's eligible XI, bench, roles, defence system and allowance. The runner reads engineer-only draws after play. Manifests select built-in actions and contain no executable code. |
| Other phases and backends | See the live capability matrix and the open engine issue for additional opposing-side native menus. [Live coverage](../evidence/issue-15/README.md) · [Engine #769](https://github.com/diegoami/goal2-archaeology/issues/769) |

The pilot counts every scheduled arm through completion, refusal, timeout or
other noncompletion. For each treatment, it compares the scripted side's
goal difference against the hold arm from the same start and assignment.
Reversed assignments are averaged within each start first. The exact
two-sided sign-flip calculation uses those independent start means.
[Results and denominators](../evidence/issue-16/README.md)

For the newer opt-in opposing captain, position, substitution, restart and
shootout choices, use the local worker protocol and its dedicated proof.
[Opposing-side choices](../evidence/issue-769/README.md)

## Reference managers

The frozen default-XI hold and role-fit managers use the side-scoped match
view. The pinned pilot compares them against the stock watched native CPU
in both owner assignments and exercises the registered keeper injury.
[Policies, reproduction commands and evidence](../evidence/issue-6/README.md)
