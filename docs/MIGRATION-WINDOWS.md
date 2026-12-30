# Migration from Ubuntu to Windows

## Before resetting the laptop
- Verify GitHub repository visibility (prefer private for unreleased startup IP).
- Confirm the latest commit is actually visible on GitHub before deleting local files.
- Keep a separate Git bundle or source archive on an external drive or trusted cloud storage.
- Save any private credentials and signing keys using a separate secure backup; never commit them.
- Optional speech/AI model downloads can be recreated via the verified scripts. Windows native speech and AI remain unqualified.

## Git recovery

If the repository was pushed successfully:
```powershell
git clone https://github.com/rp0948566-hue/Rage-Translator.git
cd Rage-Translator
git status
git log -1 --oneline
```

If using the portable Git bundle instead, download it first to a safe location:
```powershell
git clone .\Rage-Translator-v0.3.5-Git-Backup.bundle Rage-Translator
cd Rage-Translator
git remote set-url origin https://github.com/rp0948566-hue/Rage-Translator.git
git log -1 --oneline
```
The bundle is a real Git repository history; it can be restored while offline. Authenticate GitHub CLI with `gh auth login` then `gh auth setup-git`. Verify the remote's default branch and contents before pushing. If it is empty, `git push -u origin main` transfers the full commit. If the remote already contains an initial README, do not force push; preserve existing history and integrate using a separate migration branch or a reviewed merge. No push success is assumed merely because a bundle exists.

## Windows prerequisites
- Git and optionally GitHub CLI
- Python 3.10 or later
- Rust stable, x86_64-pc-windows-msvc
- Visual Studio C++ Build Tools with the Desktop development with C++ workload and SDK
- Modern browser

Install via trusted official installers. In PowerShell:
```powershell
rustup target add x86_64-pc-windows-msvc
cargo --version
rustc --version
python --version
.\Build-and-Launch-Windows.cmd
```

The build script promotes the freshly tested Windows x64 executable only after tests pass. The output is `windows-release/Rage-Translator.exe`. The app opens a loopback browser interface. Windows voice and generative AI must remain disabled until native helpers and safety checks are qualified.

## Linux recovery
Follow the root README. Re-fetch optional large models using pinned SHA-256 scripts. The included CPU binaries are Linux-only and are not runnable on Windows. Keep test logs and release-gate evidence; never confuse historical evidence with a fresh test result.
