# Complete checkpoint transfer

All original file bytes from checkpoint `283470de4fa9c77f619a94e9688a6602c007711a` are in this repository. The 380 other original tracked files are stored at their original paths. The final original file, the 77,691,713-byte Whisper model, is stored in 26 byte-exact pieces under `model-parts/` because the upload transport limits individual requests.

## Restore after cloning

Windows (PowerShell):

```powershell
py -3 scripts/restore_migration_model.py
```

Linux/macOS:

```bash
python3 scripts/restore_migration_model.py
```

The script verifies the model size and SHA-256 before atomically restoring its original path, then verifies every entry in the original SHA256SUMS manifest. No internet access or credentials are needed after cloning. No automated pushes occur.

Original model SHA-256: `be07e048e1e599ad46341c8d2a135645097a538221678b7acdd1b1919c6e1b21`.

Original Git tree: `34e5ac8d113ea9a0e0db1d0e5f3447ffc263b897`. Original complete Git history is also preserved in the saved Git bundle. This repository is the development checkpoint, not a claim of production qualification.
