# Goal2 Lab #5 · Reproducible watched-match parity

[Issue](https://github.com/diegoami/Goal2-lab/issues/5) · [Policy contract](../issue-3/README.md) · [Fixture and backend pins](../../headless/watched-fixture.json)

The same policy script runs through the stock `Host` on PyPy, the actual
Chromium worker with the pinned Rust/Wasm kit, and Chromium's existing
Pyodide fallback. Each route uses `SeasonWorker` through the native watched
match driver. The fallback trial makes the same loopback server return a
missing-kit response and verifies the worker selected Python. The runner
checks the delivered archive and Rust kit hashes before opening either
browser route. Ordinary managed-side authority covers both assignments.
The original CPU controls the other side. [Prior backend comparison](https://github.com/diegoami/goal2/tree/004f1bd32e4ecc8886cccbc0158f383c1ef8a973/measurements/T430)

## Inputs and comparison

A and B are separately generated authorized career starts on the same
retained friendly, fixture `[9, 1, 8, 20]`. A manages slot 1 and B manages
slot 0. Each comparison uses the exact same save bytes for its assignment.
The evaluator generates the save with year 1990 and timestamp
`2026-12-25T08:00:00`, and normalizes the outer ZIP timestamps. The saved
career pins the engine's startup random state. The runner verifies the two
source hashes after each completed trial. No original data or generated
career is published. The public test for the comparator uses synthetic
packets. Actual fixture playback requires the registered local `GOAL.DAT`.

Every trial first opens an unfinished round, reloads the original career,
and verifies the old session command expires. It then chooses the same current
captain, runs 16 watched samples, and requests a native pause. The hold arm
resumes using `hold`. The edit arm changes only the phase's side-bound defence
setting and reads the new value before resuming. Both arms try cross-side and
invalid inputs. The edit arm also tests duplicate application and stale
revision. Both verify prior-phase expiry after resume, answer subsequent
native prompts with their exposed defaults, and reach the official result.
The finished round is published, saved, reopened, and checked against the
visible career desk.

The receipt compares normalized decision identity and phase, visible-view
hashes, effective state, the first 16 and each 97th sample, the event stream,
the played score, the official result screen, and round publication. Public
rows carry fixture words, elapsed match minutes, scores, statuses and hashes.
They omit full player records, opaque worker session values, source saves
and internal random state. The stock runner does not record engine draws.
The separate local evaluator retains draw diagnostics for debug trials.
[Evaluator and private input handling](../issue-16/README.md)

Watched and quick-result rows use separate comparison groups. Quick starts
from the same fixture and switches to R after the live pause. Identical
comparisons are required within a mode. The watched and quick results can
differ from each other. Failed and timed-out trials remain in the enrolled
counts and make the runner exit with a failure status.

## Verified results

All 24 watched trials completed. Both repetitions on each backend matched,
and the three backends agreed on every compared field in each watched arm.
All twelve hold/edit comparisons had identical observations through the
held pre-intervention pause. The separately run quick cohort had three
completed comparisons, one per backend, and its repeat produced a
byte-identical receipt. There were zero failures or timeouts in either cohort.

| Mode | Assignment | Arm | Played score in fixture order | Sample count |
| --- | --- | --- | --- | --- |
| Watched | A | Hold | 2–1 | 4,374 |
| Watched | A | Edit | 0–1 | 4,182 |
| Watched | B | Hold | 1–0 | 4,457 |
| Watched | B | Edit | 1–2 | 4,447 |
| Quick | A | Hold | 0–2 | 16 before the move to quick result |

[Watched trace](watched.json) · [Quick trace](quick.json) · [Comparison](comparison.json)

## Reproduction

Use the Goal2 source and the pinned Rust kit from the manifest, PyPy 3.11,
Chromium, Node with Playwright available, and your registered local data.
Run the commands below from Goal2 Lab unless `cd` selects the Goal2 checkout.
The output directories must be disposable and local.

```sh
"$GOAL2_ENGINE_PYTHON" -B headless/watched_host.py --goal2 "$GOAL2_SRC" \
  --dat "$GOAL2_DATA" prepare "$FIXTURES"
cd "$GOAL2_SRC"
python tools/build_web.py build --out "$PARITY_BUILD"
python tools/build_web.py serve --out "$PARITY_BUILD" --port 3042 --goal-dat "$GOAL2_DATA" &
cd "$GOAL2_LAB"
node headless/watched.cjs --goal2 "$GOAL2_SRC" --pypy "$GOAL2_ENGINE_PYTHON" \
  --dat "$GOAL2_DATA" --fixtures "$FIXTURES" --url http://127.0.0.1:3042/ > watched.json
node headless/watched.cjs --goal2 "$GOAL2_SRC" --pypy "$GOAL2_ENGINE_PYTHON" \
  --dat "$GOAL2_DATA" --fixtures "$FIXTURES" --url http://127.0.0.1:3042/ \
  --assignments A --arms hold --pace quick --repeats 1 > quick.json
python3 -B headless/check_watched.py watched.json quick.json
```

Set `GOAL2_CHROMIUM` to the executable if Playwright's own Chromium is
unavailable. The local proof used Chromium `156.0.8078.79` and Pyodide
`314.0.8`. No browser assets are published by the harness. The reproducible
save generation and the backend attestation apply to the pinned source.
