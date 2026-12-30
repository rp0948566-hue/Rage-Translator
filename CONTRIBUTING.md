# Contributing

This is a private-development-oriented project. Contributions require the
repository owner's authorization; submitting a change does not create a new
public license. Do not submit proprietary code, user content or datasets you
lack permission to use.

## Workflow

1. Read [README](README.md), [security policy](SECURITY.md), and
   [release qualification](docs/RELEASE-QUALIFICATION.md).
2. Create a focused branch, e.g. `fix/prompt-condition`. Keep the original
   user objective, inputs, protected constraints, and failure behavior intact.
3. Add a regression test reproducing the problem before changing implementation.
4. Run relevant Rust, CLI, HTTP, audio and performance checks; report commands,
   host, dataset and results honestly. Never weaken a threshold merely to pass.
5. Update documentation and attribution if new dependencies or assets enter.
6. Open a pull request with evidence and remaining limitations. Do not commit
   keys, tokens, live prompts, personal audio, private datasets, large optional
   weights or generated executables.

## Local commands

```bash
cargo test --locked --offline
cargo build --locked --release --offline
cp target/release/rage-translator bin/
python3 tests/cli_adapter.py
python3 tests/intent_keywords.py --report /tmp/intent-keywords.json
python3 tests/prompt_regressions.py --report /tmp/prompt-regressions.json
python3 tests/prompt_regressions.py --suite trainer/qualification/prompt_multilingual_v034.json --report /tmp/multilingual.json
```

For Linux staged mandatory tests run `bash build.sh`. For native Windows
qualification, run `python release/windows_build.py` on Windows after
installing the prerequisites. CI focused checks are not the complete
production qualification matrix.

When intentionally changing tracked files, regenerate `SHA256SUMS` with
`python scripts/update_manifest.py`, stage the manifest and validate it using
`python scripts/update_manifest.py --check`. Review the exact changes before commit.

## Review policy

Require human approval for security-sensitive changes, license changes,
model replacements, release thresholds, data permissions and signing.
Maintainer branch protections should prevent force pushes and unreviewed
production releases; configuring repository settings requires separate access.
