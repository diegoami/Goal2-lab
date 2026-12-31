# Goal2 Lab #14 · Two-sided setup on the retained friendly

The Python engine candidate `eaac10d63776131f6307ecb2411002a59edd1fbc` was exercised under PyPy 3.11. The native route starts Holland–Eire at calendar fixture 9. The proof regenerates a fresh match for each arm from the registered local input on 1990-12-25 at 08:00:00. It runs both career orientations. [Engine PR](https://github.com/diegoami/goal2-archaeology/pull/767) · [Normalized receipt](setup-receipt.json)

All four controller combinations matched stock when their scripted sides held. The six treatment pairs preserved the action prefix. A scripted side changed its starting XI, one role, the defence system, an individual instruction and a marking target. The original engine rebound the pitch occupants and posts. The receipt includes effective values at the first live tick. Where the career's managed side was scripted, its selected captain was delivered through the native kickoff prompt. The opponent's captain remained under native selection.

## Capability matrix

| Backend and profile | Phase | Capability | Evidence |
| --- | --- | --- | --- |
| PyPy, original friendly, ordinary squad | Held pre-match | All four native/script assignments. One setup or hold per scripted slot in fixture order | Stock/hold equality and matched treatment prefixes in both career orientations |
| PyPy, original friendly, ordinary squad | Held pre-match → first live tick | Available starting XI from the registered squad, position codes, element-5 defence system, four individual overrides and explicit marking | Both fixture sides changed. Native Play rebound the selected players and posts. The opposite side retained its held configuration during each command |
| PyPy, original friendly, ordinary squad | Held pre-match | Current squad and bench, eligibility, position and club role, foot suitability, marking, and substitution allowance | Read from the active guest. The current managed pool is readable, and the setup command accepts the registered squad only |
| PyPy, original friendly, ordinary squad | Kickoff prompt | Available XI captain for the managed prompt | Confirmed from the engine's accepted player word. The other side uses its native default |
| PyPy, original friendly, ordinary squad | Held pre-match | Wrong side, invalid XI, conflicting duplicate, exact retry | Invalid requests preserve the retained state. The exact retry returns the saved receipt |
| PyPy | Other registration profiles | Pool exchange, extended selection, finals and tour setup | Outside the admitted setup route |
| PyPy | Live stoppages | Two-sided interventions | [Goal2 Lab #15](https://github.com/diegoami/Goal2-lab/issues/15) |
| Rust or Wasm | Any debug phase | Two-sided setup | Python/PyPy proof only. Browser acceptance is tracked in [Goal2 Lab #2](https://github.com/diegoami/Goal2-lab/issues/2) |

## Reproduction

Run from the Lab checkout with the archaeology checkout at the receipt's engine revision:

```sh
export GOAL2_765_DAT=/absolute/path/to/GOAL.DAT
pypy3.11 evidence/issue-14/verify_setup.py /absolute/path/to/goal2-archaeology > /tmp/goal2-14-setup.json
cmp /tmp/goal2-14-setup.json evidence/issue-14/setup-receipt.json
```
