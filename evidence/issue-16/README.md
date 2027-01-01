# Goal2 Lab #16 · Scenario replay and paired pilot

The [local CLI and manifest](../../headless/README.md) pin archaeology
`e54b7d85fd6890f035b4d82c1ee7513e2072d5d8` and Goal2
`18b606fd87ddef48c843dbb143f678e687538e6d`. The two repositories merged those
changes as `2a05fe1dd53cc8235288d25b360af75fb1b05f1c` and
`038b00a52be4f88a5e6dc93a18ea079af25446e5`. The receipts use PyPy 3.11.11
and label the backend Python port. Input identities are hashes and
declarative fixture parameters.

| Scenario | Verified native outcome |
| --- | --- |
| Late lead | The hold and treatment reached decision 3 at 75 minutes and tick 3425, with Holland ahead 2–0. They shared the same event prefix. Holland's treatment changed to half-pitch defence at the pause and both runs finished 3–0. The first random draw trace difference was record 155848 at minute 76, where the subclock differed and the recorded RNG words still matched. [Fork](late-lead-fork.json) |
| Injured keeper | In fixture 21, the original injured player 121 at minute 81 with the score 1–1. The managed script accepted the native offer, replaced 121 with 132 and read back 4 remaining substitutions. The official fixture score was 1–3. [Keeper receipt](keeper.json) |
| Dismissal | In fixture 40, the original sent off player 131 at minute 15. The script held and the side finished 1–0 with the player dismissed. The original cup budget was 2 per side. [Dismissal receipt](dismissal.json) |

Receipts use fixture slot order for scores. The paired batch reads the
effective XI and defence mask at the first live pitch. Its random records
carry the minute, subclock, and RNG words before and after the draw.
The runner discards the session after reading the official result.

The separate replay command matched the [late-lead receipt](late-lead.json)
byte-for-byte, SHA-256
`be4f80017bcf9cd352961323eb38e7d21204ad6d6dfea22391833c481becf78c`.
The source checks also refused receipt paths that pointed to the original
source or a hard link to it. The source digests remained identical.

## Paired factorial pilot

All 16 scheduled arms completed with an official result. There were zero
refused, timed-out, unsupported or otherwise incomplete arms. Each
career start ran both script/native assignments and all four arms.
Each treatment has four matched hold comparisons across two independent
starts. The estimand is the change in scripted-side goal difference.
First average the two assignments within each start, then average the two
start means. [Run and pairing receipt](paired.json)

| Treatment | Holland start | Eire start | Mean difference | Two-sided sign-flip p |
| --- | ---: | ---: | ---: | ---: |
| Personnel only | −0.50 | 0.00 | −0.25 | 1.00 |
| Tactic only | +1.00 | −1.50 | −0.25 | 1.00 |
| Combined | −0.50 | −3.50 | −2.00 | 0.50 |

The exact calculation enumerates four sign assignments across the two
start means. It gives a coarse measure of uncertainty at this sample
size. The pair receipt reports the first distinct draw record for all 12
treatment comparisons and the official scores in fixture slot order. A
second batch reproduced the same 16 action journals, results, full draw
digests and pair comparisons.

The policy test injects an opponent, private player data, RNG state and an
alternate result into the driver input and verifies that the acting policy
receives only its own allowed projection. The stock worker refuses the
debug operation, and its normal fixture has the same event digest, draw
digest and official result as the explicit debug hold. [Stock parity](stock-parity.json)

See the live checkpoint for cases where the original publishes only the
career-managed side's prompt, and the engine follow-up for additional
opposing-side menu coverage. [Live coverage](../issue-15/README.md) · [Engine #769](https://github.com/diegoami/goal2-archaeology/issues/769)
