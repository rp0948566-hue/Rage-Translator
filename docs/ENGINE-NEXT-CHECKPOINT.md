# Engine milestone: dependency recovery and cancellation
Toolchain recovery was attempted through the configured signed Debian apt source and the environment-provided CA bundle; TLS verification remained enabled. The mirror responded HTTP 503 for all indexes. No unsafe network workaround and no unverified compiler download was attempted. The current preflight reports only rustc/cargo missing among mandatory build dependencies; Blood/GPU and actual Chromium remain unverified.
New source:
- offline toolchain doctor with version checks and explicit Ubuntu install script; default invocation is read-only. Five red/green unit checks passed.
- revision-bound AI jobs: canonical source from server state; references excluded from inference; one pending lease; invalidate, close and expiry cancel; result must match current revision/lease; server rejects old stateless polish route; session mutex not held during inference.
- worker cancellation polls at 15 ms and kills/reaps the direct child; no claim of a persistent model server.
- shell, Python and JS syntax checks passed; seven signed pack tests, six audio-worklet cases, four trainer evaluator checks, five preflight checks passed in the current environment.
- Rust unit tests for cancellation and integration tests for stale/ambiguous polish written but not executed; toolchain recovery is still blocked. A compiler and target device with GPU are external prerequisites. No 100% launch rating.
The final design remains the user's responsibility; no CSS, layout or color was changed in this milestone.
