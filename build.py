#!/usr/bin/env python3
"""Create a deterministic kathavan-api release artefact (Python stdlib only)."""
import datetime as dt
import gzip
import hashlib
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tarfile

ROOT = pathlib.Path(__file__).resolve().parent
DIST = ROOT / "dist"
STAGING = ROOT / "build" / "staging"
PACKAGE_SOURCE = ROOT / "src" / "kathavan_api"
TIDY_EXTENSIONS = {".html", ".css", ".js"}


def sha256_bytes(data):
    return hashlib.sha256(data).hexdigest()


def sha256_file(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def read_version():
    return (ROOT / "VERSION").read_text(encoding="utf-8").strip()


def release_date(version):
    changelog = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    match = re.search(r"^##\s+" + re.escape(version) + r"\s+-\s+(\d{4}-\d{2}-\d{2})\s*$", changelog, re.M)
    if not match:
        raise SystemExit("build: release date for version %s not found in CHANGELOG.md" % version)
    return dt.date.fromisoformat(match.group(1))


def build_epoch(source_date):
    raw = os.environ.get("SOURCE_DATE_EPOCH")
    if raw is not None:
        try:
            value = int(raw)
            if value < 0:
                raise ValueError
            return value
        except ValueError:
            raise SystemExit("build: SOURCE_DATE_EPOCH must be a non-negative integer")
    return int(dt.datetime.combine(source_date, dt.time(), tzinfo=dt.timezone.utc).timestamp())


def collect_package_files():
    files = []
    for path in PACKAGE_SOURCE.rglob("*"):
        if not path.is_file():
            continue
        if "__pycache__" in path.parts or path.suffix == ".pyc":
            continue
        files.append(path.relative_to(PACKAGE_SOURCE).as_posix())
    return sorted(files)


def normalize_content(rel, raw):
    # Text assets are decoded and rewritten with LF, regardless of checkout style.
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        return raw
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    if pathlib.PurePosixPath(rel).suffix.lower() in TIDY_EXTENSIONS:
        text = "".join(line.rstrip() + "\n" for line in text.splitlines())
    return text.encode("utf-8")


def stage(version, source_date, epoch, files):
    if STAGING.exists():
        shutil.rmtree(STAGING)
    package_dir = STAGING / "kathavan_api"
    package_dir.mkdir(parents=True)

    version_bytes = (version + "\n").encode("utf-8")
    (STAGING / "VERSION").write_bytes(version_bytes)
    for rel in files:
        source = PACKAGE_SOURCE / pathlib.PurePosixPath(rel)
        destination = package_dir / pathlib.PurePosixPath(rel)
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(normalize_content(rel, source.read_bytes()))

    info = {
        "name": "kathavan-api",
        "version": version,
        "source_date": source_date.isoformat(),
    }
    (STAGING / "BUILD-INFO.json").write_text(
        json.dumps(info, sort_keys=True, indent=2) + "\n", encoding="utf-8", newline="\n"
    )

    manifest_files = {}
    for path in sorted(p for p in STAGING.rglob("*") if p.is_file()):
        rel = path.relative_to(STAGING).as_posix()
        manifest_files[rel] = sha256_file(path)
    manifest = {"files": manifest_files}
    (STAGING / "MANIFEST.json").write_text(
        json.dumps(manifest, sort_keys=True, indent=2) + "\n", encoding="utf-8", newline="\n"
    )

    # Make staging timestamps and permissions deterministic too.
    for path in [STAGING] + sorted(STAGING.rglob("*")):
        os.chmod(path, 0o755 if path.is_dir() else 0o644)
        os.utime(path, (epoch, epoch))


def make_tarball(version, epoch):
    DIST.mkdir(parents=True, exist_ok=True)
    output = DIST / ("kathavan-api-%s.tar.gz" % version)
    prefix = "kathavan-api-%s" % version
    with output.open("wb") as raw:
        with gzip.GzipFile(filename="", mode="wb", fileobj=raw, mtime=epoch, compresslevel=9) as gz:
            with tarfile.open(fileobj=gz, mode="w", format=tarfile.USTAR_FORMAT) as tar:
                for path in sorted(p for p in STAGING.rglob("*") if p.is_file()):
                    rel = path.relative_to(STAGING).as_posix()
                    data = path.read_bytes()
                    member = tarfile.TarInfo(prefix + "/" + rel)
                    member.size = len(data)
                    member.mtime = epoch
                    member.mode = 0o644
                    member.uid = member.gid = 0
                    member.uname = member.gname = ""
                    member.type = tarfile.REGTYPE
                    tar.addfile(member, __import__("io").BytesIO(data))
    return output


def git_commit():
    try:
        result = subprocess.run(
            ["git", "rev-parse", "HEAD"], cwd=ROOT,
            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, check=True,
        )
        return result.stdout.strip() or None
    except (OSError, subprocess.CalledProcessError):
        return None


def write_build_record(output):
    record = {
        "artifact": output.name,
        "sha256": sha256_file(output),
        "builder": "%s@%s" % (os.environ.get("USERNAME") or os.environ.get("USER") or "unknown", __import__("platform").node()),
        "built_at": dt.datetime.now().astimezone().isoformat(timespec="seconds"),
        "python": sys.version,
        "git_commit": git_commit(),
    }
    (DIST / "build-record.json").write_text(
        json.dumps(record, sort_keys=True, indent=2) + "\n", encoding="utf-8", newline="\n"
    )


def main():
    version = read_version()
    source_date = release_date(version)
    epoch = build_epoch(source_date)
    files = collect_package_files()
    if not files:
        raise SystemExit("build: package contains no files")
    # Syntax-check source without writing timestamped .pyc files.
    for rel in files:
        if rel.endswith(".py"):
            compile((PACKAGE_SOURCE / pathlib.PurePosixPath(rel)).read_bytes(), rel, "exec")
    stage(version, source_date, epoch, files)
    output = make_tarball(version, epoch)
    write_build_record(output)
    print("built dist/%s" % output.name)
    print("sha256 %s" % sha256_file(output))


if __name__ == "__main__":
    main()
