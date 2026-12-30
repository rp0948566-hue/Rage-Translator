# Migration status

The first source import contains all 367 text files from the verified local checkpoint `283470de4fa9c77f619a94e9688a6602c007711a`. Binary assets are being uploaded separately; until the asset transfer is complete, the full SHA256SUMS manifest will not pass and the runtime may require the missing assets.

Original binary paths:

- `bin/llama-cli` (4236944 bytes)
- `bin/rage-asr` (1624032 bytes)
- `bin/rage-blood-guard` (211272 bytes)
- `bin/whisper-cli` (2366928 bytes)
- `docs/Rage-Translator-Canto-2-Research-and-Model-Blueprint.pdf` (95248 bytes)
- `models/ggml-silero-v5.1.2.bin` (885098 bytes)
- `models/ggml-tiny.bin` (77691713 bytes)
- `native/asr/whisper-v1.7.6-source.tar.gz` (1300322 bytes)
- `tests/fixtures/vad-speech.wav` (104524 bytes)
- `ui/DMSans400.woff` (23372 bytes)
- `ui/DMSans700.woff` (23492 bytes)
- `ui/SpaceGrotesk700.woff` (23224 bytes)
- `ui/logo.ico` (147500 bytes)
- `ui/logo.png` (1180326 bytes)

The local Git bundle `Rage-Translator-v0.3.5-Professional-Git-Backup.bundle` is the complete checkpoint, including the original history and assets. Verify the package before wiping the original computer.
