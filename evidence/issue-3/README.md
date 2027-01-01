# Goal2 Lab #3 · Side-specific watched match contract

[Issue](https://github.com/diegoami/Goal2-lab/issues/3) · [Goal2 implementation](https://github.com/diegoami/goal2/pull/1298) · [JSON Schema](match-contract.schema.json)

The contract is `goal2/match-view/1`, `goal2/match-command/1`, and
`goal2/match-receipt/1`. It covers football management at native watched-match
stops. The controller receives a detached, immutable observation for one
fixture slot. The adapter binds authority when it chooses a side. Sending a
team number or a different identity grants no authority. The browser human
adapter uses the managed side. The loopback proof binds the other side to
one preconfigured Eire decision. The local headless worker binds the next
opted-in scripted side at the engine's retained stop.

## Identity and lifecycle

Send `match_view` to get a new view. `identity.fixture` is `[index, kind,
sideA, sideB]` in engine order, as is the regular score. The identity also
contains a per-side `session`, `slot`, `team`, native `phase`, native `decision`
and adapter `revision`. A fully observed end has no open decision. The
adapter invalidates the usable revision when play resumes, at a new stop,
after a successful command, and when the session is refreshed or lost.

Submit `match_command` with `command` containing the command schema, the
view's exact identity, a nonempty `action_id`, an advertised `action`, and
its desired `value`. The descriptor constrains the value. The adapter
checks that the stop and side are still current, then the native validator
checks live eligibility. `hold` takes `null` and uses the named default.
Its ordinary interval default resumes play. The evaluator on the headless
route advances the physical stop only after each scripted side has responded.

| Status | Meaning |
| --- | --- |
| `pending` | The stop accepted a choice or a substitution request that awaits native resolution. A request to open a bench is distinct from a substitution. |
| `refused` | The dispatcher or native validator refused the attempt, or the effective readback disagreed with the desired value. Input refusals before dispatch preserve the current stop. |
| `applied` | The current intent was fulfilled or acknowledged. Edit receipts return effective state from a fresh native read. A default answer acknowledges the original's own choice. |
| `expired` | The view no longer addresses a held decision, or the match ended before a queued action was confirmed. |

Use `match_receipt` with the issuing `session` and `action_id` to read a
tracked outcome. Separate side sessions keep a guessed action ID from
revealing the other side's receipt. Duplicate commands are refused before
application. A browser refresh opens a new worker and rolls an unfinished
round back to its last saved career. A new session cannot query the old
one's receipt store.

## Source to visible field

| Field | Verified source and exposure |
| --- | --- |
| Fixture, phase, decision | The native `PrematchView`, verified `StoppedMatchView` and the headless held decision. Session and revision belong to the adapter. |
| Minute and score | Current held native event, in fixture order. The pre-kickoff menu starts at 0–0. From the first shootout event the view carries the played score and the separate shootout tally. The final headless scores agree with the official result. |
| Past events | Emitted goals, disallowed goals, injuries, dismissals, exchanges, intervals, shootout kicks and full time, reduced to event kind, minute and score. Browser delivery is bounded by the match host's published event cursor. |
| Own lineup, bench and roles | The current team or bench page at setup and legal benches. At a native chooser the projection is limited to the applicable starters and prompt choices. IDs use the engine's stable player words. |
| Own availability and energy | Current selectable/available flag and the own card's 14-cell energy bar. Underlying energy, form, skills, stamina and other ratings are outside this projection. |
| Own tactics | Current team settings as booleans. The first four personal instructions separately expose the team default, nullable override and calculated effective setting. A `false` override differs from `null` inheritance. |
| Own marking | The explicit target, protected zone `0`, or `null` for inheritance. `marking_current` reports whether that target is still eligible. The next edit rechecks the present target list. |
| Opponent | Country and the starter IDs and roles visible at a team or bench screen. Other stops can show only the country. No opposing bench, pool, tactics, readiness, or planned action is projected. |
| Capabilities and prompts | Current rule profile, fixture kind, either an allowance or `null` for a stop that does not expose it, and current legal descriptors. Keeper notices and eligible chooser IDs come from that native prompt. |

The JSON view and receipts omit raw files, memory records, undisplayed ratings,
future frames, random draws, native write traces and evaluator summaries.
`debug_observe`, `debug_live_view`, `debug_result` and raw season event packets
are trusted evaluator operations in the local worker. A policy receives the
`match_view` result only. Browser diagnostic readbacks for #2 are separate
from `match_view` and `opponent_policy_view`. The v1 contract exposes no
arbitrary in-play key or frame control.

## Commands and phase matrix

`set_team_tactic` is `[element, boolean]`. `set_player_tactic` is
`[player, element, boolean_or_null]`. `set_marking` is `[player, target]`,
`set_position` is `[player, role]`, and `exchange` is `[outgoing, incoming]`.
`request_substitution` takes a boolean. `offer` takes `accept` or `timeout`.
`kickoff` and `taker` take one available player ID. `shootout_order` takes a
nonempty ordered list of distinct allowed IDs, with a native fill for any
remaining places. `resume` and `finish` take `null`. The headless
`configure_team` accepts a single setup object, with the explicitly
advertised fields (`own_tactics` is a list of player and four-value array
pairs, and `positions` and `marking` are player–value pairs).

| Native phase | Browser human | Loopback browser policy | Headless script |
| --- | --- | --- | --- |
| Pre-match | Set team defaults, personal settings, marking, position and a squad exchange. `kickoff` chooses a captain. Hold takes the native captain. | One fixed `hold` or one fixed full-pitch command, selected at build time. | One `configure_team`, supported individual setup action or hold per scripted slot. The native captain can be chosen where the engine offers it. |
| Pause | Team/personal settings, marking, position and an eligible substitution request. Hold or resume releases the pause. | Outside the proof. | Team/personal edit, mark, eligible position or request, or hold. Opposing request and position require the approved choice pin. |
| Half time or extra time | Half-time bench edits when offered. Extra time takes a team setting only. Hold or resume advances. | Outside the proof. | Tactics and a legal exchange where the engine advertises both allowance and permission. Hold advances. |
| Natural offer and substitution | Accept the offer or let it time out. At the bench, use eligible edits or exchange and resume. The engine can still force keeper cover. | Outside the proof. | Same native offer defaults on the managed side and conditional exchanges. The opposing bench requires the opposing-choice capability. |
| Set-piece taker or penalty order | Choose from the offered IDs, or hold for the current taker or native order. | Outside the proof. | Same safe defaults. A scripted opposing chooser is available only with `--opponent-choices`. |
| End | Hold or finish acknowledges the final board. The ordinary driver owns round publication. | Outside the proof. | The final score is read-only. The harness drains the match for the official result. |

The browser profile exposes all eight existing team elements. The headless
engine pin admits element 5 (defence system) through this contract. The
current descriptors, the native validators and the profile govern any
narrower availability. The pre-match headless contract consumes one edit or
hold per scripted slot. This milestone establishes the contract and its
boundaries. It leaves substitution profile expansion and parity experiments
on their own issues. [Substitution profiles](https://github.com/diegoami/Goal2-lab/issues/4) · [Parity runner](https://github.com/diegoami/Goal2-lab/issues/5)

## Conformance results

| Route | Observed result |
| --- | --- |
| Chromium with stock Rust/Wasm | Holland's explicit team change survived kickoff and pause. Cross-side and stale commands were refused or expired, and reopening the saved career after refresh invalidated its previous session. |
| Chromium with the loopback Python proof | Eire applied its single authorized change. Holland's published observation stayed equal across the action, then its own edit, captain and pause worked. The response contained only the scoped receipt. |
| Headless Holland–Eire | Both side assignments exercised setup and fresh tactic and marking readbacks. Each tried wrong-side, stale, duplicate and out-of-phase commands. The native taker receipts passed from `pending` to `applied`. |
| Headless keeper and dismissal | The keeper offer was pending until the native bench opened, then the exchange applied. A target advertised pre-match was removed by a dismissal and refused in the next marking attempt. |
| Headless extra time and shootout | Both fixtures reached extra time and penalties. The managed and opposing order receipts settled from native readbacks. The two terminal views showed 0–0 with 5–4 and 3–2 shootout scores, respectively. |

[Browser receipt](browser-contract.json) · [Headless receipt](headless-contract.json)

## Reproduce

Use Goal2 `1d5659d741b27361e25ab1a5f2f3520c03738c8d`, PyPy 3.11, Chromium
and Playwright. The test data is the authorized local `GOAL.DAT` and, for
the headless scenarios, the local E006-r0001 image already pinned by Lab
#15. The headless command checks both input hashes,
then checks they stay unchanged after play. It normalizes the per-session
identifier in the receipt. [Input provenance](../issue-15/README.md)

The Goal2 branch was published through the GitHub connector after the Git
credential expired. Its tree `c7b966e37958cae6b228b89ace925ac81a24b581`
matches local validation commit `77de43285ef033b42b16c565b56e869268ed639a`
byte for byte. Hosted checks run on the published revision. The headless
fixture path uses the approved archaeology choices at
`e12df9955704d8f275900fb979b7a655a6cc41b8`. The loopback browser uses the
approved #765 pin from Lab #2. [Goal2 CI](https://github.com/diegoami/goal2/pull/1298/checks)

```sh
"$GOAL2_ENGINE_PYTHON" -B evidence/issue-3/replay.py \
  --goal2 "$GOAL2_SRC" --archaeology "$GOAL2_ARCHAEOLOGY" \
  --dat "$GOAL2_DATA" --case-image "$GOAL2_CASE_IMAGE" > headless-contract.json
```

Generate or reuse the retained Holland–Eire career from Lab #2. In the Goal2
checkout, build a `full_pitch` loopback proof and a stock browser build. Serve
them on ports 3035 and 3036 using the same authorized `GOAL.DAT`. The browser
script runs both routes, checks the source save hash, and tests a real refresh
followed by reopening the saved career. [Generate the retained career and build the browser](../issue-2/PROOF.md)

```sh
cd "$GOAL2_SRC"
python tools/build_web.py build --opponent-arm full_pitch --archaeology "$GOAL2_ARCHAEOLOGY" --out "$PROOF_BUILD"
python tools/build_web.py build --out "$STOCK_BUILD"
python tools/build_web.py serve --out "$PROOF_BUILD" --port 3035 --goal-dat "$GOAL2_DATA" &
python tools/build_web.py serve --out "$STOCK_BUILD" --port 3036 --goal-dat "$GOAL2_DATA" &
cd "$GOAL2_LAB"
node evidence/issue-3/browser.cjs http://127.0.0.1:3035/ http://127.0.0.1:3036/ \
  "$GOAL2_SAVE" > browser-contract.json
python3 evidence/issue-3/check_schema.py headless-contract.json browser-contract.json
```
