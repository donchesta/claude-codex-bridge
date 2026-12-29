# Claude–Codex Bridge

Get a second opinion on a change without copying your entire Claude Code conversation. Send a short brief from the terminal, a script or Claude Code. The bridge starts an ephemeral Codex task in your Git checkout and prints the final answer.

[![Tests](https://github.com/donchesta/claude-codex-bridge/actions/workflows/test.yml/badge.svg)](https://github.com/donchesta/claude-codex-bridge/actions/workflows/test.yml)
[Contribute](CONTRIBUTING.md) · [Roadmap](ROADMAP.md) · [MIT](LICENSE)

## Install

Use Python 3.9+, Git and an authenticated Codex CLI on PATH. In a fresh virtual environment run

```sh
python -m pip install git+https://github.com/donchesta/claude-codex-bridge.git
```

## Try a review

From a trusted repository with a change in progress, run

```sh
ask-codex --role review "Read the diff and identify one missing regression test."
```

Or ask Claude Code to run that command and evaluate the answer before editing. No Claude plugin required.

```mermaid
flowchart LR
    A[Claude Code or shell] -->|brief| B[ask-codex]
    B -->|review · debug · plan| C[Read-only shell]
    B -->|code + explicit write flag| D[Workspace writes]
    C --> E[Codex CLI]
    D --> E
    E -->|final answer| F[stdout]
    E -->|token counts| G[Local stats]
```

### Example session with illustrative data

```console
$ ask-codex --role debug "Why does an empty history break our usage report?"
The percentage calculation divides by zero when the total is zero.
Add an empty-history test before choosing how to display missing data.
$ ask-codex --stats
{
  "calls": {"debug": 1},
  "failed": 0,
  "tokens": {"cached_input_tokens": 80, "input_tokens": 120, "output_tokens": 32},
  "without_usage": 0
}
```

## Choose a role

| Role | Best for | Shell permissions |
|---|---|---|
| review (default) | Prioritized findings and regression tests | Read only |
| debug | Reproduction and root cause | Read only |
| plan | Tradeoffs and verification | Read only |
| code | Implement a scoped change | Requires --write |

```sh
ask-codex --role plan --project . "Plan a migration from CSV to JSON."
ask-codex --role code --write "Add only the empty-history regression test."
```

Use a quoted brief or pipe text on stdin. For automatic routing set ASK_CODEX_REVIEW_MODEL, ASK_CODEX_PLAN_MODEL, ASK_CODEX_DEBUG_MODEL or ASK_CODEX_CODE_MODEL to a model your account supports. An explicit --model wins. Otherwise the CLI default applies. Use --effort low, medium or high with compatible models.

## Privacy and limits

Use trusted repositories and authorized data. Codex receives the brief and can read project files. CLI configuration and integrations still apply. The shell sandbox does not restrict every external integration. Calls may consume paid usage.

The bridge appends role, process status, completed turn count and token counts to ~/.ask-codex/calls.jsonl. Use --no-log to skip this file. CLI diagnostics may appear on stderr. Missing usage is counted separately. Cached input is part of input. These counts cannot determine billing or plan allowance.

## Development

Run `python -m unittest -v` in a clone. Tests use a fake CLI without an account. CI targets Linux, Windows and macOS. Uninstall with `python -m pip uninstall donchesta-claude-codex-bridge`. Independent community tool.
