#!/bin/bash
set -eu
cd "$(dirname "$0")"
mkdir -p models
target=models/qwen.gguf
digest=6a1a2eb6d15622bf3c96857206351ba97e1af16c30d7a74ee38970e434e9407e
if test -e "$target"; then echo "$digest  $target" | sha256sum -c -; exit; fi
echo 'Downloading Qwen2.5 1.5B Instruct Q4_K_M (1.12 GB) for offline rewrites'
curl -fL --retry 2 --progress-bar 'https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF/resolve/main/qwen2.5-1.5b-instruct-q4_k_m.gguf' -o "$target.part"
echo "$digest  $target.part" | sha256sum -c -
mv "$target.part" "$target"
echo 'Ready. Reload the composer.'
