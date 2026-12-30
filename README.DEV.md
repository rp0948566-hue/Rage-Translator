# Rage Translator v0.2 development checkpoint
This overlay is source code, NOT a compiled or qualified release. It reconstructs key Rust session, protected-clause, transport and audio changes on the saved v0.1 Ubuntu preview. Use a fresh extraction of Rage-Translator-Ubuntu.zip, then overlay this archive's source paths into the Rage-Translator folder. **Do not run the existing v0.1 executable as a v0.2 build.** Run bash build.sh; only run bash run.sh after tests pass. No external downloads by the build itself.
The guard is conservative and not a semantic proof; the manual clipboard remains outside server enforcement. Browser batch speech remains non-streaming; the worklet rate conversion uses linear interpolation, not a production anti-aliasing filter. No independent security audit, GPU/Windows/macOS qualification, model-pack signature test, or production quality benchmark has passed. Rust compilation is unverified in the current environment because cargo is absent.

The full development source distribution keeps the verified v0.1 CPU helper binaries and Whisper Tiny weights, but **omits the old main executable** to prevent confusion. Build on Ubuntu with Rust/Cargo available, then run `bash build.sh` followed by `bash run.sh` if all mandatory local checks pass. Optional local AI requires an explicit model download via enable-ai.sh. See docs/RELEASE-GATES.md and docs/baseline-quality.json.

## v0.2.2 engine + Prompt Coach checkpoint
Complete source bundle with the coach source, offline signed-pack verifier, model hash checks, staged build promotion, test reports, and the replaceable #181818 theme. No stale main executable is bundled; this archive is not a compiled product. Use the Linux build procedure in this document. See docs/ENGINE-RELEASE-GATES.md. For a static theme check, install a compatible Chromium/Playwright locally and run tests/theme_preview.py. The release gate requires fresh Rust tests before promotion.

## Toolchain recovery and revision-bound AI
Run `bash setup-ubuntu.sh` for a read-only diagnosis on your Ubuntu laptop. If the build tools are missing, run `bash setup-ubuntu.sh --install` to explicitly request system package installation from your configured Ubuntu repositories; administrator approval may be required. Then run `bash build.sh`. The newer source includes revision-bound local inference cancellation, but current workspace compilation remains blocked by missing Rust/Cargo and package mirror HTTP 503. See docs/ENGINE-NEXT-CHECKPOINT.md.

## v0.2.4 independent release qualification
Run `python3 release/qualify.py --report docs/qualification.json` in the extracted source folder.
The runner never includes the previous v0.1 binary in its clean build, never promotes a candidate,
and records all unavailable production gates as blocked. See docs/RELEASE-QUALIFICATION.md.
The ZIP is a development source checkpoint, not a release candidate or installer.

## v0.2.5 Windows path
Windows x64 development build automation and portable platform services are
included. Follow docs/WINDOWS-BUILD.md and double-click Build-and-Launch-Windows.cmd
on the supported Windows host after prerequisites are installed. The source is
not a finished EXE. Windows voice and optional AI are disabled until qualified.

## v0.2.6 transport gate
The Linux and Windows builders now require a 25-case, bounded, local-only
transport qualification. The Windows builder promotes the exact tested snapshot.
Legacy transport evidence is in docs/baseline-transport.json; it failed 14 of 25
cases. The new source must be compiled before any native result can be claimed.

## v0.2.7 integrity and profiles
Eleven static prompt-format targets, pinned Linux model helper integrity and a
separate, verified Ed25519 update-staging engine are included. See
docs/SIGNED-UPDATE.md. Actual Rust and Windows runtime tests remain blocked.
No production signing key or native EXE has been generated.

## v0.2.8 latency qualification and verified launch
The native build paths now require a local 900-request correctness and latency
benchmark. See docs/PERFORMANCE-QUALIFICATION.md for measured legacy results
and provisional targets. Signed update tooling also supports an explicit
verified Windows-only launch action; it is not a production installer.

## v0.2.9 visual + real native development build
The prior entries are historical checkpoints. Rust and the cross-compiler are now installed, and both binaries were built. See docs/REDESIGN-BUILD.md for current results, limitations, and design provenance. The source-only ZIP excludes installed external design skill libraries and stale app executables; the separate native development package contains newly compiled binaries.

## v0.3.0 engine and qualification checkpoint
Prior sections are historical. Read docs/V030-EVIDENCE.md for results. The optional verified Base and Small models are downloadable through enable-asr.sh, not included in the source ZIP. The separate native development ZIP contains newly compiled Linux/Windows binaries and the Tiny speech model for Linux.

## v0.3.1 noise and streaming capture checkpoint
The Rust spectral noise filter is an explicit option. The browser now uploads ordered audio chunks to an authenticated local capture, offers provisional repeated-prefix previews, and decodes the sealed complete recording. It is not a resident neural streaming decoder. See docs/V031-EVIDENCE.md for benchmark scope.

## v0.3.2 resident speech and runtime authorization
Linux uses a pinned, private-pipe Whisper worker with resident weights and
isolated decode state per request. `RAGE_ASR_BACKEND=cli` explicitly selects the
pinned legacy CLI; no implicit fallback. Blood native authorization runs before
Linux copy delivery and fails closed on missing, changed or denied helper.
AI polish returns untrusted source suggestions with no authority to copy;
explicit source adoption preserves the reference boundary. The verified
optional Qwen model is downloadable but not bundled.
Portable candidate adapter: `printf "Fix the panel." | bin/rage-translator --draft-stdin "Claude Code"`
returns JSON marked unapproved. Linux development installer lives in
`release/install_linux.py` and requires the independently trusted archive SHA-256.
Optional, unqualified CUDA source configuration and hardware test are described
in native/asr/README.md and tests/gpu_target.py. No GPU or Windows native run
claim. See docs/V032-EVIDENCE.md.

## v0.3.4 engineering checkpoint
- Advisory trainer: original synthetic 864 training rows; 72 earlier holdout
  and 96 new frozen challenge rows. Reproducible quantized Rust weights and
  advisory-only abstention. Not a generative model or real-world evaluation.
- Prompt processor: new English/Hinglish/Hindi destructive-scope regression
  cases, safe negation and quoted literal handling. This remains a bounded
  ruleset, not a security boundary or general multilingual semantic model.
- Voice: HTTP 429 for engine contention; exact sealed audio is retained until
  retry, successful completion, cancellation or idle expiry. Final decode
  supersedes obsolete previews. No continuous incremental neural decoder.
- Signed Linux install path: see docs/SIGNED-NATIVE-INSTALL.md. Test keys are
  ephemeral; publisher signing and Windows/macOS production qualification
  are not complete.

## v0.3.5 text-intelligence development checkpoint
Restored the SHA-256-verified v0.3.4 source archive before editing.
Automatic contextual terminology now recognizes additional symptom patterns with
explicit advisory descriptions, ignores quoted text and common negative
imperatives, and provides suggestions in the portable CLI JSON as well as the
existing browser editor. It never invents a required fix or grants approval.
New frozen synthetic application tests are part of build.sh. See
docs/V035-TEXT-EVIDENCE.md. Full production qualification is not claimed.
