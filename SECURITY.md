# Security Policy

## Safety model

This project is defensive by design:

- **Local only** — no network calls, no external APIs, no telemetry.
- **No shell execution** — skills never run shell commands.
- **Human approval gate** — every mutating action needs explicit human
  approval before it runs. A refusal is recorded, not bypassed.
- **Tamper-evident audit** — every action is recorded in an HMAC-SHA256
  chained log (`ALA_HMAC_KEY` from the environment, never committed).
- **Fail-closed** — an audit or approval failure stops the run.

## Reporting a vulnerability

Please report security issues privately by opening a draft security
advisory on GitHub or contacting the maintainer, instead of filing a
public issue. Do not include real credentials or personal data in any
report.
