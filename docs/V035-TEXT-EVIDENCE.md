# Rage Translator v0.3.5: text intelligence development checkpoint

## Baseline integrity
Restored v0.3.4 source ZIP from saved files; SHA-256 matched the previous
published digest c61c08cbc5d6901cde18f4faf4d7e068b975311b6492442f5bd3d85cae98dc7f.

## New changes
- Contextual concept rules: crash diagnosis, memory leak investigation, non-blocking I/O,
  target-speaker isolation, offline queue, race conditions, layout shifts, state restoration,
  environment parity, load testing, atomic writes; expanded idempotency aliases.
- Phrase boundary checks and common negative-imperative / quoted-literal filtering
  for advisory terms. No additional authority to edit, execute, delete, or deliver.
- Portable CLI now returns advisory terms and notes beside the explicitly unapproved draft.
- New keyword test is a mandatory stage in build.sh.

## Measured results on the actual local server
| Test | Baseline | After changes |
|---|---:|---:|
| New frozen synthetic keyword/constraint cases | 10/26 | 26/26 |
| Earlier fixed prompt regressions (two suites) | 73/73 prior checkpoint | 73/73 |
| Rust unit and guard tests | 47/47 prior checkpoint | 48/48 |
| Portable stdin adapter | 9/9 prior checkpoint | 12/12 |
| Earlier HTTP acceptance cases | — | 26/26 |
| Deterministic HTTP load gate | — | 1,140/1,140 |

| Mode | Requests | p95 local latency | Status |
|---|---:|---:|---|
| single | 100 | 0.801 ms | pass |
| parallel8 | 300 | 13.723 ms | pass |
| parallel16 | 500 | 32.715 ms | pass |
| session8 | 240 | 20.806 ms | pass |

The latency results are local HTTP draft processing, not inference or speech.

## Actual pretrained model smoke test
Qwen2.5 1.5B Instruct Q4_K_M with pinned model and helper:
- 2/3 rewrites returned (6.75 s and 5.26 s).
- 1/3 was rejected by the preservation guard (7.67 s).
- 3/3 canonical draft copies preserved.
- Model proposals had no delivery authority.

The optional checkpoint is not bundled; the test used the existing verified
local model. This smoke test was run before the last small CLI and negation
filter changes, which do not change the model backend or approval protocol.

## Limitations
All new cases are author-written synthetic tests, not blinded semantic
evaluation. Rules are bounded coverage and concepts remain suggestions, not
diagnoses. No automatic full generative rewrite or independently verified
comparison to Wispr Flow, new ASR/GPU/platform qualification, or production
release qualification was performed. The entire mandatory build script was
not rerun here; targeted Rust, prompt, CLI, HTTP and performance tests were.
