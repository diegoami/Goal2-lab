# Goal2 Lab #7 · Playable scripted opponent

[designed] The loopback demonstration labels the opening Holland–Eire friendly “Scripted opponent” in either ownership assignment. It uses the Goal2 static app, its normal match controls and the Python engine inside the browser's worker. The script sets the opponent's defence before kickoff and selects one legal same-position exchange at halftime. It holds its other decisions, using the native defaults for its captain and restart takers. This is the `browser-demo@1` script. [Lab issue](https://github.com/diegoami/Goal2-lab/issues/7) · [Policy](policy.py) · [Goal2 implementation](https://github.com/diegoami/goal2/pull/1300)

[designed] The engine's opt-in handoff lets the script finish its side's input without answering a shared stop. The browser continues to use Goal2's own captain, bench, restart and full-time controls. The engine executes the exchange and reports the new XI and allowance. The ordinary season publication produces the round result and the newly saved career. [Engine handoff](https://github.com/diegoami/goal2-archaeology/pull/771)

## Verified browser journey

[confirmed: Chromium worker and visible browser trace] In both assignments, the visitor picked their country through the new-career screen, changed the XI and team tactic, chose a captain, paused at the bench and answered a real set-piece prompt. Cross-side and duplicate commands were refused. A forged opponent answer left the human prompt current. The engine confirmed the opponent's defence and its halftime exchange. Each exchange used one place from the friendly allowance (255→254) and appeared as a substitution event.

| Human owner | Engine slot | Opponent defence | Opponent exchange | Watched samples | Full-time score in fixture order |
| --- | ---: | --- | --- | ---: | --- |
| Holland | 1 | Full pitch | 155→146 at 46′ | 4,342 | 3–2 |
| Eire | 0 | Half pitch | 396→395 at 46′ | 4,092 | 1–3 |

[confirmed: Chromium publication and recovery trace] The engine, full-time board and published round agreed in both runs. The published save opened in a second tab with an independent worker. A failed host request discarded the held round. Terminating a fresh worker and delivering its error notification also let the browser reopen the published save. Prior commands expired after reload. The deadline build fell back to hold and let the visitor kick off and open the bench. [Browser receipt](browser.json)

## Reproduction

Use Goal2 `d68905924b285b7afcb96b95c7354e6db158d026`, goal2-archaeology with commit `b7caf501f45f3b9e4482d92e4f70e371d9f31a80`, Node, Playwright and Chromium. The measured browser is Chromium 156.0.8078.79 on Linux, using Pyodide 314.0.8 and Goal2's Python port. The authorized `GOAL.DAT` hash is `bc5e5c04434d31f350eb7803afc3810333393e049d50dde559797a5b068c60ca`.

```sh
cd "$GOAL2_SRC"
python3 tools/build_web.py build --out "$SCRIPTED_BUILD" \
  --archaeology "$GOAL2_ARCHAEOLOGY" --scripted-policy "$GOAL2_LAB/evidence/issue-7/policy.py"
python3 tools/build_web.py serve --out "$SCRIPTED_BUILD" --port 3048 --goal-dat "$GOAL2_DATA"
```

Open `http://127.0.0.1:3048/` locally. For the recorded setup, the browser clock is 2026-12-25 at 08:00 UTC and the requested start year is 1990. Choose one manager, pick Holland or Eire and enter the manager name. Use the first fixture, edit your XI or tactics in the match menu, then choose a captain and watch. Esc in play opens your bench. The journey clicks through the browser screens and records the worker's own messages. It requests up to 128 samples per pull in the harness to reduce test-message overhead. No quick-result input is used.

For manual play on a different date, generate the two pinned career archives
locally under PyPy and import either from the title screen. This supplies the
same opening fixture without changing your browser clock.

```sh
cd "$GOAL2_LAB"
"$GOAL2_ENGINE_PYTHON" -B headless/watched_host.py --goal2 "$GOAL2_SRC" \
  --dat "$GOAL2_DATA" prepare "$RECEIPTS/starts"
```

```sh
cd "$GOAL2_LAB"
GOAL2_CHROMIUM=/usr/bin/chromium node evidence/issue-7/browser.cjs http://127.0.0.1:3048/ watched 20 > "$RECEIPTS/holland.json"
GOAL2_CHROMIUM=/usr/bin/chromium node evidence/issue-7/browser.cjs http://127.0.0.1:3048/ watched 8 > "$RECEIPTS/eire.json"
node evidence/issue-7/check.cjs evidence/issue-7/browser.json
```

Repeat the build into a separate directory with `--scripted-timeout 0` and serve it on port 3049. The timeout fixture exercises the deadline fallback at the real opponent choices, then kicks off and opens the human bench.

```sh
GOAL2_CHROMIUM=/usr/bin/chromium node evidence/issue-7/browser.cjs http://127.0.0.1:3049/ timeout 20 > "$RECEIPTS/timeout.json"
```

## Coverage

[designed] This build admits fixture 9, a friendly with country numbers 8 and 20, and a twenty-player squad with optional extra places unfilled. Filled extras and other fixtures use the native opponent. The original engine still executes automatic changes between scripted stops. The loopback build keeps the engine overlay and trusted policy code in its own archive. Normal calibration, the stock Rust/Wasm route, competitive and shootout browser play against this script, and restoring an in-progress round are outside this demonstration. The hold deadline bounds the shipped policy's legal decision scan. The recovery probe reloads the published save in two tabs, switches incidental computer fixtures to automatic results for the recovery round, and opens a fresh managed match. It terminates the real worker, delivers the browser error notification, and reloads the published save again. No saved game or original game data is published.
