"""Tamper-evident audit log: HMAC-SHA256 chained JSONL entries.

The audit key is loaded from ALA_HMAC_KEY (hex, at least 16 bytes), or
created once as .ala_key in the data directory with restrictive
permissions. Keep the key stable across runs; losing/changing it makes
the existing log unverifiable.

Fail-closed: malformed or modified logs raise AuditIntegrityError.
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
    if not raw:
        raise AuditIntegrityError("ALA_HMAC_KEY is empty")
    try:
        key = bytes.fromhex(raw.strip())
    except ValueError as exc:
        raise AuditIntegrityError("ALA_HMAC_KEY is not valid hex") from exc
    if len(key) < 16:
        raise AuditIntegrityError("ALA_HMAC_KEY is too short (min 16 bytes)")
    return key


def _canonical(entry: dict) -> bytes:
    return json.dumps(entry, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode()


def _read_key_file(path: Path) -> bytes:
    try:
        key = bytes.fromhex(path.read_text(encoding="ascii").strip())
    except (OSError, UnicodeError, ValueError) as exc:
        raise AuditIntegrityError("Audit key file is missing, unreadable, or invalid") from exc
    if len(key) < 16:
        raise AuditIntegrityError("Audit key file is too short (min 16 bytes)")
    if os.name == "posix":
        try:
            os.chmod(path, 0o600)
        except OSError as exc:
            raise AuditIntegrityError("Could not secure audit key file permissions") from exc
    return key


class AuditLog:
    """Append-only HMAC-chained audit log stored as JSONL."""

    def __init__(self, path: str | Path, key: bytes | None = None):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        if key is not None:
            if len(key) < 16:
                raise AuditIntegrityError("Audit key is too short (min 16 bytes)")
            self.key = key
        elif os.environ.get("ALA_HMAC_KEY"):
            self.key = _load_key()
        else:
            key_file = self.path.parent / ".ala_key"
            try:
                fd = os.open(str(key_file), os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
            except FileExistsError:
                self.key = _read_key_file(key_file)
            except OSError as exc:
                raise AuditIntegrityError("Could not create audit key file") from exc
            else:
                self.key = os.urandom(32)
                try:
                    with os.fdopen(fd, "w", encoding="ascii") as fh:
                        fh.write(self.key.hex() + "\n")
                        fh.flush()
                        os.fsync(fh.fileno())
                except OSError as exc:
                    raise AuditIntegrityError("Could not persist audit key") from exc
        self._prev = self._last_hmac()
        if not self.verify():
            raise AuditIntegrityError("Audit log integrity compromised")

    def _last_hmac(self) -> str:
        if not self.path.exists():
            return "0" * 64
        last = "0" * 64
        try:
            with self.path.open(encoding="utf-8") as fh:
                for line in fh:
                    line = line.strip()
                    if line:
                        entry = json.loads(line)
                        if not isinstance(entry, dict):
                            raise ValueError("entry is not an object")
                        last = entry.get("hmac", "")
        except (OSError, UnicodeError, json.JSONDecodeError, ValueError) as exc:
            raise AuditIntegrityError("Audit log is malformed or unreadable") from exc
        return last

    def append(self, event: str, details: dict | None = None) -> dict:
        entry = {
            "event": event,
            "details": details or {},
            "prev": self._prev,
        }
        mac = hmac.new(self.key, _canonical(entry), hashlib.sha256).hexdigest()
        entry["hmac"] = mac
        try:
            with self.path.open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(entry, sort_keys=True) + "\n")
                fh.flush()
                os.fsync(fh.fileno())
        except OSError as exc:
            raise AuditIntegrityError("Could not persist audit entry") from exc
        self._prev = mac
        return entry

    def entries(self) -> list[dict]:
        if not self.path.exists():
            return []
        out = []
        try:
            with self.path.open(encoding="utf-8") as fh:
                for line in fh:
                    line = line.strip()
                    if line:
                        entry = json.loads(line)
                        if not isinstance(entry, dict):
                            return []
                        out.append(entry)
        except (OSError, UnicodeError, json.JSONDecodeError):
            return []
        return out

    def verify(self) -> bool:
        prev = "0" * 64
        entries = self.entries()
        if self.path.exists() and self.path.stat().st_size and not entries:
            return False
        for entry in entries:
            stored = entry.get("hmac", "")
            if not isinstance(stored, str) or len(stored) != 64:
                return False
            try:
                int(stored, 16)
            except ValueError:
                return False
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
