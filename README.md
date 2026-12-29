# Claude–Codex Bridge

Ask Codex for a second opinion from Claude Code or your terminal. The final answer goes to stdout. CLI diagnostics stay on stderr.

## Try a review

Use Python 3.9+ on macOS or Linux with an authenticated Codex CLI on PATH. From this checkout run

    python3 ask-codex --role review 'Review test_bridge.py for missing cases.'

To use it from other repositories, run `chmod +x ask-codex` and add this checkout to PATH. In Claude Code, ask it to run the following from a trusted Git checkout and summarize the answer.

    printf '%s' 'Why does the empty fixture fail?' | ask-codex --role debug

Choose review (default), debug, plan or code. Use --project DIR to select the working folder. Override CLI defaults with --model NAME and --effort low, medium or high if the model supports them.

## Write access

    ask-codex --role code --write 'Add a failing regression test for empty input.'

Only that pair of flags requests workspace writes. All other roles request read-only shell access. Each call starts an ephemeral session. Your installed CLI settings, integrations and project instructions still apply. Codex receives the brief and can read project context. Use authorized projects only, exclude secrets and review changes before committing. Calls can consume paid usage.

## Verify

Run python3 -m unittest from this directory. Tests substitute a local executable and require no account. Remove the checkout from PATH to uninstall. Independent project, MIT licensed.
