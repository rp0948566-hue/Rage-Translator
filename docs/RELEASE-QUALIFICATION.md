# Release qualification — engineering checkpoint 0.2.4

This is a source distribution, not a launch-ready application. The user's final design is unchanged.
The qualification program copies source to a temporary clean directory, excluding any old main binary,
build products and reports. Independent suites run even if the native toolchain is absent. Processes
run in separate Linux process groups with bounded timeouts and cleanup. Reports contain statuses,
elapsed times and SHA-256 fingerprints rather than prompt contents or credentials. A local report is
not a signed attestation. All unimplemented production validators are explicitly blocked.

## Target Ubuntu laptop
1. Extract into a fresh folder. Do not overlay or run any old binary.
2. In the folder run `bash setup-ubuntu.sh`. If reported missing, explicitly run
   `bash setup-ubuntu.sh --install` to install the build tools from your configured signed repositories.
3. Run `bash build.sh`. This only promotes a freshly built binary after the local mandatory tests.
4. Run `python3 release/qualify.py --report docs/qualification.json` for a clean independent release
   qualification. A nonzero exit is expected while production gates are unfinished. No result
   from the prior baseline or the synthetic evaluator self-test counts as actual candidate quality.
5. If build.sh passes, run `bash run.sh` to open the development preview. Do not claim production readiness.

## Evidence
Six qualification runner cases cover nonzero exits, missing commands, timeout cleanup,
incomplete/duplicate gate rejection, atomic reports and source changes, and stale binary rejection.
One trainer gate test asserts that zero, partial, old-version and fake-version results cannot pass.
The holdout runner now evaluates the actual fresh local draft endpoint; a partial score is a nonzero exit.
This holdout is eight original synthetic examples, not sufficient statistical or semantic validation.

## Remaining release blocks
Rust compiler availability and native tests; Blood compile/runtime; independent semantic evaluation;
streamed ASR, background noise separation and noise-hallucination checks; actual target RTX GPU
inference and latency/load validation; native platform adapters; signed production distribution,
independent audit and proven update/rollback; rights-cleared training corpus and actual model training.
No 100% score is reported. Release is deliberately fail-closed.

The source ZIP verifier checks complete SHA-256 manifest coverage, malformed paths, duplicate names,
symlinks, stale executable paths and size limits without extraction. Five regression cases passed.
This is an integrity check, not proof of authenticity; the production package gate stays blocked.
Compiler recovery retried using the configured signed package mirror; it again returned HTTP 503.
