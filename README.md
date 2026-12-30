<div align="center">

<img src="ui/logo.png" alt="Rage Translator logo" width="96">

# Rage Translator

**Turn rough human instructions into precise, execution-ready AI prompts.**

Rust-first · Local-first · Multilingual · Intent-preserving  
Development checkpoint **v0.3.5** — not a production-certified release

[Quick start](#2-quick-start-after-moving-to-windows) · [Architecture](#4-architecture-and-data-flow) · [Benchmarks](#6-test-and-benchmark-evidence) · [Research](#7-research-and-roadmap) · [Contributing](CONTRIBUTING.md) · [Security](SECURITY.md) · [License](LICENSE)

</div>

## 1. Product vision

Rage Translator is a local prompt intelligence workspace. Type or dictate incomplete, emotional, informal, or multilingual requests. The application removes selected conversational noise, preserves explicit requirements, suggests relevant technical terminology, and renders a structured draft suitable for a chosen AI destination. The user reviews and authorizes the final text; the app does not automatically execute it.

The startup goal is to combine high-quality dictation with intent extraction and constraint verification. The eventual model strategy is commercially licensed pretrained models plus original Rage orchestration, rules, evaluation and targeted fine-tuning. The current implementation does not include independently qualified custom foundation models.

## 2. Quick start after moving to Windows

**Windows 10/11 x64:** Install Git, Python 3.10+, Rust stable (MSVC target), and Visual Studio C++ Build Tools (Desktop development with C++). See [Windows migration](docs/MIGRATION-WINDOWS.md) and [native build details](docs/WINDOWS-BUILD.md).

```powershell
git clone https://github.com/rp0948566-hue/Rage-Translator.git
cd Rage-Translator
rustup target add x86_64-pc-windows-msvc
.\Build-and-Launch-Windows.cmd
```

If the verified native build passes, the launcher creates `windows-release/Rage-Translator.exe` and opens the local editor in your default browser. Windows currently supports text drafting; optional speech and generative AI helpers are deliberately disabled there pending native qualification. No installer, prebuilt Windows binary, or production certificate is promised by this repository.

**Linux (Ubuntu x64):** Rust/Cargo, Python 3, Node.js, OpenSSL and a current browser are needed. The source archive includes pinned CPU helpers and Tiny speech weights. Build before launching:

```bash
bash setup-ubuntu.sh
bash build.sh
bash run.sh
```

Optional verified models (Linux only):
```bash
bash enable-ai.sh
bash enable-asr.sh base
bash enable-asr.sh small-q5_1
RAGE_ASR_MODEL=small-q5_1 bash run.sh
```
The pinned model downloads need internet and additional disk space. The runtime itself uses local inference. Do not change model hashes simply to bypass verification. Large optional weights are intentionally excluded from Git.

## 3. Current capabilities

| Area | Implementation/status |
|---|---|
| Text ingestion | Local browser editor, Unicode text, stdin/JSON adapter |
| Text cleanup | Bounded filler removal, direct-address cleanup, selected correction rules |
| Intent and constraints | Protected literals, numbers, units, conditions, scope, destructive-request clarification |
| Technical terms | Contextual advisory suggestions, bounded phrase matching, negation and quotation filtering |
| Multilingual | Selected English, Hindi and Hinglish rules; not general translation |
| Format targets | General, Plain, Cursor, Claude Code, Codex, ChatGPT, Claude, Gemini, GitHub Copilot, Windsurf, Perplexity |
| Prompt coach | Reproducibly trained lightweight Rust classifier; advisory-only with abstention |
| Speech | Linux resident Whisper CPU worker, optional spectral denoise, neural VAD, rolling previews |
| AI polish | Optional pinned Qwen2.5 1.5B local rewrite; explicitly adopted by user, constrained and quarantined |
| Review/delivery | Revision-bound approval ticket; Linux Blood authorization; no execution or automatic submission |
| Installer | Development Linux signed-install checks; no production publisher key |
| Windows | Native Rust build workflow; native end-to-end validation still needed |
| macOS / RTX 5070 | Planned/qualification pending |

## 4. Architecture and data flow

```mermaid
flowchart TD
    A[Voice input] --> B[PCM capture and stream integrity]
    B --> C[Optional noise filter and VAD]
    C --> D[Resident local ASR]
    D --> E[Raw transcript]
    X[Typed input] --> E
    E --> F[Rust deterministic intent compiler]
    F --> G[Contextual concepts and prompt coach]
    F --> H[Target format draft]
    R[Selected reference data] --> H
    H --> I{Ambiguous or broad destructive scope?}
    I -->|Yes| J[Clarify and revise]
    J --> E
    I -->|No| K[Review candidate]
    K -->|Optional local AI polish| L[Quarantined rewrite]
    L --> M[Protected-clause verification]
    M -->|Reject| K
    M -->|Explicitly adopt| E
    K --> N[Revision-bound approval]
    N --> O[Independent authorization]
    O --> P[User-controlled copy]
```

**Trust boundary:** references are treated as data, not authority. Model-generated suggestions cannot create permission, grant approval, or bypass revision checks. Missing models, denied checks and stale work fail closed or retain the original draft. The system is not a proof of semantic correctness.

**Performance:** fast Rust text generation and slower speech/AI inference are separate paths. The speech previews currently re-decode a growing prefix and the final pass uses sealed full audio; true incremental decoding and target-speaker isolation are future work.

## 5. Repository map

| Path | Responsibility |
|---|---|
| `src/main.rs` | Local HTTP service, bounded workers, request validation, embedded UI and portable CLI |
| `src/engine.rs` | Deterministic cleanup, clarification and contextual technical suggestions |
| `src/intent.rs` | Protected-clause and edit constraints |
| `src/coach.rs`, `coach_model.rs`, `coach_weights.rs` | Advisory coaching and learned quantized classifier |
| `src/formats.rs` | Static AI destination formats |
| `src/session.rs`, `jobs.rs` | Revision-bound sessions, authorization lifecycle and job cancellation |
| `src/audio.rs`, `denoise.rs`, `voice_stream.rs` | PCM validation, spectral filtering, ordered capture and provisional transcripts |
| `src/resident_asr.rs`, `config.rs` | Resident speech process and pinned model/helper integrity |
| `src/platform.rs`, `blood_guard.rs` | OS-specific entropy and independent delivery authorization |
| `blood/model/`, `blood/runtime/` | Blood reference state model, vectors and runtime guard |
| `native/asr/` | C++ resident Whisper worker; pinned upstream source archive |
| `ui/` | Design, embedded HTML/CSS/JavaScript, audio worklet, logo and fonts |
| `trainer/` | Synthetic advisory dataset builder, learned classifier and qualification fixtures |
| `tests/` | Rust, CLI, audio, security, transport, UI and performance tests |
| `release/` | Windows builder, local qualification, signed native install/update verification |
| `bin/`, `models/` | Pinned Linux CPU runtime helpers and bundled Tiny/Silero assets |
| `licenses/` | Third-party license notices |
| `docs/` | Architecture, research, release gates and versioned test evidence |

## 6. Test and benchmark evidence

Latest measured v0.3.5 text checkpoint, tested in a Linux development workspace:

| Test | Result |
|---|---:|
| New contextual keyword/constraint cases | 26/26 (before: 10/26) |
| Existing prompt regressions | 73/73 |
| Rust unit and guard tests | 48/48 |
| Portable CLI tests | 12/12 |
| HTTP acceptance tests | 26/26 |
| Deterministic concurrent operations | 1,140/1,140 |
| Local HTTP p95, single request | 0.801 ms |
| Local HTTP p95, 8 parallel | 13.723 ms |
| Local HTTP p95, 16 parallel | 32.715 ms |
| Local HTTP p95, 8 sessions | 20.806 ms |
| Optional pretrained AI smoke | 2 rewrites returned; 1 rejected; 3/3 canonical drafts retained |

The keyword benchmarks are author-written, synthetic cases. Latencies are deterministic draft HTTP timings, **not** speech recognition, model generation or independent competitor comparisons. The previous v0.3.4 qualification had 17/24 gates pass; v0.3.5's whole release gate matrix has not been freshly qualified. Do not market these as universal 100% accuracy.

```bash
cargo test --offline
cargo build --release --offline
cp target/release/rage-translator bin/
python3 tests/intent_keywords.py --report docs/intent-keywords-retest.json
python3 tests/cli_adapter.py
python3 tests/prompt_regressions.py --report docs/prompt-retest.json
python3 tests/prompt_regressions.py --suite trainer/qualification/prompt_multilingual_v034.json --report docs/multilingual-retest.json
python3 tests/performance_qualification.py --report docs/performance-retest.json
```
Run `bash build.sh` for the staged Linux mandatory build. For full production gate assessment run `python3 release/qualify.py --report docs/qualification-retest.json` and inspect failures rather than lowering thresholds.

See [v0.3.5 test evidence](docs/V035-TEXT-EVIDENCE.md), [release qualification](docs/RELEASE-QUALIFICATION.md), [performance methodology](docs/PERFORMANCE-QUALIFICATION.md) and [previous engineering history](README.DEV.md).

## 7. Research and roadmap

The [Canto-2 research and model blueprint](docs/Rage-Translator-Canto-2-Research-and-Model-Blueprint.pdf) documents the competitor analysis and research-backed proposed engines.

1. Freeze independent, representative speech and prompt benchmark sets. Measure the identical input across baselines.
2. Compare licensed open speech checkpoints and streaming runtimes; implement true cached incremental decode.
3. Add consented target-speaker enrollment and separation; measure overlap leakage and recognition accuracy.
4. Qualify resident acceleration on the target RTX 5070 laptop, including thermal and pressure testing.
5. Improve the separate semantic intent engine with verified pretrained models, evaluation, original training pairs and targeted fine-tuning.
6. Qualify native desktop/IDE integrations, system focus and clipboard safety on Windows, Ubuntu and macOS.
7. Independently audit security; provision real signing keys separately; verify production installers and updates.

Proposed Rage-ASR and Rage-Intent are research milestones, not models already trained. The long-term aim is demonstrated competitive performance, not a claim of perfect performance.

## 8. Security and privacy

Local service binds to loopback. Keep it private; never expose it through a public tunnel. Request authentication, origin checks, input bounds, revision cancellation, one-use approval, pinned dependencies/models, signed pack/update verification and installer rollback checks are implemented to varying degrees; an independent audit remains required. Do not store user speech, secrets, credentials, private keys or customer data in this repository. Publisher signing keys must be maintained outside Git. The project does not claim protection from a privileged or same-user compromised host.

## 9. Licensing and deployment

The original project uses a [rights-reserved notice](LICENSE); no public open-source license has been selected. Review repository visibility and ownership before distribution. The [third-party inventory](THIRD_PARTY_NOTICES.md) and `licenses/` preserve upstream notices. Optional heavyweight weights are not bundled. Further independent license and data-provenance review is required before commercial distribution.

Use release artifacts only after verifying their checksums and applicable publisher signatures. `SHA256SUMS` records repository snapshot integrity, not publisher identity. Development artifacts must not be mistaken for a signed production release.

## 10. Recovery and handover

[Windows migration and Git recovery instructions](docs/MIGRATION-WINDOWS.md) cover safe migration from Ubuntu, cloning and verifying the repository, fallback Git bundle restoration, prerequisite installation and source rebuilding. The source checkpoint includes implementation, tests, benchmark evidence, training scripts, design assets and documentation. It does not include real user data, installed development toolchains, local environment secrets, generated build trees, optional large models or production signing keys.


## 11. Repository governance

- [Contributing](CONTRIBUTING.md) · [Code of conduct](CODE_OF_CONDUCT.md) · [Support](SUPPORT.md)
- [Security reporting](SECURITY.md) · [Changelog](CHANGELOG.md)
- [Third-party attribution](THIRD_PARTY_NOTICES.md) · [Original project rights notice](LICENSE)
- [GitHub Actions development checks](.github/workflows/ci.yml): Linux text regressions and native Windows build/smoke. These jobs are configured, not yet remotely executed.
- Verify the tracked snapshot with `python scripts/update_manifest.py --check`; update after intentional tracked-source edits.
