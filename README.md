# Autonomous Local Agent

A safe, local, self-improving autonomous agent in Python — **stdlib only**.

The agent plans a goal, executes it step by step, evaluates itself, and
learns from the outcome — without ever sending data anywhere, running
shell commands, or acting without human approval for anything mutating.

```
propose -> human approval (mutating actions) -> execute
       -> evaluate -> learn -> audit (HMAC chain)
```

## Why it stands out

- **Self-improvement, safely** — every run ends with a scored
  self-evaluation and a lesson stored in persistent memory, so the
  next run starts smarter. The agent never rewrites its own code.
- **Human approval gate** — read-only steps run freely; anything that
  changes state needs an explicit human "yes". A refusal is recorded,
  not bypassed.
- **Tamper-evident audit** — every action is chained into an
  HMAC-SHA256 JSONL log. Edit one entry and the chain breaks.
- **Fail-closed** — an audit or approval failure stops the run.
- **100% local** — no network, no API keys, no telemetry, no shell.

## Quick start

```bash
git clone https://github.com/Sampaio12/autonomous-local-agent.git
cd autonomous-local-agent

# See the skills
python -m agent skills

# Run a goal (read-only: no approval needed)
python -m agent run "show system info. count lines in README.md"

# A mutating goal asks for approval first
python -m agent run "save note: review the audit log weekly"

# Verify the audit chain
python -m agent audit

# See memory: facts, tasks, lessons
python -m agent memory

# Built-in demo
python -m agent demo
```

Set a durable HMAC key for the audit log (optional; otherwise an
ephemeral session key is used):

```bash
export ALA_HMAC_KEY=$(python -c "import os; print(os.urandom(32).hex())")
```

## Skills

| Skill | Type | What it does |
|---|---|---|
| `system_info` | read-only | Local system information |
| `list_directory` | read-only | List a directory |
| `count_lines` | read-only | Count lines/chars in a file |
| `summarize_file` | read-only | Preview and summarize a text file |
| `echo` | read-only | Repeat text back |
| `save_note` | **mutating** | Append a note (needs approval) |

Custom skills are plain functions — see `examples/skills_example.py`.

## Project layout

```
agent/            # planner, skills, memory, evaluator, audit, CLI
tests/            # unittest suite (stdlib only)
examples/         # demo + custom skill example
docs/             # architecture.md
```

## Tests

```bash
python -m unittest discover -s tests -v
```

## Security

See [SECURITY.md](SECURITY.md). Defensive by design: local only, no
shell, approval gate, HMAC audit, fail-closed.

## License

MIT — Marcelo Sampaio. See [LICENSE](LICENSE).
