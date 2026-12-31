# Headless debug implementation prompts

Copy one block into a new session. Work through each game's four sessions in order. Goal2 and One-Nil can proceed independently. These prompts are for later implementation. [Full specification](HEADLESS-DEBUG.md) · [Goal2 tracker](https://github.com/diegoami/Goal2-lab/issues/13) · [One-Nil tracker](https://github.com/diegoami/Onenil-lab/issues/19)

## Goal2 1 · Retained engine proof

```text
Implement only diegoami/goal2-archaeology#765. Read the shared specification
and the recorded Goal2 Lab #2 fixture and desktop/browser evidence.
https://github.com/diegoami/Goal2-lab/blob/main/HEADLESS-DEBUG.md
https://github.com/diegoami/Goal2-lab/tree/main/evidence/issue-2

Add an explicit headless debug action for one opposing-side tactic at the
retained pre-kickoff stop. Start with Holland–Eire. Compare hold with setting
Eire's element-5 defence profile from half pitch to full pitch. Verify an
identical prefix, one application, fresh engine readback, and effective value
after kickoff. Preserve Holland's lineup, setting, captain choice, and pending
controls. Reverse the target side assignment on an eligible fixture. Identify
any native CPU setup that reloads the setting.

Verify stock and debug-hold parity. Exercise unauthorized, stale, duplicate,
wrong-phase and illegal inputs with unchanged held state. Publish exact
commands, engine pins, safe fixture provenance and paired receipts in #765.
Link the result from Goal2 Lab #2. Finish when the engine proof passes or its
specific blocker is evidenced. Stop before two-team setup and browser wiring.
```

## Goal2 2 · Two-sided setup

```text
Implement only https://github.com/diegoami/Goal2-lab/issues/14 after the engine proof in
https://github.com/diegoami/goal2-archaeology/issues/765 is complete.
Read https://github.com/diegoami/Goal2-lab/blob/main/HEADLESS-DEBUG.md.

Reuse the retained Goal2 match and make both fixture countries addressable in
the headless setup. Support native/native, script/native, native/script and
script/script through kickoff. Expose eligible XI and bench, positions and
formation, team and individual instructions and marking through verified Goal2
operations. Derive availability and pool/registration permissions from the
active fixture. Validate actual setup and report unsupported combinations.

For both assignments compare hold with one legal XI, role or tactics variant.
Read both sides before and after kickoff and prove the other side's setup and
prompts survive. Check invalid XI and wrong-side input before consumption.
Goal2-archaeology owns engine changes; Goal2 owns deliberate adoption and the
native adapter; Goal2-lab owns the evidence. Use Python/PyPy first and label
backend coverage. Publish a capability matrix, source pins, exact commands and
paired setup traces. Stop before live management and browser changes.
```

## Goal2 3 · Live management through full time

```text
Implement only https://github.com/diegoami/Goal2-lab/issues/15 after the two-sided setup task is complete.
Read https://github.com/diegoami/Goal2-lab/blob/main/HEADLESS-DEBUG.md and the
setup capability matrix. Reuse the same native Goal2 watched-match adapter.

Give each side its own eligible tactical, role, marking and substitution
inputs at real engine stops. Handle pending offers, cancellation and expiry,
plus legal captain, set-piece and shootout choices where reached. Exercise
injury, dismissal and keeper cover, and test the original and owner rules on
paths that apply them. Include halftime, eligible extra time, remaining
allowance and no re-entry. Demonstrate both scripted sides reaching the
official result on supported fixtures.

Compare once-only edits with a declared fixed-opponent instruction that
reapplies only at eligible stops. Record effective reads and CPU overwrites.
Show invalid, stale and duplicate commands leave pending input intact, then
resume via a valid action. Test timeouts and report broken or unavailable
phases with their owning issue. Publish the exact commands, rule/backend
matrix and traces through the official result. Stop before batch experiments.
```

## Goal2 4 · Scenario replay and paired batches

```text
Implement only https://github.com/diegoami/Goal2-lab/issues/16 after the live management task is complete.
Read https://github.com/diegoami/Goal2-lab/blob/main/HEADLESS-DEBUG.md.
Reuse the same fixture, event and engine adapter infrastructure used by the
ordinary runner where available.

Deliver local manifest-driven commands for single-scenario runs and batches.
Reproduce a same-action trace through the official result. Fork hold and
change at a verified checkpoint, or replay to the same decision and prefix.
Provide reproducible late-lead, keeper-injury and dismissal scenarios using
pinned reachable paths or explicitly validated synthetic fixtures.

Run a small hold/personnel/tactic/both experiment across at least two fixture
starts and reversed controller assignments. Log effective actions, any
post-action random divergence, outcomes and refusal, timeout and
noncompletion counts. Report paired uncertainty and unsupported arms. Verify
policy isolation, stock/debug-hold parity and untouched source saves. Publish
the CLI commands, manifests, normalized receipts and a capability matrix.
Stop after this headless debug acceptance. Browser calibration is separate.
```

## One-Nil 1 · Retained engine proof

```text
Implement the first One-Nil debug milestone in diegoami/onenil#632 and
diegoami/Onenil-lab#17. Read the shared specification, the already-merged
headless runner and the managed-side Blackburn–PSG receipt.
https://github.com/diegoami/Goal2-lab/blob/main/HEADLESS-DEBUG.md
https://github.com/diegoami/Onenil-lab/blob/main/headless/README.md
https://github.com/diegoami/Onenil-lab/blob/main/evidence/issue-2/LIVE-WEB.md

Reuse the merged headless runner's four managed-side smoke cases and add a
side-addressed opt-in debug exchange for the other club through the isolated
Rust watched-season entry. Use an admitted equivalent fixture if the opposing
bench needs an eligible pair. Supply a self-contained expanded-rule fixture.
Compare hold and one legal exchange from identical starts.
Verify the same first-half prefix, effective XI at the retained stop, the
first resumed frame, and the edited side's remaining allowance. Reverse the
assignments. Check the rules profile each fixture actually applies.

Verify stock/debug-hold parity, no re-entry, and atomic refusals for stale,
duplicate, unauthorized and illegal commands. Publish source pins, fixture
provenance, exact commands and matched receipts in #17. Stop after the
headless halftime proof, before two-sided setup or web work.
```

## One-Nil 2 · Two-sided setup

```text
Implement only https://github.com/diegoami/Onenil-lab/issues/20 after the retained halftime proof in
https://github.com/diegoami/Onenil-lab/issues/17 is complete.
Read https://github.com/diegoami/Goal2-lab/blob/main/HEADLESS-DEBUG.md.

Use the One-Nil watched match and native team-preparation path. Resolve club
IDs and fixture slots, assign each club native or scripted control independently,
and verify all four combinations through kickoff. Expose the game's actual
XI, bench, position/role, shape, instructions and marking choices where they
exist. Pin the source and build a capability matrix from real readbacks and
legality checks.

On identical starts, compare hold with a legal starter, role or setup change
on each side in turn. Verify both effective lineups and roles before kickoff
and on the resumed engine, and that wrong-side or illegal setup leaves the
pending state intact. Implement missing behavior in diegoami/onenil and keep
scenario receipts in Onenil-lab. Publish exact commands and pinned traces.
Stop before live management and browser changes.
```

## One-Nil 3 · Live management through full time

```text
Implement only https://github.com/diegoami/Onenil-lab/issues/21 after two-sided setup is complete.
Read https://github.com/diegoami/Goal2-lab/blob/main/HEADLESS-DEBUG.md and the
One-Nil setup capability matrix. Reuse the Rust watched-season/interval adapter.

Drive both assigned sides through a complete watched match to the native
result. Add rule-checked substitutions and available tactical or role inputs
at real stops. Answer required phase-specific prompts the selected route
exposes. Test original and expanded competitive/friendly profiles on active
routes, including exhausted or reduced bench, injury, dismissal, goalkeeper
cover, no re-entry, and independent remaining allowances.

Demonstrate effective lineup/role readbacks after resume. Compare one-shot and
fixed settings at eligible stops where supported. Test stale, duplicate,
wrong-side and illegal requests, timeout/worker loss and valid continuation.
Record native overwrites and any unsupported phases. Publish pinned commands,
coverage and official-result traces. Stop before batch experiments.
```

## One-Nil 4 · Scenario replay and paired batches

```text
Implement only https://github.com/diegoami/Onenil-lab/issues/22 after the live management task is complete.
Read https://github.com/diegoami/Goal2-lab/blob/main/HEADLESS-DEBUG.md.
Reuse the real Rust watched engine and extend the already-merged headless
runner and its fixture/trace infrastructure.

Deliver manifest-driven single-scenario and deterministic batch commands.
Reproduce a same-action trace through full time. Compare hold and treatment
from a verified checkpoint or replay to the exact decision and prefix.
Publish reproducible recipes for a late lead, injured keeper and dismissal
using rights-safe fixtures and valid starting states.

Run a paired pilot across at least two fixture starts and reversed controller
assignments. Where the engine supports it, compare hold, personnel only,
tactic or role only, and the combination. Report unsupported arms, effective
actions, post-action random divergence, official results and refusal, timeout
and noncompletion counts. Verify stock/debug-hold parity, source fixture
isolation and that policy code sees only its permitted projection. Publish
exact commands, manifests, traces and coverage. Stop after debug acceptance.
```
