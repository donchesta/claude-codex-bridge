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
print('{"type":"turn.completed","usage":{"input_tokens":12,"output_tokens":3}}')
""")
        fake.chmod(0o755)
        if os.name == "nt":
            fake.rename(self.root / "fake.py")
            (self.root / "codex.cmd").write_text('@echo off\n"%s" "%%~dp0fake.py" %%*' % sys.executable)

    def call(self, *args, brief="check"):
        return subprocess.run([sys.executable, BRIDGE, "--project", self.root, *args], input=brief,
                              text=True, capture_output=True,
                              env=dict(os.environ, HOME=str(self.root), USERPROFILE=str(self.root), PATH=str(self.root)+os.pathsep+os.environ["PATH"]))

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

    def test_routing_and_counts(self):
        from unittest.mock import patch
        with patch.dict(os.environ, ASK_CODEX_DEBUG_MODEL="debug-model"):
            result = self.call("--role", "debug", brief="sensitive prompt")
            self.assertIn("--model debug-model", result.stdout)
            self.assertIn("--model override", self.call("--role", "debug", "--model", "override", "--no-log").stdout)
        import json
        data = json.loads(self.call("--stats").stdout)
        self.assertEqual(data["calls"], {"debug": 1})
        self.assertEqual(data["tokens"]["input_tokens"], 12)
        self.assertNotIn("sensitive", (self.root / ".ask-codex/calls.jsonl").read_text())

    def test_stats_skips_incomplete_and_invalid_entries(self):
        import json
        folder = self.root / ".ask-codex"
        folder.mkdir()
        log = folder / "calls.jsonl"
        raw = "\n".join([
            json.dumps({"role": "review", "status": 0, "turns": 1, "tokens": {"input_tokens": 10, "output_tokens": 4}}),
            "{}",
            json.dumps({"role": "secret-role", "status": "bad", "turns": 1, "tokens": {}}),
            json.dumps({"role": "review", "status": 0, "turns": 1, "tokens": {"input_tokens": "nope"}}),
            "not json",
            json.dumps({"role": "debug", "status": 1, "turns": 0, "tokens": {"input_tokens": 5}}),
        ]) + "\n"
        log.write_text(raw, encoding="utf-8")
        result = self.call("--stats")
        self.assertEqual(result.returncode, 0, result.stderr)
        data = json.loads(result.stdout)
        self.assertEqual(data["calls"], {"review": 1, "debug": 1})
        self.assertEqual(data["failed"], 1)
        self.assertEqual(data["without_usage"], 1)
        self.assertEqual(data["skipped"], 4)
        self.assertEqual(data["tokens"], {"input_tokens": 15, "output_tokens": 4})
        self.assertNotIn("secret-role", result.stdout + result.stderr)
        self.assertEqual(log.read_text(encoding="utf-8"), raw)
