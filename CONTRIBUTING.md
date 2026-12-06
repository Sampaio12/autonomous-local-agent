# Contributing

Contributions are welcome! Please:

1. Fork the repo and create a feature branch.
2. Keep the code **stdlib-only** — no new dependencies.
3. Keep the safety model intact: no network access, no shell execution,
   no mutating action without the human approval gate.
4. Add or update tests in `tests/` and run `python -m unittest discover -s tests -v`.
5. Open a pull request describing the change and the test results.

## Security

Do not open a public issue for a vulnerability. See `SECURITY.md`.
