# Rage Translator · Ubuntu preview 0.1

A single-user, local prompt editor. Tested in a Linux x86-64 workspace with headless Chromium. Built for modern Ubuntu 24.04+ x86-64 (glibc 2.39, libstdc++ with GLIBCXX_3.4.32, AVX2/FMA/F16C CPU). Use a current Chrome or Chromium browser. No account, server installation, CUDA or API key needed.

## Start

Extract the whole archive into a writable folder. In Rage-Translator run:

    bash run.sh

Keep the terminal open. If the browser does not launch, open the printed 127.0.0.1 URL in Chrome. Ctrl+C in the terminal stops the server. The port changes each launch. Closing a tab does not stop the server. Copy anything worth keeping before reloading or quitting.

For optional AI rewrites run the following once from this folder, before launching. You need curl, internet access and about 1.12 GB of free space. The download contacts Hugging Face and is checked against a pinned SHA-256 digest. If it fails, normal text and speech still work.

    bash enable-ai.sh

If already running, copy your work and reload after the download. Delete models/qwen.gguf with the app stopped to remove the optional model.

## Try it

1. Select Hinglish correction. Check how the draft handles a revised jump duration and the two restrictions. Try your own words, including numbers and names.
2. Choose a format. Plain skips wrappers. Cursor, Claude Code and Codex use labelled coding templates. These are manual copy destinations. Paste text into Add reference for context. The reference is appended separately and excluded from AI rewriting. Hidden reference text remains included until emptied. Check pasted material before giving it to another agent.
3. Record on demand. Allow microphone access. Auto, English and Hindi select Whisper decoding modes. The browser requests echo cancellation, automatic gain and noise suppression. These depend on the device. Partial transcripts may change every few seconds. Stop after one thought, up to 25 seconds. Discard restores the earlier input. Correct transcript errors before continuing.
4. Answer a clarification if needed. Use Edit draft to take manual control. Resume live replaces manual edits after confirmation. AI polish rewrites the live request only, up to 1,800 characters. Compare the proposed rewrite against the original. After accepting, you can edit it. Review & copy requires a second explicit action. If clipboard access fails, use Ctrl+C on the selected text.

## What runs

The browser serves as the interface for a Rust executable listening only on loopback. Browser input goes to the local server. No app telemetry, content history, automated submission or third-party inference requests. Browser extensions, OS clipboard history, dictation services, other local processes and downstream apps are outside this boundary. Avoid secrets. This development server is for a trusted laptop, never expose it through a proxy or network tunnel.

Text changes wait 65 ms after the latest input. The displayed latency counts local draft round-trip and decoding after that wait. Speech and AI take longer. The UI ignores superseded responses. CPU workers can continue until completion or timeout. Up to 24 open requests, one speech job and one polish job at once. Busy requests can fail. No shared cloud capacity or continuous listening.

Rules cover selected filler, simple corrections, terms, ambiguities and a small set of Hinglish phrases. Some literal input bypasses cleanup. This is not a general translation engine. The optional local model can misunderstand requests, miss context or truncate long output. Checks on tokens, numbers and condition words are conservative heuristics. They can block good rewrites and let mistakes through. Keep the original handy. Test cases in tests/acceptance.json include future product requirements and are not a pass report.

## Build and verify

Rust app and embedded HTML/CSS/JS are included. Run from this folder with a current stable Rust toolchain:

    cargo test --offline
    cargo build --release --offline
    cp target/release/rage-translator bin/
    python3 tests/smoke.py

The Python smoke test starts a private temporary server, checks denial of a bad token and verifies 500 short drafts across eight clients. No model work is included. The guard reference tests in tests/guard.rs and blood/model are separate from live UI logic. To reproduce the Blood state tests with anomalyco/blood 0.0.25:

    (cd blood/model && blood check && blood lint && BLOOD_NO_VERDICT_CACHE=1 blood test)

## Components

- https://github.com/ggml-org/whisper.cpp/tree/v1.7.6 supplies whisper-cli. Multilingual tiny weights from https://huggingface.co/ggerganov/whisper.cpp (OpenAI Whisper). 
- https://github.com/ggml-org/llama.cpp/tree/b5046 supplies llama-cli. Optional model from https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF, Q4_K_M. Review model terms before redistribution.
- To rebuild each CPU helper, obtain its tagged source above. From its own source root configure with cmake -S . -B build -DBUILD_SHARED_LIBS=OFF -DGGML_NATIVE=OFF -DGGML_OPENMP=OFF -DCMAKE_BUILD_TYPE=Release. Then use cmake --build build --target whisper-cli or the llama-cli target as applicable. Copy the matching build/bin executable to this app's bin folder.
- DM Sans and Space Grotesk bundled locally. Third-party license files in licenses/. Verify packaged file integrity with sha256sum -c SHA256SUMS. These checksums detect accidental damage and are not a publisher signature.

This preview has no signed installer, global shortcut, in-place text replacement, app-specific permissions, GPU acceleration, automatic updates or macOS/Windows binaries. Review dependencies, model licensing and security before public distribution.
