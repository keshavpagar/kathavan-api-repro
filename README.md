# Task 2: Reproducible Release Build

Kathavan API — DevOps Foundation task. This repository contains the supplied starter project, the 2.14.0 investigation evidence, and the deterministic 2.15.0 release build.

## 2.14.0 investigation

**Upload 2 (the Linux CI upload) is the version running on `prod-api-01`.** The production hash list matches all 31 files in upload 2 with zero different hashes; upload 1 has only 3 matching files and 28 different files. The only extra server file is `.deployed`, a deployment marker rather than an application release file. Upload 1's build information names `lipsa@LAPTOP-K7Q2M` and a Windows source path, while upload 2 names `ci@build-runner-02` and a Linux build. Staging showed `debug: true` because upload 1 included `config/local-overrides.json`, and `src/kathavan_api/config.py` lines 19–26 locate that file while lines 33–35 load its settings. The original `build.py` also embedded the current time, a random build ID, the machine name, Python details and the absolute source path, while archive order, file times, permissions and ownership depended on the host. I changed the build to use the release date recorded in `CHANGELOG.md`, normalize text line endings, sort package members, omit local and generated files, and write fixed gzip and tar metadata. Two builds from separate folders now produce the same SHA-256, so a published checksum can verify that the same source produced the same release bytes.

See [INVESTIGATION.md](INVESTIGATION.md) for the full evidence and difference list.

## Rebuild and verify 2.15.0

Requirements: Python 3.9 or newer. The build uses only the Python standard library.

```powershell
python build.py
python build.py
python tools/verify_repro.py
python -m unittest discover -s tests -v
python tools/hash_dist.py
```

Expected reproducibility result:

```text
A sha256 e580a9f1601ef89ba5330c675f280c225efe3bce9eb635da32e2fa042f9a5658  kathavan-api-2.15.0.tar.gz
B sha256 e580a9f1601ef89ba5330c675f280c225efe3bce9eb635da32e2fa042f9a5658  kathavan-api-2.15.0.tar.gz
RESULT: IDENTICAL
```

## Release fingerprint

SHA-256 for `dist/kathavan-api-2.15.0.tar.gz`:

```text
e580a9f1601ef89ba5330c675f280c225efe3bce9eb635da32e2fa042f9a5658  kathavan-api-2.15.0.tar.gz
```

The same value is recorded in `SHA256SUMS`. The artefact is built with the source release date (`2026-12-10`) from `CHANGELOG.md`, and `dist/build-record.json` keeps builder, build time, Python version, git commit (or null) and the artefact SHA-256 outside the release archive.

## Artefact inspection output

Command: `python tools/inspect_artifact.py dist/kathavan-api-2.15.0.tar.gz`

```text
file        dist/kathavan-api-2.15.0.tar.gz
size        8268 bytes
sha256      e580a9f1601ef89ba5330c675f280c225efe3bce9eb635da32e2fa042f9a5658
tar sha256  f67fac727e2a10869ea11a0f8f8bae16fdd60bc01e6b38eb1490b25b1ced2b65   (uncompressed tar stream)
gzip header mtime=1796860800 (2026-12-10 00:00:00 UTC) filename=None os=255
members     20

mode      uid/gid   uname/gname      mtime (UTC)                size     name
0o644     0/0       -/-              2026-12-10 00:00:00 UTC      83  kathavan-api-2.15.0/BUILD-INFO.json
0o644     0/0       -/-              2026-12-10 00:00:00 UTC    1973  kathavan-api-2.15.0/MANIFEST.json
0o644     0/0       -/-              2026-12-10 00:00:00 UTC       7  kathavan-api-2.15.0/VERSION
0o644     0/0       -/-              2026-12-10 00:00:00 UTC     674  kathavan-api-2.15.0/kathavan_api/__init__.py
0o644     0/0       -/-              2026-12-10 00:00:00 UTC     523  kathavan-api-2.15.0/kathavan_api/__main__.py
0o644     0/0       -/-              2026-12-10 00:00:00 UTC    3859  kathavan-api-2.15.0/kathavan_api/app.py
0o644     0/0       -/-              2026-12-10 00:00:00 UTC    1468  kathavan-api-2.15.0/kathavan_api/catalogue.py
0o644     0/0       -/-              2026-12-10 00:00:00 UTC    1353  kathavan-api-2.15.0/kathavan_api/config.py
0o644     0/0       -/-              2026-12-10 00:00:00 UTC   14031  kathavan-api-2.15.0/kathavan_api/data/catalogue-seed.json
0o644     0/0       -/-              2026-12-10 00:00:00 UTC     551  kathavan-api-2.15.0/kathavan_api/i18n.py
0o644     0/0       -/-              2026-12-10 00:00:00 UTC     217  kathavan-api-2.15.0/kathavan_api/locale/en.json
0o644     0/0       -/-              2026-12-10 00:00:00 UTC     336  kathavan-api-2.15.0/kathavan_api/locale/hi.json
0o644     0/0       -/-              2026-12-10 00:00:00 UTC     320  kathavan-api-2.15.0/kathavan_api/static/icons/logo.png
0o644     0/0       -/-              2026-12-10 00:00:00 UTC     109  kathavan-api-2.15.0/kathavan_api/static/icons/pause.png
0o644     0/0       -/-              2026-12-10 00:00:00 UTC     165  kathavan-api-2.15.0/kathavan_api/static/icons/play.png
0o644     0/0       -/-              2026-12-10 00:00:00 UTC     694  kathavan-api-2.15.0/kathavan_api/static/player.css
0o644     0/0       -/-              2026-12-10 00:00:00 UTC     347  kathavan-api-2.15.0/kathavan_api/static/player.js
0o644     0/0       -/-              2026-12-10 00:00:00 UTC     285  kathavan-api-2.15.0/kathavan_api/templates/error.html
0o644     0/0       -/-              2026-12-10 00:00:00 UTC     840  kathavan-api-2.15.0/kathavan_api/templates/index.html
0o644     0/0       -/-              2026-12-10 00:00:00 UTC     277  kathavan-api-2.15.0/kathavan_api/templates/series.html
```

## CI workflow

`.github/workflows/repro.yml` builds on both Ubuntu and Windows, runs the unit tests, publishes each build's SHA-256, and compares the two values. Push this repository to a public GitHub repository to run the workflow. Add the green Actions run URL here after GitHub executes it.
