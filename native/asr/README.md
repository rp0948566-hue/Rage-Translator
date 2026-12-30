# Resident local ASR worker
Pinned upstream whisper.cpp v1.7.6 commit a8d002cfd879315632a579e73f0148d06959de36.
MIT notices in licenses/whisper-cpp.txt. Compile from verified checkout:
```sh
cmake -S native/asr -B /tmp/rage-asr-cpu -DWHISPER_SOURCE=/absolute/path/to/whisper.cpp -DCMAKE_BUILD_TYPE=Release
cmake --build /tmp/rage-asr-cpu -j4
```
The shipped CPU worker is pinned in src/config.rs. Target-local CUDA is a
development build, not certified. Opt in with -DRAGE_ASR_CUDA=ON and CUDA
toolkit; verify the checkout's exact commit first. The compiled worker will
refuse startup if no GPU device is available. Do not replace a verified
artifact or edit its hash casually. For a local source build, the locally
built worker's actual digest must be recorded in src/config.rs and the Rust
core rebuilt and fully tested; this does not confer publisher trust.
A CUDA build can still contain CPU operations: target measurements are
required to show actual GPU usage, latency, accuracy and sustained stability.

An offline source snapshot of the pinned revision's build inputs is included as
`whisper-v1.7.6-source.tar.gz` (SHA-256
`9206a686c92a3cd559babc3a427094f7104124e1c5e3f67bf3711ca8b17fad91`).
It contains the upstream MIT-licensed build source, not model weights or media.
Extract into an isolated folder and point WHISPER_SOURCE at its whisper.cpp/
subfolder. Archive builds may differ byte-for-byte due to Git metadata and
compiler versions; re-pin only when intentionally compiling your own local
development binary, never to accept an untrusted replacement.

The resident worker also takes a pinned Silero VAD v5.1.2 model path and uses
neural voice activity as an abstention gate, without trimming the recording.
The converted MIT model is pinned to HF repository commit
e5614ed76a5dd4b03fad5068c89efcd2617a9d1e and SHA-256
29940d98d42b91fbd05ce489f3ecf7c72f0a42f027e4875919a28fb4c04ea2cf.
Use only the verified bundled model. See the model's MIT license in licenses.
