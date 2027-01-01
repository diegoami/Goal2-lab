# Optional opposing-side native choices

Use the local PyPy worker's `--opponent-choices` switch with `--live` and
`--controllers` in fixture order. The worker stages archaeology
`e12df9955704d8f275900fb979b7a655a6cc41b8` from the local checkout. The adapter
revision is `2988501ea9bf1877376ed8064f233aea1c3fd45b`.
[Engine #769](https://github.com/diegoami/goal2-archaeology/issues/769) · [Engine PR](https://github.com/diegoami/goal2-archaeology/pull/770) · [Goal2 adapter](https://github.com/diegoami/goal2/pull/1296)

```sh
pypy3.11 -m tools.headless_debug_worker --archaeology /path/to/goal2-archaeology \
  --run-id opposing-choices --controllers script script --live --opponent-choices
```

At a retained decision, read `debug_live_view` and submit an action with its
returned side and decision identity through `debug_live_submit`. Use
`debug_advance` after the pending actions are accepted. Read
`debug_result.opponent_choices` after draining the official result.

| Phase | Opposing input |
| --- | --- |
| `opponent_captain` | Select an eligible starter before the native kickoff captain is written. |
| `pause` | Use `opponent_position` with player and role pairs, or `opponent_request_substitution` with the desired on/off state. |
| `opponent_substitution` | Use `exchange` with a legal starter and bench pair, or hold to proceed to the native scan. |
| `opponent_set_piece` | Select an eligible taker for the current restart. |
| `opponent_shootout_order` | Select the initial takers in order from eligible players. |

The retained Holland–Eire tests cover both managed-side orientations. They
check atomic rejection, independent request and cancellation, the native
position write and first resumed pitch, substitution allowance, the accepted
opposing captain and the actual restart taker. The synthetic cup test
checks the first two actual opposing shootout kicks. Only the local debug
driver can opt in. The computer's automatic injury handling and mid-match
captain selection still run on their own native paths. The optional opposing
substitution stop has no on-screen timer.

## Reproduce

From the Lab checkout, with the two registered sources on disk:

```sh
pypy3.11 -B evidence/issue-769/verify.py \
  --archaeology /path/to/goal2-archaeology \
  --dat /local/GOAL.DAT --case-image /local/E006-r0001.sav > /tmp/goal2-769.json
cmp /tmp/goal2-769.json evidence/issue-769/receipt.json
```

The first registered input supplies the career fixtures. The E006-r0001
image supplies cup fixture 42 with the owner allowance of five and the
image's seed. The proof checks both input hashes and stock/explicit-hold
parity through the official result. [Receipt](receipt.json)
