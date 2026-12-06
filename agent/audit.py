"""Tamper-evident audit log: HMAC-SHA256 chained JSONL entries.

Each entry links to the previous entry's HMAC, so editing or deleting
an entry breaks the chain. The key comes only from the environment
variable ``ALA_HMAC_KEY`` (hex, 32 bytes). If it is not set, a key is
generated once and stored (mode 0600) inside the data directory as
``.ala_key`` — never in the repository — so the log stays verifiable
across runs.

Fail-closed: :func:`verify` returns ``False`` on any mismatch, and
:func:`verify_or_raise` raises :class:`AuditIntegrityError`.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import os
from pathlib import Path


class AuditIntegrityError(Exception):
    """Raised when the audit chain fails verification."""


def _load_key() -> bytes:
    raw = os.environ.get("ALA_HMAC_KEY", "")
    if raw:
        try:
            key = bytes.fromhex(raw.strip())
        except ValueError as exc:
            raise AuditIntegrityError("ALA_HMAC_KEY is not valid hex") from exc
        if len(key) < 16:
            raise AuditIntegrityError("ALA_HMAC_KEY is too short (min 16 bytes)")
        return key
    # Ephemeral session key: usable for a demo, never persisted.
    return os.urandom(32)


def _canonical(entry: dict) -> bytes:
    return json.dumps(entry, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode()


class AuditLog:
    """Append-only HMAC-chained audit log stored as JSONL."""

    def __init__(self, path: str | Path, key: bytes | None = None):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        if key is not None:
            self.key = key
        elif os.environ.get("ALA_HMAC_KEY"):
            self.key = _load_key()
        else:
            # Persist an ephemeral key inside the data dir (never in the
            # repo) so the chain stays verifiable across runs.
            key_file = self.path.parent / ".ala_key"
            if key_file.exists():
                self.key = bytes.fromhex(key_file.read_text().strip())
            else:
                self.key = os.urandom(32)
                key_file.write_text(self.key.hex())
                os.chmod(key_file, 0o600)
        self._prev = self._last_hmac()

    def _last_hmac(self) -> str:
        if not self.path.exists():
            return "0" * 64
        last = ""
        with self.path.open(encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if line:
                    last = json.loads(line).get("hmac", "")
        return last or "0" * 64

    def append(self, event: str, details: dict | None = None) -> dict:
        entry = {
            "event": event,
            "details": details or {},
            "prev": self._prev,
        }
        mac = hmac.new(self.key, _canonical(entry), hashlib.sha256).hexdigest()
        entry["hmac"] = mac
        with self.path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(entry, sort_keys=True) + "\n")
        self._prev = mac
        return entry

    def entries(self) -> list[dict]:
        if not self.path.exists():
            return []
        out = []
        with self.path.open(encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if line:
                    out.append(json.loads(line))
        return out

    def verify(self) -> bool:
        prev = "0" * 64
        for entry in self.entries():
            stored = entry.get("hmac", "")
            check = {k: v for k, v in entry.items() if k != "hmac"}
            if check.get("prev") != prev:
                return False
            expected = hmac.new(self.key, _canonical(check), hashlib.sha256).hexdigest()
            if not hmac.compare_digest(expected, stored):
                return False
            prev = stored
        return True

    def verify_or_raise(self) -> None:
        if not self.verify():
            raise AuditIntegrityError("Audit log integrity compromised")
