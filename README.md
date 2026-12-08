# Autonomous Local Agent

A safe, local, self-improving autonomous agent in Python — **stdlib only**.

The agent plans a goal, executes it step by step, evaluates itself, and
learns from the outcome. It does not send data anywhere or run shell
commands. Mutating actions require an interactive human approval.

```
propose -> human approval (mutating actions) -> execute
       -> evaluate -> learn -> audit (HMAC chain)
```

## Safety model

- **Human approval** — mutating steps require an explicit interactive approval.
  The normal `run` command has no unattended approval flag.
- **Demo isolation** — the built-in demo uses automatic approval only for its
  fixed, disposable demo goal and writes to `data-demo/`.
- **Tamper-evident audit** — actions are chained into an HMAC-SHA256 JSONL log.
- **Fail-closed** — the audit chain is checked before a goal runs; malformed
  or modified logs stop execution.
- **Local-only design** — built-in skills do not make network requests or run
  shell commands. Read-only file skills can access files available to the
  current OS user; use only in a trusted local workspace.

## Quick start

```bash
git clone https://github.com/Sampaio12/autonomous-local-agent.git
cd autonomous-local-agent

python -m agent skills
python -m agent run "show system info. count lines in README.md"
python -m agent run "save note: review the audit log weekly"
python -m agent audit
python -m agent memory
python -m agent demo
```

The second command prompts before appending a note. The prompt defaults
to **No**. The demo is the only built-in path that automatically approves
its fixed demonstration goal.

## Audit key

By default, a random 32-byte key is created once in `data/.ala_key`
(or the selected data directory) and reused across runs. On POSIX systems
the file is created with mode `0600`. Keep this file private and backed up:
losing it makes the existing audit log unverifiable.

Alternatively, set `ALA_HMAC_KEY` to a stable hexadecimal key of at least
16 bytes. Do not rotate or change the key while retaining the old log; doing
so intentionally causes verification to fail.

```bash
export ALA_HMAC_KEY="$(python -c 'import secrets; print(secrets.token_hex(32))')"
```

## Skills

| Skill | Type | What it does |
|---|---|---|
| `system_info` | read-only | Local system information |
| `list_directory` | read-only | List a directory |
| `count_lines` | read-only | Count lines/chars in a file |
| `summarize_file` | read-only | Preview and summarize a text file |
| `echo` | read-only | Repeat text back |
| `save_note` | **mutating** | Append a note (needs interactive approval) |

Custom skills are plain functions — see `examples/skills_example.py`.

## Tests

```bash
python -m unittest discover -s tests -v
```

## Security

See [SECURITY.md](SECURITY.md). The audit chain is tamper-evident, not
a defense against an attacker who can modify both the log and its key.
Use OS account permissions and backups to protect the data directory.

## License

MIT — Marcelo Sampaio. See [LICENSE](LICENSE).
