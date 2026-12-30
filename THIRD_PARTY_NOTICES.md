# Third-party notices and provenance

Rage Translator is not a claim of authorship of its upstream components. This
inventory distinguishes bundled components from optional downloads and external
development tools. Review actual license obligations and complete any remaining
transitive-license audit before commercial distribution. The top-level
[LICENSE](LICENSE) only addresses original project materials.

## Bundled runtime assets

| Component | Paths or role | Upstream | Notice |
|---|---|---|---|
| whisper.cpp | Linux helper, resident worker dependency, vendored source archive | [ggml-org/whisper.cpp](https://github.com/ggml-org/whisper.cpp) v1.7.6 | [MIT](licenses/whisper-cpp.txt) |
| Whisper Tiny | `models/ggml-tiny.bin` | [OpenAI Whisper](https://github.com/openai/whisper) / ggml conversion | [MIT](licenses/whisper.txt) |
| llama.cpp | `bin/llama-cli` | [ggml-org/llama.cpp](https://github.com/ggml-org/llama.cpp) | [MIT](licenses/llama-cpp.txt) |
| Silero VAD | `models/ggml-silero-v5.1.2.bin` | [Silero VAD](https://github.com/snakers4/silero-vad), converted pinned model | [MIT](licenses/silero-vad.txt) |
| DM Sans | `ui/DMSans*.woff` | [DM Sans](https://github.com/googlefonts/dm-fonts) | [SIL OFL 1.1](licenses/dm-sans.txt) |
| Space Grotesk | `ui/SpaceGrotesk700.woff` | [Space Grotesk](https://github.com/floriankarsten/space-grotesk) | [SIL OFL 1.1](licenses/space-grotesk.txt) |
| Blood | `bin/rage-blood-guard` is a compiled project guard; Blood compiler is not bundled | [anomalyco/blood](https://github.com/anomalyco/blood) | [Upstream MIT](licenses/blood.txt), [upstream notices](licenses/blood-third-party-notices.md), [Unicode](licenses/blood-unicode.txt) |

## Optional, not bundled

- Qwen2.5-1.5B-Instruct GGUF: see the [upstream model card](https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF) and its published license; the pinned download is in `enable-ai.sh`.
- Whisper Base and Small Q5_1: see the source and pinned hashes in `enable-asr.sh` and the upstream Whisper/whisper.cpp license notices.
- Rust, Cargo, Visual Studio Build Tools, CUDA, Python, Node, and other host
  development tooling are obtained separately under their own terms.

## Research/data and design provenance

- The source checkpoint includes original synthetic coaching data, test
  fixtures, and benchmark outputs. See `trainer/README.md`, individual
  test scripts/fixture provenance, and `trainer/sources.json`. Research
  links do not confer training or redistribution rights; verify all future
  audio/text data licenses and consent before ingestion.
- The design skills listed in [design provenance](docs/design-provenance.md)
  are research/workflow references, not bundled dependencies.
- The research PDF summarizes public sources and does not contain competitor
  weights or private source code.

All third-party notices included with distributed components must remain intact.
No endorsement by upstream projects is implied. This inventory is a developer
checkpoint, not a completed independent software-composition or legal audit.
