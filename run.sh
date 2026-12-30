#!/bin/bash
set -eu
cd "$(dirname "$0")"
chmod u+x bin/rage-translator bin/llama-cli bin/whisper-cli bin/rage-blood-guard bin/rage-asr
exec ./bin/rage-translator "$@"
