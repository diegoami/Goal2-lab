# Goal2 Lab #4 · Substitution profiles and recovery

[Issue](https://github.com/diegoami/Goal2-lab/issues/4) · [Goal2 implementation](https://github.com/diegoami/goal2/pull/1299) · [Watched match contract](../issue-3/README.md)

Goal2 reads the physical and selected extended bench from the held native
decision. A filled extra keeps its stable ID through selection. The engine
updates the XI and allowance. The browser marks an exchange applied after
both are confirmed. Injured starters can come off, including a keeper who
needs cover. Dismissed and withdrawn starters cannot be exchanged. A
withdrawn substitute is ineligible for re-entry. A refusal leaves control
at the held decision so a new legal command can proceed.

## Route and backend matrix

| Route | Rules | Squad and checkpoint evidence |
| --- | --- | --- |
| Stock Chromium and Rust/Wasm | Owner. Competitive starts with five. The friendly screen shows unlimited and the engine uses a decreasing 255 sentinel. | Retained Holland–Eire on a 22-place save with two selected extras. Both appear on the verified bench. The completed friendly save reopens after refresh. A natural later competitive fixture reaches the five-exchange boundary. |
| Goal2 browser host under PyPy | Same owner setup, including 255 for friendly. | Fresh 20 and fresh 22 with zero, one and two filled places exposed 9, 9, 10 and 11 bench slots. The 20-place friendly applied six successive changes. The selected extras entered at live benches. |
| Preserved original Python route | Original five for friendlies and two for competitive matches. Owner budget overrides are exercised separately. | A pinned E006-r0001 image drives real friendly and cup fixtures in both managed-side assignments. Each limited case takes its last legal exchange and rejects the first excess command. |
| Local scripted debug route under PyPy | Explicit original or owner profile, ordinary squads, admitted friendly or cup route. | Keeper injury and dismissal fixtures reach the official result. The debug path also covers an eligible first extra-time exchange and carry-over into the second interval. |
| Stock owner extra-time stopped edit | Both genuine intervals can be presented with the original substitution flag set. The current verified-edit adapter permits the team-tactic action there. | On the pinned cup at 89 and 105 minutes, an exchange with `edit_only` was refused before any guest-memory or coordinator change. The same legal pair in the original play-through answer executed at each interval. This reproduces the open #685 gap. [Upstream admission gap](https://github.com/diegoami/goal2-archaeology/issues/685) |
| Finals or tour registration | Outside-pool recruitment remains behind the original registration gate. An in-match exchange uses the already registered bench. | Current browser host refusal tests pass. Hosted Linux ran the retained original finals fixture and verified both exchange orders. The fresh retained tour run remains unverified because its local fixture credential expired and this hosted gate omits the slow tour case. [Linux check](https://github.com/diegoami/goal2/actions/runs/53215160720/job/164792860576) [Finals evidence](https://github.com/diegoami/goal2/blob/dff2ef207c5f5dd8b3512074faaaf25c5671fa2c/docs/requests/725-retained-finals.md) · [Rust registration notes](https://github.com/diegoami/goal2rust/blob/91ae3bffa567cb903c1ce6a48d6adc53bafbbf6a/docs/tasks/T82.md) |

## Lifecycle and recovery

- An ordinary pause can queue a request and cancel it before play resumes. A cancelled request expires. An accepted request is confirmed when a real offer arrives. The XI and budget change only on the later exchange.
- The first timed offer can expire. The next distinct native offer can be accepted and opens the bench. No new clock stop is synthesized.
- The refreshed bench shows a reduced eligible list after a withdrawal. The outgoing player is refused re-entry. The same action ID is refused as a duplicate and the same session can continue playing.
- The Chromium cross-role exchange changes the displayed formation. The route replaces the selected captain and continues through the official result. Keeper cover and dismissal have separate pinned replay evidence. Default PlayOn with an uncovered injured keeper remains tracked upstream. [Keeper limitation](https://github.com/diegoami/goal2-archaeology/issues/623)
- Browser refresh after a completed save reopens the published career. Refresh during a later unfinished competitive round returns to that same saved career. Commands from both prior workers expire. The tested browser route has no live-round restore. [Initial refresh proof](../issue-3/README.md)

## Reproduction

Use Goal2 `5a9a9df81f5c51e50af78ed527ebbe943957e0d2`, a local PyPy 3.11,
Chromium, Playwright, the authorized `GOAL.DAT`, and the local E006-r0001
image already pinned by Lab #15. All commands below run from a Goal2 Lab
checkout unless a `cd` says otherwise. Input files remain local.
[Fixture provenance](../issue-15/README.md)

```sh
"$GOAL2_ENGINE_PYTHON" -B evidence/issue-4/native_matrix.py \
  --goal2 "$GOAL2_SRC" --case-image "$GOAL2_CASE_IMAGE" > native.json
GOAL2_ENGINE_CHILD=1 "$GOAL2_ENGINE_PYTHON" -B evidence/issue-4/browser_profiles.py \
  --goal2 "$GOAL2_SRC" --dat "$GOAL2_DATA" > profiles.json
"$GOAL2_ENGINE_PYTHON" -B evidence/issue-15/verify_live.py --goal2 "$GOAL2_SRC" \
  --archaeology "$GOAL2_ARCHAEOLOGY" --dat "$GOAL2_DATA" --case-image "$GOAL2_CASE_IMAGE" \
  --case keeper --case dismissal --case extra-time > debug-cases.json
GOAL2_ENGINE_CHILD=1 "$GOAL2_ENGINE_PYTHON" -B evidence/issue-4/prepare_browser.py \
  --goal2 "$GOAL2_SRC" --dat "$GOAL2_DATA" --out "$FRESH_FIXTURE_DIR"
```

Start a stock loopback server and pass the save path and the two selected
player IDs printed by `prepare_browser.py` to Playwright.

```sh
cd "$GOAL2_SRC"
python tools/build_web.py build --out "$BROWSER_BUILD"
python tools/build_web.py serve --out "$BROWSER_BUILD" --port 3041 --goal-dat "$GOAL2_DATA" &
cd "$GOAL2_LAB"
node evidence/issue-4/browser.cjs http://127.0.0.1:3041/ "$BROWSER_SAVE" 2618 2629 > browser.json
python3 -B evidence/issue-4/check_receipts.py
```

[Native budgets and extra-time receipt](native.json) · [Registration receipt](profiles.json) · [Chromium receipt](browser.json) · [Debug keeper, dismissal and carry-over receipts](debug-cases.json)
