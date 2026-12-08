# Security Policy

## Safety model

- **Local-only built-ins** — no network calls, external APIs, telemetry, or shell execution.
- **Human approval gate** — mutating actions require an interactive approval; the normal CLI does not expose an unattended approval switch. The built-in demo is fixed and isolated to `data-demo/`.
- **Tamper-evident audit** — actions are recorded in an HMAC-SHA256 chained log. The key is stored in the data directory with restrictive permissions on POSIX, or supplied through `ALA_HMAC_KEY`.
- **Fail-closed** — the audit chain is verified before a goal runs; malformed or modified logs stop execution.

The audit chain detects accidental or unauthorized modification when the key
remains protected. It is not protection against an attacker who can alter both
the audit log and its key. Protect and back up the data directory.

## Reporting a vulnerability

Please report security issues privately by opening a draft security
advisory on GitHub or contacting the maintainer. Do not include real
credentials or personal data in any report.
