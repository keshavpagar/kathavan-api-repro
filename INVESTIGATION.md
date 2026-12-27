# Task 2: Reproducible Release Build — 2.14.0 investigation

## Conclusion

**Upload 2 (the CI upload from 18:51 IST) is the artefact deployed on `prod-api-01`.**

## Evidence

1. `python tools/inspect_artifact.py --diff evidence/upload-1/kathavan-api-2.14.0.tar.gz evidence/upload-2/kathavan-api-2.14.0.tar.gz` reports:
   - upload 1 SHA-256: `a24028e9b1588e15362e6880b4878a250357be8dc64ea23181ac9b547e326735`;
   - upload 2 SHA-256: `607c90e4d0dad15c25f5fe59b4458882531de9507f266d3e0b1896a15089848f`;
   - `RESULT: DIFFERENT`.
2. `python tools/inspect_artifact.py evidence/upload-1/kathavan-api-2.14.0.tar.gz --against evidence/prod-api-01_release-2.14.0.sha256` reports **3 same hashes, 28 different hashes**, and two files only in upload 1 (`config/local-overrides.json` and `tests/__pycache__/test_app.cpython-310.pyc`).
3. `python tools/inspect_artifact.py evidence/upload-2/kathavan-api-2.14.0.tar.gz --against evidence/prod-api-01_release-2.14.0.sha256` reports **31 same hashes, zero different hashes**, and only one file on the server: `.deployed`.
4. `python tools/inspect_artifact.py evidence/upload-1/kathavan-api-2.14.0.tar.gz --show BUILD-INFO.json` identifies `lipsa@LAPTOP-K7Q2M`, a Windows Python build, and a Windows source path.
5. The corresponding upload-2 `BUILD-INFO.json` identifies `ci@build-runner-02` and a Linux Python build. The chat thread says upload 1 was uploaded at 18:44, upload 2 by CI at 18:51, and production was deployed at 19:05.

The server's `.deployed` file is a deployment marker written by the deployment process; it is not part of the release artefact. Therefore the inspector correctly reports `RESULT: NO MATCH` for an exact directory comparison, even though every one of upload 2's 31 release files matches production. This does not weaken the identification of upload 2.

## Why staging showed `debug: true`

The developer-only file `config/local-overrides.json` contains `"debug": true`. In `src/kathavan_api/config.py`, lines 19–26 search for this override file and lines 33–35 load it into the default settings. Upload 1 contains this ignored local file; upload 2 does not. This is why staging, which received upload 1, showed debug enabled while production, which received upload 2, showed `false`.

## Differences reported by the artefact comparison

- Gzip header modification time differs.
- Two members exist only in upload 1: `config/local-overrides.json` and a test `.pyc` cache file.
- The order of archive members differs.
- File mode differs on all 31 common members.
- UID and GID differ on all 31 common members.
- User name and group name differ on all 31 common members.
- Modification time differs on all 31 common members (including PAX fractional-time metadata).
- File size differs on 22 of the 31 common members.
- File content differs on 28 of the 31 common members. The comparison identifies CRLF-versus-LF line endings in text files, changing machine/time/build metadata in `BUILD-INFO.json`, the resulting changed manifest, and differing generated `.pyc` bytecode.

The full tool output and original evidence files are retained in this repository under `evidence/` and `repro-before.txt`.
