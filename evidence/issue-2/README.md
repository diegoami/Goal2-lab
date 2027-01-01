# Goal2 Lab #2 · Live opponent decision

The paired browser proof passed in the loopback-only Python build. [Verified browser result and reproduction](PROOF.md)

## Historical stock baseline

The stock browser and desktop paths in the baseline build had a live writable decision for the human's country. Neither exposes a legal action for the opponent at that decision. The positive control changed the human tactic, confirmed it through the worker, and preserved the human's captain and play controls. [Goal2 Lab #2](https://github.com/diegoami/Goal2-lab/issues/2) · [Engine dependency](https://github.com/diegoami/goal2-archaeology/issues/765)

## Build and fixture

- Goal2 `e609445b25594a0ee3fb03939be3861c47ba9d2f`, the remote `main` on December 31, 2026. Its vendored `match.py` comes from goal2-archaeology `ce3a811ae4643c4d543ab40d4895892205e196b4`. The Wasm kit was built from goal2rust `91ae3bffa567cb903c1ce6a48d6adc53bafbbf6a`. [Vendor provenance](https://github.com/diegoami/goal2/blob/e609445b25594a0ee3fb03939be3861c47ba9d2f/PROVENANCE.md) · [Wasm binding](https://github.com/diegoami/goal2/blob/e609445b25594a0ee3fb03939be3861c47ba9d2f/goal2/webapp/engine/rust.json)
- Browser runs used the stock build on loopback in Chromium `156.0.8078.79`, with Pyodide `314.0.8` and the Rust backend selected. The hosted app returned the same `match.js` hash. Match evidence comes from the local build. The desktop used the unmodified Goal2 window with Qt `6.12.0` and a PyPy `7.3.19` worker. [Hosted Goal2 app](https://goal2.diego-amicabile.workers.dev/) · [Browser build and worker](https://github.com/diegoami/goal2/blob/e609445b25594a0ee3fb03939be3861c47ba9d2f/docs/web-app.md)
- The existing T395 fixture generator used a locally authorized copy of `GOAL.DAT` and its fixed test clock (`1990` for the start year and `2026-12-25T08:00:00` for the test clock input). Each run imported the same temporary save and stopped in its first watched fixture, index 9, a kind-1 friendly. The visitor managed Holland (20, home) against Eire (8, away). This fixture is independent of the arena campaigns. [Fixture generator](https://github.com/diegoami/goal2/blob/e609445b25594a0ee3fb03939be3861c47ba9d2f/goal2/tests/test_webapp_t395.py#L17-L33)

| Artifact used | SHA-256 |
| --- | --- |
| Vendored provenance record | `5d2c519c35387880ad345f8a20873d1d40e52a317d792ac0447af633e51d24ea` |
| Test save | `f55bef4cd6e01bc1431083e55a94762cf0072e2bcdd3dfc8e9d3ff161b32b6ed` |
| Web `match.js` | `f130fc6f30579e7b3f397b342f09f3086f7d4241ce2692a734c0980c5f81e316` |
| Web `worker.js` | `94732f09d5954e987c3b185f2ae3c588c29c51207b4060288af1723ce3e75927` |
| Web `goal2.zip` | `e8866124a85bafc3a01cd4526695466edbc4592eafe6b8bab3c09b355dc233e5` |
| Rust `goal2_kit.wasm` | `bc21521e6e653fa9b5547bc227ed34a05183615f422342502d15eb8eb214e3d3` |

## Browser comparison

The harness used separate browser contexts. It drove the stock screens by key, recorded the real worker's frame messages, and sent diagnostic requests via the app's normal request channel. Choosing two managers at setup returned “2 to 6 managers come later: choose 1.” The hold and attempted-edit arms have identical pre-action menu and tactic readback hashes. The first 16 emitted frame packets also match. [Browser receipt](browser.json) · [Browser probe](browser.cjs)

| Arm | Held decision and readback | Live continuation |
| --- | --- | --- |
| Hold | Holland stayed on **full pitch**. | The human selected captain, first pause read **full pitch**, a stale decision was refused, and new pitch samples arrived after human resume. |
| Opponent attempt before kickoff | `team_tactic` rejected the opponent `country` parameter. The worker's fresh managed read and browser's tactic line both stayed **full pitch**. | The hold and attempt produced the same opening-frame hash. At the actual pause the human saw **full pitch**, and could resume after a stale refusal. This arm provides no writable opponent readback. |
| Human positive control | The normal **Enter** action changed Holland from **full pitch** to **half pitch**. The worker read and browser agreed, including “Changed just now.” | At the first pause the worker and the reopened browser tactics line still showed **half pitch**. The human retained captain, pause and resume. |
| Opponent attempt at a pause | A stale decision was refused cleanly. The side-targeted answer at the current decision failed because `MatchDay.answer` does not accept `country`. | This unsupported input raised a worker error. The host discarded the held round. A subsequent answer reported “No round is being played.” The saved desk was still available. |

Before kickoff, the opponent attempt leaves the visitor's displayed tactic at full pitch. The control demonstrates what a confirmed human edit looks like in the same browser.

| Opponent attempt | Human edit applied |
| --- | --- |
| ![Defence system full pitch](browser-opponent-attempt.png) | ![Defence system half pitch](browser-human-control.png) |

## Desktop diagnosis

The actual PySide6 window offered Eire's `CountryTacticsScreen` as read-only. Pressing Enter left the screen and its settings untouched. In the same held match, the desktop process rejected an answer targeting Eire with an explicit proposed element-5 value of **full pitch**. A new preview for decision 1 had the same state hash and both tactic masks were unchanged. The stock human editor then changed Holland's mask **241 → 225**, advanced the decision from **1 → 2**, and left Eire's mask at **71**. The visitor selected the captain and the engine produced live frames. [Desktop receipt](desktop.json) · [Desktop probe](desktop.py)

The earliest candidate is the retained `pre_match` boundary, where the original already handles the human tactic edit. The worker accepts only its existing answer fields, the native season owner requires a single managed country, and the engine constructs `PreMatchPlan` for its one `self.side`. The browser routes ordinary tactic edits to that same country. These constraints need an accepted engine route for the opponent first, followed by browser wiring and Wasm verification. The browser also needs to refuse unsupported side-targeted inputs before they can discard the round. [Worker admission](https://github.com/diegoami/goal2/blob/e609445b25594a0ee3fb03939be3861c47ba9d2f/goal2/game/season_worker.py#L297-L305) · [Held plan](https://github.com/diegoami/goal2-archaeology/blob/2dac08a4992e77663b412a923a4698a4ca2ffcd4/runtime/original_match/match.py#L1125-L1140) · [Browser round lifecycle](https://github.com/diegoami/goal2/blob/e609445b25594a0ee3fb03939be3861c47ba9d2f/goal2/webapp/host.py#L383-L427)

## Reproduce

Use an unmodified Goal2 checkout at the pinned revision and its usual Python/Qt, PyPy 3.11, Chromium and Playwright tooling. Set `GOAL2_SRC`, `GOAL2_LAB`, `GOAL2_ENGINE_PYTHON`, `GOAL2_PYTHON` (the Qt-enabled interpreter), `GOAL2_DATA` (your authorized `GOAL.DAT`), and `GOAL2_RECEIPT` (a private scratch folder) to absolute paths. Use the same generated save for all runs. The receipts log digests instead of fixture data and the two captures show only the selected browser row.

```sh
export GOAL2_ENGINE_PYTHON
mkdir -p "$GOAL2_RECEIPT/fixture"
ln -s "$GOAL2_DATA" "$GOAL2_RECEIPT/fixture/GOAL.DAT"
cd "$GOAL2_SRC"
"$GOAL2_PYTHON" -c 'from goal2.tests.pypy_engine import call; import sys; print(call("goal2.tests.test_webapp_t395:new_career", sys.argv[1]))' "$GOAL2_RECEIPT/fixture"
python3 tools/build_web.py build --out "$GOAL2_RECEIPT/web"
python3 tools/build_web.py serve --out "$GOAL2_RECEIPT/web" --port 3032 --goal-dat "$GOAL2_DATA"
```

In another shell with the same variables, run:

```sh
save="$GOAL2_RECEIPT/fixture/saves/first-career.native.g2game"
cd "$GOAL2_LAB"
node evidence/issue-2/browser.cjs http://127.0.0.1:3032/ "$save" "$GOAL2_RECEIPT" > "$GOAL2_RECEIPT/browser.json"
QT_QPA_PLATFORM=offscreen PYTHONPATH="$GOAL2_SRC" "$GOAL2_PYTHON" evidence/issue-2/desktop.py "$GOAL2_DATA" "$save" "$GOAL2_RECEIPT" > "$GOAL2_RECEIPT/desktop.json"
```

The later proof verified the opponent-owned change and human control. [Verified browser result](PROOF.md) · [Goal2 Lab #2](https://github.com/diegoami/Goal2-lab/issues/2)
