# Release gates (development preview; fail-closed)
| Gate | Latest evidence | Status |
|---|---|---|
| Original archive integrity | SHA256SUMS checked | v0.1 only: pass |
| Deterministic draft request load | 500/500, 8 clients; excludes model and speech | v0.1 only: pass |
| 26 content checks | 22/26 passed; RT03, RT10, RT20, RT23 failed | v0.1: fail |
| Worklet sequence, sample rate, gap | Node synthetic inputs 8k, 16k, 44.1k, 48k, 96k | v0.2: 6 cases passed |
| Rust compile/unit/black-box tests | Cargo absent in workspace | blocked |
| Candidate content gate | Test source written; not run against candidate binary | unverified |
| Final checked local prompt p95 2.5 s | No model measurements in current candidate | unverified |
| True ASR partial p95 350 ms | Batch ASR is not streaming | missing |
| Independent semantic review | Strict protected clauses are heuristic | missing |
| OS integrations | Linux browser only; native Windows/macOS not qualified | missing |
| Privacy, native capture, audit, update signing | Additional tests and external review required | unverified |
| Blood reference | Source from v0.1 retained; not recompiled here | unverified |
Production release requires all mandatory criteria on named hardware and platform. Safe manual clipboard is not OS automation. Never auto-submit. Do not call every deterministic pass a semantic quality pass.
