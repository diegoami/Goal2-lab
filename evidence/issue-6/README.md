# Goal2 Lab #6 · Reference managers and native CPU comparability

Use `role-fit@1` as the primary reference for controlled Normal holdouts. It uses the same side-scoped match view and legal actions available to other scripted policies. Use `hold/default-xi@1` for the minimum management control and report watched native CPU separately as a secondary reference. This choice was fixed before pilot results in Lab commit `28e984b`. [Issue #6](https://github.com/diegoami/Goal2-lab/issues/6) · [Preregistration](PREREGISTRATION.md) · [Frozen source](../../headless/reference_managers.py) · [Scenario and clock pins](../../headless/reference-fixtures.json)

## Stock watched pilot

The two owner careers each reopen the same saved starting state for their hold and role-fit runs. The stock friendly is Holland–Eire on the fixture screen. The table follows engine slot order throughout. The rank bands come from the public ranking table keyed by engine country number. Slot 0 is country 8, rank 7 (top 8). Slot 1 is country 20, rank 14 (ranks 9–24).

| Owner assignment | Managed slot | Policy | Final score | Shots | On target | Substitutions | CPU tactic byte changes |
| --- | ---: | --- | --- | --- | --- | --- | ---: |
| A | 1 | Hold | 2–1 | 4–4 | 3–4 | 0–0 | 5 |
| A | 1 | Role-fit | 2–1 | 7–1 | 3–1 | 4–2 | 0 |
| B | 0 | Hold | 1–0 | 2–8 | 2–4 | 0–0 | 0 |
| B | 0 | Role-fit | 0–1 | 3–8 | 2–3 | 2–2 | 2 |

Four of four trials completed with zero refused actions, expired requests or noncompletions. All reached the scheduled late pause. Role-fit spent its two discretionary changes on distinct native decisions at the same halftime. Each changed XI was confirmed by the engine before play resumed. No discretionary late request was needed in these trials. The Italy IV regression tests exercise the late-request branch and reevaluate eligibility at the eventual offer. There were no injuries or dismissals in the stock pilot. The separately registered keeper trial exercises emergency cover. [Pilot receipt](pilot.json)

For managed goal difference, role-fit minus hold was 0 in A and −2 in B. For managed shot difference the changes were −6 and +1 respectively. This is one friendly with two side assignments and two adjacent rank bands. Reopening the exact archive controls each within-assignment comparison. Reversing ownership uses a separately generated career archive and changes the native opponent. The repeated executions matched the action and result fingerprints in all four pilot cells. The fixture and these scores do not estimate Normal balance or a general effect of role-fit.

## Authority and route audit

| Route | Information and actions | Observed behavior |
| --- | --- | --- |
| Managed watched side | The published view exposes the current stop, own XI, bench availability, role, energy and effective tactics when readable. It exposes opposing starters and role at team screens. Commands require the current side and decision. The bench advertises legal exchanges and the remaining allowance. Menus expose available team and player tactics, marking, and prompt choices. Both policies use default kickoff, continuation and choice handling except for their stated substitutions. | Both fixtures seeded both sides with the friendly allowance byte 255, displayed as unlimited. The manager spent zero under hold and two under role-fit. The runner records the actual offered action names, managed budget and confirmation at each decision. |
| Opposing watched CPU | The original engine runs the opposing side from in-engine state. There is no opposing `match_view` or player-authorized command entry for this stock fixture. It can change tactics or substitute during play without the managed controller's consent. The nominal allowance is shared. The set of reads behind individual native decisions is unverified. | A role-fit logged four automatic opposing changes and B role-fit logged two. The evaluator's read-only watch also captured five changes of the CPU team byte in A hold and two in B role-fit, including changes that reverted by full time. The policy never sees those audit fields. A byte change establishes an effective setting change, with no inference about the CPU's reasons or individual tactics. |
| National squad assistant | Career squad preparation runs its own engine transaction before the fixture and publishes the selected twenty and extra places. | On an untouched A copy, the assistant recruited five, filled both extra places and advanced the career revision once. Occupied places went from 20 to 22 and 13 displayed squad rows changed. This measures a pre-fixture roster edit. |
| R quick result | The owner starts a watched match and then asks the native match driver to finish in its R mode. | The pinned Lab #5 A hold quick result was 0–2 in engine order. The equivalent watched result was 2–1. Keep the two paces in separate groups. |
| Silent calendar result | Other unwatched fixtures can resolve as the stock season advances. The stock host shows their calendar result rows without presenting a managed match decision. | All four runs show the same eight silent results before the managed match. The pilot keeps those rows in `silent_calendar`, separate from the managed score, shot and action measures. |

Equal kickoff budgets and reversed slot assignments leave the information and authority asymmetry in place. A native benchmark measures a managed policy against the CPU in that particular fixture and route. The scripted primary makes both policy inputs and decision opportunities inspectable in a controlled benchmark. [Watched action boundary](https://github.com/diegoami/goal2/blob/004f1bd32e4ecc8886cccbc0158f383c1ef8a973/goal2/webapp/match_contract.py) · [Native budget rules](https://github.com/diegoami/goal2/blob/004f1bd32e4ecc8886cccbc0158f383c1ef8a973/goal2/engine/original_match/match.py#L239) · [Host squad assistant](https://github.com/diegoami/goal2/blob/004f1bd32e4ecc8886cccbc0158f383c1ef8a973/goal2/webapp/host.py#L365) · [Quick comparison](../issue-5/README.md)

## Regressions and limits

- Both runs use the same hold prefix to reach the registered keeper injury at 81 minutes, then invoke the assigned policy. Full role-fit from kickoff changed earlier play and did not reach that injury, so the shared prefix isolates keeper handling. Both accept the mandatory cover opportunity and exchange 121 for reserve keeper 132. The engine readback confirms the XI and allowance 5→4, and the match reaches its official result under the original friendly budget. [Fixture provenance](../issue-15/README.md)
- The bench tests require a currently advertised outgoing and incoming ID, break ties deterministically, debit only a confirmed exchange, and recompute after a stale or refused intent. Lab #4 supplies the engine regression for removed-player re-entry and the stock extra-time edit limitation. [Bench and extra-time evidence](../issue-4/README.md)
- The Wales regression uses the observed 3 vs. 13 energy cells and the mismatched roles. The reference holds on that candidate and can request an exact-role candidate if one appears. When the fresh bench removes that candidate, it holds again. The match in Italy IV and its separate cross-role experiment remain historical evidence. [Wales trace](https://github.com/diegoami/goal2-arena/blob/0b922f5c8e29b08a687ea1f828de55c871092d9c/docs/italy-iv/20.md)
- Italy IV's incomplete readback cases motivate counting applied decisions only after readback. The reference has no marking or tactical edit policy. The CPU byte watch is an evaluator check for the type of opposition change seen against Switzerland. [Belgium](https://github.com/diegoami/goal2-arena/blob/0b922f5c8e29b08a687ea1f828de55c871092d9c/docs/italy-iv/01.md) · [Luxembourg](https://github.com/diegoami/goal2-arena/blob/0b922f5c8e29b08a687ea1f828de55c871092d9c/docs/italy-iv/05.md) · [Switzerland](https://github.com/diegoami/goal2-arena/blob/0b922f5c8e29b08a687ea1f828de55c871092d9c/docs/italy-iv/02.md)

## Reproduction

Run from Goal2 Lab with local PyPy 3.11, Goal2 at `004f1bd32e4ecc8886cccbc0158f383c1ef8a973`, and the authorized data. `PILOT_DIR` is a local scratch directory and its `starts` subdirectory should be new. `GOAL2_CASE_IMAGE` points to the registered local E006-r0001 image.

```sh
mkdir -p "$PILOT_DIR"
"$GOAL2_ENGINE_PYTHON" -B headless/watched_host.py \
  --goal2 "$GOAL2_SRC" --dat "$GOAL2_DATA" prepare "$PILOT_DIR/starts"

for assignment in A B; do
  for policy in hold/default-xi@1 role-fit@1; do
    tag=$(printf '%s' "$policy" | tr / _)
    for repeat in 1 2; do
      "$GOAL2_ENGINE_PYTHON" -B headless/benchmark_references.py \
        --goal2 "$GOAL2_SRC" --dat "$GOAL2_DATA" \
        --save "$PILOT_DIR/starts/$assignment.g2game" \
        --assignment "$assignment" --profile "$policy" > "$PILOT_DIR/$assignment-$tag-$repeat.json"
    done
  done
done

"$GOAL2_ENGINE_PYTHON" -B headless/benchmark_references.py \
  --goal2 "$GOAL2_SRC" --dat "$GOAL2_DATA" --save "$PILOT_DIR/starts/A.g2game" \
  --assignment A --profile assistant > "$PILOT_DIR/assistant.json"

"$GOAL2_ENGINE_PYTHON" -B headless/verify_reference_keeper.py \
  --goal2 "$GOAL2_SRC" --dat "$GOAL2_DATA" --archaeology "$GOAL2_ARCHAEOLOGY" \
  --case-image "$GOAL2_CASE_IMAGE" > "$PILOT_DIR/keeper.json"

python3 -B headless/check_references.py --assemble "$PILOT_DIR" > "$PILOT_DIR/pilot.json"
python3 -B -m unittest discover -s headless -v
python3 -B headless/check_references.py evidence/issue-6/pilot.json
```

The runner uses disposable input copies and checks the original hashes after each run. Hosted CI validates the published receipt and exercises the pure policies without private game inputs. [Previous browser and PyPy parity](../issue-5/README.md)
