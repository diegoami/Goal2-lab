# Headless debug match mode for Goal2 and One-Nil

**Status.** Specification for later implementation. The experiment runner can manage either team in one live headless match. A scenario can force an opponent to use a given tactic, let the native AI run, or assign a script to each team. The first use is to compare a deliberate tactical change with holding from the same match start. [Goal2 browser proof](https://github.com/diegoami/Goal2-lab/issues/2) · [One-Nil debug work item](https://github.com/diegoami/Onenil-lab/issues/17)

## What the experiment can control

| Capability | First slice | Later, after the engine adapter verifies legality |
| --- | --- | --- |
| Controller assignment | Resolve both fixture slots to actual team IDs. Assign either side to native control or let an experiment issue one scoped intervention for that side. The other side keeps its assigned controller and prompts. | Script one side against native AI, run scripts on both sides, and swap assignments on the same fixtures. Decide up front what each script owns and how unattended mandatory prompts resolve. |
| Management actions | `hold` and one explicit desired-value tactic for Goal2 at retained pre-kickoff. For One-Nil, first prove one legal halftime exchange on the previously uncontrollable side. | Advertise supported XI, position/role, formation, team and individual instructions, marking, substitutions, and taker choices per engine and phase. Derive lineups, available reserves, budgets, injuries, dismissals and timing from the active fixture. |
| Tactic lifetime | Apply once while held. Read the setting before resume and again at the first trustworthy stop or sample. Log a later native AI change or engine reset when observed. | Allow a declared fixed-opponent tactic for a controlled experiment. Define which engine checkpoints can reapply it and which native writes may take precedence. Log each reapplication and any impact on native behavior. Treat this as a distinct experiment profile. |
| Experiment controls | Run one live watched simulation without rendering. Pin the fixture, rules, starting clock, backend and random inputs in the harness. Run hold and treatment from independent copies of that start. | Batch from a manifest and report paired outcomes. Use a verified paused checkpoint if the adapter supports it, or replay the recorded commands from the start and confirm the prefix. Synthetic starting conditions can be added as fixture variants with source and schema checks. |

“Cheating” grants control of a side that ordinary play reserves for the computer. Every intervention goes through an explicit engine adapter and preserves match rules, kickoff and final-result ownership. Scores, clock, draws during play, stamina, injuries and result publication remain engine-owned. The first slice allows one named action on one eligible side at one real stop.

## Runner contract

1. Start a disposable match with an explicit, per-run `headless_debug` capability. The local harness holds the authority. Ordinary browser, desktop and arena starts use their existing paths. Keep original game data and private saves out of version control. Debug runs use a fresh output directory and disposable copies of existing match inputs.
2. At an eligible real engine stop, return a view with the run and fixture identity, engine phase, decision ID, revision, slot-to-team mapping, current controller and supported action constraints. A command specifies those identities, an action ID and one desired value or concrete exchange. `hold` is explicit. A valid action consumes its revision once. The same action ID and payload can return the original receipt. Reusing the ID with a different payload is rejected.
3. Validate before mutating or advancing. Absent authority, a wrong team or phase, a stale revision, a contradictory duplicate, and an illegal input leave the state, score, clock, RNG position and other side untouched. An accepted edit returns a fresh authoritative readback and next revision. Record the intended and effective values independently. Resume the same live match only when the harness explicitly advances that stop. If apply or readback fails unexpectedly, flag that trial as failed and preserve the original input for replay.
4. Log the debug flag, engine/build/backend, fixtures and rules, controller assignments, starting inputs, decision sequence, action or hold, applied/refused/expired result, both sides' relevant readbacks, prefix digest, and official final result. Record the earliest effective time after resume and any native overwrite. Where an engine exposes a derived effect such as a match-local role, a pitch occupant or a consumed substitution, record that too. Keep rejected cases and incomplete runs in the denominator.

Example manifest for the first Goal2 comparison. Field names are illustrative; the adapter owns action and phase names.

```yaml
mode: headless_debug
fixture: issue-2-friendly
controllers:
  home: native
  away: native_with_scripted_intervention
at: retained_pre_match
arms:
  hold: { action: hold }
  treatment: { side: away, action: set_team_tactic, tactic: defence_system, value: full_pitch }
```

The manifest is runner input. Strategy code receives the same side-scoped, visible information expected in ordinary competition. Evaluator-only state, random inputs and alternate-run results stay in the harness. Debug-labelled runs are controlled experiments or diagnostics. Normal difficulty and browser release evidence use the standard policy and its authorized side through the production adapter.

## Where each engine starts

### Goal2

At `e609445b`, the sealed match builds its retained `PreMatchPlan` for its one managed side. The desktop opponent tactics pane is read-only. The browser has one managed side and the stock worker has no opponent-side edit. The known fixture is Holland–Eire, with the player on Holland. Use one explicit element-5 defence-system change for Eire from **half pitch** to **full pitch**. Read the value on both teams while held, keep Holland's lineup, setting and captain choice untouched, and verify the opponent's effective setting after kickoff. Locate any CPU setup that reloads that setting. [Retained match edit](https://github.com/diegoami/goal2-archaeology/blob/2dac08a4992e77663b412a923a4698a4ca2ffcd4/runtime/original_match/match.py#L1125-L1140) · [Issue #2 fixture and receipts](https://github.com/diegoami/Goal2-lab/tree/main/evidence/issue-2)

Goal2-archaeology owns the opt-in engine operation on the held match. Goal2 owns deliberate adoption, the native runner/worker adapter, and any later separately authorized live demo action. Verify Python/PyPy behavior first. Goal2rust owns parity or attestation work if the Rust/Wasm match path uses the new capability. [Engine work item](https://github.com/diegoami/goal2-archaeology/issues/765) · [Goal2 WASM provenance](https://github.com/diegoami/goal2/blob/e609445b25594a0ee3fb03939be3861c47ba9d2f/goal2/webapp/engine/rust.json)

### One-Nil

At `6a58d86`, One-Nil has a retained Rust interval with a live browser exchange for the assigned Blackburn side. The merged localhost receipt shows Gale replacing Pearce before the first resumed frame, while the host rejects another club and stale revisions. Start from that bundled original-rules Blackburn–PSG fixture as the baseline. Use an authorized equivalent fixture if the other bench needs an eligible pair. Demonstrate a side-addressed exchange on either side, with the first-half prefix unchanged. Verify outgoing/incoming IDs, the next-frame occupant, the chosen side's allowance, and no re-entry. Confirm both assignments and exercise original and expanded profiles on paths that apply those rules. Expose side-specific tactics or role edits where the native engine supports them. [Live interval host](https://github.com/diegoami/onenil/blob/6a58d86cebb377b33b3fc228a49788772b8aec19/tools/play_live_watched.py#L116-L169) · [Merged browser receipt](https://github.com/diegoami/Onenil-lab/blob/961b82a00714e6e6314202cbba7fd0b4bfa34bd8/evidence/issue-2/LIVE-WEB.md)

One-Nil owns the Rust season/engine adapter. Its watched-season path also has key and observer hooks around the real halftime team screen. Onenil-lab owns the paired scenario, shared command shape and evidence. Use the live watched path without a renderer. The quick-result/headless week and precomputed watched web viewer are separate paths. The managed-side browser proof already passed in its localhost fixture. [Season key hooks](https://github.com/diegoami/onenil/blob/6a58d86cebb377b33b3fc228a49788772b8aec19/season/src/lib.rs#L418-L495) · [Halftime team screen](https://github.com/diegoami/onenil/blob/6a58d86cebb377b33b3fc228a49788772b8aec19/season/src/week/fulltime.rs#L43-L102)

## Done when

- A single stock fixture with debug disabled matches its baseline trace and official result. Enabling debug with all holds makes no difference to match behavior. The debug interface is unavailable through ordinary play.
- Hold and treatment reach the same retained decision from the same prefix. The intended side changes once, the other side's setting and pending inputs are unchanged, and the next relevant live observation reflects the accepted edit. Repeat with the side assignment reversed. A different score is unnecessary.
- Stale, duplicate, wrong-side, wrong-phase, unsupported and illegal commands are observable and atomic. The valid subsequent command and resume still work. A debug run leaves the normal saved career untouched.
- Publish the scenario manifest, exact commands and source revisions, paired trace/readbacks, outcome and any unsupported phases. A headless receipt is the engine milestone. Goal2-lab #2 retains its separate browser acceptance test, and One-Nil's existing browser receipt keeps its managed-side fixture scope.
