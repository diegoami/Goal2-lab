# Goal2 Lab #15 · Live management through the official result

The local PyPy adapter stages the engine from
`e54b7d85fd6890f035b4d82c1ee7513e2072d5d8`. The Goal2 adapter is
`18b606fd87ddef48c843dbb143f678e687538e6d`. Run the retained career route from
the registered Goal2 data file. The synthetic cases use the pinned E006-r0001
image as a read-only input and publish the official engine result. The ordinary
career route also verifies publication in the discarded in-memory career copy.
[Engine](https://github.com/diegoami/goal2-archaeology/pull/768) · [Adapter](https://github.com/diegoami/goal2/pull/1295)

| Route | Verified control and evidence |
| --- | --- |
| Original friendly, retained Holland–Eire | Stock and debug hold matched through the official result. The engine compared normalized events, random draws and the complete result. The worker separately published the official score under two independently scripted controllers. |
| Owner friendly, retained Holland–Eire | Both sides submitted one native exchange at the same halftime stop and read back 254 remaining each. The native engine recorded the pitch occupants and withdrew the outgoing players. |
| Original friendly, synthetic keeper injury | The managed side accepted the native offer and replaced 121 with 132 at 81 minutes. The bench and pitch reflected the replacement, the allowance fell from 5 to 4, and the engine reached the official result. Other offers used the native timeout answer. |
| Original cup, synthetic dismissal | Player 131 was sent off at 15 minutes. A substitution naming him was refused and a later legal action let play resume. The official result recorded the dismissal. |
| Owner cup, synthetic extra time | Both teams completed exchanges entering the first extra-time half. The exhausted side had no exchange available entering the second half, and a withdrawn player was refused re-entry. |
| Managed native menu and prompts | Native pause request and cancellation were tested at the current decision. The worker answered the managed set-piece prompts on the dismissal route and submitted a shootout order on the 4–3 shootout route. The original opponent selects its own answers on these routes. |
| Both sides at eligible stops | Defence, personal instructions and marking use the current side's state. One-shot versus fixed defence uses the same prefix before intervention. The fixed profile records its attempts and effective state at eligible stops. In both arms Eire reverted to half pitch at 67 minutes. The fixed profile reinstated full pitch at the 80-minute pause, and native play reverted it again at 91. The official score was 2–0 in fixture order for both arms. |
| Local PyPy authority | Stale and wrong-side inputs preserve the held state. An identical retry returns the saved receipt. Source digests are checked before and after each proof run. |

Managed position edits are available at the ordinary pause. Opposing-side
position and notice controls depend on a corresponding native menu path. [Opposing side menu coverage](https://github.com/diegoami/goal2-archaeology/issues/769)
The registered fixtures use ordinary squads. Other registration profiles,
Rust and Wasm remain outside this receipt. An uncovered injured keeper can
block the default PlayOn policy. The original release extra-time editor is
tracked separately from the local debug exchange. [Keeper PlayOn limitation](https://github.com/diegoami/goal2-archaeology/issues/623) · [Extra-time editor](https://github.com/diegoami/goal2-archaeology/issues/685)

## Reproduction

Provide the registered data and the E006-r0001 source image locally. The script
verifies both full SHA-256 digests before running. The E006-r0001 digest is
`e0afff6751747233f6ab8b9ba73dab0790b7509f15257ed7ae24f528b935657d`.

```sh
pypy3.11 evidence/issue-15/verify_live.py \
  --goal2 /path/to/goal2 --archaeology /path/to/goal2-archaeology \
  --dat /local/GOAL.DAT --case-image /local/E006-r0001.sav > /tmp/goal2-live.json
cmp /tmp/goal2-live.json evidence/issue-15/live-receipt.json
```

The Python engine checks are in `tests/test_headless_live.py`. The Goal2 worker
proof is `goal2.tests.test_headless_debug_765.LocalDebugWorker.test_live_worker_owns_both_halftime_inputs_and_publishes_official_result`.
Both use the registered game data through the repository's existing test setup.
