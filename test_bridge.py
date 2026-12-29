import os
from pathlib import Path
import sys
import subprocess
import tempfile
import unittest

BRIDGE = Path(__file__).resolve().with_name("ask-codex")


class Bridge(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix="bridge test ")
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        fake = self.root / "codex"
        fake.write_text("""#!/usr/bin/env python3
import pathlib, sys
brief = sys.stdin.read()
if brief.endswith('fail'):
    sys.exit(17)
if not brief.endswith('missing'):
    pathlib.Path(sys.argv[sys.argv.index('-o')+1]).write_text(
        pathlib.Path.cwd().name + ' ' + ' '.join(sys.argv) + brief)
print('noise')
""")
        fake.chmod(0o755)

    def call(self, *args, brief="check"):
        return subprocess.run([sys.executable, BRIDGE, "--project", self.root, *args], input=brief,
                              text=True, capture_output=True,
                              env=dict(os.environ, PATH=str(self.root)+":"+os.environ["PATH"]))

    def test_default(self):
        result = self.call("--model", "example", "--effort", "low", brief="$(exit 9)")
        self.assertEqual(result.returncode, 0, result.stderr)
        for part in [self.root.name, "--sandbox read-only", "--model example",
                     'model_reasoning_effort="low"', "$(exit 9)", "--ephemeral"]:
            self.assertIn(part, result.stdout)
        self.assertNotIn("noise", result.stdout)

    def test_write(self):
        self.assertIn("workspace-write", self.call("--role", "code", "--write").stdout)
        self.assertEqual(self.call("--role", "code").returncode, 2)
        self.assertEqual(self.call("--write").returncode, 2)

    def test_failure(self):
        self.assertEqual(self.call(brief="fail").returncode, 17)
        self.assertEqual(self.call(brief="missing").returncode, 1)
        self.assertEqual(self.call(brief=" ").returncode, 2)
