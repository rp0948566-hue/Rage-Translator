#!/usr/bin/env bash
# Explicit user-controlled model install. Pinned publisher commit and SHA-256.
set -euo pipefail
cd "$(dirname "$0")"
case "${1:-}" in
 base) name=ggml-base.bin; hash=60ed5bc3dd14eea856493d334349b405782ddcaf0028d4b5df4088345fba2efe;;
 small-q5_1) name=ggml-small-q5_1.bin; hash=ae85e4a935d7a567bd102fe55afc16bb595bdb618e11b2fc7591bc08120411bb;;
 *) echo "Usage: bash enable-asr.sh base|small-q5_1 (Linux development speech engines)"; exit 2;;
esac
mkdir -p models
stage=$(mktemp models/.asr.XXXXXX)
trap 'rm -f -- "$stage"' EXIT
curl --fail --location --silent --show-error --max-time 1800 "https://huggingface.co/ggerganov/whisper.cpp/resolve/5359861c739e955e79d9a303bcbc70fb988958b1/$name" -o "$stage"
printf '%s  %s\n' "$hash" "$stage" | sha256sum -c -
mv -f -- "$stage" "models/$name"
echo "Verified $name. Restart the local app. To choose a specific model, set RAGE_ASR_MODEL=base, small-q5_1, or tiny."
