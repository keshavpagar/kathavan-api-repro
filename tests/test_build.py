"""Reproducible release build tests."""
import hashlib
import json
import os
import pathlib
import shutil
import subprocess
import sys
import tarfile
import tempfile
import unittest

REPO = pathlib.Path(__file__).resolve().parents[1]


def copy_build_tree(destination):
    destination = pathlib.Path(destination)
    shutil.copy2(REPO / "build.py", destination / "build.py")
    shutil.copy2(REPO / "VERSION", destination / "VERSION")
    shutil.copy2(REPO / "CHANGELOG.md", destination / "CHANGELOG.md")
    shutil.copytree(REPO / "src" / "kathavan_api", destination / "src" / "kathavan_api")


def build_in(folder, extra_env=None):
    env = dict(os.environ)
    env.pop("SOURCE_DATE_EPOCH", None)
    if extra_env:
        env.update(extra_env)
    subprocess.run([sys.executable, "build.py"], cwd=folder, env=env, check=True,
                   stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    version = (pathlib.Path(folder) / "VERSION").read_text().strip()
    return pathlib.Path(folder) / "dist" / ("kathavan-api-%s.tar.gz" % version)


class ReproducibleBuildTests(unittest.TestCase):
    def test_two_clean_folders_have_same_sha256(self):
        with tempfile.TemporaryDirectory() as temporary:
            a = pathlib.Path(temporary) / "first"
            b = pathlib.Path(temporary) / "a-different-longer-path" / "second"
            a.mkdir()
            b.mkdir(parents=True)
            copy_build_tree(a)
            copy_build_tree(b)
            first = build_in(a)
            second = build_in(b)
            digest = lambda path: hashlib.sha256(path.read_bytes()).hexdigest()
            self.assertEqual(digest(first), digest(second))

    def test_archive_contains_only_release_files(self):
        with tempfile.TemporaryDirectory() as temporary:
            work = pathlib.Path(temporary) / "checkout"
            work.mkdir()
            copy_build_tree(work)
            artifact = build_in(work)
            with tarfile.open(artifact, "r:gz") as archive:
                names = archive.getnames()
                prefix = "kathavan-api-" + (work / "VERSION").read_text().strip()
                self.assertTrue(names)
                self.assertTrue(all(name.startswith(prefix + "/") for name in names))
                relative = {name[len(prefix) + 1:] for name in names}
                self.assertIn("VERSION", relative)
                self.assertIn("BUILD-INFO.json", relative)
                self.assertIn("MANIFEST.json", relative)
                self.assertTrue(any(name.startswith("kathavan_api/") for name in relative))
                self.assertFalse(any("__pycache__" in name or name.startswith(("tests/", "tools/", "config/", "src/")) for name in relative))
                self.assertEqual(relative, {"VERSION", "BUILD-INFO.json", "MANIFEST.json"} |
                                 {"kathavan_api/" + p.relative_to(work / "src" / "kathavan_api").as_posix()
                                  for p in (work / "src" / "kathavan_api").rglob("*")
                                  if p.is_file() and "__pycache__" not in p.parts and p.suffix != ".pyc"})

    def test_manifest_paths_and_hashes_match_members(self):
        with tempfile.TemporaryDirectory() as temporary:
            work = pathlib.Path(temporary) / "checkout"
            work.mkdir()
            copy_build_tree(work)
            artifact = build_in(work)
            with tarfile.open(artifact, "r:gz") as archive:
                members = {m.name.split("/", 1)[1]: archive.extractfile(m).read()
                           for m in archive.getmembers() if m.isfile()}
            prefix = "kathavan-api-" + (work / "VERSION").read_text().strip() + "/"
            manifest = json.loads(members["MANIFEST.json"])
            for path, expected in manifest["files"].items():
                self.assertNotIn("\\", path)
                self.assertIn(path, members)
                self.assertEqual(hashlib.sha256(members[path]).hexdigest(), expected)
            self.assertNotIn(prefix + "MANIFEST.json", manifest["files"])


if __name__ == "__main__":
    unittest.main()
