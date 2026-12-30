# Defensive signed update staging (0.2.7)

Threat model: accidental or ordinary unauthorized package modification, wrong key,
corrupt downloads and stale update replay under an independently trusted local key.
No anti-debugging, retaliation, data deletion, covert tracking or destructive traps.
Software running on a buyer's own laptop remains inspectable. This mechanism does
not protect against a privileged or same-account attacker rewriting all state,
the trusted key, the verifier or executable. Production code signing, trusted
monotonic state and an independent audit remain mandatory.

The staging command accepts a separately obtained, trusted Ed25519 public key
and manifest schema 1 containing exactly product rage-translator, platform
windows-x64, monotonic integer version, exact byte size, and SHA-256 of the
native executable. It verifies the Ed25519 signature and exact artifact hash,
requires a Windows PE x64 header, then stages an immutable version folder and
atomically changes the active state file. No old artifact is deleted. No executable
is launched by the verifier. Failed updates retain the previous pointer. A crash
after staging, before pointer commit, leaves an inactive folder and requires review
before retrying that version. No automatic downgrade; key rotation is not implemented.
A missing state in a nonempty installation directory is rejected.

Example syntax on a machine with Python and OpenSSL:
    python release/update.py --root <install-dir> --trusted-key <trusted-public.pem> stage <manifest.json> <manifest.sig> <Rage-Translator.exe>
    python release/update.py --root <install-dir> --trusted-key <trusted-public.pem> verify

Eleven unit cases were executed using ephemeral test signing keys and small synthetic
PE-header fixtures; these fixtures are intentionally not executable products. Tests
include wrong key, replay, corrupted manifest, corrupt artifact, state loss, lock,
bad identity, and simulated active pointer write failure. No production key or
native binary is distributed. Installing and launching the verified signed Windows
product remains a separate production gate.

Linux helper integrity: SHA-256 pins now cover both CPU inference executables as
well as local models, with ordinary file identity/mtime/ctime/mode change detection.
Three shipped artifact digests were independently checked; actual runtime tamper
tests are written and pending Rust compilation. No runtime protection against an
attacker who can race or tamper with the same-account process is claimed.

Profiles: eleven static rendering targets (plain, general, coding, chat and research).
API, UI selection and signed-pack allowlist parity was tested. They are not measured
model-specific prompt optimizers; a larger independently scored benchmark is required.

Current compiler recovery retry: configured signed Debian package mirror again returned HTTP
503 with TLS validation enabled. A Windows test host and Rust compiler are still external blockers.

## Explicit verified launch (0.2.8)
An installed artifact can be started only by an explicit `launch` action:
    python release/update.py --root <install-dir> --trusted-key <trusted-public.pem> launch
The action only accepts a native Windows x64 host, re-verifies the installed
manifest, key, state and executable bytes while holding the local update lock,
and invokes the executable directly without a shell. It reports process start,
not a verified browser/UI launch. Two additional tests with a simulated launcher
showed that the action refuses a modified artifact and a non-Windows host.
No actual EXE or production key exists yet. No silent automatic launch occurs.
