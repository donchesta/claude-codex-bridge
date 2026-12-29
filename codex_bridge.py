#!/usr/bin/env python3
"""Send a task to Codex from a shell or Claude Code."""
import argparse
from collections import Counter
import json
import os
import shutil
from pathlib import Path
import subprocess
import sys
import tempfile

ROLES = {
    "review": "Report bugs in order of impact with file and line references and a test for each.",
    "debug": "Trace the failure. Explain the likely cause and smallest reproducible test.",
    "plan": "Propose a minimal implementation plan, tradeoffs and verification steps.",
    "code": "Implement the requested change and run focused tests.",
}


def record(events, folder, role, status):
    counts = Counter()
    turns = 0
    for line in events.splitlines():
        try:
            event = json.loads(line)
        except ValueError:
            continue
        if not isinstance(event, dict) or event.get("type") != "turn.completed":
            continue
        usage = event.get("usage")
        if isinstance(usage, dict):
            turns += 1
            for key in ("input_tokens", "cached_input_tokens", "output_tokens"):
                value = usage.get(key)
                if type(value) is int and value >= 0:
                    counts[key] += value
    folder.mkdir(parents=True, exist_ok=True)
    with (folder / "calls.jsonl").open("a", encoding="utf-8") as log:
        print(json.dumps(dict(role=role, status=status, turns=turns, tokens=counts)), file=log)


def report(folder):
    roles = Counter()
    tokens = Counter()
    failed = missing = skipped = 0
    path = folder / "calls.jsonl"
    if path.exists():
        with path.open(encoding="utf-8") as stream:
            for line in stream:
                try:
                    row = json.loads(line)
                except ValueError:
                    skipped += 1
                    continue
                if not isinstance(row, dict):
                    skipped += 1
                    continue
                role = row.get("role")
                status = row.get("status")
                turns = row.get("turns")
                row_tokens = row.get("tokens")
                if (
                    not isinstance(role, str)
                    or type(status) is not int
                    or type(turns) is not int
                    or turns < 0
                    or not isinstance(row_tokens, dict)
                    or any(
                        not isinstance(k, str) or type(v) is not int or v < 0
                        for k, v in row_tokens.items()
                    )
                ):
                    skipped += 1
                    continue
                roles[role] += 1
                failed += status != 0
                missing += not turns
                tokens.update(row_tokens)
    print(json.dumps(dict(calls=roles, failed=failed, skipped=skipped,
                          without_usage=missing, tokens=tokens),
                     indent=2, sort_keys=True))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("brief", nargs="?", help="quote the brief or pipe it on stdin")
    parser.add_argument("--role", choices=ROLES, default="review")
    parser.add_argument("--project", type=Path, default=Path.cwd())
    parser.add_argument("--model")
    parser.add_argument("--effort", choices=["low", "medium", "high"])
    parser.add_argument("--write", action="store_true", help="required for the code role")
    parser.add_argument("--stats", action="store_true", help="show local totals and exit")
    parser.add_argument("--no-log", action="store_true", help="skip local counts")
    args = parser.parse_args()
    folder = Path.home() / ".ask-codex"
    if args.stats:
        report(folder)
        return 0
    if args.write != (args.role == "code"):
        parser.error("use --role code and --write together")
    if not args.project.is_dir():
        parser.error("project directory does not exist")
    brief = args.brief if args.brief is not None else sys.stdin.read()
    if not brief.strip():
        parser.error("empty brief")
    executable = shutil.which("codex")
    if not executable:
        parser.error("install Codex CLI and add it to PATH")
    command = [executable, "exec", "--json", "--ephemeral", "--sandbox",
               "workspace-write" if args.write else "read-only"]
    model = args.model or os.getenv("ASK_CODEX_" + args.role.upper() + "_MODEL")
    if model:
        command += ["--model", model]
    if args.effort:
        command += ["-c", f'model_reasoning_effort="{args.effort}"']
    with tempfile.TemporaryDirectory() as temp:
        answer = Path(temp) / "answer"
        try:
            result = subprocess.run(command + ["-o", str(answer), "-"], cwd=args.project,
                                    input=ROLES[args.role] + "\n\n" + brief,
                                    encoding="utf-8", stdout=subprocess.PIPE)
            if not args.no_log:
                try:
                    record(result.stdout, folder, args.role, result.returncode)
                except OSError as error:
                    print(f"Could not save usage: {error}", file=sys.stderr)
            if result.returncode:
                return result.returncode
            output = answer.read_text(encoding="utf-8")
        except OSError as error:
            print(error, file=sys.stderr)
            return 1
        if not output.strip():
            print("Codex returned no answer", file=sys.stderr)
            return 1
        print(output.rstrip())
    return 0


if __name__ == "__main__":
    sys.exit(main())
