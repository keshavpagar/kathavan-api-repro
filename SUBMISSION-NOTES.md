# GitHub submission notes

1. Create a **public** GitHub repository named `kathavan-api-repro`.
2. Extract this ZIP and open PowerShell in the extracted `kathavan-api-repro` folder.
3. Run `git init`, `git add .`, `git commit -m "Task 2: reproducible release build"`, then add your GitHub remote and push the default branch.
4. Open the repository's **Actions** tab. The `reproducible-build` workflow is configured to build on Ubuntu and Windows and compare the SHA-256 values. Wait for the run to finish and confirm the `compare` job says `IDENTICAL`.
5. Add the public repository URL to the Task 2 box on Torodo.

Useful PowerShell commands:

```powershell
python --version
python build.py
Get-FileHash .\dist\kathavan-api-2.15.0.tar.gz -Algorithm SHA256
python tools/verify_repro.py
python -m unittest discover -s tests -v
python tools/hash_dist.py | Out-File -Encoding utf8 SHA256SUMS
```

The generated `dist/` directory and local `config/local-overrides.json` are ignored by `.gitignore`. The release archive and build record are included in this downloaded ZIP for inspection, while `SHA256SUMS`, test logs, reports, source code, evidence and workflow are tracked. GitHub Actions has not been run from this prepared ZIP; its green result and public URL must be obtained after you push it to your own GitHub account.
