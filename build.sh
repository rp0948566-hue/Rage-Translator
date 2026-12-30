#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
command -v cargo >/dev/null || { echo 'Rust and Cargo required. No new executable has been installed.' >&2;exit 1; }
command -v python3 >/dev/null || { echo 'Python3 required for release checks.' >&2;exit 1; }
command -v node >/dev/null || { echo 'Node required for frontend verification.' >&2;exit 1; }
command -v openssl >/dev/null || { echo 'OpenSSL required for signed pack checks.' >&2;exit 1; }
python3 release/preflight.py
python3 tests/test_coach_training.py
cargo test --offline
cargo build --release --offline
stage=$(mktemp -d "$PWD/.build-verify.XXXXXX")
trap 'rm -rf -- "$stage"' EXIT
mkdir -p "$stage/bin"
# Stage a fresh main executable and immutable local model/helper assets only.
install -m 0755 "${CARGO_TARGET_DIR:-target}/release/rage-translator" "$stage/bin/rage-translator"
cp -al models "$stage/models"
cp -a bin/llama-cli bin/whisper-cli bin/rage-blood-guard bin/rage-asr "$stage/bin/"
cp -a tests trainer release ui run.sh "$stage/"
(
 cd "$stage"
 python3 tests/smoke.py
 python3 tests/transport_qualification.py
 python3 tests/performance_qualification.py
 python3 tests/session_integration.py
 python3 tests/blood_runtime.py
 python3 tests/cli_adapter.py
 python3 tests/installer_linux.py
 python3 tests/installer_signed.py
 python3 tests/voice_stream_qualification.py
 python3 tests/neural_vad.py --report "$stage/vad-report.json"
 python3 tests/model_integrity.py
 python3 tests/quality.py
 python3 tests/intent_keywords.py --report "$stage/intent-keywords.json"
 python3 tests/prompt_regressions.py --report "$stage/prompt-regressions.json"
 python3 tests/prompt_regressions.py --suite trainer/qualification/prompt_multilingual_v034.json --report "$stage/prompt-multilingual.json"
 python3 tests/test_pack.py
 python3 tests/test_preflight.py
 python3 trainer/evaluate.py --self-test
 node --check ui/app.js
 node tests/audio_worklet.js
)
# Only promote after all the preceding tests succeed.
install -m 0755 "$stage/bin/rage-translator" bin/rage-translator.new
mv -f bin/rage-translator.new bin/rage-translator
echo "Local mandatory checks passed; production qualification remains separate."
