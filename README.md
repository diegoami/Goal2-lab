# Goal2 Lab

Planning and evaluation for a competent, enjoyable, beatable Goal2 opponent. The target is a real watched match in the Goal2 browser app, from human setup to the official result. The opponent gets legal control of its own side, uses information available in the same mode and plays at realistic decision opportunities.

[Development plan and release gates](PLAN.md) · [Headless debug specification](HEADLESS-DEBUG.md) · [Copy-ready debug session prompts](HEADLESS-DEBUG-SESSIONS.md) · [Tracking issue](https://github.com/diegoami/Goal2-lab/issues/1) · [Goal2 web app](https://goal2.diego-amicabile.workers.dev/)

## Implementation order

| Step | Issue | Depends on |
| --- | --- | --- |
| 1 | [#2 Prove one legal bot decision changes a live browser match](https://github.com/diegoami/Goal2-lab/issues/2) | Start here |
| 2 | [#3 Define the side-specific match view and legal action contract](https://github.com/diegoami/Goal2-lab/issues/3) | [#2](https://github.com/diegoami/Goal2-lab/issues/2) |
| 3 | [#4 Verify Goal2 substitution profiles and recovery](https://github.com/diegoami/Goal2-lab/issues/4) | [#3](https://github.com/diegoami/Goal2-lab/issues/3) |
| 4 | [#5 Build a deterministic headless runner and browser parity check](https://github.com/diegoami/Goal2-lab/issues/5) | [#3](https://github.com/diegoami/Goal2-lab/issues/3) |
| 5 | [#6 Benchmark scripted managers and audit native AI comparability](https://github.com/diegoami/Goal2-lab/issues/6) | [#5](https://github.com/diegoami/Goal2-lab/issues/5), [#4](https://github.com/diegoami/Goal2-lab/issues/4) |
| 6 | [#7 Put a scripted opponent in a complete browser match](https://github.com/diegoami/Goal2-lab/issues/7) | [#5](https://github.com/diegoami/Goal2-lab/issues/5), [#4](https://github.com/diegoami/Goal2-lab/issues/4) |
| 7 | [#8 Run bounded Goal2 tactical and adaptation experiments](https://github.com/diegoami/Goal2-lab/issues/8) | [#6](https://github.com/diegoami/Goal2-lab/issues/6) |
| 8 | [#9 Build the bounded Normal match policy](https://github.com/diegoami/Goal2-lab/issues/9) | [#7](https://github.com/diegoami/Goal2-lab/issues/7), [#8](https://github.com/diegoami/Goal2-lab/issues/8) |
| 9 | [#10 Calibrate Normal on held-out fixtures and human play](https://github.com/diegoami/Goal2-lab/issues/10) | [#9](https://github.com/diegoami/Goal2-lab/issues/9) |
| 10 | [#11 Verify the browser release and publish its evidence](https://github.com/diegoami/Goal2-lab/issues/11) | [#10](https://github.com/diegoami/Goal2-lab/issues/10) |
| Later | [#12 Scope optional national-team campaign research after the demo](https://github.com/diegoami/Goal2-lab/issues/12) | After [#11](https://github.com/diegoami/Goal2-lab/issues/11), outside the demo release gates |

The browser proof is tracked in #2 and the first playable browser milestone in #7. The side-specific watched match contract has its schema, phase matrix and redacted conformance receipts in the Lab #3 evidence. [Side-specific match contract](evidence/issue-3/README.md) The local debug runner supports two-sided setup, live management, replay and paired experiments on the verified Python routes. [Commands and manifests](headless/README.md) · [Headless debug tracker](https://github.com/diegoami/Goal2-lab/issues/13)

Keep original Goal2 files, private saves and raw private traces out of Git and its releases. Publish redistributable fixtures or verified fixture references, safe receipts, commands and reproducible summaries.

The Lab #4 receipt records the owner and original substitution profiles, the browser recovery sequence, and the extra-time edit gap. [Bench profiles and recovery](evidence/issue-4/README.md)

Lab #5 publishes the reproducible watched-policy runner and its PyPy, Chromium Rust/Wasm, and Chromium Python comparison. [Watched parity and reproduction](evidence/issue-5/README.md)
