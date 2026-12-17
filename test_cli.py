import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import demo


class TestCLI(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.root = Path(work.name)
        demo.build(self.root)

    def cli(self, *args, status=0):
        result = subprocess.run(
            [
                sys.executable,
                str(Path(__file__).with_name("packdelta.py").resolve()),
                *args,
            ],
            check=False,
            cwd=self.root,
            capture_output=True,
            text=True,
            timeout=15,
        )
        self.assertEqual(result.returncode, status, result.stderr + result.stdout)
        if status == 2:
            self.assertNotIn("Traceback", result.stderr)
            return result.stderr
        return json.loads(result.stdout)

    def test_scoped_overlay(self):
        data = self.cli("old.mrpack", "new.mrpack", "--side", "server", status=1)
        self.assertEqual(len(data["files"]), 1)
        self.assertEqual(data["files"][0]["changes"], ["content"])

    def test_requirement_only(self):
        data = self.cli("old.mrpack", "new.mrpack", "--side", "client", status=1)
        self.assertEqual(data["files"][0]["changes"], ["policy"])

    def test_matches(self):
        self.assertFalse(self.cli("old.mrpack", "old.mrpack")["files"])

    def test_unsafe_path(self):
        demo.pack(self.root / "bad.mrpack", path="../a")
        self.cli("old.mrpack", "bad.mrpack", status=2)

    def test_bad_arguments(self):
        self.cli(status=2)

    def test_dependencies(self):
        with (
            demo.zipfile.ZipFile(self.root / "old.mrpack") as src,
            demo.zipfile.ZipFile(self.root / "update", "w") as dst,
        ):
            for n in src.namelist():
                dst.writestr(n, src.read(n).replace(b"1.21.1", b"1.21.2"))
        data = self.cli("old.mrpack", "update", status=1)
        self.assertEqual(data["dependencies"]["minecraft"], ["1.21.1", "1.21.2"])
        self.assertEqual(data["files"], [])
