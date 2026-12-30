# Windows x64 native development build

The archive is SOURCE, not an EXE. The Windows Rust compiler, MSVC linker and a
Windows test host are absent from the development workspace. No Windows binary
has been compiled or launched here. No installer or dummy EXE is being shipped.

## Windows host requirements
- Windows 10/11 x64 with the official Rust toolchain (stable MSVC target),
  Microsoft Visual Studio C++ Build Tools and Python 3.10+.
- Official Rust setup: https://rust-lang.org/tools/install/
- In a terminal run `rustup target add x86_64-pc-windows-msvc` if needed.
- Extract this archive into a new user-writable folder. Double-click
  Build-and-Launch-Windows.cmd. No administrator action is requested by the
  script; prerequisites must already be installed.

The script runs a clean offline Rust test and release build, verifies the PE32+
x64 header, executes the new candidate against localhost, checks authentication,
wrong-origin rejection, 500 concurrent draft requests (8 workers), session
revision behavior, and only then atomically promotes the candidate to
windows-release/Rage-Translator.exe. It launches the executable after success.
It does not launch a stale binary if the build fails. All test traffic is loopback.

## Native source changes and limits
- Windows CSPRNG uses BCryptGenRandom, isolated in one narrowly scoped unsafe
  FFI function with an error path. No fallback to pseudorandom/time-based tokens.
  This FFI and the Windows browser launch require native tests and review.
- Existing Linux CSPRNG remains /dev/urandom. Windows default browser opens via
  explorer.exe. The application remains a local Rust server with embedded browser
  UI, not a native WebView/installer.
- Windows voice and optional AI are deliberately unavailable until qualified
  Windows helper binaries, model integrity and stdin/cancellation are integrated.
  UI controls reflect capability. No theme or visual layout changed.
- The Windows builder unit tests ran on Linux (5 passed). These validate PE
  header discrimination, stale-binary prevention and banner parsing, not real
  Windows process execution. Full Rust, Windows, Blood, cross-platform and
  production grades remain unverified.

## 0.2.6 transport and verified-snapshot gate
The candidate executable is copied into a private staging directory before running
native smoke tests and the 25-case transport suite. A digest before/after
verification prevents publishing modified tested bytes; the exact snapshot is
atomically promoted, not the original build path. Two formerly failing regression
tests now pass. This is not protection against a privileged or same-user attacker
with write access to the staging directory.

The legacy v0.1 executable passed 11/25 transport checks, failed 14 malformed
request checks and correctly failed the qualification gate. It did withstand the
24-connection bound and recover. This is measured legacy evidence, not the
current source's performance. New source rejects ambiguous request framing and
unexpected draft fields; native verification is pending the Rust compiler.
