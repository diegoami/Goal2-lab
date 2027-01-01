# Goal2 Lab #2 · Opposing tactic through the browser worker

The loopback-only browser build runs Goal2
`4d16dc45e52089ea3d7171daf822e87dc6d3c156` in Chromium
`156.0.8078.79`. Both proof arms use Pyodide `314.0.8` with the
approved archaeology #765 overlay at
`eac15c7110b0585d984a177c91abdb9e05305b97` over the release vendor.
The stock control uses the release Rust/Wasm backend.
[Goal2 implementation](https://github.com/diegoami/goal2/pull/1297) · [Approved engine proof](https://github.com/diegoami/goal2-archaeology/issues/765)

Both arms imported the same temporary save and reached the retained
Holland–Eire friendly at fixture 9. Holland was human-managed. At the
held pre-kickoff stop, the full menu and both teams' engine observations
had the same prefix digest. The engine is the source of the browser
readback on each screen.

| Verification | Hold | Eire treatment |
| --- | --- | --- |
| Opposing tactic mask | 71 → 71 | 71 → 87 |
| Engine applications | 0 | 1 |
| First live readback | Half pitch | Full pitch |
| Later pause and browser readback | Half pitch | Full pitch |
| Human setup and captain | Human changed Holland's own tactic and selected the captain | Same |
| Recovery | Wrong-side, stale and duplicate inputs were refused. Human paused and resumed. | Same |

The first 16 browser frames had the same digest. The tactic readback
is the outcome of this proof. The public Rust/Wasm build refused the
proof operation. This receipt covers Python in a real browser.
[Normalized browser receipt](opponent-proof.json) · [Playwright harness](opponent-proof.cjs)

| Held policy | Later browser readback |
| --- | --- |
| Hold | ![Eire defence half pitch](opponent-hold.png) |
| Full pitch | ![Eire defence full pitch](opponent-treatment.png) |

## Reproduce

Use the Goal2 source at the revision above, an archaeology checkout
containing the pinned commit, and your authorized `GOAL.DAT`. Set
`GOAL2_SRC`, `GOAL2_LAB`, `GOAL2_ARCHAEOLOGY`, `GOAL2_PYTHON`,
`GOAL2_ENGINE_PYTHON`, `GOAL2_DATA` and `GOAL2_RECEIPT` to absolute
local paths. Use a fresh scratch directory for the fixture and builds.

```sh
export GOAL2_ENGINE_PYTHON
mkdir -p "$GOAL2_RECEIPT/fixture"
ln -s "$GOAL2_DATA" "$GOAL2_RECEIPT/fixture/GOAL.DAT"
cd "$GOAL2_SRC"
"$GOAL2_PYTHON" -c 'from goal2.tests.pypy_engine import call; import sys; print(call("goal2.tests.test_webapp_t395:new_career", sys.argv[1]))' "$GOAL2_RECEIPT/fixture"

python3 tools/build_web.py build --opponent-arm hold --archaeology "$GOAL2_ARCHAEOLOGY" --out "$GOAL2_RECEIPT/hold"
python3 tools/build_web.py build --opponent-arm full_pitch --archaeology "$GOAL2_ARCHAEOLOGY" --out "$GOAL2_RECEIPT/treatment"
python3 tools/build_web.py build --out "$GOAL2_RECEIPT/stock"

python3 tools/build_web.py serve --out "$GOAL2_RECEIPT/hold" --port 3032 --goal-dat "$GOAL2_DATA" &
python3 tools/build_web.py serve --out "$GOAL2_RECEIPT/treatment" --port 3033 --goal-dat "$GOAL2_DATA" &
python3 tools/build_web.py serve --out "$GOAL2_RECEIPT/stock" --port 3034 --goal-dat "$GOAL2_DATA" &
```

With those loopback servers running, use Chromium and the checkout's
Playwright tooling. `GOAL2_CHROMIUM` can name the Chromium executable.

```sh
cd "$GOAL2_LAB"
node evidence/issue-2/opponent-proof.cjs http://127.0.0.1:3032/ http://127.0.0.1:3033/ \
  "$GOAL2_RECEIPT/fixture/saves/first-career.native.g2game" "$GOAL2_RECEIPT" \
  http://127.0.0.1:3034/ > "$GOAL2_RECEIPT/opponent-proof.json"
cmp "$GOAL2_RECEIPT/opponent-proof.json" evidence/issue-2/opponent-proof.json
```

| Local input or generated artifact | SHA-256 |
| --- | --- |
| Authorized `GOAL.DAT` | `bc5e5c04434d31f350eb7803afc3810333393e049d50dde559797a5b068c60ca` |
| Generated career | `1bafc2e0f493c8d445125b981aeeb49ce70c841df160872f35518cae141b9331` |
| Hold and treatment `goal2.zip` | `29d4f5f54b4ab8ee1e3f1a7f3850df71ba41e3dad44f8be6f4f6b78fbddbe5db` |
| Hold `worker.js` | `ed43c7246a3a31e9e4cbf3a3abfd7207057905f8aff25aa34822906dea851260` |
| Treatment `worker.js` | `951076b8c0b8194b6ca45871c3b974f8fcf0250c17f0331dc0634deddb450b45` |
| Stock `goal2.zip` | `ece5941f8f073f19d13dbc326fcb500ce8fbc5fc35abe0d6d63cd526d79081fd` |

Both input digests matched after the runs. Goal2 Lab contains the receipt,
the browser harness, and a crop of each readback.
The paired receipt and both crops reproduced byte for byte after the
stock worker constructor fix.
