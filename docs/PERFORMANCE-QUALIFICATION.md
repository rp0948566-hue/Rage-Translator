# Local deterministic performance gate (0.2.8)

This measures authenticated loopback HTTP round-trip duration for synthetic
drafts with distinct numeric values. It uses exactly 100 single-client samples,
300 with eight concurrent workers, and 500 with sixteen concurrent workers.
Ten explicit warmup correctness checks are excluded from timed samples but
must pass. All 900 timed requests must return the exact expected text and no
clarification, with zero errors, timeouts, or busy results. Nearest-rank p95 and
p99 are checked before rounding. Provisional p95 limits: 25/25/75 milliseconds;
p99 limits: 150/150/250 milliseconds. Thresholds were defined before measuring
the baseline and are not claims or SLAs.

The original v0.1 preview was actually tested in the development environment:
all 900 requests returned expected output; single-client p95 was 4.044 ms,
eight-client p95 30.193 ms (failed the 25 ms target), sixteen-client p95 63.064 ms.
The report docs/baseline-performance.json records details and binary SHA-256.
These are not new candidate, target laptop, voice, AI, GPU, UI debounce, queue
wait or semantic measurements. Legacy runs are never allowed to pass the gate.
No actual user prompts, credentials, hostnames or usernames are in the report.
Reports are local and atomically written; no upload or background telemetry.

Both Linux and Windows native build workflows now require this performance gate.
Five test-first checks of percentile math, failed/partial samples, tail latency
and exact candidate gating passed. Fresh native testing remains blocked.

An additional fresh-candidate-only session benchmark is required: eight independent
editor sessions, 30 sequential revisions each (240 timed session drafts), valid
session creation/close, exact source constraint preservation, zero errors, and
provisional p95/p99 limits of 75/250 ms. It covers the actual protected-editor API
rather than only the stateless draft path. Legacy releases cannot satisfy this
requirement. No candidate session result is claimed until native compilation.
